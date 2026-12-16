// When each part of the recording plays. Times are seconds of the film; the cues
// behind them are in studio/pigeon/choreography.py, whose clock runs one second behind.

export const PERCHED = 5.8; // landed and winked, head still tilted
export const GONE = 9.4;
const AWAY = 0.3; // how long the rooftop stays empty

export class Flight {
  time = 0;
  private leg: "arriving" | "perched" | "leaving" = "arriving";
  private away = 0;

  get moving(): boolean {
    return this.leg !== "perched";
  }

  /** Sends the pigeon off, unless it is already in the air. */
  takeOff(): boolean {
    if (this.leg !== "perched") return false;
    this.leg = "leaving";
    return true;
  }

  /** Moves on by `seconds`. True at the moment it settles on the rooftop. */
  advance(seconds: number): boolean {
    if (this.leg === "perched") return false;
    if (this.leg === "leaving") {
      this.time = Math.min(GONE, this.time + seconds);
      if (this.time < GONE) return false;
      this.away += seconds;
      if (this.away < AWAY) return false;
      this.away = 0;
      this.time = 0;
      this.leg = "arriving";
      return false;
    }
    this.time = Math.min(PERCHED, this.time + seconds);
    if (this.time < PERCHED) return false;
    this.leg = "perched";
    return true;
  }
}
