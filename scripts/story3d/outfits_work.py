"""More clothes for The Runner: the asset library's jobs. Generic, no badges,
names or real uniforms. His hair stays visible in every one of them."""
import numpy as np
from bl import *
import outfits as O

GOLD, GREY, BLACK, RUST = srgb("#D6A343"), srgb("#5E6C70"), srgb("#101619"), srgb("#8C4A35"); SCRUB = srgb("#3F8F98"); CORAL = srgb("#C96F54")
WORK = {"doctor": "#E9E4D8", "scientist": "#23201C", "astronaut": "#C9C5BA", "builder": "#5A3F28", "pilot": "#101315", "judge": "#101315", "chef": "#1B2022", "student": "#E9E4D8", "boxer": "#1D2326", "swimmer": None, "winter": "#2A2420", "racer": "#1D2326"}

def pos(nt): return add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeAttribute", attribute_name="rest").outputs["Vector"]}).outputs
class Front:
    """Paints the front of a garment by position: `with` colour where k = 1."""
    def __init__(s, nt, col): s.nt, s.col = nt, col; s.p = pos(nt); s.ax = math_(nt, "ABSOLUTE", s.p[0]); s.f = s.lt(s.p[1], -.01)
    def lt(s, a, b): return math_(s.nt, "LESS_THAN", a, b)
    def gt(s, a, b): return math_(s.nt, "GREATER_THAN", a, b)
    def both(s, *k):
        o = k[0]
        for q in k[1:]: o = math_(s.nt, "MULTIPLY", o, q)
        return o
    def on(s, c, *k, back=False): s.col = add(s.nt, "ShaderNodeMix", {0: s.both(*k) if back else s.both(s.f, *k), 6: s.col, 7: (*c, 1)}, data_type="RGBA").outputs[2]; return s
    def dot(s, c, x, z, r): return s.on(c, s.lt(math_(s.nt, "ADD", math_(s.nt, "POWER", math_(s.nt, "SUBTRACT", s.p[0], x), 2), math_(s.nt, "POWER", math_(s.nt, "SUBTRACT", s.p[2], z), 2)), r * r))
    def rect(s, c, x0, x1, z0, z1, back=False): return s.on(c, s.gt(s.p[0], x0), s.lt(s.p[0], x1), s.gt(s.p[2], z0), s.lt(s.p[2], z1), back=back)
    def vee(s, z0, slope, lapel, inside, tie=None, close=True):
        nt = s.nt; v = math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", s.p[2], z0), slope); up = s.gt(s.p[2], z0); lap = math_(nt, "ADD", math_(nt, "MULTIPLY", v, 1.75), .006)
        if close: s.on((.01, .012, .014), s.lt(s.ax, .0020), s.lt(s.p[2], z0))
        s.on((.02, .022, .025), s.lt(s.ax, math_(nt, "ADD", lap, .0025)), up, s.lt(s.p[2], .50)).on(lapel, s.lt(s.ax, lap), up, s.lt(s.p[2], .50)).on((.02, .022, .025), s.lt(s.ax, math_(nt, "ADD", v, .002)), up).on(inside, s.lt(s.ax, v), up)
        if tie: s.on(tie, s.lt(s.ax, math_(nt, "ADD", .013, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", .54, s.p[2]), .045))), s.lt(s.ax, v), up)
        return s

def solid(T, name, make, mat, bone):
    """Something hard that hangs on one or more bones: make(mold);
    bone: a name, or f(point) → [[name, weight], ...]."""
    from kit.core import Mold
    b = Mold(); make(b); o = mesh_obj(name, b.v, b.f, [mat] if not isinstance(mat, list) else [mat[i] for i in b.mats], idx=b.mi); o["hard"] = True; o.data.polygons.foreach_set("use_smooth", b.sm); T.objs.append(o); ix = T.names.index; T.weights.append([[[ix(bone), 1]] if isinstance(bone, str) else [[ix(n), w] for n, w in bone(np.array(p))] for p in b.v]); return o
def skin_of(T): return lambda p: [[T.names[j], w] for j, w in T.D["weights"]["body"][int(np.argmin(((T.P - p) ** 2).sum(1)))]]
def coat(T, jacket, under, top, bottom, mat, flare=.10, lift=.012):
    """A long coat or robe: below the hips it goes along with the legs."""
    a, c = T.outline(jacket, top + .01, .004), T.outline(under, .0, lift + .006); zs = np.linspace(top + .012, bottom, 26); rings = []
    for z in zs: t = np.clip((top - z) / max(top, .04), 0, 1); q = a * (1 - t) + c * t; g = 1 + flare * np.clip(-z / .45, 0, 1.3); rings.append([(x * g, y * g + .0, z) for x, y in q])
    rings.append([(x * .96, y * .96, bottom + .004) for x, y, _ in rings[-1]]); ix = T.names.index; p, k, L, R = ix("root"), ix("spine05"), ix("upperleg01.L"), ix("upperleg01.R")
    def w(v):
        out = []
        for x, y, z in v:
            up = float(np.clip((z + .02) / .06, 0, 1)); leg = float(np.clip((-z - .02) / .20, 0, .84) * np.clip(.5 + abs(x) / .16, 0, 1)) * (1 - up); s = float(np.clip(.5 + x / .10, 0, 1)); out.append([[k, up], [p, 1 - up - leg], [L, leg * s], [R, leg * (1 - s)]])
        return out
    T.band_mesh("skirt", rings, mat, w); cut(under, lambda p: bottom + .025 - p[:, 2])
def cut(o, f):
    """Leaves out what is hidden under a coat, so a knee can't poke through."""
    n = len(o.data.vertices); h, q = np.zeros(n), np.zeros(n * 3); o.data.attributes["hem"].data.foreach_get("value", h); o.data.attributes["rest"].data.foreach_get("vector", q); o.data.attributes["hem"].data.foreach_set("value", np.minimum(h, f(q.reshape(-1, 3))))
def gloves(T, col, up=.03, lift=.006): e = T.ua + T.fa; T.garment("gloves", np.where(T.arm > .4, T.along - e + up, -1), lift, O.cloth("gloves", [(-1, col)], .55), soften=0)

def dress(T, L):
    x, y, z = T.P.T; C = lambda a, b, u: np.clip((u - a) / (b - a), 0, 1); low = T.hipz - T.kneez; cuff = T.ua + T.fa; W, N = O.WHITE, O.NAVY; cl, plain = O.cloth, O.cloth_plain; arm = T.arm > .3; ang = np.abs(np.degrees(np.arctan2(y - T.h("upperleg01.L")[1], np.maximum(np.abs(x) - .085, -.2))))
    trousers = lambda col, lift=.017, w=.010, **k: T.garment("trousers", T.bottom(.10, T.anklez - .02), lift + w * C(T.kneez, T.anklez, z), cl("trousers", col if isinstance(col, list) else [(-1, col)], **k.pop("c", {})), soften=18, **k)
    sleeves = lambda e: np.where(T.arm > .4, e - T.along, 1); shirtcuff = lambda: T.garment("shirt", np.where(T.arm > .5, np.minimum(cuff + .005 - T.along, T.along - cuff + .07), -1), .009, cl("shirt", [(-1, W)]), soften=2)
    if L in ("doctor", "scientist"):
        doc = L == "doctor"; tr = trousers(SCRUB if doc else N); white = srgb("#D9DBD6")
        def front(nt, col):
            f = Front(nt, col).vee(.10 if doc else .16, .19, srgb("#C6CAC6"), SCRUB if doc else W, None if doc else O.AMBER); [f.dot((.05, .06, .06), .010, q, .006) for q in (.07, -.02, -.11, -.20)]
            return f.rect(srgb("#AEB4B1"), .050, .108, .327, .331).rect(O.TEAL, .062, .070, .322, .372).rect(O.AMBER, .078, .085, .322, .366).rect(srgb("#AEB4B1"), .060, .130, -.052, -.048).rect(srgb("#AEB4B1"), -.130, -.060, -.052, -.048).col
        m = cl("coat", [(-1, white)], .8, extra=front); j = T.garment("jacket", T.top(cuff - .005, .02, .0), .022 + .010 * C(.05, .2, T.along) * arm, m, soften=14); coat(T, j, tr, .120, -.33, m, .10)
        if doc: solid(T, "stethoscope", lambda b: (b.tube([(.072, .02, .628), (.092, -.055, .600), (.088, -.120, .54), (.074, -.158, .46), (.060, -.166, .38), (.058, -.166, .335)], .0065, 0, 8), b.tube([(-.072, .02, .628), (-.092, -.055, .600), (-.088, -.120, .54), (-.070, -.158, .44), (-.050, -.165, .36)], .0065, 0, 8), b.tube([(-.072, .02, .628), (-.04, .062, .634), (.04, .062, .634), (.072, .02, .628)], .0065, 0, 8), b.ball((.058, -.170, .322), (.019, .009, .019), 1, 14), b.ball((-.050, -.168, .35), (.007, .007, .010), 1, 8)), [plain("tube", O.DEEP), body_material("metal", srgb("#AEB6B8"), .25)], skin_of(T))
        else: gloves(T, SCRUB); T.collar(.066, plain("collar", W), .612, h=.036)
    elif L == "astronaut":
        white = srgb("#DCDAD2"); quilt = lambda nt, col: Front(nt, col).rect(O.TEAL, -.075, .075, .30, .306).rect(srgb("#2A3C42"), -.070, .070, .19, .30).rect(O.AMBER, -.052, -.030, .255, .275).rect(CORAL, -.018, .004, .255, .275).rect(srgb("#7FB2C4"), .014, .054, .225, .280).col
        T.garment("trousers", T.bottom(.13, T.anklez - .03), .034 + .012 * np.cos((z - T.kneez) * 60) * C(.16, .05, np.abs(z - T.kneez)), cl("trousers", [(-1, white), (.06, O.AMBER), (.085, white)], .7), band=z - T.anklez - .02, soften=16)
        T.garment("overall", T.top(cuff - .010, .015, .0), .036 + .010 * np.cos((T.along - T.ua) * 60) * C(.12, .04, np.abs(T.along - T.ua)) * arm, cl("overall", [(-1, white), (.05, O.TEAL), (.085, white)], .7, extra=quilt), band=sleeves(cuff), soften=14); gloves(T, srgb("#B9B7AE"), .05, .010)
        T.collar(.118, body_material("ring", srgb("#AEB6B8"), .25), .600, h=.030, tilt=.10); hd = T.h("head"); m = body_material("visor", (1, 1, 1), .1); nt = m.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); lw = add(nt, "ShaderNodeLayerWeight", {"Blend": .35}).outputs["Facing"]
        nt.links.new(add(nt, "ShaderNodeMixShader", {0: math_(nt, "ADD", .05, math_(nt, "MULTIPLY", math_(nt, "POWER", lw, 2.6), .55)), 1: add(nt, "ShaderNodeBsdfTransparent", {0: (.95, .98, 1, 1)}).outputs[0], 2: add(nt, "ShaderNodeBsdfGlossy", {"Roughness": .05, "Color": (.9, .96, 1, 1)}).outputs[0]}).outputs[0], out.inputs[0])
        solid(T, "dome", lambda b: b.lathe([(.122, -.185), (.160, -.150), (.186, -.09), (.194, -.01), (.186, .07), (.160, .135), (.118, .180), (.060, .206), (.002, .212)], 0, 32, at=(0, -.040, .800), caps=False), m, "head")
        solid(T, "pack", lambda b: (b.box((0, .185, .37), (.34, .16, .46), 0, .05), b.box((0, .275, .44), (.24, .03, .20), 1, .02), *[b.rod((s * .10, .20, .59), (s * .10, .20, .66), .025, 1) for s in (-1, 1)], b.box((0, .272, .24), (.05, .03, .03), 2, .008), *[b.tube([(s * .15, .14, .56), (s * .135, .03, .625), (s * .125, -.10, .575), (s * .118, -.160, .46), (s * .135, -.10, .30), (s * .15, .12, .22)], .014, 1, 8, flat=1.) for s in (-1, 1)]), [plain("pack", srgb("#C9C5BA")), plain("strap", GREY), body_material("light", O.AMBER, .4)], "spine02")
    elif L == "builder":
        tr = trousers(srgb("#3A5058"), .019, .010); T.belt(tr, .078, .102); grey, vest = srgb("#C9CDC8"), srgb("#D8742A"); T.garment("tee", T.top(.20, .010, .03), .017 + .012 * C(.05, .2, T.along) * arm, cl("tee", [(-1, W)]), soften=12)
        stripes = lambda nt, col: (lambda f: f.on(grey, f.gt(f.p[2], .13), f.lt(f.p[2], .165), back=True).on(grey, f.gt(f.p[2], .23), f.lt(f.p[2], .265), back=True).on(grey, f.gt(f.ax, .078), f.lt(f.ax, .104), f.gt(f.p[2], .265), back=True).on((.02, .02, .02), f.lt(f.ax, .003)).col)(Front(nt, col))
        T.garment("vest", np.minimum(T.top(None, .020, .11), np.where(arm, -1, 1)), .031, cl("vest", [(-1, vest)], .7, extra=stripes), soften=14)
        solid(T, "tools", lambda b: (b.box((.158, -.02, .045), (.05, .11, .12), 0, .015), b.rod((.166, -.045, .02), (.166, -.045, .165), .008, 1), b.box((.166, -.045, .168), (.022, .07, .024), 2, .005), b.box((-.158, -.02, .05), (.05, .10, .10), 0, .015), b.box((-.166, -.01, .115), (.02, .035, .05), 3, .006)), [plain("leather", srgb("#5A3F28")), plain("handle", srgb("#A87B4C")), body_material("metal", srgb("#8E989B"), .3), plain("tape", O.AMBER)], "root")
    elif L == "pilot":
        tr = trousers(N); shirtcuff(); gold = [(.030, GOLD), (.038, N), (.050, GOLD), (.058, N), (.070, GOLD), (.078, N)]
        def front(nt, col):
            f = Front(nt, col).vee(.19, .175, tuple(c * 1.7 for c in N), W, BLACK); [f.dot(GOLD, s, q, .0075) for s in (-.028, .034) for q in (.155, .085, .015)]; return f.rect(GOLD, .052, .098, .352, .360).rect(GOLD, .068, .082, .344, .368).col
        jm = cl("jacket", [(-1, N), *gold], .75, extra=front); j = T.garment("jacket", T.top(cuff - .012, .02, .0), .021 + .010 * C(.05, .2, T.along) * arm, jm, band=sleeves(cuff - .012), soften=14); T.skirt(j, tr, .040, -.115, .006, cl("jacket", [(-1, N)], .75, extra=lambda nt, col: Front(nt, col).vee(.19, .175, N, W).col)); T.collar(.066, plain("collar", W), .612, h=.036)
        solid(T, "epaulettes", lambda b: [b.box((s * .150, -.018, .640), (.085, .050, .012), i, .004) if not k else b.box((s * (.150 + .020 * k - .030), -.018, .6475), (.007, .050, .004), 1) for s in (-1, 1) for k, i in ((0, 0), (1, 1), (2, 1), (3, 1))], [plain("ep", BLACK), body_material("gold", GOLD, .35)], lambda p: [["clavicle.L" if p[0] > 0 else "clavicle.R", 1]])
    elif L == "judge":
        tr = trousers(BLACK, .012, .004); black = srgb("#14171A"); front = lambda nt, col: (lambda f: f.on((.001, .001, .001), f.lt(f.ax, .002)).col)(Front(nt, col)); m = cl("robe", [(-1, black)], .85, extra=front); j = T.garment("robe", T.top(cuff - .03, .02, .0), .030 + .040 * C(T.ua * .6, cuff, T.along) * arm, m, soften=16); coat(T, j, tr, .120, -.66, m, .30, .026)
        T.collar(.068, plain("collar", W), .610, h=.040); solid(T, "bands", lambda b: [b.plate([(s * .004, -.170, .600), (s * .020, -.166, .600), (s * .042, -.186, .470), (s * .008, -.190, .470)], .004, 0) for s in (-1, 1)], plain("bands", W), "spine01")
    elif L == "chef":
        tr = trousers(srgb("#3A464A"), c=dict(extra=lambda nt, col: add(nt, "ShaderNodeTexChecker", {"Vector": add(nt, "ShaderNodeAttribute", attribute_name="rest").outputs["Vector"], "Scale": 60, "Color1": (*srgb("#3A464A"), 1), "Color2": (*srgb("#8A9698"), 1)}).outputs[0]))
        def front(nt, col): f = Front(nt, col); f.on((.30, .30, .29), f.gt(f.p[0], .050), f.lt(f.p[0], .0525)); [f.dot(O.DEEP, s, q, .0085) for s in (-.035, .035) for q in (.44, .36, .28, .20)]; return f.col
        T.garment("jacket", T.top(cuff - .03, .005, .0), .021 + .010 * C(.05, .2, T.along) * arm, cl("jacket", [(-1, O.TEAL), (.030, W)], .8, extra=front), band=sleeves(cuff - .03), soften=14); a = T.outline(tr, .0, .034)
        n = len(a); idx = [i for i in range(n) if a[i][1] < .00]; rows = [(z_, 1 + .10 * np.clip(-z_ / .4, 0, 1)) for z_ in np.linspace(.13, -.36, 18)]; ix = T.names.index
        v = [(a[i][0] * g, a[i][1] * g - (.030 if z_ > .06 else .030 * max(0, (z_ + .02) / .08)), z_) for z_, g in rows for i in idx]; q = len(idx); f = [(r * q + c, r * q + c + 1, (r + 1) * q + c + 1, (r + 1) * q + c) for r in range(len(rows) - 1) for c in range(q - 1)]; o = mesh_obj("apron", v, f, [plain("apron", O.TEAL)]); T.objs.append(o); cut(tr, lambda p: np.where(p[:, 1] < .005, -.28 - p[:, 2], 1))
        T.weights.append([[[ix("root"), 1 - (l := float(np.clip(-p[2] / .30, 0, .8)))], [ix("upperleg01.L"), l * (s := float(np.clip(.5 + p[0] / .10, 0, 1)))], [ix("upperleg01.R"), l * (1 - s)]] for p in v]); T.collar(.070, plain("scarf", CORAL), .606, h=.034); solid(T, "knot", lambda b: (b.ball((0, -.128, .588), (.018, .014, .016), 0, 10), b.plate([(-.004, -.138, .585), (.012, -.138, .585), (.030, -.165, .520), (.004, -.168, .525)], .005, 0), b.plate([(.004, -.138, .585), (-.012, -.138, .585), (-.030, -.165, .528), (-.004, -.168, .520)], .005, 0)), plain("scarf", CORAL), "spine01")
    elif L == "student":
        trousers(srgb("#2F4A66"), .016, .010); hood = lambda nt, col: (lambda f: f.on(tuple(c * .55 for c in CORAL), f.gt(f.p[2], .060), f.lt(f.p[2], .063), f.lt(f.ax, .085)).on(tuple(c * .55 for c in CORAL), f.gt(f.p[2], .063), f.lt(f.p[2], .150), f.gt(f.ax, .083), f.lt(f.ax, .086)).on(W, f.gt(f.ax, .028), f.lt(f.ax, .034), f.gt(f.p[2], .42)).col)(Front(nt, col))
        T.garment("hoodie", T.top(cuff - .01, .010, .0), .026 + .010 * C(.05, .2, T.along) * arm, cl("hoodie", [(-1, tuple(c * .8 for c in CORAL)), (.035, CORAL)], .9, extra=hood), band=sleeves(cuff - .01), soften=16); T.collar(.084, plain("hood", CORAL), .588, h=.046, tilt=.42)
        solid(T, "backpack", lambda b: (b.box((0, .195, .35), (.29, .17, .42), 0, .07), b.box((0, .285, .27), (.21, .06, .20), 1, .03), b.box((0, .318, .335), (.17, .006, .010), 2), b.tube([(-.03, .18, .56), (0, .18, .60), (.03, .18, .56)], .010, 1, 8), *[b.tube([(s * .10, .15, .54), (s * .108, .05, .632), (s * .108, -.07, .605), (s * .110, -.150, .50), (s * .118, -.158, .38), (s * .140, -.10, .25), (s * .15, .06, .20), (s * .13, .14, .19)], .016, 1, 8, flat=1.) for s in (-1, 1)]), [plain("pack", O.TEAL), plain("strap", O.DEEP), plain("zip", W)], "spine02")
    elif L in ("boxer", "swimmer"):
        if L == "boxer":
            T.garment("socks", np.where(arm, -1, T.anklez + .10 - z), .006, cl("socks", [(-1, BLACK)]), soften=2); T.garment("shorts", T.bottom(.125, T.hipz - low * .62), .016 + .012 * C(.0, .06, z) + .030 * C(T.hipz, T.hipz - low * .6, z), cl("shorts", [(-1, W), (14, O.TEAL)], .45, extra=lambda nt, col: (lambda f: f.on(O.AMBER, f.gt(f.p[2], .075), back=True).col)(Front(nt, col))), band=np.where(z < T.hipz + .1, ang, 90), soften=16)
            for S, s in (("L", 1), ("R", -1)):
                w_, k_ = T.h("wrist." + S), T.h("finger3-1." + S); d = (k_ - w_) / np.linalg.norm(k_ - w_); solid(T, "glove" + S, lambda b: (b.tube([w_ - d * .055, w_ - d * .03, w_ + d * .01], [.041, .044, .046], 1, 16), b.tube([w_ + d * .005, w_ + d * .03, w_ + d * .07, w_ + d * .12, w_ + d * .16, w_ + d * .185], [.046, .056, .066, .070, .058, .020], 0, 18), b.tube([w_ + d * .03 + np.array([0, -.040, .030]), w_ + d * .08 + np.array([-s * .012, -.056, .034]), w_ + d * .125 + np.array([-s * .014, -.050, .020])], [.018, .025, .014], 0, 12)), [body_material("glove", srgb("#C2553B"), .3), body_material("cuff", W, .5)], "wrist." + S)
        else: T.garment("jammers", T.bottom(.085, T.hipz - low * .60), .006, cl("jammers", [(-1, O.TEAL), (12, O.DEEP)], .4), band=np.where(z < T.hipz + .1, ang, 90), soften=4)
    elif L == "winter":
        puff = lambda t, step=.075: .010 * np.abs(np.sin(t / step * np.pi)); trousers(srgb("#26363B"), .024, .012); rib = lambda nt, col: (lambda f: f.on(tuple(c * .4 for c in O.TEAL), f.lt(f.ax, .003)).col)(Front(nt, col))
        T.garment("jacket", T.top(cuff - .015, -.035, .0), .032 + np.where(arm, puff(T.along), puff(z)) + .006 * C(.05, .2, T.along) * arm, cl("jacket", [(-1, O.DEEP), (.03, O.TEAL)], .45, extra=rib), band=sleeves(cuff - .015), soften=10); gloves(T, O.DEEP, .035, .012); T.collar(.082, plain("scarf", O.AMBER), .592, h=.052, tilt=.20)
    elif L == "racer":
        side = lambda nt, col: (lambda f: f.on(W, f.gt(f.p[2], .315), f.lt(f.p[2], .355), back=True).on((.01, .012, .014), f.lt(f.ax, .0022)).rect(O.AMBER, -.105, -.055, .275, .300).col)(Front(nt, col)); T.garment("trousers", T.bottom(.13, T.anklez - .01), .015 + .006 * C(T.kneez, T.anklez, z), cl("trousers", [(-1, W), (12, O.TEAL)], .6), band=np.where(z < T.hipz + .1, ang, 90), soften=14)
        T.garment("overall", T.top(cuff - .012, .02, .0), .019 + .008 * C(.05, .2, T.along) * arm, cl("overall", [(-1, W), (.05, O.TEAL)], .6, extra=side), band=sleeves(cuff - .012), soften=14); gloves(T, BLACK, .035, .006); T.collar(.068, plain("collar", W), .608, h=.034); T.belt(T.objs[0], .072, .100)
    else: raise ValueError("unknown outfit " + L)
