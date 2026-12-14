"""Curved wet viaduct. All dimensions in metres, relative to the rail curve."""

from math import sin, cos, pi, tau


import bpy
from mathutils import Vector
from track import at, WIRE
from raincoat import drizzle


def paint(name, rgb, rough=0.35, metal=0, glow=0, scale=0, wear=0.22):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    p = nodes["Principled BSDF"].inputs
    p["Base Color"].default_value = (*rgb, 1)
    p["Roughness"].default_value = rough
    p["Metallic"].default_value = metal
    if glow:
        p["Emission Color"].default_value = (*rgb, 1)
        p["Emission Strength"].default_value = glow
    if scale:
        coord = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 5
        noise.inputs["Roughness"].default_value = 0.68
        link(coord.outputs["Object"], noise.inputs["Vector"])
        pat = nodes.new("ShaderNodeValToRGB")
        ramp = pat.color_ramp
        ramp.elements[0].position = 0.28
        ramp.elements[0].color = (*(x * 0.57 for x in rgb), 1)
        ramp.elements[1].position = 0.66
        ramp.elements[1].color = (*(x * 1.18 for x in rgb), 1)
        pat2 = nodes.new("ShaderNodeMapRange")
        for k, v in [
            ("From Min", 0.3),
            ("From Max", 0.65),
            ("To Min", 0.073),
            ("To Max", rough),
        ]:
            pat2.inputs[k].default_value = v
        link(noise.outputs["Fac"], pat2.inputs[0])
        link(pat2.outputs[0], p["Roughness"])
        link(noise.outputs["Fac"], pat.inputs[0])
        link(pat.outputs[0], p["Base Color"])
        b = nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = wear
        b.inputs["Distance"].default_value = 0.0045
        link(noise.outputs["Fac"], b.inputs["Height"])
        link(b.outputs[0], p["Normal"])
        drizzle(m, 0.92 if metal > 0.15 else 0.45, strength=0.47)
    return m


class Works:
    def __init__(self):
        self.batches = {}

    def add(self, mat, verts, faces, bevel=0):
        v, f = self.batches.setdefault((mat, bevel), ([], []))
        start = len(v)
        v.extend(verts)
        for face in faces:
            f.append(tuple(i + start for i in face))

    def complete(self, name):
        objects = []
        for (mat, bevel), (vs, fs) in self.batches.items():
            me = bpy.data.meshes.new(mat.name)
            me.from_pydata(vs, [], fs)
            me.materials.append(mat)
            me.update()
            ob = bpy.data.objects.new(name + " • " + mat.name, me)
            bpy.context.scene.collection.objects.link(ob)
            if bevel:
                mod = ob.modifiers.new("Rolled edge", "BEVEL")
                mod.width = bevel
                mod.segments = 2
                mod.use_clamp_overlap = False
                mod.harden_normals = True
                ob.modifiers.new("Normals", "WEIGHTED_NORMAL")
            objects.append(ob)
        self.batches.clear()
        return objects

    def slab(self, mat, s, x, z, w, d, h, b=0.0):
        # Curved beams are subdivided longitudinally. Local axes are station, offset, Z.
        n = int(w / 0.55) + 1
        verts = []
        for i in range(n + 1):
            t = s + (i / n - 0.5) * w
            for j, k in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                verts.append((*at(t, x + j * 0.5 * d), z + k * 0.5 * h))
        faces = [(3, 2, 1, 0), (4 * n, 4 * n + 1, 4 * n + 2, 4 * n + 3)]
        for i in range(n):
            for j in range(4):
                a = i * 4 + j
                c = i * 4 + (j + 1) % 4
                faces.append((a, c, c + 4, a + 4))
        self.add(mat, verts, faces, b)

    def rod(self, mat, p1, p2, r, n=8):
        v1, v2 = [Vector((*at(s, x), z)) for s, x, z in (p1, p2)]
        axis = (v2 - v1).normalized()
        a = axis.orthogonal().normalized() * r
        b = axis.cross(a)
        verts = [
            p + cos(tau * i / n) * a + sin(tau * i / n) * b
            for p in (v1, v2)
            for i in range(n)
        ]
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [
            tuple(reversed(range(n))),
            tuple(range(n, 2 * n)),
        ]
        self.add(mat, verts, faces)


