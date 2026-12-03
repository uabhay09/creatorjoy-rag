from services.models import VideoData
from services.utils import fmt_ts


def _make_chunk(segments: list[dict]) -> dict:
    return {
        'text': ' '.join(s['text'].strip() for s in segments),
        'start': segments[0]['start'],
    }


def chunk_segments(segments: list[dict], max_chars: int = 900, overlap_chars: int = 150) -> list[dict]:
    # Returns [{'text': str, 'start': float}] with overlap between neighbours.
    chunks = []
    current: list[dict] = []
    current_len = 0

    for seg in segments:
        text = seg['text'].strip()
        if not text:
            continue

        if current and current_len + len(text) > max_chars:
            chunks.append(_make_chunk(current))

            # keep the tail of the finished chunk as the head of the next one
            overlap: list[dict] = []
            overlap_len = 0
            for prev in reversed(current):
                if overlap_len + len(prev['text']) > overlap_chars:
                    break
                overlap.insert(0, prev)
                overlap_len += len(prev['text']) + 1
            current, current_len = overlap, overlap_len

        current.append(seg)
        current_len += len(text) + 1

    if current:
        chunks.append(_make_chunk(current))
    return chunks


def _count(value) -> str:
    return 'unknown' if value is None else f'{value:,}'


def build_metadata_text(video: VideoData) -> str:
    # One plain-text summary of everything that is NOT the transcript.
    # It is embedded as its own chunk so questions like "how many views?" can find it.
    published = video.published or 'unknown'
    duration = fmt_ts(video.duration) if video.duration else 'unknown'
    lines = [
        f'Platform: {video.platform}',
        f'Title: {video.title}',
        f'Creator: {video.creator}',
        f'Views: {_count(video.views)}',
        f'Likes: {_count(video.likes)}',
        f'Comments: {_count(video.comments)}',
        f'Published: {published}',
        f'Duration: {duration}',
        f'URL: {video.url}',
        f'Description: {video.description}',
    ]
    return '\n'.join(lines)