"""Great white vs orca: one unbroken fight, rough grey test of the movement.

    python scripts/story3d/fight/fight.py out --frames 0-590    render PNG frames
    python scripts/story3d/fight/fight.py out --stills 3,10,15  a few moments (s)
    python scripts/story3d/fight/fight.py out --check           contact and overlap log

All modelled and animated here (bpy + numpy). No outside files, no API calls.
World: metres, Z up, the sea surface at Z = +9. Both animals are built nose
first: s = 0 nose, s = 1 tail tip.
"""
import math, sys, os
import numpy as np
import bpy
from mathutils import Vector, Matrix

FPS, END, PLUG = 24, 24.6, 22.8          # seconds of video; the plug is the last 1.8 s
SLOW_A, SLOW_B, SLOW_K = 13.55, 14.45, .35   # slow motion just before the ram (0.9 s)
V = lambda *a: np.array(a, float)
UP = V(0, 0, 1)


def smooth(a, b, x):
    k = min(1., max(0., (x - a) / (b - a))); return k * k * (3 - 2 * k)


def norm(v):
    n = np.linalg.norm(v); return v / n if n > 1e-9 else v


def sim(t):
    """Video time -> fight time: everything in the water slows together."""
    n = max(2, int(t * 200) + 2); x = np.linspace(0, t, n)
    rate = np.array([1 - (1 - SLOW_K) * smooth(SLOW_A, SLOW_A + .15, u) * (1 - smooth(SLOW_B - .12, SLOW_B, u)) for u in x])
    return float(((rate[1:] + rate[:-1]) / 2 * np.diff(x)).sum())


S = sim          # keys below are written in VIDEO seconds and converted


def curve(keys):
    """Smooth curve through (time, value) keys (Catmull-Rom on uneven times)."""
    T = np.array([k[0] for k in keys], float); P = np.array([k[1] for k in keys], float)
    M = np.zeros_like(P)
    for i in range(len(T)):
        a, b = max(0, i - 1), min(len(T) - 1, i + 1)
        M[i] = (P[b] - P[a]) / max(1e-6, T[b] - T[a])

    def f(t):
        if t <= T[0]: return P[0] + M[0] * (t - T[0])
        if t >= T[-1]: return P[-1] + M[-1] * (t - T[-1])
        i = int(np.searchsorted(T, t, "right")) - 1; h = T[i + 1] - T[i]; u = (t - T[i]) / h
        u2, u3 = u * u, u * u * u
        return (2 * u3 - 3 * u2 + 1) * P[i] + (u3 - 2 * u2 + u) * h * M[i] + (-2 * u3 + 3 * u2) * P[i + 1] + (u3 - u2) * h * M[i + 1]
    return f


def line(keys):
    """Straight blend between keys, eased: for roll, jaws, effort."""
    def f(t):
        if t <= keys[0][0]: return keys[0][1]
        for (a, x), (b, y) in zip(keys, keys[1:]):
            if t <= b: return x + (y - x) * smooth(a, b, t)
        return keys[-1][1]
    return f


# ── the paths (video seconds, metres) ──────────────────────────────────────
def ring(t, ang0, r):
    a = ang0 + t * .62; return V(r * math.cos(a), r * math.sin(a), 0)


# 0 - 5.0 circling, tightening. Opposite sides of one ring.
shark_keys = [(t, ring(t, .2, 5.6 - t * .26) + V(0, 0, -.3 + .25 * math.sin(t * 1.3))) for t in (-1, 0, 1, 2, 3, 4, 4.7)]
orca_keys = [(t, ring(t, .2 + math.pi, 6.2 - t * .28) + V(0, 0, .6 + .3 * math.sin(t))) for t in (-1, 0, 1, 2, 3, 4)]
sh5 = shark_keys[-1][1]

# 5.0 - 7.6 first charge: the orca drives at where the shark is; the shark
# jinks down and aside at 6.0 and the orca shoots past.
orca_keys += [(4.8, orca_keys[-1][1] + V(2.2, -1.6, .5)), (5.55, sh5 * .45 + orca_keys[-1][1] * .55 + V(0, 0, .5))]
aim = sh5 + V(-.6, .4, .1)
charge_dir = norm(aim - orca_keys[-1][1])
orca_keys += [(6.25, aim), (6.9, aim + charge_dir * 3.9 + V(0, 0, .6)), (7.7, aim + charge_dir * 4.6 + V(-1.8, 1.0, 1.8))]
side = norm(np.cross(charge_dir, UP))
shark_keys += [(5.5, sh5 + V(.4, 1.3, -.1)), (6.25, sh5 + side * 2.9 + V(0, 0, -1.9)), (7.1, sh5 + side * 4.6 + V(0, 0, -2.6))]

