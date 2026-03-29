from fastapi import APIRouter
from datetime import datetime, timezone

router = APIRouter()


@router.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "OpsLens AI",
        "version": "2.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
