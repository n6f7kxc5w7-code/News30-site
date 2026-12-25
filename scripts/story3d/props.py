"""Things the Runner can stand next to: generic objects at their real size
(size comparisons), and crowds, stacks of money or rows of lights where each
one stands for a round number. All modelled here from simple shapes: no real
brand, company, livery, flag, currency design or building.
"""
import math
import numpy as np
import bpy
from bl import *
import places
from places import plain, glow, mat, quad, box, pole, _pos, _mix, _mul, _in, _any
from organs import blob, spline

def lathe(name, prof, m, seg=48, at=(0, 0, 0)):
    v = [(at[0] + r * math.cos(2 * math.pi * j / seg), at[1] + r * math.sin(2 * math.pi * j / seg), at[2] + z) for r, z in prof for j in range(seg)]
    return mesh_obj(name, v, [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(len(prof) - 1) for j in range(seg)], [m])
def loft(name, secs, m, seg=36, top=None):
    """Rings along Y. secs: (y, z, half width, half height)."""
    v = [(w * math.cos(2 * math.pi * j / seg), y, z + h * math.sin(2 * math.pi * j / seg)) for y, z, w, h in secs for j in range(seg)]; n = len(secs)
    f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)] + [tuple(range(seg)), tuple(range((n - 1) * seg, n * seg))]
    return mesh_obj(name, v, f, m if isinstance(m, list) else [m])
def smooth_secs(keys, n=48):
    k = np.array(keys, float); y = np.linspace(k[0, 0], k[-1, 0], n); s = k[:, 0]; o = np.argsort(s); from numpy import interp
    # Rounded: interpolate the squares near the ends, so tips are not cones.
    cols = [interp(y, s[o], k[o, c]) for c in (1, 2, 3)]; w = np.exp(-.5 * (np.arange(-3, 4) / 1.3) ** 2); w /= w.sum(); cols = [np.convolve(np.pad(c, 3, mode="edge"), w, "valid") for c in cols]; secs = list(zip(y, *cols))
    # Round both ends, so no flat cut shows.
    for a, b, e in ((0, 1, 0), (-1, -2, len(secs))):
        y0, z0, w0, h0 = secs[a]; r = min(w0, h0) * (1 if y0 >= secs[b][0] else -1); cap = [(y0 + r * math.sin(t), z0, max(1e-4, w0 * math.cos(t)), max(1e-4, h0 * math.cos(t))) for t in (.35, .7, 1.0, 1.25, 1.45, 1.56)]; secs = cap[::-1] + secs if a == 0 else secs + cap
    return secs
def slab(name, pts, t, m):
    """A flat plate from an outline of 3D points, with thickness t along its normal."""
    p = np.array(pts, float); n = np.cross(p[1] - p[0], p[2] - p[0]); n = n / np.linalg.norm(n) * t / 2; k = len(p); v = [*(p + n), *(p - n)]
    o = mesh_obj(name, v, [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], [m])
    for q in o.data.polygons: q.use_smooth = False
    return o
def sym(f):
    for s in (-1, 1): f(s)

