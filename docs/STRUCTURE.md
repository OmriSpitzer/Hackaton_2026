# System structure

Adva is a flood-notification system for officials in Israel. Police, municipalities, Pikud HaOref, and similar bodies use `app` to receive flood notifications and to submit notifications to `adva_server`.

This file is the system shape for version **1.0.0**. `docs/VERSION.md` records the current version. Work now is version **0.1**. `docs/AGENTS.md` sets agent boundaries. Each project README, when it exists, holds run steps for that project.

## Current scope

Version 1.0.0 is an official notification loop:

1. An official in `app` submits a flood notification to `adva_server`.
2. `adva_server` stores that notification and delivers it.
3. Officials in `app` receive the notification.

`app` is the official client. `adva_server` is the notification microservice. Public civilian alerts, maps, SMS, sirens, and field operations stay outside version 1.0.0.

## Components

```mermaid
flowchart LR
    OFF[Officials<br/>police, cities, Pikud HaOref] --> APP[app<br/>official client]
    APP -->|submit notification| SW[adva_server<br/>notification microservice]
    SW -->|deliver notification| APP
    SW --> DB[(adva_server/db)]
```

| Component | Folder | Responsibility |
| --- | --- | --- |
| Official client | `app/` | UI and client logic for officials. Submits notifications to `adva_server` and displays notifications it receives. |
| Notification service | `adva_server/` | Accepts notifications, stores them, and delivers them to clients. Entry file: `server.py`. |
| Docs | `docs/` | System structure and agent guidelines. |

`adva_server` owns notification data and delivery. `app` talks only to `adva_server`. Notification rules, storage, and fan-out stay in `adva_server`.

## Notification flow

```mermaid
sequenceDiagram
    participant Official as Official in app
    participant App as app
    participant Service as adva_server
    participant Store as adva_server/db
    participant Recipients as Officials in app

    Official->>App: Compose flood notification
    App->>Service: Submit notification
    Service->>Store: Persist notification
    Service-->>App: Accept with notification id
    Service->>Recipients: Deliver notification
    Recipients->>Service: Fetch missed notifications after reconnect
```

Submit and deliver are separate steps. `adva_server` accepts a notification only after it is stored. Delivery to connected clients is live. A client that was offline loads missed notifications from `adva_server` when it reconnects.

## Responsibilities

### `app`

- Sign in the official and show the official workspace.
- Collect a flood notification from the official and send it to `adva_server`.
- Keep a live connection to `adva_server` and show incoming notifications.
- After reconnect, ask `adva_server` for notifications the client missed.
- Keep client state in `app`. Call `adva_server` for every notification read or write.

### `adva_server`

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

Keep the project names `adva_server`, `app`, and `docs`. Keep `adva_server/server.py` as the notification service entry file.

## Service contract

`app` uses `adva_server` through a small contract:

| Action | Direction | Result |
| --- | --- | --- |
| Submit notification | `app` → `adva_server` | Service stores the notification and returns its `id` |
| Live delivery | `adva_server` → `app` | Connected official clients receive the stored notification |
| Catch-up fetch | `app` → `adva_server` | Client loads notifications missed while offline |

The live channel is a delivery path. The stored record in `adva_server/db` is the source of truth. If a live message is missed, the client recovers it with the catch-up fetch.

## Design rules

- **One owner for notifications.** `adva_server` stores, validates, and delivers notifications. `app` is the official client.
- **Persist, then deliver.** A notification is stored before `adva_server` accepts it or sends it to clients.
- **Catch-up after reconnect.** Live delivery can drop while a client is offline. History from `adva_server` restores the official view.
- **Idempotent submit.** A repeated submit of the same official action does not create a second notification.
- **Official identity.** `adva_server` knows which official body submitted a notification and which officials may receive it.
- **Secrets stay out of the repo.** Credentials and environment values live outside git.
- **Current scope stays small.** Version 0.1 is `adva_server` infrastructure. Version 1.0.0 is official submit and official receive. Later channels and public alerts are added only when that work starts.
