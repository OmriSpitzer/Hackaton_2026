from fastapi import APIRouter, HTTPException

from db.connection import check_database_connection

router = APIRouter(tags=["health"])


@router.get("/health")
async def get_health_status() -> dict[str, str]:
    return {"status": "ok", "service": "spyder_web", "version": "0.1"}


@router.get("/health/db")
async def get_database_health_status() -> dict[str, str]:
    try:
        is_connected = await check_database_connection()
    except Exception as error:
        raise HTTPException(status_code=503, detail="database unavailable") from error
    if not is_connected:
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ok", "database": "connected"}
