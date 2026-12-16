# 0005. Visual identity: a pigeon folded from paper, in real 3D

- Status: Accepted
- Date: 2026-12-16

## Context

Two earlier identities were rejected: a flat one that looked amateur, and one
built on a full-screen iridescent pattern that had nothing to do with news or
pigeons. Both drew the mascot by hand in vector code, which was the wrong tool.

## Options

- **2D character in Rive.** Light and interactive, but flat, and it needs an
  illustrator.
- **3D model rendered only as video.** Film quality, but it cannot react to the
  reader or change skins.
- **One low-poly 3D model for everything.** The same geometry makes the film,
  the live scene and the logo. It needs a 3D pipeline and care with weak
  machines.

## Decision

- The identity is the [brand book](../brand/README.md): the news folds itself
  into a paper pigeon on a rooftop.
- The pigeon is modeled, animated and rendered in **Blender**, from scripts, so
  anyone can rebuild it.
- The app draws it live with **three.js** through React Three Fiber, over a
  background rendered in Blender.
- **Skins** change only the printed sheet, the ink and the finish. Newsprint is
  the default, and the reader can choose another.
- No control keeps the browser's default look.

## Consequences

- New skins are cheap: one image and a few values.
- The live scene is the heaviest part of the interface. It must be measured on
  the modest profile of [decision 0002](0002-local-models-and-modest-hardware.md),
  and a still image always stands in when it cannot run.
- Contributors need Blender only to change the pigeon, not to work on the app.
