"""Surfaces for the high-quality renders: scanned textures (assets/pbr, CC0)
plus wear, dirt, scratches, damp and rounded edges made in the shader.

    surf("concrete", tint="#8a9a9c", size=1.6, dirt=.5, wear=.3, wet=.4)

Textures are laid on by position, so nothing needs uv and nothing stretches.
"""
import os, sys, math
import numpy as np
import bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from bl import add, value, math_, srgb
PBR = os.path.join(HERE, "..", "..", "..", "assets", "pbr"); _img, _mats = {}, {}
AMBER, CORAL, PETROL = srgb("#F2A93B"), srgb("#E07A5F"), srgb("#14262B")
def reset(): _img.clear(); _mats.clear()
def image(path, data=False):
    k = (path, data)
    if k not in _img:
        im = bpy.data.images.load(os.path.abspath(path), check_existing=False); im.colorspace_settings.name = "Non-Color" if data else "sRGB"; _img[k] = im
    return _img[k]
def new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree
def rgba(c): c = srgb(c) if isinstance(c, str) else tuple(c)[:3]; return (*c, 1)
def put(nt, sock, v):
    if v is None: return
    if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, sock)
    elif isinstance(v, str): sock.default_value = rgba(v)
    elif isinstance(v, (tuple, list)): sock.default_value = (*v, 1) if len(v) == 3 and len(sock.default_value) == 4 else v
    elif hasattr(sock.default_value, "__len__"): sock.default_value = (v, v, v, 1)[:len(sock.default_value)]
    else: sock.default_value = v
def mix(nt, k, a, b, how="MIX"):
    n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = how; put(nt, n.inputs[0], k); put(nt, n.inputs[6], a); put(nt, n.inputs[7], b); return n.outputs[2]
def mul(nt, *k):
    r = k[0]
    for q in k[1:]: r = math_(nt, "MULTIPLY", r, q)
    return r
def plus(nt, *k):
    r = k[0]
    for q in k[1:]: r = math_(nt, "ADD", r, q)
    return r
def ramp(nt, x, lo, hi, a=0., b=1., smooth=True):
    n = nt.nodes.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"; put(nt, n.inputs[0], x)
    for i, v in ((1, lo), (2, hi), (3, a), (4, b)): put(nt, n.inputs[i], v)
    return n.outputs[0]
def inv(nt, x): return math_(nt, "SUBTRACT", 1, x)
def pos(nt, space="world"): return add(nt, "ShaderNodeNewGeometry").outputs["Position"] if space == "world" else add(nt, "ShaderNodeTexCoord").outputs["UV" if space == "uv" else "Object"]
def xyz(nt, v): return add(nt, "ShaderNodeSeparateXYZ", {0: v}).outputs
def vec(nt, *c): return add(nt, "ShaderNodeCombineXYZ", dict(enumerate(c))).outputs[0]
def scaled(nt, v, s): return add(nt, "ShaderNodeMapping", {0: v, "Scale": s if isinstance(s, tuple) else (s, s, s)}).outputs[0]
def noise(nt, v, scale, detail=4, rough=.55, warp=0., stretch=None):
    if stretch: v = scaled(nt, v, stretch)
    return add(nt, "ShaderNodeTexNoise", {"Vector": v, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": warp}).outputs[0]
def voronoi(nt, v, scale, feature="F1", out="Distance"): return add(nt, "ShaderNodeTexVoronoi", {"Vector": v, "Scale": scale}, feature=feature).outputs[out]
def rnd(nt): return add(nt, "ShaderNodeObjectInfo").outputs["Random"]
def tex(nt, name, v, size, data=False, kind="c", box=True):
    f = os.path.join(PBR, "%s_%s.%s" % (name, kind, "png" if kind == "h" else "jpg")); n = nt.nodes.new("ShaderNodeTexImage"); n.image = image(f, data or kind != "c"); n.interpolation = "Cubic" if kind == "h" else "Linear"
    if box: n.projection = "BOX"; n.projection_blend = .25
    nt.links.new(scaled(nt, v, 1. / size), n.inputs[0]); return n.outputs[0]
def untile(nt, name, v, size, kind="c"):
    """The same texture twice, turned and mixed by noise, so no tile shows."""
    a = tex(nt, name, v, size, kind=kind); q = add(nt, "ShaderNodeMapping", {0: v, "Rotation": (0, 0, 1.1), "Location": (3.7, 1.9, .7)}).outputs[0]; b = tex(nt, name, q, size * 1.37, kind=kind)
    return mix(nt, ramp(nt, noise(nt, v, .55 / size, 3), .42, .58), a, b)
def hsv(nt, c, h=.5, s=1., v=1.): return add(nt, "ShaderNodeHueSaturation", {"Color": c, "Hue": h, "Saturation": s, "Value": v}).outputs[0]
def bump(nt, h, dist, strength=1., normal=None): return add(nt, "ShaderNodeBump", {"Height": h, "Distance": dist, "Strength": strength, **({"Normal": normal} if normal is not None else {})}).outputs[0]
def out(nt, s): add(nt, "ShaderNodeOutputMaterial", {"Surface": s})
def bsdf(nt, col, rough, metal=0., spec=.5, normal=None, coat=0., sheen=0., sss=0., emit=None, power=0.):
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); put(nt, b.inputs["Base Color"], col); put(nt, b.inputs["Roughness"], rough); put(nt, b.inputs["Metallic"], metal); put(nt, b.inputs["Specular IOR Level"], spec)
    if normal is not None: nt.links.new(normal, b.inputs["Normal"])
    put(nt, b.inputs["Coat Weight"], coat); b.inputs["Coat Roughness"].default_value = .12; put(nt, b.inputs["Sheen Weight"], sheen)
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.03, .012, .008); b.inputs["Subsurface Scale"].default_value = .4
    if emit is not None: put(nt, b.inputs["Emission Color"], emit); put(nt, b.inputs["Emission Strength"], power)
    return b.outputs[0]

