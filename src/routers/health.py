from fastapi import APIRouter
from src.database import client

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    try:
        client.admin.command("ping")
        db_status = "connected"
    except Exception as exc:
        db_status = f"disconnected: {exc}"

    return {
        "status": "healthy",
        "database": db_status
    }