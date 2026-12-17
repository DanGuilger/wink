import { Canvas, useFrame, useLoader, useThree } from "@react-three/fiber";
import { type RefObject, use, useCallback, useEffect, useMemo, useRef } from "react";
import {
  AgXToneMapping,
  type Mesh,
  PCFShadowMap,
  type PerspectiveCamera,
  SRGBColorSpace,
  TextureLoader,
} from "three";
import newsprint from "../../../studio/skins/newsprint.jpg";
import skins from "../../../studio/skins/skins.json";
import type { Sky } from "../scene/sky.ts";
import { pigeon } from "./attention.ts";
import { type Bird, buildBird } from "./bird.ts";
import { Flight, type Moment } from "./flight.ts";
import { away, BODY, type Box, Hop, outside, SHAPE, type Size } from "./hop.ts";
import { paintSurroundings, stagePoint } from "./light.ts";
import { Mood } from "./mood.ts";
import { Pacer } from "./pacer.ts";
import recordingUrl from "./pigeon.json?url";
import { decode, type Recording } from "./recording.ts";

const EXPOSURE = 1.12; // matches Blender's medium high contrast look
// What the sun's shadow covers: left, right, top, bottom, near, far.
const SHADOW_AREA: [number, number, number, number, number, number] = [-12, 12, 12, -12, 1, 50];

export interface LivePigeonProps {
  sky: Sky;
  /** Whether it should be here. Change it and the pigeon comes or goes. */
  home: boolean;
  /** Whether it is already here when the screen opens. */
  startsHome: boolean;
  /** Its window: as large as the screen's, so nothing ever cuts it. */
  layer: RefObject<HTMLElement | null>;
  /** The 16:9 frame of the rooftop, wherever the window put it. */
  roof: RefObject<HTMLElement | null>;
  /** The bar it perches on when the rooftop is out of sight. */
  railing: RefObject<HTMLElement | null>;
  onMoment: (moment: Moment) => void;
  onTooSlow: () => void;
}

let recordingOnce: Promise<Recording> | undefined;

async function loadRecording(): Promise<Recording> {
  const context = document.createElement("canvas").getContext("webgl2");
  if (!context) throw new Error("This browser cannot draw in 3D");
  context.getExtension("WEBGL_lose_context")?.loseContext();
  const answer = await fetch(recordingUrl);
  if (!answer.ok) throw new Error(`The pigeon's recording did not load: ${answer.status}`);
  return decode(await answer.json());
}

export default function LivePigeon(props: LivePigeonProps) {
  recordingOnce ??= loadRecording();
  const recording = use(recordingOnce);
  const pacer = useMemo(() => new Pacer(window.devicePixelRatio), []);
  const { position, lens } = recording.camera;

  return (
    <Canvas
      style={{ pointerEvents: "none" }} // everything under the glass can be pressed
      frameloop="demand" // a perched pigeon costs nothing
      dpr={pacer.pixelRatio}
      shadows={{ type: PCFShadowMap }}
      gl={{ toneMapping: AgXToneMapping, toneMappingExposure: EXPOSURE }}
      camera={{
        manual: true,
        aspect: SHAPE,
        fov: (360 / Math.PI) * Math.atan(18 / lens / SHAPE), // Blender's 36 mm sensor
        near: 1,
        far: 200,
        position: stagePoint(position),
      }}
    >
      <Stage {...props} recording={recording} pacer={pacer} />
    </Canvas>
  );
}

type StageProps = LivePigeonProps & { recording: Recording; pacer: Pacer };

const ON_RAILING = 108; // pixels of its frame there, which make a pigeon of 66
const BEATS = 3.4; // per second, like taking off in the film
const DELIVERS_AT = 0.5; // of the way in from outside

