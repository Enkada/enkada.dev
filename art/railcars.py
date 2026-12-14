"""Six-car canal line EMU for Blender 4.5 Cycles.

In carriage coordinates -Y points forward, Z is height above the railhead.
create() builds once. Its return value moves the consist by station distance.
For a lighting study: blender -b --factory-startup -t 5 -P art/railcars.py -- 0
"""

from math import sin, cos, atan2, asin, tau, pi, sqrt, radians
from pathlib import Path
import random
import sys
import bpy
from mathutils import Vector

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
from track import at, RAIL, WIRE, RADIUS
from raincoat import drizzle

COUNT = 6
PITCH = 71 / COUNT
GAP = 0.41
SPAN = PITCH - GAP
CENTRE = 3.47  # half distance between bogie pivots
WIDTH = 1.475
SILL = 1.72
HEAD = 2.98
V = Vector


def doors_for(cab):
    return (3.99 if cab else 1.943, SPAN - 1.947)


def paint(name, rgb, rough=0.35, metal=0, glow=None, coat=0, wet=False):
    m = bpy.data.materials.new("EMU | " + name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    s = nodes.get("Principled BSDF")

    def put(k, v):
        s.inputs[k].default_value = v

    put("Base Color", (*rgb, 1))
    put("Roughness", rough)
    put("Metallic", metal)
    put("Coat Weight", coat)
    put("Coat Roughness", 0.14)
    if glow:
        put("Emission Color", (*glow, 1))
        put("Emission Strength", 1)
        m.cycles.emission_sampling = "NONE"
    if wet:
        xyz = nodes.new("ShaderNodeTexCoord")
        n = nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 4
        n.inputs["Detail"].default_value = 3
        link(xyz.outputs["Object"], n.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        a, b = ramp.color_ramp.elements
        a.position, b.position = 0.32, 0.68
        a.color = (rough * 0.57,) * 3 + (1,)
        b.color = (rough * 1.04,) * 3 + (1,)
        link(n.outputs["Fac"], ramp.inputs["Fac"])
        link(ramp.outputs[0], s.inputs["Roughness"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.27
        bump.inputs["Distance"].default_value = 0.0032
        link(n.outputs["Fac"], bump.inputs["Height"])
        link(bump.outputs[0], s.inputs["Normal"])
        drizzle(m, 0.87, 0.12, 0.33)
    return m


def saloon_glass():
    m = bpy.data.materials.new("EMU | Saloon glass")
    m.use_nodes = True
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    s = nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value = (0.048, 0.073, 0.09, 1)
    s.inputs["Metallic"].default_value = 0.9
    s.inputs["Roughness"].default_value = 0.14
    glass = nodes.new("ShaderNodeBsdfTransparent")
    glass.inputs["Color"].default_value = (0.93, 0.889, 0.77, 1)
    plus = nodes.new("ShaderNodeAddShader")
    link(s.outputs[0], plus.inputs[0])
    link(glass.outputs[0], plus.inputs[1])
    link(plus.outputs[0], nodes["Material Output"].inputs[0])
    return m


def silhouette(tone):
    """Keep reading lights outside the silhouette except for a warm rim."""
    m = bpy.data.materials.new("EMU | Evening commuters")
    m.use_nodes = True
    n = m.node_tree.nodes
    link = m.node_tree.links.new
    shader = n.new("ShaderNodeEmission")
    edge = n.new("ShaderNodeLayerWeight")
    shade = n.new("ShaderNodeValToRGB")
    a, b = shade.color_ramp.elements
    a.position = 0.29
    b.position = 0.87
    a.color = (tone, tone * 0.539, tone * 0.284, 1)
    b.color = (tone + 0.294, tone * 0.51 + 0.127, tone * 0.22 + 0.054, 1)
    link(edge.outputs["Facing"], shade.inputs[0])
    link(shade.outputs[0], shader.inputs["Color"])
    link(shader.outputs[0], n["Material Output"].inputs[0])
    m.cycles.emission_sampling = "NONE"
    return m


class Finish:
    def __init__(self):
        self.body = paint(
            "Brushed aluminium", (0.395, 0.435, 0.463), 0.286, 0.64, coat=0.52, wet=True
        )
        self.lower = paint(
            "Lower apron", (0.155, 0.205, 0.25), 0.36, 0.64, coat=0.32, wet=True
        )
        self.roof = paint("Roof extrusion", (0.19, 0.25, 0.30), 0.31, 0.72, wet=True)
        self.edge = paint("Satin brightwork", (0.55, 0.62, 0.65), 0.21, 0.77, coat=0.44)
        self.teal = paint(
            "Malachite", (0.012, 0.61, 0.43), 0.26, 0.24, (0.004, 0.083, 0.05), 0.48
        )
        self.mask = paint(
            "Piano black", (0.008, 0.015, 0.022), 0.2, 0.38, coat=0.56, wet=True
        )
        self.cab = paint(
            "Laminated windshield",
            (0.016, 0.042, 0.058),
            0.155,
            0.46,
            (0.003, 0.006, 0.008),
            0.5,
            True,
        )
        self.dash = paint(
            "Cab glare shield",
            (0.029, 0.075, 0.092),
            0.19,
            0.46,
            (0.007, 0.016, 0.028),
            0.55,
        )
        self.bead = paint(
            "Rain beads", (0.135, 0.205, 0.28), 0.15, 0.41, (0.021, 0.045, 0.054), 0.61
        )
        self.join = paint("Vulcanised gasket", (0.009, 0.012, 0.014), 0.56)
        self.frame = paint("Equipment grey", (0.055, 0.073, 0.086), 0.38, 0.65)
        self.steel = paint("Cast steel", (0.145, 0.17, 0.18), 0.36, 0.77)
        self.lamp = paint("Quartz", (0.85, 0.79, 0.64), 0.19, 0.14, (48, 36, 23))
        self.red = paint("Tail lamp", (0.82, 0.045, 0.009), 0.23, 0.3, (20, 0.38, 0.07))
        self.led = paint("Marker", (0.75, 0.68, 0.49), 0.29, 0.15, (5, 3.8, 2.4))
        self.glass = saloon_glass()
        self.inside = paint(
            "Maple veneer", (0.24, 0.14, 0.08), 0.61, 0, (1.98, 0.771, 0.214)
        )
        self.gold = paint(
            "Heated glass", (0.37, 0.19, 0.09), 0.22, 0.13, (3.27, 1.422, 0.394)
        )
        self.strip = paint(
            "Fluorescent", (0.86, 0.51, 0.24), 0.45, 0.15, (14, 7.36, 2.62)
        )
        self.bronze = paint(
            "Grab rail", (0.31, 0.24, 0.135), 0.3, 0.68, (0.47, 0.234, 0.09)
        )
        self.seat = paint(
            "Upholstery", (0.048, 0.026, 0.015), 0.65, 0, (0.083, 0.04, 0.019)
        )
        self.people = [silhouette(k) for k in (0.046, 0.059, 0.095, 0.154, 0.219)]


def obj(name, data=None, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new("EMU | " + name, data)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    if data is None:
        o.empty_display_size = 0.25
    return o


class Batch:
    """One local mesh per rigid assembly. No modifiers during the moving shot."""

    def __init__(self):
        self.v, self.f, self.s, self.mi, self.mats = [], [], [], [], {}

    def add(self, mat, verts, faces, smooth=False):
        idx = self.mats.setdefault(mat, len(self.mats))
        start = len(self.v)
        self.v.extend(verts)
        for f in faces:
            self.f.append(tuple(i + start for i in f))
            self.mi.append(idx)
            self.s.append(smooth)

    def mesh(self, name):
        m = bpy.data.meshes.new("EMU | " + name)
        m.from_pydata(self.v, [], self.f)
        for mat in self.mats:
            m.materials.append(mat)
        m.polygons.foreach_set("material_index", self.mi)
        m.polygons.foreach_set("use_smooth", self.s)
        m.update()
        return m

    def panel(self, m, verts):
        self.add(m, verts, [range(len(verts))])

    def box(self, m, x, y, z, w, d, h):
        verts = [
            (x + i * w / 2, y + j * d / 2, z + k * h / 2)
            for k in (-1, 1)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        self.add(
            m,
            verts,
            [
                (3, 2, 1, 0),
                (4, 5, 6, 7),
                (0, 1, 5, 4),
                (1, 2, 6, 5),
                (2, 3, 7, 6),
                (3, 0, 4, 7),
            ],
        )

    def rows(self, m, rings, wrap=False, rev=False, smooth=True):
        n = len(rings[0])
        faces = []
        for j in range(len(rings) - 1):
            for i in range(n if wrap else n - 1):
                a, b = j * n + i, j * n + (i + 1) % n
                faces.append((a, a + n, b + n, b) if rev else (a, b, b + n, a + n))
        self.add(m, [v for ring in rings for v in ring], faces, smooth)

    def rod(self, m, a, b, r, n=8, caps=True):
        a, b = V(a), V(b)
        w = (b - a).normalized()
        u = w.orthogonal().normalized() * r
        v = w.cross(u)
        ring = [u * cos(i * tau / n) + v * sin(i * tau / n) for i in range(n)]
        rings = [[tuple(c + p) for p in ring] for c in (a, b)]
        self.rows(m, rings, True)
        if caps:
            self.panel(m, rings[0][::-1])
            self.panel(m, rings[1])

    def path(self, m, points, r, n=6):
        for a, b in zip(points, points[1:]):
            self.rod(m, a, b, r, n, False)

    def oval(self, m, x, y, z, rx, ry, rz, n=10):
        self.rows(
            m,
            [
                [
                    (
                        x + rx * cos(u) * cos(t),
                        y + ry * sin(u) * cos(t),
                        z + rz * sin(t),
                    )
                    for u in (i * tau / n for i in range(n))
                ]
                for t in (-1.53, -0.94, -0.44, 0, 0.49, 1.02, 1.53)
            ],
            True,
        )


def curve(z):
    """Continuous width from the lower tumblehome through the eaves."""
    if z < 0.94:
        return WIDTH - 0.172 * ((0.94 - z) / 0.76) ** 2
    if z > 3.38:
        return WIDTH - 0.515 * (1 - sqrt(max(0, 1 - ((z - 3.38) / 0.52) ** 2)))
    return WIDTH


# Stations of the moulded nose, height, leading edge, slope.
BOW = [
    (0.24, 0.205, -0.52),
    (0.77, 0.023, -0.155),
    (1.04, 0, 0),
    (1.4, 0.039, 0.2),
    (2.1, 0.266, 0.41),
    (3.25, 0.84, 0.584),
    (3.57, 1.059, 0.82),
    (3.77, 1.275, 1.53),
    (3.88, 1.555, 4.55),
    (3.9, 1.718, 10.8),
]
CAB = 2.45
EAVES = [3.38 + 0.52 * sin(i * pi / 32) for i in range(17)]


def bow(z):
    for (a, y, p), (b, t, q) in zip(BOW, BOW[1:]):
        if z <= b:
            u = (z - a) / (b - a)
            return (
                y
                + (t - y) * u * u * (3 - 2 * u)
                + (b - a) * u * (1 - u) * (p * (1 - u) - q * u)
            )
    return BOW[-1][1]


def nose(u, z, out=0):
    """Cubic plan sections, tangent into straight side walls at ±1."""
    w, y = curve(z), bow(z)
    t = abs(u)
    xx = t * (1.85 - 0.7 * t - 0.15 * t * t)

    yy = t * t * (0.15 + 0.312 * t + 0.538 * t**4)
    return (
        (1 if u >= 0 else -1) * (w + out) * xx,
        y + (CAB - y) * yy - out * (1 - t * t),
        z,
    )


def light_lens(b, M, side, t, z, tail):
    """Concentric optical elements let into the compound curvature of the fairing."""
    dx = (1.85 - 1.4 * t - 0.45 * t * t) * WIDTH
    dy = (CAB - bow(z)) * (0.3 * t + 0.936 * t * t + 3.228 * t**5)
    span = sqrt(dx * dx + dy * dy)

    def ring(r, out):
        return [
            nose(side * (t + r * cos(a) / span), z + r * sin(a), out)
            for a in (i * tau / 32 for i in range(32))
        ]

    rings = [
        (0.155, 0.011),
        (0.146, 0.021),
        (0.137, 0.027),
        (0.129, 0.029),
        (0.118, 0.026),
        (0.105, 0.034),
        (0.076, 0.04),
        (0.001, 0.043),
    ]
    glow = M.red if tail else M.lamp
    for (r0, w0), (r1, w1), m in zip(
        rings, rings[1:], (M.join, M.steel, M.edge, M.mask, glow, glow, glow)
    ):
        b.rows(m, [ring(r0, w0), ring(r1, w1)], True, rev=side < 0)


def rain_on_glass(b, M):
    """Tiny beads cling around the two cleared wiper arcs."""
    rng = random.Random(9688)
    for i in range(685):
        z = rng.uniform(1.38, 3.8)
        t = rng.uniform(-0.661, 0.661)
        if 1.94 < z < 3.12 and abs(t) < 0.41 and rng.random() < 0.84:
            continue
        if 1.365 < z < 1.791 and 0.24 < abs(t) < 0.54:
            continue
        out = 0.024 if abs(t) < 0.435 else 0.014
        p = V(nose(t, z, out))
        r = rng.uniform(0.003, 0.011)
        h = r * (rng.uniform(1.5, 4.2) if i % 7 == 0 else 1.14)
        width = V(nose(t + 0.002, z, out)) - V(nose(t - 0.002, z, out))
        width.normalize()
        width *= r
        q = V(nose(t, z + h, out))
        low = V(nose(t, z - h, out))
        b.panel(M.bead, [p - width, low, p + width, q])


def cab_body(b, M, tail):
    def patch(m, us, zs, out=0):
        b.rows(m, [[nose(u, z, out) for u in us] for z in zs])

    def line(m, a, c, z, r, out=0.006):
        b.path(m, [nose(a + (c - a) * i / 28, z, out) for i in range(29)], r)

    Z = [
        0.24,
        0.31,
        0.41,
        0.54,
        0.67,
        0.78,
        0.9,
        1.04,
        1.19,
        1.27,
        1.34,
        1.48,
        1.62,
        1.68,
    ]
    Z += [1.73 + i * 0.1 for i in range(17)] + EAVES
    us = [i / 48 for i in range(-48, 49)]
    patch(M.lower, us, Z[:8])
    patch(M.body, us, Z[7:])
    # Cut the apron back to the automatic coupling.
    patch(M.join, [i / 48 for i in range(-12, 13)], Z[:7], 0.007)
    b.box(M.frame, 0, -0.013, 0.573, 0.49, 0.33, 0.365)
    b.box(M.steel, 0, -0.192, 0.573, 0.48, 0.045, 0.356)
    b.box(M.join, 0, -0.221, 0.573, 0.33, 0.043, 0.245)
    for x in (-0.19, 0.19):
        for z in (0.45, 0.7):
            b.rod(M.edge, (x, -0.235, z), (x, -0.19, z), 0.023)
    line(M.frame, -1, 1, 0.982, 0.009)

    # Glass mask, recessed windshield and continuous metal edge highlights
    def pane(m, width, zs, out):
        b.rows(
            m, [[nose(width(z) * i / 26, z, out) for i in range(-26, 27)] for z in zs]
        )

    def mask(z):
        return (
            0.625
            - 0.088 * (max(z - 2, 0) / 1.9) ** 1.85
            - 0.045 * max(0, (1.47 - z) / 0.135) ** 3
        )

    pane(M.mask, mask, [1.34, 1.358, 1.39, 1.43] + Z[11:], 0.009)
    pane(
        M.cab,
        lambda z: 0.467 - 0.012 * (z - 2) ** 2,
        [1.986, 2.03, 2.12, 2.27, 2.4, 2.55, 2.7, 2.86, 3.02, 3.125],
        0.019,
    )
    b.rows(
        M.dash,
        [
            [
                nose(t, 1.997 + k * (0.167 - 0.128 * (t / 0.401) ** 2), 0.022)
                for t in (i * 0.013 for i in range(-30, 31))
            ]
            for k in (0, 0.5, 1)
        ],
    )
    pane(M.cab, lambda z: 0.405, [3.247, 3.29, 3.35, 3.4, 3.47, 3.54], 0.02)
    line(M.join, -0.467, 0.467, 1.99, 0.018, 0.023)
    line(M.join, -0.446, 0.446, 3.127, 0.022, 0.023)
    line(M.steel, -0.57, 0.57, 1.34, 0.009, 0.012)
    for d in (-1, 1):
        for f, o, m in (
            (mask, 0.011, M.join),
            (lambda z: 0.705, 0.003, M.frame),
            (lambda z: 0.483 - 0.012 * (z - 2) ** 2, 0.016, M.frame),
        ):
            b.path(m, [nose(d * f(z), z, o) for z in Z if z >= 1.34], 0.007)
        b.path(M.frame, [nose(d * 0.339, z, 0.013) for z in Z if z <= 1.404], 0.006)
        b.path(M.frame, [nose(d * 0.968, z, 0.004) for z in Z if z <= 3.793], 0.007)
        # Driver's wipers and articulated arms
        for a in (0.086, 0.111):
            b.rod(M.join, nose(d * a, 1.75, 0.041), nose(d * 0.251, 2.51, 0.045), 0.012)
        b.rod(M.frame, nose(d * 0.20, 2.117, 0.05), nose(d * 0.324, 2.931, 0.05), 0.022)
        b.rod(M.join, nose(d * 0.2, 2.117, 0.067), nose(d * 0.324, 2.931, 0.067), 0.014)
        # The livery blade tapers as it travels around the cab.
        b.rows(
            M.teal,
            [
                [
                    nose(d * u, 1.34 + (0.01 + 0.27 * (1 - (1 - v) ** 3)) * k, 0.006)
                    for v in (i / 20 for i in range(21))
                    for u in (0.644 + v * 0.356,)
                ]
                for k in (0, 1)
            ],
            rev=d < 0,
        )
        # Recessed paired projectors
        for j, t in enumerate((0.313, 0.462)):
            light_lens(b, M, d, t, 1.539 + 0.031 * j, tail)
        if tail:
            # Red wraparound marker remains readable when the tail runs broadside.
            b.rows(
                M.red,
                [
                    [nose(d * (0.577 + i * 0.008), z, 0.024) for i in range(13)]
                    for z in (1.526, 1.591)
                ],
                rev=d < 0,
            )
        # Full-depth cab quarterlight, framed with rubber.
        for mat, o, sh in ((M.join, 0.009, 0), (M.cab, 0.016, 0.025)):
            b.rows(
                mat,
                [
                    [
                        nose(d * u, z, o)
                        for u in [
                            ((0.777 + sh * 0.4) + (0.16 - sh * 0.32) * k)
                            + (
                                0.979
                                - sh * 0.2
                                - ((0.777 + sh * 0.4) + (0.16 - sh * 0.32) * k)
                            )
                            * i
                            / 10
                            for i in range(11)
                        ]
                    ]
                    for k in (0, 0.05, 0.22, 0.46, 0.74, 0.96, 1)
                    for z in (1.785 + sh + (1.414 - 2 * sh) * k,)
                ],
                rev=d < 0,
            )
    patch(M.red if tail else M.led, [0.244, 0.284, 0.316], [3.32, 3.462], 0.032)
    rain_on_glass(b, M)
    # Roof fillet closes the narrow band over the glazing.
    b.panel(M.roof, [nose(u, 3.9) for u in us])


def body(b, M, cab):
    start = CAB if cab else 0
    for d in (-1, 1):
        # Continuous rolled sidewall. Openings are filled by recessed modules.
        def strip(m, zs, out=0):
            b.rows(
                m,
                [[(d * (curve(z) + out), y, z) for y in (start, SPAN)] for z in zs],
                rev=d < 0,
            )

        strip(M.lower, [0.51, 0.585, 0.68, 0.77, 0.86, 0.95, 1.04])
        strip(M.body, [HEAD, 3.18] + EAVES)
        for z in (0.611, 0.973, 3.257, 3.39):
            b.box(
                M.frame,
                d * (curve(z) + 0.002),
                (start + SPAN) / 2,
                z,
                0.014,
                SPAN - start,
                0.012,
            )
        for z in (1.292, 3.238, 3.476):
            b.box(
                M.edge,
                d * (curve(z) + 0.003),
                (start + SPAN) / 2,
                z,
                0.011,
                SPAN - start,
                0.012,
            )
    b.box(M.roof, 0, (start + SPAN) / 2, 3.877, 1.92, SPAN - start, 0.046)
    for x in (-0.97, 0.97, -0.89, 0.89):
        b.rod(M.edge, (x, start, 3.898), (x, SPAN, 3.898), 0.016, 6)
    b.box(M.frame, 0, (start + SPAN) / 2, 0.756, 2.77, SPAN - start, 0.439)
    b.box(M.inside, 0, (start + SPAN) / 2, 3.212, 2.78, SPAN - start - 0.09, 0.071)
    for x in (-0.86, 0.86):
        b.box(M.strip, x, (start + SPAN) / 2, 3.11, 0.16, SPAN - start - 0.09, 0.125)
    for y in (start, SPAN):
        b.box(M.frame, 0, y, 2.106, 2.727, 0.045, 3.012)
        if y != start or not cab:
            zz = (0.51, 0.68, 0.77, 0.95, 1.04) + tuple(EAVES)
            ring = [(curve(z), y, z) for z in zz] + [
                (-curve(z), y, z) for z in zz[::-1]
            ]
            b.panel(M.frame, ring)
            outrig = 0.011 if y == SPAN else -0.011
            for d in (-1, 1):
                b.path(M.steel, [(d * curve(z), y + outrig, z) for z in zz], 0.023)
        inset = 0.039 if y == start else -0.039
        b.box(M.inside, 0, y + inset, 2.213, 2.601, 0.031, 1.921)
        b.box(M.gold, 0, y + inset * 1.6, 2.23, 0.936, 0.021, 1.551)
    # Interior end screens, framed by the exterior bellows
    for y, d in ((SPAN, 1), (start, -1)):
        if cab and d < 0:
            continue
        b.box(M.join, 0, y + d * 0.141, 2.087, 2.435, 0.485, 2.915)
        for i in range(4):
            b.box(M.frame, 0, y + d * (0.045 + i * 0.061), 2.058, 2.56, 0.026, 2.86)
            for side in (-1, 1):
                b.rod(
                    M.steel,
                    (side * 1.287, y + d * (0.045 + i * 0.061), 0.626),
                    (side * 1.287, y + d * (0.045 + i * 0.061), 3.485),
                    0.015,
                )
        b.box(M.frame, 0, y + d * 0.19, 0.66, 0.48, 0.64, 0.32)
    # Battery boxes, AC drives and cable trays
    for y, d in ((4.79, 1.73), (6.613, 1.683)):
        b.box(M.frame, 0, y, 0.392, 2.42, d, 0.426)
        for side in (-1, 1):
            b.box(M.steel, side * 1.22, y, 0.416, 0.025, d - 0.11, 0.28)
            for i in range(4):
                b.box(
                    M.frame, side * 1.237, y, 0.319 + i * 0.068, 0.02, d - 0.27, 0.026
                )
    for side in (-1, 1):
        b.rod(M.steel, (side * 1.21, 3.83, 0.2), (side * 1.21, 7.503, 0.2), 0.034)
    # Roof-mounted refrigeration pack and drain louvers.
    for y in (3.865 if cab else 2.507,):
        b.box(M.frame, 0, y, 3.93, 2.092, 2.82, 0.15)
        outline = [
            (-1.43, 3.96),
            (-1.43, 4.061),
            (-1.251, 4.176),
            (-1.135, 4.19),
            (1.15, 4.19),
            (1.256, 4.179),
            (1.43, 4.079),
            (1.43, 3.96),
        ]
        b.rows(
            M.roof,
            [[(x, y + v, z) for v, z in outline] for x in (-0.93, 0.93)],
            smooth=False,
        )
        for d in (-1, 1):
            b.panel(M.roof, [(d * 0.93, y + v, z) for v, z in outline][::d])
            b.box(M.frame, d * 0.942, y, 4.076, 0.026, 1.978, 0.151)
            for j in range(3):
                b.box(M.steel, d * 0.957, y, 4.021 + 0.042 * j, 0.014, 1.972, 0.013)
            b.box(M.frame, 0, y + d * 1.43, 4.03, 0.86, 0.024, 0.094)
            for j in range(8):
                b.box(M.edge, d * 0.964, y - 0.93 + j * 0.263, 4.08, 0.012, 0.02, 0.152)
    if cab:
        b.box(M.roof, 0, 8.17, 3.958, 1.26, 4.61, 0.126)
        for x in (-0.45, 0.45):
            b.box(M.frame, x, 8.17, 4.026, 0.218, 4.15, 0.016)


def windows(b, M, cab, tail):
    """Sliding door modules, paired drop lights and solid piers."""

    def side(m, d, x, y, z, w, h, depth=0.014):
        b.box(m, d * x, y, z, depth, w, h)

    def wall(d, a, c, z0, z1, m, x=WIDTH):
        if c - a > 0.0001:
            side(m, d, x - 0.04, (a + c) / 2, (z0 + z1) / 2, c - a, z1 - z0, 0.08)

    def band(d, a, c, x=WIDTH):
        for m, z0, z1 in (
            (M.body, 1.04, 1.34),
            (M.teal, 1.34, 1.62),
            (M.body, 1.62, SILL),
        ):
            wall(d, a, c, z0, z1, m, x)

    far = -1 if tail else 1

    def pane(d, a, c, z0, z1, recess=False):
        y, w = (a + c) / 2, c - a
        z, h = (z0 + z1) / 2, z1 - z0
        x = WIDTH - (0.053 if recess else 0)
        # Layered seals and sill. The further side is lit by the compartment.
        p = [(d * (x - 0.042), i, k) for i, k in ((a, z0), (c, z0), (c, z1), (a, z1))]
        b.panel(M.gold if d == far else M.glass, p[::d])
        for yy in (a, c):
            side(M.join, d, x - 0.023, yy, z, 0.061, h + 0.047, 0.095)
        for zz in (z0, z1):
            side(M.join, d, x - 0.023, y, zz, w + 0.047, 0.063, 0.095)
            side(M.edge, d, x + 0.019, y, zz - 0.025, w, 0.011)
        for u in (-1, 1):
            for v in (-1, 1):
                oy, oz = y + u * (w * 0.5 - 0.027), z + v * (h * 0.5 - 0.028)
                rad = 0.065 if not recess else 0.054
                b.panel(
                    M.join,
                    [
                        (d * (x + 0.021), oy, oz),
                        *[
                            (
                                d * (x + 0.021),
                                oy - rad * u * (1 - cos(t)),
                                oz - rad * v * (1 - sin(t)),
                            )
                            for t in (0, pi / 8, pi / 4, pi * 3 / 8, pi / 2)
                        ],
                    ],
                )
        if not recess:
            side(M.frame, d, x - 0.012, y, z1 - 0.235, w, 0.043, 0.039)
            side(M.frame, d, x - 0.012, y, z, 0.045, h, 0.039)
            side(M.edge, d, x + 0.013, y + 0.015, z, 0.009, h, 0.009)
        if d == far:
            side(M.inside, d, x - 0.088, y, z1 - 0.338, w, 0.429)
            side(M.strip, d, x - 0.12, y, z1 - 0.21, w * 0.86, 0.11)

    start = CAB if cab else 0
    doors = doors_for(cab)
    # Diffusing liner, task lighting and chrome poles inside the vestibules.
    mid = (start + SPAN) / 2
    length = SPAN - start - 0.165
    side(M.inside, far, 1.267, mid, 2.242, length, 1.94)
    side(M.gold, far, 1.253, mid, 2.237, length, 1.133)
    side(M.bronze, far, 1.226, mid, 2.712, length, 0.057)
    side(M.bronze, far, 1.226, mid, 2.499, length, 0.025)
    side(M.strip, far, 1.202, mid, 2.781, length, 0.135)
    side(M.bronze, far, 1.202, mid, 2.621, length, 0.026)
    for i in range(10):
        y = mid + length * (i / 10 - 0.45)
        side(M.bronze, far, 1.233, y, 2.324, 0.078, 1.466)
        side(M.inside, far, 1.192, y, 2.781, 0.147, 0.174)
        side(M.strip, -far, 0.43, y, 2.791, length * 0.08, 0.11, 0.15)
        side(M.bronze, -far, 0.41, y, 2.693, length * 0.1, 0.024, 0.027)
    for door in doors:
        for u in (-1, 1):
            b.rod(
                M.bronze,
                (0, door + u * 0.777, 1.07),
                (0, door + u * 0.777, 3.172),
                0.026,
            )
    for d in (-1, 1):
        # Body panels and double windows between the doors
        left = start
        for k, right in enumerate([y - 0.775 for y in doors] + [SPAN]):
            band(d, left, right)
            if 0 < k < len(doors):
                n = 2 if cab else 3
                first, last = left + 0.216, right - 0.216
                delta = (last - first - 0.178 * (n - 1)) / n
                pos = left
                for j in range(n):
                    a = first + j * (delta + 0.178)
                    wall(d, pos, a, SILL, HEAD, M.body)
                    pane(d, a, a + delta, SILL, HEAD)
                    pos = a + delta
                wall(d, pos, right, SILL, HEAD, M.body)
                for y in (first - 0.135, last + 0.135):
                    side(M.frame, d, WIDTH + 0.004, y, 2.018, 0.012, 2.914, 0.005)
            else:
                first, last = left + 0.236, right - 0.23
                wall(d, left, first, SILL, HEAD, M.body)
                pane(d, first, last, SILL + 0.14, HEAD - 0.093, True)
                wall(d, last, right, SILL, HEAD, M.body)
                wall(d, first, last, SILL, SILL + 0.14, M.body)
                wall(d, first, last, HEAD - 0.093, HEAD, M.body)
            left = right + 1.55
        for y in doors:
            for v in (-1, 1):
                side(M.join, d, WIDTH - 0.035, y + v * 0.75, 2.023, 0.053, 2.007, 0.115)
                side(
                    M.frame, d, WIDTH + 0.004, y + v * 0.809, 2.063, 0.014, 2.865, 0.011
                )
                side(
                    M.edge, d, WIDTH + 0.003, y + v * 0.793, 2.051, 0.012, 2.016, 0.013
                )
                center = y + v * 0.365
                a, c = center - 0.361, center + 0.361
                band(d, a, c, WIDTH - 0.055)
                wall(d, a, c, SILL, 1.827, M.body, WIDTH - 0.055)
                wall(d, a, c, 2.859, HEAD, M.body, WIDTH - 0.055)
                pane(d, a + 0.158, c - 0.158, 1.827, 2.859, True)
                wall(d, a, a + 0.158, 1.827, 2.859, M.body, WIDTH - 0.055)
                wall(d, c - 0.158, c, 1.827, 2.859, M.body, WIDTH - 0.055)
            side(M.join, d, WIDTH - 0.044, y, 2.036, 0.044, 2.01, 0.024)
            side(M.frame, d, WIDTH - 0.016, y, 3.028, 1.55, 0.088, 0.104)
            side(M.edge, d, WIDTH + 0.042, y, 3.064, 1.536, 0.022, 0.033)
            side(M.edge, d, WIDTH - 0.015, y, 1.046, 1.55, 0.034, 0.15)
            side(M.frame, d, WIDTH + 0.012, y, 3.157, 0.413, 0.103)
            side(M.steel, d, WIDTH + 0.022, y, 3.158, 0.357, 0.071)
            for k in range(5):
                side(
                    M.frame,
                    d,
                    WIDTH + 0.035,
                    y - 0.129 + k * 0.063,
                    3.158,
                    0.016,
                    0.076,
                    0.005,
                )
            for z in (1.478, 1.535):
                px = d * (WIDTH + 0.011)
                b.rod(
                    M.frame, (px - d * 0.009, y + 0.861, z), (px, y + 0.861, z), 0.014
                )
            for v in (-1, 1):
                pin = y + v * 0.769
                b.path(
                    M.frame, [(d * (curve(z) + 0.003), pin, z) for z in EAVES], 0.008
                )
                b.path(
                    M.edge,
                    [(d * (curve(z) + 0.003), pin + 0.018, z) for z in EAVES],
                    0.005,
                )


def passengers(b, M, cab, seed):
    rng = random.Random(seed)
    doors = doors_for(cab)
    for ya, yb in zip(doors, doors[1:]):
        length = yb - ya - 1.865
        count = round(length / 0.724)
        for side in (-1, 1):
            x = side * 0.805
            b.box(M.seat, x, (ya + yb) / 2, 1.481, 0.52, length, 0.165)
            for j in range(count):
                y = ya + 0.932 + length * (j + 0.5) / count
                b.box(M.seat, x + side * 0.176, y, 1.636, 0.133, 0.603, 0.381)
                if rng.random() < (0.39 if side > 0 else 0.19):
                    continue
                y += rng.uniform(-0.135, 0.135)
                coat = rng.choice(M.people)
                head = rng.choice(M.people[:3])
                h = rng.uniform(2.183, 2.437)
                dx, dy = side * rng.uniform(-0.242, 0.031), rng.uniform(-0.117, 0.117)
                b.oval(coat, x, y, h - 0.506, 0.173, 0.244, 0.326)
                b.oval(coat, x + dx * 0.6, y + dy * 0.43, h - 0.27, 0.144, 0.247, 0.117)
                b.rod(coat, (x, y, h - 0.34), (x + dx, y + dy, h - 0.023), 0.083)
                b.oval(head, x + dx, y + dy, h, 0.121, 0.112, 0.147)
                b.oval(
                    head, x + dx + side * 0.023, y + dy, h + 0.039, 0.134, 0.119, 0.118
                )
                style = rng.randrange(7)
                if style in (0, 1):
                    b.oval(
                        head,
                        x + dx + side * 0.071,
                        y + dy,
                        h - 0.09,
                        0.086,
                        0.132,
                        0.199,
                    )
                elif style == 2:
                    b.oval(
                        head,
                        x + dx + side * 0.113,
                        y + dy,
                        h + 0.092,
                        0.081,
                        0.069,
                        0.083,
                    )
                elif style == 3:
                    b.oval(coat, x + dx, y + dy, h + 0.097, 0.149, 0.136, 0.107)
                elif style == 4:
                    b.oval(coat, x + dx * 0.52, y + dy, h - 0.179, 0.193, 0.196, 0.059)
                phone = rng.random() < 0.318
                for arm in (-1, 1):
                    elbow = (x - side * 0.145, y + arm * 0.225, h - 0.56)
                    b.rod(coat, (x, y + arm * 0.172, h - 0.257), elbow, 0.071)
                    wrist = (
                        x - side * 0.389,
                        y + arm * 0.067,
                        h - (0.257 if phone else 0.579),
                    )
                    b.rod(coat, elbow, wrist, 0.06)
                    if phone and arm == 1:
                        b.box(
                            M.frame, wrist[0], y, wrist[2] + 0.057, 0.031, 0.083, 0.162
                        )
            for yy in (ya + 0.91, yb - 0.91):
                b.rod(
                    M.bronze,
                    (side * 0.578, yy, 1.187),
                    (side * 0.578, yy, 3.225),
                    0.022,
                )


def pantograph(b, M, y, d):
    top = WIRE - RAIL - 0.027
    b.box(M.frame, 0, y, 3.941, 1.92, 2.33, 0.115)
    for dx in (-0.617, 0.617):
        for dy in (-0.796, 0.796):
            b.rod(M.join, (dx, y + dy, 3.98), (dx, y + dy, 4.185), 0.083)
            for z in (4.04, 4.103, 4.162):
                b.rod(M.frame, (dx, y + dy, z), (dx, y + dy, z + 0.023), 0.116)
        b.box(M.steel, dx, y, 4.191, 0.094, 1.917, 0.066)
    b.rod(M.steel, (-0.642, y, 4.23), (0.642, y, 4.23), 0.064)
    y1 = y - 1.37 * d
    y2 = y + 0.117 * d
    for side in (-1, 1):
        x = side * 0.36
        b.rod(M.frame, (x, y, 4.229), (x * 0.59, y1, 4.712), 0.057)
        b.rod(M.frame, (x * 0.59, y1, 4.712), (x * 1.286, y2, top - 0.113), 0.035)
        b.rod(
            M.steel,
            (x * 0.5, y + 0.462 * d, 4.235),
            (x * 0.33, y1 + 0.102 * d, 4.677),
            0.023,
        )
        b.rod(
            M.frame,
            (x * 0.59, y1 + 0.193 * d, 4.54),
            (x * 1.286, y2, top - 0.151),
            0.019,
        )
        b.rod(M.frame, (x * 1.286, y2, top - 0.135), (x * 1.286, y2, top), 0.039)
    b.rod(M.frame, (-0.293, y1, 4.712), (0.293, y1, 4.712), 0.074)
    for yy in (y2 - 0.121, y2 + 0.121):
        b.box(M.frame, 0, yy, top, 0.511 * 3, 0.057, 0.055)
        for v in (-1, 1):
            b.path(
                M.steel,
                [
                    (v * 0.684, yy, top),
                    (v * 0.819, yy, top - 0.013),
                    (v * 0.958, yy, top - 0.193),
                    (v * 0.995, yy, top - 0.211),
                ],
                0.025,
            )


def running_gear(M):
    b = Batch()
    for x in (-1.023, 1.023):
        b.box(M.frame, x, 0, 0.457, 0.253, 2.602, 0.245)
        for y in (-0.925, 0.925):
            b.rod(M.steel, (x * 0.92, y, 0.363), (x * 1.174, y, 0.363), 0.178, 12)
            b.rod(M.frame, (x * 1.172, y, 0.363), (x * 1.195, y, 0.363), 0.129, 12)
            for k in range(4):
                z = 0.248 + k * 0.079
                b.rod(M.steel, (x, y * 0.61, z), (x, y * 0.61, z + 0.045), 0.113)
        b.rod(M.steel, (x, -0.71, 0.266), (x, 0.714, 0.266), 0.061)
    b.box(M.frame, 0, 0, 0.534, 2.174, 1.091, 0.331)
    bogie = b.mesh("Bogie")
    b = Batch()
    b.rod(M.steel, (-1.098, 0, 0), (1.098, 0, 0), 0.067)
    for side in (-1, 1):
        for m, x, r, w in (
            (M.steel, 0.681, 0.391, 0.035),
            (M.frame, 0.748, 0.365, 0.122),
            (M.steel, 0.822, 0.305, 0.028),
            (M.join, 0.845, 0.268, 0.025),
        ):
            b.rod(m, (side * (x - w / 2), 0, 0), (side * (x + w / 2), 0, 0), r, 24)
        for i in range(5):
            t = tau * i / 5
            b.rod(
                M.steel,
                (side * 0.871, 0, 0),
                (side * 0.871, 0.259 * cos(t), 0.259 * sin(t)),
                0.026,
                5,
            )
    return bogie, b.mesh("Wheelset")


def headlight(parent, side):
    data = bpy.data.lights.new("EMU | High beam", "SPOT")
    data.energy = 3790
    data.color = (1, 0.665, 0.371)
    data.spot_size = radians(67)
    data.spot_blend = 0.79
    data.shadow_soft_size = 0.112
    light = obj("Projector", data, parent, (side * 0.955, -0.127, 1.58))
    light.rotation_euler = (
        V((side * 0.135, -1, -0.331)).to_track_quat("-Z", "Y").to_euler()
    )


def tail_light(parent, side):
    data = bpy.data.lights.new("EMU | Rear marker", "POINT")
    data.energy = 10
    data.color = (1, 0.038, 0.004)
    data.shadow_soft_size = 0.168
    obj("Rear marker", data, parent, (side * 1.287, 0.195, 1.566))


def create():
    M = Finish()
    cars = []
    bogie, wheel = running_gear(M)
    for k in range(COUNT):
        cab = k in (0, COUNT - 1)
        tail = k == COUNT - 1
        b = Batch()
        if cab:
            cab_body(b, M, tail)
        body(b, M, cab)
        windows(b, M, cab, tail)
        passengers(b, M, cab, 179 + k * 133)
        if k in (1, 3):
            pantograph(b, M, 6.58, 1)
        root = obj("Car %d" % (k + 1))
        shell = obj(
            "Saloon %d" % k,
            b.mesh("Bodywork"),
            root,
            (0, SPAN / 2 if tail else -SPAN / 2, 0),
        )
        if tail:
            shell.rotation_euler.z = pi
        if cab:
            for side in (-1, 1):
                (tail_light if tail else headlight)(shell, side)
        trucks = []
        for i in range(2):
            tr = obj("Bogie", bogie)
            axles = [obj("Wheelset", wheel, tr, (0, y, 0.365)) for y in (-0.925, 0.925)]
            trucks.append((tr, axles))
        cars.append((root, trucks))

    def pose(s):
        for k, (car, trucks) in enumerate(cars):
            mid = s - SPAN / 2 - k * PITCH
            d = RADIUS * asin(CENTRE / RADIUS)
            p, q = (V(at(mid + x)) for x in (d, -d))
            car.location = (*(p.lerp(q, 0.5)), RAIL)
            car.rotation_euler.z = atan2(p.x - q.x, q.y - p.y)
            for (tr, axles), xy, u in zip(trucks, (p, q), (mid + d, mid - d)):
                a, b = V(at(u + 0.05)), V(at(u - 0.05))
                tr.location = (*xy, RAIL)
                tr.rotation_euler.z = atan2(a.x - b.x, b.y - a.y)
                for axle in axles:
                    axle.rotation_euler.x = s / 0.365

    pose(0)
    return pose


def study():
    """Standalone train and bridge light test using the hero lens."""
    import bridge

    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    output = Path(__file__).resolve().parents[1] / "docs/rail"
    output.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    if any(d.use for d in prefs.devices):
        scene.cycles.device = "GPU"
        scene.cycles.denoiser = "OPTIX"
    scene.render.use_persistent_data = True
    scene.cycles.samples = 10
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x = 0.39
    scene.render.border_min_y = 0.132
    scene.render.border_max_y = 0.683
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Rail study")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (
        0.045,
        0.079,
        0.13,
        1,
    )
    cam = obj("Perspective", bpy.data.cameras.new("Hero lens"), loc=(0, 0, 10))
    scene.camera = cam
    cam.rotation_euler = (pi / 2, 0, 0)
    cam.data.lens = 30.6
    cam.data.sensor_width = 36
    cam.data.shift_y = -0.054

    def softbox(xyz, dest, color, power, w, h):
        data = bpy.data.lights.new("Softbox", "AREA")
        data.energy = power
        data.color = color
        data.shape = "RECTANGLE"
        data.size = w
        data.size_y = h
        o = obj("Softbox", data, loc=xyz)
        o.rotation_euler = (V(dest) - V(xyz)).to_track_quat("-Z", "Y").to_euler()

    softbox((-8, 23, 22), (1, 25, 9), (0.25, 0.57, 1), 2200, 23, 4)
    softbox((11, 28, 17), (3, 24, 8), (1, 0.57, 0.23), 550, 10, 1.3)
    softbox((-9, 47, 19), (-3, 42, 8), (0.18, 0.58, 0.84), 1800, 26, 4)
    softbox((6, 7, 9), (6, 19, 7), (0.35, 0.52, 1), 480, 8, 7)
    bridge.create()
    pose = create()
    for param in args or ["0"]:
        pose(float(param))
        scene.render.filepath = str(output / ("study-" + param + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    study()
