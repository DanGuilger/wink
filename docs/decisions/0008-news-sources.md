# 0008. Every good source, for most people

- Status: Superseded by 0009
- Date: 2026-12-16

## Context

Wink has to work for most people from the first day, before it knows anything
about them. For technology, 109 public feeds in English and Portuguese were
checked: 102 answered, with about 1,300 stories a day between them. Some sites no
longer allow this, and some that do publish mostly shopping deals.

## Options

- **A short list picked by hand.** Easy to keep, but it reflects who picked it.
- **A search service or an aggregator.** Wide, but it sends what you read to
  someone else and its rules can change overnight, as Reddit's did.
- **Every good public feed, read directly.** Wide and private. It brings the same
  story many times, and feeds break without notice.

## Decision

- Wink reads **the public feeds of the sites themselves**, directly from your
  computer, and links back to the original.
- **All good sources of a theme are on by default.** A source is good when it
  reports first-hand, keeps publishing, and is not mostly deals or shopping lists.
- Reports of the same story become **one topic**, and promotions are left out.
- Topics are ordered by **how many sources tell them and how recent they are**,
  until Wink knows you.
- Each person chooses the **languages** they read. English and Portuguese come
  first.
- A site that **refuses automatic reading is left out.** Wink never works around a
  block.
- Every new theme starts with the same survey.

## Consequences

- Grouping the same story across sites and languages is now the first hard problem,
  in block 1.
- Wink has to notice when a source stops working, and say so.
- With no telemetry, what is missing only reaches us through people who write.
