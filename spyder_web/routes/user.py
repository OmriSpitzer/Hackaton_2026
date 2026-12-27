from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from config import CONFIG
from db.connection import get_database_client

router = APIRouter(tags=["user"])


class UserCreate(BaseModel):
    name: str = Field(min_length=1)
    organization: str = Field(min_length=1)


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    organization: str | None = Field(default=None, min_length=1)


def get_users_collection():
    client = get_database_client()
    if client is None:
        raise HTTPException(status_code=503, detail="database unavailable")
    return client[CONFIG["mongo_db"]]["users"]


def parse_user_id(user_id: str) -> ObjectId:
    try:
        return ObjectId(user_id)
    except InvalidId as error:
        raise HTTPException(status_code=400, detail="invalid user id") from error


def serialize_user(document: dict) -> dict[str, str]:
    return {
        "id": str(document["_id"]),
        "name": document["name"],
        "organization": document["organization"],
        "created_at": document["created_at"],
    }


@router.post("/")
async def create_user(user: UserCreate) -> dict[str, str]:
    users = get_users_collection()
    document = {
        "name": user.name,
        "organization": user.organization,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result = await users.insert_one(document)
    document["_id"] = result.inserted_id
    return serialize_user(document)


@router.get("/")
async def get_users() -> list[dict[str, str]]:
    users = get_users_collection()
    documents = await users.find().to_list(length=100)
    return [serialize_user(document) for document in documents]


@router.get("/{user_id}")
async def get_user(user_id: str) -> dict[str, str]:
    users = get_users_collection()
    document = await users.find_one({"_id": parse_user_id(user_id)})
    if document is None:
        raise HTTPException(status_code=404, detail="user not found")
    return serialize_user(document)


@router.put("/{user_id}")
async def update_user(user_id: str, user: UserUpdate) -> dict[str, str]:
    users = get_users_collection()
    updates = user.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="no user fields to update")
    result = await users.find_one_and_update(
        {"_id": parse_user_id(user_id)},
        {"$set": updates},
        return_document=True,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="user not found")
    return serialize_user(result)


@router.delete("/{user_id}")
async def delete_user(user_id: str) -> dict[str, str]:
    users = get_users_collection()
    result = await users.delete_one({"_id": parse_user_id(user_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="user not found")
    return {"status": "deleted", "id": user_id}
