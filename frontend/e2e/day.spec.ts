import { expect, type Locator, type Page, test } from "@playwright/test";
import { inEveryWindow } from "./everyWindow.ts";

const topic = (page: Page, title: RegExp) =>
  page.getByRole("article").filter({ has: page.getByRole("heading", { name: title }) });
const lookAgain = (page: Page) => page.getByRole("button", { name: "Look again" });
const LUMEN = /updates/;

// Every test shares one Wink. Each one finds it at home, and nothing said about the news.
test.beforeEach(async ({ request }) => {
  const day = async () => (await request.get("/api/day")).json();
  await expect
    .poll(
      async () => {
        const { wink, told, to_tell } = await day();
        return wink === "back" && told >= to_tell;
      },
      { timeout: 30_000 },
    )
    .toBe(true);
  for (const { id, interested } of (await day()).topics) {
    if (interested === null) continue;
    await request.put(`/api/topics/${id}/interest`, { data: { interested: null } });
  }
});

async function open(page: Page): Promise<void> {
  await page.goto("/");
  await expect(topic(page, LUMEN)).toBeVisible({ timeout: 30_000 });
}

/** Presses, and takes it back afterwards: every test shares one Wink. */
async function say(page: Page, card: Locator, words: string): Promise<void> {
  const heard = page.waitForResponse((answer) => answer.url().includes("/interest"));
  await card.getByRole("button", { name: words }).click();
  expect((await heard).status()).toBe(204);
}

test("tells what happened, with what more sites tell first", async ({ page }) => {
  await open(page);

  const first = page.getByRole("article").first();
  await expect(first).toContainText("3 sites in 2 countries");
  await expect(first.getByRole("heading")).toHaveText(LUMEN);
  const summary = page.getByRole("region", { name: "Technology today" });
  await expect(summary).toContainText(/Lumen/);
  await expect(summary).toContainText("from 3 countries");
  await expect(page.getByText("Deals:")).toHaveCount(0);
});

test("unfolds a topic into the whole text, with its sources", async ({ page }) => {
  await open(page);
  const card = topic(page, /primary schools/);

  await card.getByRole("button", { name: "Tell me more" }).click();

  await expect(card.getByRole("link")).toHaveCount(2);
  await expect(card.getByRole("link").first()).toHaveAttribute("target", "_blank");
  await card.getByRole("button", { name: "Fold it back" }).click();
  await expect(card.getByRole("link")).toHaveCount(0);
});

test("remembers what interests the reader", async ({ page }) => {
  await open(page);
  await say(page, topic(page, /battery/), "Interests me");

  await page.reload();

  const kept = topic(page, /battery/).getByRole("button", { name: "Interests me" });
  await expect(kept).toHaveAttribute("aria-pressed", "true");
  await say(page, topic(page, /battery/), "Interests me");
});

test("lets a topic go, and brings it back", async ({ page }) => {
  await open(page);
  await say(page, topic(page, /cranes/), "Not for me");
  await expect(topic(page, /cranes/)).toHaveCount(0);

  const heard = page.waitForResponse((answer) => answer.url().includes("/interest"));
  await page.getByRole("button", { name: "Bring it back" }).click();
  await heard;

  await expect(topic(page, /cranes/)).toBeVisible();
});

test("stays at the top when the window gives the page its focus", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 600 });
  await open(page);

  await page.keyboard.press("Tab"); // what Windows does as the window opens

  await expect(page.getByRole("main")).toBeFocused();
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
});

test.describe("the live pigeon", () => {
  // A small window, because test machines draw without a graphics card.
  test.use({ viewport: { width: 480, height: 600 } });

  test("goes out when asked and comes back with the news", async ({ page }) => {
    test.setTimeout(90_000);
    const problems: string[] = [];
    page.on("pageerror", (error) => problems.push(error.message));
    page.on("console", (line) => line.type() === "error" && problems.push(line.text()));
    await open(page);

    await lookAgain(page).click();
    await expect(lookAgain(page)).toBeDisabled();

    await expect(lookAgain(page)).toBeEnabled({ timeout: 45_000 });
    await expect(topic(page, LUMEN)).toBeVisible();
    expect(problems).toEqual([]);
  });

  test("becomes a picture where the browser cannot draw in 3D", async ({ page }) => {
    await page.addInitScript(() => {
      HTMLCanvasElement.prototype.getContext = () => null;
    });
    await open(page);

    await expect(page.locator(".rooftop img")).toHaveAttribute("src", /pigeon/);
    await expect(page.locator("canvas")).toHaveCount(0);
  });
});

