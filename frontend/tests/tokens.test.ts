import { expect, test } from "vitest";
import tokens from "../../docs/brand/tokens.json" with { type: "json" };
import { tokensCss } from "../tokens.ts";

test("every theme color reaches the page, in both themes", () => {
  const [paper, night] = tokensCss().split("prefers-color-scheme: dark");

  for (const color of Object.values(tokens.theme.paper)) expect(paper).toContain(color);
  for (const color of Object.values(tokens.theme.night)) expect(night).toContain(color);
});

test("values get their units and names become CSS names", () => {
  const css = tokensCss();

  expect(css).toContain("--space-1: 4px;");
  expect(css).toContain("--duration-unfold-stagger: 170ms;");
  expect(css).toContain("--text-muted: #6B4E52;");
});
