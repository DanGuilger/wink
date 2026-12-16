"""The rooftop: materials, sky, city, lamps, camera and renderer."""

import math
import random
from dataclasses import dataclass
from pathlib import Path

import bmesh
import bpy
from mathutils import Quaternion, Vector

Color = tuple[float, float, float, float]


@dataclass(frozen=True)
class Lamp:
    color: str
    watts: float


@dataclass(frozen=True)
class Stand:
    """Where a lamp stands. Every sky uses the same three."""

    at: tuple[float, float, float]
    towards: tuple[float, float, float]
    size: tuple[float, float]


STANDS = {
    "sun": Stand(at=(10, -9, 10), towards=(1, 0, 4), size=(6, 6)),
    "rim": Stand(at=(-5, 9, 8), towards=(0, 0, 5), size=(8, 4)),
    "fill": Stand(at=(7, -10, 2), towards=(2, 0, 5), size=(4, 6)),
}


@dataclass(frozen=True)
class Sky:
    stops: list[tuple[float, str]]  # from below the horizon to the zenith
    haze: str
    walls: str
    roofs: str
    sun: Lamp
    rim: Lamp
    fill: Lamp
    windows: float  # brightness of the lit windows


SKIES = {
    "dawn": Sky(
        stops=[
            (0, "#3A3A5C"),
            (0.19, "#FFC59C"),
            (0.25, "#FBD6BC"),
            (0.36, "#CBC5DA"),
            (0.55, "#8FA9CF"),
            (1, "#4E78B8"),
        ],
        haze="#D9BBB6",
        walls="#6E6480",
        roofs="#A86A5E",
        sun=Lamp("#FFE9D0", 1400),
        rim=Lamp("#FFB98A", 2200),
        fill=Lamp("#BFD4FF", 500),
        windows=1.5,
    ),
    "day": Sky(
        stops=[
            (0, "#7FA0B8"),
            (0.19, "#BFE3F2"),
            (0.25, "#93CDEC"),
            (0.36, "#5DB0E6"),
            (0.55, "#2F8CD6"),
            (1, "#1763B4"),
        ],
        haze="#8FC3DE",
        walls="#E2C9A2",
        roofs="#D2583A",
        sun=Lamp("#FFEFD2", 3000),
        rim=Lamp("#FFF6E0", 2200),
        fill=Lamp("#CFE5FF", 700),
        windows=0,
    ),
    "dusk": Sky(
        stops=[
            (0, "#2A2440"),
            (0.19, "#FF9E66"),
            (0.25, "#F9B384"),
            (0.36, "#C77F93"),
            (0.55, "#5A5C93"),
            (1, "#141C3E"),
        ],
        haze="#D98F86",
        walls="#2E2A48",
        roofs="#7A4038",
        sun=Lamp("#FFE0BC", 1500),
        rim=Lamp("#FF9A5C", 2200),
        fill=Lamp("#8FB7FF", 420),
        windows=4.5,
    ),
    "night": Sky(
        stops=[
            (0, "#0A0E1E"),
            (0.19, "#33406F"),
            (0.25, "#2A3564"),
            (0.36, "#1A2350"),
            (0.55, "#0F1635"),
            (1, "#070B1E"),
        ],
        haze="#232D57",
        walls="#141833",
        roofs="#2A2440",
        sun=Lamp("#B4C6FF", 1000),
        rim=Lamp("#FFA552", 2000),
        fill=Lamp("#8FB0FF", 1100),
        windows=4.5,
    ),
}


