# Layout

Wink lives in a window people stretch, squeeze and snap to the side of the screen.
Every screen has to look composed in all of them, not only in the one it was drawn
in.

## The promises

Every screen keeps these, in every window from 400 × 600 up, and at 200% zoom:

1. **Everything fits.** Nothing is cut off, nothing scrolls sideways, and no piece
   covers another.
2. **Longer words fit too.** Other languages take up to 40% more room than English.
3. **Words can always be read.** At least 4.5:1 against whatever is really behind
   them, a photo of the city included.
4. **The pigeon is whole, and nobody stands on it.** No words over it, no beak past
   the edge.
5. **Proportions hold.** Titles, buttons and margins grow with the window. Text
   made for reading stays at 17 px: a larger window shows more news, not larger
   letters.

6. **One kind of thing has one size.** Pages of the same kind are as wide and as tall as
   each other, and their parts (who tells it, title, text, actions) are on the same
   lines, whatever the words are.
7. **What moves keeps the promises too**, in every frame and not only when it stops.

`inEveryWindow`, in `frontend/e2e/everyWindow.ts`, checks all but the fifth and the last
in 13 windows. **Every new screen goes through it** before it enters the app. What flies
is checked in movement by `flights.spec.ts`.

## Shapes

| Window | Composition |
|---|---|
| Wide, from 7:5 up | Words on the left, pigeon on the right |
| Square or tall | Words above, pigeon below them, however long they are |
| Under 560 px tall | Words get paper of their own over the scene |

The breaking point comes from the shape of the window, not from a list of devices.

## How to build it

- Place things by relation, such as "above the pigeon", and never by a fixed
  position that happens to work.
- Neighbors share the rows of one grid (`subgrid`), instead of each one finding its own
  height.
- Use the sizes in `frontend/src/styles/base.css`, which follow the window.
- Pictures that fill the window carry extra around the edges, so that there is
  always something to show. The rooftop has 60% more at each side and above.
- News is running text, never a list of fragments. A page says what happened in one
  paragraph of 45 to 60 words that stands on its own: about fifteen seconds. Unfolded,
  the same text goes on, and the sources come at the end.
- The day opens with its summary: the eight biggest topics in four paragraphs, 250 to 300
  words. The news of each one is a short sentence in bold, so fifteen seconds of looking
  are enough to know what happened, and the rest is read in a minute and a half.
- In a wide window the pigeon is whole on the first screen, however long the summary is. A
  page taller than the window hangs over the edge of the roof.
- Pages still being written are added at the end, in order, so nothing already there
  moves.
- Nothing moves to make room for something that arrives late: its place is kept
  from the start.
