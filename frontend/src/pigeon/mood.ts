// What the perched pigeon does with itself. It looks at what the reader is looking at,
// answers with small gestures and, once in a while, glances around. Between those it
// stands still, and nothing is drawn.

import type { Posture } from "./posture.ts";

/** yes: a nod and a wink. no: a shake. listen: the head to one side. ruffle: a shake of the wings. */
export type Gesture = "yes" | "no" | "listen" | "ruffle";

const SECONDS: Record<Gesture, number> = { yes: 1, no: 0.95, listen: 1.6, ruffle: 0.8 };
const ATTENTION = 5; // how long it keeps looking where the reader was
const CALM = [7, 14] as const; // seconds between glances around
const STILL = 0.0015;

type Aim = Pick<Posture, "yaw" | "pitch" | "tilt">;

export class Mood {
  readonly posture: Posture;
  /** Where the head is on its own, before any gesture is added. */
  private readonly head: Aim;
  private readonly speed: Aim = { yaw: 0, pitch: 0, tilt: 0 };
  private aim: Aim;
  private attention = 0;
  private untilGlance: number = CALM[0];
  private doing: { gesture: Gesture; time: number } | undefined;

  constructor(
    private readonly ease: Aim,
    private readonly chance: () => number = Math.random,
  ) {
    this.aim = ease;
    this.head = { ...ease };
    this.posture = { ...ease, wink: 0, crouch: 0, wingsUp: 0, wingsDown: 0 };
  }

  /** Back to how the film leaves it, ready to play on from there. */
  settle(): void {
    this.aim = this.ease;
    this.attention = 0;
    this.doing = undefined;
  }

  get settled(): boolean {
    return !this.doing && this.near(this.ease);
  }

  /** Looks at a point of the window: -1 to 1 from its head, right and down. */
  look(right: number, down: number): void {
    const [x, y] = [clamp(right), clamp(down)];
    this.aim = {
      yaw: -0.5 + 0.65 * x,
      pitch: y > 0 ? 0.5 * y : 0.25 * y,
      tilt: 0.1 - 0.12 * x,
    };
    this.attention = ATTENTION;
  }

  do(gesture: Gesture): void {
    this.doing = { gesture, time: 0 };
  }

  /** Moves on by `seconds`. False when there is nothing to draw. */
  advance(elapsed: number): boolean {
    const seconds = Math.min(elapsed, 0.05); // after a rest, muscles do not jump
    this.attention -= elapsed;
    this.untilGlance -= elapsed;
    if (this.attention <= 0 && this.untilGlance > 0) this.aim = this.ease;
    if (this.untilGlance <= 0) {
      if (this.attention <= 0) this.glance();
      this.untilGlance = CALM[0] + (CALM[1] - CALM[0]) * this.chance();
    }

    for (const part of ["yaw", "pitch", "tilt"] as const) {
      // A spring that arrives without bouncing, in about a third of a second.
      const pull = (this.aim[part] - this.head[part]) * 130 - this.speed[part] * 20;
      this.speed[part] += pull * seconds;
      this.head[part] += this.speed[part] * seconds;
    }
    Object.assign(this.posture, this.head, { wink: 0, crouch: 0, wingsUp: 0, wingsDown: 0 });
    if (this.doing) {
      this.doing.time += seconds;
      const { gesture, time } = this.doing;
      if (time >= SECONDS[gesture]) this.doing = undefined;
      else this.act(gesture, time / SECONDS[gesture]);
      return true;
    }
    return !this.near(this.aim);
  }

  /** How long it can sleep before it wants to move again. */
  get rest(): number {
    return Math.max(0.1, Math.min(this.untilGlance, this.attention > 0 ? this.attention : 99));
  }

  private glance(): void {
    const side = this.chance();
    this.aim = {
      yaw: -0.9 + 1.0 * side,
      pitch: 0.1 * this.chance(),
      tilt: 0.3 * this.chance(),
    };
    this.attention = 1.4;
  }

  private act(gesture: Gesture, share: number): void {
    const swell = Math.sin(Math.PI * share);
    const wave = (times: number) => Math.sin(2 * Math.PI * times * share) * swell;
    const { posture } = this;
    if (gesture === "yes") {
      posture.pitch += 0.62 * Math.max(0, wave(2));
      posture.wink = between(share, 0.25, 0.35) * (1 - between(share, 0.6, 0.72));
      posture.crouch = 0.1 * swell;
    } else if (gesture === "no") {
      posture.yaw += 0.55 * wave(3);
      posture.wingsDown = 0.24 * swell;
      posture.crouch = 0.08 * swell;
    } else if (gesture === "listen") {
      posture.tilt += 0.34 * swell;
      posture.pitch += 0.12 * swell;
    } else {
      posture.wingsUp = 0.16 * Math.abs(wave(2));
      posture.wingsDown = 0.14 * swell;
      posture.crouch = 0.22 * swell;
    }
  }

  private near(aim: Aim): boolean {
    return (["yaw", "pitch", "tilt"] as const).every(
      (part) =>
        Math.abs(aim[part] - this.head[part]) < STILL && Math.abs(this.speed[part]) < STILL * 8,
    );
  }
}

const clamp = (value: number) => Math.max(-1, Math.min(1, value));

function between(value: number, from: number, to: number): number {
  const x = clamp((value - from) / (to - from));
  return x <= 0 ? 0 : x * x * (3 - 2 * x);
}
