"""The launch pad at dusk, at true size: a 121 m rocket on its stand, the tower
beside it, tanks, trucks, masts, cables, and the land behind. Rocket axis = z;
the crew stands at y < -20 and looks up along +Y. No real maker, no real pad."""
import math, bpy, numpy as np
from mathutils import Vector
import mat as M, film, actor, build, folk
from bl import add
from build import *
from lab import clock
m_ = M.math_
Z0, R1, R2, TOP = 13., 4.8, 4.0, 134.          # foot of the rocket, its radii, its tip
CREAM, TEAL, AMB, SOOT = (.62, .59, .52), (.018, .095, .11), (.62, .27, .035), (.016, .014, .013)

# ── the rocket ──
def skin(nt_only=False, frost=1.):
    """Panels with seams and rivets, rolled marks, frost on the cold tanks, soot below."""
    k = ("rocket", frost)
    if k in M._mats: return M._mats[k]
    m, nt = M.new("rocket"); P = M.pos(nt, "object"); x, y, z = M.xyz(nt, P); an = m_(nt, "ARCTAN2", y, x); u = M.mul(nt, an, 24 / (2 * math.pi)); v = M.mul(nt, z, 1 / 2.4); fr = lambda q: m_(nt, "FRACT", q); fl = lambda q: m_(nt, "FLOOR", q); lt = lambda a, b: m_(nt, "LESS_THAN", a, b); gt = lambda a, b: m_(nt, "GREATER_THAN", a, b); between = lambda a, b: M.mul(nt, gt(z, a), lt(z, b))
    cell = add(nt, "ShaderNodeTexWhiteNoise", {0: M.vec(nt, fl(u), fl(v), 0)}).outputs["Value"]; du = m_(nt, "ABSOLUTE", m_(nt, "SUBTRACT", fr(M.plus(nt, u, .5)), .5)); dv = m_(nt, "ABSOLUTE", m_(nt, "SUBTRACT", fr(M.plus(nt, v, .5)), .5)); mu, mv = M.mul(nt, du, 1.256), M.mul(nt, dv, 2.4); edge = m_(nt, "MINIMUM", mu, mv)
    W = P; big, mid, fine = M.noise(nt, W, .16, 5, .6), M.noise(nt, W, 1.3, 6, .65, .5), M.noise(nt, W, 14, 4, .6)
    c = M.mix(nt, cell, tuple(q * f for q, f in zip(CREAM, (.74, .75, .77))), CREAM)          # no two plates came out of the same batch
    for a, b, col in ((25, 27.2, TEAL), (27.2, 27.9, AMB), (58, 59.2, TEAL), (91.5, 97.5, TEAL), (97.5, 98.3, AMB), (111, 112.4, TEAL)): c = M.mix(nt, between(a, b), c, col)
    # The roll pattern: quarters, so cameras can see it turn.
    ck = m_(nt, "MODULO", M.plus(nt, fl(M.mul(nt, u, 1 / 6)), fl(M.mul(nt, m_(nt, "SUBTRACT", z, 77), 1 / 3.2)), 40), 2); c = M.mix(nt, M.mul(nt, between(77, 83.4), gt(ck, .5)), c, TEAL)
    ro = M.plus(nt, .36, M.mul(nt, m_(nt, "SUBTRACT", fine, .5), .22), M.mul(nt, cell, .08))
    st = M.mul(nt, M.ramp(nt, M.noise(nt, W, 2.2, 5, .62, 0, (1, 1, .035)), .50, .76), .55); c = M.mix(nt, st, c, (.17, .145, .115)); q = M.mul(nt, M.ramp(nt, mid, .55, .75), .28); c = M.mix(nt, q, c, (.21, .185, .15))
    run = M.mul(nt, M.ramp(nt, M.noise(nt, W, 7.5, 4, .6, 0, (1, 1, .018)), .56, .74), M.ramp(nt, big, .30, .62)); c = M.mix(nt, M.mul(nt, run, .42), c, (.20, .185, .165)); ro = M.mix(nt, run, ro, .22); scuff = M.mul(nt, M.ramp(nt, M.noise(nt, W, 5, 7, .8, 1.4), .60, .72), M.ramp(nt, cell, .45, .8), .45); c = M.mix(nt, scuff, c, (.30, .29, .27)); ro = M.mix(nt, scuff, ro, .62)
    soot = M.mul(nt, M.ramp(nt, M.plus(nt, z, M.mul(nt, m_(nt, "SUBTRACT", M.noise(nt, W, 1.1, 5, .7, 0, (1, 1, .12)), .5), 9)), 21, 13.5), .86); c = M.mix(nt, soot, c, SOOT); ro = M.mix(nt, soot, ro, .7)
    seam = M.ramp(nt, edge, .004, .016, 1, 0); c = M.mix(nt, M.mul(nt, seam, .8), c, (.03, .028, .025))
    near = M.mul(nt, lt(m_(nt, "ABSOLUTE", m_(nt, "SUBTRACT", edge, .055)), .012), 1.); sp = m_(nt, "MINIMUM", m_(nt, "ABSOLUTE", m_(nt, "SUBTRACT", fr(M.mul(nt, M.mix(nt, lt(mu, mv), M.mul(nt, u, 1.256), z), 9)), .5)), 1); rv = M.mul(nt, near, lt(sp, .13)); c = M.mix(nt, M.mul(nt, rv, .45), c, (.10, .095, .085))
    h = M.plus(nt, M.mul(nt, seam, -.8), M.mul(nt, rv, .5), M.mul(nt, fine, .05), M.mul(nt, big, .25)); nr = M.bump(nt, h, .018, .8)
    if frost:
        f = M.mul(nt, m_(nt, "MAXIMUM", between(31, 56), m_(nt, "MAXIMUM", between(61, 75), between(100, 109))), frost); f = M.mul(nt, f, M.ramp(nt, M.plus(nt, M.mul(nt, big, .55), M.mul(nt, mid, .45)), .43, .57)); g = M.noise(nt, W, 7, 8, .78, .6); drip = M.noise(nt, W, 3.2, 6, .7, .3, (1, 1, .10)); f = M.mul(nt, f, M.ramp(nt, M.plus(nt, M.mul(nt, drip, .6), M.mul(nt, g, .4)), .40, .56)); c = M.mix(nt, M.mul(nt, f, M.ramp(nt, g, .25, .6), .95), c, (.50, .62, .70)); ro = M.mix(nt, f, ro, .82); nr = M.bump(nt, M.mul(nt, f, g), .05, .7, nr)
    M.out(nt, M.bsdf(nt, c, ro, .0, .5, nr, coat=.12)); M._mats[k] = m; return m
def rings(m, prof, seg=128, name="hull", col=None):
    n = len(prof); v = [(r * math.cos(2 * math.pi * j / seg), r * math.sin(2 * math.pi * j / seg), z) for r, z in prof for j in range(seg)]; f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)]; me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.materials.append(m); o = link(bpy.data.objects.new(name, me), col); e = o.modifiers.new("e", "EDGE_SPLIT"); e.split_angle = math.radians(28); return o
def engine_places():
    out = [(0, 0)]
    for k, r, ph in ((6, 1.42, 0), (11, 2.75, .2), (15, 4.02, .1)): out += [(r * math.cos(2 * math.pi * i / k + ph), r * math.sin(2 * math.pi * i / k + ph)) for i in range(k)]
    return out          # 33 of them
def bells(col=None, hot=0.):
    """33 engines: ribbed nozzles, throats, turbopumps, pipes. Never a real type."""
    src = hidden("bell"); mt, nt = M.new("nozzle"); P = M.pos(nt, "object"); x, y, z = M.xyz(nt, P); a = m_(nt, "ARCTAN2", y, x); rib = m_(nt, "SINE", M.mul(nt, a, 90)); t = M.ramp(nt, z, -1.5, .1); c = M.mix(nt, t, (.085, .06, .052, 1), (.30, .235, .19, 1)); c = M.mix(nt, M.ramp(nt, M.noise(nt, P, 3, 6, .7), .4, .7), c, (.05, .055, .075, 1)); M.out(nt, M.bsdf(nt, c, M.plus(nt, .30, M.mul(nt, M.noise(nt, P, 9, 4), .2)), .9, .5, M.bump(nt, rib, .008, .6), emit=(1, .25, .05) if hot else None, power=M.mul(nt, M.ramp(nt, z, -.2, -1.5), hot) if hot else 0))
    pr = [(.60 * (.34 + .66 * (q ** .62)), -.05 - 1.50 * q) for q in np.linspace(0, 1, 18)]; rings(mt, [(.13, .28), (.115, .10), (.205, -.05)][:2] + pr + [(.615, -1.55), (.615, -1.60), (.585, -1.60)] + [(r - .02, z) for r, z in pr[::-1]], 56, "bell", src)
    b = Build("eng", dict(s=M.surf("brushed", dirt=.5, wear=.3, space="object"), d=M.paint("#20282b", .4, .5, .5), c=M.surf("brushed", tint="#8a5a35", dirt=.5, space="object"))); b.cyl("s", (0, 0, .22), .19, .22, seg=28); b.cyl("d", (0, 0, .44), .30, .10, seg=32); b.cyl("s", (.27, .06, -.10), .085, .52, seg=20); b.cyl("c", (-.25, .10, 0), .075, .42, seg=20)
    for k in range(5): q = 2 * math.pi * k / 5 + .3; b.pipe("s" if k % 2 else "c", [(.30 * math.cos(q), .30 * math.sin(q), .5), (.36 * math.cos(q + .2), .36 * math.sin(q + .2), .2), (.31 * math.cos(q + .5), .31 * math.sin(q + .5), -.2), (.36 * math.cos(q + .7), .36 * math.sin(q + .7), -.42)], .018 + .008 * (k % 3), 10)
    for z, r in ((-.55, .425), (-1.05, .535)): b.pipe("s", [(r * math.cos(2 * math.pi * i / 40), r * math.sin(2 * math.pi * i / 40), z) for i in range(41)], .022, 8)
    b.done(src); return [instance(src, (x, y, Z0 - .35), 137.5 * i, 1., col) for i, (x, y) in enumerate(engine_places())]
