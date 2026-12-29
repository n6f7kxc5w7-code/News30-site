"""The colours of the daily videos: strong and clean, made in the render.

    look.apply(sc, place)     after a place is built and lit (render.py, kit/stage.py)
    look.mood(sc, "lab")      for every frame: the lamps of the place or of the x-ray room

The owner's choice (29 December 2026): a video opens at strength 3 of 3,
"maximum", and is down to strength 1, "vibrant", in its last shot. It steps down
a little at every cut (strength()), never inside a shot. Every place has
ONE hero colour for its surroundings and rim light, and the colour opposite it on
the other side. The Runner's turquoise belongs to him alone: whatever else is
teal takes the cool colour of the place. Healthy tissue is electric blue and
cyan, strain is amber, the injury coral-red. The high-quality scenes have their
own table: hq/vivid.py. STORY_LOOK=0 brings back the old film look."""
import colorsys, os
import bpy
LEVEL = int(os.environ.get("STORY_LOOK", "3"))
FROM, TO = 3., 1.                                              # strength of the first and of the last 3D shot
VIEW = "Khronos PBR Neutral"
EXPOSURE, DEPTH = (.12, .40), (.96, 1.13)                     # brightness, and how far colours stand from grey in the light itself: at strength 1, at strength 3
lin = lambda h: tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))
base = lambda s: s.split(".")[0]

ORANGE, GOLD, BLUE, CYAN, PINK, RED = "#FF7A1A", "#FFB52E", "#1E6BFF", "#19C8FF", "#FF2E88", "#FF3B24"
# family: (what teal becomes: hue in degrees, tint of grey things, how much, rim light, light from the other side)
FAMILY = {
    "night": (222, "#3E6BFF", .55, ORANGE, BLUE), "blue": (218, "#4F86FF", .62, ORANGE, BLUE), "ice": (214, "#6FB2FF", .40, ORANGE, BLUE), "deep": (232, "#2F4BFF", .60, ORANGE, CYAN),
    "violet": (254, "#7A4DFF", .60, ORANGE, "#6A3BFF"), "magenta": (290, "#C04DFF", .55, PINK, BLUE), "gold": (28, "#FFB43C", .55, GOLD, BLUE), "amber": (222, "#FF9A45", .45, ORANGE, BLUE),
    "red": (356, "#FF7A4A", .24, RED, BLUE), "flesh": (350, "#FF4A4A", .45, "#FF6A3A", BLUE), "fire": (250, "#FF6A30", .55, "#FF4A10", "#5A3BFF"), "green": (150, "#5CD65C", .35, GOLD, "#2E8BFF"), "home": (218, "#FFE0C0", .25, ORANGE, BLUE),
}
PLACE = {
    "night": ("football", "soccer", "baseball", "athletics", "basketball", "football stadium", "soccer stadium", "basketball arena", "athletics track"),
    "blue": ("office", "open", "open ground", "clinic", "street", "open-plan office", "trading floor", "airport", "port", "launch pad", "tennis court", "hospital room", "operating theatre", "polling station", "flat map table", "wind and solar farm", "press room", "locker room"),
    "ice": ("arctic", "ski slope"), "deep": ("ocean floor", "swimming pool", "3D globe", "orbit", "deep space", "moon"), "violet": ("server room", "inside a chip", "storm sky", "research lab", "motorway"), "magenta": ("phone interior", "cell level", "robot lab"),
    "gold": ("bank vault",), "amber": ("construction site", "factory line", "warehouse", "oil rig", "power station", "supermarket", "train station"), "red": ("parliament", "courtroom", "summit table", "boxing ring", "race track"),
    "flesh": ("inside a blood vessel", "heart", "lungs", "brain", "stomach"), "fire": ("volcano", "mars", "desert"), "green": ("rainforest",), "home": ("apartment", "school"),
}
HERO = {p: f for f, ps in PLACE.items() for p in ps}
LAB = (CYAN, BLUE)                                             # the lamps of the x-ray room
SKIN = ("skin", "hand", "face", "person", "people", "folk")    # natural, whatever the strength
GRASS = ("grass", "blades", "pitch", "lawn", "leaf", "darkleaf", "palm", "green", "lime")     # rich green, never olive
KEEP = ("grey", "hair", "healthy", "injured", "tendon", "bone", "bones", "tissue", "tissuedim", "focus", "skull", "scan")
CUT = (.42, .47, .565, .62)                                    # where teal begins and ends (hue 0-1)

