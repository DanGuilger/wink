import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import type { Learned, ModelSetup, Start, Trait } from "../src/api/useAsked.ts";
import type { Day, Topic } from "../src/api/useDay.ts";
import { DayScreen } from "../src/day/DayScreen.tsx";

const topic = (id: string, sources = 1, changes: Partial<Topic> = {}): Topic => ({
  id,
  title: `Topic ${id}`,
  glance: `What happened with ${id}.`,
  text: [`Why ${id} happened.`, `What comes after ${id}.`],
  language: "en",
  pending: false,
  sources,
  countries: 1,
  latest: new Date().toISOString(),
  interested: null,
  why: [],
  tellings: Array.from({ length: sources }, (_, i) => ({
    source: `Site ${i + 1}`,
    title: `${id} as site ${i + 1} tells it`,
    glance: "",
    link: `https://site-${i + 1}.example/${id}`,
    language: "en",
    published: new Date().toISOString(),
  })),
  ...changes,
});

const trait = (id: string, changes: Partial<Trait> = {}): Trait => ({
  id,
  level: 0,
  yes: 0,
  no: 0,
  corrected: false,
  ...changes,
});

const back = (...topics: Topic[]): Day => ({
  wink: "back",
  sites: 160,
  countries: 30,
  visited: 160,
  to_tell: 0,
  told: 0,
  read: 1341,
  updated: new Date().toISOString(),
  online: true,
  silent: [],
  summary: ["The first half of the day.", "And the second."],
  topics,
});

let answer: Day | undefined;
let setup: ModelSetup;
let start: Start;
let learned: Learned;
let said: [url: string, body: unknown][];

beforeEach(() => {
  said = [];
  // The browser of these tests has no dialogs.
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true;
  };
  HTMLDialogElement.prototype.close = function () {
    this.open = false;
    this.dispatchEvent(new Event("close"));
  };
  learned = { answers: 0, traits: [trait("subject:ai"), trait("subject:phones")] };
  start = { possible: false, on: false, asked: false };
  setup = {
    missing: "everything",
    possible: true,
    gigabytes: 6.8,
    step: "idle",
    got: 0,
    of: 0,
    problem: "",
  };
  vi.useFakeTimers();
  vi.stubGlobal("matchMedia", () => ({
    matches: true, // reduced motion: the scene is a picture, and needs no graphics
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }));
  vi.stubGlobal("fetch", async (request: Request) => {
    if (!answer) throw new TypeError("Failed to fetch");
    if (request.method === "PUT") {
      const path = new URL(request.url).pathname;
      said.push([decodeURIComponent(path), await request.json()]);
      if (path.startsWith("/api/taste")) return Response.json(learned);
      if (path === "/api/start") return Response.json({ ...start, asked: true });
      return new Response(null, { status: 204 });
    }
    const about = new URL(request.url).pathname;
    if (about === "/api/model") {
      if (request.method !== "GET") said.push([about, request.method]);
      return Response.json(setup);
    }
    if (about.startsWith("/api/taste")) {
      if (request.method !== "GET") said.push([decodeURIComponent(about), request.method]);
      return Response.json(learned);
    }
    return Response.json(about === "/api/start" ? start : answer);
  });
});

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));

async function open(day: Day | undefined) {
  answer = day;
  const screen_ = render(<DayScreen />);
  await pass(0);
  return screen_;
}

test("sums up the day first, and says how much it read", async () => {
  await open(back(topic("a", 3, { countries: 2 }), topic("b")));

  const summary = screen.getByRole("region", { name: "Technology today" });
  expect(summary).toHaveTextContent("The first half of the day.And the second.");
  expect(within(summary).getByRole("status")).toHaveTextContent(
    "1,341 stories from 30 countries",
  );
  const [first, second] = screen.getAllByRole("article");
  expect(first).toHaveTextContent("3 sites in 2 countries");
  expect(second).toHaveTextContent("Told by Site 1");
});

test("without a model, the day is in the words of the sites, and it says so", async () => {
  const bare = { text: [] };
  await open({ ...back(topic("a", 2, bare), topic("b", 1, bare)), summary: [] });

  const summary = screen.getByRole("region", { name: "Technology today" });
  expect(summary).toHaveTextContent("What happened with a.What happened with b.");
  expect(summary).toHaveTextContent("nothing on this computer for me to write with");
});

test("counts the sites while it is out, and shows the news when it is back", async () => {
  await open({ ...back(), wink: "out", visited: 12 });
  expect(screen.getByRole("status")).toHaveTextContent("12 of 160 sites so far");

  answer = back(topic("a"));
  await pass(1000);

  expect(screen.getByRole("article")).toHaveTextContent("Topic a");
});

test("while it is still writing, it says whose words these are", async () => {
  const bare = { text: [] };
  await open({ ...back(topic("a", 2, bare)), summary: [], to_tell: 8, told: 3 });
  const summary = screen.getByRole("region", { name: "Technology today" });
  expect(summary).toHaveTextContent("Mine are on the way: 3 of 8");

  answer = { ...(answer as Day), summary: ["All of it, told."], told: 8 };
  await pass(1000);

  expect(summary).toHaveTextContent("All of it, told.");
});