def rocket(col=None, legs=0., hot=0., fins=True, stage=False):
    """legs: 0 folded, 1 down."""
    s = skin(); nose = [(R2 * 1.10 * math.sqrt(max(0, 1 - q ** 2.1)), 118 + (TOP - 118) * q) for q in np.linspace(0, 1, 40)]; nose[-1] = (.02, TOP)
    body = [(R1 - .25, Z0), (R1, Z0 + .15)] + [(R1, z) for z in np.arange(Z0 + 2, 91.5, 2)] + [(R1, 91.5), (R1 - .06, 91.5), (R1 - .06, 91.9), (R1, 91.9), (R1, 97.2), (R2, 99.6)] + [(R2, z) for z in np.arange(100, 113, 2)] + [(R2, 113), (R2 * 1.10, 115.5)] + nose
    if stage: body = [q for q in body if q[1] <= 97.2] + [(R1 - .25, 97.3), (R1 - .25, 92), (.05, 92)]
    o = rings(s, body, 192, "hull", col); out = [o]
    mt = dict(c=M.paint("#b9b2a2", .42, .5, .3, rust=.02, space="object"), t=M.paint("#17454d", .36, .5, .5, rust=.04, space="object"), s=M.surf("brushed", dirt=.45, wear=.4, space="object"), d=M.paint("#15191b", .55, .4, .3, rust=0, space="object"), a=M.paint("#c27f22", .4, .5, .5, rust=.05, space="object"), r=M.glow((1, .10, .05), 14), w=M.glow((1, .86, .62), 9)); b = Build("rk", mt)
    b.cyl("d", (0, 0, Z0 + .02), R1 - .3, .1, seg=96)          # the plate the engines hang from
    for k in range(12): q = 2 * math.pi * k / 12; b.box("s", (4.45 * math.cos(q), 4.45 * math.sin(q), Z0 - .10), (.5, .12, .24), (0, 0, math.degrees(q)))
    for q, w in ((-68, .62), (112, .62), (20, .34), (200, .34)):          # raceways with clips
        a = math.radians(q)
        for z0 in np.arange(16, 90, 6): b.box("c", ((R1 + .13) * math.cos(a), (R1 + .13) * math.sin(a), z0 + 2.97), (.30, w, 5.9), (0, 0, q), .06); b.box("s", ((R1 + .16) * math.cos(a), (R1 + .16) * math.sin(a), z0), (.36, w + .16, .12), (0, 0, q), .02)
        b.box("c", ((R1 + .10) * math.cos(a), (R1 + .10) * math.sin(a), 91.0), (.3, w, 1.4), (0, 24, q), .06)
    for q in (-110, -30, 60, 150):          # pipes on brackets
        a = math.radians(q)
        for j, r in ((0, .075), (.24, .05), (.42, .05)): e = a + j / R1; b.pipe("s", [((R1 + .16) * math.cos(e), (R1 + .16) * math.sin(e), z) for z in np.arange(14, 57, 2.)], r, 12)
        for z in np.arange(15, 57, 3.): b.box("d", ((R1 + .08) * math.cos(a + .045), (R1 + .08) * math.sin(a + .045), z), (.20, .72, .07), (0, 0, q + 2.6), .012)
    r = np.random.default_rng(3)
    for k in range(34):          # hatches, vents, lamps
        q = r.uniform(0, 360); a = math.radians(q); z = r.choice([18, 22, 30, 38, 47, 57, 60, 70, 87, 94]) + r.uniform(-.5, .5); w = r.uniform(.5, 1.0); 
        if any(abs((q - c + 180) % 360 - 180) < 40 and lo < z < hi for c, lo, hi in ((-114, 56, 75), (66, 56, 75), (-90, 30, 56))): continue          # not through the lettering
        b.box("c" if k % 3 else "t", ((R1 + .015) * math.cos(a), (R1 + .015) * math.sin(a), z), (.07, w, w * r.uniform(.7, 1.3)), (0, 0, q), .03)
        [b.cyl("s", ((R1 + .045) * math.cos(a) - i * math.sin(a), (R1 + .045) * math.sin(a) + i * math.cos(a), z + j), .022, .03, rot=(0, 90, q), seg=8) for i in (-w * .4, w * .4) for j in (-w * .32, w * .32)]
    for z in (Z0 + .9, 29.5, 57, 59.6, 76, 84.4, 91.2): b.pipe("s", [((R1 + .02) * math.cos(2 * math.pi * i / 160), (R1 + .02) * math.sin(2 * math.pi * i / 160), z) for i in range(161)], .055, 8)
    for i in range(72): q = 2 * math.pi * i / 72; b.box("c", ((R1 + .04) * math.cos(q), (R1 + .04) * math.sin(q), 87.9), (.10, .13, 6.4), (0, 0, math.degrees(q)), .02)          # stringers between the tanks
    for q in (45, 135, 225, 315): a = math.radians(q); b.box("s", ((R1 + .9) * math.cos(a), (R1 + .9) * math.sin(a), 94.5), (1.7, 2.6, .34), (0, 0, q), .05); [b.box("d", ((R1 + .9 + i) * math.cos(a), (R1 + .9 + i) * math.sin(a), 94.5), (.05, 2.4, .40), (0, 0, q), .01) for i in (-.5, -.25, 0, .25, .5)]
    if not stage: b.ball("r", (0, 0, TOP + .1), .16, seg=12)
    if fins:
        for q in (0, 90, 180, 270):
            a = math.radians(q); b.place((0, 0, 0), (0, 0, q)); P_ = [(R1 - .1, Z0 + .3), (R1 + 4.0, Z0 + 1.2), (R1 + 4.0, Z0 + 5.4), (R1 - .1, Z0 + 14.5)]; v = [(x, y_, z) for y_ in (-.17, .17) for x, z in P_]; b.add("t", v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], .05)
            b.beam("a", (R1 + 3.98, 0, Z0 + 1.2), (R1 + 3.98, 0, Z0 + 5.4), .40, .10, .03); [b.box("s", (R1 + .9 + .9 * i, s_ * .18, Z0 + 3.2 + .1 * i), (.10, .03, 4.6 - .9 * i), (0, 0, 0), .01) for i in range(4) for s_ in (-1, 1)]; [b.cyl("d", (R1 + .5 + j * .8, s_ * .185, Z0 + 1.6 + j * .12), .05, .03, rot=(90 * s_, 0, 0), seg=10) for j in range(5) for s_ in (-1, 1)]
        b.place()
    for q in (45, 135, 225, 315):          # landing legs: a blade, a foot, a strut
        b.place((0, 0, 0), (0, 0, q)); p = Vector((R1 + .25, 0, Z0 + 2.)); t = legs * math.radians(128); d = Vector((math.sin(t), 0, math.cos(t))); up = Vector((-math.cos(t), 0, math.sin(t))); L = 13.5; e = p + d * L
        b.beam("c", p, e, 1.5, .34, .10); b.beam("t", p + d * 1. - up * .20, e - d * 1.2 - up * .20, .9, .12, .03); b.beam("a", e - d * .9 - up * .02, e - d * .5 - up * .02, 1.56, .40, .03); b.cyl("s", e - Vector((0, 0, .25)), .95, .30, seg=32) if legs > .5 else b.box("d", e, (.5, 1.2, .5), bevel=.08)
        if legs > .1: b.pipe("s", [Vector((R1 + .1, 0, Z0 + 11.)), p + d * L * .72], .20, 16); b.pipe("d", [Vector((R1 + .1, 0, Z0 + 11.)), (Vector((R1 + .1, 0, Z0 + 11.)) + p + d * L * .72) / 2], .28, 16)
    # What a crew paints and bolts on: access panels with screws and handles, sensors, warning labels.
    b.place()
    if not stage:
        r = np.random.default_rng(11); lab_ = M.paint("#1b2326", .6, .7, .8, rust=0, space="object"); redp = M.paint("#a23a22", .55, .7, .8, rust=0, space="object"); words = ["NO STEP", "VENT", "COLD", "LIFT HERE", "TANK 2", "KEEP CLEAR", "P-14", "DO NOT PAINT", "FILL", "DRAIN", "A7", "TANK 1", "C-20"]
        for k in range(120):
            q = r.uniform(-165, -20) if k % 5 else r.uniform(0, 360); z = r.uniform(24, 90); a = math.radians(q); w, h = r.uniform(.5, 1.3), r.uniform(.4, 1.0)
            if any(abs((q - c + 180) % 360 - 180) < 34 and lo < z < hi for c, lo, hi in ((-114, 56, 75), (66, 56, 75))) or any(abs((q - c + 180) % 360 - 180) < 11 for c in (-68, 112, 20, 200, -110, -30, 60, 150)) or (abs(q + 90) < 11 and 29 < z < 57): continue
            P = lambda x, y, d=.0: ((R1 + d) * math.cos(a) - x * math.sin(a), (R1 + d) * math.sin(a) + x * math.cos(a), z + y); b.box("c", P(0, 0, .012), (.05, w, h), (0, 0, q), .02); b.pipe("d", [P(x, y, .040) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2))], .010, 6)
            for x in np.linspace(-w / 2 + .06, w / 2 - .06, 5): [b.cyl("s", P(x, y, .045), .016, .012, rot=(0, 90, q), seg=8) for y in (-h / 2 + .06, h / 2 - .06)]
            if k % 3 == 0: b.pipe("s", [P(-.10, 0, .04), P(-.10, 0, .10), P(.10, 0, .10), P(.10, 0, .04)], .014, 10)
            t = text(words[k % len(words)], redp if k % 4 == 0 else lab_, (0, 0, 0), .20, (0, 0, 0)); t.data.offset = .003; t.matrix_world = Matrix.Translation(P(0, -h / 2 - .17, .022)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"); out.append(t)
            if k % 6 == 1: b.cyl("s", P(w * .75, 0, .02), .10, .10, rot=(0, 90, q), seg=20); b.ball("r", P(w * .75, 0, .10), .035, seg=10)
        b.place()
    if not stage:          # the nose: a cap, seams, small thrusters, hatches, lamps
        nr = lambda z: R2 * 1.10 * math.sqrt(max(0, 1 - ((z - 118) / (TOP - 118)) ** 2.1)) if z > 118 else R2 * 1.10; loop = lambda m_, z, w: b.pipe(m_, [((nr(z) + .01) * math.cos(2 * math.pi * i / 120), (nr(z) + .01) * math.sin(2 * math.pi * i / 120), z) for i in range(121)], w, 8)
        [loop("s", z, .05) for z in (115.6, 118.2, 121.4, 124.6, 127.6)]; loop("a", 130.4, .10); cap = rings(mt["t"], [(nr(z) + .03, z) for z in np.linspace(130.5, TOP - .02, 24)] + [(.02, TOP + .03)], 96, "cap", col); out.append(cap)
        for q in range(-165, 180, 30):
            a = math.radians(q); z = 116.9; b.box("d", ((nr(z) + .06) * math.cos(a), (nr(z) + .06) * math.sin(a), z), (.24, .95, .95), (0, 0, q), .06); [b.cyl("s", ((nr(z) + .16) * math.cos(a) - i * math.sin(a), (nr(z) + .16) * math.sin(a) + i * math.cos(a), z + j), .10, .14, .15, rot=(0, 90, q), seg=16) for i in (-.23, .23) for j in (-.23, .23)]
        for k, (q, z) in enumerate(((-122, 120), (-96, 119.8), (-70, 120.1), (-108, 123), (-82, 123.1), (-55, 122.8), (-135, 123.2), (-96, 126.1), (-70, 126), (-120, 126.2), (-40, 119.6), (-150, 119.9))):
            a = math.radians(q); lean = math.degrees(math.atan2(nr(z - .5) - nr(z + .5), 1.)); r_ = nr(z) + .02; b.box("s" if k % 3 == 0 else "c", (r_ * math.cos(a), r_ * math.sin(a), z), (.07, .85, 1.05), (0, -lean, q), .03); b.pipe("s", [((r_ + .10) * math.cos(a + e), (r_ + .10) * math.sin(a + e), z + .1) for e in (-.03, .03)], .025, 8)
        for q in (-125, -90, -55, 0, 90, 180): a = math.radians(q); b.ball("w", ((nr(128.9) + .05) * math.cos(a), (nr(128.9) + .05) * math.sin(a), 128.9), .10, seg=12)
    out += b.done(col); out += bells(col, hot)
    if col is None and not stage: pt = M.paint("#17454d", .5, .8, 1., rust=.0, space="object"); out += letters("N30", 72.4, -114, 5.5, pt, .95) + letters("N30", 72.4, 66, 5.5, pt, .95) + letters("news30.live", 53.6, -90, 2.0, pt, .98)
    return out

def letters(txt, z0, q, h, mat, step=1.12):
    """Painted down the hull, bent round it: the letters lie on the metal."""
    import bmesh
    out = []
    for i, ch in enumerate(txt):
        t = text(ch, mat, (0, 0, 0), h, (0, 0, 0)); t.data.offset = .034; t.data.resolution_u = 6; t.scale.x = .86; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); bm = bmesh.new(); bm.from_mesh(me)
        for x in np.arange(-h, h, .22): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0))
        a0 = math.radians(q); zc = z0 - i * h * step
        for v in bm.verts: a = a0 + v.co.x / R1; y = v.co.y; v.co = ((R1 + .025) * math.cos(a), (R1 + .025) * math.sin(a), zc + y)
        bm.to_mesh(me); bm.free(); me.materials.clear(); me.materials.append(mat); out.append(link(bpy.data.objects.new("letter", me)))
    return out

