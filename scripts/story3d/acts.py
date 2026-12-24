"""The newer shots of the template library (blocks.mjs): a ball that is
kicked, thrown or shot and what the air does to it; a sum of money at its real
size and what it could buy; a hit to the head; a body at its limit.

scene.py asks for three things:
    clip(...)    how the Runner moves in one of these shots, or None
    build(...)   the objects; they move by keyframes or once per frame (ticks)
    camera(...)  where the camera is, or None
Balls, notes and things are generic: no maker, club, currency design or logo.
"""
import math
import numpy as np
import bpy
from bl import *
import motion as M, places, sets
from places import plain, glow, box, mat, _mix, _mul, _any
from motion import smoothstep as S

V = lambda *a: np.array(a, float)
KINDS = ("daze", "spent", "address", "windup", "strike", "flight", "jolt", "engine", "cash", "rain", "versus", "spin")
ALONE = ("daze", "flight", "spin")                 # the Runner is not in the picture
XRAY = ("jolt", "engine")

# ── how he moves ──
_B = dict(M.STAND, side=0, pelvis_yaw=0, chest_yaw=0, pelvis_roll=0)
P = lambda **k: dict(_B, **k)
HIT = .62            # where in a move the ball goes
KICK = [(0., P(lean=10, hipL=48, kneeL=46, ankleL=0, hipR=-22, kneeR=34, ankleR=-10, shL=-20, elL=45, saL=20, shR=34, elR=60, saR=14, pelvis_yaw=6, chest_yaw=-8, head=8)),
        (.30, P(lean=3, side=-4, hipL=24, kneeL=20, ankleL=-4, hipR=-34, kneeR=78, ankleR=-24, abdR=9, shL=22, elL=22, saL=62, shR=-38, elR=28, saR=26, pelvis_yaw=-16, chest_yaw=16, head=12)),
        (.48, P(lean=5, side=-6, hipL=13, kneeL=26, ankleL=13, hipR=-8, kneeR=104, ankleR=-28, abdR=9, shL=36, elL=20, saL=66, shR=-40, elR=26, saR=28, pelvis_yaw=-8, chest_yaw=10, head=15)),
        (HIT, P(lean=9, side=-6, hipL=2, kneeL=24, ankleL=22, hipR=27, kneeR=36, ankleR=-30, abdR=5, shL=56, elL=20, saL=56, shR=-44, elR=24, saR=28, pelvis_yaw=8, chest_yaw=-4, head=15)),
        (.78, P(lean=5, side=-5, hipL=-4, kneeL=14, ankleL=18, hipR=62, kneeR=12, ankleR=-30, abdR=-2, shL=74, elL=24, saL=38, shR=-46, elR=22, saR=26, pelvis_yaw=14, chest_yaw=-14, head=6)),
        (1., P(lean=-4, side=-3, hipL=-4, kneeL=8, ankleL=12, hipR=88, kneeR=20, ankleR=-24, abdR=-6, shL=80, elL=30, saL=26, shR=-40, elR=24, saR=24, pelvis_yaw=16, chest_yaw=-16, head=2))]
THROW = [(0., P(lean=2, hipL=10, kneeL=14, ankleL=4, hipR=4, kneeR=14, ankleR=10, shR=20, elR=104, saR=12, shL=24, elL=100, saL=6, chest_yaw=-24, pelvis_yaw=-18, curl=48)),
         (.32, P(lean=-6, hipL=34, kneeL=16, ankleL=-8, hipR=-10, kneeR=26, ankleR=30, shR=124, elR=96, saR=84, shL=74, elL=24, saL=34, chest_yaw=-46, pelvis_yaw=-24, head=2, curl=48)),
         (.50, P(lean=2, hipL=26, kneeL=22, ankleL=-4, hipR=-20, kneeR=24, ankleR=42, shR=132, elR=92, saR=92, shL=40, elL=60, saL=34, chest_yaw=-10, pelvis_yaw=4, head=0, curl=48)),
         (HIT, P(lean=14, hipL=30, kneeL=24, ankleL=-6, hipR=-26, kneeR=26, ankleR=48, shR=104, elR=30, saR=98, shL=10, elL=88, saL=30, chest_yaw=16, pelvis_yaw=12, head=-6, curl=20)),
         (.78, P(lean=26, hipL=36, kneeL=26, ankleL=-10, hipR=-24, kneeR=38, ankleR=52, shR=58, elR=18, saR=62, shL=-8, elL=84, saL=26, chest_yaw=30, pelvis_yaw=16, head=-14, curl=16)),
         (1., P(lean=36, hipL=42, kneeL=28, ankleL=-14, hipR=-16, kneeR=50, ankleR=50, shR=26, elR=22, saR=20, shL=-16, elL=70, saL=24, chest_yaw=38, pelvis_yaw=18, head=-20, curl=16))]
SHOT = [(0., P(lean=14, hipL=34, kneeL=54, ankleL=20, hipR=34, kneeR=54, ankleR=20, shR=46, elR=108, saR=2, shL=46, elL=106, saL=2, head=-14, curl=22)),
        (.30, P(lean=12, hipL=40, kneeL=64, ankleL=24, hipR=40, kneeR=64, ankleR=24, shR=62, elR=116, saR=2, shL=62, elL=112, saL=2, head=-16, curl=22)),
        (.50, P(lean=2, hipL=8, kneeL=14, ankleL=-14, hipR=8, kneeR=14, ankleR=-14, shR=128, elR=92, saR=4, shL=126, elL=84, saL=8, head=-16, curl=22)),
        (HIT, P(lean=-2, hipL=-2, kneeL=8, ankleL=-34, hipR=-2, kneeR=8, ankleR=-34, shR=152, elR=22, saR=2, shL=140, elL=52, saL=10, head=-16, curl=20)),
        (.78, P(lean=0, hipL=0, kneeL=10, ankleL=-32, hipR=0, kneeR=10, ankleR=-32, shR=150, elR=8, saR=2, shL=128, elL=56, saL=12, head=-16, curl=40)),
        (1., P(lean=4, hipL=16, kneeL=28, ankleL=10, hipR=16, kneeR=28, ankleR=10, shR=142, elR=12, saR=2, shL=112, elL=58, saL=12, head=-14, curl=44))]
