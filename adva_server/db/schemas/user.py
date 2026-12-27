from enum import IntEnum
import hashlib
import hmac
import os


class AuthLevel(IntEnum):
    ADMIN = 0
    USER = 1


USER_COLLECTION = "users"

USER_JSON_SCHEMA = {
    "bsonType": "object",
    "required": ["username", "password", "auth_level", "created_at"],
    "properties": {
        "_id": {"bsonType": "objectId"},
        "username": {"bsonType": "string", "minLength": 1},
        "password": {"bsonType": "string", "minLength": 1},
        "auth_level": {"bsonType": "int", "enum": [0, 1]},
        "created_at": {"bsonType": "string", "minLength": 1},
    },
    "additionalProperties": False,
}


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


async def apply_user_schema(database) -> None:
    collection_names = await database.list_collection_names()
    validator = {"$jsonSchema": USER_JSON_SCHEMA}
    if USER_COLLECTION not in collection_names:
        await database.create_collection(
            USER_COLLECTION,
            validator=validator,
            validationLevel="strict",
            validationAction="error",
        )
    else:
        await database.command(
            {
                "collMod": USER_COLLECTION,
                "validator": validator,
                "validationLevel": "strict",
                "validationAction": "error",
            }
        )
    await database[USER_COLLECTION].create_index("username", unique=True, sparse=True)
