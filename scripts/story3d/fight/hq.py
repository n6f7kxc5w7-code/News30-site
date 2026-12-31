"""The finished look of the fight: same movement as fight.py, real bodies,
colour and water.

    python scripts/story3d/fight/hq.py out --stills 4,10,14.4     a few moments (s)
    python scripts/story3d/fight/hq.py out --frames 0-590         finished PNG frames
                                           [--size 1080] [--samples 24]
Frames that already exist are skipped, so a stopped render can go on.
"""
import math, os, sys
import numpy as np
import bpy
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import fight
from fight import V, UP, norm, smooth, curve, FPS, END, PLUG, SHARK_L, ORCA_L

SUN = norm(V(-.30, .22, .93))
FONT = os.path.join(os.path.dirname(__file__), "..", "..", "..", "api", "LiberationSans-Bold.ttf")


def arg(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


# ── colour of the skin, per point of the resting body ──────────────────────
def noise(x, y, z, seed=0):
    """Smooth value noise, -1..1."""
    p = np.stack([x, y, z], -1); i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f)

    def h(a, b, c):
        n = (a * 374761393 + b * 668265263 + c * 1442695041 + seed * 97531) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 32767.5 - 1
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * h(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz)
    return out


def step(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k)


def blend(c, to, k):
    return c + (np.array(to, float) - c) * np.clip(k, 0, 1)[:, None]


def shark_skin(x, s, z, a, part):
    """x, s, z in body lengths; a = angle round the body (sin < 0 is belly)."""
    n = len(s); sn = np.sin(a)
    back = np.tile((.055, .105, .150), (n, 1)); back = blend(back, (.115, .185, .235), step(-.2, .7, noise(x * 26, s * 18, z * 26)) * .8)
    edge = -.16 + .16 * noise(s * 14, a * 1.2, s * 0, 3) + .07 * noise(s * 55, a * 4, s * 0, 4)
    c = blend(back, (.78, .80, .78), step(.06, -.06, sn - edge) * (part == 0))
    gills = sum(np.exp(-((s - (.205 + .016 * i - .010 * np.abs(sn + .05))) / .0022) ** 2) for i in range(5))
    c = blend(c, (.015, .025, .035), gills * step(-.55, -.3, sn) * step(.45, .2, sn) * (part == 0))
    fin = part == 1
    c[fin] = back[fin]
    under = fin & (z < -.03) & (np.abs(x) > .08)                  # pale undersides of the pectorals, dark tips
    c = blend(c, (.62, .66, .66), under * step(.0, -.01, part * 0 + z + .06))
    c = blend(c, (.02, .03, .045), fin * step(.19, .25, np.abs(x)))
    c = c * (1 + .10 * noise(x * 90, s * 90, z * 90, 7))[:, None]
    return c


def orca_skin(x, s, z, a, part):
    n = len(s); sn, cs = np.sin(a), np.cos(a)
    c = np.tile((.006, .009, .016), (n, 1))
    body = part == 0
    wob = .006 * noise(s * 30, a * 3, s * 0, 2)
    # white chin and belly, with the lobe that runs up the flank behind the back fin
    belly = step(.012, -.012, sn - (-.52 - .10 * step(.10, .02, s) + .0) + wob * 6) * step(.70, .62, s) * step(.012, .03, s)
    lobe = step(1.12, .92, np.hypot((s - .665 - .25 * np.clip(sn + .35, 0, 1) * .12) / .085, (sn + .30) / .34)) * (np.abs(cs) > .25)
    chin = step(.09, .07, s) * step(.02, -.06, sn + .30)
    eye = step(1.10, .92, np.hypot((s - .135 - (sn - .28) * .03) / .040, (sn - .30) / .17)) * (np.abs(cs) > .35)
    c = blend(c, (.82, .84, .82), np.maximum.reduce([belly, lobe, chin, eye]) * body)
    saddle = step(1.2, .7, np.hypot((s - .575 - .02 * noise(a * 3, s * 9, s * 0, 5)) / .055, (sn - .78) / .30))
    c = blend(c, (.14, .17, .20), saddle * body * step(.02, .10, np.abs(cs) + .05))
    under = (part == 1) & (s > .86) & (np.sin(a) < 0)              # white under the tail flukes
    c = blend(c, (.55, .58, .58), under * 1.)
    return c * (1 + .08 * noise(x * 60, s * 60, z * 60, 9))[:, None]


