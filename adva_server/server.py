from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from config import CONFIG

DB_CONFIG = {}
_graph = {}

from routes.health import router as health_router
from routes.ripple import load_ripple_startup_data, request_ripple, router as ripple_router
from routes.user import AuthLevel, hash_user_password, router as user_router

# Users created on first start. Passwords are for local and demo use only.
SEED_USERS = [
    {"username": "hamal", "password": "123", "auth_level": AuthLevel.ADMIN},
    {"username": "naharia_police", "password": "123", "auth_level": AuthLevel.USER},
    {"username": "pikud_haoref", "password": "123", "auth_level": AuthLevel.USER},
]


def seed_users() -> None:
    users = DB_CONFIG.setdefault("users", {})
    existing_usernames = {
        document.get("username")
        for document in users.values()
        if isinstance(document, dict)
    }
    next_id = 1
    if users:
        next_id = max(int(user_id) for user_id in users if str(user_id).isdigit()) + 1
    for seed in SEED_USERS:
        if seed["username"] in existing_usernames:
            continue
        user_id = str(next_id)
        users[user_id] = {
            "id": user_id,
            "username": seed["username"],
            "password": hash_user_password(seed["password"]),
            "auth_level": int(seed["auth_level"]),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        next_id += 1


# Start of the server
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Connect to the database
    DB_CONFIG.clear()

    # Initialize the database
    DB_CONFIG.setdefault("users", {})
    DB_CONFIG.setdefault("ripple", {})
    seed_users()

    # Load the ripple startup data
    try:
        fetched_graph = await request_ripple("GET", "/api/graph")
        if isinstance(fetched_graph, dict):
            _graph.clear()
            _graph.update(fetched_graph)
            _app.state.graph = _graph
    except HTTPException as error:
        print(f"ripple graph load skipped: {error.detail}")
    await load_ripple_startup_data()
    yield

    DB_CONFIG.clear()
    _graph.clear()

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

    app.state.graph = _graph
    return app


app = create_app()
