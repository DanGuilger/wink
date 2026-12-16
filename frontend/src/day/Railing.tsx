import { lazy, type RefObject, Suspense, useEffect, useRef, useState } from "react";
import { StillOnError } from "../scene/Rooftop.tsx";
import type { Sky } from "../scene/sky.ts";
import { text } from "../text/text.ts";

const LivePigeon = lazy(() => import("../pigeon/LivePigeon.tsx"));

interface RailingProps {
  sky: Sky;
  top: RefObject<HTMLElement | null>;
  still: boolean;
}

/** The themes. When the rooftop is out of sight, the pigeon comes to perch here. */
export function Railing({ sky, top, still }: RailingProps) {
  const frame = useRef<HTMLDivElement>(null);
  const [near, setNear] = useState(false);
  const [wanted, setWanted] = useState(false);
  const [broken, setBroken] = useState(false);

  useEffect(() => {
    if (!top.current) return;
    const watch = new IntersectionObserver(
      ([entry]) => {
        const away = (entry?.intersectionRatio ?? 1) < 0.3;
        setNear(away);
        if (away) setWanted(true); // drawn only after someone scrolls that far
      },
      { threshold: [0.3] },
    );
    watch.observe(top.current);
    return () => watch.disconnect();
  }, [top]);

  return (
    <nav className="railing">
      <ul>
        <li aria-current="page">{text("theme.technology")}</li>
      </ul>
      {wanted && !still && !broken && (
        <div className="railing-pigeon" aria-hidden="true">
          <div ref={frame} className="railing-frame" />
          <StillOnError onError={() => setBroken(true)}>
            <Suspense>
              <LivePigeon place="railing" sky={sky} home={near} startsHome frame={frame} />
            </Suspense>
          </StillOnError>
        </div>
      )}
    </nav>
  );
}
