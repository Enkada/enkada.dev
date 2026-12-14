"""Last Train / Blender 4.5 Cycles. See README for the individual passes."""

import sys
from pathlib import Path
from math import pi
import bpy
from mathutils import Vector
from argparse import ArgumentParser

base = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(base / "art"))
import bridge  # noqa: E402
from timetable import FRAMES, LIFT, START, station, active  # noqa: E402

parser = ArgumentParser()
parser.add_argument("label")
parser.add_argument("width", type=int)
parser.add_argument("samples", type=int)
parser.add_argument(
    "--pass",
    dest="layer",
    choices=["still", "plate", "mirror", "moving", "portrait", "breath", "blink"],
    default="still",
)
parser.add_argument("--parts", default="bridge,train,corner,district")
parser.add_argument("--station", type=float, default=START)
parser.add_argument("--start", type=int, default=0)
parser.add_argument("--end", type=int, default=1)
parser.add_argument("--lift", type=float, default=LIFT)
parser.add_argument("--png", action="store_true")
parser.add_argument("--shutter", type=float, default=0.36)
opts = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
parts = opts.parts.split(",")
film = opts.layer == "moving"
mirror = opts.layer == "mirror"
folder = base / "docs" / "bridge2"
folder.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
r = sc.render
r.engine = "CYCLES"
r.resolution_x = opts.width
r.resolution_y = round(opts.width * 9 / 16)
r.resolution_percentage = 100
r.image_settings.file_format = "PNG" if opts.png else "OPEN_EXR_MULTILAYER"
r.image_settings.color_mode = "RGBA"
if not opts.png:
    r.image_settings.exr_codec = "ZIPS"
    r.image_settings.color_depth = "16"
    sc.view_layers[0].use_pass_z = True
r.use_persistent_data = True
r.film_transparent = not opts.png
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
cy = sc.cycles
cy.samples = opts.samples
cy.use_adaptive_sampling = opts.samples > 20
cy.adaptive_threshold = 0.012
cy.use_denoising = True
cy.max_bounces = 4 if film else 7
cy.diffuse_bounces = 1 if film else 3
cy.glossy_bounces = 2 if film else 4
cy.transparent_max_bounces = 8
cy.transmission_bounces = 5
cy.sample_clamp_indirect = 4
cy.blur_glossy = 0.65
cy.use_light_tree = True
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "OPTIX"
        if dev.use:
            cy.device = "GPU"
            if film:
                cy.denoiser = "OPTIX"
except TypeError:
    pass


def obj(name, data, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, data)
    sc.collection.objects.link(o)
    o.location = loc
    return o


