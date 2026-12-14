"""Beyerdynamic DT 770 Pro headphones for the Uses link. Blender 4.5 Cycles.
blender -b -t 6 -P art/keepsakes.py -- [--draft]
"""

from contextlib import contextmanager
from math import cos, sin, tan, radians, pi, tau
from pathlib import Path
import math
import random
import sys
import bpy
from mathutils import Vector, Matrix

root = Path(__file__).resolve().parents[1]
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
draft = "--draft" in args
output = root / ("docs/keepsakes" if draft else "public/objects")
output.mkdir(exist_ok=True, parents=True)
world = Matrix.Identity(4)
V = Vector


@contextmanager
def local(x=0, y=0, z=0, rx=0, ry=0, rz=0):
    global world
    parent = world
    world = world @ Matrix.Translation((x, y, z))
    for axis, angle in zip("ZYX", (rz, ry, rx)):
        if angle:
            world = world @ Matrix.Rotation(radians(angle), 4, axis)
    yield
    world = parent


def add(data, xyz=(0, 0, 0)):
    obj = bpy.data.objects.new(data.name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world = world @ Matrix.Translation(xyz)
    return obj


def geo(mat, verts, polys, bevel=0, smooth=False):
    data = bpy.data.meshes.new(mat.name)
    data.from_pydata(verts, [], polys)
    data.materials.append(mat)
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(polys))
    obj = add(data)
    if bevel:
        b = obj.modifiers.new("Fillet", "BEVEL")
        b.width = bevel
        b.segments = 6
        b.limit_method = "ANGLE"
        b.angle_limit = 0.36
        b.harden_normals = True
        b.use_clamp_overlap = False
        obj.modifiers.new("Normals", "WEIGHTED_NORMAL").keep_sharp = True
    return obj


