import dawn from "./rooftop/dawn.jpg";
import dawnPigeon from "./rooftop/dawn-pigeon.jpg";
import day from "./rooftop/day.jpg";
import dayPigeon from "./rooftop/day-pigeon.jpg";
import dusk from "./rooftop/dusk.jpg";
import duskPigeon from "./rooftop/dusk-pigeon.jpg";
import night from "./rooftop/night.jpg";
import nightPigeon from "./rooftop/night-pigeon.jpg";
import type { Sky } from "./sky.ts";

export const pictures: Record<Sky, { empty: string; withPigeon: string }> = {
  dawn: { empty: dawn, withPigeon: dawnPigeon },
  day: { empty: day, withPigeon: dayPigeon },
  dusk: { empty: dusk, withPigeon: duskPigeon },
  night: { empty: night, withPigeon: nightPigeon },
};
