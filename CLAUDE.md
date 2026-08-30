# CLAUDE.md — Lab Exam Monitor

Operational guide for working in this repository. Read this first in any new session.

## What this is

A **LAN-only lab-exam proctoring suite for Windows 10/11**. Student PCs run a
monitoring agent that streams activity events to a teacher machine, which
persists them and shows a live dashboard. No cloud, no internet dependency —
everything runs on the local network.

Three components:

| Component | Path | Stack | Role |
|-----------|------|-------|------|
| Student agent | `agent/` | Python 3.11, pywin32, psutil, Pillow | Captures clipboard/window/process/screenshot events, streams them over TCP. |
| Teacher server | `server/` | Python 3.11, asyncio, aiohttp, sqlite3 | TCP listener (agents) + HTTP/WS bridge (dashboard); alerting, persistence, exports. |
| Teacher dashboard | `dashboard/` | Electron, React 18, Vite, Tailwind | Live PC grid, event timeline, screenshot viewer, session control, export. |

## Architecture & data flow

```
Student PC(s)                         Teacher PC
┌─────────────────────┐               ┌──────────────────────────────────────┐
│ student_app.py /    │  TCP 9090     │ server.py (asyncio)                    │
│ agent.py (service)  │──JSON lines──▶│  ├─ AlertEngine  (severity rules)      │
│  ├─ ClipboardHook   │               │  ├─ SessionManager (in-mem PC state)   │
│  ├─ WindowHook      │               │  ├─ Database (SQLite)                   │
│  ├─ ProcessHook     │               │  └─ ScreenshotStore (disk)             │
│  └─ ScreenshotHook  │◀─(rejected if │                                        │
│ watchdog.py         │  no session)  │ api_bridge.py (aiohttp)                │
└─────────────────────┘               │   HTTP+WS 9091 ──▶ Electron/React UI   │
                                       └──────────────────────────────────────┘
```

- **Wire protocol**: newline-delimited JSON, one object per line, `\n`-terminated.
  Envelope: `{type, pc_id, timestamp, data}` (+ `student_id`, `hostname` from the
  agent). Full spec in [`shared/protocol.md`](shared/protocol.md) — keep it in
  sync with any protocol change.
- **Ports**: `9090` = agent TCP (must be reachable across the LAN);
  `9091` = dashboard HTTP/WebSocket (local to the teacher machine only).
- **Alert levels**: `CLEAN` < `YELLOW` < `RED`. A PC's flag is the max severity
  it has ever raised (see `AlertEngine.get_overall_flag`).
- **Events** flow: agent → `handle_client` → `AlertEngine.evaluate` → persist to
  SQLite → `enqueue_broadcast` → WebSocket → React `handleWsMessage`.

## Running locally (dev)

Server (from `server/`, its own venv is `.venv_server`):
```bash
pip install -r server/requirements.txt
python server/server.py
```

Dashboard (from `dashboard/`):
```bash
npm install
npm run start      # concurrently runs Vite (5173) + Electron
```

The Electron main process (`electron.js`) spawns the Python server itself when
packaged; in dev you generally run the server separately.

Smoke-test the pipeline without a real Windows agent:
```bash
python tools/test_client.py            # sends a few events + heartbeats
python tools/send_test_event.py --event-type SCREENSHOT
```
A session must be **started** from the dashboard first, or the server rejects
agent connections (`session_active` gate in `handle_client`).

## Building (production)

- Agent client EXE: `agent/build_client.bat` (PyInstaller) →
  `agent/build_client_installer.bat` (NSIS) → `LabExamMonitorClientSetup.exe`.
- Legacy services: `agent/build.bat` → `install_service.bat` (admin).
- Dashboard installer: `cd dashboard && npm run build` (Vite + electron-builder)
  → `dashboard/dist-installer/`.
- **Before building the agent**, set `TEACHER_IP` in [`agent/config.py`](agent/config.py)
  to the teacher's static LAN IP.

## Conventions

- **Python**: type hints, `from __future__ import annotations`, module-level
  docstrings and per-function docstrings, `logging` via `RotatingFileHandler`.
  Keep the existing style (Google-ish docstrings, 4-space indent).
- **JS/React**: functional components, hooks, JSDoc on functions, Tailwind for
  styling. `config.js` (ESM, renderer) and `config.cjs` (CommonJS, Electron main)
  must stay in sync — change both.
- **Config**: static defaults live in `*/config.py`; teacher-adjustable runtime
  values go through `server/config.py::RUNTIME_CONFIG` and the `/config` endpoint.
- Reference files as `path:line`. Match surrounding code style.

## Gotchas / things that bite

- **Screenshot size vs TCP framing**: base64 screenshots exceed asyncio's default
  64 KB `readline` limit — the server must pass a raised `limit=` to
  `start_server`, or large lines raise `LimitOverrunError`.
- **Two of everything from CWD drift**: `exam_session.db` and `screenshots/`
  exist at both repo root and `server/` because the server uses CWD-relative
  paths. Paths should resolve against the server's own directory.
- **API host binding**: the aiohttp bridge should bind `127.0.0.1` (teacher-local),
  while the agent TCP server binds `0.0.0.0`. Don't collapse them into one host.
- **`/screenshot?path=`** must validate that the path stays inside the screenshots
  directory (path-traversal guard) before serving.
- **Session gating**: agents that connect while no session is active are dropped;
  their client keeps retrying — expected.
- **Windows-only agent**: `pywin32`, `win32*`, `ImageGrab`, `winreg` — the agent
  cannot run or be unit-tested off Windows. Server + dashboard are cross-platform.
- **CDN vs offline**: the dashboard must not depend on external CDNs (Tailwind,
  fonts) — this is an offline LAN tool. Bundle everything.

## Repo layout

```
agent/        student agent, watchdog, hooks, build/install scripts
server/       asyncio TCP server, aiohttp bridge, db, alerting, screenshot store
dashboard/    Electron + React + Vite dashboard
shared/       protocol.md (wire-format spec)
tools/        test_client.py, send_test_event.py (manual pipeline tests)
```

## See also

- [`plan.md`](plan.md) — the production-hardening plan and its checklist.
- [`shared/protocol.md`](shared/protocol.md) — wire protocol.
- [`README.md`](README.md) — end-user setup/deployment.
