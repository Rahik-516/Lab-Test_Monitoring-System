# Lab Exam Monitor System

Lab Exam Monitor is a LAN-only monitoring suite for lab exams on Windows 10/11. It includes a student agent service, a watchdog service, and a teacher dashboard with a local TCP server and real-time UI.

## Prerequisites

- Windows 10 or 11
- Python 3.11
- Node.js 20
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
