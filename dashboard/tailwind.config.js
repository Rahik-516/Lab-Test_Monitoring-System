/**
 * Tailwind CSS configuration for Vite builds.
 *
 * This is the single source of truth for the dashboard theme (previously
 * duplicated in an inline CDN config inside index.html).
 */
module.exports = {
    content: ["./index.html", "./src/**/*.{js,jsx}"],
    darkMode: "class",
    theme: {
        extend: {
            colors: {
                ink: "#1f2a2c",
                paper: "#f7f2e8",
                teal: "#0f766e",
                amber: "#f59e0b",
                ember: "#dc2626",
            },
            fontFamily: {
                // Offline-safe stacks: preferred faces fall back to system fonts
                // so the tool never depends on a font CDN.
                display: ["Fraunces", "Georgia", "Times New Roman", "serif"],
                body: ["Sora", "system-ui", "Segoe UI", "sans-serif"],
            },
        },
    },
    plugins: [],
};
