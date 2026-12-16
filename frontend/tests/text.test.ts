import { expect, test } from "vitest";
import { text } from "../src/text/text.ts";

test("fills in the values", () => {
  expect(text("status.awake", { version: "0.1.0" })).toBe(
    "Version 0.1.0. Nothing leaves this computer.",
  );
});

test("a missing value is an error, never a broken sentence", () => {
  expect(() => text("status.awake")).toThrow("version");
});
