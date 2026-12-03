import math
import sys

from services import youtube
from services.chunking import chunk_segments
from services.embeddings import embed_query, embed_texts
from services.utils import extract_youtube_id, fmt_ts


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    return dot / (norm_a * norm_b)


url = sys.argv[1]
question = sys.argv[2]

segments = youtube.fetch_native_transcript(extract_youtube_id(url))
chunks = chunk_segments(segments)
print(f'{len(segments)} segments -> {len(chunks)} chunks')

vectors = embed_texts([c['text'] for c in chunks])
print('vector length:', len(vectors[0]))

q = embed_query(question)
scored = sorted(zip(chunks, vectors), key=lambda cv: cosine(q, cv[1]), reverse=True)

print(f'\nTop 3 chunks for: {question}')
for chunk, vec in scored[:3]:
    print(f"[{fmt_ts(chunk['start'])}] score={cosine(q, vec):.3f}")
    print('   ', chunk['text'][:200], '...')