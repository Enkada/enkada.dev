"""Canal district, measured in metres. Call create() in the last-train scene.

Standalone lighting check, independent of the film's train, water and café:
blender -b --factory-startup -t 5 -P art/district.py -- 1680 8 test
"""

import bpy
from math import cos, sin, tau, pi, sqrt
from mathutils import Vector
from random import Random


class Mesh:
    """Batch each address into one mesh. A façade's local +Y points indoors."""

    def __init__(self):
        self.verts, self.faces, self.ids, self.slots = [], [], [], {}
        self.frame(0, 0)

    def frame(self, x, y, angle=0):
        self.x, self.y, self.c, self.s = x, y, cos(angle), sin(angle)

    def add(self, mat, verts, faces):
        start = len(self.verts)
        x, y, c, s = self.x, self.y, self.c, self.s
        self.verts.extend(
            (x + a * c - b * s, y + a * s + b * c, z) for a, b, z in verts
        )
        self.faces.extend(tuple(start + i for i in face) for face in faces)
        self.ids.extend([self.slots.setdefault(mat, len(self.slots))] * len(faces))

    def quad(self, mat, a, b, c, d):
        self.add(mat, (a, b, c, d), [(0, 1, 2, 3)])

    def panel(self, mat, x, y, z, width, height):
        a, b = x - width / 2, x + width / 2
        lo, hi = z - height / 2, z + height / 2
        self.quad(mat, (a, y, lo), (b, y, lo), (b, y, hi), (a, y, hi))

    def box(self, mat, x, y, z, width, depth, height):
        a, b = x - width / 2, x + width / 2
        c, d = y - depth / 2, y + depth / 2
        lo, hi = z - height / 2, z + height / 2
        self.add(
            mat,
            (
                (a, c, lo),
                (b, c, lo),
                (b, d, lo),
                (a, d, lo),
                (a, c, hi),
                (b, c, hi),
                (b, d, hi),
                (a, d, hi),
            ),
            (
                (3, 2, 1, 0),
                (4, 5, 6, 7),
                (0, 1, 5, 4),
                (1, 2, 6, 5),
                (2, 3, 7, 6),
                (3, 0, 4, 7),
            ),
        )

    def rod(self, mat, start, end, radius, sides=6, top=None):
        a, b = Vector(start), Vector(end)
        line = (b - a).normalized()
        u = line.orthogonal().normalized()
        v = line.cross(u)
        circle = [
            u * cos(i * tau / sides) + v * sin(i * tau / sides) for i in range(sides)
        ]
        ring = list(range(sides))
        faces = [(i, (i + 1) % sides, (i + 1) % sides + sides, i + sides) for i in ring]
        faces.extend([ring[::-1], [i + sides for i in ring]])
        self.add(
            mat,
            [a + p * radius for p in circle]
            + [b + p * (radius if top is None else top) for p in circle],
            faces,
        )

    def wire(self, mat, a, b, sag=0.28, radius=0.018, steps=8):
        first = Vector(a)
        for i in range(1, steps + 1):
            t = i / steps
            last = Vector(a).lerp(b, t) - Vector((0, 0, 4 * t * (1 - t) * sag))
            self.rod(mat, first, last, radius, 4)
            first = last

    def link(self, label):
        data = bpy.data.meshes.new("Canal · " + label)
        data.from_pydata(self.verts, [], self.faces)
        for mat in self.slots:
            data.materials.append(mat)
        data.polygons.foreach_set("material_index", self.ids)
        data.update()
        obj = bpy.data.objects.new(data.name, data)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def surface(name, base, rough=0.42, metal=0, grain=0, lit=None):
    mat = bpy.data.materials.new("Quay · " + name)
    mat.use_nodes = True
    tree = mat.node_tree
    new, link = tree.nodes.new, tree.links.new
    bsdf = tree.nodes["Principled BSDF"].inputs
    bsdf["Base Color"].default_value = (*base, 1)
    bsdf["Metallic"].default_value = metal
    bsdf["Roughness"].default_value = rough
    if lit:
        bsdf["Emission Color"].default_value = (*lit, 1)
        bsdf["Emission Strength"].default_value = 1
        # A skyline contains thousands of tiny luminous panes. Only sample them
        # indirectly. Actual pools of light have dedicated fixtures.
        mat.cycles.emission_sampling = "NONE"
    if grain:
        tex = new("ShaderNodeTexCoord")
        noise = new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = grain
        noise.inputs["Detail"].default_value = 6
        noise.inputs["Roughness"].default_value = 0.68
        link(tex.outputs["Object"], noise.inputs["Vector"])
        ramp = new("ShaderNodeValToRGB")
        a, b = ramp.color_ramp.elements
        a.position, b.position = 0.32, 0.67
        a.color = (*(i * 0.33 for i in base), 1)
        b.color = (*(i * 1.45 for i in base), 1)
        link(noise.outputs["Fac"], ramp.inputs[0])
        link(ramp.outputs[0], bsdf["Base Color"])
        bump = new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.38
        bump.inputs["Distance"].default_value = 0.07
        link(noise.outputs["Fac"], bump.inputs["Height"])
        link(bump.outputs[0], bsdf["Normal"])
    return mat


def curtain(glass, color):
    """Folds in a thin backlit curtain and a little variation across the pane."""
    tree = glass.node_tree
    new, link = tree.nodes.new, tree.links.new
    pos = new("ShaderNodeTexCoord")
    stretch = new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (1, 1, 0.097)
    link(pos.outputs["Object"], stretch.inputs[0])
    fleck = new("ShaderNodeTexNoise")
    fleck.inputs["Scale"].default_value = 5.3
    fleck.inputs["Detail"].default_value = 2
    link(stretch.outputs[0], fleck.inputs[0])
    ramp = new("ShaderNodeValToRGB")
    a, b = ramp.color_ramp.elements
    a.position, b.position = 0.32, 0.67
    a.color = (*(c * 0.37 for c in color), 1)
    b.color = (*(c * 1.52 for c in color), 1)
    link(fleck.outputs["Fac"], ramp.inputs[0])
    link(ramp.outputs[0], tree.nodes["Principled BSDF"].inputs["Emission Color"])
    return glass


