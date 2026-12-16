# /// script
# requires-python = ">=3.11"
# dependencies = ["shapely==2.1.2"]
# ///
"""Draws Wink's logo. Run with `uv run studio/logo/draw.py`.

The symbol is cut from the 3D model: `facets.json` holds the facets the camera
sees in the middle of the wink. The word is drawn here, as one folded strip.
"""

import colorsys
import json
import math
from pathlib import Path

from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[1] / "docs" / "brand" / "assets"

INK, PAPER, EYE = "#14161C", "#FBF4E8", "#F2571C"
Shape = Polygon | MultiPolygon


def main() -> None:
    symbol, symbol_mono, symbol_small = draw_symbol()
    word = Word()
    for name, svg in {
        "symbol": symbol,
        "symbol-mono": symbol_mono,
        "symbol-small": symbol_small,
        "wordmark": word.svg(fill=INK),
        "wordmark-fold-light": word.folded_svg((INK, "#3C3A48", "#5A5566")),
        "wordmark-fold-dark": word.folded_svg((PAPER, "#DCCFC3", "#BCABA6")),
    }.items():
        (ASSETS / f"{name}.svg").write_text(svg + "\n", encoding="utf-8", newline="\n")
        print(f"docs/brand/assets/{name}.svg")
    (HERE / "word.json").write_text(
        json.dumps(word.for_blender(), indent=2) + "\n", encoding="utf-8", newline="\n"
    )


# -------------------------------------------------------------------- svg output


def path_data(shape: Shape) -> str:
    rings = [
        ring
        for polygon in getattr(shape, "geoms", [shape])
        for ring in (polygon.exterior, *polygon.interiors)
    ]
    return "".join(
        "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in ring.coords[:-1]) + "Z" for ring in rings
    )


def wink(left: float, right: float, base: float, top: float, belly: float) -> str:
    """The closed eye, the only curve in the whole brand."""
    middle = (left + right) / 2
    return (
        f"M{left:.1f} {base:.1f}"
        f"Q{middle:.1f} {top:.1f} {right:.1f} {base - 4:.1f}"
        f"Q{middle:.1f} {belly:.1f} {left:.1f} {base:.1f}Z"
    )


def document(view_box: tuple[float, ...], label: str, body: str) -> str:
    box = " ".join(f"{side:g}" for side in view_box)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" role="img">'
        f"<title>{label}</title>{body}</svg>"
    )


# ------------------------------------------------------------------------ symbol

SYMBOL_BOX = (0, 0, 340, 540)
SYMBOL_ORIGIN = (975, 66)  # where the symbol starts in the render, in pixels
FOLDS = [  # the few creases kept when the symbol has a single color
    [(60, 130), (135, 300), (270, 480)],
    [(135, 300), (340, 215)],
    [(135, 300), (0, 250)],
    [(190, 120), (215, 265), (300, 420)],
]


def draw_symbol() -> tuple[str, str, str]:
    """Full color, one color, and one color for small sizes."""
    facets = visible_facets()
    eye = wink(132, 191, 91, 58, 73)
    color = "".join(facet_svg(material, tone, shape) for material, tone, shape in facets)
    full = document(SYMBOL_BOX, "Wink", f'{color}<path d="{eye}" fill="{INK}"/>')

    whole = {
        part: silhouette([shape for material, _, shape in facets if material == part])
        for part in ("neck", "head", "beak")
    }
    head = whole["head"].difference(whole["beak"].buffer(7, join_style="mitre"))
    neck = whole["neck"].difference(whole["head"].buffer(9, join_style="mitre"))
    creases = unary_union(
        [LineString(fold).buffer(3.4, cap_style="flat", join_style="mitre") for fold in FOLDS]
    )

    def one_color(neck_shape: Shape, eye_hole: str) -> str:
        outline = "".join(path_data(s) for s in (neck_shape, head, whole["beak"]))
        body = f'<path fill="{INK}" fill-rule="evenodd" d="{outline}{eye_hole}"/>'
        return document(SYMBOL_BOX, "Wink", body)

    bigger_eye = wink(119, 199, 100, 42, 70)
    return full, one_color(neck.difference(creases), eye), one_color(neck, bigger_eye)


def visible_facets() -> list[tuple[str, list[float], Polygon]]:
    """What the camera really sees of each facet, nearest first."""
    facets = json.loads((HERE / "facets.json").read_text(encoding="utf-8"))
    covered: Shape = Polygon()
    visible = []
    for facet in sorted(facets, key=lambda facet: facet["depth"]):
        part = part_of(facet)
        if part is None:
            continue
        shape = Polygon(facet["outline"]).buffer(0)
        exposed = shape.difference(covered)
        covered = covered.union(shape)
        for piece in getattr(exposed, "geoms", [exposed]):
            if piece.geom_type == "Polygon" and piece.area > 9:
                x, y = SYMBOL_ORIGIN
                visible.append((part, facet["color"], affinity.translate(piece, -x, -y)))
    return visible


def part_of(facet: dict) -> str | None:
    if facet["material"] in ("neck", "beak"):
        return facet["material"]
    # The head is the paper above the neck.
    lowest = max(y for _, y in facet["outline"])
    on_top = facet["part"] == "body" and facet["material"] == "paper" and lowest < 245
    return "head" if on_top else None


def facet_svg(part: str, tone: list[float], shape: Polygon) -> str:
    color = "#" + "".join(f"{round(min(1, max(0, c)) * 255):02X}" for c in printed(part, tone))
    points = " ".join(f"{x:.1f},{y:.1f}" for x, y in shape.exterior.coords[:-1])
    # The thin stroke closes the hairline gaps between neighbors.
    return (
        f'<polygon points="{points}" fill="{color}" stroke="{color}" '
        'stroke-width=".9" stroke-linejoin="round"/>'
    )


