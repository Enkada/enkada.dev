"""The canal as a plaster study. Reuse the film geometry, lens and opening pose.

blender -b --factory-startup --python-exit-code 1 -t 5 -P art/maquette.py
For a proof in docs/maquette, append: -- proof 1024 12
"""

import sys
from math import pi
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "art"))
import bridge  # noqa: E402
import corner  # noqa: E402
import district  # noqa: E402
import railcars  # noqa: E402
from timetable import LIFT, START  # noqa: E402


def shade(name):
    # Batches contain whole carriages or buildings. Open windows at the
    # polygon level without breaking linked carriage meshes or their bevels.
    if name in {
        "Old café glazing",
        "Rain",
        "Lamp in rain",
        "Sky in rain",
        "EMU | Saloon glass",
        "EMU | Rain beads",
    }:
        return -1
    if name.startswith(
        ("Quay · Spandrel", "Quay · Office", "Quay · Windows", "Quay · Linen")
    ):
        return 0.39
    if name.startswith("EMU | "):
        return {
            "Piano black": 0.23,
            "Laminated windshield": 0.10,
            "Cab glare shield": 0.26,
            "Malachite": 0.31,
            "Vulcanised gasket": 0.25,
            "Lower apron": 0.63,
            "Cast steel": 0.50,
            "Equipment grey": 0.47,
        }.get(name[6:], 0.94)
    if name.startswith("Quay · Render"):
        return 0.70
    if name in {"Deep Prussian enamel", "Rubber", "Raked mortar"}:
        return 0.51
    if name in {"Quay · Tunnel", "Shadowed rooms", "Light behind blinds"}:
        return 0.22
    return 0.82


def city(scene):
    district.create()
    corner.create()
    bridge.create()
    railcars.create()(START)
    for obj in scene.objects:
        if obj.type == "LIGHT" or obj.name == "Window seat":
            obj.hide_render = True
    for mesh in bpy.data.meshes:
        if not mesh.materials:
            continue
        values = np.asarray([shade(m.name) for m in mesh.materials], dtype=np.float32)
        # Shader transparency would leave phantom shadows in the AO pass,
        # especially from rain beads just above the bare windscreen.
        omit = set(np.flatnonzero(values < 0))
        if omit:
            geo = bmesh.new()
            geo.from_mesh(mesh)
            faces = [f for f in geo.faces if f.material_index in omit]
            bmesh.ops.delete(geo, geom=faces, context="FACES")
            geo.to_mesh(mesh)
            geo.free()
        slots = np.empty(len(mesh.polygons), dtype=np.int32)
        mesh.polygons.foreach_get("material_index", slots)
        tone = mesh.attributes.new("plaster", "FLOAT", "FACE")
        tone.data.foreach_set("value", values[slots])
    # The film adds its water in the compositor. Cast a bas-relief for this view.
    bpy.ops.mesh.primitive_plane_add(size=140, location=(0, 60, 0))
    water = bpy.context.object
    water.name = "Canal"
    water.data.attributes.new("plaster", "FLOAT", "FACE").data[0].value = 0.35
    water.pass_index = 1


