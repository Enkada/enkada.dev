"""Project miniatures for Blender 4.5 Cycles.

blender -b --factory-startup -t 5 -P art/exhibits.py -- [--draft] [slug ...]
The default renders all seven. Drafts are written to docs/district/.
"""

import sys
from pathlib import Path
from random import Random
from math import sin, cos, pi, tau, sqrt
from colorsys import hsv_to_rgb

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from atelier import (
    local,
    new_object,
    paint,
    texture,
    geo,
    rounded,
    prism,
    box,
    panel,
    lathe,
    cyl,
    disk,
    ring,
    oval,
    wire,
    line,
    text,
    label,
    screw,
    soft,
    setup,
    studio,
    save,
    root,
)


def archive(m):
    """Three site editions fanned like backup floppies. Front label is the Astro port."""
    shells = [
        texture(paint("Aegean", (0.017, 0.278, 0.239), 0.32, 0.06, 0.14), 112),
        texture(paint("Indigo", (0.09, 0.143, 0.332), 0.36, 0.07), 98),
        texture(paint("Wheat", (0.765, 0.409, 0.151), 0.4), 108),
    ]
    paper = texture(paint("Label", (0.89, 0.839, 0.669), 0.66), 125)
    letterpress = paint("Indigo ink", (0.007, 0.029, 0.066), 0.65)
    stripe = paint("Ink", (0.008, 0.224, 0.215), 0.68)
    case = [(-1.35, -1.4), (1.35, -1.4), (1.35, 1.21), (1.16, 1.4), (-1.35, 1.4)]
    for i, shell in enumerate(shells):
        with local(0.74 - i * 0.85, i * 0.177, -0.07 + i * 0.06, ry=10 - i * 15, rx=90):
            for h in (-0.031, 0.031):
                with local(z=h):
                    prism(shell, case, 0.061, 0.016)
            # Moulded track, spring-loaded metal shutter and exposed read slot.
            box(m.green, 0.089, 0.981, 0.061, 1.88, 0.81, 0.012, 0.047, 0.004)
            box(shell, 0.089, 0.981, 0.068, 1.856, 0.782, 0.007, 0.046, 0.003)
            box(m.steel, -0.196, 1.013, 0.082, 1.28, 0.797, 0.024, 0.042, 0.01)
            box(m.nickel, -0.195, 1.395, 0.004, 1.276, 0.03, 0.165, 0.014, 0.011)
            box(m.gun, 0.174, 1.012, 0.094, 0.286, 0.678, 0.009, 0.018, 0.004)
            box(m.ink, 0.174, 1.012, 0.1, 0.259, 0.65, 0.008, 0.009)
            for u in range(4):
                box(
                    m.nickel,
                    -0.714 + u * 0.077,
                    0.98,
                    0.094,
                    0.029,
                    0.411,
                    0.01,
                    0.014,
                    0.004,
                )
            text(m.gun, -0.199, 0.833, 0.095, "HD", 0.206, "seguisb.ttf", spacing=0.93)
            text(m.gun, -0.194, 0.712, 0.095, "1.44 MB", 0.052, "consolab.ttf")
            with local(-1.114, 1.187, 0.066):
                prism(
                    m.white, [(-0.09, -0.044), (0.09, -0.044), (0, 0.084)], 0.009, 0.002
                )
            for side in (-1, 1):
                x = 1.214 * side
                box(m.ink, x, -1.192, 0.065, 0.161, 0.212, 0.012, 0.017, 0.003)
                if side == 1:
                    box(m.gun, x, -1.147, 0.075, 0.132, 0.108, 0.015, 0.01, 0.004)
                    box(m.nickel, x, -1.121, 0.085, 0.118, 0.014, 0.008, 0.006)
                for t in range(6):
                    box(
                        shell,
                        x,
                        0.403 - t * 0.066,
                        0.065,
                        0.155,
                        0.029,
                        0.019,
                        0.014,
                        0.007,
                    )
                cyl(m.green, x, -0.946, 0.062, 0.041, 0.005)
                cyl(shell, x, -0.946, 0.066, 0.031, 0.006)
            # Paper and offset inks. Stock code and barcode mark the individual editions.
            box(m.green, 0, -0.453, 0.062, 2.139, 1.822, 0.008, 0.054)
            box(paper, 0, -0.453, 0.068, 2.102, 1.794, 0.009, 0.05, 0.004)
            box(stripe, 0, 0.22, 0.074, 2.01, 0.326, 0.004, 0.027)
            text(
                paper,
                -0.594,
                0.217,
                0.078,
                ["ASTRO", "VUE", "REACT"][i],
                0.223,
                spacing=1.13,
            )
            text(paper, 0.763, 0.218, 0.078, "0" + str(3 - i), 0.218, "consolab.ttf")
            text(
                letterpress,
                0,
                -0.283,
                0.074,
                "enkada.dev",
                0.435,
                "segoeuib.ttf",
                0.953,
            )
            for k in range(2):
                box(stripe, 0, -0.547 - k * 0.235, 0.074, 1.84, 0.012, 0.002)
            text(
                letterpress,
                0.646,
                -0.998,
                0.074,
                ["2025", "SPA", "2023"][i],
                0.248,
                "consolab.ttf",
            )
            rng = Random(865 + i)
            x = -0.916
            while x < 0.121:
                w = rng.choice((0.009, 0.012, 0.024, 0.034))
                box(letterpress, x, -0.998, 0.074, w, 0.188, 0.002)
                x += w + rng.uniform(0.007, 0.024)
            for k, ink in enumerate((stripe, m.mint, shells[2])):
                box(ink, 0, -1.19 - 0.049 * k, 0.074, 1.998, 0.047, 0.002)
    studio(21, 21, (0.39, 0.93, 1), occupancy=0.902)