# ── steel and concrete ──
def mats():
    return dict(steel=M.surf("brushed", tint="#5a6569", dirt=.6, wear=.4, rust=.35), grey=M.paint("#4d5a5e", .45, .6, .6, rust=.3), dark=M.paint("#1c2529", .5, .5, .5, rust=.2), red=M.paint("#8c3b2a", .45, .6, .6, rust=.35), teal=M.paint("#1c525b", .42, .5, .5, rust=.2), white=M.paint("#b5b0a3", .42, .6, .4, rust=.15), amber=M.paint("#c27f22", .42, .55, .5, rust=.2), black=M.paint("#0d1112", .6, .4, .3, rust=0), rubber=M.paint("#090a0b", .8, .3, 0, rust=0), conc=M.surf("concrete", tint="#8a8c88", dirt=.75, wear=.3, low=3.), grate=grate(), lamp=M.glow((1, .87, .66), 26), cool=M.glow((.74, .90, 1), 24), warm=M.glow((1, .66, .30), 14), beacon=M.glow((1, .08, .04), 40), glass=M.paint("#0a1417", .06, .3, 0, rust=0), win=M.glow((1, .74, .42), 3.2), silver=M.surf("brushed", tint="#a7afb0", dirt=.35, wear=.2), hose=M.paint("#b8b2a4", .7, .6, 0, rust=0))
def grate():
    if "grate" in M._mats: return M._mats["grate"]
    m, nt = M.new("grate"); x, y, z = M.xyz(nt, M.pos(nt)); f = lambda q, s, w: m_(nt, "LESS_THAN", m_(nt, "FRACT", M.mul(nt, q, s)), w); k = m_(nt, "MAXIMUM", f(x, 9, .22), f(y, 5, .16)); M.out(nt, add(nt, "ShaderNodeMixShader", {0: k, 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: M.bsdf(nt, (.10, .11, .11, 1), .5, .7)}).outputs[0]); M._mats["grate"] = m; return m
def rail(b, pts, h=1.1, m="amber", step=1.6):
    for z in (h, h * .55): b.pipe(m, [Vector(p) + Vector((0, 0, z)) for p in pts], .024, 8)
    for a, c in zip(pts[:-1], pts[1:]):
        a, c = Vector(a), Vector(c); k = max(1, int((c - a).length / step)); [b.pipe(m, [a.lerp(c, i / k), a.lerp(c, i / k) + Vector((0, 0, h))], .024, 8) for i in range(k + 1)]
