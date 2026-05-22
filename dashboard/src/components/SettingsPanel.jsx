/**
 * Modal settings panel for runtime configuration updates.
 */
import React, { useEffect, useState } from "react";
import config from "../../config.js";

/**
 * Render the settings modal.
 * @param {object} props - Component props.
 * @param {boolean} props.open - Open state.
 * @param {() => void} props.onClose - Close handler.
 * @param {() => void} props.onSaved - Save callback.
 * @param {(message: string) => void} props.onNotify - Toast notifier.
 * @returns {JSX.Element|null} Settings modal.
 */
function SettingsPanel({ open, onClose, onSaved, onNotify }) {
    const [heartbeatTimeout, setHeartbeatTimeout] = useState("");
    const [screenshotInterval, setScreenshotInterval] = useState("");
    const [windowKeywords, setWindowKeywords] = useState("");
    const [processList, setProcessList] = useState("");

    useEffect(() => {
        if (open) {
            setHeartbeatTimeout("");
            setScreenshotInterval("");
            setWindowKeywords("");
            setProcessList("");
        }
    }, [open]);

    /**
     * Submit the settings update to the API.
     */
    const handleSave = async () => {
        try {
            const response = await fetch(`${config.API_BASE_URL}/config`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    heartbeat_timeout: heartbeatTimeout,
                    screenshot_interval: screenshotInterval,
                    additional_window_keywords: windowKeywords,
                    additional_processes: processList,
                }),
            });
            if (!response.ok) {
                throw new Error(`Request failed with ${response.status}`);
            }
            await response.json();
            onNotify("Settings updated", "success");
            onSaved();
            onClose();
        } catch (error) {
            onNotify(`Failed to update settings: ${error.message}`);
        }
    };

    if (!open) {
        return null;
    }

    return (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/40 p-6">
            <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl dark:bg-slate-900 dark:text-slate-100">
                <div className="flex items-center justify-between">
                    <h2 className="font-display text-lg font-semibold text-ink dark:text-slate-100">
                        Session Settings
                    </h2>
                    <button
                        type="button"
                        onClick={onClose}
                        className="rounded-full border border-slate-300 px-3 py-1 text-xs font-semibold text-slate-600 dark:border-slate-700 dark:text-slate-200"
                    >
                        Close
                    </button>
                </div>

                <div className="mt-4 space-y-4">
                    <div>
                        <label className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                            Heartbeat timeout (seconds)
                        </label>
                        <input
                            value={heartbeatTimeout}
                            onChange={(event) => setHeartbeatTimeout(event.target.value)}
                            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-900 shadow-sm focus:outline-none focus:ring-2 focus:ring-teal/40 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:placeholder-slate-500"
                            placeholder="10"
                        />
                    </div>
                    <div>
                        <label className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                            Screenshot interval (seconds)
                        </label>
                        <input
                            value={screenshotInterval}
                            onChange={(event) => setScreenshotInterval(event.target.value)}
                            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-900 shadow-sm focus:outline-none focus:ring-2 focus:ring-teal/40 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:placeholder-slate-500"
                            placeholder="30"
                        />
                    </div>
                    <div>
                        <label className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                            Additional blacklisted window keywords
                        </label>
                        <input
                            value={windowKeywords}
                            onChange={(event) => setWindowKeywords(event.target.value)}
                            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-900 shadow-sm focus:outline-none focus:ring-2 focus:ring-teal/40 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:placeholder-slate-500"
                            placeholder="chrome, whatsapp"
                        />
                    </div>
                    <div>
                        <label className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                            Additional blacklisted processes
                        </label>
                        <input
                            value={processList}
                            onChange={(event) => setProcessList(event.target.value)}
                            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-900 shadow-sm focus:outline-none focus:ring-2 focus:ring-teal/40 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:placeholder-slate-500"
                            placeholder="chrome.exe, discord.exe"
                        />
                    </div>
                </div>

                <div className="mt-6 flex justify-end gap-2">
                    <button
                        type="button"
                        onClick={onClose}
                        className="rounded-full border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-600 dark:border-slate-700 dark:text-slate-200"
                    >
                        Cancel
                    </button>
                    <button
                        type="button"
                        onClick={handleSave}
                        className="rounded-full bg-teal px-4 py-2 text-sm font-semibold text-white"
                    >
                        Save
                    </button>
                </div>
            </div>
        </div>
    );
}

export default SettingsPanel;
