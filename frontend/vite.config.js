import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Requests to /api/* go to the FastAPI backend, so no CORS setup is needed in development.
const target = process.env.API_URL || "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": { target, changeOrigin: true, rewrite: (p) => p.replace(/^\/api/, "") } },
  },
});
