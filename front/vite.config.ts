import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// В dev-режиме запросы /api проксируются на backend (FastAPI по умолчанию на :8000).
// Если backend на другом адресе — задайте VITE_API_URL или поменяйте target.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://localhost:8000" } },
});
