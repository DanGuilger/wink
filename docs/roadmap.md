# Roadmap

Wink grows one block at a time. A block is about one week of work, adds one
capability and ends with something a person can open and use. Block N ships
as version `0.N`; block 10 ships as `1.0`.

**Current block: 0 · Foundation**

## Blocks

### Foundation

#### Block 0 · Foundation
Get the ground ready before any feature.
- Decide together and record:
  - [x] app stack ([0001](decisions/0001-app-stack.md))
  - [x] local model runtime and minimum hardware ([0002](decisions/0002-local-models-and-modest-hardware.md))
  - [x] license ([0003](decisions/0003-license.md))
  - [x] tooling and quality checks ([0004](decisions/0004-tooling-and-quality-checks.md))
  - [x] visual identity ([0005](decisions/0005-visual-identity.md)) and the
    [brand book](brand/README.md)
- [x] Repository rules (`AGENTS.md`), roadmap, decision log.
- [x] Repository showcase: a README that opens with the pigeon and its film,
  clean sources for the 3D model, the skins and the logo
  ([studio](../studio/README.md)), contribution guide, issue and pull request
  templates.
- [x] GitHub page: description, topics and issue labels.
- [ ] Social image, uploaded by hand in the repository settings
  (`docs/brand/assets/social.png`).
- [x] App skeleton that opens on the rooftop scene, with the same checks on
  every commit and in CI.
- [x] Its own window and icon, instead of a browser tab
  ([0006](decisions/0006-desktop-program.md)).
- [x] `Wink.exe`, opened with a double click. Opening it twice brings the window
  forward instead of starting another.
- [x] A [layout](brand/layout.md) that holds in a window of any shape, checked for
  every screen.
- [x] The scene [measured](performance.md) without a graphics card.
- [ ] CI green on Windows and Linux.
- **Done when:** every decision above is recorded, the skeleton opens with one
  command, CI is green on both systems, and the first end-of-session ritual
  has been done.

### Core: one tab done well

#### Block 1 · One tab, no AI · `0.1`
Prove the whole path: fetch news and show them in a tab.
- A minimal profile with one interest (technology), a few news sources,
  collection, duplicate removal and local storage.
- The first Windows installer around `Wink.exe`, with a shortcut in the Start
  menu. It brings Edge's engine to the few computers without it.
- release-please, postponed from block 0 because `0.1` is the first version
  there is to release.
- **Done when:** you install Wink, open it from the Start menu and read real
  technology news, newest first.

#### Block 2 · A ruler before the model · `0.2`
Know how to measure before using AI.
- A golden set: news you mark as relevant or not.
- An evaluation that scores the ordering without AI.
- **Done when:** there is a baseline score that anyone can reproduce with one
  command.

#### Block 3 · Wink starts choosing · `0.3`
The local model ranks by relevance and summarizes.
- Ranking by the local model, a short summary per news item, comparison with
  the block 2 baseline.
- **Done when:** the local model beats the baseline and processing fits the
  modest hardware profile.

#### Block 4 · Feedback · `0.4`
The profile learns from you.
- Keep and toss on every news item; the profile adjusts from them.
- **Done when:** a test proves that feedback changes the ordering.

### Expansion: more tabs

#### Block 5 · More tabs · `0.5`
An interest becomes a tab through configuration.
- Games and pop culture tabs, on the same mechanism as technology.
- **Done when:** adding a new tab needs no new code.

#### Block 6 · Finance · `0.6`
The first tab that uses your own data.
- A portfolio typed in or imported from a spreadsheet, mapping from ticker to
  company, news and official company filings filtered by the portfolio.
- **Done when:** news about an asset you hold shows up, and news about one you
  do not hold does not.

#### Block 7 · Welcome journey · `0.7`
Build your profile in a few minutes, the way Pinterest does on first sign-up.
- Starts with research on how other apps run their onboarding.
- A grid of interest cards (pick at least three), related suggestions after
  each pick, quick questions (languages, portfolio, what to ignore), an
  optional free-text field the local model uses to refine the profile, and a
  final review of the tabs it built.
- **Done when:** a new person ends up with a ready profile in a few minutes,
  without editing a file.

### Maturity: for other people

#### Block 8 · On its own in the background · `0.8`
You open it and everything is ready.
- Automatic updates through the day, and a *Today* tab with the best of every
  tab.
- Closing the window leaves Wink next to the clock.
- **Done when:** the app updates without you running anything.

#### Block 9 · Other languages · `0.9`
The whole app in Portuguese, and ready for more languages.
- Interface translated to pt-BR, evaluation reported per language.
- **Done when:** no interface text lives outside the translation catalog.

#### Block 10 · For other people · `1.0`
Anyone can install it and use it.
- Automatic updates, a signed installer if we can get a certificate, first-run
  guide, README with a demo.
- **Done when:** someone who is not the maintainer installs it without help.

## Later

Ideas that are outside the current block wait here.

- Skin picker inside the app.
- Measuring on a real weaker computer, not only on a limited strong one.
- Trademark search for the name "Wink" before the first public release: a
  smart-home brand already uses it.

## Retrospectives

Three lines per finished block: what worked, what did not, what changes next.

- *(none yet)*
