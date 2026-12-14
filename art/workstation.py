"""Miniature workstation for the Projects link. Cycles, Blender 4.5.

blender -b --factory-startup -t 5 -P art/workstation.py -- 640 64
"""

from contextlib import contextmanager
from math import cos, sin, pi, tau, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector as V, Matrix

args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
width, samples = map(int, args[:2]) if args else (640, 64)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "OPTIX"
except TypeError:
    pass
else:
    prefs.get_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "OPTIX"
        if dev.use:
            scene.cycles.device = "GPU"
scene.cycles.samples = samples
scene.cycles.max_bounces = 6
scene.cycles.use_denoising = True
scene.cycles.sample_clamp_indirect = 7
scene.render.resolution_x = scene.render.resolution_y = width
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "WEBP"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.quality = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Softbox")
scene.world.color = (0.19, 0.23, 0.26)
world = Matrix.Identity(4)


@contextmanager
def local(x, y, z, rx=0, ry=0, rz=0):
    global world
    parent = world
    world = parent @ Matrix.Translation((x, y, z))
    for angle, axis in zip((rz, ry, rx), "ZYX"):
        if angle:
            world = world @ Matrix.Rotation(radians(angle), 4, axis)
    yield
    world = parent


def paint(name, rgb, rough=0.35, metal=0, coat=0, emission=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    p = mat.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value = (*rgb, 1)
    p["Roughness"].default_value = rough
    p["Metallic"].default_value = metal
    p["Coat Weight"].default_value = coat
    p["Coat Roughness"].default_value = 0.18
    if emission:
        p["Emission Color"].default_value = (*rgb, 1)
        p["Emission Strength"].default_value = emission
        mat.cycles.emission_sampling = "NONE"
    return mat


def place(data, location=(0, 0, 0)):
    obj = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(obj)
    obj.matrix_world = world @ Matrix.Translation(location)
    return obj


def mesh(mat, verts, faces, bevel=0, smooth=False):
    data = bpy.data.meshes.new(mat.name)
    data.from_pydata(verts, [], faces)
    data.materials.append(mat)
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(faces))
    obj = place(data)
    if bevel:
        edge = obj.modifiers.new("Edge", "BEVEL")
        edge.width, edge.segments = bevel, 4
        edge.harden_normals = True
        obj.modifiers.new("Normals", "WEIGHTED_NORMAL").keep_sharp = True
    return obj


def rim(x, y, w, d, radius, steps=6):
    points = []
    for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        cx, cy = x + sx * (w / 2 - radius), y + sy * (d / 2 - radius)
        for i in range(steps + 1):
            a = (j + i / steps) * pi / 2
            points.append((cx + cos(a) * radius, cy + sin(a) * radius))
    return points


