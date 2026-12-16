"""Projects the model's facets onto the picture plane, with their colors.

This is how the logo comes from the pigeon itself instead of being redrawn.
"""

import json
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from model import Part


def save(
    parts: list[Part], world: list[list[Vector]], camera: bpy.types.Object, path: Path
) -> None:
    """Write every facet as a polygon. Colors are sampled from the render."""
    scene = bpy.context.scene
    image = bpy.data.images.load(scene.render.filepath)
    width, height = image.size
    pixels = np.array(image.pixels[:], dtype=np.float32).reshape(height, width, 4)[..., :3]
    polygons = []
    for part, points in zip(parts, world):
        seen = [world_to_camera_view(scene, camera, point) for point in points]
        for face, name in zip(part.faces, part.materials):
            outline = [(seen[i].x * width, seen[i].y * height) for i in face]
            color = _color_inside(pixels, outline)
            if color is None:
                continue
            polygons.append(
                {
                    "part": part.name,
                    "material": name,
                    "depth": round(sum(seen[i].z for i in face) / len(face), 4),
                    "color": color,
                    "outline": [[round(x, 2), round(height - y, 2)] for x, y in outline],
                }
            )
    path.write_text(json.dumps(polygons), encoding="utf-8")


def _color_inside(pixels: np.ndarray, outline: list[tuple[float, float]]) -> list[float] | None:
    """The facet's brighter tone, or None when it covers too few pixels."""
    height, width, _ = pixels.shape
    xs, ys = zip(*outline)
    left, right = int(max(0, min(xs))), int(min(width, max(xs) + 1))
    low, high = int(max(0, min(ys))), int(min(height, max(ys) + 1))
    if left >= right or low >= high:
        return None
    y, x = np.mgrid[low:high, left:right] + 0.5
    inside = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
        if ay != by:
            inside ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    if inside.sum() <= 3:
        return None
    tone = np.percentile(pixels[low:high, left:right][inside], 70, axis=0)
    return [round(float(channel), 4) for channel in tone]
