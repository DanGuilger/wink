// Keeps the scene smooth on modest machines: fewer pixels first, and the still
// picture when even that is too slow.

const PIXEL_RATIOS = [1.75, 1.25, 1, 0.75];
const WARM_UP = 8; // the first frames compile shaders and say nothing about speed
const WINDOW = 24;
const SMOOTH_MS = 22; // about 45 frames per second
const HOPELESS_MS = 50; // under 20 frames per second

export type Verdict = { pixelRatio: number } | "give up" | undefined;

export class Pacer {
  private level: number;
  private frames = 0;
  private total = 0;

  constructor(private readonly screen: number) {
    this.level = Math.max(
      0,
      PIXEL_RATIOS.findIndex((ratio) => ratio <= screen),
    );
  }

  get pixelRatio(): number {
    return Math.min(this.screen, PIXEL_RATIOS[this.level] as number);
  }

  /** Report how long a frame took. Answers only when something should change. */
  frame(ms: number): Verdict {
    this.frames++;
    if (this.frames <= WARM_UP) return undefined;
    this.total += ms;
    if (this.frames < WARM_UP + WINDOW) return undefined;

    const average = this.total / WINDOW;
    this.frames = WARM_UP;
    this.total = 0;
    if (average <= SMOOTH_MS) return undefined;
    if (this.level < PIXEL_RATIOS.length - 1) {
      this.level++;
      this.frames = 0;
      return { pixelRatio: this.pixelRatio };
    }
    return average > HOPELESS_MS ? "give up" : undefined;
  }
}
