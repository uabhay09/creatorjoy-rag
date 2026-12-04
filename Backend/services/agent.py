import logging
from typing import TypedDict

from google import genai
from google.genai import types
from langgraph.graph import END, START, StateGraph

from config import settings
from services.llm import format_history
from services.retrieval import retrieve
from services.retry import retry

log = logging.getLogger(__name__)

client = genai.Client(api_key=settings.gemini_api_key)


class ChatState(TypedDict, total=False):
    question: str               # exactly what the user typed
    history: list[dict]         # [{'role': 'user'|'assistant', 'content': str}]
    video_ids: list[str]        # videos the user selected (empty = all)
    standalone_question: str    # rewritten, used for retrieval
    contexts: list[dict]        # retrieved metadata + transcript items
    no_context: bool            # True when nothing relevant was found


REWRITE_PROMPT = '''Rewrite the LAST question so it can be understood without the conversation.
Replace pronouns and vague references (he, she, they, it, this video, that one, the creator) with the explicit names or topics from the conversation.
If the question is already clear on its own, return it unchanged.
Output ONLY the rewritten question, nothing else.

Conversation:
{history}

Last question: {question}

Rewritten question:'''


@retry(attempts=2, base_delay=1.0)
def _rewrite(prompt: str) -> str:
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0,
            max_output_tokens=200,
        ),
    )
    return (response.text or '').strip()


# ---------- nodes ----------

def rewrite_node(state: ChatState) -> dict:
    question = state['question']
    history = state.get('history') or []
    if not history:
        return {'standalone_question': question}

    try:
        prompt = REWRITE_PROMPT.format(history=format_history(history), question=question)
        rewritten = _rewrite(prompt)
    except Exception as e:
        log.warning('Query rewrite failed (%s); using the original question', e)
        rewritten = ''

    return {'standalone_question': rewritten[:500] or question}


def retrieve_node(state: ChatState) -> dict:
    contexts = retrieve(state['standalone_question'], state.get('video_ids') or None)
    return {'contexts': contexts}


def handle_empty_node(state: ChatState) -> dict:
    return {'no_context': True}


def route_after_retrieve(state: ChatState) -> str:
    return 'has_context' if state.get('contexts') else 'no_context'


# ---------- graph ----------

def build_graph():
    builder = StateGraph(ChatState)
    builder.add_node('rewrite', rewrite_node)
    builder.add_node('retrieve', retrieve_node)
    builder.add_node('handle_empty', handle_empty_node)

    builder.add_edge(START, 'rewrite')
    builder.add_edge('rewrite', 'retrieve')
    builder.add_conditional_edges(
        'retrieve',
        route_after_retrieve,
        {'has_context': END, 'no_context': 'handle_empty'},
    )
    builder.add_edge('handle_empty', END)
    return builder.compile()


graph = build_graph()


def prepare(question: str, history: list[dict], video_ids: list[str] | None = None) -> ChatState:
    return graph.invoke(
        {
            'question': question,
            'history': history,
            'video_ids': video_ids or [],
        }
    )