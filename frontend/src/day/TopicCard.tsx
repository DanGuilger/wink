import { type ReactNode, useId, useRef, useState } from "react";
import type { Topic } from "../api/useDay.ts";
import { pigeon } from "../pigeon/attention.ts";
import { ago } from "../text/ago.ts";
import { text } from "../text/text.ts";
import { letGo, rearrange } from "./delivery.ts";

const TELLINGS = 6;

interface TopicCardProps {
  topic: Topic;
  lead?: boolean;
  still: boolean;
  onSay: (interested: boolean | null) => void;
}

/** Something that happened: a page that unfolds, is kept, or falls away. */
export function TopicCard({ topic, lead = false, still, onSay }: TopicCardProps) {
  const page = useRef<HTMLElement>(null);
  const details = useId();
  const [open, setOpen] = useState(false);
  const [gone, setGone] = useState(false);
  const [kept, setKept] = useState(topic.interested === true);

  async function drop() {
    pigeon.gesture("no");
    if (page.current && !still) await letGo(page.current);
    rearrange(() => setGone(true), still);
    onSay(false);
  }

  if (gone) {
    return (
      <div className="dropped">
        <span>{text("topic.less")}</span>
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
      data-lead={lead || undefined}
      data-open={open || undefined}
      data-kept={kept || undefined}
      lang={topic.language}
      style={{ viewTransitionName: `topic-${topic.id}` }}
    >
      <p className="topic-told" lang="en">
        {topic.sources === 1
          ? text("topic.told.one", { source: topic.tellings[0]?.source ?? "" })
          : text("topic.told", { count: topic.sources })}
        {" · "}
        {ago(new Date(topic.latest))}
      </p>
      <h2>{topic.title}</h2>
      {topic.glance && <p className="topic-glance">{topic.glance}</p>}
      {open && <Tellings id={details} topic={topic} />}
      <div className="topic-actions" lang="en">
        <button
          type="button"
          className={lead ? "button" : "button button-quiet"}
          aria-expanded={open}
          aria-controls={open ? details : undefined}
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

function Tellings({ id, topic }: { id: string; topic: Topic }) {
  const shown = topic.tellings.slice(0, TELLINGS);
  const others = topic.tellings.slice(TELLINGS);
  return (
    <section id={id} className="tellings">
      <h3 lang="en">{text("topic.tellings")}</h3>
      <ul>
        {shown.map((telling) => (
          <li key={telling.link} lang={telling.language}>
            <a href={telling.link} target="_blank" rel="noreferrer">
              <span className="telling-source">{telling.source}</span>
              <span className="telling-title">{telling.title}</span>
              {telling.glance && telling.glance !== topic.glance && (
                <span className="telling-glance">{telling.glance}</span>
              )}
            </a>
          </li>
        ))}
      </ul>
      {others.length > 0 && (
        <p lang="en">
          {text("topic.moreSites", {
            count: others.length,
            names: others.map((telling) => telling.source).join(", "),
          })}
        </p>
      )}
    </section>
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
