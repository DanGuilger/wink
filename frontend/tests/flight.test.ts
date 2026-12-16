import { expect, test } from "vitest";
import { Flight, GONE, type Moment, PERCHED } from "../src/pigeon/flight.ts";

function follow(flight: Flight): Moment[] {
  const moments: Moment[] = [];
  while (flight.moving) {
    const moment = flight.advance(0.05);
    if (moment) moments.push(moment);
  }
  return moments;
}

test("arrives, delivers on the way down, and rests", () => {
  const flight = new Flight(false);
  flight.comeHome();

  expect(follow(flight)).toEqual(["delivers", "lands"]);
  expect(flight.time).toBe(PERCHED);
  expect(flight.advance(1)).toBeUndefined();
});

test("leaves and stays away until it is called", () => {
  const flight = new Flight(true);
  flight.leave();

  expect(follow(flight)).toEqual(["gone"]);
  expect(flight.time).toBe(GONE);
  expect(flight.away).toBe(true);
});

test("cannot turn around in the air", () => {
  const flight = new Flight(true);
  flight.leave();
  flight.advance(0.5);

  flight.comeHome();

  expect(follow(flight)).toEqual(["gone"]);
});
