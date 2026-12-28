from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db.connection import close_database_connection, open_database_connection
from db.initialize import initialize_database
from routes.health import router as health_router
from routes.ripple import load_ripple_startup_data, router as ripple_router
from routes.user import router as user_router
from config import CONFIG

# Start of the server
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Connect to the database
    await open_database_connection();

    # Initialize the database
    await initialize_database()

    # Load the ripple startup data
    await load_ripple_startup_data()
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
    app.include_router(health_router, prefix="")
    app.include_router(user_router, prefix="/users")
    app.include_router(ripple_router, prefix="/ripple")

    return app


app = create_app()