def commuter(m):
    """A one-car model built from the same cab geometry as the passing train."""
    import railcars as rail

    f = rail.Finish()
    # The model is viewed under a broad gallery key rather than at night.
    # Use a satin stripe so the softbox does not bleach the green paint.
    f.teal = paint("Satin stripe", (0.002, 0.368, 0.227), 0.37, 0.082, 0.08)
    b = rail.Batch()
    rail.cab_body(b, f, False)
    rail.body(b, f, True)
    rail.windows(b, f, True, False)
    rail.passengers(b, f, True, 179)
    rail.pantograph(b, f, 6.43, 1)
    z = 2.285
    front = -rail.SPAN / 2 - 0.138
    new_object(b.mesh("Model carriage"), (0, front, z))
    bogie, wheel = rail.running_gear(f)
    for sign in (-1, 1):
        y = sign * rail.CENTRE - 0.138
        new_object(bogie, (0, y, z))
        for offset in (-0.925, 0.925):
            new_object(wheel, (0, y + offset, z + 0.365))
    # A deep blue cast-resin canal layered into a brass-edged display base.
    water = texture(
        paint("Ripples", (0.009, 0.189, 0.244), 0.148, 0.57, 0.33),
        1.29,
        0.108,
        0.54,
        0.22,
        (0.89, 3, 1),
    )
    block = texture(paint("Stone", (0.244, 0.252, 0.232), 0.61), 3, 0.064, 0.53, 0.27)
    enamel = paint("Viaduct", (0.032, 0.128, 0.145), 0.314, 0.56, 0.27)
    wood = texture(
        paint("Ebonised walnut", (0.101, 0.055, 0.033), 0.37),
        2.71,
        0.003,
        0.48,
        0.42,
        (1, 0.1, 3),
    )
    box(wood, 0, 0, -0.478, 5.92, 14.57, 0.54, 0.524, 0.116)
    box(m.gold, 0, 0, -0.246, 5.923, 14.58, 0.096, 0.54, 0.034)
    box(m.gun, 0, 0, -0.143, 5.84, 14.5, 0.14, 0.53, 0.046)
    box(water, 0, 0, -0.047, 5.69, 14.34, 0.235, 0.47, 0.087)
    for sign in (-1, 1):
        y = sign * 4.68
        for mat, z0, w, d, h in (
            (m.gun, 0.18, 4.52, 1.56, 0.34),
            (block, 0.62, 4.18, 1.32, 0.56),
            (m.steel, 0.934, 4.41, 1.43, 0.107),
            (block, 1.061, 4.56, 1.62, 0.16),
        ):
            box(mat, 0, y, z0, w, d, h, 0.064, 0.039)
        for side in (-1, 1):
            x = side * 1.72
            box(m.gun, x, y, 1.209, 0.64, 1.13, 0.171, 0.04, 0.031)
            for dx in (-0.265, 0.265):
                line(
                    m.nickel,
                    (x + dx, y - 0.53, 1.195),
                    (x + dx, y + 0.53, 1.195),
                    0.039,
                )
        box(m.ink, -2.16, y, 0.641, 0.195, 0.51, 0.444, 0.048, 0.04)
        box(m.signal, -2.27, y, 0.641, 0.033, 0.33, 0.32, 0.015, 0.013)
    box(m.gun, 0, 0, 1.937, 4.06, 13.93, 0.178, 0.133, 0.05)
    for side in (-1, 1):
        x = side * 1.9
        box(enamel, x, 0, 1.567, 0.106, 13.846, 0.656, 0.049, 0.024)
        for z0 in (1.294, 1.839):
            box(m.steel, x, 0, z0, 0.234, 13.9, 0.088, 0.027, 0.02)
        for k in range(13):
            y = (k - 6) * 1.136
            box(enamel, x + side * 0.08, y, 1.56, 0.133, 0.106, 0.54, 0.016, 0.009)
            for dz in (-0.19, 0, 0.19):
                line(
                    m.nickel,
                    (x + side * 0.116, y, 1.56 + dz),
                    (x + side * 0.167, y, 1.56 + dz),
                    0.028,
                )
            if k != 12:
                line(
                    enamel,
                    (x + side * 0.078, y, 1.317),
                    (x + side * 0.078, y + 1.136, 1.81),
                    0.046,
                )
            if k % 4 == 2:
                box(m.ink, x + side * 0.17, y, 1.799, 0.19, 0.44, 0.142, 0.023, 0.023)
                box(m.sun, x + side * 0.265, y, 1.773, 0.04, 0.289, 0.076, 0.01, 0.009)
        for k in range(15):
            y = (k - 7) * 0.98
            line(m.gun, (x, y, 1.99), (x, y, 2.528), 0.034)
        for h in (2.284, 2.507):
            line(m.steel, (x, -6.86, h), (x, 6.86, h), 0.023)
        x = side * 0.801
        box(m.gun, x, 0, 2.165, 0.093, 13.926, 0.173, b=0.017)
        box(m.nickel, x, 0, 2.245, 0.164, 13.93, 0.08, b=0.024)
    for k in range(22):
        y = (k - 10.5) * 0.636
        box(m.rubber, 0, y, 2.066, 2.82, 0.266, 0.129, b=0.027)
        for x in (-0.952, 0.952):
            box(m.steel, x, y, 2.151, 0.127, 0.148, 0.086, b=0.023)
    # Cantilever and insulated contact line, carried on the far edge of the deck.
    y = 2.938
    for sign in (-1, 1):
        box(enamel, 1.92, y + sign * 0.136, 5.082, 0.175, 0.064, 6.17, b=0.014)
    for k in range(12):
        a = (-1) ** k * 0.124
        line(
            m.steel,
            (1.93, y + a, 2.094 + k * 0.506),
            (1.93, y - a, 2.6 + k * 0.506),
            0.028,
        )
    for h in (7.914, 8.225):
        box(m.steel, 0.78, y, h, 2.58, 0.105, 0.093, b=0.016)
    for k in range(6):
        a = k % 2
        line(
            m.gun,
            (-0.463 + 0.399 * k, y, 7.914 + a * 0.311),
            (-0.064 + 0.399 * k, y, 8.225 - a * 0.311),
            0.029,
        )
    for k in range(4):
        cyl(m.ceramic, 0, y, 7.68 + k * 0.062, 0.104, 0.045, 0.011, 24)
    line(m.nickel, (0, -6.79, 7.636), (0, 6.79, 7.636), 0.019)
    for sign in (-1, 1):
        line(m.gun, (0, sign * 6.79, 7.636), (0, y, 8.196), 0.012)
    studio(-61, 14, occupancy=0.9, brightness=0.84)


