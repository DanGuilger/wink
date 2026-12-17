import { useId } from "react";
import type { Topic } from "../api/useDay.ts";
import { text } from "../text/text.ts";

const SHOWN = 6;

/** The original stories, for whoever wants to go all the way. */
export function Sources({ topic }: { topic: Topic }) {
  const { tellings, sources, countries } = topic;
  const title = useId();
  const others = tellings.slice(SHOWN);
  return (
    <section className="sources" aria-labelledby={title}>
      <h4 id={title}>
        {countries > 1
          ? text("topic.sources.countries", { count: sources, countries })
          : text("topic.sources")}
      </h4>
      <ul>
        {tellings.slice(0, SHOWN).map((telling) => (
          <li key={telling.link} lang={telling.language}>
            <a href={telling.link} target="_blank" rel="noreferrer">
              <span className="source-name">{telling.source}</span>
              <span className="source-title">{telling.title}</span>
            </a>
          </li>
        ))}
      </ul>
      {others.length > 0 && (
        <p className="sources-others">
          {text("topic.moreSites", {
            count: others.length,
            names: others.map((telling) => telling.source).join(", "),
          })}
        </p>
      )}
    </section>
  );
}
