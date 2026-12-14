"""The canal café, its windows and the upper room.

Call create() from the city generator. To check the window crop in isolation
run blender -b --factory-startup -t 5 -P art/corner.py -- 2560 32
"""

import bpy
from math import ceil, cos, pi, sin, tau
from mathutils import Vector
from pathlib import Path
from random import Random
import sys


ROOT = Path(__file__).resolve().parents[1]


def _surface(name, rgb, rough=0.4, metal=0, glow=0, grain=0, bump=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    p = tree.nodes.get("Principled BSDF").inputs
    p["Roughness"].default_value = rough
    p["Metallic"].default_value = metal
    p["Base Color"].default_value = (*rgb, 1)
    if glow:
        p["Emission Color"].default_value = (*rgb, 1)
        p["Emission Strength"].default_value = glow
        if glow < 3:
            m.cycles.emission_sampling = "NONE"
    if grain:
        # All parts are batched at the world origin, keeping aggregate and grime
        # continuous across the joints in the façade.
        n = tree.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = grain
        n.inputs["Detail"].default_value = 5
        n.inputs["Roughness"].default_value = 0.72
        tree.links.new(
            tree.nodes.new("ShaderNodeTexCoord").outputs["Object"], n.inputs[0]
        )
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        for item, k, v in zip(ramp.color_ramp.elements, (0.32, 1.27), (0.22, 0.75)):
            item.color = (*(c * k for c in rgb), 1)
            item.position = v
        tree.links.new(n.outputs["Fac"], ramp.inputs[0])
        tree.links.new(ramp.outputs[0], p["Base Color"])
        if bump:
            normal = tree.nodes.new("ShaderNodeBump")
            normal.inputs["Distance"].default_value = bump
            normal.inputs["Strength"].default_value = 0.54
            tree.links.new(n.outputs["Fac"], normal.inputs["Height"])
            tree.links.new(normal.outputs[0], p["Normal"])
    return m


def _windows():
    m = _surface("Old café glazing", (0.81, 0.938, 1), 0.108, 1, grain=0.9, bump=0.01)
    tree = m.node_tree
    n = tree.nodes.new
    link = tree.links.new
    pane = n("ShaderNodeBsdfTransparent")
    pane.inputs[0].default_value = (0.861, 0.924, 0.98, 1)
    mix = n("ShaderNodeMixShader")
    fresnel = n("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.62
    # Keep the bright rectangular bounce from the railway out of the
    # portrait. Soften reflections over the eye line on the curved pane.
    falloff = n("ShaderNodeVectorMath")
    falloff.operation = "DISTANCE"
    falloff.inputs[1].default_value = (11.12, 23.51, 11.89)
    link(n("ShaderNodeNewGeometry").outputs["Position"], falloff.inputs[0])
    clear = n("ShaderNodeMapRange")
    clear.interpolation_type = "SMOOTHSTEP"
    clear.inputs["From Min"].default_value = 0.857
    clear.inputs["From Max"].default_value = 1.625
    clear.inputs["To Min"].default_value = 0.024
    link(falloff.outputs["Value"], clear.inputs["Value"])
    strength = n("ShaderNodeMath")
    strength.operation = "MULTIPLY"
    link(fresnel.outputs[0], strength.inputs[0])
    link(clear.outputs[0], strength.inputs[1])
    link(strength.outputs[0], mix.inputs[0])
    link(pane.outputs[0], mix.inputs[1])
    # A thin sheet avoids doubling every reflection on two parallel surfaces.
    coat = tree.nodes.get("Principled BSDF")
    link(coat.outputs[0], mix.inputs[2])
    link(mix.outputs[0], tree.nodes.get("Material Output").inputs[0])
    return m


def _clay(color):
    """Wet courses with a second, vertical pattern of rain below the sills."""
    m = _surface("Fired clay", color, 0.34, grain=4, bump=0.019)
    tree = m.node_tree
    n = tree.nodes.new
    link = tree.links.new
    p = tree.nodes.get("Principled BSDF").inputs
    scale = n("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (2.51, 2.51, 0.36)
    link(tree.nodes.get("Texture Coordinate").outputs["Object"], scale.inputs[0])
    wet = n("ShaderNodeTexNoise")
    wet.inputs["Scale"].default_value = 1.53
    wet.inputs["Detail"].default_value = 6
    wet.inputs["Roughness"].default_value = 0.71
    link(scale.outputs[0], wet.inputs["Vector"])
    coverage = n("ShaderNodeMapRange")
    coverage.interpolation_type = "SMOOTHSTEP"
    coverage.inputs["From Min"].default_value = 0.341
    coverage.inputs["From Max"].default_value = 0.674
    link(wet.outputs["Fac"], coverage.inputs[0])
    tint = n("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[2].default_value = (0.532, 0.578, 0.597, 1)
    link(coverage.outputs[0], tint.inputs[0])
    link(p["Base Color"].links[0].from_socket, tint.inputs[1])
    link(tint.outputs[0], p["Base Color"])
    coat = n("ShaderNodeMapRange")
    coat.inputs["To Min"].default_value = 0.496
    coat.inputs["To Max"].default_value = 0.236
    link(coverage.outputs[0], coat.inputs[0])
    link(coat.outputs[0], p["Roughness"])
    return m


def _reader(put):
    """Seat the portrait at the table, with a little light from the actual room.

    Anchor the transparent artwork at the elbow. Orient the image toward
    the camera so the face stays in proportion in the corner.
    """
    m = bpy.data.materials.new("Sara by the glass")
    m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    tree = m.node_tree
    n = tree.nodes.new
    link = tree.links.new
    portrait = n("ShaderNodeTexImage")
    portrait.image = bpy.data.images.load(
        str(ROOT / "art" / "sara.webp"), check_existing=True
    )
    principal = tree.nodes.get("Principled BSDF")
    principal.inputs["Roughness"].default_value = 1
    principal.inputs["Specular IOR Level"].default_value = 0
    principal.inputs["Emission Strength"].default_value = 0.87
    tint = n("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1
    tint.inputs[2].default_value = (0.32, 0.24, 0.19, 1)
    link(portrait.outputs[0], tint.inputs[1])
    link(tint.outputs[0], principal.inputs["Base Color"])
    link(portrait.outputs[0], principal.inputs["Emission Color"])
    mix = n("ShaderNodeMixShader")
    link(portrait.outputs[1], mix.inputs[0])
    link(n("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    link(principal.outputs[0], mix.inputs[2])
    link(mix.outputs[0], tree.nodes.get("Material Output").inputs[0])
    # Register the inside of the folded sleeve against the tabletop.
    elbow = Vector((11.86, 25.30, 10.636))
    # The drawing is already in perspective. Keep its plane parallel to the sensor.
    right = Vector((1, 0, 0))
    height = 2.56
    width = height * portrait.image.size[0] / portrait.image.size[1]
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    pts = [
        elbow + (u - 0.304) * width * right + Vector((0, 0, (v - 0.123) * height))
        for u, v in uv
    ]
    geo = bpy.data.meshes.new("Window seat")
    geo.from_pydata(pts, [], [(0, 1, 2, 3)])
    layer = geo.uv_layers.new()
    for data, coord in zip(layer.data, uv):
        data.uv = coord
    geo.materials.append(m)
    put("Window seat", geo)


class _Batch:
    """Keep thousands of small architectural pieces in a handful of meshes."""

    def __init__(self):
        self.points, self.faces, self.indices, self.smooth = [], [], [], []
        self.slots = {}

    def add(self, mat, points, faces, smooth=False):
        i = len(self.points)
        self.points.extend(points)
        slot = self.slots.setdefault(mat, len(self.slots))
        for f in faces:
            self.faces.append(tuple(i + j for j in f))
            self.indices.append(slot)
            self.smooth.append(smooth)

    def flush(self, put, name, bevel=0):
        if not self.faces:
            return
        geo = bpy.data.meshes.new(name)
        geo.from_pydata(self.points, [], self.faces)
        for mat in self.slots:
            geo.materials.append(mat)
        geo.polygons.foreach_set("material_index", self.indices)
        geo.polygons.foreach_set("use_smooth", self.smooth)
        geo.update()
        obj = put(name, geo)
        if bevel:
            b = obj.modifiers.new("Soft edges", "BEVEL")
            b.width = bevel
            b.segments = 2 if bevel > 0.006 else 1
            b.harden_normals = True
            b.use_clamp_overlap = False

    def box(self, mat, x, y, z, w, d, h, angle=0):
        a = cos(angle) * w / 2
        b = sin(angle) * w / 2
        c = -sin(angle) * d / 2
        e = cos(angle) * d / 2
        self.add(
            mat,
            [
                (x + a * i + c * j, y + b * i + e * j, z + k * h / 2)
                for k in (-1, 1)
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ],
            [
                (0, 3, 2, 1),
                (4, 5, 6, 7),
                (0, 1, 5, 4),
                (1, 2, 6, 5),
                (2, 3, 7, 6),
                (3, 0, 4, 7),
            ],
        )

    def lathe(self, mat, x, y, z, profile, n=20, sy=1):
        pts = [
            (x + r * cos(i * tau / n), y + r * sy * sin(i * tau / n), z + h)
            for r, h in profile
            for i in range(n)
        ]
        faces = [
            (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
            for j in range(len(profile) - 1)
            for i in range(n)
        ]
        self.add(mat, pts, faces, True)

    def bar(self, mat, start, end, r, n=8):
        a, b = Vector(start), Vector(end)
        axis = (b - a).normalized()
        u = axis.orthogonal().normalized() * r
        v = axis.cross(u)
        rim = [u * cos(i * tau / n) + v * sin(i * tau / n) for i in range(n)]
        pts = [tuple(p + q) for p in (a, b) for q in rim]
        self.add(
            mat, pts, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], True
        )
        self.add(mat, pts, [tuple(reversed(range(n))), tuple(range(n, 2 * n))])

    def path(self, mat, points, r, n=8):
        for a, b in zip(points, points[1:]):
            self.bar(mat, a, b, r, n)


# Coordinates on the wall. Distance s starts at the back, follows a circular
# quadrant and ends on the front. Offset d points out towards the rain.
STRAIGHT, R = 3.9, 2.5
FRONT = STRAIGHT + R * pi / 2
END = FRONT + 7.45


def _wall(s, d, z):
    theta = min(pi / 2, max(0, (s - STRAIGHT) / R))
    return (
        11.85 - (R + d) * cos(theta) + max(0, s - FRONT),
        25.9 - (R + d) * sin(theta) + max(0, STRAIGHT - s),
        z,
    )


def _band(g, mat, z, height, d, depth, start=0, end=END):
    # A continuous radial cross section makes true curved cornices, piers and
    # coping stones. Recessed mortar is another, slightly smaller band.
    steps = max(1, ceil((end - start) / 0.155))
    pts, faces = [], []
    for i in range(steps + 1):
        s = start + (end - start) * i / steps
        pts.extend(
            _wall(s, d + k * depth / 2, z + j * height / 2)
            for k, j in ((1, -1), (-1, -1), (-1, 1), (1, 1))
        )
        if i:
            a = (i - 1) * 4
            for j in range(4):
                b = (j + 1) % 4
                faces.append((a + j, a + b, a + b + 4, a + j + 4))
    k = len(pts) - 4
    faces.extend([(3, 2, 1, 0), (k, k + 1, k + 2, k + 3)])
    g.add(mat, pts, faces)


def create():
    random = Random(32997)
    rand, pick = random.uniform, random.choice
    collection = bpy.context.collection

    def put(name, data):
        o = bpy.data.objects.new(name, data)
        collection.objects.link(o)
        return o

    def light(loc, energy, color=(1, 0.5, 0.2), size=0.35, target=None):
        data = bpy.data.lights.new("Café lamp", "AREA" if target else "POINT")
        data.color = color
        data.energy = energy
        lamp = put("Café lamp", data)
        lamp.location = loc
        if target:
            data.shape = "DISK"
            data.size = size
            lamp.rotation_euler = (
                (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
            )
        else:
            data.shadow_soft_size = size
        return lamp

    steel = _surface(
        "Painted steel", (0.027, 0.041, 0.053), 0.22, 0.68, grain=8, bump=0.003
    )
    iron = _surface("Blued iron", (0.025, 0.035, 0.04), 0.28, 0.45)
    zinc = _surface("Wet zinc", (0.164, 0.212, 0.243), 0.21, 0.72, grain=3, bump=0.003)
    copper = _surface(
        "Antique brass", (0.515, 0.278, 0.084), 0.25, 0.75, grain=2, bump=0.002
    )
    tile = _surface(
        "Rain darkened granite", (0.15, 0.19, 0.21), 0.23, grain=1, bump=0.01
    )
    grout = _surface("Raked mortar", (0.061, 0.063, 0.067), 0.66, grain=2, bump=0.011)
    bricks = [
        _clay((v, v * rand(0.31, 0.49), v * 0.228))
        for v in (0.135, 0.182, 0.225, 0.284, 0.308)
    ]
    wood = _surface("Smoked oak", (0.21, 0.08, 0.036), 0.35, grain=2, bump=0.006)
    golden = _surface("Waxed cherry", (0.42, 0.19, 0.072), 0.29, grain=5, bump=0.002)
    plaster = _surface(
        "Sandstone plaster", (0.61, 0.438, 0.285), 0.72, grain=1, bump=0.009
    )
    cream = _surface("Bone china", (0.89, 0.831, 0.705), 0.22)
    warm = _surface("Amber bulbs", (1, 0.474, 0.13), 0.4, 0, 9.0)
    pearl = _surface("Milk glass", (1, 0.612, 0.277), 0.35, 0, 24.0)
    pane = _windows()
    dark = _surface("Shadowed rooms", (0.022, 0.034, 0.041), 0.45)
    lit = _surface(
        "Light behind blinds", (0.96, 0.535, 0.213), 0.38, 0, 1.1, grain=1.27
    )
    flat = _Batch()
    frame = _Batch()
    clay = _Batch()
    small = _Batch()
    lathe, bar, box = flat.lathe, flat.bar, frame.box

    # Ground floor, ironstone plinth and the brick floor below the reading room.
    # The window recesses open onto louvred blinds with a second interior behind.
    openings = [
        (0.56, 1.88),
        (2.43, 3.7),
        (5.02, 6.53),
        (8.25, 9.81),
        (10.45, 12.02),
        (12.68, 14.28),
    ]
    for low, high in ((0.95, 9.99), (14.84, 18.15)):
        bands = round((high - low) / 0.144)
        dz = (high - low) / bands
        for j in range(bands):
            z = low + (j + 0.5) * dz
            cuts = openings if ((2.3 < z < 4.55) or (6.36 < z < 8.68)) else []
            cursor = 0
            for first, last in cuts + [(END, END)]:
                _band(flat, grout, z, dz, -0.187, 0.306, cursor, first)
                s = cursor
                while s < first - 0.01:
                    w = min(first - s, 0.172 if s == cursor and j % 2 else 0.346)
                    if first - s - w < 0.11:
                        w = first - s
                    _band(
                        clay,
                        pick(bricks),
                        z,
                        dz - 0.012,
                        -0.052 + rand(-0.006, 0.006),
                        0.111,
                        s + 0.006,
                        s + w - 0.006,
                    )
                    s += w
                cursor = last
    for floor in (2.31, 6.35):
        for i, (start, end) in enumerate(openings):
            middle = (start + end) / 2
            is_lit = i in ((0, 2, 4) if floor < 4 else (1, 3, 4))
            _band(
                flat,
                lit if is_lit else dark,
                floor + 1.14,
                2.38,
                -0.34,
                0.06,
                start,
                end,
            )
            _band(
                frame, tile, floor - 0.07, 0.16, -0.023, 0.406, start - 0.18, end + 0.18
            )
            _band(
                frame, tile, floor + 2.38, 0.24, -0.045, 0.27, start - 0.13, end + 0.13
            )
            for s in (start, middle, end):
                _band(
                    frame, steel, floor + 1.15, 2.34, -0.085, 0.147, s - 0.05, s + 0.05
                )
            for z in (0.04, 1.48, 2.23):
                _band(frame, steel, floor + z, 0.074, -0.075, 0.137, start, end)
            blind_height = random.randint(8, 24)
            for k in range(blind_height):
                _band(
                    flat,
                    wood if is_lit else steel,
                    floor + 2.2 - k * 0.087,
                    0.069,
                    -0.205,
                    0.064,
                    start,
                    end,
                )
            for s in (start + 0.171, end - 0.171):
                bar(
                    wood,
                    _wall(s, -0.17, floor + 2.21),
                    _wall(s, -0.17, floor + 2.2 - blind_height * 0.087),
                    0.009,
                )
            string = _wall(end - 0.197, -0.177, floor + 0.79)
            bar(dark, string, _wall(end - 0.197, -0.177, floor + 1.95), 0.006)
            bar(wood, string, _wall(end - 0.197, -0.177, floor + 0.705), 0.019)
            for s in (start + 0.37, end - 0.45):
                x, y, _ = _wall(s, -0.22, 0)
                if s > middle:
                    lathe(
                        steel,
                        x,
                        y,
                        floor,
                        [
                            (0.131, 0),
                            (0.149, 0.318),
                            (0.11, 0.385),
                            (0.042, 0.41),
                            (0.042, 0.529),
                            (0, 0.53),
                        ],
                        16,
                        0.5,
                    )
                    for j in range(3):
                        tip = _wall(
                            s + 0.162 * (j - 1), -0.223, floor + 0.75 + 0.123 * j
                        )
                        bar(wood, (x, y, floor + 0.5), tip, 0.01)
                        lathe(
                            wood,
                            *tip,
                            [(0.001, -0.041), (0.052, 0), (0.063, 0.098), (0, 0.125)],
                            9,
                        )
                    continue
                lathe(
                    wood,
                    x,
                    y,
                    floor,
                    [
                        (0.131, 0),
                        (0.173, 0.22),
                        (0.183, 0.227),
                        (0.183, 0.264),
                        (0, 0.264),
                    ],
                    12,
                    0.52,
                )
                for k in range(12):
                    h = rand(0.314, 0.81)
                    spread = rand(-0.219, 0.219)
                    leaf = _wall(s + spread, -0.21, floor + h)
                    bar(iron, (x, y, floor + 0.21), leaf, 0.009)
                    lathe(
                        iron,
                        *leaf,
                        [
                            (0.002, -0.12),
                            (0.037, -0.04),
                            (0.041, 0.016),
                            (0.004, 0.127),
                        ],
                        7,
                        0.3,
                    )
            _band(flat, pane, floor + 1.14, 2.32, -0.126, 0.008, start, end)
    for mat, z, h, d, depth in (
        (tile, 0.36, 1.26, 0.025, 0.5),
        (zinc, 0.985, 0.12, 0.08, 0.43),
        (steel, 5.32, 0.21, 0.021, 0.22),
        (zinc, 5.453, 0.062, 0.06, 0.28),
        (steel, 9.97, 0.17, 0.05, 0.28),
        (tile, 10.12, 0.21, 0.02, 0.4),
        (zinc, 10.256, 0.06, 0.04, 0.48),
        (iron, 10.363, 0.174, 0.035, 0.313),
        (copper, 10.443, 0.028, 0.05, 0.362),
        (wood, 10.388, 0.116, -0.286, 0.41),
        (iron, 14.8, 0.24, 0.021, 0.29),
        (zinc, 14.943, 0.062, 0.051, 0.42),
        (steel, 15.06, 0.172, 0.008, 0.318),
        (tile, 15.985, 0.26, 0.064, 0.41),
        (zinc, 16.14, 0.09, 0.116, 0.459),
    ):
        _band(frame, mat, z, h, d, depth)
    for i in range(1, 66):
        s = i * END / 66
        bar(steel, _wall(s, 0.22, 16.18), _wall(s, 0.22, 17.14), 0.017)
    for z in (16.31, 16.9, 17.14):
        _band(frame, steel, z, 0.053, 0.222, 0.055)
    for s in (0.24, 3.97, 10.11):
        p = _wall(s, 0.272, 0)
        bar(zinc, (*p[:2], 0.44), (*p[:2], 10.2), 0.074, 16)
        for j in range(8):
            z = 0.63 + j * 1.27
            bar(steel, (*p[:2], z), (*p[:2], z + 0.122), 0.091, 16)
            bar(iron, _wall(s, 0, z), _wall(s, 0.272, z), 0.029)

    # A single curved skin, with narrow brass glazing stops and a transom.
    sections = (0.06, 1.39, 2.85, 4.19, 5.027, 5.843, 8.512, 10.11, 12.19, 13.95, END)
    steps = 130
    for j in range(steps):
        s, t = j * END / steps, (j + 1) * END / steps
        flat.add(
            pane,
            [_wall(a, 0, z) for a, z in ((s, 10.4), (t, 10.4), (t, 14.82), (s, 14.82))],
            [(0, 1, 2, 3)],
        )
    for s in sections:
        _band(frame, steel, 12.585, 4.438, 0.005, 0.234, s - 0.057, s + 0.057)
        _band(frame, iron, 12.585, 4.438, 0.119, 0.061, s - 0.037, s + 0.037)
        for side in (-1, 1):
            a = s + 0.061 * side
            _band(flat, copper, 12.585, 4.438, 0.025, 0.037, a - 0.009, a + 0.009)
        for z in (10.54, 14.09, 14.6):
            bar(zinc, _wall(s, 0.151, z), _wall(s, 0.164, z), 0.017)
    _band(frame, steel, 14.107, 0.089, 0.021, 0.136)
    _band(flat, copper, 14.055, 0.012, 0.021, 0.115)

    # Interior shell, with a matching curved slab so that the floor does not
    # poke through the curved frontage at the sharpest camera angles.
    for z in (9.94, 14.9):
        path = [_wall(j * END / 108, -0.075, z) for j in range(109)] + [(19.3, 29.8, z)]
        flat.add(wood, path, [tuple(range(len(path)))])
    box(plaster, 14.32, 29.765, 12.41, 9.935, 0.21, 4.98)
    box(wood, 19.185, 26.65, 12.41, 0.25, 6.34, 4.98)
    for i in range(14):
        box(wood, 9.6 + i * 0.72, 27.1, 14.742, 0.104, 5.46, 0.158)
    for x in (9.62, 11.84, 14.13, 16.56, 18.98):
        box(wood, x, 29.48, 12.43, 0.13, 0.3, 4.95)
    for z in (10.19, 11.09, 13.95, 14.3):
        box(wood, 14.34, 29.496, z, 9.78, 0.298, 0.146)
    box(wood, 15.09, 28.19, 10.561, 6.34, 1.15, 1.251)
    box(tile, 15.09, 28.19, 11.21, 6.43, 1.23, 0.11)
    for j in range(71):
        small.box(golden, 11.965 + j * 0.089, 27.597, 10.58, 0.042, 0.04, 1.12)
    bottle_colors = [
        _surface("Bottle glaze", col, 0.16, 0.26)
        for col in (
            (0.042, 0.133, 0.082),
            (0.144, 0.077, 0.031),
            (0.017, 0.039, 0.041),
            (0.24, 0.164, 0.095),
        )
    ]
    # A quiet, darker panel behind the window seat breaks the horizontal
    # shelves at eye height. A separate local seed keeps the still life stable.
    oak = _surface("Fine oak", (0.168, 0.092, 0.061), 0.5, grain=1.65, bump=0.005)
    box(oak, 14.116, 29.218, 12.452, 2.17, 0.144, 2.857)
    for i in range(22):
        x = 13.084 + i * 0.0984
        small.box(wood, x, 29.126, 12.452, 0.027, 0.019, 2.703)
    for x in (13.001, 15.23):
        box(wood, x, 29.234, 12.462, 0.116, 0.371, 2.87)
        small.box(copper, x, 29.032, 12.462, 0.036, 0.035, 2.856)
    random.seed(3013)
    for j, z in enumerate((11.536, 12.277, 13.001)):
        for a, b in ((10.156, 13.006), (15.238, 18.898)):
            xx, length = (a + b) / 2, b - a
            box(wood, xx, 29.33, z, length, 0.54, 0.074)
            small.box(copper, xx, 29.053, z, length, 0.048, 0.057)
            flat.box(warm, xx, 29.25, z + 0.046, length - 0.06, 0.057, 0.021)
        for i in range(43):
            x = 10.29 + 0.201 * i + rand(-0.019, 0.019)
            y = rand(29.215, 29.46)
            if random.random() < 0.16 or 12.894 < x < 15.387:
                continue
            if i % 11 in (6, 7, 8):
                for k in range(random.randint(1, 4)):
                    lathe(
                        cream,
                        x,
                        y,
                        z + 0.038 + k * 0.075,
                        [(0.049, 0), (0.076, 0.071), (0.076, 0.114), (0.067, 0.114)],
                        12,
                    )
            else:
                h, r = rand(0.263, 0.571), rand(0.052, 0.087)
                lathe(
                    pick(bottle_colors),
                    x,
                    y,
                    z + 0.037,
                    [
                        (r * 0.93, 0),
                        (r, 0.025),
                        (r, h * 0.58),
                        (r * 0.83, h * 0.7),
                        (0.028, h * 0.77),
                        (0.028, h),
                        (0.035, h + 0.012),
                    ],
                    12,
                )
                if random.random() > 0.28:
                    bar(
                        pick((golden, cream, copper)),
                        (x, y, z + 0.088),
                        (x, y, z + 0.038 + h * 0.53),
                        r + 0.003,
                        12,
                    )
        for x in (11.6, 16.55):
            light(
                (x, 29.13, z + 0.134), 4.8, (1, 0.543, 0.211), 1.06, (x, 29.7, z + 0.48)
            )

    # Two-group lever machine and grinder, behind the high counter.
    porcelain = _surface("Oxblood enamel", (0.243, 0.019, 0.01), 0.252, 0.18)
    box(steel, 15.579, 28.296, 11.322, 1.023, 0.663, 0.132)
    box(porcelain, 15.579, 28.385, 11.614, 1.019, 0.346, 0.531)
    box(porcelain, 15.579, 28.28, 11.899, 1.037, 0.567, 0.193)
    box(zinc, 15.579, 27.979, 11.888, 0.973, 0.034, 0.126)
    for x in (15.36, 15.781):
        bar(zinc, (x, 28.059, 11.672), (x, 28.059, 11.82), 0.067, 14)
        bar(iron, (x, 28.059, 11.69), (x - 0.078, 27.835, 11.699), 0.023)
        lathe(cream, x, 28.04, 11.386, [(0.052, 0), (0.079, 0.097), (0.011, 0.097)])
        for k in range(3):
            lathe(
                cream,
                x + (k - 1) * 0.142,
                28.149,
                12,
                [(0.063, 0), (0.064, 0.046), (0.038, 0.102), (0.006, 0.102)],
            )
    lathe(
        iron,
        16.37,
        28.16,
        11.26,
        [
            (0.157, 0),
            (0.161, 0.039),
            (0.104, 0.101),
            (0.1, 0.372),
            (0.053, 0.446),
            (0.044, 0.478),
        ],
    )
    lathe(wood, 16.37, 28.16, 11.737, [(0.043, 0), (0.133, 0.117), (0.132, 0.282)])
    bar(zinc, (16.37, 28.16, 12.017), (16.37, 28.16, 12.046), 0.137, 16)

    # Enamel pendants with an inner milk-glass shade and a turned brass rose.
    def pendant(x, y, z, r):
        bar(iron, (x, y, z + r * 0.73), (x, y, 14.94), 0.015)
        lathe(
            copper,
            x,
            y,
            14.79,
            [(0.055, -0.09), (0.103, 0), (0.137, 0.025), (0.137, 0.058), (0.04, 0.085)],
        )
        lathe(
            steel,
            x,
            y,
            z,
            [
                (r * a, r * b)
                for a, b in (
                    (1, 0),
                    (1, 0.054),
                    (0.98, 0.09),
                    (0.89, 0.31),
                    (0.7, 0.52),
                    (0.46, 0.667),
                    (0.24, 0.716),
                    (0.16, 0.75),
                )
            ],
            36,
        )
        lathe(copper, x, y, z, [(r, -0.016), (r * 1.017, 0), (r, 0.025)], 32)
        lathe(
            copper,
            x,
            y,
            z + r * 0.712,
            [
                (0.097, 0),
                (0.097, 0.037),
                (0.061, 0.051),
                (0.061, 0.172),
                (0.044, 0.189),
                (0.027, 0.202),
            ],
        )
        lathe(
            pearl,
            x,
            y,
            z,
            [(0, -0.057), (r * 0.66, -0.042), (r * 0.967, -0.013), (r * 0.967, 0.012)],
            32,
        )
        light((x, y, z - 0.069), 67, (1, 0.544, 0.242), r * 1.3, (x, y, 10.37))

    pendant(10.989, 24.86, 13.495, 0.456)
    pendant(10.498, 26.77, 13.28, 0.355)
    pendant(10.28, 28.87, 13.54, 0.29)
    pendant(14.81, 25.85, 13.61, 0.41)
    pendant(14.027, 27.52, 13.433, 0.269)
    pendant(17.25, 27.52, 13.59, 0.289)
    light((13.71, 27.99, 14.135), 32, (1, 0.59, 0.35), 1.65)

    def table(x, y, z, r):
        lathe(
            iron,
            x,
            y,
            9.95,
            [
                (0.357, 0),
                (0.367, 0.04),
                (0.261, 0.062),
                (0.052, 0.096),
                (0.046, z - 10.01),
            ],
        )
        lathe(
            golden,
            x,
            y,
            z,
            [
                (0.01, -0.075),
                (r * 0.98, -0.075),
                (r, -0.048),
                (r, -0.012),
                (r * 0.984, 0),
                (0.001, 0),
            ],
            48,
        )
        lathe(copper, x, y, z, [(r + 0.003, -0.041), (r + 0.003, -0.032)], 48)

    def chair(x, y, angle):
        def part(dx, dy, z):
            return (
                x + dx * cos(angle) - dy * sin(angle),
                y + dx * sin(angle) + dy * cos(angle),
                z,
            )

        box(wood, x, y, 10.432, 0.516, 0.517, 0.074, angle)
        for dx in (-0.201, 0.201):
            for dy in (-0.202, 0.202):
                bar(
                    iron, part(dx * 1.179, dy * 1.22, 9.946), part(dx, dy, 10.45), 0.026
                )
            bar(iron, part(dx, 0.222, 10.432), part(dx, 0.29, 11.038), 0.022)
        box(golden, *part(0, 0.279, 10.969), 0.513, 0.073, 0.168, angle)
        for dx in (-0.128, 0, 0.128):
            bar(wood, part(dx, 0.239, 10.474), part(dx, 0.285, 10.99), 0.015)

    table(10.149, 27.453, 10.761, 0.46)
    chair(10.206, 26.822, 3.36)
    chair(10.162, 28.051, -0.14)
    for i in range(6):
        chair(12.57 + 0.912 * i, 27.093, pi + rand(-0.35, 0.35))
    table(14.19, 24.53, 10.85, 0.68)
    chair(13.45, 24.52, pi / 2)
    chair(14.959, 24.57, -1.6)
    table(11.614, 24.928, 10.636, 0.934)
    chair(12.619, 25.568, -1.24)

    # Rubber tree silhouetted against the plaster, with arched leaf blades,
    # slightly drooping tips and a thin central vein on the upper surface.
    leaves = [
        _surface("Rubber tree", color, 0.297, grain=8, bump=0.0007)
        for color in (
            (0.019, 0.13, 0.079),
            (0.026, 0.084, 0.048),
            (0.043, 0.147, 0.068),
        )
    ]
    earthen = _surface("Stoneware", (0.078, 0.156, 0.159), 0.263, grain=5, bump=0.005)

    def plant(x, y, z, k):
        lathe(
            earthen,
            x,
            y,
            z,
            [
                (r * k, h * k)
                for r, h in [
                    (0.235, 0),
                    (0.309, 0.343),
                    (0.315, 0.431),
                    (0.328, 0.442),
                    (0.328, 0.5),
                    (0.296, 0.5),
                    (0.296, 0.457),
                    (0.001, 0.457),
                ]
            ],
            26,
        )
        for i in range(5):
            angle = i * 2.4
            h = rand(1.46, 2.553)
            spread = rand(0.159, 0.391)

            def stem(t):
                length = (0.14 + t * (spread - 0.14)) * k
                return Vector(
                    (
                        x + cos(angle) * length,
                        y + sin(angle) * length,
                        z + k * (0.451 + (h - 0.451) * t),
                    )
                )

            bar(wood, stem(0), stem(1), 0.014 * k)
            for j in range(13):
                p = stem(0.216 + j * 0.062)
                a = angle + j * 2.392
                length = rand(0.229, 0.458) * k
                fall = rand(-0.49, 0.24)
                tangent = Vector((cos(a), sin(a), 0))
                across = Vector((-sin(a), cos(a), rand(-0.7, 0.7)))
                pts, faces = [], []
                for step in range(7):
                    t = step / 6
                    width = sin(t * pi) * 0.249
                    q = p + length * (
                        t * tangent + Vector((0, 0, t * fall + 0.211 * sin(t * pi)))
                    )
                    for side in (-1, 0, 1):
                        pts.append(
                            q
                            + length
                            * width
                            * (side * across - Vector((0, 0, abs(side) * 0.31)))
                        )
                    if step:
                        for side in range(2):
                            b = (step - 1) * 3 + side
                            faces.append((b, b + 3, b + 4, b + 1))
                flat.add(pick(leaves), pts, faces, True)
                flat.path(leaves[2], pts[1:-2:6], 0.0026 * k, 5)

    plant(10.16, 29.018, 9.95, 1.07)
    plant(10.233, 27.578, 10.765, 0.25)
    plant(14.314, 24.76, 10.854, 0.315)

    # The broad rim, glaze and high handle keep the cup readable even in the
    # 1080p shot. The left edge catches the reading lamp above the window.
    x, y, z = 10.959, 24.662, 10.636
    lathe(
        cream,
        x,
        y,
        z,
        [
            (0.001, 0.003),
            (0.14, 0.003),
            (0.24, 0.02),
            (0.237, 0.034),
            (0.147, 0.023),
            (0.001, 0.023),
        ],
        32,
    )
    lathe(
        cream,
        x,
        y,
        z,
        [
            (0.101, 0.021),
            (0.101, 0.039),
            (0.128, 0.067),
            (0.148, 0.138),
            (0.153, 0.268),
            (0.149, 0.273),
            (0.132, 0.273),
            (0.13, 0.227),
        ],
        36,
    )
    flat.path(
        cream,
        [
            (
                x - 0.12 - 0.119 * sin(pi * i / 14),
                y,
                z + 0.158 + 0.076 * cos(pi * i / 14),
            )
            for i in range(15)
        ],
        0.017,
    )
    bar(wood, (x, y, z + 0.221), (x, y, z + 0.245), 0.135, 32)
    light((11.256, 24.715, 11.83), 9, (1, 0.643, 0.31), 0.69, (x, y, z))
    _reader(put)

    # Each bead clings to the outside of its particular pane. The low edge of
    # the water catches a reversed image of the sky or the nearest lamps.
    random.seed(2217)
    bead = _surface("Rain", (0.131, 0.16, 0.193), 0.108, 0.34)
    glint = _surface("Lamp in rain", (1, 0.64, 0.288), 0.089, 0, 1.58)
    sky = _surface("Sky in rain", (0.48, 0.849, 1), 0.089, 0, 0.791)
    for j in range(1290):
        s = rand(0.096, 10.11)
        z = rand(10.47, 14.697)
        if 6.805 < s < 8.15 and 11.226 < z < 12.88:
            continue
        r = 0.004 + rand(0, 1) ** 2 * 0.011
        h = r * rand(1.05, 2.37)
        x, y, _ = _wall(s, 0.007, z)
        lathe(bead, x, y, z, [(0, -h), (r, -0.5 * h), (r, 0), (0, h)], 6)
        if random.random() < 0.53:
            bar(
                pick((glint, sky)),
                _wall(s, r + 0.004, z - h * 0.64),
                _wall(s + 0.67 * r, r + 0.004, z - h * 0.26),
                r * 0.3,
                5,
            )

    clay.flush(put, "Brickwork", 0.005)
    frame.flush(put, "Café joinery", 0.009)
    flat.flush(put, "Upper café and canal wall")
    small.flush(put, "Brass and wood", 0.003)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    width, samples = (int(x) for x in args[:2]) if args else (2560, 32)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for device in prefs.devices:
            device.use = device.type == "OPTIX"
            if device.use:
                scene.cycles.device = "GPU"
    except TypeError:
        pass
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.sample_clamp_indirect = 5
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * 9 / 16)
    scene.render.resolution_percentage = 100
    scene.render.use_border = scene.render.use_crop_to_border = True
    scene.render.border_min_x = 0.742
    scene.render.border_max_x = 1
    scene.render.border_min_y = 0.0 if "full" in args else 0.33
    scene.render.border_max_y = 1
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.color = (0.045, 0.079, 0.13)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (0, 0, 10)
    cam.rotation_euler = (pi / 2, 0, 0)
    cam.data.lens = 30.6
    cam.data.sensor_width = 36
    cam.data.shift_y = -0.054
    moon = bpy.data.objects.new("Moon", bpy.data.lights.new("Moon", "AREA"))
    scene.collection.objects.link(moon)
    moon.data.energy = 2200
    moon.data.color = (0.29, 0.62, 1)
    moon.data.size = 15
    moon.location = (-4, 19, 25)
    moon.rotation_euler = (
        (Vector((11, 24, 10)) - moon.location).to_track_quat("-Z", "Y").to_euler()
    )
    create()
    dest = ROOT / "docs" / "corner"
    dest.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(dest / f"study-{width}.png")
    bpy.ops.render.render(write_still=True)
