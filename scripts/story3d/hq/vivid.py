"""The colour standard: strong, clean colour, made in the render.

    vivid.apply("stadium", 2.4)    # after the scene is built; 1 vibrant, 2 very vibrant, 3 maximum

It changes a finished scene in five ways: the view transform, the colours of the
materials, the colour of the lamps, the sky, and the haze. Every place has one
hero colour and the colour opposite it; the Runner is never dyed like his
surroundings. Can be called again with another strength (the test pictures do)."""
import math, os, bpy
from look import strength          # the owner's choice: from 3 in the first shot down to 1 in the last
LEVEL = int(os.environ.get("HQ_VIVID", "3"))          # 0 = the old film look
VIEW = os.environ.get("HQ_VIEW", "Khronos PBR Neutral")
K = {1: .36, 2: 1., 3: 1.8}
DEPTH = {1: .92, 2: 1.02, 3: 1.14}          # how far colours stand from grey in the light itself, before the view transform
base = lambda s: s.split(".")[0]
lerp = lambda a, b, k: tuple(x + (y - x) * k for x, y in zip(a, b))

# material: (turn of the hue in degrees, saturation, brightness), at strength 2
RUNNER = {"jersey": (1, 2.2, 1.55), "pants": (1, 1.5, 1.04), "socks": (-2, 1.5, 1.12), "grey": (0, 1, 1), "belt": (-3, 1.3, 1.2)}
COMMON = {"person:skin": (0, 1.22, 1.14), "hq_paint": (0, 1.4, 1.1), "hq_concrete": (18, 1.5, .8), "bulb": (0, 1.25, 1.1), "football": (0, 1.25, 1.2)}
PLACE = {
    # Hero: his turquoise. Against it: the orange of the boards and lamps. Around it: a deep blue night and green grass.
    "stadium": dict(mats={"turfbed": (16, 1.26, 1.72), "blade": (16, 1.24, 1.78), "lamp": (0, 1., 1.), "person": (0, 1.35, 1.15), "led:cool": (34, 1.3, 1.2), "led:warm": (-4, 1.1, 1.5), "ledt": (0, 1.1, 1.2)}, dye={"hq_concrete": (.30, .66, 1.45), "hq_paint": (.50, .78, 1.35)},
        sky=((.016, .055, .230), (.0025, .012, .075), (.030, .060, .190)), haze=(.30, (.010, .036, .150)),
        lamps={"flood": ((.95, .97, 1), .74), "spill": ((1, .82, .60), 1.0), "key": ((1, .97, .94), 1.9), "edge": ((1, .27, .02), 3.2), "edge2": ((.08, .45, 1), 230.), "glow": ((1, .62, .25), .7), "rim": 1.3}),
    # Hero: the orange of flame and floodlight, against a deep blue sky and blue steel.
    "pad": dict(mats={"person": (0, 1.3, 1.1), "lamp": (0, 1.1, 1.)}, dye={"hq_concrete": (.78, .88, 1.14)},
        sky=((.030, .080, .30), (.004, .018, .11), (.050, .080, .24)), haze=(.45, (.014, .045, .17)),
        lamps={"key": ((1, .97, .94), 1.3), "edge": ((1, .30, .035), 2.4), "edge2": ((.08, .45, 1), 90.), "rim": 1.5}),
    # Hero: the turquoise of his own team. Against it: warm wood and lamps.
    "locker": dict(mats={"person": (0, 1.25, 1.1), "hq_oak": (-4, 1.35, 1.1), "lamp": (0, 1., 1.)}, dye={"hq_concrete": (.70, .84, 1.2)},
        sky=((.02, .05, .16),) * 3, haze=(.35, (.012, .035, .11)),
        lamps={"key": ((1, .96, .92), 1.25), "edge": ((1, .36, .06), 2.2), "edge2": ((.08, .45, 1), 120.), "rim": 1.4}),
    # Hero: electric blue. Against it: amber for strain, coral-red for the injury, and nothing else warm.
    "lab": dict(mats={"labfloor": (34, 1.7, .42), "ghost": (14, 1.7, 1.35), "ghost:warm": (172, 1.2, .9), "lampA": (205, .85, .9), "lampW": (175, 6., .9), "lampC": (12, 1.5, 1.2), "dust": (185, 1.5, 1.), "screen": (10, 1.5, 1.3), "hq_brushed": (34, 1.7, .6)}, glow={"labfloor": 192},
        sky=((.006, .018, .085),) * 3, haze=(.42, (.004, .016, .085)),
        lamps={"lamp": 1.5, "rim": 1.4}, dim={"lamp": .55}, cool=(.10, .34, 1.), k={1: .50}),
}
# Healthy tissue, from shadow to light.
GLASS = {"bone": ((.002, .030, .13), (.05, .50, .92), (.66, 1., 1.), .34), "muscle": ((.002, .006, .06), (.012, .13, .62), (.05, .46, 1.), .36), "tendon": ((.002, .03, .09), (.02, .42, .75), (.20, .92, 1.), .34)}

