# app

**Adva flood intelligence client** — version `0.3.0`. A חמ"ל operator signs in and works from one live situation screen: regional flood map, causal risk graph, and operations chat.

<p>
  <img alt="React 19" src="https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black" />
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5.7-3178C6?style=for-the-badge&logo=typescript&logoColor=white" />
  <img alt="Vite 6" src="https://img.shields.io/badge/Vite-6-646CFF?style=for-the-badge&logo=vite&logoColor=white" />
  <img alt="Tailwind CSS 3" src="https://img.shields.io/badge/Tailwind_CSS-3.4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white" />
  <img alt="Leaflet" src="https://img.shields.io/badge/Leaflet-1.9-199900?style=for-the-badge&logo=leaflet&logoColor=white" />
  <img alt="Express 4" src="https://img.shields.io/badge/Express-4.21-000000?style=for-the-badge&logo=express&logoColor=white" />
  <img alt="Node.js 22" src="https://img.shields.io/badge/Node.js-22-339933?style=for-the-badge&logo=nodedotjs&logoColor=white" />
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" />
</p>

`app` is a React + TypeScript SPA with an Express BFF. The SPA owns the חמ"ל workspace, client state, and screens. Express serves the client and proxies login, user, and notification traffic to [`adva_server`](../adva_server/README.md). `adva_server` owns persistence, validation, and delivery.

The UI is Hebrew, RTL (`lang="he"` `dir="rtl"`), and styled as a dark operations console.

## Contents