def strength(shots, i):
    """How strong the colours of shot i are. shots: the 3D shots, in order: [(first frame, ...)] or timeline shots."""
    at = [q["frame0"] for q in shots]; span = max(1, at[-1] - at[0]); return FROM + (TO - FROM) * min(1., max(0., (at[i] - at[0]) / span))
DIALS = []                                                     # (socket, its value at strength 1, at strength 3)
def _dial(g, lo, hi):
    v = _add(g, "ShaderNodeValue").outputs[0]; v.default_value = hi; DIALS.append((v, lo, hi)); return v
def _add(nt, kind, vals={}, **attrs):
    n = nt.nodes.new(kind)
    for k, v in attrs.items(): setattr(n, k, v)
    for k, v in vals.items():
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, n.inputs[k])
        else: n.inputs[k].default_value = v
    return n
def _step(name, cool, sat, val, tint=None, amount=0., cap=1., green=0., cut=CUT):
    """One colour step, shared by all materials that need it.
    cool: the hue teal turns to (0-1). sat, val: strength and brightness.
    green: how far grass turns from yellow to green. tint, amount: the colour grey things get. cap: how strong a colour may be."""
    g = bpy.data.node_groups.new(name, "ShaderNodeTree"); g.interface.new_socket("Color", in_out="INPUT", socket_type="NodeSocketColor"); g.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    i, o = _add(g, "NodeGroupInput"), _add(g, "NodeGroupOutput"); m = lambda op, *a: _add(g, "ShaderNodeMath", dict(enumerate(a)), operation=op).outputs[0]
    s = _add(g, "ShaderNodeSeparateColor", {0: i.outputs[0]}, mode="HSV").outputs; h = s[0]
    into = None
    if green: h = m("ADD", h, m("MULTIPLY", green, m("MULTIPLY", _add(g, "ShaderNodeMapRange", {0: h, 1: .10, 2: .17}).outputs[0], _add(g, "ShaderNodeMapRange", {0: h, 1: .40, 2: .33}).outputs[0])))
    if cool is not None:
        a, b, c, d = cut; into = m("MULTIPLY", _add(g, "ShaderNodeMapRange", {0: h, 1: a, 2: b}).outputs[0], _add(g, "ShaderNodeMapRange", {0: h, 1: d, 2: c}).outputs[0]); h = m("FRACT", m("ADD", m("ADD", h, 1.), m("MULTIPLY", into, m("SUBTRACT", cool, (b + c) / 2))))
    into = into if cut is not CUT else None
    S = m("MINIMUM", cap, m("SUBTRACT", 1., m("POWER", m("SUBTRACT", 1., m("MINIMUM", s[1], .999)), _dial(g, 1 + (sat - 1) * (.30 if sat > 1.05 else 1), sat)))); gain = _dial(g, 1 + (val - 1) * .45, val); V = m("MULTIPLY", s[2], gain if into is None else m("ADD", 1., m("MULTIPLY", into, m("SUBTRACT", gain, 1.))))          # a step for one hue leaves the others as bright as they were
    out = _add(g, "ShaderNodeCombineColor", {0: h, 1: S, 2: V}, mode="HSV").outputs[0]
    if tint:
        L = .2126 * tint[0] + .7152 * tint[1] + .0722 * tint[2]; t = tuple(min(3.2, c / max(L, .08)) for c in tint); grey = m("POWER", m("SUBTRACT", 1., S), 2.); bright = _add(g, "ShaderNodeMapRange", {0: V, 1: .85, 2: .35}).outputs[0]
        dyed = _add(g, "ShaderNodeVectorMath", {0: out, 1: t}, operation="MULTIPLY").outputs[0]; mx = _add(g, "ShaderNodeMix", data_type="RGBA"); g.links.new(m("MULTIPLY", m("MULTIPLY", grey, _dial(g, amount * .45, amount)), m("ADD", .45, m("MULTIPLY", bright, .55))), mx.inputs[0]); g.links.new(out, mx.inputs[6]); g.links.new(dyed, mx.inputs[7]); out = mx.outputs[2]
    g.links.new(out, o.inputs[0]); return g
