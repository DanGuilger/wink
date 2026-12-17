import { type ReactNode, useId, useRef, useState } from "react";
import type { Topic } from "../api/useDay.ts";
import { pigeon } from "../pigeon/attention.ts";
import { ago } from "../text/ago.ts";
import { text } from "../text/text.ts";
import { listOf } from "../text/traits.ts";
import { letGo, rearrange } from "./delivery.ts";
import { Sources } from "./Sources.tsx";

interface TopicCardProps {
  topic: Topic;
  still: boolean;
  onSay: (interested: boolean | null) => void;
  /** The reader asks what Wink knows about them. */
  onWhy: () => void;
}

/** Something that happened. Every page has the same parts in the same places: who tells
    it, the title, what happened, and what can be done. Unfolded, the text goes on. */
export function TopicCard({ topic, still, onSay, onWhy }: TopicCardProps) {
  const page = useRef<HTMLElement>(null);
  const whole = useId();
  const [open, setOpen] = useState(false);
  const [gone, setGone] = useState(false);
  const [kept, setKept] = useState(topic.interested === true);
  const name = { viewTransitionName: `topic-${topic.id}` };

  async function drop() {
    pigeon.gesture("no");
    if (page.current && !still) await letGo(page.current);
    rearrange(() => setGone(true), still);
    onSay(false);
  }

  if (gone) {
    return (
      <div className="dropped" style={name}>
        <p>{text("topic.less")}</p>
        <button
          type="button"
          className="bare"
          onClick={() => {
            rearrange(() => setGone(false), still);
            onSay(null);
          }}
        >
          {text("topic.undo")}
        </button>
      </div>
    );
  }

  return (
    <article
      ref={page}
      className="topic"
      data-topic={topic.id}
      data-open={open || undefined}
      data-kept={kept || undefined}
      style={name}
    >
      <p className="topic-told">
        {topic.why.length > 0 ? (
          <button type="button" className="topic-why" onClick={onWhy}>
            {text("topic.why", { traits: listOf(topic.why) })}
          </button>
        ) : (
          toldBy(topic)
        )}
        {" · "}
        {ago(new Date(topic.latest))}
      </p>
      <h3 lang={topic.language}>{topic.title}</h3>
      <p className="topic-short" lang={topic.language}>
        {topic.glance}
      </p>
      <div className="topic-whole" id={whole}>
        {open && <Whole topic={topic} />}
      </div>
      <div className="topic-actions">
        <button
          type="button"
          className="button button-quiet"
          aria-expanded={open}
          aria-controls={whole}
          onClick={() => {
            if (!open) pigeon.gesture("listen");
            rearrange(() => setOpen(!open), still);
          }}
        >
          {text(open ? "topic.close" : "topic.open")}
        </button>
        <div className="topic-say">
          <Say
            pressed={kept}
            icon={<KeepIcon />}
            label={text("topic.interested")}
            onClick={() => {
              if (!kept) pigeon.gesture("yes");
              setKept(!kept);
              onSay(kept ? null : true);
            }}
          />
          <Say icon={<DropIcon />} label={text("topic.notInterested")} onClick={drop} />
        </div>
      </div>
    </article>
  );
}

function toldBy({ sources, countries, tellings }: Topic): string {
  if (sources === 1) return text("topic.told.one", { source: tellings[0]?.source ?? "" });
  return text(countries > 1 ? "topic.told.countries" : "topic.told", {
    count: sources,
    countries,
  });
}

/** The topic from beginning to end, and only then where it comes from. */
function Whole({ topic }: { topic: Topic }) {
  return (
    <div className="unfolding">
      <div className="prose" lang={topic.language}>
        {topic.text.length > 0
          ? topic.text.map((paragraph) => <p key={paragraph}>{paragraph}</p>)
          : // Without a model, the sites tell it one after the other, each under its name.
            topic.tellings
              .filter((telling) => telling.glance && telling.glance !== topic.glance)
              .slice(0, 5)
              .map((telling) => (
                <p key={telling.link} lang={telling.language}>
                  <b>{text("topic.says", { source: telling.source })}</b> {telling.glance}
                </p>
              ))}
      </div>
      <Sources topic={topic} />
    </div>
  );
}

interface SayProps {
  pressed?: boolean;
  icon: ReactNode;
  label: string;
  onClick: () => void;
}

function Say({ pressed, icon, label, onClick }: SayProps) {
  return (
    <button type="button" className="say" aria-pressed={pressed} onClick={onClick}>
      {icon}
      {label}
    </button>
  );
}

const KeepIcon = () => (
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M4 3h11l5 5v13H4z" />
    <path className="icon-corner" d="M15 3v5h5z" />
  </svg>
);

const DropIcon = () => (
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M12 4v13M6 11l6 6 6-6M5 21h14" />
  </svg>
);
