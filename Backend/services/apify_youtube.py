import logging

from apify_client import ApifyClient

from config import settings
from services.models import VideoData

log = logging.getLogger(__name__)

YOUTUBE_ACTOR = 'streamers/youtube-scraper'


def _duration_to_seconds(value) -> int | None:
    # Accepts 187 or '00:03:07' or '3:07'
    if value is None or value == '':
        return None
    if isinstance(value, (int, float)):
        return int(value)
    try:
        total = 0
        for part in str(value).split(':'):
            total = total * 60 + int(part)
        return total
    except ValueError:
        return None


def fetch_metadata(url: str, video_id: str) -> VideoData:
    if not settings.apify_api_token:
        raise RuntimeError('APIFY_API_TOKEN is not set in .env')
    client = ApifyClient(settings.apify_api_token)
    run = client.actor(YOUTUBE_ACTOR).call(
        run_input={'startUrls': [{'url': url}], 'maxResults': 1}
    )
    items = list(client.dataset(run.default_dataset_id).iterate_items())
    if not items:
        raise RuntimeError('Apify returned no data for this YouTube URL')
    item = items[0]
    log.info('Apify YouTube keys: %s', sorted(item.keys()))

    return VideoData(
        platform='youtube',
        video_id=video_id,
        url=url,
        title=item.get('title') or '',
        creator=item.get('channelName') or '',
        description=(item.get('text') or '')[:1500],
        views=item.get('viewCount'),
        likes=item.get('likes'),
        comments=item.get('commentsCount'),
        duration=_duration_to_seconds(item.get('duration')),
        published=(item.get('date') or '')[:10],
    )