def _skin(m): b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None); return bool(b and b.inputs["Subsurface Weight"].default_value > 0)
def _before(nt, sock, kind):
    """A colour step between a socket and what feeds it, made once."""
    lk = sock.links[0] if sock.links else None
    if lk and lk.from_node.name.startswith("vivid"): return lk.from_node
    n = nt.nodes.new(kind); n.name = "vivid"; i = n.inputs["Color"] if kind == "ShaderNodeHueSaturation" else n.inputs[6]
    if lk: nt.links.new(lk.from_socket, i)
    else: i.default_value = tuple(sock.default_value)
    nt.links.new(n.outputs[0] if kind == "ShaderNodeHueSaturation" else n.outputs[2], sock); return n
def _keep(o, k, v):
    """The value as it was before the first call."""
    if k not in o: o[k] = v
    v = o[k]; return tuple(v) if hasattr(v, "__len__") else v
def grade(m, hue, sat, val, glow=None):
    nt = m.node_tree
    for n in list(nt.nodes):
        for s in ([n.inputs["Base Color"]] + ([n.inputs["Emission Color"]] if n.inputs["Emission Strength"].links or n.inputs["Emission Strength"].default_value else []) if n.type == "BSDF_PRINCIPLED" else [n.inputs["Color"]] if n.type in ("EMISSION", "BSDF_TRANSLUCENT") else []):
            h = _before(nt, s, "ShaderNodeHueSaturation"); h.inputs["Hue"].default_value = (.5 + (glow if glow is not None and "Emission" in s.name else hue) / 360) % 1; h.inputs["Saturation"].default_value = sat; h.inputs["Value"].default_value = val
def dye(m, col):
    """Grey things (concrete, steel) have no colour to strengthen: they get some."""
    nt = m.node_tree; b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not b: return
    h = _before(nt, b.inputs["Base Color"], "ShaderNodeHueSaturation"); d = nt.nodes.get("dye")
    if not d:
        d = nt.nodes.new("ShaderNodeMix"); d.name = "dye"; d.data_type = "RGBA"; d.blend_type = "MULTIPLY"; d.inputs[0].default_value = 1; lk = h.inputs["Color"].links
        if lk: nt.links.new(lk[0].from_socket, d.inputs[6])
        else: d.inputs[6].default_value = tuple(h.inputs["Color"].default_value)
        nt.links.new(d.outputs[2], h.inputs["Color"])
    d.inputs[7].default_value = (*col, 1)
def fibres(m, k):
    """A ligament: cyan at rest, amber under strain, coral-red when it is hurt."""
    nt = m.node_tree; r = nt.nodes.get("strain")
    if not r:
        v = next(n for n in nt.nodes if n.type == "VALUE"); mx = [n for n in nt.nodes if n.type == "MIX" and n.data_type == "RGBA"]; r = nt.nodes.new("ShaderNodeValToRGB"); r.name = "strain"; nt.links.new(v.outputs[0], r.inputs[0]); [r.color_ramp.elements.new(.5) for _ in range(2)]
        h = nt.nodes.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = .72; h.inputs["Value"].default_value = 1.15; nt.links.new(r.outputs[0], h.inputs["Color"]); nt.links.new(r.outputs[0], mx[0].inputs[6]); nt.links.new(r.outputs[0], mx[0].inputs[7]); nt.links.new(h.outputs[0], mx[1].inputs[7])
    end = ((1, .50, .03), (1, .13, .05), (1, .075, .045)) if m.get("torn") else ((.45, .66, .55), (1, .56, .04), (1, .40, .015))
    for e, x, c in zip(r.color_ramp.elements, (0, .12, .32, .70), ((.04, .62, .95), *end)): e.position = x; e.color = (*c, 1)