class Finishes:
    def __init__(self):
        self.stone = [
            surface("Render %d" % i, col, 0.46, 0.06, 1.4)
            for i, col in enumerate(
                [
                    (0.116, 0.124, 0.143),
                    (0.19, 0.218, 0.24),
                    (0.102, 0.093, 0.085),
                    (0.13, 0.12, 0.102),
                    (0.088, 0.128, 0.15),
                    (0.077, 0.076, 0.073),
                ]
            )
        ]
        self.quay = surface("Water-worn stone", (0.158, 0.166, 0.16), 0.3, 0.15, 0.55)
        self.tide = surface("Tide line", (0.03, 0.042, 0.04), 0.2, 0.15, 2.2)
        self.jet = surface("Tunnel", (0.001, 0.002, 0.003), 0.95)
        self.iron = surface("Cast iron", (0.045, 0.059, 0.073), 0.32, 0.69)
        self.trim = surface("Galvanized sheet", (0.31, 0.346, 0.38), 0.28, 0.6)
        self.ceramic = surface("Aerial insulator", (0.46, 0.52, 0.55))
        self.slate = surface("Standing seam", (0.074, 0.089, 0.108), 0.28, 0.46, 0.7)
        self.wet = surface("Pavement", (0.064, 0.071, 0.079), 0.18, 0.16, 1.15)
        self.oxide = surface("Oxide", (0.23, 0.102, 0.052), 0.48, 0.24, 2)
        self.sill = surface("Limestone", (0.236, 0.237, 0.216), 0.4, 0.08, 3)
        self.glass = [
            surface("Spandrel %d" % i, col, 0.16, 0.64)
            for i, col in enumerate(
                [
                    (0.018, 0.033, 0.05),
                    (0.055, 0.097, 0.14),
                    (0.24, 0.33, 0.39),
                    (0.14, 0.214, 0.244),
                    (0.028, 0.077, 0.116),
                    (0.112, 0.16, 0.2),
                ]
            )
        ]
        self.light = [
            surface("Windows %d" % i, (0.14, 0.145, 0.15), 0.22, 0.16, lit=col)
            for i, col in enumerate(
                [
                    (0.51, 0.165, 0.042),
                    (3.6, 1.74, 0.55),
                    (5.4, 2.13, 0.39),
                    (1.71, 0.67, 0.165),
                    (0.34, 0.46, 0.61),
                    (0.94, 1.94, 2.94),
                    (2.65, 3.21, 3.72),
                    (0.15, 0.25, 0.31),
                    (1.1, 0.77, 0.44),
                    (0.47, 0.32, 0.206),
                    (3.95, 3.21, 2.15),
                ]
            )
        ]
        self.offices = [
            surface("Office %d" % i, (0.19, 0.24, 0.31), 0.26, 0.19, lit=col)
            for i, col in enumerate(
                [
                    (0.055, 0.11, 0.14),
                    (0.006, 0.014, 0.028),
                    (0.009, 0.033, 0.059),
                    (0.006, 0.018, 0.032),
                    (0.009, 0.038, 0.061),
                    (0.035, 0.087, 0.124),
                    (0.14, 0.29, 0.37),
                    (0.097, 0.211, 0.32),
                    (0.18, 0.32, 0.49),
                ]
            )
        ]
        self.linen = [
            curtain(surface("Linen %02d" % i, (0.16, 0.13, 0.11), 0.21, lit=col), col)
            for i, col in enumerate(
                (
                    (0.42, 0.19, 0.084),
                    (2.31, 0.91, 0.26),
                    (3.77, 1.88, 0.54),
                    (0.45, 0.34, 0.21),
                    (0.151, 0.37, 0.57),
                    (1.3, 1.92, 2.4),
                )
            )
        ]
        self.red = surface("Beacon", (0.34, 0.051, 0.012), lit=(22, 0.39, 0.061))
        self.bulb = surface("Sodium", (0.65, 0.31, 0.092), lit=(26, 10.1, 1.96))
        self.tube = surface("Pier light", (0.42, 0.61, 0.8), lit=(2.65, 6.72, 9.91))
        self.marker = surface(
            "Landing lights", (0.11, 0.37, 0.45), lit=(0.21, 7.79, 6.52)
        )


def aerial(g, m, rng, x, y, z, height):
    top = z + height
    g.rod(m.iron, (x, y, z), (x, y, top + 0.12), 0.056, 5, 0.033)
    for level in range(rng.choice((1, 1, 2))):
        h = top - level * 0.69
        wide = rng.uniform(0.68, 1.21)
        angle = rng.uniform(-0.6, 0.6)
        g.rod(m.iron, (x - wide, y - angle, h), (x + wide, y + angle, h), 0.032)
        for i in range(-2, 3):
            a, b, r = x + wide * i * 0.46, y + angle * i * 0.46, 0.25 + 0.056 * i
            g.rod(
                m.iron,
                (a - 0.2, b - r, h - r * 0.4),
                (a + 0.2, b + r, h + r * 0.4),
                0.022,
                5,
            )
    g.rod(m.iron, (x - 0.52, y, z), (x, y, z + height * 0.56), 0.021, 4)
    g.rod(m.iron, (x + 0.52, y, z), (x, y, z + height * 0.56), 0.021, 4)


def mast(g, m, x, y, z, h, light=None):
    """Lattice roof tower with cross braces, insulators and a thin whip."""
    for sign in (-1, 1):
        g.rod(
            m.iron, (x + sign * 0.41, y, z), (x + sign * 0.15, y, z + h * 0.77), 0.066
        )
        for i in range(5):
            w, v, t = 0.41 - i * 0.052, 0.41 - (i + 1) * 0.052, h * 0.154
            g.rod(
                m.iron,
                (x + sign * w, y, z + i * t),
                (x - sign * v, y, z + (i + 1) * t),
                0.029,
            )
    g.rod(m.iron, (x, y, z + h * 0.71), (x, y, z + h), 0.046)
    for j in (0, 1):
        zz = z + h * (0.68 + j * 0.066)
        g.rod(m.iron, (x - 1.11, y, zz), (x + 1.11, y, zz), 0.061)
        for a in range(-2, 3):
            g.rod(m.ceramic, (x + a * 0.48, y, zz), (x + a * 0.48, y, zz + 0.14), 0.068)
    if light:
        g.box(light, x, y, z + h, 0.187, 0.18, 0.233)


def roofscape(m):
    g = Mesh()
    rng = Random(555)
    aerial(g, m, rng, -20.55, 82.4, 27.8, 4.71)
    mast(g, m, -17.6, 105, 29.41, 7.38)
    mast(g, m, -9.48, 108.6, 29.41, 5.85)
    aerial(g, m, rng, -13.1, 103.2, 29.4, 3.65)
    aerial(g, m, rng, -10.7, 111.2, 29.45, 4.88)
    mast(g, m, -4.25, 99.3, 17.65, 5.08)
    aerial(g, m, rng, 0.72, 98.4, 17.65, 2.77)
    aerial(g, m, rng, 16.3, 50.1, 15.48, 4.93)
    mast(g, m, 18.58, 60, 17.84, 6.29)
    mast(g, m, 18.35, 81, 16.91, 8.15, m.red)
    for a, b in (
        ((-20.55, 82.4, 31.12), (-17.6, 105, 34.49)),
        ((-17.6, 105, 34.49), (-9.48, 108.6, 33.52)),
        ((-9.48, 108.6, 33.52), (-4.25, 99.3, 21.14)),
        ((-4.25, 99.3, 21.14), (0.72, 98.4, 20.23)),
        ((16.3, 50.1, 20.09), (18.58, 60, 22.17)),
        ((18.58, 60, 22.17), (18.35, 81, 22.55)),
    ):
        for j in (0, 1):
            p = Vector((0, 0, j * 0.22))
            g.wire(m.iron, Vector(a) + p, Vector(b) + p, 0.62 + j * 0.33, 0.023)
    g.link("Rooftop lines")


