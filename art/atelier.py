"""Studio and solid-model tools for the single-frame project exhibits."""

from contextlib import contextmanager
from math import cos, sin, tau, radians, pi
import os
from pathlib import Path

import bpy
from mathutils import Matrix, Vector as V

root = Path(__file__).resolve().parents[1]
frame = Matrix.Identity(4)


@contextmanager
def local(x=0, y=0, z=0, rx=0, ry=0, rz=0, scale=1):
    """Local coordinates use +Z up and -Y toward the visitor."""
    global frame
    before = frame
    frame = frame @ Matrix.Translation((x, y, z))
    for angle, axis in zip((rz, ry, rx), "ZYX"):
        if angle:
            frame = frame @ Matrix.Rotation(radians(angle), 4, axis)
    if scale != 1:
        frame = frame @ Matrix.Scale(scale, 4)
    try:
        yield
    finally:
        frame = before


def new_object(data, location=(0, 0, 0)):
    obj = bpy.data.objects.new(data.name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world = frame @ Matrix.Translation(location)
    return obj


def paint(name, rgb, rough=0.35, metal=0, coat=0, glow=0, transmit=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    p = mat.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value = (*rgb, 1)
    p["Roughness"].default_value = rough
    p["Metallic"].default_value = metal
    p["Transmission Weight"].default_value = transmit
    p["Coat Weight"].default_value = coat
    p["Coat Roughness"].default_value = 0.17
    if glow:
        p["Emission Color"].default_value = (*rgb, 1)
        p["Emission Strength"].default_value = glow
        mat.cycles.emission_sampling = "NONE"
    return mat


def texture(
    mat, scale=31, depth=0.00085, strength=0.23, contrast=0.13, stretch=(1, 1, 1)
):
    """A fine texture with a shared roughness map and adjustable grain axis."""
    nodes, join = mat.node_tree.nodes, mat.node_tree.links.new
    p = nodes["Principled BSDF"].inputs
    coord = nodes.new("ShaderNodeTexCoord")
    axes = nodes.new("ShaderNodeVectorMath")
    axes.operation = "MULTIPLY"
    axes.inputs[1].default_value = stretch
    join(coord.outputs["Object"], axes.inputs[0])
    noise = nodes.new("ShaderNodeTexNoise")
    join(axes.outputs[0], noise.inputs[0])
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 4
    noise.inputs["Roughness"].default_value = 0.63
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = depth
    join(noise.outputs["Fac"], bump.inputs["Height"])
    join(bump.outputs[0], p["Normal"])
    rgb = p["Base Color"].default_value[:3]
    rough = p["Roughness"].default_value
    for name in ("Roughness", "Base Color"):
        ramp = nodes.new("ShaderNodeValToRGB")
        for i, k in enumerate((-1, 1)):
            stop = ramp.color_ramp.elements[i]
            stop.position = 0.5 + k * 0.19
            if name == "Roughness":
                stop.color = (rough * (1 - k * contrast),) * 3 + (1,)
            else:
                stop.color = (*(c * (1 + k * contrast) for c in rgb), 1)
        join(noise.outputs["Fac"], ramp.inputs[0])
        join(ramp.outputs[0], p[name])
    return mat


class Finish:
    def __init__(self):
        self.ink = paint("Blue black", (0.009, 0.017, 0.024), 0.42, 0.08)
        self.rubber = texture(paint("Rubber", (0.014, 0.019, 0.021), 0.61), 72)
        self.gun = texture(
            paint("Gunmetal", (0.077, 0.113, 0.132), 0.3, 0.79, 0.18),
            121,
            stretch=(0.11, 1, 1),
        )
        self.nickel = texture(
            paint("Bright edge", (0.59, 0.667, 0.683), 0.215, 0.89, 0.34),
            109,
            0.00041,
            0.18,
            0.11,
            (0.06, 1, 1),
        )
        self.steel = texture(
            paint("Brushed aluminium", (0.332, 0.404, 0.417), 0.31, 0.78),
            146,
            0.00047,
            0.24,
            0.2,
            (0.075, 1, 1),
        )
        self.gold = texture(
            paint("Brass", (0.83, 0.469, 0.155), 0.217, 0.82, 0.16),
            103,
            0.00052,
            0.15,
            0.092,
        )
        self.ceramic = paint("Porcelain", (0.815, 0.743, 0.593), 0.215, 0, 0.62)
        self.black = paint("Piano black", (0.006, 0.011, 0.014), 0.209, 0.27, 0.68)
        self.teal = paint("Enamel", (0.016, 0.225, 0.204), 0.246, 0.46, 0.42)
        self.green = paint("Verdigris", (0.013, 0.084, 0.085), 0.28, 0.3, 0.22)
        self.white = paint("Print", (0.881, 0.846, 0.724), 0.42)
        self.mint = paint("Sea glass", (0.037, 0.615, 0.477), 0.24, 0.34, 0.27)
        self.signal = paint("Signal", (0.039, 0.91, 0.649), 0.23, 0.14, glow=3.1)
        self.sun = paint("Incandescent", (1, 0.653, 0.258), 0.24, glow=5.1)
        self.walnut = texture(
            paint("Walnut", (0.19, 0.075, 0.033), 0.39, 0.02, 0.18),
            7.7,
            0.002,
            0.22,
            0.46,
            (0.19, 2.3, 4.87),
        )


def geo(mat, verts, faces, bevel=0, smooth=False):
    data = bpy.data.meshes.new(mat.name)
    data.from_pydata(verts, [], faces)
    data.materials.append(mat)
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(faces))
    obj = new_object(data)
    if bevel:
        b = obj.modifiers.new("Edge", "BEVEL")
        b.width, b.segments = bevel, 4
        b.harden_normals = True
        obj.modifiers.new("Weighted", "WEIGHTED_NORMAL").keep_sharp = True
    return obj


def rounded(w, d, radius, steps=9):
    if radius <= 0:
        return [(w / 2, d / 2), (-w / 2, d / 2), (-w / 2, -d / 2), (w / 2, -d / 2)]
    radius = min(radius, w * 0.499, d * 0.499)
    result = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(steps + 1):
            angle = pi / 2 * (k + i / steps)
            result.append(
                (
                    sx * (w / 2 - radius) + radius * cos(angle),
                    sy * (d / 2 - radius) + radius * sin(angle),
                )
            )
    return result


def prism(mat, path, h, bevel=0, top=None):
    n = len(path)
    verts = [(x, y, -h / 2) for x, y in path] + [
        (x, y, h / 2) for x, y in (top or path)
    ]
    faces = [list(reversed(range(n))), list(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    return geo(mat, verts, faces, bevel)


def box(mat, x, y, z, w, d, h, r=0, b=0, taper=0):
    with local(x, y, z):
        return prism(
            mat,
            rounded(w, d, r),
            h,
            b,
            rounded(w - taper * 2, d - taper * 2, r) if taper else None,
        )


def panel(mat, x, y, z, w, h, d=0.015, r=0.01, b=0):
    with local(x, y, z, rx=90):
        return box(mat, 0, 0, 0, w, h, d, r, b)


def lathe(mat, profile, n=96):
    """Rotational solid, with the exterior profile running bottom to top."""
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
    return geo(mat, verts, faces, smooth=True)


def cyl(mat, x, y, z, r, h, b=0.002, n=48):
    b = min(b, r * 0.46, h * 0.48)
    profile = [(0.00001, -h / 2)]
    for side in (-1, 1):
        for i in range(5):
            a = (side - 1) * pi / 4 + pi * i / 8
            profile.append((r - b + cos(a) * b, side * (h / 2 - b) + sin(a) * b))
    profile.append((0.00001, h / 2))
    with local(x, y, z):
        return lathe(mat, profile, n)


def disk(mat, x, y, z, r, d, b=0.002, n=48):
    with local(x, y, z, rx=90):
        return cyl(mat, 0, 0, 0, r, d, b, n)


def ring(mat, x, y, z, r, t):
    with local(x, y, z):
        return lathe(
            mat, [(r + t * cos(a * pi / 8), t * sin(a * pi / 8)) for a in range(17)]
        )


def oval(mat, x, y, z, a, b, c, n=48):
    with local(x, y, z):
        profile = [
            (max(0.00001, a * cos((i / n - 0.5) * pi)), c * sin((i / n - 0.5) * pi))
            for i in range(n + 1)
        ]
        o = lathe(mat, profile, n)
        o.scale.y *= b / a
        return o


def wire(mat, pts, size, closed=False, bend=False):
    data = bpy.data.curves.new(mat.name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = size
    data.bevel_resolution = 4
    data.use_fill_caps = True
    data.materials.append(mat)
    curve = data.splines.new("BEZIER" if bend else "POLY")
    if bend:
        curve.bezier_points.add(len(pts) - 1)
        for pt, p in zip(curve.bezier_points, pts):
            pt.co = p
            pt.handle_left_type = pt.handle_right_type = "AUTO"
    else:
        curve.points.add(len(pts) - 1)
        for pt, p in zip(curve.points, pts):
            pt.co = (*p, 1)
    curve.use_cyclic_u = closed
    return new_object(data)


def line(mat, a, b, r):
    return wire(mat, [a, b], r)


def text(mat, x, y, z, label, size, font="segoeuib.ttf", spacing=1, depth=0.001):
    data = bpy.data.curves.new(label, "FONT")
    path = Path(os.environ.get("WINDIR", ".")) / "Fonts" / font
    if path.exists():
        data.font = bpy.data.fonts.load(str(path), check_existing=True)
    data.body = label
    data.align_x = data.align_y = "CENTER"
    data.size = size
    data.space_character = spacing
    data.extrude = depth
    data.bevel_depth = depth * 0.31
    data.materials.append(mat)
    return new_object(data, (x, y, z))


def label(mat, x, y, z, *args, **kwargs):
    with local(x, y, z, rx=90):
        return text(mat, 0, 0, 0, *args, **kwargs)


def screw(m, x, y, z, r=0.022, angle=0):
    disk(m.nickel, x, y, z, r, r * 0.49, r * 0.13, 24)
    with local(x, y - r * 0.242, z, ry=angle):
        panel(m.gun, 0, 0, 0, r * 1.35, r * 0.24, r * 0.1, r * 0.117)


def soft(loc, aim, color, watts, w, h):
    data = bpy.data.lights.new("Softbox", "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = w, h
    data.energy, data.color = watts, color
    o = new_object(data, loc)
    o.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def setup(width, samples):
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
    scene.cycles.max_bounces = 9
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 7
    scene.cycles.use_denoising = True
    scene.cycles.adaptive_threshold = 0.012
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * 5 / 8)
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    fmt = scene.render.image_settings
    fmt.file_format, fmt.color_mode, fmt.quality = "WEBP", "RGBA", 96
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Showroom")
    scene.world.color = (0.116, 0.155, 0.182)
    return Finish()


def studio(
    az,
    el,
    rim=(0.38, 0.99, 0.856),
    key=(1, 0.856, 0.71),
    fill=(0.6, 0.79, 1),
    occupancy=0.896,
    brightness=1,
):
    """Use actual projected geometry for consistent air around each piece."""
    angles = radians(az), radians(el)
    eye = V(
        (
            sin(angles[0]) * cos(angles[1]),
            -cos(angles[0]) * cos(angles[1]),
            sin(angles[1]),
        )
    )
    camera = new_object(bpy.data.cameras.new("Display"))
    camera.rotation_euler = (-eye).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.clip_end = 200
    bpy.context.scene.camera = camera
    bpy.context.view_layer.update()
    basis = camera.rotation_euler.to_matrix()
    coords = []
    for o in bpy.context.scene.objects:
        if o.type not in ("MESH", "CURVE", "FONT"):
            continue
        transform = basis.transposed().to_4x4() @ o.matrix_world
        if o.type == "MESH":
            coords.extend(transform @ v.co for v in o.data.vertices)
        else:
            coords.extend(transform @ V(v) for v in o.bound_box)
    bounds = [(min(values), max(values)) for values in zip(*coords)]
    width = (
        max((high - low) * k for (low, high), k in zip(bounds, (1, 1.6))) / occupancy
    )
    centre = basis @ V(tuple((low + high) / 2 for low, high in bounds))
    camera.location = centre + eye * width * 2.7
    camera.data.ortho_scale = width
    s = width / 5.5
    for loc, col, p, w, h in (
        ((-3.7, -4.2, 5.1), key, 391, 4.4, 3.8),
        ((3.8, -2.61, 1.71), fill, 182, 1.24, 4.72),
        ((1.24, 2.21, 3.45), rim, 421, 3.83, 1.48),
        ((-3.32, 1.03, 0.86), (0.52, 0.81, 1), 142, 0.6, 3.9),
        ((0, -3.22, -1.69), (0.586, 0.807, 1), 53, 3.6, 0.68),
    ):
        soft(centre + V(loc) * s, centre, col, p * s * s * brightness, w * s, h * s)


def save(slug, draft=False):
    destination = root / ("docs/district" if draft else "public/exhibits")
    destination.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(destination / (slug + ".webp"))
    bpy.ops.render.render(write_still=True)
