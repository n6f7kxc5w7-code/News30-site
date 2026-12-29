"""The hero video that is not sport: a crew member under a 121 m rocket.
One function per shot; the timeline says when. Rocket axis = z, the crew south of it."""
import math, bpy, numpy as np
from mathutils import Vector
import mat as M, film, actor, build, folk, fx, pad, lab
from bl import add
from build import *
from rig import *
from moves import heading, gait
from ankle import head_of, rim, glued, ramp
FPS = 24
TIME = lambda n, t0, rate=1.: t0 + np.arange(-1, n + 1) / FPS * rate
E_ = lambda i, a, b: film.ease({0: a, 1: b}, np.clip(i, 0, 1))[0]
q_ = lambda n, p=1.: (lambda i: float(film.ease({0: 0, n: 1}, i)[0, 0]) ** p)
def runner(p, at, yaw, spot, slow=False):
    for c, K in p.K.items():          # until its first key a channel rests at the base pose
        t0 = min(K)
        if t0 > .02: v = np.array(np.atleast_1d(p.base[c]), float); K[max(0., t0 - .42)] = np.append(K[t0][:-1], 0.) if c in ("hL", "hR", "pL", "pR", "look") else v
    r = actor.Runner(bpy.context.scene, "astronaut"); r.act(lambda T: heading(r.pup.play(p, T), yaw, A(*spot)), at, 0); return r
ORANGE, LIME = "#c9541c", "#b9c22a"; WHITE_, AMBER_, TEAL_ = "#d9d2c2", "#c27f22", "#2c6a74"
CREW = [("w1", ORANGE, WHITE_), ("m2", LIME, AMBER_), ("f1", ORANGE, WHITE_), ("m5", LIME, TEAL_), ("m3", ORANGE, AMBER_), ("f3", LIME, WHITE_), ("m1", ORANGE, TEAL_), ("m6", LIME, WHITE_), ("w2", ORANGE, AMBER_), ("m4", LIME, WHITE_), ("f4", ORANGE, WHITE_)]
def crew(n, spots, seed=5, face=180, t=None):
    """spots: (x, y, act[, extra turn]). Everybody has their own clothes, hat, timing."""
    out = []
    for i, s in enumerate(spots):
        nm, v, h = CREW[(i + seed) % len(CREW)]; w = folk.person(nm, s[2], n, FPS, seed * 31 + i * 13, dye=["#22343a", "#26292b"] if i % 3 else ["#6b6a60", "#23292b"], wear=[lambda w, v=v: folk.vest(w, v), lambda w, h=h, e=i % 3 == 1: folk.hat(w, h, e)]); g = np.random.default_rng(seed * 7 + i); yaw = face + (s[3] if len(s) > 3 else 0) + g.uniform(-9, 9); k = g.uniform(.96, 1.05)
        for o in w.objs: o.location = (s[0], s[1], 0); o.rotation_euler = (0, 0, math.radians(yaw)); o.scale = (k,) * 3
        w.spot = Vector((s[0], s[1], 1.6 * k)); out.append(w)
    return out
def vents(n, eye, t0=0., low=True, high=True, k=1., seed=1):
    """The rocket breathes: cold gas falls from the valves, mist lies round the stand."""
    S = []
    if high: S += [dict(at=(4.9, -1.5, 57), push=(5.5, -2.5, -.6), spread=.7, size=(.35, 4.2), life=5.5, n=27, dense=0.65 * k, box=.15, rise=-.10), dict(at=(-4.6, -2.4, 30), push=(-4.5, -3.5, -.8), spread=.6, size=(.3, 3.6), life=5., n=25, dense=0.65 * k, box=.15, rise=-.12), dict(at=(4.4, -1, 99), push=(6, -2, -.4), spread=.8, size=(.4, 4.8), life=6., n=24, dense=0.59 * k, box=.2)]
    if low: S += [dict(at=(-7.5, -6.5, 9.4), push=(-3.6, -4.2, -.9), spread=.7, size=(.5, 3.8), life=6., n=36, dense=0.52 * k, box=.4, rise=.05), dict(at=(6.6, -7., 9.4), push=(3.2, -4.4, -1.), spread=.7, size=(.5, 3.6), life=6., n=33, dense=0.49 * k, box=.4, rise=.05), dict(at=(0, -3, 1.2), push=(0, -2.2, .2), spread=1.8, size=(1.2, 4.2), life=8., n=42, dense=0.34 * k, box=3.4, rise=.08)]
    lo = S[3 if high else 0:]; S = S[:3 if high else 0]
    if lo: fx.steam(n, FPS, eye, lo, t0, seed + 50, look=(.50, .51, .54), light=.14, hull=pad.R1)          # close to the floodlights: as white as the rest it burns out
    return fx.steam(n, FPS, eye, S, t0, seed, hull=pad.R1) if S else None
def flakes(n, at, z, seed=1, k=300):
    """Ice that comes loose and falls past the hull: broken shards, most of them tiny."""
    r = np.random.default_rng(seed); a = r.uniform(-2.9, -.2, k); R = pad.R1 + r.gamma(1.5, .25, k) + .1; P0 = np.stack([R * np.cos(a), R * np.sin(a), z + r.uniform(-6, 26, k)], 1); s = r.gamma(1.6, .012, k) + .005; v = 2.6 + 60 * np.minimum(s, .07) + r.uniform(0, 1.2, k); sp = r.uniform(-9, 9, (k, 2)); X = []; M_ = 7
    g = np.linspace(0, 2 * np.pi, 6)[:-1]; base = np.stack([np.concatenate([np.stack([np.cos(g) * r.uniform(.45, 1.25, 5), np.sin(g) * r.uniform(.3, .85, 5), r.uniform(-.08, .08, 5)], 1), [[.1, 0, r.uniform(.12, .3)], [0, .1, -r.uniform(.08, .2)]]]) for _ in range(k)])
    for t in at:
        p = P0 - [0, 0, 1] * (v * t)[:, None] + np.stack([.35 * np.sin(t * 2.1 + a * 9), .35 * np.cos(t * 1.7 + a * 7), 0 * a], 1); c, d = np.cos(sp[:, 0] * t + a), np.sin(sp[:, 0] * t + a); e, f = np.cos(sp[:, 1] * t), np.sin(sp[:, 1] * t); B = base * s[:, None, None]; x_ = B[..., 0] * c[:, None] - B[..., 1] * d[:, None]; y_ = B[..., 0] * d[:, None] + B[..., 1] * c[:, None]; X.append((p[:, None] + np.stack([x_, y_ * e[:, None] - B[..., 2] * f[:, None], y_ * f[:, None] + B[..., 2] * e[:, None]], -1)).reshape(-1, 3))
    F = [tuple(M_ * i + q for q in t) for i in range(k) for b in range(5) for t in ((b, (b + 1) % 5, 5), ((b + 1) % 5, b, 6))]; me = bpy.data.meshes.new("frost"); me.from_pydata(X[0].tolist(), [], F); m, nt = M.new("frost"); M.out(nt, add(nt, "ShaderNodeMixShader", {0: .45, 1: M.bsdf(nt, (.70, .78, .84, 1), .22), 2: add(nt, "ShaderNodeBsdfTranslucent", {"Color": (.55, .68, .78, 1)}).outputs[0]}).outputs[0]); me.materials.append(m); o = link(bpy.data.objects.new("frost", me)); actor.cached(o, np.stack(X).astype(np.float32), -1); return o
def keyed(n, c, front, side, k=1.):
    """Warm key and cool edge for whoever stands at c."""
    c, front, side = Vector(c), Vector(front), Vector(side); o = rim(c + front * 2.8 + side * 2.4 + Vector((0, 0, 1.5)), c, 130 * k, 1.5, (1, .88, .70)); o.visible_glossy = False          # its reflection on a face without eyes would look like one
    rim(c - front * 2.6 - side * 1.9 + Vector((0, 0, 1.3)), c, 170 * k, .8, (.70, .88, 1))
