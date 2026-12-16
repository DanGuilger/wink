import { expect, test } from "vitest";
import { ago } from "../src/text/ago.ts";
import { text } from "../src/text/text.ts";

test("fills in the values", () => {
  expect(text("topic.told", { count: 3 })).toBe("Told by 3 sites");
});

test("a missing value is an error, never a broken sentence", () => {
  expect(() => text("topic.told")).toThrow("count");
});

test.each([
  [0, "just now"],
  [59, "59 min ago"],
  [60, "1 h ago"],
  [60 * 25, "25 h ago"],
])("%i minutes ago reads %s", (minutes, words) => {
  const now = new Date(2026, 0, 2);
  expect(ago(new Date(now.getTime() - minutes * 60_000), now)).toBe(words);
});
