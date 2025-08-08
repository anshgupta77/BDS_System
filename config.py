# config.py
import os
from pydantic_settings import BaseSettings
from typing import Optional, Annotated

class Settings(BaseSettings):
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "allow"
    
    # Existing LLM settings
    GROQ_API_KEY: Optional[str] = None
    HF_TOKEN: Optional[str] = None  
    EMBEDDING_MODEL: str = "intfloat/e5-large-v2"
    DEFAULT_LLM: str = "Gemma2-9b-It"
    DEFAULT_TEMPERATURE: float = 0.3
    CHUNK_SIZE: int = 1200
    CHUNK_OVERLAP: int = 250
    MAX_RETRIES: int = 3
    REQUEST_TIMEOUT: int = 30
    
    # Pinecone settings
    PINECONE_API_KEY: Optional[str] = None
    PINECONE_INDEX_NAME: str = "pdf-insight-ai"
    
    # Blob storage settings (Azure example)
    AZURE_STORAGE_CONNECTION_STRING: Optional[str] = None
    BLOB_CONTAINER_NAME: str = "pdf-documents"
    
    # Vector settings
    EMBEDDING_DIMENSION: int = 1024  # for intfloat/e5-large-v2
    
    # Database and auth settings
    DATABASE_URL: str = os.getenv("DATABASE_URL")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-here")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

settings = Settings()