/**
 * Preload script that exposes a safe API surface to the renderer.
 */
const { contextBridge, ipcRenderer } = require("electron");

/**
 * Request the OS to open a file or folder path.
 * @param {string} filePath - Path to open.
 * @returns {Promise<string>} Result from the shell operation.
 */
function openExternal(filePath) {
    return ipcRenderer.invoke("ipc-open-external", filePath);
}

/**
 * Request a session export from the local server.
 * @returns {Promise<string>} Path to the exported HTML report file.
 */
function exportSession() {
    return ipcRenderer.invoke("ipc-export-session");
}

contextBridge.exposeInMainWorld("api", {
    openExternal,
    exportSession,
});
