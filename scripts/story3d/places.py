"""Where the story happens. Everything is modelled here from simple shapes:
no real stadium, club, league, sponsor or company, and no signs.

The Runner always moves along -Y from the origin. All light-emitting
surfaces dim with the x-ray, so the leg stays the brightest thing.
"""
import math, random
import bpy
from bl import *

NIGHT = srgb("#0D1F26"); GRASS = (.046, .118, .032); LINE = (.62, .64, .60)

def _pos(nt): return add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeNewGeometry").outputs["Position"]}).outputs
def _mix(nt, k, a, b):
    f = lambda c: c if isinstance(c, bpy.types.NodeSocket) else (*c, 1)
    return add(nt, "ShaderNodeMix", {0: k, 6: f(a), 7: f(b)}, data_type="RGBA").outputs[2]
def _mul(nt, *k):
    r = k[0]
    for q in k[1:]: r = math_(nt, "MULTIPLY", r, q)
    return r
def _dim(nt, s, k=.72):
    x = value(nt, "xray"); XRAY_VALUES.append(x); return math_(nt, "MULTIPLY", s, math_(nt, "SUBTRACT", 1, math_(nt, "MULTIPLY", x, k)))
def _surface(nt, col, rough, bump=None, dist=.01, strength=.5, emit=None, spec=.3):
    b = add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": col if isinstance(col, bpy.types.NodeSocket) else (*col, 1), "Roughness": rough, "Specular IOR Level": spec})
    if bump is not None: nt.links.new(add(nt, "ShaderNodeBump", {"Height": bump, "Strength": strength, "Distance": dist}).outputs[0], b.inputs["Normal"])
    if emit: nt.links.new(emit[0], b.inputs["Emission Color"]) if isinstance(emit[0], bpy.types.NodeSocket) else setattr(b.inputs["Emission Color"], "default_value", (*emit[0], 1)); nt.links.new(_dim(nt, emit[1]), b.inputs["Emission Strength"])
    add(nt, "ShaderNodeOutputMaterial", {"Surface": b.outputs[0]})
def mat(name): m = bpy.data.materials.new(name); return m, nodes(m)
def plain(name, col, rough=.6, metal=0.0):
    m, nt = mat(name); b = add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": (*col, 1), "Roughness": rough, "Metallic": metal}); add(nt, "ShaderNodeOutputMaterial", {"Surface": b.outputs[0]}); return m
def glow(name, col, strength):
    m, nt = mat(name); e = add(nt, "ShaderNodeEmission", {"Color": (*col, 1), "Strength": _dim(nt, strength)}); add(nt, "ShaderNodeOutputMaterial", {"Surface": e.outputs[0]}); return m
def quad(name, pts, m, uv=None): o = mesh_obj(name, pts, [(0, 1, 2, 3)], [m], uv=uv); o.data.polygons[0].use_smooth = False; return o
def box(name, c, s, m, bevel=0):
    x, y, z = c; a, b, d = (q / 2 for q in s); v = [(x + i * a, y + j * b, z + k * d) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    o = mesh_obj(name, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], [m])
    for p in o.data.polygons: p.use_smooth = False
    if bevel: q = o.modifiers.new("b", "BEVEL"); q.width = bevel; q.segments = 3
    return o
def pole(name, pts, r, m): v, f, _ = tube(pts, [r] * len(pts), seg=16); return mesh_obj(name, v, f, [m])