def lamp(name, s, x, z, color, w, size):
    data = bpy.data.lights.new(name, "POINT")
    data.energy = w
    data.color = color
    data.shadow_soft_size = size
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.location = (*at(s, x), z)
    return o


def create():
    B = Works()
    slab = B.slab
    rod = B.rod
    marine = paint("Deep Prussian enamel", (0.06, 0.099, 0.125), 0.43, 0.57, scale=3.4)
    iron = paint("Galvanized ribs", (0.145, 0.195, 0.227), 0.34, 0.66, scale=6.2)
    steel = paint("Rain on steel", (0.37, 0.44, 0.49), 0.17, 0.77, scale=11, wear=0.16)
    rail = paint("Wheel polish", (0.63, 0.62, 0.56), 0.135, 0.85, scale=9.6, wear=0.18)
    patina = paint("Iron oxide", (0.13, 0.069, 0.038), 0.54, 0.48, scale=8)
    rubber = paint("Rubber", (0.016, 0.017, 0.024), 0.36, 0.1)
    stone = paint(
        "Canal concrete", (0.19, 0.178, 0.161), 0.65, 0.04, scale=1.5, wear=0.75
    )
    sill = paint("Drip moulding", (0.135, 0.139, 0.133), 0.45, 0.21, scale=2)
    foot = paint("Tide line", (0.032, 0.039, 0.037), 0.28, 0.25, scale=3)
    yellow = paint("Warning stripe", (0.66, 0.34, 0.062), 0.35, 0.2, scale=2.5)
    ceramic = paint("Insulators", (0.28, 0.26, 0.23), 0.22, 0.16)
    cream = paint("Sodium", (1, 0.56, 0.23), 0.15, 0.03, 22)
    cold = paint("Arc", (0.32, 0.68, 1), 0.18, 0, 10)
    jade = paint("Canal marker", (0.055, 1, 0.62), 0.2, 0.1, 18)
    s0, s1 = -89, 15
    a = (s0 + s1) * 0.5
    L = s1 - s0
    slab(marine, a, 0, 5.25, L, 4.84, 0.22, 0.025)
    slab(iron, a, 0, 5.38, L, 4.95, 0.052, 0.009)
    # Rails on sprung seats and check rails on either side of the wheel flange.
    for sign in (-1, 1):
        x = 0.7175 * sign
        for z, d, h, m in [
            (5.645, 0.16, 0.03, patina),
            (5.696, 0.032, 0.099, iron),
            (5.77, 0.074, 0.06, rail),
        ]:
            slab(m, a, x, z, L, d, h, 0.007)
        slab(iron, a, x * 0.75, 5.69, L, 0.078, 0.115, 0.008)
        slab(steel, a, 2.38 * sign, 5.47, L, 0.18, 0.16, 0.012)
        for g in range(5):
            slab(iron, a, (1.59 + 0.14 * g) * sign, 5.43, L, 0.127, 0.066, 0.005)
    for i in range(166):
        s = s0 + i * 0.625
        slab(sill, s, 0, 5.5, 0.255, 2.66, 0.19, 0.018)
        for sign in (-1, 1):
            slab(rubber, s, sign * 0.71, 5.61, 0.23, 0.38, 0.04)
            for x in (0.595, 0.827):
                slab(iron, s, x * sign, 5.657, 0.105, 0.07, 0.07, 0.007)
    deck = B.complete("Deck")
    # Box girders, angle sections, continuous conduit runs and drainage.
    for x in (-2.23, 1.99):
        slab(marine, a, x, 4.52, L, 0.22, 1.34, 0.019)
        for z in (3.85, 5.12):
            slab(iron, a, x, z, L, 0.46, 0.075, 0.011)
            slab(
                marine,
                a,
                x - 0.125,
                z + (0.084 if z < 4 else -0.084),
                L,
                0.04,
                0.12,
                0.005,
            )
        for i in range(66):
            s = s0 + i * 1.6
            slab(iron, s, x - 0.175, 4.5, 0.045, 0.15, 1.2, 0.007)
            slab(iron, s, x - 0.26, 4.5, 0.135, 0.032, 1.15, 0.006)
            if x > 0:
                continue
            if i % 2 == 1:
                slab(iron, s, x - 0.12, 4.5, 0.4, 0.022, 1.05, 0.006)
            for h in range(5):
                for dist in (-0.115, 0.115) if i % 2 else (0,):
                    rz = 4.07 + 0.206 * h
                    rod(
                        steel,
                        (s + dist, x - 0.12, rz),
                        (s + dist, x - (0.17 if i % 2 else 0.3), rz),
                        0.028,
                        7,
                    )
            for k in range(7):
                t = s + k * 0.22
                for z in (3.94, 5.03):
                    rod(steel, (t, x - 0.14, z), (t, x - 0.177, z), 0.022, 7)
        for i in range(33):
            t = s0 + i * 3.2
            slab(marine, t, 0, 4.78, 0.17, 4.45, 0.8)
            rod(iron, (t, 2, 3.98), (t, -2, 5.13), 0.069)
    for z, r in [(4.18, 0.06), (4.33, 0.045), (4.45, 0.025)]:
        for i in range(64):
            s = s0 + i * 1.625
            rod(rubber, (s, -2.61, z), (s + 1.625, -2.61, z), r, 10)
            slab(steel, s, -2.605, z, 0.055, 0.16, 0.14)
    # Stone piers with a darker splash zone, pads and bracing.
    for i in range(7):
        s = -2.7 - 15.98 * i
        for z, w, d, h, m in [
            (0.22, 2.53, 5.87, 1.3, foot),
            (0.94, 2.27, 5.59, 0.18, sill),
            (2.07, 1.85, 5.36, 2.14, stone),
            (3.04, 2.01, 5.47, 0.16, sill),
            (3.3, 2.45, 5.8, 0.4, stone),
            (3.54, 2.51, 5.87, 0.09, sill),
        ]:
            slab(m, s, 0, z, w, d, h, 0.033)
        for j in (-1, 1):
            x = j * 2.15
            slab(iron, s, x, 3.66, 1.72, 0.87, 0.16, 0.02)
            slab(rubber, s, x, 3.77, 1.47, 0.71, 0.095)
            for k in range(6):
                slab(sill, s, -2.696, 1.12 + k * 0.33, 1.86, 0.022, 0.015)
            for v in (-0.7, 0.7):
                slab(iron, s + v, x, 3.77, 0.087, 0.8, 0.165)
            for v in (-1, 1):
                rod(iron, (s + v * 0.93, x, 3.61), (s + v * 3.45, x, 4.97), 0.13)
                rod(iron, (s + v * 1.02, x, 3.69), (s + v * 2.7, x, 3.9), 0.088)
        if i < 4:
            for t in (s - 0.28, s + 0.28):
                rod(steel, (t, -2.956, 0.23), (t, -2.956, 3.6), 0.037)
            for k in range(10):
                h = 0.35 + 0.33 * k
                rod(iron, (s - 0.28, -2.956, h), (s + 0.28, -2.956, h), 0.024)
        for side in (-1, 1):
            t = s + side * 2.9
            slab(iron, t, -2.24, 3.77, 0.55, 0.42, 0.13, 0.024)
            slab(cream, t, -2.24, 3.69, 0.424, 0.308, 0.038)
            lamp("Utility", t, -2.34, 3.59, (1, 0.52, 0.217), 35, 0.16)
        if 0 < i < 6:
            # Down-facing navigation lamps on the outer corners of the abutments.
            t = s + 0.87
            slab(marine, t, -2.86, 2.1, 0.24, 0.21, 0.65, 0.025)
            slab(jade, t, -2.978, 2.11, 0.142, 0.054, 0.433, 0.026)
            for h in (1.87, 2.35):
                slab(steel, t, -2.94, h, 0.234, 0.29, 0.052, 0.016)
            lamp("Marker", t, -3.15, 2.1, (0.06, 1, 0.62), 18, 0.186)
    for i in range(10):
        t = -4.5 - 6.4 * i
        slab(iron, t, -2.51, 5.02, 0.41, 0.19, 0.15, 0.014)
        slab(cream, t, -2.62, 5.02, 0.26, 0.04, 0.055, 0.008)
        lamp("Towpath", t, -2.72, 5.08, (1, 0.55, 0.22), 9, 0.12)
    # Window-height parapet stays on the far side. A low cable rail frames the wheels.
    for side in (-1, 1):
        height = 0.48 if side == -1 else 1.05
        for i in range(65):
            t = s0 + i * 1.6
            x = 2.37 * side
            slab(marine, t, x, 5.51 + height * 0.5, 0.056, 0.06, height, 0.007)
            slab(iron, t, x, 5.54, 0.175, 0.131, 0.15, 0.008)
            for h in (0.48, 1):
                z = 5.5 + height * h
                rod(
                    iron if h < 1 else steel,
                    (t, x, z),
                    (t + 1.6, x, z),
                    0.018 if h < 1 else 0.029,
                )
            if i % 4 == 0:
                slab(yellow, t, x, 5.47, 0.5, 0.195, 0.105, 0.01)
    fixed = B.complete("Viaduct")
    # Catenary supports all sit outside the swept envelope on the far side of the train.
    for index in range(8):
        s = 5.5 - index * 13.4
        x = 2.48
        if index == 0:
            continue

        slab(marine, s, 2.16, 5.26, 0.62, 1.56, 0.42, 0.035)
        slab(iron, s, x, 5.63, 0.43, 0.48, 0.53, 0.025)
        for y in (-0.14, 0.14):
            slab(iron, s + y, x, 9.37, 0.066, 0.21, 7.27, 0.01)
        for j in range(13):
            h = 5.8 + j * 0.55
            jx = 0.14 * (-1) ** j
            rod(iron, (s + jx, x, h), (s - jx, x, h + 0.55), 0.024)
        for y in (11.98, 12.58):
            slab(iron, s, 1, y, 0.16, 3.33, 0.07, 0.009)
        for j in range(6):
            u = x - j * 0.52
            h = 11.98 + (j % 2) * 0.6
            rod(iron, (s, u, h), (s, u - 0.52, 24.56 - h), 0.034)
        rod(iron, (s, x, 11.02), (s, 0.95, 11.98), 0.047)
        for h in (11.36, 12.85):
            for j in range(5):
                rod(
                    ceramic,
                    (s, 0, h + j * 0.08),
                    (s, 0, h + 0.033 + j * 0.08),
                    0.076,
                    12,
                )
        rod(iron, (s, 0, WIRE), (s, 0, 13.3), 0.015)
        for j in range(0 if index == 1 else 9):

            def pos(step):
                return s + step * 13.4 / 9

            def droop(step):
                return 12.83 - 1.11 * sin(step * pi / 9)

            rod(patina, (pos(j), 0, WIRE), (pos(j + 1), 0, WIRE), 0.017)
            rod(iron, (pos(j), 0, droop(j)), (pos(j + 1), 0, droop(j + 1)), 0.013)
            if j % 2 == 0:
                rod(iron, (pos(j), 0, WIRE), (pos(j), 0, droop(j)), 0.008)
        if index > 1:
            rod(iron, (s, 2.48, 12.89), (s + 13.4, 2.48, 12.89), 0.015)
        if index % 2:
            slab(iron, s, 2.16, 10.06, 0.57, 0.45, 0.12, 0.014)
            slab(cold, s, 2.16, 9.99, 0.53, 0.415, 0.04)
            lamp("Signal box", s, 2.16, 9.87, (0.28, 0.64, 1), 70, 0.22)
    return deck + fixed + B.complete("Line")
