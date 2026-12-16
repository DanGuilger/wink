# Studio

Everything Wink shows of its pigeon is built here, from code: the film, the
skins, the logo and the animation that will run in the app.

| Folder    | What it makes                                       |
| --------- | --------------------------------------------------- |
| `pigeon/` | The 3D model, its choreography and the rooftop      |
| `sheets/` | The printed sheet of each skin                      |
| `skins/`  | The finished sheets and the values of each skin     |
| `logo/`   | The symbol, cut from the model, and the folded word |

## Render the pigeon

You need [Blender 4.5](https://www.blender.org/download/lts/4-5/). A graphics
card helps a lot, but everything also renders without one. Run from the root of
the repository:

```sh
blender -b --factory-startup -P studio/pigeon/studio.py -- still --out studio/out/pigeon.png
```

On Windows, `blender` is usually
`"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"`.

| Command   | What you get                                                                  |
| --------- | ----------------------------------------------------------------------------- |
| `still`   | One picture. Try `--skin map`, `--sky night`, `--shot portrait`, `--time 3.1` |
| `film`    | Every frame of the film, into the folder given by `--out`                     |
| `key-art` | The pigeon perched on the folded word                                         |
| `plate`   | The empty rooftop, to go behind the live pigeon                               |
| `web`     | The animation, the camera and the light as JSON, for the app                  |
| `facets`  | The facets the camera sees, as polygons, for the logo                         |

For a quick draft add `--width 640 --samples 24`.

## Redraw the sheets

Needs Node.js, pnpm and Google Chrome. The fonts come from Google Fonts.

```sh
cd studio
pnpm install
pnpm sheets            # every skin
pnpm sheets map        # only one
```

A skin does not have to be drawn with code. Any 2048 × 1438 image in `skins/`
works: see [Make a skin](../CONTRIBUTING.md#make-a-skin).

## Redraw the logo

Needs [uv](https://docs.astral.sh/uv/).

```sh
uv run studio/logo/draw.py
```

Then bring the program's icon up to date:

```sh
uv run studio/logo/icon.py
```

`draw.py` reads `logo/facets.json`, which comes from the model in the middle of the
wink. Rebuild that file only when the pigeon itself changes:

```sh
blender -b --factory-startup -P studio/pigeon/studio.py -- facets --shot profile --time 5.46 --width 1600 --out studio/logo/facets.json
```

## Refresh the pictures

Needs uv and ffmpeg. The README, the brand book and the app show smaller copies
of these renders:

| Render | Into `studio/out/` |
| --- | --- |
| `film` | `film/` |
| `key-art` | `key-art.png` |
| `still --skin <name>`, once per skin | `skin-<name>.png` |
| `plate --sky <name>`, once per sky | `rooftop-<name>.png` |
| `still --shot live --time 5.1 --sky <name>`, once per sky | `rooftop-<name>-pigeon.png` |

```sh
uv run studio/pictures.py
```

The app plays the animation itself instead of a film. When the pigeon, the
camera or the light changes, record it again along with the rooftop pictures:

```sh
blender -b --factory-startup -P studio/pigeon/studio.py -- web --out frontend/src/scene/pigeon.json
```

That file also has the pigeon's muscles, which let the app move it live: the head, the
wink, the wings and the crouch. `frontend/src/pigeon/mood.ts` decides when to use them.

## How the fold works

The body is one continuous sheet. Its cross-sections are cut open along the
belly, so it unrolls into the flat page, and wings and tail are regions of that
same page that peel off as it rolls up. That is why a headline you read on the
open page ends up wrapped around the pigeon.

`page.py` rolls the paper, `choreography.py` decides what happens when,
`model.py` knows where each part is at any instant, and `stage.py` builds the
rooftop and the light.
