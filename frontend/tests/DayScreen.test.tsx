import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import type { Day, Topic } from "../src/api/useDay.ts";
import { DayScreen } from "../src/day/DayScreen.tsx";

const topic = (id: string, sources = 1, changes: Partial<Topic> = {}): Topic => ({
  id,
  title: `Topic ${id}`,
  glance: `What happened with ${id}.`,
  language: "en",
  sources,
  latest: new Date().toISOString(),
  interested: null,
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

const back = (...topics: Topic[]): Day => ({
  wink: "back",
  sites: 67,
  visited: 67,
  read: 1341,
  updated: new Date().toISOString(),
  online: true,
  topics,
});

let answer: Day | undefined;
let said: [url: string, body: unknown][];

beforeEach(() => {
  said = [];
  vi.useFakeTimers();
  vi.stubGlobal("matchMedia", () => ({
    matches: true, // reduced motion: the scene is a picture, and needs no graphics
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }));
  vi.stubGlobal("fetch", async (request: Request) => {
    if (!answer) throw new TypeError("Failed to fetch");
    if (request.method === "PUT") {
      said.push([new URL(request.url).pathname, await request.json()]);
      return new Response(null, { status: 204 });
    }
    return Response.json(answer);
  });
});

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));

async function open(day: Day | undefined) {
  answer = day;
  const screen_ = render(<DayScreen />);
  await pass(0);
  return screen_;
}

test("says how much it read, and shows the topics in order", async () => {
  await open(back(topic("a", 3), topic("b")));

  expect(screen.getByRole("status")).toHaveTextContent("1,341 stories on 67 sites");
  const [first, second] = screen.getAllByRole("article");
  expect(first).toHaveTextContent("Told by 3 sites");
  expect(second).toHaveTextContent("Told by Site 1");
});

test("counts the sites while it is out, and shows the news when it is back", async () => {
  await open({ ...back(), wink: "out", visited: 12 });
  expect(screen.getByRole("status")).toHaveTextContent("12 of 67 sites so far");

  answer = back(topic("a"));
  await pass(1000);

  expect(screen.getByRole("article")).toHaveTextContent("Topic a");
});

test("says so when no site answered", async () => {
  await open({ ...back(), online: false });

  expect(screen.getByRole("heading")).toHaveTextContent("could not land anywhere");
});

test("a quiet day is good news", async () => {
  await open(back());

  expect(screen.getByRole("heading")).toHaveTextContent("Nothing worth the flight");
});

test("unfolds how each site tells it", async () => {
  await open(back(topic("a", 8)));

  fireEvent.click(screen.getByRole("button", { name: "Tell me more" }));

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

test("leaves out what the reader let go before", async () => {
  await open(back(topic("a"), topic("b", 1, { interested: false })));

  expect(screen.getAllByRole("article")).toHaveLength(1);
});

test("keeps the smaller things folded until asked", async () => {
  await open(back(...Array.from({ length: 20 }, (_, i) => topic(`t${i}`))));
  expect(screen.getAllByRole("article")).toHaveLength(12);

  fireEvent.click(screen.getByRole("button", { name: "Show 8 smaller things" }));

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
