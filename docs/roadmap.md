# Roadmap

Wink grows one block at a time. A block is about one week of work, adds one
capability and ends with something a person can open and use. Block N ships
as version `0.N`; the last one ships as `1.0`.

**Current block: 3 · What interests you**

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
- [x] CI green on Windows and Linux.
- **Done when:** every decision above is recorded, the skeleton opens with one
  command, CI is green on both systems, and the first end-of-session ritual
  has been done.

### Core: one theme done well

Wink [tells you what happened](decisions/0007-what-happened-not-links.md), topic by
topic, instead of listing links. Technology
comes first, and the rest of the plan repeats what works in it.

#### Block 1 · The topics of the day · `0.1`
Know what happened today, before any model.
- [x] [Every good technology source, from everywhere](decisions/0009-news-from-everywhere.md):
  161 sites in 30 countries and 9 languages, read directly and told in one.
- [x] What happens where you live comes forward.
- [x] Reports of the same story become one topic. Promotions stay out.
- [x] Topics ordered by how many sources tell them and how recent they are.
- [x] The screen of the day: topics that unfold, are kept or let go.
- [x] The day in running text: a summary at the top, and each topic told from beginning
  to end with its sources below. Brought forward from the block about the texts, because without it
  the day was a list of other people's headlines.
- [x] The summary comes first and each page lands as soon as it is written, instead of
  all of them at the end ([measured](performance.md#the-news)).
- [x] The pigeon as a character: it goes out for the news, brings the pages, looks
  where you look and answers what you say.
- [x] Wink says when a site stopped answering days ago.
- [x] The first Windows installer around `Wink.exe`, with a shortcut in the Start
  menu. It brings Edge's engine to the few computers without it.
- [x] Versions by release-please. They are marked as test versions until the name is
  settled (see *Later*).
- **Done when:** you install Wink, open it from the Start menu and see the
  technology topics of the day, each with the sites that tell it.

#### Block 2 · Always ready, and a ruler · `0.2`
The day is there before you open it, and its quality has a number.
- [x] Closing the window leaves Wink next to the clock, where it looks for news on its own
  and waits while you are on battery or something fills the screen. It starts with Windows
  if you say so. Brought forward from block 9, because waiting for the day was the first
  thing that bothered.
- [x] Where there is nothing to write with, Wink offers to get it: Ollama and the model.
  Not planned at first, but without it an installed Wink could only repeat the sites.
- [x] A golden set: two days of real news with the topics that mattered.
- [x] In several languages too: translating is one more way to be wrong.
- [x] [Two scores](evaluation.md): how well the topics are chosen, and how many sentences of a summary
  are really in its sources.
- [x] What changes something for people comes first, and a story told twice becomes one page.
- [ ] The maintainer reviews what was marked in the golden days.
- **Done when:** the day is ready when you open Wink, and anyone can repeat both scores
  with one command.

#### Block 3 · What interests you · `0.3`
Wink learns from you. Brought before the texts, because the buttons were there and changed
nothing, and because learning needs days of use.
- [x] "Interests me" and "Not for me" teach what you like: subjects, kinds of news and names.
- [x] Every page says why it came: how many sites tell it, or what you like in it.
- [x] You see what Wink learned, correct it and can make it forget.
- [x] The biggest news always comes, whatever you like.
- **Done when:** a test proves that the answers change the next day.

#### Block 4 · Told well, on any computer · `0.4`
The writing arrived in block 1. Here it gets the ruler of block 2.
- The small model as faithful as the large one, which reads its own text again before
  showing it. The small one misses its own mistakes.
- The source of every sentence, and not only of the whole topic.
- More of Wink's voice in the summary of the day.
- What may come next in a story, when its sources say so.
- Without a model, the topics and headlines of block 1 stay.
- **Done when:** the summaries reach the faithfulness agreed in block 2, on the
  modest hardware profile.

#### Block 5 · Ask Wink · `0.5`
Talk about a topic to understand it.
- Questions about a topic, answered from the news Wink brought.
- It says when the news do not have the answer, and never gives advice on money,
  health or law.
- **Done when:** it passes a set of hard questions, and the first word arrives in
  under two seconds on the modest hardware profile.

### Expansion: more themes

#### Block 6 · Games and pop culture · `0.6`
A theme becomes configuration.
- Each one starts with its own survey of sources.
- **Done when:** adding a theme needs no new code.

#### Block 7 · Finance · `0.7`
The first theme that uses your own data.
- A portfolio typed in or imported from a spreadsheet, mapping from ticker to
  company, news and official company filings filtered by the portfolio.
- **Done when:** news about an asset you hold shows up, and news about one you
  do not hold does not.

#### Block 8 · Welcome journey · `0.8`
Build your profile in a few minutes, the way Pinterest does on first sign-up.
- Starts with research on how other apps run their onboarding.
- A grid of interest cards (pick at least three), related suggestions after
  each pick, quick questions (where you live, portfolio, what to ignore), an
  optional free-text field the local model uses to refine the profile, and a
  final review of the themes it built.
- **Done when:** a new person ends up with a ready profile in a few minutes,
  without editing a file.

### Maturity: for other people

#### Block 9 · On its own in the background · `0.9`
You open it and everything is ready.
- Automatic updates through the day, and a *Today* page with the best of every
  theme.
- **Done when:** every theme is ready without you running anything.

#### Block 10 · Other languages · `0.10`
The whole app in Portuguese, and ready for more languages.
- Interface translated to pt-BR, evaluation reported per language.
- **Done when:** no interface text lives outside the translation catalog.

#### Block 11 · For other people · `1.0`
Anyone can install it and use it.
- Automatic updates, a signed installer if we can get a certificate, first-run
  guide, README with a demo.
- **Done when:** someone who is not the maintainer installs it without help.

## Later

Ideas that are outside the current block wait here.

- Skin picker inside the app.
- Measuring on a real weaker computer, not only on a limited strong one.
- Settle the name before `1.0`: a smart-home brand, a photo editor and an AI news app
  already use it.

## Retrospectives

Three lines per finished block: what worked, what did not, what changes next.

- **Block 2.** Worked: measuring before changing, which dropped three ideas that looked
  good. Did not: trusting one run of a score that moves by itself. Next: every change to
  the texts is measured several times.
- **Block 1.** Worked: trying each idea on a real day before building it. Did not: a check
  on a slow machine found four faults that a fast one hid. Next: the score comes before the
  change.

- **Block 0.** Worked: trying the hardest things first, a 3D pigeon and a small
  model on a modest computer. Did not: showing prototypes and terminal commands
  where a program to open was expected. Next: everything is shown in the real app,
  one double click away.