# name: (texture, metres one tile covers, relief in metres, saturation, metal, base roughness scale)
SCAN = {"concrete": ("concrete", 2.4, .006, .28, 0, 1.), "plaster": ("plaster", 2.6, .003, .7, 0, 1.), "slab": ("slab", 4., .012, .6, 0, 1.), "brick": ("brick", 1.6, .010, .8, 0, 1.), "leather": ("leather", .35, .0012, 1, 0, .8), "linen": ("linen", .22, .0003, 0, 0, 1.), "wool": ("wool", .4, .0005, .3, 0, 1.), "terrazzo": ("terrazzo", 2., 0, .5, 0, .5), "oak": ("oak", 1.6, .0006, .9, 0, .8), "planks": ("planks", 1.6, .012, .8, 0, 1.), "rock": ("rock", 3., .06, .6, 0, 1.), "soil": ("soil", 1.8, .02, 1, 0, 1.), "moss": ("mossground", 4., .05, .7, 0, 1.), "brushed": ("brushed", .8, .0002, 0, 1, .8), "worn": ("worn", 1.2, 0, 0, 1, 1.)}
def surf(kind, tint=None, size=1., space="world", dirt=.35, wear=0., wet=0., rough=1., low=None, key=None, amount=.0, metal=None, relief=1., value_=1., rust=0., extra=None, pool=.42):
    """kind: a scan. tint: paints it that colour and keeps the texture's light
    and dark. wear: bare metal or pale edges. wet: puddles on flat ground.
    low: height (m) under which grime gathers. rust: 0-1."""
    k = ("surf", pool, kind, tint, size, space, dirt, wear, wet, rough, low, key, metal, relief, value_, rust)
    if k in _mats: return _mats[k]
    f, t, d, sat, mt, rs = SCAN[kind]; m, nt = new("hq_" + kind); P = pos(nt, space); W = pos(nt); c = untile(nt, f, P, t * size) if kind not in ("brick", "planks", "slab", "terrazzo", "oak") else tex(nt, f, P, t * size); c = hsv(nt, c, .5, sat, value_)
    if tint:
        g = add(nt, "ShaderNodeRGBToBW", {0: c}).outputs[0]; col = srgb(tint) if isinstance(tint, str) else tint; c = mix(nt, 1., (*col, 1), add(nt, "ShaderNodeCombineColor", {i: math_(nt, "ADD", .55, mul(nt, g, 1.1)) for i in range(3)}).outputs[0], "MULTIPLY")
    r = add(nt, "ShaderNodeRGBToBW", {0: tex(nt, f, P, t * size, kind="r")}).outputs[0]; r = mul(nt, r, rs * rough); mt = mt if metal is None else metal
    big, mid = noise(nt, W, .35, 5, .6), noise(nt, W, 2.7, 6, .65, .6)
    if dirt:
        q = mul(nt, ramp(nt, plus(nt, mul(nt, big, .6), mul(nt, mid, .4)), .46, .66), dirt); c = mix(nt, q, c, mix(nt, .72, c, (.022, .019, .015))); r = math_(nt, "ADD", r, mul(nt, q, .22))
        z = xyz(nt, W)[2]
        if low: q = mul(nt, ramp(nt, plus(nt, z, mul(nt, mid, low * .9)), low * 1.25, low * .25), min(1, dirt * 1.6)); c = mix(nt, q, c, (.030, .025, .019)); r = math_(nt, "ADD", r, mul(nt, q, .25))
        # Streaks: rain has run down the walls.
        nz = math_(nt, "ABSOLUTE", xyz(nt, add(nt, "ShaderNodeNewGeometry").outputs["True Normal"])[2]); s = mul(nt, ramp(nt, noise(nt, W, 3.2, 4, .6, 0, (1, 1, .05)), .52, .74), inv(nt, nz), dirt * .8); c = mix(nt, s, c, (.03, .027, .022))
    if rust: q = mul(nt, ramp(nt, noise(nt, W, 1.9, 8, .72, .4), .60 - .16 * rust, .70 - .1 * rust), 1); c = mix(nt, q, c, mix(nt, noise(nt, W, 21, 4), (.10, .032, .012), (.24, .085, .028))); r = mix(nt, q, r, .86); mt = mul(nt, inv(nt, q), mt) if mt else 0
    h = None; nrm = None
    if d and relief: h = tex(nt, f, P, t * size, kind="h"); nrm = bump(nt, h, d * relief, .9)
    scr = mul(nt, ramp(nt, noise(nt, W, 60, 2, .5, 0, (1, .04, .3)), .66, .72), .5) if kind in ("brushed", "worn") else None
    if wear:
        bv = add(nt, "ShaderNodeBevel", {0: .006 + .01 * wear}, samples=4).outputs[0]; e = add(nt, "ShaderNodeVectorMath", {0: bv, 1: add(nt, "ShaderNodeNewGeometry").outputs["Normal"]}, operation="DOT_PRODUCT").outputs["Value"]
        e = mul(nt, ramp(nt, plus(nt, mul(nt, inv(nt, e), 6), mul(nt, math_(nt, "SUBTRACT", mid, .5), .9)), .25, .55), min(1, wear * 1.5)); c = mix(nt, e, c, (.42, .42, .40) if tint else mix(nt, .5, c, (.6, .6, .58))); r = mix(nt, e, r, .38); mt = plus(nt, mul(nt, e, .8), mt) if tint and kind in ("brushed", "worn") else mt
        nrm = bump(nt, h, d * relief, .9, bv) if h is not None and relief else bv
    if wet:
        q = ramp(nt, plus(nt, mul(nt, noise(nt, W, pool, 4, .5, .8), .8), mul(nt, h, .2) if h is not None else .1), .56 - .14 * wet, .50 - .14 * wet, 0, 1); damp = ramp(nt, plus(nt, mul(nt, noise(nt, W, pool, 4, .5, .8), .8), .1), .62 - .1 * wet, .46 - .1 * wet)
        c = mix(nt, mul(nt, damp, .62), c, (.006, .008, .009)); r = mix(nt, q, mix(nt, mul(nt, damp, .6), r, .32), .035)
        if nrm is not None:
            n = nt.nodes.new("ShaderNodeMix"); n.data_type = "VECTOR"; put(nt, n.inputs[0], q); nt.links.new(nrm, n.inputs[4]); nt.links.new(add(nt, "ShaderNodeNewGeometry").outputs["Normal"], n.inputs[5]); nrm = add(nt, "ShaderNodeVectorMath", {0: n.outputs[1]}, operation="NORMALIZE").outputs[0]
    if scr is not None: r = math_(nt, "SUBTRACT", r, mul(nt, scr, .25))
    if extra: c, r = extra(nt, W, c, r)
    out(nt, bsdf(nt, c, r, mt, .5, nrm)); _mats[k] = m; return m
