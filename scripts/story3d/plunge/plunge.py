"""Your body vs ice water: one unbroken take with the Runner and the x-ray body.

    python scripts/story3d/plunge/plunge.py out --stills 0,3,9 [--size 432] [--samples 8]
    python scripts/story3d/plunge/plunge.py out --frames 0-588
    python scripts/story3d/plunge/plunge.py out --part 0 14        (one runner's share)
Frames that exist are skipped. No outside files, no API calls.
World: Z up, the lake at Z = 2, he faces -Y. All times are seconds of video.
"""
import gzip, json, math, os, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); STORY = os.path.dirname(HERE); sys.path.insert(0, STORY)

import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import motion as M
import organs
import scene
from bl import XRAY_VALUES, PULSE_VALUES, srgb, CORAL, AMBER

FPS, END, WATER = 24, 24.5, 2.0
FONT = os.path.join(STORY, "..", "..", "api", "LiberationSans-Bold.ttf")
V = lambda *a: np.array(a, float)
# (from, to, words on screen)
LINES = [(0.0, 2.6, "You jump. The water's freezing."), (2.7, 5.0, "You gasp. You can't stop it."),
         (5.1, 8.5, "If your head's under… that's how people drown."), (8.6, 11.1, "Your heart takes off."),
         (11.2, 14.4, "Your blood leaves your hands to save your core."), (14.5, 17.0, "The first minute is the most dangerous."),
         (17.1, 19.8, "Then your breathing slows. You're back in control."), (19.9, 22.2, "And today, people did this for fun."),
         (22.3, 24.5, "The full story's on news30.live.")]


