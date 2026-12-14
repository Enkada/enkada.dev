"""Thin film over steelwork. Texture positions are local to the moving mesh."""


def drizzle(material, coverage=0.86, rivulet=0.24, strength=0.32):
    tree = material.node_tree
    make = tree.nodes.new
    link = tree.links.new
    bsdf = tree.nodes["Principled BSDF"].inputs
    uv = make("ShaderNodeTexCoord").outputs["Object"]
    scale = make("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (1, 1, rivulet)
    link(uv, scale.inputs[0])
    water = make("ShaderNodeTexNoise")
    water.inputs["Scale"].default_value = 10.1
    water.inputs["Detail"].default_value = 4
    water.inputs["Roughness"].default_value = 0.6
    link(scale.outputs[0], water.inputs[0])
    sheen = make("ShaderNodeMapRange")
    for k, v in [
        ("From Min", 0.37),
        ("From Max", 0.66),
        ("To Min", 0.038),
        ("To Max", 0.215),
    ]:
        sheen.inputs[k].default_value = v
    link(water.outputs[0], sheen.inputs[0])
    link(sheen.outputs[0], bsdf["Coat Roughness"])
    bsdf["Coat Weight"].default_value = coverage
    bsdf["Coat IOR"].default_value = 1.335
    # Fresh drops, before they merge into the runoff.
    beads = make("ShaderNodeTexVoronoi")
    beads.voronoi_dimensions = "3D"
    beads.inputs["Scale"].default_value = 36
    link(uv, beads.inputs[0])
    cap = make("ShaderNodeMapRange")
    cap.inputs["From Max"].default_value = 0.235
    cap.inputs["To Min"].default_value = 0.8
    cap.inputs["To Max"].default_value = 0
    link(beads.outputs["Distance"], cap.inputs[0])
    combine = make("ShaderNodeMath")
    combine.operation = "ADD"
    link(cap.outputs[0], combine.inputs[0])
    link(water.outputs[0], combine.inputs[1])
    normal = make("ShaderNodeBump")
    normal.inputs["Distance"].default_value = 0.0065
    normal.inputs["Strength"].default_value = strength
    link(combine.outputs[0], normal.inputs["Height"])
    link(normal.outputs[0], bsdf["Coat Normal"])
