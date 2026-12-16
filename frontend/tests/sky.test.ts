import { act, renderHook } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { skyAt, useSky } from "../src/scene/sky.ts";

test.each([
  [4, "night"],
  [5, "dawn"],
  [7, "dawn"],
  [8, "day"],
  [16, "day"],
  [17, "dusk"],
  [19, "dusk"],
  [20, "night"],
  [0, "night"],
])("at %i hours the sky is %s", (hour, sky) => {
  expect(skyAt(hour)).toBe(sky);
});

test("the sky changes while the app stays open", () => {
  vi.useFakeTimers({ now: new Date(2026, 0, 1, 16, 59, 30) });
  const { result } = renderHook(useSky);
  expect(result.current).toBe("day");

  act(() => vi.advanceTimersByTime(60_000));

  expect(result.current).toBe("dusk");
});
