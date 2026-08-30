/**
 * Vite configuration for the Lab Exam Monitor dashboard.
 *
 * `base: "./"` makes the production build use relative asset URLs so the bundle
 * loads correctly from Electron's `file://` protocol. The dev server runs on the
 * fixed port the Electron main process expects.
 */
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
    base: "./",
    plugins: [react()],
    server: {
        port: 5173,
        strictPort: true,
    },
    build: {
        outDir: "dist",
        emptyOutDir: true,
    },
});
