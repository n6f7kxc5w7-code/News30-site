"""What background people do. Every act is made fresh from a seed: other timing,
other size of gesture, other pauses, so no two people ever move together."""
import numpy as np, bpy
from rig import *
import actor, build
def base_stand(r, w=.12): q = r.uniform(-.02, .02); return dict(pel=(q, 0, .90), rp=(r.uniform(-8, 8), 2, r.uniform(-2.5, 2.5), 0), rc=(r.uniform(-6, 6), 2, r.uniform(-2, 2)), fL=(w, r.uniform(-.06, .06), 0, r.uniform(6, 20), 0, 0), fR=(-w, r.uniform(-.06, .06), 0, -r.uniform(6, 20), 0, 0), aL=(4, 8, 20, 16), aR=(4, 8, 20, 16))
def times(r, dur, gap): t, o = -.8 - r.uniform(0, gap), []; 
def beats(r, dur, a, b):
    t, o = -.8 - r.uniform(0, b), []
    while t < dur + 1: o.append(t); t += r.uniform(a, b)
    return o
def cheer(p, r, dur, k=1.):
    """Jumps with both arms up, fists or open hands."""
    fist = r.random() < .6; c = (45, 75, 78, 80, 82, 0) if fist else (6, 8, 8, 10, 12, 10); p.key(-1, cL=c, cR=c); side = r.uniform(-8, 8)
    for t in beats(r, dur, .42, .62):
        h = r.uniform(.06, .22) * k; p.key(t, pel=(0, 0, .84), rp=(side, 9, 0, 0), aL=(128, 22, 10, 62), aR=(124, 20, 10, 68), fL=(.12, 0, 0, 10, 0, 0), fR=(-.12, 0, 0, -10, 0, 0), rh=(0, -14, 0)).key(t + .12, pel=(0, 0, .95), fL=(.12, 0, 0, 10, 24, 0), fR=(-.12, 0, 0, -10, 24, 0)).key(t + .24, pel=(0, -.02, .94 + h), rp=(side, 0, 0, 0), aL=(164 + r.uniform(-8, 8), 26, 10, 14), aR=(160 + r.uniform(-8, 8), 24, 10, 18), fL=(.12, .02, h * .85, 10, 34, 0), fR=(-.12, .02, h * .8, -10, 34, 0), rh=(0, -22, 0)).key(t + .37, pel=(0, 0, .91), fL=(.12, 0, 0, 10, 4, 0), fR=(-.12, 0, 0, -10, 4, 0))
def clap(p, r, dur):
    f = r.uniform(1.9, 2.9); hz = r.uniform(1.25, 1.62); ph = r.uniform(0, 6.3); y = -r.uniform(.30, .42); p.key(-1, cL=(8, 10, 11, 12, 13, -2), cR=(8, 10, 11, 12, 13, -2), rc=(0, 6, 0), pL=(0, -.5, .85, -1, 0, 0, 1), pR=(0, -.5, .85, 1, 0, 0, 1), eL=(35,), eR=(35,), sL=(3, 5), sR=(3, 5))
    def go(t, o):
        q = .5 + .5 * np.cos(2 * np.pi * f * t + ph); q = q ** .8; b = .012 * np.sin(2 * np.pi * f * t + ph + 1); x = o["pel"][:, 0]; one = 0 * t + 1
        o["hL"] = np.stack([x + .035 + .13 * q, 0 * t + y, hz + b, one], 1); o["hR"] = np.stack([x - .035 - .10 * q, 0 * t + y - .02, hz - b, one], 1); o["pel"][:, 2] += .008 * np.sin(2 * np.pi * f * t + ph)
    p.fn(go)
