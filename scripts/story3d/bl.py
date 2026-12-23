"""Small Blender helpers shared by scene.py, outfits.py and places.py."""
import math
import bpy
from mathutils import Vector
import runner

XR = "xray"
def nodes(mat):
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); return nt
def add(nt, kind, inputs=None, **props):
    nd = nt.nodes.new(kind)
    for k, v in props.items(): setattr(nd, k, v)
    for k, v in (inputs or {}).items():
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, nd.inputs[k])
        else: nd.inputs[k].default_value = v
    return nd
def math_(nt, op, a, b=0.0): return add(nt, "ShaderNodeMath", {0: a, 1: b}, operation=op).outputs[0]
def value(nt, name):
    nd = add(nt, "ShaderNodeValue"); nd.label = name; return nd.outputs[0]

def srgb(h): return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))
PETROL, AMBER, CORAL, CREAM, HEALTHY = srgb("#14262B"), srgb("#F2A93B"), srgb("#E07A5F"), srgb("#EDE9E0"), srgb("#C67F77")
XRAY_VALUES, PULSE_VALUES, TEAR_VALUES = [], [], []

def body_material(name, color, rough):
    m = bpy.data.materials.new(name); nt = nodes(m)
    solid = add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": (*color, 1), "Roughness": rough})
    lw = add(nt, "ShaderNodeLayerWeight", {"Blend": .32}).outputs["Facing"]
    rim = math_(nt, "POWER", lw, 2.2)
    glow = add(nt, "ShaderNodeEmission", {"Color": (.40, .62, .66, 1), "Strength": math_(nt, "MULTIPLY", rim, .75)})
    clear = add(nt, "ShaderNodeBsdfTransparent", {"Color": (.86, .91, .92, 1)})
    ghost = add(nt, "ShaderNodeAddShader", {0: clear.outputs[0], 1: glow.outputs[0]})
    x = value(nt, XR); XRAY_VALUES.append(x)
    mx = add(nt, "ShaderNodeMixShader", {0: x, 1: solid.outputs[0], 2: ghost.outputs[0]})
    add(nt, "ShaderNodeOutputMaterial", {"Surface": mx.outputs[0]}); return m

def hair_material():
    m = body_material("hair", (.2, .1, .03), .42); nt = m.node_tree; ramp = add(nt, "ShaderNodeValToRGB", {0: add(nt, "ShaderNodeAttribute", attribute_name="tone").outputs["Fac"]})
    el = ramp.color_ramp.elements
    while len(el) < len(runner.STRIPES): el.new(.5)
    for e, (p, col) in zip(el, runner.STRIPES): e.position = p; e.color = (*col, 1)
    nt.links.new(ramp.outputs[0], next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]); return m

def inner_material(name, color, strength, fibres=False, pulse=False):
    """Muscle and bone: invisible until the x-ray turns on."""
    m = bpy.data.materials.new(name); nt = nodes(m)
    x = value(nt, XR); XRAY_VALUES.append(x)
    facing = add(nt, "ShaderNodeLayerWeight", {"Blend": .45}).outputs["Facing"]
    s = math_(nt, "ADD", .55, math_(nt, "MULTIPLY", facing, .75))
    col = add(nt, "ShaderNodeRGB").outputs[0]; col.default_value = (*color, 1)
    if fibres:
        uv = add(nt, "ShaderNodeUVMap").outputs[0]; sep = add(nt, "ShaderNodeSeparateXYZ", {0: uv})
        w = math_(nt, "SINE", math_(nt, "MULTIPLY", sep.outputs[0], 2 * math.pi * 17))
        s = math_(nt, "MULTIPLY", s, math_(nt, "ADD", .84, math_(nt, "MULTIPLY", w, .16)))
        if pulse:
            p = value(nt, "pulse"); PULSE_VALUES.append(p); tear = value(nt, "tear"); TEAR_VALUES.append(tear)
            # Each strand gives way at its own place and moment.
            su = math_(nt, "MULTIPLY", sep.outputs[0], 34); strand = math_(nt, "FLOOR", su); mid_ = math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", math_(nt, "FRACT", su), .5)); rnd = add(nt, "ShaderNodeTexWhiteNoise", {"W": strand}, noise_dimensions="1D"); r1 = rnd.outputs["Value"]
            r2 = add(nt, "ShaderNodeSeparateColor", {0: rnd.outputs["Color"]}).outputs[1]
            at = math_(nt, "ADD", .40, math_(nt, "MULTIPLY", r1, .10)); d = math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", sep.outputs[1], at))
            open_ = math_(nt, "MULTIPLY", math_(nt, "MAXIMUM", 0, math_(nt, "SUBTRACT", math_(nt, "MULTIPLY", tear, 1.5), r2)), math_(nt, "SUBTRACT", .066, math_(nt, "MULTIPLY", mid_, .085)))
            gap = math_(nt, "LESS_THAN", d, open_)
            edge = math_(nt, "SUBTRACT", d, open_); hot = math_(nt, "MULTIPLY", math_(nt, "EXPONENT", math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", edge, edge), -140)), p)
            col = add(nt, "ShaderNodeMix", {0: hot, 6: col, 7: (1, .72, .30, 1)}, data_type="RGBA").outputs[2]
            s = math_(nt, "MULTIPLY", math_(nt, "ADD", s, math_(nt, "MULTIPLY", hot, .55)), math_(nt, "SUBTRACT", 1, math_(nt, "MULTIPLY", gap, .93)))
    em = add(nt, "ShaderNodeEmission", {"Color": col, "Strength": math_(nt, "MULTIPLY", s, strength)})
    tr = add(nt, "ShaderNodeBsdfTransparent")
    mx = add(nt, "ShaderNodeMixShader", {0: x, 1: tr.outputs[0], 2: em.outputs[0]})
    add(nt, "ShaderNodeOutputMaterial", {"Surface": mx.outputs[0]}); return m

def mesh_obj(name, v, f, mats, idx=None, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], [tuple(q) for q in f])
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if idx is not None: me.polygons.foreach_set("material_index", idx)
    if uv is not None:
        lay = me.uv_layers.new(name="UVMap")
        for lp in me.loops: lay.data[lp.index].uv = uv[lp.vertex_index]
    me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def tube(points, radii, seg=28, squash=1.0, side=Vector((1, 0, 0))):
    """Surface of varying radius along a polyline, with (around, along) UVs."""
    v, f, uv = [], [], []; pts = [Vector(p) for p in points]; n = len(pts)
    for i, (p, r) in enumerate(zip(pts, radii)):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); a = (side - d * side.dot(d)).normalized(); b = d.cross(a)
        for k in range(seg):
            t = 2 * math.pi * k / seg; v.append(p + a * math.cos(t) * r + b * math.sin(t) * r * squash); uv.append((k / seg, i / (n - 1)))
    for i in range(n - 1):
        for k in range(seg): f.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
    f += [tuple(range(seg - 1, -1, -1)), tuple(range((n - 1) * seg, n * seg))]
    return v, f, uv