def arg(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def smooth(a, b, x):
    k = min(1., max(0., (x - a) / (b - a))); return k * k * (3 - 2 * k)


def norm(v):
    n = np.linalg.norm(v); return v / n if n > 1e-9 else v


def curve(keys):
    """Smooth curve through (time, value) keys."""
    T = np.array([k[0] for k in keys], float); P = np.array([k[1] for k in keys], float); m = np.zeros_like(P)
    for i in range(len(T)):
        a, b = max(0, i - 1), min(len(T) - 1, i + 1); m[i] = (P[b] - P[a]) / max(1e-6, T[b] - T[a])

    def f(t):
        if t <= T[0]: return P[0]
        if t >= T[-1]: return P[-1]
        i = int(np.searchsorted(T, t, "right")) - 1; h = T[i + 1] - T[i]; u = (t - T[i]) / h; u2, u3 = u * u, u * u * u
        return (2 * u3 - 3 * u2 + 1) * P[i] + (u3 - 2 * u2 + u) * h * m[i] + (-2 * u3 + 3 * u2) * P[i + 1] + (u3 - u2) * h * m[i + 1]
    return f


def line(keys):
    def f(t):
        if t <= keys[0][0]: return keys[0][1]
        for (a, x), (b, y) in zip(keys, keys[1:]):
            if t <= b: return x + (y - x) * smooth(a, b, t)
        return keys[-1][1]
    return f


# ── how he moves ───────────────────────────────────────────────────────────
NAMES = ("lean side pelvis_yaw chest_yaw pelvis_roll head curl hipR kneeR ankleR toesR abdR shR elR saR "
         "hipL kneeL ankleL toesL abdL shL elL saL").split()


def pose(lean=0, head=0, curl=20, hip=0, knee=8, ankle=-10, abd=4, sh=0, el=20, sa=12, **one):
    d = dict(lean=lean, side=0, pelvis_yaw=0, chest_yaw=0, pelvis_roll=0, head=head, curl=curl)
    for S in "RL":
        d.update({"hip" + S: hip, "knee" + S: knee, "ankle" + S: ankle, "toes" + S: 0, "abd" + S: abd, "sh" + S: sh, "el" + S: el, "sa" + S: sa})
    d.update(one); return np.array([d[n] for n in NAMES], float)


AIR = pose(lean=6, head=8, hipR=62, kneeR=88, hipL=36, kneeL=62, ankle=-35, sh=25, el=35, sa=118, curl=8, abd=8)
PIN = pose(lean=0, head=-4, hip=14, knee=30, ankle=-40, sh=20, el=30, sa=140, curl=10)
SINK = pose(lean=12, head=10, hipR=48, kneeR=76, hipL=30, kneeL=54, sh=58, el=45, sa=62, curl=4, abd=12)
GASP = pose(lean=-16, head=-30, hipR=70, kneeR=98, hipL=52, kneeL=86, sh=42, el=95, sa=58, curl=2, abd=16)
CLUTCH = pose(lean=10, head=6, hipR=40, kneeR=66, hipL=22, kneeL=44, sh=48, el=110, sa=26, curl=30, abd=10)
KICK = pose(lean=4, head=-18, hip=8, knee=18, ankle=-35, sh=30, el=40, sa=96, curl=12, abd=8)
TREAD = pose(lean=6, head=-12, hip=42, knee=66, abd=20, sh=42, el=52, sa=48, curl=14)
OPEN = pose(lean=-3, head=-6, hip=26, knee=46, abd=16, sh=46, el=38, sa=56, curl=0)
CALM = pose(lean=2, head=-4, hip=30, knee=50, abd=18, sh=36, el=40, sa=50, curl=10)
CHEER = pose(lean=-6, head=-14, hip=30, knee=50, abd=18, sh=34, el=22, sa=142, curl=56)

POSES = curve([(0, AIR), (.55, AIR), (1.05, PIN), (1.75, SINK), (2.55, SINK), (2.95, GASP), (3.5, GASP), (4.2, CLUTCH), (5.6, SINK),
               (6.6, CLUTCH), (7.5, KICK), (8.4, KICK), (9.3, TREAD), (10.8, TREAD), (11.9, OPEN), (14.0, OPEN), (14.9, TREAD),
               (17.0, TREAD), (18.2, CALM), (19.8, CALM), (20.7, CHEER), (21.8, CHEER), (22.8, CALM), (24.5, CALM)])
# where he is (the middle of his hips; feet .83 below, head .8 above)
ROOT = curve([(0, V(0, 0, 3.66)), (.4, V(0, 0, 3.56)), (.75, V(0, 0, 3.22)), (1.02, V(0, 0, 2.62)), (1.3, V(0, 0, 1.62)), (1.75, V(0, 0, .86)),
              (2.6, V(0, 0, .80)), (3.0, V(0, 0, .86)), (4.5, V(.03, 0, .78)), (6.0, V(.02, 0, .76)), (7.2, V(0, 0, .80)), (7.9, V(0, 0, 1.10)),
              (8.5, V(0, 0, 1.72)), (9.2, V(0, 0, 1.50)), (10.5, V(0, 0, 1.56)), (14.5, V(0, 0, 1.50)), (17.0, V(0, 0, 1.54)),
              (19.5, V(0, 0, 1.53)), (20.7, V(0, 0, 1.78)), (22.5, V(0, 0, 1.56)), (24.5, V(0, 0, 1.54))])
YAW = line([(0, 24), (1.2, 8), (3.0, -14), (5.2, 18), (7.5, 0), (8.6, -12), (11.0, -12), (12.0, 0), (14.4, 0), (16, 20), (18.5, -8), (20.5, 6), (24.5, -10)])
EFFORT = line([(0, 0), (1.8, .3), (2.9, 1.0), (4.0, .6), (7.2, .8), (8.0, 1.4), (9.2, 1.0), (11.5, .5), (14.6, 1.0), (16.8, .8), (18.5, .35), (20.5, .45), (24.5, .35)])
BEAT = line([(0, .5), (8.6, .5)])           # filled by rate() below


def rate_phase(keys):
    """Phase (radians) of something whose speed changes: keys are (time, Hz)."""
    f = line(keys); t = np.arange(0, END + .1, 1 / 240); p = np.cumsum([f(x) for x in t]) / 240 * 2 * math.pi
    return lambda x: float(np.interp(x, t, p))


KICKS = rate_phase([(0, 1.0), (8, 1.9), (10, 1.2), (14.5, 1.5), (18, .7), (24.5, .7)])
HEART = rate_phase([(0, 1.2), (8.4, 1.5), (9.4, 2.6), (13, 2.4), (17, 2.0), (19.5, 1.4), (24.5, 1.3)])
BREATH = rate_phase([(0, .25), (3.6, 1.1), (5, .5), (8.4, 1.3), (11, 1.2), (14.5, 1.0), (17, .75), (19, .30), (24.5, .28)])
BREADTH = line([(0, .25), (2.7, .3), (3.0, 1.6), (3.7, 1.0), (5.4, .35), (8.4, .5), (9, 1.25), (15, 1.1), (17.5, .85), (19.5, .5), (24.5, .5)])


def frame_of(B, t, a, root, yaw, effort, kick, shake=0.):
    a = a.copy(); I = {n: i for i, n in enumerate(NAMES)}
    for S, off in (("R", 0.), ("L", math.pi)):
        w = math.sin(kick + off); w2 = math.cos(kick + off)
        for name, k in (("hip", 20 * w), ("knee", 24 * w2), ("sh", 14 * w2), ("sa", 10 * w), ("el", 14 * w)):
            a[I[name + S]] += k * effort
    a[I["chest_yaw"]] += 6 * math.sin(kick * .5) * effort; a[I["head"]] += shake * math.sin(t * 61)
    F = B.fk(dict(zip(NAMES, a)))
    F = M.turned(F, M.rz(yaw), np.zeros(3))
    return {"fk": F, "root": root + V(0, 0, .035 * math.sin(kick) * effort)}


def hero_frames(B):
    out = []
    for i in range(int(END * FPS)):
        t = i / FPS
        out.append(frame_of(B, t, POSES(t), ROOT(t), YAW(t), EFFORT(t), KICKS(t), shake=1.6 * smooth(8.8, 9.6, t) * (1 - smooth(16.5, 18, t))))
    return out


# ── materials ──────────────────────────────────────────────────────────────
def mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); return m


def n_(nt, kind, inputs={}, out=None, **props):
    nd = nt.nodes.new(kind)
    for k, v in props.items(): setattr(nd, k, v)
    for k, v in inputs.items():
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, nd.inputs[k])
        else: nd.inputs[k].default_value = v
    if out is not None: return nd.outputs[out]
    return next((o for o in nd.outputs if o.enabled), None)      # an output node has none


def m_(nt, op, a, b=0.): return n_(nt, "ShaderNodeMath", {0: a, 1: b}, operation=op)


def plain(name, color, rough=.6, glow=0.):
    m = mat(name); nt = m.node_tree
    p = n_(nt, "ShaderNodeBsdfPrincipled", {"Base Color": (*color, 1), "Roughness": rough, "Emission Color": (*color, 1), "Emission Strength": glow})
    n_(nt, "ShaderNodeOutputMaterial", {"Surface": p}); return m