def paint(col, rough=.42, dirt=.35, wear=.4, metal=0., rust=.12, coat=0., space="world", size=1.): 
    """Painted metal or plastic with orange-peel, scuffs and worn edges."""
    k = ("paint", col, rough, dirt, wear, metal, rust, coat, space)
    if k in _mats: return _mats[k]
    m, nt = new("hq_paint"); W = pos(nt, space); c = rgba(col); mid = noise(nt, W, 3.1, 6, .65, .5); fine = noise(nt, W, 26, 4, .6)
    c = mix(nt, ramp(nt, mid, .35, .7), c, tuple(q * .78 for q in c[:3])); r = plus(nt, rough, mul(nt, math_(nt, "SUBTRACT", fine, .5), .30))
    nz = math_(nt, "ABSOLUTE", xyz(nt, add(nt, "ShaderNodeNewGeometry").outputs["True Normal"])[2]); s = mul(nt, ramp(nt, noise(nt, W, 5, 4, .6, 0, (1, 1, .06)), .5, .75), inv(nt, nz), dirt); c = mix(nt, s, c, (.030, .026, .021)); q = mul(nt, ramp(nt, mid, .55, .72), dirt); c = mix(nt, q, c, (.05, .044, .036)); r = plus(nt, r, mul(nt, q, .25))
    mt = metal; nrm = bump(nt, fine, .0006, .35)
    if wear:
        bv = add(nt, "ShaderNodeBevel", {0: .005}, samples=4).outputs[0]; e = add(nt, "ShaderNodeVectorMath", {0: bv, 1: add(nt, "ShaderNodeNewGeometry").outputs["Normal"]}, operation="DOT_PRODUCT").outputs["Value"]
        chip = ramp(nt, plus(nt, mul(nt, inv(nt, e), 5), mul(nt, math_(nt, "SUBTRACT", mid, .5), 1.2)), .3, .4); chip = mul(nt, chip, min(1, wear * 2)); rs = ramp(nt, noise(nt, W, 9, 5, .7), .5 - rust, .7 - rust) if rust else 0
        c = mix(nt, chip, c, mix(nt, rs, (.30, .30, .29), (.17, .058, .021)) if rust else (.36, .36, .35)); mt = plus(nt, metal, mul(nt, chip, .7)); r = mix(nt, chip, r, .46); nrm = bump(nt, fine, .0006, .35, bv)
    out(nt, bsdf(nt, c, r, mt, .5, nrm, coat)); _mats[k] = m; return m