def terrace(g, m, w, d, z):
    """Receding top storey and perimeter gallery on the near corner."""
    g.box(m.slate, 0, 0, z, w + 0.62, d + 0.48, 0.26)
    g.box(m.sill, 0, 0, z - 0.29, w + 0.26, d + 0.26, 0.18)
    g.box(m.stone[5], -0.41, 0.5, z + 1.48, w - 1.92, d - 2.37, 2.96)
    g.box(m.slate, -0.41, 0.5, z + 3.03, w - 1.54, d - 1.99, 0.21)
    for i in range(-4, 5):
        x = i * 1.52
        mat = m.linen[3] if i in (0, 1, 4) else m.glass[1]
        g.panel(mat, x, 1.66 - d / 2, z + 1.43, 1.33, 1.72)
        g.panel(m.iron, x, 1.65 - d / 2, z + 1.43, 0.079, 1.72)
        g.box(m.sill, x, 1.61 - d / 2, z + 0.54, 1.48, 0.21, 0.08)
    for i in range(7):
        g.box(
            m.glass[3], w / 2 - 1.36, 0.51 + (i - 3) * 0.84, z + 1.48, 0.06, 0.82, 1.78
        )
    for height in (0.57, 1.02):
        g.box(m.iron, 0, -d / 2, z + height, w, 0.054, 0.055)
        g.box(m.iron, w / 2, 0, z + height, 0.054, d, 0.055)
    for i in range(19):
        g.box(m.iron, w * (i / 18 - 0.5), -d / 2, z + 0.57, 0.066, 0.066, 0.94)
    for i in range(13):
        g.box(m.iron, w / 2, d * (i / 12 - 0.5), z + 0.57, 0.066, 0.066, 0.94)
    for side in (-1, 1):
        g.box(m.stone[3], side * 4.29, 0.41, z + 3.89, 1.34, 0.92, 1.81)
        g.box(m.sill, side * 4.29, 0.41, z + 4.82, 1.59, 1.19, 0.12)
        for offset in (-0.39, 0.03, 0.42):
            x = side * 4.29 + offset
            g.rod(m.iron, (x, 0.41, z + 4.88), (x, 0.41, z + 5.33), 0.165)


def water_tower(m):
    """Old gravity tank above the boiler house, with its ladder and feed pipes."""
    g = Mesh()
    g.frame(22.84, 84.92, -0.16)
    for i in range(4):
        a = i * pi / 2
        x, y = 1.67 * cos(a), 1.67 * sin(a)
        g.rod(m.iron, (x, y, 16.75), (x, y, 19.84), 0.13)
        g.rod(m.iron, (x, y, 16.77), (-y, x, 19.8), 0.073)
        g.rod(m.iron, (x, y, 19.8), (-y, x, 16.77), 0.073)
    g.rod(m.iron, (0, 0, 19.67), (0, 0, 19.91), 2.44, 24)
    g.rod(m.stone[3], (0, 0, 19.91), (0, 0, 23.5), 1.97, 24)
    for i in range(32):
        angle = i * pi / 16
        x, y = 1.97 * cos(angle), 1.97 * sin(angle)
        g.rod(m.slate, (x, y, 19.91), (x, y, 23.47), 0.034, 4)
        if i % 2 == 0:
            g.rod(
                m.iron, (x * 1.19, y * 1.19, 19.91), (x * 1.19, y * 1.19, 20.72), 0.036
            )
            g.rod(
                m.iron,
                (x * 1.19, y * 1.19, 20.72),
                (2.34 * cos(angle + pi / 8), 2.34 * sin(angle + pi / 8), 20.72),
                0.034,
            )
    for z in (20.1, 20.48, 21.63, 22.88, 23.31):
        g.rod(m.iron, (0, 0, z), (0, 0, z + 0.096), 2.054, 24)
    g.rod(m.slate, (0, 0, 23.5), (0, 0, 24.38), 2.23, 24, 0.38)
    g.rod(m.iron, (0, 0, 24.38), (0, 0, 24.87), 0.26)
    g.rod(m.trim, (0, 0, 24.87), (0, 0, 24.99), 0.39)
    for x in (-0.31, 0.31):
        g.rod(m.iron, (x, -2.16, 16.81), (x, -2.16, 23.69), 0.046)
    for i in range(23):
        z = 16.97 + i * 0.3
        g.rod(m.iron, (-0.31, -2.16, z), (0.31, -2.16, z), 0.031)
    g.rod(m.trim, (0, 0, 16.8), (0, 0, 19.72), 0.28, 8)
    g.frame(16, 84, -pi / 2)
    for i in range(3):
        x = -2.91 + i * 0.54
        g.rod(
            m.trim if i == 2 else m.slate, (x, -0.53, 0.1), (x, -0.53, 17.42), 0.21, 9
        )
        g.rod(m.trim, (x, -0.53, 17.42), (x, 2.14, 17.42), 0.21, 9)
        for z in (1, 3.4, 6.6, 9.81, 13.2, 16.6):
            g.rod(m.oxide, (x, -0.53, z), (x, -0.53, z + 0.17), 0.26)
    for z in (9.21, 14.19):
        g.box(m.iron, 0, -0.62, z, 9.94, 1.45, 0.146)
        for i in range(14):
            g.box(m.iron, i * 0.746 - 4.9, -1.32, z + 0.53, 0.048, 0.057, 1.06)
        g.box(m.iron, 0, -1.32, z + 1.04, 9.94, 0.06, 0.053)
        g.box(m.tube, 3.56, -1.08, z - 0.136, 0.72, 0.11, 0.131)
    g.link("Boiler house")


