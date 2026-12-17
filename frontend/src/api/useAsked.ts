import createClient from "openapi-fetch";
import { useEffect, useState } from "react";
import type { components, paths } from "./schema.ts";

export type Start = components["schemas"]["Start"];

const client = () => createClient<paths>({ baseUrl: window.location.origin });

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