MOVE = {"kick": KICK, "throw": THROW, "shot": SHOT}
JUMP = ((.0, 0), (.44, 0), (HIT, .34), (.78, .36), (1., .08))
SPENT = P(lean=62, hipR=48, kneeR=32, ankleR=-14, hipL=48, kneeL=32, ankleL=-14, abdR=7, abdL=7, shR=62, elR=14, saR=10, shL=62, elL=14, saL=10, head=10, curl=30)
KNOCK = dict(M.STAND, side=0, pelvis_yaw=0, chest_yaw=0, pelvis_roll=0)

def flat(body, a):
    """Turns the ankles until both feet stand flat."""
    for s_ in "LR":
        lo, hi = -60., 50.; tip = lambda x: (lambda q: q[0][2] - q[1][2])(body.soles(body.fk({**a, "ankle" + s_: x}))[s_]); up = tip(hi) > tip(lo)
        for _ in range(16):
            m = (lo + hi) / 2
            if (tip(m) > 0) == up: hi = m
            else: lo = m
        a["ankle" + s_] = (lo + hi) / 2
    return a
def helpers(body, n, fps, t0):
    """Two other players who come up to him, faces to the camera: one bends
    down, one waits behind. -> their frames"""
    turn = np.diag([-1., -1., 1.]); out = []
    for pose, at, w in ((flat(body, P(lean=40, head=-6, hipR=30, kneeR=24, hipL=30, kneeL=24, shR=46, elR=30, shL=46, elL=30, saR=10, saL=10, abdR=6, abdL=6, curl=30)), V(.42, -1.45, 0), 1.), (flat(body, dict(M.STAND, side=0, pelvis_yaw=0, chest_yaw=0, pelvis_roll=0, head=12)), V(-.30, -2.75, 0), .5)):
        fr = []
        for i in range(n):
            t = t0 + (i - 1) / fps; a = dict(pose); a["lean"] += 1.6 * w * np.sin(1.9 * t); a["head"] += 4 * w * np.sin(1.3 * t + 1); a["chest_yaw"] += 3 * np.sin(.8 * t); F = body.fk(a); z = grounded(body, F); fr.append(dict(fk={k: (turn @ R, turn @ p) for k, (R, p) in F.items()}, root=at + V(0, 0, z), phase=0.))
        out.append(fr)
    return out

