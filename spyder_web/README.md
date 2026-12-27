# spyder_web

`spyder_web` is the notification microservice for Hackaton_2026. `app` is the official client that uses this service.

Current work is version **0.1**: FastAPI in `server.py`, Docker, Compose, and database connections. Notification submit and delivery belong to version 1.0.0.

## Layout

```
spyder_web/
  README.md
  server.py
  requirements.txt
  Dockerfile
  compose.yaml
  .env.example
  routes/
    health.py
  db/
    config.py
    connection.py
```

- `server.py` creates the FastAPI app and opens the database connection on startup.
- `routes/` holds HTTP endpoints.
- `db/config.py` loads connection settings from the environment.
- `db/connection.py` opens, checks, and closes the database pool.

## Run with Docker Compose

From `spyder_web/`:

```powershell
copy .env.example .env
docker compose up --build
```

The API listens on http://localhost:8000.

Stop with:

```powershell
docker compose down
```

## Run locally

Start PostgreSQL first, then from `spyder_web/`:

```powershell
copy .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn server:app --reload --host 0.0.0.0 --port 8000
```

Set `POSTGRES_HOST=localhost` and `POSTGRES_PORT=5433` in `.env` when the API runs on the host and PostgreSQL runs in Compose. Compose publishes PostgreSQL on host port 5433 so it does not collide with a local PostgreSQL on 5432.

## Endpoints

| Method | Path | Result |
| --- | --- | --- |
| `GET` | `/health` | Service is up |
| `GET` | `/health/db` | Database connection works |
| `GET` | `/docs` | OpenAPI UI |

## Database settings

Copy `.env.example` to `.env`. Do not commit `.env`.

| Variable | Meaning |
| --- | --- |
| `POSTGRES_HOST` | Database host. Use `db` in Compose and `localhost` on the host. |
| `POSTGRES_PORT` | Database port |
| `POSTGRES_USER` | Database user |
| `POSTGRES_PASSWORD` | Database password |
| `POSTGRES_DB` | Database name |
| `DB_POOL_SIZE` | Connection pool size |
| `DB_MAX_OVERFLOW` | Extra connections above the pool |
| `DB_POOL_RECYCLE_SECONDS` | Recycle pooled connections after this many seconds |

Version 0.1 opens and checks the connection. Tables and notification storage come later.
