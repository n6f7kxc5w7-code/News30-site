"""The hero sports video: every shot staged, acted and filmed by hand.

shot(i, tl) builds the scene of one shot and returns a dict: n frames, and for
the overlay a `label` (frame → point) and `head` (frame → point, radius)."""
import math, bpy, numpy as np
from mathutils import Vector
from bl import add
import mat as M, actor, folk, fx, film, stadium, foot, lab
from moves import *
from build import *
FPS = 24
even = lambda a, b, n: a + (b - a) * np.arange(-1, n + 1) / FPS if b is None else np.linspace(a, b, n + 2)
def ramp(points, n, start=0, end=0):
    """{frame: moment} → the moment every frame shows; speed changes are smooth.
    start, end: how fast it already goes at the cut (1 = real time); 0 = out of, or into, a standstill."""
    points = dict(points); t0, t1 = points[0], points[n]
    if start: points[-12] = t0 - 12 / FPS * start
    if end: points[n + 12] = t1 + 12 / FPS * end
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
def helm(r, n):
    """The other player's helmet: plain, in his own colour, fixed to the head."""
    import locker
    o = locker.helmet((0, 0, 0), (0, 0, 0), "#a4523c", "#e4ddcd", worn=True); o.scale = (.94,) * 3; o.rotation_mode = "QUATERNION"; c = A(*actor.D["head"][0]) - A(*actor.D["bones"]["head"]["head"]); fx.put(o, [(p + R @ (c + A(0, -.004, .012)), R) for R, p in (r.frames[i]["head"] for i in range(n + 2))]); return o
def star(n, at, path, ball="R", rival=False, look=(0, -14, 1.5), dur=3., wear="football"):
    r = actor.Runner(bpy.context.scene, wear, rival=rival); p = runner_take(r.pup, dur, ball=ball, look=look, **path.kw); r.act(lambda T: heading(r.pup.play(p, T), path.yaw, path.p), at, 0)
    if ball: b = fx.football(); fx.put(b, fx.carry(b, r, ball, n))
    if rival: helm(r, n)
    return r
def head_of(r): return lambda i: (r.bone("head", i)[1] + r.bone("head", i)[0] @ A(0, -.01, .12), .16)
def night(n, focus, mood="tense", key=.8, sky=1., haze=None, shafts=.05, late=True, **kw):          # late: the board has ticked on to 1:09 (from the third shot)
    st = stadium.Stadium(n, focus, mood=mood, **kw); [setattr(o, "hide_render", k != 1) for k, o in enumerate(st.clock) if late]; stadium.flood(st, focus, key); stadium.shafts(st, focus, shafts); film.lens(**(dict(haze=haze) if haze else {})); return st
