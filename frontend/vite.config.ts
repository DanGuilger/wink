import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import { brandTokens } from "./tokens.ts";

export default defineConfig({
  plugins: [react(), brandTokens()],
  server: {
    host: "127.0.0.1",
    proxy: { "/api": "http://127.0.0.1:4610" },
    fs: { allow: [".."] }, // the brand and the skins live outside this folder
  },
  build: { chunkSizeWarningLimit: 1000 }, // the real limit is in .size-limit.json
  test: {
    environment: "jsdom",
    include: ["tests/**/*.test.{ts,tsx}"],
    setupFiles: ["tests/setup.ts"],
    coverage: { include: ["src/**"], reporter: ["text-summary"] },
  },
});
