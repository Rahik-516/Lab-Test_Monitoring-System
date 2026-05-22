/**
 * Electron main process for the Lab Exam Monitor teacher dashboard.
 */
const { app, BrowserWindow, ipcMain, shell } = require("electron");
const { spawn } = require("child_process");
const path = require("path");
const config = require("./config.cjs");

let mainWindow = null;
let serverProcess = null;

/**
 * Delay execution by a given number of milliseconds.
 * @param {number} ms - Milliseconds to wait.
 * @returns {Promise<void>} A delay promise.
 */
function delay(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Determine the URL or file path to load in the renderer.
 * @returns {string} The URL or file path for the dashboard UI.
 */
function getStartUrl() {
    if (!app.isPackaged) {
        return config.DEV_SERVER_URL;
    }
    return `file://${path.join(__dirname, config.PROD_INDEX_RELATIVE_PATH)}`;
}

/**
 * Spawn the Python asyncio server as a child process.
 * @returns {void}
 */
function startPythonServer() {
    const serverPath = path.join(__dirname, "..", config.SERVER_ENTRY);
    serverProcess = spawn(config.PYTHON_EXECUTABLE, [serverPath], {
        cwd: path.join(__dirname, ".."),
        windowsHide: true,
    });

    serverProcess.stdout.on("data", (data) => {
        console.log(`[server] ${data.toString()}`);
    });

    serverProcess.stderr.on("data", (data) => {
        console.error(`[server] ${data.toString()}`);
    });

    serverProcess.on("exit", (code) => {
        console.log(`Python server exited with code ${code}`);
    });
}

/**
 * Create and show the main browser window.
 * @returns {void}
 */
function createMainWindow() {
    mainWindow = new BrowserWindow({
        minWidth: config.WINDOW_MIN_WIDTH,
        minHeight: config.WINDOW_MIN_HEIGHT,
        webPreferences: {
            nodeIntegration: false,
            contextIsolation: true,
            preload: path.join(__dirname, "preload.js"),
        },
    });

    const startUrl = getStartUrl();
    if (startUrl.startsWith("file://")) {
        mainWindow.loadURL(startUrl);
    } else {
        mainWindow.loadURL(startUrl);
    }

    mainWindow.maximize();
}

/**
 * Handle OS file explorer requests from the renderer.
 * @param {Electron.IpcMainInvokeEvent} _event - IPC event.
 * @param {string} filePath - Path to open.
 * @returns {Promise<string>} Result from the shell open operation.
 */
async function handleOpenExternal(_event, filePath) {
    return shell.openPath(filePath);
}

/**
 * Request a session export from the local API bridge.
 * @returns {Promise<string>} The exported file path.
 */
async function handleExportSession() {
    const response = await fetch(`${config.API_BASE_URL}/session/export`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({}),
    });
    const data = await response.json();
    return data.path || "";
}

app.on("ready", async () => {
    startPythonServer();
    await delay(config.SERVER_START_DELAY_MS);
    createMainWindow();
});

app.on("will-quit", () => {
    if (serverProcess) {
        serverProcess.kill("SIGTERM");
        serverProcess = null;
    }
});

ipcMain.handle("ipc-open-external", handleOpenExternal);
ipcMain.handle("ipc-export-session", handleExportSession);

app.on("window-all-closed", () => {
    if (process.platform !== "darwin") {
        app.quit();
    }
});
