"""The pigeon, as a list of parts that know where they are at any instant.

Body, wings and tail start as regions of one flat page and fold into place.
Legs, beak and eyes are small solids that grow in once the body is formed.
"""

import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from mathutils import Euler, Quaternion, Vector

from choreography import Cue, cue
from page import LENGTH, WIDTH, folded, mix, page_point, page_uv, smooth

Face = tuple[int, ...]
Shape = Callable[[float, Cue], list[Vector]]

SIDES = (1, -1)
NO_PRINT = (0.5, 0.5)


@dataclass(frozen=True)
class Part:
    name: str
    faces: list[Face]
    materials: list[str]  # one per face
    uv: list[tuple[float, float]]  # one per vertex
    shape: Shape
    thickness: float = 0.0
    bevel: float = 0.0
    head: list[float] | None = None  # how much each vertex follows the head


def build() -> list[Part]:
    parts = [*_legs(), *_face(), _body()]
    for side in SIDES:
        parts += [_wing(side), *_flight_feathers(side)]
    return parts + _tail()


def pose(
    parts: Sequence[Part], t: float, now: Cue | None = None
) -> tuple[list[list[Vector]], Cue]:
    """World position of every vertex of every part at time t, or as `now` says."""
    now = now or cue(t)
    turn = Euler(now.rotation).to_matrix()
    pivot = Vector((0.3, 0, 3.6 if t < 4 else 3.4))
    crouch = Vector((0, 0, -now.crouch))
    return [
        [turn @ (v + crouch - pivot) + pivot + now.position for v in part.shape(t, now)]
        for part in parts
    ], now


# ------------------------------------------------------------------------ body

# Cross-sections from tail to head: top (x, z), bottom (x, z), half width.
RINGS = [
    ((-3.5, 2.95), (-3.3, 2.35), 0.55),
    ((-2.3, 3.60), (-2.0, 1.95), 1.10),
    ((-0.9, 4.40), (-0.3, 1.55), 1.70),
    ((0.40, 5.00), (1.60, 1.85), 1.98),
    ((1.05, 5.42), (3.15, 3.00), 1.78),
    ((1.40, 5.85), (3.50, 4.35), 1.34),
    ((1.70, 6.35), (3.22, 5.45), 0.96),
    ((1.90, 6.95), (2.98, 6.18), 0.75),
    ((2.35, 7.58), (3.16, 6.32), 0.77),
    ((3.10, 7.44), (3.48, 6.52), 0.53),
    ((3.52, 7.06), (3.58, 6.64), 0.23),
]
NECK_START, NECK_END = 4, 7
NECK_JITTER = 0.085  # how uneven the neck's small facets are


def _body() -> Part:
    """Rings cut open along the belly, so the body unrolls into the page."""
    rest: list[Vector] = []
    seam: list[tuple[float, float]] = []  # (ring, column); columns go from -4 to 4
    rows: list[list[int]] = []
    for ring, (top, bottom, half_width) in enumerate(RINGS):
        center = Vector(((top[0] + bottom[0]) / 2, 0, (top[1] + bottom[1]) / 2))
        up = Vector(((top[0] - bottom[0]) / 2, 0, (top[1] - bottom[1]) / 2))
        # Odd rings are turned half a step, which gives the triangular facets.
        odd = ring % 2 == 1
        columns = [-4, *(k - 3.5 for k in range(8)), 4] if odd else [k - 4 for k in range(9)]
        row = []
        for column in columns:
            angle = column * math.pi / 4
            reach = 1 / math.cos(math.pi / 8) if odd and abs(column) < 4 else 1
            side = Vector((0, half_width * math.sin(angle), 0))
            rest.append(center + up * math.cos(angle) * reach + side)
            seam.append((ring, column))
            row.append(len(rest) - 1)
        rows.append(row)

    faces: list[Face] = []
    materials: list[str] = []
    for ring, (a, b) in enumerate(zip(rows, rows[1:])):
        for face in _stitch(a, b, [column for _, column in seam]):
            faces.append(face)
            materials.append(_zone(ring))
    faces, materials = _cut_neck_facets(faces, materials, rest, seam)

    last = len(RINGS) - 1
    flat = [(mix(-LENGTH / 2, LENGTH / 2, r / last), c / 4 * WIDTH / 2) for r, c in seam]
    head_weight = [min(1, max(0, (ring - 4.5) / 2.5)) for ring, _ in seam]

    def shape(t: float, now: Cue) -> list[Vector]:
        points = []
        for home, (x, y), weight in zip(rest, flat, head_weight):
            settled = smooth(0.35, 1, folded(x, t))
            point = page_point(x, y, t).lerp(home, settled)
            points.append(_turn_head(point, weight * settled, now) if settled > 0.99 else point)
        return points

    uv = [page_uv(*p) for p in flat]
    return Part("body", faces, materials, uv, shape, bevel=0.012, head=head_weight)


