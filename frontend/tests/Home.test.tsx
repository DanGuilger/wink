import { act, render, screen } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import { Home } from "../src/home/Home.tsx";

const answer = (body: object, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });

beforeEach(() => {
  vi.stubGlobal("matchMedia", () => ({
    matches: true, // reduced motion: the scene is a picture, and needs no graphics
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }));
});

test("says which version is running", async () => {
  vi.stubGlobal("fetch", async () => answer({ version: "0.1.0" }));

  render(<Home />);

  expect(await screen.findByText(/Version 0\.1\.0/)).toBeVisible();
});

test("says when the engine is not answering, and recovers on its own", async () => {
  vi.useFakeTimers();
  let awake = false;
  vi.stubGlobal("fetch", async () => {
    if (!awake) throw new TypeError("Failed to fetch");
    return answer({ version: "0.1.0" });
  });

  render(<Home />);
  await act(() => vi.advanceTimersByTimeAsync(0));
  expect(screen.getByRole("status")).toHaveTextContent("not answering");

  awake = true;
  await act(() => vi.advanceTimersByTimeAsync(5000));
  expect(screen.getByRole("status")).toHaveTextContent("Version 0.1.0");
});

test("with reduced motion there is a picture and nothing to set in motion", async () => {
  vi.stubGlobal("fetch", async () => answer({ version: "0.1.0" }));

  const { container } = render(<Home />);
  await screen.findByText(/Version/);

  expect(container.querySelector(".rooftop img")).toHaveAttribute(
    "src",
    expect.stringContaining("pigeon"),
  );
  expect(screen.queryByRole("button")).toBeNull();
});