def rim(p, to, e, size=1.2, col=(1, .95, .86), follow=None):
    L = bpy.data.lights.new("rim", "AREA"); L.shape = "DISK"; L.energy = e; L.size = size; L.color = col; o = link(bpy.data.objects.new("rim", L)); o.location = p; o.rotation_euler = (Vector(to) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; return o
def glued(n, p, to, e, size=1.4, col=(1, .93, .84)):
    """A lamp carried along with him, so he always stands out from what is behind."""
    o = rim((0, 0, 3), (0, 0, 0), e, size, col); o.rotation_mode = "QUATERNION"; last = None
    for f in range(-1, n + 1): a, b = Vector(p(f)), Vector(to(f)); q = (b - a).to_track_quat("-Z", "Y"); q = -q if last and last.dot(q) < 0 else q; last = q; o.location = a; o.rotation_quaternion = q; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
    return o
def lit(n, c, front, side, k=1.):
    """Key from the front and one side, a cool edge from behind (vivid.py: an orange one, and a blue one opposite). front, side: unit vectors."""
    glued(n, lambda i: c(i) + front * 2.6 + side * 2.2 + A(0, 0, 2.6), lambda i: c(i) + A(0, 0, 1.2), 150 * k, 1.6).data.name = "key"; glued(n, lambda i: c(i) - front * 2.8 - side * 2.0 + A(0, 0, 2.4), lambda i: c(i) + A(0, 0, 1.3), 210 * k, .9, (.72, .88, 1)).data.name = "edge"
    glued(n, lambda i: c(i) - front * 2.4 + side * 2.5 + A(0, 0, 2.0), lambda i: c(i) + A(0, 0, 1.2), 0, .8).data.name = "edge2"          # off in the plain look; vivid.py turns it on in the opposite colour
B0 = None
def body():
    global B0; B0 = B0 or Puppet(actor.D["bones"], actor.D["sole"]); return B0

# ── on the field ──
def s0(n):
    """Straight at us, out of the pack, somebody on his heels."""
    at = .30 + even(0, None, n) if False else .30 + np.arange(-1, n + 1) / FPS; P = Path(body(), (6.0, 4.0), 40, freq=1.95, v=7.4, ph0=.1, lean=12); night(n, (11, -1.5), "wild", late=False, near=True, grass=9.5); r = star(n, at, P); P.turf(at, .0, 2.0)
    for (x, y), q in (((3.4, 6.6), dict(freq=1.9, v=7.1, ph0=.42, lean=13)), ((7.3, 8.4), dict(freq=2.0, v=7.2, ph0=.77, lean=12))): C = Path(body(), (x, y), 42, **q); star(n, at, C, None, True); C.turf(at, .2, 1.9, 40, .5)
    f = lambda t: P.at(t); T = lambda i: .30 + i / FPS
    lit(n, lambda i: f(T(i)), P.d, P.side); film.camera(n, FPS, lambda i: f(T(i)) + P.d * (3.15 - 1.15 * film.ease({0: 0, n: 1}, i)[0, 0]) + P.side * (.75 - .5 * i / n) + A(0, 0, .42 + .30 * i / n), lambda i: f(T(i)) + P.d * .25 + A(0, 0, .98 + .10 * i / n), 30, lambda i: r.bone("head", i)[1], 2.2, 1.5, seed=2, roll=2.); return dict(n=n, head=head_of(r))
def s1(n):
    """The board, over the heads of the people who can hardly look."""
    st = night(n, (0, -30), "tense", late=False, near=False, grass=0, haze=(12, 220, .26, (.030, .078, .095)), posts=False); r = np.random.default_rng(4); c0, c1 = st.clock          # a second goes by
    for o, on in ((c0, (0, 13)), (c1, (13, n + 2))): [(setattr(o, "hide_render", not on[0] <= f < on[1]), o.keyframe_insert("hide_render", frame=f)) for f in (-1, 0, 13)]
    for i, (nm, ac, x, y, z) in enumerate((("m1", "cheer", -1.35, .2, 0), ("f1", "shock", .25, .55, -.08), ("m2", "clap", 1.55, .1, .03), ("m5", "phone", -.55, -1.1, -.36), ("f2", "shout", .95, -1.0, -.36), ("m3", "point", -2.3, -.9, -.36), ("m6", "cheer", 2.5, -.8, -.36))): q = folk.person(nm, ac, n, FPS, 40 + i * 9, fine=1, dye=["#2c7a84", "#17454d"] if i % 2 else ["#24292c"]); o = q.objs[0]; o.location = (x + 3.6, -37.5 + y, 1.1 + z); o.rotation_euler = (0, 0, r.uniform(-.2, .2))
    Build("rail", st.m).box("conc", (0, -40.2, .35), (14, .3, 1.7)).pipe("steel", [(-7, -40.2, 1.35), (7, -40.2, 1.35)], .035).done(); rim((4, -45, 9), (0, -38, 2), 700, 3, (1, .72, .42))
    film.camera(n, FPS, {0: (4.5, -34.0, 2.40), n / FPS: (3.9, -35.0, 2.62)}, {0: (.4, -79, 15.4), n / FPS: (0, -79, 17.6)}, {0: 40, n / FPS: 50}, lambda i: (0, -79, 20), 4., 1.3, seed=5, roll=-1.5); return dict(n=n)
def s2(n):
    """Beside him along the sideline; time stretches when the foot digs in to cut."""
    at = ramp({0: .10, 20: .86, 40: 1.14, n: 1.66}, n, 1., .95); P = Path(body(), (18.8, 9.5), 4, freq=1.9, v=7.5, ph0=.05, lean=11); night(n, (19.5, 1), "tense", grass=10.5); r = star(n, at, P); P.turf(at, -.1, 2.0); C = Path(body(), (15.6, 12.6), 9, freq=1.97, v=7.55, ph0=.5, lean=13); star(n, at, C, None, True); C.turf(at, 0, 1.9, 60, .5)
    c = lambda i: P.at(at[i + 1]); lit(n, c, A(-1, 0, 0), P.d, .8); film.camera(n, FPS, lambda i: c(i) + A(-3.35 + .45 * i / n, -1.25 + 1.7 * i / n, .24 + .10 * math.sin(i / n * 3)), lambda i: c(i) + A(.15, -.22, .80), {0: 30, n / FPS: 35}, lambda i: r.bone("spine03", i)[1], 2.4, 1.3, seed=3, roll=-1.2); return dict(n=n, head=head_of(r))
def s3(n):
    """Low behind him: the white line and the whole stand rush closer; the other one comes from the left."""
    at = ramp({0: .16, 26: .98, n: 1.52}, n, .9, .5); P = Path(body(), (11.3, -.6), 74, freq=1.92, v=7.6, ph0=.2, lean=12); st = night(n, (19, -2), "tense", grass=9.5); r = star(n, at, P); P.turf(at, -.1, 1.9)
    v_ = 8.3; yb = 80.; d_ = rz(yb) @ A(0, -1, 0); e_ = P.at(1.52) - P.d * 1.15 - P.side * .80 - d_ * v_ * 1.52; C = Path(body(), e_[:2], yb, freq=1.97, v=v_, ph0=.55, lean=15); star(n, at, C, None, True, look=(0, -9, .9)); C.turf(at, -.1, 1.9, 60, .6)
    c = lambda i: P.at(at[i + 1]); q = lambda i: film.ease({0: 0, 14: .06, n: 1}, i)[0, 0]; w_ = lambda i: math.radians(-8 + 74 * q(i)); lit(n, c, -P.d, P.side, .6); film.camera(n, FPS, lambda i: c(i) + (-P.d * math.cos(w_(i)) + P.side * math.sin(w_(i))) * (2.75 + .32 * q(i)) + A(0, 0, .36 + .22 * q(i)), lambda i: c(i) + P.d * (.9 - 1.42 * q(i)) - P.side * .22 * q(i) + A(0, 0, 1.06), {0: 26, n / FPS: 29}, lambda i: r.bone("spine03", i)[1], 2.8, 1.6, seed=8, roll=1.6); return dict(n=n, head=head_of(r))
HERE, YAW = A(21.6, -2.6, 0), 74.
def hit(n, at, focus=True, mood="tense", grass=6.5, **kw):
    """The tackle, on the same spot of the field in every shot that shows it. → set, him, the other, the place of the foot"""
    X, Y = tackled(body()).XY; R = rz(YAW); off = HERE - R @ A(X, Y, 0); st = night(n, (HERE[0] - 1, HERE[1]), mood, grass=grass, **kw); a = actor.Runner(bpy.context.scene, "football"); b = actor.Runner(bpy.context.scene, "football", rival=True); a.act(lambda T: heading(crash(body_(a), T)[0], YAW, off), at, 0); b.act(lambda T: heading(crash(body_(a), T)[1], YAW, off), at, 0); helm(b, n)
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
    at = ramp({0: .40, 20: .94, 34: 1.075, n: 1.235}, n, .9); st, a, b = hit(n, at); D = rz(YAW) @ A(0, -1, 0); X = rz(YAW) @ A(1, 0, 0); c = lambda i: np.array([*a.bone("root", i)[1][:2], 0]) * .55 + (HERE - D * .4) * .45
    q = lambda i: film.ease({0: 0, n: 1}, i)[0, 0]; mid = lambda i: a.bone("root", i)[1] * .5 + b.bone("root", i)[1] * .15 * q(i) + a.bone("spine01", i)[1] * (.50 - .15 * q(i)); g = lambda i: np.array([*mid(i)[:2], 0]); lit(n, g, X, D, .8)
    film.camera(n, FPS, lambda i: g(i) * .75 + HERE * .25 + X * (3.9 - .7 * q(i)) + D * (1.5 - .5 * q(i)) + A(0, 0, .60 - .18 * q(i)), lambda i: g(i) + A(0, 0, .30 + .62 * mid(i)[2] - .34 * q(i) ** .7), {0: 36, n / FPS: 42}, lambda i: a.bone("root", i)[1], 2.8, 1.4, seed=6, roll=-2.5, shake={34 / FPS: .9}); return dict(n=n, head=head_of(a))
def s6(n):
    """Down in the grass: the shoe bites, soil lifts, the foot stays."""
    at = ramp({0: HIT - .078, 9: HIT - .014, 17: HIT + .018, n: HIT + .050}, n); st, a, b = hit(n, at, grass=3.2); D = rz(YAW) @ A(0, -1, 0); X = rz(YAW) @ A(1, 0, 0); f = HERE - D * .02; [fx.spray(at, HIT + dt, f + D * .10 - X * .02, D * a_ - X * b_ + A(0, 0, c_), k_, (.55, .55, .5), sz, m_, 0, sd) for dt, a_, b_, c_, k_, sz, m_, sd in ((-.050, 2.2, 1.9, 2.0, 300, (.004, .017), "turf", 31), (-.046, 2.0, 1.7, 1.8, 300, (.0006, .008), "clod", 32), (-.012, 1.7, .5, 1.5, 340, (.004, .018), "turf", 33), (-.008, 1.6, .4, 1.3, 420, (.0006, .010), "clod", 34), (.012, 1.0, -1.1, 1.6, 240, (.0006, .007), "clod", 35))]
    film.camera(n, FPS, lambda i: f + D * (.84 - .16 * i / n) - X * (.46 - .22 * i / n) + A(0, 0, .085 + .02 * i / n), lambda i: f + D * .02 + A(0, 0, .035 + .03 * i / n), 36, lambda i: a.bone("foot.R", i)[1], 5.6, .8, seed=7, roll=1.5, shake={10 / FPS: .5}); rim(f - X * 1.0 + D * .9 + A(0, 0, .9), f, 5, .6); rim(f - D * .8 + X * .9 + A(0, 0, .8), f, 15, .35, (.8, .92, 1)); return dict(n=n)
def ground_of(n, at, **kw):
    st, a, b = hit(n, at, mood="hush", **kw); R = rz(YAW); X, Y = a.pup.XY if hasattr(a.pup, "XY") else tackled(body()).XY; off = HERE - R @ A(X, Y, 0); P, u, r = tackled(body()).seat; [setattr(o, "hide_render", True) for o in a.objs if o.name.split(".")[0] == "belt"];          # folded double, the belt sinks into the trousers: a corner of it looks like a hole
    return st, a, b, R @ P + off, R @ u, R @ r
def torn(at, places, seed=1):
    """What the tackle left in the grass before the lens: clods, torn turf, crumbs of soil in a streak."""
    for i, (p, d) in enumerate(places):
        for kind, k, sz, w in (("clod", 26, (.007, .024), .55), ("clod", 170, (.003, .010), .75), ("turf", 220, (.010, .026), .7)): fx.spray(at, at[0] - 2.5, A(p[0], p[1], .05), A(d[0], d[1], .6), k, (w, w, .4), sz, kind, seed=seed + i * 9 + k, ground=.012)
def s9(n):
    """He sits up, gets hold of the ankle, folds over it, and his head goes back; help is running in."""
    actor.MUD[0] = 1.0
    at = HIT + .92 + np.arange(-1, n + 1) / FPS * .72; st, a, b, c, u, r = ground_of(n, at, grass=6); helper(n, at, c, u, r); q = lambda i: film.ease({0: 0, n: 1}, i)[0, 0]; an = lambda i: math.radians(62 - 30 * q(i))
    m_ = u * math.cos(an(n / 2)) + r * math.sin(an(n / 2)); t_ = A(-m_[1], m_[0], 0); torn(at, [(c + m_ * .95 + t_ * .12, t_ * .9), (c + m_ * 1.30 - t_ * .22, t_ * .7)], 3)
    lit(n, lambda i: c, u, r, .55); film.camera(n, FPS, lambda i: c + (u * math.cos(an(i)) + r * math.sin(an(i))) * (2.50 - .45 * q(i)) + A(0, 0, .36 + .12 * q(i)), lambda i: c + u * .20 + A(0, 0, .37), 29.5, lambda i: a.bone("wrist.R", i)[1], 2.6, 1.4, seed=9, roll=-1.); return dict(n=n, head=head_of(a))
def s10(n):
    """Closer: the hands tighten, he folds over them. Someone kneels down beside him."""
    actor.MUD[0] = 1.0
    at = HIT + 2.42 + np.arange(-1, n + 1) / FPS * .66; st, a, b, c, u, r = ground_of(n, at, grass=5); w = actor.Person("m3", dye=["#17454d", "#24292c"], fine=1); folk.cap(w); w.pup.k = 1.; p0 = c - r * .62 + u * .30; yaw = math.degrees(math.atan2(*(r * .9 - u * .2)[:2] * A(1, -1))); back = rz(-yaw); sh, kn = [], []          # where his shoulder is, seen from the one who kneels
    for i in range(0, n, 4): v = back @ (a.bone("upperarm01.L", i)[1] - p0); sh.append((at[i + 1] - at[0] + .2, v)); kn.append((at[i + 1] - at[0] + .2, back @ (a.bone("lowerleg01.L", i)[1] * .70 + a.bone("foot.L", i)[1] * .30 - p0)))
    w.act(lambda T: heading(w.pup.play(comfort(w.pup, sh, kn), T), yaw, p0), at - at[0] + .2, 0, pre=0)
    q = lambda i: film.ease({0: 0, n: 1}, i)[0, 0]; an = lambda i: math.radians(24 + 14 * q(i)); lit(n, lambda i: c, u, r, .5); film.camera(n, FPS, lambda i: c + (u * math.cos(an(i)) + r * math.sin(an(i))) * (1.62 - .22 * q(i)) + A(0, 0, .46), lambda i: c + u * .12 + A(0, 0, .46), 36, lambda i: a.bone("wrist.R", i)[1], 2.4, 1.2, seed=10, roll=2.); return dict(n=n, head=head_of(a))
def comfort(pup, sh=(), kn=()):
    """On one knee, a hand on his shoulder, the other one towards the ankle, talking to him."""
    p = Perf(3, base=dict(pel=(0, .10, .46), rp=(0, 12, 0, 0), rc=(-8, 20, 0), fL=(.15, -.30, 0, 6, 0, 0), fR=(-.12, .48, 0, 0, 56, 0), kR=(6, .3), look=(.05, -.7, .4, .9), hR=(-.05, -.43, .675, 1), pR=(.2, -1, -.25, 0, .1, -1, .9), eR=(40,), hL=(.26, -.42, .34, 1), pL=(-.2, -.9, -.4, 0, .2, -1, .7), eL=(30,), cR=(14, 20, 24, 28, 32, 5), cL=(16, 22, 26, 30, 34, 6)), live=1., seed=21)
    p.key(0, rh=(0, 0, 0)).key(.45, rh=(4, 8, 2)).key(.8, rh=(-3, 2, -2), rc=(-8, 24, 0))
    p.key(1.3, rh=(5, 7, 2))
    for t, v in sh: p.key(t, hR=(v[0] - .01, v[1] + .045, v[2] + .100, 1), pR=(.25, -1, -.45, 0, .1, -1, .9))
    for t, v in kn: p.key(t, hL=(v[0], v[1] + .060, v[2] + .085, 1), pL=(-.25, -1, -.40, 0, .1, -1, 1))          # and the other hand on his knee
    return p
def helper(n, at, c, u, r):
    """Two people from the staff come running from the far side, bag in hand."""
    for nm, dye, (f, s_), kw in (("m3", ["#17454d", "#24292c"], (-7.2, -4.4), dict(freq=1.6, v=4.3, ph0=.3, lean=9)), ("f1", ["#17454d", "#24292c"], (-9.4, -2.6), dict(freq=1.55, v=4.4, ph0=.75, lean=8))):
        start = c + u * f + r * s_; to = c - start; yaw = math.degrees(math.atan2(to[0], -to[1])); w = actor.Person(nm, dye=dye, fine=1); folk.cap(w) if nm == "m3" else None; p = runner_take(w.pup, 3, look=(0, -5, .6), **kw); w.act(lambda T, w=w, p=p, yaw=yaw, start=start: heading(w.pup.play(p, T), yaw, start), at - at[0], 0, pre=0)

# ── inside the ankle ──
def rolling(pup):
    """The foot is planted, the body goes on over it: the ankle rolls outwards under his weight, and springs a little."""
    p = Perf(1.4, base=dict(pel=(.02, .10, .93), fL=(.16, .55, .30, 4, 50, 0), fR=(-.13, 0, 0, -8, 4, 0), rp=(0, 8, 0, 0), aL=(30, 20, 20, 80), aR=(-20, 24, 20, 80)), live=.2, seed=2); k = p.key
    k(0, pel=(.02, .10, .93), fR=(-.13, 0, 0, -8, 5, -3)); k(.18, pel=(-.01, .03, .915), fR=(-.13, 0, 0, -8, 0, 2)); k(.40, pel=(-.08, -.04, .89), fR=(-.13, 0, 0, -9, 0, 22)); k(.55, pel=(-.17, -.07, .865), fR=(-.13, 0, 0, -11, 0, 41)); k(.66, pel=(-.22, -.09, .845), fR=(-.13, 0, 0, -12, 0, 46)); k(.80, pel=(-.23, -.10, .835), fR=(-.13, 0, 0, -12, 0, 42)); k(1.4, pel=(-.13, -.07, .87), fR=(-.13, 0, 0, -12, 6, 9)); return p
def leg(n, at, perf, tear={}, hot={}, power=1., shoe=.5):
    sh = foot.Shell("R", power, shoe); sh.act(lambda T: sh.pup.play(perf(sh.pup), T), at, 0, pre=0); ft = foot.Foot(sh.frames, at, 0, tear, hot); return sh, ft
def key(p, to, e, size, col, keys=None):
    o = rim(p, to, e, size, col)
    for f, v in (keys or {}).items(): o.data.energy = v; o.data.keyframe_insert("energy", frame=f)
    return o
def s5(n):
    """Everything hangs in the air. The camera walks round the ankle; a plane of light turns the leg to glass."""
    at = HIT + .012 + np.arange(-1, n + 1) * .0011; st, a, b = hit(n, at, grass=3.2, key=.60, sky=.8); D = rz(YAW) @ A(0, -1, 0); X = rz(YAW) @ A(1, 0, 0); f = a.bone("foot.R", 0)[1]; ms = {m for o in a.objs if o.name.split(".")[0] in ("body", "socks", "shoeR", "pants") for m in o.data.materials}; [foot.ghost(1.1, sweep=[(0, .62), (4, .58), (17, -.05)], solid=m) for m in ms]; foot.Foot(a.frames, at, 0, hot={"ATFL": [(0, 0), (n, .45)], "CFL": [(0, 0), (n, .2)]})
    q = lambda i: film.ease({0: 0, n: 1}, i)[0, 0]; an = lambda i: math.radians(-18 + 62 * q(i)); film.camera(n, FPS, lambda i: f + (-X * math.cos(an(i)) + D * math.sin(an(i))) * (.86 - .30 * q(i)) + A(0, 0, .10 + .05 * q(i)), lambda i: f + A(0, 0, .035 - .02 * q(i)), 44, lambda i: f, 4., .7, seed=12, roll=-2.); key(f - X * .7 + D * .5 + A(0, 0, .5), f, 15, .3, (1, .9, .78)); key(f + X * .5 - D * .7 + A(0, 0, .45), f, 14, .25, (.5, .8, .95)); return dict(n=n, label=lambda i: a.bone("foot.R", i)[1] - X * .03)
def s7(n):
    """The whole ankle rolls, slowly: the outer ligaments take the load, and glow."""
    at = ramp({0: .10, 14: .24, 42: .53, n: .625}, n); lab.Lab(n, seed=1); sh, ft = leg(n, at, rolling, hot={"ATFL": [(0, 0), (14, .05), (44, .75), (n, 1)], "CFL": [(0, 0), (20, 0), (n, .7)], "PTFL": [(0, 0), (n, .3)]}); f = sh.bone("foot.R", 0)[1]; q = lambda i: film.ease({0: 0, n: 1}, i)[0, 0]; an = lambda i: math.radians(8 + 34 * q(i))
    film.camera(n, FPS, lambda i: f + A(-math.cos(an(i)), -math.sin(an(i)), 0) * (1.0 - .52 * q(i)) + A(0, 0, .16 - .06 * q(i)), lambda i: f + A(0, -.045 * (1 - q(i)), .06 - .075 * q(i)), 48, lambda i: ft.mid["ATFL"][i + 1], 3.6, .8, seed=13, roll=3.); inside(f); return dict(n=n, label=lambda i: ft.mid["ATFL"][i + 1])
def inside(f, k=1.): key(f + A(-.75, -.45, .55), f, 10 * k, .22, (1, .92, .80)); key(f + A(.35, .75, .45), f, 18 * k, .2, (.45, .80, .95)); key(f + A(-.25, -.95, .04), f, 2.2 * k, .5, (1, .62, .30)); key(f + A(-.5, .6, .1), f, 5 * k, .15, (1, .55, .35))
def s8(n):
    """Pop. The fibres part one after another in a few thousandths of a second."""
    at = ramp({0: .618, 2: .6195, 9: .632, 16: .645, n: .656}, n); lab.Lab(n, seed=1, t0=2.4); sh, ft = leg(n, at, rolling, tear={"ATFL": (.6200, .010, 1.), "CFL": (.6260, .010, .55)}, hot={"ATFL": [(0, 1), (2, 1), (4, 1.6), (12, .8), (n, .6)], "CFL": [(0, .7), (6, 1.2), (n, .6)]}, power=.8); m = ft.mid["ATFL"]; c = m[1].copy(); f = sh.bone("foot.R", 0)[1]; q = lambda i: film.ease({0: 0, 3: .12, n: 1}, i)[0, 0]
    fx.spray(at, .6205, c, A(-.55, -.1, .1), 130, (.7, .7, .7), (.0009, .0036), "fibre", 0, 3, ground=-1, drag=26); fx.spray(at, .6225, c, A(-.4, 0, .1), 70, (.6, .6, .6), (.0007, .0028), "fibre", 0, 4, ground=-1, drag=30); fx.spray(at, .6210, c, A(-.45, 0, .1), 45, (.9, .9, .9), (.0001, .0003), "spark", 0, 5, ground=-1, drag=26)
    film.camera(n, FPS, lambda i: c + A(-.225 + .030 * q(i), -.125 - .035 * q(i), .035 + .015 * q(i)), lambda i: c + A(0, .004, -.004), 52, lambda i: c + A(-.006, 0, 0), 5.0, .5, seed=14, roll=-7., shake={2.3 / FPS: .45}); inside(f, .20); key(c + A(-.10, -.05, .03), c, 0, .03, (1, .36, .16), {0: .02, 2: .03, 3: .50, 6: .20, 14: .06, n: .04}); return dict(n=n, label=lambda i: m[i + 1])
def s11(n):
    """What is left: two frayed ends that no longer meet."""
    at = ramp({0: .66, 16: .74, 40: 1.12, n: 1.34}, n); lab.Lab(n, seed=1, t0=4.); sh, ft = leg(n, at, rolling, tear={"ATFL": (.62, .010, 1.), "CFL": (.626, .010, .55)}, hot={"ATFL": [(0, .8), (12, .5), (24, .9), (36, .5), (48, .9), (n, .7)], "CFL": [(0, .5), (n, .5)]}); f = sh.bone("foot.R", 0)[1]; c = ft.mid["ATFL"][1]; q = lambda i: film.ease({0: 0, n: 1}, i)[0, 0]; an = lambda i: math.radians(4 + 58 * q(i))
    film.camera(n, FPS, lambda i: c + A(-math.cos(an(i)), -math.sin(an(i)), 0) * (.36 + .12 * q(i)) + A(0, 0, .13 - .05 * q(i)), lambda i: c * (1 - .6 * q(i)) + ft.mid["ATFL"][i + 1] * .6 * q(i) + A(0, -.012, .030), 44, lambda i: ft.mid["ATFL"][i + 1], 4., .8, seed=15, roll=2.); inside(f); return dict(n=n, label=lambda i: ft.mid["ATFL"][i + 1])
def testing(pup):
    """He puts weight on it again, carefully. It holds, it holds, it gives. He catches himself."""
    p = Perf(2.6, base=dict(pel=(.10, .02, .935), fL=(.13, .02, 0, 10, 0, 0), fR=(-.15, -.10, .03, -12, 14, 0), rp=(0, 4, -2, 0), rc=(0, 4, 2), rh=(0, 24, 0), aL=(8, 22, 14, 34), aR=(6, 24, 14, 38)), live=.7, seed=4); k = p.key
    k(0, fR=(-.15, -.10, .035, -12, 16, 0)); k(.40, pel=(.08, .01, .93), fR=(-.15, -.12, 0, -12, 6, 0)); k(.85, pel=(.01, -.02, .925), fR=(-.15, -.12, 0, -12, 0, 1), aL=(12, 30, 14, 40)); k(1.22, pel=(-.05, -.04, .915), fR=(-.15, -.12, 0, -13, 0, 8), rc=(0, 6, 4)); k(1.42, pel=(-.085, -.05, .885), fR=(-.15, -.12, 0, -14, 0, 31), aL=(24, 64, 10, 36), aR=(30, 52, 10, 50), rc=(-6, 12, 10), rp=(0, 8, -6, 0)); k(1.72, pel=(.03, -.02, .90), fR=(-.15, -.12, .012, -13, 6, 14), aL=(14, 50, 14, 44), aR=(18, 40, 14, 60)); k(2.1, pel=(.10, .01, .93), fR=(-.15, -.10, .05, -12, 18, 0), aL=(8, 26, 14, 34), aR=(8, 28, 14, 40), rc=(0, 5, 2), rp=(0, 5, -2, 0)); return p
def s12(n):
    at = ramp({0: .30, 20: 1.10, 30: 1.40, n: 1.98}, n, .9, .5); lab.Lab(n, seed=1, t0=6.); r = actor.Runner(bpy.context.scene, "football"); r.act(lambda T: r.pup.play(testing(r.pup), T), at, 0); g = foot.ghost(1.5); g2 = foot.ghost(.42, (.95, .55, .22), 0); g3 = foot.ghost(.8, (.28, .62, .70), 0)
    for o in r.objs:
        nm = o.name.split(".")[0]; m = g2 if nm.startswith("shoe") else g3 if nm in ("jersey", "pants", "socks", "belt") else g
        for j in range(len(o.data.materials)): o.data.materials[j] = m
        if nm == "yoke": o.hide_render = True
    R = foot.Foot(r.frames, at, 0, tear={"ATFL": (-9, .01, 1.), "CFL": (-9, .01, .5)}, hot={"ATFL": [(0, .8), (24, .9), (31, 1.6), (n, .8)], "CFL": [(0, .5), (n, .6)]}); foot.Foot(r.frames, at, 0, side="L"); foot.pelvis(r.frames); f = r.bone("foot.R", 0)[1]; q = lambda i: i / n
    film.camera(n, FPS, lambda i: A(-.80 + .42 * q(i), -.98 - .14 * q(i), .15), lambda i: A(-.08, -.05, .135 - .01 * q(i)), 43, lambda i: r.bone("foot.R", i)[1], 2.6, 1.1, seed=16, roll=1.5); inside(f, .8); key(A(1.6, 1.4, 2.0), A(0, 0, .9), 90, .8, (.45, .8, .95)); key(A(-1.8, .8, 1.6), A(0, 0, .8), 60, .6, (1, .62, .34)); return dict(n=n, head=head_of(r), label=lambda i: r.bone("foot.R", i)[1])
def benched(pup):
    """He sits bent over, breathes out, rubs his neck, looks at the ankle, shakes his head."""
    p = Perf(3, base=dict(pel=(0, .40, .560), rp=(0, 12, 0, 0), rc=(0, 14, 0), rh=(0, 2, 0), fL=(.19, -.12, 0, 14, 0, 0), fR=(-.17, -.335, .088, -8, -7, 0), hL=(.17, -.07, .66, 1), pL=(-.55, -.65, -.45, 0, .3, -1, .9), hR=(-.16, -.02, .63, 1), pR=(.45, -.75, -.45, 0, .3, -1, .9), eL=(50,), eR=(50,), cL=(18, 24, 28, 30, 32, 3), cR=(18, 24, 28, 30, 32, 3)), live=1.1, seed=6); k = p.key
    k(0, look=(-.17, -.75, .2, .75), rc=(2, 17, 0)); k(.55, rc=(2, 11, 0), rh=(0, -4, 0), sL=(8, 6), sR=(8, 6)); k(.95, rc=(3, 19, 0), rh=(0, 4, 0), sL=(0, 6), sR=(0, 6), cL=(26, 34, 40, 42, 44, 1), cR=(18, 24, 28, 30, 32, 3)); k(2.6, rh=(2, 8, 0), rc=(2, 18, 0))
    p.key(1.2, rh=(0, 12, 0), rc=(1, 21, 0)); h = pup.play(p, np.array([1.2]))[0]["head"][1]; to = lambda x, y, z: (h[0] + x, h[1] + y, h[2] + z, 1)          # his hand goes over his eyes
    k(.80, hL=(.17, -.07, .66, 1)); k(1.20, hL=to(.080, -.135, -.075), pL=(-.52, .10, .85, .15, 1, 0, 1), eL=(12,), cL=(6, 14, 16, 18, 20, 5)); k(1.55, hL=to(.076, -.137, -.085), rh=(-3, 13, 0)); k(2.1, hL=to(.080, -.137, -.080), rh=(3, 13, 0)); return p
def physio(pup, c=(-.005, -.53, .225)):
    p = Perf(3, base=dict(pel=(0, .10, .36), rp=(0, 32, 0, 0), rc=(0, 52, 0), fL=(.20, -.24, 0, 12, 0, 0), fR=(-.12, .50, 0, 0, 56, 0), kR=(6, .3), look=(c[0], c[1] - .05, c[2], .9), hL=(.075, -.52, .21, 1), hR=(-.06, -.50, .24, 1), pL=(-.55, -.8, -.2, -1, .2, 0, 1), pR=(.55, -.8, -.2, 1, .2, 0, 1), eL=(35,), eR=(35,), cL=(30, 30, 34, 38, 42, 2), cR=(30, 30, 34, 38, 42, 2)), live=.7, seed=8)
    def wrap(t, o):         # round and round the ankle, hand over hand
        a = 2 * np.pi * .85 * t; o["hR"][:, 0] = c[0] - .077 + .016 * np.cos(a + 2.4); o["hR"][:, 1] = c[1] + .078 + .016 * np.sin(a + 2.4); o["hR"][:, 2] = c[2] + .058 + .014 * np.sin(a); o["hL"][:, 0] = c[0] + .085; o["hL"][:, 1] = c[1] + .070; o["hL"][:, 2] = c[2] - .015 + .006 * np.sin(a + 1)
    return p.fn(wrap)
def s13(n):
    """The locker room. Nobody says much."""
    actor.MUD[0] = 0.8
    import locker
    at = .25 + np.arange(-1, n + 1) / FPS; locker.Locker(n); r = actor.Runner(bpy.context.scene, "football"); D = actor.D; V = np.array(D["body"]["v"], float); ok = (V[:, 0] < -.02) & (V[:, 2] < -.60); T_ = np.array([(q[0], q[1], q[2]) for q in actor.FACES] + [(q[0], q[2], q[3]) for q in actor.FACES if len(q) > 3]); N = actor.normals(V, T_, len(V)); toe = V[:, 1] < -.135; ok &= ~toe; F = [q for q in actor.FACES if all(ok[i] for i in q)]; used = np.unique([i for q in F for i in q]); w_ = -np.ones(len(V), int); w_[used] = np.arange(len(used)); wi, ww = actor.sparse_(D["weights"]["body"])
    m, nt = M.new("crepe"); Q = add(nt, "ShaderNodeAttribute", attribute_name="rest").outputs["Vector"]; x, y, z = M.xyz(nt, Q); wv = M.math_(nt, "FRACT", M.mul(nt, M.plus(nt, z, M.mul(nt, y, .45), M.mul(nt, x, .25)), 38)); th = M.noise(nt, Q, 700, 2, .5, 0, (1, 1, .25)); M.out(nt, M.bsdf(nt, M.mix(nt, M.ramp(nt, wv, 0, .10), (.30, .26, .20, 1), (.74, .69, .58, 1)), .85, 0, .2, M.bump(nt, M.plus(nt, M.mul(nt, wv, 1.6), M.mul(nt, th, .5)), .0022, .9))); o = link(bpy.data.objects.new("wrap", bpy.data.meshes.new("wrap"))); o.data.from_pydata((V + N * .0065)[used].tolist(), [], [tuple(int(w_[i]) for i in q) for q in F]); o.data.polygons.foreach_set("use_smooth", [True] * len(F)); o.data.materials.append(m); foot.rest(o, V[used]); r.part(o, wi[used], ww[used], 6); s_ = o.modifiers.new("sub", "SUBSURF"); s_.levels = s_.render_levels = 2; q = next(q for q in r.objs if q.name.startswith("shoeR")); q.data.materials.clear(); q.data.materials.append(m); "rest" in q.data.attributes or foot.rest(q, actor.coords(q))
    r.act(lambda T: r.pup.play(benched(r.pup), T), at, 0); st = Build("stool", dict(l=M.surf("leather", tint="#25484e", size=2., space="object"), s=M.surf("brushed", dirt=.3))); st.box("l", (-.17, -.385, .050), (.30, .36, .088), (0, 0, -8), .03).done(); fw = [r.bone("foot.R", i)[1] for i in range(n + 1)]; [setattr(o, "hide_render", True) for o in r.objs if o.name.split(".")[0] == "belt"]          # where his ankle really is: her hands go there
    w = actor.Person("f1", dye=["#17454d", "#23292b"], fine=1); w.pup.k = 1.; P0 = fw[n // 2] * A(1, 1, 0) + A(-.45, .095, 0); cl = rz(-78) @ (fw[n // 2] - P0); w.act(lambda T: heading(w.pup.play(physio(w.pup, cl), T), 78, P0), at, 0, pre=0)
    for nm, ac, p, y, sd, dye in (("m2", "talk", (2.35, .75), -60, 5, ["#2c7f8a", "#c9c2b0"]), ("m3", "crossed", (3.05, .30), -95, 9, ["#17454d", "#23292b"]), ("m1", "watch", (5.2, .5), -60, 12, None), ("m5", "sit", (-2.35, .62), 18, 14, ["#2c7f8a", "#c9c2b0"])):
        q = folk.person(nm, ac, n, FPS, sd, dye=dye); [(setattr(u, "location", (*p, 0)), setattr(u, "rotation_euler", (0, 0, math.radians(y)))) for u in q.objs]
    q = lambda i: film.ease({0: 0, n: 1}, i)[0, 0]; film.camera(n, FPS, lambda i: A(1.30 - 1.05 * q(i), -2.62 + .16 * q(i), .90 - .14 * q(i)), lambda i: A(-.13, .06, 1.03), 36, lambda i: r.bone("head", i)[1], 2.4, 1.2, seed=17, roll=-.8); rim((1.5, -1.6, 1.9), (0, .3, .9), 50, .8, (1, .86, .66)); rim((1.5, 1.05, 1.95), (0, .3, 1.0), 40, .4, (.6, .9, 1)); rim((-1.9, -1.5, 2.0), (-.4, -.1, .6), 26, .9, (1, .80, .58)); return dict(n=n, head=head_of(r))
SHOTS = {13: s13, 0: s0, 1: s1, 2: s2, 3: s3, 4: s4, 5: s5, 6: s6, 7: s7, 8: s8, 9: s9, 10: s10, 11: s11, 12: s12}
WEIGHT = {0: 1.34, 1: .88, 2: 1.43, 3: 1.32, 4: 1.31, 5: 1.85, 6: 1.58, 7: 1.73, 8: 2.43, 9: 1.34, 10: 1.49, 11: 2.06, 12: 1.31, 13: .98}          # how long a frame takes (measured, x 100 s at half size)
