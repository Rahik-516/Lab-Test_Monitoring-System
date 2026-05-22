/**
 * Responsive grid of PC cards for the dashboard.
 */
import React, { useMemo } from "react";
import PCCard from "./PCCard.jsx";

const severityRank = { RED: 0, YELLOW: 1, CLEAN: 2 };

/**
 * Compute a sort rank for a PC based on severity and status.
 * @param {object} pc - PC object.
 * @returns {number} Sort rank.
 */
function getRank(pc) {
    const base = severityRank[pc.flag_level] ?? 3;
    const statusPenalty = pc.status === "DISCONNECTED" ? 10 : 0;
    return base + statusPenalty;
}

/**
 * Render a grid of PC cards.
 * @param {object} props - Component props.
 * @param {Array<object>} props.pcs - Array of PCs.
 * @param {(pcId: string) => void} props.onSelectPc - Selection handler.
 * @returns {JSX.Element} PC grid.
 */
function PCGrid({ pcs, onSelectPc }) {
    const sorted = useMemo(
        () => [...pcs].sort((a, b) => getRank(a) - getRank(b)),
        [pcs]
    );

    if (!sorted.length) {
        return (
            <div className="flex h-full items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white/40 p-12 text-slate-500 dark:border-slate-700 dark:bg-slate-900/50 dark:text-slate-400">
                No students connected
            </div>
        );
    }

    return (
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-5">
            {sorted.map((pc) => (
                <PCCard key={pc.pc_id} pc={pc} onClick={onSelectPc} />
            ))}
        </div>
    );
}

export default PCGrid;