def terminal(m):
    """The thread tree and per-user hue slider, translated into a desktop CRT."""
    aged = texture(
        paint("Ivory ABS", (0.566, 0.521, 0.401), 0.396), 94, 0.00082, 0.29, 0.087
    )
    shadow = texture(paint("Pebble ABS", (0.219, 0.238, 0.222), 0.403), 84, 0.0011)
    keys = texture(paint("Keys", (0.74, 0.683, 0.529), 0.36), 104, 0.00081)
    yellow = paint("Apricot", (0.917, 0.31, 0.069), 0.35)
    glass = paint("Smoked tube", (0.004, 0.024, 0.036), 0.21, 0.45, 0.32)
    green = paint("Green phosphor", (0.052, 0.852, 0.513), 0.3, glow=1.65)
    dim = paint("Dim phosphor", (0.031, 0.153, 0.197), 0.29, glow=0.67)
    grey = paint("White phosphor", (0.454, 0.827, 0.779), 0.32, glow=0.87)
    lilac = paint("Ghost purple", (0.483, 0.356, 0.996), 0.28, glow=1.4)
    amber = paint("Amber phosphor", (0.936, 0.469, 0.085), 0.3, glow=1.48)
    for sign in (-1, 1):
        box(m.rubber, sign * 1.12, -0.33, 0.04, 0.45, 0.53, 0.077, 0.064, 0.021)
    box(shadow, 0, 0.1, 0.152, 3.015, 1.679, 0.211, 0.152, 0.049)
    box(m.gun, 0, 0.11, 0.264, 2.788, 1.534, 0.08, 0.173, 0.022)
    with local(0, 0, 0.293, rx=-3):
        panel(aged, 0, 0.407, 1.241, 3.594, 2.483, 1.98, 0.231, 0.111)
        panel(m.gun, 0, -0.583, 1.241, 3.546, 2.446, 0.091, 0.205, 0.018)
        panel(aged, 0, -0.753, 1.241, 3.635, 2.537, 0.36, 0.25, 0.079)
        panel(shadow, -0.361, -0.921, 1.276, 2.627, 2.162, 0.094, 0.224, 0.036)
        panel(m.ink, -0.361, -0.966, 1.276, 2.521, 2.067, 0.049, 0.218, 0.019)
        # A curved tube. The luminous pixels follow the same convex surface
        # as the glass, including under grazing-angle studio reflections.
        with local(-0.361, -0.994, 1.276, rx=90):

            def screen(mat, x, y, w, h, r=0.015, dz=0.005, lines=4):
                verts, faces = [], []
                n = max(4, round(w * 25))
                for j in range(lines + 1):
                    v = h * (j / lines - 0.5)
                    d = max(0, abs(v) + r - h / 2)
                    reach = w * 0.5 - r + sqrt(max(0, r * r - d * d))
                    for i in range(n + 1):
                        u = x + reach * (2 * i / n - 1)
                        t = y + v
                        verts.append(
                            (
                                u,
                                t,
                                dz
                                + 0.145 * (1 - (u / 1.26) ** 2) * (1 - (t / 1.03) ** 2),
                            )
                        )
                        if i and j:
                            a = j * (n + 1) + i
                            faces.append((a - n - 2, a - n - 1, a, a - 1))
                geo(mat, verts, faces, smooth=True)

            screen(glass, 0, 0, 2.477, 2.026, 0.217, 0, 84)
            screen(dim, 0, 0.749, 2.233, 0.297, 0.072, 0.005, 16)
            for i, mat in enumerate((lilac, amber, green)):
                screen(mat, -0.994 + i * 0.14, 0.75, 0.085, 0.085, 0.042, 0.011, 14)
            screen(grey, 0.159, 0.757, 0.791, 0.043, 0.018, 0.012)
            for i in range(3):
                screen(
                    green,
                    0.894 + 0.062 * i,
                    0.754,
                    0.033,
                    0.039 + 0.036 * i,
                    0.014,
                    0.011,
                )
            for i, mat in enumerate((green, lilac, amber)):
                x, y = -0.914 + i * 0.249, 0.343 - i * 0.441
                screen(mat, x, y, 0.247, 0.245, 0.097, 0.009, 18)
                screen(glass, x, y + 0.033, 0.081, 0.081, 0.039, 0.017, 12)
                screen(glass, x, y - 0.054, 0.132, 0.066, 0.032, 0.017, 12)
                screen(mat, x + 0.478, y + 0.079, 0.437, 0.048, 0.019)
                screen(
                    grey,
                    x + 0.856 - i * 0.109,
                    y - 0.024,
                    1.221 - i * 0.213,
                    0.044,
                    0.019,
                )
                screen(
                    dim,
                    x + 0.718 - i * 0.084,
                    y - 0.118,
                    0.939 - i * 0.166,
                    0.041,
                    0.016,
                )
                if i < 2:
                    screen(dim, x, y - 0.332, 0.019, 0.324, 0.009)
                    screen(dim, x + 0.041, y - 0.49, 0.098, 0.019, 0.009)
            screen(green, 0.173, -0.822, 1.615, 0.025, 0.01)
            screen(green, 1.008, -0.79, 0.042, 0.107)
            for i in range(87):
                screen(m.ink, 0, -0.94 + i * 0.0219, 2.226, 0.0024, 0, 0.015, 1)
        # Control panel and radial colour selector.
        panel(shadow, 1.306, -0.936, 1.284, 0.721, 2.061, 0.026, 0.13, 0.008)
        panel(aged, 1.306, -0.951, 1.284, 0.687, 2.028, 0.028, 0.113, 0.008)
        for i in range(8):
            panel(m.gun, 1.305, -0.969, 2.149 - i * 0.053, 0.477, 0.024, 0.008, 0.012)
        disk(m.gun, 1.305, -0.979, 1.261, 0.318, 0.041, 0.014)
        with local(1.305, -1.014, 1.261, rx=90):
            for i in range(54):
                hue = hsv_to_rgb(i / 54, 0.919, 0.94)
                enamel = paint(
                    "Spectrum", tuple(c**1.65 for c in hue), 0.278, 0.16, 0.28, 0.094
                )
                a, b = i * tau / 54, (i + 1.013) * tau / 54
                path = [
                    (r * cos(v), r * sin(v))
                    for r, v in ((0.198, a), (0.304, a), (0.304, b), (0.198, b))
                ]
                prism(enamel, path, 0.027, 0.001)
            cyl(m.gun, 0, 0, 0.076, 0.217, 0.151, 0.023)
            for i in range(32):
                with local(rz=360 * i / 32):
                    box(m.steel, 0, 0.214, 0.072, 0.017, 0.024, 0.104, 0.007, 0.004)
            cyl(m.nickel, 0, 0, 0.149, 0.202, 0.014, 0.006)
            cyl(m.gun, 0, 0, 0.159, 0.192, 0.023, 0.009)
            with local(rz=78):
                box(m.white, 0, 0.122, 0.173, 0.022, 0.107, 0.005, 0.009, 0.001)
        label(m.gun, 1.304, -0.969, 0.819, "HUE", 0.097, spacing=1.31)
        panel(m.gun, 1.203, -0.976, 0.519, 0.348, 0.217, 0.041, 0.044, 0.012)
        panel(yellow, 1.203, -1.013, 0.519, 0.291, 0.172, 0.072, 0.041, 0.018)
        disk(m.ink, 1.528, -0.98, 0.509, 0.060, 0.036, 0.009)
        disk(m.signal, 1.528, -1.002, 0.509, 0.037, 0.023, 0.007)
        for i in range(19):
            y = -0.354 + i * 0.079
            box(shadow, 0.255, y, 2.484, 1.981, 0.039, 0.006, 0.019)
            box(m.gun, 1.798, y, 1.889, 0.011, 0.035, 0.651, 0.006, 0.004)
            box(shadow, 1.798, y, 0.629, 0.011, 0.035, 0.217, 0.006, 0.004)
        for i in range(2):
            with local(1.803, 0.934 - i * 0.999, 1.177, rz=90):
                screw(m, i * 0.05, 0, 0, 0.049, 32 * i)
    with local(-0.395, -1.737, 0.124, rx=6, rz=8):
        box(m.gun, 0, 0, -0.045, 2.687, 1.031, 0.126, 0.114, 0.046)
        box(aged, 0, 0, 0.035, 2.728, 1.067, 0.129, 0.114, 0.037)
        box(m.rubber, 0, 0, 0.099, 2.559, 0.899, 0.018, 0.044, 0.006)
        legends = ("1234567890-=", "QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM")
        for i, row in enumerate(
            (
                (1,) * 13,
                (1.33,) + (1,) * 10 + (1.67,),
                (1.57,) + (1,) * 9 + (2.43,),
                (2,) + (1,) * 7 + (1,) * 4,
                (1, 1.31, 1.31, 5.38, 1, 1, 1, 1),
            )
        ):
            x = -1.237
            for j, u in enumerate(row):
                w = u * 0.19
                y = 0.356 - i * 0.178
                mat = keys if u == 1 else shadow
                if (i, j) in ((0, 0), (2, 10)):
                    mat = yellow
                if (i, j) == (4, 3):
                    mat = m.teal
                box(
                    mat,
                    x + w / 2,
                    y,
                    0.156,
                    w - 0.012,
                    0.166,
                    0.117,
                    0.022,
                    0.016,
                    0.018,
                )
                if i < 4 and 0 < j <= len(legends[i]):
                    text(
                        m.ink,
                        x + w / 2,
                        y,
                        0.216,
                        legends[i][j - 1],
                        0.072,
                        "consolab.ttf",
                        depth=0.00034,
                    )
                x += w
    with local(1.526, -1.32, 0.031, rz=-14):
        box(m.rubber, 0, 0, 0.056, 0.592, 0.885, 0.11, 0.191, 0.031)
        box(aged, 0, 0, 0.162, 0.613, 0.907, 0.229, 0.191, 0.096, 0.008)
        for sign in (-1, 1):
            box(shadow, sign * 0.134, 0.176, 0.269, 0.249, 0.328, 0.04, 0.068, 0.017)
    wire(
        shadow,
        [
            (1.61, -0.95, 0.145),
            (1.964, -0.49, 0.066),
            (2.251, 0.426, 0.068),
            (2.12, 0.896, 0.062),
            (1.72, 1.16, 0.33),
        ],
        0.027,
        bend=True,
    )
    soft(
        (-0.57, -1.35, 1.089), (-0.32, -1.76, 0.11), (0.086, 0.95, 0.818), 8, 1.79, 0.23
    )
    studio(27, 18, (0.546, 0.689, 1), occupancy=0.902)


def phone_display(m, w, h):
    """The portrait on this screen uses the café's transparent model artwork."""
    oled = paint("OLED", (0.017, 0.041, 0.054), 0.228, 0.12, 0.17, 0.23)
    typeface = paint("Type", (0.874, 0.924, 0.928), 0.35, glow=0.85)
    accent = paint("Active", (0.102, 0.862, 0.734), 0.29, glow=1.3)
    plane = paint("Messenger", (0.027, 0.43, 0.704), 0.31, glow=0.74)
    box(oled, 0, 0, 0, w, h, 0.018, 0.18, 0.006)
    # Amber lights from the pendant fixtures, falling out of focus behind Sara.
    photo = paint("Warm café", (0.083, 0.041, 0.035), 0.321, 0, 0.087, 0.48)
    box(photo, 0, 0.144, 0.012, w - 0.058, h - 0.686, 0.006, 0.136)
    for i, c in enumerate(
        ((0.137, 0.07, 0.029), (0.211, 0.092, 0.032), (0.441, 0.207, 0.061))
    ):
        mat = paint("Bokeh", c, 0.29, glow=0.79)
        for x, y, r in (
            (-0.597, 0.397, 0.077),
            (-0.49, 0.918, 0.052),
            (0.571, 0.415, 0.04),
            (0.517, 0.714, 0.097),
            (-0.574, 0.837, 0.109),
            (0.531, -0.287, 0.107),
            (-0.626, -0.451, 0.039),
            (0.582, 0.892, 0.038),
            (-0.532, 0.179, 0.046),
            (-0.618, -0.716, 0.058),
            (0.629, -0.029, 0.032),
        )[i::3]:
            cyl(mat, x, y, 0.016 + i * 0.0007, r, 0.0018, 0.0002)
    portrait = paint("Window seat", (0.003, 0.005, 0.009), 0.54, glow=1.61)
    tree = portrait.node_tree
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(root / "art/sara.webp"), check_existing=True)
    bsdf = tree.nodes["Principled BSDF"].inputs
    tree.links.new(tex.outputs["Color"], bsdf["Emission Color"])
    tree.links.new(tex.outputs["Alpha"], bsdf["Alpha"])
    bsdf["Specular IOR Level"].default_value = 0.072
    # Crop at the waist, retaining the proportions of the model render.
    tw, th = tex.image.size
    top = 1.112
    rw, rh = w - 0.066, 1.966
    rect = [
        (x * rw / 2, top + rh * (y - 1), 0.021)
        for x, y in ((-1, 0), (1, 0), (1, 1), (-1, 1))
    ]
    o = geo(portrait, rect, [(0, 1, 2, 3)])
    uv = o.data.uv_layers.new()
    for datum, (x, y, _) in zip(uv.data, rect):
        datum.uv = (0.49 + x / 1.94, 1 + (y - top) / 1.94 * tw / th)
    # Polished glass border and the camera island.
    box(m.black, 0, 1.284, 0.031, 0.491, 0.126, 0.017, 0.063, 0.004)
    cyl(m.gun, 0.153, 1.284, 0.047, 0.046, 0.017, 0.005)
    cyl(plane, 0.153, 1.287, 0.056, 0.021, 0.005)
    for x in (-0.596, -0.519, -0.442):
        cyl(typeface, x, 1.284, 0.019, 0.016, 0.009)
    box(accent, 0.519, 1.284, 0.018, 0.164, 0.052, 0.009, 0.021)
    box(oled, 0, -1.087, 0.026, w - 0.063, 0.53, 0.013, 0.111)
    cyl(plane, -0.466, -1.073, 0.043, 0.174, 0.018, 0.01)
    with local(-0.466, -1.07, 0.053, rz=8):
        prism(
            typeface,
            [
                (-0.134, 0.006),
                (-0.06, -0.029),
                (0.059, 0.046),
                (-0.021, -0.054),
                (0.068, -0.113),
                (0.109, 0.098),
            ],
            0.006,
            0.002,
        )
    text(typeface, -0.054, -0.996, 0.043, "Sara", 0.214)
    text(accent, -0.026, -1.177, 0.043, "typing", 0.132, "segoeui.ttf")
    for i in range(3):
        cyl(accent, 0.175 + i * 0.064, -1.17 + 0.018 * (i == 1), 0.047, 0.015, 0.006)
    box(typeface, 0, -1.347, 0.029, 0.544, 0.019, 0.007, 0.008)


