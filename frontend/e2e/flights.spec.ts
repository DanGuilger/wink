// The pigeon in movement, in windows of every shape: there is only one, nothing cuts it,
// and it is always somewhere that makes sense.

import { expect, type Page, test } from "@playwright/test";

const WINDOWS = [
  { width: 400, height: 600 },
  { width: 420, height: 1100 },
  { width: 860, height: 600 },
  { width: 1280, height: 800 },
  { width: 1900, height: 560 },
];

const perch = (page: Page) =>
  page.evaluate(() => document.querySelector<HTMLElement>(".pigeon canvas")?.dataset.perch);

interface Sight {
  perch: string | undefined;
  canvases: number;
  /** The window's edges its drawing touches inside the window, where nothing should. */
  cut: string[];
  drawn: boolean;
}

/** Whether this machine turned out too slow for it, and a picture took its place. */
const gaveUp = (page: Page) => page.evaluate(() => !document.querySelector("canvas"));

/** Looks at what is really drawn, right after a frame. */
function look(page: Page): Promise<Sight> {
  return page.evaluate(
    () =>
      new Promise<Sight>((resolve) => {
        requestAnimationFrame(() => {
          const canvases = [...document.querySelectorAll("canvas")];
          const canvas = canvases[0];
          if (!canvas) {
            resolve({ perch: undefined, canvases: 0, cut: [], drawn: false });
            return;
          }
          const box = canvas.getBoundingClientRect();
          const copy = new OffscreenCanvas(Math.ceil(box.width), Math.ceil(box.height));
          const pen = copy.getContext("2d", { willReadFrequently: true });
          pen?.drawImage(canvas, 0, 0, copy.width, copy.height);
          const { width, height } = copy;
          const seen = (x: number, y: number, w: number, h: number) =>
            pen?.getImageData(x, y, w, h).data.some((value, i) => i % 4 === 3 && value > 40);
          const edges = {
            left: box.left > 1 && seen(0, 0, 1, height),
            right:
              box.right < document.documentElement.clientWidth - 1 &&
              seen(width - 1, 0, 1, height),
            top: box.top > 1 && seen(0, 0, width, 1),
            // On the rooftop its drawing ends where the roof does, with its shadow.
            bottom:
              canvas.dataset.perch !== "roof" &&
              box.bottom < window.innerHeight - 1 &&
              seen(0, height - 1, width, 1),
          };
          resolve({
            perch: canvas.dataset.perch,
            canvases: canvases.length,
            cut: Object.entries(edges)
              .filter(([, cut]) => cut)
              .map(([edge]) => edge),
            drawn: Boolean(seen(0, 0, width, height)),
          });
        });
      }),
  );
}

async function watch(page: Page, seconds: number): Promise<Sight[]> {
  const sights: Sight[] = [];
  const end = Date.now() + seconds * 1000;
  while (Date.now() < end) sights.push(await look(page));
  return sights;
}

for (const size of WINDOWS) {
  test(`one whole pigeon, ${size.width} × ${size.height}`, async ({ page }) => {
    test.setTimeout(120_000);
    await page.addInitScript(() => {
      // What was drawn stays readable, so the test can see it.
      const get = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (
        this: HTMLCanvasElement,
        kind: string,
        options?: object,
      ) {
        return get.call(this, kind, { ...options, preserveDrawingBuffer: true });
      } as typeof get;
    });
    await page.setViewportSize(size);
    await page.goto("/");
    await expect(page.getByRole("article").first()).toBeVisible({ timeout: 30_000 });
    await expect.poll(() => perch(page), { timeout: 30_000 }).toBe("roof");

    const sights: Sight[] = [];
    const go = async (top: number) => {
      await page.evaluate((to) => window.scrollTo(0, to), top);
      sights.push(...(await watch(page, 1.2)));
    };
    const perchesOn = (place: string, timeout = 20_000) =>
      expect
        .poll(async () => ((await gaveUp(page)) ? place : perch(page)), { timeout })
        .toBe(place);

    await go(5000);
    await perchesOn("railing");
    await go(0);
    await perchesOn("roof");
    await page.getByRole("button", { name: "Look again" }).click();
    sights.push(...(await watch(page, 4)));
    await perchesOn("roof", 60_000);

    if (await gaveUp(page)) {
      // Without it, everything else goes on working.
      await expect(page.getByRole("button", { name: "Look again" })).toBeEnabled();
      await expect(page.locator(".rooftop-picture")).toBeVisible();
      return;
    }

    expect(new Set(sights.map((sight) => sight.canvases))).toEqual(new Set([1]));
    expect(sights.flatMap((sight) => sight.cut)).toEqual([]);
    expect(sights.some((sight) => sight.perch === "air")).toBe(true);
    for (const sight of sights) {
      if (sight.perch === "roof" || sight.perch === "railing") continue;
      expect(["air", "away", undefined]).toContain(sight.perch);
    }
  });
}
