"""Performances for the high-quality videos: hand-keyed, in real time (seconds).

A shot shows a stretch of a performance, at its own speed (slow motion is more
frames, never stretched ones). Everything starts from gait(): a run or walk with
feet that stay where they land."""
import numpy as np
from rig import *
from motion import HIP, KNEE, ANKLE, TOE_OFF, WHIP, WKNEE, WANK

sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def heading(F, yaw, at=(0, 0, 0)):
    """Turns a take around the origin and puts it somewhere."""
    R, p = rz(yaw), A(*at); return [{k: (R @ r, R @ q + p) for k, (r, q) in f.items()} for f in F]

TURN = 40.          # the free hand of a runner: thumb up, palm to the body
def gait(body, t, kind="sprint", freq=1.9, v=7.6, ph0=0., ball=None, seed=0, lean=10., x=0., wide=.075, arms=1.):
    """Channels of a run at the moments t; at t = 0 he is at y = 0, right foot at stride phase ph0."""
    t = np.asarray(t, float); run = kind == "sprint"; to = TOE_OFF + (.03 if v < 6 else 0) if run else .60; H, K, N = (HIP, KNEE, ANKLE) if run else (WHIP, WKNEE, WANK); ph = freq * t + ph0; y = -v * t; T = t.copy(); n = len(t); L1, L2 = body.L["thighR"], body.L["shankR"]; o = {}
    grid = np.linspace(0, 1, 97)[:-1]; hipx = abs(body.b["upperleg01.L"]["h"][0]); ah = body.b["foot.L"]["h"][2] - body.floor
    # The path of one ankle under the hips (forward, up) and the pitch of the foot, over a stride.
    hp, kn, an = (np.array([c(q) for q in grid]) for c in (H, K, N)); th, sh = np.radians(hp), np.radians(hp - kn); fwd = L1 * np.sin(th) + L2 * np.sin(sh); up = -L1 * np.cos(th) - L2 * np.cos(sh); pit = -(hp - kn + an) if run else np.interp(grid, [0, .10, .40, .60, .75, .92, 1], [-20, 0, 6, 46, 20, -16, -20])
    if run: pit = np.interp(grid, [0, .05, .13, .22, .30, .42, .55, .68, .82, .93, 1], [-3, 2, 14, 52, 66, 58, 38, 14, -8, -10, -3])
    st = grid <= to; dur = to / freq; mid = .42 * to; line = v / freq * (mid - grid)     # while it is down the foot goes back at exactly his speed
    line = line + float(np.interp(mid, grid, fwd)); e0, e1 = np.interp(to, grid, line) - np.interp(to, grid, fwd), line[0] - fwd[0]; w = sm(to, 1, grid); fwd = np.where(st, line, fwd + e0 * (1 - w) + e1 * w)
    # Height of the hips: over the standing foot; between steps he flies.
    c = A(0, body.b["toes.L"]["h"][1] - body.b["foot.L"]["h"][1], body.floor - body.b["foot.L"]["h"][2]); lift = np.array([(rx(p) @ c)[2] - c[2] if p > 0 else (rx(p) @ A(0, .055, c[2]))[2] - c[2] for p in pit]); lift = np.maximum(0, -lift)
    roll_ = np.array([(c - rx(p) @ c)[1] if p > 0 else (A(0, .055, c[2]) - rx(p) @ A(0, .055, c[2]))[1] for p in pit]); r_to = float(np.interp(to, grid, roll_)); r_1 = float(roll_[0])          # the heel comes up over the ball of the foot, and the ankle goes forward with it
    reach = np.hypot(fwd, 0) ; top = np.sqrt(np.maximum((.985 * (L1 + L2)) ** 2 - fwd ** 2, .1)); want = np.interp(grid, [0, .4 * to, to], [.965, .925, .975]) * (L1 + L2); hz = np.sqrt(np.maximum(want ** 2 - fwd ** 2, .1)) + ah + lift; S_ = np.linspace(0, .5, 49); gap = .5 - to; zs = []
    for s_ in S_:
        if s_ <= to: a = float(np.interp(s_, grid, hz)); b = float(np.interp(s_ + .5, grid, hz)) if s_ + .5 <= to else None; q = sm(0, to - .5, s_) if b is not None and to > .5 else 0; zs.append(a if b is None else a * q + b * (1 - q))
        else: k = (s_ - to) / gap; zs.append(hz[0] * k + float(np.interp(to, grid, hz)) * (1 - k) + 9.81 * (gap / freq) ** 2 / 2 * k * (1 - k))
    zs = np.array(zs); zs = np.convolve(np.concatenate([zs[-7:-1], zs, zs[1:7]]), np.hanning(9) / np.hanning(9).sum(), "same")[6:-6]; hipz = np.interp(ph % .5, S_, zs); sw = lambda q, k=1: np.sin(2 * np.pi * k * (ph + q))
    al = np.interp(grid, [0, to, 1], [0, 0, 0]); up_ = up.copy()
    o["pel"] = np.stack([x + (.012 if run else .022) * sw(.02 if run else -.14), y + .018 * np.sin(4 * np.pi * ph), hipz], 1); pyaw = (8 if run else 5) * sw(.06 if run else .22)
    o["rp"] = np.stack([pyaw, lean * .55 + 2.2 * np.sin(4 * np.pi * (ph + .08)), (4.2 if run else 3.) * sw(.10), 0 * t], 1); o["rc"] = np.stack([-(21 if run else 9) * sw(.03 if run else .19), lean * .45 + 1.8 * np.sin(4 * np.pi * (ph + .16)), -(5. if run else 3) * sw(.07)], 1); o["rh"] = np.stack([(12 if run else 4) * sw(.0), 0 * t - lean * .55 + 1.6 * np.sin(4 * np.pi * (ph + .30)), 2.2 * sw(-.05)], 1)
    for S, m, d in (("R", -1, 0), ("L", 1, .5)):
        q = (ph + d) % 1; base = np.floor(ph + d); f_, p_ = np.interp(q, grid, fwd, period=1), np.interp(q, grid, pit, period=1); z_hip = hipz; ank = np.zeros((n, 3)); down = q <= to
        # Down: at one place for the whole step. In the air: along the path, under the hips.
        t0 = (base + mid - ph0 - d) / freq; yf = -v * t0 - float(np.interp(mid, grid, fwd)); air = y - f_; ay = np.where(down, yf + np.interp(q, grid, roll_, period=1), air + r_to * (1 - sm(to, to + .28, q)) + r_1 * sm(.88, 1., q)); hz_air = np.interp(q, grid, up + 0 * up, period=1) + z_hip; lf = np.interp(q, grid, lift, period=1) + ah
        clear = np.maximum(hz_air, lf); k = sm(to, to + .07, q) * (1 - sm(.93, 1., q)); az = np.where(down, lf, lf * (1 - k) + np.maximum(clear, ah + .05 * k) * k); pi = np.where(down, p_, p_)
        F = np.stack([body.stand(A(x + m * (wide + (hipx - wide) * .35 * np.sin(np.pi * np.clip((qq - to) / (1 - to), 0, 1))), a_, b_), -m * (4 if run else 7), c_, S) for a_, b_, c_, qq in zip(ay, az, pi, q)]); o["f" + S] = F; o["k" + S] = np.stack([0 * t + 3, 0 * t + .5], 1)
        # Arms: from the shoulder, elbow opening on the way back; hand to the chin, then past the hip.
        a = np.cos(2 * np.pi * (ph + d + .5 - (.72 if run else 0))); late = np.cos(2 * np.pi * (ph + d + .5 - (.72 if run else 0) - .05)); o["a" + S] = np.stack([(-4 + 47 * a if run else 1 + 17 * a) * arms, (16 + 10 * np.maximum(0, -a)) if run else 10 + 5 * np.maximum(0, -a), 10 + 18 * late if run else 20 + 6 * a, (94 + 20 * late) if run else (20 + 10 * late)], 1)
        o["w" + S] = np.stack([(4 if run else 6) - (13 if run else 7) * np.cos(2 * np.pi * (ph + d + .5 - (.72 if run else 0) - .12)), 4 * late, 0 * a + (TURN if run else 0)], 1); o["c" + S] = np.stack([22 + 4 * late] + [(30 if run else 18) + 6 * i + 5 * late for i in range(4)] + [0 * a + 1], 1); o["s" + S] = np.stack([3 + 3 * a, 7 * a], 1)
    if ball:         # the ball is tucked against the ribs; that arm only rides along
        S = ball; b = np.sin(4 * np.pi * ph); o["a" + S] = np.stack([-6 + 5 * sw(.0) + 1.5 * b, 0 * t + 13, 0 * t + 42, 108 + 4 * sw(.1) + 2 * b], 1); o["w" + S] = np.stack([0 * t + 26, 0 * t + 4, 0 * t + 8], 1); o["c" + S] = np.stack([0 * t + 16, 0 * t + 24, 0 * t + 26, 0 * t + 29, 0 * t + 33, 0 * t + 4], 1); o["g" + S] = 0 * t[:, None] + 1; o["s" + S] = np.stack([0 * t + 5, 0 * t + 6], 1)
    return o
