from pydantic_settings import BaseSettings
from pathlib import Path

ENV_PATH = Path(__file__).parent / ".env"

class Settings(BaseSettings):
    API_BASE_URL: str

    class Config:
        env_file = ENV_PATH

settings = Settings()
