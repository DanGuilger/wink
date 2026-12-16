import { Canvas, useFrame, useLoader, useThree } from "@react-three/fiber";
import {
  type RefObject,
  use,
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
} from "react";
import {
  AgXToneMapping,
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
import { paintSurroundings, stagePoint } from "./light.ts";
import { Mood } from "./mood.ts";
import { Pacer } from "./pacer.ts";
import recordingUrl from "./pigeon.json?url";
import { decode, type Recording } from "./recording.ts";

const SHAPE = 16 / 9; // of the frame
const EXPOSURE = 1.12; // matches Blender's medium high contrast look
// What the sun's shadow covers: left, right, top, bottom, near, far.
const SHADOW_AREA: [number, number, number, number, number, number] = [-12, 12, 12, -12, 1, 50];

interface LivePigeonProps {
  sky: Sky;
  /** On the rooftop it flies like in the film. On the railing it is small and flutters. */
  place: "rooftop" | "railing";
  /** Whether it should be here. Change it and the pigeon comes or goes. */
  home: boolean;
  /** Whether it is already here when the screen opens. */
  startsHome: boolean;
  /** The 16:9 frame the camera was composed for, wherever the window put it. */
  frame: RefObject<HTMLElement | null>;
  onMoment?: (moment: Moment) => void;
  onTooSlow?: () => void;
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
      frameloop="demand" // a perched pigeon costs nothing
      dpr={pacer.pixelRatio}
      shadows={props.place === "rooftop" && { type: PCFShadowMap }}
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

function Stage(props: StageProps) {
  const { recording, sky, frame, place } = props;
  useCameraOnFrame(recording, frame);
  useSurroundings(recording, sky);
  return place === "rooftop" ? <OnRooftop {...props} /> : <OnRailing {...props} />;
}

function OnRooftop({ recording, pacer, sky, home, startsHome, frame, ...tell }: StageProps) {
  const { invalidate, setDpr } = useThree();
  const bird = useBird(recording);
  const { mood, sleep } = useMood(recording, frame);
  const flight = useMemo(() => new Flight(startsHome), [startsHome]);
  const told = useRef(tell);
  told.current = tell;

  // biome-ignore lint/correctness/useExhaustiveDependencies: a new wish wakes the loop
  useEffect(() => invalidate(), [home, invalidate]);

  useFrame((_, delta) => {
    if (flight.perched) {
      const moving = mood.advance(delta);
      bird.hold(mood.posture);
      if (!home) {
        mood.settle();
        if (mood.settled) flight.leave();
      }
      if (moving || !home) invalidate();
      else sleep();
      return;
    }
    if (home) flight.comeHome();
    const wasFlying = flight.moving;
    const moment = flight.advance(Math.min(delta, 0.05));
    bird.show(flight.time);
    if (moment) told.current.onMoment?.(moment);
    if (flight.away) return;
    invalidate();
    if (!wasFlying) return;
    const verdict = pacer.frame(delta * 1000);
    if (verdict === "give up") told.current.onTooSlow?.();
    else if (verdict) setDpr(verdict.pixelRatio);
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
      <mesh receiveShadow rotation-x={-Math.PI / 2}>
        <planeGeometry args={[18, 3.4]} />
        <shadowMaterial color="#2A0A0A" opacity={0.5} />
      </mesh>
    </>
  );
}

const FLUTTER_SECONDS = 0.85;
const FLUTTER_FROM: [number, number] = [7, 11]; // right and up, outside its little window
const BEATS = 3.4; // per second, like taking off in the film

/** The small pigeon that keeps the reader company once the rooftop is out of sight. */
function OnRailing({ recording, home, frame }: StageProps) {
  const { invalidate } = useThree();
  const bird = useBird(recording);
  const { mood, sleep } = useMood(recording, frame);
  const away = useRef(1);
  const clock = useRef(0);

  // biome-ignore lint/correctness/useExhaustiveDependencies: a new wish wakes the loop
  useEffect(() => invalidate(), [home, invalidate]);

  useFrame((_, delta) => {
    const seconds = Math.min(delta, 0.05);
    const step = seconds / FLUTTER_SECONDS;
    const before = away.current;
    away.current = home ? Math.max(0, before - step) : Math.min(1, before + step);
    const moving = mood.advance(delta);

    const distance = away.current ** 2;
    const beat = Math.sin(2 * Math.PI * BEATS * clock.current);
    const effort = Math.min(1, away.current * 4);
    clock.current += seconds;
    bird.mesh.position.set(FLUTTER_FROM[0] * distance, FLUTTER_FROM[1] * distance, 0);
    bird.mesh.visible = away.current < 1;
    bird.hold({
      ...mood.posture,
      wingsUp: mood.posture.wingsUp + effort * (0.5 + 0.5 * beat),
      wingsDown: mood.posture.wingsDown + effort * (0.5 - 0.5 * beat),
    });
    if (moving || (away.current !== before && away.current !== (home ? 0 : 1))) invalidate();
    else if (home && away.current > 0) invalidate();
    else if (home) sleep();
  });
  return (
    <>
      <primitive object={bird.mesh} />
      <directionalLight intensity={1.1} position={[10, 14, 9]} />
    </>
  );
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
function useMood(recording: Recording, frame: RefObject<HTMLElement | null>) {
  const { invalidate } = useThree();
  const mood = useMemo(() => {
    const { yaw, tilt } = recording.rig;
    return new Mood({ yaw, tilt, pitch: 0 });
  }, [recording]);
  const alarm = useRef<ReturnType<typeof setTimeout>>(undefined);

  useEffect(() => {
    const stop = pigeon.listen({
      gesture: (gesture) => {
        mood.do(gesture);
        invalidate();
      },
      look: (x, y) => {
        const box = frame.current?.getBoundingClientRect();
        if (!box) return;
        const right = (x - box.left - box.width * HEAD.x) / (window.innerWidth * 0.45);
        const down = (y - box.top - box.height * HEAD.y) / (window.innerHeight * 0.5);
        mood.look(right, down);
        invalidate();
      },
    });
    return () => {
      stop();
      clearTimeout(alarm.current);
    };
  }, [mood, frame, invalidate]);

  const sleep = useCallback(() => {
    clearTimeout(alarm.current);
    alarm.current = setTimeout(invalidate, mood.rest * 1000);
  }, [mood, invalidate]);
  return { mood, sleep };
}

/** Points the camera so the pigeon stands exactly on the rooftop of the picture. */
function useCameraOnFrame(recording: Recording, frame: RefObject<HTMLElement | null>): void {
  const { camera, size, invalidate } = useThree();
  useLayoutEffect(() => {
    const whole = frame.current;
    if (!whole) return;
    camera.lookAt(...stagePoint(recording.camera.target));
    const align = () => {
      (camera as PerspectiveCamera).setViewOffset(
        whole.offsetWidth,
        whole.offsetHeight,
        -whole.offsetLeft,
        -whole.offsetTop,
        size.width,
        size.height,
      );
      invalidate();
    };
    align();
    const resized = new ResizeObserver(align);
    resized.observe(whole);
    return () => resized.disconnect();
  }, [camera, frame, invalidate, recording, size]);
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
