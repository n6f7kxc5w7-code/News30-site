"""What makes the pictures busy: the grid lab where every x-ray and
explanation shot happens, and the life in the stadium at night.

  lab()      petrol and amber: a pulsing floor grid, light beams, dust,
             see-through panels with moving graphs (no numbers on them:
             everything that can be read is drawn by overlay.html)
  night()    people in the stands with phone lights, floodlight masts,
             flags, a scoreboard with a made-up match, light haze
  turf()     real blades of grass around the Runner
  debris()   grass, dirt and sweat thrown up by the shot's own movement

All procedural and ours: no real club, league, sponsor, stadium or logo.
Every function returns (objects, [tick]); a tick(f, t) runs before each
frame is drawn: f = Blender frame, t = seconds into the shot.
"""
import re, math
import numpy as np
import bpy
from bl import *
from places import plain, glow, mat, quad, box, pole, _mix, _mul, _dim, _every, _any

CLOCKS = []           # shader values that hold the time in seconds
def clock(nt): v = value(nt, "clock"); CLOCKS.append(v); return v

def raw_mesh(name, v, f, mats, idx=None):
    """Large meshes from numpy: v (n,3), f (m,3) or (m,4)."""
    me = bpy.data.meshes.new(name); v, f = np.asarray(v, np.float32), np.asarray(f, np.int32); k = f.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(len(f), dtype=np.int32) * k)
    for m in mats: me.materials.append(m)
    if idx is not None: me.polygons.foreach_set("material_index", np.asarray(idx, np.int32))
    me.update(calc_edges=True); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def vcol(o, name, c): o.data.attributes.new(name, "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
def soft(name, nt, col, strength):
    """Light without a surface: adds to what is behind it."""
    add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeAddShader", {0: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 1: add(nt, "ShaderNodeEmission", {0: (*col, 1), 1: strength}).outputs[0]}).outputs[0]})
def no_shadow(o): o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False; return o

def card_material(name, col, strength):
    """A flat shaft of light: soft at the sides, fading along its length."""
    m, nt = mat(name); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; x = math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", uv[0], .5), 2); side = math_(nt, "POWER", math_(nt, "SUBTRACT", 1, math_(nt, "MULTIPLY", x, x)), 1.6); soft(name, nt, col, _mul(nt, side, math_(nt, "POWER", math_(nt, "SUBTRACT", 1, uv[1]), 1.7), strength)); return m

def motes(n, size, spread, rng, z=(0, 2.6)):
    """n tiny octahedra in a box."""
    o = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); t = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
    c = np.stack([rng.uniform(-spread, spread, n), rng.uniform(-spread, spread, n), rng.uniform(*z, n)], 1); s = size * rng.uniform(.4, 1.5, n) ** 1.6
    return (c[:, None] + o[None] * s[:, None, None]).reshape(-1, 3), (t[None] + 6 * np.arange(n)[:, None, None]).reshape(-1, 3)

