import { readFileSync } from "node:fs";
import { beforeEach, expect, test } from "vitest";
import { type Gesture, Mood } from "../src/pigeon/mood.ts";
import { type Posture, stand } from "../src/pigeon/posture.ts";
import { decode, pose, type RecordingFile } from "../src/pigeon/recording.ts";

const recording = decode(
  JSON.parse(readFileSync("src/pigeon/pigeon.json", "utf8")) as RecordingFile,
);
const { yaw, tilt, at } = recording.rig;
const EASE = { yaw, tilt, pitch: 0 };
const STANDING: Posture = { ...EASE, wink: 0, crouch: 0, wingsUp: 0, wingsDown: 0 };
const size = recording.vertices * 3;
let mood: Mood;

beforeEach(() => {
  mood = new Mood(EASE, () => 0.5);
});

/** Runs until it is still, and gives every posture on the way. */
function watch(seconds: number): Posture[] {
  const seen: Posture[] = [];
  for (let time = 0; time < seconds; time += 1 / 60) {
    mood.advance(1 / 60);
    seen.push({ ...mood.posture });
  }
  return seen;
}

test("stands exactly where the film leaves it, so nothing jumps", () => {
  const film = new Float32Array(size);
  const live = new Float32Array(size);

  pose(recording, at, film);
  stand(recording, STANDING, live);

  const furthest = Math.max(...live.map((value, i) => Math.abs(value - (film[i] as number))));
  expect(furthest).toBeLessThan(0.01);
});

test("only the head moves when it looks around, and the feet stay planted", () => {
  const before = new Float32Array(size);
  const after = new Float32Array(size);

  stand(recording, STANDING, before);
  stand(recording, { ...STANDING, yaw: -1, pitch: 0.4, crouch: 0.2 }, after);

  const height = (i: number) => before[i * 3 + 1] as number;
  for (let i = 0; i < recording.vertices; i++) {
    if (height(i) > 0.12) continue;
    expect(after[i * 3]).toBeCloseTo(before[i * 3] as number, 2);
    expect(after[i * 3 + 1]).toBeCloseTo(before[i * 3 + 1] as number, 2);
  }
});

test("at ease there is nothing to draw", () => {
  expect(mood.advance(1 / 60)).toBe(false);
});

test("looks towards the reader's side, then goes back to its own business", () => {
  mood.look(-1, 1);
  const looking = watch(1).at(-1) as Posture;
  expect(looking.yaw).toBeLessThan(-0.9);
  expect(looking.pitch).toBeGreaterThan(0.3);

  const later = watch(5).at(-1) as Posture;
  expect(later.yaw).toBeCloseTo(yaw, 1);
});

test.each<[Gesture, keyof Posture]>([
  ["yes", "wink"],
  ["no", "wingsDown"],
  ["ruffle", "wingsUp"],
])("answers %s and is at ease again", (gesture, muscle) => {
  mood.do(gesture);

  const seen = watch(2);

  expect(Math.max(...seen.map((posture) => posture[muscle]))).toBeGreaterThan(0.08);
  expect(seen.at(-1)?.[muscle]).toBe(0);
  expect(mood.settled).toBe(true);
});

test("winks once for each yes", () => {
  mood.do("yes");

  const closed = watch(2).map((posture) => posture.wink > 0.5);

  expect(closed.filter((now, i) => now && !closed[i - 1])).toHaveLength(1);
});

test("glances around now and then, even after a long sleep", () => {
  expect(mood.advance(mood.rest)).toBe(true);
});
