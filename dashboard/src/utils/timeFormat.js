/**
 * Timestamp formatting helpers for the dashboard.
 */
const formatter = new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "medium",
});

/**
 * Format a Unix epoch float into a locale-aware string.
 * @param {number} timestamp - Unix epoch float.
 * @returns {string} Formatted timestamp string.
 */
export function formatTimestamp(timestamp) {
    if (!timestamp || Number.isNaN(Number(timestamp))) {
        return "";
    }
    return formatter.format(new Date(timestamp * 1000));
}
