from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-20b"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    REQUEST_TIMEOUT: float = 30.0
    PROVIDER_MAX_ATTEMPTS: int = 2

    MEMORY_PATH: str = "memory/facts.jsonl"


settings = Settings()