- [Architecture](#architecture)
- [Access](#access)
- [Dashboard](#dashboard)
- [Data](#data)
- [HTTP API](#http-api)
- [Layout](#layout)
- [Prerequisites](#prerequisites)
- [Run with Docker Compose](#run-with-docker-compose)
- [Run locally](#run-locally)
- [Scripts](#scripts)
- [Configuration](#configuration)

## Architecture

```mermaid
flowchart LR
    OP["חמ#quot;ל operator"] --> SPA["React SPA"]
    SPA --> BFF["Express BFF"]
    BFF --> ADVA["adva_server"]
    ADVA --> DB[("MongoDB")]
    SPA --> SNAP["src/data/snapshot.ts"]
    SPA --> OSM["OpenStreetMap tiles"]
```

| Layer | Role |
| --- | --- |
| React SPA | Sign-in, dashboard, contexts, typed API client |
| Express BFF | Static/Vite hosting, CORS, JSON, health, reverse proxy |
| `adva_server` | Users, login, notifications |
| Snapshot | Map regions, causal graph, legend, chat chrome |

Request path on the server:

```mermaid
flowchart LR
    HTTP["HTTP"] --> CORS["middleware/cors"]
    CORS --> ROUTES["routes"]
    ROUTES --> SVC["services/advaServer"]
    SVC --> ADVA["adva_server"]
```

In development, Express mounts Vite in middleware mode. In production (`NODE_ENV=production` or `--production`), Express serves `dist/` and falls back to `index.html` for SPA routes.

Pages and the heavy panels (`FloodMap`, `CausalGraph`) load with `React.lazy` and `Suspense`.

## Access

The dashboard is for חמ"ל operators only.

`adva_server` returns `auth_level` on login (`0` admin, `1` user). `UserContext` accepts only `auth_level === 0`. Other accounts are rejected at sign-in. A stored session in `localStorage` (`adva-user`) is re-checked on reload; a non-חמ"ל record is discarded.

Demo operator from `adva_server` seed data: username `hamal`, password `123`.

## Dashboard

```mermaid
flowchart LR
    OPEN["Open app"] --> SIGNIN["Sign in (auth_level 0)"]
    SIGNIN --> HAMAL["חמ#quot;ל dashboard"]
    HAMAL --> MAP["Flood geomap"]
    HAMAL --> GRAPH["Causal risk graph"]
    HAMAL --> CHAT["צ'אט החמ#quot;ל"]
```

Three columns on large screens: map, causal graph, chat.

- **Top bar:** ADVA mark, title חמ"ל שיטפונות, live clock and date (`DD/MM/YYYY`), sign out.
- **Flood geomap:** Leaflet map of Israel on OpenStreetMap tiles. Region markers carry name and score (צפון, חיפה, מ.א. חפר, מרכז, ירושלים ויהודה ושומרון, באר שבע, ערבה תיכונה, אילת). City dots are non-interactive. Click a region to select it. A 0.0 sector stays clear; any higher score fills the sector with a darker threat color. The risk legend sits above the map: שגרה, מעקב, היכון, התרעה, חירום, סכנת חיים.
- **Causal graph:** ערבה תיכונה factors leading to הצפה, with per-factor percentages, overall score, event count, and people-at-risk. Click a node to expand it and shrink the others; the expanded node shows suggested contacts and actions. Those lists are empty until data is added. A ✓ control marks a node as handled in local UI state.
- **צ'אט החמ"ל:** notification feed, filter control, quick prompts, and a reply box. Send appends the message locally and `POST`s it to `/notifications`.

When the notification list is empty, graph event/people counters render as zero. Snapshot scores and graph values appear once at least one notification is loaded. Map sector scores come from the snapshot.

## Data

| Surface | Source |
| --- | --- |
| Login | `POST /login` → `adva_server` `POST /users/login` |
| Chat load | `GET /notifications` |
| Chat send | `POST /notifications` (`message`, `area`, `submitted_by`) |
| Map regions, cities, legend | `src/data/snapshot.ts` |
| Causal graph, scores, counters | `src/data/snapshot.ts` |
| Chat filter labels, prompts, footer | `src/data/snapshot.ts` |

`src/api.ts` is the typed browser client. Severity from notifications maps to chat risk levels: `Low` → `low`, `Medium` → `mid`, `High` → `high`, `Critical` → `danger`.

Client state lives in four contexts, composed by `AppProviders`:

| Context | Responsibility |
| --- | --- |
| `UserContext` | Signed-in operator, sign-in / sign-out, `localStorage` restore |
| `LoadContext` | Named loading flags (`signIn`, `chat`) |
| `ErrorContext` | Sign-in and request error text |
| `UiContext` | Incoming notification banner state |

## HTTP API

Express listens on port `3000` by default. Routes forward to `adva_server` and return that service's status and body.

| Method | Path | Result |
| --- | --- | --- |
| `GET` | `/health` | App is up (`status`, `service`, `version`) |
| `GET` | `/health/ready` | App can reach `adva_server` |
| `POST` | `/login` | Sign in with username and password |
| `GET` | `/users` | List users |
| `POST` | `/users` | Create a user |
| `GET` | `/users/:userId` | Get one user |
| `PUT` | `/users/:userId` | Update a user |
| `DELETE` | `/users/:userId` | Delete a user |
| `GET` | `/notifications` | List notifications |
| `POST` | `/notifications` | Create a notification |
| `GET` | `/notifications/:notificationId` | Get one notification |
| `PUT` | `/notifications/:notificationId` | Update a notification |
| `DELETE` | `/notifications/:notificationId` | Delete a notification |

Errors return JSON `{ "detail": "..." }`. Unknown API paths return `404`.

## Layout

```
app/
  README.md
  Dockerfile
  compose.yaml
  package.json
  tsconfig.json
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
    main.tsx
    App.tsx
    api.ts
    index.css
    vite-env.d.ts
    contexts/
      AppProviders.tsx
      UserContext.tsx
      UiContext.tsx
      LoadContext.tsx
      ErrorContext.tsx
    data/
      snapshot.ts
    utils/
      riskColors.ts
    pages/
      SignIn.tsx
      HamalDashboard.tsx
    components/
      PanelFallback.tsx
      HamalTopBar.tsx
      RiskLegend.tsx
      HamalChat.tsx
      ChatMessage.tsx
      CausalGraph.tsx
      RiskNode.tsx
      FloodMap.tsx
      MapRegion.tsx
```

- `config.js` loads `.env` and exports runtime settings.
- `server/server.js` starts Express, mounts middleware and routes, then attaches Vite or `dist/`.
- `server/services/advaServer.js` is the outbound HTTP client for `adva_server`.
- `src/pages/` holds the sign-in screen and the dashboard.
- `src/components/` holds dashboard building blocks. `FloodMap` renders Leaflet markers; `MapRegion` is the earlier overlay marker component.
- `tsconfig.json` type-checks `src/` in strict mode. The Express server stays JavaScript.

## Prerequisites

- Node.js 22
- npm
- Docker and Docker Compose (optional)
- `adva_server` reachable at `ADVA_SERVER_URL` (default `http://localhost:8000`)

Start `adva_server` first. See [`adva_server/README.md`](../adva_server/README.md).

## Run with Docker Compose

From `app/`:

```powershell
docker compose up --build
```

The client listens on [http://localhost:3000](http://localhost:3000).

Compose builds a multi-stage image (`node:22-alpine`), runs as `USER node`, and health-checks `GET /health`. Inside the container, `ADVA_SERVER_URL` is `http://host.docker.internal:8000` so the BFF can reach `adva_server` on the host.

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

Express starts on [http://localhost:3000](http://localhost:3000), mounts Vite, and proxies API traffic to `adva_server`.

Type-check, build, and serve the production bundle:

```powershell
npm run typecheck
npm run build
npm start
```

## Scripts

| Script | Command | Purpose |
| --- | --- | --- |
| `dev` | `node server/server.js` | Dev server: Express + Vite middleware |
| `build` | `vite build` | Production client bundle in `dist/` |
| `typecheck` | `tsc --noEmit` | Strict TypeScript check of `src/` |
| `start` | `node server/server.js --production` | Serve the built client |
| `preview` | `vite preview` | Preview the Vite build |

## Configuration

Put settings in `.env`. Keep `.env` out of version control.

| Variable | Meaning |
| --- | --- |
| `APP_NAME` | Client name. Default `app`. |
| `APP_VERSION` | Client version. Default `0.3`. |
| `PORT` | Express port. Default `3000`. |
| `NODE_ENV` | `development` or `production`. `--production` also forces production mode. |
| `ADVA_SERVER_URL` | `adva_server` base URL. Use `http://localhost:8000` on the host. Use `http://host.docker.internal:8000` in Compose. |
