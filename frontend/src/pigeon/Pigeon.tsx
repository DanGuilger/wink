import {
  Component,
  lazy,
  type ReactNode,
  type RefObject,
  Suspense,
  useEffect,
  useRef,
  useSyncExternalStore,
} from "react";
import type { LivePigeonProps } from "./LivePigeon.tsx";
import "./pigeon.css";

const LivePigeon = lazy(() => import("./LivePigeon.tsx"));

interface PigeonProps extends Omit<LivePigeonProps, "layer" | "onTooSlow"> {
  /** What holds the rooftop. The layer is at least as tall, so the two always match. */
  top: RefObject<HTMLElement | null>;
  /** Told when this machine cannot draw it. */
  onCannotDraw: () => void;
}

/** Wink, live, over everything else on screen. */
export function Pigeon({ top, onCannotDraw, ...live }: PigeonProps) {
  const layer = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const measure = () => {
      const tall = Math.max(window.innerHeight, top.current?.offsetHeight ?? 0);
      layer.current?.style.setProperty("height", `${tall}px`);
    };
    const resized = new ResizeObserver(measure);
    if (top.current) resized.observe(top.current);
    window.addEventListener("resize", measure);
    measure();
    return () => {
      resized.disconnect();
      window.removeEventListener("resize", measure);
    };
  }, [top]);

  return (
    <div ref={layer} className="pigeon" aria-hidden="true">
      <OnError tell={onCannotDraw}>
        <Suspense>
          <LivePigeon {...live} layer={layer} onTooSlow={onCannotDraw} />
        </Suspense>
      </OnError>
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

class OnError extends Component<{ tell: () => void; children: ReactNode }> {
  override state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  override componentDidCatch() {
    this.props.tell();
  }

  override render() {
    return this.state.failed ? null : this.props.children;
  }
}
