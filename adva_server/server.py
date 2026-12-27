from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db.connection import close_database_connection, load_database_settings, open_database_connection
from db.schemas import apply_database_schemas
from routes.health import router as health_router
from routes.notification import router as notification_router
from routes.user import router as user_router
from config import CONFIG

# Start of the server
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = load_database_settings()
    await open_database_connection(settings)
    await apply_database_schemas()
    yield
    await close_database_connection()

# Create the app
def create_app() -> FastAPI:
    # FastAPI app
    app = FastAPI(
        title=CONFIG["app_name"],
        version=CONFIG["app_version"],
        lifespan=lifespan,
    )

    # Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    app.include_router(health_router, prefix="/")
    app.include_router(notification_router, prefix="/notifications")
    app.include_router(user_router, prefix="/users")

    return app


app = create_app()
