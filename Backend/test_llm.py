import sys

from services.llm import is_grounded, resolve_citations, stream_answer
from services.retrieval import retrieve

video_id = sys.argv[1]
question = sys.argv[2]

contexts = retrieve(question, [video_id])
print(f'{len(contexts)} context items retrieved')

print('\n--- ANSWER ---')
parts = []
for token in stream_answer(question, contexts, []):
    parts.append(token)
    print(token, end='', flush=True)
answer = ''.join(parts)

sources = resolve_citations(answer, contexts)
print('\n\n--- SOURCES ---')
for s in sources:
    print(s['label'], s['type'], s.get('timestamp', ''), '|', s['snippet'][:70].replace('\n', ' '))
print('grounded:', is_grounded(answer, sources))