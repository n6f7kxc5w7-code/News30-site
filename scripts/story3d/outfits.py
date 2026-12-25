"""What The Runner wears, by topic. Every outfit is generic and ours: teal
and cream, no badges, names, numbers, sponsors or real team colours.

A garment is a copy of the body surface, evened out and lifted off the
skin. "hem" is the distance (metres) to its nearest edge; the material is
cut there, so edges are clean whatever the mesh looks like. In x-ray the
clothes turn to glass with the body.
"""
import numpy as np
import bpy
from bl import *
import runner

TEAL, DEEP, WHITE, NAVY = srgb("#2C7A84"), srgb("#17454D"), srgb("#E9E4D8"), srgb("#1B2536")
LOOKS = ("football", "soccer", "basketball", "baseball", "athletics", "office", "casual", "crew",
         "doctor", "scientist", "astronaut", "builder", "pilot", "judge", "chef", "student", "boxer", "swimmer", "winter", "racer")     # the last twelve: outfits_work.py
SHOES = {"football": srgb("#1D2326"), "soccer": srgb("#E9E4D8"), "basketball": srgb("#E9E4D8"), "baseball": srgb("#1D2326"), "athletics": srgb("#E9E4D8"), "office": srgb("#16110E"), "casual": srgb("#E9E4D8"), "crew": srgb("#23201C")}
RIVAL = (srgb("#8C4A35"), srgb("#4A241C"), srgb("#D8C9A8"))     # the other player: plain rust and sand

def cloth(name, stops, rough=.8, extra=None, neck=None):
    """stops: [(band from, colour), ...]; extra(nt, colour) may repaint."""
    m = body_material(name, stops[0][1], rough); nt = m.node_tree; bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    at = lambda n: add(nt, "ShaderNodeAttribute", attribute_name=n).outputs["Fac"]
    col = add(nt, "ShaderNodeRGB").outputs[0]; col.default_value = (*stops[0][1], 1)
    for lim, c in stops[1:]: col = add(nt, "ShaderNodeMix", {0: math_(nt, "GREATER_THAN", at("band"), lim), 6: col, 7: (*c, 1)}, data_type="RGBA").outputs[2]
    if extra: col = extra(nt, col)
    if neck: col = add(nt, "ShaderNodeMix", {0: math_(nt, "LESS_THAN", at("neck"), .017), 6: col, 7: (*neck, 1)}, data_type="RGBA").outputs[2]
    hem = at("hem"); seam = math_(nt, "MULTIPLY", math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", hem, .016)), .0016), .35)
    col = add(nt, "ShaderNodeMix", {0: seam, 6: col, 7: (0, 0, 0, 1)}, data_type="RGBA").outputs[2]
    nt.links.new(col, bsdf.inputs["Base Color"]); bsdf.inputs["Sheen Weight"].default_value = .25
    rest = add(nt, "ShaderNodeAttribute", attribute_name="rest").outputs["Vector"]
    fold = add(nt, "ShaderNodeTexNoise", {"Vector": rest, "Scale": 9, "Detail": 2, "Roughness": .45, "Distortion": 1.2}).outputs[0]
    nt.links.new(add(nt, "ShaderNodeBump", {"Height": fold, "Strength": .55, "Distance": .022}).outputs[0], bsdf.inputs["Normal"])
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); old = out.inputs[0].links[0].from_socket
    cut = add(nt, "ShaderNodeMixShader", {0: math_(nt, "GREATER_THAN", hem, 0), 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: old}); nt.links.new(cut.outputs[0], out.inputs[0]); return m

