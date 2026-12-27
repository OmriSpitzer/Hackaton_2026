# Version Control

Current version: **0.1**

All changes so far belong to version 0.1.

## version_0.1

- [x] FastAPI app in `spyder_web/server.py`
- [x] Health routes in `spyder_web/routes/`
- [x] Basic user routes in `spyder_web/routes/user.py` connected to MongoDB
- [x] MongoDB config with connections only in `spyder_web/db/`
- [x] `spyder_web/Dockerfile`
- [x] `spyder_web/compose.yaml` with MongoDB Atlas local
- [x] Mongo Express UI for Atlas
- [x] `spyder_web/.env.example`
- [x] `spyder_web/README.md`

## version_0.2

Version 0.2 creates `app` from the folder layout in `app/README.md`. The client is React with Vite, Tailwind CSS, and an Express server.

- [ ] React Vite project in `app/`
- [ ] `app/package.json`
- [ ] `app/.env.example`
- [ ] Express server in `app/server.js`
- [ ] `app/vite.config.js`
- [ ] Tailwind CSS with `app/tailwind.config.js` and `app/postcss.config.js`
- [ ] `app/index.html`
- [ ] `app/src/main.jsx`, `app/src/App.jsx`, and `app/src/index.css`
- [ ] Pages in `app/src/pages/`: `SignIn.jsx` and `Workspace.jsx`
- [ ] Components in `app/src/components/`: `NotificationForm.jsx`, `NotificationInbox.jsx`, and `IncomingBanner.jsx`

## 1.0.0

Version 1.0.0 is the official flood-notification loop. Officials are police, municipalities, Pikud HaOref, and similar bodies.

- [ ] An official in `app` submits a flood notification to `spyder_web`
- [ ] `spyder_web` stores that notification and delivers it
- [ ] Officials in `app` receive the notification

## Outside 1.0.0

- [ ] Civilian or public alert channels
- [ ] Maps, SMS, sirens, or other delivery media
- [ ] Extra services beyond `app` and `spyder_web`
