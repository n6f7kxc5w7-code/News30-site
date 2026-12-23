"""Motion for the 3D shot library: pure numpy, no Blender.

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

# The office: an ordinary walk, and what the numbers do to you.
WHIP = Curve([(0, 25), (.12, 18), (.30, 0), (.50, -11), (.60, -4), (.75, 22), (.88, 29)])
WKNEE = Curve([(0, 5), (.12, 17), (.30, 7), (.48, 9), (.60, 38), (.72, 60), (.86, 22), (.95, 5)])
WANK = Curve([(0, 1), (.08, -6), (.30, 7), (.46, 10), (.60, -16), (.74, 2), (.90, 3)])
def walk(p):
    q = p + .5; s = np.sin(2 * np.pi * (p + .2)); arm = lambda x: 2 + 19 * np.cos(2 * np.pi * x)
    return dict(lean=4, side=0, pelvis_yaw=5 * s, chest_yaw=-6 * s, pelvis_roll=2 * np.sin(4 * np.pi * p), head=2, hipR=WHIP(p), kneeR=WKNEE(p), ankleR=WANK(p), toesR=0, hipL=WHIP(q), kneeL=WKNEE(q), ankleL=WANK(q), toesL=0,
        abdR=0, abdL=0, shR=arm(q), elR=22 + 8 * np.cos(2 * np.pi * q), shL=arm(p), elL=22 + 8 * np.cos(2 * np.pi * p), saR=9, saL=9, curl=30)
_legs = dict(hipR=3, kneeR=5, ankleR=2, toesR=0, hipL=-2, kneeL=3, ankleL=5, toesL=0, abdR=4, abdL=5, pelvis_yaw=0, pelvis_roll=0)
STAND = dict(_legs, lean=2, side=0, chest_yaw=3, head=-3, shR=2, elR=16, shL=4, elL=18, saR=9, saL=9, curl=28)
SHOCK = dict(_legs, lean=9, side=0, chest_yaw=0, head=13, shR=128, elR=128, shL=128, elL=128, saR=34, saL=34, curl=26)      # hands on head
SLUMP = dict(_legs, lean=17, side=2, chest_yaw=0, head=30, shR=-6, elR=14, shL=-4, elL=12, saR=7, saL=7, curl=16)
CHEER = dict(_legs, lean=-5, side=0, chest_yaw=0, head=-16, shR=158, elR=38, shL=152, elL=48, saR=20, saL=22, curl=74)
OFFICE = ("walk", "screen", "shock", "slump", "cheer")

def solve_head(body, a, S, warm):
    """A hand onto the side of the head, wherever the head is."""
    m = 1 if S == "L" else -1; K = ("sh" + S, "sa" + S, "el" + S); x = np.array(warm if warm is not None else [a[k] for k in K], float)
    def err(x):
        F = body.fk({**a, **dict(zip(K, x))}); R, p = F["head"]; goal = p + R @ np.array([m * .098, -.020, .145]); W, wp = F["wrist." + S]; return np.concatenate([wp + W @ (body.b["finger3-1." + S]["h"] - body.b["wrist." + S]["h"]) * .9 - goal, .0005 * (x - np.array([120, 45, 125]))])
    for _ in range(14):
        e = err(x); J = np.stack([(err(x + d) - e) / .5 for d in np.eye(3) * .5], 1); x = np.clip(x - np.linalg.lstsq(J, e, rcond=None)[0].clip(-12, 12), [40, -10, 40], [175, 95, 150])
    return x

def office_clip(body, kind, seconds, fps, k0, k1):
    n = int(round(seconds * fps)) + 2; frames = []; ts = (np.arange(n) - 1) / fps; warm = {"L": None, "R": None}; y = 0.; grounded = lambda F: -min(p[:, 2].min() for p in body.soles(F).values()); prev = None
    for i, t in enumerate(ts):
        if kind == "walk": a = walk(.92 * t)
        else:
            b = 2 * np.pi * .28 * (t + 3 * k0); a = dict(STAND); a["lean"] += .5 * np.sin(b); a["chest_yaw"] += 2 * np.sin(b * .6); a["head"] += .8 * np.sin(b + 1)
            k = {"screen": 0., "shock": smoothstep(.05, .55, t + (9 if k0 else 0)), "slump": smoothstep(-.1, 1.1, t + (9 if k0 else 0)), "cheer": smoothstep(.0, .35, t + (9 if k0 else 0))}[kind]
            if k:
                q = dict({"shock": SHOCK, "slump": SLUMP, "cheer": CHEER}[kind]); q["lean"] += .9 * np.sin(b)
                if kind == "shock": q["head"] += 3 * np.sin(b * 1.7)
                if kind == "cheer": w = np.sin(2 * np.pi * 1.7 * t); q["shR"] += 9 * w; q["shL"] += 9 * w; q["elR"] -= 12 * w; q["elL"] -= 12 * w; c = 9 * max(0, -w); q["kneeR"] += 2 * c; q["kneeL"] += 2 * c; q["hipR"] += c; q["hipL"] += c; q["ankleR"] += c; q["ankleL"] += c
                a = mix(a, q, k)
                if kind == "shock":
                    for S in "LR":
                        warm[S] = solve_head(body, a, S, warm[S]); 
                        for name, v in zip(("sh", "sa", "el"), warm[S]): a[name + S] = STAND[name + S] * (1 - k) + v * k
        F = body.fk(a); so = body.soles(F); z = grounded(F)
        if kind == "walk":
            foot = "L" if so["L"][:, 2].min() < so["R"][:, 2].min() else "R"; j = int(np.argmin(so[foot][:, 2])); cur = {q: so[q][:, 1].copy() for q in so}
            v = 1.32 if prev is None else np.clip((cur[foot][j] - prev[foot][j]) * fps, .9, 1.8); y -= v / fps; prev = cur
        frames.append(dict(fk=F, root=np.array([0, y, z]), phase=0.))
    if kind == "walk":
        for ax in (1, 2):    # even out speed and height
            q = np.array([f["root"][ax] for f in frames]); w = np.exp(-.5 * (np.arange(-4, 5) / 1.8) ** 2); lo, hi = q[1] - q[0], q[-1] - q[-2]; q = np.concatenate([q[0] + lo * np.arange(-4, 0), q, q[-1] + hi * np.arange(1, 5)])
            for f, v in zip(frames, np.convolve(q, w / w.sum(), "valid")): f["root"][ax] = v
        end = frames[-1]["root"][1]
        for f in frames: f["root"][1] -= end - .4      # arrive in front of the screen
    return frames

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
            G["foot." + S] = sh @ ry(m * a.get("roll" + S, 0)) @ rx(-a["ankle" + S]); G["toes." + S] = G["foot." + S] @ rx(-a["toes" + S])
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
        goal = p + th @ np.array(body.hold)
        W, wp = F["wrist.R"]; hand = wp + W @ (body.b["finger3-1.R"]["h"] - body.b["wrist.R"]["h"]) * .8
        return np.concatenate([hand - goal, .0006 * (x - np.array([-45, 16, 45]))])
    for _ in range(12):
        e = err(x); J = np.stack([(err(x + d) - e) / .5 for d in np.eye(3) * .5], 1)
        x = x - np.linalg.lstsq(J, e, rcond=None)[0].clip(-12, 12)
        x = np.clip(x, [-75, 0, 5], [40, 60, 120])
    return x

RUN, SPEED = 1.75, 6.9  # strides per second (a real sprint is ~2.2; this reads better), metres per second

# What each injury shows: the part of the stride where that tissue is under
# most load (phase of the right leg), and where the hand goes afterwards
# (offset from the thigh bone: -x outer side, +y back, -z down).
H_BACK, H_FRONT, H_KNEE = (-.045, .135, -.17), (-.030, -.125, -.16), (-.030, -.105, -.215)
LOAD = {
    "hamstring":  dict(swing=(.64, .90), at=.875, hold=H_BACK),
    "quadriceps": dict(swing=(.24, .52), at=.40, hold=H_FRONT),
    "groin":      dict(swing=(.36, .62), at=.55, hold=H_FRONT),
    "calf":       dict(swing=(.00, .19), at=.15, hold=H_KNEE),
    "achilles":   dict(swing=(.00, .19), at=.16, hold=H_KNEE),
    "knee":       dict(swing=(-.10, .10), at=.07, hold=H_KNEE),
    "ankle":      dict(swing=(-.10, .10), at=.07, hold=H_KNEE, roll=17),
}

def clip(body, kind, target, seconds, fps, k0=0.0, k1=1.0):
    """Frames for one shot (one extra at each end, so motion blur has
    neighbours). kind: sprint, slow, xray, injury, pullup, hold, or one of
    OFFICE.
    k0..k1: which part of the slow phase range this shot covers, so
    several x-ray shots in a row move on instead of repeating."""
    if kind in OFFICE: return office_clip(body, kind, seconds, fps, k0, k1)
    L = LOAD[target]; body.hold = L["hold"]; sub = 8; dt = 1 / (fps * sub); n = int(round(seconds * fps)) + 2; lead = sub
    ts = (np.arange(n * sub) - lead) * dt; dur = max(seconds, .2)
    if kind == "sprint": ph = .30 + RUN * ts
    elif kind == "slow": a, b = L["swing"]; ph = a + (b - a) * (k0 + (k1 - k0) * ts / dur)
    elif kind in ("xray", "injury"): ph = L["at"] - .05 + .06 * (k0 + (k1 - k0) * ts / dur)
    elif kind == "pullup":
        r = lambda t: RUN * .8 * (1 - smoothstep(.35, 2.1, t)); ph = L["at"] + np.cumsum([r(max(t, 0)) * dt for t in ts])
    else: ph = np.full(len(ts), .95)
    grounded = lambda F: -min(p[:, 2].min() for p in body.soles(F).values())
    zoff = grounded(body.fk(sprint(TOE_OFF))); zon = grounded(body.fk(sprint(.5)))
    frames = []; y = 0.; prev = None; v = 5.5; warm = None
    for i, t in enumerate(ts):
        p = ph[i]; a = sprint(p); rate = (ph[min(i + 1, len(ph) - 1)] - ph[max(i - 1, 0)]) / (2 * dt); limping = stopped = 0.
        if kind == "pullup": limping, stopped = smoothstep(.0, .6, t), smoothstep(1.2, 2.2, t)
        if kind == "hold": limping = stopped = 1.
        if limping: a = mix(a, limp(p), limping)
        if stopped: a = mix(a, STOP, stopped); a["lean"] += 1.6 * stopped * np.sin(2 * np.pi * (t + .4) * .45)  # breathing
        H = 1. if kind == "hold" else smoothstep(.2, 1.0, t) if kind == "pullup" else 0.
        if H and (warm is None or i % sub == 0): warm = solve_hand(body, a, warm)
        if H: a["shR"], a["saR"], a["elR"] = [a[k] * (1 - H) + w * H for k, w in zip(("shR", "saR", "elR"), warm)]
        if "roll" in L and kind in ("slow", "xray", "injury"): a["rollR"] = L["roll"] * smoothstep(-.03, .07, (p + .5) % 1 - .5)
        F = body.fk(a); so = body.soles(F); half = p % .5; z = grounded(F); fl = half > TOE_OFF
        if fl:
            q = (half - TOE_OFF) / (.5 - TOE_OFF); z = (zoff + (zon - zoff) * q + .14 * q * (1 - q)) * (1 - limping) + z * limping
        foot = "L" if so["L"][:, 2].min() < so["R"][:, 2].min() else "R"; k = int(np.argmin(so[foot][:, 2])); cur = {q: so[q][:, 1].copy() for q in so}
        if kind in ("pullup", "hold"):
            if prev is not None and (not fl or limping > .6): v += (max(-.5, (cur[foot][k] - prev[foot][k]) / dt) - v) * .3
        else: v = SPEED * rate / RUN
        if kind == "hold": v = 0.
        y -= v * dt; prev = cur
        if i % sub == 0: frames.append(dict(fk=F, root=np.array([0, y, z]), phase=p % 1))
    # Soften the landings: a real leg gives a little at foot strike.
    z = np.array([f["root"][2] for f in frames]); k = np.exp(-.5 * (np.arange(-3, 4) / 1.0) ** 2)
    for f, zs in zip(frames, np.convolve(np.pad(z, 3, mode="edge"), k / k.sum(), "valid")): f["root"][2] = zs
    return frames