def follow(body, w, **kw):
    """For Perf.fn: the gait, as far as w(t) says (1 = only the gait)."""
    def f(t, o):
        g = gait(body, t, **kw)
        for c in g: k = np.asarray(w(t, c) if w.__code__.co_argcount > 1 else w(t), float)[:, None]; o[c] = g[c] * k + o[c] * (1 - k)
    return f
def runner_take(body, dur, look=(0, -14, 1.5), **kw):
    p = Perf(dur, live=.25, seed=3); p.fn(follow(body, lambda t: np.ones_like(t), **kw))
    def eyes(t, o): o["look"] = np.stack([0 * t + look[0], o["pel"][:, 1] + look[1], 0 * t + look[2], 0 * t + .8], 1)
    return p.fn(eyes)

# ── the diving tackle: two bodies, one clock ──
HIT = 1.075          # the right foot is down and the shoulder arrives
RUN_A = dict(freq=1.9, v=7.6, ph0=0., ball="R", lean=11)
def tackled(body):
    """He runs, plants the right foot to cut, is hit from the left at the shin,
    falls over the trapped foot, slides, rolls and grabs the ankle."""
    p = Perf(4.2, live=.5, seed=5); g = {c: v[0] for c, v in gait(body, np.array([HIT]), **RUN_A).items()}; X, Y = g["fR"][0], g["fR"][1]; p.XY = (X, Y); py = g["pel"][1]
    w = lambda t, c: 1 - (sm(HIT - .05, HIT + .03, t) if c in ("pel", "rp", "rc", "rh") else sm(HIT - .02, HIT + .10, t) if c[0] in "awcs" else sm(HIT + .0, HIT + .02, t) if c == "fR" else sm(HIT, HIT + .09, t))
    foot = lambda S, x, y, z, yaw, pit: body.stand(A(x, y, z), yaw, pit, S)
    k = lambda dt, **ch: p.key(HIT + dt, **ch)
    k(-.06, pel=g["pel"] + A(0, .44, 0), rp=g["rp"], rc=g["rc"], rh=g["rh"], aL=g["aL"], aR=g["aR"], look=(X, Y - 9, 1.2, .8), kL=(3, .5), kR=(3, .5), hL=(X + .5, Y - 1., .5, 0), hR=(X - .3, Y - .2, .3, 0), eL=(40,), eR=(40,), cL=(22, 34, 40, 46, 52, 1), cR=(16, 24, 26, 29, 33, 4), wL=g["wL"], wR=g["wR"], sL=(3, 0), sR=(5, 6))
    # The hit: the foot stays, the shin is swept to his right, the trunk goes on.
    k(0, pel=(X * .5, py, g["pel"][2]), rp=(4, 9, 3, 0), rc=(-10, 6, -4), rh=(0, -8, 0), aL=(40, 24, 20, 80), fL=g["fL"], fR=(X, Y, 0, 4, 0, 0))
    k(.07, pel=(X * .5 - .03, py - .42, .90), rp=(8, 20, -4, 0), rc=(-14, 14, 4), rh=(6, -20, -6), aL=(62, 44, 10, 62), aR=(6, 26, 30, 96), fR=(X, Y, 0, 4, 10, 8), fL=foot("L", .16, py + .22, .42, -6, 40), look=(X + .3, Y - 3, .2, .8), cL=(6, 8, 10, 12, 14, 9))
    k(.16, pel=(X * .5 - .10, py - .86, .78), rp=(14, 44, -8, 8), rc=(-8, 16, 8), rh=(6, -26, -6), aL=(96, 48, 0, 40), aR=(24, 40, 20, 88), fR=(X, Y, 0, 0, 26, 24), fL=foot("L", .24, py + .16, .66, -8, 70), hL=(X + .42, Y - 1.62, .30, .3), cL=(2, 2, 4, 6, 8, 12))
    k(.26, pel=(X * .5 - .14, py - 1.22, .56), rp=(16, 68, -8, 20), rc=(0, 10, 6), rh=(8, -34, -4), hL=(X + .40, Y - 1.74, .045, 1), aR=(48, 34, 10, 84), fR=(X - .02, Y - .06, .02, -6, 48, 30), fL=foot("L", .28, py - .16, .86, -10, 96), kL=(4, 0), kR=(4, .2), pL=(.2, -1, 0, 0, 0, -1, 1), eL=(60,))
    k(.38, hR=(X - .46, Y - 1.70, .22, .4)); k(.38, pel=(X * .5 - .16, py - 1.62, .30), rp=(18, 84, -6, 38), rc=(6, -4, 4), rh=(12, -36, 8), hL=(X + .36, Y - 1.84, .035, 1), aR=(70, 26, 0, 86), fR=foot("R", X - .06, Y - .44, .30, -8, 84), fL=foot("L", .20, py - .66, .92, -8, 120), kR=(4, 0))
    k(.50, pel=(X * .5 - .18, py - 1.92, .145), rp=(20, 90, -4, 56), rc=(8, -10, 0), rh=(14, -24, 14), hL=(X + .34, Y - 1.98, .04, .85), hR=(X - .52, Y - 1.86, .05, .8), eR=(85,), pR=(-.3, -1, 0, 0, 0, -1, .8), aL=(110, 40, 0, 70), aR=(70, 20, 0, 100), fR=foot("R", X - .16, Y - .92, .34, -8, 92), fL=foot("L", .10, py - 1.12, .52, -6, 110))
    k(.42, lie=0); k(.52, lie=1); k(.62, pel=(X * .5 - .20, py - 2.16, .150), rp=(22, 90, -4, 74), rc=(10, 2, 0), rh=(12, -6, 14), hL=(X + .30, Y - 2.16, .06, .7), hR=(X - .56, Y - 1.98, .05, .9), aL=(100, 34, 0, 90), aR=(66, 18, 0, 108), fR=foot("R", X - .24, Y - 1.16, .22, -10, 80), fL=foot("L", .06, py - 1.42, .16, 0, 84), wL=(20, 0, 0), pL=(.2, -1, 0, 0, 0, -1, 0))
    # Unseen: he rolls over. Then he comes up to sitting, pulls the knee in, holds the ankle and rocks.
    F = 205.; u, r_ = rz(F) @ A(0, -1, 0), rz(F) @ A(-1, 0, 0); P0 = A(X * .5 - .26, py - 2.54, 0); p.seat = (P0, u, r_)
    #    time   back  curl  head  turn  knee-in  foot-up  toes  grip  sway  down
    for dt, back, curl, hd, tn, fo, up, toe, grip, sway, low in (
            (.70, 58, 8, 22, 4, .52, .02, -6, .45, 0, 0), (.90, 50, 12, 24, 8, .47, .05, -10, .80, 2, 0), (1.10, 30, 26, 14, 6, .42, .07, -14, .96, 3, .0),
            (1.26, 14, 36, 6, 0, .40, .06, -12, 1, 0, .01), (1.46, -2, 42, 16, -5, .40, .02, -8, 1, -3, .02), (1.70, 4, 38, 22, -8, .39, .03, -9, 1, -2, .015),
            (1.94, 24, 24, -20, 6, .35, .10, -16, 1, 3, 0), (2.16, 29, 21, -36, 10, .34, .12, -18, 1, 4, 0), (2.42, 22, 26, -28, 5, .35, .09, -15, 1, 2, 0),
            (2.66, 6, 36, 4, -6, .38, .04, -10, 1, -2, .01), (2.90, -1, 41, 20, -10, .39, .02, -8, 1, -4, .02), (3.14, 5, 37, 17, -3, .385, .03, -9, 1, -1, .01), (3.42, 21, 25, -26, 8, .35, .09, -15, 1, 3, 0), (3.70, 16, 29, -14, 4, .36, .07, -13, 1, 1, 0)):
        P = P0 + r_ * .004 * sway; f = P + u * (fo + .03) + r_ * (.015 - .003 * sway); an = f + A(0, 0, up + .115); q = lambda v: tuple(v); lt = -r_
        k(dt, pel=q(P + A(0, 0, .083 - low)), rp=(F - 180 + sway, back, 0, 180), rc=(tn * .5, curl, sway), rh=(tn, hd, -sway * 1.5), look=(X, Y, 1, 0), fR=(*(f + A(0, 0, up)[:3]), F - 24, toe, -14), kR=(62 + sway, 1.12),
          fL=(*(P + u * (.80 - .02 * np.sin(5 * dt)) + lt * (.17 + .015 * np.sin(3 * dt)) + A(0, 0, .0)), F + 14, -62 + 8 * np.sin(4 * dt), 0), kL=(12, 1.4),
          hR=(*(an + r_ * .088 - u * .045 + A(0, 0, .030)), grip), hL=(*(an + lt * .080 - u * .012 + A(0, 0, .052)), grip), pR=(*(u * .80 - r_ * .35 + A(0, 0, -.45)), *(-r_ - u * .2), grip), pL=(*(r_ * .9 - u * .15 + A(0, 0, -.40)), *(-u - lt * .25), grip),
          cL=(30, 30, 36, 40, 44, 4) if grip > .5 else (8, 12, 14, 18, 22, 8), cR=(30, 32, 38, 42, 46, 4) if grip > .5 else (8, 12, 14, 18, 22, 8), wL=(0, 0, 0), wR=(0, 0, 0), eL=(48,), eR=(22,), aL=(60, 30, 0, 50), aR=(60, 30, 0, 50), sL=(6 + .3 * abs(sway), 10), sR=(6, 10), lie=0)
    p.fn(follow(body, w, **RUN_A)); p.floor = True; return p