# ── bodies ─────────────────────────────────────────────────────────────────
MOUTH, TOOTH, EYE = (.022, .006, .009), (.93, .91, .84), (.003, .003, .004)


class Body(fight.Animal):
    """The same swimmer as in fight.py, with a finer mesh and painted skin."""

    def __init__(self, name, L, secs, jaw, amp, freq, side_beat, skin, fins, teeth, eyes, shape):
        self.name, self.L, self.side_beat, self.amp, self.freq, self.jawspec = name, L, side_beat, amp, freq, jaw
        sa = np.array(secs, float); prof = curve([(r[0], r[1:]) for r in sa])
        NS, N = 220, 112
        ss = np.linspace(0, 1, NS) ** 1.12
        P, mask, col, faces = [], [], [], []
        part = lambda: None
        ang = 2 * math.pi * np.arange(N) / N
        for s in ss:
            w, h, zc = prof(s); w, h = max(w, .0015), max(h, .0015)
            cx, sx = np.cos(ang), np.sin(ang)
            x = w * np.sign(cx) * np.abs(cx) ** shape[0]
            z = zc + h * np.sign(sx) * np.abs(sx) ** shape[1]
            P.append(np.stack([x, np.full(N, s), z], 1))
        P = np.concatenate(P); A = np.tile(ang, NS)
        col = skin(P[:, 0], P[:, 1], P[:, 2], A, np.zeros(len(P)))
        mask = ((P[:, 1] < jaw[0]) & (P[:, 2] < jaw[1])).astype(float)
        for i in range(NS - 1):
            for j in range(N):
                a, b = i * N + j, i * N + (j + 1) % N
                faces.append((a, a + N, b + N, b))
        faces.append(tuple(range(N))); faces.append(tuple(reversed(range((NS - 1) * N, NS * N))))
        # where the two jaws part, the stretched skin is the inside of the mouth
        inner = [len({mask[v] for v in f}) > 1 and P[list(f), 1].mean() < jaw[0] * .84 for f in faces]   # not the throat
        verts, cols, masks, parts = [P], [col], [mask], len(P)

        def add(v, c, m, f):
            nonlocal parts
            verts.append(v); cols.append(c); masks.append(m); faces.extend(tuple(parts + i for i in q) for q in f); inner.extend([False] * len(f)); parts += len(v)

        for spec in fins:
            for side in ((1, -1) if spec.get("pair") else (1,)):
                v, a, f = fin(spec, side)
                add(v, skin(v[:, 0], v[:, 1], v[:, 2], a, np.ones(len(v))), np.zeros(len(v)), f)
        for base, height, radius, lower in teeth(prof):
            v, f = cone(base, V(0, 0, height if lower else -height), radius)
            add(v, np.tile(TOOTH, (len(v), 1)), np.full(len(v), float(lower)), f)
        for s, up, r in eyes:
            w, h, zc = prof(s)
            for side in (1, -1):
                a = math.asin(up); centre = V(side * w * abs(math.cos(a)) ** shape[0] * .985, s, zc + h * up)
                v, f = ball(centre, r)
                add(v, np.tile(EYE, (len(v), 1)), np.zeros(len(v)), f)
        P = np.concatenate(verts) * L; self.rest = P; self.jawmask = np.concatenate(masks); col = np.concatenate(cols)
        me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], faces)
        for p in me.polygons: p.use_smooth = True
        corner = np.ones((len(me.loops), 4), np.float32); k = 0
        for f, mouth in zip(faces, inner):
            corner[k:k + len(f), :3] = MOUTH if mouth else col[list(f)]; k += len(f)
        layer = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER"); layer.data.foreach_set("color", corner.ravel())
        self.me = me; self.ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(self.ob)


