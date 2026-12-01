import re
from urllib.parse import urlparse, parse_qs


def detect_platform(url: str) -> str:
    host = urlparse(url).netloc.lower()
    if 'youtube.com' in host or 'youtu.be' in host:
        return 'youtube'
    if 'instagram.com' in host:
        return 'instagram'
    raise ValueError('Only YouTube and Instagram URLs are supported')


def extract_youtube_id(url: str) -> str:
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if 'youtu.be' in host:
        vid = parsed.path.strip('/').split('/')[0]
        if vid:
            return vid
    if parsed.path == '/watch':
        vid = parse_qs(parsed.query).get('v', [''])[0]
        if vid:
            return vid
    m = re.match(r'^/(?:shorts|embed|live|v)/([A-Za-z0-9_-]{6,})', parsed.path)
    if m:
        return m.group(1)
    raise ValueError('Could not find a YouTube video id in that URL')


def extract_instagram_shortcode(url: str) -> str:
    m = re.search(r'instagram.com/(?:[A-Za-z0-9_.]+/)?(?:reels?|p|tv)/([A-Za-z0-9_-]+)', url)
    if not m:
        raise ValueError('Could not find an Instagram reel or post id in that URL')
    return m.group(1)


def fmt_ts(seconds) -> str:
    # 75 -> '1:15', 3725 -> '1:02:05'
    seconds = int(seconds or 0)
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f'{hours}:{minutes:02d}:{secs:02d}'
    return f'{minutes}:{secs:02d}'


def fmt_date(raw: str) -> str:
    # '20240131' -> '2024-01-31'; anything else is returned unchanged
    raw = raw or ''
    if len(raw) == 8 and raw.isdigit():
        return f'{raw[:4]}-{raw[4:6]}-{raw[6:]}'
    return raw