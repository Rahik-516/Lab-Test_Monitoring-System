/**
 * Top status bar for session metadata and controls.
 */
import React, { useEffect, useState } from "react";
import config from "../../config.js";

/**
 * Render the status bar.
 * @param {object} props - Component props.
 * @param {string} props.sessionName - Session title.
 * @param {(name: string) => void} props.onSessionNameChange - Rename handler.
 * @param {boolean} props.sessionActive - Session active state.
 * @param {() => void} props.onToggleSession - Start/stop session handler.
 * @param {() => void} props.onExport - Export handler.
 * @param {() => void} props.onOpenSettings - Settings handler.
 * @param {string} props.theme - Active theme.
 * @param {string} props.resolvedTheme - Resolved theme when using system mode.
 * @param {() => void} props.onToggleTheme - Theme toggle handler.
 * @param {object} props.stats - Stats payload.
 * @param {boolean} props.connected - WebSocket connection state.
 * @returns {JSX.Element} Status bar element.
 */
function StatusBar({
    sessionName,
    onSessionNameChange,
    sessionActive,
    onToggleSession,
    onExport,
    onOpenSettings,
    theme,
    resolvedTheme,
    onToggleTheme,
    stats,
    connected,
}) {
    const [now, setNow] = useState(Date.now());
    const [editing, setEditing] = useState(false);
    const [draftName, setDraftName] = useState(sessionName);

    useEffect(() => {
        const timer = setInterval(() => setNow(Date.now()), config.CLOCK_TICK_MS);
        return () => clearInterval(timer);
    }, []);

    useEffect(() => {
        setDraftName(sessionName);
    }, [sessionName]);

    /**
     * Commit the current draft session name.
     */
    const commitName = () => {
        const cleaned = draftName.trim();
        if (cleaned) {
            onSessionNameChange(cleaned);
        }
        setEditing(false);
    };

    const themeLabel = theme === "system"
        ? "Theme: System"
        : theme === "dark"
            ? "Theme: Dark"
            : "Theme: Light";
    const themeHint = theme === "system"
        ? `System (${resolvedTheme === "dark" ? "Dark" : "Light"})`
        : themeLabel.replace("Theme: ", "");

    return (
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200/80 bg-white/80 px-6 py-4 shadow-sm backdrop-blur-xl dark:border-slate-800/80 dark:bg-slate-950/70">
            <div className="flex flex-wrap items-center gap-4">
                <div>
                    {editing ? (
                        <input
                            value={draftName}
                            onChange={(event) => setDraftName(event.target.value)}
                            onBlur={commitName}
                            onKeyDown={(event) => event.key === "Enter" && commitName()}
                            className="rounded-md border border-slate-300 bg-white px-2 py-1 text-lg font-semibold text-ink shadow-sm focus:outline-none focus:ring-2 focus:ring-teal/40 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                        />
                    ) : (
                        <h1
                            className="font-display text-xl font-semibold text-ink dark:text-slate-100"
                            onDoubleClick={() => setEditing(true)}
                        >
                            {sessionName}
                        </h1>
                    )}
                    <p className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
                        {new Date(now).toLocaleTimeString()}
                    </p>
                </div>
                <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                    <span className={`h-2 w-2 rounded-full ${connected ? "bg-green-500" : "bg-gray-400"}`} />
                    {connected ? "Server connected" : "Reconnecting"}
                </div>
                <div className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-semibold text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200">
                    {sessionActive ? "Session active" : "Session idle"}
                </div>
            </div>

            <div className="flex flex-wrap items-center gap-4">
                <div className="flex flex-wrap items-center gap-3 text-sm text-slate-600 dark:text-slate-300">
                    <span>Total PCs: {stats.total_pcs || 0}</span>
                    <span>Connected: {stats.connected_pcs || 0}</span>
                    <span className="text-ember">Red: {stats.red_flags || 0}</span>
                    <span className="text-amber">Yellow: {stats.yellow_flags || 0}</span>
                </div>
                <div className="flex items-center gap-2">
                    <button
                        type="button"
                        onClick={onToggleSession}
                        className={`rounded-full px-4 py-2 text-xs font-semibold text-white ${sessionActive ? "bg-ember" : "bg-teal"
                            }`}
                    >
                        {sessionActive ? "End Session" : "Start Session"}
                    </button>
                    <button
                        type="button"
                        onClick={onOpenSettings}
                        className="rounded-full border border-slate-300 px-3 py-1 text-xs font-semibold text-slate-600 dark:border-slate-700 dark:text-slate-200"
                    >
                        Settings
                    </button>
                    <button
                        type="button"
                        onClick={onExport}
                        className="rounded-full bg-teal px-4 py-2 text-xs font-semibold text-white"
                    >
                        Export Session
                    </button>
                    <button
                        type="button"
                        onClick={onToggleTheme}
                        className="rounded-full border border-slate-300 px-3 py-1 text-xs font-semibold text-slate-600 dark:border-slate-700 dark:text-slate-200"
                        aria-pressed={resolvedTheme === "dark"}
                        title={themeHint}
                    >
                        {themeLabel}
                    </button>
                </div>
            </div>
        </header>
    );
}

export default StatusBar;
