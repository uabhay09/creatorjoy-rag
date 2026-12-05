import json
import logging
import threading
import time
import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from config import settings
from services import agent, llm, memory, vector_store
from services.errors import friendly_error
from services.ingestion import ingest_url
from services.ratelimit import chat_limiter, client_key, ingest_limiter
from services.utils import detect_platform

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s: %(message)s',
)
log = logging.getLogger('api')


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        vector_store.ensure_collection()
    except Exception as e:
        log.error('Could not reach Qdrant at startup: %s', e)
    yield


app = FastAPI(title='CreatorJoy Video Intelligence', lifespan=lifespan)

origins = [o.strip() for o in settings.allowed_origins.split(',') if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

@app.middleware('http')
async def log_requests(request: Request, call_next):
    started = time.time()
    response = await call_next(request)
    elapsed_ms = (time.time() - started) * 1000
    log.info('%s %s -> %s (%.0f ms)', request.method, request.url.path, response.status_code, elapsed_ms)
    return response


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    log.exception('Unhandled error on %s', request.url.path)
    return JSONResponse(status_code=500, content={'detail': 'Internal server error'})

# ---------------------------------------------------------------- models

class IngestRequest(BaseModel):
    url: str = Field(min_length=10, max_length=500)


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    question: str = Field(min_length=1)
    video_ids: Optional[list[str]] = None


# ---------------------------------------------------------------- health

@app.get('/health')
def health():
    return {'status': 'ok'}


# ---------------------------------------------------------------- ingestion jobs

jobs: dict[str, dict] = {}
jobs_lock = threading.Lock()


def _update_job(job_id: str, **fields) -> None:
    with jobs_lock:
        jobs[job_id].update(fields)


def run_ingest_job(job_id: str, url: str) -> None:
    _update_job(job_id, status='running', message='Starting')
    try:
        result = ingest_url(url, progress=lambda m: _update_job(job_id, message=m))
        _update_job(job_id, status='done', message='Done', result=result)
    except Exception as e:
        log.exception('Ingestion failed for %s', url)
        _update_job(job_id, status='error', message='Ingestion failed', error=friendly_error(e))

@app.post('/api/ingest')
def start_ingest(req: IngestRequest, request: Request, background: BackgroundTasks):
    ingest_limiter.check(client_key(request))

    url = req.url.strip()
    if not url.lower().startswith(('http://', 'https://')):
        raise HTTPException(status_code=400, detail='Please paste a full link starting with https://')
    try:
        detect_platform(url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    job_id = uuid.uuid4().hex
    with jobs_lock:
        jobs[job_id] = {'job_id': job_id, 'status': 'queued', 'message': 'Queued', 'url': url}
    background.add_task(run_ingest_job, job_id, url)
    return {'job_id': job_id}

@app.get('/api/ingest/{job_id}')
def ingest_status(job_id: str):
    with jobs_lock:
        job = jobs.get(job_id)
        snapshot = dict(job) if job else None
    if snapshot is None:
        raise HTTPException(status_code=404, detail='Unknown job id')
    return snapshot


# ---------------------------------------------------------------- videos

@app.get('/api/videos')
def list_videos():
    try:
        return {'videos': vector_store.list_videos()}
    except Exception as e:
        log.exception('Listing videos failed')
        raise HTTPException(status_code=502, detail='Could not reach the vector database')


@app.delete('/api/videos/{video_id}')
def delete_video(video_id: str):
    try:
        vector_store.delete_video(video_id)
    except Exception as e:
        log.exception('Deleting video failed')
        raise HTTPException(status_code=502, detail='Could not reach the vector database')
    return {'deleted': video_id}


# ---------------------------------------------------------------- chat (SSE)

def sse(event: dict) -> str:
    return 'data: ' + json.dumps(event) + '\n\n'


@app.post('/api/chat')
def chat(req: ChatRequest, request: Request):
    chat_limiter.check(client_key(request))
    question = req.question.strip()
    # ... the rest of the function is unchanged
    if not question:
        raise HTTPException(status_code=400, detail='Question is empty')
    if len(question) > settings.max_question_chars:
        raise HTTPException(status_code=400, detail='Question is too long')

    def event_stream():
        try:
            history = memory.get_history(req.session_id)
            state = agent.prepare(question, history, req.video_ids)
            contexts = state.get('contexts') or []
            yield sse({'type': 'meta', 'standalone_question': state.get('standalone_question', question)})

            if state.get('no_context'):
                answer = llm.NO_ANSWER
                yield sse({'type': 'token', 'text': answer})
                yield sse({'type': 'sources', 'sources': [], 'grounded': True})
            else:
                parts = []
                for piece in llm.stream_answer(question, contexts, history):
                    parts.append(piece)
                    yield sse({'type': 'token', 'text': piece})
                answer = ''.join(parts)
                sources = llm.resolve_citations(answer, contexts)
                yield sse({'type': 'sources', 'sources': sources, 'grounded': llm.is_grounded(answer, sources)})

            if answer != llm.SERVICE_ERROR:
                memory.add_turn(req.session_id, question, answer)
            yield sse({'type': 'done'})
        except Exception:
            log.exception('Chat stream failed')
            yield sse({'type': 'error', 'message': 'Something went wrong while answering. Please try again.'})

    return StreamingResponse(
        event_stream(),
        media_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no',   # stop proxies (nginx, Railway) from buffering the stream
        },
    )


@app.delete('/api/chat/{session_id}')
def clear_chat(session_id: str):
    memory.clear(session_id)
    return {'cleared': session_id}