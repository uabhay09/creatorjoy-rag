import sys

from services.ingestion import ingest_url
from services.retrieval import retrieve
from services.utils import fmt_ts

url = sys.argv[1]
result = ingest_url(url, progress=print)
print('\nRESULT:', result)

if len(sys.argv) > 2:
    question = sys.argv[2]
    print(f'\nContext for: {question}')
    for c in retrieve(question, [result['video_id']]):
        preview = c['text'][:110].replace('\n', ' ')
        print(f"  {c['type']:10} {fmt_ts(c.get('start')):>7}  {preview}")