def birds(n, c, seed=2, k=7):
    """A few gulls that the lights have woken: bent wings, a body, a tail; each flaps, then glides, in its own time."""
    r = np.random.default_rng(seed); body = M.paint("#8f9190", .8, 0, 0, rust=0); X, F = [], []; P = r.normal(0, 1, (k, 3)) * [10, 7, 4.5]; hz = r.uniform(2.3, 3.0, k); ph = r.uniform(0, 6.28, k); gl = r.uniform(0, 6.28, k); yaw = np.radians(r.normal(18, 16, k)); v = r.uniform(5.2, 7.4, k); size = r.uniform(.9, 1.15, k)
    ring = [(.24, .012), (.18, .045), (.06, .062), (-.08, .052), (-.18, .026)]; span = np.array([0., .10, .22, .34, .46, .57, .66]); chord = np.array([.17, .17, .155, .13, .10, .062, .012]); sweep = np.array([.02, .055, .085, .070, .015, -.055, -.125])
    N = len(ring) * 6 + 3 + 2 * len(span) * 2
    for i in range(-1, n + 1):
        t = i / FPS; V = []
        for j in range(k):
            on = .5 + .5 * math.tanh(3 * math.sin(.9 * t + gl[j])); w = 2 * math.pi * hz[j] * t + ph[j]; f = on * math.sin(w) * 34 + (1 - on) * 9; g = on * math.sin(w - 1.1) * 26 - 14; bob = -.035 * on * math.sin(w); f1, f2 = math.radians(f), math.radians(f + g); bank = .22 * math.sin(.7 * t + gl[j] * 2); q = []
            for x, rr in ring: q += [(x, rr * math.cos(a), rr * .9 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 7)[:-1]]
            q += [(-.17, 0, .01), (-.33, .075, .005), (-.33, -.075, .005)]
            for m in (1, -1):
                y = z = 0.
                for a, (s, ch, sw) in enumerate(zip(span, chord, sweep)):
                    if a: d = s - span[a - 1]; an = f1 if s < .30 else f2; y += d * math.cos(an); z += d * math.sin(an)
                    q += [(sw + ch * .5, m * (.03 + y), .03 + z), (sw - ch * .5, m * (.03 + y), .022 + z - .012 * on * math.cos(w))]
            q = np.array(q) * size[j]; cb, sb = math.cos(bank), math.sin(bank); q = np.stack([q[:, 0], q[:, 1] * cb - q[:, 2] * sb, q[:, 1] * sb + q[:, 2] * cb], 1); cy, sy = math.cos(yaw[j]), math.sin(yaw[j]); V.append(np.stack([q[:, 0] * cy - q[:, 1] * sy, q[:, 0] * sy + q[:, 1] * cy, q[:, 2]], 1) + np.asarray(c) + P[j] + np.array([cy, sy, .08]) * v[j] * t + [0, 0, bob])
        X.append(np.concatenate(V))
    for j in range(k):
        o = j * N; F += [tuple(o + q for q in (a * 6 + b, a * 6 + (b + 1) % 6, a * 6 + 6 + (b + 1) % 6, a * 6 + 6 + b)) for a in range(len(ring) - 1) for b in range(6)] + [(o + 30, o + 31, o + 32)]
        for m in (0, 1): b = o + 33 + m * 2 * len(span); F += [(b + 2 * a, b + 2 * a + 1, b + 2 * a + 3, b + 2 * a + 2) for a in range(len(span) - 1)]
    me = bpy.data.meshes.new("gull"); me.from_pydata(X[0].tolist(), [], F); me.materials.append(body); me.polygons.foreach_set("use_smooth", [True] * len(F)); o = link(bpy.data.objects.new("gull", me)); actor.cached(o, np.stack(X).astype(np.float32), -1)

# ── what he does ──
def looks_up(dur=3.):
    """From looking at the crew to the very top: the head goes first, chest and hips follow, a hand shades the visor."""
    p = Perf(dur, base=dict(pel=(.02, 0, .915), rp=(4, 0, 1, 0), rc=(-3, 3, 0), rh=(8, 8, 0), fL=(.15, -.05, 0, 14, 0, 0), fR=(-.16, .08, 0, -16, 0, 0), aL=(6, 12, 20, 24), aR=(8, 13, 20, 26)), seed=3); k = p.key
    k(0, rh=(10, 12, 2)); k(.25, rh=(12, 15, 2), rc=(-2, 6, 0)); k(.75, rh=(2, -12, -2), rc=(0, -2, 0)); k(1.35, rh=(-2, -40, -3), rc=(0, -15, 0), rp=(2, -4, 1, 0), pel=(.01, -.045, .910)); k(2.2, rh=(-1, -47, -2), rc=(0, -20, 0), rp=(2, -7, 1, 0), pel=(0, -.065, .905))
    k(.55, aR=(12, 14, 24, 40), hR=(-.30, -.20, 1.05, 0)); k(1.15, hR=(-.25, -.36, 1.58, 1), eR=(60,), pR=(.62, -.25, .72, .7, .3, -.7, .9), cR=(8, 4, 5, 7, 9, 3)); k(.80, cR=(4, 3, 4, 6, 9, 6), hR=(-.33, -.36, 1.28, .8), pR=(.1, -.35, .93, .9, .2, -.3, .8)); k(1.5, hR=(-.17, -.31, 1.73, 1), eR=(70,), pR=(.95, -.1, .3, 0, .5, -.9, 1)); k(3., hR=(-.17, -.30, 1.74, 1)); return p
def points(dur=3., hip=False):
    """Wind-up at the hip, the arm swings up, overshoots and holds; the other hand pulls at a colleague."""
    p = Perf(dur, base=dict(pel=(-.02, 0, .915), fL=(.16, .06, 0, 16, 0, 0), fR=(-.15, -.08, 0, -10, 0, 0), aL=(12, 20, 20, 50), aR=(6, 12, 20, 24), rh=(0, -8, 0)), seed=7); k = p.key
    k(0, rc=(0, 0, 0), aR=(4, 12, 20, 26)); k(.22, rc=(-10, 5, -2), aR=(-14, 16, 24, 60), pel=(-.05, .02, .895)); k(.58, rc=(14, -8, 2), aR=(146, 14, 6, 8), pel=(.02, -.03, .925), cR=(36, 4, 62, 70, 76, 0), rh=(0, -26, 0), sR=(9, 5)); k(.84, aR=(134, 17, 8, 18), rh=(-4, -30, 0), rc=(12, -10, 2)); k(1.10, aR=(120, 20, 10, 40), rh=(26, -12, 3), rc=(6, -5, 3), pel=(-.01, -.01, .912), aL=(22, 26, 24, 62)); k(1.34, aR=(148, 13, 6, 6), rh=(22, -14, 2), rc=(15, -9, 0), pel=(.03, -.035, .922), aL=(34, 22, 40, 88), cL=(16, 22, 26, 30, 34, 2)); k(1.62, aR=(137, 16, 7, 14), rh=(4, -31, 0), rc=(12, -10, 1), aL=(26, 24, 30, 104), cL=(24, 46, 50, 52, 54, 2))
    k(1.98, rh=(-3, -33, -1), aL=(18, 22, 24, 70), cL=(16, 22, 26, 30, 34, 2)); k(2.22, rh=(-34, -10, -4), rc=(2, -4, -2), aR=(122, 21, 9, 38), pel=(-.02, -.01, .912)); k(2.48, rh=(-30, -13, -3), rc=(13, -9, 1), aR=(150, 12, 5, 5), pel=(.025, -.03, .922)); k(2.80, rh=(-2, -32, 0), rc=(11, -10, 1), aR=(138, 16, 7, 13))
    if hip: k(1.30, hL=(.25, -.06, 1.02, 1), eL=(95,), pL=(-.75, -.55, -.35, -.65, .75, 0, 1), cL=(14, 20, 24, 28, 32, 5)); k(2.9, hL=(.25, -.055, 1.025, 1))
    return p
