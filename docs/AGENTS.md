# Instruction

This repo is Adva. Read `docs/STRUCTURE.md`, the root `README.md`, and the README inside each project before changing code. `docs/STRUCTURE.md` describes the system shape. This file sets agent boundaries.

`adva_server` is the notification microservice. `app` is the client that uses `adva_server` and receives the notifications.

Projects in the current layout:

- `adva_server/` — notification microservice. Entry file: `server.py`
- `app/` — client that uses `adva_server` and gets the notifications
- `docs/` — structure and agent guidelines

# Boundaries

Keep edits inside the current layout. Leave comments, existing functions, and project names as they are.

- **Comments.** Do not edit, move, or remove comments that are already in the code.
- **Existing functions.** Use functions that are already created. Call them from new code. Keep their names, parameters, and behavior.
- **New functions.** When a new function is needed, create one with a meaningful name that states what it does. Keep each function focused on one job.
- **Docs first.** Before planning or editing, read `docs/STRUCTURE.md` and the inside README of each project (`adva_server/README.md`, `app/README.md`, and any other project README that exists). Follow those files for layout, run steps, and responsibilities.
- **Notification flow.** `adva_server` owns notification delivery. `app` is the client: it uses `adva_server` and receives the notifications. Keep that split. Notification logic stays in `adva_server`. The client stays in `app`.
- **Major names.** Do not rename or split `adva_server`, `app`, or `docs`. Keep `adva_server/server.py` as the notification service entry file.

Change only the files the task needs. Match the style already in the file you edit.