def _zone(ring: int) -> str:
    if ring < NECK_START:
        return "paper"
    return "neck" if ring < NECK_END else "paper"


def _stitch(a: list[int], b: list[int], column: list[float]) -> list[Face]:
    """Triangles between two rows that have different numbers of points."""
    faces: list[Face] = []
    i = j = 0
    while i < len(a) - 1 or j < len(b) - 1:
        next_a = column[a[i + 1]] if i < len(a) - 1 else math.inf
        next_b = column[b[j + 1]] if j < len(b) - 1 else math.inf
        if next_a <= next_b:
            faces.append((a[i], a[i + 1], b[j]))
            i += 1
        else:
            faces.append((a[i], b[j + 1], b[j]))
            j += 1
    return faces


def _cut_neck_facets(
    faces: list[Face],
    materials: list[str],
    rest: list[Vector],
    seam: list[tuple[float, float]],
) -> tuple[list[Face], list[str]]:
    """Split each neck triangle in four, slightly uneven, so it sparkles."""
    middles: dict[tuple[int, int], int] = {}

    def middle(a: int, b: int) -> int:
        edge = (min(a, b), max(a, b))
        if edge not in middles:
            point = (rest[a] + rest[b]) / 2
            (ring_a, column_a), (ring_b, column_b) = seam[a], seam[b]
            if not (ring_a == ring_b and ring_a in (NECK_START, NECK_END)):
                # Seeded by position and mirrored in y: both sides match.
                seed = (
                    round(abs(point.y) * 1000) * 7919
                    + round(point.z * 1000) * 31
                    + round(point.x * 1000)
                )
                outwards = (point - Vector((2.3, 0, point.z))).normalized()
                point += outwards * random.Random(seed).uniform(0, NECK_JITTER)
            rest.append(point)
            seam.append(((ring_a + ring_b) / 2, (column_a + column_b) / 2))
            middles[edge] = len(rest) - 1
        return middles[edge]

    cut_faces: list[Face] = []
    cut_materials: list[str] = []
    for face, material in zip(faces, materials):
        if material != "neck":
            cut_faces.append(face)
            cut_materials.append(material)
            continue
        a, b, c = face
        ab, bc, ca = middle(a, b), middle(b, c), middle(c, a)
        cut_faces += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        cut_materials += ["neck"] * 4
    return cut_faces, cut_materials


HEAD_PIVOT = Vector((2.25, 0, 5.7))


def _turn_head(point: Vector, weight: float, now: Cue) -> Vector:
    if weight <= 0:
        return point
    yaw = now.head_yaw * weight
    turned = Quaternion((0, 0, 1), yaw) @ (point - HEAD_PIVOT)
    beak_axis = Vector((math.cos(yaw), math.sin(yaw), 0))
    return Quaternion(beak_axis, now.head_tilt * weight) @ turned + HEAD_PIVOT


