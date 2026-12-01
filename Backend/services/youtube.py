import logging

import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi

from services.models import VideoData
from services.utils import fmt_date

log = logging.getLogger(__name__)


def fetch_metadata(url: str, video_id: str) -> VideoData:
    opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
        'noplaylist': True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    return VideoData(
        platform='youtube',
        video_id=video_id,
        url=url,
        title=info.get('title') or '',
        creator=info.get('uploader') or info.get('channel') or '',
        description=(info.get('description') or '')[:1500],
        views=info.get('view_count'),
        likes=info.get('like_count'),
        comments=info.get('comment_count'),
        duration=info.get('duration'),
        published=fmt_date(info.get('upload_date') or ''),
    )


def fetch_native_transcript(video_id: str) -> list[dict]:
    # Returns [{'start': seconds, 'text': '...'}] or [] when no captions exist.
    api = YouTubeTranscriptApi()
    try:
        fetched = api.fetch(video_id, languages=['en', 'en-US', 'en-GB'])
    except Exception as first_error:
        log.info('No English captions for %s (%s); trying any language', video_id, first_error)
        fetched = None
        try:
            for transcript in api.list(video_id):
                fetched = transcript.fetch()
                break
        except Exception as second_error:
            log.warning('No native transcript for %s: %s', video_id, second_error)
            return []
        if fetched is None:
            return []

    segments = []
    for snippet in fetched:
        text = snippet.text.replace('\n', ' ').strip()
        if text:
            segments.append({'start': float(snippet.start), 'text': text})
    return segments