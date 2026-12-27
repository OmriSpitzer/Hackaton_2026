from fastapi import APIRouter, HTTPException
from fastapi import Request

router = APIRouter(tags=["notification"])


@router.post("/")
async def create_notification(request: Request) -> dict[str, str]:
    pass

@router.get("/")
async def get_notifications(request: Request) -> dict[str, str]:
    pass

@router.delete("/")
async def delete_notification(request: Request) -> dict[str, str]:
    pass

@router.put("/")
async def update_notification(request: Request) -> dict[str, str]:
    pass