class Tailor:
    def __init__(s, D):
        s.D = D; s.P = np.array(D["body"]["v"], float); s.F = [list(f) for f in D["body"]["f"]]; s.names = D["weights"]["names"]; s.W = np.zeros((len(s.P), len(s.names)))
        for i, l in enumerate(D["weights"]["body"]):
            for j, w in l: s.W[i, j] = w
        E = np.array([e for f in s.F for e in zip(f, f[1:] + f[:1])]); s.E = np.concatenate([E, E[:, ::-1]]); s.deg = np.maximum(np.bincount(s.E[:, 0], minlength=len(s.P)), 1)[:, None]
        h = lambda n: np.array(D["bones"][n]["head"]); s.h = h; s.arm = s.w("upperarm", "lowerarm", "wrist", "finger"); s.leg = s.w("upperleg", "lowerleg", "foot", "toes")
        # Along the arm: 0 shoulder, 1 elbow, 2 wrist (metres kept separately).
        s.ua = np.linalg.norm(h("lowerarm01.L") - h("upperarm01.L")); s.fa = np.linalg.norm(h("wrist.L") - h("lowerarm01.L")); s.along = np.zeros(len(s.P))
        for S, sg in (("L", 1), ("R", -1)):
            a, b, c = h("upperarm01." + S), h("lowerarm01." + S), h("wrist." + S); d1, d2 = (b - a) / s.ua, (c - b) / s.fa; t1, t2 = (s.P - a) @ d1, (s.P - b) @ d2
            side = s.P[:, 0] * sg > 0; s.along = np.where(side, np.where(t2 > 0, s.ua + t2, np.minimum(t1, s.ua)), s.along)
        s.z = s.P[:, 2]; s.hipz, s.kneez, s.anklez = h("upperleg01.L")[2], h("lowerleg01.L")[2], h("foot.L")[2]; s.neckz = .625
        s.covered = np.full(len(s.P), -1.0); s.objs, s.weights = [], []
    def w(s, *p): return s.W[:, [i for i, n in enumerate(s.names) if n.startswith(p)]].sum(1)
    def smooth(s, P, it, lam=.5, mask=1.0):
        for _ in range(it):
            a = np.zeros_like(P); np.add.at(a, s.E[:, 0], P[s.E[:, 1]]); P = P + np.asarray(mask).reshape(-1, 1) * lam * (a / s.deg - P)
        return P
    def normals(s, P):
        N = np.zeros_like(P)
        for f in s.F: m = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]]); N[f] += m
        return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    def garment(s, name, hem, lift, mat, band=None, soften=10, shape=None, hide=True):
        """hem: per body vertex, metres inside the edge (negative = outside)."""
        P = s.smooth(s.P, soften); N = s.normals(P); P = P + N * np.broadcast_to(lift, len(P))[:, None]
        if shape is not None: P = s.smooth(P + shape(P), 4)
        keep = [f for f in s.F if max(hem[i] for i in f) > -.012]; used = sorted({i for f in keep for i in f}); m = {o: k for k, o in enumerate(used)}
        o = mesh_obj(name, P[used], [[m[i] for i in f] for f in keep], [mat]); att = lambda n, x: o.data.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", np.asarray(x, float)[used])
        att("hem", hem); att("neck", s.neck_edge(.022)); att("band", np.zeros(len(P)) if band is None else band); o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", s.P[used].ravel())
        s.objs.append(o); s.weights.append([s.D["weights"]["body"][i] for i in used])
        if hide: s.covered = np.maximum(s.covered, hem)
        return o
    def body_faces(s): return [f for f in s.F if min(s.covered[i] for i in f) < .022]
    # ── common cuts ──
    def top(s, sleeve, bottom, neck=.022):
        """Shirt: sleeve = metres down the arm (None: sleeveless)."""
        c = np.minimum(s.z - bottom, s.neck_edge(neck)); a = s.along
        if sleeve is None: return np.minimum(c, np.where(s.w("upperarm", "lowerarm", "wrist", "finger") > .05, .035 - a, .2) - .0)
        return np.where((s.arm > .5) | ((s.arm > .2) & (a > .05)), np.minimum(sleeve - a, .5), c)
    def neck_edge(s, drop):
        """A round neckline: distance from the neck, wider in front."""
        r = np.hypot(s.P[:, 0], s.P[:, 1] + .029); front = np.clip(-(s.P[:, 1] + .029) / np.maximum(r, 1e-6), 0, 1); return np.where((s.z > .45) & (r < .25), np.maximum(r - .074 - .3 * drop, .585 - drop * front - s.z), .3)
    def bottom(s, waist, leg): return np.where(s.arm > .3, -1, np.minimum(waist - s.z, s.z - leg))
    def collar(s, r, mat, z=.610, h=.022, tilt=.30):
        """A ring that sits on the shirt around the neck, lower in front."""
        prof = [(1.24, -.016), (1.12, .004), (1.03, h), (.97, h), (.95, h - .006), (.95, 0)]; v, f, n = [], [], 48
        for k, dz in prof:
            for i in range(n): a = 2 * np.pi * i / n; x, y = r * k * np.cos(a), r * k * np.sin(a); v.append((x, y - .029, z + dz + tilt * y))
        f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
        o = mesh_obj("collar", v, f, [mat]); s.objs.append(o); j, k = s.names.index("neck01"), s.names.index("spine01"); s.weights.append([[[j, .5], [k, .5]]] * len(v)); return o

    def outline(s, o, z, lift, n=72):
        """Contour of garment o at height z as n points, evened out."""
        P = np.array([v.co for v in o.data.vertices]); P = P[(np.abs(P[:, 2] - z) < .025) & (np.abs(P[:, 0]) < .23)]; c = (P[:, 1].max() + P[:, 1].min()) / 2; q = P[:, :2] - [0, c]; a = np.arctan2(q[:, 1], q[:, 0]); r = np.hypot(*q.T); th = 2 * np.pi * np.arange(n) / n
        d = np.abs(np.angle(np.exp(1j * (a[None] - th[:, None])))); w = np.exp(-(d / .10) ** 2) + 1e-12; R = (w * r).sum(1) / w.sum(1); f = np.fft.rfft(R); f[9:] = 0; R = np.fft.irfft(f, n) + lift; return np.stack([R * np.cos(th), c + R * np.sin(th)], 1)
    def band_mesh(s, name, rings, mat, weights):
        n = len(rings[0]); v = [p for r in rings for p in r]; f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rings) - 1) for j in range(n)]; o = mesh_obj(name, v, f, [mat]); m = len(v)
        for a in ("hem", "band"): o.data.attributes.new(a, "FLOAT", "POINT").data.foreach_set("value", [1.0] * m)
        o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array(v).ravel()); s.objs.append(o); s.weights.append(weights(v)); return o
    def belt(s, o, lo, hi, lift=.013):
        k = s.names.index("spine05"); s.band_mesh("belt", [[(x, y, z) for x, y in s.outline(o, lo - .012, l)] for l, z in ((-.004, lo), (lift, lo), (lift, hi), (-.012, hi))], cloth_plain("belt", srgb("#1D2326")), lambda v: [s.D["weights"]["body"][int(np.argmin(((s.P - np.array(q)) ** 2).sum(1)))] for q in v])     # moves with the body under it
    def skirt(s, jacket, under, top, bottom, lift, mat):
        """The lower part of a jacket: hangs from the hips, not the legs."""
        a, b = s.outline(jacket, top + .01, .001), s.outline(under, .0, lift); zs = np.linspace(top + .012, bottom, 14); rings = []
        for z in zs: t = np.clip((top - z) / top, 0, 1); q = a * (1 - t) + b * t; g = 1 + .05 * np.clip(-z / .115, 0, 1); rings.append([(x * g, y * g, z) for x, y in q])
        rings.append([(x * .97, y * .97, bottom) for x, y, _ in rings[-1]]); p, k = s.names.index("root"), s.names.index("spine05"); w = lambda z: float(np.clip((z + .02) / .06, 0, 1)); s.band_mesh("skirt", rings, mat, lambda v: [[[k, w(q[2])], [p, 1 - w(q[2])]] for q in v])

