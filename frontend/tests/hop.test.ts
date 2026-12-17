import { describe, expect, test } from "vitest";
import { away, BODY, type Box, Hop, outside, SHAPE, type Size } from "../src/pigeon/hop.ts";

const WINDOWS: Size[] = [
  { width: 400, height: 600 },
  { width: 420, height: 1300 },
  { width: 640, height: 400 },
  { width: 1280, height: 800 },
  { width: 2560, height: 600 },
  { width: 3840, height: 2160 },
];
const railing = ({ width }: Size): Box => ({ left: width - 180, top: -20, height: 108 });
const STEP = 1 / 60;

const middle = ({ left, top, height }: Box) => ({
  x: left + 0.59 * height * SHAPE,
  y: top + 0.6 * height,
});

/** Every frame of a flight. */
function watch(hop: Hop, to: Box) {
  const seen = [];
  while (!hop.done) {
    hop.advance(STEP);
    seen.push(hop.towards(to));
  }
  return seen;
}

describe.each(WINDOWS)("in a window of $width × $height", (window) => {
  const roof: Box = { left: 0, top: -window.height, height: window.height * 0.8 };

  test.each([
    ["from the rooftop to the railing", outside(roof), railing(window)],
    ["from the railing to the rooftop", railing(window), { ...roof, top: 0 }],
    ["from the news to the railing", away(170, window), railing(window)],
    ["from the railing to the news", railing(window), away(170, window)],
  ])("%s it never jumps, and lands exactly there", (_, from, to) => {
    const flight = watch(new Hop(from, window), to);

    let before = middle(from);
    for (const { box } of flight) {
      const now = middle(box);
      const reach = Math.hypot(window.width, window.height) + from.height + to.height;
      expect(Math.hypot(now.x - before.x, now.y - before.y)).toBeLessThan(reach * 0.06);
      before = now;
    }
    const last = flight.at(-1);
    expect(last?.box.left).toBeCloseTo(to.left, 0);
    expect(last?.box.top).toBeCloseTo(to.top, 0);
    expect(last?.box.height).toBeCloseTo(to.height, 0);
    expect(last?.effort).toBeCloseTo(0, 1);
    expect(last?.turn).toBeCloseTo(0, 1);
  });

  test("goes for the news and comes from them out of sight", () => {
    const box = away(170, window);

    expect(box.left + BODY.left * box.height * SHAPE).toBeGreaterThan(window.width);
    expect(box.top + BODY.bottom * box.height).toBeLessThan(0);
  });
});

test("follows a perch that moves while it is in the air", () => {
  const hop = new Hop({ left: 900, top: 0, height: 100 }, { width: 1280, height: 800 });
  let roof: Box = { left: 0, top: -400, height: 600 };
  while (!hop.done) {
    hop.advance(STEP);
    roof = { ...roof, top: roof.top + 4 };
    hop.towards(roof);
  }

  expect(hop.towards(roof).box.top).toBeCloseTo(roof.top, 0);
});
