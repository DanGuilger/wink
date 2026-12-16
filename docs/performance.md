# Performance

What the interface costs, measured on both profiles of
[decision 0002](decisions/0002-local-models-and-modest-hardware.md). Run
`pnpm build` and `pnpm measure` to get these numbers for your own machine.

## The landing

The heaviest moment in the app: the page folds into the pigeon and lands. Lower
is better; 16.7 ms is 60 frames per second.

| Machine | 1366 × 768 | 1920 × 1080 |
|---|---|---|
| Modest | 16.7 ms | 33.3 ms |
| GPU | 4.2 ms | 4.2 ms |

Median time per frame, 2026-12-16, Google Chrome, Windows 10.

- **GPU** is an RTX 4070 with an i7-14700KF. It is held back only by the 240 Hz
  screen.
- **Modest** is the same computer limited to 4 cores, drawing everything on the
  processor with no graphics card at all. That is harsher than a modest
  computer, which has integrated graphics, and kinder too, because these cores
  are faster. Measuring on a real weaker machine is still to be done.

The window draws as smoothly as Chrome: 4.3 ms per frame on the GPU profile.

## Memory

About 540 MB with the window open, 2026-12-16, GPU profile. Windows counts the
parts the processes share more than once, so the real figure is lower. Python is
117 MB of it and Edge's engine is the rest.

## What keeps it light

- **At rest it costs nothing.** Once the pigeon has landed, no frame is drawn
  until something changes.
- **It adapts.** When frames take longer than 22 ms, the scene is drawn with
  fewer pixels. If it still runs under 20 frames per second, a picture takes its
  place.
- **Words come first.** The text needs 75 kB and never waits for the pigeon. The
  build fails if it grows past 90 kB.