def phone(p, r, dur): z = r.uniform(1.5, 1.72); p.key(-1, hR=(-.08, -.44, z, 1), pR=(-.2, -.1, 1, 0, -1, .1, 1), cR=(30, 34, 36, 38, 40, 0), look=(-.08, -.6, z + .03, .9), eR=(30,), aL=(20, 10, 40, 80)); s = r.uniform(0, 9); p.fn(lambda t, o: o["hR"].__setitem__((slice(None), 0), o["hR"][:, 0] + .10 * np.sin(1.5 * t + s)))
def shock(p, r, dur): p.key(-1, hL=(.115, -.10, 1.66, 1), hR=(-.115, -.10, 1.66, 1), eL=(85,), eR=(85,), pL=(-.4, .2, .9, -1, 0, -.2, .9), pR=(.4, .2, .9, 1, 0, -.2, .9), cL=(10, 24, 26, 28, 30, 2), cR=(10, 24, 26, 28, 30, 2), rc=(0, 5, 0), rh=(0, 4, 0)); [p.key(t, rp=(r.uniform(-14, 14), r.uniform(0, 7), 0, 0)) for t in beats(r, dur, .5, 1.1)]
def point(p, r, dur): e = r.uniform(-.25, .45); p.key(-1, hR=(-.32, -.62, 1.42 + e, 1), pR=(-.18, -1, e, 0, 0, -1, 1), cR=(38, 4, 66, 74, 80, 0), look=(-.8, -6, 1.6 + 6 * e, .9), eR=(40,), aL=(6, 12, 30, 40)); [p.key(t, rc=(r.uniform(-4, 14), 3, 0), sR=(r.uniform(0, 8), 6)) for t in beats(r, dur, .3, .7)]
def shout(p, r, dur): z = r.uniform(-.02, .02); p.key(-1, hL=(.095, -.235, 1.415 + z, 1), hR=(-.095, -.235, 1.415 + z, 1), eL=(42,), eR=(42,), pL=(-.25, .10, 1, -1, .35, 0, 1), pR=(.25, .10, 1, 1, .35, 0, 1), cL=(12, 14, 14, 15, 16, -2), cR=(12, 14, 14, 15, 16, -2)); [p.key(t, rc=(0, r.uniform(2, 16), r.uniform(-4, 4)), rh=(0, r.uniform(-14, 2), 0)) for t in beats(r, dur, .4, .8)]
# Arms crossed: elbows out beside the ribs, forearms in front of the clothes (not through them), hands on the upper arms.
CROSS = dict(hL=(.015, -.262, 1.20, 1), hR=(-.02, -.300, 1.145, 1), eL=(66,), eR=(66,), pL=(-1, .22, .16, .1, 1, 0, 1), pR=(1, .30, .22, -.1, 1, 0, 1), cL=(16, 14, 16, 18, 20, 4), cR=(30, 18, 20, 22, 24, 4), sL=(0, 8), sR=(0, 8))
def crossed(p, r, dur): p.key(-1, **CROSS); [p.key(t, rh=(r.uniform(-22, 22), r.uniform(-6, 10), r.uniform(-4, 4)), pel=(r.uniform(-.03, .03), 0, .90)) for t in beats(r, dur, .8, 1.8)]
def hips(p, r, dur): p.key(-1, hL=(.19, -.03, 1.0, 1), hR=(-.19, -.03, 1.0, 1), eL=(95,), eR=(95,), pL=(-.7, -.6, -.4, -.7, .7, 0, 1), pR=(.7, -.6, -.4, .7, .7, 0, 1)); [p.key(t, rh=(r.uniform(-24, 24), r.uniform(-4, 10), 0), pel=(r.uniform(-.03, .03), 0, .90)) for t in beats(r, dur, .8, 1.8)]
def talk(p, r, dur):
    p.key(-1, rh=(r.choice([-1, 1]) * r.uniform(15, 35), 2, 0))
    for t in beats(r, dur, .22, .5): S = r.choice(["L", "R"]); p.key(t, **{"a" + S: (r.uniform(14, 58), r.uniform(8, 26), r.uniform(0, 46), r.uniform(60, 105)), "w" + S: (r.uniform(-14, 22), 0, r.uniform(-30, 30)), "c" + S: (r.uniform(6, 26), *([r.uniform(6, 34)] * 4), r.uniform(1, 9))}, rh=(r.uniform(-4, 26), r.uniform(-7, 9), r.uniform(-5, 5)))
