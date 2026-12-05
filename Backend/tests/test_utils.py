import pytest

from services.utils import detect_platform, extract_instagram_shortcode, extract_youtube_id, fmt_ts


@pytest.mark.parametrize(
    'url, expected',
    [
        ('https://www.youtube.com/watch?v=dQw4w9WgXcQ', 'dQw4w9WgXcQ'),
        ('https://youtu.be/dQw4w9WgXcQ?t=42', 'dQw4w9WgXcQ'),
        ('https://www.youtube.com/shorts/abcdefghijk', 'abcdefghijk'),
        ('https://www.youtube.com/embed/dQw4w9WgXcQ', 'dQw4w9WgXcQ'),
    ],
)
def test_youtube_ids(url, expected):
    assert extract_youtube_id(url) == expected


def test_youtube_url_without_id_fails():
    with pytest.raises(ValueError):
        extract_youtube_id('https://www.youtube.com/feed/subscriptions')


@pytest.mark.parametrize(
    'url',
    [
        'https://www.instagram.com/reel/C1AbCdEfGhI/',
        'https://www.instagram.com/p/C1AbCdEfGhI/?utm_source=ig',
        'https://www.instagram.com/someuser/reel/C1AbCdEfGhI/',
    ],
)
def test_instagram_shortcodes(url):
    assert extract_instagram_shortcode(url) == 'C1AbCdEfGhI'


def test_platform_detection():
    assert detect_platform('https://youtu.be/abc') == 'youtube'
    assert detect_platform('https://www.instagram.com/reel/x/') == 'instagram'
    with pytest.raises(ValueError):
        detect_platform('https://example.com/video')


def test_timestamp_format():
    assert fmt_ts(75) == '1:15'
    assert fmt_ts(3725) == '1:02:05'
    assert fmt_ts(None) == '0:00'