def lab():
    objs, rng = [], np.random.default_rng(3); keep = lambda o: (objs.append(o), o)[1]
    # Floor: dark glossy petrol, amber lines, and rings of light that run out
    # from the figure.
    m, nt = mat("labfloor"); P = add(nt, "ShaderNodeNewGeometry").outputs["Position"]; p = add(nt, "ShaderNodeSeparateXYZ", {0: P}).outputs; r = add(nt, "ShaderNodeVectorMath", {0: P}, operation="LENGTH").outputs["Value"]
    fine, bold = _any(nt, _every(nt, p[0], .5, .010), _every(nt, p[1], .5, .010)), _any(nt, _every(nt, p[0], 2.5, .026), _every(nt, p[1], 2.5, .026)); ring = math_(nt, "POWER", math_(nt, "FRACT", math_(nt, "SUBTRACT", math_(nt, "MULTIPLY", clock(nt), .55), math_(nt, "DIVIDE", r, 5.5))), 7)
    far = math_(nt, "EXPONENT", math_(nt, "DIVIDE", r, -5.2)); s = _mul(nt, math_(nt, "ADD", math_(nt, "MULTIPLY", fine, .55), math_(nt, "MULTIPLY", bold, 1.5)), math_(nt, "ADD", .35, math_(nt, "MULTIPLY", ring, 3.4)), far)
    b = add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": (*srgb("#0E1D21"), 1), "Roughness": .38, "Specular IOR Level": .22, "Emission Color": (*AMBER, 1), "Emission Strength": s}); add(nt, "ShaderNodeOutputMaterial", {"Surface": b.outputs[0]}); keep(quad("labfloor", [(-30, 30, 0), (30, 30, 0), (30, -30, 0), (-30, -30, 0)], m))
    # A round wall far behind, with fading lines, so the room has an end.
    m, nt = mat("labwall"); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; up = math_(nt, "EXPONENT", math_(nt, "MULTIPLY", uv[1], -3.4)); line = _any(nt, _every(nt, uv[0], 1 / 72, .0011), _every(nt, uv[1], 1 / 14, .0045)); sweep = math_(nt, "POWER", math_(nt, "FRACT", math_(nt, "SUBTRACT", uv[0], math_(nt, "MULTIPLY", clock(nt), .045))), 14)
    e = add(nt, "ShaderNodeEmission", {0: _mix(nt, math_(nt, "MULTIPLY", line, .8), srgb("#1C3A42"), AMBER), 1: math_(nt, "MULTIPLY", up, math_(nt, "ADD", .42, math_(nt, "MULTIPLY", sweep, 1.3)))}); add(nt, "ShaderNodeOutputMaterial", {"Surface": e.outputs[0]})
    n = 96; ring_ = [(11 * math.cos(2 * math.pi * i / n), 11 * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]; v = [(x, y, z) for x, y in ring_ for z in (0, 9)]; keep(mesh_obj("labwall", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], [m], uv=[(i / n, k) for i in range(n + 1) for k in (0, 1)]))
    # Tall soft columns of light between the figure and the wall.
    amber, cool = card_material("beamA", AMBER, .22), card_material("beamC", srgb("#5E9AA3"), .26)
    for i in range(7): a = 2 * math.pi * (i + .35) / 7; q = 6.2 + 1.6 * (i % 3); t = np.array([-math.sin(a), math.cos(a), 0]); b0 = np.array([q * math.cos(a), q * math.sin(a), 0]); keep(no_shadow(quad("beam", [b0 - t * .16, b0 + t * .16, b0 * 1.05 + t * .85 + [0, 0, 7], b0 * 1.05 - t * .85 + [0, 0, 7]], (amber, cool)[i % 2], uv=[(0, 0), (1, 0), (1, 1), (0, 1)])))
    # Panels: a frame, a moving trace, bars that never stop. No text.
    def panel(k, col):
        m, nt = mat("panel%d" % k); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; T = clock(nt); x = math_(nt, "ADD", uv[0], math_(nt, "MULTIPLY", T, .16)); beat = math_(nt, "SUBTRACT", math_(nt, "FRACT", math_(nt, "MULTIPLY", x, 2.4 + .5 * k)), .5)
        spike = math_(nt, "SUBTRACT", math_(nt, "EXPONENT", math_(nt, "MULTIPLY", math_(nt, "POWER", beat, 2), -900)), math_(nt, "MULTIPLY", math_(nt, "EXPONENT", math_(nt, "MULTIPLY", math_(nt, "POWER", math_(nt, "SUBTRACT", beat, .05), 2), -1200)), .5)); y = math_(nt, "ADD", .66, math_(nt, "ADD", math_(nt, "MULTIPLY", spike, .20), math_(nt, "MULTIPLY", math_(nt, "SINE", math_(nt, "MULTIPLY", x, 9)), .02)))
        trace = math_(nt, "EXPONENT", math_(nt, "MULTIPLY", math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", uv[1], y)), -90)); col_ = math_(nt, "FLOOR", math_(nt, "MULTIPLY", uv[0], 16)); h = math_(nt, "ADD", .22, math_(nt, "MULTIPLY", math_(nt, "SINE", math_(nt, "ADD", math_(nt, "MULTIPLY", T, 2.3), math_(nt, "MULTIPLY", col_, 1.7 + .3 * k))), .12))
        bars = _mul(nt, math_(nt, "LESS_THAN", uv[1], h), math_(nt, "GREATER_THAN", uv[1], .06), math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", math_(nt, "FRACT", math_(nt, "MULTIPLY", uv[0], 16)), .5)), .32), .30)
        border = math_(nt, "GREATER_THAN", _any(nt, *(math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", c, .5)) for c in uv[:2])), .488); scan = math_(nt, "MULTIPLY", math_(nt, "POWER", math_(nt, "FRACT", math_(nt, "SUBTRACT", uv[1], math_(nt, "MULTIPLY", T, .31))), 10), .10)
        soft("p", nt, col, math_(nt, "ADD", .035, math_(nt, "ADD", math_(nt, "ADD", trace, bars), math_(nt, "ADD", math_(nt, "MULTIPLY", border, .7), scan)))); return m
    for k, (a, q, z, w, h, col) in enumerate(((155, 2.5, 1.55, 1.25, .80, srgb("#7FC4CC")), (205, 2.9, 1.00, .95, .62, AMBER), (28, 2.6, 1.45, 1.2, .78, srgb("#7FC4CC")), (-30, 3.0, .95, 1.0, .64, AMBER), (92, 3.3, 1.75, 1.7, .95, srgb("#7FC4CC")), (-95, 3.4, 1.75, 1.7, .95, srgb("#7FC4CC")))):
        a = math.radians(a); c = np.array([q * math.cos(a), q * math.sin(a), z]); t = np.array([-math.sin(a), math.cos(a), 0]) * w / 2; u = np.array([0, 0, h / 2]); keep(no_shadow(quad("panel", [c - t - u, c + t - u, c + t + u, c - t + u], panel(k, col), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])))
    # Dust: clusters that drift past each other.
    dm = glow("dust", (1, .82, .58), 2.6); drift = []
    for i in range(5): v, f = motes(110, .0036, 3.4, rng); o = keep(no_shadow(raw_mesh("dust", v, f, [dm]))); d = rng.uniform(-.09, .09, 3); d[2] = abs(d[2]) * .7; drift.append((o, d, rng.uniform(-.05, .05)))
    def tick(f, t):
        for o, d, w in drift: o.location = d * (t + 1); o.rotation_euler = (0, 0, w * t)
    return objs, [tick]

# ── the match ──
SHIRTS = [srgb(h) for h in ("#2C7A84", "#C9C3B6", "#17454D", "#8A9698", "#5B6B70", "#D9A45A", "#2A3A40", "#A8574A")]
def _person():
    """Low-poly and seen from far: a body with shoulders, a round head, two
    arms. → verts, faces, part of each vert (0 body, 1 head, 2 arms)"""
    V, F, K = [], [], []
    def rings(prof, part, seg=6):
        """prof: (x, y, z, rx, ry) from bottom to top."""
        b = len(V)
        for x, y, z, rx, ry in prof:
            for i in range(seg): a = 2 * math.pi * i / seg; V.append((x + rx * math.cos(a), y + ry * math.sin(a), z)); K.append(part)
        for r in range(len(prof) - 1):
            for i in range(seg): p, q = b + r * seg + i, b + r * seg + (i + 1) % seg; F.extend([(p, q, q + seg), (p, q + seg, p + seg)])
        t = b + (len(prof) - 1) * seg; F.extend([(t, t + i, t + i + 1) for i in range(1, seg - 1)])
    rings([(0, 0, 0, .17, .12), (0, 0, .30, .16, .11), (0, 0, .50, .22, .12), (0, 0, .60, .12, .08)], 0); rings([(0, 0, .60, .045, .05), (0, 0, .67, .092, .10), (0, 0, .76, .100, .112), (0, 0, .85, .070, .08), (0, 0, .88, .02, .02)], 1)
    for m in (-1, 1): rings([(m * .20, .0, .50, .052, .05), (m * .28, .03, .74, .042, .04), (m * .25, .06, .97, .040, .04)], 2, 5)
    return np.array(V), np.array(F), np.array(K)

def night(x0, y0, y1, rows=(9, 11), floor=1.1, sport="football", clock_text="1:30", score=("21", "21"), period="4TH", indoor=False, shown=0., seed=5):
    """shown: when the scoreboard first fills the picture, so it reads clock_text
    then. x0, y0, y1, rows, floor: as places.stands. The Runner runs towards y1."""
    rng = np.random.default_rng(seed); objs, ticks = [], []; keep = lambda o: (objs.append(o), o)[1]; L, cy = y0 - y1, (y0 + y1) / 2
    sides = [(lambda d, s, z: (x0 + d, cy + s, z), L, -1), (lambda d, s, z: (-x0 - d, cy - s, z), L, 1), (lambda d, s, z: (-s, y1 - d, z), 2 * x0, 0)]
    # Seats → people. Only the near half of the stands gets everyone.
    P, A = [], []
    for f, ln, _ in sides:
        d, z = 0., floor
        for i, n in enumerate(rows):
            run, rise = n * .82, n * (.46 + .16 * i)
            for k in range(n):
                s = np.arange(-ln / 2 + .5, ln / 2 - .3, .62); s = s[(rng.random(len(s)) < .84) & (np.abs((s + ln / 2) % 11 - 0) > .55)]
                q = np.array([f(d + run * (k + .45) / n, x + j, z + rise * (k + .5) / n) for x, j in zip(s, rng.normal(0, .06, len(s)))]); P.append(q); a = f(-1, 0, 0); b = f(0, 0, 0); A.append(np.full(len(q), math.atan2(a[1] - b[1], a[0] - b[0]) - math.pi / 2))
            d += run; z += rise + 1.7
    depth, top = d, z; P, A = np.concatenate(P), np.concatenate(A); near = (P[:, 1] > y1 - 30); P, A = P[near], A[near]; n = len(P)
    bv, bf, bk = _person(); g = rng.integers(0, 10, n); up = rng.random(n) < .42; pal = np.array(SHIRTS); shirt = pal[rng.integers(0, len(pal), n)] * rng.uniform(.5, 1.0, (n, 1)); skin = np.array([(.42, .27, .19), (.24, .14, .09), (.12, .065, .04), (.50, .34, .26)])[rng.integers(0, 4, n)]
    m, nt = mat("fans"); col = add(nt, "ShaderNodeAttribute", attribute_name="tint").outputs["Color"]; add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": .9, "Specular IOR Level": .1, "Emission Color": col, "Emission Strength": _dim(nt, .16)}).outputs[0]})
    ph, nt = mat("phones"); seed_ = add(nt, "ShaderNodeAttribute", attribute_name="tint").outputs["Fac"]; tw = math_(nt, "ADD", .62, math_(nt, "MULTIPLY", math_(nt, "SINE", math_(nt, "ADD", math_(nt, "MULTIPLY", clock(nt), 2.6), math_(nt, "MULTIPLY", seed_, 60))), .38)); add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeEmission", {0: (.90, .96, 1, 1), 1: math_(nt, "MULTIPLY", _dim(nt, 9.0), tw)}).outputs[0]})
    c, s_ = np.cos(A), np.sin(A); size = rng.uniform(.9, 1.08, n); groups = []
    for j in range(10):
        w = np.where(g == j)[0]; k = len(w); b = np.broadcast_to(bv, (k, *bv.shape)).copy(); b[..., 2] = np.where((bk == 2)[None] & ~up[w][:, None], .16 + (b[..., 2] - .5) * -.45, b[..., 2]); b *= size[w][:, None, None]
        v = np.stack([b[..., 0] * c[w][:, None] - b[..., 1] * s_[w][:, None], b[..., 0] * s_[w][:, None] + b[..., 1] * c[w][:, None], b[..., 2]], -1) + P[w][:, None]; tint = np.where((bk == 0)[None, :, None], shirt[w][:, None], skin[w][:, None]); o = keep(raw_mesh("fans", v.reshape(-1, 3), (bf[None] + len(bv) * np.arange(k)[:, None, None]).reshape(-1, 3), [m])); o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); vcol(o, "tint", tint.reshape(-1, 3))
        light = w[rng.random(k) < .16]; e = .045; r = np.stack([c[light], s_[light], 0 * c[light]], -1); h = P[light] + r * .30 + np.stack([-s_[light] * .12, c[light] * .12, 1.02 + 0 * c[light]], -1); u = np.array([0, 0, 1.])
        q = np.stack([h - r * e - u * e * 1.5, h + r * e - u * e * 1.5, h + r * e + u * e * 1.5, h - r * e + u * e * 1.5], 1); o2 = keep(raw_mesh("phones", q.reshape(-1, 3), np.arange(4 * len(light)).reshape(-1, 4), [ph])); vcol(o2, "tint", np.repeat(rng.random((len(light), 1)), 4, 0).repeat(3, 1)); groups.append((o, o2, rng.uniform(0, 6.28), rng.uniform(1.5, 2.3)))
    def bounce(f, t):
        for o, o2, a, w in groups: z_ = .10 * abs(math.sin(math.pi * w * t + a)); sw = .05 * math.sin(2 * math.pi * .55 * t + a); o.location = (sw * .5, sw * .5, z_); o2.location = (sw * 2, sw * 2, z_ * 1.3)
    ticks.append(bounce)
    # Floodlight masts in the corners, with the light hanging in the haze.
    lamp = glow("mastlamp", (1, .95, .86), 85); steel = plain("mast", srgb("#1B2C31"), .5); haze = card_material("haze", (1, .93, .80), .085 if not indoor else .03); H = top + (13 if not indoor else 4)
    spots = [(sx * (x0 + depth * .75), y) for sx in (-1, 1) for y in (y1 + .16 * L, y1 + .60 * L)] + [(sx * x0 * .62, y0 + depth + 3) for sx in (-1, 1)] if not indoor else [(sx * x0 * .8, y) for sx in (-1, 1) for y in (y1 + .25 * L, y1 + .7 * L)]
    for x, y in spots:
        if not indoor: pole("mast", [(x, y, 0), (x, y, H)], .35, steel); keep(bpy.context.scene.collection.objects[-1])
        aim = np.array([0, y * .5 + cy * .5 + 8, 0]) if y < y0 else np.array([0, y0 - 34, 0]); c0 = np.array([x, y, H]); d = aim - c0; d /= np.linalg.norm(d); r = np.cross(d, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, d); keep(quad("rack", [c0 + r * a + u * b - d * .15 for a, b in ((-3.4, -2.2), (3.4, -2.2), (3.4, 2.2), (-3.4, 2.2))], steel))
        for i in range(6):
            for j in range(4): q = c0 + r * (i - 2.5) * 1.1 + u * (j - 1.5) * 1.05; keep(quad("ml", [q + r * a + u * b for a, b in ((-.38, -.34), (.38, -.34), (.38, .34), (-.38, .34))], lamp))
        keep(no_shadow(quad("hz", [c0 - r * 2.6, c0 + r * 2.6, c0 + d * 60 + r * 17, c0 + d * 60 - r * 17], haze, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])))      # a card, not a cone: far cheaper
    # Flags on the rim of the stands: one mesh, waved by hand.
    if not indoor:
        nx, nz = 12, 7; base = []
        for f, ln, _ in sides[:2]:
            for s in np.arange(-ln / 2 + 6, ln / 2, 13): base.append(np.array(f(depth - 1.5, s, top + 1.2)))
        base = np.array(base); cols = [plain("flag%d" % i, c_, .8) for i, c_ in enumerate((srgb("#2C7A84"), srgb("#E9E4D8"), srgb("#D98B2B")))]; gx, gz = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, nz)); N_ = nx * nz; fc = np.array([(i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j) for i in range(nz - 1) for j in range(nx - 1)])
        def cloth_(t): ph_ = np.arange(len(base))[:, None] * 1.9; x = gx.ravel()[None]; w = .34 * x * np.sin(7.5 * x - 8.2 * t + ph_) + .12 * x * np.sin(15 * x - 13 * t + 2 * ph_); return np.stack([base[:, None, 0] + w, base[:, None, 1] + 3.0 * x, base[:, None, 2] + 3.0 + 1.8 * gz.ravel()[None] - .35 * x ** 2 + .10 * w], -1).reshape(-1, 3)
        fl = keep(raw_mesh("flags", cloth_(0), (fc[None] + N_ * np.arange(len(base))[:, None, None]).reshape(-1, 4), cols, np.repeat(np.arange(len(base)) % 3, len(fc)))); fl.data.polygons.foreach_set("use_smooth", [True] * len(fl.data.polygons))
        for b in base: pole("fp", [tuple(b), tuple(b + [0, 0, 5.0])], .07, steel); keep(bpy.context.scene.collection.objects[-1])
        def wave(f, t): fl.data.vertices.foreach_set("co", cloth_(t).astype(np.float32).ravel()); fl.data.update()
        ticks.append(wave)
    # The scoreboard behind the far end: a made-up match.
    bw, bh = (15, 7.4) if not indoor else (6.4, 3.2); bz = top + bh * .62 if not indoor else 6.6; by = y1 - depth * .55 if not indoor else y1 + 1.0; k = bw / 15; dark = plain("sbd", srgb("#0B1518"), .5); box("sb", (0, by - .4 * k, bz), (bw + .6 * k, .6 * k, bh + .6 * k), dark); keep(bpy.context.scene.collection.objects[-1]); trim = glow("sbt", AMBER, 2.2)
    for a, b, w, h in ((0, bh / 2 + .1 * k, bw, .10 * k), (0, -bh / 2 - .1 * k, bw, .10 * k), (0, .55 * k, bw * .94, .05 * k)): keep(quad("sbl", [(a + w / 2, by - .08 * k, bz + b - h / 2), (a - w / 2, by - .08 * k, bz + b - h / 2), (a - w / 2, by - .08 * k, bz + b + h / 2), (a + w / 2, by - .08 * k, bz + b + h / 2)], trim))
    if not indoor:
        for a in (-4.5, 4.5): pole("sbp", [(a, by - .5, 0), (a, by - .5, bz)], .3, steel); keep(bpy.context.scene.collection.objects[-1])
    led, white = glow("led", AMBER, 5.5), glow("ledw", srgb("#EDE9E0"), 3.6)
    def text(s, x, z, size, m):
        c_ = bpy.data.curves.new("sbtext", "FONT"); c_.body = s; c_.size = size * k; c_.align_x = "CENTER"; c_.align_y = "CENTER"; c_.space_character = 1.08; c_.offset = .010 * size * k; c_.materials.append(m); o = bpy.data.objects.new("sbtext", c_); o.location = (x * k, by - .05 * k, bz + z * k); o.rotation_euler = (math.pi / 2, 0, math.pi); bpy.context.scene.collection.objects.link(o); return keep(o)
    ct = text(clock_text, 0, 2.1, 2.9, led); text(score[0], 4.6, -2.1, 2.9, white); text(score[1], -4.6, -2.1, 2.9, white); text("HOME", 4.6, -.18, .95, white); text("AWAY", -4.6, -.18, .95, white); text(period, 0, -1.9, 1.4, led)
    # Baseball has no clock (the inning stands still), and neither has a text that is not a time.
    runs = sport != "baseball" and re.fullmatch(r"\d{1,3}:[0-5]\d", clock_text); mm, _, ss = (clock_text if runs else "0:00").partition(":"); start = int(mm) * 60 + int(ss); way = 1 if sport == "soccer" else -1
    def run(f, t):
        q = max(0, start + way * int(max(0, t - shown) + .35)); s = "%d:%02d" % (q // 60, q % 60)
        if ct.data.body != s: ct.data.body = s
    if runs: ticks.append(run)
    # The low roof lamps of a hall would wash out the hair in their reflection.
    if indoor:
        for o in objs:
            if any(m_ and m_.name.startswith(("mastlamp", "haze")) for m_ in getattr(o.data, "materials", [])): o.visible_glossy = False
    return objs, ticks, dict(board=np.array([0, by, bz]), k=k, side=np.array([-x0, cy, floor]), depth=depth, top=top)

def turf(y0=3.0, y1=-24.0, half=4.0, seed=2, lines=None):
    """Blades of grass: one tile of them, placed many times. lines: what is
    painted on them, as in places.grass."""
    rng = np.random.default_rng(seed); T = 1.0; n = 5200; h = rng.gamma(9, .0032, n).clip(.012, .050); a = rng.uniform(0, 2 * np.pi, n); lean = rng.uniform(.1, .8, n) * h; b = rng.uniform(0, 2 * np.pi, n); w = rng.uniform(.0012, .0024, n); c = np.stack([rng.uniform(-T / 2, T / 2, n), rng.uniform(-T / 2, T / 2, n), 0 * h], 1); u = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * w[:, None]; tip = c + np.stack([np.cos(b) * lean, np.sin(b) * lean, h], 1); mid = c + np.stack([np.cos(b) * lean * .3, np.sin(b) * lean * .3, h * .6], 1)
    v = np.stack([c - u, c + u, mid + u * .7, mid - u * .7, tip], 1).reshape(-1, 3); k = 5 * np.arange(n)[:, None]; f = np.concatenate([k + [0, 1, 2], k + [0, 2, 3], k + [3, 2, 4]]); m, nt = mat("blades"); P = add(nt, "ShaderNodeNewGeometry").outputs["Position"]; big = add(nt, "ShaderNodeTexNoise", {"Vector": P, "Scale": 1.3, "Detail": 2}).outputs[0]; rnd = add(nt, "ShaderNodeNewGeometry").outputs["Random Per Island"]; z = add(nt, "ShaderNodeSeparateXYZ", {0: P}).outputs[2]
    col = _mix(nt, rnd, (.030, .095, .018), (.085, .19, .038)); col = _mix(nt, math_(nt, "MULTIPLY", big, .5), col, (.045, .085, .020)); p_ = add(nt, "ShaderNodeSeparateXYZ", {0: P}).outputs
    if lines: col = _mix(nt, math_(nt, "MULTIPLY", lines(nt, p_), .85), col, (.60, .62, .58))
    col = _mix(nt, math_(nt, "MINIMUM", math_(nt, "MULTIPLY", z, 26), 1), (.010, .026, .008), col); add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": .55, "Specular IOR Level": .35}).outputs[0]})
    o0 = raw_mesh("tuft", v, f, [m]); me = o0.data; bpy.data.objects.remove(o0); objs = []
    for i in range(int(2 * half / T)):
        for j in range(int((y0 - y1) / T)): o = bpy.data.objects.new("tuft", me); o.location = (-half + (i + .5) * T, y0 - (j + .5) * T, 0); o.rotation_euler = (0, 0, math.pi / 2 * rng.integers(4)); o.visible_shadow = False; bpy.context.scene.collection.objects.link(o); objs.append(o)
    return objs, []

def debris(bursts, colours, name="debris", seed=4, gravity=9.8, size=.010, streak=.012):
    """bursts: [(frame, time, place, velocity, how many, spread)] thrown up at
    those moments, in slow motion if the shot is: `rate(f)` seconds of motion
    per second is already in the times. One mesh, moved by hand."""
    if not bursts: return [], []
    rng = np.random.default_rng(seed); T0, P0, V0 = [], [], []
    for t, p, v, n, sp in bursts: T0.append(np.full(n, t)); P0.append(np.asarray(p) + rng.normal(0, .035, (n, 3)) * [1, 1, .2]); V0.append(np.asarray(v) + rng.normal(0, 1, (n, 3)) * np.asarray(sp) + [0, 0, 1] * np.abs(rng.normal(0, 1, (n, 1))) * sp[2])
    T0, P0, V0 = np.concatenate(T0), np.concatenate(P0), np.concatenate(V0); n = len(T0); s = size * rng.uniform(.35, 1.4, n) ** 1.5; ax = rng.normal(0, 1, (n, 3)); ax /= np.linalg.norm(ax, axis=1)[:, None]; spin = rng.uniform(4, 22, n); mats = [plain(name + str(i), c, .8) for i, c in enumerate(colours)]
    tet = np.array([(1, 0, -.4), (-.6, .8, -.4), (-.6, -.8, -.4), (0, 0, 1.0)]); fc = np.array([(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)]); F = (fc[None] + 4 * np.arange(n)[:, None, None]).reshape(-1, 3); o = raw_mesh(name, np.zeros((4 * n, 3)), F, mats, np.repeat(rng.integers(0, len(mats), n), 4)); o.visible_shadow = False
    def place(t):
        """t: motion time."""
        d = t - T0; on = (d >= 0) & (d < 2.2); d = np.clip(d, 0, 2.2)[:, None]; drag = (1 - np.exp(-1.1 * d)) / 1.1; p = P0 + V0 * drag - np.array([0, 0, gravity / 2]) * d ** 2; vel = V0 * np.exp(-1.1 * d) - np.array([0, 0, gravity]) * d; low = p[:, 2] < .012; p[low, 2] = .012; vel[low] = 0
        a = spin * d[:, 0]; k = np.cross(np.broadcast_to(ax[:, None], (n, 4, 3)), tet[None]); q = tet[None] * np.cos(a)[:, None, None] + k * np.sin(a)[:, None, None] + ax[:, None] * (tet[None] @ ax[:, :, None]) * (1 - np.cos(a))[:, None, None]
        v = p[:, None] + q * (s * on)[:, None, None]; v[:, 3] += vel * streak * on[:, None]; v[~on] = (0, 0, -5); o.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); o.data.update()
    return [o], place
