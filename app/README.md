# app

`app` is the official client for Adva. Police, municipalities, Pikud HaOref, and similar bodies use this app to submit flood notifications to `adva_server` and to receive the notifications that `adva_server` delivers.

The client is a React project built with Vite. Tailwind styles the UI. An Express server serves the client and forwards notification traffic to `adva_server`.

`adva_server` owns notification storage, validation, and delivery. `app` keeps the official workspace, client state, and the screens the official uses.

Current repo work is version **0.2**. Official submit and official receive in `app` belong to version **1.0.0**.

## What the official uses

The official opens `app` in the browser, signs in, and works from one workspace. The workspace has two jobs: compose a flood notification, and read notifications that arrive for that official body.

```mermaid
flowchart LR
    OPEN[Open app] --> SIGNIN[Sign in]
    SIGNIN --> WORKSPACE[Official workspace]
    WORKSPACE --> COMPOSE[Compose notification]
    WORKSPACE --> INBOX[Read inbox]
    COMPOSE --> SUBMIT[Submit to adva_server]
    INBOX --> BANNER[Incoming notification]
```

### Sign in

```mermaid
flowchart TB
    subgraph SignIn["Sign in"]
        direction TB
        TITLE["Adva"]
        USERNAME["Username"]
        PASSWORD["Password"]
        ACTION["Sign in"]
        TITLE --> USERNAME --> PASSWORD --> ACTION
    end
    ACTION --> WORKSPACE["Official workspace"]
```

The official enters a username and password. Express checks those credentials with the login service, then `app` stores the signed-in user in local storage. On the next open, `app` reads local storage and shows the workspace when that user is still stored.

After sign-in, `app` shows the official workspace.

### Official workspace

```mermaid
flowchart TB
    subgraph Workspace["Official workspace"]
        direction TB
        HEADER["Header: Adva · username · Sign out"]
        subgraph Body["Workspace body"]
            direction LR
            subgraph Compose["New notification"]
                direction TB
                FIELDS["Title, area, severity, message"]
                SUBMIT["Submit notification"]
                FIELDS --> SUBMIT
            end
            subgraph Inbox["Inbox"]
                direction TB
                N1["Flash flood - Ayalon · Tel Aviv district · 18:02"]
                N2["Road closed - Route 4 · Sharon · 17:40"]
                N3["Water on coastal road · Haifa · 16:15"]
                N1 --> N2 --> N3
            end
        end
        HEADER --> Body
    end
```

- The compose panel collects a flood notification: title, area, severity, and message.
- **Submit notification** sends that notification to `adva_server` through the Express server.
- The inbox lists notifications for that official body. New notifications appear at the top as `adva_server` delivers them.
- A live banner marks a notification that just arrived.
- If the client was offline, the inbox reloads missed notifications from `adva_server` after reconnect.

### Incoming notification

```mermaid
flowchart LR
    LIVE["adva_server delivers notification"] --> BANNER["Banner: New flood notification"]
    BANNER --> INBOX["Inbox shows the new item"]
    BANNER --> STAY["Official stays in the workspace"]
```

The official stays in the workspace. The banner and the inbox update together.

## Client flow

```mermaid
flowchart LR
    OFF[Official] --> UI[React UI<br/>Vite + Tailwind]
    UI --> EX[Express server]
    EX -->|submit / catch-up| SW[adva_server]
    SW -->|live delivery| EX
    EX --> UI
```

```mermaid
sequenceDiagram
    participant Official
    participant UI as React UI
    participant Express
    participant Service as adva_server

    Official->>UI: Sign in and open workspace
    Official->>UI: Submit flood notification
    UI->>Express: Send notification
    Express->>Service: Submit notification
    Service-->>Express: Accept with notification id
    Service->>Express: Deliver stored notification
    Express->>UI: Show incoming notification
    UI->>Official: Update inbox and banner
    Express->>Service: Catch-up fetch after reconnect
    Service-->>Express: Missed notifications
    Express->>UI: Restore inbox
```