def area(name, loc, at, w, h, power, col, spec=1):
    m = bpy.data.lights.new(name, "AREA")
    m.shape = "RECTANGLE"
    m.color = col
    m.energy = power
    m.size = w
    m.size_y = h
    m.specular_factor = spec
    o = obj(name, m, loc)
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def setup():
    world = sc.world = bpy.data.worlds.new("Weather")
    world.use_nodes = True
    links = world.node_tree.links
    nodes = world.node_tree.nodes
    env = nodes["Background"]
    env.inputs["Color"].default_value = (0.045, 0.079, 0.13, 1)
    # A strip of sky reflected in the saloon sides.
    tc = nodes.new("ShaderNodeTexCoord")
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Generated"], split.inputs[0])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.01
    ramp.color_ramp.elements[0].color = (0.021, 0.067, 0.12, 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (0.1, 0.19, 0.3, 1)
    ramp.color_ramp.elements.new(0.23).color = (0.19, 0.47, 0.79, 1)
    ramp.color_ramp.elements.new(0.34).color = (0.68, 1.43, 2.1, 1)
    links.new(split.outputs[2], ramp.inputs[0])
    path = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = (0.045, 0.079, 0.13, 1)
    links.new(path.outputs["Is Glossy Ray"], mix.inputs[0])
    links.new(ramp.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], env.inputs["Color"])
    cam = obj(
        "East window",
        bpy.data.cameras.new("East window"),
        (0, 0, -(10 + opts.lift) if mirror else 10 + opts.lift),
    )
    cam.rotation_euler = (pi * 0.5, 0, 0)
    cam.data.lens = 25 if mirror else 30.6
    cam.data.sensor_width = 36
    cam.data.shift_y = 0.29 if mirror else -0.054 - 0.019 * opts.lift
    if opts.layer == "portrait":
        # Full-resolution insert shot on the same axis as the main lens.
        span = 0.148
        r.resolution_y = round(opts.width * 1.25)
        cam.data.sensor_fit = "HORIZONTAL"
        cam.data.lens = 30.6 / span
        cam.data.shift_x = 0.399 / span
        cam.data.shift_y = (cam.data.shift_y + 0.17 * 9 / 16) / span
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = 25.3
        cam.data.dof.aperture_fstop = 1.4
        cam.data.dof.aperture_blades = 9
    cam.data.clip_end = 1600
    sc.camera = cam
    moon = bpy.data.lights.new("Soft silver", "SUN")
    moon.energy = 0.62
    moon.angle = 0.23
    moon.color = (0.43, 0.68, 1)
    obj("Soft silver", moon).rotation_euler = (
        Vector((0.35, 0.55, -1)).to_track_quat("-Z", "Y").to_euler()
    )
    area("Cloud break", (-3, 30, 28), (3, 20, 7), 5, 36, 1390, (0.37, 0.68, 1))
    area("East strip", (-9, 21, 16), (5, 24, 7), 1.75, 26, 760, (0.3, 0.57, 1))
    area("Corner bounce", (11, 24, 13), (2, 26, 7), 8, 1.3, 124, (1, 0.57, 0.29))
    area("Bridge channel", (-6, 13, 3), (3, 20, 4), 12, 2, 364, (0.17, 0.54, 1))
    area("Cyan", (2, 52, 15), (-4, 46, 5), 4, 16, 650, (0.22, 0.84, 1))
    # Strips across the canal. Their reflections skim the tops of the rails,
    # the long roof fillet and the lip of the maintenance walkway.
    for name, pos, aim, w, h, power, color in [
        (
            "River lamps",
            (1.1, 46, 9.55),
            (0.6, 28, 5.42),
            4,
            0.35,
            1850,
            (1, 0.52, 0.22),
        ),
        (
            "Warm railing",
            (10.45, 28, 8.8),
            (6.2, 20, 5.42),
            1.5,
            0.27,
            540,
            (1, 0.56, 0.23),
        ),
        ("Shopfront", (14.2, 30, 9.9), (7, 16, 5.42), 4.7, 0.34, 1780, (1, 0.55, 0.23)),
        (
            "Platform strip",
            (19, 20, 10.1),
            (10, 12, 5.42),
            6,
            0.38,
            1100,
            (0.49, 0.83, 1),
        ),
        ("Canopy", (8, 29, 13.5), (4, 21, 8.9), 2.8, 0.46, 860, (0.42, 0.84, 1)),
        ("South bank", (-9, 12, 10.5), (4, 19, 8), 0.73, 9, 940, (0.54, 0.79, 1)),
    ]:
        strip = area(name, pos, aim, w, h, power, color)
        strip.visible_diffuse = False
        strip.visible_transmission = False


setup()
if "district" in parts:
    import district

    district.create()
if "corner" in parts:
    import corner

    corner.create()
viaduct = []
if "bridge" in parts:
    viaduct = bridge.create()
if film:
    # Preserve the train's reflection environment and hold out the actual girder and wire mesh.
    for o in sc.objects:
        if o.type == "MESH":
            o.visible_camera = False
    # Invisible end wall inside the tunnel. A carriage is never cut off at the frame edge.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(18, 104, 10))
    stop = bpy.context.object
    stop.dimensions = (90, 0.5, 20)
    viaduct.extend(
        [stop]
        + [
            o
            for o in sc.objects
            if "Station throat" in o.name or "Pumping station" in o.name
        ]
    )
    for o in viaduct:
        o.visible_camera = True
        o.is_holdout = not o.name.startswith("Deck")
    r.use_border = r.use_crop_to_border = True
    r.border_min_x = 0.389
    r.border_max_x = 1
    r.border_min_y = 0
    r.border_max_y = 0.75
if "train" in parts and opts.layer in ("still", "moving"):
    import railcars

    original = set(sc.objects)
    pose = railcars.create()
    pose(opts.station)

if film:
    # Render the sweep of each rigid body across a short shutter.
    r.use_motion_blur = opts.shutter > 0
    r.motion_blur_shutter = opts.shutter
    dynamic = [
        o
        for o in sc.objects
        if o not in original and (o.parent is None or "Wheelset" in o.name)
    ]
    for f in range(-FRAMES // 2 - 2, FRAMES // 2 + 3, 4):
        pose(station(f))
        for o in dynamic:
            o.keyframe_insert("location", frame=f + 401)
            o.keyframe_insert("rotation_euler", frame=f + 401)
    for frame in range(opts.start, opts.end):
        if not active(frame):
            continue
        sc.frame_set((frame if frame <= FRAMES // 2 else frame - FRAMES) + 401)
        r.filepath = str(folder / f"{opts.label}{frame:04d}")
        bpy.ops.render.render(write_still=True)
elif opts.layer in ("breath", "blink"):
    import blink
    import breath

    animation = blink if opts.layer == "blink" else breath
    w, h = r.resolution_x, r.resolution_y
    left, top, right, bottom = animation.crop(w)
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = (left + 0.25) / w, (right + 0.25) / w
    r.border_min_y, r.border_max_y = (h - bottom + 0.25) / h, (h - top + 0.25) / h
    animation.render(sc, folder / opts.label)
else:
    r.filepath = str(folder / opts.label)
    bpy.ops.render.render(write_still=True)
