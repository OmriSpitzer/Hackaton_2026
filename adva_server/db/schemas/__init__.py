from config import CONFIG
from db.connection import get_database_client
from db.schemas.user import apply_user_schema


async def apply_database_schemas() -> None:
    client = get_database_client()
    if client is None:
        raise RuntimeError("database unavailable")
    database = client[CONFIG["mongo_db"]]
    await apply_user_schema(database)