def fin(spec, side):
    """A curved, rounded fin between a leading and a trailing edge, thick at the
    root and thin at the tip. Points are (x, s, z) in body lengths."""
    le = curve([(i / (len(spec["le"]) - 1), p) for i, p in enumerate(spec["le"])]); te = curve([(i / (len(spec["te"]) - 1), p) for i, p in enumerate(spec["te"])])
    NT, NC = 40, 24; flip = V(side, 1, 1)
    L = np.array([le(t) * flip for t in np.linspace(0, 1, NT)]); T = np.array([te(t) * flip for t in np.linspace(0, 1, NT)])
    nrm = norm(np.cross(L[NT // 2] - L[0], T[0] - L[0]))
    if nrm @ spec.get("top", V(1, 0, 1)) * 1 < 0: nrm = -nrm
    V_, A, F = [], [], []
    for sheet, sgn in enumerate((1, -1)):
        for i in range(NT):
            t = i / (NT - 1); thick = spec["thick"] * (1 - t) ** .6 * .5 + .0006   # thin at the tip
            for j in range(NC):
                u = j / (NC - 1); p = L[i] * (1 - u) + T[i] * u
                prof = 2.6 * math.sqrt(u + 1e-9) * (1 - u)
                V_.append(p + nrm * sgn * thick * min(1., prof)); A.append(math.pi / 2 * sgn)
        base = sheet * NT * NC
        for i in range(NT - 1):
            for j in range(NC - 1):
                q = (base + i * NC + j, base + (i + 1) * NC + j, base + (i + 1) * NC + j + 1, base + i * NC + j + 1)
                F.append(q if (sgn * side) > 0 else q[::-1])
    return np.array(V_), np.array(A), F


def cone(base, tip, r, n=5):
    v = [base + V(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0) for i in range(n)] + [base + tip]
    return np.array(v), [(i, (i + 1) % n, n) for i in range(n)]


def ball(c, r, n=12, m=8):
    v = [c + V(r * math.sin(math.pi * i / m) * math.cos(2 * math.pi * j / n), r * math.sin(math.pi * i / m) * math.sin(2 * math.pi * j / n), r * math.cos(math.pi * i / m)) for i in range(m + 1) for j in range(n)]
    return np.array(v), [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(m) for j in range(n)]


def row_of_teeth(edge_s, line_z, height, radius, count):
    """Teeth along both sides of the mouth line, upper and lower."""
    def make(prof):
        out = []
        for lower in (0, 1):
            for i in range(count):
                k = i / (count - 1); s = .018 + (edge_s - .045) * k
                w, h, zc = prof(s); sn = max(-.95, min(.95, (line_z - zc) / h)); x = w * math.sqrt(1 - sn * sn) * .93
                for side in (1, -1):
                    big = 1 - .45 * k
                    out.append((V(side * x, s + lower * .004, line_z + (.0015 if not lower else -.0015)), height * big, radius * big, lower))
        return out
    return make


def F(x, s, z): return V(x, s, z)


def build():
    shark = Body(
        "shark", SHARK_L,
        [(0, .004, .004, .006), (.03, .031, .026, .004), (.10, .063, .058, 0), (.22, .087, .092, 0), (.36, .094, .104, 0),
         (.52, .076, .086, 0), (.68, .046, .050, .002), (.80, .022, .026, .008), (.86, .012, .018, .012), (1.0, .003, .006, .016)][:-1] + [(.90, .004, .008, .014), (1.0, .001, .002, .014)],
        (.17, -.014, .66), .085, 1.15, True, shark_skin,
        [dict(le=[F(0, .32, .085), F(0, .385, .17), F(0, .455, .228)], te=[F(0, .53, .085), F(0, .485, .14), F(0, .49, .222)], thick=.022, top=V(1, 0, 0)),
         dict(pair=True, le=[F(.065, .255, -.040), F(.165, .315, -.070), F(.265, .455, -.098)], te=[F(.060, .400, -.052), F(.140, .410, -.072), F(.245, .470, -.098)], thick=.022, top=V(0, 0, 1)),
         dict(le=[F(0, .85, .016), F(0, .915, .095), F(0, .995, .190)], te=[F(0, .905, .012), F(0, .945, .075), F(0, .985, .185)], thick=.016, top=V(1, 0, 0)),
         dict(le=[F(0, .85, .006), F(0, .895, -.045), F(0, .955, -.100)], te=[F(0, .910, .010), F(0, .925, -.035), F(0, .970, -.098)], thick=.014, top=V(1, 0, 0)),
         dict(le=[F(0, .69, .040), F(0, .725, .068), F(0, .765, .078)], te=[F(0, .755, .032), F(0, .750, .045), F(0, .770, .075)], thick=.008, top=V(1, 0, 0)),
         dict(pair=True, le=[F(.032, .590, -.058), F(.062, .630, -.080), F(.095, .690, -.098)], te=[F(.028, .665, -.050), F(.048, .670, -.070), F(.085, .700, -.097)], thick=.010, top=V(0, 0, 1))],
        row_of_teeth(.17, -.014, .027, .0064, 12), [(.062, .22, .0085)], (1.0, 1.0))
    orca = Body(
        "orca", ORCA_L,
        [(0, .012, .014, -.012), (.02, .040, .040, -.008), (.05, .064, .068, -.003), (.11, .087, .094, 0), (.25, .108, .120, 0), (.40, .110, .122, 0),
         (.55, .088, .100, .002), (.70, .050, .062, .006), (.82, .022, .038, .010), (.89, .014, .020, .012), (1.0, .002, .004, .012)],
        (.15, -.022, .55), .075, .85, False, orca_skin,
        [dict(le=[F(0, .365, .100), F(0, .405, .21), F(0, .495, .315)], te=[F(0, .555, .090), F(0, .505, .19), F(0, .515, .308)], thick=.026, top=V(1, 0, 0)),
         dict(pair=True, le=[F(.085, .225, -.058), F(.180, .245, -.104), F(.222, .315, -.124), F(.200, .385, -.127)], te=[F(.070, .345, -.072), F(.108, .395, -.104), F(.158, .415, -.122), F(.200, .385, -.127)], thick=.028, top=V(0, 0, 1)),
         dict(pair=True, le=[F(.004, .880, .012), F(.065, .910, .014), F(.155, .995, .014)], te=[F(.004, .955, .012), F(.050, .985, .013), F(.140, 1.005, .014)], thick=.018, top=V(0, 0, 1))],
        row_of_teeth(.15, -.022, .020, .0058, 10), [(.110, -.02, .0065)], (.92, .92))
    return shark, orca


# ── the sea ────────────────────────────────────────────────────────────────
class N:
    """Tiny helper for shader trees."""

    def __init__(self, tree): self.t = tree

    def __call__(self, kind, inputs={}, out=0, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items(): setattr(n, k, v)
        for k, v in inputs.items():
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n.outputs[out]

    def math(self, op, a, b=0.): return self("ShaderNodeMath", {0: a, 1: b}, operation=op)
    def vmath(self, op, a, b=(0, 0, 0), out=0): return self("ShaderNodeVectorMath", {0: a, 1: b}, out, operation=op)
    def mix(self, k, a, b): return self("ShaderNodeMix", {0: k, 6: a, 7: b}, 2, data_type="RGBA")

    def ramp(self, value, stops):
        n = self.t.nodes.new("ShaderNodeValToRGB"); self.t.links.new(value, n.inputs[0]); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for el, (p, c) in zip(e, stops): el.position = p; el.color = (*c, 1)
        return n.outputs[0]


def water_group():
    """Direction you look in -> colour of the sea that way."""
    g = bpy.data.node_groups.new("water", "ShaderNodeTree")
    g.interface.new_socket("dir", in_out="INPUT", socket_type="NodeSocketVector"); g.interface.new_socket("col", in_out="OUTPUT", socket_type="NodeSocketColor")
    n = N(g); inp = g.nodes.new("NodeGroupInput").outputs[0]; out = g.nodes.new("NodeGroupOutput")
    d = n.vmath("NORMALIZE", inp); sep = g.nodes.new("ShaderNodeSeparateXYZ"); g.links.new(d, sep.inputs[0]); z = sep.outputs[2]
    k = n.math("ADD", n.math("MULTIPLY", z, .5), .5)
    col = n.ramp(k, [(0.0, (.0004, .004, .022)), (.30, (.001, .022, .095)), (.50, (.002, .095, .30)), (.66, (.004, .22, .50)), (.82, (.015, .42, .66)), (1.0, (.20, .80, .92))])
    # the surface seen from below: moving bright ripples overhead
    flat = n.vmath("DIVIDE", d, n("ShaderNodeCombineXYZ", {0: n.math("MAXIMUM", z, .22), 1: n.math("MAXIMUM", z, .22), 2: 1.}))
    time = g.nodes.new("ShaderNodeValue"); time.name = "time"
    warp = n.vmath("ADD", flat, n.vmath("MULTIPLY", n("ShaderNodeTexNoise", {"Vector": n.vmath("ADD", flat, n("ShaderNodeCombineXYZ", {2: n.math("MULTIPLY", time.outputs[0], .25)})), "Scale": 2.2, "Detail": 2.}, 1), (.55, .55, 0)))
    cells = n("ShaderNodeTexVoronoi", {"Vector": warp, "Scale": 3.4}, "Distance", feature="DISTANCE_TO_EDGE", voronoi_dimensions="2D")
    lines = n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1., n.math("MULTIPLY", cells, 3.2)), 0.), 3.)
    top = n("ShaderNodeMapRange", {"Value": z, "From Min": .38, "From Max": .9}, interpolation_type="SMOOTHSTEP")
    glow = n.math("MULTIPLY", n.math("MULTIPLY", lines, top), .75)
    col = n.vmath("ADD", col, n.vmath("MULTIPLY", n("ShaderNodeCombineXYZ", {0: .35, 1: .95, 2: 1.0}), n("ShaderNodeCombineXYZ", {0: glow, 1: glow, 2: glow})))
    sun = n.math("POWER", n.math("MAXIMUM", n.vmath("DOT_PRODUCT", d, tuple(SUN), 1), 0.), 14.)
    col = n.vmath("ADD", col, n.vmath("MULTIPLY", (.45, .95, 1.0), n("ShaderNodeCombineXYZ", {0: sun, 1: sun, 2: sun})))
    g.links.new(col, out.inputs[0]); return g, time


def fog_over(n, water, surface, near=8., far=44.):
    """Fade a surface into the sea colour with distance."""
    geo = n.t.nodes.new("ShaderNodeNewGeometry"); look = n.vmath("MULTIPLY", geo.outputs["Incoming"], (-1, -1, -1))
    g = n.t.nodes.new("ShaderNodeGroup"); g.node_tree = water; n.t.links.new(look, g.inputs[0])
    dist = n("ShaderNodeCameraData", out="View Distance")
    k = n("ShaderNodeMapRange", {"Value": dist, "From Min": near, "From Max": far, "To Max": .96}, interpolation_type="SMOOTHSTEP")
    e = n("ShaderNodeEmission", {"Color": g.outputs[0]})
    return n("ShaderNodeMixShader", {0: k, 1: surface, 2: e})


def skin_material(name, water, rough, clocks):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n = N(nt)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    col = n("ShaderNodeAttribute", out="Color", attribute_name="col")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); time = nt.nodes.new("ShaderNodeValue"); clocks.append(time)
    bump = n("ShaderNodeBump", {"Height": n("ShaderNodeTexNoise", {"Vector": geo.outputs["Position"], "Scale": 9., "Detail": 3.}), "Strength": .18, "Distance": .03})
    surf = n("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": rough, "Normal": bump, "Specular IOR Level": .55,
                                          "Coat Weight": .25, "Coat Roughness": .18})
    # caustics: nets of light sliding over everything that faces up
    drift = n.vmath("ADD", geo.outputs["Position"], n("ShaderNodeCombineXYZ", {0: n.math("MULTIPLY", time.outputs[0], .35), 1: n.math("MULTIPLY", time.outputs[0], .22)}))
    drift = n.vmath("ADD", drift, n.vmath("MULTIPLY", n("ShaderNodeTexNoise", {"Vector": drift, "Scale": .9}, 1), (.9, .9, 0)))
    edge = n("ShaderNodeTexVoronoi", {"Vector": drift, "Scale": 1.15}, "Distance", feature="DISTANCE_TO_EDGE", voronoi_dimensions="2D")
    net = n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1., n.math("MULTIPLY", edge, 3.0)), 0.), 2.5)
    up = n.math("MAXIMUM", n.vmath("DOT_PRODUCT", geo.outputs["Normal"], tuple(SUN), 1), 0.)
    k = n.math("MULTIPLY", n.math("MULTIPLY", net, up), 1.0)
    light = n.vmath("MULTIPLY", n.vmath("ADD", n.vmath("MULTIPLY", col, (1.6, 1.8, 1.8)), (.012, .06, .08)), n("ShaderNodeCombineXYZ", {0: k, 1: k, 2: k}))
    # a turquoise edge of light, so both stand out from the water
    rim = n.math("POWER", n("ShaderNodeLayerWeight", {"Blend": .35}, "Facing"), 3.)
    light = n.vmath("ADD", light, n.vmath("MULTIPLY", (.008, .14, .24), n("ShaderNodeCombineXYZ", {0: rim, 1: rim, 2: rim})))
    both = n("ShaderNodeAddShader", {0: surf, 1: n("ShaderNodeEmission", {"Color": light})})
    nt.links.new(fog_over(n, water, both), out.inputs[0]); return m


