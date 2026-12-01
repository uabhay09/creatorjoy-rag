import sys

from services.utils import extract_youtube_id
from services import youtube

url = sys.argv[1]
video_id = extract_youtube_id(url)
print('video id :', video_id)

video = youtube.fetch_metadata(url, video_id)
print('title    :', video.title)
print('creator  :', video.creator)
print('views    :', video.views)
print('likes    :', video.likes)
print('comments :', video.comments)
print('duration :', video.duration, 'seconds')
print('published:', video.published)

segments = youtube.fetch_native_transcript(video_id)
print('segments :', len(segments))
for seg in segments[:5]:
    print('  ', seg)