def roof(g, m, rng, w, d, z, close, pitched):
    # Roof caps are deliberately uneven. From the viaduct the skyline is seen
    # through successive layers of vents, TV antennas and washing lines.
    g.box(m.slate, 0, 0, z, w + 0.52, d + 0.48, 0.26)
    g.box(m.sill, 0, 0, z - 0.29, w + 0.26, d + 0.26, 0.18)
    if pitched:
        h = z + 1.76
        for side in (-1, 1):
            g.quad(
                m.slate,
                (-w * 0.5, side * d * 0.5, z),
                (w * 0.5, side * d * 0.5, z),
                (w * 0.5 - 2, side * (d * 0.5 - 2), h),
                (-w * 0.5 + 2, side * (d * 0.5 - 2), h),
            )
            g.quad(
                m.slate,
                (side * w * 0.5, -d * 0.5, z),
                (side * w * 0.5, d * 0.5, z),
                (side * (w * 0.5 - 2), d * 0.5 - 2, h),
                (side * (w * 0.5 - 2), -d * 0.5 + 2, h),
            )
            if close:
                for i in range(int(w)):
                    x = (w - 4) * (i / w - 0.5)
                    g.rod(
                        m.trim,
                        (x, side * d * 0.5, z),
                        (x, side * (d * 0.5 - 2), h),
                        0.026,
                        4,
                    )
        g.box(m.slate, 0, 0, h, w - 3.84, d - 3.84, 0.16)
        z = h
    else:
        for side in (-1, 1):
            g.box(m.stone[0], 0, side * (d * 0.5 - 0.13), z + 0.22, w, 0.29, 0.45)
            g.box(m.stone[0], side * (w * 0.5 - 0.13), 0, z + 0.22, 0.29, d, 0.45)
            g.box(m.trim, 0, side * (d * 0.5 - 0.13), z + 0.46, w, 0.4, 0.035)
    x, y = rng.uniform(-0.21, 0.21) * w, rng.uniform(-1, 1)
    h = rng.uniform(1.6, 2.95)
    g.box(rng.choice(m.stone), x, y, z + h / 2, 4.1, 3.65, h)
    g.box(m.slate, x, y, z + h, 4.36, 3.86, 0.16)
    g.panel(m.iron, x, y - 1.83, z + h * 0.55, 1.8, 0.8)
    for i in range(4):
        g.box(m.trim, x, y - 1.9, z + h * 0.55 + 0.21 - 0.14 * i, 1.84, 0.14, 0.044)
    if close:
        aerial(g, m, rng, x - 1.4, y, z + h, rng.uniform(1.46, 3.1))
    for i in range(rng.randint(3, 7)):
        x, y = (
            rng.uniform(2.36 - w / 2, w / 2 - 2.36),
            rng.uniform(2.36 - d / 2, d / 2 - 2.36),
        )
        if rng.random() < 0.39:
            h = rng.uniform(1.2, 3.2)
            g.box(m.stone[2], x, y, z + h / 2, 0.92, 0.63, h)
            g.box(m.sill, x, y, z + h, 1.13, 0.76, 0.12)
            for dx in (-0.22, 0.22):
                g.rod(m.iron, (x + dx, y, z + h), (x + dx, y, z + h + 0.31), 0.135)
        elif i < 2:
            aerial(g, m, rng, x, y, z, rng.uniform(2.7, 5.2))
        else:
            h = rng.uniform(0.8, 2.3)
            g.rod(m.trim, (x, y, z), (x, y, z + h), 0.23)
            g.rod(m.iron, (x, y, z + h), (x, y, z + h + 0.19), 0.36, 8, 0.09)


def apartment(g, m, rng, x, z, width, height, light, close, frame):
    # Recessed joinery, half-drawn roller blinds and curtain gaps. The
    # mullions and blind reveal are proud of the tinted inner glass.
    face = -0.137
    glass = rng.choice(m.glass[:3])
    if light:
        tint = rng.choice((0, 0, 1, 1, 2, 3, 4, 5, 7, 8, 8, 9, 10))
        glass = m.linen[tint] if tint < 6 else m.light[tint]
    g.panel(m.iron, x, -0.04, z, width + 0.24, height + 0.18)
    g.panel(glass, x, -0.064, z, width, height)
    if light:
        shade = m.linen[rng.choice((0, 3, 4))]
        blind = rng.choice((0.06, 0.12, 0.23, 0.42, 0.69)) * height
        g.panel(shade, x, -0.071, z + (height - blind) / 2, width, blind)
        if rng.random() < 0.66:
            for side in (-1, 1):
                curtain = rng.uniform(0.03, 0.32) * width
                edge = x + side * (width - curtain) / 2
                g.panel(shade, edge, -0.076, z, curtain, height)
                if close:
                    g.panel(m.slate, edge + side * 0.04, -0.082, z, 0.045, height)
        if rng.random() < 0.6:
            # Objects silhouetted on a sill.
            for _ in range(rng.randint(1, 3)):
                h = rng.uniform(0.14, 0.57)
                g.panel(
                    m.iron,
                    x + width * rng.uniform(-0.37, 0.37),
                    -0.094,
                    z + (h - height) / 2,
                    rng.uniform(0.14, 0.41),
                    h,
                )
    if close:
        for side in (-1, 1):
            g.box(
                frame,
                x + side * (width + 0.08) / 2,
                face,
                z,
                0.105,
                0.21,
                height + 0.17,
            )
        g.box(m.sill, x, -0.177, z - height / 2 - 0.078, width + 0.36, 0.34, 0.135)
        g.box(frame, x, -0.108, z + height / 2 + 0.043, width + 0.23, 0.19, 0.092)
        if width > 1.65:
            for side in (-1, 1):
                g.panel(frame, x + side * width * 0.197, face, z, 0.072, height)
        else:
            g.panel(frame, x, face, z, 0.072, height)
    elif light:
        g.panel(m.iron, x, face, z, 0.085, height)
    g.panel(frame, x, face - 0.01, z + height * 0.21, width, 0.072)


def balcony(g, m, x, z, width, solid):
    g.box(m.quay, x, -0.59, z, width, 1.21, 0.19)
    for side in (-1, 1):
        g.box(
            m.iron, x + side * (width - 0.05) / 2, -0.57, z + 0.99, 0.053, 1.16, 0.052
        )
        g.box(m.iron, x + side * (width - 0.05) / 2, -1.13, z + 0.52, 0.059, 0.06, 1.03)
    g.box(m.iron, x, -1.136, z + 0.99, width, 0.074, 0.059)
    if solid:
        g.box(m.slate, x, -1.12, z + 0.42, width, 0.1, 0.77)
    else:
        g.box(m.iron, x, -1.14, z + 0.29, width, 0.056, 0.04)
        n = round(width / 0.18)
        for i in range(1, n):
            g.panel(m.iron, x + width * (i / n - 0.5), -1.14, z + 0.49, 0.04, 0.94)


