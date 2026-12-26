"""The scan lab: a dark hall with a glowing floor grid, a big ring that turns
round whoever stands in the middle, arms, screens, cables. No words on screens."""
import math, bpy, numpy as np
from mathutils import Vector
import mat as M, film
from bl import add
from build import *
CY = (.30, .72, .80)
def clock(nt, n, fps, t0=0., rate=1.):
    v = add(nt, "ShaderNodeValue"); o = v.outputs[0]
    for f in (-2, n + 2): o.default_value = t0 + rate * f / fps; o.keyframe_insert("default_value", frame=f)
    for fc in film.curves_of(nt): [setattr(k, "interpolation", "LINEAR") for k in fc.keyframe_points]
    return o
def grid(nt, W, step, w):
    x, y, _ = M.xyz(nt, W); d = lambda q: M.math_(nt, "ABSOLUTE", M.math_(nt, "SUBTRACT", M.math_(nt, "FRACT", M.plus(nt, M.mul(nt, q, 1 / step), .5)), .5)); return M.mul(nt, M.math_(nt, "MINIMUM", d(x), d(y)), step)
class Lab:
    def __init__(s, n, fps=24, seed=1, ring=True, light=1., t0=0.):
        s.n, s.fps = n, fps; mats = dict(steel=M.surf("brushed", tint="#5c686b", dirt=.4, wear=.4), dark=M.paint("#1b2a2e", .42, .5, .6), black=M.paint("#0d1315", .5, .4, .4), teal=M.paint("#1c4a53", .38, .4, .5), amber=M.paint("#c27f22", .42, .5, .5), rubber=M.paint("#0a0c0d", .75, .3, 0, rust=0), white=M.paint("#6f7774", .4, .4, .4), lampA=M.glow((1, .62, .24), 9., "lampA"), lampC=M.glow((.45, .85, .95), 5., "lampC"), lampW=M.glow((1, .93, .82), 16., "lampW")); s.m = mats; s.b = b = Build("lab", mats); s.floor(t0); s.hall(seed)
        if ring: s.ring()
        b.done(); s.dust(seed); s.lights(light); film.lens(haze=(3., 17., .5, (.022, .060, .072)), bloom=.5, ghosts=.03)
    def floor(s, t0):
        m, nt = M.new("labfloor"); W = M.pos(nt); T = clock(nt, s.n, s.fps, t0); g = grid(nt, W, .5, 0); seam = M.ramp(nt, g, .0030, .0046); glow = M.math_(nt, "LESS_THAN", g, .0024); x, y, _ = M.xyz(nt, W); r = M.math_(nt, "SQRT", M.plus(nt, M.mul(nt, x, x), M.mul(nt, y, y))); ring = M.math_(nt, "POWER", M.math_(nt, "FRACT", M.math_(nt, "SUBTRACT", M.mul(nt, T, .5), M.mul(nt, r, .22))), 6)
        cell = add(nt, "ShaderNodeTexWhiteNoise", {0: M.vec(nt, M.math_(nt, "FLOOR", M.mul(nt, x, 2)), M.math_(nt, "FLOOR", M.mul(nt, y, 2)), 0)}).outputs["Value"]; c = M.mix(nt, cell, (.010, .021, .025, 1), (.020, .036, .041, 1)); wear = M.noise(nt, W, 1.7, 6, .65, .5); c = M.mix(nt, M.mul(nt, M.ramp(nt, wear, .5, .72), .5), c, (.036, .042, .042, 1)); scr = M.ramp(nt, M.noise(nt, W, 7, 5, .7, .2, (1, 22, 1)), .62, .70); sc2 = M.ramp(nt, M.noise(nt, W, 9, 5, .7, .3, (18, 1, 1)), .63, .72); sc_ = M.plus(nt, scr, sc2)
        # Small raised studs, worn where people walk.
        q = add(nt, "ShaderNodeMapping", {0: W, "Rotation": (0, 0, .7854)}).outputs[0]; st = grid(nt, q, .022, 0); a, b_, _ = M.xyz(nt, q); f_ = lambda v: M.math_(nt, "SUBTRACT", M.math_(nt, "FRACT", M.mul(nt, v, 1 / .022)), .5); d = M.math_(nt, "SQRT", M.plus(nt, M.math_(nt, "POWER", f_(a), 2), M.math_(nt, "POWER", f_(b_), 2))); stud = M.mul(nt, M.ramp(nt, d, .34, .20), M.ramp(nt, g, .02, .03)); dust = M.mul(nt, M.ramp(nt, M.noise(nt, W, 38, 5, .7), .52, .75), .35); c = M.mix(nt, dust, c, (.055, .058, .054, 1)); c = M.mix(nt, M.mul(nt, stud, M.ramp(nt, wear, .45, .65), .6), c, (.10, .115, .115, 1)); ro = M.plus(nt, .34, M.mul(nt, wear, .22), M.mul(nt, sc_, .16), M.mul(nt, dust, .5)); h = M.plus(nt, M.mul(nt, stud, .8), M.mul(nt, seam, 2.2), M.mul(nt, sc_, -.10)); far = M.math_(nt, "EXPONENT", M.mul(nt, r, -.22))
        e = M.mul(nt, glow, M.plus(nt, .9, M.mul(nt, ring, 7.)), far); b = M.bsdf(nt, c, ro, .1, .28, M.bump(nt, h, .0011, .9), emit=(1, .50, .13), power=M.mul(nt, e, 2.4)); M.out(nt, b); me = bpy.data.meshes.new("floor"); me.from_pydata([(-16, -16, 0), (16, -16, 0), (16, 16, 0), (-16, 16, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); link(bpy.data.objects.new("floor", me)); m.cycles.emission_sampling = "NONE"
    def hall(s, seed):
        b, r = s.b, np.random.default_rng(seed); R = 7.6; n = 14
        for i in range(n):
            a = 2 * math.pi * (i + .5) / n; b.place((R * math.cos(a), R * math.sin(a), 0), (0, 0, math.degrees(a) + 90)); w = 2 * R * math.tan(math.pi / n)
            b.box("dark", (0, -.25, 2.8), (w, .2, 5.6), bevel=.02)
            for z in (.55, 1.65, 2.75, 3.85): b.box("teal" if (i + int(z)) % 3 else "dark", (0, -.12, z), (w - .30, .06, 1.02), bevel=.022); [b.cyl("steel", (x, -.085, z + y), .016, .012, rot=(90, 0, 0), seg=10) for x in (-w / 2 + .21, w / 2 - .21) for y in (-.45, .45)]
            b.box("steel", (w / 2, .02, 2.8), (.16, .34, 5.6), bevel=.02); b.box("lampA" if i % 2 else "lampC", (w / 2, .20, 2.5), (.022, .014, 3.6), bevel=0); b.box("steel", (0, .02, .09), (w, .24, .18), bevel=.015); b.pipe("black", [(-w / 2, .06, .30), (w / 2, .06, .30)], .028); b.pipe("amber", [(-w / 2, .05, .38), (w / 2, .05, .38)], .016); b.pipe("steel", [(-w / 2, .02, 4.9), (w / 2, .02, 4.9)], .06)
            k = i % 5
            if k == 0: b.box("black", (-.5, .28, .55), (.8, .5, 1.1), bevel=.02); [b.box("steel", (-.5, .54, .22 + j * .17), (.70, .012, .13), bevel=.006) for j in range(6)]; [b.ball("lampA" if (j + i) % 2 else "lampC", (-.78 + j * .06, .552, .98), .008, seg=8) for j in range(5)]; b.box("dark", (-.5, .25, 1.15), (.55, .35, .10), bevel=.01)
            if k == 1: b.box("white", (.3, .35, .85), (1.3, .6, .05), bevel=.01); [b.box("steel", (.3 + x, .35 + y, .42), (.05, .05, .84)) for x in (-.6, .6) for y in (-.25, .25)]; b.box("black", (.1, .25, 1.12), (.62, .03, .38), (-8, 0, 4), .008); b.box("black", (.1, .24, .92), (.05, .05, .12)); b.box("dark", (.72, .38, .93), (.22, .16, .10), bevel=.01); b.cyl("white", (.52, .50, .875), .035, .09)
            if k == 2: b.cyl("steel", (.4, .4, 0), .16, 1.15, seg=28); b.cyl("amber", (.4, .4, 1.15), .10, .10, seg=24); b.cyl("steel", (.75, .45, 0), .16, 1.10, seg=28); b.cyl("black", (.75, .45, 1.10), .06, .14)
            if k == 3: b.box("teal", (-.2, .4, .30), (1.0, .6, .6), bevel=.03); b.box("dark", (.1, .42, .78), (.6, .5, .36), (0, 0, 9), .03); [b.box("steel", (-.2 + x, .705, .3), (.10, .015, .06), bevel=.004) for x in (-.35, .35)]
        b.place()
        for k in range(8): a = 2 * math.pi * k / 8; b.truss("steel", (1.2 * math.cos(a), 1.2 * math.sin(a), 4.9), (7.4 * math.cos(a), 7.4 * math.sin(a), 5.4), .32, 12, .022)
        for r_, z in ((1.2, 4.9), (3.4, 5.05)): b.pipe("steel", [(r_ * math.cos(2 * math.pi * k / 48), r_ * math.sin(2 * math.pi * k / 48), z) for k in range(49)], .05)
        for k in range(10): a = r.uniform(0, 6.28); q = r.uniform(1.6, 5.5); b.box("black", (q * math.cos(a), q * math.sin(a), 4.55), (.24, .24, .34), (r.uniform(-25, 25), r.uniform(-25, 25), math.degrees(a)), .02); b.box("lampW", (q * math.cos(a), q * math.sin(a), 4.36), (.16, .16, .02), bevel=0); b.cable("black", (q * math.cos(a), q * math.sin(a), 4.7), (q * math.cos(a) + r.uniform(-1, 1), q * math.sin(a) + r.uniform(-1, 1), 5.0), .15, .010, seed=k)
        for k in range(7): a = 2 * math.pi * k / 7 + r.uniform(-.2, .2); p0 = Vector((2.3 * math.cos(a), 2.3 * math.sin(a), .014)); p1 = Vector((7.0 * math.cos(a + .25), 7.0 * math.sin(a + .25), .014)); pts = [p0.lerp(p1, j / 24) + Vector((r.normal(0, .06), r.normal(0, .06), 0)) for j in range(25)]; b.pipe("rubber", [sum((pts[max(0, min(24, j + d))] for d in (-1, 0, 1)), Vector()) / 3 for j in range(25)], .013)
        # Screens that float on arms, tilted to the middle.
        for k, (a, q, z, w, h) in enumerate(((155, 3.1, 1.55, 1.35, .85), (208, 3.6, 1.15, 1.0, .64), (28, 3.2, 1.5, 1.3, .8), (-32, 3.7, 1.05, 1.05, .66), (90, 4.3, 1.9, 1.9, 1.05), (-92, 4.3, 1.9, 1.9, 1.05), (125, 4.6, .9, .9, .55), (60, 4.8, 1.0, .9, .55))):
            a = math.radians(a); b.place((q * math.cos(a), q * math.sin(a), 0), (0, 0, math.degrees(a) + 90)); b.box("black", (0, 0, z), (w + .06, .035, h + .06), (6, 0, 0), .010); b.box("steel", (0, -.10, z), (.12, .16, .12), bevel=.01); b.pipe("steel", [(0, -.18, z), (0, -.30, z + .1), (0, -.42, z + .1), (0, -.46, .03)], .024); b.cyl("black", (0, -.46, 0), .24, .035); b.cable("rubber", (.05, -.20, z - .1), (.1, -.46, .05), .10, .007, seed=k); b.place(); s.screen(k, (q * math.cos(a), q * math.sin(a), z), math.degrees(a) + 90, w, h, (1, .60, .20) if k % 2 else CY)
    def screen(s, k, p, yaw, w, h, col):
        """Traces, bars, a scanning line and a rough heat map; never a word."""
        m, nt = M.new("screen"); uv = M.xyz(nt, M.pos(nt, "uv")); T = clock(nt, s.n, s.fps, k * 3.7); x, y = uv[0], uv[1]; F = M.math_; ab = lambda q: F(nt, "ABSOLUTE", q); box = lambda x0, x1, y0, y1: M.mul(nt, F(nt, "GREATER_THAN", x, x0), F(nt, "LESS_THAN", x, x1), F(nt, "GREATER_THAN", y, y0), F(nt, "LESS_THAN", y, y1))
        u = M.plus(nt, x, M.mul(nt, T, .13)); w_ = M.noise(nt, M.vec(nt, u, k, 0), 14, 3, .6); tr = F(nt, "EXPONENT", M.mul(nt, ab(F(nt, "SUBTRACT", y, M.plus(nt, .52, M.mul(nt, w_, .42)))), -120)); tr = M.mul(nt, tr, box(.04, .66, .52, .96)); col_ = F(nt, "FLOOR", M.mul(nt, x, 34)); hh = M.plus(nt, .08, M.mul(nt, M.noise(nt, M.vec(nt, col_, M.mul(nt, T, .8), k), 1.3, 2), .42)); ba = M.mul(nt, F(nt, "LESS_THAN", y, hh), F(nt, "LESS_THAN", ab(F(nt, "SUBTRACT", F(nt, "FRACT", M.mul(nt, x, 34)), .5)), .34), box(.04, .66, .06, .46), .5); ht = M.noise(nt, M.vec(nt, M.mul(nt, x, 5), M.mul(nt, y, 5), M.mul(nt, T, .25)), 1.4, 5, .6); ht = M.mul(nt, M.ramp(nt, ht, .42, .72), box(.71, .96, .30, .94), .8); cont = M.mul(nt, F(nt, "LESS_THAN", ab(F(nt, "SUBTRACT", F(nt, "FRACT", M.mul(nt, M.noise(nt, M.vec(nt, M.mul(nt, x, 5), M.mul(nt, y, 5), M.mul(nt, T, .25)), 1.4, 5, .6), 11)), .5)), .07), box(.71, .96, .30, .94), .7); dots = M.mul(nt, F(nt, "LESS_THAN", M.voronoi(nt, M.vec(nt, M.mul(nt, x, 30), M.mul(nt, y, 18), 0), 1.0), .20), box(.71, .96, .06, .24), .7)
        sc_ = M.mul(nt, F(nt, "POWER", F(nt, "FRACT", F(nt, "SUBTRACT", M.mul(nt, T, .37), y)), 14), .12); ln = M.mul(nt, F(nt, "SINE", M.mul(nt, y, 900)), .04); pw = M.mul(nt, M.plus(nt, .035, tr, ba, ht, cont, dots, sc_, ln), 1.9); c = M.mix(nt, M.plus(nt, ht, M.mul(nt, tr, .5)), col, tuple(min(1, q * .4 + .6) for q in col)); g = add(nt, "ShaderNodeBsdfGlossy", {"Color": (.5, .5, .5, 1), "Roughness": .12}).outputs[0]; M.out(nt, add(nt, "ShaderNodeMixShader", {0: .10, 1: add(nt, "ShaderNodeEmission", {0: c, 1: pw}).outputs[0], 2: g}).outputs[0]); me = bpy.data.meshes.new("screen"); me.from_pydata([(-w / 2, .020, -h / 2), (w / 2, .020, -h / 2), (w / 2, .020, h / 2), (-w / 2, .020, h / 2)], [], [(0, 1, 2, 3)]); q = me.uv_layers.new(); [setattr(q.data[i], "uv", c_) for i, c_ in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(m); o = link(bpy.data.objects.new("screen", me)); o.location = p; o.rotation_euler = (math.radians(6), 0, math.radians(yaw))
    def ring(s):
        """The scanner: a heavy ring on two posts; the inner ring turns."""
        b = s.b; R = 1.75; C = Vector((0, .95, 1.62))
        for k in range(32):
            a = 2 * math.pi * k / 32; p = C + Vector((R * math.cos(a), 0, R * math.sin(a))); b.box("white" if k % 8 else "amber", p, (.345, .34, .20), (0, -math.degrees(a) + 90, 0), .018); b.box("black", C + Vector((R * math.cos(a) * 1.075, 0, R * math.sin(a) * 1.075)), (.30, .22, .06), (0, -math.degrees(a) + 90, 0), .01)
            if k % 2: b.box("steel", C + Vector((R * math.cos(a), -.175, R * math.sin(a))), (.20, .02, .11), (0, -math.degrees(a) + 90, 0), .006)
        for x in (-1, 1): b.box("dark", (x * 1.95, .95, .75), (.34, .55, 1.5), bevel=.03); b.box("steel", (x * 1.95, .95, .04), (.62, .85, .08), bevel=.015); [b.cyl("steel", (x * 1.95 + i, .95 + j, .08), .022, .025, seg=6) for i in (-.24, .24) for j in (-.34, .34)]; b.box("lampA", (x * 1.95 - x * .176, .95, .9), (.008, .03, .9), bevel=0); b.cable("rubber", (x * 2.0, 1.2, 1.2), (x * 3.4, 2.6, .02), .5, .02)
        b.done(); b.pipe("lampC", [(1.605 * math.cos(2 * math.pi * k / 96), -.10, 1.605 * math.sin(2 * math.pi * k / 96)) for k in range(97)], .010, 8); [b.box("black", (1.60 * math.cos(a), -.02, 1.60 * math.sin(a)), (.26, .24, .10), (0, -math.degrees(a) + 90, 0), .015) for a in np.arange(5) * 2 * math.pi / 5]; [b.box("lampW", (1.545 * math.cos(a), -.02, 1.545 * math.sin(a)), (.14, .10, .012), (0, -math.degrees(a) + 90, 0), 0) for a in np.arange(5) * 2 * math.pi / 5]
        for o in b.done():
            o.location = C
            for f in (-2, s.n + 2): o.rotation_euler = (0, 1.1 * f / s.fps, 0); o.keyframe_insert("rotation_euler", frame=f)
            [setattr(k, "interpolation", "LINEAR") for fc in film.curves_of(o) for k in fc.keyframe_points]
    def dust(s, seed):
        r = np.random.default_rng(seed); m = M.glow((1, .78, .5), 3.0, "dust")
        for g in range(4):
            P = r.uniform(-1, 1, (150, 3)) * [2.2, 2.2, 1.] + [0, 0, 1.0]; sz = r.uniform(.0007, .0020, 150); v = np.concatenate([P + np.array(d)[None] * sz[:, None] for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]); n = 150; f = [(i + a * n, i + b_ * n, i + c * n) for i in range(n) for a, b_, c in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]; me = bpy.data.meshes.new("dust"); me.from_pydata(v.tolist(), [], f); me.materials.append(m); o = link(bpy.data.objects.new("dust", me)); o.visible_shadow = o.visible_diffuse = False; d = r.uniform(-.07, .07, 3)
            for f_ in (-2, s.n + 2): o.location = d * f_ / s.fps; o.rotation_euler = (0, 0, .04 * (g - 1.5) * f_ / s.fps); o.keyframe_insert("location", frame=f_); o.keyframe_insert("rotation_euler", frame=f_)
    def lights(s, k):
        w = bpy.context.scene.world; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); add(nt, "ShaderNodeOutputWorld", {0: add(nt, "ShaderNodeBackground", {0: (.020, .050, .060, 1), 1: .8}).outputs[0]})
        s.lamp((0, 0, 4.8), (0, 0, 0), 90 * k, 1.4, (1, .90, .76)); s.lamp((-4.5, 3.5, 3.6), (0, 0, .8), 210 * k, 1.2, (.45, .80, .92)); s.lamp((4.5, 4.0, 3.0), (0, 0, .8), 150 * k, 1., (1, .66, .34)); s.lamp((0, -5.5, 3.5), (0, 7, 1.5), 260 * k, 2.4, (.5, .8, .9))
    def lamp(s, p, to, e, size, col):
        L = bpy.data.lights.new("lamp", "AREA"); L.shape = "DISK"; L.energy = e; L.size = size; L.color = col; o = link(bpy.data.objects.new("lamp", L)); o.location = p; o.rotation_euler = (Vector(to) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; return o
