import json
import logging
import sys

from services.apify_youtube import fetch_metadata
from services.utils import extract_youtube_id

logging.basicConfig(level=logging.INFO)

url = sys.argv[1]
video = fetch_metadata(url, extract_youtube_id(url))
print(json.dumps({k: v for k, v in video.__dict__.items() if k != 'segments'}, indent=2, default=str))