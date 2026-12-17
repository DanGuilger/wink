# AGENTS.md

Rules for everyone who changes this repository, people and AI agents alike.
They are strict on purpose. If a rule gets in the way, propose changing it
(see [Decisions](#decisions)); do not work around it.

## The project in one paragraph

Wink is a local, open-source program that reads the news for you. Each interest
is a theme, and each theme is a feed of what happened today, told by Wink, a
carrier pigeon, in plain words: topics, never a list of links. You open a topic to
know more, ask questions about it, and say what interests you and what does not.
It learns from your answers. Everything runs on your own computer with local models, and your
profile never leaves your machine. Built-in evaluation shows how faithful Wink is
to the news and how well it chooses.

## Where things live

| File | What it holds |
|---|---|
| `README.md` | What Wink is and its current state |
| `docs/roadmap.md` | The block plan, its status and the retrospectives |
| `docs/decisions/` | One file per accepted decision |
| `docs/brand/` | The brand book and its exact values, `tokens.json` |
| `docs/experiments/` | Quick tries that informed a decision |
| `docs/performance.md` | What the interface costs, measured |
| `docs/evaluation.md` | How well Wink chooses and how faithful it is, measured |
| `backend/` | The API and everything that touches data, in Python |
| `backend/src/wink/news/` | From the sites to the topics of the day |
| `frontend/` | The interface, in TypeScript and React |
| `studio/` | The sources of the pigeon, the skins and the logo |
| `CONTRIBUTING.md` | How people help, and how to make a skin |
| `AGENTS.md` | These rules |

If two of these disagree, that is a bug: fix it in the same session.

## Principles

- **Local first.** No user data leaves the machine. No telemetry.
- **Runs on modest hardware.** Every feature works on the modest reference
  profile in [decision 0002](docs/decisions/0002-local-models-and-modest-hardware.md):
  8 GB RAM, 4-core CPU, no dedicated GPU. A GPU only makes Wink faster, and
  Wink still works when no model can run.
- **English in the repository, any language in the app.** Code, comments,
  docs, commits, pull requests and issues are in English. Every user-facing
  text lives in the translation catalog, never hard-coded.
- **Nothing without a source.** Every sentence Wink writes about the news points to
  the story it came from, and Wink says when it does not know.
- **Measured, not claimed.** Whatever Wink says about its quality comes from
  its own evaluation.
- **Crafted interface.** The interface is held to a high bar: fluid motion and
  a strong visual identity of our own, smooth on the modest profile too. It
  follows the [brand book](docs/brand/README.md), and nothing on screen keeps
  the browser's default look, scrollbars included.
- **Right in any window.** Wink's window can be any size and shape, and every
  screen keeps the [layout promises](docs/brand/layout.md) in all of them.

## Working in blocks

- A block is about one week of work. It adds one capability and ends with
  something a person can open and use.
- Never two risky changes in the same block.
- Work stays inside the current block in `docs/roadmap.md`. Ideas outside it
  go to the roadmap's *Later* list, not into the code.

## End-of-session ritual

Mandatory before any coding session ends:

1. **Reread everything** that changed in the session, not only the last file.
2. **Docs against code.** Every doc still describes what the code does.
   A change in behaviour updates its docs in the same commit.
3. **Hunt inconsistencies:** two names for one thing, two ways of doing the
   same thing, code that contradicts a recorded decision.
4. **Throw away what is left over:** dead code, unused files, stale TODOs,
   docs about things that no longer exist.
5. **Tidy the commits** (see [Commits](#commits)).
6. **Update `docs/roadmap.md`:** what was done, what was postponed and why.
7. **Write the session report** (see [Communication](#communication)).

## End-of-block ritual

1. The end-of-session ritual.
2. A new version: block N ships as `0.N`, the last one as `1.0`, with a changelog.
3. The README demo is updated.
4. A three-line retrospective in `docs/roadmap.md`: what worked, what did
   not, what changes in the next block.

## Commits

- [Conventional Commits](https://www.conventionalcommits.org/), in English,
  imperative mood: `feat(themes): add games theme`.
- One commit is one logical change, and the tests pass at every commit.
- The body explains **why**. The diff already shows what.
- No `wip`, `fix typo` or `address review` commits in the history: fold them
  into the commit they belong to before merging.
- Nothing lands on `main` directly. Work happens on a branch and arrives
  through a pull request, keeping the history linear.

## Decisions

- Product decisions, and anything hard to reverse, are proposed to the
  maintainer and discussed before they are made. An agent never decides
  product on its own.
- A proposal shows the options and a recommendation, then waits for an answer.
- An accepted decision is recorded in `docs/decisions/` using the format in
  [`docs/decisions/README.md`](docs/decisions/README.md).
- A recorded decision is never edited. To change it, write a new one that
  supersedes it, and mark the old one as superseded.

## Communication

- **Pull requests** use one template: what changes, why, how it was tested,
  and a screenshot when the interface changes.
- **Session reports** are short and always in this order:
  Done · Decided · Pending · Docs changed · Next step.
  Reports to the maintainer may be written in the maintainer's language.
- **Wink's voice** inside the app follows [its chapter](docs/brand/voice.md) of
  the brand book.

## Quality

- Tests and CI on Windows and Linux from the first line of code.
- Tests never touch the network or a real model.
- Run `pnpm check` and `pnpm test` before every commit. The tools behind them
  are in [decision 0004](docs/decisions/0004-tooling-and-quality-checks.md).
- A new screen is not done until it passes `inEveryWindow`
  (`frontend/e2e/everyWindow.ts`).
- A change to the interface updates its screenshot baselines on purpose, in
  the same commit.
