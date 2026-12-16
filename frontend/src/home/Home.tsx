import { useLayoutEffect, useRef, useState } from "react";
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
  const screen = useRef<HTMLElement>(null);
  const lastWords = useRef<HTMLParagraphElement>(null);
  useWordsEnd(screen, lastWords);
  const flying = pigeon === "flying";

  return (
    <main ref={screen} className="home" data-sky={sky}>
      <Rooftop sky={sky} flights={flights} onPigeon={setPigeon} />
      <header className="home-words">
        <img
          className="home-wordmark"
          src={sky === "night" ? wordmarkDark : wordmarkLight}
          alt="Wink"
        />
        <h1>{text("home.title")}</h1>
        <p>{text("home.body")}</p>
        {pigeon !== "picture" && (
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
      <p ref={lastWords} className="notice" data-engine={status.engine} role="status">
        {status.engine === "awake" && text("status.awake", { version: status.version })}
        {status.engine === "asleep" && text("status.asleep")}
      </p>
    </main>
  );
}

/** Tells the scene where the words end, so the pigeon stays below them however long
    they are in another language or size. */
function useWordsEnd(
  screen: React.RefObject<HTMLElement | null>,
  last: React.RefObject<HTMLElement | null>,
): void {
  useLayoutEffect(() => {
    const [whole, end] = [screen.current, last.current];
    if (!whole || !end) return;
    const measure = () => {
      const gap = 12;
      whole.style.setProperty("--words", `${end.offsetTop + end.offsetHeight + gap}px`);
    };
    const resized = new ResizeObserver(measure);
    for (const part of [whole, ...whole.children]) resized.observe(part);
    measure();
    return () => resized.disconnect();
  }, [screen, last]);
}