def tackler(body, foot):
    """Local track, along -Y; foot: where his shoulder must arrive (0, y) at HIT."""
    kw = dict(freq=1.95, v=7.0, ph0=.55, lean=14); p = Perf(4.2, live=.5, seed=9); g0 = {c: v[0] for c, v in gait(body, np.array([HIT - .36]), **kw).items()}; y0 = g0["pel"][1]; q = 0; yh = y0 - 7.0 * .36; k = lambda dt, **ch: p.key(HIT + dt, **ch)
    f = lambda S, x, y, z, yaw, pit: body.stand(A(x, y, z), yaw, pit, S); sh = A(0, yh - .70, 0); p.shoulder = sh[1] - .05
    k(-.40, **{c: g0[c] for c in ("rp", "rc", "rh", "aL", "aR", "wL", "wR", "cL", "cR", "sL", "sR")}, pel=g0["pel"] + A(0, .28, 0), look=(0, sh[1], .3, .7))
    k(-.30, pel=(0, y0 - .50, .70), rp=(0, 38, 0, 0), rc=(-6, 22, 0), rh=(0, -30, 0), aL=(-46, 14, 10, 70), aR=(-46, 14, 10, 70), fR=(-.09, y0 - .78, 0, 0, 0, 0), fL=f("L", .12, y0 + .20, .40, 0, 66), hL=(.3, sh[1] - .1, .3, 0), hR=(-.3, sh[1] - .1, .3, 0))
    k(-.18, pel=(0, y0 - 1.18, .66), rp=(0, 62, 0, 0), rc=(4, 16, 0), rh=(0, -40, 0), aL=(70, 26, 0, 40), aR=(74, 26, 0, 40), fR=(-.09, y0 - .78, 0, 0, 58, 0), fL=f("L", .13, y0 - .55, .46, 0, 90), kL=(4, 0), kR=(4, .2))
    k(-.06, pel=(0, yh + .42, .58), rp=(0, 80, 2, -8), rc=(0, 4, 0), rh=(4, -40, -8), aL=(118, 24, 0, 24), aR=(122, 30, 0, 24), fR=f("R", -.12, yh + 1.22, .52, 0, 112), fL=f("L", .14, yh + 1.20, .66, 0, 118), kR=(4, 0))
    # He does not slide past: the shoulder stays on the shin, one arm goes round it behind the knee, the other hand comes from the near side, and they lock.
    k(.03, pel=(0, yh - .02, .44), rp=(0, 86, 2, -14), rc=(0, 0, 0), rh=(16, -26, -16), hL=(.16, sh[1] - .32, .28, .9), hR=(-.38, sh[1] - .14, .28, .9), fR=f("R", -.13, yh + .78, .60, 0, 118), fL=f("L", .15, yh + .80, .74, 0, 124), eL=(80,), eR=(80,), look=(0, sh[1], .3, 0), cL=(10, 15, 19, 24, 30, 8), cR=(12, 18, 22, 27, 32, 7))
    k(.09, hL=(.0, sh[1] - .25, .20, 1), hR=(-.36, sh[1] - .06, .22, 1), cL=(16, 24, 28, 32, 36, 6), cR=(16, 24, 28, 32, 36, 6))
    k(.14, pel=(-.04, yh - .20, .27), rp=(-4, 87, 0, -16), rc=(0, -5, 0), rh=(24, -14, -14), hL=(-.10, sh[1] - .19, .18, 1), hR=(-.31, sh[1] - .08, .18, 1), pL=(-1, .1, .1, 0, 1, 0, .9), pR=(.7, -.65, -.2, .7, .7, 0, .9), fR=f("R", -.18, yh + .62, .62, 0, 124), fL=f("L", .13, yh + .66, .80, 0, 130), cL=(36, 44, 48, 50, 52, 2), cR=(36, 44, 48, 50, 52, 2))
    k(.27, pel=(-.14, yh - .34, .130), rp=(-16, 90, 0, -16), rc=(0, -8, 0), rh=(24, -12, -12), hL=(-.32, sh[1] + .0, .15, 1), hR=(-.50, sh[1] + .10, .20, 1), pL=(-1, .1, .1, 0, 1, 0, .8), pR=(.7, -.65, -.2, .7, .7, 0, .8), fR=f("R", -.24, yh + .44, .44, 0, 112), fL=f("L", .12, yh + .48, .60, 0, 118))
    k(.20, lie=0); k(.30, lie=1); k(.80, lie=1); k(1.0, lie=0)
    k(.42, pel=(-.20, yh - .50, .120), rp=(-14, 90, 0, -13), rc=(0, -4, 0), rh=(20, -8, -8), hL=(.02, sh[1] - .52, .12, .7), hR=(-.46, sh[1] - .50, .07, .7), fR=f("R", -.30, yh + .30, .10, 0, 84), fL=f("L", .10, yh + .30, .16, 4, 86))
    k(.70, pel=(-.15, yh - .65, .118), rp=(6, 90, 0, -10), rc=(0, 0, 0), rh=(8, 0, 0), hL=(.14, sh[1] - .56, .04, .9), hR=(-.54, sh[1] - .54, .04, .9), fR=f("R", -.38, yh + .22, .085, 4, 82), fL=f("L", .06, yh + .22, .085, 8, 82), pL=(.2, -1, 0, 0, 0, -1, .9), pR=(-.2, -1, 0, 0, 0, -1, .9), cL=(16, 20, 23, 27, 32, 7), cR=(12, 16, 20, 25, 31, 8))
    k(1.3, pel=(-.15, yh - .65, .16), rp=(4, 78, 0, -4), rc=(0, -26, 0), rh=(20, -24, 0), hL=(.14, sh[1] - .56, .04, 1), hR=(-.54, sh[1] - .54, .04, 1), fR=f("R", -.38, yh + .22, .085, 4, 82), fL=f("L", .06, yh + .22, .085, 8, 82))
    k(2.6, pel=(-.15, yh - .60, .30), rp=(0, 66, 0, 0), rc=(0, -30, 0), rh=(-14, -20, 0), hL=(.14, sh[1] - .56, .04, 1), hR=(-.54, sh[1] - .54, .04, 1), fR=f("R", -.38, yh + .20, .085, 4, 80), fL=f("L", .06, yh + .20, .085, 8, 80))
    p.fn(follow(body, lambda t, c: 1 - sm(HIT - .40, HIT - .30, t), **kw)); p.floor = True; return p
def crash(body, at=None, turn=118., high=0.):
    """Both, in one world, his run along -Y. → frames of him, frames of the other"""
    a = tackled(body); b = tackler(body, None); X, Y = a.XY; Fa = body.play(a, at); R = rz(turn); off = A(X, Y + .10, 0) - R @ A(0, b.shoulder, 0) - R @ A(0, -1, 0) * .10; return Fa, heading(body.play(b, at), turn, off), (X, Y)