# 7.6 - 11.6 the shark turns under it and comes up with its jaws open. The orca
# rolls and arches away; the bite closes on water (10.0).
o_bite = V(1.0, 1.5, 1.0)          # where the orca's middle is when the jaws shut
o_dir = norm(V(-1, .35, .05))      # the way it is heading there
orca_keys += [(8.6, o_bite - o_dir * 6.5 + V(0, 1.6, 1.3)), (9.35, o_bite - o_dir * 2.9), (10.0, o_bite),
              (10.6, o_bite + o_dir * 3.0 + V(0, .5, 1.5)), (11.45, V(.6, .2, 2.4))]
tail_at = o_bite - o_dir * 2.3     # just behind its dorsal fin
up_dir = norm(V(-.35, -.25, .9))
shark_keys += [(8.3, tail_at - up_dir * 6.6 + V(1.6, -1.2, .5)), (9.35, tail_at - up_dir * 4.4),
               (10.05, tail_at - up_dir * 2.95), (10.6, tail_at + up_dir * .1 + V(-.3, -2.0, .0)), (11.4, tail_at + V(-1.6, -3.9, .9))]

# 11.6 - 14.5 the chase; the orca dives out of sight under the shark and comes
# straight up into its flank (14.45).
HIT_T = 14.45
hit = V(-7.0, -1.5, .7)            # the shark's middle at the hit
shark_keys += [(12.3, V(-4.2, -3.6, .7)), (13.2, V(-6.0, -2.7, .7)), (HIT_T, hit)]
ram_dir = norm(V(-.28, .30, .91))  # up, steeply
ORCA_L, SHARK_L = 6.6, 4.6
nose_at_hit = hit - ram_dir * .42
o_hit = nose_at_hit - ram_dir * ORCA_L * .42
orca_keys += [(12.3, V(1.7, -3.4, 1.0)), (12.85, V(-1.6, -3.6, -1.7)), (13.3, o_hit - ram_dir * 2.9 + V(.4, -.3, 0)), (13.75, o_hit - ram_dir * 1.5), (HIT_T, o_hit)]

# 14.5 - 18 the shark is thrown, rights itself and snaps back; the orca peels
# off and swings round.
up1 = hit + V(-.5, .7, 3.4)
shark_keys += [(14.85, hit + V(-.35, .45, 2.1)), (15.5, up1), (16.3, up1 + V(1.3, -1.0, .2)), (17.1, up1 + V(3.6, -1.1, -.5)), (18.0, up1 + V(5.2, .3, -1.0))]
orca_keys += [(14.85, o_hit + ram_dir * 2.0), (15.5, o_hit + ram_dir * 3.3 + V(-1.8, .4, .4)), (16.3, up1 + V(-1.2, -4.4, -.2)),
              (17.1, up1 + V(3.4, -3.8, .3))]

# 18 - 24.6 it takes the shark by the fin and rolls it over. The shark thrashes,
# then goes still (21.3 on). The orca lets go and swims at the lens (loop).
g = up1 + V(5.4, .3, -1.0)
orca_keys += [(18.15, g + V(-.6, -1.9, .2)), (18.8, g + V(1.1, -1.4, .3)), (19.6, g + V(2.3, .2, -.5)), (20.5, g + V(2.6, 1.8, -1.0)),
              (21.4, g + V(2.3, 3.1, -1.2)), (22.3, g + V(.9, 3.9, -1.1)), (23.2, g + V(-1.7, 3.2, -.4)), (24.0, g + V(-3.6, .7, .4)), (24.6, g + V(-4.0, -1.8, .5))]
shark_keys += [(19.0, g + V(1.4, .2, -.9)), (20.0, g + V(1.8, .9, -1.5)), (21.3, g + V(1.7, 2.0, -2.0)), (22.6, g + V(1.6, 2.3, -2.6)), (24.6, g + V(1.5, 2.5, -3.6))]

shark_pos = curve([(S(t), p) for t, p in shark_keys])
orca_pos = curve([(S(t), p) for t, p in orca_keys])
K = lambda keys: line([(S(t), v) for t, v in keys])

# heading overrides: (weight over time, direction) for when the path alone would not say it
shark_heads = [(K([(9.0, 0), (9.6, 1), (10.3, 1), (11.0, 0)]), up_dir),
               (K([(14.4, 0), (14.6, 1), (15.2, 1), (15.9, 0)]), norm(V(.9, -.4, .25))),
               (K([(18.8, 0), (19.6, 1)]), norm(V(.75, -.55, -.1)))]
orca_heads = [(K([(13.0, 0), (13.6, 1), (14.6, 1), (15.2, 0)]), ram_dir),
              (K([(18.0, 0), (18.5, 1), (19.0, 1), (19.7, 0)]), norm(V(.8, .45, -.05)))]

