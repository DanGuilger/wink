// The brand's exact values live in docs/brand/tokens.json. This turns them into CSS
// variables at build time, so no color, font or duration is ever copied by hand.

import type { Plugin } from "vite";
import tokens from "../docs/brand/tokens.json" with { type: "json" };

const MODULE = "virtual:tokens.css";

export function tokensCss(): string {
  const { palette, theme, font, space, corner, duration, easing } = tokens;
  return `
:root {
  color-scheme: light dark;
  ${variables("", palette)}
  ${variables("", theme.paper)}
  ${variables("font-", font, (name) => `"${name} Variable"`)}
  ${variables("space-", Object.fromEntries(space.map((size, i) => [i + 1, size])), px)}
  ${variables("corner-", corner, px)}
  ${variables("duration-", duration, (ms) => `${ms}ms`)}
  ${variables("ease-", easing)}
}
@media (prefers-color-scheme: dark) {
  :root {
    ${variables("", theme.night)}
  }
}`;
}

function variables<T extends string | number>(
  prefix: string,
  values: Record<string, T>,
  format: (value: T) => string = String,
): string {
  return Object.entries(values)
    .map(([name, value]) => `--${prefix}${kebab(name)}: ${format(value)};`)
    .join(" ");
}

const px = (size: number) => `${size}px`;
const kebab = (name: string) => name.replace(/[A-Z]/g, (letter) => `-${letter.toLowerCase()}`);

export function brandTokens(): Plugin {
  return {
    name: "wink-brand-tokens",
    resolveId: (id) => (id === MODULE ? `\0${MODULE}` : undefined),
    load: (id) => (id === `\0${MODULE}` ? tokensCss() : undefined),
  };
}