def walks_in(body, at, dur=3.):
    """Two slow steps, then he stops and the head goes back."""
    t = np.linspace(0, dur, int(dur * 60) + 1); ch = gait(body, t, "walk", freq=.82, v=1.12, ph0=.18, lean=3.); p = Perf(dur, seed=9); [p.K.setdefault(c, {}).update({float(a): v for a, v in zip(t[::2], np.atleast_2d(q)[::2])}) for c, q in ch.items() if c in REST]; p.key(-.5, rh=(0, -8, 0)).key(.6, rh=(0, -18, 0)).key(1.5, rh=(0, -34, 0)); return p
def steps_back(dur=2.4):
    """The weight goes back before the foot does; the heel finds a hose, both arms catch him."""
    p = Perf(dur, base=dict(pel=(0, 0, .915), fL=(.14, -.10, 0, 10, 0, 0), fR=(-.14, .06, 0, -12, 0, 0), rh=(0, -24, 0), rc=(0, -8, 0), aL=(6, 14, 20, 26), aR=(6, 14, 20, 26)), seed=12); k = p.key
    k(0, pel=(0, -.01, .915)); k(.20, pel=(.05, .05, .90), rp=(0, 2, -2, 0), fR=(-.14, .06, 0, -12, 0, 0)); k(.32, fR=(-.15, .10, .05, -12, 26, 0)); k(.46, fR=(-.17, .33, .09, -14, 18, 0), pel=(.03, .16, .90)); k(.60, fR=(-.19, .52, 0, -18, 20, 0), pel=(-.02, .27, .885), rc=(4, 2, 2)); k(.70, fR=(-.19, .52, 0, -18, 0, 0)); k(.82, pel=(-.06, .38, .865), rp=(0, -4, 3, 0), rc=(6, -12, -5), aL=(8, 30, 14, 44), aR=(34, 48, 10, 40), rh=(0, -20, 4))
    k(.78, fL=(.14, -.10, 0, 10, 14, 0)); k(.92, fL=(.15, .02, .10, 12, 20, 0)); k(1.08, fL=(.17, .22, .05, 14, 4, 0)); k(1.18, fL=(.17, .26, 0, 14, 0, 0)); k(1.10, pel=(-.02, .42, .875), aL=(-30, 40, 10, 34), aR=(64, 44, 14, 46), cL=(6, 8, 10, 13, 16, 9), cR=(6, 6, 8, 10, 12, 12), rc=(16, 4, 6)); k(1.28, aL=(-12, 46, 10, 48), aR=(52, 34, 16, 62), rc=(9, -2, 2)); k(1.5, pel=(-.01, .40, .905), aL=(10, 26, 18, 26), aR=(10, 26, 18, 28), rc=(0, -6, 0), rh=(0, -28, 0), cL=(14, 20, 25, 30, 34, 3), cR=(14, 20, 25, 30, 34, 3)); return p
def amazed(dur=3.):
    """Both hands to the helmet, he sinks a little, sways, cannot look away."""
    p = Perf(dur, base=dict(pel=(0, 0, .91), fL=(.17, -.03, 0, 14, 0, 0), fR=(-.17, .05, 0, -14, 0, 0), rh=(0, -26, 0), rc=(0, -8, 0), aL=(10, 16, 20, 40), aR=(10, 16, 20, 40)), seed=15); k = p.key
    k(0, hL=(.30, -.25, 1.25, .2), hR=(-.30, -.25, 1.25, .2), eL=(70,), eR=(70,)); k(.38, hL=(.285, -.15, 1.56, 1), hR=(-.295, -.15, 1.53, 1), pel=(0, .02, .885), pL=(-.22, .12, .97, -1, .1, -.2, 1), pR=(.22, .12, .97, 1, .1, -.2, 1), cL=(4, 7, 8, 9, 11, 9), cR=(4, 7, 8, 9, 11, 9)); k(.62, hL=(.262, -.11, 1.555, 1), hR=(-.262, -.11, 1.555, 1), rh=(0, -34, 0), pel=(0, .0, .905)); k(1.2, rc=(5, -12, 2), rh=(3, -33, 3), pel=(.025, 0, .90)); k(1.8, rc=(-4, -11, -2), rh=(-4, -35, -2), pel=(-.02, 0, .905)); k(2.5, rc=(2, -12, 1)); return p
def leans_in(dur=3.):
    """Bends down to the engines, turns to us, and lifts one finger: wait for it."""
    p = Perf(dur, base=dict(pel=(-.04, .04, .90), rp=(-22, 10, 0, 0), rc=(-14, 16, -3), rh=(-10, 16, -4), fL=(.17, -.08, 0, 8, 0, 0), fR=(-.17, .06, 0, -24, 0, 0), aL=(10, 14, 20, 34), aR=(16, 14, 20, 40)), seed=21); k = p.key
    k(0, hL=(.17, -.12, .98, .9), eL=(90,)); k(.45, rc=(-16, 20, -4), rh=(-12, 20, -4)); k(.85, rc=(-4, 8, -1), rh=(16, 6, 3), aR=(30, 16, 24, 90)); k(1.15, hR=(-.37, -.27, 1.24, 1), pR=(-.75, -.62, .12, .1, -.25, 1, 1), cR=(4, 8, 10, 14, 20, 10), rh=(22, 2, 5), rc=(4, 3, 0), rp=(-10, 4, 0, 0), eR=(24,)); k(1.36, hR=(-.41, -.30, 1.31, 1), rh=(20, -4, 6)); k(1.62, hR=(-.39, -.28, 1.26, 1), rh=(26, 5, 7)); k(2.0, hR=(-.40, -.30, 1.29, 1), rh=(8, -3, 0)); k(2.4, hR=(-.39, -.28, 1.26, 1), rh=(18, 2, 3)); return p
def flinches(dur=2.4):
    """The engines light: arm before the visor, weight on the back foot, then he dares to look."""
    p = Perf(dur, base=dict(pel=(0, .02, .91), fL=(.16, -.12, 0, 12, 0, 0), fR=(-.16, .12, 0, -20, 0, 0), rc=(0, 12, 0), rh=(0, 14, 0), aL=(20, 16, 20, 50), aR=(20, 16, 20, 50)), seed=25); k = p.key
    k(.30, pel=(0, 0, .915)); k(.52, pel=(.02, .04, .90)); k(.82, pel=(-.03, .13, .865), rp=(14, -6, 2, 0), rc=(18, -10, 4), rh=(10, -6, 6), hR=(-.055, -.43, 1.60, 1), eR=(48,), pR=(.35, .05, .95, -.70, -.70, .1, 1), cR=(8, 8, 9, 11, 14, 12), aL=(-22, 46, 12, 44), cL=(8, 10, 12, 14, 16, 10)); k(1.12, pel=(-.03, .12, .875), hR=(-.05, -.42, 1.58, 1)); k(1.62, hR=(-.17, -.45, 1.36, 1), rh=(8, 6, 3), rc=(8, 0, 2), pel=(-.01, .06, .90), aL=(4, 24, 18, 34)); return p
def tells(dur=3.2):
    """He looks at it once more, turns to us, presents it with an open hand, puts the other on his hip and shakes his head."""
    p = Perf(dur, base=dict(pel=(.02, 0, .915), rp=(26, 0, 2, 0), rc=(34, -6, 0), rh=(38, -22, 0), fL=(.15, -.02, 0, 26, 0, 0), fR=(-.16, .05, 0, -6, 0, 0), aL=(8, 14, 20, 30), aR=(8, 14, 20, 30)), seed=31); k = p.key
    k(0, rc=(34, -6, 0)); k(.35, rh=(40, -24, 0)); k(.62, rh=(8, -4, -2), rc=(26, -2, 0)); k(.95, rp=(4, 0, 0, 0), rc=(2, 3, 1), rh=(-6, 4, 2), aL=(26, 20, 26, 90), pel=(-.03, -.01, .905)); k(1.12, hL=(.24, -.40, 1.12, 1), eL=(55,), pL=(-.2, -.8, .5, -.9, .1, -.2, 1), cL=(16, 24, 28, 32, 36, 4)); k(1.42, hL=(.47, -.22, 1.36, 1), eL=(50,), pL=(.85, .10, .42, -.30, -.45, .85, 1), cL=(4, 6, 8, 11, 15, 10), rh=(0, 6, 5), rc=(16, -5, 5)); k(1.62, hL=(.44, -.24, 1.31, 1), rc=(12, -4, 4)); k(2.05, hL=(.46, -.23, 1.34, 1), hR=(-.25, -.06, 1.02, 0)); k(2.40, hR=(-.25, -.06, 1.02, 1), eR=(95,), pR=(.75, -.55, -.35, .65, .75, 0, 1), cR=(14, 20, 24, 28, 32, 5)); k(1.7, rh=(9, 5, 5)); k(1.95, rh=(-10, 6, 3)); k(2.2, rh=(7, 5, 4)); k(2.45, rh=(-5, 4, 3)); k(2.8, rh=(0, 2, 2), hL=(.45, -.23, 1.33, 1)); return p

