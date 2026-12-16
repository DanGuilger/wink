import { defineConfig } from "@playwright/test";

const PORT = 4621;

/** Measures, instead of testing: `pnpm build`, then `pnpm measure`. Needs Google Chrome. */
export default defineConfig({
  testDir: ".",
  testMatch: "landing.ts",
  workers: 1,
  timeout: 60_000,
  reporter: [["line"]],
  use: { baseURL: `http://127.0.0.1:${PORT}`, channel: "chrome" },
  projects: [
    {
      name: "graphics card",
      use: { launchOptions: { args: ["--enable-gpu", "--ignore-gpu-blocklist"] } },
    },
    {
      name: "processor only",
      use: {
        launchOptions: {
          args: ["--disable-gpu", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
        },
      },
    },
  ],
  webServer: {
    command: `uv run --project ../../backend wink --no-browser --port ${PORT}`,
    url: `http://127.0.0.1:${PORT}/api/status`,
  },
});
