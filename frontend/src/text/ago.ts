import { text } from "./text.ts";

/** How long ago, in the shortest words that still say it. */
export function ago(then: Date, now = new Date()): string {
  const minutes = Math.round((now.getTime() - then.getTime()) / 60_000);
  if (minutes < 2) return text("time.now");
  if (minutes < 60) return text("time.minutes", { count: minutes });
  return text("time.hours", { count: Math.round(minutes / 60) });
}