# ----------------------------------------------------------------------- wings

# The folded wing, from shoulder (0) to tip (1): its top edge, ridge, bottom edge.
Curve = list[tuple[float, tuple[float, float, float]]]
WING_TOP: Curve = [
    (0, (1.35, 1.86, 4.55)),
    (0.2, (0.6, 1.22, 5.06)),
    (0.5, (-1.0, 0.98, 4.36)),
    (1, (-3.5, 0.5, 3.1)),
]
WING_RIDGE: Curve = [
    (0, (1.50, 2.12, 4.20)),
    (0.2, (0.7, 2.30, 3.95)),
    (0.5, (-0.8, 2.12, 3.40)),
    (1, (-3.5, 0.86, 2.86)),
]
WING_BOTTOM: Curve = [
    (0, (1.40, 2.18, 3.75)),
    (0.2, (0.8, 2.28, 2.95)),
    (0.5, (-0.5, 2.02, 2.40)),
    (1, (-3.3, 0.92, 2.46)),
]
LEADING_EDGE: Curve = [(0, (1.5, 0, 0)), (0.5, (2.0, 0, 0)), (1, (0.95, 0, 0))]
TRAILING_EDGE: Curve = [(0, (-2.2, 0, 0)), (0.5, (-2.0, 0, 0)), (1, (-1.5, 0, 0))]
WING_STATIONS = [0, 0.2, 0.42, 0.5, 0.6, 0.68, 1]
WING_BANDS = ["paper", "paper", "ink", "paper", "ink", "paper"]
WING_ROOT = Vector((0, 0.80, 4.34))
WING_SPAN = 4.7


def _along(curve: Curve, t: float) -> Vector:
    for (t0, a), (t1, b) in zip(curve, curve[1:]):
        if t <= t1:
            return Vector(a).lerp(Vector(b), (t - t0) / (t1 - t0))
    return Vector(curve[-1][1])


def _spread(span: float, x: float, side: int, now: Cue, lift: float = 0.0) -> Vector:
    """A point of the open wing. It bends along the span and the tip lags."""
    steps = 10
    y = z = 0.0
    for i in range(steps):
        s = (i + 0.5) / steps * span
        angle = now.flap - 0.12 * s * now.flap_speed - 0.02 * s
        y += math.cos(angle) * span / steps
        z += math.sin(angle) * span / steps
    upstroke = max(0, -now.flap_speed)
    return Vector(
        (
            x - 0.10 * span * upstroke,
            (WING_ROOT.y + y * (1 - 0.10 * upstroke)) * side,
            WING_ROOT.z + z + lift,
        )
    )


def _unfolding(
    side: int,
    closed: list[Vector],
    opened: list[tuple[float, float, float]],  # span, x, lift
    flat: list[tuple[float, float]],
    layer: float,
) -> Shape:
    """Page region -> folded wing, or open wing, whichever the cue asks for."""

    def shape(t: float, now: Cue) -> list[Vector]:
        points = []
        for home, (span, x, lift), (px, py) in zip(closed, opened, flat):
            wing = home.lerp(_spread(span, x, side, now, lift), now.wing_open)
            settled = smooth(0.30, 0.95, folded(px, t))
            points.append(page_point(px, py, t, layer).lerp(wing, settled))
        return points

    return shape