def not_floor():
    """His own lamps would mirror as white blots in the wet concrete: here they light him, not the ground."""
    col = bpy.data.collections.new("no floor"); [col.objects.link(o) for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(("slab", "land"))]
    for c in col.collection_objects: c.light_linking.link_state = "EXCLUDE"
    for o in bpy.context.scene.objects:
        if o.type == "LIGHT" and o.name.startswith("rim"): o.light_linking.receiver_collection = col

def no_blots():
    """The floodlights would mirror as white blots in the puddle right before the lens."""
    for o in bpy.context.scene.objects:
        if o.name.startswith("cl") or o.type == "LIGHT" and o.data.type == "SPOT": o.visible_glossy = False
def no_eyes():
    """Two lamps mirrored in the round glass look like two white eyes: the tubes and rings may shine in it, the lamps not."""
    for o in bpy.context.scene.objects:
        if o.type == "LIGHT": o.visible_glossy = False

# ── the shots ──
SPOT = (0., -36.5)
def s0(n):
    """From behind his knees, up, and up."""
    eye = lambda i: A(1.35 - .35 * q(i), -39.3 + .75 * q(i), .55 + .25 * q(i)); q = q_(n); pad.Pad(n); r = runner(looks_up(), TIME(n, .30), 180, (.35, -36.5, 0)); crew(n, [(-2.1, -34.6, "gaze"), (-3.1, -35.6, "point"), (3.3, -33.0, "gaze"), (-1.0, -31.0, "phone"), (5.2, -31.4, "gaze"), (-5.6, -32.4, "watch"), (1.7, -29.4, "talk", 60), (2.5, -29.0, "gaze")], 1); vents(n, eye); keyed(n, (.35, -36.5, 1.2), (0, -1, 0), (-1, 0, 0), .8); no_blots()
    film.camera(n, FPS, eye, lambda i: A(.15, -36.5 + 14 * q(i), 1.25 + 6.3 * q(i)), {0: 26, n / FPS: 22}, lambda i: r.bone("head", i)[1], 4., 1.3, seed=1, roll=-1.5); return dict(n=n, head=head_of(r))
def s1(n):
    """Along the faces; he throws an arm up."""
    q = q_(n); eye = lambda i: A(-1.05 + 1.05 * q(i), -31.9 + .15 * q(i), 1.22); pad.Pad(n); r = runner(points(), TIME(n, .12), 180, (.55, -35.6, 0)); crew(n, [(-.45, -36.5, "gaze"), (-1.35, -35.5, "phone"), (-2.2, -36.0, "gaze"), (1.55, -35.9, "gaze"), (2.3, -36.6, "shock"), (.95, -37.3, "point"), (.15, -38.2, "gaze"), (-1.0, -37.7, "gaze"), (-1.9, -38.4, "watch"), (1.8, -38.6, "phone"), (-3.0, -37.2, "gaze"), (-.35, -40.0, "gaze"), (.9, -41.2, "talk", 70), (3.2, -38.4, "gaze")], 4)
    pad.dropped([("paper", 1.05, -34.2, 24), ("paper", 1.22, -34.42, -38), ("tape", .30, -34.0, 60), ("strip", -.45, -34.25, 72), ("ties", .75, -34.75, 10), ("radio", -.28, -34.75, 35), ("wire", 1.0, -35.05, 12)], [("STAND", .44, -34.66, .17), ("CLEAR", .44, -34.44, .17)])
    keyed(n, (0, -35.6, 1.4), (0, 1, 0), (1, 0, 0), 1.1); fx.steam(n, FPS, eye, [dict(at=(-9, -40, .4), push=(1.2, 0, .1), size=(.8, 3), life=7, n=40, dense=.18, box=2.5)], 2.); film.camera(n, FPS, eye, lambda i: A(.02 + .42 * q(i), -36, 1.16 + .06 * q(i)), 36, lambda i: A(.55, -35.6, 1.5), 2.2, 1.4, seed=3); return dict(n=n, head=head_of(r))
def s2(n):
    """His visor, close: the whole thing is in it."""
    q = q_(n); eye = lambda i: A(-.95 + .45 * q(i), -34.85 + .05 * q(i), 1.50 + .06 * q(i)); pad.Pad(n); r = runner(points(hip=True), TIME(n, 1.6), 180, (.35, -36.1, 0)); crew(n, [(1.35, -36.9, "gaze"), (2.2, -38.0, "gaze"), (.6, -38.3, "gaze"), (1.6, -39.4, "phone"), (3.1, -39.2, "gaze"), (2.6, -36.6, "gaze")], 7)
    keyed(n, (.35, -36.1, 1.5), (-.2, 1, 0), (-1, 0, 0), .8); film.camera(n, FPS, eye, lambda i: r.bone("head", i)[1] + A(0, 0, .08), 40, lambda i: r.bone("head", i)[1] + A(.05, .1, .08), 2., 1., seed=5, roll=2); return dict(n=n, head=head_of(r))
def s3(n):
    """He walks in under it and the sky goes away."""
    q = q_(n); eye = lambda i: A(5.1 - .5 * q(i), -26.4 + .7 * q(i), .38); pad.Pad(n); pu = Puppet(actor.D["bones"], actor.D["sole"]); r = runner(walks_in(pu, None), TIME(n, .25), 180, (3.4, -23.4, 0)); vents(n, eye, 3., k=.8); birds(n, (-14, -8, 34)); keyed(n, (3.4, -24.4, 1.2), (.4, -1, 0), (1, 0, 0), .9); crew(n, [(-8.4, -17.5, "gaze", 20), (8.0, -16.8, "tablet", 90), (8.9, -16.3, "talk", 200)], 3)
    film.camera(n, FPS, eye, lambda i: A(1.6 - .8 * q(i), -14, 5.6 + 5.4 * q(i)), 17, lambda i: r.bone("head", i)[1], 5., 1.3, seed=6, roll=3. - 2 * 0); return dict(n=n, head=head_of(r))
def s4(n):
    """One step back; there is a hose."""
    q = q_(n); eye = lambda i: A(.75 - .25 * q(i), -32.3 - .55 * q(i), .62 + .08 * q(i)); pad.Pad(n); r = runner(steps_back(), TIME(n, .16), 180, (.1, -35.2, 0)); b = Build("hose", dict(h=M.paint("#b8b2a4", .7, .6, 0, rust=0))); b.pipe("h", [(x, -35.94 + .07 * math.sin(x * 1.3), .045) for x in np.linspace(-7, 7, 60)], .042, 12); b.done()
    crew(n, [(-2.3, -39.6, "gaze"), (-3.3, -40.2, "point"), (2.6, -41.0, "gaze"), (3.6, -40.3, "phone"), (-1.3, -43.0, "talk", 80), (-.6, -43.2, "gaze"), (5.4, -44.0, "gaze"), (-6.0, -43.0, "gaze")], 8); pad.dropped([("wrench", .42, -34.25, 55), ("paper", -.35, -34.35, -20), ("tape", -.10, -34.05, 10), ("ties", .62, -34.55, 40), ("strip", -.62, -34.7, 20), ("wire", .1, -34.45, -8)]); keyed(n, (.1, -35.2, 1.2), (0, 1, 0), (1, 0, 0), 1.15); film.camera(n, FPS, eye, lambda i: A(.05, -35.4 - .25 * q(i), 1.0), 27, lambda i: r.bone("head", i)[1], 2.6, 1.6, seed=8, roll=-1.5); return dict(n=n, head=head_of(r))