test("topics already told need no excuse while the day as a whole is missing", async () => {
  await open({ ...back(topic("a"), topic("b")), summary: [], to_tell: 8, told: 8 });

  const summary = screen.getByRole("region", { name: "Technology today" });
  expect(summary).toHaveTextContent("What happened with a.What happened with b.");
  expect(summary).not.toHaveTextContent("words");
});

test("says how far the writing is", async () => {
  await open({ ...back(topic("a")), wink: "out", to_tell: 8, told: 3 });

  expect(screen.getByRole("status")).toHaveTextContent("in my own words");
});

test("the words that carry the news stand out", async () => {
  await open({
    ...back(topic("a")),
    summary: ["Lumen said **seven years of updates** today."],
  });

  expect(screen.getByText("seven years of updates").tagName).toBe("B");
  expect(screen.getByRole("region", { name: "Technology today" })).not.toHaveTextContent("*");
});

test("each page appears when it is written", async () => {
  const unwritten = { pending: true };
  await open({ ...back(topic("a"), topic("b", 1, unwritten), topic("c", 1, unwritten)) });
  expect(screen.getAllByRole("article")).toHaveLength(1);
  expect(screen.getByText(/writing 2 more pages/)).toBeVisible();

  answer = back(topic("a"), topic("b"), topic("c"));
  await pass(30_000);

  expect(screen.getAllByRole("article")).toHaveLength(3);
  expect(screen.queryByText(/more pages/)).toBeNull();
});

test("a page in another language joins when it is told, or is not waited for", async () => {
  const foreign = topic("b", 1, { pending: true });
  await open(back(topic("a"), foreign, topic("c", 1, { pending: true })));

  // "b" could not be told, and "d" was told meanwhile.
  answer = { ...back(topic("a"), topic("c"), topic("d")), updated: answer?.updated ?? null };
  await pass(30_000);

  expect(screen.getAllByRole("article")).toHaveLength(3);
  expect(screen.queryByText(/writing/)).toBeNull();
});

test("says which sites stopped answering", async () => {
  await open({ ...back(topic("a")), silent: ["The Wire"] });
  expect(screen.getByText("The Wire has not answered for days. I keep trying.")).toBeVisible();

  answer = { ...back(topic("a")), silent: ["The Wire", "The Post"] };
  await pass(30_000);

  expect(screen.getByText(/have not answered for days: The Wire, The Post/)).toBeVisible();
});

test("says nothing until it knows what it has", async () => {
  await open({ ...back(), wink: "waking" });
  expect(screen.queryByRole("status")).toBeNull();

  answer = back(topic("a"));
  await pass(200);

  expect(screen.getByRole("article")).toBeVisible();
});

test("says so when no site answered", async () => {
  await open({ ...back(), online: false });

  expect(screen.getByRole("heading")).toHaveTextContent("could not land anywhere");
});

test("a quiet day is good news", async () => {
  await open(back());

  expect(screen.getByRole("heading")).toHaveTextContent("Nothing worth the flight");
});

test("unfolds into running text, with the sources at the end", async () => {
  await open(back(topic("a", 8)));
  expect(screen.queryByText("Why a happened.")).toBeNull();

  fireEvent.click(screen.getByRole("button", { name: "Tell me more" }));

  const page = screen.getByRole("article").textContent ?? "";
  const order = ["What happened with a.", "Why a happened.", "Where this comes from"];
  expect(order.map((words) => page.indexOf(words))).toEqual(
    order.map((words) => page.indexOf(words)).toSorted((x, y) => x - y),
  );
  expect(page).toContain("Why a happened.");
  expect(screen.getAllByRole("link")).toHaveLength(6);
  expect(screen.getByText(/And 2 more: Site 7, Site 8/)).toBeVisible();
});

test("tells the back end what interests the reader, and what does not", async () => {
  await open(back(topic("a"), topic("b")));
  const [a, b] = screen.getAllByRole("article") as [HTMLElement, HTMLElement];

  fireEvent.click(within(a).getByRole("button", { name: "Interests me" }));
  fireEvent.click(within(b).getByRole("button", { name: "Not for me" }));
  await pass(0);

  expect(said).toContainEqual(["/api/topics/a/interest", { interested: true }]);
  expect(said).toContainEqual(["/api/topics/b/interest", { interested: false }]);
  expect(screen.getAllByRole("article")).toHaveLength(1);

  fireEvent.click(screen.getByRole("button", { name: "Bring it back" }));
  expect(screen.getAllByRole("article")).toHaveLength(2);
});

test("a page let go can be brought back until the next trip", async () => {
  await open(back(topic("a"), topic("b")));
  const [a] = screen.getAllByRole("article") as [HTMLElement];
  fireEvent.click(within(a).getByRole("button", { name: "Not for me" }));

  answer = { ...(answer as Day), topics: [topic("a", 1, { interested: false }), topic("b")] };
  await pass(30_000);
  expect(screen.getByRole("button", { name: "Bring it back" })).toBeVisible();

  answer = { ...answer, updated: new Date(Date.now() + 1000).toISOString() };
  await pass(30_000);
  expect(screen.queryByRole("button", { name: "Bring it back" })).toBeNull();
});

