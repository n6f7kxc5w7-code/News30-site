"""The asset library's toolbox. A set is a function that gets a Kit and fills
it (sets_*.py); a prop is a function that fills a Mold (props_*.py).

  Mold   collects simple shapes into ONE mesh with shared materials, so a
         prop costs its memory once however often it is used
  Kit    one set: puts props and people in it, keeps what moves (ticks), the
         three camera moves, the light for day and night, and checks itself

Everything is modelled here from simple shapes: no outside files, no real
brand, team, company, building or person. Metres; the Runner stands near the
origin and looks towards -Y, the cameras look towards +Y, so a set is a stage
that is open at the front.
"""
import math, os, sys
from contextlib import contextmanager
import numpy as np
import bpy
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bl import *
import sets as old
from sets import raw_mesh, no_shadow

V = lambda *a: np.array(a, float)
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1., max(0., (x - a) / (b - a))))
UP = Vector((0, 0, 1))

# ── materials: made once, called by name ────────────────────────────────────
PAL = {  # name: (colour, roughness, metal)
    "cream": ("#D8D2C4", .55, 0), "white": ("#E6E4DE", .45, 0), "grey": ("#8A9698", .6, 0), "dark": ("#24383E", .5, 0), "black": ("#0E1518", .45, 0), "petrol": ("#1D3A41", .55, 0), "teal": ("#2C7A84", .5, 0), "deep": ("#17454D", .55, 0),
    "amber": ("#D9912B", .45, 0), "coral": ("#C96F54", .5, 0), "rust": ("#8C4A35", .7, 0), "sand": ("#C9B48C", .85, 0), "red": ("#A8382C", .45, 0), "blue": ("#2F5F9A", .5, 0), "sky": ("#7FB2C4", .5, 0), "green": ("#3E7A4A", .6, 0), "lime": ("#7FA04A", .6, 0),
    "navy": ("#1B2536", .7, 0), "yellow": ("#E0B23A", .5, 0), "orange": ("#D8702A", .5, 0), "pink": ("#C98A93", .6, 0), "purple": ("#5D4A78", .6, 0), "brown": ("#5C3B25", .7, 0), "tan": ("#A9825A", .7, 0), "skin": ("#B98564", .6, 0),
    "steel": ("#8E989B", .32, .8), "iron": ("#3B4548", .45, .7), "chrome": ("#C9CFD0", .12, 1), "gold": ("#D6A343", .25, 1), "copper": ("#B5714A", .28, 1), "rubber": ("#15191B", .85, 0), "leather": ("#3A241A", .45, 0), "paper": ("#E9E5DA", .8, 0), "card": ("#B08A5B", .85, 0), "plaster": ("#C4C6BF", .9, 0), "bone": ("#DDD3BD", .5, 0), "flesh": ("#A8504A", .4, 0),
}
CLOCKS = old.CLOCKS
_mats = {}
def reset(): _mats.clear()
def _coord(nt, k="Object"): return add(nt, "ShaderNodeTexCoord").outputs[k]
def _noise(nt, vec, scale, detail=3, rough=.55, stretch=None):
    if stretch: vec = add(nt, "ShaderNodeMapping", {0: vec, "Scale": stretch}).outputs[0]
    return add(nt, "ShaderNodeTexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough}).outputs[0]
def mixc(nt, k, a, b):
    n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"
    for i, x in ((0, k), (6, a), (7, b)):
        if isinstance(x, bpy.types.NodeSocket): nt.links.new(x, n.inputs[i])
        else: n.inputs[i].default_value = (*x, 1) if isinstance(x, tuple) and len(x) == 3 else x
    return n.outputs[2]
def stretch(nt, x, lo, hi): return add(nt, "ShaderNodeMapRange", {0: x, 1: lo, 2: hi}).outputs[0]
def mul(nt, *k):
    r = k[0]
    for q in k[1:]: r = math_(nt, "MULTIPLY", r, q)
    return r
def xyz(nt, v): return add(nt, "ShaderNodeSeparateXYZ", {0: v}).outputs
def lit(nt, col, rough, metal=0., bump=None, dist=.01, power=.5, spec=.5, alpha=None):
    """The usual surface."""
    b = add(nt, "ShaderNodeBsdfPrincipled", {"Roughness": rough, "Metallic": metal, "Specular IOR Level": spec})
    if isinstance(col, bpy.types.NodeSocket): nt.links.new(col, b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = (*col, 1)
    if bump is not None: nt.links.new(add(nt, "ShaderNodeBump", {"Height": bump, "Strength": power, "Distance": dist}).outputs[0], b.inputs["Normal"])
    add(nt, "ShaderNodeOutputMaterial", {"Surface": b.outputs[0]}); return b
def shine(nt, col, strength, alpha=None):
    """Light without shading; alpha: how solid it is."""
    e = add(nt, "ShaderNodeEmission", {1: strength})
    if isinstance(col, bpy.types.NodeSocket): nt.links.new(col, e.inputs[0])
    else: e.inputs[0].default_value = (*col, 1)
    out = e.outputs[0]
    if alpha is not None: out = add(nt, "ShaderNodeMixShader", {0: alpha, 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: out}).outputs[0]
    add(nt, "ShaderNodeOutputMaterial", {"Surface": out})
def clock(nt): v = value(nt, "clock"); CLOCKS.append(v); return v
def colour(c): return srgb(c) if isinstance(c, str) and c[0] == "#" else srgb(PAL[c][0]) if isinstance(c, str) else c

def _wood(nt, a="#8A6038", b="#5E3D22"):
    c = _coord(nt); n = _noise(nt, c, 3, 4, .6, (1, 9, 9)); lit(nt, mixc(nt, stretch(nt, n, .35, .65), srgb(b), srgb(a)), .45, bump=n, dist=.002, power=.3)
def _planks(nt, a="#A87B4C", b="#7E5733", w=.12):
    p = xyz(nt, _coord(nt)); i = math_(nt, "FLOOR", math_(nt, "DIVIDE", p[0], w)); r = add(nt, "ShaderNodeTexWhiteNoise", {"W": i}, noise_dimensions="1D").outputs["Value"]; f = math_(nt, "FRACT", math_(nt, "DIVIDE", p[0], w)); gap = math_(nt, "LESS_THAN", f, .03)
    n = _noise(nt, _coord(nt), 2.2, 4, .6, (7, 1, 1)); col = mixc(nt, stretch(nt, math_(nt, "ADD", mul(nt, n, .7), mul(nt, r, .35)), .3, .8), srgb(b), srgb(a)); lit(nt, mixc(nt, gap, col, srgb("#2B1B10")), .28, bump=n, dist=.001, power=.2)
def _tiles(nt, a, b, w=.6, gap=.012, rough=.25, line="#5E6A6B"):
    p = xyz(nt, add(nt, "ShaderNodeNewGeometry").outputs["Position"]); fx, fy = (math_(nt, "FRACT", math_(nt, "DIVIDE", p[i], w)) for i in (0, 1)); g = math_(nt, "MAXIMUM", math_(nt, "LESS_THAN", fx, gap / w), math_(nt, "LESS_THAN", fy, gap / w))
    r = add(nt, "ShaderNodeTexWhiteNoise", {"Vector": add(nt, "ShaderNodeCombineXYZ", {0: math_(nt, "FLOOR", math_(nt, "DIVIDE", p[0], w)), 1: math_(nt, "FLOOR", math_(nt, "DIVIDE", p[1], w))}).outputs[0]}).outputs["Value"]
    n = _noise(nt, add(nt, "ShaderNodeNewGeometry").outputs["Position"], 6, 4); lit(nt, mixc(nt, g, mixc(nt, math_(nt, "ADD", mul(nt, r, .6), mul(nt, n, .4)), srgb(a), srgb(b)), srgb(line)), math_(nt, "ADD", rough, mul(nt, n, .15)), bump=math_(nt, "SUBTRACT", 1, g), dist=.002, power=.4)
def _wall_tiles(nt, a, w=.2, h=.2, line="#A9B2AF"):
    q = xyz(nt, add(nt, "ShaderNodeNewGeometry").outputs["Position"]); n_ = xyz(nt, add(nt, "ShaderNodeNewGeometry").outputs["Normal"]); u = math_(nt, "ADD", mul(nt, q[0], math_(nt, "ABSOLUTE", n_[1])), mul(nt, q[1], math_(nt, "ABSOLUTE", n_[0])))
    g = math_(nt, "MAXIMUM", math_(nt, "LESS_THAN", math_(nt, "FRACT", math_(nt, "DIVIDE", u, w)), .05), math_(nt, "LESS_THAN", math_(nt, "FRACT", math_(nt, "DIVIDE", q[2], h)), .05)); lit(nt, mixc(nt, g, srgb(a), srgb(line)), .18, bump=math_(nt, "SUBTRACT", 1, g), dist=.002, power=.4)
def _brick(nt, a="#7E4836", b="#5F3528", line="#8E877A"):
    q = xyz(nt, add(nt, "ShaderNodeNewGeometry").outputs["Position"]); n_ = xyz(nt, add(nt, "ShaderNodeNewGeometry").outputs["Normal"]); u = math_(nt, "ADD", mul(nt, q[0], math_(nt, "ABSOLUTE", n_[1])), mul(nt, q[1], math_(nt, "ABSOLUTE", n_[0])))
    t = add(nt, "ShaderNodeTexBrick", {"Vector": add(nt, "ShaderNodeCombineXYZ", {0: u, 1: q[2]}).outputs[0], "Color1": (*srgb(a), 1), "Color2": (*srgb(b), 1), "Mortar": (*srgb(line), 1), "Scale": 1., "Mortar Size": .008, "Brick Width": .24, "Row Height": .075}); lit(nt, t.outputs[0], .85, bump=math_(nt, "SUBTRACT", 1, t.outputs[1]), dist=.004)
def _rough(a, b, scale, dist, rough=.9, detail=6, spec=.3):
    def f(nt): P = add(nt, "ShaderNodeNewGeometry").outputs["Position"]; n = _noise(nt, P, scale, detail, .6); m = _noise(nt, P, scale * 9, 3); lit(nt, mixc(nt, stretch(nt, n, .3, .7), srgb(a), srgb(b)), rough, bump=math_(nt, "ADD", n, mul(nt, m, .25)), dist=dist, power=.6, spec=spec)
    return f
def _ribs(a, step=.16, rough=.45, metal=.3):
    def f(nt):
        q = xyz(nt, add(nt, "ShaderNodeNewGeometry").outputs["Position"]); n_ = xyz(nt, add(nt, "ShaderNodeNewGeometry").outputs["Normal"]); u = math_(nt, "ADD", mul(nt, q[0], math_(nt, "ABSOLUTE", n_[1])), mul(nt, q[1], math_(nt, "ABSOLUTE", n_[0]))); w = math_(nt, "SINE", mul(nt, u, 2 * math.pi / step))
        lit(nt, mixc(nt, stretch(nt, _noise(nt, _coord(nt), 1.3, 4), .3, .8), colour(a), tuple(c * .62 for c in colour(a))), rough, metal, bump=w, dist=.02, power=.8)
    return f
def _water(nt, a="#0E3A44", b="#2F7F88", scale=.8, speed=.35, rough=.06, height=.10):
    P = add(nt, "ShaderNodeNewGeometry").outputs["Position"]; t = clock(nt); q = xyz(nt, P); n = add(nt, "ShaderNodeTexNoise", {"Vector": P, "W": mul(nt, t, speed), "Scale": scale, "Detail": 4, "Distortion": .6}, noise_dimensions="4D").outputs[0]
    lit(nt, mixc(nt, stretch(nt, n, .35, .7), srgb(a), srgb(b)), rough, bump=n, dist=height, power=.8, spec=.6)
def _leaf(nt, a="#2C5A2E", b="#5E8A3C"):
    r = add(nt, "ShaderNodeObjectInfo").outputs["Random"]; n = _noise(nt, _coord(nt), 5, 3); lit(nt, mixc(nt, stretch(nt, math_(nt, "ADD", mul(nt, r, .5), mul(nt, n, .7)), .3, .9), srgb(a), srgb(b)), .65, bump=n, dist=.05, power=.7, spec=.2)
def _glass(nt, tint=(.80, .90, .92)):
    f = add(nt, "ShaderNodeFresnel", {0: 1.35}).outputs[0]; mx = add(nt, "ShaderNodeMixShader", {0: math_(nt, "ADD", mul(nt, f, .8), .04), 1: add(nt, "ShaderNodeBsdfTransparent", {0: (*tint, 1)}).outputs[0], 2: add(nt, "ShaderNodeBsdfGlossy", {"Color": (.9, .95, 1, 1), "Roughness": .05}).outputs[0]}); add(nt, "ShaderNodeOutputMaterial", {"Surface": mx.outputs[0]})
def _window(nt):
    """Big panes: a faint sheen instead of real reflections, so no lamp or speck shows in the sky."""
    q = xyz(nt, _coord(nt)); w = math_(nt, "ADD", mul(nt, q[0], .7), mul(nt, q[2], .45)); k = math_(nt, "ADD", .02, mul(nt, math_(nt, "GREATER_THAN", math_(nt, "FRACT", w), .72), .035)); mx = add(nt, "ShaderNodeAddShader", {0: add(nt, "ShaderNodeBsdfTransparent", {0: (.90, .95, .97, 1)}).outputs[0], 1: add(nt, "ShaderNodeEmission", {0: (.6, .85, .95, 1), 1: mul(nt, k, .35)}).outputs[0]}); add(nt, "ShaderNodeOutputMaterial", {"Surface": mx.outputs[0]})
def _mesh(nt, col="#A9B2B3", step=.05, wide=.16):
    """Netting and wire fences: mostly air."""
    q = xyz(nt, _coord(nt)); n_ = xyz(nt, add(nt, "ShaderNodeNewGeometry").outputs["Normal"]); u = math_(nt, "ADD", mul(nt, q[0], math_(nt, "SQRT", math_(nt, "ABSOLUTE", n_[1]))), mul(nt, q[1], math_(nt, "ABSOLUTE", n_[0]))); w = math_(nt, "ADD", q[2], mul(nt, q[1], math_(nt, "ABSOLUTE", n_[2])))
    k = math_(nt, "MAXIMUM", *(math_(nt, "LESS_THAN", math_(nt, "FRACT", math_(nt, "DIVIDE", x, step)), wide) for x in (u, w))); b = lit(nt, srgb(col), .6); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); nt.links.new(add(nt, "ShaderNodeMixShader", {0: k, 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: b.outputs[0]}).outputs[0], out.inputs[0])
NIGHT = [False]
def _puff(nt, col="#D6DDDD", power=.52):
    """Smoke and steam: a ball that fades to nothing at its edge. It shades
    itself (light from above) instead of being lit: that way it has no grain. Only the front of the ball counts."""
    lw = math_(nt, "SUBTRACT", 1, add(nt, "ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]); n = _noise(nt, _coord(nt), 1.6, 3); k = mul(nt, math_(nt, "POWER", lw, 2.6), stretch(nt, n, .2, .7), power, math_(nt, "SUBTRACT", 1, add(nt, "ShaderNodeNewGeometry").outputs["Backfacing"])); up = stretch(nt, xyz(nt, add(nt, "ShaderNodeNewGeometry").outputs["Normal"])[2], -1, 1)
    mx = add(nt, "ShaderNodeMixShader", {0: k, 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: add(nt, "ShaderNodeEmission", {0: (*srgb(col), 1), 1: mul(nt, math_(nt, "ADD", .70, mul(nt, up, .5)), .30 if NIGHT[0] else 1.)}).outputs[0]}); add(nt, "ShaderNodeOutputMaterial", {"Surface": mx.outputs[0]})
def _varied(cols, rough=.6, metal=0.):
    """One colour per copy, by chance."""
    def f(nt):
        r = add(nt, "ShaderNodeTexWhiteNoise", {"W": math_(nt, "ADD", mul(nt, add(nt, "ShaderNodeObjectInfo").outputs["Random"], 97.3), len(cols) * .37 + len(_mats) * 1.7)}, noise_dimensions="1D").outputs["Value"]; ramp = add(nt, "ShaderNodeValToRGB", {0: r}); c = ramp.color_ramp; c.interpolation = "CONSTANT"
        while len(c.elements) < len(cols): c.elements.new(.5)
        for i, (e, h) in enumerate(zip(c.elements, cols)): e.position = i / len(cols); e.color = (*colour(h), 1)
        lit(nt, ramp.outputs[0], rough, metal)
    return f
SPECIAL = {
    "wood": _wood, "darkwood": lambda nt: _wood(nt, "#5A3A24", "#352015"), "palewood": lambda nt: _wood(nt, "#C6A578", "#A48255"), "planks": _planks, "parquet": lambda nt: _planks(nt, "#B98D58", "#96693C", .09), "decking": lambda nt: _planks(nt, "#8C7A64", "#6A5A48", .14),
    "tiles": lambda nt: _tiles(nt, "#AEB6B2", "#C6CAC3"), "darktiles": lambda nt: _tiles(nt, "#3A4A4E", "#4C5E62", .6, line="#1E2A2D"), "smalltiles": lambda nt: _tiles(nt, "#5E8C92", "#79A5A8", .15, .008, line="#C9D2D0"), "whitetiles": lambda nt: _wall_tiles(nt, "#D6DAD5"), "tealtiles": lambda nt: _wall_tiles(nt, "#3B7F87", .15, .15), "marble": lambda nt: _tiles(nt, "#C9C5BA", "#DCD8CE", 1.2, .008, .12, "#9A968C"), "paving": lambda nt: _tiles(nt, "#7E8684", "#989E99", .8, .02, .7, "#4A5250"),
    "brick": _brick, "greybrick": lambda nt: _brick(nt, "#7C8482", "#626B6A", "#A2A8A4"), "concrete": _rough("#7B8483", "#9AA19D", .9, .006, .85), "darkconcrete": _rough("#3F4A4C", "#566264", .9, .006, .85), "asphalt": _rough("#23292B", "#343C3E", 2.2, .008, .9), "carpet": _rough("#2A4A50", "#33575D", 40, .004, .95, 3, .1), "redcarpet": _rough("#6E2A22", "#7E342A", 40, .004, .95, 3, .1), "greycarpet": _rough("#4A5658", "#586567", 40, .004, .95, 3, .1), "wall": _rough("#A9AFA8", "#B7BCB4", .5, .002, .9), "tealwall": _rough("#2C5A62", "#34666E", .5, .002, .9), "petrolwall": _rough("#1C363D", "#234149", .5, .002, .85), "warmwall": _rough("#BBAE97", "#C8BCA6", .5, .002, .9),
    "lawn": _rough("#2E5A24", "#4A7A34", 1.1, .03, .95, 6, .15), "drygrass": _rough("#6E6A36", "#8E8648", 1.1, .03, .95, 6, .15), "soil": _rough("#4A3524", "#6A4E36", 1.4, .04, .95), "gravel": _rough("#6A6C68", "#94958E", 7, .03, .95), "desert": _rough("#B98A52", "#D3A768", .25, .12, .95, 6, .15), "beach": _rough("#C2A878", "#D8C294", .8, .05, .95, 6, .15), "snow": _rough("#C9D6DC", "#E8EEF0", .5, .06, .7, 6, .3), "ice": _rough("#8FB6C2", "#C6DEE4", .4, .03, .15, 5, .7), "rock": _rough("#4A4B48", "#7A7A74", .6, .25, .95, 8, .2), "darkrock": _rough("#1E1F20", "#3A3836", .7, .25, .95, 8, .2), "moon": _rough("#55565A", "#8C8D90", .35, .15, 1., 8, .1), "mars": _rough("#7E3F22", "#B0673A", .3, .15, 1., 8, .1), "clay": _rough("#9A4A2C", "#B05E3A", 1.6, .012, .95, 5, .15),
    "cladding": _ribs("#8A9698"), "tealcladding": _ribs("deep"), "rustcladding": _ribs("rust", .16, .7, .1), "grill": _ribs("#3B4548", .06, .4, .7), "leaf": _leaf, "darkleaf": lambda nt: _leaf(nt, "#173A20", "#2E5A2E"), "autumn": lambda nt: _leaf(nt, "#9A5A24", "#C98A3A"), "palm": lambda nt: _leaf(nt, "#3A6A30", "#7A9A48"),
    "water": _water, "pool": lambda nt: _water(nt, "#1E8FA0", "#5CC6CC", 1.4, .5, .05, .05), "sea": lambda nt: _water(nt, "#0B2F3A", "#1F5F6C", .25, .25, .12, .5), "glass": _glass, "window": _window, "tintglass": lambda nt: _glass(nt, (.45, .60, .64)), "net": _mesh, "fence": lambda nt: _mesh(nt, "#7E898B", .08, .10), "mesh": lambda nt: _mesh(nt, "#C9CFD0", .12, .12), "steam": _puff, "smoke": lambda nt: _puff(nt, "#4A4E50", .5), "cloud": lambda nt: _puff(nt, "#E6EAEA", .75), "haze": lambda nt: _puff(nt, "#8FA4A8", .10),
    "cars": _varied(("#2C7A84", "#C9C3B6", "#8C4A35", "#24383E", "#D9A45A", "#8A9698", "#E6E4DE", "#3E5A7A"), .25, .3), "boxes": _varied(("#2C7A84", "#C96F54", "#C9A15A", "#6F8E92", "#D8D2C4", "#3C5A62"), .55), "books": _varied(("#2C7A84", "#8C4A35", "#D9A45A", "#E6E4DE", "#24383E", "#5D4A78", "#3E7A4A"), .7), "seats": _varied(("#2C7A84", "#256A74", "#2F828C"), .5),
}
def M(name):
    """A shared material. "teal", "wood" …, "glow:amber:4" (light, colour or
    #hex, strength), "blink:red:6:1.2" (on and off every 1.2 s),
    "flick:amber:4" (a flickering light), "soft:teal" (rougher)."""
    if name in _mats: return _mats[name]
    k = name.split(":"); m = bpy.data.materials.new("k_" + name); nt = nodes(m); _mats[name] = m
    if k[0] in ("glow", "blink", "flick"):
        s = float(k[2]) if len(k) > 2 else 3.
        if k[0] == "blink": t = clock(nt); s = mul(nt, math_(nt, "GREATER_THAN", math_(nt, "FRACT", math_(nt, "ADD", math_(nt, "DIVIDE", t, float(k[3]) if len(k) > 3 else 1.), add(nt, "ShaderNodeObjectInfo").outputs["Random"])), .5), s)
        if k[0] == "flick": t = clock(nt); n = add(nt, "ShaderNodeTexNoise", {"W": math_(nt, "ADD", mul(nt, t, 7.), mul(nt, add(nt, "ShaderNodeObjectInfo").outputs["Random"], 50)), "Detail": 2}, noise_dimensions="1D").outputs[0]; s = mul(nt, stretch(nt, n, .3, .62), s)
        shine(nt, colour(k[1]), s); m.cycles.emission_sampling = "NONE"
    elif k[0] in SPECIAL: SPECIAL[k[0]](nt)
    elif k[0] in PAL or k[0][0] == "#":
        h, r, me = PAL[k[0]] if k[0] in PAL else (k[0], .55, 0); r = float(k[1]) if len(k) > 1 else r; c = srgb(h); n = _noise(nt, _coord(nt), 2.5, 4); lit(nt, mixc(nt, stretch(nt, n, .25, .75), tuple(x * .86 for x in c), tuple(min(1, x * 1.06) for x in c)), math_(nt, "ADD", r - .05, mul(nt, n, .1)), me)
    else: raise ValueError("no material called " + name)
    return m
def custom(name, make):
    """A material of a set's own: make(node tree)."""
    if name not in _mats: _mats[name] = bpy.data.materials.new("k_" + name); make(nodes(_mats[name]))
    return _mats[name]

# ── screens: moving pictures without a readable word or number ──────────────
def screen_mat(kind, power=1.6, seed=0):
    def make(nt):
        uv = xyz(nt, add(nt, "ShaderNodeUVMap").outputs[0]); u, v = uv[0], uv[1]; t = clock(nt); bg, A, T, C, W = (srgb(h) for h in ("#0C2026", "#F2A93B", "#3F9AA6", "#E07A5F", "#C9D6D6")); F = lambda x: math_(nt, "FLOOR", x); fr = lambda x: math_(nt, "FRACT", x); lt = lambda a, b: math_(nt, "LESS_THAN", a, b); gt = lambda a, b: math_(nt, "GREATER_THAN", a, b); ad = lambda a, b: math_(nt, "ADD", a, b); sb = lambda a, b: math_(nt, "SUBTRACT", a, b)
        rnd = lambda *w: add(nt, "ShaderNodeTexWhiteNoise", {"Vector": add(nt, "ShaderNodeCombineXYZ", dict(enumerate(w))).outputs[0]}).outputs["Value"]; ab = lambda x: math_(nt, "ABSOLUTE", x); frame = mul(nt, gt(u, .04), lt(u, .96), gt(v, .06), lt(v, .94))
        wob = lambda q, sp, sc: add(nt, "ShaderNodeTexNoise", {"W": ad(mul(nt, q, sc), ad(mul(nt, t, sp), seed * 7.1)), "Detail": 3}, noise_dimensions="1D").outputs[0]
        if kind == "bars": n = 9; i = F(mul(nt, u, n)); h = ad(.12, mul(nt, wob(i, .8, 3.3), .95)); k = mul(nt, lt(v, h), lt(ab(sb(fr(mul(nt, u, n)), .5)), .34), frame); col = mixc(nt, k, bg, mixc(nt, gt(rnd(i, seed, 0), .7), T, A))
        elif kind == "line": w = ad(.12, mul(nt, wob(ad(u, mul(nt, t, .12)), 0, 5.), .85)); g = math_(nt, "MAXIMUM", lt(fr(mul(nt, v, 6)), .03), lt(fr(mul(nt, ad(u, mul(nt, t, .12)), 9)), .03)); col = mixc(nt, mul(nt, g, .5), bg, T); col = mixc(nt, mul(nt, lt(v, w), .28), col, A); col = mixc(nt, lt(ab(sb(v, w)), .018), col, A)
        elif kind == "code": rows, cols_ = 16, 26; y = ad(mul(nt, v, rows), F(mul(nt, t, -3.))); i = F(y); j = F(mul(nt, u, cols_)); on = mul(nt, lt(rnd(i, j, seed), .72), lt(ab(sb(fr(y), .5)), .24), gt(u, ad(.05, mul(nt, F(mul(nt, rnd(i, 3, seed), 4)), .07))), lt(u, ad(.35, mul(nt, rnd(i, 1, seed), .6)))); r = rnd(i, 9, seed); col = mixc(nt, on, bg, mixc(nt, gt(r, .75), mixc(nt, gt(r, .4), W, T), A))
        elif kind == "rows": rows = 9; y = mul(nt, v, rows); i = F(y); q = F(mul(nt, ad(t, mul(nt, rnd(i, 5, seed), 3)), .9)); on = mul(nt, lt(ab(sb(fr(y), .5)), .26), math_(nt, "MAXIMUM", mul(nt, gt(u, .06), lt(u, ad(.22, mul(nt, rnd(i, 1, seed), .22)))), mul(nt, gt(u, ad(.62, mul(nt, rnd(i, q, seed), .16))), lt(u, .94)))); r = rnd(i, q, seed + 2); col = mixc(nt, on, mixc(nt, mul(nt, lt(fr(mul(nt, i, .5)), .3), .35), bg, T), mixc(nt, gt(u, .5), W, mixc(nt, gt(r, .5), C, A)))
        elif kind == "ecg": q = fr(ad(mul(nt, u, 2.2), mul(nt, t, -.0))); x = sb(q, .5); w = ad(.5, sb(mul(nt, math_(nt, "EXPONENT", mul(nt, mul(nt, x, x), -900)), .36), mul(nt, math_(nt, "EXPONENT", mul(nt, mul(nt, sb(x, .05), sb(x, .05)), -900)), .16))); head = fr(mul(nt, t, .55)); age = fr(sb(head, u)); on = mul(nt, lt(ab(sb(v, w)), .022), sb(1, age)); col = mixc(nt, mul(nt, math_(nt, "MAXIMUM", lt(fr(mul(nt, u, 12)), .05), lt(fr(mul(nt, v, 8)), .05)), .3), bg, T); col = mixc(nt, on, col, A)
        elif kind == "map":
            n = add(nt, "ShaderNodeTexNoise", {"Vector": add(nt, "ShaderNodeCombineXYZ", {0: u, 1: v, 2: seed * 3.7}).outputs[0], "Scale": 3.2, "Detail": 7, "Roughness": .55}).outputs[0]; col = mixc(nt, gt(n, .52), bg, srgb("#2F6670")); col = mixc(nt, mul(nt, lt(ab(sb(n, .52)), .008), 1), col, T); d = math_(nt, "SQRT", ad(math_(nt, "POWER", sb(u, .62), 2), math_(nt, "POWER", sb(v, .55), 2))); col = mixc(nt, lt(ab(sb(d, mul(nt, fr(mul(nt, t, .6)), .35))), .012), col, A); col = mixc(nt, lt(d, .02), col, A)
        elif kind == "radar": x, y = sb(u, .5), sb(v, .5); d = math_(nt, "SQRT", ad(mul(nt, x, x), mul(nt, y, y))); a = math_(nt, "DIVIDE", math_(nt, "ARCTAN2", y, x), 2 * math.pi); sw = math_(nt, "POWER", fr(ad(a, mul(nt, t, .45))), 5); col = mixc(nt, mul(nt, lt(d, .46), ad(mul(nt, sw, .8), mul(nt, lt(fr(mul(nt, d, 8.7)), .06), .7))), bg, T); col = mixc(nt, mul(nt, lt(d, .44), gt(rnd(F(mul(nt, u, 28)), F(mul(nt, v, 28)), seed), .985)), col, A)
        elif kind == "video":      # a picture with people-like shapes, from far
            n = add(nt, "ShaderNodeTexNoise", {"Vector": add(nt, "ShaderNodeCombineXYZ", {0: u, 1: v, 2: 0}).outputs[0], "W": mul(nt, t, .5), "Scale": 2.6, "Detail": 2}, noise_dimensions="4D").outputs[0]; col = mixc(nt, stretch(nt, n, .3, .7), srgb("#17454D"), srgb("#7FB2C4")); c = ad(.5, mul(nt, math_(nt, "SINE", mul(nt, t, .9)), .06)); hd = math_(nt, "SQRT", ad(math_(nt, "POWER", mul(nt, sb(u, c), 1.5), 2), math_(nt, "POWER", sb(v, .62), 2))); body = mul(nt, lt(ab(sb(u, c)), sb(.30, mul(nt, math_(nt, "POWER", v, 2), .7))), lt(v, .48)); col = mixc(nt, body, col, srgb("#2A3A40")); col = mixc(nt, lt(hd, .13), col, srgb("#8A9698")); col = mixc(nt, lt(v, .12), col, A)
        elif kind == "ads":      # blocks of colour that change
            q = F(mul(nt, t, .7)); r = rnd(q, seed, 3); col = mixc(nt, r, srgb("#17454D"), srgb("#D9912B")); d = math_(nt, "SQRT", ad(math_(nt, "POWER", sb(u, .3), 2), math_(nt, "POWER", mul(nt, sb(v, .5), .6), 2))); col = mixc(nt, lt(d, ad(.10, mul(nt, r, .08))), col, W); col = mixc(nt, mul(nt, gt(u, .5), lt(u, ad(.7, mul(nt, r, .22))), lt(ab(sb(v, .56)), .07)), col, W); col = mixc(nt, mul(nt, gt(u, .5), lt(u, .72), lt(ab(sb(v, .36)), .035)), col, W)
        else: raise ValueError("no screen called " + kind)
        shine(nt, col, power)
    m = custom("screen:%s:%s:%s" % (kind, power, seed), make); m.cycles.emission_sampling = "NONE"; return m
SCREENS = ("bars", "line", "code", "rows", "ecg", "map", "radar", "video", "ads")

# ── one mesh from many shapes ───────────────────────────────────────────────
def rot(rx=0, ry=0, rz=0): a, b, c = (math.radians(x) for x in (rx, ry, rz)); return np.array((Matrix.Rotation(c, 3, "Z") @ Matrix.Rotation(b, 3, "Y") @ Matrix.Rotation(a, 3, "X")))
class Mold:
    def __init__(s): s.v, s.f, s.mi, s.sm, s.mats, s.uv, s.R, s.p, s.k = [], [], [], [], [], {}, np.eye(3), V(0, 0, 0), 1.
    @contextmanager
    def at(s, x=0, y=0, z=0, rx=0, ry=0, rz=0, k=1.):
        keep = s.R, s.p, s.k; s.p = s.p + s.R @ (V(x, y, z) * s.k); s.R = s.R @ rot(rx, ry, rz); s.k *= k; yield s; s.R, s.p, s.k = keep
    def add(s, v, f, m, smooth=False, uv=None):
        b = len(s.v); v = np.asarray(v, float); s.v.extend((s.p + (v * s.k) @ s.R.T).tolist()); i = s.mats.index(m) if m in s.mats else (s.mats.append(m), len(s.mats) - 1)[1]
        for j, q in enumerate(f): s.f.append([b + x for x in q]); s.mi.append(i); s.sm.append(smooth if isinstance(smooth, bool) else smooth[j])
        if uv: s.uv[len(s.f) - 1] = uv
        return s
    def box(s, c, d, m, b=.0):
        """c: centre, d: size, b: rounded edge."""
        x, y, z = (q / 2 for q in d); b = min(b, x * .9, y * .9, z * .9); c = V(*c)
        if b <= 0: v = [(i, j, k) for i in (-x, x) for j in (-y, y) for k in (-z, z)]; return s.add(V(*[0, 0, 0]) + np.array(v) + c, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)
        v, f, ix = [], [], {}
        for i in (-1, 1):
            for j in (-1, 1):
                for k in (-1, 1):
                    for a in range(3): p = [i * (x - b), j * (y - b), k * (z - b)]; p[a] = (i * x, j * y, k * z)[a]; ix[i, j, k, a] = len(v); v.append(p)
        for a in range(3):
            o = [q for q in range(3) if q != a]
            for g in (-1, 1):
                r = []
                for (h, w) in ((-1, -1), (1, -1), (1, 1), (-1, 1)): e = [0, 0, 0]; e[a] = g; e[o[0]] = h; e[o[1]] = w; r.append(ix[(*e, a)])
                f.append(r if (g > 0) == (a != 1) else r[::-1])
            for g in (-1, 1):
                for h in (-1, 1):
                    e = [0, 0, 0]; e[o[0]] = g; e[o[1]] = h; lo, hi = list(e), list(e); lo[a], hi[a] = -1, 1; q = [ix[(*lo, o[0])], ix[(*hi, o[0])], ix[(*hi, o[1])], ix[(*lo, o[1])]]; f.append(q if (g * h > 0) == (a != 1) else q[::-1])
        for i in (-1, 1):
            for j in (-1, 1):
                for k in (-1, 1): q = [ix[i, j, k, a] for a in range(3)]; f.append(q if i * j * k > 0 else q[::-1])
        return s.add(np.array(v) + c, f, m)
    def tube(s, pts, r, m, seg=10, flat=1., caps=True, side=(1, 0, 0)):
        pts = [V(*p) for p in pts]; r = [r] * len(pts) if np.isscalar(r) else r; v, f, uv = globals()["tube"](pts, r, seg=seg, squash=flat, side=Vector(side) if abs(np.dot((pts[-1] - pts[0]) / (np.linalg.norm(pts[-1] - pts[0]) + 1e-9), side)) < .97 else Vector((0, 1, 0)))
        n = len(f) - 2; return s.add([tuple(p) for p in v], f if caps else f[:-2], m, [True] * n + [False] * 2 * caps)
    def rod(s, a, b, r, m, r1=None, seg=12): return s.tube([a, b], [r, r if r1 is None else r1], m, seg)
    def lathe(s, prof, m, seg=20, at=(0, 0, 0), smooth=True, caps=True):
        n = len(prof); v = [(at[0] + r * math.cos(2 * math.pi * j / seg), at[1] + r * math.sin(2 * math.pi * j / seg), at[2] + z) for r, z in prof for j in range(seg)]; f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)]; sm = [smooth] * len(f)
        for i, up in ((0, 0), (n - 1, 1)):
            if caps and prof[i][0] > 1e-3: q = tuple(range(i * seg, (i + 1) * seg)); f.append(q if up else q[::-1]); sm.append(False)
        return s.add(v, f, m, sm)
    def ball(s, c, r, m, seg=16, half=False, shape=None):
        r = V(r, r, r) if np.isscalar(r) else V(*r); n = seg // 2; lo = n // 2 if half else 0; v, f = [], []
        for i in range(lo, n + 1):
            a = math.pi * i / n
            for j in range(seg): b = 2 * math.pi * j / seg; d = V(math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), -math.cos(a)); v.append(V(*c) + d * r * (shape(d) if shape else 1))
        k = n - lo; return s.add(v, [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(k) for j in range(seg)], m, True)
    def plate(s, pts, t, m):
        """A flat shape from its outline, t thick."""
        p = np.array(pts, float); n = sum(np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(p) - 1)); n = n / np.linalg.norm(n) * t / 2; k = len(p); return s.add([*(p + n), *(p - n)], [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)], m)
    def quad(s, pts, m, uv=((0, 0), (1, 0), (1, 1), (0, 1))): return s.add(pts, [(0, 1, 2, 3)], m, uv=uv)
    def loft(s, secs, m, seg=20, smooth=True, pow_=2.):
        """Rings along Y: (y, z, half width, half height)."""
        e = lambda x: math.copysign(abs(x) ** (2 / pow_), x); v = [(w * e(math.cos(2 * math.pi * j / seg)), y, z + h * e(math.sin(2 * math.pi * j / seg))) for y, z, w, h in secs for j in range(seg)]; n = len(secs); sg = secs[-1][0] > secs[0][0]
        f = [(i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg) for i in range(n - 1) for j in range(seg)] + [tuple(range(seg)), tuple(range(n * seg - 1, (n - 1) * seg - 1, -1))]; return s.add(v, f if sg else [q[::-1] for q in f], m, [smooth] * (len(f) - 2) + [False] * 2)
    def wheel(s, c, r, w, tyre="rubber", rim="steel", seg=20):
        """Standing upright, axis along X."""
        with s.at(*c, ry=90): s.lathe([(r * .6, -w / 2), (r * .92, -w / 2), (r, -w * .3), (r, w * .3), (r * .92, w / 2), (r * .6, w / 2)], tyre, seg); s.lathe([(0, -w * .42), (r * .62, -w * .36), (r * .62, w * .36), (0, w * .42)], rim, seg, smooth=False)
        return s
    def mesh(s, name):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); [me.materials.append(m if isinstance(m, bpy.types.Material) else M(m)) for m in s.mats]; me.polygons.foreach_set("material_index", s.mi); me.polygons.foreach_set("use_smooth", s.sm)
        if s.uv:
            lay = me.uv_layers.new(name="UVMap")
            for i, uv in s.uv.items():
                for l, q in zip(me.polygons[i].loop_indices, uv): lay.data[l].uv = q
        me.update(); return me