def pose_at(keys, q):
    """Smooth curve through the key poses (Catmull-Rom on every joint)."""
    x = [k for k, _ in keys]; q = min(max(q, x[0]), x[-1]); i = min(len(x) - 2, max(0, int(np.searchsorted(x, q, "right")) - 1)); h = x[i + 1] - x[i]; t = (q - x[i]) / h; out = {}
    for j in keys[0][1]:
        y = [k[j] for _, k in keys]; m = lambda n: 0. if n in (0, len(x) - 1) else (y[n + 1] - y[n - 1]) / (x[n + 1] - x[n - 1])
        out[j] = (2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * h * m(i) + (-2 * t ** 3 + 3 * t ** 2) * y[i + 1] + (t ** 3 - t ** 2) * h * m(i + 1)
    return out

def tau(kind, sh, n, fps):
    """Where in the move each frame of the shot is (0-1)."""
    t = (np.arange(n) - 1) / fps; dur = max(.2, sh["frames"] / fps); k0, k1 = sh.get("k0", 0), sh.get("k1", 1)
    if kind == "address": return np.zeros(n)
    if kind == "windup":
        a, b = .56 * k0, .56 * k1; q = np.clip(t / dur, 0, 1.05); return a + (b - a) * ((1 - (1 - np.minimum(q, 1)) ** 1.7) if sh.get("ramp") else q)
    h = sh.get("hit", .15) * dur; return np.where(t < h, HIT - (h - t) * .30 / .9 * .8, HIT + (t - h) * .075 / .9)      # strike

grounded = lambda body, F: -min(p[:, 2].min() for p in body.soles(F).values())
def clip(body, kind, sh, tl, fps):
    if kind not in KINDS: return None
    n = sh["frames"] + 2; ts = (np.arange(n) - 1) / fps; sub = tl.get("subject") or {}; move = sub.get("move"); out = []; target = tl.get("target") or "knee"
    if kind in ("address", "windup", "strike") and move:
        q = tau(kind, sh, n, fps); foot0 = None; plant_ = .30 if move == "kick" else .0
        base = body.soles(body.fk(pose_at(MOVE[move], plant_)))["L"][1][1]
        for i in range(n):
            a = pose_at(MOVE[move], q[i])
            if kind == "address":
                b = 2 * np.pi * .28 * (ts[i] + 3 * sh.get("k0", 0))
                if move == "kick": a = dict(M.STAND, head=16, lean=5, curl=36); a["lean"] += 1.2 * np.sin(b); a["shR"] += 2 * np.sin(b); a["shL"] += 2 * np.sin(b + .4)
                else: a["lean"] += 1.2 * np.sin(b); a["head"] += 1.2 * np.sin(b + 1)
            F = body.fk(a); z = grounded(body, F); y = 0.
            if kind == "address": y = 0.
            elif move == "shot": z += float(np.interp(q[i], *zip(*JUMP)))
            else:      # the front foot stands still from the moment it is down
                y = base - body.soles(F)["L"][1][1] + (3.4 * .9 * max(0, plant_ - q[i]) if move == "kick" else 0)
            out.append(dict(fk=F, root=V(0, y, z), phase=0., a=a, q=float(q[i])))
        return out
    if kind == "spent":
        warm = {"L": None, "R": None}; SPENT_ = flat(body, dict(SPENT))
        for i, t in enumerate(ts + 2 * sh.get("k0", 0)):
            b = np.sin(2 * np.pi * .62 * t); a = dict(SPENT_); a["lean"] += 3.2 * b; a["head"] += 5 * np.sin(2 * np.pi * .62 * t + .9) + 3 * np.sin(1.3 * t); a["chest_yaw"] += 2 * np.sin(.9 * t)
            for s_, m in (("R", -1), ("L", 1)): warm[s_] = M.reach(body, a, s_, lambda F, s_=s_, m=m: F["lowerleg01." + s_][1] + V(m * .010, -.070, .055), warm[s_]); a["sh" + s_], a["sa" + s_], a["el" + s_] = warm[s_]
            F = body.fk(a); out.append(dict(fk=F, root=V(0, 0, grounded(body, F)), phase=0.))
        return out
    if kind == "engine":      # running on the spot, half speed, so it can be read
        fr = M.clip(body, "sprint", target, sh["frames"] / fps * .5 + .1, fps * 2, 0, 1)[:n]; k = float(ts[0])
        while len(fr) < n: fr.append(fr[-1])
        off = int(sh.get("line", 0)) % 2
        for f in fr: out.append(dict(f, root=V(0, 0, f["root"][2])))
        return out
    if kind == "jolt":
        h = sh.get("hit", .12) * sh["frames"] / fps
        for t in ts:
            q = max(0., t - h); e = np.exp(-3.2 * q); w = np.sin(9.5 * q) * e; a = dict(KNOCK); a["head"] += -30 * w; a["lean"] += -9 * w - 3 * S(0, .4, q); a["chest_yaw"] += 10 * w; a["shR"] += 26 * w; a["shL"] += 20 * w; a["elR"] += 14 * abs(w); a["elL"] += 14 * abs(w)
            F = body.fk(a); out.append(dict(fk=F, root=V(0, 0, grounded(body, F)), phase=0.))
        return out
    still = "rise" if kind in ("rain",) else "stand"
    return M.clip(body, still, target, sh["frames"] / fps, fps, sh.get("k0", 0), sh.get("k1", 1))

# ── balls ──
RADIUS = {"soccer": .110, "basketball": .121, "baseball": .0366, "football": .086}
def _ico(n):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=n, radius=1); v = np.array([q.co for q in bm.verts]); f = [[q.index for q in p.verts] for p in bm.faces]; bm.free(); return v, f
def ball(kind, scale=1.):
    """→ an empty that carries the ball; its long side points along -Y."""
    r = RADIUS[kind] * scale; e = bpy.data.objects.new("ball", None); bpy.context.scene.collection.objects.link(e); e.rotation_mode = "QUATERNION"; v, f = _ico(6); d = v / np.linalg.norm(v, axis=1)[:, None]; bump = np.zeros(len(d)); white, dark = V(.78, .77, .72), V(*srgb("#1B2A30"))
    if kind == "soccer":
        g = (1 + 5 ** .5) / 2; pent = np.array([p for a in (-1, 1) for b in (-g, g) for p in ((0, a, b), (a, b, 0), (b, 0, a))], float); pent /= np.linalg.norm(pent[0]); hexa = np.array([(pent[i] + pent[j] + pent[k]) for i in range(12) for j in range(i) for k in range(j) if min(pent[i] @ pent[j], pent[j] @ pent[k], pent[i] @ pent[k]) > .4]); hexa /= np.linalg.norm(hexa, axis=1)[:, None]
        a = np.degrees(np.arccos(np.clip(d @ np.vstack([pent, hexa]).T, -1, 1))); a[:, :12] += 3.2; o = np.sort(a, 1); seam = o[:, 1] - o[:, 0]; is_p = a.argmin(1) < 12; col = np.where(is_p[:, None], dark, white); bump = -.018 * np.exp(-(seam / 1.6) ** 2); col = col * (1 - .55 * np.exp(-(seam / 1.0) ** 2))[:, None]; rough = .38
    elif kind == "basketball":
        ax = np.degrees(np.arccos(np.clip(np.abs(d[:, 0]), 0, 1))); s_ = np.min(np.abs(np.stack([np.degrees(np.arcsin(np.clip(d[:, 1], -1, 1))), np.degrees(np.arcsin(np.clip(d[:, 2], -1, 1))), ax - 40])), 0); k = np.exp(-(s_ / 1.5) ** 4)[:, None]; col = V(.50, .150, .032) * (1 - k) + dark * .5 * k; bump = -.02 * k[:, 0]; rough = .62
    elif kind == "baseball":
        t = np.linspace(0, 2 * np.pi, 400); a = .42; sm = np.stack([np.cos(t) * (1 - a) + a * np.cos(3 * t) * .9, np.sin(t) * (1 - a) - a * np.sin(3 * t) * .9, 2 * math.sqrt(a * (1 - a)) * np.sin(2 * t)], 1); sm /= np.linalg.norm(sm, axis=1)[:, None]; c = d @ sm.T; dist = np.degrees(np.arccos(np.clip(c.max(1), -1, 1))); at = c.argmax(1); stitch = (np.abs(dist - 5.2) < 2.6) & ((at * 108 / 400 + (dist - 5) * .06) % 1 < .42); col = np.where(stitch[:, None], V(.52, .045, .030), white * .98); col = np.where((dist < .9)[:, None], white * .55, col); bump = -.012 * np.exp(-(dist / 1.4) ** 2) + .008 * stitch; rough = .55
    else:
        col = np.tile(V(.215, .070, .026), (len(d), 1)); s_ = np.min(np.abs(np.stack([d[:, 0], d[:, 2]])), 0) / np.maximum(.25, np.sqrt(1 - d[:, 1] ** 2)); bump = -.012 * np.exp(-(s_ / .025) ** 2); col = col * (1 - .5 * np.exp(-(s_ / .018) ** 2))[:, None]; stripe = np.abs(np.abs(d[:, 1]) - .70) < .035; col = np.where(stripe[:, None] & (d[:, 2] > 0)[:, None], white, col); rough = .50
        w = np.sqrt(np.maximum(0, 1 - np.abs(d[:, 1]) ** 1.75)) / np.maximum(1e-3, np.sqrt(1 - d[:, 1] ** 2)); d = d * np.stack([w, np.full(len(d), 1.66), w], 1)
    m, nt = mat("ball" + kind); c_ = add(nt, "ShaderNodeAttribute", attribute_name="tint").outputs["Color"]; P_ = add(nt, "ShaderNodeTexCoord").outputs["Object"]; grain = add(nt, "ShaderNodeTexVoronoi", {"Vector": P_, "Scale": (34 if kind != "baseball" else 60) / r / 4}).outputs["Distance"] if kind in ("basketball", "football") else add(nt, "ShaderNodeTexNoise", {"Vector": P_, "Scale": 6 / r}).outputs[0]
    b = add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": c_, "Roughness": rough, "Coat Weight": .15 if kind == "soccer" else 0., "Normal": add(nt, "ShaderNodeBump", {"Height": grain, "Strength": .35 if kind in ("basketball", "football") else .05, "Distance": r * .02}).outputs[0]}); add(nt, "ShaderNodeOutputMaterial", {"Surface": b.outputs[0]})
    o = mesh_obj("ballskin", d * (1 + bump)[:, None] * r, f, [m]); sets.vcol(o, "tint", col); o.parent = e
    if kind == "football":
        lace = plain("lace", (.80, .79, .74), .6)
        for i in range(-4, 5): y = i * .11 * r; z = r * math.sqrt(1 - (abs(y) / r / 1.66) ** 1.75) * 1.012; l = places.pole("lace", [(-.17 * r, y, z * .985), (0, y, z), (.17 * r, y, z * .985)], .024 * r, lace); l.parent = e
        l = places.pole("lace", [(0, y, r * math.sqrt(1 - (abs(y) / r / 1.66) ** 1.75) * 1.006) for y in np.linspace(-.52 * r, .52 * r, 9)], .022 * r, lace); l.parent = e
    return e

