import { expect, test } from "vitest";
import { Flight, GONE, PERCHED } from "../src/scene/flight.ts";

function land(flight: Flight): number {
  let seconds = 0;
  while (!flight.advance(0.05)) seconds += 0.05;
  return seconds;
}

test("arrives, then rests without moving", () => {
  const flight = new Flight();
  expect(flight.moving).toBe(true);

  land(flight);

  expect(flight.time).toBe(PERCHED);
  expect(flight.moving).toBe(false);
  expect(flight.advance(1)).toBe(false);
  expect(flight.time).toBe(PERCHED);
});

test("leaves and comes all the way back", () => {
  const flight = new Flight();
  land(flight);

  expect(flight.takeOff()).toBe(true);

  expect(land(flight)).toBeGreaterThan(GONE);
  expect(flight.time).toBe(PERCHED);
});

test("cannot take off while it is in the air", () => {
  expect(new Flight().takeOff()).toBe(false);
});
