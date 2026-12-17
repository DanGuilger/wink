// How the pigeon goes from one perch to another: always one continuous flight, from where
// it is seen to where it lands. What it is drawn in is a box: the studio's 16:9 frame,
// in pixels of the window, with the pigeon standing in it.

export interface Box {
  left: number;
  top: number;
  height: number;
}

export interface Size {
  width: number;
  height: number;
}

export const SHAPE = 16 / 9;
// Where the pigeon stands, in shares of the box. Wings spread reach further.
export const BODY = { left: 0.41, right: 0.77, top: 0.29, bottom: 0.9 };

const SECONDS = 1.05;
const ARC = 0.1; // of the window's height

export interface InTheAir {
  box: Box;
  /** 0 with the wings folded, 1 beating them fully. */
  effort: number;
  /** Radians. It turns around to fly to the left. */
  turn: number;
}

export class Hop {
  private time = 0;

  constructor(
    private readonly from: Box,
    private readonly window: Size,
  ) {}

  get share(): number {
    return Math.min(1, this.time / SECONDS);
  }

  get done(): boolean {
    return this.time >= SECONDS;
  }

  advance(seconds: number): void {
    this.time += seconds;
  }

  /** Where it is now. The perch can move meanwhile, as when someone is scrolling. */
  towards(to: Box): InTheAir {
    const { from, share } = this;
    const way = share * share * (3 - 2 * share);
    const height = Math.exp(mix(Math.log(from.height), Math.log(to.height), way));
    const start = middle(from);
    const end = middle(to);
    const x = mix(start.x, end.x, way);
    const y = mix(start.y, end.y, way) - Math.sin(Math.PI * share) * ARC * this.window.height;
    const back = end.x < start.x - this.window.width * 0.05;
    const turned = ramp(share, 0, 0.25) * (1 - ramp(share, 0.72, 1));
    return {
      box: around(x, y, height),
      effort: ramp(share, 0, 0.12) * (1 - ramp(share, 0.86, 1)),
      turn: back ? -Math.PI * 0.85 * turned : 0,
    };
  }
}

/** The closest place out of sight, above the window. */
export function outside(box: Box): Box {
  const body = BODY.bottom * box.height;
  return box.top + body < 0 ? { ...box, top: -body - 0.35 * box.height } : box;
}

/** Out of sight past the top right corner, where it goes for news from the railing. */
export function away(height: number, window: Size): Box {
  return around(window.width + height * 0.9, -height * 0.9, height);
}

/** The middle of its body. */
function middle({ left, top, height }: Box): { x: number; y: number } {
  return { x: left + 0.59 * height * SHAPE, y: top + 0.6 * height };
}

function around(x: number, y: number, height: number): Box {
  return { left: x - 0.59 * height * SHAPE, top: y - 0.6 * height, height };
}

const mix = (a: number, b: number, share: number) => a + (b - a) * share;

function ramp(value: number, from: number, to: number): number {
  const x = Math.min(1, Math.max(0, (value - from) / (to - from)));
  return x * x * (3 - 2 * x);
}
