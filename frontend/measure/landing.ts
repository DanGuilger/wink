// How smoothly the pigeon lands, on this machine.

import { test } from "@playwright/test";

for (const viewport of [
  { width: 1366, height: 768 },
  { width: 1920, height: 1080 },
]) {
  test(`${viewport.width} × ${viewport.height}`, async ({ page }, { project, title }) => {
    await page.setViewportSize(viewport);
    await page.addInitScript(recordFrames);
    await page.goto("/");
    const landed = page.locator('button[aria-disabled="false"]');
    const gaveUp = page.locator('.rooftop img[src*="pigeon"]');
    await landed.or(gaveUp).waitFor();

    const { typical, slow } = await page.evaluate(summary);
    const result = (await landed.isVisible())
      ? `${typical.toFixed(1)} ms per frame, 1 in 20 over ${slow.toFixed(1)} ms`
      : "too slow, shows the picture";
    console.log(`${project.name}, ${title}: ${result}`);
  });
}

// The two functions below run inside the page.

function recordFrames(): void {
  const frames: number[] = [];
  Object.assign(window, { frames });
  const request = window.requestAnimationFrame.bind(window);
  let last = 0;
  window.requestAnimationFrame = (draw) =>
    request((now) => {
      if (last) frames.push(now - last);
      last = now;
      draw(now);
    });
}

function summary(): { typical: number; slow: number } {
  const { frames } = window as unknown as { frames: number[] };
  const sorted = frames.slice(10).sort((a, b) => a - b); // the first ones compile shaders
  const at = (share: number) => sorted[Math.floor(sorted.length * share)] ?? Number.NaN;
  return { typical: at(0.5), slow: at(0.95) };
}