def printed(part: str, tone: list[float]) -> tuple[float, ...]:
    """Take the dusk out of a rendered tone, so the symbol works on any ground."""
    hue, light, saturation = colorsys.rgb_to_hls(*tone)
    if part == "head":
        shade, paper = (0.74, 0.67, 0.66), (1, 0.975, 0.93)
        k = min(1, max(0, (light - 0.45) / 0.40))
        return tuple(a + (b - a) * k for a, b in zip(shade, paper))
    if part == "neck":
        light = min(0.62, light**0.72 * 0.92)
        return colorsys.hls_to_rgb(hue, light, min(1, saturation * 1.05))
    return tuple(c * 0.75 for c in tone)


def silhouette(shapes: list[Polygon]) -> Polygon:
    joined = unary_union(shapes).buffer(0.6).buffer(-0.6)
    largest = max(getattr(joined, "geoms", [joined]), key=lambda shape: shape.area)
    return Polygon(largest.exterior).simplify(2.2)


# -------------------------------------------------------------------------- word

STEM, X_HEIGHT, ASCENDER, GAP = 30, 104, 162, 14
TERMINAL = 12  # how much the top of a stem slants
TONE = {"right": 0, "slightly left": 1, "left": 2}  # how light falls on each fold


def stroke(bottom: float, top: float, width: float = 33) -> Polygon:
    """A straight stroke of the w, between two points of the base and x-height."""
    half = width / 2
    return Polygon(
        [
            (top - half, X_HEIGHT),
            (top + half, X_HEIGHT),
            (bottom + half, 0),
            (bottom - half, 0),
        ]
    )


SHORT_STEM = Polygon([(0, 0), (STEM, 0), (STEM, X_HEIGHT - TERMINAL), (0, X_HEIGHT)])
TALL_STEM = Polygon([(0, 0), (STEM, 0), (STEM, ASCENDER - TERMINAL), (0, ASCENDER)])

# Each letter: its width, and its flat stretches of paper with the way each leans.
LETTERS = {
    "w": (
        140,
        [
            (stroke(43, 17), "right"),
            (stroke(43, 70), "left"),
            (stroke(97, 70), "right"),
            (stroke(97, 123), "left"),
        ],
    ),
    "i": (STEM, [(SHORT_STEM, "right")]),
    "n": (
        96,
        [
            (SHORT_STEM, "right"),
            (Polygon([(30, 60), (44, 76), (60, 76), (72, 104), (44, 104), (30, 90)]), "left"),
            (
                Polygon([(60, 76), (66, 68), (66, 0), (96, 0), (96, 80), (72, 104)]),
                "slightly left",
            ),
        ],
    ),
    "k": (
        108,
        [
            (TALL_STEM, "right"),
            (Polygon([(30, 38), (30, 72), (64, 104), (104, 104), (58, 58)]), "left"),
            (Polygon([(40, 45.1), (58, 58), (66, 66), (108, 0), (70, 0)]), "slightly left"),
        ],
    ),
}


class Word:
    """The four letters side by side, with the pigeon's eye over the i."""

    def __init__(self) -> None:
        self.letters: list[list[tuple[Polygon, str]]] = []
        x = 0.0
        for name, (width, pieces) in LETTERS.items():
            if name == "i":
                self.eye = (x + STEM / 2, 133.0)
            self.letters.append([(affinity.translate(p, x), lean) for p, lean in pieces])
            x += width + GAP
        self.width = x - GAP

    def for_blender(self) -> dict:
        pieces = [
            {"lean": lean, "outline": [list(point) for point in piece.exterior.coords[:-1]]}
            for letter in self.letters
            for piece, lean in letter
        ]
        return {"eye": list(self.eye), "pieces": pieces}

    def svg(self, fill: str) -> str:
        # A hair of overlap so the joints do not show.
        letters = [unary_union([p.buffer(0.05) for p, _ in letter]) for letter in self.letters]
        outline = "".join(path_data(self._upright(letter)) for letter in letters)
        return self._document(f'<path d="{outline}" fill="{fill}"/>')

    def folded_svg(self, tones: tuple[str, str, str]) -> str:
        pieces = [
            f'<path d="{path_data(self._upright(piece))}" fill="{tone}" '
            f'stroke="{tone}" stroke-width=".6"/>'
            for letter in self.letters
            for piece, lean in letter
            for tone in [tones[TONE[lean]]]
        ]
        return self._document("".join(pieces))

    def _document(self, letters: str) -> str:
        eye = f'<path d="{self._octagon(19)}" fill="{EYE}"/>'
        pupil = f'<path d="{self._octagon(8.5)}" fill="{INK}"/>'
        box = (-2, -2, self.width + 4, ASCENDER + 4)
        return document(box, "Wink", letters + eye + pupil)

    def _octagon(self, radius: float) -> str:
        x, y = self.eye
        corners = [(k + 0.5) * math.pi / 4 for k in range(8)]
        points = [(x + radius * math.cos(a), y + radius * math.sin(a)) for a in corners]
        return path_data(self._upright(Polygon(points)))

    @staticmethod
    def _upright(shape: Shape) -> Shape:
        """Letters are drawn with y pointing up; SVG points it down."""
        return affinity.affine_transform(shape, [1, 0, 0, -1, 0, ASCENDER])


if __name__ == "__main__":
    main()
