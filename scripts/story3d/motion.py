"""Motion for the 3D story templates: pure numpy, no Blender.

Joint angles in degrees, "+" = the natural forward/bending direction.
Each limb segment has a hanging frame H (straight down = rest) and a
fixed alignment to the mesh's rest pose, so angles read like anatomy.
Hand-made curves (no motion-capture data), so nothing here is licensed
from anyone.
"""
import numpy as np

def rx(d): a = np.radians(d); c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(d): a = np.radians(d); c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(d): a = np.radians(d); c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def axis_rot(k, d):
    k = np.asarray(k, float); k = k / np.linalg.norm(k); a = np.radians(d)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def align(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v = np.cross(a, b)
    s = np.linalg.norm(v)
    return np.eye(3) if s < 1e-8 else axis_rot(v, np.degrees(np.arctan2(s, a @ b)))
def part_rot(R, k):
    """A fraction k of rotation R."""
    ang = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))
    ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return np.eye(3) if ang < 1e-6 else axis_rot(ax, np.degrees(ang) * k)
def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

class Curve:
    """Periodic cubic (Catmull-Rom, non-uniform) through (phase, value)."""
    def __init__(s, pts):
        p = np.array(sorted(pts), float); s.x = np.concatenate([p[-2:, 0] - 1, p[:, 0], p[:2, 0] + 1]); s.y = np.concatenate([p[-2:, 1], p[:, 1], p[:2, 1]])
        s.m = np.gradient(s.y, s.x)
    def __call__(s, ph):
        ph = ph % 1.0; i = int(np.clip(np.searchsorted(s.x, ph) - 1, 0, len(s.x) - 2)); h = s.x[i + 1] - s.x[i]; t = (ph - s.x[i]) / h
        return ((2*t**3 - 3*t**2 + 1) * s.y[i] + (t**3 - 2*t**2 + t) * h * s.m[i] + (-2*t**3 + 3*t**2) * s.y[i + 1] + (t**3 - t**2) * h * s.m[i + 1])

# One sprint stride of one leg. Phase 0 = foot strike, 0.22 = toe-off,
# 0.65 = highest knee, 0.85-0.95 = late swing, where the hamstring brakes
# the lower leg while stretched (the moment the story is about).
TOE_OFF = 0.22
LATE_SWING = 0.875
HIP = Curve([(0, 32), (.07, 18), (.15, -6), (.22, -22), (.30, -27), (.40, -8), (.50, 28), (.58, 58), (.66, 74), (.75, 70), (.84, 54), (.92, 40)])
KNEE = Curve([(0, 20), (.07, 34), (.13, 36), (.22, 18), (.30, 46), (.40, 98), (.50, 126), (.58, 118), (.66, 96), (.75, 62), (.84, 28), (.92, 13)])
ANKLE = Curve([(0, 2), (.08, 16), (.14, 14), (.22, -28), (.32, -24), (.50, -6), (.70, 2), (.88, 6)])
TOES = Curve([(0, 0), (.12, 0), (.20, 32), (.26, 8), (.4, 0), (.7, 0)])

def sprint(p):
    """Pose at stride phase p (right leg); the left is half a stride off."""
    q = p + .5; s = np.sin(2 * np.pi * (p + .06))
    arm = lambda x: 10 + 52 * np.cos(2 * np.pi * (x - .70))  # opposite leg's partner
    return dict(lean=11, side=0, pelvis_yaw=9 * s, chest_yaw=-13 * s, pelvis_roll=3 * np.sin(4 * np.pi * p), head=-6,
        hipR=HIP(p), kneeR=KNEE(p), ankleR=ANKLE(p), toesR=TOES(p), hipL=HIP(q), kneeL=KNEE(q), ankleL=ANKLE(q), toesL=TOES(q),
        abdR=-2, abdL=-2, shR=arm(q), elR=96 + 16 * np.sin(2 * np.pi * (q - .5)), shL=arm(p), elL=96 + 16 * np.sin(2 * np.pi * (p - .5)),
        saR=13, saL=13, curl=66)

def limp(p):
    """The injured walk-out: right leg guarded, short steps, bent forward."""
    w = 2 * np.pi * p; k = np.sin(w)
    hop = .5 - .5 * np.cos(w + .3)
    return dict(lean=31, side=4, pelvis_yaw=5 * k, chest_yaw=-4 * k, pelvis_roll=5, head=8,
        hipR=30 + 9 * k, kneeR=30 + 17 * np.cos(w), ankleR=4, toesR=6, hipL=16 - 25 * k, kneeL=20 + 40 * hop, ankleL=4 - 6 * k + 26 * hop, toesL=0,
        abdR=2, abdL=3, shR=-28, elR=40, shL=22 + 12 * k, elL=66, saR=14, saL=26, curl=24)

