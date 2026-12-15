# 0001. App stack: Python back end, React front end

- Status: Accepted
- Date: 2026-12-15

## Context

Wink needs two very different strengths. The back end reads news sources,
runs local models and evaluates their quality, where Python has the best
tools. The interface must be crafted to a high standard: fluid motion and a
strong visual identity of our own, at the level of motion quality seen on the
Render and Neon websites. The interface holds tabs, a Pinterest-style welcome
journey and an animated pigeon with several states.

## Options

- **Python only**, with server-rendered pages and HTMX. One language and fewer
  moving parts, but an ambitious interface would force a rewrite of the
  presentation layer later.
- **Python back end and a TypeScript front end.** Two languages and a build
  step, but no ceiling on the interface.
  - *Svelte*: lighter, with good built-in transitions, but a smaller ecosystem
    for advanced motion.
  - *React*: the widest ecosystem for motion (Motion), 3D and WebGL (React
    Three Fiber) and animated characters with state machines (Rive).

## Decision

- **Back end:** Python with FastAPI. It owns sources, models, evaluation and
  data, and serves the app on the user's machine.
- **Front end:** TypeScript and React, built with Vite, running in the
  browser. No server-side rendering framework: everything is local, so it
  would add weight without benefit.
- **Contract:** the front end's API types are generated from the back end's
  schema, so a change on one side breaks the build instead of failing at
  runtime.
- **Layout:** one repository with `backend/` and `frontend/`, one CI and one
  version per block.

## Consequences

- The front end is a first-class part of the project and needs its own
  quality rules: strict types, component tests and visual review of interface
  changes. They are recorded with the tooling decision.
- Contributors need both Python and Node.js toolchains.
- A desktop package, if ever wanted, can wrap this app later without changing
  the decision.
