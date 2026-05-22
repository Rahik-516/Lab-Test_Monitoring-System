/**
 * Root component for the Lab Exam Monitor dashboard.
 */
import React, { useCallback, useEffect, useMemo, useState } from "react";
import config from "../config.js";
import { useWebSocket } from "./hooks/useWebSocket.js";
import { useSession } from "./hooks/useSession.js";
import PCGrid from "./components/PCGrid.jsx";
import StatusBar from "./components/StatusBar.jsx";
import EventTimeline from "./components/EventTimeline.jsx";
import ScreenshotViewer from "./components/ScreenshotViewer.jsx";
import SettingsPanel from "./components/SettingsPanel.jsx";

/**
 * Root dashboard component orchestrating state and layout.
 * @returns {JSX.Element} Application UI.
 */
function App() {
    const { pcsArray, setFromSnapshot, updatePc, upsertPc } = useSession();
    const [selectedPcId, setSelectedPcId] = useState(null);
    const [sessionState, setSessionState] = useState({
        active: false,
        session_name: config.DEFAULT_SESSION_NAME,
        started_at: 0,
        stopped_at: 0,
    });
    const [sessionStats, setSessionStats] = useState({
        total_pcs: 0,
        connected_pcs: 0,
        flagged_pcs: 0,
        red_flags: 0,
        yellow_flags: 0,
    });
    const [sessionName, setSessionName] = useState(config.DEFAULT_SESSION_NAME);
    const [showSettings, setShowSettings] = useState(false);
    const [activeScreenshot, setActiveScreenshot] = useState(null);
    const [toasts, setToasts] = useState([]);
    const [theme, setTheme] = useState(() => {
        if (typeof window === "undefined") {
            return "light";
        }
        const stored = window.localStorage.getItem("labTheme");
        if (stored === "dark" || stored === "light" || stored === "system") {
            return stored;
        }
        return "system";
    });
    const [resolvedTheme, setResolvedTheme] = useState(() => {
        if (typeof window === "undefined") {
            return "light";
        }
        const stored = window.localStorage.getItem("labTheme");
        if (stored === "dark" || stored === "light") {
            return stored;
        }
        const prefersDark = window.matchMedia
            && window.matchMedia("(prefers-color-scheme: dark)").matches;
        return prefersDark ? "dark" : "light";
    });

    /**
     * Remove a toast message by id.
     * @param {string} toastId - Toast identifier.
     */
    const removeToast = useCallback((toastId) => {
        setToasts((prev) => prev.filter((toast) => toast.id !== toastId));
    }, []);

    /**
     * Add a transient toast message.
     * @param {string} message - Message to display.
     * @param {string} tone - Severity tone.
     */
    const pushToast = useCallback(
        (message, tone = "error") => {
            const id = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
            setToasts((prev) => [...prev, { id, message, tone }]);
            setTimeout(() => removeToast(id), config.TOAST_DURATION_MS);
        },
        [removeToast]
    );

    /**
     * Fetch JSON and surface errors as toasts.
     * @param {string} url - Request URL.
     * @param {object} options - Fetch options.
     * @returns {Promise<any>} Parsed JSON payload.
     */
    const fetchJson = useCallback(
        async (url, options) => {
            try {
                const response = await fetch(url, options);
                if (!response.ok) {
                    throw new Error(`Request failed with ${response.status}`);
                }
                return await response.json();
            } catch (error) {
                pushToast(`Request failed: ${error.message}`);
                throw error;
            }
        },
        [pushToast]
    );

    /**
     * Load initial PC snapshot from the API.
     */
    const loadSnapshot = useCallback(async () => {
        const data = await fetchJson(`${config.API_BASE_URL}/pcs`);
        setFromSnapshot(Array.isArray(data) ? data : []);
    }, [fetchJson, setFromSnapshot]);

    /**
     * Refresh the session state from the API.
     */
    const refreshSessionState = useCallback(async () => {
        const state = await fetchJson(`${config.API_BASE_URL}/session/state`);
        setSessionState((prev) => ({ ...prev, ...state }));
        if (state?.session_name) {
            setSessionName(state.session_name);
        }
    }, [fetchJson]);

    /**
     * Refresh session stats for the status bar.
     */
    const refreshStats = useCallback(async () => {
        const stats = await fetchJson(`${config.API_BASE_URL}/session/stats`);
        setSessionStats((prev) => ({ ...prev, ...stats }));
    }, [fetchJson]);

    /**
     * Clear pulse animation after a short delay.
     * @param {string} pcId - PC identifier.
     */
    const schedulePulseClear = useCallback(
        (pcId) => {
            const clearPulse = () => {
                updatePc(pcId, (pc) => ({ ...pc, pulse: false }));
            };
            setTimeout(clearPulse, config.RED_PULSE_MS);
        },
        [updatePc]
    );

    /**
     * Handle inbound WebSocket messages from the server.
     * @param {object} message - WebSocket payload.
     */
    const handleWsMessage = useCallback(
        (message) => {
            if (!message || !message.type) {
                return;
            }

            if (message.type === "PC_STATUS_UPDATE" && message.pc) {
                upsertPc(message.pc);
                refreshStats().catch(() => { });
                return;
            }

            if (message.type === "SESSION_STATE_UPDATE" && message.session) {
                setSessionState((prev) => ({ ...prev, ...message.session }));
                if (message.session.session_name) {
                    setSessionName(message.session.session_name);
                }
                return;
            }

            if (message.type === "EVENT") {
                const pcId = message.pc_id;
                updatePc(pcId, (pc) => {
                    const next = { ...pc };
                    next.event_count = (next.event_count || 0) + 1;
                    if (message.event_type === "WINDOW_SWITCH") {
                        next.last_window_title =
                            message.data?.window_title || next.last_window_title;
                    }
                    if (message.event_type === "SCREENSHOT") {
                        next.latest_screenshot_path =
                            message.data?.file_path || next.latest_screenshot_path;
                    }
                    if (message.flag_level) {
                        next.flag_level = message.flag_level;
                    }
                    if (message.flag_level === "RED") {
                        next.pulse = true;
                    }
                    return next;
                });

                if (message.flag_level === "RED") {
                    schedulePulseClear(pcId);
                }
                refreshStats().catch(() => { });
            }
        },
        [refreshStats, schedulePulseClear, updatePc, upsertPc]
    );

    const { connected } = useWebSocket(config.WS_URL, handleWsMessage);

    useEffect(() => {
        if (typeof window === "undefined") {
            return undefined;
        }

        if (theme !== "system") {
            setResolvedTheme(theme);
            return undefined;
        }

        const media = window.matchMedia("(prefers-color-scheme: dark)");
        const updateTheme = () => {
            setResolvedTheme(media.matches ? "dark" : "light");
        };
        updateTheme();

        if (media.addEventListener) {
            media.addEventListener("change", updateTheme);
            return () => media.removeEventListener("change", updateTheme);
        }

        media.addListener(updateTheme);
        return () => media.removeListener(updateTheme);
    }, [theme]);

    useEffect(() => {
        if (typeof document === "undefined") {
            return;
        }
        const root = document.documentElement;
        if (resolvedTheme === "dark") {
            root.classList.add("dark");
        } else {
            root.classList.remove("dark");
        }
        if (typeof window !== "undefined") {
            window.localStorage.setItem("labTheme", theme);
        }
    }, [resolvedTheme, theme]);

    useEffect(() => {
        loadSnapshot().catch(() => { });
        refreshStats().catch(() => { });
        refreshSessionState().catch(() => { });
    }, [loadSnapshot, refreshSessionState, refreshStats]);

    /**
     * Handle the selection of a PC card.
     * @param {string} pcId - PC identifier.
     */
    const handleSelectPc = useCallback((pcId) => {
        setSelectedPcId(pcId);
    }, []);

    /**
     * Handle closing the event timeline drawer.
     */
    const handleCloseTimeline = useCallback(() => {
        setSelectedPcId(null);
    }, []);

    /**
     * Show the settings panel modal.
     */
    const openSettings = useCallback(() => {
        setShowSettings(true);
    }, []);

    /**
     * Hide the settings panel modal.
     */
    const closeSettings = useCallback(() => {
        setShowSettings(false);
    }, []);

    /**
     * Open the screenshot modal with payload metadata.
     * @param {object} payload - Screenshot payload.
     */
    const openScreenshotViewer = useCallback((payload) => {
        setActiveScreenshot(payload);
    }, []);

    /**
     * Close the screenshot modal.
     */
    const closeScreenshotViewer = useCallback(() => {
        setActiveScreenshot(null);
    }, []);

    /**
     * Start or stop the current exam session.
     */
    const handleToggleSession = useCallback(async () => {
        try {
            const endpoint = sessionState.active ? "/session/stop" : "/session/start";
            const body = sessionState.active
                ? {}
                : { session_name: sessionName };
            const response = await fetch(`${config.API_BASE_URL}${endpoint}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body),
            });
            if (!response.ok) {
                throw new Error(`Request failed with ${response.status}`);
            }
            const data = await response.json();
            if (data?.session) {
                setSessionState((prev) => ({ ...prev, ...data.session }));
                if (data.session.session_name) {
                    setSessionName(data.session.session_name);
                }
            }
            await Promise.all([
                loadSnapshot().catch(() => { }),
                refreshStats().catch(() => { }),
            ]);
            if (endpoint === "/session/stop") {
                setSelectedPcId(null);
            }
            pushToast(sessionState.active ? "Session ended" : "Session started", "success");
        } catch (error) {
            pushToast(`Failed to update session: ${error.message}`);
        }
    }, [loadSnapshot, pushToast, refreshStats, sessionName, sessionState.active]);

    /**
     * Request a session export directly from the HTTP API bridge.
        * @returns {Promise<string>} Exported report path.
     */
    const requestSessionExport = useCallback(async () => {
        const response = await fetch(`${config.API_BASE_URL}/session/export`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({}),
        });

        if (!response.ok) {
            throw new Error(`Request failed with ${response.status}`);
        }

        const data = await response.json();
        return data.path || "";
    }, []);

    /**
     * Handle session export requests from the status bar.
     */
    const handleExportSession = useCallback(async () => {
        try {
            if (window.api?.exportSession) {
                const path = await window.api.exportSession();
                if (path) {
                    pushToast(`Session report exported to ${path}`, "success");
                    return;
                }
            }

            const path = await requestSessionExport();
            if (path) {
                pushToast(`Session report exported to ${path}`, "success");
            } else {
                pushToast("Export failed.");
            }
        } catch (error) {
            pushToast(`Export failed: ${error.message}`);
        }
    }, [pushToast, requestSessionExport]);

    const toastClasses = useMemo(
        () => ({
            error: "bg-ember text-white",
            success: "bg-teal text-white",
        }),
        []
    );

    const toggleTheme = useCallback(() => {
        setTheme((prev) => {
            if (prev === "light") {
                return "dark";
            }
            if (prev === "dark") {
                return "system";
            }
            return "light";
        });
    }, []);

    return (
        <div className="min-h-screen relative overflow-hidden text-slate-900 dark:text-slate-100">
            <div className="absolute -top-24 -right-24 h-72 w-72 rounded-full bg-amber/30 blur-3xl" />
            <div className="absolute -bottom-16 left-10 h-64 w-64 rounded-full bg-teal/20 blur-3xl" />
            <div className="relative z-10 flex min-h-screen flex-col">
                <div className="sticky top-0 z-30">
                    <StatusBar
                        sessionName={sessionName}
                        onSessionNameChange={setSessionName}
                        sessionActive={sessionState.active}
                        onToggleSession={handleToggleSession}
                        onExport={handleExportSession}
                        onOpenSettings={openSettings}
                        theme={theme}
                        resolvedTheme={resolvedTheme}
                        onToggleTheme={toggleTheme}
                        stats={sessionStats}
                        connected={connected}
                    />
                </div>
                <div className="flex-1 min-h-0 px-6 pb-8 pt-4">
                    <div className="flex h-full min-h-0 flex-col items-stretch gap-6 lg:flex-row">
                        <div className="min-h-0 flex-1">
                            <div className="flex h-full min-h-0 flex-col rounded-3xl border border-slate-200/70 bg-white/70 p-4 shadow-sm backdrop-blur dark:border-slate-800/70 dark:bg-slate-900/70">
                                <div className="min-h-0 flex-1 overflow-y-auto pr-2">
                                    <PCGrid pcs={pcsArray} onSelectPc={handleSelectPc} />
                                </div>
                            </div>
                        </div>
                        {selectedPcId && (
                            <EventTimeline
                                pcId={selectedPcId}
                                onClose={handleCloseTimeline}
                                onOpenScreenshot={openScreenshotViewer}
                                onNotify={pushToast}
                            />
                        )}
                    </div>
                </div>
            </div>

            {activeScreenshot && (
                <ScreenshotViewer
                    screenshotPath={activeScreenshot.path}
                    timestamp={activeScreenshot.timestamp}
                    triggerEvent={activeScreenshot.trigger}
                    onClose={closeScreenshotViewer}
                    onNotify={pushToast}
                />
            )}

            <SettingsPanel
                open={showSettings}
                onClose={closeSettings}
                onSaved={refreshStats}
                onNotify={pushToast}
            />

            <div className="fixed right-6 top-6 z-50 space-y-2">
                {toasts.map((toast) => (
                    <div
                        key={toast.id}
                        className={`animate-rise rounded-xl px-4 py-3 shadow-lg ${toastClasses[toast.tone] || toastClasses.error
                            }`}
                    >
                        {toast.message}
                    </div>
                ))}
            </div>
        </div>
    );
}

export default App;
