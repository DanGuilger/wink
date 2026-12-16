"""Builds everything Wink shows of its pigeon. Runs inside Blender 4.5:

    blender -b --factory-startup --python-exit-code 1 \
        -P studio/pigeon/studio.py -- still --out pigeon.png

Put -h after the two dashes to see every command and option.
"""

import argparse
import base64
import json
import sys
from array import array
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # Blender does not add the script's own folder

import facets  # noqa: E402
import model  # noqa: E402
import stage  # noqa: E402
from choreography import DURATION, START, Cue, cue  # noqa: E402
from page import mix, smooth  # noqa: E402

STUDIO = HERE.parent
FILM_FPS, WEB_FPS = 24, 30
KEYS_PER_FRAME = 2  # sampled twice per frame, so fast wings blur along a curve
FOCUS = Vector((1.5, -0.6, 5))  # on the neck, between the eye and the near wing

World = list[list[Vector]]  # for each part, where its vertices are
Sample = tuple[World, Cue]


@dataclass(frozen=True)
class Shot:
    position: tuple[float, float, float]
    target: tuple[float, float, float]
    lens: float
    # Extra picture past the 16:9 frame, as shares of its width and height, so that
    # windows of any shape have something to show.
    sides: float = 0
    above: float = 0


# The film opens wide on the page, moves in for the wink, opens for the take-off.
WIDE = Shot((11.5, -21, 5.2), (-1.9, 0, 5.9), 42)
CLOSE = Shot((12.6, -18.2, 5.6), (0.45, 0, 3.9), 47)
AWAY = Shot((11.0, -21, 4.6), (3.4, 0, 5.9), 34)
SHOTS = {
    "rooftop": Shot((12.6, -19.5, 5.4), (-1.2, 0, 4.6), 40),
    "portrait": Shot((9.5, -15, 7.2), (2.1, 0, 5.7), 62),
    "profile": Shot((8.5, -23.5, 5.4), (-0.8, 0, 4.2), 62),
    "live": Shot((12.5, -20.5, 5.2), (-3.6, 0, 4.9), 36, sides=0.6, above=0.6),
    "key-art": Shot((3.0, -23, 5.9), (-0.1, 0, 3.95), 45),
}
COMMANDS = {
    "film": "every frame of the film, into a folder",
    "still": "one image of the pigeon",
    "plate": "the empty rooftop, to go behind the live pigeon",
    "key-art": "the pigeon perched on the folded word",
    "web": "the animation, the camera and the light as JSON, for the app",
    "facets": "the visible facets as polygons, for the logo",
}


def main() -> None:
    args = _arguments()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    parts = model.build()
    if args.command == "web":
        _bake_for_web(parts, args.out)
        return

    stage.build(stage.SKIES[args.sky])
    stage.set_up_renderer(args.width, args.samples)
    camera = stage.add_camera()
    if args.command == "plate":
        _place(camera, SHOTS["live"], FOCUS)
        _widen(camera, SHOTS["live"])
        _render(args.out)
        return

    take = [
        model.pose(parts, START + key / (FILM_FPS * KEYS_PER_FRAME))
        for key in range(round(DURATION * FILM_FPS) * KEYS_PER_FRAME + 2)
    ]
    pigeon = _animate(parts, take, _skin(args.skin))
    if args.command == "film":
        _film_camera(camera, take)
        _render_film(args.out)
        return

    frame = round(args.time * FILM_FPS)
    world, now = take[frame * KEYS_PER_FRAME]
    bpy.context.scene.frame_set(frame)
    shot = SHOTS["key-art" if args.command == "key-art" else args.shot]
    _place(camera, shot, now.position + FOCUS)
    _widen(camera, shot)
    if args.command == "key-art":
        _perch_on_the_word(pigeon)
    if args.command == "facets":
        camera.data.dof.use_dof = False
    _render(args.out.with_suffix(".png"))
    if args.command == "facets":
        facets.save(parts, world, camera, args.out)