def s5(n):
    """From the trucks: it still does not fit."""
    q = q_(n); eye = lambda i: A(3.0 - .5 * q(i), -55.5 - .9 * q(i), 1.05); pad.Pad(n); r = runner(steps_back(), TIME(n, 1.2), 180, (1.1, -47.6, 0)); crew(n, [(-1.6, -44.5, "gaze"), (-2.6, -45.3, "hips"), (3.6, -43.2, "gaze"), (4.7, -44.0, "gaze"), (-5.0, -40.0, "phone"), (0.2, -39.0, "gaze"), (6.8, -48.5, "crossed"), (-3.8, -50.0, "gaze")], 2); vents(n, eye, 5.); keyed(n, (1.1, -47.6, 1.2), (0, -1, 0), (-1, 0, 0), .9)
    film.camera(n, FPS, eye, lambda i: A(1.0, -47, 5.2 + .8 * q(i)), 30, lambda i: r.bone("head", i)[1], 3.5, 1.5, seed=9, roll=1.); return dict(n=n, head=head_of(r))
def s6(n):
    """Slow: the head goes all the way back; the lights run over the glass."""
    q = q_(n); eye = lambda i: A(-.95 - .42 * q(i), -34.62 - .55 * q(i), 1.50 - .05 * q(i)); pad.Pad(n); r = runner(looks_up(), TIME(n, .55, .55), 180, (0, -36, 0)); crew(n, [(-1.5, -37.8, "gaze"), (1.6, -38.2, "gaze"), (2.7, -37.6, "gaze"), (-2.8, -38.9, "phone"), (.5, -40.0, "gaze")], 9); keyed(n, (0, -36, 1.5), (-.2, 1, 0), (-1, 0, 0), .95); not_floor(); no_blots()
    fx.steam(n, FPS, eye, [dict(at=(6.5, -44., .9), push=(-1.5, .1, .04), size=(1.4, 3.6), life=7, n=46, dense=.16, box=1.6)], 3.); film.camera(n, FPS, eye, lambda i: r.bone("head", i)[1] + A(.13, -.02, -.02), 28, lambda i: r.bone("head", i)[1], 2.2, .9, seed=11, roll=-2); return dict(n=n, head=head_of(r))
def s7(n):
    """Up from the engines, through the steam."""
    q = q_(n, 1.25); a = lambda i: math.radians(-56 - 44 * q(i)); eye = lambda i: A(17. * math.cos(a(i)), 17. * math.sin(a(i)) - 1.5, 4.6 + 27 * q(i)); pad.Pad(n, key=.42, high=True); bpy.context.scene.render.motion_blur_shutter = .3; at = TIME(n, 2.); flakes(n, at, 34); fx.steam(n, FPS, eye, [dict(at=(9.5, -8.5, 9.), push=(-2.4, -1., .5), spread=.7, size=(.9, 3.4), life=4.5, n=64, dense=1.15, box=1.5), dict(at=(-9., -11., 15.), push=(2.6, -.6, .4), spread=.7, size=(.9, 3.4), life=4.5, n=64, dense=1.15, box=1.5), dict(at=(-4.2, -3.6, 21), push=(-2.6, -4.4, .2), spread=.8, size=(.35, 3.8), life=4.5, n=60, dense=1.7, box=.3, rise=.03), dict(at=(-1, -7, 11.5), push=(-.8, -3., .9), spread=1.1, size=(.8, 3.8), life=5, n=52, dense=1.6, box=2., rise=.05), dict(at=(-6, -11, 18), push=(2.5, .4, .3), spread=.8, size=(1.2, 3.8), life=5, n=44, dense=1.6, box=1.8), dict(at=(3, -11, 25), push=(-2.2, .2, .3), spread=.8, size=(1.2, 3.2), life=5, n=33, dense=0.80, box=1.6), dict(at=(2.6, -4.6, 33), push=(1.6, -4.2, -.8), spread=.8, size=(.35, 3.8), life=5, n=36, dense=0.67, box=.3, rise=-.05)], 6., hull=pad.R1)
    film.camera(n, FPS, eye, lambda i: A(0, 0, 13.4 + 27 * q(i)), {0: 27, n / FPS: 27}, lambda i: A(0, -4.8, 13 + 26 * q(i)), 8., 1.5, seed=13, roll=2.); return dict(n=n)
def s8(n):
    """Faster, past the lamps of the tower, over the top: the whole land."""
    q = q_(n, 1.35); a = lambda i: math.radians(-96 - 52 * q(i)); R = lambda i: 14.5 + 15.5 * q(i); eye = lambda i: A(R(i) * math.cos(a(i)), R(i) * math.sin(a(i)), 56 + 86 * q(i)); pad.Pad(n, key=.42, ev=.50, high=True); bpy.context.scene.render.motion_blur_shutter = .3; at = TIME(n, 4.); flakes(n, at, 62, 3, 160); vents(n, eye, 9., low=False); birds(n, (-20, -20, 118), 5)
    film.camera(n, FPS, eye, lambda i: A(3.5 * q(i), 0, 58 + 62 * q(i)), {0: 20, n / FPS: 23}, lambda i: A(0, -4, 60 + 66 * q(i)), 11., 1.7, seed=14, roll=-4); return dict(n=n)
def s9(n):
    """All of it, once: the hall you know as a ten-storey house beside it, and him."""
    q = q_(n, .7); eye = lambda i: A(-55 + 24 * q(i), -262 + 34 * q(i), 4.2 + 8 * q(i)); pad.Pad(n, lake=True); r = runner(looks_up(), TIME(n, 1.5), 180, (-19, -52, 0)); vents(n, eye, 12., k=1.1); birds(n, (-48, -190, 26), 8, 9); birds(n, (10, -120, 52), 9, 7)
    m, nt = M.new("ghosthouse"); P = M.pos(nt, "object"); x, y, z = M.xyz(nt, P); f = lambda v, s, w: M.math_(nt, "LESS_THAN", M.math_(nt, "FRACT", M.mul(nt, v, 1 / s)), w); win = M.mul(nt, M.math_(nt, "GREATER_THAN", M.math_(nt, "FRACT", M.mul(nt, z, 1 / 3.3)), .42), M.math_(nt, "GREATER_THAN", M.math_(nt, "FRACT", M.mul(nt, M.plus(nt, x, y), 1 / 2.6)), .38)); e = M.plus(nt, f(z, 3.3, .05), M.mul(nt, win, M.plus(nt, .20, M.mul(nt, M.math_(nt, "GREATER_THAN", add(nt, "ShaderNodeTexWhiteNoise", {0: M.vec(nt, M.math_(nt, "FLOOR", M.mul(nt, M.plus(nt, x, y), 1 / 2.6)), M.math_(nt, "FLOOR", M.mul(nt, z, 1 / 3.3)), 0)}).outputs["Value"], .55), .7))), .05)
    M.out(nt, add(nt, "ShaderNodeMixShader", {0: .62, 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: add(nt, "ShaderNodeEmission", {0: M.rgba("#F2A93B"), 1: M.mul(nt, e, .9)}).outputs[0]}).outputs[0]); m2 = M.glow("#F2A93B", 5.); b = Build("house", dict(g=m, l=m2)); H = 33; X0, Y0, W, D = -41, -30, 20, 14; b.place((X0, Y0, 0)); b.box("g", (0, 0, H / 2), (W, D, H), bevel=0); c4 = [(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)]
    for (a, c), (d, e_) in zip(c4, c4[1:] + c4[:1]): b.pipe("l", [(a, c, 0), (a, c, H)], .10, 6); [b.pipe("l", [(a, c, z_), (d, e_, z_)], .10, 6) for z_ in (.1, H)]; b.pipe("l", [(0, 0, H), (0, 0, H + 8.4)], .10, 6)
    b.done(); b = Build("you", dict(l=M.glow("#F2A93B", 9.))); b.pipe("l", [(-19 + 1.5 * math.cos(q2), -52 + 1.5 * math.sin(q2), .06) for q2 in np.linspace(0, 6.284, 40)], .09, 6); b.pipe("l", [(-19, -52, 3.4), (-19, -52, 45.)], .11, 8); b.done(); rim((-22, -60, 7), (-19, -52, 1), 1600, 1.5, (1, .8, .5))
    film.camera(n, FPS, eye, lambda i: A(-9, 0, 63), 47, None, None, 1.0, seed=16, roll=0., shake={.06: 1.1}); return dict(n=n, marks=lambda k: [("", (0, 0, pad.TOP + 2)), ("You", (-19, -52, 45.)), ("10-story building", (X0, Y0, H + 9))])