test("leaves out what the reader let go before", async () => {
  await open(back(topic("a"), topic("b", 1, { interested: false })));

  expect(screen.getAllByRole("article")).toHaveLength(1);
});

test("keeps the smaller things folded until asked", async () => {
  await open(back(...Array.from({ length: 20 }, (_, i) => topic(`t${i}`))));
  expect(screen.getAllByRole("article")).toHaveLength(8);

  fireEvent.click(screen.getByRole("button", { name: "Show 12 smaller things" }));

  expect(screen.getAllByRole("article")).toHaveLength(20);
});

test("says when the engine is not answering, and recovers on its own", async () => {
  await open(undefined);
  expect(screen.getByRole("alert")).toHaveTextContent("not answering");

  answer = back(topic("a"));
  await pass(5000);

  expect(screen.queryByRole("alert")).toBeNull();
  expect(screen.getByRole("article")).toBeVisible();
});

const inItsOwnWords = () => {
  const bare = { text: [] };
  return { ...back(topic("a", 2, bare), topic("b", 1, bare)), summary: [] };
};

test("without a model, it offers to get one, and says how far it is", async () => {
  await open(inItsOwnWords());
  expect(screen.getByText(/6.8 GB, only once/)).toBeVisible();

  setup = { ...setup, step: "model", got: 1.15, of: 4.6 };
  fireEvent.click(screen.getByRole("button", { name: "Get it" }));
  await pass(1000);

  expect(said).toContainEqual(["/api/model", "POST"]);
  expect(screen.getByText(/1.1 of 4.6 GB|1.2 of 4.6 GB/)).toBeVisible();
  expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "25");

  setup = { ...setup, step: "idle", problem: "connection" };
  await pass(1000);

  expect(screen.getByText(/connection failed/)).toBeVisible();
  expect(screen.getByRole("button", { name: "Try again" })).toBeVisible();
});

test("where it cannot get the model by itself, it says where to go", async () => {
  setup = { ...setup, possible: false };
  await open(inItsOwnWords());

  expect(screen.getByRole("link", { name: "ollama.com" })).toBeVisible();
  expect(screen.queryByRole("button", { name: "Get it" })).toBeNull();
});

test("offers to open with Windows only until there is an answer", async () => {
  start = { possible: true, on: false, asked: false };
  await open(back(topic("a")));

  fireEvent.click(screen.getByRole("button", { name: "No, thanks" }));
  await pass(0);

  expect(said).toContainEqual(["/api/start", { on: false }]);
  expect(screen.queryByText(/open with Windows/)).toBeNull();
});

test("a page that is there for the reader says why", async () => {
  await open(back(topic("a", 9, { why: ["subject:ai", "name:Nvidia"] }), topic("b", 3)));

  const [a, b] = screen.getAllByRole("article");
  expect(a).toHaveTextContent("You like AI and Nvidia");
  expect(b).toHaveTextContent("Told by 3 sites");
});

test("shows what it learned, and is corrected", async () => {
  learned = {
    answers: 5,
    traits: [
      trait("subject:ai", { level: 1, yes: 4 }),
      trait("name:Nvidia", { level: -1, no: 2, corrected: true }),
      trait("subject:phones"),
    ],
  };
  await open(back(topic("a", 2, { why: ["subject:ai"] })));

  fireEvent.click(screen.getByRole("button", { name: "You like AI" }));
  await pass(0);

  const sheet = screen.getByRole("dialog", { name: "What I learned about you" });
  expect(sheet).toHaveTextContent("From 5 answers of yours. It stays on this computer.");
  const ai = within(sheet).getByRole("group", { name: "AI" });
  expect(within(ai).getByRole("button", { name: "More" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  fireEvent.click(within(ai).getByRole("button", { name: "Less" }));
  fireEvent.click(within(sheet).getByRole("button", { name: "Let me decide" }));
  await pass(0);
  expect(said).toContainEqual(["/api/taste/subject:ai", { level: -1 }]);
  expect(said).toContainEqual(["/api/taste/name:Nvidia", { level: null }]);

  fireEvent.click(within(sheet).getByRole("button", { name: "Done" }));
  expect(screen.queryByRole("dialog")).toBeNull();
});

test("forgets everything only when the reader is sure", async () => {
  learned = { answers: 1, traits: [trait("subject:ai", { level: 1, yes: 1 })] };
  await open(back(topic("a")));
  fireEvent.click(screen.getByRole("button", { name: "What I learned about you" }));
  await pass(0);

  fireEvent.click(screen.getByRole("button", { name: "Forget it all" }));
  expect(said).not.toContainEqual(["/api/taste", "DELETE"]);
  fireEvent.click(screen.getByRole("button", { name: "Forget it all" }));
  await pass(0);

  expect(said).toContainEqual(["/api/taste", "DELETE"]);
});
