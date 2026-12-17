import { defineConfig } from "@playwright/test";

const PORT = 4619;

export default defineConfig({
  testDir: "e2e",
  workers: 1, // there is one Wink, and a test that sends it out changes what others see
  timeout: 60_000, // without a graphics card, the first drawing can take half of it
  forbidOnly: Boolean(process.env.CI),
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: { baseURL: `http://127.0.0.1:${PORT}`, trace: "retain-on-failure" },
  expect: { toHaveScreenshot: { maxDiffPixelRatio: 0.01 } },
  snapshotPathTemplate: "{testDir}/screenshots/{arg}{ext}",
  webServer: [
    { command: "node e2e/sites/server.ts", url: "http://127.0.0.1:4618" },
    {
      command: `uv run --project ../backend wink --no-window --forget --sites e2e/sites/sites.json --model http://127.0.0.1:4618/v1 --port ${PORT}`,
      url: `http://127.0.0.1:${PORT}/api/status`,
    },
  ],
});