test("the window never talks to anything outside this computer", async ({ page }) => {
  const visited = new Set<string>();
  page.on("request", (request) => visited.add(new URL(request.url()).hostname));
  await open(page);
  await page.waitForTimeout(1000);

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
  expect(firstWords).toBeLessThan(2500);
});

inEveryWindow("the day", open);

/** A computer with nothing to write with, where Wink could open with Windows. */
async function openWithOffers(page: Page): Promise<void> {
  const setup = { missing: "everything", possible: true, gigabytes: 6.8, problem: "" };
  await page.route("**/api/model", (route) =>
    route.fulfill({ json: { ...setup, step: "model", got: 1.2, of: 4.6 } }),
  );
  await page.route("**/api/start", (route) =>
    route.fulfill({ json: { possible: true, on: false, asked: false } }),
  );
  await page.route("**/api/day", async (route) => {
    const day = await (await route.fetch()).json();
    const topics = day.topics.map((topic: object) => ({ ...topic, text: [], pending: false }));
    await route.fulfill({ json: { ...day, summary: [], topics, told: 0, to_tell: 0 } });
  });
  await open(page);
  await expect(page.getByRole("progressbar")).toBeVisible();
  await expect(page.getByRole("button", { name: "Open with Windows" })).toBeVisible();
}

inEveryWindow("what Wink offers", openWithOffers);

/** With something learned, corrected and to choose. The day behind it is not looked at. */
async function openTaste(page: Page): Promise<void> {
  const subject = (id: string, level = 0, corrected = false) => ({
    id,
    level,
    corrected,
    yes: 3,
    no: 0,
  });
  const traits = [
    subject("subject:computers", 1),
    subject("kind:law_or_government", 1),
    subject("name:Pocketwave", -1, true),
    subject("subject:telecom"),
    subject("subject:ai"),
  ];
  await page.route("**/api/day", async (route) => {
    const day = await (await route.fetch()).json();
    const liked = { why: ["subject:ai", "kind:law_or_government"] };
    await route.fulfill({
      json: { ...day, topics: day.topics.map((t: object) => ({ ...t, ...liked })) },
    });
  });
  await page.route("**/api/taste", (route) => route.fulfill({ json: { answers: 12, traits } }));
  await open(page);
  await page.getByRole("button", { name: "What I learned about you" }).click();
  await expect(page.getByRole("group", { name: "Pocketwave" })).toBeVisible();
  // The check reads what is drawn, and part of a tall sheet is out of sight until it scrolls.
  await page.addStyleTag({
    content: `main > :not(dialog) { display: none !important; }
      dialog { position: absolute !important; margin: 0 auto !important;
        max-height: none !important; animation: none !important; }`,
  });
  await page.evaluate(() => window.scrollTo(0, 0));
}

inEveryWindow("what Wink learned", openTaste);

test("an unfolded topic fits a small window", async ({ page }) => {
  await page.setViewportSize({ width: 400, height: 600 });
  await open(page);
  await topic(page, LUMEN).getByRole("button", { name: "Tell me more" }).click();

  const sideways = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(sideways).toBeLessThanOrEqual(0);
});

test.describe("looks the way it was designed", () => {
  // The pictures were taken on Windows, and letters are drawn differently elsewhere.
  test.skip(process.platform !== "win32", "screenshots are compared on Windows");

  for (const { name, hour, size, theme } of [
    { name: "day", hour: 12, size: { width: 1440, height: 900 }, theme: "light" },
    { name: "night", hour: 22, size: { width: 1280, height: 720 }, theme: "dark" },
    { name: "phone", hour: 18, size: { width: 390, height: 844 }, theme: "light" },
  ] as const) {
    test(name, async ({ page }) => {
      await page.setViewportSize(size);
      await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
      await page.clock.setFixedTime(new Date(2026, 0, 15, hour));
      await open(page);
      await page.evaluate(() => document.fonts.ready);
      await expect(page).toHaveScreenshot(`${name}.png`, {
        fullPage: true,
        mask: [page.locator(".topic-told")], // it says how long ago
      });
    });
  }
});
