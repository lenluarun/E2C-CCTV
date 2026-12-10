from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional, List
from functools import lru_cache

class Settings(BaseSettings):
    APP_ENV: str = "production"
    LOG_LEVEL: str = "INFO"
    DATA_DIR: str = "./data"
    DATABASE_URL: str = "sqlite:///./data/ibvap.db"

    DEMO_MODE: bool = False
    DEMO_VIDEO_PATH: Optional[str] = None

    DETECTION_BACKEND: str = "yolo"
    DETECTION_MODEL_PATH: Optional[str] = "models/yolov8m.pt"
    DETECTION_CONFIDENCE: float = 0.35
    TRACKER_BACKEND: str = "bytetrack"

    ENABLE_DEEPSTREAM: bool = False
    ENABLE_TENSORRT: bool = False
    ENABLE_FACE_DETECTION: bool = False
    ENABLE_FACE_RECOGNITION: bool = False
    ENABLE_ANPR: bool = False
    ENABLE_VLM: bool = False

    VLM_MODEL_ID: Optional[str] = None
    VLM_DEVICE: str = "cuda"
    VLM_MAX_CONCURRENT_JOBS: int = 2
    VLM_CACHE_TTL_SECONDS: int = 3600

    EVENT_CLIP_PRE_SECONDS: int = 3
    EVENT_CLIP_POST_SECONDS: int = 5
    EVENT_COOLDOWN_SECONDS: int = 30
    EVIDENCE_HASH_ALGORITHM: str = "sha256"

    FACE_RECOGNITION_ENABLED: bool = False
    FACE_MATCH_THRESHOLD: float = 0.8
    PLATE_MASKING_ENABLED: bool = False
    PLATE_REVIEW_THRESHOLD: float = 0.7
    RETENTION_DAYS: int = 30

    CORS_ORIGINS: List[str] = ["*"]
    API_KEY: Optional[str] = None
    JWT_SECRET: Optional[str] = None

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

@lru_cache()
def get_settings() -> Settings:
    return Settings()
