# Version Control

Current version: **0.3**

Version 0.1 is `adva_server` infrastructure. Version 0.2 creates `app` from the folder layout in `app/README.md`. Version 0.3 rebuilds `app` as the flood intelligence center (חמ"ל) dashboard.

## version_0.1

- [x] FastAPI app in `adva_server/server.py`
- [x] Health routes in `adva_server/routes/`
- [x] Basic user routes in `adva_server/routes/user.py` using static `DB_CONFIG`
- [x] Static `DB_CONFIG = {}` in `adva_server/server.py`
- [x] `adva_server/Dockerfile`
- [x] `adva_server/compose.yaml` for the API
- [x] `_graph` loaded from ripple in the `adva_server/server.py` lifespan
- [x] `adva_server/.env`
- [x] `adva_server/README.md`

## version_0.2

Version 0.2 creates `app` from the folder layout in `app/README.md`. The client is React with Vite, Tailwind CSS, and an Express server.

- [x] React Vite project in `app/`
- [x] `app/package.json`
- [x] `app/.env`
- [x] Express server in `app/server/` with `server.js`, `routes/`, `services/`, and `middleware/`
- [x] `app/vite.config.js`
- [x] Tailwind CSS with `app/tailwind.config.js` and `app/postcss.config.js`
- [x] `app/index.html`
- [x] `app/src/main.jsx`, `app/src/App.jsx`, and `app/src/index.css`
- [x] Pages in `app/src/pages/`: `SignIn.jsx` and `Workspace.jsx`
- [x] Components in `app/src/components/`: `NotificationForm.jsx`, `NotificationInbox.jsx`, and `IncomingBanner.jsx`

## version_0.3

Version 0.3 rebuilds `app` as the flood intelligence center (חמ"ל) dashboard from the reference scenario. The client moves to TypeScript, loads panels lazily, and is gated to חמ"ל operators (`auth_level` 0). Other חמ"לים (`auth_level` 1) cannot open it.

- [x] Convert the React client to TypeScript (`.tsx`/`.ts`) with `tsconfig.json`
- [x] Hebrew RTL shell: `app/index.html` `lang="he"` `dir="rtl"`, dark theme
- [x] Sign-in accepts only `auth_level` 0; stored session re-checks the level
- [x] Lazy-loaded pages (`SignIn`, `HamalDashboard`) and panels (`FloodMap`, `CausalGraph`)
- [x] Dashboard components: `HamalTopBar`, `RiskLegend`, `HamalChat`, `ChatMessage`, `CausalGraph`, `RiskNode`, `FloodMap`, `MapRegion`, `DecisionPanel`
- [x] צ'אט החמ"ל reads `GET /notifications`, falling back to the snapshot in `app/src/data/snapshot.ts`
- [x] Map, causal graph, risk score, legend, and decision panel use local snapshot data
- [x] Removed the demo playback controls: הדגמה, השמעה, מהיר, התחל מחדש
- [x] Removed the old workspace UI (`Workspace`, `NotificationForm`, `NotificationInbox`, `IncomingBanner`)

## 1.0.0

Version 1.0.0 is the חמ"ל flood intelligence dashboard. Operators sign in to `app` and work from the map and causal graph. `adva_server` owns users and login.

- [ ] A חמ"ל operator signs in to `app`
- [ ] The dashboard shows the regional flood map and causal risk graph
- [ ] `adva_server` stores users and handles login

## Outside 1.0.0

- [ ] Civilian or public alert channels
- [ ] SMS, sirens, or other delivery media
- [ ] Extra services beyond `app` and `adva_server`
