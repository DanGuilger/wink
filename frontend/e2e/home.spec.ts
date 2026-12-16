import { expect, type Page, test } from "@playwright/test";
import { inEveryWindow } from "./everyWindow.ts";

const practice = (page: Page) => page.getByRole("button", { name: "Practice the landing" });

async function openAt(page: Page, hour: number) {
  await page.clock.setFixedTime(new Date(2026, 0, 15, hour));
  await page.goto("/");
}

test.describe("the live pigeon", () => {
  // A small window, because test machines draw without a graphics card.
  test.use({ viewport: { width: 480, height: 320 } });

  test("lands, flies off when asked and lands again", async ({ page }) => {
    const problems: string[] = [];
    page.on("pageerror", (error) => problems.push(error.message));
    page.on("console", (line) => line.type() === "error" && problems.push(line.text()));
    await page.goto("/");

    await expect(practice(page)).toBeEnabled({ timeout: 30_000 });
    await practice(page).click();
    await expect(practice(page)).toBeDisabled();
    await expect(practice(page)).toBeEnabled({ timeout: 30_000 });

    expect(problems).toEqual([]);
  });

  test("becomes a picture where the browser cannot draw in 3D", async ({ page }) => {
    await page.addInitScript(() => {
      HTMLCanvasElement.prototype.getContext = () => null;
    });
    await page.goto("/");

    await expect(page.locator(".rooftop img")).toHaveAttribute("src", /pigeon/);
    await expect(page.locator("canvas")).toHaveCount(0);
    await expect(page.getByRole("heading")).toBeVisible();
  });
});

test("never talks to anything outside this computer", async ({ page }) => {
  const visited = new Set<string>();
  page.on("request", (request) => visited.add(new URL(request.url()).hostname));
  await page.goto("/");
  await page.waitForLoadState("networkidle");

  expect([...visited].filter(Boolean)).toEqual(["127.0.0.1"]);
});

test("shows its first words quickly on a slow processor", async ({ page }) => {
  const browser = await page.context().newCDPSession(page);
  // Four times slower is what Lighthouse uses for a modest device. Test machines in the
  // cloud are slow already, so the limit leaves them some room.
  await browser.send("Emulation.setCPUThrottlingRate", { rate: 4 });

  await page.goto("/");

  const firstWords = await page.evaluate(
    () =>
      new Promise<number>((resolve) => {
        new PerformanceObserver((list) => {
          const paint = list.getEntriesByName("first-contentful-paint")[0];
          if (paint) resolve(paint.startTime);
        }).observe({ type: "paint", buffered: true });
      }),
  );
  await expect(page.getByRole("heading")).toBeVisible();
  expect(firstWords).toBeLessThan(2500);
});

inEveryWindow("home", async (page) => {
  await page.goto("/");
  await expect(page.getByRole("status")).toContainText("Version");
});

test.describe("looks the way it was designed", () => {
  // The pictures were taken on Windows, and letters are drawn differently elsewhere.
  test.skip(process.platform !== "win32", "screenshots are compared on Windows");
  test.use({ contextOptions: { reducedMotion: "reduce" } });

  for (const { name, hour, size, theme } of [
    { name: "day", hour: 12, size: { width: 1440, height: 900 }, theme: "light" },
    { name: "night", hour: 22, size: { width: 1280, height: 720 }, theme: "dark" },
    { name: "phone", hour: 18, size: { width: 390, height: 844 }, theme: "light" },
  ] as const) {
    test(name, async ({ page }) => {
      await page.setViewportSize(size);
      await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
      await openAt(page, hour);
      await expect(page.getByRole("status")).toContainText("Version");
      await expect(page).toHaveScreenshot(`${name}.png`);
    });
  }
});