def lamp_post(at, h, over):
    """A real street-type lamp on a tall pole: for once the thing everybody knows the size of."""
    x, y = at; b = Build("post", dict(g=M.paint("#6f7b7a", .45, .5, .5, rust=.15), d=M.paint("#1b2224", .5, .4, .5), w=M.glow((1, .80, .50), 9.), a=M.paint("#c27f22", .4, .5, .5), c=M.surf("concrete", tint="#8a8c86", dirt=.5))); d = Vector((over[0] - x, over[1] - y, 0)); u = d.normalized()
    b.box("c", (x, y, .25), (1.2, 1.2, .5), bevel=.05); b.cyl("d", (x, y, .5), .34, .06, seg=32); b.pipe("g", [(x, y, .5), (x, y, 1.6)], .19, 24); b.pipe("g", [(x, y, 1.6), (x, y, h * .5), (x, y, h - 1.4)], .13, 24); b.pipe("g", [(x, y, h - 1.4), Vector((x, y, h - .4)) + u * .25, Vector((x, y, h + .05)) + u * .9, Vector((x, y, h + .15)) + d], .085, 20); b.box("d", (x + .13, y, 1.1), (.08, .16, .34), bevel=.01); b.box("a", (x, y, 2.2), (.30, .30, .22), bevel=.02)
    yaw = math.degrees(math.atan2(u.y, u.x)); c = Vector((x, y, h + .15)) + d; b.box("d", c + u * .35, (1.25, .40, .16), (0, 0, yaw), .06); b.box("g", c + u * .35 + Vector((0, 0, .09)), (.95, .30, .07), (0, 0, yaw), .03); [b.box("d", c + u * (.05 + .1 * k) + Vector((0, 0, .135)), (.02, .34, .07), (0, 0, yaw), .004) for k in range(7)]; b.box("w", c + u * .38 - Vector((0, 0, .085)), (1.0, .40, .02), (0, 0, yaw), bevel=0); b.ball("d", c - u * .15 + Vector((0, 0, .16)), .06, seg=12); b.ball("w", c + u * .38 - Vector((0, 0, .10)), .46, .42, 32); [setattr(o_, "visible_glossy", False) for o_ in b.done()]
    L = bpy.data.lights.new("lamp", "SPOT"); L.energy = 27000; L.color = (1, .78, .48); L.spot_size = math.radians(34); L.spot_blend = .35; L.shadow_soft_size = .25; o = link(bpy.data.objects.new("lamp", L)); o.visible_glossy = False; o.location = c + u * .38 - Vector((0, 0, .36)); o.rotation_euler = (Vector((0, -33., 0)) - o.location).to_track_quat("-Z", "Y").to_euler(); return c
def s10(n):
    """Hands on the helmet; then up along a lamp post, past its lamp, until he is an ant in the ring of its light."""
    q = lambda i: float(np.clip(film.ease({0: 0, .75: .06, 1.6: .60, n / FPS: .97}, max(0, i) / FPS)[0, 0], 0, 1)); eye = lambda i: A(-.35 - 2.3 * q(i), -30.6 + 2.4 * q(i), 1.30 + 23.8 * q(i) ** 1.30); P_ = (0, -33., 0); pad.Pad(n, key=.46, ev=.32, cables=9); bpy.context.scene.render.motion_blur_shutter = .28; r = runner(amazed(), TIME(n, .05), 180, P_); keyed(n, (0, -33, 1.4), (0, 1, 0), (-1, 0, 0), .8); not_floor(); lamp_post((2.7, -30.1), 18., (.75, -31.0)); pad.dropped([("paper", .50, -32.05, 30), ("radio", -.62, -32.45, -25), ("tape", -.40, -31.9, 0), ("wire", -.2, -32.15, 15), ("wrench", .95, -32.9, 20), ("paper", -1.3, -33.3, -50)], [("STAND", .62, -32.79, .19), ("CLEAR", .62, -32.55, .19)])
    crew(n, [(-3.2, -36.0, "gaze"), (-4.1, -36.8, "gaze"), (3.4, -37.4, "phone"), (4.4, -36.6, "gaze"), (1.6, -40.5, "talk", 70), (2.3, -40.2, "gaze"), (-7.5, -39.0, "gaze"), (8., -34., "tablet", 40), (-1., -42.5, "gaze"), (-9.5, -28.0, "gaze", -20), (10.5, -29.0, "point")], 6)
    film.camera(n, FPS, eye, lambda i: A(-.02 + .25 * q(i), -33.2 + 1.2 * q(i) ** 2, 1.52 - 1.0 * q(i)), {0: 27, n / FPS: 25}, lambda i: r.bone("head", i)[1], 2.8, 1.3, seed=18, roll=-1); return dict(n=n, head=head_of(r))
def model(col_scale=.165, hot=0.):
    c = hidden("mini"); pad.bells(c); b = Build("cut", dict(s=M.surf("brushed", dirt=.4, wear=.4, space="object"), t=M.paint("#17454d", .36, .5, .5, rust=.02, space="object"), c=M.paint("#b9b2a2", .42, .5, .3, rust=.02, space="object"), d=M.paint("#15191b", .55, .4, .3, rust=0), a=M.paint("#c27f22", .4, .5, .5, rust=0), g=M.glow((1, .66, .3), 4.))); Z = pad.Z0
    for i in range(48): a0, a1 = [math.radians(-150 + 262 * j / 48 + 140) for j in (i, i + 1)]; [b.sheet(m_, [(r_ * math.cos(a0), r_ * math.sin(a0), z0), (r_ * math.cos(a1), r_ * math.sin(a1), z0), (r_ * math.cos(a1), r_ * math.sin(a1), z1), (r_ * math.cos(a0), r_ * math.sin(a0), z1)]) for m_, r_, z0, z1 in (("c", 4.8, Z, Z + 5.2), ("s", 4.62, Z, Z + 5.2), ("a", 4.83, Z + 3.9, Z + 4.4), ("t", 4.83, Z + 2.4, Z + 3.9))]
    b.cyl("d", (0, 0, Z + .05), 4.7, .3, seg=96); [b.box("s", (2.4 * math.cos(a), 2.4 * math.sin(a), Z + .6), (4.6, .16, .8), (0, 0, math.degrees(a)), .03) for a in np.arange(12) * math.pi / 6]; b.cyl("s", (0, 0, Z + .3), .75, 4.6, seg=40)
    for k in range(18): a = 2 * math.pi * k / 18; b.pipe("s" if k % 3 else "a", [(.7 * math.cos(a), .7 * math.sin(a), Z + 3.8 - .1 * (k % 4)), (1.8 * math.cos(a + .1), 1.8 * math.sin(a + .1), Z + 3.2), (3.2 * math.cos(a + .2), 3.2 * math.sin(a + .2), Z + 1.9), (3.9 * math.cos(a + .2), 3.9 * math.sin(a + .2), Z + .3)], .13, 12)
    b.ball("t", (0, 0, Z + 5.2), 4.4, .30, 64); [b.pipe("g", [(4.9 * math.cos(2 * math.pi * i / 90), 4.9 * math.sin(2 * math.pi * i / 90), z) for i in range(91)], .035, 6) for z in (Z, Z + 5.2)]; [b.pipe("g", [(4.35 * math.cos(a), 4.35 * math.sin(a), Z + .7), (4.35 * math.cos(a), 4.35 * math.sin(a), Z + 4.9)], .05, 8) for a in np.arange(14) * math.pi / 7]; b.pipe("g", [(1.5 * math.cos(2 * math.pi * i / 60), 1.5 * math.sin(2 * math.pi * i / 60), Z + 4.6) for i in range(61)], .07, 8); b.done(c); return c