def _through(nt, sock, g):
    n = nt.nodes.new("ShaderNodeGroup"); n.node_tree = g; n.name = "look"
    if sock.links: nt.links.new(sock.links[0].from_socket, n.inputs[0])
    else: n.inputs[0].default_value = tuple(sock.default_value)
    nt.links.new(n.outputs[0], sock)
def _colours(m, surface=True, light=True):
    """The places where a material gets its colour."""
    for n in list(m.node_tree.nodes):
        if n.type == "BSDF_PRINCIPLED":
            if surface: yield n.inputs["Base Color"]
            e = n.inputs["Emission Strength"]
            if light and (e.links or e.default_value): yield n.inputs["Emission Color"]
        elif n.type == "EMISSION" and light or n.type in ("BSDF_DIFFUSE", "BSDF_TRANSLUCENT", "BSDF_GLOSSY") and surface: yield n.inputs["Color"]
HURT = []                                                      # 0 = holds (amber), 1 = hurt (coral-red)
def _tissue(m, pale):
    """Healthy: electric blue, cyan, ice. Hurt: amber while it holds, coral-red when it tears."""
    n = base(m.name); nt = m.node_tree; set_ = lambda s, c: setattr(s, "default_value", (*c, 1))
    to = {"healthy": (.012, .16, 1.), "tendon": (.03, .55, 1.), "bone": (.12, .85, 1.25), "bones": (.14, 1.05, 1.65), "tissue": (.02, .30, 1.), "tissuedim": (.02, .24, 1.), "skull": (.06, .60, 1.2), "injured": (1., .085, .045), "focus": (1., .095, .05)}.get(n)
    for q in list(nt.nodes):
        if q.type == "RGB" and n == "injured":
            tear = next((v.outputs[0] for v in nt.nodes if v.type == "VALUE" and base(v.name).startswith("tear") or v.type == "VALUE" and v.label == "tear"), None); outs = [l.to_socket for l in q.outputs[0].links]
            if tear: k = _add(nt, "ShaderNodeMath", {0: tear, 1: 5.}, operation="MULTIPLY", use_clamp=True); mx = _add(nt, "ShaderNodeMix", {0: k.outputs[0]}, data_type="RGBA"); mx.inputs[6].default_value = (1., .42, .02, 1); mx.inputs[7].default_value = (*to, 1); [nt.links.new(mx.outputs[2], s) for s in outs]
            else: set_(q.outputs[0], to)
        elif q.type == "RGB": set_(q.outputs[0], to)
        elif q.type == "MIX" and q.data_type == "RGBA":
            for j in (6, 7):
                s = q.inputs[j]
                if s.links: continue
                if j == 7 and n in ("injured", "focus"): set_(s, (1., .34, .10))          # the pulse
                elif j == 6 and n == "focus":
                    k = _add(nt, "ShaderNodeValue").outputs[0]; k.default_value = 1; HURT.append(k); mx = _add(nt, "ShaderNodeMix", {0: k}, data_type="RGBA"); mx.inputs[6].default_value = (1., .42, .02, 1); mx.inputs[7].default_value = (*to, 1); nt.links.new(mx.outputs[2], s)
        elif q.type == "EMISSION" and not q.inputs["Color"].links: set_(q.inputs["Color"], to)
    for q in [q for q in nt.nodes if q.type == "EMISSION"]: _through(nt, q.inputs["Color"], pale)

def ours():
    """→ (materials of the Runner, materials of the other player)"""
    rigs = {}
    for o in bpy.data.objects:
        if o.type == "MESH":
            for md in o.modifiers:
                if md.type == "ARMATURE" and md.object: rigs.setdefault(md.object, []).append(o)
    a, b = set(), set()
    for obs in rigs.values(): (a if any(base(o.name) == "hair" for o in obs) else b).update(m for o in obs for m in o.data.materials if m)
    return a, b - a

