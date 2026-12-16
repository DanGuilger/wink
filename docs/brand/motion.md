# Motion

Fold, land, wink. The big movement happens once a day, when the delivery
arrives. Everything else is short and quiet, and the reading area stays still.

| Movement | Meaning | Time |
|---|---|---|
| Unfold | Opening something | 640 ms, panels 170 ms apart |
| Wink | Confirming a delivery | 420 ms, never looping |
| Fold the corner | Keeping a story | 420 ms, with a slight return |
| Let go | Tossing a story | 380 ms, the page falls |
| Small state changes | Hover, menu, tooltip | 160 to 220 ms |

Curves are in [`tokens.json`](tokens.json).

- **Nothing appears from nowhere, and nothing vanishes.** Whatever arrives comes
  from outside the window, unfolds from something already there, or was in its
  place from the start. Whatever leaves goes all the way out.
- Only the pigeon and the waiting sheet may loop.
- Scenes pause when they are off screen or the window is hidden.
- With reduced motion on, every movement becomes a plain switch and no
  function is lost.
- The live scene always has a still image behind it, for machines or browsers
  that cannot draw it.
