import logging
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    FilterSelector,
    MatchAny,
    MatchValue,
    PayloadSchemaType,
    PointStruct,
    VectorParams,
)

from config import settings
from services.models import VideoData

log = logging.getLogger(__name__)

client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)
COLLECTION = settings.collection_name


def ensure_collection() -> None:
    existing = [c.name for c in client.get_collections().collections]
    if COLLECTION not in existing:
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(size=settings.embedding_dim, distance=Distance.COSINE),
        )
        log.info('Created collection %s', COLLECTION)

    # Indexes make filtering by video_id / type fast (and are required on some cloud setups)
    for field_name in ('video_id', 'type'):
        try:
            client.create_payload_index(
                collection_name=COLLECTION,
                field_name=field_name,
                field_schema=PayloadSchemaType.KEYWORD,
            )
        except Exception as e:
            log.debug('Payload index for %s: %s', field_name, e)


def _video_filter(video_id: str) -> Filter:
    return Filter(must=[FieldCondition(key='video_id', match=MatchValue(value=video_id))])


def delete_video(video_id: str) -> None:
    client.delete(
        collection_name=COLLECTION,
        points_selector=FilterSelector(filter=_video_filter(video_id)),
        wait=True,
    )


def _point_id(video: VideoData, kind: str, index: int) -> str:
    # Deterministic id: ingesting the same video twice overwrites instead of duplicating
    key = ':'.join([video.platform, video.video_id, kind, str(index)])
    return str(uuid.uuid5(uuid.NAMESPACE_URL, key))


def store_video(
    video: VideoData,
    metadata_text: str,
    metadata_vector: list[float],
    chunks: list[dict],
    chunk_vectors: list[list[float]],
) -> int:
    base_payload = {
        'video_id': video.video_id,
        'platform': video.platform,
        'url': video.url,
        'title': video.title,
        'creator': video.creator,
        'views': video.views,
        'likes': video.likes,
        'comments': video.comments,
        'published': video.published,
        'duration': video.duration,
        'transcript_source': video.transcript_source,
    }

    # Remove old points first so a re-ingest with fewer chunks leaves no stale chunks behind
    delete_video(video.video_id)

    points = [
        PointStruct(
            id=_point_id(video, 'metadata', 0),
            vector=metadata_vector,
            payload={**base_payload, 'type': 'metadata', 'text': metadata_text, 'start': 0},
        )
    ]
    for i, (chunk, vector) in enumerate(zip(chunks, chunk_vectors)):
        points.append(
            PointStruct(
                id=_point_id(video, 'transcript', i),
                vector=vector,
                payload={
                    **base_payload,
                    'type': 'transcript',
                    'text': chunk['text'],
                    'start': chunk['start'],
                },
            )
        )

    for i in range(0, len(points), 64):
        client.upsert(collection_name=COLLECTION, points=points[i:i + 64], wait=True)
    return len(points)


def search(vector: list[float], video_ids: list[str] | None = None, limit: int = 6) -> list[dict]:
    query_filter = None
    if video_ids:
        query_filter = Filter(
            must=[FieldCondition(key='video_id', match=MatchAny(any=video_ids))]
        )
    result = client.query_points(
        collection_name=COLLECTION,
        query=vector,
        query_filter=query_filter,
        limit=limit,
        with_payload=True,
    )
    return [{**p.payload, 'score': p.score} for p in result.points]


def get_metadata_points(video_ids: list[str] | None = None) -> list[dict]:
    must = [FieldCondition(key='type', match=MatchValue(value='metadata'))]
    if video_ids:
        must.append(FieldCondition(key='video_id', match=MatchAny(any=video_ids)))
    points, _ = client.scroll(
        collection_name=COLLECTION,
        scroll_filter=Filter(must=must),
        limit=200,
        with_payload=True,
        with_vectors=False,
    )
    return [dict(p.payload) for p in points]


def list_videos() -> list[dict]:
    videos = get_metadata_points()
    for v in videos:
        v.pop('text', None)   # the frontend does not need the full metadata blob
    return videos


def video_exists(video_id: str) -> bool:
    return len(get_metadata_points([video_id])) > 0