def dropped(spots, words=()):
    """Things that lie on the ground right before the lens. spots: (kind, x, y, turn); words: (text, x, y, size) stencilled on the concrete, read from the north."""
    m, nt = M.new("stencil"); W = M.pos(nt); M.out(nt, add(nt, "ShaderNodeMixShader", {0: M.ramp(nt, M.plus(nt, M.mul(nt, M.noise(nt, W, 7, 6, .75), .7), M.mul(nt, M.noise(nt, W, 60, 3), .3)), .44, .54, 0, .9), 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: M.bsdf(nt, (.52, .30, .05), .6)}).outputs[0])
    b = Build("dropped", dict(p=M.paint("#cfcabb", .85, .3, 0, rust=0), i=M.paint("#23292b", .8, 0, 0, rust=0), a=M.paint("#c27f22", .5, .4, .3, rust=0), t=M.paint("#17454d", .45, .4, .4, rust=0), k=M.paint("#15191b", .5, .4, .3, rust=0), s=M.surf("brushed", dirt=.5, wear=.3, space="object"), r=M.paint("#a63a24", .45, .4, .4, rust=0)))
    for k, (kind, x, y, q) in enumerate(spots):
        b.place((x, y, 0), (0, 0, q)); g = np.random.default_rng(k + 40)
        if kind == "paper": b.box("p", (0, 0, .006), (.21, .297, .0015), (1.5, -2, 0), 0); [b.box("i", (-.012 - .04 * float(g.random()), .11 - .021 * j, .0085), (.15 - .06 * float(g.random()), .004, .0008), (1.5, -2, 0), 0) for j in range(11)]
        elif kind == "tape": b.pipe("a", [(.048 * math.cos(a_), .048 * math.sin(a_), .022) for a_ in np.linspace(0, 6.284, 40)], .013, 10); b.pipe("k", [(.034 * math.cos(a_), .034 * math.sin(a_), .022) for a_ in np.linspace(0, 6.284, 40)], .005, 8); b.box("a", (.12, .045, .003), (.17, .024, .001), (0, 0, 9), 0)
        elif kind == "strip": b.box("a", (0, 0, .002), (.035, .34, .0015), bevel=0); b.box("a", (.012, .19, .006), (.035, .05, .0015), (14, 0, 12), 0)
        elif kind == "wrench": b.box("s", (0, 0, .010), (.020, .20, .009), bevel=.003); b.cyl("s", (0, .115, .004), .026, .012, seg=24); b.cyl("k", (0, .115, .0165), .012, .0006, seg=6); b.box("s", (-.014, -.115, .010), (.012, .05, .012), (0, 0, 10), .003); b.box("s", (.014, -.115, .010), (.012, .05, .012), (0, 0, -10), .003)
        elif kind == "radio": b.box("k", (0, 0, .020), (.062, .125, .036), bevel=.008); b.pipe("k", [(-.02, .06, .022), (-.022, .19, .026)], .006, 10); b.box("a", (0, .018, .039), (.040, .022, .002), bevel=0); [b.box("s", (-.014 + .014 * (j % 3), -.012 - .014 * (j // 3), .039), (.009, .008, .003), bevel=.001) for j in range(9)]; b.cyl("r", (.018, .064, .020), .007, .010, seg=12)
        elif kind == "ties": [b.pipe("k" if j % 3 else "p", [(.05 * j - .1 + .06 * math.cos(a_ + j), .03 * math.sin(j * 2.1) + .06 * math.sin(a_ + j), .004) for a_ in np.linspace(0, 2.2 + .5 * j, 16)], .0022, 6) for j in range(5)]
        elif kind == "wire": b.pipe("r", [((.5 - i_ / 60) * 1.7 + .010 * math.sin(i_ * .5), .12 * math.sin(i_ * .16) + .03 * math.sin(i_ * .41), .008) for i_ in range(61)], .0055, 8); b.box("k", (-.85, .03, .012), (.05, .022, .018), (0, 0, 20), .003)
        b.place()
    b.done(); [build.text(t_, m, (x, y, .0025), sz, (0, 0, 180)) for t_, x, y, sz in words]
class Pad:
    def __init__(s, n, fps=24, seed=1, ship=True, near=True, far=True, ev=.26, key=1., stand=True, lake=False, cables=22, high=False):
        s.n, s.fps, s.seed, s.stand, s.cables, s.high = n, fps, seed, stand, cables, high; s.r = np.random.default_rng(seed); s.m = mats(); M.sky(ev, turn=150, cam=.42, warm=True); bpy.context.scene.world.mist_settings.use_mist = True
        if ship: rocket()
        s.ground(); stand and (s.mount(), s.tower()); s.tanks(); s.masts()
        if far: s.land()
        if lake: s.lake()
        if near: s.clutter()
        s.lights(key); film.lens(haze=(45., 900., .55, (.060, .088, .100)), bloom=.5, ghosts=.03, streaks=.03)
    def b(s, name="pad"): return Build(name, s.m)
    def ground(s):
        def lines(nt, W, c, r):
            x, y, z = M.xyz(nt, W); d = lambda q, st: m_(nt, "ABSOLUTE", m_(nt, "SUBTRACT", m_(nt, "FRACT", M.plus(nt, M.mul(nt, q, 1 / st), .5)), .5)); j = M.mul(nt, m_(nt, "MINIMUM", d(x, 6), d(y, 6)), 6); wob = M.mul(nt, m_(nt, "SUBTRACT", M.noise(nt, W, 3, 4), .5), .05); jt = M.ramp(nt, M.plus(nt, j, wob), .022, .045, 1, 0); c = M.mix(nt, M.mul(nt, jt, .85), c, (.012, .011, .010))
            cr = M.ramp(nt, M.voronoi(nt, M.plus(nt, 0, 0) if False else M.scaled(nt, W, .19), 1., "DISTANCE_TO_EDGE"), .004, .010, 1, 0); cr = M.mul(nt, cr, M.ramp(nt, M.noise(nt, W, .11, 3), .5, .6)); c = M.mix(nt, M.mul(nt, cr, .8), c, (.015, .013, .012))
            R = m_(nt, "SQRT", M.plus(nt, M.mul(nt, x, x), M.mul(nt, y, y))); an = m_(nt, "ARCTAN2", y, x); ab = lambda q: m_(nt, "ABSOLUTE", q); near = lambda q, a, w: m_(nt, "LESS_THAN", ab(m_(nt, "SUBTRACT", q, a)), w); worn = M.ramp(nt, M.plus(nt, M.mul(nt, M.noise(nt, W, 1.6, 7, .72), .7), M.mul(nt, M.noise(nt, W, 18, 4, .6), .3)), .40, .50)
            ring = near(R, 25, .16); hz = M.mul(nt, near(R, 16.2, .55), m_(nt, "LESS_THAN", m_(nt, "FRACT", M.plus(nt, M.mul(nt, an, 26), M.mul(nt, R, .8))), .5)); ln = m_(nt, "MAXIMUM", M.mul(nt, near(ab(x), 5.2, .10), m_(nt, "LESS_THAN", y, -25)), M.mul(nt, near(x, 0, .08), m_(nt, "LESS_THAN", y, -25), m_(nt, "LESS_THAN", m_(nt, "FRACT", M.mul(nt, y, .16)), .55))); am = m_(nt, "MAXIMUM", ring, hz)
            c = M.mix(nt, M.mul(nt, am, worn, .92), c, (.46, .20, .028)); c = M.mix(nt, M.mul(nt, ln, worn, .9), c, (.50, .48, .43)); r = M.mix(nt, M.mul(nt, m_(nt, "MAXIMUM", am, ln), worn, .5), r, .45)
            burn = M.mul(nt, M.ramp(nt, M.plus(nt, R, M.mul(nt, M.noise(nt, W, .3, 5, .7), 16)), 26, 13), .85); c = M.mix(nt, burn, c, (.020, .017, .015))
            tr = M.mul(nt, M.ramp(nt, M.noise(nt, W, 2.1, 5, .6, 0, (1, .05, 1)), .55, .72), M.mul(nt, M.ramp(nt, ab(m_(nt, "SUBTRACT", ab(m_(nt, "SUBTRACT", x, 9)), 1.0)), .16, .34, 1, 0), .8)); c = M.mix(nt, tr, c, (.018, .017, .016))
            if s.high: return c, r
            # What you only see close by: the stones in the concrete, hairline cracks, oil, a trolley's tyre marks, trodden dirt.
            c = M.mix(nt, 1., c, M.ramp(nt, M.noise(nt, W, 95, 3, .7), .30, .70, .62, 1.30), "MULTIPLY"); st = M.ramp(nt, M.voronoi(nt, W, 46), .10, .16, 1, 0); c = M.mix(nt, M.mul(nt, st, M.ramp(nt, M.noise(nt, W, 9, 2), .5, .62), .5), c, (.30, .28, .25))
            hc = M.ramp(nt, M.voronoi(nt, add(nt, "ShaderNodeVectorMath", {0: M.scaled(nt, W, .8), 1: add(nt, "ShaderNodeVectorMath", {0: add(nt, "ShaderNodeTexNoise", {"Vector": W, "Scale": 2.3, "Detail": 5.}).outputs["Color"], 1: (.35, .35, 0)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0], 1., "DISTANCE_TO_EDGE"), .0012, .0045, 1, 0); c = M.mix(nt, M.mul(nt, hc, M.ramp(nt, M.noise(nt, W, .5, 3), .48, .56), .8), c, (.020, .018, .016))
            oil = M.mul(nt, M.ramp(nt, M.noise(nt, W, 1.15, 5, .62, .6), .60, .70), .62); c = M.mix(nt, oil, c, (.030, .027, .024)); r = M.mix(nt, oil, r, .24)
            for q0, x0, y0 in ((.42, 1.1, -34.2), (-.30, -.9, -33.0), (1.25, .4, -36.4)):
                cs, sn = math.cos(q0), math.sin(q0); u = M.plus(nt, M.mul(nt, x, cs), M.mul(nt, y, sn), -(x0 * cs + y0 * sn), M.mul(nt, m_(nt, "SINE", M.mul(nt, y, .5)), .22)); v = M.plus(nt, M.mul(nt, x, -sn), M.mul(nt, y, cs)); w = ab(m_(nt, "SUBTRACT", ab(u), .42)); band = M.ramp(nt, w, .055, .068, 1, 0); tread = m_(nt, "LESS_THAN", m_(nt, "FRACT", M.plus(nt, M.mul(nt, v, 21), M.mul(nt, w, 14))), .62); c = M.mix(nt, M.mul(nt, band, tread, M.ramp(nt, M.noise(nt, W, 1.4, 6, .7), .42, .60), .62), c, (.022, .021, .020))
            return c, r
        m = M.surf("concrete", tint="#7f817c", size=7. if s.high else 1.6, dirt=.16 if s.high else .34, wet=.22 if s.high else .40, extra=lines, pool=.045 if s.high else .17); b = s.b("slab"); b.sheet(m, [(-95, -95, 0), (95, -95, 0), (95, 95, 0), (-95, 95, 0)]); b.done()
    def mount(s):
        b, r = s.b("mount"), s.r; z = 9.2
        for k in range(24):          # the ring he could walk under
            a0, a1 = 2 * math.pi * k / 24, 2 * math.pi * (k + 1) / 24; a = (a0 + a1) / 2; q = math.degrees(a); b.box("grey", (7.0 * math.cos(a), 7.0 * math.sin(a), z + .95), (3.0, 1.98, 1.9), (0, 0, q), .06); b.box("dark", (8.56 * math.cos(a), 8.56 * math.sin(a), z + .95), (.12, 1.7, 1.3), (0, 0, q), .03); b.box("steel", (8.64 * math.cos(a0), 8.64 * math.sin(a0), z + .95), (.2, .22, 1.9), (0, 0, math.degrees(a0)), .03)
            [b.cyl("steel", (8.60 * math.cos(a) - i * math.sin(a), 8.60 * math.sin(a) + i * math.cos(a), z + .95 + j), .05, .07, rot=(0, 90, q), seg=6) for i in (-.7, 0, .7) for j in (-.5, .5)]
            if k % 2: b.box("red", (5.75 * math.cos(a), 5.75 * math.sin(a), z + 2.6), (1.2, .55, 1.7), (0, -14, q), .08); b.cyl("silver", (6.5 * math.cos(a), 6.5 * math.sin(a), z + 1.8), .14, 1.5, rot=(0, -28, q), seg=20); b.box("steel", (4.98 * math.cos(a), 4.98 * math.sin(a), z + 3.55), (.5, .7, .4), (0, 0, q), .05)          # clamps
            b.cyl("steel", (9.35 * math.cos(a), 9.35 * math.sin(a), z + .25), .10, .55, .06, rot=(0, 155, q), seg=14)          # water
        for zz, rr, w in ((z + .3, 9.35, .20), (z + 1.55, 9.05, .11), (z + 1.2, 9.05, .07)): b.pipe("teal" if w > .15 else "steel", [(rr * math.cos(2 * math.pi * i / 96), rr * math.sin(2 * math.pi * i / 96), zz) for i in range(97)], w, 16)
        for k in range(6):
            a = 2 * math.pi * (k + .5) / 6; q = math.degrees(a); f, t = Vector((10.4 * math.cos(a), 10.4 * math.sin(a), 0)), Vector((7.2 * math.cos(a), 7.2 * math.sin(a), z)); b.cyl("conc", f, 1.75, 1.5, 1.55, seg=8); b.pipe("grey", [f + Vector((0, 0, 1.4)), t], 1.05, 28); [b.pipe("steel", [f.lerp(t, u) + (t - f).normalized() * o_ for o_ in (0, .22)], 1.14, 28) for u in (.2, .5, .85)]
            [b.cyl("steel", f + Vector((1.45 * math.cos(e), 1.45 * math.sin(e), 1.5)), .07, .16, seg=6) for e in np.arange(12) * math.pi / 6]; g = Vector((-math.sin(a), math.cos(a), 0)); b.pipe("teal", [f + g * 1.2 + Vector((0, 0, .1)), f + g * 1.2 + Vector((0, 0, 2.)), t + g * 1.2 + Vector((0, 0, -.8)), t + g * 1.2 + (f - t).normalized() * 1.2 * Vector((1, 1, 0)).length + Vector((0, 0, .5))], .13, 14); b.box("warm", f + (t - f) * .52 + g * 1.15, (.16, .16, .5), bevel=.02)
        b.cyl("steel", (0, 0, -.02), 7.6, .10, seg=48); [b.cyl("black", (x, y, .06), .11, .03, seg=12) for x in np.arange(-6, 6.1, .75) for y in np.arange(-6, 6.1, .75) if x * x + y * y < 45]; b.cyl("steel", (0, 0, .05), 4.4, 3.4, .5, seg=8)          # the wedge that splits the flame
        P_ = [(11.2 * math.cos(q), 11.2 * math.sin(q), z + 1.9) for q in np.linspace(math.radians(-60), math.radians(240), 40)]; [b.sheet("grate", [(P_[i][0] * .77, P_[i][1] * .77, z + 1.9), (P_[i + 1][0] * .77, P_[i + 1][1] * .77, z + 1.9), P_[i + 1], P_[i]]) for i in range(39)]; rail(b, P_, step=2.2); b.pipe("steel", P_, .09, 8)
        for i in range(26): y0 = -12.6 - i * .42; b.box("grate", (-3.4, y0, 10.9 - i * .425), (1.7, .40, .05), bevel=0); b.box("steel", (-3.4, y0 - .2, 10.9 - i * .425), (1.7, .03, .09), bevel=0)          # stairs down to the crew
        for x in (-4.3, -2.5): b.beam("grey", (x, -12.4, 10.8), (x, -23.7, -.1), .10, .34, .02); [b.pipe("amber", [(x, -12.4, 10.8 + h), (x, -23.6, h - .1)], .026, 8) for h in (1.1, .6)]; [b.pipe("amber", [(x, -12.6 - i * 1.05, 10.6 - i * 1.063), (x, -12.6 - i * 1.05, 11.8 - i * 1.063)], .022, 8) for i in range(11)]
        for y, h in ((-17.8, 5.6),): [b.beam("grey", (x, y, 0), (x, y, h), .22, .22) for x in (-4.3, -2.5)]
        b.done(); [build.text("PAD 7", s.m["white"], (0, -8.70, z + 1.0), 1.15, (90, 0, 0), .02)]
    def tower(s):
        """One floor, eighteen times; lift, stairs, four arms with hoses."""
        T = Vector((16.5, 2., 0)); w, H, N = 4.4, 7.6, 18; src = hidden("floor"); b = s.b("fl")
        for x in (-1, 1):
            for y in (-1, 1): b.box("red", (x * w, y * w, H / 2), (.62, .62, H), bevel=.04); b.box("steel", (x * w, y * w, .1), (.95, .95, .14), bevel=.03)
        for a, c in (((-w, -w), (w, -w)), ((w, -w), (w, w)), ((w, w), (-w, w)), ((-w, w), (-w, -w))): b.beam("red", (*a, 0), (*c, 0), .34, .5, .03); mid = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, H); b.pipe("red", [(*a, .2), mid], .13, 12); b.pipe("red", [(*c, .2), mid], .13, 12); b.beam("steel", ((a[0] * .5 + c[0] * .5), (a[1] * .5 + c[1] * .5), H * .5), (*c, H * .5), .10, .16, .01)
        b.box("grate", (0, 0, .28), (2 * w, 2 * w, .05), bevel=0); rail(b, [(-w, -w, .3), (w, -w, .3), (w, w, .3), (-w, w, .3), (-w, -w, .3)], step=2.2)
        for i in range(18): f = i / 18; b.box("grate", (-1.4 + 4.6 * f - .8, -3.2, .3 + H * f), (.30, 1.0, .04), bevel=0)
        for y in (-3.72, -2.68): b.beam("grey", (-2.2, y, .3), (2.5, y, H + .2), .05, .26, .01); b.pipe("amber", [(-2.2, y, 1.4), (2.5, y, H + 1.3)], .025, 8)
        b.box("dark", (2.4, 2.4, H / 2), (2.3, 2.3, H), bevel=.03); [b.pipe(m, [(x, 4.05, 0), (x, 4.05, H)], r_, 12) for x, r_, m in ((-3.2, .17, "silver"), (-2.7, .12, "teal"), (-2.3, .08, "steel"), (-2.0, .08, "steel"), (-1.6, .14, "white"))]; [b.box("steel", (-2.4, 4.12, z), (2.1, .10, .12), bevel=.01) for z in (1.5, 4., 6.5)]
        for x, y in ((-w + .5, -w - .1), (w - .5, -w - .1), (-w - .1, w - .6), (0, -w - .1)): b.box("dark", (x, y, 3.0), (.55, .16, .22), bevel=.02); b.box("lamp" if x < 1 else "cool", (x, y - .02, 2.87), (.46, .13, .05), bevel=0)
        b.box("dark", (-3.6, .6, .85), (.9, .7, 1.1), bevel=.04); b.box("white", (-3.3, 2., .7), (.7, 1.1, .8), bevel=.04); b.pipe("hose", [(-3.6 + .5 * math.cos(q), -1.4 + .5 * math.sin(q), .36 + .012 * q) for q in np.linspace(0, 18, 60)], .035, 8)
        b.done(src); [instance(src, T + Vector((0, 0, i * H)), (0, 0)[i % 2]) for i in range(N)]; top = N * H; b = s.b("tw"); b.box("grate", T + Vector((0, 0, top + .28)), (2 * w, 2 * w, .06), bevel=0); b.truss("red", T + Vector((0, 0, top)), T + Vector((0, 0, top + 14)), 1.6, 9, .08); b.pipe("steel", [T + Vector((0, 0, top + 14)), T + Vector((0, 0, top + 24))], .10, 10)
        b.truss("amber", T + Vector((5, 0, top + 3)), T + Vector((-13, 0, top + 3)), 1.5, 14, .08); b.box("dark", T + Vector((5.2, 0, top + 2.6)), (2.2, 2., 1.8), bevel=.08); b.cable("rubber", T + Vector((-12, 0, top + 2.4)), T + Vector((-12, 0, top - 5)), 0, .05); b.ball("red", T + Vector((-12, 0, top - 5.4)), .5, seg=16)
        for z in (top + 24.2, top + 14.2): b.ball("beacon", T + Vector((0, 0, z)), .28, seg=12)
        for j, (z, big) in enumerate(((22.8, 1), (45.6, 0), (68.4, 0), (98.8, 1), (121.6, 0))):          # arms
            R_ = R1 if z < 91 else R2; e = Vector((R_ + .35, 1.2, z + 1.5)); a = T + Vector((-w, -.8, z - T.z + 1.5)); b.truss("grey", a, e, 1.9 if big else 1.4, 6, .075); b.box("grate", ((a.x + e.x) / 2, .2, z + .60), (a.x - e.x, 1.6, .05), bevel=0); rail(b, [(a.x, -.8, z + .6), (e.x + .5, -.8, z + .6)], step=1.6); b.box("white", e + Vector((-.1, -.6, 0)), (.7, 2.0, 2.0), bevel=.10); b.box("red", e + Vector((.35, -.6, 0)), (.3, 2.3, 2.3), bevel=.05)
            for k in range(4 if big else 3): b.cable("hose" if k % 2 else "rubber", a + Vector((.3, -.9 + k * .45, -.8)), e + Vector((.3, -1.3 + k * .4, -.9)), 1.5 + .5 * k + .3 * (j % 2), .11 - .02 * (k % 2), 22)
            b.box("lamp", ((a.x + e.x) / 2, -.85, z + 2.7), (1.2, .14, .10), bevel=0)
        b.done()
    def tanks(s):
        b = s.b("tk")
        for x, y, r_ in ((-46, 26, 7.2), (-64, 34, 7.2)):
            b.ball("white", (x, y, 11), r_, seg=64); [b.pipe("steel", [(x + 6.3 * math.cos(q), y + 6.3 * math.sin(q), 0), (x + 7.1 * math.cos(q), y + 7.1 * math.sin(q), 10.5)], .30, 14) for q in np.arange(10) * math.pi / 5]; b.pipe("teal", [(x + (r_ + .03) * math.cos(q), y + (r_ + .03) * math.sin(q), 11) for q in np.linspace(0, 2 * math.pi, 65)], .16, 10); ring_ = [(x + 1.7 * math.cos(q), y + 1.7 * math.sin(q), 18.) for q in np.linspace(0, 2 * math.pi, 17)]; rail(b, ring_, step=1.); b.box("lamp", (x, y, 19.4), (.3, .3, .2), bevel=0)
            for i in range(44): q = -2.2 + i * .045; b.box("steel", (x + (r_ + .8) * math.cos(q), y + (r_ + .8) * math.sin(q), .4 + i * .41), (.9, .32, .05), (0, 0, math.degrees(q)), 0)
        for k, (x, y) in enumerate(((-37, 8), (-37, 1.2), (-37, -5.6))): b.cyl("white" if k != 1 else "teal", (x - 9, y, 3.6), 2.4, 18, rot=(0, 90, 0), seg=48); [b.ball("white" if k != 1 else "teal", (x + e, y, 3.6), 2.39, .55 if False else 1., 40) for e in (-9, 9)]; [b.box("conc", (x + e, y, .8), (1.1, 4., 1.6), bevel=.05) for e in (-5.5, 5.5)]; b.pipe("silver", [(x + 7, y, 6.0), (x + 7, y, 7.4), (x + 13, y, 7.4), (x + 13, y, .7), (-12, y * .5, .7)], .20, 14); b.pipe("steel", [(x + 4, y, 6.0), (x + 4, y, 6.9), (x + 12.4, y, 6.9), (x + 12.4, y, .4), (-12, y * .5 - .7, .4)], .10, 12); [b.box("grey", (xx, y * .5 + (y * .5) * (-xx - 12) / 12, .2), (.2, 1.5, .4)) for xx in (-14, -18, -22)]
        b.done()
    def masts(s):
        """Light masts: far ones at the corners, small ones on trailers between the crew."""
        s.lamps = []; b = s.b("ma")
        for x, y, h in ((-52, -50, 34), (52, -46, 34), (56, 46, 38), (-50, 60, 38)):
            for q in range(3): e = 2 * math.pi * q / 3; b.pipe("grey", [(x + 1.6 * math.cos(e), y + 1.6 * math.sin(e), 0), (x + .5 * math.cos(e), y + .5 * math.sin(e), h)], .10, 10)
            for i in range(17):
                z, z2 = h * i / 17, h * (i + 1) / 17; r_ = lambda v: 1.6 - 1.1 * v / h; [b.pipe("grey", [(x + r_(z) * math.cos(2 * math.pi * q / 3), y + r_(z) * math.sin(2 * math.pi * q / 3), z), (x + r_(z2) * math.cos(2 * math.pi * (q + 1) / 3), y + r_(z2) * math.sin(2 * math.pi * (q + 1) / 3), z2)], .04, 6) for q in range(3)]
            yaw = math.degrees(math.atan2(y, x)) + 90; b.place((x, y, h), (0, 0, yaw)); b.box("dark", (0, 0, 1.4), (6.4, .3, 3.4), bevel=.05); [(b.cyl("dark", (i * 1.02, -.02, .35 + j * 1.05), .42, .5, .47, rot=(90 + 24, 0, 0), seg=24), b.cyl("lamp", (i * 1.02, -.485, .35 + j * 1.05 - .205), .40, .02, rot=(90 + 24, 0, 0), seg=24)) for i in range(-2, 4) for j in range(3)] if False else [(b.cyl("dark", (i * 1.02 - .5, .0, .35 + j * 1.05), .42, .45, .47, rot=(66, 0, 0), seg=24), b.cyl("lamp", (i * 1.02 - .5, -.42, .35 + j * 1.05 + .19), .41, .03, rot=(66, 0, 0), seg=24)) for i in range(-2, 4) for j in range(3)]; b.place(); s.lamps.append((x, y, h + 1.4))
        for x, y, h in ((-70, 70, 150), (72, 78, 150)): b.truss("grey", (x, y, 0), (x, y, h), 3., 26, .12); b.pipe("white", [(x, y, h), (x, y, h + 22)], .35, 12); b.ball("beacon", (x, y, h + 22.4), .5, seg=10); b.ball("beacon", (x, y, h * .5), .4, seg=10); [b.cable("steel", (x, y, h + 20), (x * q, -90, 3), 22, .04, 30) for q in (1.2,)]
        b.done()
    def trailer(s, b, x, y, yaw):
        b.place((x, y, 0), (0, 0, yaw)); b.box("amber", (0, 0, .85), (2.2, 1.25, .95), bevel=.05); b.box("dark", (0, -.64, .85), (1.3, .03, .5), bevel=.01); [b.box("black", (-.45 + i * .15, -.66, .85), (.05, .02, .4), bevel=0) for i in range(7)]; [b.cyl("rubber", (i, .72, .33), .33, .20, rot=(90, 0, 0), seg=28) for i in (-.3,)]; [b.cyl("rubber", (-.3, -.52, .33), .33, .20, rot=(90, 0, 0), seg=28)]; b.pipe("steel", [(1.1, 0, .5), (2.0, 0, .45)], .05, 10); [b.pipe("steel", [(i, j, .5), (i, j * 1.9, .06)], .04, 8) for i in (-.95, .95) for j in (-.6, .6)]
        b.pipe("steel", [(-.7, 0, 1.3), (-.7, 0, 4.2)], .075, 12); b.pipe("silver", [(-.7, 0, 4.1), (-.7, 0, 7.0)], .05, 12); b.box("dark", (-.7, 0, 7.0), (1.9, .08, .08), bevel=.01); [(b.box("dark", (-1.35 + i * 1.3, -.08, 7.0 + j), (.62, .26, .44), (-20, 0, 0), .03), b.box("lamp", (-1.35 + i * 1.3, -.222, 6.96 + j), (.54, .02, .36), (-20, 0, 0), 0)) for i in (0, 1) for j in (-.32, .32)]; b.cable("rubber", (-.7, .1, 6.8), (-.4, .3, 1.3), -.05, .018); b.place()
    def truck(s, b, x, y, yaw, kind="box", cab="teal"):
        """A plain lorry, van or tanker; lamps on, mud on the sills."""
        b.place((x, y, 0), (0, 0, yaw)); L = 7.6 if kind != "van" else 5.2; wheel = lambda px, py: (b.cyl("rubber", (px, py + (.14 if py < 0 else -.14) * 0 + .15, .48), .48, .30, rot=(90, 0, 0), seg=36), b.cyl("silver", (px, py + (.16 if py > 0 else -.155), .48), .27, .02, rot=(90 if py < 0 else -90, 0, 0), seg=24), [b.cyl("dark", (px + .17 * math.cos(q), py + (.18 if py > 0 else -.17), .48 + .17 * math.sin(q)), .025, .02, rot=(90 if py < 0 else -90, 0, 0), seg=6) for q in np.arange(6) * math.pi / 3])
        front = L / 2
        if kind == "van":
            P_ = [(-2.6, .55), (2.6, .55), (2.6, 1.15), (1.9, 1.35), (1.15, 2.25), (-2.5, 2.3), (-2.6, 2.1)]; v = [(px, py, pz) for py in (-.98, .98) for px, pz in P_]; k = len(P_); b.add(cab, v, [tuple(range(k - 1, -1, -1)), tuple(range(k, 2 * k))] + [(i, (i + 1) % k, (i + 1) % k + k, i + k) for i in range(k)], .09); b.sheet("glass", [(1.88, -.82, 1.41), (1.88, .82, 1.41), (1.20, .80, 2.18), (1.20, -.80, 2.18)]); [b.box("glass", (.72, e * .985, 1.72), (.85, .02, .58), bevel=.008) for e in (-1, 1)]; [b.box("dark", (px, e * .99, 1.4), (.012, .01, 1.5), bevel=0) for px in (.2, -1.1) for e in (-1, 1)]; ws = (-1.7, 1.65)
        else:
            b.box("dark", (-.4, 0, .82), (L - .4, .85, .26), bevel=.02); b.box(cab, (2.75, 0, 1.65), (2.0, 2.3, 1.75), bevel=.12); b.box(cab, (2.45, 0, 2.7), (1.3, 2.2, .5), (0, 8, 0), .10); b.sheet("glass", [(3.765, -1.0, 1.75), (3.765, 1.0, 1.75), (3.765, .95, 2.42), (3.765, -.95, 2.42)]); [b.box("glass", (2.95, e * 1.155, 2.02), (.95, .02, .66), bevel=.01) for e in (-1, 1)]; [b.box("black", (3.35, e * 1.38, 2.05), (.10, .22, .46), bevel=.03) for e in (-1, 1)]; [b.box("black", (3.78, 0, 1.0 + j * .11), (.03, 1.4, .05), bevel=.008) for j in range(5)]; ws = (-2.7, -1.6, 2.6)
            if kind == "box": b.box("white", (-1.25, 0, 2.4), (5.4, 2.42, 2.75), bevel=.05); [b.box("silver", (-1.25 + e * 2.68, f * 1.2, 2.4), (.10, .10, 2.8), bevel=.02) for e in (-1, 1) for f in (-1, 1)]; [b.box("silver", (-1.25 + i, e * 1.215, 2.4), (.03, .015, 2.6), bevel=0) for i in np.arange(-2.2, 2.3, .55) for e in (-1, 1)]
            else: b.cyl("silver", (-4.0, 0, 2.15), 1.15, 5.5, rot=(0, 90, 0), seg=48); [b.pipe("steel", [(px, 1.17 * math.cos(q), 2.15 + 1.17 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 41)], .03, 8) for px in (-3.4, -2.2, -1., .2, 1.2)]; b.box("grate", (-1.2, 0, 3.36), (4.6, .6, .04), bevel=0); [b.pipe("hose", [(-3.9, .5, 1.0), (-4.5, .6, .5), (-5.4, 1.2, .08), (-7.2, 2.4, .08), (-9, 2., .08)], .09, 12)]
        f = {"van": 2.62}.get(kind, 3.79); [b.box("lamp" if kind != "van" else "cool", (f, e * .78, .98), (.03, .34, .16), bevel=.01) for e in (-1, 1)]; [b.box("beacon" if False else "red", (-L / 2 - .05, e * .85, .95), (.03, .2, .2), bevel=.005) for e in (-1, 1)]; b.box("black", (f - .02, 0, .56), (.14, 1.9 if kind == "van" else 2.3, .22), bevel=.03); [wheel(px, e * (.86 if kind == "van" else 1.0)) for px in ws for e in (-1, 1)]
        b.cyl("warm", (1.0 if kind == "van" else 2.5, 0, 2.3 if kind == "van" else 2.95), .11, .15, seg=16); b.place()
    def clutter(s):
        b, r = s.b("cl"), s.r
        for a in ((-15.5, -46, 160), (17.5, -43, 196), (-23, -27, 118), (22, -24, 235)): s.trailer(b, *a)
        for a in ((-11, -62, 78, "box", "teal"), (-19.5, -58, 96, "tank", "white"), (12, -64, 84, "box", "amber"), (22, -58, 118, "van", "white"), (-29, -44, 60, "van", "teal"), (30, -38, 152, "tank", "teal"), (-24, -14, 20, "van", "white"), (28, -10, 200, "box", "teal")): s.truck(b, *a)
        def cone(x, y): b.box("black", (x, y, .02), (.36, .36, .035), (0, 0, r.uniform(0, 90)), .01); b.cyl("amber", (x, y, .035), .13, .30, .075, seg=20); b.cyl("white", (x, y, .335), .074, .11, .054, seg=20); b.cyl("amber", (x, y, .445), .054, .17, .02, seg=20)
        def case(x, y, q, c="white", k=1.): b.place((x, y, 0), (0, 0, q)); b.box(c, (0, 0, .25 * k), (.95 * k, .58 * k, .46 * k), bevel=.04); b.box("black", (0, 0, .36 * k), (.965 * k, .595 * k, .02), bevel=0); [b.box("silver", (i * k, -.30 * k, .35 * k), (.10 * k, .025, .10 * k), bevel=.006) for i in (-.28, .28)]; [b.box("black", (i * .44 * k, j * .26 * k, .25 * k), (.10 * k, .09 * k, .48 * k), bevel=.02) for i in (-1, 1) for j in (-1, 1)]; b.pipe("black", [(-.12, -.31 * k, .24 * k), (-.10, -.35 * k, .24 * k), (.10, -.35 * k, .24 * k), (.12, -.31 * k, .24 * k)], .012, 8); b.place()
        [cone(x + r.normal(0, .2), y + r.normal(0, .2)) for x, y in ((-5.2, -27), (-5.3, -33), (5.2, -29.5), (5.3, -36), (5.1, -44), (-5.1, -41), (9, -25), (-9.5, -24.5))]; cone(4.4, -31.2)
        for x, y, q, c, k in ((3.4, -34.6, 24, "white", 1.), (4.3, -34.1, -8, "teal", .8), (3.7, -34.3, 40, "amber", .55), (-4.6, -35.4, 70, "teal", 1.1), (-6.4, -30.2, 12, "white", 1.2), (-7.4, -30.6, 30, "amber", .9), (8.2, -39.5, -20, "white", 1.3), (9.6, -39.2, 5, "teal", 1.1), (-8.6, -43.6, 50, "white", 1.2)): case(x, y, q, c, k)
        for x, y, q in ((-7.8, -36.8, 12), (7.4, -32.6, -20), (-11.5, -34, 60)):          # folding tables with laptops and papers
            b.place((x, y, 0), (0, 0, q)); b.box("white", (0, 0, .78), (1.9, .8, .045), bevel=.012); [b.pipe("steel", [(i * .8, j * .3, .76), (i * .72, j * .33, .02)], .018, 8) for i in (-1, 1) for j in (-1, 1)]
            for i, e in ((-.45, 8), (.4, -14)): c_, s_ = math.cos(math.radians(e)), math.sin(math.radians(e)); b.box("dark", (i, 0, .815), (.36, .25, .02), (0, 0, e), .006); b.box("dark", (i - .155 * s_, .155 * c_, .92), (.36, .012, .235), (-14, 0, e), .005); b.box("cool" if i < 0 else "win", (i - .148 * s_, .148 * c_, .92), (.33, .012, .205), (-14, 0, e), 0)
            [b.box(s.m["white"], (r.uniform(-.85, .85), r.uniform(-.3, .3), .806 + .001 * j), (.21, .297, .0012), (0, 0, r.uniform(-50, 50)), 0) for j in range(7)]; b.cyl("amber", (.85, -.2, .80), .04, .10, seg=20); b.cyl("teal", (-.05, -.25, .80), .035, .20, seg=20); b.box("black", (.75, .22, .85), (.08, .05, .10), bevel=.01); b.place()
        for k in range(s.cables):          # cables and hoses on the ground
            a = r.uniform(-24, 24); p0 = Vector((a, r.uniform(-20, -13), 0)); p1 = Vector((a * r.uniform(.5, 1.5) + r.uniform(-6, 6), r.uniform(-60, -34), 0)); rr = r.choice([.014, .022, .035, .06]); pts = [p0.lerp(p1, j / 40) + Vector((1.1 * math.sin(j * .31 + k) + .4 * math.sin(j * .83 + 2 * k), .3 * math.sin(j * .5 + k), rr)) for j in range(41)]; b.pipe("rubber" if k % 4 else "hose", pts, rr, 10)
        for x0, y0 in ((-2.8, -29.4), (6.5, -36.8)): b.pipe("rubber", [(x0 + (.55 + .02 * math.sin(q * 2.3)) * math.cos(q), y0 + (.55 + .03 * math.cos(q * 1.7)) * math.sin(q), .05 + .075 * q / 6.28) for q in np.linspace(0, 26, 200)], .034, 10)
        for i, x in enumerate(np.arange(-27, 28, 2.6)):          # a fence line with tape and signs behind the crew
            if abs(x) < 6: continue
            y = -49.5 + .4 * math.sin(i * 1.7); b.place((x, y, 0), (0, 0, r.uniform(-7, 7))); b.box("white" if i % 2 else "amber", (0, 0, .92), (2.2, .05, .26), bevel=.01); b.box("white", (0, 0, .52), (2.2, .04, .12), bevel=.01); [b.box("dark", (j, 0, .5), (.06, .42 if False else .06, 1.0), bevel=.008) for j in (-1., 1.)]; [b.box("dark", (j, 0, .03), (.09, .7, .05), bevel=.01) for j in (-1., 1.)]; [b.box("red", (-.8 + j * .4, -.028, .92), (.16, .004, .25), (0, 32, 0), 0) for j in range(5)]; b.place()
        for x, y, q in ((-12.6, -28.6, 25), (12.2, -27.4, -30), (-3.7, -46., 170)): b.place((x, y, 0), (0, 0, q)); [b.pipe("steel", [(i, 0, 0), (i, 0, 2.0)], .025, 8) for i in (-.4, .4)]; b.box("amber", (0, -.03, 1.65), (1.1, .02, .66), bevel=.006); b.box("black", (0, -.045, 1.65), (1.02, .006, .58), bevel=0); b.box("amber", (0, -.05, 1.65), (.98, .006, .54), bevel=0); b.place(); build.text("KEEP CLEAR", s.m["black"], (x + .056 * math.sin(math.radians(q)), y - .056 * math.cos(math.radians(q)), 1.72), .135, (90, 0, q)); build.text("PAD 7", s.m["black"], (x + .056 * math.sin(math.radians(q)), y - .056 * math.cos(math.radians(q)), 1.53), .12, (90, 0, q))
        b.done()
        # Gravel, screws, scraps of tape, dead leaves.
        kn = []; q_ = np.random.default_rng(5)
        for i, (mt, sq) in enumerate(((s.m["conc"], .7), (s.m["conc"], .5), (s.m["black"], .3), (s.m["steel"], .4))):
            bb = Build("peb", s.m); bb.ball(mt, (0, 0, 0), 1, sq, 8); o = bb.done()[0]; me = o.data; v = np.array([p.co for p in me.vertices]); v *= 1 + q_.normal(0, .16, (len(v), 1)); me.vertices.foreach_set("co", v.ravel().astype(np.float32)); o.modifiers.clear(); kn.append(o)
        n_ = 5200; P_ = np.stack([q_.normal(0, 11, n_), -33 + q_.normal(0, 9, n_), np.full(n_, .003)], 1); S_ = q_.gamma(1.6, .0045, n_) + .002; scatter("grit", kn, P_, np.stack([q_.uniform(-.4, .4, n_), q_.uniform(-.4, .4, n_), q_.uniform(0, 6.28, n_)], 1), S_, q_.choice(4, n_, p=[.45, .35, .12, .08]))
    def land(s):
        """What lies behind: grass, road with traffic, halls, water tower, trees, hills, a town."""
        r = np.random.default_rng(7); b = s.b("ld"); g, nt = M.new("marsh"); W = M.pos(nt); c = M.mix(nt, M.ramp(nt, M.noise(nt, W, .02, 6, .65), .35, .65), (.060, .095, .045, 1), (.17, .15, .075, 1)); c = M.mix(nt, M.ramp(nt, M.noise(nt, W, .6, 6, .7), .35, .7), c, (.045, .055, .030, 1)); wa = M.ramp(nt, M.noise(nt, W, .011, 5, .55, .5), .60, .615); c = M.mix(nt, wa, c, (.006, .010, .012, 1)); M.out(nt, M.bsdf(nt, c, M.mix(nt, wa, .85, .06), 0, .5, M.bump(nt, M.noise(nt, W, 1.4, 6, .7), .22, M.inv(nt, wa) if False else .6)))
        me = bpy.data.meshes.new("land"); N_ = 90; q = np.concatenate([-np.geomspace(3600, 95.5, N_ // 2), np.linspace(-60, 60, 6), np.geomspace(95.5, 3600, N_ // 2)]); X, Y = np.meshgrid(q, q); rr = np.hypot(X, Y); nz = sum(np.sin(X * k + a) * np.cos(Y * k * 1.13 + a * 2.1) / (i + 1) for i, (k, a) in enumerate(((.0021, .4), (.0047, 1.9), (.011, 3.1), (.023, .7)))); Z = -.35 + np.clip((rr - 900) / 2200, 0, 1) ** 1.5 * (70 + 62 * nz); k = len(q); me.from_pydata(np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), [], [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(k - 1) for j in range(k - 1)]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(g); link(bpy.data.objects.new("land", me))
        # The big hall, doors open, and its small neighbours.
        for x, y, q, w, d, h, c_, open_ in ((-170, 260, 18, 88, 70, 92, "white", 1), (120, 300, -20, 70, 46, 26, "teal", 0), (190, 210, -40, 60, 40, 18, "grey", 0), (-150, -260, 12, 74, 34, 22, "white", 1), (70, -190, -14, 60, 30, 16, "teal", 1), (170, -120, 40, 54, 30, 20, "grey", 0), (-190, -90, -60, 60, 34, 24, "white", 0), (-240, 60, -80, 50, 40, 30, "grey", 1)):
            q0 = q + (180 if y > 0 else 0) * 0; b.place((x, y, 0), (0, 0, q0)); b.box(c_, (0, 0, h / 2), (w, d, h), bevel=.2); f = -1 if y > 0 else 1; [b.box("dark", (i, f * d / 2, h / 2), (.5, .5, h), bevel=.03) for i in np.arange(-w / 2 + 2, w / 2, 5.5)]; b.box("dark", (0, 0, h + .5), (w + 1, d + 1, 1), bevel=.1); [b.box("grey", (r.uniform(-w * .4, w * .4), r.uniform(-d * .3, d * .3), h + 2), (r.uniform(2, 6), r.uniform(2, 5), r.uniform(1.5, 4)), bevel=.1) for _ in range(6)]
            if open_: b.box("win", (w * .1, f * (d / 2 + .3), h * .40), (w * .22, .3, h * .8), bevel=0); [b.box("dark", (w * .1, f * (d / 2 + .5), h * .8 * j / 7), (w * .22, .3, .5), bevel=0) for j in range(1, 7)]
            [b.box("win" if r.random() < .55 else "glass", (i, f * (d / 2 + .15), z), (2.2, .3, 1.3), bevel=0) for i in np.arange(-w / 2 + 4.7, w / 2 - 3, 5.5) for z in np.arange(4, min(h - 2, 20), 4.5) if not (open_ and abs(i - w * .1) < w * .13)]; [b.box("lamp", (i, f * (d / 2 + .6), h * .93), (1.2, .4, .3), bevel=0) for i in np.arange(-w / 2 + 6, w / 2, 16)]
        b.place(); x, y = -92, 128; [b.pipe("white", [(x + 7 * math.cos(q), y + 7 * math.sin(q), 0), (x + 5 * math.cos(q), y + 5 * math.sin(q), 34)], .45, 12) for q in np.arange(6) * math.pi / 3]; b.ball("white", (x, y, 40), 10.5, .72, 48); b.pipe("teal", [(x + 10.55 * math.cos(q), y + 10.55 * math.sin(q), 40) for q in np.linspace(0, 6.283, 65)], .5, 10); b.ball("beacon", (x, y, 48.4), .5, seg=10)
        b.place((88, 118, 0), (0, 0, 30)); b.cyl("grey", (0, 0, 0), 2.2, 8, 1.6, seg=24); [b.add("white", [(rr_ * 9 * math.cos(2 * math.pi * k_ / 40), -rr_ ** 2 * 3.4 * .0 + 9.5 * 0 + (rr_ ** 2) * 3.2 * -1 * -.0 + rr_ * 9 * math.sin(2 * math.pi * k_ / 40) * .72, 11 + rr_ ** 2 * 2.6 + rr_ * 9 * math.sin(2 * math.pi * k_ / 40) * .69) for rr_ in np.linspace(.05, 1, 9) for k_ in range(40)], [(i * 40 + j, i * 40 + (j + 1) % 40, (i + 1) * 40 + (j + 1) % 40, (i + 1) * 40 + j) for i in range(8) for j in range(40)], 0, True)]; b.place()
        # The road with lamps; the town as lights.
        for i in range(30): y = -100 - i * 26; x = 34 * math.sin(i * .21); [b.pipe("grey", [(x + e * 7, y, 0), (x + e * 7, y, 8.5), (x + e * 5.4, y, 9.2)], .09, 6) for e in (-1, 1)]; [b.box("warm", (x + e * 5.1, y, 9.15), (.7, .3, .12), bevel=0) for e in (-1, 1)]
        for i in range(900): a = r.uniform(0, 6.283); d = r.uniform(900, 1900); b.box(r.choice(["warm", "lamp", "cool"], p=[.6, .3, .1]), (d * math.cos(a), d * math.sin(a), r.gamma(2., 3.) + 2 + max(0, (d - 1000) * .012)), (r.uniform(.7, 1.9),) * 3, bevel=0)
        v = [(34 * math.sin(i * .21 * 26 / 26) + e * 6, -95 - i * 26, -.2) for i in range(32) for e in (-1, 1)]; b.sheet(M.surf("concrete", tint="#3a3d3e", size=2., dirt=.5, wet=.4), v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(31)]); b.done()
        # A ring road and a road north, with lamps and their pools of light; a car park; lit yards.
        pl, nt = M.new("pool"); W = M.xyz(nt, M.pos(nt, "uv")); rr_ = m_(nt, "SQRT", M.plus(nt, m_(nt, "POWER", m_(nt, "SUBTRACT", W[0], .5), 2), m_(nt, "POWER", m_(nt, "SUBTRACT", W[1], .5), 2))); fall = m_(nt, "POWER", M.ramp(nt, rr_, .5, .0), 2.2); M.out(nt, add(nt, "ShaderNodeAddShader", {0: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 1: add(nt, "ShaderNodeEmission", {0: (1, .70, .38, 1), 1: M.mul(nt, fall, .55)}).outputs[0]}).outputs[0]); V, F, U = [], [], []; yard = Build("yard", s.m); road = M.surf("concrete", tint="#4a4c4b", size=5., dirt=.3)
        def way(pts, w):
            pts = [Vector((*q, .0)) for q in pts]; v = []
            for i, q in enumerate(pts): d_ = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); v += [(q.x - d_.y * w, q.y + d_.x * w, -.12), (q.x + d_.y * w, q.y - d_.x * w, -.12)]
            yard.sheet(road, v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)])
            for i in range(0, len(pts), 2):
                q = pts[i]; d_ = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); e = 1 if i % 4 else -1; c_ = q + Vector((-d_.y, d_.x, 0)) * e * (w + .8); yard.pipe("grey", [c_, c_ + Vector((0, 0, 8.4))], .09, 6); yard.box("warm", c_ + Vector((d_.y * e, -d_.x * e, 0)) * 1.2 + Vector((0, 0, 8.4)), (.9, .9, .16), bevel=0); k_ = len(V); o_ = c_ + Vector((d_.y * e, -d_.x * e, 0)) * 1.2; V.extend([(o_.x + a_ * 13, o_.y + b_ * 13, .02) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); F.append((k_, k_ + 1, k_ + 2, k_ + 3)); U.extend([0, 0, 1, 0, 1, 1, 0, 1])
        way([(142 * math.cos(q), 142 * math.sin(q)) for q in np.linspace(math.radians(-48), math.radians(228), 78)], 4.2); way([(30 * math.sin(i * .2) + i * 3, 142 + i * 13) for i in range(48)], 4.); way([(142 + i * 12, 40 + 22 * math.sin(i * .17)) for i in range(40)], 3.6); way([(-142 - i * 12, -30 + 26 * math.sin(i * .15)) for i in range(36)], 3.6)
        for x0, y0, nx, ny in ((64, 168, 15, 4), (182, 96, 11, 3), (-120, 178, 12, 3)):
            yard.sheet(road, [(x0 - 4, y0 - 5, -.10), (x0 + nx * 3 + 1, y0 - 5, -.10), (x0 + nx * 3 + 1, y0 + ny * 7 + 2, -.10), (x0 - 4, y0 + ny * 7 + 2, -.10)])
            for i in range(nx):
                for j in range(ny):
                    if r.random() < .72: q = r.choice(["white", "teal", "dark", "grey", "amber"], p=[.4, .15, .2, .2, .05]); yard.box(q, (x0 + i * 3, y0 + j * 7, .65), (1.8, 4.2, .8), bevel=.15); yard.box("glass", (x0 + i * 3, y0 + j * 7 - .2, 1.25), (1.5, 2.1, .5), bevel=.15)
            for e_ in (0, 1): k_ = len(V); cx, cy = x0 + nx * (.8 + e_ * 1.4), y0 + ny * 3.; V.extend([(cx + a_ * 17, cy + b_ * 17, .03) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); F.append((k_, k_ + 1, k_ + 2, k_ + 3)); U.extend([0, 0, 1, 0, 1, 1, 0, 1]); yard.pipe("grey", [(cx, cy, 0), (cx, cy, 10)], .12, 8); yard.box("warm", (cx, cy, 10), (1.6, 1.6, .2), bevel=0)
        yard.done(); me = bpy.data.meshes.new("pools"); me.from_pydata(V, [], F); me.uv_layers.new(name="UVMap").data.foreach_set("uv", U); me.materials.append(pl); o_ = link(bpy.data.objects.new("pools", me)); o_.visible_shadow = False
        for k in range(7):          # cars on it
            c_ = Build("car", s.m); c_.box("dark", (0, 0, .7), (1.8, 4.3, .7), bevel=.2); c_.box("glass", (0, .2, 1.25), (1.5, 2.2, .55), bevel=.2); [c_.box("lamp", (e * .6, 2.16, .7), (.35, .04, .18), bevel=0) for e in (-1, 1)]; [c_.box("beacon", (e * .6, -2.16, .75), (.3, .04, .14), bevel=0) for e in (-1, 1)]; os_ = c_.done(); d_ = 1 if k % 2 else -1; y0 = -130 - k * 55; sp = d_ * r.uniform(11, 17)
            for f in (-2, s.n + 2): y = y0 + sp * f / s.fps; u = (-95 - y) / 26; [(setattr(o, "location", (34 * math.sin(u * .21) - d_ * 2.6, y, -.2)), setattr(o, "rotation_euler", (0, 0, 0 if d_ > 0 else math.pi)), o.keyframe_insert("location", frame=f)) for o in os_]
        # Trees: lumpy crowns from many leaf cards, far enough to be shapes.
        lf, nt = M.new("leaf"); c = M.mix(nt, M.rnd(nt), (.016, .034, .014, 1), (.040, .050, .018, 1)); M.out(nt, add(nt, "ShaderNodeMixShader", {0: .3, 1: M.bsdf(nt, c, .8), 2: add(nt, "ShaderNodeBsdfTranslucent", {"Color": (.06, .08, .02, 1)}).outputs[0]}).outputs[0]); kinds_ = []
        for k in range(5):
            nl = 2600; u = r.normal(0, 1, (nl, 3)); u /= np.linalg.norm(u, axis=1)[:, None]; lump = r.normal(0, .42, (9, 3)) * [1, 1, .8]; p = lump[r.integers(0, 9, nl)] + u * r.uniform(.25, .48, nl)[:, None]; p = p * [2.6, 2.6, 2.6 + .5 * k] + [0, 0, 4.6 + .5 * k]; a1 = r.normal(0, 1, (nl, 3)); a1 /= np.linalg.norm(a1, axis=1)[:, None]; a2 = np.cross(a1, u); sz = .24; V = np.stack([p - a1 * sz, p + a2 * sz * .6, p + a1 * sz, p - a2 * sz * .6], 1).reshape(-1, 3); me = bpy.data.meshes.new("tree"); me.from_pydata(V.tolist(), [], [tuple(range(4 * i, 4 * i + 4)) for i in range(nl)]); me.materials.append(lf); t_ = link(bpy.data.objects.new("tree", me)); kinds_.append(t_)
        nt_ = 2600; a = r.uniform(0, 6.283, nt_); d = 150 + r.gamma(1.6, 210, nt_); P_ = np.stack([d * np.cos(a), d * np.sin(a), np.full(nt_, -.5)], 1); ok = (np.sin(P_[:, 0] * .017) * np.cos(P_[:, 1] * .021) + r.normal(0, .3, nt_) > .1) & ~((np.abs(P_[:, 0]) < 55) & (P_[:, 1] < -90)); P_ = P_[ok]; scatter("trees", kinds_, P_, np.stack([np.zeros(len(P_)), np.zeros(len(P_)), r.uniform(0, 6.28, len(P_))], 1), r.uniform(.8, 1.7, len(P_)), r.integers(0, 5, len(P_)))
    def lake(s):
        """Still water south of the pad, with reeds: the whole thing twice."""
        m, nt = M.new("lake"); W = M.pos(nt); h = M.plus(nt, M.noise(nt, W, .5, 4, .5, 0, (1, 2.6, 1)), M.mul(nt, M.noise(nt, W, 2.4, 3, .5, 0, (1, 3., 1)), .22)); M.out(nt, M.bsdf(nt, (.004, .009, .011, 1), .025, 0, .6, M.bump(nt, h, .030, .55))); b = s.b("lk"); b.sheet(m, [(-900, -900, -.12), (900, -900, -.12), (900, -97, -.12), (-900, -97, -.12)])
        for i in range(56): x = -165 + i * 6.; b.pipe("grey", [(x, -96, 0), (x, -96, 2.2)], .05, 6)
        for z in (.5, 1.1, 1.7, 2.2): b.pipe("steel", [(-165, -96, z), (165, -96, z)], .02, 5)
        b.done(); r = np.random.default_rng(11); n = 5200; V, F = [], []; lf, nt = M.new("reed"); M.out(nt, add(nt, "ShaderNodeMixShader", {0: .35, 1: M.bsdf(nt, M.mix(nt, M.noise(nt, M.pos(nt), 3, 3), (.03, .045, .014, 1), (.13, .10, .045, 1)), .6), 2: add(nt, "ShaderNodeBsdfTranslucent", {"Color": (.13, .13, .04, 1)}).outputs[0]}).outputs[0])
        cl = np.stack([r.uniform(-95, 25, 60), r.uniform(-246, -205, 60)], 1); cl = cl[(np.abs(cl[:, 0] + 47 - (cl[:, 1] + 230) * .4) > 5)]
        for i in range(n):
            c = cl[r.integers(len(cl))] + r.normal(0, 1.3, 2); h, w, a, d = r.uniform(.6, 2.3), r.uniform(.010, .022), r.uniform(0, 6.28), r.normal(0, .28, 2); k = len(V)
            for q in (0, .35, .7, 1.): V += [(c[0] + d[0] * h * q * q - math.cos(a) * w * (1.05 - q), c[1] + d[1] * h * q * q - math.sin(a) * w * (1.05 - q), h * q - .15), (c[0] + d[0] * h * q * q + math.cos(a) * w * (1.05 - q), c[1] + d[1] * h * q * q + math.sin(a) * w * (1.05 - q), h * q - .15)]
            F += [(k + 2 * j, k + 2 * j + 1, k + 2 * j + 3, k + 2 * j + 2) for j in range(3)]
        me = bpy.data.meshes.new("reed"); me.from_pydata(V, [], F); me.materials.append(lf); link(bpy.data.objects.new("reed", me))
    def lights(s, key):
        def spot(p, to, e, col, size=70, soft=1.):
            L = bpy.data.lights.new("flood", "SPOT"); L.energy = e * key; L.spot_size = math.radians(size); L.spot_blend = .7; L.shadow_soft_size = soft; L.color = col; o = link(bpy.data.objects.new("flood", L)); o.location = p; o.rotation_euler = (Vector(to) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); return o
        W, C = (1, .90, .74), (.78, .91, 1)
        for (x, y, h), e, col, up in zip(s.lamps, (1., .75, .9, .6), (W, C, W, C), (52, 34, 70, 60)): spot((x, y, h), (0, 0, up), 1500000 * e, col, 74, 1.4); spot((x, y, h), (x * .1, y * .45 - 8, 0), 210000 * e, col, 80, 1.4)
        for x, y, e, col, to in ((-13, -15, 210000, W, (0, 0, 60)), (12.5, -17, 160000, W, (0, 0, 95)), (-24, -30, 420000, W, (0, 0, 122)), (26, -34, 300000, C, (0, 0, 112)), (-15, 12, 130000, C, (0, 0, 80))): spot((x, y, .8), to, e, col, 58 if e < 250000 else 24, .5)          # from below, close
        for x, y, q in ((-15.5, -46, 160), (17.5, -43, 196), (-23, -27, 118), (22, -24, 235)): a = math.radians(q); d = Vector((math.sin(a), -math.cos(a), 0)); spot(Vector((x, y, 7)) + d * .4, Vector((x, y, 0)) + d * 12, 6500, W, 96, .35)
        for z in (3.4, 10) if s.stand else (): L = bpy.data.lights.new("under", "POINT"); L.energy = 2600 * key; L.color = (1, .62, .28); L.shadow_soft_size = .5; o = link(bpy.data.objects.new("under", L)); o.location = (0, -3.0 if z > 5 else -6, z)
