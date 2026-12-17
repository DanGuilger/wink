// The standard every screen of Wink has to meet, in every window. Use `inEveryWindow`
// for each new screen; the rules behind it are in docs/brand/layout.md.

import { expect, type Page, test } from "@playwright/test";

const WINDOWS = [
  { width: 400, height: 600, name: "the smallest window" },
  { width: 420, height: 1300, name: "a strip at the side of the screen" },
  { width: 640, height: 400, name: "200% zoom" },
  { width: 720, height: 600, name: "a small window" },
  { width: 860, height: 600, name: "just wide enough for two sides" },
  { width: 960, height: 1040, name: "half of a Full HD screen" },
  { width: 1000, height: 1400, name: "a screen on its side" },
  { width: 1280, height: 800, name: "the window Wink opens with" },
  { width: 1366, height: 720, name: "a modest laptop" },
  { width: 1920, height: 1080, name: "Full HD" },
  { width: 2560, height: 600, name: "a short and very wide window" },
  { width: 3440, height: 1440, name: "an ultrawide screen" },
  { width: 3840, height: 2160, name: "4K without scaling" },
];

const SKIES = { dawn: 6, day: 12, dusk: 18, night: 22 };

/** Checks a screen in every window: that everything fits, with its own words and with
    much longer ones, and that the words can be read under every sky. */
export function inEveryWindow(screen: string, open: (page: Page) => Promise<void>): void {
  for (const { name, ...size } of WINDOWS) {
    test(`${screen} fits ${name}, ${size.width} × ${size.height}`, async ({ page }) => {
      await page.setViewportSize(size);
      for (const [sky, hour] of Object.entries(SKIES)) {
        await page.clock.setFixedTime(new Date(2026, 0, 15, hour));
        await page.emulateMedia({ colorScheme: sky === "night" ? "dark" : "light" });
        await open(page);
        expect(await hardToRead(page), `words at ${sky}`).toEqual([]);
      }
      expect(await page.evaluate(findProblems), "with its own words").toEqual([]);

      await page.evaluate(stretchWords);
      await page.evaluate(() => new Promise((done) => setTimeout(done, 100)));
      expect(await page.evaluate(findProblems), "with 40% longer words").toEqual([]);
    });
  }
}

/** Compares each text with the darkest and lightest spots really drawn behind it. */
async function hardToRead(page: Page): Promise<string[]> {
  await page.addStyleTag({ content: "* { transition: none !important; }" });
  const hideWords = await page.addStyleTag({
    content: "* { color: transparent !important; }",
  });
  const behind = (await page.screenshot({ fullPage: true })).toString("base64");
  await hideWords.evaluate((style) => (style as Element).remove());
  return page.evaluate(findLowContrast, behind);
}

// The functions below run inside the page.

async function findLowContrast(screenshot: string): Promise<string[]> {
  const bytes = Uint8Array.from(atob(screenshot), (letter) => letter.charCodeAt(0));
  const picture = await createImageBitmap(new Blob([bytes]));
  const canvas = new OffscreenCanvas(picture.width, picture.height);
  const pen = canvas.getContext("2d", { willReadFrequently: true });
  if (!pen) return ["cannot read the screenshot"];
  pen.drawImage(picture, 0, 0);

  const brightness = (r: number, g: number, b: number) => {
    const [x, y, z] = [r, g, b].map((channel) => {
      const c = channel / 255;
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    }) as [number, number, number];
    return 0.2126 * x + 0.7152 * y + 0.0722 * z;
  };
  const contrast = (a: number, b: number) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);

  const problems: string[] = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const text = walker.currentNode as Text;
    const parent = text.parentElement;
    if (!text.data.trim() || !parent?.checkVisibility({ visibilityProperty: true })) continue;
    const range = document.createRange();
    range.selectNodeContents(text);
    const [r, g, b] = (getComputedStyle(parent).color.match(/[\d.]+/g) ?? []).map(Number);
    const ink = brightness(r ?? 0, g ?? 0, b ?? 0);
    const behind: number[] = [];
    for (const { left, top, width, height } of range.getClientRects()) {
      if (width < 1) continue;
      const { data } = pen.getImageData(left, top, width, Math.max(1, height));
      for (let i = 0; i < data.length; i += 4 * 7) {
        behind.push(brightness(data[i] ?? 0, data[i + 1] ?? 0, data[i + 2] ?? 0));
      }
    }
    behind.sort((x, y) => x - y);
    const spots = [0.02, 0.98].map((share) => behind[Math.floor(behind.length * share)] ?? ink);
    const worst = Math.min(...spots.map((spot) => contrast(ink, spot)));
    if (worst < 4.5) problems.push(`"${text.data.slice(0, 24)}" has ${worst.toFixed(1)}:1`);
  }
  return problems;
}

