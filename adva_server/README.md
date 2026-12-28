# adva_server

`adva_server` is the backend service for Adva. `app` is the official client that uses this service.

Current work is version **0.1**: FastAPI, Docker, Compose, static `DB_CONFIG = {}`, and `_graph` loaded from ripple on startup.

## Layout

Overall folders:

```
Adva/
  docs/
  app/
  adva_server/
```

`adva_server` folders and runtime files:

```
adva_server/
  README.md
  Dockerfile
  compose.yaml
  requirements.txt
  .env
  .dockerignore
  config.py
  server.py
  routes/
    health.py
    user.py
    ripple.py
```

- `Dockerfile` builds the API image.
- `compose.yaml` runs the API.
- `config.py` holds app settings from the environment.
- `server.py` creates the app, loads middleware, mounts routes, and fills `_graph` from ripple in the lifespan.
- `routes/` holds RESTful HTTP endpoints. A route reads the request, calls one service, and returns the response.
- User records store `username`, a hashed `password`, and `auth_level` (`0` admin, `1` user). Sign-in uses username and password.

```mermaid
flowchart LR
    CLIENT[app] --> ROUTES[routes]
    ROUTES --> GRAPH[_graph]
    ROUTES --> DB[DB_CONFIG]
```

## REST API

Resources use plural nouns, HTTP methods, and resource ids in the path.

| Method | Path | Result |
| --- | --- | --- |
| `GET` | `/health` | Service is up |
| `GET` | `/health/ready` | Service is ready |
| `POST` | `/users` | Create a user |
| `POST` | `/users/login` | Sign in with username and password |
| `GET` | `/users` | List users |
| `GET` | `/users/{user_id}` | Get one user |
| `PUT` | `/users/{user_id}` | Update a user |
| `DELETE` | `/users/{user_id}` | Delete a user |
| `GET` | `/ripple` | Graph, drop, and flood overlay |
| `GET` | `/ripple/graph` | `_graph` loaded from ripple |
| `GET` | `/docs` | OpenAPI UI |

`POST` creates a resource and returns `201` with the new id. `GET` returns `200`. `PUT` updates the resource named in the path. `DELETE` removes that resource. A missing id returns `404`. Invalid input returns `400`.

## Run with Docker Compose

From `adva_server/`:

```powershell
docker compose up --build
```

The API listens on http://localhost:8000.

Stop with:

```powershell
docker compose down
```

## Run locally

From `adva_server/`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn server:app --reload --host 0.0.0.0 --port 8000
```

Start ripple first so lifespan can load `_graph` from `GET /api/graph`.

## Database settings

The database is the static in-memory `DB_CONFIG = {}` in `server.py`. Users and ripple payloads live in that dict for the life of the process.

Put settings in `.env`. Do not commit `.env`.

| Variable | Meaning |
| --- | --- |
| `ADVA_SERVER_NAME` | Service name. Default `adva_server`. |
| `ADVA_SERVER_VERSION` | Service version. Default `0.1`. |
| `RIPPLE_BASE_URL` | Ripple service URL. Default `http://127.0.0.1:8765`. |

Startup seeds `DB_CONFIG` and loads `_graph` from ripple in the lifespan. Seeding is idempotent, so restarts of the same process do not duplicate users.

## Seed users

On first start the service creates three users if they do not already exist. Passwords are for local and demo use only.

| Username | Password | `auth_level` |
| --- | --- | --- |
| `hamal` | `123` | `0` (admin / חמ"ל) |
| `naharia_police` | `123` | `1` (user) |
| `pikud_haoref` | `123` | `1` (user) |
