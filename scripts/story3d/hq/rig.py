"""How a figure moves in the high-quality renders. Pure numpy.

An animator's puppet instead of joint curves: feet and hands are places in the
world, the hips carry the weight, the rest follows.

  Perf     a performance: keys for channels at moments (seconds). Smooth curves
           through them; then springs, so chest, head, arms, hands and fingers
           arrive late, overshoot and settle.
  Puppet   channels → the position of every bone. Planted feet cannot slide,
           because the leg is solved from the foot.

Channels (metres, degrees; he looks towards -Y, his left is +X):
  pel  (x y z)      between the hip joints            rp  pelvis yaw pitch roll, spin around the spine
  rc   chest against pelvis: yaw pitch roll           rh  head against chest: yaw pitch roll
  look (x y z w)    what the head turns to, how much
  lie               1 = the trunk rests on the ground, whatever the hips say
  fL fR (x y z yaw pitch roll)   sole under the ankle; pitch + = on the toes, - = on the heel;
                    roll + = onto the outer edge
  kL kR             knee turned out; how much the foot (not the hips) says where it points
  aL aR (forward, out, turn, elbow)      hL hR (x y z w)  the hand's place instead, w = 0-1
  eL eR             where the elbow points then: 0 = down and back, 90 = out
  wL wR (bend, side, turn)               pL pR (finger direction 3, palm direction 3, w)
  cL cR (thumb, index, middle, ring, little, spread)     sL sR shoulder: up, forward
  gL gR  1 = this hand holds a football: palm on its nose, fingers over the end (fx.carry puts it there)
"""
import os, sys
import math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from motion import rx, ry, rz, axis_rot, align, part_rot, Body

A = lambda *a: np.array(a, float)
REST = dict(pel=(0, 0, .925), rp=(0, 0, 0, 0), rc=(0, 0, 0), rh=(0, 0, 0), look=(0, -3, 1.6, 0), lie=(0,), fL=(.13, 0, 0, 8, 0, 0), fR=(-.13, 0, 0, -8, 0, 0), kL=(6, .5), kR=(6, .5),
            aL=(4, 9, 18, 18), aR=(4, 9, 18, 18), hL=(0, 0, 0, 0), hR=(0, 0, 0, 0), eL=(20,), eR=(20,), wL=(4, 0, 0), wR=(4, 0, 0), pL=(0, 0, -1, 0, 0, 0, 0), pR=(0, 0, -1, 0, 0, 0, 0),
            cL=(14, 20, 25, 30, 34, 3), cR=(14, 20, 25, 30, 34, 3), sL=(0, 0), sR=(0, 0), gL=(0,), gR=(0,))
# Springs: how fast (Hz) and how damped each part follows. None = exactly on the key.
SPRING = dict(rc=(7.5, .62), rh=(5.2, .60), aL=(6.0, .58), aR=(6.0, .58), wL=(4.6, .5), wR=(4.6, .5), cL=(6, .7), cR=(6, .7), sL=(6, .7), sR=(6, .7))
PLANT = ("fL", "fR")

def curve(ts, V, t, flat=False):
    """Smooth through keys; flat: never beyond them (feet, holds)."""
    n = len(ts)
    if n == 1: return np.repeat(V[:1], len(t), 0)
    h = np.diff(ts)[:, None]; d = np.diff(V, axis=0) / h; m = np.zeros_like(V)
    if n > 2:
        a, b, h0, h1 = d[:-1], d[1:], h[:-1], h[1:]
        if flat: w1, w2 = 2 * h1 + h0, h1 + 2 * h0; ok = a * b > 0; m[1:-1] = np.where(ok, (w1 + w2) / np.where(ok, w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1), 1), 0)
        else: m[1:-1] = (a * h1 + b * h0) / (h0 + h1); still = (np.abs(a) < 1e-9) | (np.abs(b) < 1e-9); m[1:-1] = np.where(still, 0, m[1:-1])
    t = np.clip(t, ts[0], ts[-1]); i = np.clip(np.searchsorted(ts, t, "right") - 1, 0, n - 2); H = h[i]; u = ((t - ts[i]) / H[:, 0])[:, None]
    return (2 * u ** 3 - 3 * u ** 2 + 1) * V[i] + (u ** 3 - 2 * u ** 2 + u) * H * m[i] + (-2 * u ** 3 + 3 * u ** 2) * V[i + 1] + (u ** 3 - u ** 2) * H * m[i + 1]