def kneel(p, r, dur):          # a photographer, camera at the eye
    p.key(-1, pel=(0, .10, .47), rp=(6, 6, 0, 0), rc=(0, 12, 0), fL=(.14, -.30, 0, 4, 0, 0), fR=(-.12, .46, 0, 0, 52, 0), kR=(6, .3), hR=(-.055, -.27, 1.08, 1), hL=(.05, -.36, 1.05, 1), pR=(.3, -.6, .8, 1, 0, .3, 1), pL=(-.3, -.8, .3, 0, 0, 1, 1), eL=(20,), eR=(30,), cL=(30, 34, 36, 38, 40, 2), cR=(30, 30, 40, 42, 44, 1), look=(0, -5, .95, .9)); [p.key(t, rc=(r.uniform(-7, 7), 12, 0)) for t in beats(r, dur, .5, 1.)]
def tablet(p, r, dur): p.key(-1, hL=(.12, -.34, 1.14, 1), pL=(-.7, -.7, 0, 0, 0, 1, 1), eL=(25,), cL=(20, 18, 18, 20, 22, 4), look=(0, -.55, 1.1, .9)); [p.key(t, hR=(-.02 + r.uniform(-.06, .06), -.36 + r.uniform(-.05, .05), 1.215, 1), pR=(.3, -1, -.35, 0, 0, -1, 1), cR=(30, 10, 50, 56, 60, 0)) for t in beats(r, dur, .18, .5)]
def sit(p, r, dur, act=None):
    p.key(-1, pel=(0, .08, .56), rp=(0, r.uniform(-4, 12), 0, 0), rc=(0, 8, 0), fL=(.15, -.34, 0, 10, 0, 0), fR=(-.15, -.30, 0, -10, 0, 0), hL=(.13, -.30, .66, 1), hR=(-.13, -.30, .66, 1), pL=(-.2, -1, -.2, 0, 0, -1, .8), pR=(.2, -1, -.2, 0, 0, -1, .8)); [p.key(t, rh=(r.uniform(-20, 20), r.uniform(-6, 8), 0), rc=(r.uniform(-5, 5), r.uniform(2, 18), 0)) for t in beats(r, dur, .7, 1.6)]
def watch(p, r, dur): [p.key(t, rh=(r.uniform(-14, 14), r.uniform(-8, 6), r.uniform(-4, 4)), pel=(r.uniform(-.03, .03), 0, .90), aL=(r.uniform(0, 12), 9, 20, r.uniform(10, 40)), aR=(r.uniform(0, 12), 9, 20, r.uniform(10, 40))) for t in beats(r, dur, .6, 1.5)]
def gaze(p, r, dur):
    """Looks up at it, each in their own way: a hand over the eyes, arms crossed, a hand on the hip, a hand at the headset, or just hanging loose."""
    v = r.choice(5, p=[.26, .18, .20, .14, .22]); S = r.choice(["L", "R"]); s = 1 if S == "L" else -1; p.key(-1, look=(r.uniform(-.6, .6), -5, 5.5, .9), rc=(0, -5, 0), aL=(r.uniform(-4, 8), 4, 14, r.uniform(14, 30)), aR=(r.uniform(-4, 8), 4, 14, r.uniform(14, 30)), cL=(14, 20, 25, 30, 34, 3), cR=(14, 20, 25, 30, 34, 3))
    if v == 0: p.key(-1, **{"h" + S: (s * .125, -.235, 1.665, 1), "e" + S: (60,), "p" + S: (-s * .95, -.3, .2, 0, -.25, -1, 1), "c" + S: (6, 8, 9, 10, 12, 0)}); z = r.uniform(0, 6); p.fn(lambda t, o: o["h" + S].__setitem__((slice(None), 2), o["h" + S][:, 2] + .008 * np.sin(1.7 * t + z)))
    elif v == 1: p.key(-1, **CROSS)
    elif v == 2: p.key(-1, **{"h" + S: (s * .19, -.03, 1.0, 1), "e" + S: (95,), "p" + S: (-s * .7, -.6, -.4, -s * .7, .7, 0, 1)}, rp=(s * 6, 2, s * 3, 0))
    elif v == 3: p.key(-1, **{"h" + S: (s * .135, -.06, 1.60, 1), "e" + S: (55,), "p" + S: (-s * .2, .25, .95, -s, 0, .1, 1), "c" + S: (16, 12, 34, 44, 50, 2)})
    for t in beats(r, dur, .8, 1.6): p.key(t, pel=(r.uniform(-.035, .035), r.uniform(-.01, .01), .90), rc=(r.uniform(-5, 5), r.uniform(-8, -2), r.uniform(-2, 2)))
