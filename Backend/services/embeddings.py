from google import genai
from google.genai import types

from config import settings
from services.retry import retry

client = genai.Client(api_key=settings.gemini_api_key)

BATCH_SIZE = 50


@retry(attempts=4, base_delay=2.0)
def _embed_batch(texts: list[str], task_type: str) -> list[list[float]]:
    response = client.models.embed_content(
        model=settings.embedding_model,
        contents=texts,
        config=types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=settings.embedding_dim,
        ),
    )
    return [list(e.values) for e in response.embeddings]


def embed_texts(texts: list[str], task_type: str = 'RETRIEVAL_DOCUMENT') -> list[list[float]]:
    vectors: list[list[float]] = []
    for i in range(0, len(texts), BATCH_SIZE):
        vectors.extend(_embed_batch(texts[i:i + BATCH_SIZE], task_type))
    return vectors


def embed_query(text: str) -> list[float]:
    return embed_texts([text], task_type='RETRIEVAL_QUERY')[0]