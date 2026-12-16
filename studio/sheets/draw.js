// Draws the printed sheet of every skin, or only the ones named:
//
//     pnpm sheets
//     pnpm sheets map airmail
//
// Uses the Chrome already on the machine and fetches the fonts from Google Fonts.

import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

const FONTS =
  "https://fonts.googleapis.com/css2" +
  "?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,700;1,6..72,400" +
  "&family=Schibsted+Grotesk:wght@500;700" +
  "&family=Homemade+Apple&family=Noto+Music&display=swap";
const FACES = [
  ["400 25px Newsreader", "a"],
  ["700 80px Newsreader", "a"],
  ["italic 400 40px Newsreader", "a"],
  ['500 34px "Schibsted Grotesk"', "a"],
  ['700 50px "Schibsted Grotesk"', "a"],
  ['58px "Homemade Apple"', "a"],
  ['88px "Noto Music"', "\u{1D11E}\u{1D122}"],
];

const skins = JSON.parse(
  await readFile(new URL("../skins/skins.json", import.meta.url), "utf8"),
);
const wanted = process.argv.length > 2 ? process.argv.slice(2) : Object.keys(skins);
const unknown = wanted.filter((name) => !(name in skins));
if (unknown.length) {
  console.error(`No such skin: ${unknown.join(", ")}. Try: ${Object.keys(skins).join(", ")}`);
  process.exit(1);
}

const browser = await chromium.launch({ channel: "chrome" });
try {
  const page = await browser.newPage();
  await page.setContent(`<link rel="stylesheet" href="${FONTS}">`, { waitUntil: "load" });
  const missing = await page.evaluate(async (faces) => {
    const loaded = await Promise.all(
      faces.map(([font, text]) => document.fonts.load(font, text)),
    );
    return faces.filter((_, i) => loaded[i].length === 0).map(([font]) => font);
  }, FACES);
  if (missing.length) throw new Error(`Fonts did not load: ${missing.join(", ")}`);

  await page.addScriptTag({ path: fileURLToPath(new URL("sheets.js", import.meta.url)) });
  for (const name of wanted) {
    const image = await page.evaluate(
      (sheet) => window.sheets[sheet]().canvas.toDataURL("image/jpeg", 0.9),
      name,
    );
    const file = new URL(`../skins/${name}.jpg`, import.meta.url);
    await writeFile(file, Buffer.from(image.split(",")[1], "base64"));
    console.log(`skins/${name}.jpg`);
  }
} finally {
  await browser.close();
}