def plaster():
    mat = bpy.data.materials.new("Plaster")
    mat.use_nodes = True
    tree = mat.node_tree
    new, link = tree.nodes.new, tree.links.new
    bsdf = tree.nodes["Principled BSDF"]
    tone = new("ShaderNodeAttribute")
    tone.attribute_name = "plaster"
    ramp = new("ShaderNodeValToRGB")
    low, high = ramp.color_ramp.elements
    low.color = (0.015, 0.029, 0.044, 1)
    high.color = (0.84, 0.81, 0.75, 1)
    link(tone.outputs["Fac"], ramp.inputs[0])
    ao = new("ShaderNodeAmbientOcclusion")
    ao.samples = 2
    ao.inputs["Distance"].default_value = 0.82
    link(ramp.outputs[0], ao.inputs["Color"])
    link(ao.outputs["Color"], bsdf.inputs["Base Color"])

    wet = new("ShaderNodeObjectInfo").outputs["Object Index"]
    rough = new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.55
    rough.inputs["To Max"].default_value = 0.33
    link(wet, rough.inputs["Value"])
    link(rough.outputs[0], bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.29
    pos = new("ShaderNodeNewGeometry").outputs["Position"]
    size = new("ShaderNodeVectorMath")
    size.operation = "MULTIPLY"
    size.inputs[1].default_value = (1.35, 3.65, 1)
    link(pos, size.inputs[0])
    ripple = new("ShaderNodeTexNoise")
    ripple.inputs["Scale"].default_value = 1
    ripple.inputs["Detail"].default_value = 3
    link(size.outputs[0], ripple.inputs[0])
    bump = new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.073
    link(wet, bump.inputs["Strength"])
    link(ripple.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs[0], bsdf.inputs["Normal"])

    return mat


def studio(scene):
    def put(data, xyz):
        obj = bpy.data.objects.new(data.name, data)
        scene.collection.objects.link(obj)
        obj.location = xyz
        return obj

    camera = bpy.data.cameras.new("East window")
    camera.lens, camera.sensor_width, camera.clip_end = 30.6, 36, 1600
    camera.shift_y = -0.054 - 0.019 * LIFT
    scene.camera = put(camera, (0, 0, 10 + LIFT))
    scene.camera.rotation_euler = (pi / 2, 0, 0)
    scene.world = bpy.data.worlds.new("Softbox")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes["Background"]
    sky.inputs["Color"].default_value = (0.18, 0.29, 0.48, 1)
    sun = bpy.data.lights.new("Late morning", "SUN")
    sun.energy, sun.angle, sun.color = 5.2, 0.12, (1, 0.78, 0.54)
    light = put(sun, (0, 0, 0))
    light.rotation_euler = Vector((0.36, -0.79, -1)).to_track_quat("-Z", "Y").to_euler()
    for name, xyz, aim, size, power, rgb in [
        ("Bounce", (-2, 10, 14), (10, 21, 8), 13, 1400, (1, 0.93, 0.83)),
        ("Edge", (4, 33, 17), (-11, 25, 2), 8, 3500, (0.76, 0.90, 1)),
        ("Interior", (12, 26, 13), (13, 28, 10), 2, 33, (1, 0.83, 0.68)),
    ]:
        lamp = bpy.data.lights.new(name, "AREA")
        lamp.shape, lamp.size, lamp.energy, lamp.color = "DISK", size, power, rgb
        fill = put(lamp, xyz)
        fill.rotation_euler = (
            (Vector(aim) - Vector(xyz)).to_track_quat("-Z", "Y").to_euler()
        )
    scene.view_layers[0].use_pass_mist = True
    mist = scene.world.mist_settings
    mist.start, mist.depth, mist.falloff = 40, 440, "LINEAR"
    scene.use_nodes = True
    tree = scene.node_tree
    src = tree.nodes["Render Layers"]
    mix = tree.nodes.new("CompositorNodeMixRGB")
    mix.inputs[2].default_value = (0.62, 0.78, 0.95, 1)
    tree.links.new(src.outputs["Mist"], mix.inputs[0])
    tree.links.new(src.outputs["Image"], mix.inputs[1])
    tree.links.new(mix.outputs[0], tree.nodes["Composite"].inputs[0])


def render(path, width, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * 9 / 16)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - High Contrast"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = samples > 20
    scene.cycles.adaptive_threshold = 0.009
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 3
    scene.cycles.sample_clamp_indirect = 4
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
    city(scene)
    studio(scene)
    scene.view_layers[0].material_override = plaster()
    path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(path)
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.quality = 94
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        label, width, samples = sys.argv[sys.argv.index("--") + 1 :]
        render(ROOT / "docs" / "maquette" / f"{label}.webp", int(width), int(samples))
    else:
        render(ROOT / "public" / "archive" / "maquette.webp", 1920, 96)
