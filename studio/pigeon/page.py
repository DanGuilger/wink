"""The sheet of paper: how a flat page rolls up into a body.

Coordinates: +x is the pigeon's head, +z is up, the ground is z = 0.
On the open page, x runs along its length and y across its width.
"""

import math

from mathutils import Vector

LENGTH, WIDTH = 9.4, 6.6
HEIGHT = 3.6  # where the flat page floats, at the height of the future body


def smooth(start: float, end: float, t: float) -> float:
    """Ease from 0 to 1 between start and end, with no jolt at either side."""
    x = min(1, max(0, (t - start) / (end - start)))
    return x * x * x * (x * (6 * x - 15) + 10)


def mix(a: float, b: float, k: float) -> float:
    return a + (b - a) * k


def folded(x: float, t: float) -> float:
    """How folded the page is at x. The fold travels from tail to head."""
    u = x / LENGTH + 0.5
    return smooth(1.05 + 0.35 * u, 2.0 + 0.45 * u, t)


def page_point(x: float, y: float, t: float, layer: float = 0.0) -> Vector:
    """A point of the page while it rolls from a flat sheet into a tube.

    `layer` lifts wings and tail off the body. While the page is flat they
    hide behind it instead, so the reader sees a single clean sheet.
    """
    fold = folded(x, t)
    if layer:
        layer = mix(-0.11 - abs(layer), layer, smooth(0.02, 0.34, fold))
    flutter = (1 - fold) * (
        0.30 * math.sin(x * 0.75 - t * 3.6) + 0.14 * math.sin(y * 1.3 + t * 2.7 + x * 0.4)
    )
    if fold < 1e-3:
        return Vector((x, y, HEIGHT + flutter + layer))
    radius = WIDTH / (2 * math.pi * fold)
    angle = y / radius
    outer = radius + layer
    return Vector(
        (
            x,
            outer * math.sin(angle),
            HEIGHT + outer * math.cos(angle) - radius + flutter + 0.9 * fold,
        )
    )


def page_uv(x: float, y: float) -> tuple[float, float]:
    """Where that point of the page sits on the printed sheet."""
    return (x / LENGTH + 0.5, y / WIDTH + 0.5)
