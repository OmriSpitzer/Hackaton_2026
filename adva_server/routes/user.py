from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from config import CONFIG
from db.connection import get_database_client
from db.schemas.user import AuthLevel, USER_COLLECTION, hash_user_password, verify_user_password

router = APIRouter(tags=["user"])


class UserCreate(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)
    auth_level: AuthLevel = AuthLevel.USER


class UserUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=1)
    password: str | None = Field(default=None, min_length=1)
    auth_level: AuthLevel | None = None


class UserLogin(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


def get_users_collection():
    client = get_database_client()
    if client is None:
        raise HTTPException(status_code=503, detail="database unavailable")
    return client[CONFIG["mongo_db"]][USER_COLLECTION]


def parse_user_id(user_id: str) -> ObjectId:
    try:
        return ObjectId(user_id)
    except InvalidId as error:
        raise HTTPException(status_code=400, detail="invalid user id") from error


def serialize_user(document: dict) -> dict[str, str | int]:
    return {
        "id": str(document["_id"]),
        "username": document["username"],
        "auth_level": document["auth_level"],
        "created_at": document["created_at"],
    }


@router.post("/")
async def create_user(user: UserCreate) -> dict[str, str | int]:
    users = get_users_collection()
    document = {
        "username": user.username,
        "password": hash_user_password(user.password),
        "auth_level": int(user.auth_level),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        result = await users.insert_one(document)
    except DuplicateKeyError as error:
        raise HTTPException(status_code=400, detail="username already exists") from error
    document["_id"] = result.inserted_id
    return serialize_user(document)


@router.post("/login")
async def login_user(user: UserLogin) -> dict[str, str | int]:
    users = get_users_collection()
    document = await users.find_one({"username": user.username})
    if (
        document is None
        or "password" not in document
        or not verify_user_password(user.password, document["password"])
    ):
        raise HTTPException(status_code=401, detail="invalid username or password")
    return serialize_user(document)


@router.get("/")
async def get_users() -> list[dict[str, str | int]]:
    users = get_users_collection()
    documents = await users.find({"username": {"$exists": True}}).to_list(length=100)
    return [serialize_user(document) for document in documents]


@router.get("/{user_id}")
async def get_user(user_id: str) -> dict[str, str | int]:
    users = get_users_collection()
    document = await users.find_one({"_id": parse_user_id(user_id)})
    if document is None or "username" not in document:
        raise HTTPException(status_code=404, detail="user not found")
    return serialize_user(document)


@router.put("/{user_id}")
async def update_user(user_id: str, user: UserUpdate) -> dict[str, str | int]:
    users = get_users_collection()
    updates = user.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="no user fields to update")
    if "password" in updates:
        updates["password"] = hash_user_password(updates["password"])
    if "auth_level" in updates:
        updates["auth_level"] = int(updates["auth_level"])
    try:
        result = await users.find_one_and_update(
            {"_id": parse_user_id(user_id)},
            {"$set": updates},
            return_document=True,
        )
    except DuplicateKeyError as error:
        raise HTTPException(status_code=400, detail="username already exists") from error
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
