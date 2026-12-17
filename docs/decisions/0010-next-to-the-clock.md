# 0010. Next to the clock, with everything it needs

- Status: Accepted
- Date: 2026-12-17

## Context

Opening Wink meant waiting for the day to be told. Decision 0007 already wanted it ready
ahead of time, but that was planned for the last blocks. And whoever installed Wink
without knowing Ollama only got the words of the sites.

## Options

- **Open and close like any program.** Simple, and the wait comes back every day.
- **A service that Windows runs.** Always on, invisible, and hard to send away.
- **An icon next to the clock.** It stays while the person wants, in plain sight.

For the model: explaining how to install Ollama, shipping it inside Wink, or offering to
get it.

## Decision

- **Closing the window hides it.** Wink stays next to the clock and says so the first
  time. *Leave*, in its menu there, closes it for real.
- **It opens with Windows only if the person says so.** It is offered once, at the end of
  the day, and can be changed in the menu.
- **It looks for news every half hour,** and waits while the computer is on battery or
  something fills the screen. Whoever has the window open never waits.
- **Hidden, it gives the memory back.** The page is let go and made again.
- **Where nothing can write, Wink offers to get it:** Ollama from its makers, checked by
  its signature, and the model that fits the computer. Nothing is downloaded before the
  person says so.

## Consequences

- On Linux closing still closes, until there is an icon there too.
- Wink now starts a program it downloaded. The signature is what makes that acceptable,
  and CI does the whole thing on a clean computer whenever it changes.
- The window is made again through parts of pywebview that are not promised to stay the
  same. Check it when that library changes.