def held(n, c, at, turn, scale=.165):
    """The model hangs in the ring from four thin cables and turns."""
    o = instance(c, (at[0], at[1], at[2] - pad.Z0 * scale), 0, scale)
    for f in (-1, n + 1): o.rotation_euler = (0, 0, turn[0] + turn[1] * f / FPS); o.keyframe_insert("rotation_euler", frame=f)
    [setattr(k, "interpolation", "LINEAR") for fc in film.curves_of(o) for k in fc.keyframe_points]; b = Build("wire", dict(s=M.surf("brushed", dirt=.2))); [b.pipe("s", [(at[0] + 3.4 * scale * math.cos(a), at[1] + 3.4 * scale * math.sin(a), at[2] + 5.4 * scale), (at[0] + .2 * math.cos(a), at[1] + .2 * math.sin(a), 4.9)], .006, 6) for a in np.arange(4) * math.pi / 2 + .4]; b.cyl("s", (at[0], at[1], at[2] + 6.2 * scale), .016, 3.9, seg=16); b.done(); return o
def s11(n):
    """In the lab: 33 engines on a cable. He turns to us, one finger up."""
    q = q_(n); lab.Lab(n, seed=3, t0=1.); M._mats.pop("grate", None); held(n, model(), (-.45, -.55, .92), (.4, .5), .092); r = runner(leans_in(), TIME(n, .45), 0, (.50, .04, 0)); rim((-1.7, -2.0, 2.3), (.1, 0, 1.1), 60, .8, (1, .86, .66)); rim((1.9, 1.2, 2.2), (.3, 0, 1.3), 70, .6, (.6, .9, 1)); rim((-1.4, -1.2, .35), (-.4, -.3, 1.), 22, .4, (1, .7, .4))
    film.camera(n, FPS, lambda i: A(-.30 + .35 * q(i), -3.0 + .28 * q(i), 1.42), lambda i: A(.03, 0, 1.66), 26.5, lambda i: r.bone("head", i)[1], 2.4, 1.2, seed=21, roll=-2.5); no_eyes(); return dict(n=n, head=head_of(r))