def build(sky: Sky) -> None:
    """Start from an empty file and leave the rooftop ready for the pigeon."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _paint_sky(sky)
    for name, stand in STANDS.items():
        _lamp(getattr(sky, name), stand)
    _rooftop()
    _city(sky)


# ------------------------------------------------------------------- materials


def linear(hex_color: str) -> Color:
    channels = (int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return (r, g, b, 1)


def material(
    name: str,
    color: str,
    roughness: float = 0.6,
    metallic: float = 0,
    ior: float = 1.5,
    coat: float = 0,
    grain: float = 0,
) -> bpy.types.Material:
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    shader = surface(made)
    shader.inputs["Base Color"].default_value = linear(color)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["IOR"].default_value = ior
    shader.inputs["Coat Weight"].default_value = coat
    shader.inputs["Coat Roughness"].default_value = 0.15
    if grain:
        _add_grain(made, shader, grain)
    return made


def surface(made: bpy.types.Material) -> bpy.types.Node:
    return made.node_tree.nodes["Principled BSDF"]


def _add_grain(made: bpy.types.Material, shader: bpy.types.Node, strength: float) -> None:
    """Paper fibers: a little relief that only shows under a low light."""
    nodes, links = made.node_tree.nodes, made.node_tree.links
    place = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    bump = nodes.new("ShaderNodeBump")
    noise.inputs["Scale"].default_value = 26
    noise.inputs["Detail"].default_value = 8
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.03
    links.new(place.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])


@dataclass(frozen=True)
class Skin:
    sheet: Path
    ink: str
    roughness: float
    coat: float


def pigeon_materials(
    skin: Skin,
) -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.NodeSocket]]:
    """Materials by name, plus the sockets that turn print into ink and foil."""
    finish = {"roughness": skin.roughness, "coat": skin.coat, "grain": 0.16}
    neck = material("neck", "#0B1413", roughness=0.26, ior=3.0)
    # Thin-film interference, as in the real feather: 500 nm of keratin.
    surface(neck).inputs["Thin Film Thickness"].default_value = 500
    surface(neck).inputs["Thin Film IOR"].default_value = 1.56

    made = {
        "paper": material("paper", "#FFFFFF", **finish),
        "ink": material("ink", skin.ink, **finish),
        "neck": neck,
        "beak": material("beak", "#23252B", roughness=0.45),
        "cere": material("cere", "#E9E5DC", roughness=0.7),
        "eye": material("eye", "#E8641A", roughness=0.12, coat=1),
        "pupil": material("pupil", "#020203", roughness=0.3),
        "foot": material("foot", "#C9525A", roughness=0.55),
        "metal": material("metal", "#C9CDD4", roughness=0.25, metallic=1),
    }
    sheet = bpy.data.images.load(str(skin.sheet))
    _print_on(made["paper"], surface(made["paper"]), sheet)
    reveal = {
        "ink": _starts_as_print(made["ink"], sheet),
        "foil": _starts_as_print(made["neck"], sheet),
    }
    return made, reveal


def _print_on(made: bpy.types.Material, shader: bpy.types.Node, sheet: bpy.types.Image) -> None:
    texture = made.node_tree.nodes.new("ShaderNodeTexImage")
    texture.image = sheet
    made.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])


def _starts_as_print(made: bpy.types.Material, sheet: bpy.types.Image) -> bpy.types.NodeSocket:
    """Show the printed sheet first. Raising the socket to 1 shows the material."""
    nodes, links = made.node_tree.nodes, made.node_tree.links
    final, output = surface(made), nodes["Material Output"]
    paper = nodes.new("ShaderNodeBsdfPrincipled")
    paper.inputs["Roughness"].default_value = 0.85
    _print_on(made, paper, sheet)
    amount, blend = nodes.new("ShaderNodeValue"), nodes.new("ShaderNodeMixShader")
    links.new(amount.outputs[0], blend.inputs[0])
    links.new(paper.outputs[0], blend.inputs[1])
    links.new(final.outputs[0], blend.inputs[2])
    links.new(blend.outputs[0], output.inputs[0])
    return amount.outputs[0]


# ------------------------------------------------------------------------- set


def solid(
    name: str,
    points: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    materials: list[bpy.types.Material],
    material_index: list[int] | None = None,
    bevel: float = 0,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    for made in materials:
        mesh.materials.append(made)
    for polygon, index in zip(mesh.polygons, material_index or []):
        polygon.material_index = index
    edit = bmesh.new()
    edit.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(edit, faces=edit.faces)
    edit.to_mesh(mesh)
    edit.free()
    placed = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(placed)
    if bevel:
        edge = placed.modifiers.new("bevel", "BEVEL")
        edge.width, edge.segments = bevel, 2
        edge.limit_method, edge.angle_limit = "ANGLE", math.radians(4)
    return placed


def _rooftop() -> None:
    tile = material("tile", "#8A4B3F", roughness=0.75, grain=0.2)
    wall = material("wall", "#3A3550", roughness=0.8, grain=0.2)
    box = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]
    for name, made, (x, y, bottom, top), bevel in (
        ("ledge", tile, (9, 1.7, -0.9, 0), 0.06),
        ("wall", wall, (8.5, 1.3, -30, -0.9), 0),
    ):
        corners = [(-x, -y), (x, -y), (x, y), (-x, y)]
        points = [(*corner, z) for z in (bottom, top) for corner in corners]
        solid(name, points, box, [made], bevel=bevel)


def _city(sky: Sky) -> None:
    walls = material("city walls", sky.walls, roughness=0.9)
    roofs = material("city roofs", sky.roofs, roughness=0.9)
    _light_windows(walls, sky.windows)
    for made in (walls, roofs):
        _fade_into(made, sky.haze, near=25, far=260)

    dice = random.Random(11)
    house = [
        *((0, 1, 5, 4), (1, 2, 6, 9, 5), (2, 3, 7, 6), (3, 0, 4, 8, 7)),  # walls
        *((4, 5, 9, 8), (6, 7, 8, 9)),  # roof
    ]
    points: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    # The middle comes first, so more city at the sides never moves the houses in it.
    for column in (*range(-14, 12), *range(-40, -14), *range(12, 22)):
        for row in range(1, 17):
            x = column * 13 + dice.uniform(-2, 2)
            y = row * 13 + 8 + dice.uniform(-2, 2)
            a, b = dice.uniform(4, 5.9), dice.uniform(4, 5.9)
            eaves = -16 + dice.uniform(0, 11) + (7 if dice.random() > 0.93 else 0)
            ridge = eaves + dice.uniform(1.2, 3.4)
            first = len(points)
            corners = [(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)]
            points += [(*corner, z) for z in (-60, eaves) for corner in corners]
            points += [(x - a, y, ridge), (x + a, y, ridge)]
            faces += [tuple(first + i for i in face) for face in house]
    houses = len(faces) // len(house)
    solid("city", points, faces, [walls, roofs], [0, 0, 0, 0, 1, 1] * houses)


def _light_windows(made: bpy.types.Material, brightness: float) -> None:
    """A regular grid of windows, one in five of them lit."""
    nodes, links = made.node_tree.nodes, made.node_tree.links

    def op(kind: str, *values: bpy.types.NodeSocket | float) -> bpy.types.NodeSocket:
        node = nodes.new("ShaderNodeMath")
        node.operation = kind
        for slot, value in zip(node.inputs, values):
            if isinstance(value, bpy.types.NodeSocket):
                links.new(value, slot)
            else:
                slot.default_value = value
        return node.outputs[0]

    def inside(coordinate: bpy.types.NodeSocket, half: float) -> bpy.types.NodeSocket:
        from_middle = op("ABSOLUTE", op("SUBTRACT", op("FRACT", coordinate), 0.5))
        return op("LESS_THAN", from_middle, half)

    place, axes = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ")
    links.new(place.outputs["Object"], axes.inputs[0])
    x, y, z = axes.outputs
    column, floor = op("DIVIDE", op("ADD", x, y), 1.25), op("DIVIDE", z, 1.9)

    cell, dice = nodes.new("ShaderNodeCombineXYZ"), nodes.new("ShaderNodeTexWhiteNoise")
    for slot, value in zip(cell.inputs, (column, floor, op("DIVIDE", y, 6))):
        links.new(op("FLOOR", value), slot)
    links.new(cell.outputs[0], dice.inputs["Vector"])

    lit = op("GREATER_THAN", dice.outputs["Value"], 0.80)
    pane = op("MULTIPLY", inside(column, 0.21), inside(floor, 0.27))
    glow = op("MULTIPLY", op("MULTIPLY", pane, lit), brightness)
    surface(made).inputs["Emission Color"].default_value = linear("#FFB45E")
    links.new(glow, surface(made).inputs["Emission Strength"])


def _fade_into(made: bpy.types.Material, haze: str, near: float, far: float) -> None:
    nodes, links = made.node_tree.nodes, made.node_tree.links
    camera, distance = nodes.new("ShaderNodeCameraData"), nodes.new("ShaderNodeMapRange")
    air, blend = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeMixShader")
    distance.inputs["From Min"].default_value = near
    distance.inputs["From Max"].default_value = far
    air.inputs["Color"].default_value = linear(haze)
    links.new(camera.outputs["View Z Depth"], distance.inputs["Value"])
    links.new(distance.outputs[0], blend.inputs[0])
    links.new(surface(made).outputs[0], blend.inputs[1])
    links.new(air.outputs[0], blend.inputs[2])
    links.new(blend.outputs[0], nodes["Material Output"].inputs[0])


def _paint_sky(sky: Sky) -> None:
    world = bpy.data.worlds.new("sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    place, axes = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ")
    height, ramp = nodes.new("ShaderNodeMapRange"), nodes.new("ShaderNodeValToRGB")
    height.inputs["From Min"].default_value = -0.25
    stops = ramp.color_ramp.elements
    first, *middle, last = sky.stops
    stops[0].position, stops[0].color = first[0], linear(first[1])
    stops[1].position, stops[1].color = last[0], linear(last[1])
    for position, color in middle:
        stops.new(position).color = linear(color)
    links.new(place.outputs["Generated"], axes.inputs[0])
    links.new(axes.outputs["Z"], height.inputs["Value"])
    links.new(height.outputs[0], ramp.inputs[0])
    links.new(ramp.outputs[0], nodes["Background"].inputs["Color"])


def _lamp(lamp: Lamp, stand: Stand) -> None:
    light = bpy.data.lights.new("lamp", "AREA")
    light.shape = "RECTANGLE"
    light.size, light.size_y = stand.size
    light.energy = lamp.watts
    light.color = linear(lamp.color)[:3]
    placed = bpy.data.objects.new("lamp", light)
    placed.location = stand.at
    placed.rotation_euler = aim(Vector(stand.at), Vector(stand.towards)).to_euler()
    bpy.context.scene.collection.objects.link(placed)


# ---------------------------------------------------------- camera and renderer


def aim(origin: Vector, target: Vector) -> Quaternion:
    return (target - origin).to_track_quat("-Z", "Y")


def add_camera() -> bpy.types.Object:
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.rotation_mode = "QUATERNION"
    camera.data.dof.use_dof = True
    camera.data.dof.aperture_fstop = 0.13
    scene = bpy.context.scene
    scene.collection.objects.link(camera)
    scene.camera = camera
    return camera


def set_up_renderer(width: int, samples: int) -> None:
    """Cycles at 16:9, on the graphics card when there is one."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.render.resolution_x, scene.render.resolution_y = width, width * 9 // 16
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    preferences = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            preferences.compute_device_type = kind
        except TypeError:  # this build of Blender does not support it
            continue
        preferences.get_devices()
        cards = [device for device in preferences.devices if device.type == kind]
        if cards:
            for device in preferences.devices:
                device.use = device in cards
            scene.cycles.device = "GPU"
            return
