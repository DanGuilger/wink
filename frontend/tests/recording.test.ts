import { readFileSync } from "node:fs";
import { Texture } from "three";
import { expect, test } from "vitest";
import skins from "../../studio/skins/skins.json" with { type: "json" };
import { buildBird } from "../src/pigeon/bird.ts";
import { GONE } from "../src/pigeon/flight.ts";
import { decode, pose, type RecordingFile } from "../src/pigeon/recording.ts";

const file = JSON.parse(readFileSync("src/pigeon/pigeon.json", "utf8")) as RecordingFile;

function tiny(): RecordingFile {
  const positions = btoa(
    String.fromCharCode(...new Uint8Array(Int16Array.of(0, 10, 20, 100, 110, 120).buffer)),
  );
  return {
    ...file,
    fps: 10,
    frames: 2,
    vertices: 1,
    scale: 0.1,
    cues: [
      [0, 0],
      [1, 1],
    ],
    positions,
  };
}

test("blends the two nearest frames", () => {
  const out = new Float32Array(3);

  pose(decode(tiny()), 0.05, out);

  expect([...out]).toEqual([5, 6, 7]);
});

test("stays on the last frame after the end", () => {
  const out = new Float32Array(3);

  const cue = pose(decode(tiny()), 99, out);

  expect([...out]).toEqual([10, 11, 12]);
  expect(cue).toEqual({ foil: 1, ink: 1 });
});

test("refuses a recording with missing frames", () => {
  expect(() => decode({ ...tiny(), frames: 3 })).toThrow("incomplete");
});

test("the studio's recording has everything the scene needs", () => {
  const recording = decode(file);

  expect((recording.frames - 1) / recording.fps).toBeCloseTo(GONE);
  expect(Object.keys(recording.skies).sort()).toEqual(["dawn", "day", "dusk", "night"]);
  expect(() => buildBird(recording, new Texture(), skins.newsprint).show(1)).not.toThrow();
});
