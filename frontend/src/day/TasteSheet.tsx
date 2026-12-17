import { useEffect, useId, useRef, useState } from "react";
import { type Trait, useTaste } from "../api/useAsked.ts";
import { text } from "../text/text.ts";
import { asTitle, nameOf } from "../text/traits.ts";

const LEVELS = [
  { level: -1, label: "taste.less" },
  { level: 0, label: "taste.same" },
  { level: 1, label: "taste.more" },
] as const;

/** A sheet of paper over the day: what Wink learned, for the reader to see and correct. */
export function TasteSheet({ onClose }: { onClose: () => void }) {
  const sheet = useRef<HTMLDialogElement>(null);
  const title = useId();
  const { learned, correct, forget } = useTaste();
  const [sure, setSure] = useState(false);

  useEffect(() => sheet.current?.showModal(), []);

  const traits = learned?.traits ?? [];
  const known = traits.filter((trait) => trait.level !== 0 || trait.corrected);
  const rest = traits.filter((trait) => trait.level === 0 && !trait.corrected);
  const answers = learned?.answers ?? 0;

  return (
    <dialog ref={sheet} className="taste" aria-labelledby={title} onClose={onClose}>
      <h1 id={title}>{text("taste.title")}</h1>
      {learned && (
        <>
          <p className="taste-from">
            {answers === 0
              ? text("taste.none")
              : text(answers === 1 ? "taste.from.one" : "taste.from", { count: answers })}
          </p>
          <Traits title={text("taste.learned")} traits={known} onCorrect={correct} />
          <Traits
            title={known.length > 0 ? text("taste.rest") : undefined}
            traits={rest}
            onCorrect={correct}
          />
          <p className="taste-from">{text("taste.when")}</p>
        </>
      )}
      <div className="taste-end">
        {(answers > 0 || known.length > 0) &&
          (sure ? (
            <p className="taste-sure" role="alert">
              {text("taste.forget.sure")}
              <button
                type="button"
                className="bare taste-word"
                onClick={() => {
                  forget();
                  setSure(false);
                }}
              >
                {text("taste.forget")}
              </button>
              <button type="button" className="bare taste-word" onClick={() => setSure(false)}>
                {text("taste.forget.no")}
              </button>
            </p>
          ) : (
            <button type="button" className="bare taste-word" onClick={() => setSure(true)}>
              {text("taste.forget")}
            </button>
          ))}
        <button type="button" className="button" onClick={() => sheet.current?.close()}>
          {text("taste.close")}
        </button>
      </div>
    </dialog>
  );
}

interface TraitsProps {
  title: string | undefined;
  traits: Trait[];
  onCorrect: (trait: string, level: Trait["level"] | null) => void;
}

function Traits({ title, traits, onCorrect }: TraitsProps) {
  if (!traits.length) return null;
  return (
    <section className="taste-traits">
      {title && <h2>{title}</h2>}
      <ul>
        {traits.map((trait) => (
          <li key={trait.id}>
            <Level trait={trait} onCorrect={(level) => onCorrect(trait.id, level)} />
          </li>
        ))}
      </ul>
    </section>
  );
}

function Level({
  trait,
  onCorrect,
}: {
  trait: Trait;
  onCorrect: (level: Trait["level"] | null) => void;
}) {
  return (
    <fieldset className="taste-trait">
      <legend>{asTitle(nameOf(trait.id))}</legend>
      <div className="taste-levels">
        {LEVELS.map(({ level, label }) => (
          <button
            key={level}
            type="button"
            aria-pressed={trait.level === level}
            data-usual={level === 0 || undefined}
            onClick={() => onCorrect(level)}
          >
            {text(label)}
          </button>
        ))}
      </div>
      {trait.corrected && (
        <button
          type="button"
          className="bare taste-word taste-back"
          onClick={() => onCorrect(null)}
        >
          {text("taste.back")}
        </button>
      )}
    </fieldset>
  );
}
