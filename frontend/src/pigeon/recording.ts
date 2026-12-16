// The pigeon's animation as studio/pigeon/studio.py recorded it: where every vertex
// is in every frame, plus the camera and the light it was made for.

export type Vec3 = [number, number, number];
type Color = string;

export interface SkyLight {
  stops: [number, Color][];
  sun: { color: Color; watts: number };
  rim: { color: Color; watts: number };
  fill: { color: Color; watts: number };
}

/** The perched pigeon at ease, and what each muscle adds to it. */
interface RigFile {
  at: number; // the second of the film it continues from
  yaw: number;
  tilt: number;
  pivot: Vec3;
  head: number[]; // how much each vertex follows the head
  rest: string;
  muscles: Record<Muscle, string>;
}

export type Muscle = "wink" | "crouch" | "wings up" | "wings down";

export type Rig = Omit<RigFile, "rest" | "muscles"> & {
  rest: Int16Array;
  muscles: Record<Muscle, Int16Array>;
};

export interface RecordingFile {
  fps: number;
  frames: number;
  vertices: number;
  scale: number;
  triangles: Record<string, number[]>;
  uv: number[];
  cues: [foil: number, ink: number][];
  positions: string;
  /** `sides` and `above` are how much picture there is past the frame. */
  camera: { position: Vec3; target: Vec3; lens: number; sides: number; above: number };
  lamps: Record<"sun" | "rim" | "fill", { at: Vec3; towards: Vec3; size: [number, number] }>;
  skies: Record<string, SkyLight>;
  rig: RigFile;
}

export type Recording = Omit<RecordingFile, "positions" | "rig"> & {
  positions: Int16Array;
  rig: Rig;
};

export function decode({ positions, rig, ...file }: RecordingFile): Recording {
  const numbers = unpack(positions);
  if (numbers.length !== file.frames * file.vertices * 3) {
    throw new Error("The pigeon's recording is incomplete");
  }
  const muscles = Object.fromEntries(
    Object.entries(rig.muscles).map(([name, moved]) => [name, unpack(moved)]),
  ) as Rig["muscles"];
  return { ...file, positions: numbers, rig: { ...rig, rest: unpack(rig.rest), muscles } };
}

function unpack(text: string): Int16Array {
  const bytes = Uint8Array.from(atob(text), (letter) => letter.charCodeAt(0));
  return new Int16Array(bytes.buffer);
}

/** Writes the vertices at `seconds` into `out`, blending the two nearest frames. */
export function pose(
  recording: Recording,
  seconds: number,
  out: Float32Array,
): { foil: number; ink: number } {
  const { positions, scale, cues, fps } = recording;
  const last = recording.frames - 1;
  const frame = Math.min(last, Math.max(0, seconds * fps));
  const before = Math.floor(frame);
  const after = Math.min(last, before + 1);
  const blend = frame - before;
  const size = out.length;
  for (let i = 0; i < size; i++) {
    const a = positions[before * size + i] as number;
    const b = positions[after * size + i] as number;
    out[i] = (a + (b - a) * blend) * scale;
  }
  const [foil, ink] = cues[before] as [number, number];
  return { foil, ink };
}
