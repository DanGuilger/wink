import createClient from "openapi-fetch";
import { useEffect, useState } from "react";
import type { components, paths } from "./schema.ts";

const RETRY_MS = 5000;

export type Status =
  | { engine: "waking" }
  | { engine: "asleep" }
  | ({ engine: "awake" } & components["schemas"]["Status"]);

/** Asks the back end whether it is awake, and keeps asking until it is. */
export function useStatus(): Status {
  const [status, setStatus] = useState<Status>({ engine: "waking" });

  useEffect(() => {
    const api = createClient<paths>({ baseUrl: window.location.origin });
    const stop = new AbortController();
    let retry: ReturnType<typeof setTimeout>;

    async function ask() {
      const answer = await api
        .GET("/api/status", { signal: stop.signal })
        .catch(() => ({ data: undefined }));
      if (stop.signal.aborted) return;
      if (answer.data) {
        setStatus({ engine: "awake", ...answer.data });
      } else {
        setStatus({ engine: "asleep" });
        retry = setTimeout(ask, RETRY_MS);
      }
    }
    ask();
    return () => {
      stop.abort();
      clearTimeout(retry);
    };
  }, []);

  return status;
}
