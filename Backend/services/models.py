from dataclasses import dataclass, field
from typing import Optional


@dataclass
class VideoData:
    platform: str                 # 'youtube' or 'instagram'
    video_id: str
    url: str
    title: str = ''
    creator: str = ''
    description: str = ''
    views: Optional[int] = None
    likes: Optional[int] = None
    comments: Optional[int] = None
    duration: Optional[int] = None    # seconds
    published: str = ''               # YYYY-MM-DD when known
    media_url: str = ''               # direct media URL if a scraper provides one
    transcript_source: str = 'none'   # 'native', 'whisper' or 'none'
    segments: list = field(default_factory=list)   # [{'start': float, 'text': str}]