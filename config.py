import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    api_key: str = os.getenv("API_KEY", "")
    api_base_url: str = "https://pseudogram-api.onrender.com"
    email: str = os.getenv("EMAIL", "you@example.com")
    
    class Config:
        env_file = ".env"

settings = Settings()
