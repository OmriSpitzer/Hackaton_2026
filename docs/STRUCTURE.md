# System structure

Hackaton_2026 is a flood-notification system for officials in Israel. Police, municipalities, Pikud HaOref, and similar bodies use `app` to receive flood notifications and to submit notifications to `spyder_web`.

This file is the system shape for version **1.0.0**. `docs/VERSION.md` records the current version. Work now is version **0.1**. `docs/AGENTS.md` sets agent boundaries. Each project README, when it exists, holds run steps for that project.

## Current scope

Version 1.0.0 is an official notification loop:

1. An official in `app` submits a flood notification to `spyder_web`.
2. `spyder_web` stores that notification and delivers it.
3. Officials in `app` receive the notification.

`app` is the official client. `spyder_web` is the notification microservice. Public civilian alerts, maps, SMS, sirens, and field operations stay outside version 1.0.0.

## Components

```mermaid
flowchart LR
    OFF[Officials<br/>police, cities, Pikud HaOref] --> APP[app<br/>official client]
    APP -->|submit notification| SW[spyder_web<br/>notification microservice]
    SW -->|deliver notification| APP
    SW --> DB[(spyder_web/db)]
```

| Component | Folder | Responsibility |
| --- | --- | --- |
| Official client | `app/` | UI and client logic for officials. Submits notifications to `spyder_web` and displays notifications it receives. |
| Notification service | `spyder_web/` | Accepts notifications, stores them, and delivers them to clients. Entry file: `server.py`. |
| Docs | `docs/` | System structure and agent guidelines. |

`spyder_web` owns notification data and delivery. `app` talks only to `spyder_web`. Notification rules, storage, and fan-out stay in `spyder_web`.

## Notification flow

```mermaid
sequenceDiagram
    participant Official as Official in app
    participant App as app
    participant Service as spyder_web
    participant Store as spyder_web/db
    participant Recipients as Officials in app

    Official->>App: Compose flood notification
    App->>Service: Submit notification
    Service->>Store: Persist notification
    Service-->>App: Accept with notification id
    Service->>Recipients: Deliver notification
    Recipients->>Service: Fetch missed notifications after reconnect
```

Submit and deliver are separate steps. `spyder_web` accepts a notification only after it is stored. Delivery to connected clients is live. A client that was offline loads missed notifications from `spyder_web` when it reconnects.

## Responsibilities

### `app`

- Sign in the official and show the official workspace.
- Collect a flood notification from the official and send it to `spyder_web`.
- Keep a live connection to `spyder_web` and show incoming notifications.
- After reconnect, ask `spyder_web` for notifications the client missed.
- Keep client state in `app`. Call `spyder_web` for every notification read or write.

### `spyder_web`

- Expose the notification API from `server.py`.
- Put HTTP and realtime endpoints in `routes/`.
- Persist notifications in `db/` before accepting them.
- Deliver stored notifications to connected official clients.
- Return notification history so a client can catch up.
- Keep notification validation, targeting, storage, and delivery in this service.

## Target layout

```
README.md
docs/
  STRUCTURE.md
  VERSION.md
  AGENTS.md
spyder_web/
  README.md
  server.py
  requirements.txt
  Dockerfile
  compose.yaml
  .env.example
  routes/
  db/
app/
  README.md
```

Keep the project names `spyder_web`, `app`, and `docs`. Keep `spyder_web/server.py` as the notification service entry file.

## Service contract

`app` uses `spyder_web` through a small contract:

| Action | Direction | Result |
| --- | --- | --- |
| Submit notification | `app` → `spyder_web` | Service stores the notification and returns its `id` |
| Live delivery | `spyder_web` → `app` | Connected official clients receive the stored notification |
| Catch-up fetch | `app` → `spyder_web` | Client loads notifications missed while offline |

The live channel is a delivery path. The stored record in `spyder_web/db` is the source of truth. If a live message is missed, the client recovers it with the catch-up fetch.

## Design rules

- **One owner for notifications.** `spyder_web` stores, validates, and delivers notifications. `app` is the official client.
- **Persist, then deliver.** A notification is stored before `spyder_web` accepts it or sends it to clients.
- **Catch-up after reconnect.** Live delivery can drop while a client is offline. History from `spyder_web` restores the official view.
- **Idempotent submit.** A repeated submit of the same official action does not create a second notification.
- **Official identity.** `spyder_web` knows which official body submitted a notification and which officials may receive it.
- **Secrets stay out of the repo.** Credentials and environment values live outside git.
- **Current scope stays small.** Version 0.1 is `spyder_web` infrastructure. Version 1.0.0 is official submit and official receive. Later channels and public alerts are added only when that work starts.
