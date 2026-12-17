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

| On the GPU profile | |
|---|---|
| Reading 161 sites | 5 s |
| Putting 3,000 stories into topics | 0.5 s |
| Reading the 24 whole articles behind the 8 biggest topics | 1 s |
| Sorting 40 topics by kind | 4 s |
| Telling the day, with gemma4:e4b | 4 to 6 s, and 3 s to check it |
| Telling each topic | 1.5 to 2.5 s |

What a reader waits for, from opening `Wink.exe`:

| | |
|---|---|
| The window, the first time and after | 2.5 s and 1.2 to 1.9 s |
| The day, when Wink was opened before | with the window |
| The day, the very first time | 16 to 23 s, or 32 s when the model is not in memory yet |
| All 8 pages, the very first time | 40 to 46 s |

It used to take 44 seconds. A third of that went into testing how fast the largest model
was, on every trip, and the rest into writing all the pages before showing the first. Now
the model wakes up while the sites are read, the summary comes first, and each page lands
as it is written.

In `0.1` the first day took 10 to 11 seconds and its pages 19. The rest now goes into sorting
the topics by kind, checking each sentence and not telling anything twice. It is only the
first time: after that the day is told next to the clock, before anyone opens the window.

Reading 161 sites takes as long as 67 did. Half of the work was cleaning HTML that Wink
throws away, and the rest no longer keeps the window waiting.

Only what is new is told again. If another program takes the graphics card and an answer
passes 20 seconds, Wink goes on with the lighter model. On the modest profile a topic
takes about half a minute, so Wink comes back with the words of the sites and replaces
them as it writes.

Opening the window again from next to the clock takes 0.8 s.

## Memory

Next to the clock Wink takes about 170 MB and no graphics card: the page is let go when the
window closes, and made again when it opens.

About 620 MB with the window open, 2026-12-16, GPU profile. Windows counts the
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