def latte(m):
    """Thrown cup, footed saucer and hand-poured tulip rosette."""
    glaze = texture(
        paint("Celadon", (0.138, 0.42, 0.332), 0.24, 0.026, 0.64),
        74,
        0.0026,
        0.26,
        0.109,
    )
    ivory = texture(
        paint("Foam", (0.919, 0.756, 0.532), 0.491), 126, 0.0026, 0.33, 0.15
    )
    coffee = texture(
        paint("Crema", (0.269, 0.083, 0.012), 0.266, 0.025, 0.13), 4, 0.0016, 0.27, 0.25
    )
    pale = paint("Roast", (0.405, 0.16, 0.042), 0.359)
    # Outer wall, lip and inner glaze are formed on the same axis.
    lathe(
        m.ceramic,
        [
            (0.001, 0),
            (0.667, 0),
            (0.726, 0.025),
            (0.853, 0.036),
            (1.205, 0.122),
            (1.262, 0.147),
            (1.285, 0.176),
            (1.269, 0.207),
            (1.222, 0.218),
            (1.08, 0.187),
            (0.889, 0.138),
            (0.728, 0.104),
            (0.58, 0.095),
            (0.001, 0.095),
        ],
    )
    ring(m.gold, 0, 0, 0.19, 1.277, 0.014)
    lathe(
        glaze,
        [
            (0.001, 0.099),
            (0.521, 0.099),
            (0.591, 0.124),
            (0.617, 0.156),
            (0.62, 0.226),
            (0.657, 0.268),
            (0.724, 0.311),
            (0.807, 0.438),
            (0.873, 0.617),
            (0.91, 0.855),
            (0.929, 1.119),
            (0.937, 1.366),
            (0.937, 1.414),
            (0.929, 1.468),
            (0.913, 1.493),
            (0.882, 1.504),
            (0.854, 1.493),
            (0.838, 1.458),
            (0.834, 1.376),
            (0.812, 0.976),
            (0.77, 0.619),
            (0.65, 0.397),
            (0.566, 0.355),
            (0.001, 0.35),
        ],
        144,
    )
    ring(m.gold, 0, 0, 1.472, 0.919, 0.017)
    ring(m.green, 0, 0, 0.197, 0.62, 0.021)
    for i in range(27):
        t = i / 27
        radius = 0.909 + 0.025 * (1 - (1 - t) ** 2)
        ring(glaze, 0, 0, 0.889 + t * 0.452, radius, 0.0048)
    with local(rz=16):
        wire(
            glaze,
            [
                (-0.855, 0, 1.197),
                (-1.229, 0, 1.279),
                (-1.449, 0, 1.137),
                (-1.453, 0, 0.828),
                (-1.191, 0, 0.565),
                (-0.803, 0, 0.491),
            ],
            0.112,
            bend=True,
        )
        for x, z in ((-0.928, 1.201), (-0.851, 0.499)):
            oval(glaze, x, 0, z, 0.138, 0.133, 0.122)
    cyl(coffee, 0, 0, 1.389, 0.842, 0.037, 0.014, 120)
    ring(pale, 0, 0, 1.408, 0.819, 0.013)
    ring(ivory, 0, 0, 1.407, 0.832, 0.007)
    with local(rz=27):
        for j in range(9):
            y = -0.371 + j * 0.102
            w = sqrt(max(0.01, 0.294 - (y - 0.02) ** 2)) * (1.021 - 0.028 * j)
            for s in (-1, 1):
                leaf = []
                for k in range(48):
                    v = tau * k / 48
                    t = (1 - cos(v)) * 0.5
                    leaf.append(
                        (s * t * w, y - 0.167 * t + 0.327 * t * t + sin(v) * 0.043)
                    )
                with local(0, 0, 1.409 + j * 0.00048):
                    prism(ivory, leaf[::s], 0.001)
        crown = []
        for i in range(72):
            t = -tau * i / 72
            crown.append(
                (
                    0.109 * sin(t) ** 3,
                    0.493
                    + 0.008
                    * (13 * cos(t) - 5 * cos(2 * t) - 2 * cos(3 * t) - cos(4 * t)),
                )
            )
        with local(0, 0, 1.414):
            prism(ivory, crown, 0.001)
        with local(0, 0, 1.415):
            prism(
                ivory,
                [
                    (-0.025, 0.478),
                    (-0.017, -0.354),
                    (0, -0.624),
                    (0.019, -0.353),
                    (0.018, 0.478),
                ],
                0.001,
            )
        rng = Random(82)
        for i in range(81):
            t = rng.uniform(-pi, pi)
            d = rng.uniform(0.719, 0.817)
            r = rng.uniform(0.0028, 0.012)
            cyl(
                pale if i % 7 else ivory,
                cos(t) * d,
                sin(t) * d,
                1.407,
                r,
                0.002,
                0.0005,
                12,
            )


