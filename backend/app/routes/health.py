from fastapi import APIRouter

from app.config import settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "bolna_configured": bool(settings.bolna_api_key and settings.bolna_agent_id),
    }
