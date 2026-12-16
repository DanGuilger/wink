import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import symbol from "../../../docs/brand/assets/symbol.svg";
import wordmarkDark from "../../../docs/brand/assets/wordmark-fold-dark.svg";
import wordmarkLight from "../../../docs/brand/assets/wordmark-fold-light.svg";
import { type Day, type Topic, useDay } from "../api/useDay.ts";
import { pigeon } from "../pigeon/attention.ts";
import type { Moment } from "../pigeon/flight.ts";
import { Rooftop, useReducedMotion } from "../scene/Rooftop.tsx";
import { useSky } from "../scene/sky.ts";
import { text } from "../text/text.ts";
import { deliver, rearrange } from "./delivery.ts";
import { Railing } from "./Railing.tsx";
import { TopicCard } from "./TopicCard.tsx";
import "./day.css";

const ALSO = 9; // after the first three
// Where the wings are in the studio's frame when the pages leave them.
const WINGS = { x: 0.5, y: 0.45 };

export function DayScreen() {
  const sky = useSky();
  const { day, asleep, sendOut, say } = useDay();
  const prefersStill = useReducedMotion();
  const [picture, setPicture] = useState(false);
  const still = prefersStill || picture;
  const top = useRef<HTMLElement>(null);
  const feed = useRef<HTMLDivElement>(null);
  const words = useRef<HTMLDivElement>(null);
  const { shown, home, startsHome, onMoment, leave } = useDelivery(day, still, feed, top);
  const [smaller, setSmaller] = useState(false);
  const onPicture = useCallback(() => setPicture(true), []);
  useAttention();
  useWordsEnd(top, words);

  const [lead, ...others] = shown?.topics ?? [];
  const card = (topic: Topic, isLead = false) => (
    <TopicCard
      key={topic.id}
      topic={topic}
      lead={isLead}
      still={still}
      onSay={(interested) => say(topic.id, interested)}
    />
  );
  const said = headline(day, shown);

  return (
    <main className="day" data-sky={sky}>
      <header ref={top} className="day-top">
        <Rooftop
          sky={sky}
          home={home}
          startsHome={startsHome}
          onMoment={onMoment}
          onPicture={onPicture}
        />
        <div ref={words} className="day-words">
          <img
            className="day-wordmark"
            src={sky === "night" ? wordmarkDark : wordmarkLight}
            alt="Wink"
          />
          {said && (
            <>
              <h1>{said.title}</h1>
              <p role="status">{said.line}</p>
            </>
          )}
          {shown && (
            <button
              type="button"
              className="button"
              aria-disabled={!home}
              onClick={() => {
                if (!home) return;
                leave();
                sendOut();
              }}
            >
              {text("day.sendOut")}
            </button>
          )}
        </div>
      </header>
      <Railing sky={sky} top={top} still={still} />
      <div className="day-feed" ref={feed}>
        {lead && card(lead, true)}
        {others.slice(0, 2).map((topic) => card(topic))}
        {others.length > 2 && <h2 className="day-also">{text("day.also")}</h2>}
        {others.slice(2, 2 + ALSO).map((topic) => card(topic))}
        {smaller && others.slice(2 + ALSO).map((topic) => card(topic))}
      </div>
      {lead && (
        <footer className="day-end">
          <img src={symbol} alt="" />
          <div>
            <p className="day-end-title">{text("day.end")}</p>
            <p>{text("day.end.next")}</p>
            {others.length > 2 + ALSO && (
              <button
                type="button"
                className="bare"
                aria-expanded={smaller}
                onClick={() => rearrange(() => setSmaller(!smaller), still)}
              >
                {smaller
                  ? text("day.smaller.hide")
                  : text("day.smaller.show", { count: others.length - 2 - ALSO })}
              </button>
            )}
          </div>
        </footer>
      )}
      {asleep && (
        <p className="notice day-notice" role="alert">
          {text("status.asleep")}
        </p>
      )}
    </main>
  );
}