def sara(m):
    # A phone stand and the cup share a low serving tray. The embedded spare
    # SIM and the brass eject pin refer to Kirill's second number.
    wood = texture(
        paint("Oiled oak", (0.271, 0.129, 0.054), 0.362, 0.037, 0.19),
        6,
        0.0017,
        0.26,
        0.37,
        (0.16, 3, 7),
    )
    graphite = texture(
        paint("Deep green leather", (0.024, 0.081, 0.072), 0.573), 138, 0.002, 0.31
    )
    box(m.walnut, 0, 0, 0.092, 5.811, 2.994, 0.184, 0.582, 0.068)
    box(wood, 0, 0, 0.173, 5.803, 2.981, 0.148, 0.577, 0.052)
    box(m.gold, 0, 0, 0.246, 5.623, 2.796, 0.018, 0.479, 0.005)
    box(graphite, 0, 0, 0.257, 5.593, 2.769, 0.018, 0.47, 0.005)
    wire(m.green, [(x, y, 0.267) for x, y in rounded(5.491, 2.664, 0.443)], 0.007, True)
    with local(-1.121, 0.134, 0.267):
        latte(m)
    with local(1.318, 0.22, 0.266, rz=-5):
        box(m.gun, 0, 0.08, 0.107, 1.99, 1.288, 0.199, 0.221, 0.044)
        box(m.gold, 0, 0.075, 0.174, 1.979, 1.28, 0.04, 0.218, 0.013)
        box(m.teal, 0, 0.071, 0.222, 1.973, 1.274, 0.079, 0.208, 0.027)
        box(m.black, 0, -0.013, 0.26, 1.654, 0.366, 0.022, 0.1, 0.009)
        with local(0, 0.27, 0.786, rx=-11):
            panel(m.gun, 0, 0, 0, 1.226, 1.083, 0.185, 0.126, 0.044)
        with local(0, -0.067, 0.268, rx=-11):
            panel(m.nickel, 0, 0, 1.521, 1.668, 3.045, 0.172, 0.236, 0.049)
            panel(m.ink, 0, -0.072, 1.521, 1.646, 3.029, 0.05, 0.22, 0.019)
            panel(m.black, 0, -0.103, 1.521, 1.615, 2.992, 0.027, 0.207, 0.01)
            for z in (1.8, 2.171):
                panel(m.steel, -0.835, 0.003, z, 0.046, 0.272, 0.091, 0.022, 0.008)
            with local(0, -0.121, 1.521, rx=90):
                phone_display(m, 1.524, 2.901)
        panel(m.teal, 0, -0.178, 0.313, 1.662, 0.129, 0.108, 0.042, 0.026)
        panel(m.signal, 0, -0.238, 0.305, 0.146, 0.024, 0.016, 0.012)
    with local(0.733, -0.97, 0.291, rz=19):
        prism(
            m.ceramic,
            [
                (-0.312, -0.215),
                (0.311, -0.215),
                (0.311, 0.108),
                (0.211, 0.215),
                (-0.312, 0.215),
            ],
            0.048,
            0.013,
        )
        box(m.gun, -0.028, -0.005, 0.027, 0.467, 0.334, 0.016, 0.072, 0.005)
        box(m.gold, -0.028, -0.005, 0.038, 0.449, 0.321, 0.011, 0.068, 0.004)
        for side in (-1, 1):
            box(m.gun, -0.028 + side * 0.078, -0.004, 0.044, 0.014, 0.317, 0.005, 0.002)
            for y in (-0.056, 0.056):
                box(m.gun, -0.028 + side * 0.151, y, 0.044, 0.146, 0.014, 0.006, 0.004)
        box(m.gun, -0.027, 0, 0.047, 0.153, 0.102, 0.008, 0.024)
        box(m.gold, -0.027, 0, 0.052, 0.126, 0.079, 0.004, 0.017)
    with local(1.784, -0.905, 0.286, rz=-14):
        wire(
            m.nickel, [(x, y, 0) for x, y in rounded(0.511, 0.183, 0.091)], 0.019, True
        )
        line(m.nickel, (-0.627, 0, 0), (-0.25, 0, 0), 0.018)
    studio(-19, 22, (0.995, 0.611, 0.354), occupancy=0.908, brightness=0.954)


def star(mat, x, y, z, outer, inner, points=5, d=0.031, b=0.006):
    path = []
    for i in range(2 * points):
        a = pi / 2 + pi * i / points
        r = inner if i % 2 else outer
        path.append((r * cos(a), r * sin(a)))
    with local(x, y, z):
        prism(mat, path, d, b)


def medal(m, purple, gold, dark):
    """Medal with struck rays, beaded rim, laurels and a cushion-cut stone."""
    bronze = texture(
        paint("Antique gold", (0.447, 0.19, 0.037), 0.31, 0.741),
        65,
        0.00061,
        0.29,
        0.221,
    )
    violet = paint("Violet enamel", (0.084, 0.036, 0.164), 0.216, 0.36, 0.71)
    gem = paint("Amethyst", (0.313, 0.056, 0.627), 0.142, 0.512, 0.72, glow=0.116)
    rhodium = paint("Pale facets", (0.566, 0.251, 0.932), 0.178, 0.329, 0.59)
    for i in range(48):
        with local(rz=7.5 * i):
            box(bronze, 0, 1.065, 0, 0.088, 0.074, 0.149, 0.023, 0.013)
    cyl(gold, 0, 0, 0, 1.077, 0.219, 0.039, 144)
    cyl(bronze, 0, 0, 0.116, 1.021, 0.067, 0.024, 144)
    cyl(violet, 0, 0, 0.142, 0.949, 0.031, 0.011, 144)
    for r, z, t in (
        (1.046, 0.102, 0.018),
        (0.981, 0.148, 0.014),
        (0.942, 0.149, 0.022),
        (0.596, 0.154, 0.011),
    ):
        ring(gold, 0, 0, z, r, t)
    for i in range(80):
        a = i * tau / 80
        oval(gold, cos(a) * 1.007, sin(a) * 1.007, 0.143, 0.019, 0.019, 0.018, 12)
    # Punched laurel sprays are subtly tilted, so the two sides catch different lights.
    for sign in (-1, 1):
        wire(
            gold,
            [
                (sign * 0.766 * sin(a * 0.042), -0.775 * cos(a * 0.042), 0.189)
                for a in range(52)
            ],
            0.021,
        )
        for i in range(10):
            a = 0.165 + i * 0.193
            heading = a * 180 / pi if sign > 0 else 180 - a * 180 / pi
            for side in (-1, 1):
                with local(
                    sign * 0.763 * sin(a),
                    -0.775 * cos(a),
                    0.189,
                    rz=heading + side * 36 - 44,
                    rx=7,
                ):
                    p = [
                        (0, -0.013),
                        (0.108, 0.081),
                        (0.138, 0.142),
                        (0.073, 0.123),
                        (0.024, 0.068),
                    ]
                    with local(ry=-11):
                        prism(gold, p, 0.038, 0.009)
    for i in range(3):
        with local(rz=(i - 1) * 23):
            star(
                gold,
                0,
                0.758,
                0.181,
                0.144 if i == 1 else 0.102,
                0.062 if i == 1 else 0.043,
            )
    star(bronze, 0, -0.036, 0.189, 0.657, 0.449, 8, 0.066, 0.017)
    star(gold, 0, -0.036, 0.231, 0.636, 0.407, 8, 0.067, 0.017)
    star(m.gold, 0, -0.036, 0.267, 0.518, 0.39, 8, 0.062, 0.015)
    # The cut stone has a raised table and alternating bezel facets.
    with local(0, -0.036, 0.296):
        cyl(bronze, 0, 0, 0, 0.421, 0.123, 0.032, 8)
        cyl(gold, 0, 0, 0.059, 0.399, 0.06, 0.017, 8)
        rings = [
            [
                (r * cos(tau * i / 8 + twist), r * sin(tau * i / 8 + twist), z)
                for i in range(8)
            ]
            for r, z, twist in (
                (0.363, 0.084, 0),
                (0.312, 0.163, pi / 8),
                (0.203, 0.215, 0),
            )
        ]
        for i in range(8):
            j = (i + 1) % 8
            for a, b in zip(rings, rings[1:]):
                geo(gem, [a[i], a[j], b[i]], [(0, 1, 2)])
                geo((gem, rhodium, violet, gem)[i % 4], [b[j], b[i], a[j]], [(0, 1, 2)])
        geo(gem, rings[-1], [range(8)])
    with local(0, 1.07, -0.021):
        ring(gold, 0, 0.085, 0, 0.113, 0.044)
        box(gold, 0, 0.244, 0, 0.674, 0.082, 0.084, 0.031, 0.012)
    # A folded grosgrain ribbon falls away behind the eye.
    for side in (-1, 1):
        with local(side * 0.094, 1.335, -0.04 + side * 0.021, rz=-side * 27):
            path = [
                (-0.148, 0),
                (0.154, 0),
                (0.154, 0.721),
                (0.008, 0.634),
                (-0.148, 0.721),
            ]
            prism(purple, path, 0.047, 0.009)
            for x in (-0.11, 0.116):
                box(gold, x, 0.343, 0.024, 0.021, 0.657, 0.009, 0.006)
            for k in range(37):
                box(dark, 0, k * 0.016 + 0.013, 0.024, 0.174, 0.0037, 0.003, 0.001)


