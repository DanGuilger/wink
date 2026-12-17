import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import symbol from "../../../docs/brand/assets/symbol.svg";
import wordmarkDark from "../../../docs/brand/assets/wordmark-fold-dark.svg";
import wordmarkLight from "../../../docs/brand/assets/wordmark-fold-light.svg";
import { type Day, type Topic, useDay } from "../api/useDay.ts";
import { pigeon } from "../pigeon/attention.ts";
import type { Moment } from "../pigeon/flight.ts";
import { Pigeon, useReducedMotion } from "../pigeon/Pigeon.tsx";
import { Rooftop } from "../scene/Rooftop.tsx";
import { useSky } from "../scene/sky.ts";
import { ago } from "../text/ago.ts";
import { text } from "../text/text.ts";
import { deliver, type Point, rearrange } from "./delivery.ts";
import { Marked } from "./Marked.tsx";
import { ModelOffer, StartOffer } from "./Offers.tsx";
import { TasteSheet } from "./TasteSheet.tsx";
import { TopicCard } from "./TopicCard.tsx";
import "./day.css";

const TODAY = 8; // an even number, so the pages always pair up
// Where the wings are in the studio's frame when the pages leave them.
const WINGS = { x: 0.5, y: 0.45 };

export function DayScreen() {
  const sky = useSky();
  const { day, asleep, sendOut, say } = useDay();
  const prefersStill = useReducedMotion();
  const [cannotDraw, setCannotDraw] = useState(false);
  const still = prefersStill || cannotDraw;
  const top = useRef<HTMLElement>(null);
  const roof = useRef<HTMLDivElement>(null);
  const railing = useRef<HTMLElement>(null);
  const screen = useRef<HTMLElement>(null);
  const { shown, home, startsHome, onMoment, leave } = useDelivery(
    day,
    still,
    screen,
    roof,
    railing,
  );
  const [smaller, setSmaller] = useState(false);
  const [asking, setAsking] = useState(false);
  const onCannotDraw = useCallback(() => setCannotDraw(true), []);
  useAttention();

  const topics = shown?.topics ?? [];
  const today = topics.slice(0, TODAY).filter((topic) => !topic.pending);
  const pages = smaller ? [...today, ...topics.slice(TODAY)] : today;
  const unwritten = Math.min(TODAY, topics.length) - today.length;
  const said = onTheSky(day, shown);
  const silent = day?.silent ?? [];

  return (
    // Windows focuses the first thing that takes it when the window opens, and the page
    // would scroll down to a button. Here it stays at the top, and the arrows work.
    // biome-ignore lint/a11y/noNoninteractiveTabindex: it is what scrolls
    <main ref={screen} className="day" data-sky={sky} tabIndex={0}>
      <header ref={top} className="day-top">
        <Rooftop sky={sky} frame={roof} withPigeon={still && home} />
        <div className="day-words">
          <img
            className="day-wordmark"
            src={sky === "night" ? wordmarkDark : wordmarkLight}
            alt="Wink"
          />
          {said && (
            <div className="day-sky">
              <h1>{said.title}</h1>
              <p role="status">{said.line}</p>
            </div>
          )}
          {shown && topics.length > 0 && (
            <Summary
              day={day ?? shown}
              shown={shown}
              onSendOut={
                home
                  ? () => {
                      leave();
                      sendOut();
                    }
                  : undefined
              }
            />
          )}
        </div>
      </header>
      <nav ref={railing} className="railing">
        <ul>
          <li aria-current="page">{text("theme.technology")}</li>
        </ul>
      </nav>
      {topics.length > 0 && (
        <>
          <section
            className="day-feed"
            aria-label={text("day.topics")}
            data-more={unwritten > 0 || undefined}
          >
            {pages.map((topic: Topic) => (
              <TopicCard
                key={topic.id}
                topic={topic}
                still={still}
                onSay={(interested) => say(topic.id, interested)}
                onWhy={() => setAsking(true)}
              />
            ))}
          </section>
          <footer className="day-end">
            <img src={symbol} alt="" />
            <div>
              <p className="day-end-title">{text(unwritten > 0 ? "day.writing" : "day.end")}</p>
              <p>
                {unwritten > 0
                  ? text(unwritten === 1 ? "day.writing.one" : "day.writing.next", {
                      count: unwritten,
                    })
                  : text("day.end.next")}
              </p>
              {silent.length > 0 && (
                <p className="day-silent">
                  {text(silent.length === 1 ? "day.silent.one" : "day.silent", {
                    names: silent.join(", "),
                  })}
                </p>
              )}
              <StartOffer />
              <button type="button" className="bare" onClick={() => setAsking(true)}>
                {text("taste.open")}
              </button>
              {topics.length > TODAY && (
                <button
                  type="button"
                  className="bare"
                  aria-expanded={smaller}
                  onClick={() => rearrange(() => setSmaller(!smaller), still)}
                >
                  {smaller
                    ? text("day.smaller.hide")
                    : text("day.smaller.show", { count: topics.length - TODAY })}
                </button>
              )}
            </div>
          </footer>
        </>
      )}
      {asking && <TasteSheet onClose={() => setAsking(false)} />}
      {!still && startsHome !== undefined && (
        <Pigeon
          sky={sky}
          home={home}
          startsHome={startsHome}
          top={top}
          roof={roof}
          railing={railing}
          onMoment={onMoment}
          onCannotDraw={onCannotDraw}
        />
      )}
      {asleep && (
        <p className="notice day-notice" role="alert">
          {text("status.asleep")}
        </p>
      )}
    </main>
  );
}