# roll in turns (radians), jaws 0-1, tail effort (1 = cruising)
shark_roll = K([(0, .05), (5.6, 0), (6.1, -.7), (7.0, 0), (9.6, -.25), (10.4, .5), (11.5, 0), (14.45, 0), (14.85, 1.3), (15.7, .15),
                (17.4, 0), (18.1, .2), (19.1, 3.14), (24.6, 3.35)])
orca_roll = K([(0, 0), (5.2, -.35), (6.2, 0), (7.4, .8), (8.6, 0), (9.6, 0), (10.15, -1.5), (10.9, -.3), (12.5, .5), (13.4, 0),
               (14.45, 0), (15.3, -1.0), (16.6, 0), (18.3, 0), (19.2, 1.7), (20.5, .6), (21.6, 0), (23.4, -.3), (24.6, 0)])
shark_jaw = K([(0, .08), (8.9, .08), (9.6, 1), (9.98, 1), (10.08, 0), (11.6, .08), (15.9, .1), (16.5, .9), (16.72, 0), (17.3, .8), (17.5, 0),
               (19.5, .2), (19.9, .8), (20.2, .1), (20.6, .6), (20.9, .1), (22.0, .28)])
orca_jaw = K([(0, 0), (18.0, 0), (18.55, .8), (18.95, .25), (21.8, .25), (22.3, 0)])
shark_effort = K([(0, .9), (5.9, 1), (6.2, 2.4), (7.2, 1.2), (8.8, 2.2), (10.0, 2.4), (10.8, 1.3), (12.0, 1.9), (14.4, 1.3), (14.8, .3), (15.8, 1.4),
                  (16.6, 1.8), (18.6, 1.6), (19.1, 2.6), (20.3, 2.0), (21.0, .8), (21.5, 0)])
orca_effort = K([(0, .9), (4.6, 1), (5.2, 2.2), (6.6, 1.4), (7.6, 1), (9.4, 1.4), (10.2, 2.2), (11.5, 1.2), (13.0, 1.8), (13.6, 2.5),
                 (14.45, 2.0), (15.0, .7), (16.6, 1.6), (18.2, 1.8), (19.6, 1.0), (22.0, .7), (23.0, 1.5), (24.6, 1.5)])
GRAB = K([(18.45, 0), (19.0, 1), (21.9, 1), (22.5, 0)])   # the orca's mouth holds the shark's fin