def look_along(d, spin=0.):
    """Rotation that turns the ball's long side (-Y) to direction d, rolled by spin."""
    from mathutils import Vector, Quaternion
    q = Vector((0, -1, 0)).rotation_difference(Vector(d).normalized()); return q @ Quaternion((0, -1, 0), spin)

GOAL = {("soccer", "kick"): (V(.6, -57, .11), V(2.5, -79.5, 2.1), 3.2, -3.4), ("football", "kick"): (V(.4, -38, .25), V(-.4, -82.2, 6.6), 13., .5), ("football", "throw"): (V(-.3, -6, 2.0), V(3.0, -54, 1.9), 10., 0.), ("baseball", "throw"): (V(-.3, -7.6, 1.85), V(.2, -25.6, .80), 1.15, .55), ("basketball", "shot"): (V(0, -26.4, 2.55), V(0, -34.46, 3.18), 2.35, 0.)}
def path(sport, move, s):
    """The ball's way through the stadium, s: 0-1. An illustration, not a real shot."""
    a, b, up, bend = GOAL.get((sport, move), GOAL[("soccer", "kick")]); return a + (b - a) * s + V(bend * 4 * s * (1 - s), 0, up * 4 * s * (1 - s))

# ── money ──
BRICK = V(.1559, .0663, .110)              # a thousand notes: ten bundles of a hundred
def pile(volume):
    """Real size: the bricks of a pile next to the Runner. → centres, size of one"""
    k = max(1., (volume / BRICK.prod() / 9000) ** (1 / 3)); b = BRICK * k * 1.02; n = max(8, int(round(volume / (BRICK * k).prod()))); h = float(np.clip(volume ** (1 / 3) * .95, .55, 1.75)); a = volume / h; w = math.sqrt(a * 1.7); d = a / w
    nx, ny = max(2, round(w / b[0])), max(2, round(d / b[1])); nz = math.ceil(n / (nx * ny)); g = np.array([(i, j, l) for l in range(nz) for j in range(ny) for i in range(nx)], float)[:n]; rng = np.random.default_rng(5); c = (g + [.5, .5, .5]) * b; c[:, 0] += .62; c[:, 1] += -.10 - .15 * ny * b[1]
    order = np.lexsort((rng.random(n), g[:, 2] + rng.random(n) * .9)); return c[order], b, (nx * b[0], ny * b[1], nz * b[2])
def paper(name, bands=True):
    m, nt = mat(name); q = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeAttribute", attribute_name="uvw").outputs["Vector"]}).outputs; r = add(nt, "ShaderNodeAttribute", attribute_name="rnd").outputs["Fac"]
    col = _mix(nt, r, (.15, .235, .165), (.235, .33, .22)); edge = math_(nt, "ADD", .5, math_(nt, "MULTIPLY", math_(nt, "SINE", math_(nt, "MULTIPLY", q[2], 2 * math.pi * 10)), .5)); near = lambda a, at, w: math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", a, at)), w)
    if bands: col = _mix(nt, math_(nt, "MULTIPLY", edge, .55), col, (.40, .47, .36)); col = _mix(nt, near(q[0], .5, .10), col, srgb("#D9A45A"))
    else: col = _mix(nt, _any(nt, near(q[0], .5, .16)), col, (.42, .50, .38))
    places._surface(nt, col, .72, spec=.2); return m
CUBE = np.array([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]); FACES = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
def many_boxes(name, n, m, rng):
    o = mesh_obj(name, np.zeros((8 * n, 3)), (FACES[None] + 8 * np.arange(n)[:, None, None]).reshape(-1, 4), [m]); o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons)); o.data.attributes.new("uvw", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.tile(CUBE + .5, (n, 1)).astype(np.float32).ravel()); o.data.attributes.new("rnd", "FLOAT", "POINT").data.foreach_set("value", np.repeat(rng.random(n), 8).astype(np.float32)); return o
def put(o, v): o.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); o.data.update()

def varied(name, *cols):
    """One colour per copy, by chance."""
    m, nt = mat(name); r = add(nt, "ShaderNodeObjectInfo").outputs["Random"]; ramp = add(nt, "ShaderNodeValToRGB", {0: r}); c = ramp.color_ramp; c.interpolation = "CONSTANT"
    while len(c.elements) < len(cols): c.elements.new(.5)
    for i, (e, h) in enumerate(zip(c.elements, cols)): e.position = i / len(cols); e.color = (*srgb(h), 1)
    add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": ramp.outputs[0], "Roughness": .55}).outputs[0]}); return m
