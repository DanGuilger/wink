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
import type { Moment } from "../pigeon/flight.ts";
import { pictures } from "./pictures.ts";
import type { Sky } from "./sky.ts";
import "./rooftop.css";

const LivePigeon = lazy(() => import("../pigeon/LivePigeon.tsx"));

interface RooftopProps {
  sky: Sky;
  /** Whether the pigeon should be on the rooftop. Change it and it comes or goes. */
  home: boolean;
  /** Whether it is already there. Undefined while nobody knows yet. */
  startsHome: boolean | undefined;
  onMoment: (moment: Moment) => void;
  /** Told when this machine shows a picture instead of a live pigeon. */
  onPicture: () => void;
}

/** The top of the day: a picture of the rooftop and a live pigeon on it. */
export function Rooftop({ sky, home, startsHome, onMoment, onPicture }: RooftopProps) {
  const prefersStill = useReducedMotion();
  const [cannotDraw, setCannotDraw] = useState(false);
  const frame = useRef<HTMLDivElement>(null);
  const still = prefersStill || cannotDraw;
  const giveUp = useCallback(() => setCannotDraw(true), []);

  useEffect(() => {
    if (still) onPicture();
  }, [still, onPicture]);

  return (
    <div className="rooftop" aria-hidden="true">
      <div ref={frame} className="rooftop-frame">
        <img
          className="rooftop-picture"
          src={pictures[sky][still && home ? "withPigeon" : "empty"]}
          alt=""
        />
      </div>
      {!still && startsHome !== undefined && (
        <div className="rooftop-live">
          <StillOnError onError={giveUp}>
            <Suspense>
              <LivePigeon
                place="rooftop"
                sky={sky}
                home={home}
                startsHome={startsHome}
                frame={frame}
                onMoment={onMoment}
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

export function useReducedMotion(): boolean {
  return useSyncExternalStore(
    (changed) => {
      const query = window.matchMedia(REDUCED_MOTION);
      query.addEventListener("change", changed);
      return () => query.removeEventListener("change", changed);
    },
    () => window.matchMedia(REDUCED_MOTION).matches,
  );
}

export class StillOnError extends Component<{ onError: () => void; children: ReactNode }> {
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
