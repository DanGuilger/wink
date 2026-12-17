import type { Ref } from "react";
import { pictures } from "./pictures.ts";
import type { Sky } from "./sky.ts";
import "./rooftop.css";

interface RooftopProps {
  sky: Sky;
  /** The 16:9 frame the studio composed. The live pigeon is drawn over it. */
  frame: Ref<HTMLDivElement>;
  /** On machines that cannot draw the pigeon, it is in the picture. */
  withPigeon: boolean;
}

/** The scene at the top of the day. */
export function Rooftop({ sky, frame, withPigeon }: RooftopProps) {
  return (
    <div className="rooftop" aria-hidden="true">
      <div ref={frame} className="rooftop-frame">
        <img
          className="rooftop-picture"
          src={pictures[sky][withPigeon ? "withPigeon" : "empty"]}
          alt=""
        />
      </div>
    </div>
  );
}