def thing(kind):
    """One small generic model, about 1 m long, standing on z = 0."""
    cream, dark, teal, lit = plain("t_cream", (.62, .58, .50), .7), plain("t_dark", srgb("#24383E"), .5), varied("t_teal", "#2C7A84", "#C96F54", "#C9A15A", "#6F8E92", "#E4DCCB"), glow("t_lit", (1, .72, .34), 3.2); obs = []
    if kind == "house":
        obs += [box("w", (0, 0, .31), (.74, .62, .62), cream, .01)]; r = varied("t_roof", "#A4553D", "#2F6670", "#7A4A3A", "#B98A4E", "#44585E"); v = [(-.39, -.36, .58), (-.39, .36, .58), (.39, .36, .58), (.39, -.36, .58), (0, -.36, .98), (0, .36, .98)]; q = mesh_obj("roof", v, [(0, 4, 5, 1), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2), (0, 1, 2, 3)], [r]); q.data.polygons.foreach_set("use_smooth", [False] * 5); obs.append(q)
        obs += [box("d", (0, -.315, .13), (.13, .02, .26), dark), box("wi", (-.23, -.315, .40), (.17, .02, .17), lit), box("wi", (.23, -.315, .40), (.17, .02, .17), lit), box("ch", (.22, .1, .84), (.09, .09, .22), cream)]
    elif kind == "car":
        obs += [box("b", (0, 0, .165), (.42, 1.0, .17), teal, .05), box("c", (0, .06, .30), (.36, .52, .15), dark, .05)]
        for x in (-.19, .19):
            for y in (-.30, .31): a = np.linspace(0, 2 * np.pi, 17)[:-1]; vv = [(x + s * .045, y + .10 * math.cos(q), .10 + .10 * math.sin(q)) for s in (-1, 1) for q in a]; obs.append(mesh_obj("wh", vv, [(i, (i + 1) % 16, 16 + (i + 1) % 16, 16 + i) for i in range(16)] + [tuple(range(15, -1, -1)), tuple(range(16, 32))], [dark]))
        obs += [box("l", (x, -.50, .19), (.09, .02, .05), lit) for x in (-.14, .14)]
    elif kind == "plane":
        v, f, _ = tube([(0, -.52, .22), (0, -.47, .225), (0, -.36, .23), (0, .20, .23), (0, .40, .25), (0, .52, .28)], [.008, .035, .055, .055, .035, .010], seg=16); obs.append(mesh_obj("fu", v, f, [cream]))
        for s in (-1, 1): obs += [mesh_obj("wing", [(0, -.10, .20), (s * .50, .16, .23), (s * .50, .22, .23), (0, .10, .20), (0, -.10, .215), (s * .50, .16, .236), (s * .50, .22, .236), (0, .10, .215)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 2, 6, 7), (1, 5, 6, 2)], [teal]), mesh_obj("tail", [(0, .40, .44), (s * .17, .50, .45), (s * .17, .54, .45), (0, .50, .44)], [(0, 1, 2, 3)], [teal]), mesh_obj("en", *tube([(s * .085, .10, .26), (s * .085, .30, .26)], [.026, .020], seg=12)[:2], [dark])]
        obs.append(mesh_obj("fin", [(0, .32, .27), (0, .46, .47), (0, .54, .47), (0, .50, .28), (.006, .32, .27), (.006, .46, .47), (.006, .54, .47), (.006, .50, .28)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2)], [teal]))
    else:              # worker: a simple standing figure
        for pts, r_, m_ in (([(0, 0, 0), (0, 0, .30), (0, 0, .44), (0, 0, .74), (0, 0, .80)], [.10, .105, .12, .155, .06], teal), ([(0, 0, .80), (0, 0, .83), (0, 0, .92), (0, 0, 1.0), (0, 0, 1.03)], [.03, .075, .098, .075, .02], cream)): v, f, _ = tube(pts, r_, seg=16, squash=.72 if m_ is teal else 1); obs.append(mesh_obj("w", v, f, [m_]))
    # One mesh for all copies.
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); mats, vs, fs, ix = [], [], [], []
    for o in obs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); base = len(vs); vs += [tuple(o.matrix_world @ v.co) for v in me.vertices]; m_ = me.materials[0]
        if m_ not in mats: mats.append(m_)
        fs += [tuple(base + i for i in p.vertices) for p in me.polygons]; ix += [mats.index(m_)] * len(me.polygons); bpy.data.objects.remove(o)
    o = mesh_obj("thing", vs, fs, mats, idx=ix); o.data.polygons.foreach_set("use_smooth", [kind in ("plane", "worker")] * len(fs)); me = o.data; bpy.data.objects.remove(o); return me
def rows(n):
    """n places in straight rows on the lab floor around the Runner, nearest first. → points, gap"""
    gap = min(1.15, math.sqrt(150 / max(n, 1)) * .88); k = int(7.4 / gap) + 1; pts = [(i * gap, j * gap) for i in range(-k, k + 1) for j in range(-k, k + 1)]; pts = [(x, y) for x, y in pts if not (abs(x) < .46 and abs(y) < .46) and math.hypot(x, y) < 9.2]; pts.sort(key=lambda p: math.hypot(p[0] * 1.35, p[1])); return np.array(pts[:n]), gap

