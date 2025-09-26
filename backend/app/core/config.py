from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///.db/3d_visualization.db"
    MINIO_ENDPOINT: str = "minio:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET_NAME: str = "3d_visualization"
    SECRET_KEY:str="hung2001"
    ALGORITHM:str="HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES:int=60*24*8
    API_V1_STR:str="/api"
    PROJECT_NAME:str="3D Visualization"
    TMP_FOLDER:str="tmp"
    class Config:
        case_sensitive = True
        env_file = ".env"


settings = Settings()