def apply(sc, place):
    if not LEVEL: return
    fam = HERO.get(place or "football", "blue"); cool, tint, amount, rim, other = FAMILY[fam]; sc["look_rim"], sc["look_other"] = rim, other
    v = sc.view_settings; v.view_transform, v.look, v.exposure = VIEW, "None", EXPOSURE[1]; DIALS.clear(); HURT.clear(); mine, rival = ours()
    env = _step("look place", cool / 360, 1.75, .92, lin(tint), amount); glow = _step("look light", cool / 360, 1.7, 1.); warm = fam in ("home", "gold", "amber", "red", "fire", "flesh"); hero = _step("look runner", .535 if warm else .50, 2.4, 1.6); suit = _step("look suit", .535 if warm else .522, 2.0, 8., cap=.93, cut=(.55, .58, .68, .72));          # under warm lamps a turquoise needs more blue to stay one
    foe = _step("look rival", None, 1.9, 1.5); skin = _step("look skin", cool / 360, 1.12, 1.08, cap=.72)
    lab = _step("look lab", .60, 1.9, .9, lin("#2F6BFF"), .7); labglow = _step("look labglow", .575, 1.8, 1.1)
    lawn = _step("look grass", None, 1.45, 1.75, green=.055); pitch = _step("look pitch", None, 1.45, 1.0, green=.018, cap=.88)          # a pitch is green already: more would be neon
    dark = _step("look overall", .52 if warm else .50, 1.9, 3.4)
    suited = any(base(q.name) == "jacket" for q in mine)          # a navy suit is lost in a blue room: his is turquoise, too
    cash = _step("look cash", .335, 3.2, 1.35, cut=(.26, .32, .50, .55))
    overall = any(base(q.name) == "overall" for q in mine)
    air = _step("look air", cool / 360, 1.8, 1.15, lin("#6A4DFF"), 1.)          # clouds of storm and ash: never grey
    ice = lin("#1E8BFF"); pale = _step("look tissue", None, 1.0, 1.); DIALS[-2] = (DIALS[-2][0], .62, 1.)
    for m in bpy.data.materials:
        nt = m.node_tree
        if not nt or not m.users or nt.nodes.get("look"): continue
        n = base(m.name)
        if n in KEEP and n not in ("grey", "hair"): _tissue(m, pale); continue          # they hang on his rig, too
        if m in mine or m in rival:
            # Glass in the x-ray: electric blue edges; the scan line is cyan, amber is for strain.
            for q in nt.nodes:
                if q.type == "EMISSION" and not q.inputs["Color"].links: q.inputs["Color"].default_value = (.10, .45, 1., 1) if q.inputs["Color"].default_value[0] < .6 else (.12, .75, 1., 1)
            if n not in ("grey", "hair"): [_through(nt, s, foe if m in rival else suit if suited and n in ("jacket", "trousers") else dark if overall and n in ("overall", "trousers") else hero) for s in _colours(m, light=False)]
            for q in nt.nodes:
                if q.type == "BSDF_PRINCIPLED" and n != "hair": q.inputs["Sheen Weight"].default_value = 0
            if n == "hair":          # it was made for the old film look, which bleaches browns
                for q in nt.nodes:
                    if q.type == "HUE_SAT": q.inputs["Saturation"].default_value, q.inputs["Value"].default_value = 1.08, .80
            continue
        lib = n[2:] if n[:2] == "k_" else n          # the library's own materials
        if lib in ("cash", "money", "banknote", "notes", "note"): [_through(nt, s, cash) for s in _colours(m)]; continue
        if lib in GRASS: [_through(nt, s, lawn if lib in ("grass", "blades") else pitch) for s in _colours(m)]; continue
        if n in ("labfloor", "labwall", "beamA", "beamC", "dust") or n.startswith("panel") and place not in ("office", "clinic"):
            for s in _colours(m):
                for q in nt.nodes:          # the amber lines of the grid turn blue
                    for i in q.inputs:
                        if i.type == "RGBA" and not i.links and i.default_value[0] > i.default_value[2] * 2 and i.default_value[0] > .3: i.default_value = (*ice, 1)
                _through(nt, s, labglow if s.node.type == "EMISSION" or s.name.startswith("Emission") else lab)
            continue
        if fam in ("violet", "fire") and any(k in n.lower() for k in ("cloud", "tornado", "ash")): [_through(nt, q, air) for q in _colours(m)]; continue
        if any(k in n.lower() for k in SKIN): [_through(nt, s, skin) for s in _colours(m)]; continue
        for s in _colours(m): _through(nt, s, glow if s.node.type == "EMISSION" or s.name.startswith("Emission") else env)
    wn = sc.world and sc.world.node_tree
    if wn and not wn.nodes.get("look"):
        sky = _step("look sky", cool / 360 if fam not in ("fire", "gold", "red", "flesh") else 228 / 360, 1.9, 1.0, *((lin(FAMILY[fam][1] if fam == "violet" else "#7A3BFF"), .95) if fam in ("violet", "fire") else ()))          # a grey sky takes the colour of the storm or the ash
        for q in list(wn.nodes):
            if q.type == "BACKGROUND" and not (q.inputs[0].links and q.inputs[0].links[0].from_node.type == "TEX_ENVIRONMENT"): _through(wn, q.inputs[0], sky)
    for o in sc.objects:          # the lamps of the set itself: warm ones warmer, cool ones bluer
        if o.type != "LIGHT" or base(o.data.name) in ("key", "rim", "fill"): continue
        h, s, w = colorsys.rgb_to_hsv(*o.data.color); h = cool / 360 if .42 < h < .60 and s > .08 else h; o.data.color = colorsys.hsv_to_rgb(h, 1 - (1 - s) ** (1.15 if warm and h < .2 else 2.), w)
    sc["look_power"] = 0.; mood(sc, "place", FROM)
