"""The hero sports video: every shot staged, acted and filmed by hand.

shot(i, tl) builds the scene of one shot and returns a dict: n frames, and for
the overlay a `label` (frame → point) and `head` (frame → point, radius)."""
import math, bpy, numpy as np
from mathutils import Vector
import mat as M, actor, folk, fx, film, stadium
from moves import *
from build import *
FPS = 24
even = lambda a, b, n: a + (b - a) * np.arange(-1, n + 1) / FPS if b is None else np.linspace(a, b, n + 2)
def ramp(points, n):
    """{frame: moment} → the moment every frame shows; speed changes are smooth."""
    ks = np.array(sorted(points), float); return film.curve(ks, np.array([[points[int(k)]] for k in ks], float), np.arange(-1, n + 1).astype(float), True)[:, 0] + np.minimum(0, np.arange(-1, n + 1)) * 1e-3 + np.maximum(0, np.arange(-1, n + 1) - ks[-1]) * 1e-3
class Path:
    """His run as a line on the field: where he is, where his feet land."""
    def __init__(s, body, start, yaw, **kw): s.b, s.p, s.yaw, s.R, s.kw = body, A(*start, 0), yaw, rz(yaw), kw; s.d = s.R @ A(0, -1, 0); s.side = s.R @ A(1, 0, 0)
    def at(s, t): return s.p + s.d * s.kw["v"] * t
    def steps(s, a, b):
        k = s.kw; to = TOE_OFF + (.03 if k["v"] < 6 else 0)
        for S, d in (("R", 0), ("L", .5)):
            for j in range(int(math.floor(a * k["freq"] + k.get("ph0", 0) + d)) , int(math.ceil(b * k["freq"] + k.get("ph0", 0) + d)) + 1):
                t = (j - k.get("ph0", 0) - d) / k["freq"]
                if a - .3 < t < b: f = gait(s.b, np.array([t + .01]), **k)["f" + S][0]; yield t, t + to / k["freq"], s.R @ A(f[0], f[1] - .06, 0) + s.p
    def turf(s, at, a, b, seed=1, amount=1.):
        """Grass and soil fly where he lands and, more, where he pushes off."""
        for j, (t0, t1, p) in enumerate(s.steps(a, b)):
            fx.spray(at, t0 + .02, p, s.d * .7 + A(0, 0, .8), int(70 * amount), (.7, .7, .7), (.004, .015), "turf", 0, seed + j * 5); fx.spray(at, t1 - .02, p, -s.d * 2.6 + A(0, 0, 2.4), int(240 * amount), (.9, .9, .9), (.004, .017), "turf", 0, seed + j * 5 + 1); fx.spray(at, t1 - .02, p, -s.d * 2.2 + A(0, 0, 2.1), int(60 * amount), (.8, .8, .8), (.002, .0075), "clod", 0, seed + j * 5 + 2)
def star(n, at, path, ball="R", rival=False, look=(0, -14, 1.5), dur=3., wear="football"):
    r = actor.Runner(bpy.context.scene, wear, rival=rival); p = runner_take(r.pup, dur, ball=ball, look=look, **path.kw); r.act(lambda T: heading(r.pup.play(p, T), path.yaw, path.p), at, 0)
    if ball: b = fx.football(); fx.put(b, fx.carry(b, r, ball, n))
    return r
def head_of(r): return lambda i: (r.bone("head", i)[1] + r.bone("head", i)[0] @ A(0, -.01, .12), .16)
def night(n, focus, mood="tense", key=.8, sky=1., haze=None, shafts=.05, **kw):
    st = stadium.Stadium(n, focus, mood=mood, **kw); stadium.flood(st, focus, key); stadium.shafts(st, focus, shafts); film.lens(**(dict(haze=haze) if haze else {})); return st
