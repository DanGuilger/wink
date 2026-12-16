import { expect, test } from "vitest";
import { Pacer, type Verdict } from "../src/pigeon/pacer.ts";

function run(pacer: Pacer, ms: number, frames: number): Verdict[] {
  return Array.from({ length: frames }, () => pacer.frame(ms)).filter(Boolean);
}

test("leaves a fast machine alone", () => {
  expect(run(new Pacer(2), 8, 1000)).toEqual([]);
});

test("never draws more pixels than the screen has", () => {
  expect(new Pacer(1).pixelRatio).toBe(1);
  expect(new Pacer(1.5).pixelRatio).toBe(1.25);
  expect(new Pacer(3).pixelRatio).toBe(1.75);
});

test("draws fewer pixels, step by step, on a slow machine", () => {
  expect(run(new Pacer(2), 30, 1000)).toEqual([
    { pixelRatio: 1.25 },
    { pixelRatio: 1 },
    { pixelRatio: 0.75 },
  ]);
});

test("gives up only when the fewest pixels are still too slow", () => {
  expect(run(new Pacer(1), 90, 64)).toEqual([{ pixelRatio: 0.75 }, "give up"]);
});

test("ignores the slow first frames, which compile shaders", () => {
  const pacer = new Pacer(2);

  expect([...run(pacer, 400, 8), ...run(pacer, 8, 500)]).toEqual([]);
});