def spring(x, dt, hz, z):
    w = 2 * np.pi * hz; y = np.empty_like(x); p, v = x[0].copy(), (x[1] - x[0]) / dt
    for i in range(len(x)):
        for _ in range(2): v = v + (w * w * (x[i] - p) - 2 * z * w * v) * dt / 2; p = p + v * dt / 2
        y[i] = p
    return y
def wander(t, seed, hz=.5, k=3):
    """Slow aimless motion, never the same twice: nobody stands still."""
    r = np.random.default_rng(seed); return sum(np.sin(2 * np.pi * hz * (i + 1) * r.uniform(.7, 1.3) * t + r.uniform(0, 6.3)) / (i + 1) ** 1.2 for i in range(k)) / 1.6

class Perf:
    def __init__(s, dur, base=None, spring=None, live=1., seed=1): s.dur, s.base, s.K, s.live, s.seed = dur, {**REST, **(base or {})}, {}, live, seed; s.springs = {**SPRING, **(spring or {})}; s.after = []; s.floor = False
    def key(s, t, **ch):
        for c, v in ch.items(): s.K.setdefault(c, {})[t] = np.atleast_1d(np.asarray(v, float))
        return s
    def fn(s, f): s.after.append(f); return s       # f(times, channels) changes channels in place, before the springs
    def channels(s, at):
        """at: the moments (seconds in the performance) the frames show, in order:
        evenly spaced, or bunched up for slow motion. → {channel: (frames, n)}"""
        at = np.asarray(at, float); hz = 240; t = np.arange(at.min() - .7, at.max() + .02, 1 / hz); out = {}
        for c, b in s.base.items():
            K = s.K.get(c); b = np.atleast_1d(np.asarray(b, float))
            out[c] = np.repeat(b[None], len(t), 0) if not K else curve(np.array(sorted(K)), np.stack([K[k] for k in sorted(K)]), t, c in PLANT)
        for f in s.after: f(t, out)
        if s.live:       # breath and small shifts of weight
            q, w = s.live, lambda j, hz=.45: wander(t, s.seed * 31 + j, hz); br = np.sin(2 * np.pi * .3 * t + s.seed); out["rc"] = out["rc"] + np.stack([w(1) * .9, br * .9 + w(2) * .5, w(3) * .7], 1) * q; out["rh"] = out["rh"] + np.stack([w(4, .6) * 1.8, w(5) * 1.2 - br * .5, w(6) * 1.1], 1) * q; out["pel"] = out["pel"] + np.stack([w(7) * .006, w(8) * .005, 0 * t], 1) * q
            for j, S in enumerate("LR"): out["a" + S] = out["a" + S] + np.stack([w(9 + j) * 1.5, w(11 + j) * .9 + br * .4, w(13 + j) * 1.2, w(15 + j) * 1.8], 1) * q; out["w" + S] = out["w" + S] + np.stack([w(17 + j) * 2.4, w(19 + j) * 1.5, w(21 + j) * 2.4], 1) * q; out["c" + S] = out["c" + S] + np.stack([w(23 + j + 2 * i, .7) * 1.8 for i in range(5)] + [0 * t], 1) * q
        dt = 1 / hz
        for c, p in s.springs.items():
            if p and c in out and np.ptp(out[c], 0).max() > 1e-6: out[c] = spring(out[c], dt, *p)
        return {c: np.stack([np.interp(at, t, v[:, j]) for j in range(v.shape[1])], 1) for c, v in out.items()}

def turn_about(ax, R, k):
    """k times the part of the turn R that goes round the axis ax."""
    q = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) @ ax; a = 2 * math.atan2(q, 1 + np.trace(R)) if abs(1 + np.trace(R)) + abs(q) > 1e-9 else 0.
    a = (a + math.pi) % (2 * math.pi) - math.pi; lim = math.radians(115); fade = 1 if abs(a) < lim else max(0., (math.pi - abs(a)) / (math.pi - lim)); return axis_rot(ax, math.degrees(a * k * fade))          # a hand that is turned the wrong way round cannot make the arm flip