def rating(m):
    """DotaN's starting rating on a mechanical split-flap board."""
    navy = texture(
        paint("Ink lacquer", (0.042, 0.039, 0.106), 0.31, 0.251, 0.39),
        86,
        0.00081,
        0.24,
        0.093,
    )
    purple = texture(
        paint("Grosgrain", (0.169, 0.071, 0.396), 0.54),
        163,
        0.0015,
        0.33,
        0.23,
        (0.14, 1, 1),
    )
    gold = texture(
        paint("Coin gold", (0.926, 0.555, 0.178), 0.235, 0.844, 0.22),
        98,
        0.0008,
        0.16,
        0.098,
    )
    dark = paint("Flap", (0.013, 0.014, 0.028), 0.446, 0.057)
    card = paint("Lower flap", (0.026, 0.028, 0.052), 0.43, 0.04)
    number = paint("Letterpress", (0.939, 0.871, 0.708), 0.46, 0.01, glow=0.164)
    with local(-0.884, 0.036, 0, rz=6):
        for x in (-1.823, 1.823):
            box(m.gun, x, 0.077, 0.071, 0.416, 1.24, 0.139, 0.108, 0.027)
            box(gold, x, 0.077, 0.133, 0.418, 1.181, 0.065, 0.114, 0.021)
            panel(m.gun, x, 0.071, 0.845, 0.167, 1.452, 0.239, 0.074, 0.039)
            panel(m.gold, x, 0.071, 1.528, 0.192, 0.443, 0.324, 0.084, 0.031)
            with local(
                x - 0.063 if x < 0 else x + 0.061, 0.059, 1.52, rz=90 if x > 0 else -90
            ):
                disk(gold, 0, 0, 0, 0.193, 0.309, 0.021)
                disk(navy, 0, -0.167, 0, 0.139, 0.049, 0.016)
                screw(m, 0, -0.197, 0, 0.077, 30)
        with local(0, 0.067, 1.538, rx=-6):
            panel(navy, 0, 0, 0, 3.535, 2.303, 0.847, 0.263, 0.102)
            panel(gold, 0, -0.328, 0, 3.537, 2.305, 0.047, 0.263, 0.014)
            panel(m.gun, 0, -0.43, -0.1, 3.187, 1.668, 0.053, 0.138, 0.016)
            panel(m.ink, 0, -0.454, -0.1, 3.145, 1.615, 0.035, 0.114, 0.011)
            for i, ch in enumerate("500"):
                x = (i - 1) * 1.018
                for sign, mat in ((1, dark), (-1, card)):
                    panel(
                        mat,
                        x,
                        -0.481,
                        -0.1 + sign * 0.379,
                        0.966,
                        0.732,
                        0.067,
                        0.061,
                        0.014,
                    )
                label(
                    number, x, -0.521, -0.244, ch, 1.731, "bahnschrift.ttf", depth=0.003
                )
                panel(m.rubber, x, -0.533, -0.1, 0.986, 0.022, 0.013, 0.002)
                for side in (-1, 1):
                    panel(
                        m.steel,
                        x + side * 0.476,
                        -0.541,
                        -0.1,
                        0.074,
                        0.172,
                        0.028,
                        0.022,
                        0.008,
                    )
                    panel(
                        m.nickel,
                        x + side * 0.477,
                        -0.558,
                        -0.1,
                        0.043,
                        0.039,
                        0.013,
                        0.018,
                    )
            label(gold, 0, -0.435, 0.903, "RATING", 0.188, spacing=1.48, depth=0.006)
            for sign in (-1, 1):
                with local(sign * 0.831, -0.435, 0.901, rx=90):
                    star(gold, 0, 0, 0, 0.083, 0.041, 5, 0.02, 0.004)
                panel(gold, sign * 1.204, -0.435, 0.9, 0.455, 0.014, 0.008, 0.006)
                for z in (-0.959, 0.959):
                    screw(m, sign * 1.539, -0.427, z, 0.044, 43)
                for j in range(5):
                    panel(
                        m.gun,
                        sign * (1.094 + j * 0.086),
                        -0.428,
                        -1.021,
                        0.053,
                        0.081,
                        0.017,
                        0.024,
                    )
            for i in range(19):
                box(dark, (i - 9) * 0.113, 0.065, 1.154, 0.043, 0.391, 0.008, 0.02)
    with local(1.967, -0.758, 1.116, rx=71, rz=-7):
        medal(m, purple, gold, navy)
    studio(20, 18, (0.706, 0.516, 1), occupancy=0.902)


def pass_card(m):
    """Sample campus badge. The barcode and portrait are decorative geometry."""
    orange = texture(
        paint("Woven lanyard", (0.861, 0.243, 0.058), 0.57),
        104,
        0.005,
        0.4,
        0.29,
        (1, 0.24, 1),
    )
    blue = paint("Card face", (0.037, 0.211, 0.309), 0.413, 0.083)
    cream = texture(paint("PVC", (0.811, 0.854, 0.823), 0.353, 0.14, 0.23), 112)
    panel(m.gun, 0, 0.044, -0.026, 1.327, 1.911, 0.089, 0.129, 0.026)
    panel(m.nickel, 0, 0.004, -0.026, 1.31, 1.911, 0.047, 0.124, 0.014)
    panel(cream, 0, -0.025, -0.026, 1.242, 1.846, 0.039, 0.079, 0.011)
    panel(blue, 0, -0.047, 0.62, 1.244, 0.557, 0.009, 0.068)
    panel(blue, 0, -0.048, 0.377, 1.244, 0.13, 0.009, 0.004)
    panel(m.mint, 0, -0.057, 0.325, 1.244, 0.047, 0.006, 0.003)
    label(m.white, 0.088, -0.056, 0.537, "CAMPUS", 0.196, spacing=1.17)
    with local(-0.452, -0.056, 0.526, rx=90):
        prism(
            m.white,
            [(-0.114, 0.029), (0, -0.035), (0.114, 0.029), (0, 0.087)],
            0.006,
            0.002,
        )
        prism(
            m.white,
            [
                (-0.072, -0.037),
                (0, -0.086),
                (0.072, -0.037),
                (0.072, -0.011),
                (0, -0.052),
                (-0.072, -0.011),
            ],
            0.006,
            0.002,
        )
        line(m.white, (0.109, 0.021, 0), (0.109, -0.062, 0), 0.007)
    panel(m.teal, -0.274, -0.052, -0.023, 0.411, 0.468, 0.011, 0.036)
    disk(cream, -0.274, -0.069, 0.043, 0.097, 0.012)
    with local(-0.274, -0.066, -0.196, rx=90):
        p = [(-0.138, -0.014), (0.138, -0.014)]
        p.extend(
            (0.138 * cos(i * pi / 20), 0.118 * sin(i * pi / 20)) for i in range(21)
        )
        prism(cream, p, 0.014)
    label(m.gun, 0.266, -0.054, 0.129, "STUDENT", 0.129)
    for i, w in enumerate((0.428, 0.337, 0.382)):
        panel(m.steel, 0.049 + w / 2, -0.051, 0.004 - i * 0.087, w, 0.029, 0.012, 0.013)
    rng = Random(1337)
    for i in range(41):
        x = -0.49 + i * 0.0245
        panel(
            m.ink,
            x,
            -0.051,
            -0.547,
            rng.choice((0.008, 0.013, 0.021)),
            0.208,
            0.009,
            0.001,
        )
    for x in (-0.439, 0, 0.439):
        panel(blue, x, -0.051, -0.783, 0.092, 0.008, 0.011, 0.004)
    panel(m.gun, 0, -0.053, 0.766, 0.371, 0.097, 0.01, 0.038)
    with local(0, -0.011, 0.82):
        wire(
            m.nickel,
            [
                (-0.122, 0.069, 0),
                (-0.122, -0.099, -0.064),
                (0.122, -0.099, -0.064),
                (0.122, 0.066, 0),
                (0.122, 0.066, 0.192),
                (-0.122, 0.066, 0.192),
            ],
            0.024,
            True,
        )
        panel(m.gun, 0, 0.011, 0.189, 0.256, 0.238, 0.119, 0.047, 0.016)
        disk(m.nickel, 0, -0.053, 0.18, 0.067, 0.039, 0.008)
        wire(
            orange,
            [
                (-0.007, 0.014, 0.261),
                (-0.097, 0.141, 0.461),
                (-0.289, 0.495, 0.467),
                (-0.427, 0.723, 0.267),
                (-0.527, 0.887, -0.246),
            ],
            0.079,
            bend=True,
        )


