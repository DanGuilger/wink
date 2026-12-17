// Where Wink is: away for news, arriving, perched or leaving. Times are seconds of the
// film; the cues behind them are in studio/pigeon/choreography.py, whose clock runs one
// second behind.

export const PERCHED = 5.8; // landed and winked, head still tilted
export const GONE = 9.4;
export const DELIVERS = 2.95; // folded and braking: the pages leave its wings

export type Moment = "delivers" | "lands" | "gone";

export class Flight {
  time: number;
  private leg: "away" | "arriving" | "perched" | "leaving";

  constructor(atHome: boolean) {
    this.leg = atHome ? "perched" : "away";
    this.time = atHome ? PERCHED : GONE;
  }

  get moving(): boolean {
    return this.leg === "arriving" || this.leg === "leaving";
  }

  get perched(): boolean {
    return this.leg === "perched";
  }

  get away(): boolean {
    return this.leg === "away";
  }

  leave(): void {
    if (this.leg === "perched") this.leg = "leaving";
  }

  comeHome(): void {
    if (this.leg !== "away") return;
    this.leg = "arriving";
    this.time = 0;
  }

  /** Goes or comes without the film, as from the railing. */
  skip(to: "away" | "perched"): void {
    this.leg = to;
    this.time = to === "away" ? GONE : PERCHED;
  }

  /** Moves on by `seconds` and says what happened meanwhile, if anything did. */
  advance(seconds: number): Moment | undefined {
    if (!this.moving) return undefined;
    const before = this.time;
    this.time += seconds;
    if (this.leg === "leaving") {
      if (this.time < GONE) return undefined;
      this.time = GONE;
      this.leg = "away";
      return "gone";
    }
    if (this.time >= PERCHED) {
      this.time = PERCHED;
      this.leg = "perched";
      return "lands";
    }
    return before < DELIVERS && this.time >= DELIVERS ? "delivers" : undefined;
  }
}