def block(mat, x, y, z, w, d, h, r=0.035, bevel=0.006, taper=0):
    r = min(r, w * 0.49 - taper, d * 0.49 - taper)
    bot = rim(x, y, w, d, r)
    top = rim(x, y, w - 2 * taper, d - 2 * taper, r)
    n = len(bot)
    verts = [(a, b, z - h / 2) for a, b in bot] + [(a, b, z + h / 2) for a, b in top]
    faces = [list(reversed(range(n))), list(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    return mesh(mat, verts, faces, bevel)


def turn(mat, profile, n=64):
    verts = [
        (r * cos(i * tau / n), r * sin(i * tau / n), h)
        for r, h in profile
        for i in range(n)
    ]
    faces = []
    for j in range(len(profile) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    return mesh(mat, verts, faces, smooth=True)


def rod(mat, pts, radius, closed=False, bend=False):
    data = bpy.data.curves.new(mat.name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 4
    data.use_fill_caps = True
    data.materials.append(mat)
    curve = data.splines.new("BEZIER" if bend else "POLY")
    if bend:
        curve.bezier_points.add(len(pts) - 1)
        for p, co in zip(curve.bezier_points, pts):
            p.co = co
            p.handle_left_type = p.handle_right_type = "AUTO"
    else:
        curve.points.add(len(pts) - 1)
        for p, co in zip(curve.points, pts):
            p.co = (*co, 1)
    curve.use_cyclic_u = closed
    return place(data)


def soft(loc, aim, color, watts, w, h):
    data = bpy.data.lights.new("Softbox", "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = w, h
    data.energy, data.color = watts, color
    obj = place(data, loc)
    obj.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler()


rubber = paint("Rubber", (0.014, 0.019, 0.022), 0.52)
gunmetal = paint("Anodized aluminium", (0.085, 0.134, 0.152), 0.27, 0.81)
ink = paint("Ink blue", (0.024, 0.042, 0.058), 0.32, 0.37)
chrome = paint("Nickel", (0.42, 0.5, 0.49), 0.23, 0.84)
mint = paint("Sea glass", (0.064, 0.63, 0.498), 0.26, 0.5, 0.14)
leather = paint("Leather", (0.029, 0.107, 0.099), 0.57)
ivory = paint("Bone", (0.54, 0.66, 0.59), 0.39)
key = paint("Charcoal key", (0.051, 0.096, 0.112), 0.33)
edge = paint("Petrol", (0.028, 0.077, 0.089), 0.29, 0.63)
arm = paint("Lamp struts", (0.183, 0.398, 0.389), 0.24, 0.61)
enamel = paint("Enamel", (0.016, 0.205, 0.157), 0.23, 0.4, 0.45)
brass = paint("Brass", (0.77, 0.406, 0.162), 0.25, 0.76)
bulb = paint("Lamp", (1, 0.67, 0.29), 0.24, emission=10)
backlight = paint("Keyboard glow", (0.026, 0.77, 0.53), 0.32, emission=1.21)


def desk():
    block(gunmetal, 0, 0, -0.076, 4.19, 2.52, 0.146, 0.24, 0.055)
    block(mint, 0, 0, -0.017, 4.18, 2.51, 0.026, 0.26, 0.009)
    block(leather, 0, 0, 0.005, 4.13, 2.47, 0.038, 0.227, 0.013)
    rod(edge, [(x, y, 0.024) for x, y in rim(0, 0, 3.985, 2.333, 0.174)], 0.009, True)


def monitor():
    display = paint("LCD", (0.007, 0.021, 0.047), 0.34, 0.17, emission=0.48)
    ribbon = paint("Toolbar", (0.029, 0.091, 0.139), 0.42, emission=0.3)
    syntax = [
        paint("Syntax", rgb, 0.29, emission=1.14)
        for rgb in (
            (0.049, 0.87, 0.68),
            (0.16, 0.54, 0.99),
            (0.82, 0.32, 0.56),
            (0.94, 0.59, 0.19),
            (0.71, 0.86, 0.82),
            (0.068, 0.19, 0.261),
            (0.11, 0.38, 0.55),
        )
    ]
    with local(-0.339, 0.67, 0):
        block(gunmetal, 0, -0.066, 0.068, 1.24, 0.61, 0.087, 0.11, 0.033)
        block(chrome, 0, -0.067, 0.109, 1.22, 0.58, 0.033, 0.1, 0.014)
        block(edge, 0, 0.054, 0.566, 0.39, 0.186, 0.947, 0.044, 0.032)
        block(chrome, 0, -0.041, 0.499, 0.324, 0.028, 0.75, 0.018, 0.009)
        # Screen coordinates are local X, Y and distance forward from the glass.
        with local(0, -0.083, 1.687, rx=84):
            block(ink, 0, 0, -0.116, 3.069, 2.029, 0.208, 0.166, 0.076)
            block(chrome, 0, 0, -0.021, 3.07, 2.023, 0.043, 0.15, 0.015)
            block(gunmetal, 0, 0, 0.005, 3.055, 2.009, 0.035, 0.15, 0.012)
            block(rubber, 0, 0.033, 0.028, 3.007, 1.897, 0.013, 0.126, 0.004)
            block(display, 0, 0.029, 0.036, 2.935, 1.819, 0.008, 0.102, 0.003)
            block(ribbon, 0, 0.844, 0.041, 2.927, 0.179, 0.005, 0.089, 0)
            for i, index in enumerate((2, 3, 0)):
                block(
                    syntax[index],
                    -1.304 + i * 0.116,
                    0.841,
                    0.048,
                    0.067,
                    0.067,
                    0.007,
                    0.033,
                    0,
                )
            block(display, -0.368, 0.802, 0.045, 0.936, 0.14, 0.006, 0.034, 0)
            block(syntax[0], -0.38, 0.868, 0.05, 0.916, 0.022, 0.004, 0.011, 0)
            block(syntax[5], -0.4, 0.792, 0.05, 0.559, 0.034, 0.005, 0.014, 0)
            block(ribbon, -0.838, -0.062, 0.044, 0.019, 1.626, 0.005, 0.008, 0)
            block(ribbon, -1.327, -0.058, 0.044, 0.18, 1.6, 0.005, 0.022, 0)
            for i in range(5):
                block(
                    syntax[6 if i else 0],
                    -1.329,
                    0.626 - 0.193 * i,
                    0.052,
                    0.098,
                    0.099,
                    0.009,
                    0.023,
                    0,
                )
            for i in range(11):
                block(
                    syntax[5 if i % 4 else 6],
                    -1.038,
                    0.62 - i * 0.119,
                    0.048,
                    (0.245, 0.134, 0.198)[i % 3],
                    0.038,
                    0.005,
                    0.018,
                    0,
                )
            # A miniature program, reduced to coloured tokens so it survives
            # downsampling. Short, nested blocks give the editor its rhythm.
            rows = [
                (0, [(2, 0.34), (0, 0.57), (4, 0.193), (3, 0.52)]),
                (0, [(2, 0.28), (1, 0.266), (4, 0.33), (3, 0.42)]),
                None,
                (0, [(1, 0.32), (0, 0.51), (4, 0.217), (2, 0.157)]),
                (1, [(2, 0.318), (4, 0.175), (1, 0.311), (0, 0.65)]),
                (1, [(2, 0.163), (0, 0.54), (4, 0.31)]),
                (2, [(1, 0.35), (0, 0.517), (3, 0.344)]),
                (2, [(4, 0.171), (3, 0.62)]),
                (1, [(4, 0.129)]),
                (1, [(2, 0.276), (0, 0.589), (4, 0.368)]),
                (0, [(1, 0.136)]),
            ]
            for i, row in enumerate(rows):
                y = 0.621 - i * 0.133
                block(syntax[5], -0.739, y, 0.048, 0.065, 0.028, 0.005, 0.01, 0)
                if not row:
                    continue
                indent, tokens = row
                x = -0.593 + indent * 0.189
                for index, length in tokens:
                    block(
                        syntax[index],
                        x + length / 2,
                        y,
                        0.052,
                        length,
                        0.061,
                        0.005,
                        0.019,
                        0,
                    )
                    x += length + 0.055
            block(syntax[0], 0, -0.826, 0.05, 2.835, 0.054, 0.005, 0.026, 0)
            block(syntax[0], 1.27, -0.947, 0.033, 0.102, 0.026, 0.006, 0.013, 0)


def keyboard():
    with local(-0.289, -0.542, 0.127, rx=5.1):
        block(ink, 0, 0, 0, 2.626, 0.972, 0.162, 0.109, 0.039)
        block(mint, 0, 0, 0.063, 2.62, 0.971, 0.037, 0.106, 0.016)
        block(gunmetal, 0, 0, 0.087, 2.617, 0.969, 0.039, 0.102, 0.014)
        block(backlight, 0, 0, 0.111, 2.513, 0.848, 0.016, 0.045, 0.004)
        for i, row in enumerate(
            (
                [1] * 12 + [1.5],
                [1.5] + [1] * 12,
                [1.75] + [1] * 10 + [1.75],
                [1.25, 1.25, 1.25, 5.25, 1.5, 1, 1, 1],
            )
        ):
            x = -1.244
            for j, u in enumerate(row):
                width = u * 0.184
                special = (i, j) in ((0, 0), (2, 11), (3, 3))
                plastic = mint if special else (key if i == 3 or u > 1 else ivory)
                y = 0.315 - i * 0.207
                block(
                    plastic,
                    x + width / 2,
                    y,
                    0.18,
                    width - 0.022,
                    0.179,
                    0.119,
                    0.021,
                    0.021,
                    0.018,
                )
                if u == 1 and not special:
                    block(
                        ink,
                        x + width / 2 - 0.021,
                        y + 0.021,
                        0.24,
                        0.036,
                        0.014,
                        0.003,
                        0.006,
                        0,
                    )
                x += width
    with local(1.47, -0.477, 0.032, rz=-9):
        block(rubber, 0, 0, 0.038, 0.428, 0.679, 0.069, 0.209, 0.029)
        block(gunmetal, 0, 0.006, 0.113, 0.455, 0.702, 0.183, 0.21, 0.076, 0.021)
        block(ink, 0, 0.144, 0.205, 0.022, 0.289, 0.007, 0.01, 0.002)
        block(mint, 0, 0.158, 0.219, 0.066, 0.136, 0.049, 0.03, 0.016)


def lamp():
    with local(1.655, 0.678, 0.025):
        turn(
            gunmetal,
            [
                (0.001, 0),
                (0.335, 0),
                (0.355, 0.027),
                (0.355, 0.063),
                (0.302, 0.111),
                (0.136, 0.129),
                (0.083, 0.176),
                (0.001, 0.176),
            ],
        )
        turn(brass, [(0.354, 0.032), (0.36, 0.039), (0.36, 0.06), (0.354, 0.066)])
        elbow = (0.483, 0.124, 1.987)
        top = (0.033, -0.073, 3.315)
        for offset in (-0.062, 0.062):
            rod(
                arm,
                [(offset, 0, 0.131), (elbow[0] + offset, elbow[1], elbow[2])],
                0.044,
            )
            rod(
                arm,
                [
                    (elbow[0] + offset, elbow[1], elbow[2]),
                    (top[0] + offset, top[1], top[2]),
                ],
                0.043,
            )
        rod(
            rubber,
            [
                (0.02, 0.04, 0.16),
                (0.327, 0.16, 1.31),
                (0.536, 0.199, 1.797),
                (0.546, 0.185, 2.107),
                (0.274, 0.1, 2.68),
                (0.113, -0.066, 3.241),
            ],
            0.021,
            bend=True,
        )
        for p in (elbow, top, (0, 0, 0.243)):
            with local(*p, rx=90):
                turn(
                    gunmetal,
                    [
                        (0.001, -0.088),
                        (0.116, -0.088),
                        (0.135, -0.058),
                        (0.135, 0.057),
                        (0.112, 0.087),
                        (0.001, 0.087),
                    ],
                )
                turn(
                    brass,
                    [
                        (0.001, 0.088),
                        (0.084, 0.088),
                        (0.084, 0.113),
                        (0.068, 0.121),
                        (0.001, 0.121),
                    ],
                )
        with local(*top, ry=32, rx=-30):
            turn(
                enamel,
                [
                    (0.001, 0.09),
                    (0.085, 0.09),
                    (0.111, 0.062),
                    (0.111, -0.125),
                    (0.189, -0.151),
                    (0.271, -0.205),
                    (0.341, -0.281),
                    (0.389, -0.383),
                    (0.436, -0.491),
                    (0.437, -0.542),
                    (0.428, -0.562),
                    (0.401, -0.556),
                ],
            )
            turn(
                brass,
                [
                    (0.436, -0.518),
                    (0.444, -0.535),
                    (0.444, -0.553),
                    (0.426, -0.571),
                    (0.392, -0.571),
                ],
            )
            turn(
                bulb,
                [(0.411, -0.567), (0.317, -0.582), (0.173, -0.599), (0.001, -0.601)],
            )


desk()
monitor()
keyboard()
lamp()
soft((-4.1, -4.75, 6.12), (0, 0, 1.4), (1, 0.925, 0.836), 372, 3.1, 4.87)
soft((3.86, -2.61, 4.17), (0.69, 0, 1.4), (0.687, 0.903, 1), 218, 1.42, 3.8)
soft((-0.53, 2.2, 4.93), (0, 0, 1.27), (0.263, 1, 0.841), 493, 4.34, 1.63)
soft((1.37, 0.19, 2.716), (0.336, -0.297, 0), (1, 0.568, 0.181), 90, 0.63, 0.62)
soft((-0.56, -1.2, -1), (0, 0, 0.3), (0.313, 0.728, 0.927), 39, 3.64, 0.52)
target = V((0, 0, 1.48))
cam = place(bpy.data.cameras.new("Workbench"), (-5.3, -13.1, 7.597))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.type = "ORTHO"
cam.data.ortho_scale = 4.93
scene.camera = cam
out = Path(__file__).resolve().parents[1] / "public" / "objects"
out.mkdir(parents=True, exist_ok=True)
scene.render.filepath = str(out / "projects.webp")
bpy.ops.render.render(write_still=True)
