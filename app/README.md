# app

`app` is the official client for Hackaton_2026. Police, municipalities, Pikud HaOref, and similar bodies use this app to submit flood notifications to `spyder_web` and to receive the notifications that `spyder_web` delivers.

The client is a React project built with Vite. Tailwind styles the UI. An Express server serves the client and forwards notification traffic to `spyder_web`.

`spyder_web` owns notification storage, validation, and delivery. `app` keeps the official workspace, client state, and the screens the official uses.

Current repo work is version **0.1**. Official submit and official receive in `app` belong to version **1.0.0**.

## What the official uses

The official opens `app` in the browser, signs in, and works from one workspace. The workspace has two jobs: compose a flood notification, and read notifications that arrive for that official body.

```mermaid
flowchart LR
    OPEN[Open app] --> SIGNIN[Sign in]
    SIGNIN --> WORKSPACE[Official workspace]
    WORKSPACE --> COMPOSE[Compose notification]
    WORKSPACE --> INBOX[Read inbox]
    COMPOSE --> SUBMIT[Submit to spyder_web]
    INBOX --> BANNER[Incoming notification]
```

### Sign in

```mermaid
flowchart TB
    subgraph SignIn["Sign in"]
        direction TB
        TITLE["Flood notifications"]
        BODY["Official body: police, municipality, or Pikud HaOref"]
        NAME["Official name"]
        ACTION["Sign in"]
        TITLE --> BODY --> NAME --> ACTION
    end
    ACTION --> WORKSPACE["Official workspace"]
```

After sign-in, `app` shows the official workspace for that body.

### Official workspace

```mermaid
flowchart TB
    subgraph Workspace["Official workspace"]
        direction TB
        HEADER["Header: Flood notifications · official body · Sign out"]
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
- **Submit notification** sends that notification to `spyder_web` through the Express server.
- The inbox lists notifications for that official body. New notifications appear at the top as `spyder_web` delivers them.
- A live banner marks a notification that just arrived.
- If the client was offline, the inbox reloads missed notifications from `spyder_web` after reconnect.

### Incoming notification

```mermaid
flowchart LR
    LIVE["spyder_web delivers notification"] --> BANNER["Banner: New flood notification"]
    BANNER --> INBOX["Inbox shows the new item"]
    BANNER --> STAY["Official stays in the workspace"]
```

The official stays in the workspace. The banner and the inbox update together.

## Client flow

```mermaid
flowchart LR
    OFF[Official] --> UI[React UI<br/>Vite + Tailwind]
    UI --> EX[Express server]
    EX -->|submit / catch-up| SW[spyder_web]
    SW -->|live delivery| EX
    EX --> UI
```

```mermaid
sequenceDiagram
    participant Official
    participant UI as React UI
    participant Express
    participant Service as spyder_web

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
3. Express forwards the submit to `spyder_web`.
4. `spyder_web` stores the notification and delivers it to connected official clients.
5. Express passes the live notification to the React UI, and the inbox shows it.
6. After reconnect, Express asks `spyder_web` for notifications the client missed, and the inbox catches up.

`app` talks only to `spyder_web`. Notification rules, storage, and fan-out stay in `spyder_web`.

## Stack

- React builds the official screens: sign-in, workspace, and inbox.
- Vite runs the dev server and produces the production bundle.
- Tailwind CSS styles layout, spacing, and the official workspace.
- Express serves the client and forwards notification traffic to `spyder_web`.

## Layout

```
app/
  README.md
  package.json
  .env.example
  server.js
  vite.config.js
  tailwind.config.js
  postcss.config.js
  index.html
  src/
    main.jsx
    App.jsx
    index.css
    pages/
      SignIn.jsx
      Workspace.jsx
    components/
      NotificationForm.jsx
      NotificationInbox.jsx
      IncomingBanner.jsx
```

- `server.js` starts Express, serves the React client, and forwards notification calls to `spyder_web`.
- `vite.config.js` builds the React UI.
- `tailwind.config.js` and `src/index.css` hold Tailwind setup.
- `src/pages/` holds the sign-in screen and the official workspace.
- `src/components/` holds the compose form, the inbox, and the incoming banner.

## Run

Start `spyder_web` first so the client has a notification service at http://localhost:8000. See `spyder_web/README.md`.

From `app/`:

```powershell
copy .env.example .env
npm install
npm run dev
```

In development, Vite serves the React UI and Express forwards notification traffic to `spyder_web`.

The official client listens on http://localhost:3000.

Build and serve the production client with:

```powershell
npm run build
npm start
```

Express then serves the Vite build.

## Settings

Copy `.env.example` to `.env`. Do not commit `.env`.

| Variable | Meaning |
| --- | --- |
| `PORT` | Express port. Default `3000`. |
| `SPYDER_WEB_URL` | `spyder_web` base URL. Use `http://localhost:8000` on the host. |

## Service contract

| Action | Direction | Result |
| --- | --- | --- |
| Submit notification | `app` → `spyder_web` | Service stores the notification and returns its `id` |
| Live delivery | `spyder_web` → `app` | Connected official clients receive the stored notification |
| Catch-up fetch | `app` → `spyder_web` | Client loads notifications missed while offline |

The stored record in `spyder_web` is the source of truth. If a live message is missed, the client recovers it with the catch-up fetch.