1. The official signs in and opens the workspace.
2. The official submits a flood notification from the compose panel.
3. Express forwards the submit to `adva_server`.
4. `adva_server` stores the notification and delivers it to connected official clients.
5. Express passes the live notification to the React UI, and the inbox shows it.
6. After reconnect, Express asks `adva_server` for notifications the client missed, and the inbox catches up.

`app` talks only to `adva_server`. Notification rules, storage, and fan-out stay in `adva_server`.

## Stack

- React builds the official screens: sign-in, workspace, and inbox.
- Vite runs the dev server and produces the production bundle.
- Tailwind CSS styles layout, spacing, and the official workspace.
- Express serves the client and forwards notification traffic to `adva_server`.

## Layout

```
app/
  README.md
  Dockerfile
  compose.yaml
  package.json
  .env
  .dockerignore
  config.js
  vite.config.js
  tailwind.config.js
  postcss.config.js
  index.html
  server/
    server.js
    middleware/
      cors.js
      errors.js
    routes/
      api.js
      health.js
      login.js
      notification.js
      user.js
    services/
      advaServer.js
  src/
    main.jsx
    App.jsx
    api.js
    index.css
    contexts/
      AppProviders.jsx
      UserContext.jsx
      UiContext.jsx
      LoadContext.jsx
      ErrorContext.jsx
    pages/
      SignIn.jsx
      Workspace.jsx
    components/
      NotificationForm.jsx
      NotificationInbox.jsx
      IncomingBanner.jsx
```

- `Dockerfile` builds the official client image.
- `compose.yaml` runs the official client.
- `config.js` holds app settings from the environment.
- `server/` is the Express application package. `server/server.js` starts Express, loads middleware, mounts routes, and serves the React client.
- `server/middleware/` holds cross-cutting HTTP behavior such as CORS and error handling.
- `server/routes/` holds the client-facing HTTP endpoints. `api.js` holds the shared request functions. `login.js` accepts username and password. A route reads the request, calls one service, and returns the response.
- `server/services/` forwards login, notification, and user calls to `adva_server`.
- `vite.config.js` builds the React UI.
- `tailwind.config.js` and `src/index.css` hold Tailwind setup.
- `src/api.js` holds the client request functions for login and notifications.
- `src/contexts/` holds `UserContext`, `UiContext`, `LoadContext`, and `ErrorContext`. `UserContext` stores the signed-in user in local storage and restores that user when the app opens.
- `src/pages/` holds the sign-in screen and the official workspace.
- `src/components/` holds the compose form, the inbox, and the incoming banner.

## Run

Start `adva_server` first so the client has a notification service at http://localhost:8000. See `adva_server/README.md`.

## Run with Docker Compose

From `app/`:

```powershell
docker compose up --build
```

The official client listens on http://localhost:3000.

Compose loads `APP_NAME`, `APP_VERSION`, `PORT`, `NODE_ENV`, and `ADVA_SERVER_URL` from `.env`. When the client runs in Compose, set `ADVA_SERVER_URL=http://host.docker.internal:8000` so the container can reach `adva_server` on the host.

Stop with:

```powershell
docker compose down
```

## Run locally

From `app/`:

```powershell
npm install
npm run dev
```

In development, Vite serves the React UI and Express forwards notification traffic to `adva_server`.

The official client listens on http://localhost:3000.

Build and serve the production client with:

```powershell
npm run build
npm start
```

Express then serves the Vite build.

## Settings

Put settings in `.env`. Do not commit `.env`.

| Variable | Meaning |
| --- | --- |
| `APP_NAME` | Client name. Default `app`. |
| `APP_VERSION` | Client version. Default `0.2`. |
| `PORT` | Express port. Default `3000`. |
| `ADVA_SERVER_URL` | `adva_server` base URL. Use `http://localhost:8000` on the host. Use `http://host.docker.internal:8000` in Compose. |

## Service contract

| Action | Direction | Result |
| --- | --- | --- |
| Submit notification | `app` → `adva_server` | Service stores the notification and returns its `id` |
| Live delivery | `adva_server` → `app` | Connected official clients receive the stored notification |
| Catch-up fetch | `app` → `adva_server` | Client loads notifications missed while offline |

The stored record in `adva_server` is the source of truth. If a live message is missed, the client recovers it with the catch-up fetch.
