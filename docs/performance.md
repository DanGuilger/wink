# Performance

What the interface costs, measured on both profiles of
[decision 0002](decisions/0002-local-models-and-modest-hardware.md). Run
`pnpm build` and `pnpm measure` to get these numbers for your own machine.

## Out for news and back

The heaviest moment in the app: the pigeon takes off, comes back as a page, folds,
lands, and the topics fly from its wings to their places. Lower is better; 16.7 ms is
60 frames per second.

| Machine | 1366 × 768 | 1920 × 1080 |
|---|---|---|
| Modest | 16.7 ms | 16.7 ms |
| GPU | 4.2 ms | 4.2 ms |

Median time per frame, 2026-12-16, Google Chrome, Windows 10.

- **GPU** is an RTX 4070 with an i7-14700KF. It is held back only by the 240 Hz
  screen.
- **Modest** is the same computer limited to 4 cores, drawing everything on the
  processor with no graphics card at all. That is harsher than a modest
  computer, which has integrated graphics, and kinder too, because these cores
  are faster. Measuring on a real weaker machine is still to be done.

The window draws as smoothly as Chrome: 4.3 ms per frame on the GPU profile.

## The news

Reading 67 sites took 5 seconds, and putting 1,300 stories into topics 0.15 seconds, on
the GPU profile. Sites that have nothing new answer without sending anything.

## Memory

About 570 MB with the window open, 2026-12-16, GPU profile. Windows counts the
parts the processes share more than once, so the real figure is lower. Most of
it is Edge's engine.

## What keeps it light

- **At rest it costs nothing.** A perched pigeon is drawn only when it moves: when you
  do something, and for a second now and then when it looks around.
- **It adapts.** When frames take longer than 22 ms, the scene is drawn with
  fewer pixels. If it still runs under 20 frames per second, a picture takes its
  place.
- **Words come first.** The text needs 75 kB and never waits for the pigeon. The
  build fails if it grows past 90 kB.