# ── registers: what can be called by name ───────────────────────────────────
PROPS, SETS = {}, {}
def prop(name, group, size=None):
    """@prop("laptop", "tech"): fills a Mold; stands on z = 0, front to -Y."""
    def reg(f): PROPS[name] = dict(make=f, group=group); return f
    return reg
TAKEN = {"stadium", "track", "office", "city", "clinic", "grid lab", "bloodstream", "football", "soccer", "basketball", "baseball", "athletics", "open"}     # the older places keep their names
def place(name, group, outfit="casual", move="stand", also=(), indoor=False, title=None):
    """@place("tennis court", "sports"): fills a Kit. outfit and move: what
    the Runner wears and does there by default; also: other moves that suit."""
    if name in TAKEN: raise ValueError(name + " is the name of an older place (blocks.mjs)")
    def reg(f): SETS[name] = dict(make=f, group=group, outfit=outfit, move=move, also=list(also), indoor=indoor, title=title or name[0].upper() + name[1:]); return f
    return reg

class Kit:
    def __init__(s, name, night=False, seed=1):
        NIGHT[0] = night; s.name, s.night, s.spec = name, night, SETS.get(name, {}); s.opts = {}; s.rng = np.random.default_rng(abs(hash(name)) % 1 + sum(map(ord, name)) + seed); s.ticks, s.living, s.cams, s.meshes, s.placed, s.lights = [], [], [], {}, [], []; s.star = dict(at=(0, 0, 0), face=0, seat=None); s.key = dict(power=1., warm=False); s.haze = None; s.sky_ = None; s.warn = []
    # ── things ──
    def mesh(s, name, **o):
        k = (name, tuple(sorted(o.items())))
        if k not in s.meshes: b = Mold(); PROPS[name]["make"](b, **o); s.meshes[k] = b.mesh(name)
        return s.meshes[k]
    def link(s, name, me, at=(0, 0, 0), rz=0, k=1.):
        o = bpy.data.objects.new(name, me); o.location = at; o.rotation_euler = (0, 0, math.radians(rz)); o.scale = (k,) * 3 if np.isscalar(k) else k; bpy.context.scene.collection.objects.link(o); return o
    def put(s, name, at=(0, 0, 0), rz=0, k=1., air=False, ok=False, **o):
        """A prop by name. air: it hangs, flies or is on a wall; ok: it may
        touch its neighbours."""
        q = s.link(name, s.mesh(name, **o), at, rz, k); s.placed.append((q, air, ok)); return q
    def build(s, name, make, at=(0, 0, 0), rz=0, air=True, ok=True):
        """Something only this set has: make(mold)."""
        b = Mold(); make(b); q = s.link(name, b.mesh(name), at, rz); s.placed.append((q, air, ok)); return q
    def floor(s, m, x0=-60, x1=60, y0=-30, y1=90, z=0.): return s.build("floor", lambda b: b.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], m))
    def room(s, w, d, h, wall="wall", floor="tiles", ceil="plaster", y0=-4., skirt="dark", dado=None, back=True):
        """Three walls, floor and ceiling; open at the front."""
        x, y1 = w / 2, y0 + d
        def f(b):
            b.quad([(-x, y0 - 4, 0), (x, y0 - 4, 0), (x, y1, 0), (-x, y1, 0)], floor)
            if ceil: b.quad([(-x, y1, h), (x, y1, h), (x, y0 - 4, h), (-x, y0 - 4, h)], ceil)
            for i, (a, c) in enumerate((((-x, y0 - 4), (-x, y1)), ((-x, y1), (x, y1)), ((x, y1), (x, y0 - 4)))):
                if i == 1 and not back: continue
                z = 0
                for m, t in ((dado, 1.1), (wall, h)) if dado else ((wall, h),): b.quad([(*c, z), (*a, z), (*a, t), (*c, t)], m); z = t
                n = V(c[1] - a[1], a[0] - c[0]) / math.dist(a, c) * .02
                if skirt: b.plate([(a[0] + n[0], a[1] + n[1], 0), (c[0] + n[0], c[1] + n[1], 0), (c[0] + n[0], c[1] + n[1], .12), (a[0] + n[0], a[1] + n[1], .12)], .03, skirt)
        s.dim = (w, d, h, y0, y1); return s.build("room", f)
    def panels(s, xs, ys, z, size=(1.2, .3), power=60, warm=False, flicker=False):
        """Lamps in a ceiling that really light the room."""
        c = "#FFD9A6" if warm else "#F4F7F2"; on = "flick" if flicker else "glow"
        for x in xs:
            for y in ys: s.build("lamp", lambda b: (b.box((x, y, z - .03), (size[0] + .06, size[1] + .06, .05), "steel"), b.quad([(x - size[0] / 2, y + size[1] / 2, z - .06), (x + size[0] / 2, y + size[1] / 2, z - .06), (x + size[0] / 2, y - size[1] / 2, z - .06), (x - size[0] / 2, y - size[1] / 2, z - .06)], "%s:%s:5" % (on, c)))); s.area((x, y, z - .1), (x, y, 0), max(size), power, srgb(c), size[1])
        if flicker: s.live("flickering lights")
    # ── light ──
    def area(s, at, aim, size, power, col=(1, .95, .88), size2=None, spot=None):
        l = bpy.data.lights.new("a", "AREA"); l.energy = power; l.color = col; l.size = size
        if size2: l.shape = "RECTANGLE"; l.size_y = size2
        if spot: l.spread = math.radians(spot)
        o = bpy.data.objects.new("a", l); o.location = at; o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o); s.lights.append(o); return l
    def sun(s, az, el, power, col, soft=1.5):
        """az: 0 = from behind the camera (-Y), 90 = from the right."""
        l = bpy.data.lights.new("sun", "SUN"); l.energy = power; l.color = col; l.angle = math.radians(soft); a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); o = bpy.data.objects.new("sun", l); o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o); s.lights.append(o); return l
    def outdoor(s, az=50, el=38, top="#1F5F9C", low="#A9CBD6", clouds=.5, sun=(1, .93, .82), power=3.6, amb=.75, glow="#C98B4A", ntop="#0A1A20", nlow="#2B4C55", stars=True, moon=.35, namb=.32, haze=None):
        """Sky, sun or moon, drifting clouds."""
        s.sky_ = dict(top=ntop if s.night else top, low=nlow if s.night else low, clouds=clouds, stars=stars and s.night, glow=glow if s.night else None, amb=namb if s.night else amb, inside=False); s.haze = haze or ((20, 500, .55, "#27434A") if s.night else (30, 600, .55, "#A9C4C9"))
        s.sun(az - 100 if s.night else az, 42 if s.night else el, moon if s.night else power, (.62, .80, 1) if s.night else sun); s.key = dict(power=.75 if s.night else .30, warm=not s.night)
        if clouds: s.live("drifting clouds")
    def indoor(s, amb=.45, col="#DDE6E4", haze=None): s.sky_ = dict(top="#0C1A1F" if s.night else "#6FA0B4", low="#1E3A42" if s.night else "#C6DADC", clouds=.3, stars=False, glow="#7A5A38" if s.night else None, amb=amb * (.75 if s.night else 1), inside=True, col=col); s.haze = haze or (12, 90, .30, "#1E3238" if s.night else "#8FA4A6"); s.key = dict(power=.55 if s.night else .45, warm=s.night)
    def space(s, amb=.10, stars=1.): s.sky_ = dict(top="#010204", low="#010204", clouds=0, stars=stars, glow=None, amb=amb, inside=False, space=True); s.haze = (1e4, 1e5, 0., "#000000"); s.key = dict(power=.35, warm=False)
    # ── what moves ──
    def live(s, *names): s.living += [n for n in names if n not in s.living]
    def each(s, f): s.ticks.append(f); return f
    def move(s, o, f, what=None):
        """f(t) → location, or (location, turn in degrees about Z), or
        (location, (rx, ry, rz)). None: hidden."""
        def go(t):
            r = f(t)
            if r is None: o.hide_render = True; return
            o.hide_render = False
            if isinstance(r, tuple) and len(r) == 2: o.location = r[0]; o.rotation_euler = [math.radians(q) for q in r[1]] if not np.isscalar(r[1]) else (0, 0, math.radians(r[1]))
            else: o.location = r
        s.ticks.append(go); what and s.live(what); return o
    def spin(s, o, speed, axis=2, what=None):
        r0 = o.rotation_euler[axis]; s.ticks.append(lambda t: o.rotation_euler.__setitem__(axis, r0 + math.radians(speed) * t)); what and s.live(what); return o
    def along(s, obs, pts, speed, what=None, loop=True, gap=None, bob=0., start=0.):
        """Things following a line one after another, turning with it."""
        P = np.array(pts, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = len(obs); g = gap or L[-1] / n
        def where(d): d = d % L[-1] if loop else min(max(d, 0), L[-1] - 1e-3); i = min(int(np.searchsorted(L, d, "right")) - 1, len(P) - 2); q = P[i + 1] - P[i]; e = d - L[i]; p = P[i] + q * e / (L[i + 1] - L[i]); return p, q
        for i, o in enumerate(obs):
            def f(t, i=i):
                p, q = where(start + i * g + speed * t); q1 = where(start + i * g + speed * t + min(1.5, L[-1] * .02))[1]; q = q / np.linalg.norm(q) + q1 / np.linalg.norm(q1); return tuple(p + [0, 0, bob * math.sin(t * 5 + i)]), math.degrees(math.atan2(q[0], -q[1]))
            s.move(o, f)
        what and s.live(what); return obs
    def screen(s, at, w, h, kind="line", rz=0, power=1.6, seed=None, frame="black", tilt=0, border=.04):
        """at: centre; faces -Y when rz = 0."""
        seed = int(s.rng.integers(90)) if seed is None else seed
        def f(b):
            with b.at(rx=tilt):
                if frame: b.box((0, .035, 0), (w + 2 * border, .06, h + 2 * border), frame, .01)
                b.quad([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], screen_mat(kind, power, seed))
        s.live("moving screens"); return s.build("screen", f, at, rz)
    def flag(s, at, w=1.6, h=1.0, m="teal", pole=5., rz=0, wind=1., stripe="cream"):
        """A plain flag on a pole, waving."""
        if pole: s.build("pole", lambda b: (b.rod((0, 0, 0), (0, 0, pole), .035, "steel", .025), b.ball((0, 0, pole), .06, "gold", 10)), at)
        n, k = 14, 7; g = np.array([(i / (n - 1), 0, j / (k - 1)) for i in range(n) for j in range(k)]); f = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n - 1) for j in range(k - 1)]; o = raw_mesh("flag", g, f, [M(m), M(stripe)], [int(2 <= j <= 3) for i in range(n - 1) for j in range(k - 1)]); bpy.context.scene.collection.objects.get(o.name) or bpy.context.scene.collection.objects.link(o); o.data.polygons.foreach_set("use_smooth", [True] * len(f)); ph = s.rng.uniform(0, 6); z0 = pole - .08 if pole else 0
        o.location = (at[0], at[1], at[2] + z0); o.rotation_euler = (0, 0, math.radians(rz))
        def go(t): x, z = g[:, 0], g[:, 2]; a = 7 * x - 6.5 * t * wind + ph; q = np.stack([w * x * .96, .16 * w * x * np.sin(a) + .05 * w * x * np.sin(2.3 * a + z * 2), (z - 1) * h - .10 * w * x * x + .03 * np.cos(a) * x], 1); o.data.vertices.foreach_set("co", q.astype(np.float32).ravel()); o.data.update()
        go(0); s.ticks.append(go); s.live("waving flags"); return o
    def swarm(s, n, place, m, size=.02, what=None, shape="mote", stretch_=None):
        """n small things in one mesh. place(t) → (n, 3) positions, and
        optionally sizes (n,)."""
        shp = {"mote": ([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]), "flake": ([(1, 0, 1), (-1, 0, 1), (-1, 0, -1), (1, 0, -1)], [(0, 1, 2), (0, 2, 3)]), "drop": ([(1, 0, 0), (-.5, .87, 0), (-.5, -.87, 0), (0, 0, 1)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)])}[shape]
        q, t_ = np.array(shp[0], float), np.array(shp[1]); q = q * (stretch_ or (1, 1, 1)); sz = size * s.rng.uniform(.5, 1.4, n); o = raw_mesh("swarm", np.zeros((n * len(q), 3)), (t_[None] + len(q) * np.arange(n)[:, None, None]).reshape(-1, 3), [M(m)]); bpy.context.scene.collection.objects.get(o.name) or bpy.context.scene.collection.objects.link(o); no_shadow(o)
        def go(t):
            r = place(t); p, k = r if isinstance(r, tuple) else (r, 1.); v = p[:, None] + q[None] * (sz * k)[:, None, None]; o.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); o.data.update()
        go(0); s.ticks.append(go); what and s.live(what); return o
    def _box(s, n, lo, hi): return s.rng.uniform(lo, hi, (n, 3))
    def dust(s, n=160, lo=(-5, -4, .2), hi=(5, 6, 3.4), m="glow:#FFE2B0:1.2", size=.006, drift=.12):
        p, a = s._box(n, lo, hi), s.rng.uniform(0, 6.3, (n, 3)); return s.swarm(n, lambda t: p + np.sin(a + t * (.4 + .3 * np.sin(a))) * drift, m, size, "floating dust")
    def fall(s, n, lo, hi, m, size, speed, wind=(0, 0), what="snow", shape="mote", sway=.2, stretch_=None):
        """Rain, snow, confetti, ash: falls and starts again on top (speed < 0: rises)."""
        p, a = s._box(n, lo, hi), s.rng.uniform(0, 6.3, n); lo_, h = np.array(lo, float), np.array(hi, float) - lo; v = V(*wind, -speed); f = s.rng.uniform(.8, 1.25, n)[:, None]
        return s.swarm(n, lambda t: lo_ + (p - lo_ + v * f * t) % h + np.stack([np.sin(a + 2.1 * t) * sway, np.cos(a + 1.7 * t) * sway, 0 * a], 1), m, size, what, shape, stretch_)
    def puffs(s, at, n=9, rise=2.6, size=.35, grow=3., speed=.6, m="steam", lean=(.3, 0), what="steam", spread=.12):
        """Steam or smoke that climbs, grows and thins out."""
        me = s.meshes.get(("puff", m))
        if me is None: b = Mold(); b.ball((0, 0, 0), 1., m, 14); me = s.meshes[("puff", m)] = b.mesh("puff")
        for i in range(n):
            o = no_shadow(s.link("puff", me, at)); o.visible_shadow = m != "steam"; a, r = s.rng.uniform(0, 6.3), s.rng.uniform(.7, 1.3)
            def go(t, o=o, i=i, a=a, r=r): u = (i / n + t * speed / rise) % 1; k = size * r * (.35 + grow * u ** .8) * S(0, .10, u) * (1 - S(.62, 1., u)); o.location = (at[0] + lean[0] * rise * u ** 1.4 + spread * math.sin(a + 3 * u), at[1] + lean[1] * rise * u ** 1.4 + spread * math.cos(a * 2 + 2 * u), at[2] + rise * u); o.scale = (max(k, 1e-4),) * 3; o.rotation_euler = (a, u * 2, a * 2)
            go(0); s.ticks.append(go)
        s.live(what)
    def birds(s, n=9, at=(0, 60, 22), r=16, m="dark", size=.5, speed=7., flat=.25):
        """A loose flock on a wide circle, wings beating."""
        ph, rr, hh, w = s.rng.uniform(0, .9, n), r * s.rng.uniform(.75, 1.25, n), s.rng.uniform(-2, 2, n), s.rng.uniform(6, 9, n); q = np.array([(0, -.5, 0), (0, .45, 0), (-1.0, .05, 0), (1.0, .05, 0), (-.45, .1, 0), (.45, .1, 0)]); f = np.array([(0, 1, 4), (0, 5, 1), (0, 4, 2), (4, 1, 2), (0, 3, 5), (5, 3, 1)]); o = raw_mesh("birds", np.zeros((n * 6, 3)), (f[None] + 6 * np.arange(n)[:, None, None]).reshape(-1, 3), [M(m)]); bpy.context.scene.collection.objects.get(o.name) or bpy.context.scene.collection.objects.link(o)
        def go(t):
            a = ph * 6.3 / 2 + speed * t / rr; c, s_ = np.cos(a), np.sin(a); p = np.stack([at[0] + rr * c, at[1] + rr * s_ * flat * 2, at[2] + hh + np.sin(a * 2)], 1); d = np.stack([-s_, c * flat * 2, 0 * a], 1); d /= np.linalg.norm(d, axis=1)[:, None]; sd = np.stack([-d[:, 1], d[:, 0], 0 * a], 1); b = np.sin(w * t + ph * 9); v = np.empty((n, 6, 3))
            for i, (x, y, _) in enumerate(q): v[:, i] = p + size * (sd * x * (.8 + .2 * np.abs(b))[:, None] - d * y + np.array([0, 0, 1.]) * (b * abs(x) ** 1.3 * .7)[:, None])
            o.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); o.data.update()
        go(0); s.ticks.append(go); s.live("birds"); return o
    def beam(s, at, aim, r0=.05, r1=1.2, m=None, power=.05, col="#FFE2B0"):
        """A visible cone of light."""
        def mk(nt): f = math_(nt, "SUBTRACT", 1, add(nt, "ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]); z = xyz(nt, _coord(nt, "Generated"))[2]; old.soft("", nt, srgb(col), mul(nt, math_(nt, "POWER", f, 2.4), stretch(nt, z, 0, 1), power * 6))
        d = Vector(aim) - Vector(at); b = Mold(); b.lathe([(r1, -d.length), (r0, 0)], custom("beam%s%s" % (col, power), mk), 24); me = b.mesh("beam")
        o = no_shadow(s.link("beam", me, at)); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (-d).to_track_quat("Z", "Y"); return o
    def backdrop(s, y=80, w=220, n=26, lo=8, hi=30, x0=None, m="tower", rows=2):
        """A skyline of plain blocks with lit windows."""
        for r in range(rows):
            for i in range(n): x = -w / 2 + w * (i + .5) / n + s.rng.uniform(-2, 2); h = s.rng.uniform(lo, hi) * (1 + .5 * r); s.put("block", (x, y + 16 * r + s.rng.uniform(-3, 3), 0), rz=0, ok=True, w=round(w / n * s.rng.uniform(.7, 1.05), 0), h=float(round(h / 3) * 3), kind=int(s.rng.integers(4)), night=s.night)
    def hills(s, y=300, h=40, w=900, m="darkleaf", seed=0, snow=False, d=60):
        rng = np.random.default_rng(seed + 3); n = 60; xs = np.linspace(-w / 2, w / 2, n); z = h * (.45 + .30 * np.sin(xs / w * 9 + rng.uniform(0, 6)) + .18 * np.sin(xs / w * 23 + rng.uniform(0, 6)) + rng.uniform(0, .10, n))
        def f(b): b.add([p for x, q in zip(xs, z) for p in ((x, y - d, -1), (x, y - d * .35, q * .55), (x, y, q))], [t for i in range(n - 1) for t in ((3 * i, 3 * i + 3, 3 * i + 4, 3 * i + 1), (3 * i + 1, 3 * i + 4, 3 * i + 5, 3 * i + 2))], m, True)
        return s.build("hills", f)
    def terrain(s, m, h, size=120., n=150, cy=0., flat=(3.6, 9.), name="ground"):
        """Uneven ground: h(x, y) → height for whole arrays. Flat around the
        Runner, finest there; cy moves the far edge back. → a function: the height at one spot."""
        q = np.linspace(-1, 1, n); g = np.sinh(3.4 * q) / math.sinh(3.4); x, y = np.meshgrid(size * g, np.where(g < 0, size - cy, size + cy) * g, indexing="ij")
        def H(x, y): d = np.clip((np.hypot(x, y) - flat[0]) / (flat[1] - flat[0]), 0, 1); return h(x, y) * d * d * (3 - 2 * d)
        i = np.arange((n - 1) * n).reshape(n - 1, n)[:, :-1].ravel(); o = raw_mesh(name, np.stack([x, y, H(x, y)], -1).reshape(-1, 3), np.stack([i, i + n, i + n + 1, i + 1], 1), [M(m) if isinstance(m, str) else m]); bpy.context.scene.collection.objects.get(o.name) or bpy.context.scene.collection.objects.link(o); o.data.polygons.foreach_set("use_smooth", [True] * len(i)); s.placed.append((o, True, True)); return lambda a, b: float(H(np.float64(a), np.float64(b)))
    def rows(s, name, xs, ys, z=0, rz=0, jitter=0., turn=0., **o): return [s.put(name, (x + s.rng.uniform(-jitter, jitter), y + s.rng.uniform(-jitter, jitter), z), rz + s.rng.uniform(-turn, turn), **o) for y in ys for x in xs]
    # ── camera ──
    def cam(s, name, f): s.cams.append((name, f))
    def push(s, name, p0, p1, a0, a1=None, lens=35, lens1=None): p0, p1, a0 = V(*p0), V(*p1), V(*a0); a1 = a0 if a1 is None else V(*a1); s.cam(name, lambda u: (p0 + (p1 - p0) * _ease(u), a0 + (a1 - a0) * _ease(u), lens + ((lens1 or lens) - lens) * u))
    def orbit(s, name, c, az, r, h, lens=35):
        """az, r, h: (from, to); az 0 = in front, 90 = from the right."""
        c = V(*c); s.cam(name, lambda u: (lambda a, q, z: (V(c[0] + q * math.sin(a), c[1] - q * math.cos(a), z), c, lens))(math.radians(az[0] + (az[1] - az[0]) * _ease(u)), r[0] + (r[1] - r[0]) * _ease(u), h[0] + (h[1] - h[0]) * _ease(u)))
    def tick(s, t):
        for f in s.ticks: f(t)
        for c in CLOCKS: c.default_value = t
def craters(seed=1, n=70, lo=1., hi=14., area=110, waves=.5, deep=.16):
    """Heights of a cratered plain, for Kit.terrain."""
    r = np.random.default_rng(seed); c = r.uniform(-area, area, (n, 2)); R = lo * (hi / lo) ** (r.random(n) ** 1.8); w = [(r.uniform(.03, .22) * V(math.cos(a), math.sin(a)), r.uniform(0, 6)) for a in r.uniform(0, 6.3, 7)]
    def h(x, y):
        z = waves * sum(np.sin(q[0] * x + q[1] * y + p) * .05 / np.hypot(*q) for q, p in w)
        for (a, b), k in zip(c, R): d = np.hypot(x - a, y - b) / k; z = z + k * deep * np.where(d < 1, d * d * 1.35 - 1, .35 * np.exp(-((d - 1) * 3.2) ** 2))
        return z
    return h
def dunes(seed=1, high=2.2, long=.07):
    """Long ridges, blown by the wind: sand, snow."""
    r = np.random.default_rng(seed); p = r.uniform(0, 6, 5)
    def h(x, y): a = long * (y + .35 * x) * 2 + .9 * np.sin(.05 * x + p[0]) + p[1]; return high * (.62 * (1 - np.abs(np.sin(a))) ** 1.4 + .3 * np.sin(.043 * x + p[2]) * np.sin(.037 * y + p[3]) + .05 * np.sin(.6 * x + .8 * y + p[4]))
    return h
_ease = lambda u: u * .7 + .3 * (u * u * (3 - 2 * u))
