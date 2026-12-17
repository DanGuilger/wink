import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import type { Day } from "../src/api/useDay.ts";
import { DayScreen } from "../src/day/DayScreen.tsx";

let giveUp: () => void;
let home: boolean;
let onMoment: (moment: string) => void;

vi.mock("../src/pigeon/Pigeon.tsx", () => ({
  useReducedMotion: () => false,
  Pigeon: (pigeon: {
    home: boolean;
    onCannotDraw: () => void;
    onMoment: (moment: string) => void;
  }) => {
    giveUp = pigeon.onCannotDraw;
    home = pigeon.home;
    onMoment = pigeon.onMoment;
    return null;
  },
}));

const day = (title: string): Day => ({
  wink: "back",
  sites: 1,
  countries: 1,
  visited: 1,
  to_tell: 0,
  told: 0,
  read: 1,
  updated: new Date().toISOString(),
  online: true,
  silent: [],
  summary: [],
  topics: [
    {
      id: title,
      title,
      glance: "",
      text: [],
      language: "en",
      pending: false,
      sources: 1,
      countries: 1,
      latest: new Date().toISOString(),
      interested: null,
      why: [],
      tellings: [],
    },
  ],
});

let answer: Day;

beforeEach(() => {
  vi.useFakeTimers();
  vi.stubGlobal("matchMedia", () => ({
    matches: false,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }));
  Element.prototype.animate = () => new EventTarget() as Animation;
  vi.stubGlobal("fetch", async () => Response.json(answer));
});

afterEach(() => vi.useRealTimers());

test("a pigeon that gives up in the middle of a trip does not take the news with it", async () => {
  answer = day("Before");
  render(<DayScreen />);
  await act(() => vi.advanceTimersByTimeAsync(0));

  fireEvent.click(screen.getByRole("button", { name: "Look again" }));
  act(() => giveUp());
  answer = day("After");
  await act(() => vi.advanceTimersByTimeAsync(30_000));

  expect(screen.getByRole("heading", { name: "After" })).toBeVisible();
  expect(screen.getByRole("button", { name: "Look again" })).toHaveAttribute(
    "aria-disabled",
    "false",
  );
});

test("a trip too quick to be seen still brings its news", async () => {
  answer = day("Before");
  render(<DayScreen />);
  await act(() => vi.advanceTimersByTimeAsync(0));
  expect(home).toBe(true);

  await act(() => vi.advanceTimersByTimeAsync(1000));
  answer = day("After");
  await act(() => vi.advanceTimersByTimeAsync(5000));
  expect(home).toBe(false);

  act(() => onMoment("gone"));
  expect(home).toBe(true);
  act(() => onMoment("delivers"));
  expect(screen.getByRole("heading", { name: "After" })).toBeVisible();
});

test("landing on the bar with nothing new keeps the way back to a page let go", async () => {
  Element.prototype.animate = () => ({ finished: Promise.resolve() }) as unknown as Animation;
  answer = day("Before");
  render(<DayScreen />);
  await act(() => vi.advanceTimersByTimeAsync(0));
  fireEvent.click(screen.getByRole("button", { name: "Not for me" }));
  await act(() => vi.advanceTimersByTimeAsync(0));

  const topics = answer.topics.map((topic) => ({ ...topic, interested: false }));
  answer = { ...answer, topics };
  await act(() => vi.advanceTimersByTimeAsync(5000));
  act(() => onMoment("delivers"));

  expect(screen.getByRole("button", { name: "Bring it back" })).toBeVisible();
});