def _depth(sc, k):
    """The last step of the lens. It works on light, before the view transform, so highlights keep their detail."""
    g = sc.compositing_node_group
    if not g: return
    n = g.nodes.get("look")
    if not n:
        out = next(q for q in g.nodes if q.type == "GROUP_OUTPUT").inputs[0]
        if not out.links: return
        src = out.links[0].from_socket; n = g.nodes.new("CompositorNodeHueSat"); n.name = "look"; g.links.new(src, n.inputs["Image"]); g.links.new(n.outputs[0], out)
    n.inputs["Saturation"].default_value = k
def mood(sc, which, power=None, hurt=True):
    """Two rim lights in opposite colours; the front stays neutral, so grey stays grey."""
    if not LEVEL: return
    for k in HURT: k.default_value = float(hurt)
    if power is not None and power != sc.get("look_power"):
        sc["look_power"] = power; w = (power - 1) / 2
        for v, lo, hi in DIALS: v.default_value = lo + (hi - lo) * w
    w = (sc.get("look_power", FROM) - 1) / 2; _depth(sc, DEPTH[0] + (DEPTH[1] - DEPTH[0]) * w); sc.view_settings.exposure = EXPOSURE[0] + (EXPOSURE[1] - EXPOSURE[0]) * w; w = .55 + .45 * w; soft = lambda c: tuple(1 + (x - 1) * w for x in lin(c))
    rim, other = LAB if which == "lab" else (sc.get("look_rim", ORANGE), sc.get("look_other", BLUE))
    for l in bpy.data.lights:
        n = base(l.name)
        if n == "key": l.color = (1, .97, .94)
        elif n == "rim": l.color = tuple(.22 + .78 * c for c in soft(rim))          # seen from behind he must keep his own colours
        elif n == "fill": l.color = tuple(.45 + .55 * c for c in soft(other))
def haze(col, k):
    """Distance haze: less of it, and in the colour of the air instead of grey."""
    if not LEVEL: return col, k
    h, s, v = colorsys.rgb_to_hsv(*col); fam = FAMILY[HERO.get(bpy.context.scene.get("look_place") or "football", "blue")]; h = fam[0] / 360 if .42 < h < .62 else h
    return colorsys.hsv_to_rgb(h, 1 - (1 - s) ** 1.9, v * .75), k * .55
