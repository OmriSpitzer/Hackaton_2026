from urllib.parse import quote_plus

from motor.motor_asyncio import AsyncIOMotorClient

from config import CONFIG

_client: AsyncIOMotorClient | None = None

def build_database_url() -> str:
    mongo_user = quote_plus(CONFIG["mongo_user"])
    mongo_password = quote_plus(CONFIG["mongo_password"])
    mongo_host = CONFIG["mongo_host"]
    mongo_port = CONFIG["mongo_port"]
    return (
        f"mongodb://{mongo_user}:{mongo_password}@{mongo_host}:{mongo_port}/"
        "?authSource=admin&directConnection=true"
    )

async def open_database_connection() -> AsyncIOMotorClient:
    global _client
    url = build_database_url()
    _client = AsyncIOMotorClient(url)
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
