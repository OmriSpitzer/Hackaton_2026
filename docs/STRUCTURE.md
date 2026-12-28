# System structure

Adva is a flood intelligence system for חמ"ל operators in Israel. Operators sign in to `app` and work from one situation screen: a regional flood map and a causal risk graph. `adva_server` stores users and handles login.

This file is the system shape. `docs/VERSION.md` records the current version. `docs/AGENTS.md` sets agent boundaries. Each project README, when it exists, holds run steps for that project.

## Current scope

The חמ"ל dashboard shows:

1. A flood geomap of Israel with regional scores.
2. A causal risk graph for the selected region.

`app` is the official client. `adva_server` is the backend service for users and login. Public civilian alerts, SMS, sirens, and field operations stay outside the current scope.

## Components

```mermaid
flowchart LR
    OP["חמ#quot;ל operator"] --> APP[app<br/>official client]
    APP --> ADVA[adva_server<br/>backend service]
    ADVA --> DB[(adva_server/db)]
```

| Component | Folder | Responsibility |
| --- | --- | --- |
| Official client | `app/` | UI and client logic for חמ"ל operators. Sign-in, dashboard, map, and causal graph. |
| Backend service | `adva_server/` | Users, login, and health. Entry file: `server.py`. |
| Docs | `docs/` | System structure and agent guidelines. |

`adva_server` owns user data and authentication. `app` talks to `adva_server` for login and user records. Map regions, causal graph values, and legend data live in the `app` snapshot.

## Responsibilities

### `app`

- Sign in the חמ"ל operator and show the dashboard.
- Render the flood map and causal graph from local snapshot data.
- Keep client state in `app`. Call `adva_server` for login and user reads or writes.

### `adva_server`

- Expose health and user APIs from `server.py`.
- Put HTTP endpoints in `routes/`.
- Persist users in `db/`.
- Keep user validation, password hashing, and authentication in this service.

## Target layout

```
README.md
docs/
  STRUCTURE.md
  VERSION.md
  AGENTS.md
adva_server/
  README.md
  server.py
  requirements.txt
  Dockerfile
  compose.yaml
  .env
  routes/
  db/
app/
  README.md
```

Keep the project names `adva_server`, `app`, and `docs`. Keep `adva_server/server.py` as the backend service entry file.

## Service contract

`app` uses `adva_server` through a small contract:

| Action | Direction | Result |
| --- | --- | --- |
| Sign in | `app` → `adva_server` | Service checks username and password and returns the user |
| User records | `app` → `adva_server` | Service lists, creates, reads, updates, or deletes users |
| Health | `app` → `adva_server` | Service reports that it is up and ready |

## Design rules

- **One owner for users.** `adva_server` stores, validates, and authenticates users. `app` is the official client.
- **Operator identity.** `adva_server` returns `auth_level`. The dashboard accepts only חמ"ל operators (`auth_level` 0).
- **Secrets stay out of the repo.** Credentials and environment values live outside git.
- **Current scope stays small.** Version 0.1 is `adva_server` infrastructure. Later channels are added only when that work starts.
