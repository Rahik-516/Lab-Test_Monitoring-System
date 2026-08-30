# plan.md — Production-Hardening Plan

Goal: keep what works, fix what's broken, and bring the Lab Exam Monitor to a
production-ready standard for offline LAN deployment. Ordered by priority.
Check items off as they land.

Legend: `[ ]` todo · `[x]` done · **(BUG)** = incorrect behavior · **(SEC)** =
security · **(HYG)** = hygiene/maintainability · **(UX)** = user experience.

---

## Phase 0 — Repo hygiene (do first, low risk)

- [x] **(HYG)** Add a comprehensive `.gitignore` (Python, Node, Electron, build
  artifacts, DBs, logs, exports, venvs, screenshots, `.bak`).
- [x] **(HYG)** Untrack committed junk: `node_modules/`, `__pycache__/`,
  `*.pyc`, `exam_session.db` (both), `server.log`, `session_export_*`,
  `*.bak`, `screenshots/` test images, `.venv*`. Use `git rm -r --cached`
  (keeps working-tree files). Leave the commit to the user.
- [x] **(HYG)** Delete redundant `dashboard/package.json.bak` and
  `dashboard/package-lock.json.bak` from the tree.

## Phase 1 — Correctness bugs (server)

- [x] **(BUG)** Raise the asyncio `start_server(limit=...)` so screenshots
  (base64, ~200 KB) don't overflow the default 64 KB `readline` limit. Wrap
  per-line parsing so a `LimitOverrunError`/`ValueError` on one line skips that
  line instead of killing the connection.
- [x] **(BUG)** HTML report shows blank "Last Heartbeat": `export_session_report`
  reads `pc.get('last_heartbeat')` but the column is `last_seen`. Fix the field.
- [x] **(BUG)** Quiet the unhandled `ConnectionResetError` during socket teardown:
  guard `writer.close()/wait_closed()` in `handle_client`'s `finally`.
- [x] **(HYG)** Resolve `DB_PATH`, `SCREENSHOTS_DIR`, `SERVER_LOG_PATH`, and
  export paths against the server's own directory (a `BASE_DIR`), not CWD, so
  there's a single DB and screenshots dir regardless of how the server is
  launched.

## Phase 2 — Security hardening

- [x] **(SEC)** Split host binding: agent TCP server on `0.0.0.0:9090`, aiohttp
  bridge on `127.0.0.1:9091`. Add distinct `TCP_HOST` / `API_HOST` config.
- [x] **(SEC)** Path-traversal guard on `/screenshot?path=`: resolve the real
  path and confirm it's inside `SCREENSHOTS_DIR` before serving; 403 otherwise.
- [x] **(SEC)** Optional pre-shared token: agents include a `token` in the
  envelope; server rejects mismatches. Disabled when the token is empty so
  existing setups keep working. Document in `README.md` and `protocol.md`.
- [x] **(SEC)** Tighten CORS: since the API is localhost-only, scope
  `Access-Control-Allow-Origin` accordingly (or keep `*` but document why it's
  safe once bound to loopback).

## Phase 3 — Dashboard build & offline correctness

- [x] **(BUG)** Add `dashboard/vite.config.js` with `@vitejs/plugin-react` and
  `base: './'` (so `file://` production loads resolve assets).
- [x] **(BUG/SEC)** Remove CDN dependencies from `index.html`: drop
  `cdn.tailwindcss.com`; compile Tailwind via PostCSS (`postcss.config.js` +
  `tailwind.config.js` + a CSS entry with `@tailwind` directives imported in
  `main.jsx`). Move the custom color/font theme into `tailwind.config.js`.
- [x] **(UX)** Self-host or gracefully fall back for the Fraunces/Sora fonts
  (bundle woff2, or use system-font fallbacks) — no Google Fonts CDN.
- [x] **(HYG)** Reconcile `tailwind.config.js` (CommonJS) with the theme
  currently inlined in `index.html`; single source of truth.
- [x] **(UX)** Add a top-level React error boundary so a render error doesn't
  blank the proctor's screen mid-exam.

## Phase 4 — Robustness & polish

- [x] **(HYG)** De-duplicate the startup registry entry: `student_app.py` and
  `client_installer.nsi` write different value names to the same Run key — pick
  one.
- [x] **(HYG)** Bound the broadcast queue / drop-oldest when no WS clients, so a
  long unattended run can't grow memory without limit.
- [ ] **(UX)** Surface WebSocket/connection loss more prominently in the UI
  (already have a dot; consider a banner when disconnected during an active
  session).
- [ ] **(HYG)** Generate `config.cjs` from `config.js` (or import one from the
  other) to stop the two drifting.

## Phase 5 — Tests & docs

- [x] **(HYG)** Add server-side unit tests (pytest) for `AlertEngine`,
  `Database`, `ScreenshotStore`, and the path-traversal guard — these are
  cross-platform and don't need Windows.
- [ ] **(HYG)** Add a `pytest`/CI-friendly smoke test that boots the server on
  an ephemeral port and runs `tools/test_client.py` against it.
- [x] **(DOC)** Update `README.md` for the corrected build/run steps, the token
  option, and the offline requirement. Keep `protocol.md` in sync.

## Non-goals / deliberately kept

- Keep both agent deployment paths (GUI client **and** legacy Windows service) —
  removing either is out of scope and destructive.
- No cloud, accounts, or DB migration framework — SQLite + in-memory state is
  right-sized for a single-room LAN exam.
- No rewrite of the working event/alert model — it's sound.

## Execution notes

- Server + dashboard changes are cross-platform and testable here. Agent code is
  Windows-only (pywin32) — change carefully, can't run it off Windows.
- Do not commit; stage changes and let the user review/commit.
