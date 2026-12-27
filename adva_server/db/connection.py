from urllib.parse import quote_plus

from motor.motor_asyncio import AsyncIOMotorClient

from config import CONFIG

_client: AsyncIOMotorClient | None = None


def load_database_settings() -> dict:
    return CONFIG


def build_database_url(settings: dict) -> str:
    mongo_user = quote_plus(settings["mongo_user"])
    mongo_password = quote_plus(settings["mongo_password"])
    mongo_host = settings["mongo_host"]
    mongo_port = settings["mongo_port"]
    return (
        f"mongodb://{mongo_user}:{mongo_password}@{mongo_host}:{mongo_port}/"
        "?authSource=admin&directConnection=true"
    )


def create_database_engine(settings: dict) -> AsyncIOMotorClient:
    return AsyncIOMotorClient(build_database_url(settings))


async def open_database_connection(settings: dict) -> AsyncIOMotorClient:
    global _client
    _client = create_database_engine(settings)
    await check_database_connection()
    return _client


async def close_database_connection() -> None:
    global _client
    if _client is None:
        return
    _client.close()
    _client = None


async def check_database_connection() -> bool:
    if _client is None:
        return False
    await _client.admin.command("ping")
    return True


def get_database_client() -> AsyncIOMotorClient | None:
    return _client
