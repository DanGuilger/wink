import createClient from "openapi-fetch";
import { useCallback, useEffect, useRef, useState } from "react";
import type { components, paths } from "./schema.ts";

export type Day = components["schemas"]["Day"];
export type Topic = components["schemas"]["TopicOfTheDay"];

const WHILE_WAKING_MS = 150;
const WHILE_BUSY_MS = 700;
const WHILE_BACK_MS = 4000; // shorter than a trip, so the pigeon is seen leaving
const RETRY_MS = 5000;

interface Newsroom {
  /** The last answer. Undefined until the first one. */
  day: Day | undefined;
  /** Whether the back end stopped answering. */
  asleep: boolean;
  sendOut: () => void;
  say: (topic: string, interested: boolean | null) => void;
}

/** Keeps up with the day: often while Wink is busy, and now and then when it is not. */
export function useDay(): Newsroom {
  const [day, setDay] = useState<Day>();
  const [asleep, setAsleep] = useState(false);
  const askNow = useRef(() => {});
  const [api] = useState(() => createClient<paths>({ baseUrl: window.location.origin }));

  useEffect(() => {
    let next: ReturnType<typeof setTimeout>;
    let stopped = false;

    async function ask() {
      clearTimeout(next);
      const { data } = await api.GET("/api/day").catch(() => ({ data: undefined }));
      if (stopped) return;
      setAsleep(!data);
      if (data) setDay(data);
      const busy = data && (data.wink === "out" || data.told < data.to_tell);
      const awake = busy ? WHILE_BUSY_MS : WHILE_BACK_MS;
      const wait = data?.wink === "waking" ? WHILE_WAKING_MS : awake;
      next = setTimeout(ask, data ? wait : RETRY_MS);
    }
    askNow.current = ask;
    ask();
    return () => {
      stopped = true;
      clearTimeout(next);
    };
  }, [api]);

  const sendOut = useCallback(() => {
    const ask = () => askNow.current();
    api.POST("/api/flights").then(ask, ask);
  }, [api]);

  const say = useCallback(
    (topic: string, interested: boolean | null) => {
      const path = { topic };
      api
        .PUT("/api/topics/{topic}/interest", { params: { path }, body: { interested } })
        .catch(() => setAsleep(true));
    },
    [api],
  );

  return { day, asleep, sendOut, say };
}
