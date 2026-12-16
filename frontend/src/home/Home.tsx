import { useCallback, useState } from "react";
import wordmarkDark from "../../../docs/brand/assets/wordmark-fold-dark.svg";
import wordmarkLight from "../../../docs/brand/assets/wordmark-fold-light.svg";
import { useStatus } from "../api/useStatus.ts";
import { type Pigeon, Rooftop } from "../scene/Rooftop.tsx";
import { useSky } from "../scene/sky.ts";
import { text } from "../text/text.ts";
import "./home.css";

export function Home() {
  const sky = useSky();
  const status = useStatus();
  const [flights, setFlights] = useState(0);
  const [pigeon, setPigeon] = useState<Pigeon>("flying");
  const [hasLanded, setHasLanded] = useState(false);

  const follow = useCallback((next: Pigeon) => {
    setPigeon(next);
    if (next === "perched") setHasLanded(true);
  }, []);
  const flying = pigeon === "flying";

  return (
    <main className="home" data-sky={sky}>
      <Rooftop sky={sky} flights={flights} onPigeon={follow} />
      <header className="home-words">
        <img
          className="home-wordmark"
          src={sky === "night" ? wordmarkDark : wordmarkLight}
          alt="Wink"
        />
        <h1>{text("home.title")}</h1>
        <p>{text("home.body")}</p>
        {hasLanded && pigeon !== "picture" && (
          <button
            type="button"
            className="button"
            aria-disabled={flying}
            onClick={() => !flying && setFlights((count) => count + 1)}
          >
            {text("home.practice")}
          </button>
        )}
      </header>
      <p className="notice" data-engine={status.engine} role="status">
        {status.engine === "awake" && text("status.awake", { version: status.version })}
        {status.engine === "asleep" && text("status.asleep")}
      </p>
    </main>
  );
}
