from fastapi import APIRouter
from config import CONFIG

router = APIRouter(tags=["health"])

@router.get("/")
async def get_health_status() -> dict[str, str]:
    return {"status": "ok", "service": CONFIG["app_name"], "version": CONFIG["app_version"]}

@router.get("/ready")
async def get_ready_status() -> dict[str, str]:
    return {"status": "ok", "service": CONFIG["app_name"], "version": CONFIG["app_version"]}