/** One pigeon, always. It is on the rooftop, on the railing, or flying between them. */
function Stage(props: StageProps) {
  const { recording, pacer, sky, home, startsHome, layer, roof, railing } = props;
  const { camera, gl, size, invalidate, setDpr } = useThree();
  const bird = useBird(recording);
  const { mood, sleep, face } = useMood(recording);
  const flight = useMemo(() => new Flight(startsHome), [startsHome]);
  const perch = useRef<"roof" | "railing">("roof");
  const hop = useRef<{ flight: Hop; to: "roof" | "railing" | "away"; delivered: boolean }>(
    undefined,
  );
  const clock = useRef(0);
  const ground = useRef<Mesh>(null);
  const told = useRef(props);
  told.current = props;
  useSurroundings(recording, sky);

  // biome-ignore lint/correctness/useExhaustiveDependencies: a new wish wakes the loop
  useEffect(() => invalidate(), [home, size, invalidate]);

  useEffect(() => {
    camera.lookAt(...stagePoint(recording.camera.target));
    const wake = () => invalidate();
    const resized = new ResizeObserver(wake);
    if (roof.current) resized.observe(roof.current);
    window.addEventListener("scroll", wake, { passive: true });
    return () => {
      resized.disconnect();
      window.removeEventListener("scroll", wake);
    };
  }, [camera, recording, roof, invalidate]);

  useFrame((_, delta) => {
    if (!roof.current || !railing.current || !layer.current) return;
    const seconds = Math.min(delta, 0.05);
    const view = { width: window.innerWidth, height: window.innerHeight };
    const boxes = {
      roof: boxOf(roof.current),
      railing: boxOnRailing(railing.current),
      away: away(ON_RAILING * 1.6, view),
    };
    // The rooftop is out of sight exactly when the railing stops at the top.
    const wanted = railing.current.getBoundingClientRect().top <= 0.5 ? "railing" : "roof";

    const leaves = (to: "roof" | "railing" | "away", from: Box) => {
      hop.current = { flight: new Hop(outside(from), view), to, delivered: to !== "railing" };
    };
    if (!hop.current) {
      if (flight.away) {
        if (home && wanted === "railing") {
          flight.skip("perched");
          leaves("railing", boxes.away);
        } else if (home) {
          perch.current = "roof";
          flight.comeHome();
        }
      } else if (flight.perched) {
        if (!home) {
          mood.settle();
          if (perch.current === "railing") leaves("away", boxes.railing);
          else if (mood.settled) flight.leave();
        } else if (perch.current !== wanted) leaves(wanted, boxes[perch.current]);
      }
    }

    let box = boxes[perch.current];
    let moving = flight.perched ? mood.advance(delta) || !home : true;
    bird.mesh.rotation.y = 0;
    if (hop.current) {
      const { flight: trip, to } = hop.current;
      trip.advance(seconds);
      clock.current += seconds;
      const air = trip.towards(boxes[to]);
      box = air.box;
      const beat = Math.sin(2 * Math.PI * BEATS * clock.current);
      bird.hold({
        ...mood.posture,
        wingsUp: mood.posture.wingsUp + air.effort * (0.5 + 0.5 * beat),
        wingsDown: mood.posture.wingsDown + air.effort * (0.5 - 0.5 * beat),
      });
      bird.mesh.rotation.y = air.turn;
      if (!hop.current.delivered && trip.share >= DELIVERS_AT) {
        hop.current.delivered = true;
        told.current.onMoment("delivers");
      }
      if (trip.done) {
        hop.current = undefined;
        if (to === "away") {
          flight.skip("away");
          told.current.onMoment("gone");
        } else {
          perch.current = to;
          told.current.onMoment("lands");
        }
      }
      moving = true;
    } else if (flight.perched) {
      bird.hold(mood.posture);
    } else {
      const moment = flight.advance(seconds);
      bird.show(flight.time);
      if (moment) told.current.onMoment(moment);
      moving = flight.moving;
      const verdict = moving ? pacer.frame(delta * 1000) : undefined;
      if (verdict === "give up") told.current.onTooSlow();
      else if (verdict) setDpr(verdict.pixelRatio);
    }

    // On the rooftop the layer scrolls with the page, so the two never come apart. In the
    // air and on the railing it stays with the window.
    const onRoof = !hop.current && perch.current === "roof";
    layer.current.style.position = onRoof ? "absolute" : "fixed";
    const scrolled = onRoof ? window.scrollY : 0;
    bird.mesh.visible = !flight.away;
    if (ground.current) ground.current.visible = onRoof;
    face(box);
    aim(camera as PerspectiveCamera, { ...box, top: box.top + scrolled }, size);
    gl.domElement.dataset.perch = hop.current ? "air" : flight.away ? "away" : perch.current;
    if (moving) invalidate();
    else sleep();
  });

  const { sun } = recording.skies[sky] as Recording["skies"][string];
  const [x, y, z] = stagePoint(recording.lamps.sun.at);
  return (
    <>
      <primitive object={bird.mesh} />
      <directionalLight
        castShadow
        color={sun.color}
        intensity={sun.watts / 1360}
        position={[x, y + 4, z]}
        shadow-mapSize={[1024, 1024]}
        shadow-radius={7}
        shadow-bias={-0.004}
        shadow-normalBias={0.06}
      >
        <orthographicCamera attach="shadow-camera" args={SHADOW_AREA} />
      </directionalLight>
      <mesh ref={ground} receiveShadow rotation-x={-Math.PI / 2}>
        <planeGeometry args={[18, 3.4]} />
        <shadowMaterial color="#2A0A0A" opacity={0.5} />
      </mesh>
    </>
  );
}

