/**
 * PostCSS configuration: compile Tailwind locally so the dashboard needs no CDN
 * (this is an offline LAN tool).
 */
module.exports = {
    plugins: {
        tailwindcss: {},
        autoprefixer: {},
    },
};