def frontage(g, m, rng, width, height, close, style, chance, corner=False):
    floors = round((height - 2.42) / (3.08 if close else 2.77))
    rise = (height - 2.42) / floors
    n = max(3, round(width / (3.14 if style == 1 else 2.54)))
    bay = width / n
    w = min(1.64, bay * 0.53) if style == 1 else min(1.16, bay * 0.43)
    h = min(rise * 0.53, 1.69)
    frame = (m.slate, m.iron, m.trim)[style]
    g.box(m.quay, 0, -0.076, 2.38, width + 0.21, 0.24, 0.38)
    g.box(m.sill, 0, -0.127, 2.61, width + 0.29, 0.35, 0.074)
    for i in range(floors):
        z = 2.42 + rise * (i + 0.48)
        if style == 1 or i == 1:
            g.box(m.sill, 0, -0.11, z - 0.47 * rise, width + 0.24, 0.24, 0.12)
        for j in range(n):
            x = bay * (j - (n - 1) / 2)
            occupied = rng.random() < chance
            if corner:
                # The corner flats above the arch sit beside the title.
                occupied = (i == floors - 1 and j in (4, 5, 0)) or (
                    i in (0, 1, 3, floors - 2) and j in (5, 0)
                )
            apartment(g, m, rng, x, z, w, h, occupied, close, frame)
            if close and j % 4 == 1 and style != 2 and i > 0:
                balcony(g, m, x, z - rise * 0.4, bay * 0.88, style == 1)
            elif close and style == 2:
                g.box(m.sill, x, -0.22, z + h / 2 + 0.21, w + 0.53, 0.41, 0.18)
            if close and rng.random() < 0.086:
                # A shallow air condenser on the party wall.
                g.box(m.trim, x + w * 0.4, -0.31, z - h / 2 - 0.42, 0.85, 0.43, 0.49)
                g.rod(
                    m.iron,
                    (x + w * 0.4, -0.531, z - h / 2 - 0.42),
                    (x + w * 0.4, -0.555, z - h / 2 - 0.42),
                    0.19,
                    9,
                )
    for j in range(n):
        x = bay * (j - (n - 1) / 2)
        g.panel(m.iron, x, -0.04, 1.22, bay * 0.73, 2.35)
        g.panel(m.glass[1], x, -0.05, 1.62, bay * 0.62, 1.39)
        if (j % 3 == 0 or j == n - 1) and close:
            p = x + bay * 0.447
            g.rod(m.iron, (p, -0.21, 1.43), (p, -0.21, height), 0.091, 7)
            for i in range(floors):
                g.box(m.trim, p, -0.18, i * rise + 2, 0.24, 0.28, 0.072)
        if style != 1 and j % 3 == 0:
            g.box(
                m.sill,
                x - bay / 2,
                -0.11,
                (height + 2.42) / 2,
                0.28,
                0.25,
                height - 2.42,
            )
    if corner:
        # Cast stone parapet and a narrow maintenance gallery.
        g.box(m.iron, 0, -0.26, height - 0.58, width + 0.33, 0.54, 0.12)
        for i in range(round(width * 1.6)):
            x = i * 0.625 - width / 2 + 0.24
            g.box(m.quay, x, -0.19, height - 0.75, 0.19, 0.45, 0.34)
        base = 2.42 + rise * 2.013
        g.box(m.slate, 0, -0.43, base, width + 0.82, 0.91, 0.126)
        for z in (base + 0.51, base + 0.95):
            g.box(m.iron, 0, -0.84, z, width + 0.87, 0.073, 0.08)
        for i in range(round(width / 0.49) + 1):
            g.box(
                m.iron, -0.5 * width + i * 0.49, -0.84, base + 0.47, 0.046, 0.049, 0.95
            )


def tenement(m, address, x1, x2, y1, y2, h, style=0, chance=0.2, pitch=False):
    rng = Random(2134 + address)
    x, y = (x1 + x2) / 2, (y1 + y2) / 2
    w, d = x2 - x1, y2 - y1
    close = y1 < 105
    g = Mesh()
    g.frame(x, y)
    wall = rng.choice(m.stone)
    g.box(wall, 0, 0, h / 2, w, d, h)
    if address == 4:
        terrace(g, m, w, d, h)
    else:
        roof(g, m, rng, w, d, h, close, pitch)
    g.frame(x, y1)
    frontage(g, m, rng, w, h, close, style, chance, address == 6)
    if x1 * x2 > 0:
        g.frame(x2 if x < 0 else x1, y, pi / 2 if x < 0 else -pi / 2)
        frontage(g, m, rng, d, h, close, style, chance, address == 6)
    return g.link("House %02d" % address)


def tower(m, address, x, y, width, depth, h, angle, style, density=0.16):
    rng = Random(262 + address)
    g = Mesh()
    g.frame(x, y, angle)
    g.box(m.offices[1], 0, 0, h / 2, width, depth, h)
    # Access houses, exposed plant, parapets, microwave masts.
    for i in range(rng.randint(3, 7)):
        w, d, ht = rng.uniform(1, 3), rng.uniform(2, 4), rng.uniform(0.3, 1.4)
        px, py = rng.uniform(-0.34, 0.34) * width, rng.uniform(-0.26, 0.26) * depth
        g.box(rng.choice(m.stone), px, py, h + ht / 2, w, d, ht)
    for sign in (-1, 1):
        g.box(m.slate, 0, sign * (depth - 0.4) / 2, h, width, 0.44, 0.75)
        g.box(m.slate, sign * (width - 0.4) / 2, 0, h, 0.44, depth, 0.75)
        if h > 45:
            x0, y0 = sign * (width / 2 - 0.4), -depth / 2 + 0.4
            height = rng.uniform(0.49, 1.6)
            g.rod(m.iron, (x0, y0, h), (x0, y0, h + height), 0.066)
            g.box(m.red, x0, y0, h + height, 0.42, 0.42, 0.41)
    if style == 1:
        mast(g, m, -0.81, -0.07, h, 3.19, m.tube)
    elif style == 0:
        g.box(m.offices[0], -0.6, 0, h + 0.16, width * 0.87, depth * 0.81, 0.48)
        g.box(m.red, 0, -depth / 2, h + 0.57, 0.38, 0.36, 0.34)
    if style == 3:
        g.box(m.glass[1], 0, 0, h + 1.5, width * 0.64, depth * 0.68, 3.1)
        g.box(m.light[7], 0, 0, h + 3.1, width * 0.65, depth * 0.69, 0.16)
    floors = round(h / 2.09)
    rise = h / floors
    for side, across, dist in (
        (0, width, depth),
        (-pi / 2, depth, width),
        (pi / 2, depth, width),
    ):
        angle0 = angle + side
        px, py = x + sin(angle0) * dist / 2, y - cos(angle0) * dist / 2
        if sin(angle0) * px - cos(angle0) * py > 0:
            continue
        g.frame(px, py, angle0)
        n = round(across / (0.91 if style != 1 else 1.47))
        bay = across / n
        for j in range(n + 1):
            t = bay * (j - n / 2)
            g.panel(
                m.trim if j % 5 == 0 else m.iron,
                t,
                -0.12,
                h / 2,
                0.107 if j % 5 == 0 else 0.056,
                h,
            )
            if j in (0, n) and h > 55:
                # Light catching the bevel at the outer edge of the curtain wall.
                g.box(m.offices[7], t, -0.18, h * 0.63, 0.082, 0.132, h * 0.735)
        for i in range(int(0.34 * floors), floors):
            z = (i + 0.51) * rise
            # Floor-wide bands and groups of occupied rooms.
            g.panel(m.slate, 0, -0.1, i * rise, across, 0.17 if style == 3 else 0.34)
            if i % 6 == 2 and style == 2:
                g.box(m.trim, 0, -0.15, i * rise, across, 0.31, 0.22)
            band = style in (0, 3) and rng.random() < 0.22
            if h > 50 and style == 0:
                band = floors - i in (3, 5, 7, 11)
            lit = band
            tint = rng.choice([5, 6, 6, 10, 10, 10])
            atmosphere = int(3 * abs(sin(angle0))) + int(2.81 * (1 - i / floors))
            line = min(7, atmosphere + rng.randint(0, 2))
            for j in range(n):
                t = bay * (j - (n - 1) / 2)
                if not band and rng.random() > 0.22:
                    lit = rng.random() < density
                    tint = rng.choice([1, 2, 2, 5, 6, 7, 8, 10, 10])
                glass = m.offices[rng.choice((line, line, line + 1, 1, 2, 0))]
                g.panel(glass, t, -0.057, z, bay * 0.889, rise * 0.76)
                if lit and rng.random() > (0.16 if band else 0.09):
                    size = (
                        rise * rng.uniform(0.154, 0.239)
                        if band
                        else rise * rng.uniform(0.15, 0.295)
                    )
                    if band and rng.random() < 0.48:
                        tint = rng.choice((5, 6, 10))
                    g.panel(
                        m.light[tint],
                        t,
                        -0.069,
                        z + 0.04,
                        bay * (0.794 if band else 0.561),
                        size,
                    )
    return g.link("Financial district %02d" % address)


