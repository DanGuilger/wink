import { useStart } from "../api/useAsked.ts";
import { text } from "../text/text.ts";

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
