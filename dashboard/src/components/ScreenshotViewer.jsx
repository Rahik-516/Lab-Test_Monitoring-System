/**
 * Modal viewer for full-size screenshots.
 */
import React, { useEffect, useMemo, useState } from "react";
import config from "../../config.js";
import { formatTimestamp } from "../utils/timeFormat.js";

/**
 * Render the screenshot modal.
 * @param {object} props - Component props.
 * @param {string} props.screenshotPath - Screenshot file path.
 * @param {number} props.timestamp - Capture timestamp.
 * @param {string} props.triggerEvent - Trigger event name.
 * @param {() => void} props.onClose - Close handler.
 * @param {(message: string) => void} props.onNotify - Toast notifier.
 * @returns {JSX.Element|null} Modal element.
 */
function ScreenshotViewer({
    screenshotPath,
    timestamp,
    triggerEvent,
    onClose,
    onNotify,
}) {
    const [imageError, setImageError] = useState("");

    const imageUrl = useMemo(() => {
        if (!screenshotPath) {
            return "";
        }
        return `${config.API_BASE_URL}/screenshot?path=${encodeURIComponent(
            screenshotPath
        )}`;
    }, [screenshotPath]);

    useEffect(() => {
        if (!screenshotPath) {
            onNotify("Screenshot path is missing.");
        }
    }, [onNotify, screenshotPath]);

    useEffect(() => {
        /**
         * Handle Escape key presses to close the modal.
         * @param {KeyboardEvent} event - Keyboard event.
         */
        const handleKey = (event) => {
            if (event.key === "Escape") {
                onClose();
            }
        };
        window.addEventListener("keydown", handleKey);
        return () => window.removeEventListener("keydown", handleKey);
    }, [onClose]);

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-6">
            <div className="relative max-h-full w-full max-w-5xl overflow-hidden rounded-2xl bg-white shadow-2xl dark:bg-slate-900">
                <button
                    type="button"
                    onClick={onClose}
                    className="absolute right-4 top-4 rounded-full bg-black/70 px-3 py-1 text-xs font-semibold text-white"
                >
                    Close
                </button>
                <div className="flex max-h-[80vh] items-center justify-center bg-slate-900">
                    {imageUrl ? (
                        <img
                            src={imageUrl}
                            alt="Screenshot"
                            className="max-h-[80vh]"
                            onError={() => {
                                setImageError("Screenshot could not be loaded.");
                                onNotify("Failed to load screenshot image.");
                            }}
                        />
                    ) : (
                        <div className="p-10 text-sm text-slate-200">No screenshot available.</div>
                    )}
                </div>
                {imageError && (
                    <div className="border-t border-red-200 bg-red-50 px-6 py-3 text-sm text-red-700 dark:border-red-900/70 dark:bg-red-950/60 dark:text-red-200">
                        {imageError}
                    </div>
                )}
                <div className="border-t border-slate-200 bg-slate-50 px-6 py-4 text-sm text-slate-600 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300">
                    <div>Captured: {formatTimestamp(timestamp)}</div>
                    <div>Trigger: {triggerEvent}</div>
                </div>
            </div>
        </div>
    );
}

export default ScreenshotViewer;
