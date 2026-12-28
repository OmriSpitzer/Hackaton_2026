from datetime import datetime, timezone
from enum import IntEnum
import hashlib
import hmac
import os

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

import server

router = APIRouter(tags=["user"])


class AuthLevel(IntEnum):
    ADMIN = 0
    USER = 1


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


def hash_user_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120000)
    return f"{salt.hex()}:{digest.hex()}"


def verify_user_password(password: str, stored_password: str) -> bool:
    try:
        salt_hex, digest_hex = stored_password.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120000)
    return hmac.compare_digest(actual, expected)


def get_users_collection():
    users = server.DB_CONFIG.setdefault("users", {})
    if not isinstance(users, dict):
        users = {}
        server.DB_CONFIG["users"] = users
    return users


def parse_user_id(user_id: str) -> str:
    if not user_id:
        raise HTTPException(status_code=400, detail="invalid user id")
    return user_id


def serialize_user(document: dict) -> dict[str, str | int]:
    return {
        "id": str(document["id"]),
        "username": document["username"],
        "auth_level": document["auth_level"],
        "created_at": document["created_at"],
    }


def find_user_by_username(users: dict, username: str) -> dict | None:
    for document in users.values():
        if isinstance(document, dict) and document.get("username") == username:
            return document
    return None


def next_user_id(users: dict) -> str:
    numeric_ids = [int(user_id) for user_id in users if str(user_id).isdigit()]
    return str(max(numeric_ids, default=0) + 1)


@router.post("/")
async def create_user(user: UserCreate) -> dict[str, str | int]:
    users = get_users_collection()
    if find_user_by_username(users, user.username) is not None:
        raise HTTPException(status_code=400, detail="username already exists")
    user_id = next_user_id(users)
    document = {
        "id": user_id,
        "username": user.username,
        "password": hash_user_password(user.password),
        "auth_level": int(user.auth_level),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    users[user_id] = document
    return serialize_user(document)


@router.post("/login")
async def login_user(user: UserLogin) -> dict[str, str | int]:
    users = get_users_collection()
    document = find_user_by_username(users, user.username)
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
    documents = [
        document
        for document in users.values()
        if isinstance(document, dict) and document.get("username")
    ]
    return [serialize_user(document) for document in documents[:100]]


@router.get("/{user_id}")
async def get_user(user_id: str) -> dict[str, str | int]:
    users = get_users_collection()
    document = users.get(parse_user_id(user_id))
    if not isinstance(document, dict) or "username" not in document:
        raise HTTPException(status_code=404, detail="user not found")
    return serialize_user(document)


@router.put("/{user_id}")
async def update_user(user_id: str, user: UserUpdate) -> dict[str, str | int]:
    users = get_users_collection()
    parsed_id = parse_user_id(user_id)
    document = users.get(parsed_id)
    if not isinstance(document, dict):
        raise HTTPException(status_code=404, detail="user not found")
    updates = user.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="no user fields to update")
    if "username" in updates:
        existing = find_user_by_username(users, updates["username"])
        if existing is not None and existing.get("id") != parsed_id:
            raise HTTPException(status_code=400, detail="username already exists")
    if "password" in updates:
        updates["password"] = hash_user_password(updates["password"])
    if "auth_level" in updates:
        updates["auth_level"] = int(updates["auth_level"])
    document.update(updates)
    users[parsed_id] = document
    return serialize_user(document)


@router.delete("/{user_id}")
async def delete_user(user_id: str) -> dict[str, str]:
    users = get_users_collection()
    parsed_id = parse_user_id(user_id)
    if parsed_id not in users:
        raise HTTPException(status_code=404, detail="user not found")
    del users[parsed_id]
    return {"status": "deleted", "id": user_id}
