# 0011. Learning what interests you, in a way you can read

- Status: Accepted
- Date: 2026-12-17

## Context

"Interests me" and "Not for me" were on every page and taught nothing. Decision 0009 says
that interest, and not place, decides what each person sees. And whatever Wink learns has to
stay on the computer, be explained and be corrected.

## Options

- **Let the model choose**, given a description of the person. Flexible, but small models
  choose badly, differently every time, and cannot say why.
- **Compare meanings** of what was liked with what is new, by numbers a model gives each
  text. It finds subtler likings, and nobody can read them or correct one.
- **A few traits that can be named.** Coarser. Anyone can read it, and it needs no more than
  what Wink already knows about each topic.

## Decision

- **Every answer teaches about three things:** the subject of the topic (from a short list
  of each theme), its kind of news, and the names most of its sites write.
- **It starts mattering at once and is sure only after several answers.** Old answers fade,
  half of their weight every 90 days.
- **The three biggest topics for everyone are always on the first page,** so liking some
  things never means missing the rest. No subject is ever hidden for good.
- **Each page says why it came:** how many sites tell it, or what the reader likes in it.
- **The reader sees everything that was learned,** sets any subject to less, as usual or
  more, and can make Wink forget it all. What they set wins over what was learned.
- It counts from the next trip on. Pages never move under who is reading.

## Consequences

- With one theme, what can be learned is inside it: laws on AI more than phones, and not
  games more than finance. Each new theme brings its own list of subjects.
- A model says what each topic is about, so without one only the names teach.
- The welcome journey can start from the same screen, with everything still to set.