/** Other languages need more room than English: this is the usual worst case. */
function stretchWords(): void {
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const texts: Text[] = [];
  while (walker.nextNode()) texts.push(walker.currentNode as Text);
  for (const text of texts) {
    const words = text.data.trim();
    if (words) text.data = `${words} ${words.slice(0, Math.ceil(words.length * 0.4))}`;
  }
}

function findProblems(): string[] {
  const problems: string[] = [];
  const wide = window.innerWidth;
  if (document.documentElement.scrollWidth > wide) problems.push("scrolls sideways");

  // Every piece a person reads or presses, as it is seen on screen.
  const pieces = [...document.querySelectorAll<HTMLElement>("body *")]
    .filter((piece) => {
      const speaks = [...piece.childNodes].some(
        (node) => node.nodeType === Node.TEXT_NODE && node.textContent?.trim(),
      );
      const seen = piece.checkVisibility({ visibilityProperty: true });
      return seen && (speaks || piece.matches("button, a, input, [role=button]"));
    })
    .map((piece) => ({
      name: `"${piece.textContent?.trim().slice(0, 24)}"`,
      style: getComputedStyle(piece),
      box: piece.getBoundingClientRect(),
      piece,
    }));

  for (const { name, style, box, piece } of pieces) {
    if (box.left < 0 || box.right > wide) problems.push(`${name} leaves the window`);
    if (piece.scrollWidth > piece.clientWidth + 1) problems.push(`${name} is cut off`);
    if (Number.parseFloat(style.fontSize) < 14) problems.push(`${name} is under 14 px`);
    if (piece.matches("button") && box.height < 44) problems.push(`${name} is hard to press`);
  }

  const overlap = (a: DOMRect, b: DOMRect) =>
    a.left < b.right - 1 &&
    b.left < a.right - 1 &&
    a.top < b.bottom - 1 &&
    b.top < a.bottom - 1;
  for (const [i, a] of pieces.entries()) {
    for (const b of pieces.slice(i + 1)) {
      const nested = a.piece.contains(b.piece) || b.piece.contains(a.piece);
      if (!nested && overlap(a.box, b.box)) problems.push(`${a.name} is over ${b.name}`);
    }
  }

  // Things of one kind are one size, and their parts are on the same lines.
  const pages = [...document.querySelectorAll<HTMLElement>("article")];
  const sizes = new Set(pages.map((page) => Math.round(page.getBoundingClientRect().width)));
  if (sizes.size > 1) problems.push(`pages have ${sizes.size} widths`);
  const rows = Map.groupBy(pages, (page) => Math.round(page.getBoundingClientRect().top));
  for (const row of rows.values()) {
    const lines = row.map((page) =>
      [page, ...page.children]
        .filter((part) => part.getBoundingClientRect().height > 0)
        .flatMap((part) => {
          const { top: start, bottom } = part.getBoundingClientRect();
          return part === page ? [start, bottom] : start;
        })
        .map(Math.round)
        .join(" "),
    );
    if (new Set(lines).size > 1)
      problems.push(`neighbors do not line up: ${lines.join(" | ")}`);
  }

  // Where the pigeon stands in the studio's frame: see scene/rooftop.css.
  const frame = document.querySelector(".rooftop-frame")?.getBoundingClientRect();
  if (frame && frame.height > 0) {
    const pigeon = new DOMRect(
      frame.left + frame.width * 0.41,
      frame.top + window.scrollY + frame.height * 0.29,
      frame.width * 0.36,
      frame.height * 0.61,
    );
    if (pigeon.left < 0 || pigeon.right > wide || pigeon.top < 0) {
      problems.push("the pigeon is cut off");
    }
    if (pigeon.height < 130) problems.push("the pigeon is tiny");
    for (const { name, box } of pieces) {
      if (overlap(box, pigeon)) problems.push(`${name} is over the pigeon`);
    }
  }
  return problems;
}
