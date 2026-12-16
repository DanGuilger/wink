import {
  Component,
  lazy,
  type ReactNode,
  Suspense,
  useCallback,
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import { pictures } from "./pictures.ts";
import type { Sky } from "./sky.ts";
import "./rooftop.css";

const LivePigeon = lazy(() => import("./LivePigeon.tsx"));

/** What the pigeon is doing. On machines that cannot draw it, it is only a picture. */
export type Pigeon = "flying" | "perched" | "picture";

interface RooftopProps {
  sky: Sky;
  /** Raise it to send the pigeon off and back. */
  flights: number;
  onPigeon: (pigeon: Pigeon) => void;
}

/** The scene behind everything: a picture of the rooftop and a live pigeon on it. */
export function Rooftop({ sky, flights, onPigeon }: RooftopProps) {
  const prefersStill = useReducedMotion();
  const [cannotDraw, setCannotDraw] = useState(false);
  const frame = useRef<HTMLDivElement>(null);
  const still = prefersStill || cannotDraw;
  const giveUp = useCallback(() => setCannotDraw(true), []);

  useEffect(() => {
    if (still) onPigeon("picture");
  }, [still, onPigeon]);

  return (
    <div className="rooftop" aria-hidden="true">
      <div ref={frame} className="rooftop-frame">
        <img
          className="rooftop-picture"
          src={pictures[sky][still ? "withPigeon" : "empty"]}
          alt=""
        />
      </div>
      {!still && (
        <div className="rooftop-live">
          <StillOnError onError={giveUp}>
            <Suspense>
              <LivePigeon
                sky={sky}
                flights={flights}
                frame={frame}
                onTakeOff={() => onPigeon("flying")}
                onLand={() => onPigeon("perched")}
                onTooSlow={giveUp}
              />
            </Suspense>
          </StillOnError>
        </div>
      )}
    </div>
  );
}

const REDUCED_MOTION = "(prefers-reduced-motion: reduce)";

function useReducedMotion(): boolean {
  return useSyncExternalStore(
    (changed) => {
      const query = window.matchMedia(REDUCED_MOTION);
      query.addEventListener("change", changed);
      return () => query.removeEventListener("change", changed);
    },
    () => window.matchMedia(REDUCED_MOTION).matches,
  );
}

class StillOnError extends Component<{ onError: () => void; children: ReactNode }> {
  override state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  override componentDidCatch() {
    this.props.onError();
  }

  override render() {
    return this.state.failed ? null : this.props.children;
  }
}