class Animal:
    """A swimming body: rings along a spine, fins, a jaw, and a tail beat."""

    def __init__(self, name, L, secs, fins, side_beat, amp, freq, jaw, tones):
        self.name, self.L, self.side_beat, self.amp, self.freq, self.jawspec = name, L, side_beat, amp, freq, jaw
        sa = np.array(secs, float)                     # s, half width, half height, centre z (all / L)
        ss = np.linspace(0, 1, 56) ** 1.08
        cols = [np.interp(ss, sa[:, 0], sa[:, i]) for i in (1, 2, 3)]
        N = 28; verts, faces, mats, jawmask = [], [], [], []
        for i, s in enumerate(ss):
            w, h, zc = cols[0][i], cols[1][i], cols[2][i]
            for j in range(N):
                a = 2 * math.pi * j / N; x, z = w * math.cos(a), zc + h * math.sin(a)
                verts.append((x * L, s * L, z * L))
                jawmask.append(1. if s < jaw[0] and z < jaw[1] else 0.)
        for i in range(len(ss) - 1):
            for j in range(N):
                a, b = i * N + j, i * N + (j + 1) % N
                faces.append((a, a + N, b + N, b))
                s = (ss[i] + ss[i + 1]) / 2; q = 2 * math.pi * (j + .5) / N
                mats.append(tones(s, math.cos(q), math.sin(q)))
        faces.append(tuple(range(N))); mats.append(0)
        faces.append(tuple(reversed(range((len(ss) - 1) * N, len(ss) * N)))); mats.append(0)
        for outline, thick, m in fins:                # thin solid slabs from a polygon of (x, s, z)
            P = np.array(outline, float) * L
            nrm = norm(np.cross(P[1] - P[0], P[2] - P[0])) * thick * L / 2
            k = len(verts); n = len(P)
            for sgn in (1, -1):
                for p in P: q = p + nrm * sgn; verts.append(tuple(q)); jawmask.append(0.)
            faces.append(tuple(range(k, k + n))); mats.append(m)
            faces.append(tuple(reversed(range(k + n, k + 2 * n)))); mats.append(m)
            for i in range(n): faces.append((k + i, k + n + i, k + n + (i + 1) % n, k + (i + 1) % n)); mats.append(m)
        self.rest = np.array(verts, float); self.jawmask = np.array(jawmask)
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces)
        for p, m in zip(me.polygons, mats): p.material_index = m; p.use_smooth = True
        self.me = me; self.ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(self.ob)

    def bake(self, pos, heads, roll, effort, jaw, total):
        """Orientation and tail phase over the whole fight, in small steps."""
        self.pos, self.jaw, self.effort = pos, jaw, effort
        dt = 1 / 120; T = np.arange(0, total + .2, dt); F = []; f = norm(pos(.1) - pos(0))
        phase = []; ph = 1.3; turn = []
        for t in T:
            v = (pos(t + .06) - pos(t - .06)) / .12; sp = np.linalg.norm(v); want = norm(v) if sp > .15 else f
            for w, d in heads:
                k = w(t)
                if k > 0: want = norm(want * (1 - k) + d * k)
            nf = norm(f + (want - f) * min(1, dt * 11))
            turn.append(float(np.cross(f, nf)[2]) / dt); f = nf; F.append(f)
            ph += dt * 2 * math.pi * self.freq * (.25 + .75 * effort(t)) * min(1, effort(t) * 3); phase.append(ph)
        self.T, self.F = T, np.array(F); self.phase = np.array(phase)
        k = np.ones(30) / 30; self.turn = np.convolve(np.array(turn), k, "same"); self.roll = roll

    def frame(self, t):
        """Body matrix (columns: right, back, up) and middle point at fight time t."""
        f = norm(np.array([np.interp(t, self.T, self.F[:, i]) for i in range(3)]))
        r = np.cross(f, UP); r = norm(r) if np.linalg.norm(r) > .05 else V(1, 0, 0)
        u = np.cross(r, f); a = self.roll(t); c, s = math.cos(a), math.sin(a)
        r, u = r * c + u * s, u * c - r * s
        return np.column_stack([r, -f, u])

    def shape(self, t):
        """Local vertices at time t: tail beat, turn bend and jaw."""
        L = self.L; P = self.rest.copy(); s = P[:, 1] / L
        ph = np.interp(t, self.T, self.phase); eff = self.effort(t)
        env = .10 - .45 * np.clip(s, 0, 1) + 1.35 * np.clip(s, 0, 1) ** 2
        a = self.amp * L * min(1.25, .35 + .55 * eff) * min(1, eff * 2.5)
        k = 2 * math.pi * 1.05
        off = a * env * np.sin(ph - k * s)
        slope = a * ((-.45 + 2.7 * np.clip(s, 0, 1)) * np.sin(ph - k * s) - env * k * np.cos(ph - k * s)) / L
        bend = float(np.clip(np.interp(t, self.T, self.turn) * .10, -.28, .28))
        # jaw: lower jaw drops, snout lifts
        j = self.jaw(t); edge, zc, drop = self.jawspec
        if j > 0:
            hinge_y, hinge_z = edge * L, zc * L
            for mask, ang in ((self.jawmask > 0, j * drop), ((self.jawmask == 0) & (s < edge), -j * drop * .22)):
                k2 = mask * np.clip((edge - s) / (edge * .45), 0, 1)
                th = ang * k2; dy = P[:, 1] - hinge_y; dz = P[:, 2] - hinge_z
                # nose is at -y from the hinge: a positive angle moves it down
                P[:, 1] = hinge_y + dy * np.cos(th) - dz * np.sin(th)
                P[:, 2] = hinge_z + dy * np.sin(th) + dz * np.cos(th)
        axis = 0 if self.side_beat else 2
        P[:, axis] += off
        P[:, 1] -= P[:, axis] * 0 + (P[:, axis] - off) * np.clip(slope, -.8, .8) * .35
        P[:, 0] += bend * L * (np.clip(s, 0, 1) - .42) ** 2 * 1.6
        P[:, 1] -= .42 * L                          # the pivot: a bit ahead of the middle
        return P

    def point(self, t, x, s, z, R=None, C=None):
        """World position of a body point (x, z in metres, s 0..1) at time t."""
        R = self.frame(t) if R is None else R; C = self.pos(t) if C is None else C
        return C + R @ V(x, (s - .42) * self.L, z)

    def apply(self, t, C, R):
        P = self.shape(t) @ R.T + C
        self.me.vertices.foreach_set("co", P.astype(np.float32).ravel()); self.me.update()
        return P


def fin_pair(out, thick, m):
    return [(out, thick, m), ([(-x, s, z) for x, s, z in out], thick, m)]