def turnstile(m):
    counter = texture(
        paint("Graphite terrazzo", (0.086, 0.119, 0.128), 0.416, 0.116),
        39,
        0.008,
        0.57,
        0.34,
    )
    brushed = texture(
        paint("Satin metal", (0.409, 0.503, 0.529), 0.29, 0.806),
        133,
        0.00067,
        0.194,
        0.25,
        (1, 1, 0.05),
    )
    glass = paint("Reading plate", (0.003, 0.017, 0.024), 0.185, 0.49, 0.5)
    glow = paint("Access", (0.011, 0.931, 0.335), 0.26, 0.27, 0.11, 1.72)
    # Section through the floor of a campus lobby.
    box(m.gun, 0, 0, -0.144, 5.34, 3.647, 0.198, 0.257, 0.057)
    box(m.teal, 0, 0, -0.07, 5.34, 3.645, 0.044, 0.238, 0.019)
    box(counter, 0, 0, -0.04, 5.339, 3.638, 0.079, 0.246, 0.024)
    for i in range(3):
        y = -1.411 + i * 0.251
        with local(0.018, y, 0.004):
            prism(
                m.white,
                [
                    (-0.433, -0.146),
                    (0, 0.026),
                    (0.433, -0.146),
                    (0.433, -0.025),
                    (0, 0.149),
                    (-0.433, -0.025),
                ],
                0.007,
                0.002,
            )
    for sign in (-1, 1):
        for i in range(14):
            box(m.gun, sign * 1.889, 1.454 - 0.219 * i, 0.007, 0.39, 0.021, 0.015)
    with local(-1.526, 0.142):
        box(m.gun, 0, 0, 0.092, 1.453, 2.553, 0.184, 0.307, 0.041)
        box(brushed, 0, 0, 1.287, 1.211, 2.392, 2.337, 0.279, 0.043)
        box(m.gun, 0, 0, 2.379, 1.247, 2.418, 0.043, 0.281, 0.012)
        box(m.nickel, 0, 0, 2.517, 1.298, 2.501, 0.25, 0.316, 0.052)
        box(glass, 0, 0, 2.646, 1.156, 2.364, 0.063, 0.272, 0.024)
        for z in (0.274, 2.223):
            box(m.gun, 0, 0, z, 1.229, 2.407, 0.029, 0.279, 0.009)
        # Flush reader, a contactless symbol, and the time from the diploma example.
        box(m.green, 0, -0.533, 2.679, 0.916, 0.796, 0.012, 0.116, 0.005)
        wire(
            glow,
            [(x, y - 0.532, 2.692) for x, y in rounded(0.757, 0.652, 0.083)],
            0.012,
            True,
        )
        for i in range(3):
            r = 0.113 + i * 0.069
            wire(
                m.signal,
                [
                    (r * cos(j * pi / 48) - 0.122, -0.521 + r * sin(j * pi / 48), 2.699)
                    for j in range(-10, 11)
                ],
                0.014,
            )
        text(m.signal, 0, 0.529, 2.683, "14:15", 0.341, "consolab.ttf")
        for i in range(7):
            box(m.gun, 0, 0.098 + i * 0.031, 2.688, 0.74, 0.012, 0.011)
        panel(glass, 0, -1.207, 1.811, 0.639, 0.811, 0.054, 0.118, 0.016)
        with local(0, -1.241, 1.842, rx=90):
            prism(
                glow,
                [
                    (-0.217, 0.007),
                    (-0.087, 0.007),
                    (-0.087, -0.241),
                    (0.087, -0.241),
                    (0.087, 0.007),
                    (0.217, 0.007),
                    (0, 0.254),
                ],
                0.019,
                0.008,
            )
        panel(m.gun, 0, -1.202, 0.879, 0.607, 0.715, 0.029, 0.057, 0.011)
        panel(brushed, 0, -1.221, 0.879, 0.571, 0.678, 0.034, 0.052, 0.011)
        disk(m.gun, 0, -1.241, 0.981, 0.085, 0.025)
        screw(m, 0, -1.253, 0.981, 0.062, 29)
        for i in range(6):
            panel(m.gun, 0, -1.239, 0.783 - 0.038 * i, 0.338, 0.013, 0.009, 0.006)
        for j in (-1, 1):
            for z in (0.358, 2.111):
                screw(m, j * 0.249, -1.198, z, 0.037, j * 38)
        with local(0.612, 0, 1.561, rz=90):
            disk(m.gun, 0, 0, 0, 0.506, 0.122, 0.046)
            disk(m.nickel, 0, -0.066, 0, 0.438, 0.116, 0.048)
            for i in range(8):
                t = i * pi / 4
                screw(m, 0.394 * sin(t), -0.12, 0.394 * cos(t), 0.023)
        # Three arms separated by equal angles around the skew axle.
        with local(0.87, 0, 1.277, ry=-35.264):
            cyl(m.gun, 0, 0, 0.133, 0.328, 0.553, 0.081)
            cyl(m.nickel, 0, 0, -0.158, 0.281, 0.078, 0.031)
            cyl(m.teal, 0, 0, -0.194, 0.197, 0.025, 0.009)
            for i in range(3):
                with local(rz=120 * i, ry=125.264):
                    cyl(m.steel, 0, 0, 0.318, 0.138, 0.331, 0.033)
                    cyl(m.nickel, 0, 0, 0.983, 0.097, 1.454, 0.021)
                    cyl(m.gun, 0, 0, 1.678, 0.099, 0.088, 0.024)
                    for h in (0.415, 1.591):
                        cyl(m.teal, 0, 0, h, 0.103, 0.069, 0.009)
    # Rail opposite, with machined foot flanges.
    for sign in (-1, 1):
        cyl(m.gun, 1.449, sign * 1.114, 0.042, 0.217, 0.084, 0.016)
        cyl(m.steel, 1.449, sign * 1.114, 0.119, 0.148, 0.098, 0.014)
        for i in range(4):
            t = i * pi / 2
            cyl(
                m.nickel,
                1.449 + 0.173 * cos(t),
                sign * 1.114 + 0.173 * sin(t),
                0.098,
                0.023,
                0.021,
                n=6,
            )
    points = [(1.449, -1.114, 0.083)]
    points.extend(
        (1.449, -0.883 - 0.231 * cos(t * pi / 28), 1.639 + 0.231 * sin(t * pi / 28))
        for t in range(15)
    )
    points.extend(
        (1.449, 0.883 + 0.231 * sin(t * pi / 28), 1.639 + 0.231 * cos(t * pi / 28))
        for t in range(15)
    )
    points.append((1.449, 1.114, 0.083))
    wire(m.nickel, points, 0.093)
    line(m.steel, (1.449, -1.103, 0.54), (1.449, 1.103, 0.54), 0.041)
    with local(2.013, -1.34, 0.859, rx=-6, rz=16, scale=0.88):
        pass_card(m)
    studio(31, 21, (0.301, 0.981, 0.858), occupancy=0.896, brightness=0.945)


def landscape(m, x, y, palette, seed):
    """A tiny illustrated print on a day that has a blog entry."""
    rng = Random(seed + 912)
    sky, hill, trees, sun = palette
    with local(x, y, 0.012):
        box(sky, 0, 0, 0, 0.313, 0.248, 0.007, 0.018)
        cyl(sun, rng.uniform(-0.087, 0.093), 0.048, 0.007, 0.037, 0.005, 0.001, 26)
        for k, mat in enumerate((hill, trees)):
            with local(z=0.012 + 0.005 * k):
                path = [(-0.156, -0.113), (0.156, -0.113)]
                for i in range(7):
                    p = rng.uniform(-0.035, 0.069) - k * 0.085
                    path.append((0.156 - i * 0.052, max(-0.098, p)))
                prism(mat, path, 0.002)
        box(trees, 0, -0.106, 0.02, 0.312, 0.034, 0.007, 0.01)


def calendar(m):
    import calendar as dates

    spine = texture(paint("Rust cloth", (0.505, 0.126, 0.041), 0.55), 112, 0.0021, 0.31)
    page = texture(
        paint("Watercolour paper", (0.884, 0.807, 0.669), 0.695), 121, 0.0012, 0.22
    )
    date = paint("Blue ink", (0.039, 0.084, 0.093), 0.716)
    red = paint("Vermilion", (0.668, 0.108, 0.038), 0.616)
    blue = paint("Glacier", (0.117, 0.415, 0.671), 0.63)
    rose = paint("Sunset", (0.874, 0.314, 0.184), 0.6)
    yellow = paint("Late summer", (0.976, 0.588, 0.147), 0.687)
    ocean = paint("Pacific", (0.024, 0.319, 0.316), 0.59)
    sage = paint("Sea mist", (0.332, 0.631, 0.549), 0.7)
    palettes = (
        (blue, ocean, date, yellow),
        (rose, red, date, page),
        (sage, blue, ocean, page),
        (yellow, spine, date, page),
        (blue, rose, date, page),
        (sage, ocean, date, yellow),
    )
    box(spine, 0, 0.079, 0.065, 3.012, 1.314, 0.107, 0.079, 0.022)
    for sign in (-1, 1):
        with local(0, 0.067 + sign * 0.596, 0.076, rx=90 + sign * 13):
            box(spine, 0, 1.308, 0, 3.067, 2.657, 0.095, 0.102, 0.018)
    with local(0, -0.531, 0.079, rx=77):
        for i in range(6):
            box(
                page,
                0,
                1.332 + i * 0.003,
                0.056 + 0.013 * i,
                2.94 - i * 0.003,
                2.513,
                0.012,
                0.053,
                0.002,
            )
        with local(0, 0, 0.136):
            text(red, -0.821, 2.126, 0, "JUNE", 0.369, "segoeuib.ttf", spacing=1.025)
            text(date, 0.905, 2.11, 0, "2022", 0.272, "consolab.ttf", spacing=1.092)
            box(red, 0, 1.927, 0, 2.572, 0.022, 0.006)
            for i, ch in enumerate("MTWTFSS"):
                text(
                    red if i > 4 else date,
                    (i - 3) * 0.366,
                    1.781,
                    0,
                    ch,
                    0.139,
                    "segoeuib.ttf",
                )
            for j, week in enumerate(dates.Calendar().monthdayscalendar(2022, 6)):
                for i, day in enumerate(week):
                    if not day:
                        continue
                    x, y = (i - 3) * 0.366, 1.547 - j * 0.283
                    special = (2, 4, 8, 12, 16, 20, 22, 25, 29)
                    if day in special:
                        landscape(
                            m, x, y, palettes[special.index(day) % len(palettes)], day
                        )
                    else:
                        text(
                            red if i > 4 else date,
                            x,
                            y,
                            0,
                            str(day),
                            0.162,
                            "consolab.ttf",
                        )
            for i in range(12):
                x = (i - 5.5) * 0.229
                cyl(date, x, 2.463, 0.002, 0.06, 0.008)
                ring(m.gold, x, 2.463, 0.011, 0.059, 0.009)
                with local(x, 2.588, -0.103, ry=90):
                    ring(m.gold, 0, 0, 0, 0.171, 0.025)