# ── everything that is there ──
def build(tl, D, B, frames, blocks, fps):
    """→ (camera facts, ticks, objects that belong to the lab)"""
    C, ticks, lab = {}, [], []; sub = tl.get("subject") or {}; kinds = {sh["kind"] for sh, _, _ in blocks}; shots_ = tl["shots"]; link = bpy.context.scene.collection.objects.link; new = lambda f: [f(), None][1]
    span = lambda *ks: [(sh, b0, n) for sh, b0, n in blocks if sh["kind"] in ks]
    def during(objs, *ks): R = [(b0, b0 + n) for _, b0, n in span(*ks)]; ticks.append(lambda f: [setattr(o, "hide_render", not any(a <= f < b for a, b in R)) for o in objs])
    family = lambda e: [e, *e.children]
    if sub.get("ball"):
        sport, move = sub["ball"], sub.get("move", "kick"); R0 = RADIUS[sport]; C["ball"] = {}; C["move"] = move; C["near"] = max(.55, R0 * 10.5); e = ball(sport); prev = None
        long = sport == "football"; tee = R0 * 1.66 if long and move == "kick" else R0
        hand = lambda fr, s_: (lambda W, w: w + fr["root"] + W @ (B.b["finger3-1." + s_]["h"] - B.b["wrist." + s_]["h"]) * .95)(*fr["fk"]["wrist." + s_])
        if move == "kick":       # where the foot meets it
            F = B.fk(pose_at(KICK, HIT)); base = B.soles(B.fk(pose_at(KICK, .30)))["L"][1][1]; so = B.soles(F); toe = F["toes.R"][1] + V(0, base - so["L"][1][1], grounded(B, F)); rest = C["rest"] = V(toe[0], toe[1] - R0 * .92, tee)
        def carried(fr):
            r = hand(fr, "R")
            if move == "shot" or fr.get("q", 0) < .12: l = hand(fr, "L"); return (r + l) / 2 + V(0, -.02, .02)
            W = fr["fk"]["wrist.R"][0]; return r + W @ V(0, 0, 0) + V(0, -.02, R0 * .55)
        def at(sh, i, n, fr):
            """→ position, direction, spin angle of the ball in a frame"""
            k = sh["kind"]; t = (i - 1) / fps
            if k == "flight":
                u = min(1.04, max(-.04, t * fps / max(1, sh["frames"] - 1))); s_ = sh.get("k0", 0) + (sh.get("k1", 1) - sh.get("k0", 0)) * u; s_ = .03 + .90 * s_; p = path(sport, move, s_); d = path(sport, move, s_ + .01) - p; return p, d, 26 * s_ * (1 if long else .6), s_
            if move == "kick":
                if k == "address": return V(-.10, -1.35, tee), V(0, 0, 1) if long else V(0, -1, 0), 0., None
                q = fr.get("q", 0); go = max(0., q - HIT) * .9; d = V(-.02, -1, .34 if sport == "soccer" else .62); d /= np.linalg.norm(d); p = rest + d * 24 * go
                return p, V(0, .25 + min(1, 9 * go), 1) if long else V(0, -1, 0), -30 * go, None
            q = fr.get("q", 0); go = max(0., q - HIT) * .9
            if go <= 0: return carried(fr), V(0, -1, .12), 0., None
            i0 = next((j for j, g in enumerate(frames_of(sh)) if g.get("q", 0) >= HIT), 0); p0 = carried(frames_of(sh)[i0]); d = V(0, -1, .16 if move == "throw" else 1.5); d /= np.linalg.norm(d); return p0 + d * (24 if move == "throw" else 7) * go, d, 40 * go, None
        def frames_of(sh): return next(frames[b0:b0 + n] for q, b0, n in blocks if q is sh)
        for sh, b0, n in blocks:
            if sh["kind"] == "strike" and move != "kick": C["rest"] = carried(next((g for g in frames[b0:b0 + n] if g.get("q", 0) >= HIT), frames[b0]))
        for sh, b0, n in blocks:
            if sh["kind"] not in ("address", "windup", "strike", "flight"): continue
            for i in range(n):
                p, d, w, s_ = at(sh, i, n, frames[b0 + i]); q = look_along(d, w) if long else look_along(V(0, -1, 0)) @ __import__("mathutils").Quaternion((1, .25, .1), w)
                if prev and prev.dot(q) < 0: q = -q
                prev = q; e.location = p; e.rotation_quaternion = q; e.keyframe_insert("location", frame=b0 + i); e.keyframe_insert("rotation_quaternion", frame=b0 + i); C["ball"][b0 + i] = (np.array(p), np.array(d), s_)
        during(family(e), "address", "windup", "strike", "flight")
        if span("flight"):        # the glowing line it leaves behind
            pts = [path(sport, move, .03 + .96 * j / 160) for j in range(161)]; v, f, uv = tube(pts, [R0 * .20] * 161, seg=8); m, nt = mat("trail"); y = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs[1]; now = value(nt, "trail"); gone = math_(nt, "SUBTRACT", now, y); on = math_(nt, "GREATER_THAN", gone, .004); fade = math_(nt, "EXPONENT", math_(nt, "MULTIPLY", gone, -3.4))
            add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeMixShader", {0: math_(nt, "MULTIPLY", on, math_(nt, "MULTIPLY", fade, .62)), 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: add(nt, "ShaderNodeEmission", {0: (*AMBER, 1), 1: 3.2}).outputs[0]}).outputs[0]}); m.cycles.emission_sampling = "NONE"; o = sets.no_shadow(mesh_obj("trail", v, f, [m], uv=uv)); during([o], "flight"); ticks.append(lambda f, now=now: setattr(now, "default_value", ((C["ball"].get(f, (0, 0, 0))[2] or 0) - .03) / .96))
        if span("spin"):          # in the lab, four times as big, in streams of air
            before = set(bpy.data.objects); k = .42 / (R0 * (1.66 if long else 1)); big = ball(sport, k); mid = C["spin"] = V(0, 0, 1.18); big.location = mid; r = R0 * k; prev = None
            for sh, b0, n in span("spin"):
                for i in range(n):
                    w = 5.5 * ((i - 1) / fps + sh["frame0"] / fps); q = look_along(V(0, -1, .10), w) if long else look_along(V(0, -1, 0)) @ __import__("mathutils").Quaternion((1, 0, .12), -w)
                    if prev and prev.dot(q) < 0: q = -q
                    prev = q; big.rotation_quaternion = q; big.keyframe_insert("rotation_quaternion", frame=b0 + i)
            m, nt = mat("air"); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; seed = add(nt, "ShaderNodeAttribute", attribute_name="rnd").outputs["Fac"]; ph = math_(nt, "FRACT", math_(nt, "SUBTRACT", math_(nt, "ADD", math_(nt, "MULTIPLY", uv[1], 1.7), math_(nt, "MULTIPLY", seed, 7)), math_(nt, "MULTIPLY", sets.clock(nt), 1.15))); ends = math_(nt, "MULTIPLY", math_(nt, "MINIMUM", 1, math_(nt, "MULTIPLY", uv[1], 6)), math_(nt, "MINIMUM", 1, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", 1, uv[1]), 6)))
            add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeMixShader", {0: math_(nt, "MULTIPLY", ends, math_(nt, "ADD", .10, math_(nt, "MULTIPLY", math_(nt, "POWER", ph, 2.2), .85))), 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: add(nt, "ShaderNodeEmission", {0: _mix(nt, seed, AMBER, srgb("#8FD0D8")), 1: 2.6}).outputs[0]}).outputs[0]}); m.cycles.emission_sampling = "NONE"
            vv, ff, uu, rr = [], [], [], []; rng = np.random.default_rng(8); curl = 0. if long or move == "shot" else -.85
            for x0 in np.linspace(-.45, 1.5, 6):      # none between the ball and the camera
                for z0 in np.linspace(-1.7, 1.7, 9):
                    z0 += rng.uniform(-.09, .09); rad = math.sqrt(max(.05, 1 - min(1, abs(x0)) ** 2)) if abs(x0) < 1 else .12; p = V(-3.4, z0); line = []
                    for _ in range(170):      # smooth flow past a turning cylinder; it comes from ahead (-Y)
                        q = p @ p; a2 = rad * rad * 1.05; ux = 1 + a2 * (p[1] ** 2 - p[0] ** 2) / q ** 2 + curl * rad * p[1] / q; uz = -2 * a2 * p[0] * p[1] / q ** 2 - curl * rad * p[0] / q; u_ = V(ux, uz); p = p + u_ / max(.35, np.linalg.norm(u_)) * .042; s_ = np.linalg.norm(p)
                        if s_ < rad * 1.06: p = p / s_ * rad * 1.06
                        line.append((mid[0] + x0 * r * 1.05, mid[1] + p[0] * r * (1.66 if long else 1), mid[2] + p[1] * r))
                    v, f, uv = tube(line[::3], [.0024] * len(line[::3]), seg=6); b_ = len(vv); vv += v; uu += uv; ff += [tuple(b_ + i for i in q) for q in f]; rr += [rng.random()] * len(v)
            o = sets.no_shadow(mesh_obj("air", vv, ff, [m], uv=uu)); o.data.attributes.new("rnd", "FLOAT", "POINT").data.foreach_set("value", np.array(rr, np.float32)); objs = [q for q in bpy.data.objects if q not in before]; lab += objs; during(objs, "spin")
    if sub.get("volume"):
        rng = np.random.default_rng(9); c, b, C["pile"] = pile(sub["volume"]); n = len(c); heap = many_boxes("cashpile", n, paper("cashpaper"), rng); turn = rng.normal(0, .035, n); cs, sn = np.cos(turn), np.sin(turn); q = CUBE[None] * b * .985; q = np.repeat(q, n, 0); box_ = np.stack([q[..., 0] * cs[:, None] - q[..., 1] * sn[:, None], q[..., 0] * sn[:, None] + q[..., 1] * cs[:, None], q[..., 2]], -1); first = next((i for i, s_ in enumerate(shots_) if s_["kind"] == "cash"), 0); last = max([i for i, s_ in enumerate(shots_) if s_["kind"] == "cash"] or [0]); state = {}
        def level(f):
            """How much of the pile is there in this frame (0-1)."""
            for sh, b0, m_ in blocks:
                if b0 <= f < b0 + m_:
                    i = shots_.index(sh); u = min(1, max(0, (f - b0 - 1) / max(1, sh["frames"] - 1)))
                    if sh["kind"] == "cash": return sh["k0"] + (sh["k1"] - sh["k0"]) * u
                    if sh["kind"] == "rain": return sh.get("k0", 0)
                    return 0. if i < first else 1.
            return 1.
        lands = (np.arange(n) + .5) / n * .93; total = sum(s_["frames"] for s_ in shots_ if s_["kind"] == "cash") / fps or 1.
        def drop(f):
            g = level(f); key = round(g, 5)
            if state.get("g") == key: return
            state["g"] = key; wait = (lands - g) * total      # seconds until this one lands
            fall = np.clip(wait, 0, .60); z = 4.9 * fall ** 2 * 1.6; v = box_ + c[:, None]; v[..., 2] += z[:, None]; v[wait > .60] = (0, 0, -5); put(heap, v)
        ticks.append(drop); C["level"] = level
        if span("rain"):
            m_ = 420; note = many_boxes("notes", m_, paper("notepaper", False), rng); p0 = np.stack([rng.uniform(-2.6, 2.6, m_), rng.uniform(-2.4, 2.4, m_), rng.uniform(.0, 4.4, m_)], 1); keep = np.hypot(p0[:, 0], p0[:, 1]) > .42; ax = rng.normal(0, 1, (m_, 3)); ax /= np.linalg.norm(ax, axis=1)[:, None]; w = rng.uniform(1.2, 3.6, m_); a0 = rng.uniform(0, 6.28, m_); flat = CUBE * V(.156, .066, .0009)
            def flutter(f):
                sh = next((sh for sh, b0, k in span("rain") if b0 <= f < b0 + k), None); note.hide_render = sh is None
                if sh is None: return
                b0 = next(b0 for q, b0, _ in blocks if q is sh); t = (f - b0) / fps + sh["frame0"] / fps; a = a0 + w * t; K = np.cross(np.broadcast_to(ax[:, None], (m_, 8, 3)), flat[None]); v = flat[None] * np.cos(a)[:, None, None] + K * np.sin(a)[:, None, None] + ax[:, None] * (flat[None] @ ax[:, :, None]) * (1 - np.cos(a))[:, None, None]
                p = p0.copy(); p[:, 2] = (p0[:, 2] - .42 * t) % 4.4 + .02; p[:, 0] += .16 * np.sin(1.3 * t + a0); p[:, 1] += .12 * np.cos(1.1 * t + 2 * a0); v = v + p[:, None]; v[~keep] = (0, 0, -5); put(note, v)
            ticks.append(flutter)
        if span("versus"):
            p, gap = rows(sub["count"]); me = thing(sub.get("thing", "house")); col = bpy.data.collections; R = 30; rings = []; k = gap * (.80 if sub.get("thing") != "worker" else .95)
            for i in range(R):
                c_ = col.new("row%d" % i); bpy.context.scene.collection.children.link(c_); rings.append(c_)
            for i, (x, y) in enumerate(p): o = bpy.data.objects.new("thing", me); lab.append(o); o.location = (x, y, 0); o.scale = (k,) * 3; rings[min(R - 1, int(math.sqrt((i + .5) / len(p)) * R))].objects.link(o)
            C["rows"] = float(np.abs(p).max()) + gap; V_ = span("versus")
            def appear(f):
                hit = next(((sh, b0, m_) for sh, b0, m_ in V_ if b0 <= f < b0 + m_), None)
                if hit is None: [setattr(c_, "hide_render", True) for c_ in rings]; return
                sh, b0, m_ = hit; g = 1. if sh.get("k0", 0) > 0 else S(.0, .55, (f - b0 - 1) / max(1, sh["frames"] - 1)); [setattr(c_, "hide_render", bool((i + .2) / R > g)) for i, c_ in enumerate(rings)]
            ticks.append(appear)
    if span("jolt"):              # rings of light run out from the head
        m, nt = mat("shock"); now = value(nt, "shock"); f_ = add(nt, "ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]; add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeAddShader", {0: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 1: add(nt, "ShaderNodeEmission", {0: (*AMBER, 1), 1: math_(nt, "MULTIPLY", now, math_(nt, "SUBTRACT", 1.2, f_))}).outputs[0]}).outputs[0]}); m.cycles.emission_sampling = "NONE"; made = []
        for sh, b0, n in span("jolt"):
            h = sh.get("hit", .12) * sh["frames"] / fps
            for j in range(4):
                a = [2 * math.pi * i / 72 for i in range(73)]; v, f, _ = tube([(0, math.cos(q), math.sin(q)) for q in a], [.006] * 73, seg=8); o = sets.no_shadow(mesh_obj("ring", v, f, [m])); made.append(o)
                for i in range(n):
                    q = (i - 1) / fps - h - j * .085; r = .02 + .62 * (1 - math.exp(-3.4 * max(0, q))); hd = frames[b0 + i]["fk"]["head"][1] + frames[b0 + i]["root"] + V(0, 0, .11); o.location = hd; o.scale = (1, r, r) if q > 0 else (.001,) * 3; o.keyframe_insert("location", frame=b0 + i); o.keyframe_insert("scale", frame=b0 + i)
            ticks.append(lambda f, b0=b0, n=n, h=h: setattr(now, "default_value", 5.5 * math.exp(-2.6 * max(0, (f - b0 - 1) / fps - h))) if b0 <= f < b0 + n else None)
        lab += made; during(made, "jolt")
    return C, ticks, lab

