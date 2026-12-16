# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow==13.0.0", "resvg-py==0.5.0"]
# ///
"""Makes the program's icon: the symbol on a page with a folded corner.

Run with `uv run studio/logo/icon.py`.
"""

import io
import json
import re
from pathlib import Path
from typing import NamedTuple

import resvg_py
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BRAND = ROOT / "docs" / "brand"
ICON = ROOT / "backend" / "src" / "wink" / "wink.ico"

SIDE = 256  # drawing units


class Look(NamedTuple):
    """How wide the pigeon is, where its top left corner goes, how big the fold is."""

    width: int
    left: int
    top: int
    fold: int


WHOLE = Look(214, 34, 22, 58)
CLOSE = Look(262, -8, 16, 58)  # closer, so the wink still reads on the taskbar
TINY = Look(262, -8, 16, 0)  # a fold would be two grey pixels
SIZES = {16: TINY, 20: TINY, 24: TINY, 32: CLOSE, 48: CLOSE, 64: WHOLE, 128: WHOLE, 256: WHOLE}


def main() -> None:
    *rest, largest = [draw(size, look) for size, look in SIZES.items()]
    sizes = [(size, size) for size in SIZES]
    largest.save(ICON, sizes=sizes, append_images=rest, bitmap_format="bmp")


def draw(size: int, look: Look) -> Image.Image:
    palette = json.loads((BRAND / "tokens.json").read_text(encoding="utf-8"))["palette"]
    symbol = (BRAND / "assets" / "symbol.svg").read_text(encoding="utf-8")
    box = re.search(r'viewBox="([^"]+)"', symbol)
    pigeon = re.search(r"</title>(.*)</svg>", symbol, re.DOTALL)
    assert box and pigeon
    x, y, w, _ = map(float, box[1].split())
    place = f"translate({look.left} {look.top}) scale({look.width / w}) translate({-x} {-y})"
    page = f"M0 0H{SIDE - look.fold}L{SIDE} {look.fold}V{SIDE}H0Z"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIDE} {SIDE}">
        <clipPath id="page"><path d="{page}"/></clipPath>
        <path d="{page}" fill="{palette["dusk"]}"/>
        <g clip-path="url(#page)">
            <g transform="{place}">
                {pigeon[1]}
            </g>
        </g>
        <path d="M{SIDE - look.fold} 0V{look.fold}H{SIDE}Z" fill="{palette["paper"]}"/>
    </svg>"""
    big = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg, width=size * 4))))
    return big.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    main()
