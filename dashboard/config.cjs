/**
 * CommonJS copy of the shared dashboard configuration for Electron main process.
 */
const config = {
    API_BASE_URL: "http://localhost:9091",
    WS_URL: "ws://localhost:9091/ws",
    DEV_SERVER_URL: "http://localhost:5173",
    PROD_INDEX_RELATIVE_PATH: "dist/index.html",
    SERVER_ENTRY: "server/server.py",
    PYTHON_EXECUTABLE: "python",
    SERVER_START_DELAY_MS: 2000,
    WINDOW_MIN_WIDTH: 1024,
    WINDOW_MIN_HEIGHT: 768,
    RED_PULSE_MS: 1800,
    WS_RECONNECT_DELAY_MS: 3000,
    TOAST_DURATION_MS: 4000,
    CLOCK_TICK_MS: 1000,
    DEFAULT_SESSION_NAME: "Exam Session",
};

module.exports = config;