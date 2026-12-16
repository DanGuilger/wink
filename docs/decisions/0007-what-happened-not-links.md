# 0007. A feed of what happened, not of links

- Status: Accepted
- Date: 2026-12-16

## Context

The plan so far was a list of news per tab, ordered and shortened by a local model.
That is still a list of links to other sites, with the reading left to the person.
What the maintainer wants is a list of what happened: Wink read everything, tells
each thing in a few words, and can be asked about it.

This puts a small local model at the center, so it was
[tried first](../experiments/2026-12-small-models.md) on today's news, with the
limits of a modest computer. The best one summarized a story in 22 seconds,
answered questions from the first second, and said so when the news had no answer.

## Options

- **A list of news with short summaries.** Simple and safe, but the same story comes
  once per site and the work stays with the reader.
- **A daily briefing only.** Less to read, but a closed text: no way to go further.
- **A feed of topics you can talk about.** The most useful and the most demanding:
  the model has to be faithful, and quick enough to converse.

## Decision

- **Each theme is a feed of topics.** A topic is something that happened, told by
  Wink in plain words, however many sites reported it.
- **A topic opens up:** what happened in more detail, why it matters, and the
  original stories for whoever wants to go all the way.
- **You react to each topic:** it interests me, or it does not. Wink learns from
  both.
- **You can ask Wink about a topic.** It answers from the news it brought, and says
  when they do not have the answer.
- **Every sentence points to the story it came from.** What has no source is not
  shown.
- **Wink writes ahead of time,** in the background, so the day is ready when you
  open it.
- **Without a model, Wink still lists the topics of the day** with their headlines
  and links. It just does not explain or converse.

## Consequences

- Faithfulness becomes the number that matters most. Block 2 measures it before
  block 3 depends on it.
- The model may use up to 4 GB while it writes or talks, and leaves the memory
  when it is done.
- Conversation is a new block, so the ones after it move by one. Decisions 0002 and
  0006 name them by their old numbers: what they call block 8 is now 9, and block
  10 is now 11.
