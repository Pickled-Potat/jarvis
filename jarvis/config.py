from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

    JARVIS_PROVIDER: str = "groq"

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GROQ_FALLBACK_MODEL: str = "llama-3.3-70b-versatile"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "models/gemini-flash-latest"

    REQUEST_TIMEOUT: float = 30.0
    PROVIDER_MAX_ATTEMPTS: int = 2

    MEMORY_PATH: str = "memory/facts.jsonl"


settings = Settings()
