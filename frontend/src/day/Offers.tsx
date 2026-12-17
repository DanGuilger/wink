import { type ModelSetup, useModelSetup, useStart } from "../api/useAsked.ts";
import { text } from "../text/text.ts";

/** When nothing on this computer can write, Wink says so and offers to bring what can. */
export function ModelOffer() {
  const { setup, bring, stop } = useModelSetup(true);
  return (
    <div className="offer" aria-live="polite">
      <p className="summary-note">{text("day.noModel")}</p>
      {setup && <Step setup={setup} bring={bring} stop={stop} />}
    </div>
  );
}

interface StepProps {
  setup: ModelSetup;
  bring: () => void;
  stop: () => void;
}

function Step({ setup, bring, stop }: StepProps) {
  const { missing, possible, gigabytes, step, got, of, problem } = setup;
  if (step === "done" || (missing === "nothing" && step === "idle")) {
    return <p className="summary-note">{text("model.done")}</p>;
  }
  if (!possible) {
    return (
      <p className="summary-note">
        {text("model.byHand")}{" "}
        <a href="https://ollama.com/download" target="_blank" rel="noreferrer">
          ollama.com
        </a>
      </p>
    );
  }
  if (step === "idle") {
    return (
      <>
        <p className="summary-note">
          {problem
            ? text(`model.problem.${problem}`)
            : text("model.offer", { size: gigabytes })}
        </p>
        <button type="button" className="button button-quiet" onClick={bring}>
          {text(problem ? "model.again" : "model.get")}
        </button>
      </>
    );
  }
  const share = of > 0 ? Math.min(1, got / of) : undefined;
  return (
    <>
      <p className="summary-note">
        {text(`model.${step}`, { got: got.toFixed(1), of: of.toFixed(1) })}
      </p>
      <div
        className="offer-progress"
        role="progressbar"
        aria-label={text("model.progress")}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={share === undefined ? undefined : Math.round(share * 100)}
      >
        <span style={{ transform: `scaleX(${share ?? 1})` }} />
      </div>
      <button type="button" className="bare" onClick={stop}>
        {text("model.stop")}
      </button>
    </>
  );
}

/** Offered once, at the end of the day. Wink never turns it on by itself. */
export function StartOffer() {
  const { start, choose } = useStart();
  if (!start?.possible || start.asked) return null;
  return (
    <div className="offer day-offer">
      <p>{text("start.offer")}</p>
      <div className="offer-answers">
        <button type="button" className="button button-quiet" onClick={() => choose(true)}>
          {text("start.yes")}
        </button>
        <button type="button" className="bare" onClick={() => choose(false)}>
          {text("start.no")}
        </button>
      </div>
    </div>
  );
}