def glow(col, power, name="hq_glow"):
    k = ("glow", col, power)
    if k in _mats: return _mats[k]
    m, nt = new(name); out(nt, add(nt, "ShaderNodeEmission", {0: rgba(col), 1: power}).outputs[0]); m.cycles.emission_sampling = "NONE"; _mats[k] = m; return m
def glass(tint=(.9, .95, .96), rough=.02):
    k = ("glass", tint, rough)
    if k in _mats: return _mats[k]
    m, nt = new("hq_glass"); f = add(nt, "ShaderNodeFresnel", {0: 1.45}).outputs[0]; g = add(nt, "ShaderNodeBsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": rough}).outputs[0]; t = add(nt, "ShaderNodeBsdfTransparent", {0: (*tint, 1)}).outputs[0]; out(nt, add(nt, "ShaderNodeMixShader", {0: f, 1: t, 2: g}).outputs[0]); _mats[k] = m; return m
def sky(ev=1., turn=0., cam=1., top=None, warm=False):
    """Dusk: a real sky for light, reflections and view."""
    w = bpy.data.worlds.new("dusk"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); v = add(nt, "ShaderNodeTexCoord").outputs["Generated"]; v = add(nt, "ShaderNodeMapping", {0: v, "Rotation": (0, 0, math.radians(turn))}).outputs[0]; H = os.path.join(PBR, "..", "hdri")
    e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = image(os.path.join(H, "dusk.exr"), True); e.image.colorspace_settings.name = "Linear Rec.709"; nt.links.new(v, e.inputs[0])
    # The sharp picture covers the upper half: u from the bearing, v from the height.
    p = xyz(nt, v); u = plus(nt, mul(nt, math_(nt, "ARCTAN2", p[1], p[0]), -1 / (2 * math.pi)), .5); up = mul(nt, math_(nt, "ARCSINE", math_(nt, "MAXIMUM", p[2], .012)), 2 / math.pi); im = nt.nodes.new("ShaderNodeTexImage"); im.image = image(os.path.join(H, "dusk-sky.jpg")); im.interpolation = "Cubic"; nt.links.new(vec(nt, u, up, 0), im.inputs[0])
    c = im.outputs[0]
    if warm: s_ = add(nt, "ShaderNodeSeparateColor", {0: c}).outputs; c = add(nt, "ShaderNodeCombineColor", {0: s_[0], 1: math_(nt, "MINIMUM", s_[1], plus(nt, mul(nt, s_[0], .35), mul(nt, s_[2], .60))), 2: s_[2]}).outputs[0]          # no green in this evening
    bg = add(nt, "ShaderNodeBackground", {0: c, 1: cam}); li = add(nt, "ShaderNodeBackground", {0: e.outputs[0], 1: ev}); lp = add(nt, "ShaderNodeLightPath").outputs["Is Camera Ray"]; o = add(nt, "ShaderNodeMixShader", {0: lp, 1: li.outputs[0], 2: bg.outputs[0]}); add(nt, "ShaderNodeOutputWorld", {0: o.outputs[0]}); return w
