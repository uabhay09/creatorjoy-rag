import sys
import time

from services.whisper_fallback import transcribe_url

url = sys.argv[1]
media = sys.argv[2] if len(sys.argv) > 2 else ''

start = time.time()
segments = transcribe_url(url, media)
print(f'{len(segments)} segments in {time.time() - start:.1f}s')
for seg in segments[:8]:
    print(f"  {seg['start']:7.1f}s  {seg['text']}")