def camera(kind, var, u, c, i):
    """→ position, aim, lens. c: facts from build() and scene.py; i: Blender frame."""
    hip, e = c["hip"], S(0, 1, u)
    if kind == "daze":
        w = lambda a, b: math.sin(a * u * 3 + b); p = V(.10 * w(1.3, 0), .3 + .06 * w(1.0, 1), .98 + .07 * w(1.7, 2)); return p, p + (V(.5 + .5 * w(1.1, .4), -6, 1.0 + .5 * w(1.5, 1)) if var % 2 == 0 else V(.2 + .7 * w(.9, .3), -6, 2.1 + .5 * w(1.2, 2))), 26
    if kind == "spent": return ((V(-2.45 + .3 * u, -1.05 + .1 * u, .74), V(0, -.26, .80), 44), (V(-.75 + .1 * u, -2.5 + .3 * u, .30), V(0, -.24, .86), 42))[var % 2]
    if kind == "engine":
        a = math.radians((-28 + 26 * u, -98 + 20 * u, 62 - 22 * u)[var % 3]); r = (3.3 - .3 * u, 3.2 - .3 * u, 3.2 - .3 * u)[var % 3]; m = c["mid"] * .35 + V(0, 0, .98) * .65; return V(-math.cos(a) * r, math.sin(a) * r, (1.05, 1.0, .42)[var % 3]), m, 46
    if kind == "jolt": return c["orbit"](c["mid"], 6 - 10 * u, 1.42 - .10 * u, .02), c["mid"] + V(0, 0, -.02), 50
    if kind == "spin": m = c["spin"]; a = math.radians((-20 + 34 * u, 38 - 26 * u)[var % 2]); r = (2.75 - .35 * u, 2.05 - .2 * u)[var % 2]; return m + V(-math.cos(a) * r, math.sin(a) * r, (.30, -.12)[var % 2]), m, 50
    if kind in ("address", "windup", "strike", "flight") and i in c.get("ball", {}):
        b, d, s_ = c["ball"][i]; d = d / max(1e-6, np.linalg.norm(d))
        if kind == "address":
            low = b[2] < .5      # on the ground, or in his hands
            if var % 2 == 0: return ((V(b[0] + .30 - .12 * u, b[1] - 1.55 + .22 * u, .15), V(b[0] - .02, b[1] + .9, .66), 34) if low else (hip + V(-.75 + .1 * u, -1.75 + .3 * u, .10), b * .55 + (hip + V(0, 0, .42)) * .45, 42))
            return (V(b[0] - .11 + .03 * u, b[1] + 1.10 - .14 * u, .20), V(b[0] - .35, b[1] - 9, 1.0), 38) if low else (hip + V(-1.75 + .2 * u, -.55, .28), b * .6 + (hip + V(0, 0, .4)) * .4, 48)
        if kind == "windup": return ((hip + V(-3.3 + .4 * u, -.55 + .2 * u, -.18), hip + V(0, -.12, .02), 46), (hip + V(-1.05 + .1 * u, -3.0 + .4 * u, -.52), hip + V(0, 0, .04), 42))[var % 2]
        if kind == "strike":
            if c["move"] == "kick": q = c["rest"]; return V(q[0] - 2.1 + .1 * u, q[1] - .60, .24), V(q[0], q[1] * .35 + b[1] * .65 + .10, .36 + .25 * (b[2] - q[2])), 40
            q = c["rest"]; return q + V(-1.9 + .1 * u, -1.05, -.10), q * .6 + b * .4 + V(0, .06, -.16), 42
        side = np.cross(d, V(0, 0, 1)); side /= max(1e-6, np.linalg.norm(side)); far = c["near"]
        if var % 3 == 0: h = V(d[0], d[1], 0); h /= max(1e-6, np.linalg.norm(h)); return b - h * far * (1.35 - .25 * u) + V(0, 0, far * .34) + side * far * .62, b + h * far * .30 - V(0, 0, far * .10), 34
        if var % 3 == 1: return b - side * far * (1.9 - .2 * u) + d * far * (.9 - .3 * u) + V(0, 0, far * .12), b - d * far * .30, 38
        return b + d * far * (2.3 - 1.0 * u) + side * far * .30 - V(0, 0, far * .10), b - d * far * .3, 40
    if kind in ("cash", "rain") and "pile" in c:
        w, dp, h = c["pile"]; k = c["level"](i)
        if kind == "rain": return ((hip + V(-.8 + .1 * u, -2.7 + .35 * u, -.05), hip + V(0, 0, .36), 36), (hip + V(-.55, -1.9 + .15 * u, -.62), hip + V(.05, .2, .80), 32))[var % 2]
        reach = max(1.9, w + .9); far = max(3.2, reach * 2.05 + .8); mid = V(.62 + w / 2 - .42 * w * 0, .1, 0)
        if var % 2 == 0: g = S(0, 1, k); x = .30 + (w / 2 + .05) * g * .9; r = 3.1 + (far - 3.1) * g; return V(x - .30 * r, -.95 * r, 1.0 + .16 * r), V(x, 0, .98 - .10 * g), 40
        return V(.62 + w * .5 + (.9 - .5 * u) * w * .5, -1.5 - .35 * w, .55 + .3 * u), V(.62 + w * .42, .1, h * .42 + .1), 34
    if kind == "versus" and "rows" in c:
        w = min(c["rows"], 6.4); r = 3.4 + (w * 1.22 - .6) * S(0, .75, u) if c.get("fresh", True) else 2.8 + w * 1.22; a = math.radians(-12 + 16 * u); t = math.radians(17 + 9 * S(0, .75, u)); return V(-math.sin(a) * math.cos(t) * r, -math.cos(a) * math.cos(t) * r, math.sin(t) * r + .3), V(0, -.2, .55 - .5 * S(0, .75, u)), 33
    return None