def fixture(location, watts, color=(1, 0.41, 0.114), radius=0.37):
    data = bpy.data.lights.new("Quay · Street lamp", "POINT")
    data.energy, data.color, data.shadow_soft_size = watts, color, radius
    obj = bpy.data.objects.new(data.name, data)
    obj.location = location
    bpy.context.scene.collection.objects.link(obj)
    return obj


def landing(g, m, x):
    """Nine granite steps down to the inspection pontoon."""
    for i in range(9):
        length = 0.37
        top = 1.77 - 0.159 * i
        s = x - i * length
        g.box(m.quay, s, -0.92, top - 0.141, length, 1.86, 0.282)
        g.box(m.sill, s - 0.16, -0.92, top - 0.05, 0.06, 1.93, 0.106)
        if i % 2 == 0:
            g.rod(m.iron, (s, -1.78, top), (s, -1.78, top + 0.87), 0.038)
            g.box(m.marker, s, -1.87, top - 0.117, 0.143, 0.037, 0.065)
    for z in (0.47, 0.87):
        g.rod(m.iron, (x, -1.78, 1.77 + z), (x - 2.96, -1.78, 0.498 + z), 0.042)
    for off in (-0.26, -1.66):
        g.rod(m.iron, (x, off, 1.5), (x - 2.94, off, 0.22), 0.092)
    g.box(m.slate, x - 4.19, -0.934, 0.298, 2.25, 1.96, 0.25)
    g.box(m.iron, x + 0.722, -0.896, 1.683, 1.26, 1.81, 0.173)
    g.box(m.marker, x + 0.722, -1.803, 1.71, 1.24, 0.047, 0.072)
    g.rod(m.iron, (x + 1.31, -1.78, 1.67), (x + 1.31, -1.78, 2.64), 0.039)
    g.rod(m.iron, (x, -1.78, 2.64), (x + 1.31, -1.78, 2.64), 0.046)
    g.rod(m.iron, (x + 1.31, -1.78, 2.64), (x + 1.31, 0.1, 2.64), 0.048)
    for i in (0, 1):
        p = x - 5.06 + i * 1.72
        g.rod(m.iron, (p, -1.72, -0.83), (p, -1.72, 0.89), 0.126, 8)
        g.rod(m.marker, (p, -1.72, 0.79), (p, -1.72, 0.87), 0.13, 8)
    fixture((-15.19, x + 0.46, 1.35), 34, (0.033, 0.94, 1), 0.32)
    fixture((-15.02, x - 4.21, 0.29), 13, (0.026, 0.68, 1), 0.29)


def waterside(m):
    g = Mesh()
    # Local -Y faces across the canal. Local X runs along its length.
    g.frame(-17, 0, pi / 2)
    g.box(m.quay, 50, 11, 0.33, 100, 22, 2.71)
    g.box(m.wet, 50, 11, 1.71, 100, 22, 0.116)
    rng = Random(197)
    for i in range(79):
        x = i * 1.28 + 0.64
        g.box(m.sill, x, 0.22, 1.67, 1.26, 0.72, 0.23)
        g.box(m.tide, x, 0.11, -0.13, 1.286, 0.28, rng.uniform(0.72, 1.12))
    for i in range(39):
        t = i * 2.56
        g.rod(m.iron, (t, 0.12, 1.74), (t, 0.12, 2.76), 0.053)
        g.box(m.iron, t, 0.12, 1.83, 0.21, 0.22, 0.13)
        if i in (15, 25, 35):
            landing(g, m, t + 1.19)
            continue
        for h in (2.12, 2.43, 2.75):
            g.rod(m.iron, (t, 0.12, h), (t + 2.56, 0.12, h), 0.032)
        if i % 5 == 2:
            for a in (-0.26, 0.26):
                g.rod(m.oxide, (t + a, -0.29, -0.46), (t + a, -0.29, 1.91), 0.047)
                for z in (0.6, 1.42):
                    g.rod(m.oxide, (t + a, -0.29, z), (t + a, 0.046, z), 0.04)
            for k in range(7):
                z = k * 0.278
                g.rod(m.oxide, (t - 0.26, -0.29, z), (t + 0.26, -0.29, z), 0.031)
    for i, t in enumerate((19, 32, 45, 59, 73, 82, 94)):
        g.rod(m.iron, (t, 0.46, 1.7), (t, 0.46, 6.52), 0.115, 8, 0.064)
        g.rod(m.iron, (t, 0.46, 1.76), (t, 0.46, 2.52), 0.169, 8, 0.117)
        g.rod(m.iron, (t, 0.46, 5.62), (t, -0.36, 6.42), 0.038)
        g.rod(m.iron, (t, 0.46, 6.42), (t, -0.77, 6.42), 0.064)
        g.rod(m.iron, (t, -0.77, 6.11), (t, -0.77, 6.43), 0.058)
        g.rod(m.iron, (t, -0.77, 6.12), (t, -0.77, 6.34), 0.389, 12, 0.12)
        cool = i in (0, 3)
        g.rod(
            m.tube if cool else m.bulb,
            (t, -0.77, 5.94),
            (t, -0.77, 6.12),
            0.17,
            12,
            0.294,
        )
        fixture(
            (-16.23, t, 5.79),
            105 if cool else 154,
            (0.27, 0.61, 0.94) if cool else (1, 0.4, 0.11),
        )
        g.box(m.iron, t + 3.6, -0.21, 1.35, 0.63, 0.26, 0.35)
        g.box(m.bulb, t + 3.6, -0.35, 1.34, 0.44, 0.047, 0.165)
        if i % 2 == 0:
            fixture((-16.56, t + 3.6, 1.27), 8, (1, 0.37, 0.11), 0.21)
    g.link("Embankment")