def _wing(side: int) -> Part:
    closed, opened, flat = [], [], []
    for t in WING_STATIONS:
        lead, trail = _along(LEADING_EDGE, t).x, _along(TRAILING_EDGE, t).x
        rows = (
            (WING_TOP, -0.03, trail, 0),
            (WING_RIDGE, 0, mix(trail, lead, 0.62), 0.16 * (1 - t)),
            (WING_BOTTOM, 0.03, lead, 0),
        )
        for row, (curve, slant, open_x, lift) in enumerate(rows):
            p = _along(curve, t + slant if 0 < t < 1 else t)
            closed.append(Vector((p.x, p.y * side, p.z)))
            opened.append((WING_SPAN * t, open_x, lift))
            flat.append((2.2 - 6.0 * t, side * mix(0.35, 2.7, row / 2)))

    faces: list[Face] = []
    materials: list[str] = []
    for i, band in enumerate(WING_BANDS):
        for j in range(2):
            a, b = i * 3 + j, i * 3 + j + 1
            faces += [(a, b, b + 3), (a, b + 3, a + 3)]
            materials += [band] * 2
    shape = _unfolding(side, closed, opened, flat, layer=0.03)
    uv = [page_uv(*p) for p in flat]
    return Part("wing", faces, materials, uv, shape, thickness=0.07, bevel=0.012)


def _flight_feathers(side: int) -> list[Part]:
    """Five blades per wing: crossed over the tail at rest, fingers in flight."""
    parts = []
    for k in range(5):
        y, z, u = (0.95 - k * 0.12) * side, 2.62 + k * 0.12, k / 4
        closed = [
            Vector((-1.7, y + 0.55 * side, z - 0.02)),
            Vector((-1.9, y + 0.30 * side, z + 0.42)),
            Vector((-5.5 + k * 0.42, (0.42 - k * 0.05) * side, 2.42 + k * 0.14)),
            Vector((-3.3, y + 0.10 * side, z + 0.20)),
            Vector((-3.4, y + 0.12 * side, z - 0.10)),
        ]
        root_x, tip_x, tip_span = mix(0.85, -1.2, u), mix(-0.1, -3.0, u), mix(7.5, 5.3, u)
        mid_span, mid_x, lift = mix(3.9, tip_span, 0.62), mix(root_x, tip_x, 0.45), -0.03 * k
        opened = [
            (3.9, root_x + 0.34, lift),
            (3.9, root_x - 0.38, lift),
            (tip_span, tip_x, lift),
            (mid_span, mid_x - 0.20, lift),
            (mid_span, mid_x + 0.28, lift),
        ]
        outline = ((0.5, 0.3), (0.5, 0), (-1.1, 0.1), (-0.2, 0), (-0.2, 0.3))
        flat = [(-2.6 - 0.25 * k + x, side * (0.5 + k * 0.45 + w)) for x, w in outline]
        parts.append(
            Part(
                "flight feather",
                [(0, 1, 3), (0, 3, 4), (4, 3, 2)],
                ["ink" if k < 3 else "paper"] * 3,
                [page_uv(*p) for p in flat],
                _unfolding(side, closed, opened, flat, layer=0.015),
                thickness=0.04,
            )
        )
    return parts


# ------------------------------------------------------------------------ tail

TAIL_FEATHERS = 7
TAIL_OUTLINE = [(0, 0.20), (2.35, 0.31), (2.95, 0.36), (3.15, 0.36)]  # reach, half width


def _tail() -> list[Part]:
    parts = []
    for k in range(TAIL_FEATHERS):
        middle = (TAIL_FEATHERS - 1) / 2
        u = (k - middle) / middle
        points = [(reach, w) for reach, half in TAIL_OUTLINE for w in (-half, 0, half)]
        flat = [(1.9 - LENGTH / 2 - reach * 0.55, u * 2.2 + w) for reach, w in points]
        faces = [
            (a, a + 1, a + 4, a + 3) for band in range(3) for a in (band * 3, band * 3 + 1)
        ]
        materials = [m for m in ("paper", "ink", "paper") for _ in range(2)]
        shape = _tail_shape(u, 0.05 * (k % 2), points, flat)
        uv = [page_uv(*p) for p in flat]
        parts.append(Part("tail feather", faces, materials, uv, shape, thickness=0.03))
    return parts


