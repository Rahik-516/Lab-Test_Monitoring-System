/**
 * Map alert severity levels to Tailwind CSS class sets.
 */
export const flagColors = {
    CLEAN: {
        border: "border-green-500 dark:border-green-400",
        bg: "bg-green-50 dark:bg-green-900/40",
        text: "text-green-700 dark:text-green-200",
        dot: "bg-green-400 dark:bg-green-300",
    },
    YELLOW: {
        border: "border-yellow-500 dark:border-yellow-400",
        bg: "bg-yellow-50 dark:bg-yellow-900/40",
        text: "text-yellow-700 dark:text-yellow-200",
        dot: "bg-yellow-400 dark:bg-yellow-300",
    },
    RED: {
        border: "border-red-500 dark:border-red-400",
        bg: "bg-red-50 dark:bg-red-900/40",
        text: "text-red-700 dark:text-red-200",
        dot: "bg-red-500 dark:bg-red-400",
        pulse: true,
    },
};
