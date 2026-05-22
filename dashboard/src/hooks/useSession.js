/**
 * Session state management hook for dashboard PC data.
 */
import { useCallback, useMemo, useState } from "react";

/**
 * Normalize a PC object with defaults.
 * @param {object} pc - Raw PC object.
 * @returns {object} Normalized PC object.
 */
function normalizePc(pc) {
    return {
        pc_id: pc.pc_id,
        hostname: pc.hostname || pc.pc_id,
        student_id: pc.student_id || "",
        client_ip: pc.client_ip || "",
        status: pc.status || "DISCONNECTED",
        flag_level: pc.flag_level || "CLEAN",
        last_heartbeat: pc.last_heartbeat || 0,
        connected_at: pc.connected_at || 0,
        event_count: pc.event_count || 0,
        last_window_title: pc.last_window_title || "",
        latest_screenshot_path: pc.latest_screenshot_path || "",
        latest_screenshot_at: pc.latest_screenshot_at || 0,
        pulse: pc.pulse || false,
    };
}

/**
 * Manage the in-memory session state for connected PCs.
 * @returns {object} Session state helpers.
 */
export function useSession() {
    const [pcsMap, setPcsMap] = useState(new Map());

    /**
     * Replace the current PC map with a new snapshot.
     * @param {Array<object>} pcs - Array of PC objects.
     */
    const setFromSnapshot = useCallback((pcs) => {
        const nextMap = new Map();
        pcs.forEach((pc) => {
            nextMap.set(pc.pc_id, normalizePc(pc));
        });
        setPcsMap(nextMap);
    }, []);

    /**
     * Update a single PC by ID using an updater function.
     * @param {string} pcId - PC identifier.
     * @param {(pc: object) => object} updater - Update function.
     */
    const updatePc = useCallback((pcId, updater) => {
        setPcsMap((prev) => {
            const next = new Map(prev);
            const current = next.get(pcId) || normalizePc({ pc_id: pcId });
            next.set(pcId, normalizePc(updater(current)));
            return next;
        });
    }, []);

    /**
     * Insert or update a PC entry.
     * @param {object} pc - PC object.
     */
    const upsertPc = useCallback((pc) => {
        setPcsMap((prev) => {
            const next = new Map(prev);
            next.set(pc.pc_id, normalizePc(pc));
            return next;
        });
    }, []);

    /**
     * Remove a PC entry by ID.
     * @param {string} pcId - PC identifier.
     */
    const removePc = useCallback((pcId) => {
        setPcsMap((prev) => {
            const next = new Map(prev);
            next.delete(pcId);
            return next;
        });
    }, []);

    const pcsArray = useMemo(() => Array.from(pcsMap.values()), [pcsMap]);

    return {
        pcsMap,
        pcsArray,
        setFromSnapshot,
        updatePc,
        upsertPc,
        removePc,
    };
}