function headline(day: Day | undefined, shown: Day | undefined) {
  if (!day) return undefined;
  const { sites, visited } = day;
  if (shown?.topics.length) {
    const line =
      day.wink === "out"
        ? text("day.again", { visited, sites })
        : text("day.read", { stories: shown.read.toLocaleString("en"), sites });
    return { title: text("day.title"), line };
  }
  if (day.wink === "out" || day.topics.length) {
    return { title: text("day.out.title"), line: text("day.out", { visited, sites }) };
  }
  if (day.online) return { title: text("day.nothing.title"), line: text("day.nothing") };
  return { title: text("day.lost.title"), line: text("day.lost", { sites }) };
}

/** A page let go stays where it fell until the next delivery, to be brought back. */
function withoutLetGo(day: Day): Day {
  return { ...day, topics: day.topics.filter((topic) => topic.interested !== false) };
}

/** What is on screen changes only when the pigeon brings it. */
function useDelivery(
  day: Day | undefined,
  still: boolean,
  feed: React.RefObject<HTMLElement | null>,
  top: React.RefObject<HTMLElement | null>,
) {
  const [shown, setShown] = useState<Day>();
  const [startsHome, setStartsHome] = useState<boolean>();
  const latest = useRef(day);
  latest.current = day;
  const carrying = useRef<Set<string>>(undefined);
  // Whoever sends it out sees it go, even if the sites answer before it is in the air.
  const [sent, setSent] = useState(false);
  const home = day?.wink === "back" && !sent;
  const leave = useCallback(() => setSent(!still), [still]);

  useEffect(() => {
    if (!day) return;
    const kept = day.topics.length > 0;
    // Yesterday's pages, or the ones from an hour ago, are there before it goes out.
    if (startsHome === undefined) {
      setStartsHome(kept);
      if (kept) setShown(withoutLetGo(day));
    } else if (still && day.wink === "back") {
      setShown(withoutLetGo(day));
    }
  }, [day, startsHome, still]);

  const onMoment = useCallback(
    (moment: Moment) => {
      if (moment === "gone") setSent(false);
      if (moment !== "delivers" || !latest.current) return;
      const before = feed.current?.querySelectorAll<HTMLElement>("[data-topic]") ?? [];
      carrying.current = new Set([...before].map((page) => page.dataset.topic ?? ""));
      setShown(withoutLetGo(latest.current));
    },
    [feed],
  );

  // biome-ignore lint/correctness/useExhaustiveDependencies: new pages are on screen
  useLayoutEffect(() => {
    const known = carrying.current;
    const frame = top.current?.querySelector(".rooftop-frame")?.getBoundingClientRect();
    carrying.current = undefined;
    if (!known || !frame || !feed.current) return;
    const pages = [...feed.current.querySelectorAll<HTMLElement>("[data-topic]")];
    deliver(
      pages.filter((page) => !known.has(page.dataset.topic ?? "")),
      { x: frame.left + frame.width * WINGS.x, y: frame.top + frame.height * WINGS.y },
    );
  }, [shown, feed, top]);

  return { shown, home, startsHome, onMoment, leave };
}

/** The pigeon looks where the reader does, with the pointer or the keyboard. */
function useAttention(): void {
  useEffect(() => {
    let waiting = 0;
    const follow = ({ clientX, clientY }: PointerEvent) => {
      cancelAnimationFrame(waiting);
      waiting = requestAnimationFrame(() => pigeon.look(clientX, clientY));
    };
    const focus = ({ target }: FocusEvent) => {
      if (!(target instanceof Element)) return;
      const box = target.getBoundingClientRect();
      pigeon.look(box.left + box.width / 2, box.top + box.height / 2);
    };
    window.addEventListener("pointermove", follow, { passive: true });
    window.addEventListener("focusin", focus);
    return () => {
      cancelAnimationFrame(waiting);
      window.removeEventListener("pointermove", follow);
      window.removeEventListener("focusin", focus);
    };
  }, []);
}

/** Tells the scene where the words end, so the pigeon stays below them however long
    they are in another language or size. */
function useWordsEnd(
  top: React.RefObject<HTMLElement | null>,
  words: React.RefObject<HTMLElement | null>,
): void {
  useLayoutEffect(() => {
    const [whole, said] = [top.current, words.current];
    if (!whole || !said) return;
    const measure = () => {
      whole.style.setProperty("--words", `${said.offsetTop + said.offsetHeight}px`);
    };
    const resized = new ResizeObserver(measure);
    resized.observe(said);
    measure();
    return () => resized.disconnect();
  }, [top, words]);
}
