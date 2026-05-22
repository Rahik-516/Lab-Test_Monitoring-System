/**
 * Color-coded alert badge for a PC or event.
 */
import React from "react";
import { flagColors } from "../utils/flagColors.js";

const labelMap = {
    CLEAN: "Clean",
    YELLOW: "Warning",
    RED: "Critical",
};

/**
 * Render a severity badge for the given alert level.
 * @param {object} props - Component props.
 * @param {string} props.level - Alert severity.
 * @returns {JSX.Element} Alert badge.
 */
function AlertBadge({ level = "CLEAN" }) {
    const styles = flagColors[level] || flagColors.CLEAN;
    return (
        <span
            className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold ${styles.bg} ${styles.text}`}
        >
            <span className={`h-2 w-2 rounded-full ${styles.dot}`} />
            {labelMap[level] || level}
        </span>
    );
}

export default React.memo(AlertBadge);
