// The light around the pigeon, rebuilt from the lamps and the sky of the studio, so
// the live pigeon looks like it belongs in the rendered picture.

import {
  BackSide,
  Color,
  DoubleSide,
  Mesh,
  MeshBasicMaterial,
  PlaneGeometry,
  PMREMGenerator,
  Scene,
  ShaderMaterial,
  SphereGeometry,
  Vector3,
  type WebGLRenderer,
  type WebGLRenderTarget,
} from "three";
import type { Recording, SkyLight, Vec3 } from "./recording.ts";

const PIGEON: Vec3 = [1.4, 0, 4.5]; // the middle of its body

/** From Blender, where z points up, to three.js, where y does. */
export function stagePoint([x, y, z]: Vec3): Vec3 {
  return [x, z, -y];
}

export function paintSurroundings(
  renderer: WebGLRenderer,
  recording: Recording,
  sky: string,
): WebGLRenderTarget {
  const light = recording.skies[sky];
  if (!light) throw new Error(`The recording has no "${sky}" sky`);
  const around = new Scene();
  around.add(dome(light.stops));
  for (const name of ["sun", "rim", "fill"] as const) {
    around.add(lamp(light[name], recording.lamps[name]));
  }
  const generator = new PMREMGenerator(renderer);
  const surroundings = generator.fromScene(around, 0.01, 0.1, 100);
  generator.dispose();
  around.traverse((thing) => {
    if (!(thing instanceof Mesh)) return;
    thing.geometry.dispose();
    thing.material.dispose();
  });
  return surroundings;
}

function lamp({ color, watts }: SkyLight["sun"], stand: Recording["lamps"]["sun"]): Mesh {
  const [width, height] = stand.size;
  const radiance = watts / (width * height * Math.PI);
  const panel = new Mesh(
    new PlaneGeometry(width, height),
    new MeshBasicMaterial({
      color: new Color(color).multiplyScalar(radiance),
      side: DoubleSide,
    }),
  );
  panel.position.set(...stagePoint(stand.at)).sub(new Vector3(...stagePoint(PIGEON)));
  panel.lookAt(0, 0, 0);
  return panel;
}

function dome(stops: SkyLight["stops"]): Mesh {
  const count = stops.length;
  return new Mesh(
    new SphereGeometry(60, 48, 48),
    new ShaderMaterial({
      side: BackSide,
      uniforms: {
        colors: { value: stops.map(([, color]) => new Color(color)) },
        heights: { value: stops.map(([height]) => height) },
      },
      vertexShader: `
        varying vec3 direction;
        void main() {
          direction = position;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }`,
      fragmentShader: `
        uniform vec3 colors[${count}];
        uniform float heights[${count}];
        varying vec3 direction;
        void main() {
          float height = clamp((normalize(direction).y + 0.25) / 1.25, 0.0, 1.0);
          vec3 color = colors[0];
          for (int i = 0; i < ${count - 1}; i++) {
            float blend = (height - heights[i]) / (heights[i + 1] - heights[i]);
            color = mix(color, colors[i + 1], clamp(blend, 0.0, 1.0));
          }
          gl_FragColor = vec4(color, 1.0);
        }`,
    }),
  );
}