def _tail_shape(
    u: float, lift: float, points: list[tuple[float, float]], flat: list[tuple[float, float]]
) -> Shape:
    def shape(t: float, now: Cue) -> list[Vector]:
        angle = u * math.radians(15) * now.tail_fan
        out = []
        for (reach, w), (px, py) in zip(points, flat):
            crease = 0.07 if w == 0 else 0
            drop = 0.23 + 0.12 * now.crouch
            feather = Vector(
                (
                    -3.0 - reach * math.cos(angle),
                    -reach * math.sin(angle) + w * math.cos(angle),
                    2.78 - reach * drop + lift - abs(u) * 0.12 + crease,
                )
            )
            settled = smooth(0.30, 0.95, folded(px, t))
            out.append(page_point(px, py, t, -0.02).lerp(feather, settled))
        return out

    return shape


# -------------------------------------------------------- small solids: legs, face


@dataclass(frozen=True)
class Solid:
    material: str
    points: list[Vector]
    faces: list[Face]

    def center(self) -> Vector:
        return sum(self.points, Vector()) / len(self.points)

    def part(self, name: str, shape: Shape, on_head: bool = False) -> Part:
        materials = [self.material] * len(self.faces)
        uv = [NO_PRINT] * len(self.points)
        head = [1.0] * len(self.points) if on_head else None
        return Part(name, self.faces, materials, uv, shape, bevel=0.008, head=head)


def tube(a: Vector, b: Vector, r0: float, r1: float, material: str, sides: int = 6) -> Solid:
    axis = (b - a).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    angles = [2 * math.pi * k / sides for k in range(sides)]
    points = [
        end + (u * math.cos(s) + v * math.sin(s)) * radius
        for end, radius in ((a, r0), (b, r1))
        for s in angles
    ]
    faces: list[Face] = [
        (k, (k + 1) % sides, sides + (k + 1) % sides, sides + k) for k in range(sides)
    ]
    faces += [tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))]
    return Solid(material, points, faces)


def _legs() -> list[Part]:
    parts = []
    for side in SIDES:
        x = 0.75 if side > 0 else 1.15  # one foot slightly ahead
        hip = Vector((x - 0.15, 0.62 * side, 2.45))
        for solid in _leg_solids(side, x):
            parts.append(solid.part("leg", _leg_shape(solid, hip)))
    return parts


def _leg_solids(side: int, x: float) -> list[Solid]:
    thigh = Vector((x - 0.15, 0.62 * side, 2.25))
    knee = Vector((x - 0.25, 0.64 * side, 1.35))
    foot = Vector((x, 0.66 * side, 0.14))
    solids = [tube(thigh, knee, 0.42, 0.17, "paper"), tube(knee, foot, 0.13, 0.11, "foot")]
    for degrees, length in ((-28, 0.95), (0, 1.1), (28, 0.95), (180, 0.55)):
        angle = math.radians(degrees)
        toe = Vector((math.cos(angle), math.sin(angle) * side, 0)) * length
        knuckle = foot + toe * 0.55 + Vector((0, 0, 0.03))
        claw = foot + toe - Vector((0, 0, 0.1))
        solids.append(tube(foot, knuckle, 0.11, 0.09, "foot", 5))
        solids.append(tube(knuckle, claw, 0.09, 0.025, "foot", 5))
    if side < 0:  # the message capsule
        solids.append(
            tube(knee.lerp(foot, 0.22), knee.lerp(foot, 0.74), 0.24, 0.24, "metal", 8)
        )
    return solids


def _leg_shape(solid: Solid, hip: Vector) -> Shape:
    def shape(t: float, now: Cue) -> list[Vector]:
        swing = Quaternion((0, 1, 0), 1.5 * now.tuck)
        out = []
        for v in solid.points:
            point = swing @ ((v - hip) * max(0.001, now.legs)) + hip
            # The body crouches; the feet stay planted.
            point.z += now.crouch * min(1, max(0, 1 - (v.z - 0.15) / 2.2))
            out.append(point)
        return out

    return shape


EYE = Vector((2.84, 0.665, 7.02))
BEAK = Vector((3.5, 0, 6.85))


