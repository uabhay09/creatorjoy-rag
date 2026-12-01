from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # secrets (required unless a default is given)
    gemini_api_key: str
    qdrant_url: str
    qdrant_api_key: str = ''
    apify_api_token: str = ''

    # models
    gemini_model: str = 'gemini-2.5-flash'
    embedding_model: str = 'gemini-embedding-001'
    embedding_dim: int = 768
    whisper_model: str = 'base'

    # vector store
    collection_name: str = 'creatorjoy_videos'

    # chunking and retrieval
    chunk_size: int = 900
    chunk_overlap: int = 150
    top_k: int = 6

    # safety limits
    max_whisper_seconds: int = 1800   # skip transcription for videos longer than 30 min
    max_question_chars: int = 1000

    # web
    allowed_origins: str = 'http://localhost:3000'

    model_config = SettingsConfigDict(env_file='.env', extra='ignore')


settings = Settings()