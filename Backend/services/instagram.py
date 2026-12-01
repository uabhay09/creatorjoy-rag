import logging

from apify_client import ApifyClient

from config import settings
from services.models import VideoData
from services.utils import extract_instagram_shortcode

log = logging.getLogger(__name__)

INSTAGRAM_ACTOR = 'apify/instagram-scraper'


def _client() -> ApifyClient:
    if not settings.apify_api_token:
        raise RuntimeError('APIFY_API_TOKEN is not set in .env')
    return ApifyClient(settings.apify_api_token)


def _non_negative(value):
    # Instagram reports -1 when a count is hidden
    if value is None or value < 0:
        return None
    return value


def fetch_raw_item(url: str) -> dict:
    client = _client()
    run = client.actor(INSTAGRAM_ACTOR).call(
        run_input={
            'directUrls': [url],
            'resultsType': 'posts',
            'resultsLimit': 1,
            'addParentData': False,
        }
    )
    items = list(client.dataset(run.default_dataset_id).iterate_items())
    if not items:
        raise RuntimeError('Apify returned no data for this URL (private, deleted, or blocked)')
    return items[0]


def fetch_metadata(url: str) -> VideoData:
    shortcode = extract_instagram_shortcode(url)
    item = fetch_raw_item(url)

    caption = item.get('caption') or ''
    first_line = caption.split('\n')[0].strip()
    views = item.get('videoViewCount') or item.get('videoPlayCount')
    duration = item.get('videoDuration')

    return VideoData(
        platform='instagram',
        video_id=item.get('shortCode') or shortcode,
        url=url,
        title=first_line[:100] or f'Instagram post {shortcode}',
        creator=item.get('ownerUsername') or item.get('ownerFullName') or '',
        description=caption[:1500],
        views=views,
        likes=_non_negative(item.get('likesCount')),
        comments=_non_negative(item.get('commentsCount')),
        duration=int(duration) if duration else None,
        published=(item.get('timestamp') or '')[:10],
        media_url=item.get('videoUrl') or '',
    )