def obj(name, verts, faces, m, smooth_=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.materials.append(m)
    if smooth_:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


class Specks:
    """Many small balls in one mesh: bubbles, spray, snow."""

    def __init__(self, name, n, m):
        t = (1 + 5 ** .5) / 2
        base = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
        base = [norm(np.array(p, float)) for p in base]
        tri0 = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
                (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        mid = {}; tri = []

        def half(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid: mid[k] = len(base); base.append(norm(base[a] + base[b]))
            return mid[k]
        for a, b, c in tri0:
            ab, bc, ca = half(a, b), half(b, c), half(c, a); tri += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        self.n, self.base = n, np.array(base); k = len(base)
        self.o = obj(name, np.zeros((k * n, 3)), [tuple(i * k + v for v in f) for i in range(n) for f in tri], m)
        self.o.visible_shadow = False

    def place(self, pos, rad):
        k = len(self.base); v = np.zeros((self.n, k, 3), np.float32); v[:] = (0, 0, -60)
        c = min(len(pos), self.n)
        if c: v[:c] = pos[:c, None, :] + self.base[None] * rad[:c, None, None]
        self.o.data.vertices.foreach_set("co", v.ravel()); self.o.data.update()


def glassy(name, color, strength, see):
    m = mat(name); nt = m.node_tree
    rim = m_(nt, "POWER", n_(nt, "ShaderNodeLayerWeight", {"Blend": .5}, "Facing"), 2.)
    k = m_(nt, "MINIMUM", m_(nt, "ADD", rim, see), 1.)
    mix = n_(nt, "ShaderNodeMixShader", {0: k, 1: n_(nt, "ShaderNodeBsdfTransparent"), 2: n_(nt, "ShaderNodeEmission", {"Color": (*color, 1), "Strength": strength})})
    n_(nt, "ShaderNodeOutputMaterial", {"Surface": mix}); return m


def water_material(clock):
    """From above: dark glossy lake you can see into. From below: the bright,
    rippling underside."""
    m = mat("lake"); nt = m.node_tree; geo = nt.nodes.new("ShaderNodeNewGeometry")
    time = nt.nodes.new("ShaderNodeValue"); clock.append(time)
    p = n_(nt, "ShaderNodeVectorMath", {0: geo.outputs["Position"], 1: n_(nt, "ShaderNodeCombineXYZ", {2: m_(nt, "MULTIPLY", time.outputs[0], .5)})}, operation="ADD")
    bump = n_(nt, "ShaderNodeBump", {"Height": n_(nt, "ShaderNodeTexNoise", {"Vector": p, "Scale": 2.3, "Detail": 3.}), "Strength": .35, "Distance": .12})
    gloss = n_(nt, "ShaderNodeBsdfPrincipled", {"Base Color": (.002, .060, .110, 1), "Roughness": .06, "IOR": 1.33, "Normal": bump})
    fres = n_(nt, "ShaderNodeFresnel", {"IOR": 1.33, "Normal": bump})
    above = n_(nt, "ShaderNodeMixShader", {0: m_(nt, "MINIMUM", 1., m_(nt, "ADD", .50, fres)), 1: n_(nt, "ShaderNodeBsdfTransparent", {"Color": (.45, .85, .95, 1)}), 2: gloss})
    cells = n_(nt, "ShaderNodeTexVoronoi", {"Vector": p, "Scale": 1.7}, "Distance", feature="DISTANCE_TO_EDGE")
    net = m_(nt, "POWER", m_(nt, "MAXIMUM", m_(nt, "SUBTRACT", 1., m_(nt, "MULTIPLY", cells, 2.6)), 0.), 3.)
    col = n_(nt, "ShaderNodeMix", {0: net, 6: (.008, .20, .36, 1), 7: (.45, .95, 1.0, 1)}, 2, data_type="RGBA")
    below = n_(nt, "ShaderNodeMixShader", {0: .42, 1: n_(nt, "ShaderNodeBsdfTransparent"), 2: n_(nt, "ShaderNodeEmission", {"Color": col, "Strength": 1.0})})
    mix = n_(nt, "ShaderNodeMixShader", {0: geo.outputs["Backfacing"], 1: above, 2: below})
    n_(nt, "ShaderNodeOutputMaterial", {"Surface": mix}); return m


def world(under):
    """Winter morning sky; under the surface, blue water."""
    w = bpy.data.worlds.new("w"); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    d = n_(nt, "ShaderNodeTexCoord", out="Generated")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(d, sep.inputs[0]); z = sep.outputs[2]
    k = n_(nt, "ShaderNodeMapRange", {"Value": z, "From Min": -1, "From Max": 1})

    def ramp(stops):
        r = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(k, r.inputs[0]); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for el, (p, c) in zip(e, stops): el.position = p; el.color = (*c, 1)
        return r.outputs[0]
    sky = ramp([(.0, (.20, .30, .42)), (.49, (.55, .62, .72)), (.52, (1.0, .66, .42)), (.58, (.55, .62, .82)), (.70, (.16, .40, .80)), (1.0, (.025, .14, .52))])
    sea = ramp([(.0, (.0005, .006, .022)), (.30, (.001, .025, .075)), (.50, (.002, .085, .200)), (.72, (.006, .22, .36)), (1.0, (.10, .55, .65))])
    u = nt.nodes.new("ShaderNodeValue"); under.append(u)
    col = n_(nt, "ShaderNodeMix", {0: u.outputs[0], 6: sky, 7: sea}, 2, data_type="RGBA")
    n_(nt, "ShaderNodeOutputWorld", {"Surface": n_(nt, "ShaderNodeBackground", {"Color": col, "Strength": 1.0})}); return w


# ── the lake ───────────────────────────────────────────────────────────────
class Lake:
    HOLE = 4.2

    def __init__(self, clock):
        rng = np.random.default_rng(3)
        R = np.concatenate([np.linspace(.0, self.HOLE + .3, 60), np.linspace(self.HOLE + .8, 40, 12)]); A = 96
        self.xy = np.array([(r * math.cos(2 * math.pi * j / A), r * math.sin(2 * math.pi * j / A)) for r in R for j in range(A)])
        faces = [(i * A + j, (i + 1) * A + j, (i + 1) * A + (j + 1) % A, i * A + (j + 1) % A) for i in range(len(R) - 1) for j in range(A)]
        self.water = obj("lake", np.c_[self.xy, np.full(len(self.xy), WATER)], faces, water_material(clock)); self.water.visible_shadow = False
        snow = plain("snow", (.80, .86, .93), .55); ice = plain("ice", (.45, .75, .85), .18)
        # the frozen shelf with the hole cut in it
        A = 90; edge = [self.HOLE + .35 * math.sin(3 * 2 * math.pi * j / A) * .5 + rng.uniform(-.14, .14) for j in range(A)]
        ring = lambda r_of, z: [(r_of(j) * math.cos(2 * math.pi * j / A), r_of(j) * math.sin(2 * math.pi * j / A), z) for j in range(A)]
        verts = ring(lambda j: edge[j], WATER - .12) + ring(lambda j: edge[j], WATER + .16) + ring(lambda j: edge[j] + .5, WATER + .19) + ring(lambda j: 70, WATER + .19)
        for k, m in ((0, ice), (1, snow), (2, snow)):
            obj("shelf%d" % k, verts, [(k * A + j, k * A + (j + 1) % A, (k + 1) * A + (j + 1) % A, (k + 1) * A + j) for j in range(A)], m, False)
        for i in range(16):                               # loose floes
            a = rng.uniform(0, 6.28); r = rng.uniform(2.4, self.HOLE - .5); c = V(r * math.cos(a), r * math.sin(a), WATER + .03); s = rng.uniform(.14, .34)
            if c[1] < -1.5 and abs(c[0]) < 1.5: continue
            pts = [c + V(s * rng.uniform(.6, 1.3) * math.cos(q), s * rng.uniform(.6, 1.3) * math.sin(q), 0) for q in np.linspace(0, 6.28, 8)[:-1]]
            v = [p - V(0, 0, .07) for p in pts] + [p + V(0, 0, .06) for p in pts]
            obj("floe", v, [tuple(range(6, -1, -1)), tuple(range(7, 14))] + [(j, (j + 1) % 7, 7 + (j + 1) % 7, 7 + j) for j in range(7)], ice, False)
        hill = plain("hill", (.62, .72, .86), .8); pine = plain("pine", (.012, .070, .065), .8); trunk = plain("trunk", (.06, .03, .02), .9)

        def cone(x, y, z, r, h, m, n=12):
            v = [(x + r * math.cos(2 * math.pi * j / n), y + r * math.sin(2 * math.pi * j / n), z) for j in range(n)] + [(x, y, z + h)]
            obj("cone", v, [(j, (j + 1) % n, n) for j in range(n)], m, False)
        for i in range(26):
            a = i / 26 * 6.283 + rng.uniform(-.1, .1); cone(46 * math.cos(a), 46 * math.sin(a), WATER, rng.uniform(7, 12), rng.uniform(3, 8), hill, 9)
        for i in range(150):
            a = rng.uniform(0, 6.283); r = rng.uniform(16, 34); x, y, h = r * math.cos(a), r * math.sin(a), rng.uniform(1.6, 3.6)
            cone(x, y, WATER + .2, .08, .5, trunk, 6)
            for k in range(3): cone(x, y, WATER + .5 + k * h * .22, h * (.30 - .07 * k), h * .45, pine, 9)
        # weed and rocks far below, so there is a sense of depth
        rock = plain("rock", (.004, .030, .045), .9)
        for i in range(60):
            a = rng.uniform(0, 6.283); r = rng.uniform(1.5, 12); cone(r * math.cos(a), r * math.sin(a), -5.5, rng.uniform(.4, 1.2), rng.uniform(.2, .8), rock, 9)

    def move(self, t):
        x, y = self.xy[:, 0], self.xy[:, 1]; r = np.hypot(x, y)
        z = .012 * np.sin(x * 2.1 + t * 2.3) + .010 * np.sin(y * 2.7 - t * 1.9) + .007 * np.sin((x + y) * 4.3 + t * 3.4)
        for at, amp in ((1.08, .34), (8.35, .14), (20.0, .08), (21.0, .14)):    # splash rings
            a = t - at
            if a > 0: z += amp * np.exp(-a * 1.3) * np.exp(-((r - .35 - a * 2.0) / .45) ** 2) * np.cos((r - a * 2.0) * 8)
        z += .020 * np.exp(-(r / .8) ** 2) * np.sin(r * 14 - t * 9) * (t > 8.4)
        z *= np.clip((self.HOLE - r) / .8, 0, 1)
        self.water.data.vertices.foreach_set("co", np.c_[self.xy, WATER + z].astype(np.float32).ravel()); self.water.data.update()


# ── bubbles and spray ──────────────────────────────────────────────────────
def particles(frames):
    """(birth, x, y, z, vx, vy, vz, size, life, spray?)"""
    rng = np.random.default_rng(5); B = []

    def add(t, p, n, speed, size, spread, life, up=0., air=0):
        for _ in range(n):
            d = norm(rng.normal(size=3))
            if air: d[2] = abs(d[2]) * 1.6
            B.append((t + rng.uniform(0, .10), *(p + rng.normal(size=3) * spread), *(d * speed * rng.uniform(.3, 1) + V(0, 0, up)), size * rng.uniform(.4, 1.5), life * rng.uniform(.5, 1.3), air))
    head = lambda t: frames[min(len(frames) - 1, int(t * FPS))]["fk"]["head"][1] + frames[min(len(frames) - 1, int(t * FPS))]["root"]
    mouth = lambda t: head(t) + M.rz(YAW(t)) @ V(0, -.13, .02)
    add(1.05, V(0, 0, WATER), 260, 2.6, .028, .18, .9, 2.2, 1)          # the splash above
    add(1.10, V(0, 0, WATER - .25), 420, 1.7, .030, .25, 2.2)           # and the air dragged under
    for t in np.arange(1.15, 2.2, 1 / 30):
        f = frames[int(t * FPS)]; add(t, f["fk"]["spine02"][1] + f["root"], 6, .5, .022, .22, 1.4)
    add(2.95, mouth(2.95), 55, 1.0, .020, .03, 1.8, .2)                 # the gasp
    for t in np.arange(3.3, 7.9, .11): add(t, mouth(t), 3, .25, .016, .015, 1.6)
    add(8.35, V(0, 0, WATER), 90, 1.4, .022, .2, .7, 1.2, 1)
    for t in np.arange(9.0, 19.0, .07):
        p = V(rng.uniform(-.6, .6), rng.uniform(-.5, .5), rng.uniform(.5, 1.2)); add(t, p, 1, .1, .012, .05, 1.8)
    for at, x, y in ((21.0, 1.9, 1.4),):
        add(at, V(x, y, WATER), 160, 2.2, .030, .15, .9, 1.8, 1)
    return np.array(B)


def particles_at(B, t, air):
    age = t - B[:, 0]; on = (age > 0) & (age < B[:, 8]) & (B[:, 9] == air); b = B[on]; a = age[on][:, None]
    if air:
        p = b[:, 1:4] + b[:, 4:7] * a; p[:, 2] -= 4.9 * a[:, 0] ** 2; keep = p[:, 2] > WATER - .05
    else:
        p = b[:, 1:4] + b[:, 4:7] * ((1 - np.exp(-2.8 * a)) / 2.8); p[:, 2] += (.30 + b[:, 7] * 9) * a[:, 0] ** 1.2
        p[:, 0] += .03 * np.sin(a[:, 0] * 12 + b[:, 0] * 40); keep = p[:, 2] < WATER - .02
    fade = np.clip((b[:, 8] - a[:, 0]) / .3, 0, 1)
    return p[keep], (b[:, 7] * fade)[keep]


# ── the camera: one take ───────────────────────────────────────────────────
def camera_path():
    #    t      where the camera is        what it looks at          lens
    keys = [(0.0, V(.75, -4.3, 2.55), V(0, 0, 3.52), 36), (.5, V(.75, -4.3, 2.55), V(0, 0, 3.42), 36),
            (1.05, V(.65, -4.0, 2.60), V(0, 0, 2.55), 36), (1.45, V(.55, -3.4, 1.70), V(0, 0, 1.75), 35),
            (2.0, V(.45, -3.3, 1.35), V(0, 0, 1.38), 36), (2.9, V(-.45, -2.55, 1.50), V(0, 0, 1.42), 38),
            (4.6, V(-.65, -2.30, 1.55), V(0, 0, 1.38), 40), (5.4, V(.85, -2.05, 1.30), V(0, 0, 1.40), 40),
            (7.0, V(.70, -2.00, 1.10), V(0, 0, 1.42), 40), (8.0, V(.55, -2.80, 1.45), V(0, 0, 1.60), 36),
            (8.9, V(-.30, -2.30, 1.72), V(0, 0, 1.82), 44), (10.0, V(-.50, -1.62, 1.66), V(0, -.02, 1.87), 46),
            (11.1, V(-.35, -2.30, 1.55), V(0, 0, 1.72), 40), (12.2, V(-.20, -2.85, 1.52), V(0, -.05, 1.66), 39),
            (13.9, V(.55, -2.65, 1.50), V(0, -.05, 1.68), 40), (15.2, V(1.55, -2.85, 1.55), V(0, 0, 1.62), 36),
            (16.8, V(1.00, -2.75, 1.65), V(0, 0, 1.70), 40), (18.3, V(-.55, -2.45, 1.75), V(0, 0, 1.85), 42),
            (19.4, V(-.55, -2.80, 1.90), V(0, 0, 2.00), 38), (20.3, V(-.30, -4.20, 3.05), V(0, 0, 2.35), 32),
            (21.8, V(.60, -6.20, 4.20), V(0, .4, 2.30), 30), (24.5, V(1.6, -8.6, 6.0), V(0, .8, 2.20), 30)]
    pos = curve([(k[0], k[1]) for k in keys]); aim = curve([(k[0], k[2]) for k in keys]); lens = line([(k[0], k[3]) for k in keys])

    def at(t):
        p, a = pos(t).copy(), aim(t).copy()
        for when, k in ((1.08, .09), (2.95, .05)):
            d = t - when
            if 0 <= d < .5: p += V(math.sin(d * 70), 0, math.sin(d * 91)) * k * (1 - d / .5) ** 2
        p += V(math.sin(t * 1.9), 0, math.sin(t * 2.5 + 1)) * .012
        return p, a, lens(t)
    return at


# ── the x-ray: heart, lungs, airway, blood vessels ─────────────────────────
class Inside:
    def __init__(self, D, frames):
        sc = bpy.context.scene
        parts, _ = organs.build(D, "heart")
        heart = organs._part("my_heart", CORAL, 1.5, True); self.heart_p = PULSE_VALUES[-1]
        lungs = organs._part("my_lungs", srgb("#8FC9D6"), .62, True); self.lung_p = PULSE_VALUES[-1]
        air = organs._part("my_air", AMBER, .9, True); self.air_p = PULSE_VALUES[-1]
        self.hearts, self.lungs = [], []
        for bone, obs in parts.items():
            e = self.follow(D, frames, bone)
            for o in obs:
                o.parent = e; kind = o.name.split(".")[0]
                new = {"heart": heart, "lung": lungs, "windpipe": air, "bronchus": air}.get(kind)
                if kind in ("liver", "stomach", "kidney", "ureter", "smallgut", "colon"): o.hide_render = True
                if new: o.data.materials.clear(); o.data.materials.append(new)
                if kind == "heart": self.hearts.append(o)
                if kind == "lung": self.lungs.append(o)
        # blood down both arms to the fingertips; `reach` is how far out it still flows
        m = mat("flow"); nt = m.node_tree
        far = n_(nt, "ShaderNodeAttribute", out="Fac", attribute_name="far")
        self.reach = nt.nodes.new("ShaderNodeValue"); self.x = nt.nodes.new("ShaderNodeValue")
        live = m_(nt, "MINIMUM", 1., m_(nt, "MAXIMUM", 0., m_(nt, "MULTIPLY", m_(nt, "SUBTRACT", self.reach.outputs[0], far), 8.)))
        beat = m_(nt, "POWER", m_(nt, "MAXIMUM", 0., m_(nt, "SINE", m_(nt, "ADD", m_(nt, "MULTIPLY", far, 26.), 0.))), 4.)
        self.flow_t = nt.nodes.new("ShaderNodeValue")
        beat = m_(nt, "POWER", m_(nt, "MAXIMUM", 0., m_(nt, "SINE", m_(nt, "SUBTRACT", m_(nt, "MULTIPLY", far, 24.), self.flow_t.outputs[0]))), 4.)
        col = n_(nt, "ShaderNodeMix", {0: live, 6: (.22, .46, .70, 1), 7: (1.0, .16, .07, 1)}, 2, data_type="RGBA")
        power = m_(nt, "ADD", .45, m_(nt, "MULTIPLY", live, m_(nt, "ADD", 2.2, m_(nt, "MULTIPLY", beat, 3.0))))
        em = n_(nt, "ShaderNodeEmission", {"Color": col, "Strength": power})
        n_(nt, "ShaderNodeOutputMaterial", {"Surface": n_(nt, "ShaderNodeMixShader", {0: self.x.outputs[0], 1: n_(nt, "ShaderNodeBsdfTransparent"), 2: em})})
        head = lambda b: np.array(D["bones"][b]["head"]); tail = lambda b: np.array(D["bones"][b]["tail"])
        for S, s in (("L", 1), ("R", -1)):
            stops = [V(s * .02, -.045, .45), head("upperarm01." + S), head("lowerarm01." + S), head("wrist." + S), tail("finger3-3." + S)]
            bones = ["spine02", "upperarm01." + S, "lowerarm01." + S, "wrist." + S]
            total = sum(np.linalg.norm(b - a) for a, b in zip(stops, stops[1:])); done = 0.
            for i, (a, b, bone) in enumerate(zip(stops, stops[1:], bones)):
                L = np.linalg.norm(b - a); e = self.follow(D, frames, bone)
                strands = [(0., 0., .0085)] if i < 3 else [(0., 0., .006)]
                if i == 3:          # into the fingers
                    for f in (2, 4, 5): obj_ = tail("finger%d-3.%s" % (f, S)); self.vessel([a, (a + obj_) / 2, obj_], .0040, done / total, (done + L) / total, m, e)
                self.vessel([a, (a + b) / 2 + V(0, -.006, 0), b], strands[0][2], done / total, (done + L) / total, m, e); done += L
        for o in sc.collection.objects:
            if o.name.startswith("skull") or o.name.startswith("brain") or o.name.startswith("cerebellum") or o.name.startswith("stem"): o.hide_render = True

    def vessel(self, pts, r, d0, d1, m, parent):
        pts = np.array(pts); n = 14; S = 8
        line_ = [pts[0] * (1 - u) ** 2 + 2 * u * (1 - u) * pts[1] + u * u * pts[2] for u in np.linspace(0, 1, n)]
        verts, far = [], []
        for i, p in enumerate(line_):
            d = norm(line_[min(i + 1, n - 1)] - line_[max(i - 1, 0)]); a = norm(np.cross(d, V(0, 0, 1) if abs(d[2]) < .9 else V(1, 0, 0))); b = np.cross(d, a)
            for k in range(S):
                q = 2 * math.pi * k / S; verts.append(p + (a * math.cos(q) + b * math.sin(q)) * r); far.append(d0 + (d1 - d0) * i / (n - 1))
        o = obj("flowv", verts, [(i * S + k, i * S + (k + 1) % S, (i + 1) * S + (k + 1) % S, (i + 1) * S + k) for i in range(n - 1) for k in range(S)], m)
        at = o.data.attributes.new("far", "FLOAT", "POINT"); at.data.foreach_set("value", np.array(far, np.float32)); o.parent = parent

    def follow(self, D, frames, bone):
        e = bpy.data.objects.new("in_" + bone, None); bpy.context.scene.collection.objects.link(e); e.rotation_mode = "QUATERNION"
        h = np.array(D["bones"][bone]["head"]); prev = None
        for i, fr in enumerate(frames):
            R, p = fr["fk"][bone]; q = Matrix(R.tolist()).to_quaternion()
            if prev and prev.dot(q) < 0: q = -q
            prev = q; e.location = p + fr["root"] - R @ h; e.rotation_quaternion = q; e.keyframe_insert("location", frame=i); e.keyframe_insert("rotation_quaternion", frame=i)
        return e

    def set(self, t, x):
        hb = max(0., math.sin(HEART(t))) ** 3
        br = math.sin(BREATH(t)) * BREADTH(t)
        for o in self.hearts:
            c = V(.014, -.052, .420); k = 1.28 + .16 * hb; o.scale = (k,) * 3; o.location = -c * (k - 1)
        for o in self.lungs:
            c = V(0, -.018, .425); k = 1.0 + .10 * br; o.scale = (k, k, 1 + .06 * br); o.location = (-c[0] * (k - 1), -c[1] * (k - 1), -c[2] * .06 * br)
        self.heart_p.default_value = x * (.35 + .65 * hb) * (.4 + .6 * smooth(8.5, 9.4, t))
        self.lung_p.default_value = x * max(smooth(2.8, 3.1, t) * (1 - smooth(3.8, 4.6, t)), .5 * smooth(5.2, 5.8, t) * (1 - smooth(7.8, 8.5, t)))
        self.air_p.default_value = x * smooth(5.2, 5.8, t) * (1 - smooth(8.0, 8.6, t))
        self.reach.outputs[0].default_value = 1.12 - .86 * smooth(11.5, 14.0, t)
        self.x.outputs[0].default_value = x; self.flow_t.outputs[0].default_value = HEART(t) * 1.2


XRAY = line([(2.55, 0), (3.15, 1), (18.2, 1), (19.2, 0)])


# ── other people ───────────────────────────────────────────────────────────
def crowd(D, B):
    """Plungers in the water and friends on the ice, for the last part."""
    n = int(END * FPS); groups = []
    def person(look, at, yaw, keys, root_z=None, rival=True, phase=0.):
        poses = curve(keys); frames = []
        for i in range(n):
            t = i / FPS
            if t < 18.0 and i: frames.append(frames[0]); continue
            z = root_z(t) if root_z else at[2]
            frames.append(frame_of(B, t, poses(t), V(at[0], at[1], z), yaw + 4 * math.sin(t * 2 + phase), .35 if at[2] < 2 else 0., t * 5 + phase))
        before = set(bpy.data.objects); scene.figure(bpy.context.scene, D, frames, look, rival=rival, fps=FPS)
        groups.append([o for o in set(bpy.data.objects) - before])
    wave = lambda p: [(18, CALM), (19.6 + p, CALM), (20.3 + p, CHEER), (21.2 + p, CHEER), (21.9 + p, CALM), (22.6 + p, CHEER), (24.5, CHEER)]
    person("swimmer", V(-1.9, 1.3, 1.52), 18, wave(.1), phase=1.3)
    person("swimmer", V(1.35, 2.5, 1.55), -20, wave(.5), phase=3.1)
    jump = curve([(18, V(0, 0, 3.02)), (20.2, V(0, 0, 3.02)), (20.55, V(0, 0, 3.55)), (21.0, V(0, 0, 2.45)), (21.5, V(0, 0, 1.0)), (22.6, V(0, 0, 1.55)), (24.5, V(0, 0, 1.55))])
    person("swimmer", V(1.9, 1.4, 2.0), -38, [(18, pose()), (20.1, pose(hip=40, knee=70, lean=20)), (20.55, AIR), (21.0, PIN), (22.4, CHEER), (24.5, CHEER)], root_z=lambda t: jump(t)[2], phase=.4)
    stand = [(18, pose(sa=10)), (19.8, pose(sa=10)), (20.4, pose(sh=30, sa=130, el=40, curl=50)), (21.3, pose(sh=50, sa=40, el=80, curl=50)), (22.2, pose(sh=30, sa=135, el=30, curl=50)), (24.5, pose(sh=30, sa=120, el=50, curl=50))]
    for i, (x, y, yaw) in enumerate(((-4.6, 2.4, 55), (-2.9, 4.5, 25), (.3, 5.3, -3), (3.3, 4.1, -38), (4.9, 1.6, -70))):
        person("winter", V(x, y, WATER + .19 + .83), yaw, stand, rival=bool(i % 2), phase=i)
    return groups


class Film:
    def __init__(self, width, samples):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene; XRAY_VALUES.clear(); PULSE_VALUES.clear()
        D = json.load(gzip.open(os.path.join(STORY, "assets/mannequin.json.gz"))); B = M.Body(D["bones"], D["sole"])
        frames = hero_frames(B); self.frames = frames
        scene.figure(sc, D, frames, "swimmer", fps=FPS)
        self.inside = Inside(D, frames)
        self.hero_xray = list(XRAY_VALUES)              # only he turns see-through
        self.others = crowd(D, B)
        self.clock, self.under = [], []
        self.lake = Lake(self.clock)
        sc.world = world(self.under)
        self.B = particles(frames)
        self.bubbles = Specks("bubbles", 1100, glassy("bubble", (.65, .95, 1.0), 1.15, .08))
        self.spray = Specks("spray", 420, plain("spray", (.85, .95, 1.0), .2, .5))
        rng = np.random.default_rng(2)
        self.flakes = rng.uniform((-9, -9, WATER), (9, 9, 9), (500, 3)); self.snow = Specks("snow", 500, plain("flake", (.95, .97, 1.0), .5, .7))
        self.mud = rng.uniform((-4, -4, -1.5), (4, 4, WATER - .15), (700, 3)); self.motes = Specks("motes", 700, glassy("mote", (.25, .70, .80), .7, .3))
        self.sun = []
        for d, energy, color, angle in ((V(-.5, -.55, .62), 3.6, (1.0, .84, .66), .06), (V(.8, -.2, .35), 1.4, (.45, .70, 1.0), .5), (V(.1, .8, .5), 2.2, (.55, .90, 1.0), .2)):
            l = bpy.data.lights.new("sun", "SUN"); l.energy = energy; l.color = color; l.angle = angle
            o = bpy.data.objects.new("sun", l); o.rotation_euler = Vector(d).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(o); self.sun.append((l, energy))
        cam = bpy.data.cameras.new("cam"); self.cam = bpy.data.objects.new("cam", cam); sc.collection.objects.link(self.cam); sc.camera = self.cam
        cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36; self.path = camera_path()
        r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = width, width * 16 // 9; r.fps = FPS
        c = sc.cycles; c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
        c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transmission_bounces = 0; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 3; c.caustics_reflective = c.caustics_refractive = False
        sc.view_settings.view_transform = "Khronos PBR Neutral"; r.image_settings.file_format = "PNG"; r.use_persistent_data = True

    def shot(self, f, path):
        sc = bpy.context.scene; t = f / FPS; sc.frame_set(f)
        x = XRAY(t)
        for v in self.hero_xray: v.default_value = x
        self.inside.set(t, x)
        for g in self.others:
            for o in g: o.hide_render = t < 19.0
        pos, aim, lens = self.path(t); under = pos[2] < WATER + .03
        self.under[0].outputs[0].default_value = float(under)
        for c in self.clock: c.outputs[0].default_value = t
        self.lake.move(t)
        for (l, e), k in zip(self.sun, (.75, 1.0, 1.1) if under else (1, 1, 1)): l.energy = e * k
        self.bubbles.place(*particles_at(self.B, t, 0)); self.spray.place(*particles_at(self.B, t, 1))
        fl = self.flakes.copy(); fl[:, 2] = WATER + (fl[:, 2] - WATER - .45 * t) % 7; fl[:, 0] += .15 * np.sin(t + fl[:, 1])
        near = np.linalg.norm(fl - pos, axis=1) > 1.0
        self.snow.place(fl[near] if not under else fl[:0], np.full(int(near.sum()), .012))
        md = self.mud.copy(); md[:, 2] += .02 * t; near = np.linalg.norm(md - pos, axis=1) > .7
        self.motes.place(md[near] if under else md[:0], np.full(int(near.sum()), .006))
        self.cam.location = Vector(pos); self.cam.rotation_euler = Vector(aim - pos).to_track_quat("-Z", "Y").to_euler(); self.cam.data.lens = lens
        sc.render.filepath = path; bpy.ops.render.render(write_still=True)
        finish(path, t, pos, aim, lens, under)


def wrap(draw, words, font, width):
    out = [""]
    for w in words.split():
        s = (out[-1] + " " + w).strip()
        if draw.textlength(s, font=font) > width and out[-1]: out.append(w)
        else: out[-1] = s
    return out


def finish(path, t, pos, aim, lens, under):
    """Light shafts, bloom, colour, the cold flash, and the words."""
    img = Image.open(path).convert("RGB"); W, H = img.size; w, h = W // 4, H // 4
    a = np.asarray(img, np.float32) / 255
    if under:
        fwd = norm(aim - pos); right = norm(np.cross(fwd, V(0, 0, 1))); up = np.cross(right, fwd)
        X, Y = np.meshgrid(((np.arange(w) + .5) / w * 2 - 1) * 18 * 9 / 16 / lens, (1 - (np.arange(h) + .5) / h * 2) * 18 / lens)
        d = fwd + X[..., None] * right + Y[..., None] * up; d /= np.linalg.norm(d, axis=-1, keepdims=True)
        sun = norm(V(-.25, .2, .95)); b1 = norm(np.cross(sun, V(0, 1, 0))); b2 = np.cross(sun, b1); phi = np.arctan2(d @ b2, d @ b1)
        beam = sum(k * np.sin(phi * q + t * s + q) for q, s, k in ((11, 1.3, .5), (19, -.9, .3), (31, 1.8, .2)))
        beam = np.clip(beam + .2, 0, 1) ** 2.2 * np.clip(d[..., 2] + .65, 0, 1) * np.clip(1.25 - (d @ sun), 0, 1)
        rays = Image.fromarray((np.clip(beam, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(w / 100)).resize((W, H), Image.BICUBIC)
        a = 1 - (1 - a) * (1 - (np.asarray(rays, np.float32) / 255)[..., None] * np.array((.07, .30, .34), np.float32))
    small = Image.fromarray((np.clip((a - .70) / .30, 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR).filter(ImageFilter.GaussianBlur(w / 50)).resize((W, H), Image.BICUBIC)
    a = 1 - (1 - a) * (1 - np.asarray(small, np.float32) / 255 * .5)
    grey = (a @ np.array((.25, .65, .10), np.float32))[..., None]; a = grey + (a - grey) * 1.12
    a = np.clip(a, 0, 1); a = a + .12 * (a * a * (3 - 2 * a) - a)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); edge = ((xx / W - .5) ** 2 * 1.6 + (yy / H - .5) ** 2) * 2.2
    a *= (1 - .22 * np.clip(edge - .15, 0, 1))[..., None]
    cold = smooth(1.08, 1.3, t) * (1 - smooth(2.2, 4.0, t))           # the shock: frost creeps in at the edges
    if cold > 0:
        k = (np.clip((edge - .25) * 1.5, 0, 1) * cold * .6)[..., None]; a = a * (1 - k) + np.array((.75, .92, 1.0), np.float32) * k
    img = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).convert("RGBA")
    text = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(text)
    for start, stop, words in LINES:
        if not start <= t < stop: continue
        plug = start > 22; size = int(W * (.072 if plug else .062)); font = ImageFont.truetype(FONT, size); rows = wrap(d, words, font, W * .84)
        pop = min(1., (t - start) / .12) if start > 0 else 1.
        for i, row in enumerate(rows):
            d.text((W / 2, H * .765 + i * size * 1.22 + (1 - pop) * H * .012), row, font=font, anchor="mm", fill=(*((255, 176, 31) if plug else (255, 255, 255)), int(255 * pop)),
                   stroke_width=max(2, W // 150), stroke_fill=(3, 16, 36, int(235 * pop)))
    Image.alpha_composite(img, text).convert("RGB").save(path, compress_level=2)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    film = Film(arg("--size", 1080), arg("--samples", 24)); total = int(round(END * FPS))
    if "--stills" in sys.argv:
        for s in sys.argv[sys.argv.index("--stills") + 1].split(","):
            film.shot(min(total - 1, int(float(s) * FPS)), os.path.join(out, "s%05.2f.png" % float(s)))
    else:
        if "--part" in sys.argv:
            i = sys.argv.index("--part"); todo = range(int(sys.argv[i + 1]), total, int(sys.argv[i + 2]))
        else:
            a, b = map(int, sys.argv[sys.argv.index("--frames") + 1].split("-")); todo = range(a, min(b, total))
        for f in todo:
            p = os.path.join(out, "%04d.png" % f)
            if not os.path.exists(p):
                film.shot(f, p + ".tmp.png"); os.replace(p + ".tmp.png", p)
