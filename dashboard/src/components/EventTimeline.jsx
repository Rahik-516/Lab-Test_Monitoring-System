/**
 * Event timeline drawer for a selected PC.
 */
import React, { useCallback, useEffect, useState } from "react";
import config from "../../config.js";
import AlertBadge from "./AlertBadge.jsx";
import { formatTimestamp } from "../utils/timeFormat.js";

const eventLabels = {
    CLIPBOARD_COPY: "Clipboard copy",
    WINDOW_SWITCH: "Window switch",
    PROCESS_STARTED: "Process started",
    PROCESS_KILLED: "Process killed",
    AGENT_KILLED_DETECTED: "Agent killed",
    HEARTBEAT_TIMEOUT: "Heartbeat timeout",
    SCREENSHOT: "Screenshot",
};

/**
 * Build a human-readable description for an event.
 * @param {object} event - Event record.
 * @returns {string} Description text.
 */
function describeEvent(event) {
    if (event.event_type === "CLIPBOARD_COPY") {
        return `Clipboard copy from ${event.data?.source_window || "unknown"}`;
    }
    if (event.event_type === "WINDOW_SWITCH") {
        return `Window: ${event.data?.window_title || "unknown"}`;
    }
    if (event.event_type === "PROCESS_STARTED") {
        return `Process started: ${event.data?.process_name || "unknown"}`;
    }
    if (event.event_type === "PROCESS_KILLED") {
        return "Monitor process terminated";
    }
    if (event.event_type === "SCREENSHOT") {
        return `Screenshot captured (${event.data?.trigger || "unknown"})`;
    }
    return eventLabels[event.event_type] || event.event_type;
}

/**
 * Render the event timeline drawer.
 * @param {object} props - Component props.
 * @param {string} props.pcId - Selected PC id.
 * @param {() => void} props.onClose - Close handler.
 * @param {(payload: object) => void} props.onOpenScreenshot - Screenshot open handler.
 * @param {(message: string) => void} props.onNotify - Toast notifier.
 * @returns {JSX.Element} Timeline drawer.
 */
function EventTimeline({ pcId, onClose, onOpenScreenshot, onNotify }) {
    const [events, setEvents] = useState([]);

    /**
     * Fetch events for the selected PC.
     */
    const loadEvents = useCallback(async () => {
        try {
            const response = await fetch(`${config.API_BASE_URL}/pcs/${pcId}/events`);
            if (!response.ok) {
                throw new Error(`Request failed with ${response.status}`);
            }
            const data = await response.json();
            setEvents(Array.isArray(data) ? data : []);
        } catch (error) {
            onNotify(`Failed to load events: ${error.message}`);
        }
    }, [onNotify, pcId]);

    useEffect(() => {
        loadEvents();
    }, [loadEvents]);

    /**
     * Open the screenshot modal for a specific event.
     * @param {object} event - Event record.
     */
    const handleOpenScreenshot = useCallback(
        (event) => {
            onOpenScreenshot({
                path: event.data?.file_path,
                timestamp: event.timestamp,
                trigger: event.data?.trigger || event.event_type,
            });
        },
        [onOpenScreenshot]
    );

    return (
        <aside className="flex h-full min-h-0 w-full flex-shrink-0 flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white/80 p-4 shadow-lg backdrop-blur dark:border-slate-800 dark:bg-slate-900/80 lg:w-[360px]">
            <div className="shrink-0 flex items-center justify-between">
                <h2 className="font-display text-lg font-semibold text-ink dark:text-slate-100">
                    Events for {pcId}
                </h2>
                <button
                    type="button"
                    onClick={onClose}
                    className="rounded-full border border-slate-300 px-3 py-1 text-xs font-semibold text-slate-600 dark:border-slate-700 dark:text-slate-200"
                >
                    Close
                </button>
            </div>

            <div className="mt-4 min-h-0 flex-1 space-y-4 overflow-y-auto pr-2 pb-1">
                {events.map((event) => (
                    <div
                        key={event.id || `${event.event_type}-${event.timestamp}`}
                        className="rounded-xl border border-slate-200 bg-white p-3 shadow-sm dark:border-slate-800 dark:bg-slate-950"
                    >
                        <div className="flex items-center justify-between">
                            <span className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
                                {eventLabels[event.event_type] || event.event_type}
                            </span>
                            <AlertBadge level={event.flag_level || "CLEAN"} />
                        </div>
                        <p className="mt-2 text-sm text-slate-700 dark:text-slate-200">
                            {describeEvent(event)}
                        </p>
                        <p className="mt-1 text-xs text-slate-400 dark:text-slate-500">
                            {formatTimestamp(event.timestamp)}
                        </p>
                        {event.event_type === "SCREENSHOT" && event.data?.file_path && (
                            <button
                                type="button"
                                onClick={() => handleOpenScreenshot(event)}
                                className="mt-3 inline-flex items-center rounded-full bg-teal px-3 py-1 text-xs font-semibold text-white"
                            >
                                View screenshot
                            </button>
                        )}
                    </div>
                ))}
            </div>
        </aside>
    );
}

export default EventTimeline;