def grass(stripe=4.572, line_nodes=None, dirt=None):
    m, nt = mat("grass"); p = _pos(nt); P = add(nt, "ShaderNodeNewGeometry").outputs["Position"]
    big = add(nt, "ShaderNodeTexNoise", {"Vector": P, "Scale": .9, "Detail": 3}).outputs[0]; st = add(nt, "ShaderNodeMapping", {0: P, "Scale": (1, .45, 1)}).outputs[0]
    fine = add(nt, "ShaderNodeTexNoise", {"Vector": st, "Scale": 95, "Detail": 3, "Roughness": .7}).outputs[0]
    col = _mix(nt, math_(nt, "GREATER_THAN", math_(nt, "FRACT", math_(nt, "DIVIDE", p[1], stripe * 2)), .5), GRASS, tuple(c * 1.45 for c in GRASS))
    col = _mix(nt, math_(nt, "MULTIPLY", big, .5), col, tuple(c * .55 for c in GRASS)); col = _mix(nt, math_(nt, "SMOOTH_MIN", math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", fine, .38), 2.4), 1), tuple(c * .30 for c in GRASS), col)
    bump = fine
    if dirt: k = dirt(nt, p); d = _mix(nt, fine, (.17, .072, .032), (.27, .125, .060)); col = _mix(nt, k, col, d)
    if line_nodes: col = _mix(nt, math_(nt, "MULTIPLY", line_nodes(nt, p), math_(nt, "ADD", .62, math_(nt, "MULTIPLY", fine, .55))), col, LINE)
    _surface(nt, col, .9, bump, .03, .8, spec=.15); return m

def crowd(level):
    """Rows of seated people, far enough away to stay a soft pattern."""
    m, nt = mat("crowd" + str(level)); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; cx, cy = math_(nt, "DIVIDE", uv[0], .56), math_(nt, "DIVIDE", uv[1], .86)
    cell = add(nt, "ShaderNodeCombineXYZ", {0: math_(nt, "FLOOR", cx), 1: math_(nt, "FLOOR", cy), 2: level}).outputs[0]; rnd = add(nt, "ShaderNodeSeparateColor", {0: add(nt, "ShaderNodeTexWhiteNoise", {"Vector": cell}).outputs["Color"]}).outputs
    fx = math_(nt, "ADD", math_(nt, "SUBTRACT", math_(nt, "FRACT", cx), .5), math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", rnd[1], .5), .18)); fy = math_(nt, "FRACT", cy)
    ell = lambda y0, a, b: math_(nt, "LESS_THAN", math_(nt, "ADD", math_(nt, "POWER", math_(nt, "DIVIDE", fx, a), 2), math_(nt, "POWER", math_(nt, "DIVIDE", math_(nt, "SUBTRACT", fy, y0), b), 2)), 1)
    shirt = add(nt, "ShaderNodeValToRGB", {0: rnd[0]}); r = shirt.color_ramp; r.interpolation = "CONSTANT"; pal = [srgb(h) for h in ("#2C7A84", "#C9C3B6", "#17454D", "#8A9698", "#5B6B70", "#D9A45A", "#2A3A40", "#A8574A")]
    while len(r.elements) < len(pal): r.elements.new(.5)
    for i, (e, c) in enumerate(zip(r.elements, pal)): e.position = i / len(pal); e.color = (*c, 1)
    here = math_(nt, "LESS_THAN", rnd[2], .93); col = _mix(nt, _mul(nt, ell(.30, .40, .36), here), srgb("#12252B"), shirt.outputs[0]); col = _mix(nt, _mul(nt, ell(.74, .17, .17), here), col, (.24, .22, .21))
    _surface(nt, col, .9, emit=(col, .30)); return m

def stands(x0, y0, y1, rows=(9, 11), floor=1.1, ends=True, roof=True):
    """A bowl of two raked tiers around the field, with floodlights."""
    seat = [crowd(0), crowd(1)]; wall = plain("standwall", srgb("#1B353C"), .7); dark = plain("standdark", srgb("#0C1A1F"), .8); lamp = glow("lamps", (1, .95, .84), 26); trim = glow("trim", AMBER, 1.3); L = y0 - y1; cy = (y0 + y1) / 2
    def side(f, length):
        """f(d, s, z): d = distance outward, s = along, z = up."""
        h = length / 2; quad("wall", [f(0, -h, 0), f(0, h, 0), f(0, h, floor), f(0, -h, floor)], wall); quad("trim", [f(-.02, -h, floor - .10), f(-.02, h, floor - .10), f(-.02, h, floor - .02), f(-.02, -h, floor - .02)], trim); d, z = 0, floor
        for i, n in enumerate(rows):
            run = n * .82; rise = n * (.46 + .16 * i); ln = math.hypot(run, rise); quad("tier", [f(d, -h, z), f(d, h, z), f(d + run, h, z + rise), f(d + run, -h, z + rise)], seat[i], uv=[(0, 0), (length, 0), (length, ln), (0, ln)])
            for k in range(int(length // 11) + 1):          # stairways
                s = -h + 11 * k; quad("stair", [f(d, s - .5, z + .03), f(d, s + .5, z + .03), f(d + run, s + .5, z + rise + .03), f(d + run, s - .5, z + rise + .03)], dark)
            d += run; z += rise; quad("tw", [f(d, -h, z), f(d, h, z), f(d, h, z + 1.7), f(d, -h, z + 1.7)], wall); quad("trim2", [f(d - .02, -h, z + .75), f(d - .02, h, z + .75), f(d - .02, h, z + .85), f(d - .02, -h, z + .85)], trim); z += 1.7
        if roof:
            quad("roof", [f(d, -h, z + 1.5), f(d, h, z + 1.5), f(d - 7, h, z + 2.6), f(d - 7, -h, z + 2.6)], dark)
            for k in range(max(2, int(length // 9))):
                s = -h + (k + .5) * length / max(2, int(length // 9))
                for j in range(4): quad("lamp", [f(d - 7.05, s - 1.5 + j * .8, z + 2.0), f(d - 7.05, s - .9 + j * .8, z + 2.0), f(d - 7.05, s - .9 + j * .8, z + 2.5), f(d - 7.05, s - 1.5 + j * .8, z + 2.5)], lamp)
    side(lambda d, s, z: (x0 + d, cy + s, z), L); side(lambda d, s, z: (-x0 - d, cy - s, z), L)
    if ends: side(lambda d, s, z: (-s, y1 - d, z), 2 * x0); side(lambda d, s, z: (s, y0 + d, z), 2 * x0)

def _near(nt, a, at, w): return math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", a, at)), w / 2)
def _every(nt, a, step, w, off=0.0): return math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", math_(nt, "FRACT", math_(nt, "ADD", math_(nt, "DIVIDE", math_(nt, "SUBTRACT", a, off), step), .5)), .5)), w / step / 2)
def _in(nt, a, lo, hi): return math_(nt, "MULTIPLY", math_(nt, "GREATER_THAN", a, lo), math_(nt, "LESS_THAN", a, hi))
def _any(nt, *k):
    r = k[0]
    for q in k[1:]: r = math_(nt, "MAXIMUM", r, q)
    return r
def ground(m, x=60, y0=70, y1=-130): return quad("ground", [(-x, y0, 0), (x, y0, 0), (x, y1, 0), (-x, y1, 0)], m)

def football():
    top, end, hw = 26.0, -83.7, 24.4; yd = .9144
    def lines(nt, p):
        inx = _in(nt, p[0], -hw, hw); iny = _in(nt, p[1], end + 9.1, top - 9.1); ax = math_(nt, "ABSOLUTE", p[0])
        hash_ = _mul(nt, _every(nt, p[1], yd, .10, 1.2), iny, _any(nt, _near(nt, ax, 2.82, .62), _near(nt, ax, hw - .7, .62)))
        return _any(nt, _mul(nt, _every(nt, p[1], 5 * yd, .11, 1.2), inx, iny), hash_, _mul(nt, _near(nt, ax, hw + .9, 1.8), _in(nt, p[1], end - 1.8, top + 1.8)))
    ground(grass(5 * yd, lines)); white = plain("fieldnum", LINE, .9); post = plain("post", srgb("#E8C063"), .35)
    for i in range(8):                                  # yard numbers, as on any field
        y = 1.2 - 10 * yd * i
        if y < end + 14: break
        for sx in (-1, 1):
            c = bpy.data.curves.new("yd", "FONT"); c.body = str((50 - 10 * abs(5 - (4 + i) % 10)) or 50); c.size = 2.6; c.align_x = "CENTER"; c.align_y = "CENTER"; c.materials.append(white)
            o = bpy.data.objects.new("yd", c); o.location = (sx * 9.5, y, .004); o.rotation_euler = (0, 0, sx * math.pi / 2); bpy.context.scene.collection.objects.link(o)
    for y in (top + .5, end - .5):
        pole("post", [(0, y, 0), (0, y, 3.05)], .09, post); pole("bar", [(-2.82, y, 3.05), (2.82, y, 3.05)], .07, post)
        for sx in (-1, 1): pole("up", [(sx * 2.82, y, 3.05), (sx * 2.82, y, 11)], .055, post)
    stands(31, top + 9, end - 9)

def soccer():
    top, end, hw = 24.0, -81.0, 30.0
    def lines(nt, p):
        ax = math_(nt, "ABSOLUTE", p[0]); half = (top + end) / 2; r = math_(nt, "SQRT", math_(nt, "ADD", math_(nt, "POWER", p[0], 2), math_(nt, "POWER", math_(nt, "SUBTRACT", p[1], half), 2))); inx = math_(nt, "LESS_THAN", ax, hw); k = [_mul(nt, _near(nt, ax, hw, .12), _in(nt, p[1], end, top)), _mul(nt, _near(nt, p[1], half, .12), inx), _near(nt, r, 9.15, .12), math_(nt, "LESS_THAN", r, .16)]
        for g, s in ((end, 1), (top, -1)):
            k.append(_mul(nt, _near(nt, p[1], g, .12), inx))
            for w, d in ((20.16, 16.5), (9.16, 5.5)): a, b = sorted((g, g + s * d)); k += [_mul(nt, _near(nt, p[1], g + s * d, .12), math_(nt, "LESS_THAN", ax, w)), _mul(nt, _near(nt, ax, w, .12), _in(nt, p[1], a, b))]
        return _any(nt, *k)
    ground(grass(5.5, lines)); post = plain("post", (.75, .76, .74), .3)
    net, nt = mat("net"); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs
    add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeMixShader", {0: _any(nt, _every(nt, uv[0], .14, .012), _every(nt, uv[1], .14, .012)), 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: add(nt, "ShaderNodeBsdfDiffuse", {0: (.7, .7, .7, 1)}).outputs[0]}).outputs[0]})
    for y, s in ((end, -1), (top, 1)):
        w = 3.66
        for sx in (-1, 1): pole("p", [(sx * w, y, 0), (sx * w, y, 2.44)], .06, post); quad("n", [(sx * w, y, 0), (sx * w, y + s * 2, 0), (sx * w, y + s * .8, 2.44), (sx * w, y, 2.44)], net, uv=[(0, 0), (2, 0), (.8, 2.44), (0, 2.44)])
        pole("b", [(-w, y, 2.44), (w, y, 2.44)], .06, post); quad("n", [(-w, y + s * 2, 0), (w, y + s * 2, 0), (w, y + s * .8, 2.44), (-w, y + s * .8, 2.44)], net, uv=[(0, 0), (7.3, 0), (7.3, 2.7), (0, 2.7)])
    stands(36, top + 8, end - 8)

def basketball():
    top, end, hw = 6.0, -36.0, 9.0; m, nt = mat("wood"); p = _pos(nt); P = add(nt, "ShaderNodeNewGeometry").outputs["Position"]
    px = math_(nt, "FLOOR", math_(nt, "DIVIDE", p[0], .075)); py = math_(nt, "FLOOR", math_(nt, "ADD", math_(nt, "DIVIDE", p[1], 1.4), math_(nt, "MULTIPLY", px, .37))); r = add(nt, "ShaderNodeTexWhiteNoise", {"Vector": add(nt, "ShaderNodeCombineXYZ", {0: px, 1: py}).outputs[0]}).outputs["Value"]
    grain = add(nt, "ShaderNodeTexNoise", {"Vector": add(nt, "ShaderNodeMapping", {0: P, "Scale": (1, .08, 1)}).outputs[0], "Scale": 60, "Detail": 3}).outputs[0]
    col = _mix(nt, r, (.36, .185, .078), (.50, .285, .130)); col = _mix(nt, math_(nt, "MULTIPLY", grain, .35), col, (.22, .10, .04)); ax = math_(nt, "ABSOLUTE", p[0]); half = (top + end) / 2; iny = _in(nt, p[1], end, top); inx = math_(nt, "LESS_THAN", ax, hw)
    paintk = _mul(nt, math_(nt, "LESS_THAN", ax, 2.45), _any(nt, _in(nt, p[1], end, end + 5.8), _in(nt, p[1], top - 5.8, top))); col = _mix(nt, paintk, col, srgb("#1E5C65")); col = _mix(nt, math_(nt, "SUBTRACT", 1, _mul(nt, iny, inx)), col, srgb("#17454D"))
    rad = lambda y: math_(nt, "SQRT", math_(nt, "ADD", math_(nt, "POWER", p[0], 2), math_(nt, "POWER", math_(nt, "SUBTRACT", p[1], y), 2))); k = [_mul(nt, _near(nt, ax, hw, .06), iny), _mul(nt, _near(nt, p[1], half, .06), inx), _near(nt, rad(half), 1.8, .06)]
    for g, s in ((end, 1), (top, -1)): k += [_mul(nt, _near(nt, p[1], g, .06), inx), _mul(nt, _near(nt, rad(g + s * 1.6), 7.2, .06), iny), _mul(nt, _near(nt, p[1], g + s * 5.8, .06), math_(nt, "LESS_THAN", ax, 2.45)), _mul(nt, _near(nt, ax, 2.45, .06), paintk), _near(nt, rad(g + s * 5.8), 1.8, .06)]
    col = _mix(nt, _any(nt, *k), col, (.72, .72, .69)); _surface(nt, col, .24, spec=.5); ground(m, 40, 40, -70)
    dark = plain("hoopdark", srgb("#1B2A30"), .4); white = plain("board", (.6, .62, .62), .15); rim = plain("rim", (.62, .13, .04), .35)
    for y, s in ((end, 1), (top, -1)):
        pole("stand", [(0, y - s * 1.6, 0), (0, y - s * 1.6, 2.6), (0, y + s * .9, 3.4)], .11, dark); box("board", (0, y + s * 1.0, 3.45), (1.83, .05, 1.07), white); box("sq", (0, y + s * 1.03, 3.30), (.61, .012, .46), dark); box("sq2", (0, y + s * 1.035, 3.30), (.53, .012, .38), white)
        c = (0, y + s * 1.42, 3.05); pole("rim", [(c[0] + .23 * math.cos(a), c[1] + .23 * math.sin(a), c[2]) for a in (i * math.pi / 18 for i in range(37))], .012, rim)
        for i in range(12): a, b = i * math.pi / 6, (i + 1) * math.pi / 6; pole("net", [(.23 * math.cos(a), c[1] + .23 * math.sin(a), 3.05), (.12 * math.cos(b), c[1] + .12 * math.sin(b), 2.62)], .004, white)
    stands(12.5, top + 5, end - 5, rows=(8, 9), roof=True)

def baseball():
    def dirt(nt, p): d = math_(nt, "ADD", math_(nt, "ABSOLUTE", math_(nt, "ADD", p[0], .35)), math_(nt, "MULTIPLY", math_(nt, "SINE", math_(nt, "MULTIPLY", p[1], .35)), .12)); return _any(nt, math_(nt, "LESS_THAN", d, 1.9), _in(nt, p[1], -30, -24))
    ground(grass(6, lambda nt, p: _mul(nt, _near(nt, p[0], 1.05, .10), _in(nt, p[1], -90, 60)), dirt)); white = plain("base", (.75, .75, .72), .6)
    for y in (3, -27): box("base", (.75, y, .05), (.42, .42, .10), white, .03)
    pole("foul", [(1.05, -88, 0), (1.05, -88, 14)], .09, plain("foul", srgb("#E8C063"), .4)); stands(27, 28, -89)

def athletics():
    m, nt = mat("track"); p = _pos(nt); P = add(nt, "ShaderNodeNewGeometry").outputs["Position"]; fine = add(nt, "ShaderNodeTexNoise", {"Vector": P, "Scale": 160, "Detail": 2}).outputs[0]
    col = _mix(nt, fine, (.17, .040, .020), (.32, .085, .042)); lanes = _mul(nt, _every(nt, p[0], 1.22, .05, .61), math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", p[0]), 5.6)); col = _mix(nt, _any(nt, lanes, _mul(nt, _near(nt, p[1], -14, .06), math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", p[0]), 5.5))), col, (.68, .68, .65)); _surface(nt, col, .85, fine, .006, .6); quad("track", [(-6.6, 70, .012), (6.6, 70, .012), (6.6, -130, .012), (-6.6, -130, .012)], m)
    ground(grass(6)); stands(22, 26, -84)

def office(trend=-1):
    """An open-plan trading floor at night. The Runner faces the big screen."""
    rng = random.Random(4); m, nt = mat("carpet"); p = _pos(nt); P = add(nt, "ShaderNodeNewGeometry").outputs["Position"]; fine = add(nt, "ShaderNodeTexNoise", {"Vector": P, "Scale": 220, "Detail": 2}).outputs[0]
    k = math_(nt, "GREATER_THAN", add(nt, "ShaderNodeTexWhiteNoise", {"Vector": add(nt, "ShaderNodeCombineXYZ", {0: math_(nt, "FLOOR", math_(nt, "DIVIDE", p[0], .6)), 1: math_(nt, "FLOOR", math_(nt, "DIVIDE", p[1], .6))}).outputs[0]}).outputs["Value"], .5)
    col = _mix(nt, k, srgb("#2B4147"), srgb("#334C53")); _surface(nt, _mix(nt, fine, tuple(.02 for _ in range(3)), col), .95, fine, .004, .6, spec=.1)
    X0, X1, Y0, Y1, H = -6.5, 7.5, 14.0, -13.0, 3.3; quad("floor", [(X0, Y0, 0), (X1, Y0, 0), (X1, Y1, 0), (X0, Y1, 0)], m); wall = plain("owall", srgb("#4A6068"), .8); ceil = plain("ceil", srgb("#8E9C9E"), .9); frame = plain("frame", srgb("#10191C"), .4); wood = plain("desk", srgb("#A47C52"), .45); metal = plain("dmetal", srgb("#22302F"), .4); chairm = plain("chair", srgb("#1C2B30"), .7); panel = glow("panel", (1, .96, .88), 22.0)
    quad("ceil", [(X0, Y0, H), (X0, Y1, H), (X1, Y1, H), (X1, Y0, H)], ceil); quad("w0", [(X0, Y0, 0), (X0, Y1, 0), (X0, Y1, H), (X0, Y0, H)], wall); quad("wb", [(X0, Y0, 0), (X1, Y0, 0), (X1, Y0, H), (X0, Y0, H)], wall); quad("wf", [(X0, Y1, 0), (X1, Y1, 0), (X1, Y1, H), (X0, Y1, H)], wall)
    for y in range(int(Y1) + 1, int(Y0), 3):
        for x in (-4.6, -1.6, 1.4, 4.4): quad("lp", [(x - .6, y - .3, H - .01), (x - .6, y + .3, H - .01), (x + .6, y + .3, H - .01), (x + .6, y - .3, H - .01)], panel)
    # City at night outside a glass wall.
    c, nt = mat("city"); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; b = math_(nt, "FLOOR", math_(nt, "DIVIDE", uv[0], 2.6)); rb = add(nt, "ShaderNodeSeparateColor", {0: add(nt, "ShaderNodeTexWhiteNoise", {"W": b}, noise_dimensions="1D").outputs["Color"]}).outputs
    tall = math_(nt, "LESS_THAN", uv[1], math_(nt, "ADD", 2.5, math_(nt, "MULTIPLY", rb[0], 9))); wx, wy = math_(nt, "DIVIDE", uv[0], .26), math_(nt, "DIVIDE", uv[1], .42); lit = add(nt, "ShaderNodeTexWhiteNoise", {"Vector": add(nt, "ShaderNodeCombineXYZ", {0: math_(nt, "FLOOR", wx), 1: math_(nt, "FLOOR", wy)}).outputs[0]}).outputs["Value"]
    win = _mul(nt, tall, math_(nt, "GREATER_THAN", lit, .55), _in(nt, math_(nt, "FRACT", wx), .2, .8), _in(nt, math_(nt, "FRACT", wy), .25, .75)); sky = _mix(nt, math_(nt, "DIVIDE", uv[1], 14), srgb("#3B6470"), srgb("#14262B")); colr = _mix(nt, tall, sky, srgb("#0E1C21")); colr = _mix(nt, win, colr, (1, .72, .36))
    add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeEmission", {0: colr, 1: _dim(nt, .9)}).outputs[0]}); quad("city", [(X1 + 9, Y0 + 14, -4), (X1 + 9, Y1 - 14, -4), (X1 + 9, Y1 - 14, 10), (X1 + 9, Y0 + 14, 10)], c, uv=[(0, 0), (55, 0), (55, 14), (0, 14)])
    for y in range(int(Y1), int(Y0) + 1, 3): box("mull", (X1, y, H / 2), (.10, .08, H), frame)
    for z in (.05, .85, H - .06): box("rail", (X1, (Y0 + Y1) / 2, z), (.10, Y0 - Y1, .06), frame)
    # Desks with monitors, on both sides of a wide aisle.
    screens = []
    for i in range(3):
        s, nt = mat("mon%d" % i); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; n = add(nt, "ShaderNodeTexNoise", {"W": math_(nt, "ADD", math_(nt, "MULTIPLY", uv[0], 5), 7.3 * i), "Detail": 4, "Scale": 1}, noise_dimensions="1D").outputs[0]
        line = math_(nt, "ADD", math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", n, .5), .9), math_(nt, "ADD", .5, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", uv[0], .5), .5 * trend))); on = math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", uv[1], line)), .025); gr = _any(nt, _every(nt, uv[0], .125, .006), _every(nt, uv[1], .2, .01))
        cc = _mix(nt, on, _mix(nt, gr, srgb("#17323A"), srgb("#2C5059")), CORAL if trend < 0 else AMBER); add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeEmission", {0: cc, 1: _dim(nt, 1.6)}).outputs[0]}); screens.append(s)
    def desk(x, y, face):
        box("top", (x, y, .74), (1.6, .8, .04), wood, .008)
        for a in (-.72, .72): box("leg", (x + a, y, .36), (.05, .7, .72), metal)
        for a in (-.36, .36):
            box("mon", (x + a, y + face * .12, 1.10), (.66, .035, .40), frame, .008); yy = y + face * (.12 - .020); e = .31; quad("scr", [(x + a - e * -face, yy, .92), (x + a + e * -face, yy, .92), (x + a + e * -face, yy, 1.28), (x + a - e * -face, yy, 1.28)], screens[rng.randrange(3)], uv=[(1, 0), (0, 0), (0, 1), (1, 1)]); box("foot", (x + a, y + face * .12, .82), (.05, .04, .16), metal)
        box("keys", (x, y - face * .16, .77), (.42, .14, .02), metal, .005); cy = y - face * .75; box("seat", (x, cy, .47), (.48, .46, .08), chairm, .03); box("back", (x, cy - face * .24, .80), (.46, .07, .55), chairm, .03); pole("cp", [(x, cy, .10), (x, cy, .45)], .03, metal); box("cb", (x, cy, .07), (.5, .06, .04), metal); box("cb", (x, cy, .07), (.06, .5, .04), metal)
    for y in (11, 8.2, 5.4, 2.6, -.2, -7.5, -10.3):
        for x in (3.2, 5.4): desk(x, y, -1)
        if y > 4: desk(-5.0, y, -1)
    for x, y in ((6.9, 12.8), (6.9, 1.1)): box("pot", (x, y, .22), (.36, .36, .44), frame, .03); [pole("leaf", [(x, y, .4), (x + .16 * math.cos(a), y + .16 * math.sin(a), .95 + .1 * (j % 3)), (x + .42 * math.cos(a), y + .42 * math.sin(a), 1.05 + .16 * (j % 3))], .022, plain("leaf%d" % j, (.02, .09, .035), .5)) for j, a in enumerate(i * 2.4 for i in range(9))]
    # The big screen: a stylised line with no scale, so it claims nothing.
    Y = -3.6; W2, B, Tz = 2.1, .75, 2.95; box("frame", (0, Y - .06, (B + Tz) / 2), (2 * W2 + .12, .08, Tz - B + .12), frame, .02)
    for a in (-1.4, 1.4): pole("sl", [(a, Y - .10, 0), (a, Y - .10, B)], .05, metal)
    s, nt = mat("wallscreen"); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; gr = _any(nt, _every(nt, uv[0], .35, .010), _every(nt, uv[1], .35, .010)); add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeEmission", {0: _mix(nt, gr, srgb("#14262B"), srgb("#2B4A52")), 1: _dim(nt, 1.25)}).outputs[0]})
    quad("wallscreen", [(W2, Y, B), (-W2, Y, B), (-W2, Y, Tz), (W2, Y, Tz)], s, uv=[(0, 0), (2 * W2, 0), (2 * W2, Tz - B), (0, Tz - B)])
    n = 46; ys = []; v = 0.
    for i in range(n): t = i / (n - 1); v = v * .72 + rng.gauss(0, .055); ys.append(((.86 - .68 * (t ** 1.7)) if trend < 0 else (.14 + .70 * t ** 1.5)) + v)
    vv, ff, uu = [], [], []
    for i, q in enumerate(ys):
        t = i / (n - 1); xx = W2 - .12 - t * (2 * W2 - .24); zz = B + .14 + (Tz - B - .28) * min(1, max(0, q))
        for h in (.020, -.020): vv.append((xx, Y + .012, zz + h)); uu.append((t, 0))
        if i: ff.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    l, nt = mat("chartline"); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; pr = value(nt, "chart"); CHART_VALUES.append(pr); pr.default_value = 1
    add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeMixShader", {0: math_(nt, "LESS_THAN", uv[0], pr), 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: add(nt, "ShaderNodeEmission", {0: (*(CORAL if trend < 0 else AMBER), 1), 1: 3.2}).outputs[0]}).outputs[0]}); mesh_obj("chartline", vv, ff, [l], uv=uu)

CHART_VALUES = []
# ambient light, sky colour, and how strong the three lights near the figure are
MOOD = {"football": (.62, 1.0), "soccer": (.62, 1.0), "basketball": (.60, .9), "baseball": (.62, 1.0), "athletics": (.62, 1.0), "office": (1.0, .85)}
def build(look, trend=-1):
    CHART_VALUES.clear(); office(trend) if look == "office" else globals()[look](); return MOOD[look]
