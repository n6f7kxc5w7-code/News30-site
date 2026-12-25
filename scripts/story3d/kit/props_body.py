"""Organs, bones, muscles and cells: smooth, soft, stylised. Never gore."""
from .core import *
from .core import _coord, _noise

def _glow(nt, col, k, strength):
    """Adds a light rim to whatever the material already is."""
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); f = math_(nt, "POWER", add(nt, "ShaderNodeLayerWeight", {"Blend": .4}).outputs["Facing"], k); e = add(nt, "ShaderNodeEmission", {0: (*srgb(col), 1), 1: mul(nt, f, strength)}); s = out.inputs[0].links[0].from_socket; nt.links.new(add(nt, "ShaderNodeAddShader", {0: s, 1: e.outputs[0]}).outputs[0], out.inputs[0])
def tissue(name, a, b, scale=2.2, rim="#FFB59A", glow=.5, rough=.38, dist=.03, vein=None):
    def f(nt):
        P = _coord(nt); n = _noise(nt, P, scale, 5); m = _noise(nt, P, scale * 6, 4); col = mixc(nt, stretch(nt, n, .3, .7), srgb(a), srgb(b))
        if vein: v = _noise(nt, add(nt, "ShaderNodeMapping", {0: P, "Location": (3.1, 1.7, 5.2)}).outputs[0], scale * 1.3, 4); r = math_(nt, "SUBTRACT", 1, stretch(nt, math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", v, .5)), .0, .022)); col = mixc(nt, mul(nt, r, .55), col, srgb(vein))
        lit(nt, col, rough, bump=math_(nt, "ADD", n, mul(nt, m, .3)), dist=dist, power=.7, spec=.45); _glow(nt, rim, 2.2, glow)
    return custom(name, f)
def film(name, col, strength=.9, core=.06, k=2.2, tint=.96):
    """A see-through skin: bright at the edge, clear in the middle, no noise."""
    def f(nt): e = add(nt, "ShaderNodeEmission", {0: (*srgb(col), 1), 1: math_(nt, "ADD", core, mul(nt, math_(nt, "POWER", add(nt, "ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"], k), strength))}); add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeAddShader", {0: add(nt, "ShaderNodeBsdfTransparent", {0: (tint, tint, tint, 1)}).outputs[0], 1: e.outputs[0]}).outputs[0]})
    return custom(name, f)
RED = lambda: tissue("tissue red", "#B4483F", "#D9705F", vein="#8E3A3C"); SOFT = lambda: tissue("tissue soft", "#C9776B", "#E2A08E", vein="#A65452"); PINK = lambda: tissue("tissue pink", "#C98484", "#E3AEA4", vein="#A9646A"); BLUE = lambda: tissue("tissue blue", "#3E6E8E", "#5E93AC", rim="#BFE2F2", glow=.35); CORAL = lambda: tissue("tissue coral", "#D4694E", "#EE9475", glow=.8); BRAINY = lambda: tissue("tissue brain", "#CE8F88", "#E8BBAE", 5., dist=.02); LIVER = lambda: tissue("tissue liver", "#6E2A26", "#8A3A30", glow=.18); BONE = lambda: tissue("tissue bone", "#D9CDB4", "#EFE6D2", 6., rim="#FFF6E0", glow=.25, rough=.6, dist=.01); AMBER = lambda: tissue("tissue amber", "#C98A2E", "#F0B75A", 4., rim="#FFE0A0", glow=.5)
def spl(pts, n=8): 
    P = np.array(pts, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(Q) - 2):
        for t in np.linspace(0, 1, n, endpoint=i == len(Q) - 3): a, b, c, d = Q[i - 1:i + 3]; out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out

@prop("heart", "organ")
def f(b):
    """About 1 high, its middle at z = 0, front to -Y."""
    with b.at(ry=-16, rz=8):
        b.ball((0, 0, 0), (.36, .31, .47), RED(), 56, shape=lambda d: 1 - .26 * max(0, -d[2]) ** 1.5 + .05 * max(0, d[2]) - .05 * math.exp(-((d[0] - .25 * d[2]) / .10) ** 2) * (d[1] < .3)); b.ball((-.20, .02, .30), (.20, .18, .19), SOFT(), 32); b.ball((.18, .08, .32), (.18, .17, .16), SOFT(), 32)
        for p, r in (([(.02, -.31, .30), (.05, -.335, .10), (.02, -.31, -.14), (.07, -.22, -.33)], .016), ([(.05, -.335, .10), (.18, -.27, -.02), (.25, -.17, -.16)], .012), ([(-.10, -.29, .26), (-.20, -.24, .05), (-.17, -.19, -.16)], .013), ([(.02, -.32, -.02), (-.08, -.28, -.14)], .010)): b.tube(spl(p, 6), r, CORAL(), 8)
    b.tube(spl([(.02, -.04, .34), (0, -.04, .58), (.10, .02, .74), (.26, .10, .66), (.28, .14, .40), (.24, .16, .10)]), .105, RED(), 24); [b.tube(spl([(x, .0 + .05 * i, .70), (x - .02, .01 + .05 * i, .84), (x - .05 + .06 * i, .01 + .05 * i, 1.0)], 5), .038, RED(), 14) for i, x in enumerate((.03, .11, .19))]
    b.tube(spl([(-.02, -.20, .34), (.04, -.20, .54), (.20, -.08, .62), (.42, .02, .60)]), .090, BLUE(), 20); b.tube(spl([(.10, -.12, .60), (-.12, .02, .60), (-.42, .04, .56)]), .075, BLUE(), 18); b.tube(spl([(-.26, .06, .92), (-.27, .05, .60), (-.24, .04, .34)]), .085, BLUE(), 20); b.tube(spl([(-.22, .10, -.05), (-.24, .14, -.34), (-.24, .14, -.55)]), .080, BLUE(), 20)
@prop("lung", "organ")
def f(b, side=1, glass=False):
    """One lung, 1 high; side: -1 or 1. glass: see-through."""
    b.ball((0, 0, 0), (.25, .30, .52), film("lung film", "#F0A79A", .75, .03) if glass else PINK(), 56, shape=lambda d: 1 - .26 * max(0, d[2]) ** 2 - .20 * max(0, -side * d[0]) * (1 - .3 * d[2]) + .02 * math.sin(9 * d[0] + 4 * d[2]) * (not glass) - (0 if glass else .05 * math.exp(-((d[2] + .5 * d[1] + .12) / .05) ** 2)))
def _tree(b, p, d, L, r, n, rng, m):
    q = p + d * L; b.tube(spl([tuple(p), tuple(p + d * L * .5 + rng.normal(0, L * .05, 3)), tuple(q)], 4), [r, r * .92, r * .9, r * .86, r * .84, r * .82, r * .80, r * .78][:len(spl([(0, 0, 0), (1, 0, 0), (2, 0, 0)], 4))], m, 12 if r > .02 else 8)
    if n == 0: b.ball(tuple(q), r * 2.1, CORAL(), 10); return
    ax = np.cross(d, rng.normal(size=3)); ax /= np.linalg.norm(ax)
    for s in (-1, 1): a = math.radians(rng.uniform(26, 44)) * s; e = d * math.cos(a) + np.cross(ax, d) * math.sin(a); e /= np.linalg.norm(e); _tree(b, q, e, L * rng.uniform(.68, .82), r * .74, n - 1, rng, m)
@prop("windpipe", "organ")
def f(b, n=6):
    """The windpipe and its branches, for two lungs at x = ±.33."""
    m = SOFT(); b.tube([(0, 0, z) for z in np.linspace(.30, 1.0, 12)], .062, m, 24); [b.lathe([(.060, z), (.074, z + .012), (.060, z + .030)], BONE(), 24, caps=False) for z in np.arange(.32, .98, .050)]; r = np.random.default_rng(4)
    for s in (-1, 1): b.tube(spl([(0, 0, .32), (s * .08, 0, .23), (s * .17, .0, .15)], 6), .046, m, 18); [_tree(b, V(s * .17, 0, .15), V(*d) / np.linalg.norm(d), .17, .034, n - 1, r, m) for d in ((s * .55, -.2, .65), (s * .75, .15, -.35), (s * .15, .0, -1))]
@prop("air sacs", "organ")
def f(b, n=26, m=None, seed=1):
    """A bunch of alveoli on their little pipe, 1 high, standing."""
    r = np.random.default_rng(seed); b.tube(spl([(0, 0, 0), (.03, 0, .18), (0, 0, .42)], 6), .05, SOFT(), 14)
    for i in range(n): u = (i + .5) / n; a, c = i * 2.4, 1 - 2 * u; q = V(math.cos(a) * math.sqrt(1 - c * c), math.sin(a) * math.sqrt(1 - c * c), c); b.ball(tuple(q * [.26, .26, .27] + [0, 0, .66]), r.uniform(.105, .145), m or PINK(), 18)
    for s in (0, 1): b.tube([(.40 * math.cos(t + s * 3.1), .40 * math.sin(t + s * 3.1), .44 + .13 * t / 1.6 + .02 * math.sin(5 * t)) for t in np.linspace(0, 5, 34)], .016, (RED(), BLUE())[s], 8)
@prop("brain", "organ")
def f(b):
    """About 1.3 long along Y, front to -Y, its middle at z = 0."""
    g = lambda q: math.exp(-(math.sin(q) / .30) ** 2)
    def folds(s): return lambda d: 1.04 - .075 * g(6.5 * d[1] + 2.4 * math.sin(4.5 * d[2] + s) + 1.2 * math.sin(4 * d[0])) - .055 * g(6 * d[2] + 2.2 * math.sin(5 * d[1] + 1)) - .12 * max(0, -d[2]) ** 2
    for s in (-1, 1): b.ball((s * .235, 0, .06), (.27, .64, .44), BRAINY(), 96, shape=folds(s))
    b.ball((0, .42, -.30), (.32, .24, .20), SOFT(), 56, shape=lambda d: 1 + .04 * math.sin(40 * d[2])); b.tube(spl([(0, .16, -.20), (0, .22, -.46), (0, .30, -.80)]), [.13 - .004 * i for i in range(len(spl([(0, 0, 0)] * 3)))], SOFT(), 24)
@prop("stomach", "organ")
def f(b): P = spl([(-.10, 0, .64), (-.10, 0, .44), (.03, 0, .30), (.20, -.02, .10), (.17, -.04, -.12), (-.02, -.04, -.25), (-.26, -.02, -.24), (-.46, .02, -.16)], 8); n = len(P); b.tube(P, [.05 if i < 7 else .05 + .165 * math.sin(math.pi * min(1, ((i - 7) / (n - 8)) ** .85)) ** .75 for i in range(n)], CORAL(), 40)
@prop("liver", "organ")
def f(b): b.ball((0, 0, 0), (.62, .36, .32), LIVER(), 56, shape=lambda d: 1 - .42 * max(0, d[0]) * (1 - .4 * d[2]) + .08 * max(0, -d[0]) * max(0, d[2])); b.ball((.02, -.26, -.20), (.07, .10, .13), "green", 20)
@prop("kidney", "organ")
def f(b, side=1): s = side; b.ball((0, 0, 0), (.24, .20, .42), LIVER(), 40, shape=lambda d: 1 - .34 * max(0, -s * d[0]) ** 2 * (1 - abs(d[2]))); [b.tube(spl([(-s * .12, 0, z), (-s * .30, 0, z - .02), (-s * .42, 0, z - e)], 6), .035, m, 14) for z, e, m in ((.06, -.04, RED()), (-.03, .02, BLUE()), (-.10, .5, AMBER()))]
@prop("gut", "organ")
def f(b):
    p = []; [p.extend([((-1) ** i * .30, 0, .30 - .10 * i), ((-1) ** i * .12, -.10, .27 - .10 * i), (-(-1) ** i * .12, -.10, .235 - .10 * i)]) for i in range(7)]; b.tube(spl(p, 6), .055, PINK(), 18); q = spl([(-.44, .05, -.42), (-.47, .02, -.05), (-.44, 0, .36), (-.15, -.05, .43), (.15, -.05, .43), (.44, 0, .36), (.47, .02, -.05), (.42, .05, -.42), (.12, .05, -.50)], 9); b.tube(q, [.085 + .014 * math.sin(i * 1.7) for i in range(len(q))], CORAL(), 22)

# ── bones and muscles ──
@prop("bone", "bone")
def f(b, L=1.): b.tube([(0, 0, z * L) for z in (.06, .12, .2, .35, .5, .65, .8, .88, .94)], [q * L for q in (.075, .058, .042, .034, .032, .034, .042, .058, .075)], BONE(), 24); [b.ball((s * .055 * L, 0, z * L), (.065 * L, .075 * L, .07 * L), BONE(), 22) for s in (-1, 1) for z in (.05, .95)]
@prop("spine piece", "bone")
def f(b, n=7):
    for i in range(n): z = .16 * i + .08; b.lathe([(.115, z - .055), (.10, z), (.115, z + .055), (0, z + .055)], BONE(), 28); b.lathe([(0, z - .055), (.115, z - .055)], BONE(), 28); b.lathe([(.108, z + .055), (.120, z + .08), (.108, z + .105)], BLUE(), 28, caps=False); b.tube([(0, .10, z), (0, .22, z - .02), (0, .30, z - .06)], [.05, .035, .02], BONE(), 12); [b.tube([(s * .08, .08, z), (s * .20, .14, z)], [.035, .022], BONE(), 12) for s in (-1, 1)]
    b.tube([(0, .145, z) for z in np.linspace(-.02, .16 * n + .05, 8)], .028, AMBER(), 14)
@prop("rib cage", "bone")
def f(b):
    [b.ball((0, .16 + .03 * math.sin(i * .4), .08 + i * .075), (.045, .05, .032), BONE(), 16) for i in range(14)]; b.box((0, -.20, .66), (.07, .025, .50), BONE(), .012)
    for i in range(10):
        z = 1.02 - .078 * i; w = (.17, .24, .29, .32, .34, .345, .34, .33, .31, .27)[i]
        for s in (-1, 1): b.tube(spl([(s * .03, .16, z), (s * w * .8, .15, z - .01), (s * w, -.02, z - .06), (s * w * .66, -.17, z - .12), (s * .04, -.20, max(.44, z - .12))][:5 if i < 7 else 4], 7), .017, BONE(), 10)
@prop("skull", "bone")
def f(b):
    """Round and friendly, like a museum model. Front to -Y."""
    m = BONE(); b.ball((0, .03, .16), (.155, .20, .17), m, 48, shape=lambda d: 1 - .10 * max(0, -d[1]) * max(0, -d[2])); b.box((0, -.08, .02), (.17, .17, .13), m, .05); b.box((0, -.085, -.075), (.15, .15, .06), m, .03); [b.ball((s * .062, -.150, .115), (.042, .034, .040), "black", 20) for s in (-1, 1)]; b.plate([(-.018, -.168, .035), (.018, -.168, .035), (0, -.172, .075)], .02, "black"); b.box((0, -.168, -.034), (.11, .012, .038), "white", .006); [b.box((x, -.175, -.034), (.003, .006, .04), "dark") for x in np.linspace(-.044, .044, 7)]
@prop("knee joint", "bone")
def f(b): m = BONE(); b.tube([(0, 0, .56), (0, 0, .75), (0, 0, 1.1)], [.10, .062, .058], m, 24); [b.ball((s * .062, 0, .52), (.075, .095, .08), m, 28) for s in (-1, 1)]; b.tube([(0, 0, 0), (0, 0, .30), (0, 0, .40)], [.055, .062, .115], m, 24); b.lathe([(.12, .395), (.125, .415), (.12, .435), (0, .435)], BLUE(), 28); b.ball((0, -.135, .52), (.05, .025, .06), m, 24); b.tube(spl([(0, -.10, .72), (0, -.155, .56), (0, -.155, .46), (0, -.07, .30)], 6), .022, AMBER(), 12); [b.tube(spl([(s * .13, 0, .56), (s * .145, 0, .44), (s * .08, 0, .26)], 6), .016, AMBER(), 10) for s in (-1, 1)]; b.tube([(-.03, -.03, .43), (.03, .04, .50)], .018, CORAL(), 10)
@prop("muscle", "muscle")
def f(b, L=1., thick=.13):
    """A muscle between two tendons, standing; scale z to stretch it."""
    Z = np.linspace(0, 1, 21); R = [L * (.018 + thick * math.sin(math.pi * min(1, max(0, (z - .16) / .68))) ** 1.4) for z in Z]; b.tube([(0, 0, z * L) for z in Z], [max(.016 * L, r * .92) for r in R], RED(), 28)
    for j in range(16): a = j * math.pi / 8; b.tube([(math.cos(a) * r * .90, math.sin(a) * r * .90, z * L) for z, r in zip(Z, R)], [max(.004, r * .20) for r in R], (RED(), CORAL())[j % 2], 8)
    [b.tube([(0, 0, p * L), (0, 0, q * L)], .022 * L, "cream", 12) for p, q in ((0, .19), (.81, 1))]
@prop("tooth", "bone")
def f(b): b.ball((0, 0, .60), (.27, .24, .32), "#F4EFE2:.15", 32, shape=lambda d: 1 + .10 * max(0, d[2]) * abs(math.sin(2 * math.atan2(d[1], d[0]))) - .06 * max(0, d[2])); [b.tube(spl([(s * .12, 0, .45), (s * .15, 0, .22), (s * .11, 0, .0)], 5), [.12, .12, .115, .11, .10, .085, .07, .055, .04, .025][:len(spl([(0, 0, 0)] * 3, 5))], BONE(), 18) for s in (-1, 1)]
@prop("eye", "organ")
def f(b):
    """Radius .5, looks to -Y."""
    b.ball((0, 0, 0), .5, "#F1EEE6:.08", 40)
    with b.at(rx=90): b.lathe([(.27, .424), (.22, .458), (.10, .492)], "teal", 40, caps=False); b.lathe([(.11, .491), (0, .503)], "black", 32, caps=False); b.lathe([(.29, .41), (.22, .50), (.10, .55), (0, .56)], "glass", 32, caps=False)
    b.tube(spl([(0, .45, 0), (.02, .75, -.02), (.10, 1.1, -.04)], 6), .09, AMBER(), 16)

# ── cells ──
@prop("red cell", "cell")
def f(b): b.lathe([(0, -.10), (.34, -.13), (.68, -.27), (.93, -.20), (1.02, 0), (.93, .20), (.68, .27), (.34, .13), (0, .10)], tissue("red cell", "#B8392F", "#D65345", 1.2, rim="#FF9C84", glow=.55, rough=.3), 28, caps=False)
@prop("white cell", "cell")
def f(b): r = np.random.default_rng(2); D = r.normal(size=(38, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; b.ball((0, 0, 0), 1., tissue("white cell", "#D8D2C4", "#F3EEE2", 2., rim="#FFFFFF", glow=.35), 64, shape=lambda d: .92 + .16 * float(np.exp(-(1 - D @ d) * 26).max()))
@prop("platelet", "cell")
def f(b): b.ball((0, 0, 0), (.5, .5, .2), AMBER(), 20, shape=lambda d: 1 + .22 * math.sin(5 * math.atan2(d[1], d[0])))
@prop("virus", "cell")
def f(b, m="purple", n=34):
    """Any virus: a ball with knobs. 1 across the ball's radius."""
    M = tissue("virus " + m, PAL[m][0], "#8B78AE" if m == "purple" else PAL[m][0], 3., rim="#E3C6FF", glow=.6); b.ball((0, 0, 0), .78, M, 32, shape=lambda d: 1 + .03 * math.sin(12 * d[0]) * math.sin(12 * d[2]))
    for i in range(n): c = 1 - 2 * (i + .5) / n; a = i * 2.4; d = V(math.cos(a) * math.sqrt(1 - c * c), math.sin(a) * math.sqrt(1 - c * c), c); b.rod(tuple(d * .74), tuple(d * 1.02), .035, M, seg=6); b.ball(tuple(d * 1.05), .10, CORAL(), 10)
@prop("bacterium", "cell")
def f(b, m="green"): M = tissue("bacterium " + m, "#3F8A67", "#6CBF93", 3., rim="#C8FFE0", glow=.5); b.tube([(0, y, 0) for y in (-1.0, -.96, -.85, -.6, 0, .6, .85, .96, 1.0)], [.02, .16, .30, .38, .39, .38, .30, .16, .02], M, 24); [b.tube([(.05 * i + .08 * math.sin(4 * q + i), 1.0 + .9 * q, .08 * math.cos(4 * q + i)) for q in np.linspace(0, 1, 14)], .02, M, 6) for i in (-1, 0, 1)]; r = np.random.default_rng(1); [b.tube([tuple(p), tuple(p * [1.35, 1, 1.35])], .012, M, 5) for p in (V(.38 * math.cos(a), y, .38 * math.sin(a)) for a, y in zip(r.uniform(0, 6.3, 34), r.uniform(-.7, .7, 34)))]
@prop("antibody", "cell")
def f(b, m="amber"): [b.tube(spl(p, 5), .10, m, 12) for p in ([(0, 0, 0), (0, 0, .5), (0, 0, .62)], [(0, 0, .55), (.22, 0, .82), (.48, 0, 1.12)], [(0, 0, .55), (-.22, 0, .82), (-.48, 0, 1.12)])]; [b.ball((s * .52, 0, 1.18), .14, "teal", 14) for s in (-1, 1)]
@prop("mitochondrion", "cell")
def f(b): b.tube([(0, y, 0) for y in (-1.0, -.95, -.8, -.5, 0, .5, .8, .95, 1.0)], [.02, .20, .36, .44, .46, .44, .36, .20, .02], CORAL(), 24); b.tube([(.30 * math.sin(3.0 * i), -.75 + .1 * i, .40 - .12 * abs(math.sin(3.0 * i))) for i in range(16)], .055, AMBER(), 8)
@prop("body cell", "cell")
def f(b, col="#7FD6D0", seed=1):
    """See-through, with its parts inside. Radius 1."""
    r = np.random.default_rng(seed); b.ball((0, 0, 0), 1., film("cell film " + col, col, .85, .035), 48, shape=lambda d: 1 + .03 * math.sin(3 * d[0] + seed) * math.sin(4 * d[2])); b.ball((.10, .05, .0), .36, tissue("nucleus", "#5D4A78", "#8E78B0", 3., rim="#D9C6FF", glow=.6), 32); b.ball((.02, -.18, .12), .12, "coral", 14)
    for i in range(12):
        d = r.normal(size=3); d /= np.linalg.norm(d); p = d * r.uniform(.58, .80)
        with b.at(*p, rx=r.uniform(0, 180), rz=r.uniform(0, 180)): b.tube([(0, y, 0) for y in (-.13, -.12, -.06, .06, .12, .13)], [.01, .035, .055, .055, .035, .01], CORAL() if i % 2 else AMBER(), 10)
    [b.ball(tuple(d / np.linalg.norm(d) * r.uniform(.5, .88)), r.uniform(.02, .045), ("teal", "amber", "cream")[i % 3], 8) for i, d in enumerate(r.normal(size=(40, 3)))]
@prop("neuron", "cell")
def f(b, seed=1, m=None, L=4.):
    """A nerve cell; its long arm runs L along +Y."""
    r = np.random.default_rng(seed); M = m or tissue("neuron", "#4C86A0", "#7FB9CB", 3., rim="#CFF2FF", glow=.7); b.ball((0, 0, 0), .30, M, 32, shape=lambda d: 1 + .14 * math.sin(4 * d[0] + seed) * math.sin(4 * d[2] + 1)); b.ball((0, -.05, .05), .13, "glow:amber:3", 14)
    def arm(p, d, l, q, n):
        e = p + d * l; mid = p + d * l * .5 + r.normal(0, l * .10, 3); P = spl([tuple(p), tuple(mid), tuple(e)], 5); b.tube(P, [q * (1 - .42 * i / (len(P) - 1)) for i in range(len(P))], M, 9)
        if n: [arm(e, (lambda v: v / np.linalg.norm(v))(d + r.normal(0, .55, 3)), l * .72, q * .58, n - 1) for _ in (0, 1)]
        else: b.ball(tuple(e), q * .9, CORAL(), 8)
    for i in range(7): c = 1 - 2 * (i + .5) / 7; a = i * 2.4 + seed; d = V(math.cos(a) * math.sqrt(1 - c * c), -abs(math.sin(a)) * math.sqrt(1 - c * c) * .8, c); d /= np.linalg.norm(d); arm(d * .22, d, .55, .085, 2)
    P = spl([(0, .2, 0), (.12, L * .33, .10), (-.10, L * .66, -.05), (0, L, .08)], 12); b.tube(P, .05, M, 10); [b.tube([P[i], P[i + 1], P[i + 2], P[i + 3]], [.07, .125, .125, .07], "cream", 14) for i in range(4, len(P) - 4, 5)]; [arm(V(*P[-1]), (lambda v: v / np.linalg.norm(v))(V(r.uniform(-.8, .8), 1, r.uniform(-.8, .8))), .34, .045, 1) for _ in range(4)]
@prop("ground vessel", "organ")
def f(b, pts=((0, 0, 0), (0, 4, 0)), r=.12, blue=False): b.tube(spl(pts, 7), r, BLUE() if blue else RED(), 14)
@prop("operation sheet", "medical")
def f(b, m="teal"): b.loft([(-.62, .02, .28, .13), (-.40, .03, .30, .15), (-.10, .02, .30, .14), (.35, 0, .28, .13), (.80, 0, .26, .12), (1.10, .01, .24, .14), (1.18, 0, .20, .06)], m, 28, pow_=3.); b.box((0, .25, -.20), (.66, 1.75, .28), m, .04)