def _arguments() -> argparse.Namespace:
    commands = "\n".join(f"  {name:8} {what}" for name, what in COMMANDS.items())
    parser = argparse.ArgumentParser(
        prog="studio.py",
        description=f"Wink's pigeon studio.\n\ncommands:\n{commands}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("command", choices=COMMANDS, metavar="command")
    parser.add_argument("--out", type=Path, required=True, help="where to write")
    parser.add_argument("--skin", default="newsprint", help="a name from skins.json")
    parser.add_argument("--sky", default="dusk", choices=stage.SKIES)
    parser.add_argument("--shot", default="rooftop", choices=SHOTS)
    parser.add_argument("--time", type=float, default=5.0, help="seconds into the film")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--samples", type=int, default=128)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    if not 0 <= args.time <= DURATION:
        parser.error(f"--time goes from 0 to {DURATION}")
    args.out = args.out.resolve()  # Blender would read it from the root of the drive
    return args


def _skin(name: str) -> stage.Skin:
    skins = json.loads((STUDIO / "skins" / "skins.json").read_text(encoding="utf-8"))
    if name not in skins:
        raise SystemExit(f"There is no skin called '{name}'. Try: {', '.join(skins)}")
    look = skins[name]
    sheet = STUDIO / "skins" / f"{name}.jpg"
    return stage.Skin(sheet, look["ink"], look["roughness"], look["coat"])


# ------------------------------------------------------------------- animation


def _animate(
    parts: list[model.Part], take: list[Sample], skin: stage.Skin
) -> list[bpy.types.Object]:
    materials, reveal = stage.pigeon_materials(skin)
    for name, socket in reveal.items():
        for frame, (_, now) in enumerate(take[::KEYS_PER_FRAME]):
            socket.default_value = getattr(now, name)
            socket.keyframe_insert("default_value", frame=frame)
    return [
        _moving_mesh(part, [world[i] for world, _ in take], materials)
        for i, part in enumerate(parts)
    ]


def _moving_mesh(
    part: model.Part, path: list[list[Vector]], materials: dict[str, bpy.types.Material]
) -> bpy.types.Object:
    """A mesh with one shape key per sample, played back at constant speed."""
    mesh = bpy.data.meshes.new(part.name)
    mesh.from_pydata(path[0], [], part.faces)
    names = sorted(set(part.materials))
    for name in names:
        mesh.materials.append(materials[name])
    for polygon, name in zip(mesh.polygons, part.materials):
        polygon.material_index = names.index(name)
    uv = mesh.uv_layers.new(name="sheet")
    for loop in mesh.loops:
        uv.data[loop.index].uv = part.uv[loop.vertex_index]
    moving = bpy.data.objects.new(part.name, mesh)
    bpy.context.scene.collection.objects.link(moving)

    for points in path:
        key = moving.shape_key_add(from_mix=False)
        key.interpolation = "KEY_LINEAR"
        key.data.foreach_set("co", [axis for point in points for axis in point])
    keys = mesh.shape_keys
    keys.use_relative = False
    last = (len(path) - 1) / KEYS_PER_FRAME
    for frame, block in ((0, keys.key_blocks[0]), (last, keys.key_blocks[-1])):
        keys.eval_time = block.frame
        keys.keyframe_insert("eval_time", frame=frame)
    for curve in keys.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"

    if part.thickness:
        paper = moving.modifiers.new("thickness", "SOLIDIFY")
        paper.thickness, paper.offset = part.thickness, 0
    if part.bevel:  # on every edge, so the mesh never changes shape mid-blur
        edge = moving.modifiers.new("bevel", "BEVEL")
        edge.width, edge.segments, edge.limit_method = part.bevel, 1, "NONE"
    return moving


def _film_camera(camera: bpy.types.Object, take: list[Sample]) -> None:
    for frame, (_, now) in enumerate(take[::KEYS_PER_FRAME]):
        t = START + frame / FILM_FPS
        moving_in = _between(WIDE, CLOSE, smooth(1.6, 4.1, t))
        shot = _between(moving_in, AWAY, smooth(5.1, 6.3, t))
        _place(camera, shot, now.position + FOCUS)
        camera.keyframe_insert("location", frame=frame)
        camera.keyframe_insert("rotation_quaternion", frame=frame)
        camera.data.keyframe_insert("lens", frame=frame)
        camera.data.dof.keyframe_insert("focus_distance", frame=frame)


def _between(a: Shot, b: Shot, amount: float) -> Shot:
    return Shot(
        tuple(mix(i, j, amount) for i, j in zip(a.position, b.position)),
        tuple(mix(i, j, amount) for i, j in zip(a.target, b.target)),
        mix(a.lens, b.lens, amount),
    )


def _place(camera: bpy.types.Object, shot: Shot, focus: Vector) -> None:
    position = Vector(shot.position)
    camera.location = position
    camera.rotation_quaternion = stage.aim(position, Vector(shot.target))
    camera.data.lens = shot.lens
    camera.data.dof.focus_distance = (focus - position).length


def _widen(camera: bpy.types.Object, shot: Shot) -> None:
    """Make room past the frame without moving what is inside it."""
    render = bpy.context.scene.render
    sides, above = 1 + 2 * shot.sides, 1 + shot.above
    width, height = render.resolution_x * sides, render.resolution_y * above
    camera.data.shift_y = (height - render.resolution_y) / 2 / width
    camera.data.sensor_width *= sides
    render.resolution_x, render.resolution_y = round(width), round(height)


def _perch_on_the_word(pigeon: list[bpy.types.Object]) -> None:
    """Stand the folded word on the rooftop and the pigeon on top of its k."""
    size, left = 0.026, -5.9  # world units per drawing unit; where the w starts
    word = json.loads((STUDIO / "logo" / "word.json").read_text(encoding="utf-8"))
    paper = stage.material("letters", "#F4ECDD", roughness=0.8, grain=0.12)
    for piece in word["pieces"]:
        _fold_piece(piece, size, left, paper)

    eye_x, eye_z = left + word["eye"][0] * size, word["eye"][1] * size
    for name, color, radius, front, back in (
        ("eye", "#E8641A", 19, -0.42, 0.5),
        ("pupil", "#020203", 8.5, -0.47, 0.4),
    ):
        r = radius * size
        ends = Vector((eye_x, back, eye_z)), Vector((eye_x, front, eye_z))
        shape = model.tube(*ends, r, r, name, sides=8)
        made = stage.material(name, color, roughness=0.2)
        stage.solid(name, shape.points, shape.faces, [made], bevel=0.01)

    perch = bpy.data.objects.new("perch", None)
    bpy.context.scene.collection.objects.link(perch)
    perch.scale = (0.47,) * 3
    perch.location = (2.06, 0.32, 157.5 * size)
    for part in pigeon:
        part.parent = perch


def _fold_piece(piece: dict, size: float, left: float, paper: bpy.types.Material) -> None:
    """One flat stretch of the strip. Its front leans, so the folds catch light."""
    outline, lean = piece["outline"], piece["lean"]
    xs = [x for x, _ in outline]
    start, width = min(xs), max(xs) - min(xs)
    front = []
    for x, z in outline:
        u = (x - start) / width
        depth = {"right": u, "left": 1 - u, "slightly left": (1 - u) * 0.6}[lean]
        front.append((left + x * size, -0.62 * depth, z * size))
    n = len(outline)
    back = [(x, 1.25, z) for x, _, z in front]
    sides = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    caps = [tuple(range(n)), tuple(range(n, 2 * n))]
    stage.solid("letter", front + back, caps + sides, [paper], bevel=0.02)


# ---------------------------------------------------------------------- output


def _render(path: Path) -> None:
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def _render_film(folder: Path) -> None:
    scene = bpy.context.scene
    scene.render.fps = FILM_FPS
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.42
    folder.mkdir(parents=True, exist_ok=True)
    for frame in range(round(DURATION * FILM_FPS)):
        scene.frame_set(frame)
        _render(folder / f"{frame:04d}.png")


PERCHED = 4.8  # on the choreography's clock: landed and winked, head still tilted
MUSCLES = {
    "wink": {"wink": 1},
    "crouch": {"crouch": 1},
    "wings up": {"wing_open": 1, "flap": 0.95},
    "wings down": {"wing_open": 1, "flap": -0.35},
}


def _rig(parts: list[model.Part], pack: Callable[[World], str]) -> dict:
    """The perched pigeon at ease, and what each muscle adds, for the app to move live."""
    settled = cue(PERCHED)
    at_ease = replace(settled, head_yaw=0, head_tilt=0, wink=0, crouch=0, wing_open=0)
    rest, _ = model.pose(parts, PERCHED, at_ease)
    muscles = {}
    for name, change in MUSCLES.items():
        moved, _ = model.pose(parts, PERCHED, replace(at_ease, **change))
        muscles[name] = pack([[b - a for a, b in zip(*pair)] for pair in zip(rest, moved)])
    return {
        "at": PERCHED - START,
        "yaw": settled.head_yaw,
        "tilt": settled.head_tilt,
        "pivot": tuple(model.HEAD_PIVOT),
        "head": [
            round(weight, 3) for part in parts for weight in (part.head or [0] * len(part.uv))
        ],
        "rest": pack(rest),
        "muscles": muscles,
    }


def _bake_for_web(parts: list[model.Part], path: Path) -> None:
    """Every vertex of every frame as 16-bit integers, with y pointing up.

    Camera, lamps and skies keep Blender's axes, with z pointing up.
    """
    units = 900  # integer steps per world unit
    triangles: dict[str, list[int]] = {}
    uv: list[float] = []
    vertices = 0
    for part in parts:
        for face, name in zip(part.faces, part.materials):
            for b, c in zip(face[1:], face[2:]):
                triangles.setdefault(name, []).extend(vertices + i for i in (face[0], b, c))
        uv += [round(axis, 4) for point in part.uv for axis in point]
        vertices += len(part.uv)

    def pack(*worlds: World) -> str:
        numbers = array("h")
        for x, y, z in (point for world in worlds for points in world for point in points):
            for axis in (x, z, -y):
                numbers.append(max(-32767, min(32767, round(axis * units))))
        if sys.byteorder == "big":
            numbers.byteswap()
        return base64.b64encode(numbers.tobytes()).decode()

    frames = round(DURATION * WEB_FPS) + 1
    take = [model.pose(parts, START + frame / WEB_FPS) for frame in range(frames)]
    data = {
        "fps": WEB_FPS,
        "frames": frames,
        "vertices": vertices,
        "scale": 1 / units,
        "triangles": triangles,
        "uv": uv,
        "cues": [[round(now.foil, 3), round(now.ink, 3)] for _, now in take],
        "camera": asdict(SHOTS["live"]),
        "lamps": {name: asdict(stand) for name, stand in stage.STANDS.items()},
        "skies": {name: asdict(sky) for name, sky in stage.SKIES.items()},
        "positions": pack(*(world for world, _ in take)),
        "rig": _rig(parts, pack),
    }
    path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
