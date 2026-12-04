import logging
from typing import Callable, Optional

from config import settings
from services import apify_youtube, instagram, vector_store, youtube
from services.chunking import build_metadata_text, chunk_segments
from services.embeddings import embed_texts
from services.models import VideoData
from services.utils import detect_platform, extract_youtube_id
from services.whisper_fallback import transcribe_url

log = logging.getLogger(__name__)


def _youtube_video(url: str, warnings: list[str]) -> VideoData:
    video_id = extract_youtube_id(url)
    try:
        return youtube.fetch_metadata(url, video_id)
    except Exception as e:
        log.warning('yt-dlp metadata failed (%s); trying Apify', e)
        warnings.append('Primary metadata source failed; used Apify instead.')

    try:
        return apify_youtube.fetch_metadata(url, video_id)
    except Exception as e:
        log.warning('Apify metadata failed too (%s); continuing with minimal metadata', e)
        warnings.append('Could not fetch metadata (views, likes, creator are unknown).')
        return VideoData(platform='youtube', video_id=video_id, url=url, title=f'YouTube video {video_id}')


def ingest_url(url: str, progress: Optional[Callable[[str], None]] = None) -> dict:
    def report(message: str) -> None:
        log.info(message)
        if progress:
            progress(message)

    warnings: list[str] = []
    platform = detect_platform(url)

    # 1. metadata + native transcript
    report('Fetching video details')
    if platform == 'youtube':
        video = _youtube_video(url, warnings)
        report('Looking for captions')
        segments = youtube.fetch_native_transcript(video.video_id)
    else:
        video = instagram.fetch_metadata(url)
        segments = []   # Instagram has no native transcript
    source = 'native'

    # 2. Whisper fallback
    if not segments:
        too_long = bool(video.duration) and video.duration > settings.max_whisper_seconds
        if too_long:
            minutes = settings.max_whisper_seconds // 60
            warnings.append(f'No captions and the video is longer than {minutes} minutes, so transcription was skipped.')
        else:
            report('No captions found. Transcribing the audio (this can take a few minutes)')
            try:
                segments = transcribe_url(video.url, video.media_url)
                source = 'whisper'
            except Exception as e:
                log.warning('Whisper fallback failed: %s', e)
                warnings.append(f'Audio transcription failed: {e}')

    if not segments:
        warnings.append('No transcript available. Only metadata questions can be answered for this video.')

    video.segments = segments
    video.transcript_source = source if segments else 'none'

    # 3. chunk + embed
    report('Preparing searchable chunks')
    chunks = chunk_segments(segments, settings.chunk_size, settings.chunk_overlap) if segments else []
    metadata_text = build_metadata_text(video)
    report('Creating embeddings')
    vectors = embed_texts([metadata_text] + [c['text'] for c in chunks])

    # 4. store
    report('Saving to the vector database')
    vector_store.ensure_collection()
    stored = vector_store.store_video(video, metadata_text, vectors[0], chunks, vectors[1:])

    report('Done')
    return {
        'video_id': video.video_id,
        'platform': video.platform,
        'title': video.title,
        'creator': video.creator,
        'transcript_source': video.transcript_source,
        'chunks': len(chunks),
        'points': stored,
        'warnings': warnings,
    }