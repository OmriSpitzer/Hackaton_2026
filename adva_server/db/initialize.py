from datetime import datetime, timezone

from config import CONFIG
from db.connection import get_database_client
from db.schemas import apply_database_schemas
from db.schemas.user import USER_COLLECTION, AuthLevel, hash_user_password

# Users created on first start. Passwords are for local and demo use only.
SEED_USERS = [
    {"username": "hamal", "password": "123", "auth_level": AuthLevel.ADMIN},
    {"username": "naharia_police", "password": "123", "auth_level": AuthLevel.USER},
    {"username": "pikud_haoref", "password": "123", "auth_level": AuthLevel.USER},
]


def get_users_collection():
    client = get_database_client()
    if client is None:
        raise RuntimeError("database unavailable")
    return client[CONFIG["mongo_db"]][USER_COLLECTION]


async def seed_users() -> None:
    users = get_users_collection()
    for seed in SEED_USERS:
        await users.update_one(
            {"username": seed["username"]},
            {
                "$setOnInsert": {
                    "password": hash_user_password(seed["password"]),
                    "auth_level": int(seed["auth_level"]),
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            },
            upsert=True,
        )


async def initialize_database() -> None:
    await apply_database_schemas()
    await seed_users()
