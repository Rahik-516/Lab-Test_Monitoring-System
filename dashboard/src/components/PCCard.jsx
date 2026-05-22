/**
 * Individual PC status card.
 */
import React, { useCallback, useState } from "react";
import config from "../../config.js";
import AlertBadge from "./AlertBadge.jsx";
import { flagColors } from "../utils/flagColors.js";

/**
 * Truncate a string to a maximum length with an ellipsis.
 * @param {string} value - Input string.
 * @param {number} max - Maximum characters.
 * @returns {string} Truncated string.
 */
function truncate(value, max) {
    if (!value) {
        return "";
    }
    if (value.length <= max) {
        return value;
    }
    return `${value.slice(0, max - 3)}...`;
}

/**
 * Render a single PC card.
 * @param {object} props - Component props.
 * @param {object} props.pc - PC data object.
 * @param {(pcId: string) => void} props.onClick - Click handler.
 * @returns {JSX.Element} PC card.
 */
function PCCard({ pc, onClick }) {
    const [imageFailed, setImageFailed] = useState(false);
    const styles = flagColors[pc.flag_level] || flagColors.CLEAN;
    const statusDot = pc.status === "CONNECTED" ? "bg-green-500" : "bg-gray-400";
    const hasScreenshot = pc.latest_screenshot_path && !imageFailed;
    const screenshotUrl = hasScreenshot
        ? `${config.API_BASE_URL}/screenshot?path=${encodeURIComponent(
            pc.latest_screenshot_path
        )}`
        : "";

    /**
     * Handle card clicks by forwarding the PC id.
     */
    const handleClick = useCallback(() => {
        onClick(pc.pc_id);
    }, [onClick, pc.pc_id]);

    /**
     * Handle failed image loads by showing the placeholder.
     */
    const handleImageError = useCallback(() => {
        setImageFailed(true);
    }, []);

    return (
        <button
            type="button"
            onClick={handleClick}
            className={`relative animate-rise rounded-2xl border-2 bg-white/70 p-4 text-left shadow-lg backdrop-blur dark:bg-slate-900/70 ${styles.border} ${pc.pulse && styles.pulse ? "pulse-alert" : ""
                }`}
        >
            <div className="flex items-start justify-between">
                <div>
                    <div className="flex items-center gap-2">
                        <span className={`h-2.5 w-2.5 rounded-full ${statusDot}`} />
                        <span className="font-display text-lg font-semibold text-ink dark:text-slate-100">
                            {pc.student_id || pc.pc_id}
                        </span>
                    </div>
                    <p className="mt-1 text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
                        Computer: {pc.pc_id}
                    </p>
                    {pc.client_ip && (
                        <p className="text-xs uppercase tracking-wide text-slate-400 dark:text-slate-500">
                            IP: {pc.client_ip}
                        </p>
                    )}
                    <p className="mt-1 text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
                        {pc.status}
                    </p>
                </div>
                <AlertBadge level={pc.flag_level} />
            </div>

            <div className="mt-4 space-y-2">
                <p className="text-sm text-slate-700 dark:text-slate-200">
                    <span className="text-slate-500 dark:text-slate-400">Active:</span>{" "}
                    {truncate(pc.last_window_title || "No window captured", 30)}
                </p>
                <div className="h-[90px] w-full overflow-hidden rounded-xl bg-slate-100 dark:bg-slate-800">
                    {hasScreenshot ? (
                        <img
                            src={screenshotUrl}
                            alt="Latest screenshot"
                            className="h-full w-full object-cover"
                            onError={handleImageError}
                        />
                    ) : (
                        <div className="flex h-full w-full items-center justify-center text-xs text-slate-400 dark:text-slate-500">
                            No screenshot yet
                        </div>
                    )}
                </div>
            </div>

            {pc.event_count > 0 && (
                <div className="absolute right-3 top-3 rounded-full bg-yellow-400 px-2 py-1 text-xs font-bold text-slate-900">
                    {pc.event_count}
                </div>
            )}
        </button>
    );
}

export default React.memo(PCCard);
