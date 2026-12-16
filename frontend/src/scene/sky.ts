import { useEffect, useState } from "react";

export type Sky = "dawn" | "day" | "dusk" | "night";

/** The sky follows the reader's clock. The hours are in docs/brand/color.md. */
export function skyAt(hour: number): Sky {
  if (hour >= 5 && hour < 8) return "dawn";
  if (hour >= 8 && hour < 17) return "day";
  if (hour >= 17 && hour < 20) return "dusk";
  return "night";
}

const now = () => skyAt(new Date().getHours());

export function useSky(): Sky {
  const [sky, setSky] = useState(now);
  useEffect(() => {
    const minute = setInterval(() => setSky(now()), 60_000);
    return () => clearInterval(minute);
  }, []);
  return sky;
}
