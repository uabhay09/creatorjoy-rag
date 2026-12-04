from config import settings
from services import vector_store
from services.embeddings import embed_query


def retrieve(question: str, video_ids: list[str] | None = None, k: int | None = None) -> list[dict]:
    # Returns context dicts: metadata points first, then transcript hits by relevance.
    k = k or settings.top_k
    hits = vector_store.search(embed_query(question), video_ids, limit=k)

    if video_ids:
        meta_ids = video_ids
    else:
        # no selection: only attach metadata for the videos that actually matched
        meta_ids = sorted({h['video_id'] for h in hits})
    metadata = vector_store.get_metadata_points(meta_ids) if meta_ids else []

    contexts: list[dict] = []
    seen = set()

    for m in metadata:
        m['type'] = 'metadata'
        m['start'] = 0
        contexts.append(m)
        seen.add(('metadata', m['video_id'], 0))

    for h in hits:
        key = (h['type'], h['video_id'], h.get('start'))
        if key in seen:
            continue
        seen.add(key)
        contexts.append(h)

    return contexts
    