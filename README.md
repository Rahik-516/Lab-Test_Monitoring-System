# Lab Exam Monitor System

Lab Exam Monitor is a LAN-only monitoring suite for lab exams on Windows 10/11. It includes a student agent service, a watchdog service, and a teacher dashboard with a local TCP server and real-time UI.

It runs **fully offline** — no internet connection or external CDNs are required at build or run time.

## Prerequisites

- Windows 10 or 11
- Python 3.11
- Node.js 20.12+ (Vite 6 toolchain)
- npm and pip available on PATH

## Client Setup (Student PCs)

### Option A: Auto-start student client (recommended)

1. Install dependencies:

   ```bash
   pip install -r agent/requirements.txt
   ```

2. Update the teacher IP in [agent/config.py](agent/config.py):

   - Set `TEACHER_IP` to the static LAN IP of the teacher machine.

3. Build the student client executable:

   ```bat
   cd agent
   build_client.bat
   ```

4. (Optional) Build the client installer (NSIS required):

   ```bat
   build_client_installer.bat
   ```

5. Run `LabExamMonitorClientSetup.exe` on each student PC.

6. On each login, the student client will prompt for a student ID and
   auto-start on subsequent logins.

### Option B: Service-based agent (legacy)

1. Install dependencies:

   ```bash
   pip install -r agent/requirements.txt
   ```

2. Update the teacher IP in [agent/config.py](agent/config.py):

   - Set `TEACHER_IP` to the static LAN IP of the teacher machine.

3. Build the service executables:

   ```bat
   cd agent
   build.bat
   ```

4. Copy `dist/agent.exe` and `dist/watchdog.exe` to each student PC.

5. Run the service installer as Administrator:

   ```bat
   install_service.bat
   ```

## Server + Dashboard Setup (Teacher PC)

1. Install server dependencies:

   ```bash
   pip install -r server/requirements.txt
   ```

2. Install dashboard dependencies:

   ```bash
   cd dashboard
   npm install
   ```

3. Build the dashboard installer:

   ```bash
   npm run build
   ```

4. Run the generated installer from `dashboard/dist-installer/` on the teacher PC.

5. Launch the dashboard app (double-click). It will spawn the Python server and
   open the UI automatically.

## Configuration

- Update `agent/config.py` before building the executables to point to the teacher server IP.
- Runtime dashboard settings can be adjusted via the Settings panel, which calls the local `/config` endpoint.

## Network & Security

- **Port 9090** (agent TCP) binds to all interfaces so student PCs across the LAN
  can connect. **Port 9091** (dashboard API/WebSocket) binds to `127.0.0.1` only —
  it serves the local Electron app and is not exposed to the network.
- **Optional shared token**: set the `LEM_AUTH_TOKEN` environment variable on both
  the teacher server and the student agents to the same value. When set, the
  server rejects any agent message without a matching token. Leave it unset to
  disable the check (default). Override the bind hosts with `LEM_TCP_HOST` /
  `LEM_API_HOST` if needed.
- The `/screenshot` endpoint only serves files inside the server's screenshots
  directory (path-traversal protected).

## Development & Tests

Server unit tests (cross-platform, no Windows required):

```bash
pip install -r server/requirements-dev.txt
python -m pytest server/tests -q
```

Smoke-test the event pipeline without a live Windows agent (start a session in
the dashboard first):

```bash
python tools/test_client.py
python tools/send_test_event.py --event-type SCREENSHOT
```

Run the dashboard in dev mode:

```bash
cd dashboard
npm install
npm run start
```

## Starting an Exam Session

1. Ensure the teacher machine is powered on and the dashboard app is running.
2. Start services on all student PCs (install script does this automatically).
3. Watch student PCs appear in the dashboard grid as they connect.

## Exporting a Session Report

- Click the **Export Session** button in the dashboard status bar.
- The JSON report path is returned and can be opened via the file explorer.

## Troubleshooting

- If student PCs do not appear, verify the teacher IP and firewall rules.
- Allow inbound TCP on ports 9090 (agent TCP server) and 9091 (dashboard API bridge) on the teacher PC.
- Ensure the Windows services are running with Administrative privileges.

## Admin UI
<img width="1273" height="611" alt="Screenshot 2026-08-30 205108" src="https://github.com/user-attachments/assets/62cf6264-a8a3-44aa-af50-df779b7bb34c" />