def perf_t(perf, at, fps, n): return np.arange(n) / fps if at is None else np.asarray(at, float)
class Puppet(Body):
    def __init__(s, bones, sole):
        super().__init__(bones, sole); s.floor = sole; s.k = 1.; d = lambda a, b: s.b[b]["h"] - s.b[a]["h"]; u = lambda v: v / np.linalg.norm(v); s.L = {}
        for S in "LR":
            s.L["thigh" + S], s.L["shank" + S], s.L["uarm" + S], s.L["farm" + S] = (np.linalg.norm(d(a + S, b + S)) for a, b in (("upperleg01.", "lowerleg01."), ("lowerleg01.", "foot."), ("upperarm01.", "lowerarm01."), ("lowerarm01.", "wrist.")))
            fd = u(d("finger3-1." + S, "finger3-3." + S)); pn = u(np.cross(s.b["fingeraxis" + S], fd)) * (1 if S == "L" else -1); s.b["hand" + S] = np.stack([fd, pn - fd * (pn @ fd), np.cross(fd, pn)], 1); s.b["hand" + S][:, 1] = u(s.b["hand" + S][:, 1]); s.b["palm" + S] = (s.b["finger3-1." + S]["h"] - s.b["wrist." + S]["h"])
            td = u(d("finger1-1." + S, "finger1-3." + S)); goal = u(d("finger1-3." + S, "finger4-1." + S)); s.b["thumbx" + S] = u(np.cross(td, goal))        # the thumb closes over the fingers
        s.hipc = (s.b["upperleg01.L"]["h"] + s.b["upperleg01.R"]["h"]) / 2
    def limb(s, p, q, l1, l2, pole):
        """Two bones from p to q, the joint towards pole. → frames of both, joint"""
        d = q - p; D = np.linalg.norm(d); m = (l1 + l2) * .9985; so = .012 * m; D2 = D if D < m - so else m - so * math.exp(-(D - m + so) / so);          # the last bit of a stretch is soft: no knee ever snaps straight
        d = d / max(D, 1e-9); x = pole - d * (pole @ d); x /= max(np.linalg.norm(x), 1e-9); c = np.clip((l1 * l1 + D2 * D2 - l2 * l2) / (2 * l1 * D2), -1, 1); j = p + d * l1 * c + x * l1 * np.sqrt(1 - c * c); e = p + d * D2; return j, e, x
    @staticmethod
    def hang(a, b, back):
        """The frame of a hanging bone from a to b, back = its +Y side."""
        z = (a - b) / np.linalg.norm(a - b); y = back - z * (back @ z); y /= max(np.linalg.norm(y), 1e-9); return np.stack([np.cross(y, z), y, z], 1)
    def stand(s, ankle, yaw, pitch, S):
        """The foot channel that puts the ankle joint there."""
        h0, t0 = s.b["foot." + S]["h"], s.b["toes." + S]["h"]; c = A(t0[0] - h0[0], t0[1] - h0[1], s.floor - h0[2]) if pitch > 0 else A(0, .055, s.floor - h0[2]); R = rz(yaw); a0 = ankle - R @ c + R @ rx(pitch) @ c; return A(a0[0], a0[1], a0[2] - (h0[2] - s.floor), yaw, pitch, 0)
    def fk(s, c):
        """One frame of channels → {bone: (rotation, place)} in the world."""
        e3 = lambda v: rz(v[0]) @ rx(v[1]) @ ry(v[2]); G, P = {}, {}; Rp = e3(c["rp"]) @ rz(c["rp"][3]); Rc = Rp @ e3(c["rc"]); rh = e3(c["rh"]); Rh = Rc @ rh
        root = np.asarray(c["pel"][:3]) - Rp @ (s.hipc - s.b["root"]["h"]); G["root"], P["root"] = Rp, root
        for i, n in enumerate(("spine05", "spine04", "spine03", "spine02", "spine01")): G[n] = Rp @ part_rot(Rp.T @ Rc, (.06, .26, .52, .80, 1)[i])
        def go(n):
            if n in P: return P[n]
            p = s.b[n]["parent"]; go(p)
            if p not in G: G[p] = G[s.b[p]["parent"]]
            P[n] = P[p] + G[p] @ (s.b[n]["h"] - s.b[p]["h"]); return P[n]
        go("neck01")
        if c["look"][3] > 0:       # turn the head (and a little of the neck) to the point
            hp = P["neck01"] + Rc @ (s.b["head"]["h"] - s.b["neck01"]["h"]); v = Rc.T @ (np.asarray(c["look"][:3]) - hp); yaw = np.clip(np.degrees(np.arctan2(v[0], -v[1])), -78, 78); pit = np.clip(np.degrees(np.arctan2(-v[2], np.hypot(v[0], v[1]))), -52, 48); Rh = Rc @ part_rot(rz(yaw) @ rx(pit), min(1, c["look"][3])) @ rh
        for i, n in enumerate(("neck01", "neck02", "neck03", "head")): G[n] = Rc @ part_rot(Rc.T @ Rh, (.22, .48, .78, 1)[i])
        for S, m in (("L", 1), ("R", -1)):
            G["pelvis." + S] = Rp; hp = go("upperleg01." + S); f = c["f" + S]; yaw, pit, rol = f[3:6]; h0, t0 = s.b["foot." + S]["h"], s.b["toes." + S]["h"]
            Rf = rz(yaw); ankle0 = np.asarray(f[:3]) + A(0, 0, h0[2] - s.floor); toe = 0.
            ball, heel = ankle0 + Rf @ A(t0[0] - h0[0], t0[1] - h0[1], s.floor - h0[2]), ankle0 + Rf @ A(0, .055, s.floor - h0[2]); W = Rf @ rx(pit) @ ry(m * rol); piv = ball if pit > 0 else heel
            if rol: piv = piv + Rf @ A(m * .035 * np.sign(rol), 0, 0)
            ankle = piv + W @ Rf.T @ (ankle0 - piv); toe = np.clip(pit, 0, 58) * np.clip(1.4 - f[2] / .05, 0, 1)
            kn, kw = c["k" + S]; up_ = 3 * max(0, kw - 1); kw = min(kw, 1); pole = Rp @ rz(m * kn) @ A(0, -1, 0) * (1 - kw) + rz(yaw + m * kn) @ A(0, -1, 0) * kw + A(0, 0, .15 + up_) * min(1, 2 * kw)
            s.stretch = (s.stretch if S == "R" else []) + [(hp, ankle, f[2], S)]
            k, an, x = s.limb(hp, ankle, s.L["thigh" + S], s.L["shank" + S], pole); H1, H2 = s.hang(hp, k, -x), s.hang(k, an, -x); G["upperleg01." + S] = G["upperleg02." + S] = H1 @ s.al["thigh" + S]; G["lowerleg01." + S] = G["lowerleg02." + S] = H2 @ s.al["shank" + S]
            G["foot." + S] = W; G["toes." + S] = W @ rx(-toe); s.reach = np.linalg.norm(an - ankle); P["foot." + S] = an
            # Arms: the shoulder blade lifts and slides with the arm.
            fo, ou, tu, el = c["a" + S]; hk = c["h" + S]; w = np.clip(hk[3], 0, 1); up, fr = c["s" + S]; Hfk = Rc @ rx(-fo) @ ry(-m * ou); lift = np.degrees(np.arccos(np.clip(Hfk[:, 2] @ Rc[:, 2], -1, 1)))
            if w > 0: sp = P["spine01"] + Rc @ (s.b["upperarm01." + S]["h"] - s.b["spine01"]["h"]); v = Rc.T @ (np.asarray(hk[:3]) - sp); lift = (1 - w) * lift + w * np.degrees(np.arccos(np.clip(-v[2] / max(np.linalg.norm(v), 1e-6), -1, 1))); fr = fr + w * 14 * np.clip(-v[1] / .5, -.6, 1.)
            up = up + 22 * np.clip((lift - 35) / 110, 0, 1); G["clavicle." + S] = Rc @ rz(-m * (fr + .07 * np.clip(fo, -40, 90))) @ ry(-m * up); G["shoulder01." + S] = G["clavicle." + S]; sh = go("upperarm01." + S)
            F1 = Hfk @ rz(-m * tu); F2 = F1 @ rx(-el); e1 = sh - F1[:, 2] * s.L["uarm" + S]; w1 = e1 - F2[:, 2] * s.L["farm" + S]
            if w > 0:
                q = c["e" + S][0]; goal = w1 * (1 - w) + np.asarray(hk[:3]) * w; po = Rc @ (A(0, .55, -1) * np.cos(np.radians(q)) + A(m, .25, 0) * np.sin(np.radians(q))); pf = e1 - (sh + w1) / 2; po = po / np.linalg.norm(po) * w + pf / max(np.linalg.norm(pf), 1e-6) * (1 - w)
                j, wr, x = s.limb(sh, goal, s.L["uarm" + S], s.L["farm" + S], po); F1, F2 = s.hang(sh, j, x), s.hang(j, wr, x)
            G["upperarm01." + S] = G["upperarm02." + S] = F1 @ s.al["uarm" + S]; base = F2 @ rz(m * 70) @ s.al["farm" + S]; b, d, r = c["w" + S]; hb = s.b["hand" + S]; loc = hb @ rx(0) @ hb.T
            Rw = base @ axis_rot(s.b["fingeraxis" + S], (1 if S == "L" else -1) * b) @ axis_rot(hb[:, 1], m * d) @ axis_rot(hb[:, 0], m * r); pw = c["p" + S]
            if pw[6] > 0: fd = np.asarray(pw[:3], float); fd /= max(np.linalg.norm(fd), 1e-9); pn = np.asarray(pw[3:6], float); pn = pn - fd * (pn @ fd); pn /= max(np.linalg.norm(pn), 1e-9); T = np.stack([fd, pn, np.cross(fd, pn)], 1) @ hb.T; Rw = Rw @ part_rot(Rw.T @ T, min(1, pw[6]))
            gw = min(1, c["g" + S][0]); GRIP = 34.
            if gw > 0: d = -F2[:, 2]; mid = sh - F1[:, 2] * s.L["uarm" + S] + d * s.L["farm" + S] * .5; inn = P["spine02"] - mid; inn[2] *= .3; inn = inn - d * (inn @ d); inn /= np.linalg.norm(inn); g_ = math.radians(GRIP); fd, pn = d * math.cos(g_) + inn * math.sin(g_), inn * math.cos(g_) - d * math.sin(g_); T = np.stack([fd, pn, np.cross(fd, pn)], 1) @ hb.T; Rw = Rw @ part_rot(Rw.T @ T, gw)
            G["lowerarm01." + S] = base; G["lowerarm02." + S] = turn_about(-F2[:, 2], base @ Rw.T, -.5) @ base;          # only the twist of the hand goes up the forearm, never its bend
            G["wrist." + S] = Rw
            cu = c["c" + S] * (1 - gw) + A(26, 34, 38, 40, 42, 11) * gw; ax = s.b["fingeraxis" + S]
            for i in range(2, 6):
                g = Rw @ axis_rot(hb[:, 1], m * (cu[5] - 5.5) * (i - 3.4)); 
                for j, k_ in enumerate((.95, 1.15, .75)): g = g @ axis_rot(ax, (1 if S == "L" else -1) * cu[i - 1] * k_); G["finger%d-%d.%s" % (i, j + 1, S)] = g
            g = Rw @ part_rot(s.b["thumb" + S], np.clip(cu[0] / 55, 0, 1.25)); G["finger1-1." + S] = g; tx = s.b["thumbx" + S]; g = g @ axis_rot(tx, cu[0] * .75); G["finger1-2." + S] = g; G["finger1-3." + S] = g @ axis_rot(tx, cu[0] * .9)
        for n in s.order:
            go(n)
            if n not in G: G[n] = G[s.b[n]["parent"]]
        return {n: (G[n], P[n]) for n in s.order}
    sink, stretch = True, []
    def play(s, perf, at=None, fps=24):
        C = perf.channels(np.arange(-1, int(round(perf.dur * fps)) + 1) / fps if at is None else at); n = len(C["pel"])
        if s.k != 1:         # a shorter or taller person does the same thing
            for q in ("pel", "fL", "fR", "hL", "hR", "look"): C[q][:, :3] *= s.k
        if s.sink and n > 1:          # a planted foot stays where it is: the hips come down when the leg gets too short
            lie = np.clip(C["lie"][:, 0], 0, 1); tt = perf_t(perf, at, fps, n); st = max(1e-3, float(np.median(np.abs(np.diff(tt))))) ; w_ = int(np.clip(round(.09 / st), 1, 40)); ke = np.hanning(2 * w_ + 3)[1:-1]; ke /= ke.sum(); most = lambda v: np.max([np.roll(np.pad(v, w_, "edge"), j)[w_:-w_] for j in range(-w_, w_ + 1)], 0)
            for _ in range(2):
                need = np.zeros(n)
                for i in range(n):
                    if lie[i] > .1: continue
                    s.fk({k: v[i] for k, v in C.items()})
                    for h_, a_, z_, S in s.stretch:
                        d_ = a_ - h_; D_ = np.linalg.norm(d_); lim = .984 * (s.L["thigh" + S] + s.L["shank" + S])
                        if z_ < .012 and D_ > lim and d_[2] < -.3 * D_: need[i] = max(need[i], (D_ - lim) * D_ / -d_[2])
                if need.max() < .001: break
                C["pel"][:, 2] -= np.convolve(np.pad(np.minimum(most(np.minimum(need, .09)), .09), w_, "edge"), ke, "valid")
        F = [s.fk({k: v[i] for k, v in C.items()}) for i in range(n)]
        if perf.floor:       # no part of him below the ground: lift the hips, softly
            for _ in range(2):
                low = np.array([s.lowest(f) for f in F]); w = np.clip(C["lie"][:, 0], 0, 1); need = np.where(low < 0, -low, -low * w); k = np.hanning(5) / np.hanning(5).sum(); soft = np.where(w > .5, need, np.maximum(need, np.convolve(np.pad(need, 2, "edge"), k, "valid"))); C["pel"][:, 2] += soft; F = [s.fk({k_: v[i] for k_, v in C.items()}) for i in range(n)]
        return F
    THICK = {b + S: r for S in "LR" for b, r in (("lowerleg01.", .062), ("lowerarm01.", .045))}
    trunk = None          # Skin of points on head, trunk, thighs and upper arms: set by the figure
    def lowest(s, F):
        z = [F[b][1][2] - r for b, r in s.THICK.items()]; return min(min(z), s.trunk(F)[:, 2].min() - .012 if s.trunk else 9)

