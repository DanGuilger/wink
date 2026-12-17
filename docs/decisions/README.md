# Decisions

One file per accepted decision, numbered in order: `0001-short-title.md`.
A decision is written only after the maintainer accepts it.

A recorded decision is never edited. To change it, write a new decision that
supersedes it and set the old one's status to `Superseded by NNNN`.

## Format

```markdown
# NNNN. Title

- Status: Accepted | Superseded by NNNN
- Date: YYYY-MM-DD

## Context
What forced the decision, and what was known at the time.

## Options
The options considered, each with its main trade-off.

## Decision
What was chosen.

## Consequences
What becomes easier, what becomes harder, and what to watch.
```

Keep each file short: if it does not fit on one screen, it is two decisions.

## Index

| # | Decision | Status |
|---|---|---|
| [0001](0001-app-stack.md) | App stack: Python back end, React front end | Accepted |
| [0002](0002-local-models-and-modest-hardware.md) | Local models: one interface, Ollama by default, built for modest hardware | Accepted |
| [0003](0003-license.md) | License: MIT | Accepted |
| [0004](0004-tooling-and-quality-checks.md) | Tooling and quality checks | Accepted |
| [0005](0005-visual-identity.md) | Visual identity: a pigeon folded from paper, in real 3D | Accepted |
| [0006](0006-desktop-program.md) | Wink is an installed program, in its own window | Accepted |
| [0007](0007-what-happened-not-links.md) | A feed of what happened, not of links | Accepted |
| [0008](0008-news-sources.md) | Every good source, for most people | Superseded by 0009 |
| [0009](0009-news-from-everywhere.md) | News from everywhere, chosen by interest | Accepted |
| [0010](0010-next-to-the-clock.md) | Next to the clock, with everything it needs | Accepted |
| [0011](0011-learning-what-interests-you.md) | Learning what interests you, in a way you can read | Accepted |
