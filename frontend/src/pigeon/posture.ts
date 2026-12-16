// How the perched pigeon stands: at ease, plus what each muscle adds. This is what lets
// it answer the reader live, instead of only playing a film.

import type { Muscle, Recording } from "./recording.ts";

export interface Posture {
  /** Radians. Negative turns towards the reader. */
  yaw: number;
  /** Radians. Positive looks down. */
  pitch: number;
  /** Radians. The head leaning to one side. */
  tilt: number;
  wink: number;
  crouch: number;
  wingsUp: number;
  wingsDown: number;
}

const MUSCLES: [keyof Posture, Muscle][] = [
  ["wink", "wink"],
  ["wingsUp", "wings up"],
  ["wingsDown", "wings down"],
];

/** Writes where every vertex is into `out`. */
export function stand(recording: Recording, posture: Posture, out: Float32Array): void {
  const { rig, scale } = recording;
  for (let i = 0; i < out.length; i++) out[i] = rig.rest[i] as number;
  for (const [part, muscle] of MUSCLES) {
    const amount = posture[part];
    if (!amount) continue;
    const moved = rig.muscles[muscle];
    for (let i = 0; i < out.length; i++)
      out[i] = (out[i] as number) + amount * (moved[i] as number);
  }
  for (let i = 0; i < out.length; i++) out[i] = (out[i] as number) * scale;

  // Blender's axes have z pointing up; these are three.js's, with y up.
  const [px, py, pz] = [rig.pivot[0], rig.pivot[2], -rig.pivot[1]];
  for (let v = 0; v < rig.head.length; v++) {
    const weight = rig.head[v] as number;
    if (!weight) continue;
    const i = v * 3;
    let x = (out[i] as number) - px;
    let y = (out[i + 1] as number) - py;
    let z = (out[i + 2] as number) - pz;
    // Leaning happens around the beak, nodding across it, turning around the neck.
    [y, z] = turn(y, z, posture.tilt * weight);
    [x, y] = turn(x, y, -posture.pitch * weight);
    [z, x] = turn(z, x, posture.yaw * weight);
    out[i] = x + px;
    out[i + 1] = y + py;
    out[i + 2] = z + pz;
  }

  if (posture.crouch) {
    const moved = rig.muscles.crouch;
    const amount = posture.crouch * scale;
    for (let i = 0; i < out.length; i++)
      out[i] = (out[i] as number) + amount * (moved[i] as number);
  }
}

function turn(a: number, b: number, angle: number): [number, number] {
  const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
  return [a * cos - b * sin, a * sin + b * cos];
}
