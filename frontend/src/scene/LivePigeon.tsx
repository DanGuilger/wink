import { Canvas, useFrame, useLoader, useThree } from "@react-three/fiber";
import { type RefObject, use, useEffect, useLayoutEffect, useMemo, useRef } from "react";
import {
  AgXToneMapping,
  PCFShadowMap,
  type PerspectiveCamera,
  SRGBColorSpace,
  TextureLoader,
} from "three";
import newsprint from "../../../studio/skins/newsprint.jpg";
import skins from "../../../studio/skins/skins.json";
import { buildBird } from "./bird.ts";
import { Flight } from "./flight.ts";
import { paintSurroundings, stagePoint } from "./light.ts";
import { Pacer } from "./pacer.ts";
import recordingUrl from "./pigeon.json?url";
import { decode, type Recording } from "./recording.ts";
import type { Sky } from "./sky.ts";

const SHAPE = 16 / 9; // of the frame
const EXPOSURE = 1.12; // matches Blender's medium high contrast look
// What the sun's shadow covers: left, right, top, bottom, near, far.
const SHADOW_AREA: [number, number, number, number, number, number] = [-12, 12, 12, -12, 1, 50];

interface LivePigeonProps {
  sky: Sky;
  flights: number;
  /** The 16:9 frame the camera was composed for, wherever the window put it. */
  frame: RefObject<HTMLElement | null>;
  onTakeOff: () => void;
  onLand: () => void;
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

function Stage({ recording, pacer, sky, flights, frame, ...tell }: StageProps) {
  const { invalidate, setDpr } = useThree();
  const sheet = useLoader(TextureLoader, newsprint);
  const bird = useMemo(() => {
    sheet.colorSpace = SRGBColorSpace;
    sheet.anisotropy = 8;
    return buildBird(recording, sheet, skins.newsprint);
  }, [recording, sheet]);
  const flight = useMemo(() => new Flight(), []);
  const told = useRef(tell);
  told.current = tell;

  useCameraOnFrame(recording, frame);
  useSurroundings(recording, sky);
  useEffect(() => () => bird.dispose(), [bird]);

  useEffect(() => {
    if (flights > 0 && flight.takeOff()) {
      told.current.onTakeOff();
      invalidate();
    }
  }, [flights, flight, invalidate]);

  useFrame((_, delta) => {
    const wasFlying = flight.moving;
    const landed = flight.advance(Math.min(delta, 0.05));
    bird.show(flight.time);
    if (landed) told.current.onLand();
    if (!flight.moving) return;
    invalidate();
    if (!wasFlying) return;
    const verdict = pacer.frame(delta * 1000);
    if (verdict === "give up") told.current.onTooSlow();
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
