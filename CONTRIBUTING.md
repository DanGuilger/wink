# Contributing to Wink

Thank you for stopping by. Wink grows one small block at a time, so the best
way to help is to pick something inside the
[current block](docs/roadmap.md) or make the pigeon a new skin.

## Ways to help

- **Make a skin.** The most fun one, and it needs no knowledge of the app.
- **Report a problem** or **suggest an idea** by opening an issue.
- **Suggest a news source** worth flying to.

For anything bigger than a small fix, open an issue before writing code. It
saves you from building something that does not fit the plan.

## Make a skin

A skin is the sheet of paper the pigeon is folded from.

1. Draw one image, 2048 × 1438 pixels. Any tool works. The left edge becomes
   the tail, the right edge the head, and the middle line the spine. The lower
   half is the side people see most.
2. Save it as `studio/skins/your-skin.jpg`.
3. Add four values to `studio/skins/skins.json`:

   ```json
   "your-skin": { "name": "Your skin", "ink": "#1F3C9A", "roughness": 0.8, "coat": 0 }
   ```

   `ink` colors the wing bars and flight feathers. `roughness` goes from 0
   (mirror) to 1 (blotting paper), and `coat` adds a layer of varnish.
4. See it both ways, open and folded:

   ```sh
   blender -b --factory-startup -P studio/pigeon/studio.py -- still --skin your-skin --time 1.9 --out studio/out/open.png
   blender -b --factory-startup -P studio/pigeon/studio.py -- still --skin your-skin --out studio/out/folded.png
   ```

5. Open a pull request with the two pictures.

It should be **one whole printed sheet with a small story**: a map, a letter, a
recipe. The neck and the eye never change. Only send art you made or have the
right to share under the MIT license.

## Set up

You need [Node.js](https://nodejs.org/) 22 or newer,
[pnpm](https://pnpm.io/installation) and
[uv](https://docs.astral.sh/uv/getting-started/installation/), which also brings
the right Python.

```sh
pnpm install
pnpm --filter @wink/frontend exec playwright install chromium
uv run --project backend pre-commit install
```

| Command | What it does |
| --- | --- |
| `pnpm start` | Builds Wink and opens its window |
| `pnpm package` | Makes `dist/Wink/Wink.exe`, with everything inside |
| `pnpm evaluate` | Gives Wink its [two scores](docs/evaluation.md). Needs Ollama and takes about ten minutes |
| `pnpm installer` | Wraps it in an installer, in `dist/`. Needs [Inno Setup](https://jrsoftware.org/isinfo.php) 6.7 |
| `pnpm dev` | Opens Wink in the browser and reloads it as you edit |
| `pnpm check` | Style, types and the contract between the two halves |
| `pnpm test` | Every test, in Python, in TypeScript and in the browser |
| `pnpm types` | Rewrites the front end's API types after a change in the back end |
| `pnpm measure` | How smoothly the pigeon lands on your machine, after `pnpm build` |

If you changed how something looks on purpose, update its pictures on Windows
with `pnpm --filter @wink/frontend test:e2e --update-snapshots=changed` and
commit them with the change.

To work on the pigeon itself you also need
[Blender 4.5](https://www.blender.org/download/lts/4-5/); the
[studio guide](studio/README.md) has the details.

## Before you open a pull request

- Read [AGENTS.md](AGENTS.md). Its rules apply to people and to AI agents.
- Keep one change per pull request, and say why it is needed.
- Write commits as [Conventional Commits](https://www.conventionalcommits.org/):
  `feat(skins): add recipe skin`.
- Run `pnpm check` and `pnpm test`.
- Update the docs that describe what you changed.
- Follow the [brand book](docs/brand/README.md) for anything people will see.

Everything in the repository is written in English. If English is not your
first language, do not worry about it: we will polish the words together.
