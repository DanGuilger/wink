// The world of the browser tests: a few made-up sites, always with news from the last
// hours, and a made-up model. Nothing here is real.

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

/** A made-up model, which answers at once and only repeats what it was given. */
function tell(request: string): Record<string, boolean | string | Record<string, string>> {
  const kinds = request.match(/^TOPIC \d+/gm);
  if (kinds) return Object.fromEntries(kinds.map((_, i) => [`topic_${i + 1}`, "business"]));
  const sentences = request.match(/^SENTENCE \d+/gm);
  if (sentences) {
    return Object.fromEntries(sentences.map((_, i) => [`sentence_${i + 1}`, true]));
  }
  if (request.includes("SOURCE 1")) {
    const told = request
      .split("\n\nTell this story")[0]
      ?.split(/SOURCE \d+: .*\n/)
      .slice(1)
      .map((source) => source.trim().split("\n")) as string[][];
    const facts = told.map((lines) => lines[1] ?? "").join(" ");
    return {
      title: told[0]?.[0] ?? "",
      happened: `${facts} ${facts}`.split(" ").slice(0, 52).join(" "),
      context: facts,
      ahead: facts.split(" ").slice(0, 34).join(" "),
    };
  }
  // The day: the title and the first words of each story.
  const stories =
    request
      .split("\n\nThese are")[0]
      ?.split(/STORY \d+\n/)
      .slice(1) ?? [];
  return Object.fromEntries(
    stories.map((story, i) => {
      const told = (story.split("\n")[0] ?? "").replace(/^[^:]*: /, "");
      const [title = "", ...rest] = told.split(". ");
      return [`story_${i + 1}`, { news: title, more: rest.slice(0, 2).join(". ") }];
    }),
  );
}

createServer(async (request, response) => {
  const path = request.url?.slice(1) ?? "";
  if (!path) return void response.end("ready");
  if (path === "v1/models") {
    return void response.end(JSON.stringify({ data: [{ id: "gemma4:e2b" }] }));
  }
  if (path === "v1/chat/completions") {
    let body = "";
    for await (const part of request) body += part;
    const content = JSON.stringify(tell(JSON.parse(body).messages[1].content));
    return void response.end(JSON.stringify({ choices: [{ message: { content } }] }));
  }
  const stories = STORIES[path];
  if (!stories) return void response.writeHead(503).end();
  const items = stories.map(([title, summary], i) => {
    // No two at the same time, or their order would change from one run to the next.
    const minutes = Object.keys(STORIES).indexOf(path) * 5;
    const when = new Date(Date.now() - (i + 1) * HOUR - minutes * 60_000).toUTCString();
    const link = `http://127.0.0.1:4618/${path}/${i}`;
    return `<item><title>${title}</title><link>${link}</link><description>${summary}</description><pubDate>${when}</pubDate></item>`;
  });
  response.setHeader("Content-Type", "application/rss+xml");
  response.end(
    `<?xml version="1.0"?><rss version="2.0"><channel>${items.join("")}</channel></rss>`,
  );
}).listen(4618, "127.0.0.1");
