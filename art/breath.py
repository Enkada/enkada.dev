"""A hinged paper puppet in the window. Blender renders one cycle through the glass.

The film compositor reuses these exposures with a slightly different tempo each
time. Keep the timing and crop shared between Blender and regular Python.
"""

from math import cos, sin, tau

POSES = 24


def crop(width):
    return tuple(round(p * width / 2560) for p in (2272, 448, 2432, 608))


def phase(t):
    # Five breaths in 22 seconds. A quicker inhale, a long relaxed return.
    clock = 5 * t + 0.063 * sin(tau * t) + 0.035 * sin(2 * tau * t)
    return (clock + 0.058 * (1 - cos(tau * clock))) % 1


def render(scene, path):
    import bpy
    from mathutils import Vector

    r = scene.render
    seat = scene.objects["Window seat"]
    seat.hide_render = True
    top_left = seat.data.vertices[3].co
    span = seat.data.vertices[1].co - top_left
    eye = scene.camera.location

    def panel(name, outline, pivot, depth):
        # Pick out the overlapping paper pieces in the drawing's original
        # 1086 × 1448 coordinates. Project along camera rays so the layers
        # register in the resting pose even though the hinge depths differ.
        def place(x, y):
            point = top_left + Vector((x * span.x / 1086, 0, y * span.z / 1448))
            return point + (point - eye) * (depth / (point.y - eye.y))

        origin = place(*pivot)
        geo = bpy.data.meshes.new(name)
        geo.from_pydata(
            [place(*p) - origin for p in outline],
            [],
            [list(reversed(range(len(outline))))],
        )
        uv = geo.uv_layers.new()
        for item, loop in zip(uv.data, geo.loops):
            x, y = outline[loop.vertex_index]
            item.uv = (x / 1086, 1 - y / 1448)
        geo.materials.append(seat.data.materials[0])
        obj = bpy.data.objects.new(name, geo)
        scene.collection.objects.link(obj)
        obj.location = origin
        return obj

    # The cheek rests on the raised hand. Trace the inside of its cuff
    # down to the lap, then hide the moving shoulder under this edge.
    panel(
        "Resting against the table",
        [
            (0, 0),
            (1086, 0),
            (1086, 566),
            (741, 566),
            (657, 562),
            (606, 600),
            (549, 618),
            (514, 615),
            (518, 676),
            (506, 731),
            (494, 781),
            (481, 853),
            (468, 928),
            (455, 1060),
            (437, 1136),
            (1086, 1136),
            (1086, 1448),
            (0, 1448),
        ],
        (330, 1270),
        -0.02,
    )
    shirt = panel(
        "Breath at the shoulder",
        [
            (409, 563),
            (628, 533),
            (722, 511),
            (1086, 511),
            (1086, 1189),
            (363, 1189),
            (393, 841),
        ],
        (396, 857),
        0.0,
    )
    braid = panel(
        "Loose plait",
        [
            (666, 543),
            (748, 504),
            (782, 585),
            (788, 628),
            (782, 695),
            (771, 720),
            (777, 741),
            (763, 794),
            (771, 811),
            (756, 865),
            (764, 883),
            (753, 919),
            (749, 944),
            (735, 985),
            (739, 1000),
            (761, 1030),
            (770, 1081),
            (742, 1126),
            (709, 1146),
            (704, 1105),
            (697, 1059),
            (718, 998),
            (713, 962),
            (693, 938),
            (687, 895),
            (697, 876),
            (683, 848),
            (687, 803),
            (674, 778),
            (688, 740),
            (666, 690),
            (686, 645),
            (675, 595),
        ],
        (718, 572),
        -0.045,
    )
    for i in range(POSES):
        angle = tau * i / POSES
        lift = 0.5 * (1 - cos(angle))
        # A small pitch towards the table. The end of the braid follows
        # the fabric with a little drag, then settles at the turnaround.
        shirt.rotation_euler = (-0.008 * lift, -0.032 * lift, 0.004 * lift)
        braid.rotation_euler.y = -0.015 * lift * (1 - 0.4 * sin(angle))
        r.filepath = f"{path}{i:02d}"
        bpy.ops.render.render(write_still=True)