def build():
    shark = Animal("shark", SHARK_L,
                   [(0, .006, .005, .006), (.03, .030, .026, .004), (.10, .062, .058, 0), (.22, .085, .090, 0), (.36, .092, .102, 0),
                    (.52, .074, .084, 0), (.68, .045, .050, .002), (.80, .022, .026, .008), (.86, .012, .018, .012), (.89, .006, .010, .014)],
                   [([(0, .34, .09), (0, .45, .225), (0, .49, .220), (0, .50, .09)], .012, 0),
                    *fin_pair([(.070, .27, -.035), (.255, .45, -.090), (.235, .47, -.090), (.070, .39, -.045)], .012, 0),
                    ([(0, .86, .018), (0, .995, .185), (0, .975, .185), (0, .915, .03), (0, .97, -.095), (0, .945, -.095), (0, .87, -.002)], .010, 0),
                    ([(0, .70, .045), (0, .76, .078), (0, .76, .040)], .008, 0),
                    *fin_pair([(.035, .60, -.06), (.085, .68, -.095), (.040, .66, -.065)], .008, 0),
                    *fin_pair([(.052, .085, .020), (.064, .10, .030), (.056, .115, .020)], .006, 2)],
                   True, .085, 1.15, (.17, -.012, .62),
                   lambda s, c, sn: 1 if sn < -.22 + .12 * math.sin(s * 31) else 0)
    orca = Animal("orca", ORCA_L,
                  [(0, .020, .024, -.012), (.04, .055, .058, -.004), (.11, .082, .090, 0), (.25, .104, .116, 0), (.40, .106, .118, 0),
                   (.55, .086, .098, .002), (.70, .050, .062, .006), (.82, .022, .038, .010), (.89, .014, .020, .012), (.92, .012, .012, .012)],
                  [([(0, .37, .10), (0, .47, .305), (0, .505, .300), (0, .54, .09)], .016, 0),
                   *fin_pair([(.085, .23, -.055), (.185, .27, -.105), (.215, .35, -.125), (.175, .39, -.120), (.095, .34, -.075)], .018, 0),
                   *fin_pair([(0, .89, .012), (.060, .92, .014), (.140, .985, .014), (.105, 1.0, .014), (.012, .955, .012)], .014, 0)],
                  False, .075, .85, (.15, -.020, .50),
                  lambda s, c, sn: 2 if (sn < -.55 and s < .62) or (.62 <= s < .72 and sn < -.2 and abs(c) > .5) or (s < .12 and sn < -.25)
                  or (.10 < s < .18 and .12 < sn < .62 and abs(c) > .5) else 0)
    return shark, orca


