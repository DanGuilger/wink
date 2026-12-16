// How pages get from the pigeon to their place, and how one is let go.

import { flushSync } from "react-dom";
import tokens from "../../../docs/brand/tokens.json";

const FLY_MS = 950;
const APART_MS = 110;
const AT_MOST = 8; // the ones further down are simply there

export interface Point {
  x: number;
  y: number;
}

/** Each page flies from the pigeon's wings, turning in the air, and lands flat. */
export function deliver(pages: HTMLElement[], from: Point): void {
  for (const [i, page] of pages.slice(0, AT_MOST).entries()) {
    const box = page.getBoundingClientRect();
    const x = from.x - (box.left + box.width / 2);
    const y = from.y - (box.top + box.height / 2);
    const lean = i % 2 ? 1 : -1;
    page.style.zIndex = "6"; // in the air it passes in front of the themes
    const flight = page.animate(
      [
        { transform: `translate(${x}px, ${y}px) scale(0.06) rotate(${lean * 70}deg)` },
        {
          transform: `translate(${x * 0.45}px, ${y * 0.55 - 60}px) scale(0.5) rotate(${lean * -14}deg)`,
          offset: 0.5,
        },
        { transform: "none" },
      ],
      {
        duration: FLY_MS,
        delay: i * APART_MS,
        easing: tokens.easing.fold,
        fill: "backwards",
      },
    );
    flight.onfinish = () => page.style.removeProperty("z-index");
  }
}

/** The page slips off and falls out of the window. */
export function letGo(page: HTMLElement): Promise<unknown> {
  const fall = window.innerHeight - page.getBoundingClientRect().top;
  return page.animate(
    [{ transform: "none" }, { transform: `translateY(${fall}px) rotate(5deg)` }],
    {
      duration: tokens.duration.toss,
      easing: tokens.easing.fall,
      fill: "forwards",
    },
  ).finished;
}

/** Everything moves to its new place instead of jumping there. */
export function rearrange(change: () => void, still: boolean): void {
  if (still || !document.startViewTransition) change();
  else {
    // The change itself always happens. Only its animation can be cut short.
    const { ready, finished } = document.startViewTransition(() => flushSync(change));
    for (const end of [ready, finished]) end.catch(() => undefined);
  }
}