def tissue(m, dark, mid, light, power, k):
    """Light and dark stay as modelled; the colour runs from deep blue to cyan."""
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); mx = nt.nodes.get("vivid")
    if not mx:
        mx = _before(nt, b.inputs["Base Color"], "ShaderNodeMix"); mx.data_type = "RGBA"; src = mx.inputs[6].links[0].from_socket if mx.inputs[6].links else None
        g = nt.nodes.new("ShaderNodeRGBToBW"); r = nt.nodes.new("ShaderNodeValToRGB"); r.name = "tissue"; nt.links.new(src, g.inputs[0]); nt.links.new(g.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs["Base Color"]); nt.links.new(mx.outputs[2], b.inputs["Emission Color"]); r.color_ramp.elements.new(.5)
    r = nt.nodes["tissue"].color_ramp.elements; lo, hi = (.03, .30) if m.name.startswith("muscle") else (.08, .60)
    for e, p, c in zip(r, (lo, lo + (hi - lo) * .45, hi), (dark, mid, light)): e.position = p; e.color = (*c, 1)
    mx.inputs[0].default_value = min(1, .80 + .20 * k); b.inputs["Emission Strength"].default_value = power * (.45 + .55 * min(k, 1.7)); b.inputs["Subsurface Weight"].default_value = 0

def lamps(P, k):
    for o in bpy.context.scene.objects:
        if o.type != "LIGHT": continue
        L = o.data; c0, e0 = _keep(L, "c0", tuple(L.color)), _keep(L, "e0", L.energy); q = P["lamps"].get(base(L.name), P["lamps"].get(base(o.name)))
        if q is None: q = 1.2
        if not L.animation_data: L.energy = e0 * P.get("dim", {}).get(base(L.name), 1)
        if isinstance(q, tuple):
            col, e = q; L.color = lerp(c0, col, min(1, .45 + .55 * k))
            if not L.animation_data: L.energy = e * k if e0 == 0 else e0 * (1 + (e - 1) * k)
        else:
            g = max(c0); warm = c0[0] > c0[2]
            if warm and P.get("cool"): L.color = lerp((1, .98, .96), P["cool"], min(1, .62 + .38 * k)) if c0[2] < .75 else (.80, .90, 1)
            else: L.color = tuple(max(0., g - (g - x) * (1 + (q - 1) * 2.2 * k)) for x in c0)
def sky(P, k):
    nt = bpy.context.scene.world.node_tree; hor, top, cl = P["sky"]; f = .30 + .70 * k
    mx = [n for n in nt.nodes if n.type == "MIX" and n.data_type == "RGBA"]; bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    s = lambda c: (*(x * f for x in c), 1)
    if len(mx) == 2: mx[0].inputs[6].default_value, mx[0].inputs[7].default_value, mx[1].inputs[7].default_value = s(hor), s(top), s(cl)
    elif bg and not bg.inputs[0].links: bg.inputs[0].default_value = s(hor)
def haze(P, k):
    g = bpy.context.scene.compositing_node_group
    if not g: return
    how, col = P["haze"]
    for n in g.nodes:
        if n.type == "MIX" and n.data_type == "RGBA": n.inputs[7].default_value = (*col, 1)
        if n.type == "MATH" and n.operation == "MULTIPLY": a = _keep(n, "a0", n.inputs[1].default_value); n.inputs[1].default_value = a * how / (.7 + .3 * k)
        if n.type == "GLARE" and n.inputs["Type"].default_value == "Bloom": n.inputs["Saturation"].default_value = 1 + .35 * k

def depth(k):
    g = bpy.context.scene.compositing_node_group
    if not g: return
    n = g.nodes.get("vivid")
    if not n:
        out = next(q for q in g.nodes if q.type == "GROUP_OUTPUT").inputs[0]; src = out.links[0].from_socket; n = g.nodes.new("CompositorNodeHueSat"); n.name = "vivid"; g.links.new(src, n.inputs["Image"]); g.links.new(n.outputs[0], out)
    n.inputs["Saturation"].default_value = k

