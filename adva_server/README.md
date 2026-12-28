# adva_server

`adva_server` is the notification microservice for Adva. `app` is the official client that uses this service.

Current work is version **0.1**: FastAPI, Docker, Compose, MongoDB Atlas local, and database connections. Notification submit and delivery belong to version 1.0.0.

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
  server/
    server.py
    dependencies.py
    middleware/
      cors.py
      errors.py
    routes/
      health.py
      notification.py
      user.py
    schemas/
      notification.py
      user.py
    services/
      notification.py
      user.py
  db/
    connection.py
    schemas/
      user.py
```

- `Dockerfile` builds the API image.
- `compose.yaml` runs the API, MongoDB Atlas local, and Mongo Express.
- `config.py` holds app and MongoDB connection settings from the environment.
- `server/` is the FastAPI application package. `server/server.py` creates the app, loads middleware, mounts routes, and opens the MongoDB connection on startup.
- `server/middleware/` holds cross-cutting HTTP behavior such as CORS and error handling.
- `server/dependencies.py` holds shared request dependencies, including the database client.
- `server/routes/` holds RESTful HTTP endpoints. A route reads the request, calls one service, and returns the response.
- `server/schemas/` holds request and response models for users and notifications.
- `server/services/` holds notification and user logic. A service validates the action, applies the rule, and calls `db/`.
- `db/connection.py` loads those settings, then opens, checks, and closes the MongoDB client.
- `db/schemas/` holds the MongoDB collection schemas. The User schema stores `username`, a hashed `password`, and `auth_level` (`0` admin, `1` user). Sign-in uses username and password.

```mermaid
flowchart LR
    CLIENT[app] --> MW[server/middleware]
    MW --> ROUTES[server/routes]
    ROUTES --> SCHEMAS[server/schemas]
    ROUTES --> SERVICES[server/services]
    SERVICES --> DB[db]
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
| `POST` | `/notifications` | Create a notification |
| `GET` | `/notifications` | List notifications |
| `GET` | `/notifications/{notification_id}` | Get one notification |
| `PUT` | `/notifications/{notification_id}` | Update a notification |
| `DELETE` | `/notifications/{notification_id}` | Delete a notification |
| `GET` | `/docs` | OpenAPI UI |

`POST` creates a resource and returns `201` with the new id. `GET` returns `200`. `PUT` updates the resource named in the path. `DELETE` removes that resource. A missing id returns `404`. Invalid input returns `400`.

## Run with Docker Compose

From `adva_server/`:

```powershell
docker compose up --build
```

The API listens on http://localhost:8000.

MongoDB Atlas local is published on host port 27018.

Mongo Express, the MongoDB viewer, is at http://localhost:8081.

Stop with:

```powershell
docker compose down
```

## Run locally

Start the Compose MongoDB Atlas service first, then from `adva_server/`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn server.server:app --reload --host 0.0.0.0 --port 8000
```

Set `MONGO_HOST=localhost` and `MONGO_PORT=27018` in `.env` when the API runs on the host and Atlas runs in Compose. Compose publishes Atlas on host port 27018 so it does not collide with a local MongoDB on 27017.

## Database settings

Put settings in `.env`. Do not commit `.env`.

| Variable | Meaning |
| --- | --- |
| `ADVA_SERVER_NAME` | Service name. Default `adva_server`. |
| `ADVA_SERVER_VERSION` | Service version. Default `0.1`. |
| `MONGO_HOST` | MongoDB host. Use `mongodb` in Compose and `localhost` on the host. |
| `MONGO_PORT` | MongoDB port |
| `MONGO_USER` | MongoDB user |
| `MONGO_PASSWORD` | MongoDB password |
| `MONGO_DB` | MongoDB database name |

Startup opens the connection and runs `initialize_database` in `db/initialize.py`, which applies the User collection schema and seeds the demo users. Seeding is idempotent, so restarts do not duplicate users. Notification storage comes later.

## Seed users

On first start the service creates three users if they do not already exist. Passwords are for local and demo use only.

| Username | Password | `auth_level` |
| --- | --- | --- |
| `hamal` | `123` | `0` (admin / חמ"ל) |
| `naharia_police` | `123` | `1` (user) |
| `pikud_haoref` | `123` | `1` (user) |
