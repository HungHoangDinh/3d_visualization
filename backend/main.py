from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from app.core.config import settings
from app.db.init_db import init_db
from app.core.minio_services import init_minio_bucket
from contextlib import asynccontextmanager
from app.core.config import settings
from dotenv import load_dotenv
from app.api.video import router as video_router

load_dotenv(override=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        # Initialize database
        init_db()
        # Initialize MinIO bucket
        init_minio_bucket()
    except Exception as e:
        print(f"Error during startup: {e}")
        # Log the error but continue running
    yield
    # Optional: Add cleanup code here if needed
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="API for managing 3D Visualization with MinIO storage",
    version="1.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Frontend is running on port 3005
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add session middleware
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SECRET_KEY,
    session_cookie="session",
    max_age=3600,  # 1 hour
    same_site="lax",
    https_only=False  # Set to True in production
)



app.include_router(
    video_router,
    prefix=f"{settings.API_V1_STR}/videos",
    tags=["Videos"]
)

@app.get("/")
async def root():
    return {"message": "Welcome to 3D Visualization API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "API is running"}
