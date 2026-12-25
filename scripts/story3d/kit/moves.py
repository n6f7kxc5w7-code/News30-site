"""Everything a figure can do, by name. One function per movement: time in,
joint angles out (motion.py explains the angles). The Runner (clip) and the
low-poly people (people.py) use the same ones, so a new movement works for
both. Hand-made curves: no motion-capture data, nothing licensed.

  @move("wave", 1.2)            the name, and how many seconds one round takes
  def f(t, o): return pose, how
  pose  angles that differ from standing
  how   seat: sits this high · hands: {"L": (x, y, z)} points to touch, in
        metres from the spot between the feet (-y = in front) · feet: same for
        the ankles · z: height above the ground · air: feet need not touch ·
        turn: (rx, ry, rz) the whole body · go: metres a second it walks
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import motion as M

MOVES = {}
def move(name, period, what=""):
    def reg(f): MOVES[name] = dict(f=f, period=period, what=what); return f
    return reg
sin = lambda x, p=0.: math.sin(2 * math.pi * (x + p))
BASE = dict(M.STAND, side=0, chest_yaw=0)
S_ = M.smoothstep
def P(**k): return k
def keys(u, ks):
    """Soft movement through (time 0-1, pose) keys."""
    x = np.array([k[0] for k in ks], float); names = sorted({n for _, q in ks for n in q}); out = {}; u = min(max(u, x[0]), x[-1]); i = min(int(np.searchsorted(x, u, "right")) - 1, len(x) - 2); h = x[i + 1] - x[i]; q = (u - x[i]) / h
    for n in names:
        y = np.array([k[1].get(n, BASE.get(n, 0)) for k in ks], float); m = np.gradient(y, x) if len(x) > 2 else np.zeros(2); m[0] = m[-1] = 0
        for j in range(1, len(y) - 1):
            if (y[j] - y[j - 1]) * (y[j + 1] - y[j]) <= 0: m[j] = 0      # no swinging past a turning point
        out[n] = float((2*q**3 - 3*q**2 + 1) * y[i] + (q**3 - 2*q**2 + q) * h * m[i] + (-2*q**3 + 3*q**2) * y[i + 1] + (q**3 - q**2) * h * m[i + 1])
    return out
bre = lambda t: dict(lean=2 + .6 * sin(t * .27), head=-2 + 1.2 * sin(t * .27, .2), chest_yaw=2 * sin(t * .13))
SIT = lambda t, h=.45: (P(lean=4 + .6 * sin(t * .27), head=4 + 1.5 * sin(t * .19), shR=22, elR=42, shL=24, elL=40, saR=8, saL=8, curl=30), dict(seat=h))

# ── standing about ──
@move("stand", 7.4)
def f(t, o): w = sin(t / 7.4); return dict(bre(t), pelvis_roll=2.2 * w, side=-2 * w, shR=3 + 2 * w, shL=4 - 2 * w), {}
@move("look up", 4)
def f(t, o): k = S_(.1, 1., t) if o.get("once") else 1; return dict(lean=-7 * k + .6 * sin(t / 4), head=-24 * k, shR=4, shL=2, chest_yaw=5 * sin(t / 4)), {}
@move("talk", 3.2)
def f(t, o): a = sin(t / 1.6); b = sin(t / 3.2); return dict(lean=3 + b, head=-2 + 3 * sin(t / 1.07), chest_yaw=6 * b, shR=30 + 12 * a, elR=78 + 16 * sin(t / 1.6, .2), saR=16 + 6 * b, shL=16 + 8 * b, elL=52 + 14 * sin(t / 1.6, .55), saL=12, curl=18), {}
@move("listen", 6)
def f(t, o): n = max(0, sin(t / 1.5)) * (sin(t / 6) > 0); return dict(bre(t), head=-1 + 7 * n, shR=30, elR=104, saR=-6, shL=30, elL=100, saL=-6, curl=50), {}
@move("point", 3)
def f(t, o): k = S_(0, .4, t) if o.get("once") else 1; return dict(lean=4, chest_yaw=(-10 + 2 * sin(t / 3)) * k, shR=4 + (84 + 4 * sin(t / 1.5)) * k, elR=16 - 8 * k, saR=9 + 4 * k, shL=6, elL=22, head=-3 - 2 * k, curl=20), {}
@move("argue", 1.8)
def f(t, o): a = sin(t / .6); b = sin(t / 1.8); return dict(lean=11 + 3 * b, head=-8 + 4 * a, chest_yaw=10 * b, shR=62 + 16 * a, elR=70 - 24 * a, saR=18, shL=38 + 14 * sin(t / .9), elL=84 + 14 * a, saL=24, hipR=14, kneeR=16, ankleR=2, hipL=-10, kneeL=8, ankleL=18, curl=16), {}
@move("shocked", 2)
def f(t, o): k = S_(.05, .5, t) if o.get("once") else 1; b = sin(t / 2); return {n: BASE[n] + (v - BASE[n]) * k for n, v in dict(M.SHOCK, lean=7 + b, head=11 + 3 * b).items()}, dict(hands={S: (m * .125, -.05, 1.62) for S, m in (("L", 1), ("R", -1))}, blend=k)
@move("slump", 5)
def f(t, o): k = S_(0, .6, t) if o.get("once") else 1; b = sin(t / 5); return {n: BASE.get(n, 0) + (v - BASE.get(n, 0)) * k for n, v in dict(M.SLUMP, lean=17 + b, head=30 + 2 * b, chest_yaw=1.5 * b).items()}, {}
@move("shiver", .5)
def f(t, o): j = sin(t / .125); return dict(lean=13, head=14 + 1.5 * j, chest_yaw=2.2 * j, hipR=9, kneeR=16, ankleR=7, hipL=7, kneeL=14, ankleL=7, abdR=0, abdL=0, shR=38, elR=112 + 2 * j, saR=-14, shL=42, elL=116 - 2 * j, saL=-14, curl=70), {}
@move("sweat", 3)
def f(t, o): k = S_(0, .8, t % 3) * (1 - S_(2.0, 2.8, t % 3)); return dict(lean=12 + 2 * sin(t / 1.5), head=6 - 10 * k, shR=10 + 112 * k, elR=20 + 104 * k, saR=10 + 16 * k, chest_yaw=-6 * k, shL=8, elL=26, hipR=7, kneeR=12, ankleR=5, hipL=7, kneeL=12, ankleL=5, curl=30), {}
@move("phone", 5)
def f(t, o): return dict(lean=5, head=22 + 2 * sin(t / 5), shR=34, elR=98 + 2 * sin(t / 1.25), saR=2, shL=5, elL=20, curl=52), {}
@move("photo", 4)
def f(t, o): return dict(lean=1, head=-2, chest_yaw=5 * sin(t / 4), shR=74, elR=96, saR=2, shL=74, elL=96, saL=2, curl=50), {}
@move("lean", 6)
def f(t, o): return dict(bre(t), lean=12, shR=48, elR=30, shL=48, elL=30, saR=10, saL=10), {}
# ── at work ──
@move("operate", 2.4)
def f(t, o): a = max(0, sin(t / 1.2)); b = max(0, sin(t / 1.2, .5)); return dict(lean=10, head=16, shR=46 + 12 * a, elR=62 - 18 * a, shL=46 + 12 * b, elL=62 - 18 * b, saR=6 + 5 * a, saL=6, curl=30), {}
@move("write", 2)
def f(t, o): return dict(lean=8, head=24, shR=38 + 1.5 * sin(t / .5), elR=88, saR=-4 + 3 * sin(t / 2), shL=30, elL=92, saL=-10, curl=46), {}
@move("carry", .5 / .46)
def f(t, o):
    a = M.walk(.92 * t); a.update(lean=-3, shR=38, elR=64, saR=4, shL=38, elL=64, saL=4, curl=40); return a, dict(go=1.2)
@move("hold", 6)
def f(t, o): return dict(bre(t), lean=-3, shR=38, elR=64, saR=4, shL=38, elL=64, saL=4, curl=40), {}
@move("push", .5 / .46)
def f(t, o): a = M.walk(.92 * t); a.update(lean=9, shR=44, elR=44, saR=4, shL=44, elL=44, saL=4, curl=60); return a, dict(go=1.2)
@move("hammer", 1.1)
def f(t, o): q = (t / 1.1) % 1; k = S_(0, .55, q) * (1 - S_(.62, .74, q)); return dict(lean=10 - 6 * k, head=12, chest_yaw=-8 * k, shR=30 + 96 * k, elR=50 + 46 * k, saR=8, shL=34, elL=60, hipR=12, kneeR=16, ankleR=4, hipL=-6, kneeL=8, ankleL=14, curl=76), {}
@move("stir", 1.2)
def f(t, o): return dict(lean=9, head=18, shR=44 + 6 * sin(t / 1.2), elR=66 + 7 * sin(t / 1.2, .25), saR=4 + 9 * sin(t / 1.2, .25), shL=32, elL=70, saL=4, curl=64), {}
@move("examine", 5)
def f(t, o): a = sin(t / 5); return dict(lean=24 + 2 * a, head=14, shR=54 + 4 * a, elR=48, shL=50 - 4 * a, elL=54, saR=4, saL=4, hipR=8, kneeR=10, ankleR=2, hipL=8, kneeL=10, ankleL=2, curl=40), {}
@move("crouch", 4)
def f(t, o): return dict(lean=22, head=6 + 2 * sin(t / 4), hipR=98, kneeR=112, ankleR=14, hipL=62, kneeL=122, ankleL=60, toesL=0, shR=52, elR=40, shL=40, elL=66, curl=30), {}
@move("vote", 3.6)
def f(t, o):
    k = keys((t % 3.6) / 3.6, [(0, P(x=0)), (.38, P(x=1)), (.55, P(x=1.25)), (.72, P(x=1.25)), (1, P(x=0))])["x"]; return dict(lean=4 + 7 * k, head=12 + 8 * k, shR=26 + 30 * k, elR=84 - 38 * k, shL=8, elL=26, curl=44), dict(hands={"R": (-.06, -.36 - .10 * min(k, 1), 1.16 - .10 * max(0, k - 1) * 4)})
@move("shake hands", 1.1)
def f(t, o): return dict(lean=6, head=-2 + 2 * sin(t / 1.1), chest_yaw=8, shL=4, elL=18, curl=36), dict(hands={"R": (-.02, -.46, 1.02 + .035 * sin(t / .55))})
@move("gavel", 1.6)
def f(t, o): q = (t / 1.6) % 1; k = S_(0, .5, q) * (1 - S_(.60, .72, q)); a, h = SIT(t, o.get("seat", .50)); a.update(shR=52 + 34 * k, elR=44 + 52 * k, saR=6, curl=76, head=2); return a, h
# ── sitting ──
@move("sit", 8)
def f(t, o): return SIT(t, o.get("seat", .45))
@move("type", 2)
def f(t, o): a, h = SIT(t, o.get("seat", .45)); a.update(lean=7, head=8 + 1.5 * sin(t / 2), curl=34 + 6 * sin(t / .25)); d = o.get("desk", .76); h["hands"] = {S: (m * .14, -.44 + .006 * sin(t / .5, p), d + .055 + .012 * sin(t / .25, p)) for S, m, p in (("L", 1, 0), ("R", -1, .4))}; return a, h
@move("sit talk", 3.2)
def f(t, o): a, h = SIT(t, o.get("seat", .45)); b = sin(t / 3.2); a.update(chest_yaw=7 * b, head=-2 + 4 * sin(t / 1.07), shR=36 + 12 * sin(t / 1.6), elR=72 + 14 * sin(t / 1.6, .2), saR=14, lean=5 + 2 * b, curl=18); return a, h
@move("sit cheer", 1.2)
def f(t, o): a, h = SIT(t, o.get("seat", .45)); w = sin(t / .6); a.update(shR=150 + 10 * w, elR=36 - 14 * w, shL=146 + 10 * w, elL=44 - 14 * w, saR=18, saL=20, head=-8, curl=60, lean=-2 + 3 * w); return a, h
@move("drive", 4)
def f(t, o): a, h = SIT(t, o.get("seat", .42)); w = 9 * sin(t / 4); a.update(lean=-6, head=2, chest_yaw=w * .3, curl=66); h["hands"] = {S: (m * .165 * math.cos(math.radians(w)), -.44, o.get("wheel", 1.0) - .10 + m * .17 * math.sin(math.radians(w))) for S, m in (("L", 1), ("R", -1))}; h["feet"] = {"L": (-.58, .16), "R": (-.58, .16)}; return a, h
@move("eat", 3)
def f(t, o): a, h = SIT(t, o.get("seat", .45)); k = S_(0, .9, t % 3) * (1 - S_(1.4, 2.3, t % 3)); a.update(shR=36 + 14 * k, elR=60 + 74 * k, saR=8, head=12 - 6 * k, curl=60, lean=7); return a, h
# ── moving ──
@move("walk", 1 / .92)
def f(t, o): return M.walk(.92 * t), dict(go=1.32)
@move("jog", 1 / 1.35)
def f(t, o): p = 1.35 * t; a = M.mix(M.sprint(p), M.walk(p), .42); a.update(lean=7, elR=88, elL=88, curl=60); q = p % .5; return a, dict(go=3.4, z=.05 * max(0, math.sin(math.pi * (q - .2) / .3)) if q > .2 else 0)
@move("run", 1 / M.RUN)
def f(t, o): p = M.RUN * t; q = p % .5; return M.sprint(p), dict(go=M.SPEED, z=.09 * math.sin(math.pi * (q - M.TOE_OFF) / (.5 - M.TOE_OFF)) if q > M.TOE_OFF else 0)
@move("limp", 1.1)
def f(t, o): a = M.limp(t / 1.1); return a, dict(go=.55)
@move("jump", 1.6)
def f(t, o):
    u = (t / 1.6) % 1; low = P(lean=34, hipR=62, kneeR=86, ankleR=24, hipL=62, kneeL=86, ankleL=24, shR=-42, elR=14, shL=-42, elL=14, head=-10); up = P(lean=-2, hipR=2, kneeR=6, ankleR=-32, hipL=0, kneeL=4, ankleL=-32, shR=160, elR=14, shL=160, elL=14, saR=10, saL=10, head=-14)
    a = keys(u, [(0, P()), (.24, low), (.40, up), (.60, dict(up, hipR=26, kneeR=48, hipL=20, kneeL=40, ankleR=-14, ankleL=-14)), (.74, dict(low, shR=20, shL=20)), (1, P())]); q = min(1, max(0, (u - .38) / .30)); return a, dict(z=.50 * 4 * q * (1 - q))
@move("celebrate", 1.4)
def f(t, o):
    u = (t / .7) % 1; q = min(1, max(0, (u - .30) / .5)); k = S_(0, .28, u) * (1 - S_(.3, .4, u)) + S_(.78, .9, u) * (1 - S_(.9, 1, u)) * .6; w = 10 * sin(t / 1.4); return dict(lean=-4 + 12 * k, head=-16, chest_yaw=w, hipR=30 * k + 26 * (q > 0) * math.sin(math.pi * q), kneeR=48 * k + 60 * math.sin(math.pi * q), ankleR=18 * k - 14 * math.sin(math.pi * q), hipL=30 * k, kneeL=48 * k + 14 * math.sin(math.pi * q), ankleL=18 * k - 16 * math.sin(math.pi * q), shR=150 + 14 * sin(t / .7), elR=34, shL=146 - 14 * sin(t / .7), elL=40, saR=20, saL=22, curl=78), dict(z=.26 * 4 * q * (1 - q))
@move("kick", 1.6)
def f(t, o):
    import acts; u = min(1, (t % 1.6) / 1.5); return keys(u, [(k, q) for k, q in acts.KICK]), {}
@move("throw", 1.6)
def f(t, o):
    import acts; u = min(1, (t % 1.6) / 1.5); return keys(u, [(k, q) for k, q in acts.THROW]), {}
@move("shoot", 1.8)
def f(t, o):
    import acts; u = min(1, (t % 1.8) / 1.5); return keys(u, [(k, q) for k, q in acts.SHOT]), dict(z=float(np.interp(u, [x for x, _ in acts.JUMP], [y for _, y in acts.JUMP])))
@move("serve", 2.4)
def f(t, o):
    u = (t / 2.4) % 1; a = keys(u, [(0, P(lean=6, chest_yaw=-20, shR=30, elR=50, shL=40, elL=40, hipL=12, kneeL=12, ankleL=0, hipR=-8, kneeR=10, ankleR=18)), (.30, P(lean=-8, chest_yaw=-42, shR=88, elR=112, saR=52, shL=165, elL=8, hipL=26, kneeL=48, ankleL=22, hipR=10, kneeR=46, ankleR=36, head=-28)), (.42, P(lean=2, chest_yaw=-4, shR=168, elR=18, saR=12, shL=70, elL=60, hipL=0, kneeL=4, ankleL=-28, hipR=-14, kneeR=16, ankleR=-24, head=-20)), (.58, P(lean=36, chest_yaw=34, shR=48, elR=26, saR=-24, shL=20, elL=84, hipL=36, kneeL=34, ankleL=-2, hipR=-26, kneeR=46, ankleR=-10, head=-14)), (1, P(lean=6, chest_yaw=-20, shR=30, elR=50, shL=40, elL=40, hipL=12, kneeL=12, ankleL=0, hipR=-8, kneeR=10, ankleR=18))]); a["curl"] = 78; q = min(1, max(0, (u - .36) / .16)); return a, dict(z=.12 * 4 * q * (1 - q))
@move("box", 1.4)
def f(t, o):
    g = P(lean=12, chest_yaw=-14, hipL=26, kneeL=30, ankleL=4, hipR=-8, kneeR=24, ankleR=32, shR=44, elR=128, saR=2, shL=52, elL=116, saL=2, head=6); j = max(0, math.sin(2 * math.pi * t / .7)) ** 3 if (t / .7) % 2 < 1 else 0; c = max(0, math.sin(2 * math.pi * t / .7)) ** 3 if (t / .7) % 2 >= 1 else 0; b = 5 * sin(t / .35)
    return dict(g, shL=52 + 36 * j, elL=116 - 106 * j, shR=44 + 44 * c, elR=128 - 116 * c, chest_yaw=-14 - 12 * j + 48 * c, lean=12 + 6 * (j + c), kneeL=30 + b, hipL=26 + b, kneeR=24 + b, hipR=-8 + b, curl=88), {}
@move("fall", 2.6)
def f(t, o):
    """Trips and ends on hands and knees, then sits back: no injury shown."""
    u = min(1, t / 1.3); a = keys(u, [(0, P(lean=12, hipR=30, kneeR=30, ankleR=0, hipL=-18, kneeL=26, ankleL=14, shR=20, shL=40, elR=60, elL=60)), (.35, P(lean=52, hipR=22, kneeR=52, ankleR=-10, hipL=-12, kneeL=48, ankleL=-20, shR=96, elR=24, shL=100, elL=24, head=-20)), (.75, P(lean=84, hipR=84, kneeR=92, ankleR=-30, hipL=76, kneeL=96, ankleL=-30, shR=86, elR=18, shL=86, elL=18, head=-26)), (1, P(lean=78, hipR=88, kneeR=98, ankleR=-32, hipL=80, kneeL=100, ankleL=-32, shR=80, elR=16, shL=80, elL=16, head=4))]); return a, dict(all=True)
@move("sleep", 5)
def f(t, o): return dict(lean=0 + .5 * sin(t / 5), head=6, chest_yaw=0, hipR=4, kneeR=8, ankleR=-20, hipL=2, kneeL=4, ankleL=-20, shR=14, elR=70, saR=6, shL=4, elL=10, saL=12, curl=34), dict(turn=(-90, 0, 0), lie=o.get("bed", .55))
@move("float", 9)
def f(t, o): a, b = sin(t / 9), sin(t / 4.5); return dict(lean=8 + 5 * a, head=-6 + 5 * b, chest_yaw=8 * b, side=4 * a, hipR=30 + 12 * a, kneeR=44 + 12 * b, ankleR=-24, hipL=12 - 12 * a, kneeL=30 - 10 * b, ankleL=-26, abdR=9, abdL=11, shR=48 + 14 * b, elR=38 + 10 * a, saR=34 + 6 * a, shL=36 - 14 * b, elL=44 - 10 * a, saL=38 - 6 * a, curl=24), dict(air=True, z=o.get("z", .7) + .08 * b, turn=(10 * a, 9 * b, 14 * a))
@move("swim", 1.5)
def f(t, o):
    c = t / 1.5; arm = lambda p: 90 + 88 * math.cos(2 * math.pi * p); k = sin(t / .5); return dict(lean=0, head=-24, chest_yaw=14 * sin(c), hipR=6 + 12 * k, kneeR=10 - 6 * k, ankleR=-38, hipL=6 - 12 * k, kneeL=10 + 6 * k, ankleL=-38, shR=arm(c), elR=30 + 40 * max(0, sin(c)), saR=10, shL=arm(c + .5), elL=30 + 40 * max(0, -sin(c)), saL=10, curl=12), dict(air=True, z=o.get("z", -.12), turn=(84, 0, 0), go=1.6)
@move("ski", 1.8)
def f(t, o): w = sin(t / 1.8); return dict(lean=36, side=9 * w, head=-26, chest_yaw=6 * w, abdR=0, abdL=0, shR=34, elR=70, saR=18, shL=34, elL=70, saL=18, curl=80), dict(hip=.60 + .05 * w * w, feet={"L": (.02, .083), "R": (.02, .083)}, go=4.)
# ── the crowd ──
@move("cheer", 1.2)
def f(t, o): w = sin(t / .6); c = max(0, -w); return dict(lean=-4 + 2 * w, head=-14, shR=156 + 9 * w, elR=36 - 12 * w, shL=150 + 9 * w, elL=46 - 12 * w, saR=20, saL=22, kneeR=5 + 18 * c, kneeL=3 + 18 * c, hipR=3 + 9 * c, hipL=-2 + 9 * c, ankleR=2 + 9 * c, ankleL=5 + 9 * c, curl=74), {}
@move("clap", .5)
def f(t, o): k = .5 + .5 * sin(t / .5); return dict(lean=2, head=-3, shR=48, elR=80, saR=-16 + 18 * k, shL=48, elL=80, saL=-16 + 18 * k, curl=8), {}
@move("wave", 1.)
def f(t, o): return dict(lean=1, head=-6, chest_yaw=-5, shR=146, elR=34, saR=18 + 18 * sin(t), shL=5, elL=18, curl=6), {}
@move("fist", .9)
def f(t, o): w = sin(t / .9); return dict(lean=3 + 3 * w, head=-8, shR=128 + 24 * w, elR=74 - 30 * w, saR=16, shL=30, elL=88, curl=88, kneeR=8 - 4 * w, kneeL=8 - 4 * w, hipR=5 - 2 * w, hipL=3 - 2 * w), {}

# ── from angles to a figure ──
_len = {}
def lengths(B):
    if id(B) not in _len: d = lambda a, b: float(np.linalg.norm(B.b[b]["h"] - B.b[a]["h"])); _len[id(B)] = d("upperleg01.R", "lowerleg01.R"), d("lowerleg01.R", "foot.R"), d("upperarm01.R", "lowerarm01.R"), d("lowerarm01.R", "wrist.R") + .8 * d("wrist.R", "finger3-1.R")
    return _len[id(B)]
def _legs(B, a, F, rz, feet):
    Lt, Ls, _, _ = lengths(B)
    for S, (fy, fz) in feet.items():
        h = F["upperleg01." + S][1]; dy, dz = fy - h[1], fz - (h[2] + rz); d = min(math.hypot(dy, dz), (Lt + Ls) * .999); k = math.degrees(math.acos(np.clip((Lt ** 2 + Ls ** 2 - d * d) / (2 * Lt * Ls), -1, 1))); base = math.degrees(math.atan2(-dy, -dz)); up = math.degrees(math.acos(np.clip((Lt ** 2 + d * d - Ls ** 2) / (2 * Lt * d), -1, 1)))
        a["hip" + S], a["knee" + S] = base + up, 180 - k; a["ankle" + S] = a["knee" + S] - a["hip" + S]
def _hand(B, a, F, S, goal, warm):
    _, _, Lu, Lf = lengths(B); m = 1 if S == "L" else -1; ch = M.rz(a["chest_yaw"]) @ M.rx(a["lean"]) @ M.ry(a["side"]); p0 = F["upperarm01." + S][1]; dn = np.array([0, 0, -1.]); K = ("sh" + S, "sa" + S, "el" + S); rest = np.array([40, 12, 60.]); x = np.array(warm if warm is not None else [a[k] for k in K], float)
    def err(x): ua = ch @ M.rx(-x[0]) @ M.ry(-m * x[1]); return np.concatenate([p0 + ua @ (dn * Lu) + ua @ M.rz(-m * 18) @ M.rx(-x[2]) @ (dn * Lf) - goal, .0004 * (x - rest)])
    for _ in range(16): e = err(x); J = np.stack([(err(x + d) - e) / .5 for d in np.eye(3) * .5], 1); x = np.clip(x - np.linalg.lstsq(J, e, rcond=None)[0].clip(-14, 14), [-40, -30, 2], [175, 95, 150])
    for k, v in zip(K, x): a[k] = float(v)
    return x
def pose(B, name, t, **o):
    """→ bones, position of the figure, angles. t in seconds; loops."""
    r, how = MOVES[name]["f"](t, o); a = {**BASE, **r}; F = B.fk(a); hip = min(F["upperleg01.L"][1][2], F["upperleg01.R"][1][2]); warm = o.get("warm")
    if "seat" in how:
        z = how["seat"] + .09 - hip; fy = -.40 if how["seat"] > .3 else -.46; _legs(B, a, F, z, how.get("feet") or {"L": (fy, .083), "R": (fy, .083)}); F = B.fk(a)
    elif "hip" in how: z = how["hip"] - hip; _legs(B, a, F, z, how["feet"]); F = B.fk(a)      # knees bent, feet on the ground
    elif "lie" in how or how.get("air"): z = 0.
    else: z = -min(p[:, 2].min() for p in B.soles(F).values()) + how.get("z", 0)
    for S, g in (how.get("hands") or {}).items():
        k = how.get("blend", 1); keep = {n + S: a[n + S] for n in ("sh", "sa", "el")}; w = _hand(B, a, F, S, np.array(g, float) - [0, 0, z], (warm or {}).get(S))
        if warm is not None: warm[S] = w
        if k < 1: a.update({n: BASE[n] * (1 - k) + a[n] * k for n in keep})
    if how.get("hands"): F = B.fk(a)
    if "turn" in how or how.get("all"):
        Q = M.rz(how.get("turn", (0, 0, 0))[2]) @ M.ry(how.get("turn", (0, 0, 0))[1]) @ M.rx(how.get("turn", (0, 0, 0))[0]); piv = np.array([0, 0, .1]); F = M.turned(F, Q, piv); low = min(min(F[n][1][2] - .055 for n in F), min(p[:, 2].min() for p in B.soles(F).values()))
        if "lie" in how: z = how["lie"] - min(F[n][1][2] for n in ("root", "spine03", "head")) + .10
        elif how.get("air"): z = how.get("z", 0) + .83
        else: z = -low + how.get("z", 0)
    elif how.get("air"): z = how.get("z", 0) + .83
    return F, np.array([0, 0, z]), a, how
def clip(B, name, seconds, fps, at=(0, 0, 0), face=0., start=0., still=False, **o):
    """The Runner's frames (one extra at each end), as scene.figure wants
    them. face: degrees, 0 = looks to -Y. still: walks on the spot."""
    n = int(round(seconds * fps)) + 2; Q = M.rz(face); out = []; warm = {}; period = MOVES[name]["period"]; at = np.array(at, float)
    for i in range(n):
        t = max(0., start + (i - 1) / fps); F, r, a, how = pose(B, name, t, once=True, warm=warm, **o); go = 0 if still else how.get("go", 0) * (i - 1) / fps
        F = {k: (Q @ R, Q @ p) for k, (R, p) in F.items()}; out.append(dict(fk=F, root=at + r + Q @ np.array([0, -go, 0]), phase=(t / period) % 1, a=a))
    z = np.array([f["root"][2] for f in out]); k = np.exp(-.5 * (np.arange(-2, 3) / .8) ** 2)
    for f, q in zip(out, np.convolve(np.pad(z, 2, mode="edge"), k / k.sum(), "valid")): f["root"][2] = q
    return out
