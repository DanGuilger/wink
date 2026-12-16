// The internet of the browser tests: a few made-up sites, always with news from the last
// hours. Nothing here is real.

import { createServer } from "node:http";

const HOUR = 3_600_000;

const STORIES: Record<string, [title: string, summary: string][]> = {
  morning: [
    [
      "Lumen phones will get seven years of updates",
      "Lumen says every phone it sells from March will receive seven years of updates. Until now the company promised only three.",
    ],
    [
      "Norvia bans phones in primary schools",
      "The parliament of Norvia voted to ban phones in primary schools from September. Teachers had asked for the rule for years.",
    ],
    [
      "Oakbridge library lends robots to its readers",
      "Anyone with a card can borrow a small teaching robot for two weeks. The waiting list already has 400 names.",
    ],
    ["Deals: Lumen Buds $40 off, chargers, more", "Save on headphones today."],
  ],
  gadget: [
    [
      "Lumen promises seven years of phone updates",
      "The promise covers the Lumen 9 and everything after it. Older phones keep the previous plan.",
    ],
    [
      "Tessel shows a battery that charges in four minutes",
      "Tessel showed a battery that goes from empty to 80% in four minutes. It will cost twice as much as a regular one.",
    ],
    [
      "Pocketwave radio returns after thirty years",
      "The little yellow radio is back with the same design and a modern receiver inside. It goes on sale in spring.",
    ],
  ],
  circuit: [
    [
      "Seven years of updates for Lumen phones",
      "Lumen follows its rivals with a longer promise. Repair shops welcomed the change and asked for spare parts too.",
    ],
    [
      "Norvia will ban phones in primary schools",
      "Norvia is the fourth country to pass such a rule this year. Parents can still reach schools by landline.",
    ],
    [
      "Tessel battery charges in four minutes, with a catch",
      "Independent tests found that the Tessel battery loses a tenth of its capacity in the first year.",
    ],
    [
      "Open source map of the ocean floor reaches halfway",
      "Volunteers have now mapped half of the ocean floor. The map is free for anyone to use.",
    ],
  ],
  harbor: [
    [
      "Harbor cranes learn to work in strong wind",
      "A new controller lets cranes keep working in winds that used to stop the port. It was tested for a year.",
    ],
    [
      "Small towns share one computer to save energy",
      "Eleven towns now run their services on a single shared computer. It uses a third of the energy.",
    ],
  ],
};

createServer((request, response) => {
  const site = request.url?.slice(1) ?? "";
  if (!site) return void response.end("ready");
  const stories = STORIES[site];
  if (!stories) return void response.writeHead(503).end();
  const items = stories.map(([title, summary], i) => {
    const when = new Date(Date.now() - (i + 1) * HOUR).toUTCString();
    const link = `http://127.0.0.1:4618/${site}/${i}`;
    return `<item><title>${title}</title><link>${link}</link><description>${summary}</description><pubDate>${when}</pubDate></item>`;
  });
  response.setHeader("Content-Type", "application/rss+xml");
  response.end(
    `<?xml version="1.0"?><rss version="2.0"><channel>${items.join("")}</channel></rss>`,
  );
}).listen(4618, "127.0.0.1");
