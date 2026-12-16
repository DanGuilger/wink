// How the rest of the app talks to the pigeon. Whichever pigeon is on screen listens.

import type { Gesture } from "./mood.ts";

type Listener = { gesture: (gesture: Gesture) => void; look: (x: number, y: number) => void };

const listeners = new Set<Listener>();

export const pigeon = {
  gesture: (gesture: Gesture) => {
    for (const listener of listeners) listener.gesture(gesture);
  },
  /** Where the reader is, in pixels of the window. */
  look: (x: number, y: number) => {
    for (const listener of listeners) listener.look(x, y);
  },
  listen: (listener: Listener) => {
    listeners.add(listener);
    return () => {
      listeners.delete(listener);
    };
  },
};
