# Windows launcher

## Install

Both `.bat` files already sit in the project folder, next to `backend\` and
`frontend\`. They find everything relative to themselves, so no paths need
editing. Set up the backend `.venv` and run `npm install` in `frontend\` first
(see the main README).

## Make the desktop icon

1. Right-click `start-agriai.bat` → **Show more options** → **Send to** →
   **Desktop (create shortcut)**
2. On the desktop, right-click the new shortcut → **Rename** → `AgriAI`
3. Right-click it again → **Properties** → **Change Icon...** → paste a path
   like `%SystemRoot%\System32\SHELL32.dll` and pick one you like, or point it
   at your own `.ico` file

Optional, to keep the launcher window from lingering: in the same Properties
dialog set **Run** to **Minimized**.

## What happens when you double-click it

Two terminal windows open — one for the API, one for the web app — and the
launcher polls both until they answer. It opens the browser at
`http://localhost:3000` only once both are actually responding, so you never
land on a "connection refused" page. Leave the two windows open while using
the app; closing them shuts it down.

## If it does not start

`stop-agriai.bat` frees ports 8000 and 3000. Run it if a previous session was
closed badly and something is still holding the ports, then try again.

If the launcher reports a missing piece, it names which one — a missing
`.venv`, a missing `node_modules`, or the wrong folder.

## Faster startup for a demo

`npm run dev` rebuilds pages as they are visited, which adds a second or two
on each first visit. For a presentation, build once beforehand:

    cd frontend
    npm run build

then edit `start-agriai.bat` and change `npm run dev` to `npm start`. Pages
then load instantly. Switch back to `npm run dev` when you resume development.
