import json
import sys

from services import instagram

url = sys.argv[1]

print('--- raw item keys (to check the actor schema) ---')
raw = instagram.fetch_raw_item(url)
print(sorted(raw.keys()))

print('--- parsed VideoData ---')
video = instagram.fetch_metadata(url)
print(json.dumps({k: v for k, v in video.__dict__.items() if k != 'segments'}, indent=2, default=str))