# ankle = knee - hip keeps a foot flat on the floor.
STOP = dict(lean=56, side=5, pelvis_yaw=5, chest_yaw=-9, pelvis_roll=1, head=16,
    hipR=34, kneeR=27, ankleR=-7, toesR=0, hipL=36, kneeL=36, ankleL=0, toesL=0, abdR=5, abdL=6,
    shR=-30, elR=40, shL=46, elL=26, saR=14, saL=10, curl=18)

mix = lambda a, b, t: {k: a[k] + (b[k] - a[k]) * t for k in a}

class Body:
    def __init__(s, bones, sole):
        s.sole = sole
        s.b = {k: dict(parent=v["parent"], h=np.array(v["head"]), t=np.array(v["tail"])) for k, v in bones.items()}
        s.order = []
        def add(n):
            if n in s.order: return
            if s.b[n]["parent"]: add(s.b[n]["parent"])
            s.order.append(n)
        for n in s.b: add(n)
        d = lambda a, b: s.b[b]["h"] - s.b[a]["h"]; down = np.array([0, 0, -1.])
        s.al = {}
        for S in "LR":
            s.al["thigh" + S] = align(d("upperleg01." + S, "lowerleg01." + S), down)
            s.al["shank" + S] = align(d("lowerleg01." + S, "foot." + S), down)
            s.al["uarm" + S] = align(d("upperarm01." + S, "lowerarm01." + S), down)
            s.al["farm" + S] = align(d("lowerarm01." + S, "wrist." + S), down)
            ax = s.b["fingeraxis" + S] = d("finger2-1." + S, "finger5-1." + S); u = lambda v: v / np.linalg.norm(v)
            # Thumb: from sticking out to lying across the curled fingers.
            fd = u(d("finger3-1." + S, "finger3-2." + S)); palm = u(np.cross(ax, fd)) * (1 if S == "L" else -1)
            s.b["thumb" + S] = align(d("finger1-1." + S, "finger1-3." + S), .5 * fd + .45 * u(ax) + .6 * palm)
    def fk(s, a):
        """angles → {bone: (3x3 global rotation, head position)}, root at rest."""
        G = {}; pel = rz(a["pelvis_yaw"]) @ rx(a["lean"] * .35) @ ry(a["pelvis_roll"])
        chest = rz(a["chest_yaw"]) @ rx(a["lean"]) @ ry(a["side"])
        spine = ["spine05", "spine04", "spine03", "spine02", "spine01"]
        for i, n in enumerate(spine):
            t = (i + 1) / 5; G[n] = rz(a["pelvis_yaw"] * (1 - t) + a["chest_yaw"] * t) @ rx(a["lean"] * (.35 + .65 * t)) @ ry(a["side"] * t)
        hd = rx(a["lean"] * .45 + a["head"])
        for i, n in enumerate(["neck01", "neck02", "neck03", "head"]):
            t = (i + 1) / 4; G[n] = rz(a["chest_yaw"] * (1 - t)) @ rx(a["lean"] * (1 - .55 * t) + a["head"] * t)
        for S, m in (("L", 1), ("R", -1)):
            th = pel @ rx(-a["hip" + S] - a["lean"] * .35) @ ry(-m * a["abd" + S]); sh = th @ rx(a["knee" + S])
            for n in ("upperleg01.", "upperleg02."): G[n + S] = th @ s.al["thigh" + S]
            for n in ("lowerleg01.", "lowerleg02."): G[n + S] = sh @ s.al["shank" + S]
            G["foot." + S] = sh @ rx(-a["ankle" + S]); G["toes." + S] = G["foot." + S] @ rx(-a["toes" + S])
            ua = chest @ rx(-a["sh" + S]) @ ry(-m * a["sa" + S]); fa = ua @ rz(-m * 18) @ rx(-a["el" + S])
            for n in ("upperarm01.", "upperarm02."): G[n + S] = ua @ s.al["uarm" + S]
            for n in ("lowerarm01.", "lowerarm02.", "wrist."): G[n + S] = fa @ rz(m * 70) @ s.al["farm" + S]
        out = {}
        for n in s.order:
            p = s.b[n]["parent"]
            if n not in G:
                if n.startswith("finger") and not n.startswith("finger1"):
                    G[n] = G[p] @ axis_rot(s.b["fingeraxis" + n[-1]], (1 if n[-1] == "L" else -1) * a["curl"])
                elif n.startswith("finger1-1"): G[n] = G[p] @ part_rot(s.b["thumb" + n[-1]], min(1, a["curl"] / 60))
                else: G[n] = G[p] if p else pel
            pos = s.b[n]["h"] if not p else out[p][1] + out[p][0] @ (s.b[n]["h"] - s.b[p]["h"])
            out[n] = (G[n], pos)
        return out
    def soles(s, F):
        """Lowest point and position of each foot (heel, ball, toe tip)."""
        r = {}
        for S in "LR":
            R, p = F["foot." + S]; R2, p2 = F["toes." + S]; h, t = s.b["foot." + S]["h"], s.b["toes." + S]["h"]
            fl = s.sole
            pts = [p + R @ (np.array([h[0], h[1] + .055, fl]) - h), p + R @ (np.array([t[0], t[1], fl]) - h), p2 + R2 @ (np.array([t[0], t[1] - .062, fl]) - t)]
            r[S] = np.array(pts)
        return r