interface SummaryProps {
  /** How Wink is doing now. */
  day: Day;
  /** What it brought last. */
  shown: Day;
  onSendOut: (() => void) | undefined;
}

/** The whole day, to be read in a minute: the first page Wink brings. */
function Summary({ day, shown, onSendOut }: SummaryProps) {
  // Until the day is told as a whole, the biggest topics stand one after the other.
  const biggest = shown.topics.slice(0, 4);
  const paragraphs =
    shown.summary.length > 0
      ? shown.summary
      : biggest.map((topic) => topic.glance || `${topic.title}.`);
  const borrowed = shown.summary.length === 0 && biggest.some((topic) => !topic.text.length);
  return (
    <section className="summary" data-topic="summary" aria-labelledby="summary-title">
      <h1 id="summary-title">{text("day.title")}</h1>
      <div className="prose">
        {paragraphs.map((paragraph) => (
          <p key={paragraph}>
            <Marked>{paragraph}</Marked>
          </p>
        ))}
      </div>
      {borrowed && day.told < day.to_tell && (
        <p className="summary-note">
          {text("day.stillTelling", { told: day.told, topics: day.to_tell })}
        </p>
      )}
      {borrowed && day.told >= day.to_tell && <ModelOffer />}
      <div className="summary-foot">
        <p role="status">{progress(day, shown)}</p>
        <button
          type="button"
          className="bare"
          aria-disabled={!onSendOut}
          onClick={() => onSendOut?.()}
        >
          {text("day.sendOut")}
        </button>
      </div>
    </section>
  );
}

function progress(day: Day, shown: Day): string {
  const { sites, countries, visited } = day;
  if (day.wink === "out") {
    return visited < sites ? text("day.again", { visited, sites }) : text("day.telling");
  }
  return text(countries > 1 ? "day.read.countries" : "day.read", {
    stories: shown.read.toLocaleString("en"),
    sites,
    countries,
    ago: ago(shown.updated ? new Date(shown.updated) : new Date()),
  });
}

/** What to say while there is no page to read. */
function onTheSky(day: Day | undefined, shown: Day | undefined) {
  if (!day || day.wink === "waking" || shown?.topics.length) return undefined;
  const { sites, visited } = day;
  if (day.wink === "out" && visited >= sites && day.to_tell > 0) {
    return { title: text("day.telling.title"), line: text("day.telling") };
  }
  if (day.wink === "out" || day.topics.length) {
    return { title: text("day.out.title"), line: text("day.out", { visited, sites }) };
  }
  if (day.online) return { title: text("day.nothing.title"), line: text("day.nothing") };
  return { title: text("day.lost.title"), line: text("day.lost", { sites }) };
}