ACTS = dict(cheer=cheer, clap=clap, phone=phone, shock=shock, point=point, shout=shout, crossed=crossed, hips=hips, talk=talk, kneel=kneel, tablet=tablet, sit=sit, watch=watch, gaze=gaze)
def perf(act, dur, seed): r = np.random.default_rng(seed); p = Perf(dur, base_stand(r), live=1.3, seed=seed % 97 + 1); ACTS[act](p, r, dur); return p
NAMES = ["m1", "m2", "m3", "m4", "m5", "m6", "f1", "f2", "f3", "f4"]
def person(name, act, n, fps=24, seed=0, dye=None, hair=None, start=0, col=None, fine=1, high=1.75, wear=None):
    """One person for n frames."""
    who = actor.Person(name, dye=dye, hair=hair, fine=fine); [w(who) for w in wear or ()]; p = perf(act, n / fps, seed); who.pup.k = 1. if act == "sit" else who.pup.k; who.act(lambda T: who.pup.play(p, T), (np.arange(-1, n + 1)) / fps, start, pre=0)
    if col: [(bpy.context.scene.collection.objects.unlink(o), col.objects.link(o)) for o in who.objs]
    return who
def kinds(n, mix, count=30, fps=24, seed=0, step=1, dye="crowd"):
    """People for a crowd, as hidden collections to instance. mix: {act: share}"""
    r = np.random.default_rng(seed); a, w = list(mix), np.array(list(mix.values()), float); out = []; w = w / w.sum(); want = [x for x, k in zip(a, np.maximum(1, np.round(w * count)).astype(int)) for _ in range(k)]; names = [NAMES[i % len(NAMES)] for i in range(len(want))]; r.shuffle(want)
    for i, (nm, ac) in enumerate(zip(names, want)): c = build.hidden("fan%d" % i); q = person(nm, ac, n, fps, seed * 1000 + i * 17 + 3, dye=[dye, dye, dye], col=c, fine=0); [setattr(o.cycles, "use_motion_blur", False) for o in q.objs]; out.append(q.objs[0])
    return out

