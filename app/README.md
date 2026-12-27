# app

`app` is the official client for Adva. In version **0.3** it is the flood intelligence center (חמ"ל) dashboard. A חמ"ל operator signs in and works from one live situation screen that shows the regional flood geomap, the causal risk graph, and the operations chat.

The client is a React project built with Vite and written in TypeScript. Tailwind styles the UI. An Express server serves the client and forwards login and notification traffic to `adva_server`.

`adva_server` owns notification storage, validation, and delivery. `app` keeps the חמ"ל workspace, client state, and the screens the operator uses.

## Access

The dashboard is for חמ"ל operators only. `adva_server` returns `auth_level` on login (`0` admin, `1` user). Only `auth_level` 0 may open the dashboard; other חמ"לים (level 1) are rejected at sign-in, and a stored session is re-checked on reload.

## What the operator uses

```mermaid
flowchart LR
    OPEN[Open app] --> SIGNIN["Sign in (auth_level 0)"]
    SIGNIN --> HAMAL["חמ\"ל dashboard"]
    HAMAL --> MAP[Flood geomap]
    HAMAL --> GRAPH[Causal risk graph]
    HAMAL --> CHAT["צ'אט החמ\"ל"]
```

- **Top bar:** ADVA logo, title חמ"ל שיטפונות, the centered clock with date (DD/MM/YYYY), and sign out. The demo playback controls (הדגמה, השמעה, מהיר, התחל מחדש) are intentionally not present.
- **Risk legend:** שגרה, מעקב, היכון, התרעה, חירום, סכנת חיים. Shown above the map.
- **Flood geomap:** geographic map of Israel with region markers and risk scores (for example באר שבע, מ.א. חפר, ערבה תיכונה, אילת).
- **Causal graph:** ערבה תיכונה factors leading to הצפה, with per-factor percentages, the overall score, and event and people-at-risk counts. Clicking a rectangle expands that node, shrinks the others, and shows contacts and actions for that node. Those lists are empty until data is added.
- **צ'אט החמ"ל:** incoming updates with a filter, quick prompts, and a reply box.

## Data

- **Login:** Express `POST /login` forwards to `adva_server` `POST /users/login`.
- **Chat:** the dashboard loads `GET /notifications`. When notifications exist they fill the chat; otherwise it falls back to the snapshot in `src/data/snapshot.ts` so the demo scenario still renders.
- **Map, causal graph, risk score, and legend:** local snapshot data in `src/data/snapshot.ts`.

## Stack

- React builds the sign-in screen and the חמ"ל dashboard.
- TypeScript types the client, contexts, and API payloads.
- Vite runs the dev server, produces the production bundle, and code-splits the lazy panels.
- Tailwind CSS styles the dark RTL layout.
- Express serves the client and forwards login and notification traffic to `adva_server`.

Pages and the heavy panels (map, causal graph) load lazily with `React.lazy` and `Suspense`, and the dashboard is split into small components so each region can be checked on its own.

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

- `tsconfig.json` configures the TypeScript React client.
- `config.js` holds app settings from the environment.
- `server/` is the Express application package. `server/server.js` starts Express, loads middleware, mounts routes, and serves the React client.
- `server/middleware/` holds cross-cutting HTTP behavior such as CORS and error handling.
- `server/routes/` holds the client-facing HTTP endpoints. `login.js` accepts username and password.
- `server/services/` forwards login, notification, and user calls to `adva_server`.
- `src/api.ts` holds the typed client request functions for login and notifications.
- `src/contexts/` holds `UserContext`, `UiContext`, `LoadContext`, and `ErrorContext`. `UserContext` stores the signed-in operator in local storage and restores that operator (only `auth_level` 0) when the app opens.
- `src/data/snapshot.ts` holds the scenario data for the map, graph, legend, and chat fallback.
- `src/pages/` holds the sign-in screen and the חמ"ל dashboard.
- `src/components/` holds the dashboard building blocks.

## Run

Start `adva_server` first so the client has a notification service at http://localhost:8000. See `adva_server/README.md`.

## Run with Docker Compose

From `app/`:

```powershell
docker compose up --build
```

The client listens on http://localhost:3000.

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

In development, Vite serves the React UI and Express forwards traffic to `adva_server`.

The client listens on http://localhost:3000.

Check types and build the production client with:

```powershell
npm run typecheck
npm run build
npm start
```

Express then serves the Vite build.

## Settings

Put settings in `.env`. Do not commit `.env`.

| Variable | Meaning |
| --- | --- |
| `APP_NAME` | Client name. Default `app`. |
| `APP_VERSION` | Client version. Default `0.3`. |
| `PORT` | Express port. Default `3000`. |
| `ADVA_SERVER_URL` | `adva_server` base URL. Use `http://localhost:8000` on the host. Use `http://host.docker.internal:8000` in Compose. |