/** What is on screen changes only when the pigeon brings it. */
function useDelivery(
  day: Day | undefined,
  still: boolean,
  screen: React.RefObject<HTMLElement | null>,
  roof: React.RefObject<HTMLElement | null>,
  railing: React.RefObject<HTMLElement | null>,
) {
  const [shown, setShown] = useState<Day>();
  const [startsHome, setStartsHome] = useState<boolean>();
  const latest = useRef(day);
  latest.current = day;
  const carrying = useRef<Set<string>>(undefined);
  // Whoever sends it out sees it go, even if the sites answer before it is in the air.
  const [sent, setSent] = useState(false);
  // A pigeon that stops being drawn halfway never says that it is gone.
  const home = day?.wink === "back" && (still || !sent);
  const leave = useCallback(() => setSent(!still), [still]);
  // A trip so quick that nobody saw it: the pigeon still goes out to bring what is new.
  const before = useRef<Day>(undefined);
  useEffect(() => {
    const wasHome = before.current?.wink === "back" && day?.wink === "back";
    if (wasHome && before.current?.updated !== day.updated) leave();
    before.current = day;
  }, [day, leave]);

  /** Changes what is on screen. Pages that were not there fly in from the pigeon. */
  const bring = useCallback(
    (change: (now: Day | undefined) => Day | undefined) => {
      carrying.current = new Set(pagesOn(screen.current).map(idOf));
      setShown(change);
    },
    [screen],
  );

  useEffect(() => {
    if (!day || day.wink === "waking") return;
    const kept = day.topics.length > 0;
    // Yesterday's pages, or the ones from an hour ago, are there before it goes out.
    if (startsHome === undefined) {
      setStartsHome(kept && day.wink === "back");
      if (kept && day.wink === "back") setShown(withoutLetGo(day));
    } else if (day.wink === "back") {
      // The summary comes first, and each page as soon as it is written.
      if (still) setShown((now) => delivered(now, day));
      else bring((now) => now && retold(now, day));
    }
  }, [day, startsHome, still, bring]);

  const onMoment = useCallback(
    (moment: Moment) => {
      if (moment === "gone") setSent(false);
      const brought = latest.current;
      if (moment === "delivers" && brought) bring((now) => delivered(now, brought));
    },
    [bring],
  );

  // biome-ignore lint/correctness/useExhaustiveDependencies: new pages are on screen
  useLayoutEffect(() => {
    const known = carrying.current;
    carrying.current = undefined;
    const pages = pagesOn(screen.current).filter((page) => known && !known.has(idOf(page)));
    if (!pages.length || !roof.current || !railing.current) return;
    deliver(pages, wings(roof.current, railing.current));
    pigeon.gesture("ruffle");
  }, [shown, screen, roof, railing]);

  return { shown, home, startsHome, onMoment, leave };
}

const pagesOn = (screen: HTMLElement | null) => [
  ...(screen?.querySelectorAll<HTMLElement>("[data-topic]") ?? []),
];
const idOf = (page: HTMLElement) => page.dataset.topic ?? "";

/** Where the pigeon is: on the railing when the rooftop is out of sight. */
function wings(roof: HTMLElement, railing: HTMLElement): Point {
  const line = (railing.firstElementChild ?? railing).getBoundingClientRect();
  if (railing.getBoundingClientRect().top <= 0.5) return { x: line.right - 50, y: line.top };
  const frame = roof.getBoundingClientRect();
  return {
    x: frame.left + frame.width * WINGS.x,
    y: frame.top + frame.height * WINGS.y,
  };
}

/** What is on screen after a delivery. The pigeon also lands with nothing new to bring. */
function delivered(shown: Day | undefined, day: Day): Day {
  return shown?.updated === day.updated ? retold(shown, day) : withoutLetGo(day);
}

/** A page let go stays where it fell until the next delivery, to be brought back. */
function withoutLetGo(day: Day): Day {
  return { ...day, topics: day.topics.filter((topic) => topic.interested !== false) };
}

/**
 * The same pages in the same places, with what was written meanwhile. A topic that only other
 * languages tell joins when Wink has told it, or leaves when it could not.
 */
function retold(shown: Day, day: Day): Day {
  if (shown.updated !== day.updated) return shown;
  const here = new Set(shown.topics.map((topic) => topic.id));
  const topics = day.topics.filter((topic) => topic.interested !== false || here.has(topic.id));
  return { ...shown, summary: day.summary, topics };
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