def pumping_station(m):
    """The short wing of the tunnel, glimpsed between the train and the quay."""
    g = Mesh()
    g.frame(-1.6, 96.2)
    g.box(m.quay, 0, 3.2, 8.29, 9.63, 6.4, 17.12)
    g.box(m.sill, 0, 3.3, 16.91, 9.84, 6.98, 0.21)
    g.box(m.slate, 0, 3.3, 17.16, 10.11, 7.24, 0.24)
    g.box(m.stone[3], 0, 3.3, 17.43, 9.78, 6.88, 0.53)
    for i in range(-2, 3):
        x = i * 1.93
        g.box(m.stone[2], x - 0.946, -0.14, 8.38, 0.334, 0.41, 16.85)
        g.box(m.sill, x - 0.946, -0.14, 15.9, 0.51, 0.51, 0.26)
        for j in range(5):
            z = 2 + j * 3
            g.box(m.sill, x, -0.146, z - 1.11, 1.21, 0.38, 0.16)
            g.panel(m.iron, x, -0.018, z, 1.12, 2.1)
            k = {
                (-2, 4): 1,
                (-1, 4): 2,
                (1, 3): 9,
                (0, 1): 5,
                (2, 1): 6,
                (-1, 0): 3,
            }.get((i, j))
            g.panel(m.glass[1] if k is None else m.light[k], x, -0.024, z, 0.97, 2)
            g.panel(m.iron, x, -0.051, z, 0.085, 2)
            for h in (-0.58, 0.04, 0.65):
                g.panel(m.iron, x, -0.061, z + h, 0.99, 0.074)
    g.box(m.wet, -0.31, -0.72, 7.85, 10.63, 1.54, 0.17)
    for i in range(15):
        x = -5.46 + i * 0.74
        g.rod(m.iron, (x, -1.47, 7.77), (x, -1.47, 8.91), 0.036)
    for h in (8.34, 8.88):
        g.rod(m.iron, (-5.46, -1.47, h), (4.91, -1.47, h), 0.034)
    for x in (-5.16, -2.52, 0.43, 4.12):
        g.rod(m.iron, (x, -1.38, 7.8), (x, 0, 6.45), 0.107)
        g.box(m.bulb, x, -1.32, 7.67, 0.22, 0.21, 0.134)
    g.box(m.quay, -9.93, 5, 0.47, 10.98, 3.99, 2.45)
    g.box(m.sill, -9.93, 5, 1.76, 11.07, 4.29, 0.146)
    for i in range(5):
        x = -14.81 + i * 1.66
        g.box(m.iron, x, 2.91, 1.32, 0.94, 0.22, 0.31)
        g.box(m.marker, x, 2.78, 1.33, 0.77, 0.086, 0.11)
    fixture((-13.17, 98.66, 1.22), 36, (0.036, 0.86, 1), 0.53)
    g.box(m.iron, -6.03, 3.1, 5.76, 2.61, 2.25, 8.08)
    for i in range(4):
        g.rod(
            m.trim,
            (-6.77 + i * 0.49, 1.94, 0.45),
            (-6.77 + i * 0.49, 1.94, 10.69),
            0.17,
            8,
        )
    g.link("Pumping station")
    fixture((-0.97, 94.82, 7.36), 47, (1, 0.42, 0.16), 0.29)


def entrance(m):
    # The portal is oblique to the track, so the reveal follows the tangent.
    g = Mesh()
    x = 62 - sqrt(66**2 - 45**2)
    g.frame(x, 100)
    for side in (-1, 1):
        g.box(m.quay, side * 13.6, 0.13, 7.12, 12.8, 0.26, 14.24)
        g.box(m.sill, side * 7.58, -0.28, 4.3, 0.76, 0.64, 8.6)
        for offset in (9, 12.7, 16.3, 19.5):
            t = side * offset
            g.box(m.stone[5], t, -0.12, 7.29, 0.68, 0.68, 13.93)
            for z in (4.6, 10.7, 13.66):
                g.box(m.sill, t, -0.24, z, 0.92, 0.83, 0.25)
        for z in (4.6, 10.7, 13.66):
            g.box(m.slate, side * 14.1, -0.15, z, 11.94, 0.36, 0.12)
        for offset in (10.91, 14.45):
            g.panel(m.slate, side * offset, -0.04, 12.27, 1.91, 1.42)
            for i in range(7):
                g.box(m.trim, side * offset, -0.09, 11.66 + i * 0.2, 1.92, 0.14, 0.054)
    g.box(m.quay, 0, 0.13, 2.34, 15, 0.26, 4.68)
    g.box(m.slate, 0, -0.02, 14.32, 40.3, 0.69, 0.36)
    for i in range(36):
        t = i * 1.11 - 19.51
        g.rod(m.iron, (t, 0, 14.4), (t, 0, 15.46), 0.051)
    for h in (14.84, 15.44):
        g.rod(m.iron, (-19.51, 0, h), (19.34, 0, h), 0.038)
    for i in range(30):
        a, b = pi * i / 30, pi * (i + 1) / 30

        def arch(t, u, v):
            return ((7.2 + u) * cos(t) + v * 0.935, v, 8.6 + (4.65 + u) * sin(t))

        g.quad(
            m.quay,
            arch(a, 0, 0),
            (7.2 * cos(a), 0, 14.24),
            (7.2 * cos(b), 0, 14.24),
            arch(b, 0, 0),
        )
        g.quad(
            m.sill if i % 4 else m.stone[1],
            arch(a, 0, -0.12),
            arch(a, 0.76, -0.12),
            arch(b, 0.76, -0.12),
            arch(b, 0, -0.12),
        )
        g.quad(m.jet, arch(a, 0, 0), arch(b, 0, 0), arch(b, 0, 6), arch(a, 0, 6))
    for s in (-1, 1):
        g.quad(
            m.jet,
            (s * 7.2, 0, 4.4),
            (s * 7.2, 0, 8.6),
            (s * 7.2 + 5.61, 6, 8.6),
            (s * 7.2 + 5.61, 6, 4.4),
        )
        g.box(m.bulb, s * 7.77, -0.63, 7.71, 0.31, 0.12, 0.48)
    g.panel(m.jet, 5.61, 6, 8.71, 14.5, 9.5)
    g.link("Station throat")


