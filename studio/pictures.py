"""Turn the renders in studio/out/ into the pictures the repository and the app show.

Run from anywhere with `uv run studio/pictures.py`. Needs ffmpeg. The renders it reads
are listed in studio/README.md.
"""

import json
import subprocess
from pathlib import Path

STUDIO = Path(__file__).resolve().parent
OUT = STUDIO / "out"
ASSETS = STUDIO.parent / "docs" / "brand" / "assets"
INSTALLER = STUDIO.parent / "backend" / "installer"
ICON = STUDIO.parent / "backend" / "src" / "wink" / "wink.ico"
ROOFTOP = STUDIO.parent / "frontend" / "src" / "scene" / "rooftop"

# The sky is empty in the last frames and in the first ones, so one fades into the other
# and the film loops without a jump.
LOOP = (
    "[0]trim=start_frame=10:end_frame=222,setpts=PTS-STARTPTS,fps=24,settb=1/24[film];"
    "[1]trim=end_frame=10,setpts=PTS-STARTPTS,fps=24,settb=1/24[start];"
    "[film][start]xfade=transition=fade:duration=0.4166:offset=8.4166,scale=960:-2:flags=lanczos"
)
WEBP = ["-c:v", "libwebp_anim", "-quality", "82", "-compression_level", "6", "-loop", "0"]


def ffmpeg(*arguments: str | Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, arguments)], check=True)


def film() -> None:
    frames = ["-framerate", "24", "-i", OUT / "film" / "%04d.png"]
    ffmpeg(*frames, *frames, "-filter_complex", LOOP, *WEBP, ASSETS / "film.webp")


def key_art() -> None:
    source = ["-i", OUT / "key-art.png"]
    ffmpeg(*source, "-vf", "scale=2000:-2", "-q:v", "3", ASSETS / "key-art.jpg")
    ffmpeg(*source, "-vf", "scale=1280:720,crop=1280:640:0:50", ASSETS / "social.png")


def installer() -> None:
    """Twice the size they are shown at, for screens with small pixels."""
    tall = "crop=ih*0.36:ih*0.6895:iw*0.53:ih*0.07,scale=328:628"
    ffmpeg("-i", ASSETS / "key-art.jpg", "-vf", tall, INSTALLER / "welcome.png")
    symbol = "scale=116:116:flags=lanczos"
    ffmpeg("-i", ICON, "-vf", symbol, "-frames:v", "1", INSTALLER / "symbol.png")


def skins() -> None:
    crop = "crop=ih*0.82:ih*0.82:iw*0.34:ih*0.17,scale=480:-2"
    (ASSETS / "skins").mkdir(exist_ok=True)
    for skin in json.loads((STUDIO / "skins" / "skins.json").read_text(encoding="utf-8")):
        picture = ASSETS / "skins" / f"{skin}.jpg"
        ffmpeg("-i", OUT / f"skin-{skin}.png", "-vf", crop, "-q:v", "3", picture)


def rooftop() -> None:
    """The scene behind the app, empty for the live pigeon and with it as a fallback."""
    ROOFTOP.mkdir(exist_ok=True)
    for sky in ("dawn", "day", "dusk", "night"):
        for picture in (sky, f"{sky}-pigeon"):
            render = OUT / f"rooftop-{picture}.png"
            ffmpeg("-i", render, "-q:v", "3", ROOFTOP / f"{picture}.jpg")


if __name__ == "__main__":
    film()
    key_art()
    installer()
    skins()
    rooftop()