# ── skin ──
def quat(R):
    """(n,3,3) → (n,4)."""
    m = R; t = m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2]; q = np.empty((len(m), 4)); q[:, 0] = np.sqrt(np.maximum(0, 1 + t)) / 2; q[:, 1] = np.sqrt(np.maximum(0, 1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2])) / 2; q[:, 2] = np.sqrt(np.maximum(0, 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2])) / 2; q[:, 3] = np.sqrt(np.maximum(0, 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2])) / 2
    q[:, 1] = np.copysign(q[:, 1], m[:, 2, 1] - m[:, 1, 2]); q[:, 2] = np.copysign(q[:, 2], m[:, 0, 2] - m[:, 2, 0]); q[:, 3] = np.copysign(q[:, 3], m[:, 1, 0] - m[:, 0, 1]); return q / np.linalg.norm(q, axis=1, keepdims=True)
def qmul(a, b): return np.stack([a[..., 0] * b[..., 0] - a[..., 1] * b[..., 1] - a[..., 2] * b[..., 2] - a[..., 3] * b[..., 3], a[..., 0] * b[..., 1] + a[..., 1] * b[..., 0] + a[..., 2] * b[..., 3] - a[..., 3] * b[..., 2], a[..., 0] * b[..., 2] - a[..., 1] * b[..., 3] + a[..., 2] * b[..., 0] + a[..., 3] * b[..., 1], a[..., 0] * b[..., 3] + a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1] + a[..., 3] * b[..., 0]], -1)
class Skin:
    """Dual-quaternion skinning: joints keep their volume."""
    def __init__(s, V, wi, ww, bones, heads):
        s.V, s.wi, s.ww, s.bones, s.h = np.asarray(V, float), wi, ww / np.maximum(ww.sum(1, keepdims=True), 1e-9), list(bones), np.asarray(heads, float)
        up = np.array([b.startswith(("upperarm", "lowerarm", "wrist", "finger", "metacarpal", "thumb")) for b in s.bones]); a = (s.ww * up[wi]).sum(1); s.flat = .74 * np.clip(a / .15, 0, 1) * np.clip((1 - a) / .15, 0, 1); s.at = np.where(s.flat > 1e-3)[0]          # the shoulder: this way of bending puffs it up like a balloon, the plain one pinches it; in between is right
    def __call__(s, F, V=None):
        V = s.V if V is None else V; R = np.stack([F[b][0] for b in s.bones]); p = np.stack([F[b][1] for b in s.bones]); q = quat(R); t = p - np.einsum("nij,nj->ni", R, s.h); d = .5 * qmul(np.concatenate([0 * t[:, :1], t], 1), q)
        Q, D = q[s.wi], d[s.wi]; sg = np.sign((Q * Q[:, :1]).sum(-1, keepdims=True)); sg[sg == 0] = 1; w = s.ww[..., None] * sg; Q, D = (Q * w).sum(1), (D * w).sum(1); n = np.linalg.norm(Q, axis=1, keepdims=True); Q, D = Q / n, D / n
        a, b = Q[:, :1], Q[:, 1:]; r = V + 2 * np.cross(b, np.cross(b, V) + a * V); tr = 2 * (a * D[:, 1:] - D[:, :1] * b + np.cross(b, D[:, 1:])); r = r + tr; j = s.at
        if len(j): l = np.einsum("nk,nkij,nkj->ni", s.ww[j], R[s.wi[j]], V[j][:, None] - s.h[s.wi[j]]) + np.einsum("nk,nkj->nj", s.ww[j], p[s.wi[j]]); r[j] += (l - r[j]) * s.flat[j][:, None]
        return r