def glass_material(name, water, color, strength, see):
    """Bubbles and specks: clear in the middle, bright round the edge."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n = N(nt)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    rim = n.math("POWER", n("ShaderNodeLayerWeight", {"Blend": .5}, "Facing"), 2.)
    k = n.math("MINIMUM", n.math("ADD", rim, see), 1.)
    body = n("ShaderNodeMixShader", {0: k, 1: n("ShaderNodeBsdfTransparent"), 2: n("ShaderNodeEmission", {"Color": (*color, 1), "Strength": strength})})
    nt.links.new(fog_over(n, water, body), out.inputs[0]); return m


def round_specks(specks, name, mat):
    """The same specks, as real little balls instead of 12-point gems."""
    mid = {}; base = [tuple(v) for v in specks.base]; tri = []
    faces = [tuple(v % 12 for v in p.vertices) for p in specks.me.polygons][:20]

    def half(a, b):
        k = (min(a, b), max(a, b))
        if k not in mid: mid[k] = len(base); base.append(tuple(norm(np.array(base[a]) + base[b])))
        return mid[k]
    for a, b, c in faces:
        ab, bc, ca = half(a, b), half(b, c), half(c, a); tri += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
    n, k = specks.n, len(base); old = [o for o in bpy.context.scene.collection.objects if o.data == specks.me]
    me = bpy.data.meshes.new(name); me.from_pydata([(0, 0, 0)] * (k * n), [], [tuple(i * k + v for v in f) for i in range(n) for f in tri])
    me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    for o in old: o.data = me
    specks.me, specks.base = me, np.array(base)

    def place(pos, rad):
        v = np.zeros((n, k, 3), np.float32); v[:] = (0, 0, -500)
        if len(pos): v[:len(pos)] = pos[:, None, :] + specks.base[None] * rad[:, None, None]
        me.vertices.foreach_set("co", v.ravel()); me.update()
    specks.place = place


class Sea(fight.Scene):
    def __init__(self, width, samples):
        fight.build = build
        super().__init__()
        water, self.water_time = water_group(); self.clocks = []
        for a, rough in ((self.shark, .38), (self.orca, .24)):
            a.me.materials.clear(); a.me.materials.append(skin_material(a.name, water, rough, self.clocks))
        round_specks(self.bub, "bubbles2", glass_material("bubble2", water, (.55, .93, 1.0), 1.25, .06))
        round_specks(self.snow_s, "snow2", glass_material("snow2", water, (.25, .70, .85), .8, .25))
        sc = bpy.context.scene
        nt = sc.world.node_tree; nt.nodes.clear(); n = N(nt)
        out = nt.nodes.new("ShaderNodeOutputWorld"); g = nt.nodes.new("ShaderNodeGroup"); g.node_tree = water
        nt.links.new(n("ShaderNodeTexCoord", out="Generated"), g.inputs[0])
        nt.links.new(n("ShaderNodeBackground", {"Color": g.outputs[0], "Strength": 1.0}), out.inputs[0])
        for o in [o for o in sc.collection.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
        from mathutils import Vector
        for d, energy, color, angle in ((SUN, 5.5, (.82, .97, 1.0), .12), (norm(V(.75, -.55, .12)), 1.6, (.20, .55, 1.0), .5),
                                        (norm(V(-.5, .55, -.55)), 1.0, (.05, .75, .80), .8)):
            l = bpy.data.lights.new("sun", "SUN"); l.energy = energy; l.color = color; l.angle = angle
            ob = bpy.data.objects.new("sun", l); ob.rotation_euler = Vector(d).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(ob)
        r = sc.render; r.resolution_x, r.resolution_y = width, width * 16 // 9
        c = sc.cycles; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .03
        c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 3; c.transparent_max_bounces = 12
        sc.view_settings.view_transform = "Khronos PBR Neutral"; sc.view_settings.exposure = .12
        r.use_persistent_data = True

    def finish(self, f, path):
        """Light beams, bloom, colour and the closing words."""
        e, l, mm = self.path[min(f, len(self.path) - 1)]; tv = f / FPS
        e = e + fight.shake(tv); l = l + fight.shake(tv) * .5
        img = Image.open(path).convert("RGB"); W, H = img.size; w, h = W // 4, H // 4
        fwd = norm(l - e); right = norm(np.cross(fwd, UP)); up = np.cross(right, fwd)
        px = (np.arange(w) + .5) / w * 2 - 1; py = 1 - (np.arange(h) + .5) / h * 2
        X, Y = np.meshgrid(px * (18 * 9 / 16) / mm, py * 18 / mm)
        d = fwd + X[..., None] * right + Y[..., None] * up; d /= np.linalg.norm(d, axis=-1, keepdims=True)
        b1 = norm(np.cross(SUN, V(0, 1, 0))); b2 = np.cross(SUN, b1)
        phi = np.arctan2(d @ b2, d @ b1); toward = d @ SUN
        beam = 0
        for k, speed, amp in ((11, .45, .5), (19, -.30, .3), (31, .62, .2)):
            beam = beam + amp * np.sin(phi * k + tv * speed * 3 + k)
        beam = np.clip(beam + .25, 0, 1) ** 2.2
        beam *= np.clip((toward + .25) / 1.0, 0, 1) ** 1.6 * np.clip(d[..., 2] + .55, 0, 1) * np.clip((1.0 - toward) * 6, 0, 1)
        rays = Image.fromarray((np.clip(beam * .75, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(w / 110)).resize((W, H), Image.BICUBIC)
        a = np.asarray(img, np.float32) / 255
        a = 1 - (1 - a) * (1 - (np.asarray(rays, np.float32) / 255)[..., None] * np.array((.10, .42, .46), np.float32))
        small = Image.fromarray((np.clip((a - .62) / .38, 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR).filter(ImageFilter.GaussianBlur(w / 55)).resize((W, H), Image.BICUBIC)
        a = 1 - (1 - a) * (1 - np.asarray(small, np.float32) / 255 * .55)
        grey = (a @ np.array((.25, .65, .10), np.float32))[..., None]
        a = grey + (a - grey) * 1.14                                  # colour
        a = np.clip(a, 0, 1); a = a + .10 * (a * a * (3 - 2 * a) - a)     # contrast
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        a *= (1 - .26 * np.clip(((xx / W - .5) ** 2 * 1.6 + (yy / H - .5) ** 2) * 2.2 - .15, 0, 1))[..., None]
        out = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
        if tv >= PLUG:
            k = smooth(PLUG, PLUG + .25, tv) * (1 - smooth(END - .2, END, tv))
            text = Image.new("RGBA", (W, H)); t = ImageDraw.Draw(text)
            for words, size, y, color in (("The story behind the headline", .050, .735, (255, 255, 255)), ("news30.live", .105, .80, (255, 176, 31))):
                t.text((W / 2, H * y), words, font=ImageFont.truetype(FONT, int(W * size)), fill=(*color, int(255 * k)), anchor="mm",
                       stroke_width=max(2, W // 180), stroke_fill=(0, 14, 40, int(220 * k)))
            out = Image.alpha_composite(out.convert("RGBA"), text).convert("RGB")
        out.save(path, compress_level=2)

    def shot(self, f, path):
        for c in self.clocks: c.outputs[0].default_value = f / FPS
        self.water_time.outputs[0].default_value = fight.sim(f / FPS)
        self.render(f, path); self.finish(f, path)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    sc = Sea(arg("--size", 1080), arg("--samples", 24))
    if "--stills" in sys.argv:
        for x in sys.argv[sys.argv.index("--stills") + 1].split(","):
            sc.shot(int(float(x) * FPS), os.path.join(out, "s%05.2f.png" % float(x)))
    else:
        total = int(round(END * FPS))
        if "--part" in sys.argv:                  # --part 3 14: every 14th frame, for one runner
            i = sys.argv.index("--part"); frames = range(int(sys.argv[i + 1]), total, int(sys.argv[i + 2]))
        else:
            a, b = map(int, sys.argv[sys.argv.index("--frames") + 1].split("-")); frames = range(a, min(b, total))
        for f in frames:
            p = os.path.join(out, "%04d.png" % f)
            if not os.path.exists(p):
                sc.shot(f, p + ".tmp.png"); os.replace(p + ".tmp.png", p)