def _face() -> list[Part]:
    solids = [_beak()]
    for side in SIDES:
        solids += [_cere(side), *_eye(side)]
    parts = []
    for solid in solids:
        winks = solid.material in ("eye", "pupil") and solid.center().y < 0
        parts.append(solid.part(solid.material, _face_shape(solid, winks), on_head=True))
    return parts


def _beak() -> Solid:
    w = 0.17
    points = [
        Vector(p)
        for p in (
            (3.48, 0, 7.06),
            (3.52, w, 6.86),
            (3.52, 0, 6.64),
            (3.52, -w, 6.86),
            (4.06, 0, 6.56),
            (3.94, 0, 6.82),
        )
    ]
    faces = [(0, 1, 5), (1, 4, 5), (1, 2, 4), (2, 3, 4), (3, 5, 4), (3, 0, 5), (0, 3, 2, 1)]
    return Solid("beak", points, _outwards(points, faces))


def _cere(side: int) -> Solid:
    """The small pale bump where the beak meets the face."""
    center = Vector((3.58, 0.11 * side, 7.04))
    offsets = (
        (-0.16, 0, 0.02),
        (0, 0.13 * side, -0.02),
        (0.2, 0.02 * side, -0.06),
        (0, -0.05 * side, 0.10),
        (0.02, 0, -0.1),
    )
    points = [center + Vector(o) for o in offsets]
    faces = [(0, 1, 3), (1, 2, 3), (0, 4, 1), (1, 4, 2), (0, 3, 4), (3, 2, 4)]
    return Solid("cere", points, _outwards(points, faces))


def _outwards(points: list[Vector], faces: list[Face]) -> list[Face]:
    """Wind the faces of a convex solid so that their normals point out."""
    center = sum(points, Vector()) / len(points)
    wound = []
    for face in faces:
        a, b, c = (points[i] for i in face[:3])
        inside_out = (b - a).cross(c - a).dot(a - center) < 0
        wound.append(tuple(reversed(face)) if inside_out else face)
    return wound


def _eye_frame(side: int) -> tuple[Vector, Vector]:
    return Vector((EYE.x, EYE.y * side, EYE.z)), Vector((0.30, side, 0.10)).normalized()


def _eye(side: int) -> list[Solid]:
    center, out = _eye_frame(side)
    return [
        tube(center - out * 0.16, center + out * 0.105, 0.225, 0.195, "eye", 12),
        tube(center, center + out * 0.125, 0.118, 0.108, "pupil", 12),
    ]


def _face_shape(solid: Solid, winks: bool) -> Shape:
    center = solid.center()
    on_beak = solid.material in ("beak", "cere")
    anchor = BEAK if on_beak else Vector((center.x, center.y * 0.85, center.z))
    is_pupil = solid.material == "pupil"

    def shape(t: float, now: Cue) -> list[Vector]:
        points = solid.points
        if winks and now.wink:
            points = [_close_eye(v, now.wink, is_pupil) for v in points]
        size = max(0.001, now.face)
        return [_turn_head(anchor + (v - anchor) * size, 1, now) for v in points]

    return shape


def _close_eye(point: Vector, amount: float, is_pupil: bool) -> Vector:
    """Flatten the eye into a line bowed upwards: the brand's only curve.

    The pupil also widens to cover the iris, so the closed eye is all ink.
    """
    center, out = _eye_frame(-1)
    across = Vector((0, 0, 1)).cross(out).normalized()
    up = out.cross(across).normalized()
    offset = point - center
    x, z, depth = offset.dot(across), offset.dot(up), offset.dot(out)
    if is_pupil:
        x *= 1 + 1.02 * amount
    z *= 1 - (0.70 if is_pupil else 0.90) * amount
    z += amount * (0.075 * (1 - (x / 0.23) ** 2) - 0.03)
    return center + across * x + up * z + out * depth