def quill(mat, base, normal, backward, tangent, rng):
    """Slip-cast overlapping scales, swept up towards the crown and back."""
    sweep = rng.uniform(0.31, 0.36)
    height = rng.uniform(0.251, 0.339)
    girth = rng.uniform(0.123, 0.14)
    verts = []
    n = 12
    for t, w in (
        (0, 0.45),
        (0.172, 0.911),
        (0.357, 1),
        (0.62, 0.751),
        (0.853, 0.394),
        (0.966, 0.176),
        (1, 0.011),
    ):
        middle = (
            base
            + normal * (height * t - 0.078 + 0.031 * sin(t * pi))
            + backward * (t * sweep - 0.061)
        )
        for i in range(n):
            u = tau * i / n
            verts.append(
                middle
                + girth
                * w
                * (tangent * cos(u) + (backward * 0.54 - normal * 0.61) * sin(u))
            )
    faces = []
    for k in range(6):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            faces.append((a, a + n, b + n, b))
    geo(mat, verts, faces, smooth=True)


def hedgehog(m):
    """A small ceramic pencil pot, glazed quills and a hand-painted muzzle."""
    from mathutils import Vector

    cream = texture(
        paint("Cream glaze", (0.807, 0.558, 0.316), 0.323, 0.012, 0.387),
        81,
        0.0016,
        0.16,
    )
    paw = texture(
        paint("Biscuit", (0.522, 0.258, 0.108), 0.381, 0.012, 0.31), 92, 0.0016, 0.128
    )
    pink = paint("Blush", (0.881, 0.293, 0.177), 0.336, 0, 0.34)
    chocolate = paint("Cocoa", (0.065, 0.022, 0.012), 0.327, 0, 0.34)
    glaze = [
        texture(paint("Chestnut %d" % i, c, 0.34, 0.022, 0.231), 71, 0.0016, 0.19)
        for i, c in enumerate(
            (
                (0.168, 0.057, 0.024),
                (0.337, 0.126, 0.038),
                (0.269, 0.084, 0.021),
                (0.21, 0.068, 0.025),
                (0.384, 0.169, 0.057),
                (0.223, 0.067, 0.021),
            )
        )
    ]
    with local(0, 0, 0.958, rx=90):
        lathe(
            cream,
            [
                (0.001, -1.027),
                (0.41, -0.94),
                (0.766, -0.669),
                (0.884, -0.371),
                (0.915, 0.031),
                (0.884, 0.416),
                (0.823, 0.613),
                (0.759, 0.724),
                (0.649, 0.842),
                (0.513, 0.964),
                (0.387, 1.093),
                (0.247, 1.225),
                (0.179, 1.289),
                (0.147, 1.312),
                (0.001, 1.327),
            ],
            128,
        )
    oval(chocolate, 0, 0, 0.966, 0.97, 1.037, 0.955, 72)
    rng = Random(87)
    for i, angle in enumerate(
        (
            0.711,
            0.509,
            0.287,
            0.066,
            -0.166,
            -0.411,
            -0.642,
            -0.871,
            -1.114,
            -1.353,
            -1.571,
        )
    ):
        t, r = sin(angle), cos(angle)
        count = round(24 * r)
        if count <= 2:
            continue
        for j in range(count):
            a = (j + (i % 2) * 0.5) * tau / count + rng.uniform(-0.036, 0.036)
            nx, ny, nz = r * cos(a), -t, r * sin(a)
            if nz < -0.664 or (ny < -0.45 and nz < 0.068):
                continue
            if abs(nx) < 0.286 and nz > 0.771 and 0.087 < ny < 0.613:
                continue
            normal = Vector((nx, ny, nz))
            tangent = Vector((-sin(a), 0, cos(a)))
            backward = Vector((t * cos(a), r, t * sin(a)))
            base = Vector((nx * 0.994, ny * 1.059, 0.97 + nz * 0.99))
            quill(rng.choice(glaze), base, normal, backward, tangent, rng)
    for side in (-1, 1):
        oval(paw, side * 0.601, -0.671, 1.493, 0.19, 0.157, 0.211)
        oval(pink, side * 0.601, -0.804, 1.509, 0.11, 0.041, 0.134)
        oval(m.black, side * 0.407, -1.039, 1.083, 0.103, 0.071, 0.121)
        oval(m.white, side * 0.391, -1.106, 1.131, 0.024, 0.013, 0.024, 20)
        with local(side * 0.507, -0.955, 0.912, rz=side * 45):
            oval(pink, 0, 0, 0, 0.129, 0.033, 0.066)
        oval(paw, side * 0.514, -0.526, 0.211, 0.214, 0.317, 0.196)
        oval(paw, side * 0.532, 0.526, 0.21, 0.206, 0.271, 0.199)
    oval(chocolate, 0, -1.314, 1.01, 0.172, 0.143, 0.135)
    oval(m.white, -0.042, -1.423, 1.065, 0.024, 0.016, 0.016, 24)
    wire(
        chocolate,
        [
            (-0.135, -1.291, 0.825),
            (-0.093, -1.289, 0.788),
            (0, -1.281, 0.763),
            (0.093, -1.289, 0.788),
            (0.135, -1.291, 0.825),
        ],
        0.016,
        bend=True,
    )
    with local(0.018, 0.286, 1.902):
        cyl(chocolate, 0, 0, 0, 0.293, 0.227, 0.029)
        ring(paw, 0, 0, 0.103, 0.27, 0.036)
        cyl(m.ink, 0, 0, 0.103, 0.239, 0.026)
        with local(-0.109, 0, 0.053, ry=-11, rx=4):
            cyl(m.teal, 0, 0, 0.538, 0.083, 1.225, 0.012)
            cyl(m.gold, 0, 0, 1.041, 0.087, 0.033, 0.003)
            cyl(m.gold, 0, 0, 1.157, 0.081, 0.017, 0.007)
            line(m.gold, (0, -0.091, 1.051), (0, -0.091, 0.701), 0.016)
        with local(0.104, 0.022, 0.056, ry=14, rx=-7):
            lead = paint("School yellow", (0.931, 0.374, 0.043), 0.3, 0.063, 0.25)
            cyl(lead, 0, 0, 0.408, 0.084, 0.956, 0.007, 6)
            lathe(m.ceramic, [(0.084, 0.881), (0.021, 1.106), (0.001, 1.107)], 6)
            lathe(m.gun, [(0.024, 1.097), (0.003, 1.152)], 24)


def blog(m):
    with local(-0.976, 0.126, 0.019, rz=2):
        calendar(m)
    with local(1.522, -0.611, 0, rz=-19):
        hedgehog(m)
    studio(11, 15, (1, 0.621, 0.368), occupancy=0.9)


models = {
    "hedgehog": blog,
    "attendance": turnstile,
    "dotan-stats": rating,
    "tg-ai-userbot": sara,
    "enkada-dev": archive,
    "last-train": commuter,
    "web-forum": terminal,
}


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    draft = "--draft" in args
    for slug in [arg for arg in args if arg != "--draft"] or models:
        materials = setup(840, 12) if draft else setup(1440, 80)
        models[slug](materials)
        save(slug, draft)