function boxOf(element: HTMLElement): Box {
  const { left, top, height } = element.getBoundingClientRect();
  return { left, top, height };
}

/** Standing on the line, at its right end. */
function boxOnRailing(railing: HTMLElement): Box {
  const line = (railing.firstElementChild ?? railing).getBoundingClientRect();
  return {
    left: line.right - BODY.right * ON_RAILING * SHAPE - 8,
    top: line.bottom - BODY.bottom * ON_RAILING + 1,
    height: ON_RAILING,
  };
}

/** Points the camera so the studio's frame falls exactly on the box. */
function aim(camera: PerspectiveCamera, { left, top, height }: Box, size: Size): void {
  camera.setViewOffset(height * SHAPE, height, -left, -top, size.width, size.height);
}

function useBird(recording: Recording): Bird {
  const sheet = useLoader(TextureLoader, newsprint);
  const bird = useMemo(() => {
    sheet.colorSpace = SRGBColorSpace;
    sheet.anisotropy = 8;
    return buildBird(recording, sheet, skins.newsprint);
  }, [recording, sheet]);
  useEffect(() => () => bird.dispose(), [bird]);
  return bird;
}

// Where its head is in the studio's frame.
const HEAD = { x: 0.72, y: 0.345 };

/** Its attention: it follows the reader and answers gestures, even from a short sleep. */
function useMood(recording: Recording) {
  const { invalidate } = useThree();
  const mood = useMemo(() => {
    const { yaw, tilt } = recording.rig;
    return new Mood({ yaw, tilt, pitch: 0 });
  }, [recording]);
  const alarm = useRef<ReturnType<typeof setTimeout>>(undefined);
  const head = useRef({ x: 0, y: 0 });

  useEffect(() => {
    const stop = pigeon.listen({
      gesture: (gesture) => {
        mood.do(gesture);
        invalidate();
      },
      look: (x, y) => {
        const right = (x - head.current.x) / (window.innerWidth * 0.45);
        const down = (y - head.current.y) / (window.innerHeight * 0.5);
        mood.look(right, down);
        invalidate();
      },
    });
    return () => {
      stop();
      clearTimeout(alarm.current);
    };
  }, [mood, invalidate]);

  const sleep = useCallback(() => {
    clearTimeout(alarm.current);
    alarm.current = setTimeout(invalidate, mood.rest * 1000);
  }, [mood, invalidate]);
  const face = useCallback(({ left, top, height }: Box) => {
    head.current = { x: left + HEAD.x * height * SHAPE, y: top + HEAD.y * height };
  }, []);
  return { mood, sleep, face };
}

function useSurroundings(recording: Recording, sky: Sky): void {
  const { gl, scene, invalidate } = useThree();
  useEffect(() => {
    const surroundings = paintSurroundings(gl, recording, sky);
    scene.environment = surroundings.texture;
    invalidate();
    return () => {
      scene.environment = null;
      surroundings.dispose();
    };
  }, [gl, scene, invalidate, recording, sky]);
}