def dress(D, look, rival=False):
    """rival: the same clothes in the other player's colours."""
    global TEAL, DEEP, WHITE
    keep = TEAL, DEEP, WHITE
    try:
        if rival: TEAL, DEEP, WHITE = RIVAL
        return _dress(D, look)
    finally: TEAL, DEEP, WHITE = keep

def _dress(D, look):
    """→ (garment objects, their weights, body faces still visible, shoe material)"""
    T = Tailor(D); L = look; x, y, z = T.P.T; ang = np.abs(np.degrees(np.arctan2(y - T.h("upperleg01.L")[1], np.maximum(np.abs(x) - .085, -.2))))   # 0 = outer side of the leg
    shoe = body_material("shoes", shoe_colour(L), .35 if L in ("office", "pilot", "judge") else .5); C = lambda a, b, u: np.clip((u - a) / (b - a), 0, 1)
    pads = lambda k: (lambda P: np.stack([np.sign(x) * k * .55 * G, 0 * x, k * G], 1))
    sh = T.h("upperarm01.L"); G = np.exp(-((np.abs(x) - sh[0] * .95) / .070) ** 2 - ((z - sh[2] - .02) / .085) ** 2) * C(.065, .125, np.abs(x))
    low = T.hipz - T.kneez; sockline = lambda top: np.where(T.arm > .3, -1, top - z)
    if L == "football":
        T.garment("socks", sockline(T.kneez + .02), .006, cloth("socks", [(-1, WHITE), (.09, TEAL), (.14, WHITE)]), band=T.kneez - z, soften=2)
        pn = T.garment("pants", T.bottom(.105, T.kneez - .045), .012 + .012 * C(.0, .06, z), cloth("pants", [(-1, TEAL), (13, WHITE)], .6), band=np.where(z < T.hipz + .1, ang, 90), soften=12); T.belt(pn, .080, .102)
        sl = .215; T.garment("jersey", T.top(sl, .055), .016 + .016 * C(.05, .22, T.along) * (T.arm > .3), cloth("jersey", [(-1, WHITE), (.022, TEAL), (.050, WHITE), (.078, TEAL)], .62, neck=WHITE), band=np.where(T.arm > .4, sl - T.along, 1), shape=pads(.052))
    elif L == "soccer":
        T.garment("socks", sockline(T.kneez - .035), .007, cloth("socks", [(-1, TEAL), (.045, WHITE)]), band=T.kneez - .035 - z, soften=2)
        T.garment("shorts", T.bottom(.095, T.hipz - low * .56), .014 + .012 * C(.0, .06, z) + .020 * C(T.hipz, T.hipz - low * .56, z), cloth("shorts", [(-1, TEAL), (10, WHITE)]), band=np.where(z < T.hipz + .1, ang, 90), soften=14)
        sl = .20; T.garment("jersey", T.top(sl, .045), .014 + .014 * C(.05, .2, T.along) * (T.arm > .3), cloth("jersey", [(-1, WHITE), (.024, TEAL)], neck=WHITE), band=np.where(T.arm > .4, sl - T.along, 1))
    elif L == "basketball":
        T.garment("socks", sockline(T.anklez + .13), .006, cloth("socks", [(-1, WHITE)]), soften=2)
        T.garment("shorts", T.bottom(.095, T.kneez + .035), .016 + .010 * C(.0, .06, z) + .030 * C(T.hipz, T.kneez, z), cloth("shorts", [(-1, TEAL), (14, WHITE)]), band=np.where(z < T.hipz + .1, ang, 90), soften=16)
        T.garment("jersey", T.top(None, .045, .055), .013, cloth("jersey", [(-1, WHITE), (.016, TEAL)]), band=T.top(None, -.9, .055))
    elif L == "baseball":
        pn = T.garment("pants", T.bottom(.10, T.anklez + .05), .015 + .010 * C(.0, .06, z), cloth("pants", [(-1, TEAL), (7, WHITE)], .7), band=np.where(z < T.hipz + .1, ang, 90), soften=14); T.belt(pn, .075, .097)
        T.garment("under", np.where(T.arm > .4, T.ua + T.fa - .02 - T.along, -1), .006, cloth("under", [(-1, TEAL)]), soften=2)
        placket = lambda nt, col: paint(nt, col, "x", .010, TEAL)
        sl = .20; T.garment("jersey", T.top(sl, .045), .015 + .014 * C(.05, .2, T.along) * (T.arm > .3), cloth("jersey", [(-1, TEAL), (.02, WHITE)], extra=placket, neck=TEAL), band=np.where(T.arm > .4, sl - T.along, 1))
    elif L == "athletics":
        T.garment("socks", sockline(T.anklez + .06), .006, cloth("socks", [(-1, WHITE)]), soften=2)
        T.garment("shorts", T.bottom(.095, T.hipz - low * .36), .014 + .010 * C(.0, .06, z) + .012 * C(T.hipz, T.hipz - low * .36, z), cloth("shorts", [(-1, DEEP)]), soften=14)
        T.garment("jersey", T.top(None, .045, .055), .010, cloth("jersey", [(-1, WHITE), (.014, TEAL)]), band=T.top(None, -.9, .055))
    elif L == "casual":     # plain T-shirt and dark trousers
        T.garment("trousers", T.bottom(.10, T.anklez - .01), .016 + .008 * C(T.kneez, T.anklez, z), cloth("trousers", [(-1, NAVY)]), soften=16)
        T.garment("tee", T.top(.20, .010, .03), .021 + .012 * C(.05, .2, T.along) * (T.arm > .3), cloth("tee", [(-1, TEAL)]), soften=12)
    elif L == "crew":       # a plain work overall with an amber stripe
        T.garment("trousers", T.bottom(.12, T.anklez - .01), .020 + .008 * C(T.kneez, T.anklez, z), cloth("trousers", [(-1, DEEP), (.05, AMBER), (.075, DEEP)]), band=z - T.anklez - .02, soften=16); cuff = T.ua + T.fa
        T.garment("overall", T.top(cuff - .015, .02, .0), .020 + .010 * C(.05, .2, T.along) * (T.arm > .3), cloth("overall", [(-1, DEEP), (.05, AMBER), (.075, DEEP)], extra=lambda nt, col: paint(nt, col, "x", .004, (.01, .02, .02))), band=np.where(T.arm > .4, cuff - T.along, 1), soften=14); T.collar(.066, cloth_plain("collar", DEEP), .612, h=.034)
    elif L == "office":
        tr = T.garment("trousers", T.bottom(.10, T.anklez - .02), .017 + .010 * C(T.kneez, T.anklez, z), cloth("trousers", [(-1, NAVY)]), soften=18)
        cuff = T.ua + T.fa; T.garment("shirt", np.where(T.arm > .5, np.minimum(cuff + .005 - T.along, T.along - cuff + .07), -1), .009, cloth("shirt", [(-1, WHITE)]), soften=2)
        jm = cloth("jacket", [(-1, NAVY)], .75, extra=suit_front); j = T.garment("jacket", T.top(cuff - .012, .02, .0), .021 + .010 * C(.05, .2, T.along) * (T.arm > .3), jm, soften=14, shape=pads(.014)); T.skirt(j, tr, .040, -.115, .006, jm); T.collar(.066, cloth_plain("collar", WHITE), .612, h=.036)
    else: import outfits_work; outfits_work.dress(T, L)
    return T.objs, T.weights, T.body_faces(), shoe