def mat(name, color, metal=0, rough=0.37, coat=0, sheen=0, transmit=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    sockets = m.node_tree.nodes["Principled BSDF"].inputs
    sockets["Base Color"].default_value = (*color, 1)
    sockets["Roughness"].default_value = rough
    sockets["Metallic"].default_value = metal
    sockets["Coat Weight"].default_value = coat
    sockets["Coat Roughness"].default_value = 0.21
    sockets["Sheen Weight"].default_value = sheen
    sockets["Transmission Weight"].default_value = transmit
    return m


def grain(m, scale, amount, depth, fleck=None):
    nodes = m.node_tree.nodes
    wire = m.node_tree.links.new
    coords = nodes.new("ShaderNodeTexCoord")
    n = nodes.new("ShaderNodeTexNoise")
    wire(coords.outputs["Object"], n.inputs["Vector"])
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 4
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = amount
    bump.inputs["Distance"].default_value = depth
    wire(n.outputs["Fac"], bump.inputs["Height"])
    shader = nodes["Principled BSDF"].inputs
    wire(bump.outputs[0], shader["Normal"])
    if fleck:
        ramp = nodes.new("ShaderNodeValToRGB")
        a, b = ramp.color_ramp.elements
        a.position, b.position = 0.29, 0.71
        a.color, b.color = (*fleck[0], 1), (*fleck[1], 1)
        wire(n.outputs["Fac"], ramp.inputs["Fac"])
        wire(ramp.outputs[0], shader["Base Color"])
    return m


def round_path(outline):
    # Convex and concave tangent arcs share the same construction.
    result = []
    for i, (x, z, r) in enumerate(outline):
        p = V((x, z))
        if not r:
            result.append(tuple(p))
            continue
        a = (V(outline[i - 1][:2]) - p).normalized()
        b = (V(outline[(i + 1) % len(outline)][:2]) - p).normalized()
        half = math.acos(min(1, max(-1, a.dot(b)))) / 2
        origin = p + (a + b).normalized() * r / sin(half)
        u = p + a * r / tan(half) - origin
        v = p + b * r / tan(half) - origin
        theta = math.atan2(u.x * v.y - v.x * u.y, u.dot(v))
        for j in range(17):
            t = theta * j / 16
            result.append(
                (
                    origin.x + u.x * cos(t) - u.y * sin(t),
                    origin.y + u.x * sin(t) + u.y * cos(t),
                )
            )
    return result


def sheet(path, y, thick, mat, bevel=0):
    n = len(path)
    verts = [(x, yy, z) for yy in (y - thick / 2, y + thick / 2) for x, z in path]
    polys = [list(range(n)), list(reversed(range(n, n * 2)))]
    for i in range(n):
        j = (i + 1) % n
        polys.append((i, i + n, j + n, j))
    return geo(mat, verts, polys, bevel)


def panel(x, y, z, w, d, h, r, m, b=0):
    outline = [
        (x + w * dx / 2, z + h * dz / 2, r)
        for dx, dz in ((1, 1), (-1, 1), (-1, -1), (1, -1))
    ]
    return sheet(round_path(outline), y, d, m, b)


def revolved(x, z, profile, m, segments=100):
    # The spindle runs along +Y. Traverse the outer surface towards +Y.
    verts = [
        (x + r * cos(tau * j / segments), y, z + r * sin(tau * j / segments))
        for r, y in profile
        for j in range(segments)
    ]
    polys = []
    for i in range(len(profile) - 1):
        for j in range(segments):
            a = i * segments + j
            b = i * segments + (j + 1) % segments
            polys.append((a, a + segments, b + segments, b))
    return geo(m, verts, polys, smooth=True)


def stud(x, y, z, r, d, m, b=0.001, n=48):
    b = min(r * 0.46, d * 0.42, b)
    lo, hi = y - d / 2, y + d / 2
    pts = [(0.0001, lo), (r - b, lo)]
    pts.extend(
        (r - b + b * cos(t * pi / 10), lo + b + b * sin(t * pi / 10))
        for t in range(-4, 1)
    )
    pts.extend(
        (r - b + b * cos(t * pi / 10), hi - b + b * sin(t * pi / 10)) for t in range(6)
    )
    pts.append((0.0001, hi))
    revolved(x, z, pts, m, n)


def stroke(points, thickness, m, loop=False, curved=True):
    data = bpy.data.curves.new(m.name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = thickness
    data.bevel_resolution = 4
    data.resolution_u = 14
    data.use_fill_caps = True
    data.materials.append(m)
    path = data.splines.new("BEZIER" if curved else "POLY")
    if curved:
        path.bezier_points.add(len(points) - 1)
        for p, co in zip(path.bezier_points, points):
            p.co = co
            p.handle_left_type = p.handle_right_type = "AUTO"
    else:
        path.points.add(len(points) - 1)
        for p, co in zip(path.points, points):
            p.co = (*co, 1)
    path.use_cyclic_u = loop
    return add(data)


def lettering(x, y, z, s, h, m, font="ARIALNB.TTF", spacing=1, raise_by=0.001):
    data = bpy.data.curves.new(s, "FONT")
    path = Path("C:/Windows/Fonts") / font
    if path.exists():
        data.font = bpy.data.fonts.load(str(path), check_existing=True)
    data.align_x = data.align_y = "CENTER"
    data.size = h
    data.body = s
    data.space_character = spacing
    data.extrude = raise_by
    data.bevel_depth = raise_by * 0.35
    data.materials.append(m)
    with local(x, y, z, rx=90):
        add(data)


def illuminate(xyz, aim, power, color, size, height=None):
    light = bpy.data.lights.new("Softbox", "AREA")
    light.energy = power
    light.color = color
    light.shape = "RECTANGLE"
    light.size = size
    light.size_y = height or size
    o = add(light, xyz)
    o.rotation_euler = (V(aim) - V(xyz)).to_track_quat("-Z", "Y").to_euler()


def photograph(azimuth, tilt, roll=0):
    camera = add(bpy.data.cameras.new("Studio"))
    bpy.context.scene.camera = camera
    az, el = radians(azimuth), radians(tilt)
    direction = V((sin(az) * cos(el), -cos(az) * cos(el), sin(el)))
    basis = (-direction).to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(
        radians(roll), 3, "Z"
    )
    camera.rotation_euler = basis.to_euler()
    camera.data.type = "ORTHO"
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    lo = V((99, 99))
    hi = V((-99, -99))
    for ob in bpy.context.scene.objects:
        if ob.type not in ("MESH", "FONT", "CURVE"):
            continue
        ev = ob.evaluated_get(deps)
        transform = basis.transposed().to_4x4() @ ev.matrix_world
        mesh = ev.to_mesh()
        for v in mesh.vertices:
            p = transform @ v.co
            lo.x = min(lo.x, p.x)
            lo.y = min(lo.y, p.y)
            hi.x = max(hi.x, p.x)
            hi.y = max(hi.y, p.y)
        ev.to_mesh_clear()
    center = (lo + hi) * 0.5
    camera.location = basis @ V((center.x, center.y, 24))
    camera.data.ortho_scale = max(hi - lo) * 1.047


def uses():
    polymer = grain(mat("ABS", (0.021, 0.025, 0.03), rough=0.39), 103, 0.31, 0.012)
    graphite = grain(
        mat("Anthracite", (0.049, 0.053, 0.061), 0.12, 0.442),
        102,
        0.38,
        0.023,
        ((0.029, 0.033, 0.036), (0.073, 0.081, 0.083)),
    )
    fabric = grain(
        mat("Sound mesh", (0.006, 0.009, 0.009), rough=0.67, sheen=0.16),
        107,
        0.48,
        0.015,
    )
    velour = grain(
        mat("Velours", (0.412, 0.44, 0.47), rough=0.76, sheen=0.72),
        149,
        0.49,
        0.032,
        ((0.062, 0.07, 0.07), (0.494, 0.527, 0.545)),
    )
    leather = grain(
        mat("Head pad", (0.018, 0.021, 0.023), rough=0.42, sheen=0.133),
        108,
        0.46,
        0.014,
        ((0.009, 0.013, 0.013), (0.039, 0.042, 0.044)),
    )
    black = mat("Grommet", (0.009, 0.013, 0.012), rough=0.45)
    flex = grain(
        mat("Power lead", (0.015, 0.021, 0.023), rough=0.343), 109, 0.185, 0.002
    )
    thread = mat("Cotton piping", (0.141, 0.15, 0.152), rough=0.55, sheen=0.08)
    steel = grain(
        mat("Powder coated steel", (0.056, 0.063, 0.071), 0.766, 0.317),
        104,
        0.123,
        0.002,
    )
    nickel = mat("Nickel", (0.245, 0.251, 0.26), 0.84, 0.243)
    ink = mat("Silk screen", (0.902, 0.883, 0.875), 0.183, 0.45)
    jade = mat("Enamel", (0.036, 0.636, 0.463), 0.34, 0.275, 0.26)

    def earpad():
        profile = [
            (0.634, 0.054),
            (0.673, 0.073),
            (0.69, 0.108),
            (0.685, 0.144),
            (0.683, 0.162),
            (0.676, 0.174),
            (0.662, 0.18),
            (0.668, 0.188),
            (0.691, 0.197),
            (0.704, 0.227),
            (0.706, 0.257),
            (0.702, 0.311),
            (0.69, 0.356),
            (0.661, 0.395),
            (0.621, 0.424),
            (0.569, 0.438),
            (0.533, 0.441),
            (0.49, 0.437),
            (0.439, 0.42),
            (0.398, 0.393),
            (0.374, 0.361),
            (0.363, 0.321),
            (0.359, 0.254),
            (0.363, 0.201),
            (0.375, 0.142),
            (0.411, 0.094),
            (0.435, 0.054),
        ]
        # Irregularly compressed suede, subtly puckered at each gathering seam.
        n = 288
        verts = []
        for i, (r, y) in enumerate(profile):
            for j in range(n):
                t = tau * j / n
                k = (
                    0.58 * sin(18 * t)
                    + 0.21 * cos(27 * t)
                    + 0.155 * cos(46 * t + 1.23)
                    + 0.09 * sin(61 * t)
                )
                g = 0.004 * k - 0.012 * (0.5 + 0.5 * cos(31 * t + k * 2)) ** 8
                a = r + g * (0.45 + 0.53 * cos(i * 0.22))
                b = y + g * (0.38 + 0.43 * sin(i * 0.27))
                verts.append((a * cos(t), b, a * sin(t)))
        faces = [
            (i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n)
            for i in range(len(profile) - 1)
            for j in range(n)
        ]
        obj = geo(velour, verts, faces, smooth=True)
        obj.modifiers.new("Soft foam", "SUBSURF").render_levels = 1
        for radius, y, t, m in (
            (0.683, 0.165, 0.006, thread),
            (0.681, 0.175, 0.006, black),
            (0.684, 0.191, 0.009, velour),
            (0.37, 0.191, 0.005, thread),
        ):
            stroke(
                [
                    (radius * cos(tau * j / 96), y, radius * sin(tau * j / 96))
                    for j in range(96)
                ],
                t,
                m,
                True,
                False,
            )
        stud(0, 0.099, 0, 0.481, 0.062, fabric, 0.021, 128)
        # Combed silver pile. Strands follow the cushion surface and soften the silhouette.
        pile = []
        faces = []
        for _ in range(42000):
            i = random.randint(7, 23)
            j = random.randrange(n)
            a, b, c, d = (
                i * n + j,
                (i + 1) * n + j,
                (i + 1) * n + (j + 1) % n,
                i * n + (j + 1) % n,
            )
            low, high = V(verts[a]), V(verts[c])
            u, v = random.random(), random.random()
            p = low.lerp(V(verts[d]), u).lerp(V(verts[b]).lerp(high, u), v)
            normal = (V(verts[b]) - low).cross(V(verts[d]) - low).normalized()
            skew = V(tuple(random.uniform(-1, 1) for _ in range(3)))
            k = len(pile)
            pile.extend(
                (
                    p + skew * 0.002,
                    p - skew * 0.002,
                    p + normal * random.uniform(0.003, 0.011) + skew * 0.005,
                )
            )
            faces.append((k, k + 1, k + 2))
        geo(mat("Fibres", (0.291, 0.307, 0.318), rough=0.68, sheen=0.43), pile, faces)

    def housing():
        # Ring lock, pad seat and the slate coloured injection-moulded outer housing.
        stud(0, 0.061, 0, 0.691, 0.056, polymer, 0.019, 144)
        stud(0, 0.029, 0, 0.689, 0.022, jade, 0.007, 144)
        stud(0, -0.013, 0, 0.694, 0.068, black, 0.014, 144)
        stud(0, -0.052, 0, 0.679, 0.02, nickel, 0.006, 144)
        revolved(
            0,
            0,
            [
                (0.0001, -0.371),
                (0.478, -0.371),
                (0.491, -0.375),
                (0.511, -0.382),
                (0.529, -0.382),
                (0.542, -0.376),
                (0.55, -0.361),
                (0.555, -0.333),
                (0.559, -0.314),
                (0.582, -0.309),
                (0.607, -0.298),
                (0.622, -0.281),
                (0.628, -0.259),
                (0.646, -0.083),
                (0.649, -0.071),
                (0.663, -0.066),
                (0.665, -0.06),
                (0.665, -0.031),
                (0.0001, -0.031),
            ],
            graphite,
            180,
        )
        stud(0, -0.37, 0, 0.492, 0.014, polymer, 0.006, 144)
        stud(0, -0.376, 0, 0.48, 0.014, graphite, 0.006, 144)
        # Three horizontal raised ribs across the badge.
        for z in (-0.123, -0.141, 0.106):
            panel(0, -0.387, z, 0.895, 0.014, 0.014, 0.006, steel, 0.003)
        lettering(0, -0.388, 0.023, "DT 770 PRO", 0.157, ink, spacing=1.08)
        lettering(0, -0.386, -0.222, "beyerdynamic", 0.087, ink, font="arialbd.ttf")
        for i in range(3):
            panel(
                -0.067 + i * 0.069,
                -0.386,
                0.261,
                0.049,
                0.008,
                0.019,
                0.008,
                jade,
                0.002,
            )
        for i in range(70):
            with local(ry=-i * 360 / 70):
                panel(0.626, -0.166, 0, 0.032, 0.144, 0.012, 0.005, polymer, 0.003)

    def yoke(sign):
        # The steel yoke and hinge screws sit on the earcup centreline.
        profile = [
            (0.085, 0.97, 0.018),
            (-0.085, 0.97, 0.018),
            (-0.085, 0.838, 0.08),
            (-0.484, 0.684, 0.404),
            (-0.717, 0.368, 0.43),
            (-0.72, -0.038, 0.052),
            (-0.624, -0.056, 0.032),
            (-0.615, 0.33, 0.26),
            (-0.41, 0.607, 0.294),
            (0, 0.736, 0.126),
            (0.41, 0.607, 0.294),
            (0.615, 0.33, 0.26),
            (0.624, -0.056, 0.032),
            (0.72, -0.038, 0.052),
            (0.717, 0.368, 0.43),
            (0.484, 0.684, 0.404),
            (0.085, 0.838, 0.08),
        ]
        path = round_path(profile)
        sheet(path, -0.181, 0.037, steel, 0.012)
        for side in (-1, 1):
            with local(x=0.654 * side, y=-0.181, rz=90 * side):
                stud(0, 0, 0, 0.094, 0.127, polymer, 0.022)
                stud(0, -0.059, 0, 0.081, 0.028, steel, 0.009)
                stud(0, -0.075, 0, 0.048, 0.011, nickel, 0.004)
                with local(ry=38):
                    for tilt in (0, 90):
                        with local(ry=tilt):
                            panel(0, -0.081, 0, 0.061, 0.003, 0.012, 0.004, black)
        panel(0, -0.178, 1.036, 0.327, 0.16, 0.34, 0.06, polymer, 0.033)
        panel(0, -0.263, 1.052, 0.286, 0.046, 0.289, 0.047, graphite, 0.017)
        panel(0, -0.287, 0.952, 0.204, 0.007, 0.024, 0.011, jade, 0.003)
        lettering(0, -0.29, 1.032, "R" if sign > 0 else "L", 0.119, ink)
        for x in (-0.083, 0.083):
            stud(x, -0.29, 1.143, 0.024, 0.018, nickel, 0.005)
            stud(x, -0.301, 1.143, 0.011, 0.008, black, 0.002, 6)
        stroke(
            [
                (0.184 * sign, -0.053, 0.578),
                (0.255 * sign, -0.072, 0.69),
                (0.368 * sign, -0.17, 0.82),
                (0.357 * sign, -0.205, 1.083),
                (0.197 * sign, -0.212, 1.184),
                (0.039 * sign, -0.178, 1.193),
            ],
            0.022,
            flex,
        )
        with local(x=0.2 * sign, y=-0.054, z=0.627, ry=18 * sign, rx=90):
            stud(0, 0, 0, 0.046, 0.118, polymer, 0.01)

    def crown():
        # Nested steel spring and detachable leather head pad.
        def pos(t, w, r):
            return ((1.142 + r) * sin(t), w, 1.563 + (1.357 + r) * cos(t))

        def sweep(path, span, m, count=168, cap=True):
            pts = []
            for j in range(count + 1):
                t = (j / count - 0.5) * span
                pts.extend(pos(t, w, r) for w, r in path)
            n = len(path)
            faces = []
            for j in range(count):
                for i in range(n):
                    a = j * n + i
                    b = j * n + (i + 1) % n
                    faces.append((a, b, b + n, a + n))
            if cap:
                faces.extend(
                    (list(reversed(range(n))), list(range(n * count, n * (count + 1))))
                )
            return geo(m, pts, faces, smooth=True)

        def section(w, d, r):
            return round_path([(w, d, r), (-w, d, r), (-w, -d, r), (w, -d, r)])

        sweep(section(0.081, 0.022, 0.011), 3.015, steel)
        sweep(section(0.163, 0.029, 0.012), 2.52, polymer)
        pad = round_path(
            [
                (0.247, 0.065, 0.044),
                (0.191, 0.106, 0.056),
                (-0.185, 0.106, 0.053),
                (-0.254, 0.064, 0.068),
                (-0.244, -0.09, 0.06),
                (-0.14, -0.181, 0.103),
                (0.149, -0.181, 0.102),
                (0.244, -0.084, 0.07),
            ]
        )
        band = sweep(pad, 2.265, leather)
        fillet = band.modifiers.new("Round pad ends", "BEVEL")
        fillet.width = 0.051
        fillet.use_clamp_overlap = False
        fillet.segments = 7
        fillet.limit_method = "ANGLE"
        fillet.angle_limit = 0.64
        sweep(
            [(w + 0.01, r + 0.101) for w, r in section(0.126, 0.018, 0.012)],
            2.224,
            leather,
        )
        for side in (-1, 1):
            for w, r, d, m in (
                (0.224, 0.073, 0.011, leather),
                (0.128, 0.118, 0.007, black),
                (0.008, -0.179, 0.005, thread),
            ):
                stroke(
                    [pos((j / 112 - 0.5) * 2.21, w * side, r) for j in range(113)],
                    d,
                    m,
                    False,
                    False,
                )
            for i in range(92):
                t = (i / 92 - 0.5) * 2.18
                stroke(
                    [pos(t, 0.207 * side, 0.096), pos(t + 0.012, 0.207 * side, 0.096)],
                    0.0035,
                    thread,
                    False,
                    False,
                )
        for i in (-0.965, -0.34, 0.34, 0.965):
            with local(*pos(i, 0.01, 0.123), ry=math.degrees(i), rx=90):
                stud(0, 0, 0, 0.076, 0.022, polymer, 0.008)
                stud(0, 0.011, 0, 0.062, 0.013, steel, 0.006)

    for sign in (-1, 1):
        with local(sign * 0.802, 0, 0.91, rz=90 * sign, rx=9):
            earpad()
            housing()
            yoke(sign)
            if sign < 0:
                with local(0.112, -0.1, -0.676, rx=90):
                    stud(0, 0, 0, 0.069, 0.154, polymer, 0.015)
                    for i in range(5):
                        stud(
                            0,
                            -0.079 - i * 0.017,
                            0,
                            0.053 - 0.004 * i,
                            0.013,
                            black,
                            0.003,
                        )
    crown()
    stroke(
        [
            (-0.77, -0.112, 0.163),
            (-0.738, -0.118, 0.086),
            (-0.546, -0.14, 0.051),
            (-0.153, -0.201, 0.087),
            (-0.122, 0.193, 0.111),
            (-0.739, 0.336, 0.258),
            (-0.859, 0.403, 0.661),
        ],
        0.029,
        flex,
    )
    illuminate((-3, -3.3, 5.24), (0, 0, 1.5), 389, (1, 0.928, 0.819), 3.67)
    illuminate((3.5, -1.7, 3.8), (0, 0, 1.5), 153, (0.987, 0.945, 0.906), 1.31, 4.2)
    illuminate((2.3, 2.7, 4.2), (0, 0, 1.4), 441, (0.39, 0.99, 0.822), 2.29)
    illuminate((-3, 0.3, 2.5), (0, 0, 1), 214, (0.897, 0.974, 1), 0.72, 4.32)
    illuminate((0.2, -2.8, -1.3), (0, 0, 1.13), 64, (0.58, 0.78, 1), 3, 0.49)
    photograph(47, 11, -11)


def render():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(1977)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "OPTIX"
        if dev.use:
            scene.cycles.device = "GPU"
    scene.cycles.samples = 14 if draft else 140
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 10
    scene.cycles.sample_clamp_indirect = 7
    scene.render.resolution_x = scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    fmt = scene.render.image_settings
    fmt.file_format = "PNG" if draft else "WEBP"
    fmt.color_mode = "RGBA"
    fmt.quality = 99
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Reflection")
    scene.world.color = (0.146, 0.177, 0.177)
    uses()
    scene.render.filepath = str(output / ("uses" + (".png" if draft else ".webp")))
    bpy.ops.render.render(write_still=True)


render()