def windows(name, wall, wx=3.2, wy=3.6, share=.55):
    m, nt = mat(name); p = _pos(nt); g = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeNewGeometry").outputs["Normal"]}).outputs; u = math_(nt, "ADD", math_(nt, "MULTIPLY", p[0], math_(nt, "ABSOLUTE", g[1])), math_(nt, "MULTIPLY", p[1], math_(nt, "ABSOLUTE", g[0]))); a, b = math_(nt, "DIVIDE", u, wx), math_(nt, "DIVIDE", p[2], wy)
    lit = add(nt, "ShaderNodeTexWhiteNoise", {"Vector": add(nt, "ShaderNodeCombineXYZ", {0: math_(nt, "FLOOR", a), 1: math_(nt, "FLOOR", b), 2: math_(nt, "FLOOR", math_(nt, "MULTIPLY", g[0], 3))}).outputs[0]}).outputs["Value"]; pane = _mul(nt, _in(nt, math_(nt, "FRACT", a), .12, .88), _in(nt, math_(nt, "FRACT", b), .22, .86), math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", g[2]), .5)); on = math_(nt, "MULTIPLY", pane, math_(nt, "GREATER_THAN", lit, 1 - share))
    places._surface(nt, _mix(nt, pane, wall, srgb("#16323A")), .35, emit=(_mix(nt, lit, (1, .62, .26), (1, .86, .62)), math_(nt, "MULTIPLY", on, 1.5)), spec=.5); return m

# Every builder: size in metres → (width, length, height). Near end at y=0,
# reaching towards -Y; standing on the ground.
PLACE_ROCKET = None      # scene.py: in a set of the library, the library's own rocket and tower
def rocket(H):
    if PLACE_ROCKET: PLACE_ROCKET(H, -max(6, H * .16)); return H * .47, H * .084, H
    r = H * .036; cream, dark, trim, steel = plain("rk", (.72, .72, .69), .38), plain("rkd", srgb("#2A4A50"), .45), plain("rkt", srgb("#D98B2B"), .45), plain("rks", (.20, .24, .26), .4, .6); y = -max(6, H * .16); b = H * .045
    lathe("engine", [(r * .62, b), (r * .70, b * .35), (r * .86, 0)], steel, at=(0, y, 0)); lathe("s1", [(r * .98, b), (r, b + .01 * H), (r, H * .60)], cream, at=(0, y, 0)); lathe("band", [(r * 1.012, H * .60), (r * 1.012, H * .625)], dark, at=(0, y, 0)); lathe("s2", [(r, H * .625), (r, H * .80)], cream, at=(0, y, 0)); lathe("ring", [(r * 1.015, H * .30), (r * 1.015, H * .312)], trim, at=(0, y, 0)); lathe("ring", [(r * 1.015, H * .80), (r * 1.015, H * .812)], trim, at=(0, y, 0))
    lathe("nose", [(r, H * .812)] + [(r * math.sqrt(max(0, 1 - ((t) ** 1.9))), H * (.812 + .188 * t)) for t in np.linspace(.02, 1, 26)], cream, at=(0, y, 0)); lathe("cap", [(r * math.sqrt(max(0, 1 - t ** 1.9)) * 1.01, H * (.812 + .188 * t) + .02) for t in np.linspace(.80, 1, 10)], dark, at=(0, y, 0))
    for k in range(4): a = math.pi / 4 + k * math.pi / 2; c, s = math.cos(a), math.sin(a); slab("fin", [(c * r * q, y + s * r * q, z * H) for q, z in ((.95, .155), (2.1, .062), (2.1, .030), (.95, .050))], r * .10, dark)
    # Service tower: a lattice beside it, a little taller.
    tx, w, Ht = r * 4.6, r * 1.5, H * 1.02; 
    for sx in (-1, 1):
        for sy in (-1, 1): pole("leg", [(tx + sx * w / 2, y + sy * w / 2, 0), (tx + sx * w / 2, y + sy * w / 2, Ht)], H * .0022 + .03, steel)
    n = 16
    for i in range(n):
        z0, z1 = Ht * i / n, Ht * (i + 1) / n; q = .6 * (H * .0022 + .03)
        for (x0, y0), (x1, y1) in zip([(-1, -1), (1, -1), (1, 1), (-1, 1)], [(1, -1), (1, 1), (-1, 1), (-1, -1)]): f = lambda sx, sy: (tx + sx * w / 2, y + sy * w / 2); pole("x", [(*f(x0, y0), z0), (*f(x1, y1), z1)], q, steel); pole("h", [(*f(x0, y0), z1), (*f(x1, y1), z1)], q, steel)
    for z in (.34, .62, .86): box("arm", ((r + tx - w / 2) / 2, y, H * z), (tx - w / 2 - r, w * .30, H * .012), steel)
    lamp = glow("rlamp", (1, .8, .5), 18); [box("l", (tx, y + w / 2 + .1, Ht * z), (w * .5, .05, H * .003 + .05), lamp) for z in (.25, .5, .75, .99)]; box("mount", (0, y, b * .30), (r * 3.2, r * 3.2, b * .5), steel); return (tx + w) * 2, r * 2, H
def skyscraper(H):
    w = max(9, H * .15); y = -max(8, H * .10) - w / 2; g = windows("tw", srgb("#33565E")); trim = glow("ttrim", AMBER, 1.6); z = 0
    for k, (s, h) in enumerate(((1.35, .07), (1, .50), (.80, .24), (.58, .11))): box("t%d" % k, (0, y, H * (z + h / 2)), (w * s, w * s, H * h), g); z += h; box("e", (0, y, H * z), (w * s * 1.02, w * s * 1.02, H * .0025 + .1), trim)
    lathe("spire", [(w * .10, 0), (w * .05, H * .03), (w * .012 + .05, H * .08)], plain("sp", (.6, .62, .6), .3, .5), at=(0, y, H * z)); return w * 1.35, w * 1.35, H
def tower(H):
    c = plain("conc", (.50, .52, .50), .7); y = -max(7, H * .10); r = H * .032 + .6; g = windows("pod", srgb("#2F545C"), 1.6, 3.2, .8); lathe("shaft", [(r * 1.7, 0), (r * 1.2, H * .08), (r * .8, H * .35), (r * .55, H * .66)], c, at=(0, y, 0)); lathe("pod", [(r * .6, H * .64), (r * 1.9, H * .675), (r * 2.0, H * .70), (r * 1.7, H * .725), (r * .7, H * .74)], g, at=(0, y, 0)); lathe("mast", [(r * .42, H * .74), (r * .30, H * .86), (r * .10 + .05, H)], c, at=(0, y, 0)); lathe("tl", [(r * 2.02, H * .688), (r * 2.02, H * .694)], glow("tlm", AMBER, 3), at=(0, y, 0)); return r * 4, r * 4, H
def turbine(H):
    w = plain("tbw", (.74, .74, .71), .4); y = -max(6, H * .06); h = H * .60; b = H * .39; lathe("mast", [(H * .017, 0), (H * .010, h)], w, at=(0, y, 0)); box("nac", (0, y - H * .012, h), (H * .022, H * .065, H * .024), w, H * .004); hub = np.array([0, y + H * .026, h]); blob("hub", hub, (H * .013, H * .018, H * .013), w, seg=20)
    for k in range(3): a = math.pi / 2 + .0 + k * 2 * math.pi / 3; d = np.array([math.cos(a), 0, math.sin(a)]); q = np.array([-math.sin(a), 0, math.cos(a)]); slab("blade", [hub + d * b * u + q * H * v for u, v in ((.03, -.006), (.20, -.014), (.6, -.007), (1, -.001), (1, .001), (.6, .005), (.20, .008), (.03, .006))], H * .004, w)
    return b * 1.75, H * .07, H
def tree(H):
    t = plain("trunk", (.10, .055, .028), .9); g = plain("fir", (.022, .085, .034), .85); y = -max(4, H * .22); lathe("trunk", [(H * .025, 0), (H * .012, H * .5)], t, at=(0, y, 0)); n = 9; rng = np.random.default_rng(2)
    for i in range(n):
        z = H * (.10 + .80 * i / n); r = H * .215 * (1 - i / n) ** .9 + H * .015; seg = 40; h = H * .19; v = [(0, y, min(H, z + h))]
        for j in range(seg): a = 2 * math.pi * j / seg; q = r * (1 if j % 2 else .76) * rng.uniform(.92, 1.06); v.append((q * math.cos(a), y + q * math.sin(a), z - (.03 * H if j % 2 else 0) * (1 - i / n)))
        mesh_obj("tier", v, [(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)], [g])
    return H * .43, H * .43, H
def plane(L):
    w, d, t = plain("pw", (.74, .75, .73), .32), plain("pd", srgb("#1F5760"), .4), plain("pe", (.16, .19, .20), .4); r = L * .043; z = L * .095; secs = [(-L * u, z + r * lift, r * k, r * k) for u, lift, k in ((0, -.25, .02), (.012, -.2, .34), (.04, -.1, .70), (.09, 0, 1), (.62, 0, 1), (.80, .22, .70), (.93, .52, .32), (.985, .66, .12), (1, .7, .05))]; loft("fus", smooth_secs(secs, 64), w)
    sym(lambda s: slab("wing", [(s * r * .7, -L * .36, z - r * .35), (s * L * .46, -L * .60, z + L * .030), (s * L * .46, -L * .63, z + L * .030), (s * r * .7, -L * .52, z - r * .35)], L * .009, w)); sym(lambda s: slab("stab", [(s * r * .2, -L * .87, z + r * .5), (s * L * .17, -L * .955, z + r * .7), (s * L * .17, -L * .985, z + r * .7), (s * r * .2, -L * .95, z + r * .5)], L * .006, w)); slab("tail", [(0, -L * .82, z + r * .8), (0, -L * .945, z + L * .165), (0, -L * .995, z + L * .165), (0, -L * .96, z + r * .8)], L * .008, d)
    sym(lambda s: loft("eng", smooth_secs([(-L * .40, z - L * .036, r * .40, r * .40), (-L * .41, z - L * .036, r * .52, r * .52), (-L * .47, z - L * .036, r * .50, r * .50), (-L * .50, z - L * .034, r * .30, r * .30)], 16), d)) if False else sym(lambda s: [setattr(o, "location", (s * L * .155, 0, 0)) for o in (loft("eng", smooth_secs([(-L * .385, z - L * .034, r * .44, r * .44), (-L * .395, z - L * .034, r * .54, r * .54), (-L * .46, z - L * .034, r * .52, r * .52), (-L * .495, z - L * .032, r * .30, r * .30)], 16), d), loft("in", [(-L * .3835, z - L * .034, r * .36, r * .36), (-L * .386, z - L * .034, r * .36, r * .36)], t))])
    m, nt = mat("pwin"); p = _pos(nt); add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeMixShader", {0: _in(nt, math_(nt, "FRACT", math_(nt, "DIVIDE", p[1], L * .011)), .25, .75), 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: add(nt, "ShaderNodeEmission", {0: (1, .82, .55, 1), 1: 1.6}).outputs[0]}).outputs[0]}); sym(lambda s: quad("win", [(s * r * 1.004, -L * .12, z + r * .14), (s * r * 1.004, -L * .74, z + r * .14), (s * r * .985, -L * .74, z + r * .30), (s * r * .985, -L * .12, z + r * .30)], m))
    for x, y in ((0, .10), (-.045, .50), (.045, .50)): pole("strut", [(x * L, -y * L, z - r * .8), (x * L, -y * L, L * .012)], L * .003, t); [setattr(lathe("wheel", [(0, -.006 * L), (L * .012, -.006 * L), (L * .012, .006 * L), (0, .006 * L)], t, 20), "matrix_world", __import__("mathutils").Matrix.Translation((x * L + q * L * .009, -y * L, L * .012)) @ __import__("mathutils").Matrix.Rotation(math.pi / 2, 4, "Y")) for q in (-1, 1)]
    return L * .92, L, L * .27
def ship(L):
    b = L * .15; hull = plain("hull", srgb("#1F4C55"), .5); low = plain("hull2", srgb("#8E4638"), .6); deck = plain("deck", (.30, .32, .31), .8); w = plain("bridge", (.72, .72, .69), .5); d = L * .085; prof = ((0, .02), (.04, .30), (.12, .78), (.22, 1), (.90, 1), (.97, .92), (1, .84)); v, f = [], []
    for u, k in prof:
        for z, q in ((0, .72), (.35 * d, .95), (.352 * d, .95), (d, 1)): v += [(-b / 2 * k * q, -L * u - (L * .02 * (1 - z / d) if u < .05 else 0), z), (b / 2 * k * q, -L * u - (L * .02 * (1 - z / d) if u < .05 else 0), z)]
    n = 8
    for i in range(len(prof) - 1):
        for lv in range(3): a = i * n + lv * 2; f += [(a, a + 2, a + 2 + n, a + n), (a + 1, a + 1 + n, a + 3 + n, a + 3)]
        f.append((i * n + 6, i * n + 7, i * n + 7 + n, i * n + 6 + n))
    e = (len(prof) - 1) * n; f += [(e + q, e + q + 1, e + q + 3, e + q + 2) for q in (0, 2, 4)] + [(q, q + 1, q + 3, q + 2) for q in (0, 2, 4)]; o = mesh_obj("hull", v, f, [low, hull, deck], idx=[(0 if (j % 7) in (0, 1) else 1 if (j % 7) < 6 else 2) if j < 7 * (len(prof) - 1) else (0 if j in (7 * (len(prof) - 1), 7 * (len(prof) - 1) + 3) else 1) for j in range(len(f))]); [setattr(p, "use_smooth", False) for p in o.data.polygons]
    cols = [plain("c%d" % i, srgb(h), .55) for i, h in enumerate(("#2C7A84", "#C9C3B6", "#A8574A", "#D9A45A", "#3C5A62"))]; rng = np.random.default_rng(5); cl, cw = L * .045, b * .115
    for i in range(14):
        if i in (9,): continue
        for j in range(8):
            for k in range(int(rng.integers(3, 6))): box("cont", ((j - 3.5) * cw, -L * .17 - i * cl * 1.14, d + (k + .5) * cw * .98), (cw * .95, cl, cw * .94), cols[rng.integers(5)])
    box("house", (0, -L * .915, d + L * .05), (b * .8, L * .045, L * .10), windows("sw", (.66, .66, .63), L * .008, L * .012, .7)); box("bridge", (0, -L * .912, d + L * .105), (b * 1.0, L * .035, L * .014), w); lathe("funnel", [(b * .10, 0), (b * .08, L * .05)], low, 20, at=(0, -L * .955, d + L * .02)); return b, L, d + L * .115
def train(L):
    n = max(2, round(L / 25)); q = L / n; w, t, g, k = plain("trw", (.72, .73, .70), .35), plain("trt", srgb("#1F6A74"), .4), glow("trg", (1, .82, .56), 1.4), plain("trk", (.10, .12, .13), .6)
    for i in range(n): y = -q * (i + .5); box("car", (0, y, 2.35), (2.9, q * .97, 2.9), w, .35); sym(lambda s: (quad("w", [(s * 1.456, y + q * .43, 2.45), (s * 1.456, y - q * .43, 2.45), (s * 1.456, y - q * .43, 3.15), (s * 1.456, y + q * .43, 3.15)], g), quad("b", [(s * 1.456, y + q * .45, 1.5), (s * 1.456, y - q * .45, 1.5), (s * 1.456, y - q * .45, 1.85), (s * 1.456, y + q * .45, 1.85)], t))); box("under", (0, y, .62), (2.4, q * .8, .6), k)
    sym(lambda s: box("rail", (s * .72, -L / 2, .08), (.08, L * 1.6, .16), k)); return 2.9, L, 3.8
def truck(L):
    w, c, t, k = plain("tkw", (.72, .72, .69), .5), plain("tkc", srgb("#1F6A74"), .35), glow("tkl", (1, .85, .6), 6), plain("tkk", (.05, .06, .06), .7); h = L * .235; b = L * .155; box("trailer", (0, -L * .61, h * .58), (b, L * .76, h * .80), w, .06); box("cab", (0, -L * .115, h * .47), (b * .96, L * .15, h * .70), c, .12); quad("wind", [(-b * .42, -L * .039, h * .52), (b * .42, -L * .039, h * .52), (b * .42, -L * .042, h * .76), (-b * .42, -L * .042, h * .76)], plain("glass", (.02, .05, .06), .1)); sym(lambda s: box("lamp", (s * b * .36, -L * .037, h * .24), (b * .14, .03, h * .05), t))
    for y in (.09, .27, .33, .80, .87, .94):
        for s in (-1, 1): o = lathe("wh", [(0, -.14), (h * .125, -.14), (h * .125, .14), (0, .14)], k, 24); o.location = (s * b * .42, -L * y, h * .125); o.rotation_euler = (0, math.pi / 2, 0)
    return b, L, h
def whale(L):
    m, nt = mat("whale"); p = _pos(nt); n = add(nt, "ShaderNodeTexNoise", {"Vector": add(nt, "ShaderNodeNewGeometry").outputs["Position"], "Scale": 14 / L, "Detail": 4}).outputs[0]; z = L * .105; under = math_(nt, "SMOOTH_MIN", math_(nt, "MAXIMUM", math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", z * .80, p[2]), 14 / L), 0), 1, ); col = _mix(nt, n, srgb("#3E6470"), srgb("#5C8590")); col = _mix(nt, under, col, srgb("#B9C4BE")); pleat = math_(nt, "MULTIPLY", math_(nt, "SINE", math_(nt, "MULTIPLY", p[0], 330 / L)), _mul(nt, _in(nt, p[1], -L * .50, -L * .01), math_(nt, 'LESS_THAN', p[2], z * .92))); places._surface(nt, col, .45, pleat, L * .003, .6, spec=.4)
    loft("body", smooth_secs([(0, z, L * .008, L * .008), (-L * .02, z, L * .038, L * .030), (-L * .10, z, L * .072, L * .062), (-L * .28, z, L * .086, L * .088), (-L * .45, z, L * .076, L * .080), (-L * .65, z + L * .012, L * .045, L * .052), (-L * .85, z + L * .026, L * .018, L * .026), (-L * .955, z + L * .034, L * .007, L * .012)], 60), m)
    sym(lambda s: slab("fl", [(s * L * .070, -L * .22, z - L * .035), (s * L * .165, -L * .34, z - L * .070), (s * L * .150, -L * .36, z - L * .072), (s * L * .066, -L * .275, z - L * .040)], L * .008, m)); sym(lambda s: slab("fluke", [(0, -L * .925, z + L * .034), (s * L * .055, -L * .955, z + L * .036), (s * L * .118, -L, z + L * .040), (s * L * .050, -L * .985, z + L * .036), (0, -L * .975, z + L * .034)], L * .006, m)); slab("dorsal", [(0, -L * .74, z + L * .055), (0, -L * .785, z + L * .080), (0, -L * .80, z + L * .058)], L * .005, m); eye = plain("eye", (.01, .012, .012), .1); sym(lambda s: blob("eye", (s * L * .066, -L * .105, z - L * .012), (L * .003, L * .005, L * .004), eye, seg=12)); return L * .33, L, L * .21
def shark(L):
    m, nt = mat("shark"); p = _pos(nt); z = L * .16; k = math_(nt, "SMOOTH_MIN", math_(nt, "MAXIMUM", math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", z * .92, p[2]), 60 / L), 0), 1); places._surface(nt, _mix(nt, k, srgb("#5D767C"), srgb("#D2D2C8")), .4, spec=.4)
    loft("body", smooth_secs([(0, z + L * .008, L * .008, L * .006), (-L * .04, z, L * .040, L * .028), (-L * .16, z, L * .070, L * .066), (-L * .33, z, L * .078, L * .082), (-L * .55, z, L * .050, L * .058), (-L * .78, z + L * .006, L * .018, L * .024), (-L * .90, z + L * .012, L * .010, L * .014)], 54), m)
    slab("dors", [(0, -L * .32, z + L * .070), (0, -L * .42, z + L * .165), (0, -L * .435, z + L * .160), (0, -L * .43, z + L * .062)], L * .010, m); sym(lambda s: slab("pec", [(s * L * .062, -L * .26, z - L * .025), (s * L * .20, -L * .40, z - L * .060), (s * L * .185, -L * .41, z - L * .060), (s * L * .055, -L * .36, z - L * .030)], L * .010, m)); slab("tail", [(0, -L * .87, z + L * .012), (0, -L, z + L * .150), (0, -L * .985, z + L * .150), (0, -L * .93, z + L * .02), (0, -L * .965, z - L * .070), (0, -L * .95, z - L * .070)], L * .009, m); eye = plain("eye", (.01, .012, .012), .1); sym(lambda s: blob("eye", (s * L * .047, -L * .065, z + L * .008), (L * .003, L * .006, L * .006), eye, seg=12)); return L * .40, L, L * .33
def snake(L):
    m, nt = mat("snake"); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; k = _mul(nt, math_(nt, "GREATER_THAN", math_(nt, "SINE", math_(nt, "MULTIPLY", uv[1], 160)), .1), _in(nt, uv[0], .02, .48)); places._surface(nt, _mix(nt, k, srgb("#7C7A45"), srgb("#2E3522")), .35, spec=.5); n = 160; r = L * .0105 + .015; amp = L * .06; run = L * .80
    t = np.linspace(0, 1, n); pts = [(amp * math.sin(u * 17) * min(1, u * 6), -run * u, r * .9) for u in t]; rad = [r * min(1, .75 + 3 * u if u > .012 else .3 + 40 * u) * (1 if u < .55 else max(.10, 1 - ((u - .55) / .45) ** 1.6 * .92)) for u in t]; v, f, q = tube(pts, rad, seg=22); mesh_obj("snake", v, f, [m], uv=q); return amp * 2.2, run, r * 2
def asteroid(D):
    m, nt = mat("rock"); P = add(nt, "ShaderNodeNewGeometry").outputs["Position"]; n = add(nt, "ShaderNodeTexNoise", {"Vector": P, "Scale": 9 / D, "Detail": 7, "Roughness": .62}).outputs[0]; places._surface(nt, _mix(nt, n, (.045, .042, .040), (.21, .19, .17)), .95, n, D * .03, 1, spec=.1); rng = np.random.default_rng(8); pits = [(lambda q: q / np.linalg.norm(q))(rng.normal(size=3)) for _ in range(26)]; size = rng.uniform(.10, .34, 26); lumps = rng.normal(size=(5, 3)) * 1.7; ph = rng.uniform(0, 6, 5)
    def shape(d): k = 1 + sum(.045 * math.sin(float(l @ d) * 2.2 + p) for l, p in zip(lumps, ph)); return (k - sum(.075 * s * 4 * max(0, 1 - (np.linalg.norm(d - q) / s) ** 2) ** 1.5 for q, s in zip(pits, size)), 0)
    y = -max(4, D * .25) - D / 2; blob("rock", (0, y, D * .50), (D * .50, D * .46, D * .47), m, shape, 180); return D, D, D * .98
OBJECTS = dict(rocket=rocket, skyscraper=skyscraper, tower=tower, turbine=turbine, tree=tree, plane=plane, ship=ship, train=train, truck=truck, whale=whale, shark=shark, snake=snake, asteroid=asteroid)
LONG = ("plane", "ship", "train", "truck", "whale", "shark", "snake")

# ── something familiar for scale ──
def bus(x, y, z=0):
    c, k, g = plain("busc", srgb("#C98A2E"), .4), plain("busk", (.05, .06, .06), .6), glow("busg", (1, .85, .6), 1.0); box("bus", (x, y, 1.75), (2.5, 12, 2.7), c, .18); [box("hatch", (x, y + d, 3.12), (1.5, 2.0, .10), plain("bush", (.55, .55, .50), .5), .03) for d in (-3.6, 0, 3.6)]; quad("bf", [(x - 1.1, y + 6.02, 1.7), (x + 1.1, y + 6.02, 1.7), (x + 1.1, y + 6.02, 2.8), (x - 1.1, y + 6.02, 2.8)], g); sym(lambda s: quad("bw", [(x + s * 1.256, y + 5.5, 1.8), (x + s * 1.256, y - 5.5, 1.8), (x + s * 1.256, y - 5.5, 2.7), (x + s * 1.256, y + 5.5, 2.7)], g))
    for yy in (3.7, -3.4): sym(lambda s: (lambda o: (setattr(o, "location", (x + s * 1.1, y + yy, .48)), setattr(o, "rotation_euler", (0, math.pi / 2, 0))))(lathe("bwh", [(0, -.15), (.48, -.15), (.48, .15), (0, .15)], k, 24)))
def house(x, y): w, r, g = plain("hw", (.62, .58, .50), .8), plain("hr", srgb("#7A3F33"), .8), glow("hg", (1, .8, .5), 1.6); box("hb", (x, y, 2.6), (8, 9, 5.2), w); slab("r1", [(x - 4.4, y - 4.9, 5.0), (x - 4.4, y + 4.9, 5.0), (x, y + 4.9, 8.0), (x, y - 4.9, 8.0)], .2, r); slab("r2", [(x + 4.4, y - 4.9, 5.0), (x + 4.4, y + 4.9, 5.0), (x, y + 4.9, 8.0), (x, y - 4.9, 8.0)], .2, r); [slab("g", [(x - 4, y + s * 4.5, 5.2), (x + 4, y + s * 4.5, 5.2), (x, y + s * 4.5, 7.9)], .1, w) for s in (-1, 1)]; [quad("hwin", [(x - 4.01, y + d - .6, z), (x - 4.01, y + d + .6, z), (x - 4.01, y + d + .6, z + 1.3), (x - 4.01, y + d - .6, z + 1.3)], g) for d in (-2.6, 0, 2.6) for z in (1, 3.4)]
def block10(x, y): box("flat", (x, y, 16), (15, 15, 32), windows("bl", srgb("#6B7F80"), 2.6, 3.2, .5)); box("fr", (x, y, 32.3), (15.6, 15.6, .6), plain("frm", (.3, .33, .33), .7))
def scale_scene(kind, size):
    """→ camera facts and label points for the object of a size comparison."""
    W, L, H = OBJECTS[kind](size); long = kind in LONG; far = -L if long else None; marks = {}
    if long:      # laid out along -Y; the bus or the figure beside its near end
        for o in bpy.context.scene.objects:
            if o.name not in KEEP: o.location.y -= 3.2
        near = -3.2; x = -(W / 2 + max(2.6, L * .035) + 1.3); ref = None; width = W + 2 * abs(-x - W / 2) + 4
        before = set(bpy.data.objects)
        if 16 < size < 420: bus(x, near - 6.2); ref = ("Bus", (x, near - 6.2, 3.2))
        return dict(size=(L, W, H, near), top=0, mx=(x / 2 + W / 4) * .5, width=W + abs(x) - W / 2 + 2.6, refs=[o for o in bpy.data.objects if o not in before], marks=[ref] if ref else [], tip=(0, near - L * .5, H))
    y0 = min((o.matrix_world @ __import__("mathutils").Vector(c)).y for o in bpy.context.scene.objects if o.type == "MESH" and o.name not in KEEP for c in o.bound_box); cy = {"rocket": -max(6, H * .16), "tree": -max(4, H * .22), "turbine": -max(6, H * .06), "tower": -max(7, H * .10)}.get(kind, None)
    if cy is None: cy = -max(8, H * .10) - L / 2 if kind == "skyscraper" else -max(4, size * .25) - size / 2
    before = set(bpy.data.objects); gap = max(2.0, H * .03); ref = None; right = 0.
    if H >= 75: ry = 7.5 + gap + 1.5; block10(0, ry + 2); ref = ("10-story building", (0, ry + 2, 33)); right = ry + 10
    elif H >= 18: ry = 4.5 + gap + 1.5; house(0, ry + 2); ref = ("House", (0, ry + 2, 8.2)); right = ry + 7
    elif H >= 7: bus(0, 9.5); ref = ("Bus", (0, 9.5, 3.4)); right = 16
    left = cy - W / 2 if kind in ("turbine",) else cy - L / 2; return dict(size=(L, W, H, cy + L / 2), my=(left + right) / 2, width=right - left, refs=[o for o in bpy.data.objects if o not in before], marks=[ref] if ref else [], tip=(0, cy, H))
KEEP = set()

# ── many: people, blocks of money, or lights ──
def units(value):
    """A round number per item so that 200 to 2,000 items make `value`."""
    u = 1
    while value / u >= 2000: u *= 10
    return u, int(round(value / u))
def spots(n, gap, aisle, front=.62):
    """n places around the Runner, nearest first, leaving an aisle ahead."""
    rng = np.random.default_rng(11); a = n * gap * gap; w = math.sqrt(a / 2.1); out = []; k = int(w / gap / 2) + 2
    while True:
        out = []
        for i in range(-k, k + 1):
            for j in range(-3 * k - 12, 2 * k + 9):
                x, y = i * gap + (j % 2) * gap / 2, j * gap
                if (abs(x) < aisle and y < 1.1) or math.hypot(x, y) < 1.5 or y > front * 1.15 * k * gap: continue
                out.append((math.hypot(x * 1.5, y), x, y))
        if len(out) >= n: break
        k += 1
    out.sort(); p = np.array(out[:n])[:, 1:]; return p + rng.uniform(-.14, .14, p.shape) * gap
def crowd(D, B, unit, n):
    """→ [(collection, reach in metres)] in rings, so they can appear one
    ring at a time, and the crowd's half width, reach ahead and behind."""
    sc = bpy.context.scene; rng = np.random.default_rng(7); R = 26; rings = [bpy.data.collections.new("ring%d" % i) for i in range(R)]; [sc.collection.children.link(c) for c in rings]; tall = 1.8
    if unit == "people":
        import scene_skin; kinds = scene_skin.people(D, B); p = spots(n, .92, 1.25); q = np.linspace(0, R - 1e-3, n).astype(int)
        for i, (x, y) in enumerate(p): o = bpy.data.objects.new("p", kinds[rng.integers(len(kinds))]); s = rng.uniform(.92, 1.03); o.location = (x, y, 0); o.scale = (s, s, s); o.rotation_euler = (0, 0, rng.uniform(-.35, .35)); rings[q[i]].objects.link(o)
    elif unit == "money":
        # Bundles of plain paper with a band: no real currency on them.
        m, nt = mat("cash"); p3 = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeTexCoord").outputs["Object"]}).outputs; edge = math_(nt, "MULTIPLY", math_(nt, "SINE", math_(nt, "MULTIPLY", p3[2], 420)), .5); band = math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", p3[1]), .075); col = _mix(nt, add(nt, "ShaderNodeObjectInfo").outputs["Random"], (.13, .22, .15), (.20, .30, .19)); places._surface(nt, _mix(nt, band, _mix(nt, math_(nt, "ADD", .5, edge), col, (.30, .38, .28)), srgb("#D9A45A")), .75, spec=.2)
        a, b, c = .56, .88, .30; o = box("cash", (0, 0, 0), (a * .96, b * .96, c * .97), m); mod = o.modifiers.new("b", "BEVEL"); mod.width = .02; mod.segments = 2; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
        high = max(3, min(9, round((n / 9) ** .42))); per = 4 * high; stacks = math.ceil(n / per); p = spots(stacks, 2.15, 2.2); left = n; tall = high * c; k = 0
        for i, (x, y) in enumerate(p):
            for lv in range(high):
                for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                    if not left: break
                    o = bpy.data.objects.new("c", me); o.location = (x + sx * a / 2, y + sy * b / 2, c * (lv + .5)); o.rotation_euler = (0, 0, rng.normal(0, .02)); rings[min(R - 1, int(i * R / stacks))].objects.link(o); left -= 1
    else:              # distance: lights beside a road that winds away
        lamp = glow("roadlight", (1, .74, .36), 9); post = plain("rpost", (.12, .15, .16), .5); road = plain("road", (.030, .036, .038), .9); step = 2.4; pts = []; y = -1.5
        for i in range(n): pts.append((1.6 * math.sin(i * .045) * min(9, i * .10), -2.5 - i * step * .55)); 
        pts = np.array(pts); d = np.gradient(pts, axis=0); nrm = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]; v = [(*(pts[i] + s * nrm[i] * 1.3), .015) for i in range(n) for s in (-1, 1)]; mesh_obj("road", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], [road]); w = max(.05, n * .0004); lm = box("lm", (0, 0, .85), (.10 + w, .10 + w, .12 + w), lamp); pm = pole("pm", [(0, 0, 0), (0, 0, .82)], .03, post)
        for i in range(n):
            for me in (lm.data, pm.data): o = bpy.data.objects.new("l", me); q = pts[i] + (1 if i % 2 else -1) * nrm[i] * 1.6; o.location = (q[0], q[1], 0); rings[min(R - 1, int(i * R / n))].objects.link(o)
        bpy.data.objects.remove(lm); bpy.data.objects.remove(pm); p = pts
    return rings, (float(np.abs(p[:, 0]).max()) + .6, float(-p[:, 1].min()) + .6, float(max(0, p[:, 1].max())) + .6), tall
