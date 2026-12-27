# Version Control

Current version: **0.2**

Version 0.1 is `adva_server` infrastructure. Version 0.2 creates `app` from the folder layout in `app/README.md`.

## version_0.1

- [x] FastAPI app in `adva_server/server.py`
- [x] Health routes in `adva_server/routes/`
- [x] Basic user routes in `adva_server/routes/user.py` connected to MongoDB
- [x] MongoDB config with connections only in `adva_server/db/`
- [x] `adva_server/Dockerfile`
- [x] `adva_server/compose.yaml` with MongoDB Atlas local
- [x] Mongo Express UI for Atlas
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

## 1.0.0

Version 1.0.0 is the official flood-notification loop. Officials are police, municipalities, Pikud HaOref, and similar bodies.

- [ ] An official in `app` submits a flood notification to `adva_server`
- [ ] `adva_server` stores that notification and delivers it
- [ ] Officials in `app` receive the notification

## Outside 1.0.0

- [ ] Civilian or public alert channels
- [ ] Maps, SMS, sirens, or other delivery media
- [ ] Extra services beyond `app` and `adva_server`
