from fastapi import APIRouter
from app.config import settings

router = APIRouter()


@router.get("/health", tags=["health"])
async def health_check() -> dict:
    return {
        "status": "ok",
        "environment": settings.app_env,
        "version": "0.1.0",
    }
