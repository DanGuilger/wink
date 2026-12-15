# 0004. Tooling and quality checks

- Status: Accepted
- Date: 2026-12-15

## Context

The rules in `AGENTS.md` only hold if machines enforce them. Decision 0001 adds
a front end with its own quality needs, and decision 0002 requires the
interface to stay smooth on modest hardware. Both need checks that run on
every change.

## Options

For each job, the common choices were weighed by speed, number of tools and
how well they work on Windows. The main trade-offs:

- **Linting and formatting the front end:** ESLint with Prettier (largest
  ecosystem, two tools to configure) or Biome (one fast tool, fewer plugins).
- **Coverage:** a minimum percentage (easy to game with useless tests) or
  reported without a target.

## Decision

| Job | Back end | Front end |
|---|---|---|
| Packages and lockfile | uv, Python 3.13 | pnpm |
| Lint and format | Ruff | Biome |
| Types | pyright, strict mode | TypeScript, strict mode |
| Unit and component tests | pytest | Vitest and Testing Library |
| End-to-end tests | | Playwright |
| Visual review | | Playwright screenshot comparison |
| Performance on modest hardware | | Bundle size limit and a check with throttled CPU |
| API contract | Front-end types generated from the back end's OpenAPI schema; CI fails if they are stale | |

Across the repository:

- **One command per job:** `pnpm dev` runs the app, `pnpm check` runs every
  check, `pnpm test` runs every test.
- **pre-commit** runs the fast checks before each commit.
- **GitHub Actions** runs everything on Windows and Linux, and checks commit
  messages against Conventional Commits.
- **release-please** creates the version and changelog at the end of each block.
- **Dependabot** keeps dependencies up to date.
- **Coverage** is reported, with no percentage target: tests cover behaviour.

## Consequences

- A change that breaks types, style, tests, appearance or the modest-hardware
  budget cannot be merged unnoticed.
- Screenshot baselines must be updated on purpose when the interface changes,
  which makes every visual change explicit in review.
- Contributors install Python (through uv) and Node.js (with pnpm).