def rim(p, to, e, size=1.2, col=(1, .95, .86), follow=None):
    L = bpy.data.lights.new("rim", "AREA"); L.energy = e; L.size = size; L.color = col; o = link(bpy.data.objects.new("rim", L)); o.location = p; o.rotation_euler = (Vector(to) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; return o
B0 = None
def body():
    global B0; B0 = B0 or Puppet(actor.D["bones"], actor.D["sole"]); return B0

# ── on the field ──
def s0(n):
    """Straight at us, out of the pack, somebody on his heels."""
    at = .30 + even(0, None, n) if False else .30 + np.arange(-1, n + 1) / FPS; P = Path(body(), (6.0, 4.0), 40, freq=1.95, v=7.4, ph0=.1, lean=12); night(n, (11, -1.5), "wild", near=True, grass=9.5); r = star(n, at, P); P.turf(at, .0, 2.0)
    for (x, y), q in (((3.4, 6.6), dict(freq=1.9, v=7.1, ph0=.42, lean=13)), ((7.3, 8.4), dict(freq=2.0, v=7.2, ph0=.77, lean=12))): C = Path(body(), (x, y), 42, **q); star(n, at, C, None, True); C.turf(at, .2, 1.9, 40, .5)
    f = lambda t: P.at(t); T = lambda i: .30 + i / FPS
    film.camera(n, FPS, lambda i: f(T(i)) + P.d * (4.3 - 1.75 * film.ease({0: 0, n: 1}, i)[0, 0]) + P.side * (.75 - .5 * i / n) + A(0, 0, .55 + .30 * i / n), lambda i: f(T(i)) + P.d * .25 + A(0, 0, 1.08 + .10 * i / n), 30, lambda i: r.bone("head", i)[1], 2.2, 1.5, seed=2, roll=2.); return dict(n=n, head=head_of(r))
def s1(n):
    """The board, over the heads of the people who can hardly look."""
    st = night(n, (0, -30), "tense", near=False, grass=0, haze=(12, 220, .26, (.030, .078, .095))); r = np.random.default_rng(4)
    for i, (nm, ac, x, y, z) in enumerate((("m1", "cheer", -1.35, .2, 0), ("f1", "shock", .25, .55, -.08), ("m2", "clap", 1.55, .1, .03), ("m5", "phone", -.55, -1.1, -.36), ("f2", "shout", .95, -1.0, -.36), ("m3", "point", -2.3, -.9, -.36), ("m6", "cheer", 2.5, -.8, -.36))): q = folk.person(nm, ac, n, FPS, 40 + i * 9, fine=1, dye=["#2c7a84", "#17454d"] if i % 2 else ["#24292c"]); o = q.objs[0]; o.location = (x + 3.6, -37.5 + y, 1.1 + z); o.rotation_euler = (0, 0, r.uniform(-.2, .2))
    Build("rail", st.m).box("conc", (0, -40.2, .35), (14, .3, 1.7)).pipe("steel", [(-7, -40.2, 1.35), (7, -40.2, 1.35)], .035).done(); rim((4, -45, 9), (0, -38, 2), 700, 3, (1, .72, .42))
    film.camera(n, FPS, {0: (4.6, -32.6, 2.15), n / FPS: (3.9, -34.3, 2.55)}, {0: (.4, -79, 17.5), n / FPS: (0, -79, 19.8)}, {0: 40, n / FPS: 50}, lambda i: (0, -79, 20), 4., 1.3, seed=5, roll=-1.5); return dict(n=n)
def s2(n):
    """Beside him along the sideline; time stretches when the foot digs in to cut."""
    at = ramp({0: .10, 20: .86, 40: 1.14, n: 1.72}, n); P = Path(body(), (18.8, 9.5), 4, freq=1.9, v=7.5, ph0=.05, lean=11); night(n, (19.5, 1), "tense", grass=10.5); r = star(n, at, P); P.turf(at, -.1, 2.0); C = Path(body(), (15.6, 12.6), 9, freq=1.97, v=7.55, ph0=.5, lean=13); star(n, at, C, None, True); C.turf(at, 0, 1.9, 60, .5)
    c = lambda i: P.at(at[i + 1]); film.camera(n, FPS, lambda i: c(i) + A(-3.75 + .5 * i / n, -1.1 + 1.5 * i / n, .62 + .15 * math.sin(i / n * 3)), lambda i: c(i) + A(.15, -.28, .96), {0: 32, n / FPS: 38}, lambda i: r.bone("spine03", i)[1], 2.4, 1.3, seed=3, roll=-1.2); return dict(n=n, head=head_of(r))
def s3(n):
    """Low behind him: the white line and the whole stand rush closer; the other one comes from the left."""
    at = .16 + np.arange(-1, n + 1) / FPS * .62; P = Path(body(), (11.3, -.6), 74, freq=1.92, v=7.6, ph0=.2, lean=12); st = night(n, (19, -2), "tense", grass=9.5); r = star(n, at, P); P.turf(at, -.1, 1.9)
    C = Path(body(), (21.8, 10.4), -8, freq=1.95, v=6.9, ph0=.55, lean=14); star(n, at, C, None, True, look=(0, -9, .9)); C.turf(at, -.1, 1.9, 60, .6)
    c = lambda i: P.at(at[i + 1]); film.camera(n, FPS, lambda i: c(i) - P.d * (2.9 - .55 * i / n) + P.side * (-.55 + .5 * i / n) + A(0, 0, .42 + .22 * i / n), lambda i: c(i) + P.d * .9 + A(0, 0, 1.12), {0: 26, n / FPS: 30}, lambda i: r.bone("spine03", i)[1], 2.8, 1.6, seed=8, roll=1.6); return dict(n=n, head=head_of(r))
HERE, YAW = A(21.6, -2.6, 0), 74.
def hit(n, at, focus=True, mood="tense", grass=6.5, **kw):
    """The tackle, on the same spot of the field in every shot that shows it. → set, him, the other, the place of the foot"""
    X, Y = tackled(body()).XY; R = rz(YAW); off = HERE - R @ A(X, Y, 0); st = night(n, (HERE[0] - 1, HERE[1]), mood, grass=grass, **kw); a = actor.Runner(bpy.context.scene, "football"); b = actor.Runner(bpy.context.scene, "football", rival=True); a.act(lambda T: heading(crash(body_(a), T)[0], YAW, off), at, 0); b.act(lambda T: heading(crash(body_(a), T)[1], YAW, off), at, 0)
    ball = fx.football(); ps = fx.carry(ball, a, "R", n); t1 = HIT + .10; j = int(np.searchsorted(at, t1)); fwd = R @ A(0, -1, 0)
    if j < len(at):
        p0 = (ps[min(j, len(ps) - 1)][0] if at[0] < t1 else HERE + fwd * .75 + A(0, 0, 1.12)); R0 = ps[min(j, len(ps) - 1)][1]; loose = bounce(p0, fwd * 4.6 + R @ A(-1.3, 0, 0) + A(0, 0, 1.5), at - t1, R0); ps = [ps[i] if at[i] <= t1 else loose[i] for i in range(len(at))]
    fx.put(ball, ps); feet = HERE.copy(); kick = fwd * 1.5 + A(0, 0, 1.5)
    fx.spray(at, HIT - .035, feet, fwd * 1.2 + A(0, 0, 1.1), 260, (.8, .8, .7), (.004, .016), "turf", 0, 3); fx.spray(at, HIT + .06, feet, kick, 420, (1.1, 1.1, .9), (.004, .018), "turf", 0, 4); fx.spray(at, HIT + .06, feet, kick * .8, 130, (.9, .9, .8), (.002, .009), "clod", 0, 5); fx.spray(at, HIT + .42, HERE + fwd * 1.5, fwd * 1.7 + A(0, 0, 1.4), 420, (1., 1., .8), (.004, .017), "turf", 0, 6); fx.spray(at, HIT + .55, HERE + fwd * 2.0, fwd * 1.4 + A(0, 0, 1.2), 260, (1., 1., .8), (.004, .016), "turf", 0, 7); fx.spray(at, HIT + .05, HERE + A(0, 0, .55), fwd * 1.1 + A(0, 0, 1.6), 60, (1.2, 1.2, 1.), (.002, .0045), "drop", 0, 8); return st, a, b
def body_(who): return who.pup
def bounce(p, v, ts, R0):
    """A ball let go: flies, hits the grass on its nose, hops oddly, rolls out."""
    out, p, v, w, R, t = [], np.array(p, float), np.array(v, float), A(5, 9, 2.), np.array(R0, float), 0.
    r = np.random.default_rng(3); h = 1 / 480; todo = sorted(range(len(ts)), key=lambda i: ts[i]); res = [None] * len(ts)
    for i in todo:
        while t < ts[i]:
            t += h; v[2] -= 9.81 * h; p = p + v * h; a = np.linalg.norm(w); R = axis_rot(w / a, np.degrees(a * h)) @ R if a > 1e-6 else R; low = p[2] - (.086 + (.142 - .086) * abs(R[2, 1]))
            if low < .02 and v[2] < 0: p[2] -= low - .02; vz = -v[2]; v = v * [.80, .80, 0] + r.normal(0, .5, 3) * [1, 1, 0] * min(1, vz); v[2] = vz * .55 if vz > .5 else 0; w = w * .7 + r.normal(0, 4, 3) * min(1, vz)
            if v[2] == 0: v = v * (1 - 1.4 * h); w = w * (1 - 2.2 * h)
        res[i] = (p.copy(), R.copy())
    return res
def s4(n):
    """The dive. Real speed until the shoulder lands, then time almost stops."""
    at = ramp({0: .40, 20: .94, 34: 1.075, n: 1.235}, n); st, a, b = hit(n, at); D = rz(YAW) @ A(0, -1, 0); X = rz(YAW) @ A(1, 0, 0); c = lambda i: np.array([*a.bone("root", i)[1][:2], 0]) * .55 + (HERE - D * .4) * .45
    film.camera(n, FPS, lambda i: c(i) + X * (3.3 - .8 * film.ease({0: 0, n: 1}, i)[0, 0]) + D * (1.75 + .55 * i / n) + A(0, 0, .62 - .22 * i / n), lambda i: c(i) + A(0, 0, .86 - .20 * i / n), {0: 30, n / FPS: 36}, lambda i: a.bone("lowerleg01.R", i)[1], 2.8, 1.4, seed=6, roll=-2.5, shake={34 / FPS: .9}); return dict(n=n, head=head_of(a))
def s6(n):
    """Down in the grass: the shoe bites, soil lifts, the foot stays."""
    at = ramp({0: HIT - .075, 10: HIT - .012, n: HIT + .115}, n); st, a, b = hit(n, at, grass=3.2); D = rz(YAW) @ A(0, -1, 0); X = rz(YAW) @ A(1, 0, 0); f = HERE - D * .02
    film.camera(n, FPS, lambda i: f + X * (.74 - .12 * i / n) + D * (.55 - .34 * i / n) + A(0, 0, .115 + .02 * i / n), lambda i: f + D * .03 + A(0, 0, .125 + .03 * i / n), 40, lambda i: a.bone("foot.R", i)[1], 5.6, .8, seed=7, roll=1.5, shake={10 / FPS: .5}); rim(f + D * 1.0 - X * .9 + A(0, 0, .9), f, 22, .4); return dict(n=n)
def s9(n):
    """Rolling on his back, both hands on the ankle; help is already running."""
    at = 1.95 + np.arange(-1, n + 1) / FPS * .72; st, a, b = hit(n, at, mood="hush", grass=6); D = rz(YAW) @ A(0, -1, 0); X = rz(YAW) @ A(1, 0, 0); c = HERE + D * 2.35; helper(n, at, c); q = lambda i: film.ease({0: 0, n: 1}, i)[0, 0]
    film.camera(n, FPS, lambda i: c - X * (2.35 - .35 * q(i)) + D * (-.9 + 1.0 * q(i)) + A(0, 0, .42 + .10 * q(i)), lambda i: c + A(0, 0, .42), 34, lambda i: a.bone("wrist.R", i)[1], 2.6, 1.4, seed=9, roll=-1.); return dict(n=n, head=head_of(a))
def s10(n):
    """Closer, from the other side: the hands, then the head going back."""
    at = 3.0 + np.arange(-1, n + 1) / FPS * .62; st, a, b = hit(n, at, mood="hush", grass=5); D = rz(YAW) @ A(0, -1, 0); X = rz(YAW) @ A(1, 0, 0); c = HERE + D * 2.35; helper(n, at, c)
    film.camera(n, FPS, lambda i: c - X * (1.15 - .15 * i / n) - D * (1.35 - .1 * i / n) + A(0, 0, .72), lambda i: a.bone("foot.R", 0)[1] * .5 + a.bone("head", 0)[1] * .5 + A(0, 0, .02), 38, lambda i: a.bone("wrist.L", i)[1], 2.4, 1.2, seed=10, roll=2.); return dict(n=n, head=head_of(a))
def helper(n, at, c):
    """Someone from the staff, bag in hand, sprinting in from the line."""
    for nm, dye, start, yaw, kw in (("m3", ["#17454d"], c + A(6.2, 2.8, 0), None, dict(freq=1.6, v=4.4, ph0=.3, lean=9)), ("f1", ["#17454d", "#24292c"], c + A(7.6, 4.0, 0), None, dict(freq=1.55, v=4.2, ph0=.75, lean=8))):
        to = c - start; yaw = math.degrees(math.atan2(to[0], -to[1])); w = actor.Person(nm, dye=dye, fine=1); p = runner_take(w.pup, 3, look=(0, -5, .6), **kw); R = rz(yaw); w.act(lambda T, w=w, p=p: heading(w.pup.play(p, T), yaw, start), at - at[0], 0, pre=0)
SHOTS = {0: s0, 1: s1, 2: s2, 3: s3, 4: s4, 6: s6, 9: s9, 10: s10}