def _on(who, V, F, col, bone="head", wi=None, ww=None, rough=.35, coat=.4, fine=1, mat=None):
    import mat as M
    me = bpy.data.meshes.new("wear"); me.from_pydata(np.asarray(V).tolist(), [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(mat or M.paint(col, rough, .35, 0, rust=0, coat=coat, space="object")); o = bpy.data.objects.new("wear", me); bpy.context.scene.collection.objects.link(o); n = len(V)
    if wi is None: wi, ww = np.full((n, 1), who.names.index(bone)), np.ones((n, 1))
    who.part(o, wi, ww, 0)
    if fine: q = o.modifiers.new("sub", "SUBSURF"); q.levels = q.render_levels = fine
    return o
def hat(who, col="#d9d2c2", ears=False):
    """A hard hat: shell with three ribs, a peak, a band; before act()."""
    c = who.heads[who.names.index("head")] + np.array([0, -.004, .128]); n, k = 36, 9; V, F = [], []
    for i in range(k):
        a = i / (k - 1) * math_pi2
        for j in range(n): t = 2 * np.pi * j / n; rib = 1 + .035 * np.exp(-(np.sin(t) * np.sin(a) / .13) ** 2) + .02 * np.exp(-((np.abs(np.sin(t) * np.sin(a)) - .42) / .09) ** 2); V.append(c + np.array([.096 * np.sin(t) * np.sin(a) * rib, -.121 * np.cos(t) * np.sin(a) * rib, .104 * np.cos(a) * rib + .006]))
    b = len(V)
    for j in range(n): t = 2 * np.pi * j / n; f = max(0, np.cos(t)) ** 2; V.append(c + np.array([(.108 + .004 * f) * np.sin(t), -(.133 + .040 * f) * np.cos(t), -.004 - .010 * f]))
    for j in range(n): t = 2 * np.pi * j / n; V.append(c + np.array([.092 * np.sin(t), -.117 * np.cos(t), -.004]))
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k + 1) for j in range(n)]; _on(who, V, F, col)
    if ears:
        for s in (-1, 1): e = c + np.array([s * .098, .018, -.075]); W = [e + np.array([s * h, r_ * np.cos(q), 1.25 * r_ * np.sin(q)]) for h, r_ in ((0, .038), (.026, .036), (.032, .020)) for q in np.arange(20) * np.pi / 10]; _on(who, W, [(i * 20 + j, i * 20 + (j + 1) % 20, (i + 1) * 20 + (j + 1) % 20, (i + 1) * 20 + j) for i in range(2) for j in range(20)] + [tuple(range(40, 60))], "#15191b", coat=0)
    return who
math_pi2 = np.pi / 2
def cap(who, col="#17454d", brim="#122f35"):
    """A soft cap: six panels with seams, a button, a curved peak; before act()."""
    c = who.heads[who.names.index("head")] + np.array([0, .004, .118]); n, k = 48, 10; V, F = [], []
    for i in range(k):
        a = i / (k - 1) * math_pi2
        for j in range(n): t = 2 * np.pi * j / n; seam = 1 - .012 * np.exp(-(((t * 6 / (2 * np.pi) + .5) % 1 - .5) / .05) ** 2) * np.sin(a); fr = 1 + .05 * max(0, np.cos(t)) * np.sin(a) * np.cos(a) * 2; V.append(c + np.array([.093 * np.sin(t) * np.sin(a) * seam, -.117 * np.cos(t) * np.sin(a) * seam * fr, .092 * np.cos(a) * fr]))
    b = len(V); F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k - 1) for j in range(n)]
    for j in range(n): t = 2 * np.pi * j / n; V.append(c + np.array([.0915 * np.sin(t), -.115 * np.cos(t), -.020]))
    F += [((k - 1) * n + j, b + j, b + (j + 1) % n, (k - 1) * n + (j + 1) % n) for j in range(n)]; _on(who, V, F, col, coat=0, rough=.8)
    W, G, m = [], [], 21
    for lay in (0, 1):
        for i in range(6):
            for j in range(m): t = (j / (m - 1) - .5) * 2.05; q = i / 5; r_ = .112 + .078 * q * np.cos(t * .74) ** .6; W.append(c + np.array([.80 * r_ * np.sin(t) * (1 + .06 * q), -r_ * np.cos(t) * 1.02, -.010 - .030 * (t / 1.02) ** 2 * (.4 + .6 * q) - .014 * q - .0035 * lay]))
    at = lambda l, i, j: l * 6 * m + i * m + j; G = [(at(0, i, j), at(0, i + 1, j), at(0, i + 1, j + 1), at(0, i, j + 1)) for i in range(5) for j in range(m - 1)] + [(at(1, i, j), at(1, i, j + 1), at(1, i + 1, j + 1), at(1, i + 1, j)) for i in range(5) for j in range(m - 1)] + [(at(0, 5, j), at(1, 5, j), at(1, 5, j + 1), at(0, 5, j + 1)) for j in range(m - 1)] + [(at(0, i, e), at(1, i, e), at(1, i + 1, e), at(0, i + 1, e)) for e in (0, m - 1) for i in range(5)]
    _on(who, W, G, brim, coat=0, rough=.8); return who
