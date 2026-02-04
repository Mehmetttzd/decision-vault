from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    redis_url: str

    # We’ll keep embeddings provider pluggable.
    embeddings_provider: str = "stub"  # "stub" now, "openai" later
    embeddings_dim: int = 1536         # must match Vector(1536)


settings = Settings()