def shoe_colour(L):
    if L in SHOES: return SHOES[L]
    import outfits_work, runner; h = outfits_work.WORK[L]; return srgb(h) if h else runner.GREY     # a swimmer is barefoot

def cloth_plain(name, col): return body_material(name, col, .75)

def paint(nt, col, axis, width, colour, zmin=-9):
    """A straight front stripe down the middle of the chest."""
    p = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeAttribute", attribute_name="rest").outputs["Vector"]}).outputs
    k = math_(nt, "MULTIPLY", math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", p[0]), width), math_(nt, "LESS_THAN", p[1], 0))
    return add(nt, "ShaderNodeMix", {0: k, 6: col, 7: (*colour, 1)}, data_type="RGBA").outputs[2]

def suit_front(nt, col):
    """Shirt, tie and lapels, painted by position on the chest."""
    p = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeAttribute", attribute_name="rest").outputs["Vector"]}).outputs; ax = math_(nt, "ABSOLUTE", p[0]); front = math_(nt, "LESS_THAN", p[1], -.01)
    mix = lambda k, a, c: add(nt, "ShaderNodeMix", {0: math_(nt, "MULTIPLY", k, front), 6: a, 7: (*c, 1)}, data_type="RGBA").outputs[2]
    AND = lambda a, b: math_(nt, "MULTIPLY", a, b); lt = lambda a, b: math_(nt, "LESS_THAN", a, b); gt = lambda a, b: math_(nt, "GREATER_THAN", a, b)
    z0 = .19; v = math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", p[2], z0), .175)          # half width of the opening
    lap = math_(nt, "ADD", math_(nt, "MULTIPLY", v, 1.75), .006); up = gt(p[2], z0)
    col = mix(AND(lt(ax, .0022), lt(p[2], z0)), col, (.002, .003, .005))                  # closing edge
    col = mix(AND(AND(lt(ax, math_(nt, "ADD", lap, .0025)), up), lt(p[2], .50)), col, (.002, .003, .005)); col = mix(AND(AND(lt(ax, lap), up), lt(p[2], .50)), col, tuple(c * 1.7 for c in NAVY))
    col = mix(AND(lt(ax, math_(nt, "ADD", v, .002)), up), col, (.002, .003, .005)); col = mix(AND(lt(ax, v), up), col, WHITE)
    tie = math_(nt, "ADD", .013, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", .54, p[2]), .045)); col = mix(AND(AND(lt(ax, tie), lt(ax, v)), up), col, AMBER)
    for zb in (.145, .055): col = mix(lt(math_(nt, "ADD", math_(nt, "POWER", math_(nt, "SUBTRACT", p[0], .004), 2), math_(nt, "POWER", math_(nt, "SUBTRACT", p[2], zb), 2)), .0075 ** 2), col, (.004, .005, .008))
    return col
