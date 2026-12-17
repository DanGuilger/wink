<p align="center">
  <img src="docs/brand/assets/key-art.jpg" alt="The word wink folded out of paper on a rooftop at dusk, with a newsprint pigeon perched on the k">
</p>

# Wink

**A carrier pigeon for your news.** Every day it flies across the internet,
brings back only what matters to you, and tells no one what you read.

Wink is an open-source program that reads the news so you do not have to. Each
theme you care about becomes a feed of what happened today, told by Wink in a few
plain sentences, not a list of links. Open a topic to know more, ask about it, or
say it does not interest you. It all runs on your own computer, with a small local
model.

<p align="center">
  <img src="docs/brand/assets/film.webp" width="960" alt="A newspaper page drifts over the rooftops, folds itself into a pigeon, lands, winks and flies away">
</p>

> [!NOTE]
> Wink is being built in the open. It already tells you what happened in technology
> today, in its own words, from 161 sites in 30 countries. Asking it questions and more themes come
> next. Follow the [roadmap](docs/roadmap.md).

## Try it

On Windows, get the installer from the [latest version](https://github.com/DanGuilger/wink/releases).
It is a test version and is not signed yet, so Windows asks before opening it.

To run it from here:

You need [Node.js](https://nodejs.org/) 22 or newer,
[pnpm](https://pnpm.io/installation) and
[uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
git clone https://github.com/DanGuilger/wink.git
cd wink
pnpm install
pnpm start
```

Wink writes with a local model through [Ollama](https://ollama.com/). If there is none,
it shows the day in the words of the sites and offers to get one, about 7 GB. By hand it is
`ollama pull gemma4:e2b`, or `gemma4:e4b` with a graphics card of 8 GB or more.

On Windows, closing the window leaves Wink next to the clock, so the day is ready when you
open it. *Leave*, in its menu there, closes it for real.

It opens in its own window, under the sky of whatever time it is. On Linux that
window needs GTK or Qt with a web engine; without them, Wink opens in your
browser. A Windows installer comes with `0.1`.

On Windows, `pnpm package` makes `dist/Wink/Wink.exe`, which opens with a double
click and needs none of the tools above. `pnpm installer` wraps it in an installer, with
[Inno Setup](https://jrsoftware.org/isinfo.php).

![Wink at dusk: the summary of the day next to the newsprint pigeon on the rooftop, and the first topics below. The news in it is made up](docs/app.jpg)

## What it stands for

- **Private by design.** Your profile never leaves your machine, and there is
  no telemetry.
- **Made for ordinary computers.** The target is 8 GB of RAM and no graphics
  card. If no model can run, Wink still works.
- **Measured, not claimed.** With its larger model, the summary of two real days had 88%
  and 83% of what mattered, and 97% of the sentences were in their sources.
  [How it is measured](docs/evaluation.md), and what still goes wrong.
- **Nothing without a source.** Every topic shows the sites it comes from. Pointing each
  sentence to its own is [still to come](docs/roadmap.md).
- **Calm.** No infinite scroll, no streaks, no "breaking". One delivery, and
  then you are done.

## Choose the paper

The pigeon is folded from a single printed sheet, and you choose which one.

<table>
  <tr>
    <td align="center" width="25%"><img src="docs/brand/assets/skins/newsprint.jpg" width="200" alt="Newsprint pigeon"><br>Newsprint</td>
    <td align="center" width="25%"><img src="docs/brand/assets/skins/airmail.jpg" width="200" alt="Airmail pigeon"><br>Airmail</td>
    <td align="center" width="25%"><img src="docs/brand/assets/skins/plumage.jpg" width="200" alt="Plumage pigeon"><br>Plumage</td>
    <td align="center" width="25%"><img src="docs/brand/assets/skins/lacquer.jpg" width="200" alt="Lacquer pigeon"><br>Lacquer</td>
  </tr>
  <tr>
    <td align="center" width="25%"><img src="docs/brand/assets/skins/map.jpg" width="200" alt="Map pigeon"><br>Map</td>
    <td align="center" width="25%"><img src="docs/brand/assets/skins/blueprint.jpg" width="200" alt="Blueprint pigeon"><br>Blueprint</td>
    <td align="center" width="25%"><img src="docs/brand/assets/skins/star-chart.jpg" width="200" alt="Star chart pigeon"><br>Star chart</td>
    <td align="center" width="25%"><img src="docs/brand/assets/skins/sheet-music.jpg" width="200" alt="Sheet music pigeon"><br>Sheet music</td>
  </tr>
</table>

A new skin is one image and four values.
[Here is how to make one](CONTRIBUTING.md#make-a-skin).

## Where it stands

| Version | What arrives | |
|---|---|---|
| Foundation | Decisions, identity, a program that opens | Done |
| `0.1` | What happened in technology, told by Wink, and a Windows installer | Done |
| `0.2` | Always ready next to the clock, with a score for what it chooses and writes | Done |
| `0.3` | Learning what interests you | **Now** |
| `0.4` – `0.5` | Better texts on any computer, answering questions | |
| `0.6` – `0.8` | Games, pop culture, finance, the welcome journey | |
| `0.9` – `1.0` | A page with the best of every theme, the app in Portuguese, automatic updates | |

## Look inside

- [Brand book](docs/brand/README.md): why a pigeon, why paper, and every rule
  behind how Wink looks, moves and speaks.
- [Studio](studio/README.md): the pigeon is code. Rebuild the film, the skins
  and the logo with a few commands.
- [Decisions](docs/decisions/README.md): each choice that shaped the project,
  with the options that lost.
- [Contributing](CONTRIBUTING.md): how to help, and the rules everyone follows.

## License

[MIT](LICENSE).
