from fastapi import APIRouter, Depends
from pymongo.database import Database
from src.database import get_db

router = APIRouter(tags=["health"])

@router.get("/health")
def health_check(db: Database = Depends(get_db)) -> dict[str, str]:
    try:
        db.command("ping")
        db_status = "connected"
    except Exception as exc:
        db_status = f"disconnected: {exc}"

    return {
        "status": "healthy",
        "database": db_status,
    }