def sparse(lists, names=None, k=6):
    """[[bone, weight]…] per vertex → index and weight arrays."""
    n = len(lists); wi, ww = np.zeros((n, k), np.int32), np.zeros((n, k))
    for i, l in enumerate(lists):
        for j, (b, w) in enumerate(sorted(l, key=lambda x: -x[1])[:k]): wi[i, j], ww[i, j] = b, w
    return wi, ww

# ── a quick look, without Blender ──
def strip(path, takes, cam=(-1, 0), every=2, h=300, span=2.3, center=None, floor=True):
    """Filled stick figures, frame after frame: takes = [frames of bones, …] in one picture."""
    from PIL import Image, ImageDraw
    BONE = [("upperleg01.", "lowerleg01.", .075), ("lowerleg01.", "foot.", .052), ("foot.", "toes.", .042), ("upperarm01.", "lowerarm01.", .046), ("lowerarm01.", "wrist.", .036), ("wrist.", "finger3-2.", .030), ("clavicle.", "upperarm01.", .06)]
    n = len(takes[0]); ix = range(0, n, every); w = int(h * .8); cols = min(12, len(ix)); rows = -(-len(ix) // cols); im = Image.new("RGB", (cols * w, rows * h), (24, 34, 38)); d = ImageDraw.Draw(im); az = np.radians(cam[0]); right = A(np.cos(az), np.sin(az), 0); fwd = A(-np.sin(az), np.cos(az), 0)      # cam: from which side (0 = from the front), height
    for c_, i in enumerate(ix):
        ox, oy = c_ % cols * w, c_ // cols * h; cen = takes[0][i]["root"][1].copy() if center is None else np.array(center(i) if callable(center) else center, float); cen[2] = span * .42; k = h / span; pr = lambda p: (ox + w / 2 + (p - cen) @ right * k, oy + h * .56 - (p[2] - cen[2]) * k); it = []
        for ti, F in enumerate(takes):
            F = F[i]; pal = ((205, 212, 214), (214, 128, 96))[ti % 2]
            def seg(a, b, r, tint=1.): it.append((-((a + b) / 2 @ fwd), a, b, r, tuple(int(x * tint) for x in pal)))
            for S in "LR":
                for a, b, r in BONE: seg(F[a + S][1], F[b + S][1], r, 1. if S == "L" else .72)
            seg(F["root"][1], F["spine02"][1], .125, .9); seg(F["spine02"][1], F["neck01"][1], .13, .9); hd = F["head"][1]; up = F["head"][0] @ A(0, -.01, .12); seg(hd + up * .55, hd + up * 1.1, .095); nose = F["head"][0] @ A(0, -.12, .085); seg(hd + nose * .9, hd + nose * 1.1, .018, .4)
        if floor: y = pr(A(*cen[:2], 0))[1]; d.line([(ox, y), (ox + w, y)], fill=(80, 110, 70))
        for _, a, b, r, col in sorted(it, key=lambda x: x[0], reverse=True) if False else sorted(it, key=lambda x: -((x[1] + x[2]) / 2 @ fwd)):
            a, b, r = pr(a), pr(b), r * k; d.line([a, b], fill=col, width=max(1, int(2 * r)))
            for q in (a, b): d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=col)
        d.text((ox + 4, oy + 3), str(i), fill=(242, 169, 59)); d.line([(ox, oy), (ox, oy + h)], fill=(50, 66, 72))
    im.save(path, quality=90)
