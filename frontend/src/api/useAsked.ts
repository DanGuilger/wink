import createClient from "openapi-fetch";
import { useCallback, useEffect, useState } from "react";
import type { components, paths } from "./schema.ts";

export type ModelSetup = components["schemas"]["ModelSetup"];
export type Learned = components["schemas"]["Learned"];
export type Trait = components["schemas"]["Trait"];
export type Start = components["schemas"]["Start"];

const PROGRESS_MS = 700;

const client = () => createClient<paths>({ baseUrl: window.location.origin });

/** What is missing to write, asked only while nobody writes. */
export function useModelSetup(wanted: boolean) {
  const [api] = useState(client);
  const [setup, setSetup] = useState<ModelSetup>();
  const [asked, setAsked] = useState(0);
  const busy = setup !== undefined && setup.step !== "idle";

  // biome-ignore lint/correctness/useExhaustiveDependencies: asks again after each answer
  useEffect(() => {
    if (!wanted) return;
    let stopped = false;
    const look = async () => {
      const { data } = await api.GET("/api/model").catch(() => ({ data: undefined }));
      if (!stopped && data) setSetup(data);
    };
    look();
    const again = busy ? setInterval(look, PROGRESS_MS) : undefined;
    return () => {
      stopped = true;
      clearInterval(again);
    };
  }, [api, wanted, busy, asked]);

  const tell = useCallback(async (answer: Promise<unknown>) => {
    await answer.catch(() => undefined);
    setAsked((times) => times + 1);
  }, []);
  return {
    setup,
    bring: () => tell(api.POST("/api/model")),
    stop: () => tell(api.DELETE("/api/model")),
  };
}

/** Whether Wink opens with the computer. Undefined until it is known. */
export function useStart() {
  const [api] = useState(client);
  const [start, setStart] = useState<Start>();

  useEffect(() => {
    api
      .GET("/api/start")
      .then(({ data }) => setStart(data))
      .catch(() => undefined);
  }, [api]);

  const choose = (on: boolean) => {
    api
      .PUT("/api/start", { body: { on } })
      .then(({ data }) => setStart(data))
      .catch(() => undefined);
  };
  return { start, choose };
}

/** What Wink learned from the reader, and how to correct it. */
export function useTaste() {
  const [api] = useState(client);
  const [learned, setLearned] = useState<Learned>();

  const keep = useCallback((answer: Promise<{ data?: Learned }>) => {
    answer.then(({ data }) => data && setLearned(data)).catch(() => undefined);
  }, []);

  useEffect(() => keep(api.GET("/api/taste")), [api, keep]);

  return {
    learned,
    correct: (trait: string, level: Trait["level"] | null) =>
      keep(api.PUT("/api/taste/{trait}", { params: { path: { trait } }, body: { level } })),
    forget: () => keep(api.DELETE("/api/taste")),
  };
}