def jets(n, at, lit, scale=1.):
    """33 blue-orange flames under the model; they catch from the middle outwards."""
    m, nt = M.new("jet"); P = M.pos(nt, "uv"); u, v, _ = M.xyz(nt, P); T = lab.clock(nt, n, FPS); f = M.noise(nt, M.vec(nt, M.mul(nt, u, 3), M.plus(nt, M.mul(nt, v, 2.2), M.mul(nt, T, 9)), 0), 2.2, 4); a = M.mul(nt, M.math_(nt, "POWER", M.ramp(nt, v, 1., .02), 1.7), M.plus(nt, .30, M.mul(nt, f, 1.2))); dia = M.math_(nt, "POWER", M.plus(nt, .5, M.mul(nt, M.math_(nt, "COSINE", M.mul(nt, v, 62)), .5)), 3); c = M.mix(nt, M.ramp(nt, v, 0, .34), (.50, .72, 1, 1), (1, .36, .08, 1)); lw = add(nt, "ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]; a = M.mul(nt, a, M.math_(nt, "POWER", M.inv(nt, lw), 1.3))
    M.out(nt, add(nt, "ShaderNodeAddShader", {0: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 1: add(nt, "ShaderNodeEmission", {0: c, 1: M.mul(nt, a, M.plus(nt, 3.2, M.mul(nt, dia, 6)))}).outputs[0]}).outputs[0]); m.cycles.emission_sampling = "NONE"; src = []
    for i, (x, y) in enumerate(pad.engine_places()):
        k, N_ = 20, 14; V = [(r_ * math.cos(2 * math.pi * j / k), r_ * math.sin(2 * math.pi * j / k), -z * 5.6) for z in np.linspace(0, 1, N_) for r_ in [.46 * (1 + .35 * math.sin(z * 4)) * (1 - z) ** .85 + .01] for j in range(k)]; F = [(a_ * k + j, a_ * k + (j + 1) % k, (a_ + 1) * k + (j + 1) % k, (a_ + 1) * k + j) for a_ in range(N_ - 1) for j in range(k)]; me = bpy.data.meshes.new("jet"); me.from_pydata(V, [], F); uv = me.uv_layers.new(name="UVMap"); L = np.array([(j_ / k + i * .37, a_ / (N_ - 1)) for a_ in range(N_ - 1) for j in range(k) for (a_, j_) in ((a_, j), (a_, j + 1), (a_ + 1, j + 1), (a_ + 1, j))], np.float32); uv.data.foreach_set("uv", L.ravel()); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(m); o = link(bpy.data.objects.new("jet", me)); o.location = (at[0] + x * scale, at[1] + y * scale, at[2] - 1.92 * scale); t = lit + .13 * math.hypot(x, y) / 1.4 + .02 * (i % 3); rr = np.random.default_rng(i)
        for f_ in range(-1, n + 1): u_ = np.clip((f_ / FPS - t) / .10, 0, 1); g = u_ * (1 + .45 * math.exp(-max(0, f_ / FPS - t) * 9)) * rr.uniform(.9, 1.1); o.scale = (scale * max(.001, u_), scale * max(.001, u_), scale * max(.001, g)); o.keyframe_insert("scale", frame=f_)
        src.append(o); o.visible_shadow = False
    return src
def s12(n):
    """They light: on his suit, on the floor, in his visor."""
    q = q_(n); lab.Lab(n, seed=3, t0=2.5); lit = .42; at = (-.40, -.62, 1.16); held(n, model(), at, (1.15, .5), .092); jets(n, at, lit, .092); r = runner(flinches(), TIME(n, .0), -20, (.52, .30, 0)); rim((1.9, 1.2, 2.2), (.4, 0, 1.3), 70, .6, (.6, .9, 1)); rim((-1.8, -2.2, 2.5), (.1, 0, 1.2), 26, .8, (1, .86, .66))
    L = bpy.data.lights.new("fire", "POINT"); L.color = (1, .55, .24); L.shadow_soft_size = .30; o = link(bpy.data.objects.new("fire", L)); o.location = (at[0], at[1], at[2] - .52); g = np.random.default_rng(2)
    for f in range(-1, n + 1): t = f / FPS - lit; L.energy = 0 if t < 0 else 95 * min(1, t / .25) * g.uniform(.86, 1.12) * (1 + .8 * math.exp(-max(0, t - .2) * 6)); L.keyframe_insert("energy", frame=f)
    fx.steam(n, FPS, lambda i: A(-.6, -3.2, .8), [dict(at=(at[0], at[1], .12), push=(0, 0, .1), spread=1.3, size=(.15, 1.0), life=2.2, n=60, dense=.22, box=.25)], 1.)
    film.camera(n, FPS, lambda i: A(-.75 + .45 * q(i), -3.05 + .22 * q(i), .62 + .10 * q(i)), lambda i: A(.06, 0, 1.55), 26, lambda i: r.bone("head", i)[1], 2.6, 1.2, seed=22, roll=2.5, shake={lit + .05: .5}); no_eyes(); return dict(n=n, head=head_of(r))
def s13(n):
    """The first stage comes home: legs down, fire on the concrete, dust in a ring, and it stands."""
    q = q_(n); p_ = pad.Pad(n, stand=False, near=False, key=.8); col = hidden("booster"); pad.rocket(col, legs=1., stage=True); o = instance(col, (0, 0, 0)); down = 6.42; z = lambda f: -down + 1.72 * 0 + 15.5 * max(0, 1 - (f + 1) / (n - 14)) ** 1.55 - .20 * math.sin(max(0, f - n + 15) * .75) * math.exp(-max(0, f - n + 15) * .30) * (f > n - 15)
    for f in range(-1, n + 1): o.location = (0, 0, z(f)); o.rotation_euler = (math.radians(2.2 * max(0, 1 - f / (n - 16)) ** 1.3), math.radians(-3. * max(0, 1 - f / (n - 15)) ** 1.4), 0); o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    ql = q_(n - 9); eye = lambda i: A(-27 + 4 * q(i), -41 + 3 * q(i), 4.7 + .5 * q(i)); off = n - 13
    m, nt = M.new("plume"); u, v, _ = M.xyz(nt, M.pos(nt, "uv")); T = lab.clock(nt, n, FPS); f = M.noise(nt, M.vec(nt, M.mul(nt, u, 6), M.plus(nt, M.mul(nt, v, -1.6), M.mul(nt, T, 7)), M.mul(nt, T, .8)), 2., 7, .62, .4); lw = add(nt, "ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]; a = M.mul(nt, M.ramp(nt, v, 1.05, .10), M.ramp(nt, f, .22, .66), M.math_(nt, "POWER", M.inv(nt, lw), 1.6)); c = M.mix(nt, M.ramp(nt, M.plus(nt, v, M.mul(nt, f, .3)), .1, .85), (1, .78, .50, 1), (1, .27, .05, 1)); M.out(nt, add(nt, "ShaderNodeAddShader", {0: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 1: add(nt, "ShaderNodeEmission", {0: c, 1: M.mul(nt, a, 20)}).outputs[0]}).outputs[0]); m.cycles.emission_sampling = "NONE"
    k, N_, X = 48, 40, []
    for f_ in range(-1, n + 1):
        top = pad.Z0 - 1.9 + z(f_); on = np.clip((off - f_) / 4, 0, 1); L_ = 17. * (.25 + .75 * on); V = []
        for z_ in np.linspace(0, 1, N_):
            d_ = L_ * z_; h = top - d_; spread = max(0, .35 - h) if h < .35 else 0; rad = (1.75 + 1.5 * z_) * (.15 + .85 * on) + spread * 1.1; V += [(rad * math.cos(2 * math.pi * j / k), rad * math.sin(2 * math.pi * j / k), max(h, .30 + .05 * spread) if on > 0 else -5) for j in range(k)]
        X.append(V)
    F = [(a_ * k + j, a_ * k + (j + 1) % k, (a_ + 1) * k + (j + 1) % k, (a_ + 1) * k + j) for a_ in range(N_ - 1) for j in range(k)]; me = bpy.data.meshes.new("plume"); me.from_pydata(X[0], [], F); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array([(j_ / k, a_ / (N_ - 1)) for a_ in range(N_ - 1) for j in range(k) for (a_, j_) in ((a_, j), (a_, j + 1), (a_ + 1, j + 1), (a_ + 1, j))], np.float32).ravel()); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(m); pl = link(bpy.data.objects.new("plume", me)); actor.cached(pl, np.array(X, np.float32), -1); pl.visible_shadow = False
    L = bpy.data.lights.new("fire", "POINT"); L.color = (1, .52, .20); L.shadow_soft_size = 1.6; lo = link(bpy.data.objects.new("fire", L)); g = np.random.default_rng(4)
    for f_ in range(-1, n + 1): lo.location = (0, 0, max(3.4, pad.Z0 - 5 + z(f_))); L.energy = 80000 * (max(5., pad.Z0 - 5 + z(f_)) / 6) ** 2 * np.clip((off - f_) / 4, 0, 1) * g.uniform(.85, 1.12); lo.visible_glossy = False; lo.keyframe_insert("location", frame=f_); L.keyframe_insert("energy", frame=f_)
    S = [dict(at=(9 * math.cos(a_), 9 * math.sin(a_), .5), push=(19 * math.cos(a_), 19 * math.sin(a_), .5), spread=1.6, size=(.9, 5.2), life=2.6, n=64, dense=2.4, box=1.4, rise=.45) for a_ in np.arange(14) * 2 * math.pi / 14]; fx.steam(n, FPS, eye, S, 5., look=(.80, .66, .54), light=.20)
    for p, to, e, c_ in ((A(-31, -9, .8), (0, 0, 9), 120000, (1, .84, .62)), (A(15, -22, .8), (0, 0, 14), 110000, (.72, .88, 1)), (A(-44, -20, 1.), (0, 0, 40), 300000, (1, .9, .76))):          # floodlights from the ground: the legs and the engines are the point of this shot
        L2 = bpy.data.lights.new("low", "SPOT"); L2.energy = e; L2.color = c_; L2.spot_size = math.radians(58); L2.spot_blend = .8; L2.shadow_soft_size = .6; o2 = link(bpy.data.objects.new("low", L2)); o2.location = p; o2.rotation_euler = (Vector(to) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    col_ = bpy.data.collections.new("no dust"); [col_.objects.link(o_) for o_ in bpy.context.scene.objects if o_.name.startswith("steam")]          # the floodlights stand in the dust: they would burn holes in it
    for c_ in col_.collection_objects: c_.light_linking.link_state = "EXCLUDE"
    for o_ in bpy.context.scene.objects:
        if o_.type == "LIGHT" and not o_.name.startswith("fire"): o_.light_linking.receiver_collection = col_
    w_ = A(.55, .835, 0); s_ = A(.835, -.55, 0); at0 = A(-27, -41, 0); crew(n, [(*(at0 + w_ * d_ + s_ * x_)[:2], ac) for d_, x_, ac in ((8.6, -1.9, "shock"), (9.6, -1.0, "cheer"), (10.4, 1.9, "cheer"), (9.0, 2.9, "phone"), (13., -3.4, "shock"), (14.5, .9, "cheer"))], 2, 146)
    at_ = TIME(n, 0); [fx.spray(at_, t_, (3 * math.cos(a_), 3 * math.sin(a_), .1), (13 * math.cos(a_), 13 * math.sin(a_), 5.), 34, (3, 3, 2.5), (.012, .05), "spark", seed=100 + int(a_ * 10) + int(t_ * 50)) for a_ in np.arange(6) * math.pi / 3 - 1.2 for t_ in (-.3, .15)]
    film.camera(n, FPS, eye, lambda i: A(0, 0, 24. - 18.6 * ql(min(i, n - 9))), {0: 22, n / FPS: 26}, None, None, 2.2, seed=24, roll=-2, shake={(n - 14) / FPS: .8}); return dict(n=n)
def s14(n):
    """He tells us, one arm up at it; it stands there behind him, breathing."""
    q = q_(n); eye = lambda i: A(1.95 - 2.05 * q(i), -41.05 + .30 * q(i), 1.16 + .10 * q(i)); pad.Pad(n); r = runner(tells(), TIME(n, .25), 0, (.35, -37.9, 0)); crew(n, [(-2.3, -34.2, "gaze"), (-3.3, -34.9, "talk", -70), (3.2, -32.5, "gaze"), (-1.2, -30.5, "phone"), (4.4, -33.4, "point"), (-5.6, -31.5, "tablet", 160), (2.0, -28.6, "gaze")], 10); vents(n, eye, 15.); keyed(n, (.35, -37.9, 1.3), (0, -1, 0), (1, 0, 0), 1.35)
    film.camera(n, FPS, eye, lambda i: A(.30 + .06 * q(i), -37.4, 1.46 + .06 * q(i)), 33, lambda i: r.bone("head", i)[1], 3.2, 1.2, seed=26, roll=1.); return dict(n=n, head=head_of(r))
SHOTS = {i: globals()["s%d" % i] for i in range(15)}
WHERE = {i: "lab" if i in (11, 12) else "pad" for i in range(15)}
WEIGHT = {0: 1.2, 1: 1.0, 2: 1.0, 3: 1.7, 4: .7, 5: .9, 6: 1.6, 7: 4.9, 8: .8, 9: .45, 10: .7, 11: 1.1, 12: 2.1, 13: 2.8, 14: 1.6}          # how long a frame takes (measured, x 100 s at half size)