def create():
    m = Finishes()
    waterside(m)
    entrance(m)
    pumping_station(m)
    roofscape(m)
    # Quayside blocks, then smaller fragments of the old city climbing toward
    # the glass towers. X extents, Y extents, cornice height, style, occupancy.
    houses = [
        (-38, -20.3, 7, 28, 25, 2, 0),
        (-38, -21.5, 32, 49, 26.8, 0, 0),
        (-38, -20.5, 51, 63, 26.3, 2, 0.003),
        (-39, -22, 69, 78, 23.3, 1, 0.024, True),
        (-35, -18.5, 80, 89, 24.71, 0, 0.031),
        (-34, -20, 90, 99, 23.7, 2, 0.07, True),
        (-26, -8.7, 102, 116, 29.3, 2, 0.182),
        (-8.1, 3, 103, 114, 15.72, 1, 0.17),
        (-21, -5, 117, 131, 17.36, 1, 0.15),
        (13.81, 29, 43, 54, 13.69, 2, 0.19, True),
        (17.8, 33, 56, 68, 17.7, 0, 0.114),
        (16, 31, 79, 89, 16.8, 1, 0.14),
        (26, 43, 91, 99, 23.7, 2, 0.21),
        (-5, 15, 126, 146, 19.45, 2, 0.21),
        (18, 35, 125, 137, 18.19, 1, 0.23, True),
        (-24, -6, 143, 156, 24, 0, 0.28),
        (-10, 10, 160, 177, 20, 1, 0.21, True),
        (11, 31, 153, 168, 27.54, 1, 0.23),
        (35, 53, 149, 168, 29.4, 0, 0.21),
        (37, 52, 119, 135, 22.7, 1, 0.28),
        (4, 13, 106.7, 119, 18.43, 0, 0.23),
        (20, 32, 114, 123, 20.23, 2, 0.26),
    ]
    for i, row in enumerate(houses):
        tenement(m, i, *row)
    water_tower(m)
    towers = [
        # centre x/y, footprint, height, yaw, exterior, occupied fraction
        (-34, 205, 20, 19, 41, -0.11, 1),
        (-12, 202, 15, 18, 29, 0.22, 2, 0.095),
        (4, 197, 14, 15, 29, -0.42, 0, 0.091),
        (27, 186, 15, 13, 27, 0.32, 1, 0.108),
        (46, 198, 18, 16, 27, -0.15, 3, 0.12),
        (67, 205, 14, 19, 37, 0.28, 2),
        (-24, 247, 15, 12, 36, 0.42, 2),
        (-7.6, 240, 10, 10, 41, -0.3, 1, 0.19),
        (6, 244, 9, 10, 39, 0.28, 1, 0.147),
        (30, 250, 12, 10, 36, 0.26, 2, 0.089),
        (67, 254, 13, 17, 42, -0.29, 0, 0.086),
        (87, 252, 16, 15, 48, -0.44, 1),
        (19, 281, 10, 10, 59.9, 0.32, 0, 0.18),
        (34, 287, 9, 10, 70.1, -0.33, 2, 0.175),
        (50, 291, 10, 11, 56.35, -0.37, 0, 0.167),
        (75, 294, 12, 17, 41, 0.19, 2),
        (107, 292, 21, 18, 61, -0.39, 3),
        (16, 227, 11, 13, 31, -0.16, 1, 0.095),
        (40, 236, 10, 12, 38, 0.17, 1, 0.144),
        (56, 230, 9, 10, 36, 0.19, 2, 0.17),
        (-16.45, 263, 11, 12, 36, 0.13, 2, 0.114),
        (87, 274, 12, 11, 56, 0.32, 1, 0.085),
    ]
    for i, row in enumerate(towers):
        tower(m, i, *row)


def preview():
    import sys
    from pathlib import Path

    args = sys.argv[sys.argv.index("--") + 1 :]
    width, samples, label = int(args[0]), int(args[1]), args[2]
    output = Path(__file__).resolve().parents[1] / "docs" / "district"
    output.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 3
    scene.cycles.sample_clamp_indirect = 4
    scene.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
    except TypeError:
        pass
    else:
        prefs.get_devices()
        for device in prefs.devices:
            device.use = device.type == "OPTIX"
            if device.use:
                scene.cycles.device = "GPU"
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * 9 / 16)
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes["Background"]
    sky.inputs["Color"].default_value = (0.045, 0.079, 0.13, 1)
    sky.inputs["Strength"].default_value = 1
    data = bpy.data.cameras.new("Study")
    data.lens, data.sensor_width, data.shift_y, data.clip_end = 30.6, 36, -0.07984, 1000
    camera = bpy.data.objects.new("Camera", data)
    scene.collection.objects.link(camera)
    camera.location = (0, 0, 11.36)
    camera.rotation_euler = (pi / 2, 0, 0)
    scene.camera = camera
    sun = bpy.data.lights.new("Blue moon", "SUN")
    sun.energy, sun.angle, sun.color = 1.6, 0.12, (0.25, 0.51, 0.91)
    moon = bpy.data.objects.new(sun.name, sun)
    scene.collection.objects.link(moon)
    moon.rotation_euler = Vector((-1, 0.33, -0.74)).to_track_quat("-Z", "Y").to_euler()
    create()
    g = Mesh()
    g.box(
        surface("Water", (0.01, 0.035, 0.051), 0.146, 0.39, 2.4),
        0,
        44,
        -0.12,
        120,
        115,
        0.24,
    )
    g.link("Test water")
    if "raw" not in args:
        scene.use_nodes = True
        tree = scene.node_tree
        src = tree.nodes.get("Render Layers")
        scene.view_layers[0].use_pass_z = True
        fog = tree.nodes.new("CompositorNodeMath")
        fog.operation = "POWER"
        fog.inputs[0].default_value = 0.994
        tree.links.new(src.outputs["Depth"], fog.inputs[1])
        mix = tree.nodes.new("CompositorNodeMixRGB")
        mix.inputs[1].default_value = (0.035, 0.105, 0.17, 1)
        tree.links.new(fog.outputs[0], mix.inputs[0])
        tree.links.new(src.outputs["Image"], mix.inputs[2])
        tree.links.new(mix.outputs[0], tree.nodes.get("Composite").inputs[0])
    scene.render.filepath = str(output / (label + ".png"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    preview()