def solve_hand(body, a, warm=None):
    """Right hand onto the back of the right thigh."""
    x = np.array(warm if warm is not None else [a["shR"], a["saR"], a["elR"]], float)
    def err(x):
        F = body.fk({**a, "shR": x[0], "saR": x[1], "elR": x[2]}); R, p = F["upperleg02.R"]
        L = body.b["upperleg02.R"]; th = R @ body.al["thighR"].T  # hanging frame
        goal = p + th @ np.array([-.045, .135, -.17])
        W, wp = F["wrist.R"]; hand = wp + W @ (body.b["finger3-1.R"]["h"] - body.b["wrist.R"]["h"]) * .8
        return np.concatenate([hand - goal, .0006 * (x - np.array([-45, 16, 45]))])
    for _ in range(12):
        e = err(x); J = np.stack([(err(x + d) - e) / .5 for d in np.eye(3) * .5], 1)
        x = x - np.linalg.lstsq(J, e, rcond=None)[0].clip(-12, 12)
        x = np.clip(x, [-75, 0, 5], [40, 60, 120])
    return x

def build(bones, sole, T, fps):
    """T: shot times in seconds: slow, xray, pull, end. One entry per frame
    (plus one), each {fk, root}, and the camera's helper positions."""
    body = Body(bones, sole); sub = 8; dt = 1 / (fps * sub); n = int(round(T["end"] * fps)) + 2
    RUN = 1.75  # strides per second (a real sprint is ~2.2; this reads better)
    slow_len = T["xray"] - T["slow"]
    def rate(t):
        if t < T["slow"]: return RUN
        if t < T["pull"]:
            k = smoothstep(T["slow"], T["slow"] + .35, t); return RUN * (1 - k) + k * .034
        u = (t - T["pull"]); L = T["end"] - T["pull"]
        up = smoothstep(0, .22, u); return (.034 + (1.45 - .034) * up) * (1 - smoothstep(.35, min(2.3, L * .8), u))
    ts = np.arange(n * sub) * dt; ph = np.concatenate([[0], np.cumsum([rate(t) * dt for t in ts])])[:-1]
    # Land the slow motion on late swing of the right leg.
    ph += LATE_SWING - .012 - np.interp(T["slow"] + .55, ts, ph) + 40
    # Flight: body height between toe-off and the other foot's strike.
    grounded = lambda F: -min(p[:, 2].min() for p in body.soles(F).values())
    zoff = grounded(body.fk(sprint(TOE_OFF))); zon = grounded(body.fk(sprint(.5)))
    frames = []; y = 0.; prev = None; v = 6.9; warm = None
    for i, t in enumerate(ts):
        p = ph[i]; a = sprint(p); u = t - T["pull"]; L = smoothstep(.05, .75, u); S = smoothstep(1.35, 2.35, u)
        if L > 0: a = mix(a, limp(p), L)
        if S > 0: a = mix(a, STOP, S)
        if S > 0: a["lean"] += 1.6 * np.sin(2 * np.pi * u * .45)  # breathing
        H = smoothstep(.25, 1.1, u)
        if H > 0 and (warm is None or i % sub == 0): warm = solve_hand(body, a, warm)
        if H > 0: a["shR"], a["saR"], a["elR"] = [a[k] * (1 - H) + w * H for k, w in zip(("shR", "saR", "elR"), warm)]
        F = body.fk(a); so = body.soles(F); half = p % .5; z = grounded(F)
        fl = half > TOE_OFF
        if fl:
            s_ = (half - TOE_OFF) / (.5 - TOE_OFF); zf = zoff + (zon - zoff) * s_ + .035 * 4 * s_ * (1 - s_); z = zf * (1 - L) + z * L
        foot = "L" if so["L"][:, 2].min() < so["R"][:, 2].min() else "R"
        k = int(np.argmin(so[foot][:, 2])); cur = {q: so[q][:, 1].copy() for q in so}
        if prev is not None and (not fl or L > .6):
            d = cur[foot][k] - prev[foot][k]  # +Y = foot moving back under the body
            v += (max(-.5, d / dt) - v) * .3
        if prev is not None and fl and L <= .6: v = max(v, 0) if rate(t) > 1 else 6.6 * rate(t) / RUN
        if t < T["pull"]: v = 6.9 * rate(t) / RUN
        y -= v * dt; prev = cur
        if i % sub == 0: frames.append(dict(fk=F, root=np.array([0, y, z]), phase=p % 1, body=body))
    # Soften the landings: a real leg gives a little at foot strike.
    z = np.array([f["root"][2] for f in frames]); k = np.exp(-.5 * (np.arange(-3, 4) / 1.0) ** 2)
    for f, zs in zip(frames, np.convolve(np.pad(z, 3, mode="edge"), k / k.sum(), "valid")): f["root"][2] = zs
    return frames
