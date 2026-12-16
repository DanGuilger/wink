// The pigeon's mesh: one geometry whose vertices are rewritten every frame.

import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DoubleSide,
  DynamicDrawUsage,
  Float32BufferAttribute,
  Mesh,
  MeshPhysicalMaterial,
  type MeshPhysicalMaterialParameters,
  type Texture,
} from "three";
import { type Posture, stand } from "./posture.ts";
import { pose, type Recording } from "./recording.ts";

export interface Skin {
  ink: string;
  roughness: number;
  coat: number;
}

export interface Bird {
  mesh: Mesh;
  /** Moves every vertex to where it is at that second of the film. */
  show(seconds: number): void;
  /** Moves the perched pigeon by its muscles. */
  hold(posture: Posture): void;
  dispose(): void;
}

const PAPER_NECK = new Color("#B9B4AA");
const FILM_NECK = new Color("#8A8A8A");

export function buildBird(recording: Recording, sheet: Texture, skin: Skin): Bird {
  const materials = birdMaterials(sheet, skin);
  const names = Object.keys(recording.triangles);
  const worn = names.map((name) => {
    const material = materials[name];
    if (!material) throw new Error(`The pigeon has no "${name}" material`);
    return material;
  });

  const geometry = new BufferGeometry();
  const index: number[] = [];
  for (const [material, name] of names.entries()) {
    const corners = recording.triangles[name] as number[];
    geometry.addGroup(index.length, corners.length, material);
    for (const corner of corners) index.push(corner);
  }
  const points = new Float32Array(recording.vertices * 3);
  const position = new BufferAttribute(points, 3).setUsage(DynamicDrawUsage);
  geometry.setIndex(index);
  geometry.setAttribute("position", position);
  geometry.setAttribute("uv", new Float32BufferAttribute(recording.uv, 2));

  const mesh = new Mesh(geometry, worn);
  mesh.frustumCulled = false; // its bounds change every frame
  mesh.castShadow = mesh.receiveShadow = true;
  const inkSlot = names.indexOf("ink");
  const neckSlot = names.indexOf("neck");
  const { paper, ink, neck } = materials as Record<string, MeshPhysicalMaterial>;

  const dress = (cue: { foil: number; ink: number }) => {
    position.needsUpdate = true;
    // Wing bars and neck are printed paper until the page has folded.
    worn[inkSlot] = (cue.ink < 0.5 ? paper : ink) as MeshPhysicalMaterial;
    worn[neckSlot] = (cue.foil < 0.4 ? paper : neck) as MeshPhysicalMaterial;
    const film = Math.max(0, (cue.foil - 0.4) / 0.6);
    neck?.setValues({
      iridescence: film,
      metalness: 0.4 + 0.6 * film,
      roughness: 0.8 - 0.54 * film,
    });
    neck?.color.lerpColors(PAPER_NECK, FILM_NECK, film);
  };

  return {
    mesh,
    show: (seconds) => dress(pose(recording, seconds, points)),
    hold(posture) {
      stand(recording, posture, points);
      dress({ foil: 1, ink: 1 });
    },
    dispose() {
      geometry.dispose();
      for (const material of Object.values(materials)) material.dispose();
    },
  };
}

function birdMaterials(sheet: Texture, skin: Skin): Record<string, MeshPhysicalMaterial> {
  const solid = (color: string, look: MeshPhysicalMaterialParameters = {}) =>
    new MeshPhysicalMaterial({
      color,
      roughness: 0.6,
      flatShading: true,
      side: DoubleSide,
      ...look,
    });
  const finish = {
    roughness: skin.roughness,
    clearcoat: skin.coat,
    clearcoatRoughness: 0.15,
  };
  return {
    paper: solid("#FFFFFF", { map: sheet, ...finish }),
    ink: solid(skin.ink, finish),
    // Thin-film interference, as in the real feather: 500 nm of keratin.
    neck: solid("#8A8A8A", {
      iridescence: 1,
      iridescenceIOR: 1.56,
      iridescenceThicknessMinimum: 500,
      iridescenceThicknessMaximum: 500,
    }),
    beak: solid("#23252B", { roughness: 0.45 }),
    cere: solid("#E9E5DC"),
    eye: solid("#E23F00", { roughness: 0.45 }),
    pupil: solid("#000000", { roughness: 0.5, specularIntensity: 0.3 }),
    foot: solid("#A81E26"),
    metal: solid("#C9CDD4", { metalness: 1, roughness: 0.25 }),
  };
}
