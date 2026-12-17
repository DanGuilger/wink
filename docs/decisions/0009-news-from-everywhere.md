# 0009. News from everywhere, chosen by interest

- Status: Accepted
- Date: 2026-12-17

## Context

[Decision 0008](0008-news-sources.md) let each person choose the languages they read,
starting with English and Portuguese. But where a story was published, or in which
language, says little about who it is for. Wink tells everything in its own words, so a
story that only came out in Japan can still reach whoever it interests.

It was [tried first](../experiments/2026-12-news-from-everywhere.md): 161 technology
sites from 30 countries, in 9 languages. Stories met across languages without a model,
and the small model told them in English.

## Options

- **Each person picks languages.** Simple, but it hides most of the world, and asks a
  question whose answer does not matter.
- **Only the reader's country, plus English.** Familiar, and narrow.
- **Everything, for everyone, chosen by interest.** The widest. It costs more reading,
  and a smaller country's news could get lost among the rest.

## Decision

- **Wink reads the world for everyone.** There is no choice of language or country. What
  interests the person decides what they see.
- **Where they live counts too.** A story that many sites of their country tell comes
  forward, so it is not buried. Until there is a profile, the country comes from the
  computer's own settings and never leaves it. The welcome journey will ask.
- **Nobody is shown a language they do not read.** What only other languages tell appears
  once Wink has told it, and its sources stay linked as they are.
- **It grows region by region.** Every new country and theme goes through the survey of
  0008.

Everything else in 0008 stands: public feeds read directly, all the good sources on by
default, one topic per story, and no way around a site that refuses. This decision
replaces it.

## Consequences

- A reader without a local model only gets what is in the languages they read.
- Translation becomes a new way to be wrong about a story. Block 2 has to measure it.
- A name written only in another alphabet cannot be checked against its source, so some
  of those stories are refused and stay out.
