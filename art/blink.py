"""Short, independent eyelid exposures through the café window."""

from math import asin, sin, pi

from timetable import FPS

POSES = 7  # open through fully shut, inclusive
# Fully shut at these times, in seconds. Vary the pause and the slower release.
BLINKS = (
    (1.80, 0.073, 0.165),
    (6.70, 0.095, 0.194),
    (9.93, 0.063, 0.154),
    (15.63, 0.109, 0.220),
    (19.57, 0.070, 0.172),
)


def closure(frame):
    """Zero on the poster and across the loop boundary."""
    for shut, pause, release in BLINKS:
        elapsed = frame / FPS - shut
        if -0.10 < elapsed < pause + release:
            t = min(1.0, 1 + elapsed / 0.10, 1 - (elapsed - pause) / release)
            return t * t * (3 - 2 * t)
    return 0.0


def crop(width):
    return tuple(round(p * width / 2560) for p in (2288, 416, 2368, 480))


def render(scene, path):
    import bpy
    from mathutils import Vector

    seat = scene.objects["Window seat"]
    origin = seat.data.vertices[3].co
    span = seat.data.vertices[1].co - origin
    camera = scene.camera.location

    # Give the sculpted lids the same fill and bounce as the portrait, with
    # a gradient across each lid from the crease to the curled lash edge.
    material = seat.data.materials[0].copy()
    material.name = "Lids behind the glasses"
    tree = material.node_tree
    paint = tree.nodes.new("ShaderNodeVertexColor")
    paint.layer_name = "Makeup"
    image = next(n for n in tree.nodes if n.type == "TEX_IMAGE")
    for link in list(image.outputs["Color"].links):
        tree.links.new(paint.outputs["Color"], link.to_socket)
    for link in list(image.outputs["Alpha"].links):
        link.to_socket.default_value = 1
    tree.nodes.remove(image)

    def pose(amount):
        verts, colors, faces = [], [], []

        # Anatomical landmarks in the 1086 × 1448 drawing. Columns run
        # from the tear duct to the temple, stopping at the loose hair.
        for inner, outer, upper, lower in (
            (461, 395, (406, 381, 383, 393), (406, 412, 422, 403)),
            (543, 629, (399, 367, 373, 380), (399, 405, 405, 380)),
        ):
            for col in range(41):
                u = col / 40
                v = 1 - u
                x = inner * v + outer * u
                taper = sin(pi * u) ** 0.55

                def curve(a, b, c, d):
                    return v**3 * a + 3 * v * u * (v * b + u * c) + u**3 * d

                top, bottom = curve(*upper), curve(*lower)
                # The upper lid sweeps down over the cornea. The lower
                # one rises a little to meet it. Both corners stay pinned.
                radius = 41
                center = (top + bottom) / 2
                angle = asin((bottom - center) / radius)
                meet = angle * 0.76
                high = center + radius * sin((meet + angle) * amount - angle)
                low = center + radius * sin(angle + (meet - angle) * amount)
                fold = top - 13 * taper
                lash = (3.4 + 5.3 * u) * taper
                # The matte shadow continues from the crease to the liner.
                # The temple end sits deeper in shade under the fringe.
                # A break in the mesh between the rims reveals the iris.
                bands = [
                    (fold, 0, (123, 80, 78)),
                    (fold + 2 * taper, 1, (109, 67, 67)),
                    ((fold + high) / 2, 1, (132, 87, 91)),
                    (high - lash, 1, (105, 61, 65)),
                    (high - lash * 0.74, 2, (61, 26, 28)),
                    (high + lash * 0.24, 5, (25, 13, 16)),
                    (high + lash * 0.60, 8, (51, 24, 23)),
                    (low, 1, (100, 54, 51)),
                    (low + 3 * taper, 0, (144, 81, 79)),
                    (bottom + 4 * taper, 0, (144, 81, 76)),
                ]
                for row, (y, curl, rgb) in enumerate(bands):
                    p = origin + Vector((x * span.x / 1086, 0, y * span.z / 1448))
                    depth = 1 + taper * (curl + (radius**2 - (y - center) ** 2) ** 0.5)
                    offset = depth * -span.z / 1448 / (p.y - camera.y)
                    verts.append(p + (camera - p) * offset)
                    shade = (0.72 + 0.28 * taper) * (1 - 0.46 * u**2)
                    colors.append(tuple((c / 255) ** 2.2 * shade for c in rgb) + (1,))
                    if col and row not in (0, 7):
                        j = len(verts) - 1
                        k = j - len(bands)
                        face = (k - 1, k, j, j - 1)
                        faces.append(face if inner < outer else face[::-1])

        mesh = bpy.data.meshes.new("Eyelids")
        mesh.from_pydata(verts, [], faces)
        tint = mesh.color_attributes.new("Makeup", "FLOAT_COLOR", "POINT")
        for value, rgba in zip(tint.data, colors):
            value.color = rgba
        mesh.materials.append(material)
        lids = bpy.data.objects.new("Eyelids", mesh)
        scene.collection.objects.link(lids)
        return mesh

    for i in range(POSES):
        mesh = pose(i / (POSES - 1)) if i else None
        scene.render.filepath = f"{path}{i:02d}"
        bpy.ops.render.render(write_still=True)
        if mesh:
            bpy.data.meshes.remove(mesh, do_unlink=True)
