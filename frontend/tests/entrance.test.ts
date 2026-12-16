import { readFileSync } from "node:fs";
import { PerspectiveCamera, Vector3 } from "three";
import { expect, test } from "vitest";
import { GONE } from "../src/pigeon/flight.ts";
import { stagePoint } from "../src/pigeon/light.ts";
import { decode, pose, type RecordingFile } from "../src/pigeon/recording.ts";

const recording = decode(
  JSON.parse(readFileSync("src/pigeon/pigeon.json", "utf8")) as RecordingFile,
);
const { position, target, lens, sides, above } = recording.camera;

/** Vertices inside what the largest windows show: the frame and the picture around it. */
function inSight(seconds: number): number {
  const camera = new PerspectiveCamera(
    (360 / Math.PI) * Math.atan(18 / lens / (16 / 9)),
    16 / 9,
    1,
  );
  camera.position.set(...stagePoint(position));
  camera.lookAt(...stagePoint(target));
  camera.updateMatrixWorld();

  const points = new Float32Array(recording.vertices * 3);
  pose(recording, seconds, points);
  let seen = 0;
  for (let i = 0; i < points.length; i += 3) {
    const point = new Vector3().fromArray(points, i);
    const ahead = -point.clone().applyMatrix4(camera.matrixWorldInverse).z;
    if (ahead < camera.near) continue;
    const { x, y } = point.project(camera); // the frame goes from -1 to 1
    if (Math.abs(x) < 1 + 2 * sides && y > -1 && y < 1 + 2 * above) seen++;
  }
  return seen;
}

test("the page comes from outside the picture, in any window", () => {
  expect(inSight(0)).toBe(0);
});

test("the pigeon is out of the picture before it is gone, in any window", () => {
  expect(inSight(GONE)).toBe(0);
});

test("in between, all of it is in sight", () => {
  expect(inSight(5)).toBe(recording.vertices);
});

test("the styles know how much picture there is around the frame", () => {
  const css = readFileSync("src/scene/rooftop.css", "utf8");

  expect(css).toContain(`--sides: ${sides};`);
  expect(css).toContain(`--above: ${above};`);
});