def material(name, grey, fog=True):
    """Flat grey, fading into the water with distance."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs["Color"].default_value = (grey, grey, grey, 1)
    if not fog: nt.links.new(d.outputs[0], out.inputs[0]); return m
    cam = nt.nodes.new("ShaderNodeCameraData"); mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 7; mr.inputs["From Max"].default_value = 42; mr.inputs["To Max"].default_value = .93
    nt.links.new(cam.outputs["View Distance"], mr.inputs["Value"])
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (WATER, WATER, WATER, 1)
    mix = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(mr.outputs[0], mix.inputs[0]); nt.links.new(d.outputs[0], mix.inputs[1]); nt.links.new(e.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0]); return m


WATER = .085      # linear grey of open water


class Specks:
    """Many small spheres in one mesh: bubbles, and the drifting bits that show speed."""

    def __init__(self, name, n, mat):
        t = (1 + 5 ** .5) / 2
        base = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], float)
        base /= np.linalg.norm(base[0])
        tri = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
               (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        self.n, self.base = n, base
        me = bpy.data.meshes.new(name); me.from_pydata([(0, 0, 0)] * (12 * n), [], [tuple(i * 12 + v for v in f) for i in range(n) for f in tri])
        me.materials.append(mat); self.me = me
        bpy.context.collection.objects.link(bpy.data.objects.new(name, me))

    def place(self, pos, rad):
        v = np.zeros((self.n, 12, 3), np.float32); k = len(pos)
        v[:] = (0, 0, -500)
        if k: v[:k] = pos[:, None, :] + self.base[None] * rad[:, None, None]
        self.me.vertices.foreach_set("co", v.ravel()); self.me.update()


def bubbles(animals, total):
    """Every bubble of the fight as (birth, x, y, z, vx, vy, vz, size, life)."""
    rng = np.random.default_rng(4); B = []

    def burst(t, p, n, speed, size, spread, life=1.6, v0=V(0, 0, 0)):
        for _ in range(n):
            d = norm(rng.normal(size=3))
            B.append((t + rng.uniform(0, .08), *(p + rng.normal(size=3) * spread), *(d * speed * rng.uniform(.2, 1) + v0), size * rng.uniform(.35, 1.4), life * rng.uniform(.5, 1.3)))
    for a in animals:                               # wake from hard tail beats
        for t in np.arange(0, total, 1 / 60):
            eff = a.effort(t)
            if eff > 1.25 and rng.random() < (eff - 1.2) * .8:
                R = a.frame(t); p = a.point(t, 0, .96, 0, R)
                v = (a.pos(t + .05) - a.pos(t - .05)) / .1
                burst(t, p, 2 + int(eff), .8, .028, .22, 1.4, v * .18)
    shark, orca = animals
    for t, a, n in ((S(6.2), shark, 60), (S(10.02), shark, 90), (S(16.72), shark, 45), (S(17.5), shark, 35), (S(19.2), shark, 70), (S(19.9), shark, 45), (S(20.6), shark, 30)):
        burst(t, a.point(t, 0, .10, -.1), n, 2.4, .040, .15)
    h = S(HIT_T)
    burst(h, orca.point(h, 0, 0, 0), 420, 5.5, .045, .25, 2.0)
    burst(h + .05, orca.point(h, 0, .1, 0), 120, 2.0, .085, .5, 2.2)
    for t in np.arange(h, h + .7, 1 / 60):          # the trail off the thrown shark
        burst(t, shark.point(t, 0, .4, -.3), 3, 1.2, .045, .35, 1.3)
    return np.array(B)


def bubbles_at(B, t):
    age = t - B[:, 0]; on = (age > 0) & (age < B[:, 8]); b = B[on]; a = age[on][:, None]
    drag = 2.6
    p = b[:, 1:4] + b[:, 4:7] * ((1 - np.exp(-drag * a)) / drag)     # water drag stops them fast
    p[:, 2] += (.55 + b[:, 7] * 7) * a[:, 0] ** 1.3                  # then they rise
    p[:, 0] += .05 * np.sin(a[:, 0] * 11 + b[:, 0] * 40)
    fade = np.clip((b[:, 8] - a[:, 0]) / .35, 0, 1)
    return p, b[:, 7] * fade * np.minimum(1, a[:, 0] * 12)


# ── the camera: one take, chasing ──────────────────────────────────────────
def camera_rig(shark, orca, pose):
    """One take. At each key I choose how high the camera is, whom it favours and
    how tight it is; it then stands where both fit the tall frame (seen at a
    slant, so one is nearer than the other) and swims after that spot."""
    # video second, height (deg), favour (0 shark .. 1 orca), tightness, angle off the line between them
    keys = [(0.0, 4, .85, 1.0, 40), (1.3, 10, .50, 1.0, 35), (2.6, 16, .50, 1.0, 40), (3.9, 8, .45, 1.0, 35), (5.0, 6, .50, 1.0, 40),
            (5.9, 30, .45, 1.15, 70), (6.6, 34, .45, 1.15, 75), (7.5, 10, .45, 1.05, 60), (8.6, -14, .30, 1.0, 45), (9.5, -18, .45, 1.1, 60),
            (10.2, -6, .50, 1.1, 65), (11.0, 8, .55, 1.0, 45), (12.0, 14, .45, 1.1, 55), (12.9, 18, .35, 1.1, 40), (13.6, 6, .45, 1.0, 55),
            (14.45, -6, .50, 1.15, 70), (15.2, -20, .35, 1.05, 60), (16.3, -4, .45, 1.05, 45), (17.2, 8, .45, 1.1, 40), (18.2, 6, .50, 1.1, 55),
            (19.1, 0, .50, 1.15, 70), (20.1, 14, .45, 1.15, 50), (21.1, -8, .50, 1.1, 60), (22.2, 4, .45, .95, 50), (23.2, 6, .65, .95, 45), (24.6, 4, 1.0, 1.0, 40)]
    lens = 24.; hx, hy = 36 * 9 / 16 / 2 / lens, 18 / lens
    T, AZ, EL, TG, D = [], [], [], [], []
    prev = None
    for tv, el, fav, tight, off in keys:
        t = sim(tv); Cs, Rs, Co, Ro = pose(t)
        axis = Co - Cs; th = math.atan2(axis[1], axis[0]); o = math.radians(off)
        cands = [th + o, th - o, th + math.pi + o, th + math.pi - o]
        if prev is None: az = cands[0]
        else: az = min((math.remainder(c - prev, 2 * math.pi) for c in cands), key=abs) + prev
        if tv >= 17.0:                           # the flip: the shark on our side
            front = [c for c in cands if math.cos(c) * -axis[0] + math.sin(c) * -axis[1] > 0]
            az = min((math.remainder(c - prev, 2 * math.pi) for c in front), key=abs) + prev
        prev = az; e = math.radians(el)
        d = V(math.cos(az) * math.cos(e), math.sin(az) * math.cos(e), math.sin(e))
        tgt = Cs * (1 - fav) + Co * fav
        pts = []
        for a, C, R, w in ((shark, Cs, Rs, 1 - fav), (orca, Co, Ro, fav)):
            reach = min(1., .25 + w * 1.6)          # the one not favoured may be cut off a little
            pts += [C + (a.point(t, 0, u, 0, R, C) - C) * reach for u in (.04, .5, .93)]
        r = norm(np.cross(-d, UP)); u = np.cross(r, -d)
        need = max((p - tgt) @ d + max(abs((p - tgt) @ r) / (hx * .92), abs((p - tgt) @ u) / (hy * .80)) for p in pts)
        D.append(min(15.5, max(6.0, need)) / tight); T.append(tv); AZ.append(az); EL.append(e); TG.append(tgt)
    az, el, dist = curve(list(zip(T, AZ))), curve(list(zip(T, EL))), curve(list(zip(T, D)))
    favs = line([(k[0], k[2]) for k in keys])

    def desired(tv):
        t = sim(tv); Cs, Rs, Co, Ro = pose(t); w = favs(tv)
        tgt = Cs * (1 - w) + Co * w; a, e = az(tv), el(tv)
        d = V(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
        return d * max(5.5, float(dist(tv))), tgt

    n = int(END * FPS) + 1; path = []; o, l = desired(0); vo = V(0, 0, 0); vl = V(0, 0, 0); sub = 4; dt = 1 / FPS / sub
    for f in range(n):
        for q in range(sub):
            do, dl = desired(f / FPS + q * dt)
            vo += ((do - o) * 40 - vo * 12) * dt; o += vo * dt          # the camera swims round them
            vl += ((dl - l) * 90 - vl * 17) * dt; l += vl * dt          # and its aim lags a little
        path.append((l + o, l.copy(), lens))
    return path


def loop_wipe(base, path):
    """The loop: at the end the orca swoops across the lens until it fills the
    picture, and the video opens with it swimming on past."""
    end = sim(END)
    times = np.linspace(0, end + .4, 1200); videos = []
    tv = np.linspace(0, END + .4, 800); st = np.array([sim(u) for u in tv])

    def pos(t):
        v = float(np.interp(t, st, tv))
        tau = v if v < END / 2 else v - END            # seconds from the loop point
        w = 1 - (smooth(.45, 1.25, tau) if tau >= 0 else smooth(.35, 1.7, -tau))
        if w <= 0: return base(t)
        e, l, _ = path[0 if tau >= 0 else len(path) - 1]
        d = norm(l - e); r = norm(np.cross(d, UP))
        x = max(-1.5, min(1.3, tau))
        near = e + d * (1.5 + 3.4 * max(0., -x)) + r * (7.5 * x if x > 0 else 2.6 * x) - UP * .05
        return base(t) * (1 - w) + near * w
    return pos


def shake(tv):
    out = V(0, 0, 0)
    for at, k, dur in ((HIT_T, .45, .8), (6.25, .10, .4), (10.05, .14, .35), (19.2, .12, .6)):
        a = tv - at
        if 0 <= a < dur: out += V(math.sin(a * 71), math.sin(a * 93 + 1), math.sin(a * 57 + 2)) * k * (1 - a / dur) ** 2
    return out + V(math.sin(tv * 2.3), math.sin(tv * 1.9 + 2), math.sin(tv * 2.9 + 4)) * .045


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.shark, self.orca = build(); total = sim(END) + .5
        self.shark.bake(shark_pos, shark_heads, shark_roll, shark_effort, shark_jaw, total)
        self.orca.bake(orca_pos, orca_heads, orca_roll, orca_effort, orca_jaw, total)
        dark, light, eye = material("body_s", .20), material("belly", .62), material("eye", .006)
        for m in (dark, light, eye): self.shark.me.materials.append(m)
        for m in (material("body_o", .012), material("unused", .012), material("patch", .80)): self.orca.me.materials.append(m)
        self.path = camera_rig(self.shark, self.orca, self.pose)
        self.orca.bake(loop_wipe(orca_pos, self.path), orca_heads, orca_roll, orca_effort, orca_jaw, total)
        self.B = bubbles((self.shark, self.orca), sim(END))
        self.bub = Specks("bubbles", 1400, material("bubble", .85))
        rng = np.random.default_rng(1)
        self.snow = rng.uniform(-1, 1, (2600, 3)) * (26, 26, 13); self.snow_s = Specks("snow", len(self.snow), material("snow", .35))
        self.snow_r = rng.uniform(.008, .026, len(self.snow))
        sc = bpy.context.scene
        w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree
        bg = nt.nodes["Background"]; tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs[0]); ramp = nt.nodes.new("ShaderNodeValToRGB"); mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = -1; mr.inputs["From Max"].default_value = 1
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], ramp.inputs[0])
        e = ramp.color_ramp.elements; e[0].position = .15; e[0].color = (.012, .012, .012, 1); e[1].position = .5; e[1].color = (WATER, WATER, WATER, 1)
        top = ramp.color_ramp.elements.new(.97); top.color = (.55, .55, .55, 1)
        nt.links.new(ramp.outputs[0], bg.inputs["Color"])
        for energy, rot, col in ((3.4, (.55, .25, 0), 1.0), (.7, (2.3, -.4, .6), 1.0)):
            l = bpy.data.lights.new("sun", "SUN"); l.energy = energy; l.angle = .2; ob = bpy.data.objects.new("sun", l); ob.rotation_euler = rot; sc.collection.objects.link(ob)
        cam = bpy.data.cameras.new("cam"); self.cam = bpy.data.objects.new("cam", cam); sc.collection.objects.link(self.cam); sc.camera = self.cam
        cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
        r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = 432, 768
        sc.cycles.samples = 8; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 2; sc.cycles.use_adaptive_sampling = False
        sc.view_settings.view_transform = "Standard"
        r.image_settings.file_format = "PNG"; r.use_persistent_data = False

    def pose(self, t):
        """Where both are at fight time t: the orca's mouth carries the shark."""
        Co, Ro, Cs, Rs = self.orca.pos(t), self.orca.frame(t), self.shark.pos(t), self.shark.frame(t)
        g = GRAB(t)
        if g > 0:
            mouth = self.orca.point(t, 0, .05, -.22, Ro, Co)
            fin = Rs @ V(.245 * SHARK_L, (.45 - .42) * SHARK_L, -.09 * SHARK_L)
            Cs = Cs * (1 - g) + (mouth - fin) * g
        return Cs, Rs, Co, Ro

    def set(self, f):
        tv = f / FPS; t = sim(tv); Cs, Rs, Co, Ro = self.pose(t)
        self.shark.apply(t, Cs, Rs); self.orca.apply(t, Co, Ro)
        p, r = bubbles_at(self.B, t); self.bub.place(p[:1400], r[:1400])
        e, l, mm = self.path[min(f, len(self.path) - 1)]; e = e + shake(tv); l = l + shake(tv) * .5
        sp = self.snow.copy(); sp[:, 2] += .06 * t; span = V(52, 52, 26)
        sp = (sp - e + span / 2) % span - span / 2 + e
        keep = np.linalg.norm(sp - e, axis=1) > 1.3
        self.snow_s.place(sp[keep], self.snow_r[keep])
        self.cam.location = Vector(e); d = Vector(l - e)
        self.cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); self.cam.data.lens = mm
        return e, l, mm

    def render(self, f, path):
        self.set(f); sc = bpy.context.scene; sc.frame_set(1); sc.render.filepath = path
        bpy.ops.render.render(write_still=True)


