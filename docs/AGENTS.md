# Instruction

This repo is Adva. Read `docs/STRUCTURE.md`, the root `README.md`, and the README inside each project before changing code. `docs/STRUCTURE.md` describes the system shape. This file sets agent boundaries.

`adva_server` is the backend service. `app` is the client that uses `adva_server` for login and users, and shows the חמ"ל flood dashboard.

Projects in the current layout:

- `adva_server/` — backend service. Entry file: `server.py`
- `app/` — client that uses `adva_server` and shows the חמ"ל dashboard
- `docs/` — structure and agent guidelines

# Boundaries

Keep edits inside the current layout. Leave comments, existing functions, and project names as they are.

- **Comments.** Do not edit, move, or remove comments that are already in the code.
- **Existing functions.** Use functions that are already created. Call them from new code. Keep their names, parameters, and behavior.
- **New functions.** When a new function is needed, create one with a meaningful name that states what it does. Keep each function focused on one job.
- **Docs first.** Before planning or editing, read `docs/STRUCTURE.md` and the inside README of each project (`adva_server/README.md`, `app/README.md`, and any other project README that exists). Follow those files for layout, run steps, and responsibilities.
- **Service split.** `adva_server` owns users and login. `app` is the client: it uses `adva_server` and shows the dashboard. Keep that split. User and login logic stays in `adva_server`. The client stays in `app`.
- **Major names.** Do not rename or split `adva_server`, `app`, or `docs`. Keep `adva_server/server.py` as the backend service entry file.

Change only the files the task needs. Match the style already in the file you edit.