def at(table, x):
    """The value between two strengths."""
    a = min(2, max(1, math.floor(x))); return table[a] + (table[a + 1] - table[a]) * (x - a)
def apply(place, level=None, view=None):
    level = LEVEL if level is None else level
    if not level: return
    P, sc = PLACE[place], bpy.context.scene; k = at({**K, **P.get("k", {})}, level); v = sc.view_settings; how = (view or VIEW).split(" + "); v.view_transform = how[0]; v.look = how[1] if len(how) > 1 else "None"
    v.exposure = P.get("exposure", 0.)
    T = {**COMMON, **P["mats"], **RUNNER}
    for m in bpy.data.materials:
        if not m.node_tree or not m.users: continue
        n = base(m.name)
        if n.startswith("lig") and any(q.type == "VALTORGB" for q in m.node_tree.nodes): fibres(m, k); continue
        if n in P.get("dye", {}): dye(m, lerp((1, 1, 1), P["dye"][n], min(1.15, .35 + .65 * k)))
        if n in GLASS: tissue(m, *GLASS[n], k); continue
        if n == "person" and _skin(m): n = "person:skin"
        if n in ("turfbed", "blade"):          # the painted lines stay white, they do not grow with the green
            for q in m.node_tree.nodes:
                if q.type == "MIX" and q.data_type == "RGBA" and q.blend_type == "MIX" and not q.inputs[7].links and .4 < min(q.inputs[7].default_value[:3]) < 1: q.inputs[7].default_value = (*(.48,) * 3, 1)
        if n[:3] == "led" and n != "ledt" or n == "hq_glow" and P.get("mats", {}).get("led:cool"):          # a board is orange or blue; his turquoise is his alone
            e = next(q for q in m.node_tree.nodes if q.type == "EMISSION"); lk = e.inputs["Color"].links; c = lk[0].from_node.inputs["Color"].default_value if lk else e.inputs["Color"].default_value; n = ("led:warm" if n != "hq_glow" else "lamp") if c[0] > c[2] else "led:cool"
        if n == "ghost" and any(i.type == "RGBA" and not i.links and i.default_value[0] > i.default_value[2] * 1.5 for q in m.node_tree.nodes for i in q.inputs): n = "ghost:warm"          # an amber outline would look like strain
        h, s, b = T.get(n, (0, 1., 1.) if n.startswith(("hair", "shoes")) else (0, 1.35, 1.))
        grade(m, h * (1 if n == "ghost:warm" else min(1, .6 + .4 * k)), 1 + (s - 1) * (min(k, 1.) if n == "person:skin" else k), 1 + (b - 1) * min(k, 1.5), P.get("glow", {}).get(n))
        if n in RUNNER:
            for q in m.node_tree.nodes:
                if q.type == "BSDF_PRINCIPLED": q.inputs["Sheen Weight"].default_value = 0          # white fluff would bleach the shirt in the rim light
        if n == "person":
            for r in m.node_tree.nodes:
                if r.type == "MIX" and r.data_type == "RGBA" and r.blend_type == "MULTIPLY" and not r.inputs[6].links:          # teal clothes turn navy: turquoise is his
                    c = _keep(m, "dye0", tuple(r.inputs[6].default_value)[:3])
                    if c[1] > c[0] * 1.8 and c[2] > c[0] * 1.8: r.inputs[6].default_value = (*lerp(c, (.030, .075, .34), min(1, .7 + .3 * k)), 1)
                if r.type == "VALTORGB" and len(r.color_ramp.elements) == len(CROWD):
                    for i, (e, c) in enumerate(zip(r.color_ramp.elements, CROWD)): e.color = (*lerp(_keep(m, "c%d" % i, tuple(e.color)[:3]), _lin(c), min(1, k)), 1)
    lamps(P, k); sky(P, k); haze(P, k); depth(at(DEPTH, level))
def _lin(h): return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))
# A crowd in warm colours with dark blue between them: everything his shirt is not.
CROWD = ["#1b2450", "#f0642a", "#2f4bb0", "#f7efe2", "#16204a", "#e03a2c", "#2a3a86", "#ff7a30", "#3a2f86", "#ffffff", "#1c2140", "#3a72ea", "#f3e3cc", "#c22c3c", "#24306a", "#2a56c0"]