def spine(a, t, C, R):
    P = a.shape(t); n = 28; rings = P[:56 * n].reshape(56, n, 3)
    return rings.mean(1) @ R.T + C, (rings.max(1)[:, 0] - rings.min(1)[:, 0]) / 2


def check(sc):
    """Where the bodies run through each other, and how close the big moments are."""
    for i in range(0, int(END * FPS), 3):
        t = sim(i / FPS); Cs, Rs, Co, Ro = sc.pose(t)
        a, ra = spine(sc.shark, t, Cs, Rs); b, rb = spine(sc.orca, t, Co, Ro)
        d = np.linalg.norm(a[:, None] - b[None], axis=2) - (ra[:, None] + rb[None]); m = d.min()
        e, l, mm = sc.path[i]
        def seen(p):
            f = norm(l - e); r = norm(np.cross(f, UP)); u = np.cross(r, f); q = p - e; z = q @ f
            if z <= 0: return "behind"
            x = (q @ r) / z * mm / (36 * 9 / 16 / 2); y = (q @ u) / z * mm / 18
            return "%+.1f,%+.1f" % (x, y)
        print("%5.2f gap %5.2f m  shark %-10s orca %-10s cam-dist %.1f/%.1f" % (i / FPS, m, seen(Cs), seen(Co), np.linalg.norm(Cs - e), np.linalg.norm(Co - e)))


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); sc = Scene()
    if "--check" in sys.argv: check(sc)
    elif "--stills" in sys.argv:
        for x in sys.argv[sys.argv.index("--stills") + 1].split(","):
            sc.render(int(float(x) * FPS), os.path.join(out, "s%05.2f.png" % float(x)))
    else:
        a, b = map(int, sys.argv[sys.argv.index("--frames") + 1].split("-"))
        step = int(sys.argv[sys.argv.index("--step") + 1]) if "--step" in sys.argv else 1
        for f in range(a, min(b, int(round(END * FPS))), step):
            sc.render(f, os.path.join(out, "%04d.png" % f))
