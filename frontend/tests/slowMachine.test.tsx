import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import type { Day } from "../src/api/useDay.ts";
import { DayScreen } from "../src/day/DayScreen.tsx";

let giveUp: () => void;

vi.mock("../src/pigeon/Pigeon.tsx", () => ({
  useReducedMotion: () => false,
  Pigeon: ({ onCannotDraw }: { onCannotDraw: () => void }) => {
    giveUp = onCannotDraw;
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