def vest(who, col="#c9541c"):
    """A high-visibility vest over whatever they wear, with pale bands."""
    import mat as M
    from bl import add
    p = who.parts[0]; o = p["o"]; X = actor.coords(o); sk = p["skin"]; me = o.data; wi, ww = who.raw; nm = np.array([q.startswith(("spine", "breast", "clavicle", "shoulder", "root", "pelvis")) for q in who.names]); arm = np.array([q.startswith(("upperarm", "lowerarm", "neck", "head")) for q in who.names]); tot = np.maximum(ww.sum(1), 1e-9); trunk, away = (ww * nm[wi]).sum(1) / tot, (ww * arm[wi]).sum(1) / tot
    hip = who.heads[who.names.index("upperleg01.L")][2]; nk = who.heads[who.names.index("neck01")][2]; N = np.zeros((len(X), 3)); me.vertices.foreach_get("normal", (q := np.empty(len(X) * 3, np.float32))); N = q.reshape(-1, 3); ok = (trunk > .55) & (away < .4) & (X[:, 2] > hip + .02) & (X[:, 2] < nk + .012); cl = np.array([m_.name.startswith("person") for m_ in me.materials]); F = [tuple(f.vertices) for f in me.polygons if all(ok[v] for v in f.vertices)]
    use = np.unique([v for f in F for v in f]); ix = {v: i for i, v in enumerate(use)}; V = X[use] + N[use] * .016; V[:, 1] += np.where((V[:, 1] < 0) & (np.abs(V[:, 0]) < .012), .004, 0); F = [tuple(ix[v] for v in f) for f in F]; k = ("vest", col)
    if k not in M._mats:
        m, nt = M.new("vest"); P = add(nt, "ShaderNodeAttribute", attribute_name="rest").outputs["Vector"]; x, y, z = M.xyz(nt, P); u = add(nt, "ShaderNodeAttribute", attribute_name="up").outputs["Fac"]; ne = lambda q, a, w: M.math_(nt, "LESS_THAN", M.math_(nt, "ABSOLUTE", M.math_(nt, "SUBTRACT", q, a)), w); band = M.math_(nt, "MAXIMUM", M.math_(nt, "MAXIMUM", ne(u, .22, .045), ne(u, .47, .045)), M.mul(nt, ne(M.math_(nt, "ABSOLUTE", x), .095, .020), M.math_(nt, "GREATER_THAN", u, .47))); fr = M.mul(nt, ne(x, 0, .006), M.math_(nt, "LESS_THAN", y, 0)); c = M.mix(nt, M.noise(nt, P, 9, 5), M.rgba(col), tuple(q * .7 for q in M.rgba(col)[:3])); c = M.mix(nt, band, c, (.58, .60, .58)); c = M.mix(nt, fr, c, (.02, .02, .02)); wv = M.noise(nt, P, 260, 2); M.out(nt, M.bsdf(nt, c, M.mix(nt, band, .8, .32), 0, .3, M.bump(nt, M.plus(nt, M.mul(nt, wv, .2), M.noise(nt, P, 16, 4)), .010, .7), sheen=.2)); M._mats[k] = m
    q = _on(who, V, F, col, wi=wi[use], ww=ww[use], mat=M._mats[k]); a = q.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", V.astype(np.float32).ravel()); a = q.data.attributes.new("up", "FLOAT", "POINT"); a.data.foreach_set("value", ((V[:, 2] - hip) / (nk - hip)).astype(np.float32)); so = q.modifiers.new("so", "SOLIDIFY"); so.thickness = .004; so.offset = 1; return who
