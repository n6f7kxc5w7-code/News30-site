"""The hero set for sports: a full night stadium around one end of the field.

The field: x from -24.4 to 24.4 (sidelines), y from -50 to 50 plus end zones.
The near stand is behind the sideline x = +24.4, so whoever runs to that side
runs towards staff, photographers, boards and people."""
import math, bpy, numpy as np
from mathutils import Vector
import mat as M, folk
from bl import add, math_, srgb
from build import *
HW, STAND = 24.4, 33.0          # half width; where the stands begin
BOARDS = ["VELLUM & OAK", "news30.live", "BRINDLE TEA", "OKTAVE RADIO", "PALOMINO TILES", "news30.live", "HUCKLE BREAD", "TINDERBOX LAMPS"]        # invented names

def lines(nt, x, y):
    """Where the white paint is: sidelines, yard lines, hash marks. A little worn."""
    A, S, L, G = (lambda a: math_(nt, "ABSOLUTE", a)), (lambda a, b: math_(nt, "SUBTRACT", a, b)), (lambda a, b: math_(nt, "LESS_THAN", a, b)), (lambda a, b: math_(nt, "GREATER_THAN", a, b)); yd = .9144; ax, ay = A(x), A(y)
    per = lambda v, p: A(S(math_(nt, "PINGPONG", v, p / 2), 0)); side = M.mul(nt, G(ax, HW), L(ax, HW + 1.83)); five = M.mul(nt, L(per(y, 5 * yd), .055), L(ax, HW), L(ay, 45.8)); one = L(per(y, yd), .05); hsh = M.mul(nt, one, L(ay, 45.8), math_(nt, "MAXIMUM", L(A(S(ax, 2.95)), .30), L(A(S(ax, HW - .55)), .30))); goal = L(A(S(ay, 45.72)), .10)
    return math_(nt, "MINIMUM", 1, math_(nt, "MAXIMUM", math_(nt, "MAXIMUM", side, five), math_(nt, "MAXIMUM", hsh, goal)))
def numbers():
    """The big painted numbers, 10 to 50, as a mask over the whole field (2.5 cm a pixel)."""
    if "yards" in bpy.data.images: return bpy.data.images["yards"]
    S = {"0": [[(.3, 0), (.7, 0), (1, .2), (1, .8), (.7, 1), (.3, 1), (0, .8), (0, .2), (.3, 0)]], "1": [[(.15, .80), (.5, 1), (.5, 0)], [(.15, 0), (.85, 0)]], "2": [[(0, .78), (.28, 1), (.72, 1), (1, .8), (1, .6), (0, 0), (1, 0)]], "3": [[(0, .82), (.28, 1), (.72, 1), (1, .8), (1, .64), (.75, .52), (.4, .52)], [(.75, .52), (1, .38), (1, .2), (.72, 0), (.28, 0), (0, .18)]], "4": [[(.75, 0), (.75, 1), (0, .32), (1, .32)]], "5": [[(.95, 1), (.05, 1), (.05, .56), (.7, .56), (1, .4), (1, .2), (.7, 0), (.25, 0), (0, .16)]]}
    W_, H_ = 1960, 4000; px = .025; X = (np.arange(W_) + .5) * px - W_ * px / 2; Y = (np.arange(H_) + .5) * px - H_ * px / 2; out = np.zeros((H_, W_), np.float32); yd = .9144
    for k in range(-4, 5):
        for sd in (-1, 1):
            for ch, off in ((str(5 - abs(k)), -1.62), ("0", .42)):
                # up = towards the middle of the field, right = as seen from that sideline
                x0, y0 = sd * 16.6, k * 10 * yd; i0, i1 = np.searchsorted(X, [x0 - 1.4, x0 + 1.4]); j0, j1 = np.searchsorted(Y, [y0 - 2.2, y0 + 2.2]); gx, gy = np.meshgrid(X[i0:i1], Y[j0:j1]); u = sd * (gy - y0) - off; v = -sd * (gx - x0) + .95; d = np.full(gx.shape, 9.)
                for line in S[ch]:
                    for (ax, ay), (bx, by) in zip(line[:-1], line[1:]):
                        ax, bx, ay, by = ax * 1.15, bx * 1.15, ay * 1.85, by * 1.85; l2 = (bx - ax) ** 2 + (by - ay) ** 2; t = np.clip(((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / l2, 0, 1); d = np.minimum(d, np.hypot(u - ax - t * (bx - ax), v - ay - t * (by - ay)))
                out[j0:j1, i0:i1] = np.maximum(out[j0:j1, i0:i1], np.clip((.155 - d) / .03 + .5, 0, 1))
    im = bpy.data.images.new("yards", W_, H_, float_buffer=False); im.colorspace_settings.name = "Non-Color"; q = np.ones((H_, W_, 4), np.float32); q[..., :3] = out[..., None]; im.pixels.foreach_set(q.ravel()); im.update(); im.pack(); return im
def painted(nt, x, y):
    t = add(nt, "ShaderNodeTexImage"); t.image = numbers(); t.extension = "CLIP"; nt.links.new(M.vec(nt, M.plus(nt, M.mul(nt, x, 1 / 49.), .5), M.plus(nt, M.mul(nt, y, 1 / 100.), .5), 0), t.inputs[0]); return t.outputs[0]
def grass_colour(nt, W):
    """Mowing stripes, tired patches, paint. → colour, how much paint, how bare"""
    x, y, _ = M.xyz(nt, W); yd = .9144; st = math_(nt, "GREATER_THAN", math_(nt, "PINGPONG", y, 5 * yd), 2.5 * yd); big, mid, fine = M.noise(nt, W, .22, 4, .6), M.noise(nt, W, 1.7, 5, .62, .4), M.noise(nt, W, 19, 3)
    g = M.mix(nt, st, (.020, .052, .014, 1), (.034, .078, .020, 1)); g = M.mix(nt, M.mul(nt, M.ramp(nt, mid, .48, .78), .40), g, (.050, .074, .018, 1)); g = M.mix(nt, M.mul(nt, M.ramp(nt, fine, .4, .7), .35), g, (.012, .035, .010, 1))
    bare = M.mul(nt, M.ramp(nt, M.plus(nt, M.mul(nt, mid, .7), M.mul(nt, big, .5), M.mul(nt, M.ramp(nt, math_(nt, "ABSOLUTE", x), 9., 2., 0, 1), .07)), .67, .80), .85); L = M.mul(nt, math_(nt, "MAXIMUM", lines(nt, x, y), painted(nt, x, y)), M.ramp(nt, M.plus(nt, M.mul(nt, fine, .5), M.mul(nt, mid, .5)), .30, .46)); return g, L, bare
FX = [0, 0, 0]          # where the real blades are
x_ = lambda nt, W, i: M.xyz(nt, W)[i]
fine_ = lambda nt, W: M.noise(nt, W, 90, 3, .7)
def ground():
    m, nt = M.new("turfbed"); W = M.pos(nt); g, L, bare = grass_colour(nt, W); s = M.untile(nt, "soil", W, 1.1); s = M.mix(nt, M.mul(nt, M.ramp(nt, fine_(nt, W), .35, .65), .6), M.mix(nt, 1., s, (.10, .085, .07, 1), "MULTIPLY"), (.012, .024, .007, 1)); tips = M.mix(nt, 1., g, (.72, .78, .72, 1), "MULTIPLY"); hum = M.mix(nt, M.mul(nt, M.ramp(nt, M.noise(nt, W, 34, 4, .75), .35, .7), .55), tips, g); near = M.math_(nt, "LESS_THAN", M.math_(nt, "MAXIMUM", M.math_(nt, "ABSOLUTE", M.math_(nt, "SUBTRACT", x_(nt, W, 0), FX[0])), M.math_(nt, "ABSOLUTE", M.math_(nt, "SUBTRACT", x_(nt, W, 1), FX[1]))), FX[2]); c = M.mix(nt, near, hum, M.mix(nt, .6, g, s)); c = M.mix(nt, M.mul(nt, bare, .35), c, M.mix(nt, .5, g, s)); c = M.mix(nt, M.mul(nt, L, .92), c, (.62, .63, .60, 1))
    h = M.plus(nt, M.noise(nt, W, 60, 3, .7), M.mul(nt, M.noise(nt, W, 7, 5, .65), 2)); M.out(nt, M.bsdf(nt, c, .82, 0, .25, M.bump(nt, h, .012, .8), sheen=.1)); return m
def blade_mat():
    m, nt = M.new("blade"); W = M.pos(nt); inst = add(nt, "ShaderNodeObjectInfo"); g, L, bare = grass_colour(nt, W); up = add(nt, "ShaderNodeAttribute", attribute_name="up").outputs["Fac"]; r = add(nt, "ShaderNodeAttribute", attribute_name="tone").outputs["Fac"]
    c = M.mix(nt, r, M.mix(nt, 1., g, (1.8, 1.95, 1.7, 1), "MULTIPLY"), M.mix(nt, 1., g, (2.7, 2.5, 1.8, 1), "MULTIPLY")); c = M.mix(nt, math_(nt, "GREATER_THAN", r, .95), c, (.13, .11, .04, 1)); c = M.mix(nt, M.mul(nt, M.math_(nt, "SUBTRACT", 1, up), .75), c, (.006, .012, .004, 1)); c = M.mix(nt, M.mul(nt, L, M.ramp(nt, up, .15, .5)), c, (.66, .67, .64, 1))
    b = M.bsdf(nt, c, .48, 0, .35); t = add(nt, "ShaderNodeBsdfTranslucent", {"Color": c}).outputs[0]; M.out(nt, add(nt, "ShaderNodeMixShader", {0: .28, 1: b, 2: t}).outputs[0]); return m
def blades(area, near=1., seed=0, flat=(), lift=1.):
    """Real grass over a rectangle (x0, y0, x1, y1), thickest where near. flat: (x, y, r) places where it is trodden down."""
    r = np.random.default_rng(seed); mt = blade_mat(); src = []
    for k in range(4):
        n = int(7800 * near); P = r.uniform(-.5, .5, (n, 2)) + r.normal(0, .07, (n, 2)); H = r.gamma(9, .0041, n) * lift; a = r.uniform(0, 2 * np.pi, n); lean = r.gamma(2, .16, n); w = r.uniform(.0011, .0021, n); d = np.stack([np.cos(a), np.sin(a)], 1); s = np.stack([-d[:, 1], d[:, 0]], 1); V, U, T = [], [], []; tone = r.random(n)
        for u, wd in ((0, 1.), (.4, .95), (.75, .62), (1, .06)): b = lean * u * u; c = P + d * (H * b * .9)[:, None]; z = H * (u - .32 * b * u); V += [np.c_[c - s * (w * wd)[:, None], z], np.c_[c + s * (w * wd)[:, None], z]]; U += [np.full(n, u)] * 2; T += [tone] * 2
        V = np.concatenate(V); i = np.arange(n); F = np.concatenate([np.stack([i + 2 * q * n, i + (2 * q + 1) * n, i + (2 * q + 3) * n, i + (2 * q + 2) * n], 1) for q in range(3)]); me = bpy.data.meshes.new("blades"); me.from_pydata(V.tolist(), [], F.tolist()); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(mt)
        for nm, x in (("up", np.concatenate(U)), ("tone", np.concatenate(T))): me.attributes.new(nm, "FLOAT", "POINT").data.foreach_set("value", x.astype(np.float32))
        o = bpy.data.objects.new("blades%d" % k, me); bpy.context.scene.collection.objects.link(o); src.append(o)
    x0, y0, x1, y1 = area; X, Y = np.meshgrid(np.arange(x0, x1, .92), np.arange(y0, y1, .92)); P = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1); P[:, :2] += r.uniform(-.06, .06, (len(P), 2)); n = len(P); return scatter("lawn", src, P, np.stack([0 * P[:, 0], 0 * P[:, 0], r.integers(0, 4, n) * np.pi / 2 + r.uniform(-.2, .2, n)], 1), r.uniform(.92, 1.12, n), r.integers(0, 4, n))

def led(name, words, power=2.2, speed=.6):
    """A ribbon board: rows of diodes, words in our own colours."""
    m, nt = M.new(name); uv = M.pos(nt, "uv"); x, y, _ = M.xyz(nt, uv); d = M.mul(nt, math_(nt, "SINE", M.mul(nt, x, 900)), math_(nt, "SINE", M.mul(nt, y, 160))); M.out(nt, add(nt, "ShaderNodeEmission", {0: words, 1: M.plus(nt, power * .85, M.mul(nt, d, power * .15))}).outputs[0]); return m

class Stadium:
    def __init__(s, frames, focus=(18, 0), seed=3, crowd=1., mood="tense", near=True, grass=9., fps=24, cast=True, posts=True):
        """focus: where on the field the camera is busy: the grass is real there."""
        s.n, s.r, s.fps = frames, np.random.default_rng(seed), fps; fx, fy = focus; s.f = focus; s.near = near
        m = dict(conc=M.surf("concrete", "#6d7678", 1.2, dirt=.6, wear=.3), dark=M.surf("concrete", "#3a4448", 1.6, dirt=.7), step=M.surf("concrete", "#59646a", 1., dirt=.7, wear=.5), steel=M.paint("#5b666b", .38, .5, .5, .6), black=M.paint("#15191b", .45, .3, .35), white=M.paint("#d9d6cc", .4, .5, .35), teal=M.paint("#1f5a63", .42, .45, .4), seat=M.paint("#1c4b54", .36, .35, .2, rust=0), seat2=M.paint("#b98a34", .36, .35, .2, rust=0), amber=M.paint("#F2A93B", .4, .35, .4), orange=M.paint("#d9571f", .5, .3, .2, rust=0), rubber=M.paint("#1b1d1f", .75, .4, 0, rust=0), track=M.surf("concrete", "#4b4f50", .8, dirt=.5, wet=.55), red=M.paint("#8c4a35", .45, .4, .4), cloth=M.surf("linen", "#e9e4d8", 1, dirt=.3), wood=M.surf("oak", None, 1), pad=M.paint("#1f5a63", .55, .35, 0, rust=0), glassy=M.glass(), cream=M.paint("#cfc9b8", .5, .5, .3), lamp=M.glow((1, .93, .80), 60), lampsoft=M.glow((1, .90, .74), 9), screen=M.glow((.35, .8, .9), 2.5), bottle=M.paint("#e8e6df", .3, .1, 0, rust=0))
        s.m = m; s.b = Build("stad", m); FX[:] = [fx, fy, grass]; s.cast, s.posts = cast, posts; s.ground(grass); s.bowl(); s.sideline() if near else None; s.crowd(crowd, mood); s.roof(); s.b.done()
    def ground(s, g):
        me = bpy.data.meshes.new("field"); me.from_pydata([(-HW - 6, -58, 0), (HW + 2.6, -58, 0), (HW + 2.6, 58, 0), (-HW - 6, 58, 0)], [], [(0, 1, 2, 3)]); me.materials.append(ground()); link(bpy.data.objects.new("field", me)); s.b.box("track", (STAND - 3.4, 0, -.06), (6.9, 130, .10)); s.b.box("track", (-STAND + 1, 0, -.06), (4, 130, .10)); s.b.box("track", (0, -61, -.06), (80, 6, .10)); s.b.box("track", (0, 61, -.06), (80, 6, .10))
        if g: fx, fy = s.f; s.lawn = blades((max(-HW - 5, fx - g), fy - g, min(HW + 2.5, fx + g), fy + g))
    # ── stands ──
    def bowl(s):
        """Two tiers on four sides, rounded off by the corners being open steel."""
        b = s.b; s.rows = []; s.seats = []
        def tier(at, turn, length, x0, z0, rows, rise, run):
            """A block of steps; local x = away from the field, y = along."""
            b.place(at, (0, 0, turn)); R, p = b.at
            for i in range(rows): x, z = x0 + i * run, z0 + i * rise; b.box("step", (x + run / 2, 0, z / 2 if i < 0 else z - rise / 2), (run, length, rise), bevel=.015); s.rows.append((R, p, x + run * .55, z, length))
            for y in np.arange(-length / 2, length / 2 + .1, 11.):          # stairs with yellow edges and rails between the blocks
                for i in range(0, rows, 1): b.box("amber" if i % 2 else "cream", (x0 + i * run + .02, y, z0 + i * rise + .004), (.05, 1.15, .012), bevel=0)
                b.pipe("steel", [(x0 + .3, y, z0 + .95)] + [(x0 + i * run, y, z0 + i * rise + .95) for i in range(2, rows, 3)], .022); [b.pipe("steel", [(x0 + i * run, y, z0 + i * rise), (x0 + i * run, y, z0 + i * rise + .95)], .02) for i in range(2, rows, 3)]
            e = x0 + rows * run; b.box("dark", (e + .15, 0, z0 + rows * rise * .5 + .6), (.3, length, rows * rise + 1.2)); b.place()
        side = 104
        for sx, turn in ((1, 0), (-1, 180)):
            for x0, z0, n, ri, ru in ((STAND, 1.35, 20, .40, .82), (STAND + 15, 12.6, 17, .56, .80)): tier((0, 0, 0), turn, side, x0, z0, n, ri, ru)
        for sy, turn in ((1, 90), (-1, -90)):
            for x0, z0, n, ri, ru in ((66, 1.35, 18, .40, .82), (80, 12.4, 14, .56, .80)): tier((0, 0, 0), turn, 58, x0, z0, n, ri, ru)
        for sx in (1, -1):          # the corners, so the bowl closes
            for sy in (1, -1):
                for k, (n, ri, ru, x0, z0, ln) in enumerate(((16, .40, .82, 4, 1.35, 21), (14, .56, .80, 19, 12.5, 33))): t = math.degrees(math.atan2(sy, sx)); tier((sx * 34, sy * 53, 0), t, ln, x0, z0, n, ri, ru)
                b.place((sx * 34, sy * 53, 0), (0, 0, math.degrees(math.atan2(sy, sx)))); b.box("dark", (3.9, 0, .62), (.24, 21, 1.24)); b.box("conc", (18.7, 0, 11.6), (.45, 33, 2.1), bevel=.04); b.box("dark", (34, 0, 11.7), (.5, 46, 23.4)); b.box("conc", (33.9, 0, 23.5), (.9, 46, .35), bevel=.04); [b.box("conc", (33.62, y, 11.9), (.40, .55, 23.0), bevel=.04) for y in np.arange(-22, 23, 4.4)]; [b.box("lampsoft", (33.70, y + e, 22.1), (.06, 1.5, .62), bevel=0) for y in np.arange(-19.8, 20, 4.4) for e in (-.95, .95)]; b.pipe("steel", [(33.6, -23, 24.5), (33.6, 23, 24.5)], .04)
                for i, y in enumerate(np.arange(-19.8, 20, 6.6)):          # pennants along the top
                    b.pipe("steel", [(34, y, 23.4), (34, y, 29.2)], .06, 8); w_ = [(34 + .22 * math.sin(k * 1.1 + i), y + .1 + k * .42, 29.0 - .06 * k * k * .5 - z) for z in (0, 1.7) for k in range(7)]; b.sheet("pad" if i % 2 else M.paint("#c27f22", .6, .3, .2, rust=0), w_, [(k, k + 1, k + 8, k + 7) for k in range(6)])
                b.place((sx * 34, sy * 53, 0), (0, 0, math.degrees(math.atan2(sy, sx)))); b.box(M.glow((.02, .10, .12), .9, "led1"), (18.44, 0, 11.6), (.05, 33, 1.25), bevel=0); b.pipe("steel", [(33, 0, 0), (33, 0, 34)], .35, 16); b.box("black", (31.6, 0, 35), (.5, 7.4, 4.2), (0, -28, 0), .05)
                for i in range(6):
                    for j in range(3): b.cyl("lamp", (31.25 + .5 * (j - 1), -3 + i * 1.2, 35 - (j - 1) * 1.25), .42, .05, rot=(0, -118, 0), seg=20)
                b.place()
        # The wall in front, padded, with a lit ribbon; fronts of the upper tier.
        for sx in (1, -1):
            b.box("dark", (sx * (STAND - .10), 0, .62), (.22, side, 1.24)); [b.box("pad", (sx * (STAND - .27), y, .50), (.14, 2.30, .92), bevel=.045) for y in np.arange(-side / 2 + 1.2, side / 2, 2.36)]; b.box("steel", (sx * (STAND - .10), 0, 1.27), (.34, side, .06)); b.pipe("steel", [(sx * (STAND - .05), -side / 2, 1.72), (sx * (STAND - .05), side / 2, 1.72)], .028); [b.pipe("steel", [(sx * (STAND - .05), y, 1.28), (sx * (STAND - .05), y, 1.72)], .02) for y in np.arange(-side / 2, side / 2 + 1, 2.)]
            b.box("conc", (sx * (STAND + 14.7), 0, 11.6), (.45, side, 2.1), bevel=.04); b.box("dark", (sx * (STAND + 22), 0, 10.4), (15, side, .5)); [b.box("conc", (sx * (STAND + 17.2), y, 5), (.9, .9, 11), bevel=.05) for y in np.arange(-side / 2 + 4, side / 2, 11)]
            [b.box("lampsoft", (sx * (STAND + 17.0), y, 10.05), (.25, 2.2, .06), bevel=0) for y in np.arange(-side / 2 + 5, side / 2, 5.5)]            # lit concourse behind the lower stand
        for sy in (1, -1): b.box("dark", (0, sy * 65.8, .62), (58, .24, 1.24)); b.box("conc", (0, sy * 79.6, 11.5), (58, .45, 2.1), bevel=.04)
        s.ribbon()
    def ribbon(s):
        """Lit boards with invented names, on the wall and along the upper tier."""
        r = s.r
        for sx in (1, -1):
            for x, z, h, step, size in ((STAND - .36, .62, .62, 7.4, .40), (STAND + 14.44, 11.6, 1.25, 13, .82)):
                for i, y in enumerate(np.arange(-48, 48, step)):
                    k = (i * 3 + (sx > 0) + int(z)) % len(BOARDS); amber = k % 3 == 1; bg = M.glow(((.95, .36, .035) if amber else (.02, .10, .12) if k % 3 else (.10, .30, .34)), 1.0 if amber else .9, "led%d" % (k % 3)); fg = M.glow((.012, .03, .035) if amber else (1, .86, .62), .4 if amber else 2.6, "ledt"); s.b.box(bg, (sx * x, y + step / 2, z), (.05, step - .12, h), bevel=0); text(BOARDS[k], fg, (sx * (x - .035), y + step / 2, z - .02), size, (90, 0, -90 * sx), 0, space=1.05)
    def crowd(s, share, mood):
        mix = dict(tense=dict(cheer=2, clap=3, phone=3, shock=2, point=2, shout=4, crossed=3, talk=4, watch=6, sit=5), wild=dict(cheer=8, clap=4, phone=4, point=2, shout=4, talk=1, watch=2), hush=dict(shock=8, phone=3, crossed=4, talk=3, watch=6, point=2, sit=4))[mood]; src = folk.kinds(s.n, mix, 30, s.fps, seed=11); r = s.r; P, R, S, K = [], [], [], []; fx, fy = s.f; seat = []
        for q, p, x, z, L in s.rows:
            for y in np.arange(-L / 2 + .9, L / 2 - .5, .56):
                if abs((y + L / 2) % 11 - 0) < .75 or abs((y + L / 2) % 11 - 11) < .75: continue
                w = q @ Vector((x, y, z)) + p; seat.append((*w, math.atan2(q[1][0], q[0][0])))
                if r.random() > .93 * share: continue
                a = math.atan2(w.y - fy, w.x - fx) - math.pi / 2; a = a if abs(math.sin(a)) <= 2 else 0; P.append((w.x + r.uniform(-.06, .06), w.y + r.uniform(-.09, .09), w.z)); R.append((0, 0, a + r.normal(0, .16))); S.append(r.uniform(.93, 1.07)); K.append(r.integers(0, len(src)))
        s.fans = scatter("fans", src, P, R, S, K); s.count = len(P); b = Build("seat", s.m); col = hidden("seat"); b.box("seat", (-.02, 0, .42), (.40, .46, .05), bevel=.02); b.box("seat", (.20, 0, .66), (.05, .46, .44), (0, 8, 0), .02); b.pipe("black", [(.12, -.2, 0), (.10, -.2, .42)], .018); b.pipe("black", [(.12, .2, 0), (.10, .2, .42)], .018); o = b.done(); bpy.ops.object.select_all(action="DESELECT")
        for x in o: x.modifiers.clear(); x.select_set(True)
        bpy.context.view_layer.objects.active = o[0]; bpy.ops.object.join(); seat = np.array(seat); scatter("seats", [o[0]], seat[:, :3], np.c_[0 * seat[:, 0], 0 * seat[:, 0], seat[:, 3]], np.ones(len(seat)), np.zeros(len(seat), int))
        # Phone lights: small, warm-white, wandering on and off.
        k = r.choice(len(P), min(len(P), 420), replace=False); v = np.array(P)[k] + [0, 0, 1.62]; me = bpy.data.meshes.new("dot"); d = .022; me.from_pydata([(-d, 0, -d), (d, 0, -d), (d, 0, d), (-d, 0, d), (0, -d, -d), (0, d, -d), (0, d, d), (0, -d, d)], [], [(0, 1, 2, 3), (4, 5, 6, 7)]); me.materials.append(M.glow((.85, .95, 1), 42, "phone")); o = link(bpy.data.objects.new("dot", me)); scatter("phones", [o], v, np.zeros((len(v), 3)), r.uniform(.6, 1.6, len(v)), np.zeros(len(v), int))
    # ── the edge of the field ──
    def sideline(s):
        """What stands and lies about along the sideline, all around y = focus."""
        b, r = s.b, s.r; fy = s.f[1]; X = HW + 1.83
        for y in (fy - 13, fy - 9.4, fy + 8.5, fy + 12.4):          # benches with bags, towels and bottles
            x = X + 3.4; b.box("steel", (x, y, .45), (.36, 3.2, .035)); b.box("steel", (x + .20, y, .82), (.03, 3.2, .26)); [b.pipe("steel", [(x + k, y + j, .0), (x + k * .4, y + j, .45)], .02) for j in (-1.4, 0, 1.4) for k in (-.2, .2)]
            for q in range(4): z = y - 1.2 + q * .75 + r.uniform(-.1, .1); b.cyl("bottle" if q % 2 else "teal", (x + r.uniform(-.1, .1), z, .47), .034, .19, .028, seg=20); b.cyl("amber", (x, z + .22, .47), .032, .20, .026, seg=20) if q == 1 else None
            b.box("black", (x - .55, y + r.uniform(-1, 1), .17), (.34, .72, .32), (0, 0, r.uniform(-25, 25)), .07); b.box("cloth", (x + .05, y + .9, .49), (.42, .30, .035), (0, 0, 8), .015); b.box("cloth", (x - .30, y - .9, .02), (.40, .28, .03), (0, 0, 40), .012)
        for i, y in enumerate((fy - 5.6, fy + 5.2)):              # drinks table and cooler
            x = X + 3.9; b.box("white", (x, y, .74), (.7, 1.8, .04)); [b.pipe("steel", [(x + a, y + c, 0), (x + a, y + c, .74)], .016) for a in (-.3, .3) for c in (-.8, .8)]; b.cyl("orange", (x, y - .5, .76), .19, .46, .20); b.cyl("white", (x, y - .5, 1.22), .205, .05); b.cyl("black", (x - .21, y - .5, .84), .018, .05, rot=(0, -90, 0)); [b.cyl("white", (x - .22 + .09 * (k % 4), y + .15 + .10 * (k // 4), .76), .034, .10, .040, seg=16) for k in range(14)]
        for y in (fy - 18.3, fy, fy + 18.3): b.box("orange", (X - 1.73, y + .05, .0 + .23), (.10, .10, .46), bevel=.012) if y == fy else None
        for i, y in enumerate((fy - 3.1, fy + 2.6, fy + 15)):     # flight cases
            b.box("black", (X + 4.6, y, .42), (.62, 1.05, .74), (0, 0, r.uniform(-9, 9)), .015); [b.box("steel", (X + 4.6, y, z), (.64, 1.07, .03), (0, 0, 0), .004) for z in (.06, .78)]; [b.cyl("rubber", (X + 4.6 + a, y + c, 0), .045, .05) for a in (-.24, .24) for c in (-.42, .42)]
        for k in range(9):                                           # cables that wander along the ground, taped down here and there
            y0 = fy + r.uniform(-16, 12); x = X + r.uniform(1.4, 5.3); p = [(x + .22 * math.sin(i * .7 + k) + r.normal(0, .02), y0 + i * .55, .012) for i in range(int(r.uniform(8, 20)))]; b.pipe("rubber", p, r.uniform(.008, .014), 8); [b.box("amber" if k % 3 else "steel", (q[0], q[1], .016), (.30, .07, .012), (0, 0, r.uniform(-15, 15)), 0) for q in p[2::6]]
        for k in range(60):                                          # litter: cups, tape balls, paper
            x, y = X + r.uniform(.2, 5.6), fy + r.uniform(-17, 17); w = r.random()
            if w < .35: b.cyl("white", (x, y, .036), .034, .10, .040, rot=(90, 0, r.uniform(0, 360)), seg=16)
            elif w < .7: b.box("cream", (x, y, .006), (r.uniform(.08, .24), r.uniform(.06, .18), .004), (r.uniform(-6, 6), r.uniform(-6, 6), r.uniform(0, 360)), 0)
            else: b.ball("bottle" if w < .85 else "amber", (x, y, .02), r.uniform(.012, .028), .7, 10)
        for y, hh in ((fy - 7.4, 2.7), (fy + 10.4, 3.1)):           # a broadcast light on a stand, on
            x = X + 2.2; [b.pipe("black", [(x, y, 1.0), (x + .6 * math.cos(a), y + .6 * math.sin(a), 0)], .016) for a in (0, 2.1, 4.2)]; b.pipe("black", [(x, y, .3), (x, y, hh)], .02); b.box("black", (x - .04, y, hh + .15), (.10, .50, .34), (0, 18, 0), .012); b.box("lampsoft", (x - .10, y, hh + .13), (.02, .44, .28), (0, 18, 0), 0); b.cable("rubber", (x, y, hh), (x + .3, y + .3, .02), -.1, .008)
        # People: staff and photographers, each busy with something else.
        cast = [("m5", "hips", -4.1, 2.6, ["#17454d"]), ("w2", "crossed", -2.0, 3.2, None), ("m3", "tablet", 1.1, 2.7, ["#24292c"]), ("f1", "shout", 3.4, 2.4, ["#e9e4d8", "#20262a"]), ("m1", "point", 5.0, 3.1, ["#2c7a84"]), ("m6", "talk", 7.1, 2.9, ["#3a3f45"]), ("f4", "talk", 7.8, 3.7, ["#17454d"]), ("m2", "kneel", -6.4, 1.2, ["#1b1f22"]), ("f2", "kneel", -8.1, 1.3, ["#1b1f22", "#1b1f22"]), ("m4", "watch", -9.8, 2.9, None), ("m5", "kneel", 9.8, 1.2, ["#24292c"]), ("f3", "clap", -11.4, 3.0, ["#2c7a84"]), ("m1", "crossed", 12.0, 3.0, ["#17454d"])]; s.staff = []
        for i, (nm, act, dy, dx, dye) in enumerate(cast):
            q = folk.person(nm, act, s.n, s.fps, seed=70 + i * 7, dye=dye, fine=1); o = q.objs[0]; o.location = (X + dx, fy + dy, -.0); a = -math.pi / 2 + r.uniform(-.35, .35); o.rotation_euler = (0, 0, a); s.staff.append(q)
            if act == "kneel": s.camera(q, o)
        # Football rack, water carrier, a drone of loose balls.
        [b.ball("wood", (X + 2.6 + .3 * (k % 2), fy - 14.6 + .33 * k, .11), .09, 1.0, 16) for k in range(3)]
    def camera(s, q, o):
        """A big lens in a photographer's hands."""
        c = Build("cam", s.m); c.box("black", (0, 0, 0), (.15, .09, .11), bevel=.015); c.box("black", (0, .01, .07), (.07, .07, .05), bevel=.012); c.cyl("black", (0, -.04, 0), .042, .20, .055, rot=(90, 0, 0)); c.cyl("cream", (0, -.24, 0), .058, .12, .068, rot=(90, 0, 0)); c.cyl("glassy", (0, -.355, 0), .060, .008, rot=(90, 0, 0)); e = link(bpy.data.objects.new("hold", None)); e.parent = o; [setattr(x, "parent", e) for x in c.done()]
        for i, f in enumerate(q.frames): h = f["head"]; p = h[1] + h[0] @ np.array([0, -.19, .055]); R = h[0]; e.location = p; e.rotation_mode = "QUATERNION"; e.rotation_quaternion = __import__("mathutils").Matrix(R.tolist()).to_quaternion(); e.keyframe_insert("location", frame=i - 1); e.keyframe_insert("rotation_quaternion", frame=i - 1)
    # ── the scoreboard ──
    def board(s, clock=("1:10", "1:09"), score=("21", "21"), period="4TH", y=-79, z=21.5):
        """Rows of diodes in a steel frame, on two legs behind the end stand."""
        b = s.b; W, H = 21., 9.4; b.box("black", (0, y, z), (W, .9, H), bevel=.06); [b.box("steel", (0, y + .42, z + k * (H / 2 + .12)), (W + .5, 1.2, .26), bevel=.03) for k in (-1, 1)]; [b.box("steel", (k * (W / 2 + .12), y + .42, z), (.26, 1.2, H + .5), bevel=.03) for k in (-1, 1)]
        for x in (-6.4, 6.4): b.truss("steel", (x, y - .9, 0), (x, y - .9, z + H / 2 + 1), 1.1, 16, .07)
        b.box("steel", (0, y + 1.0, z - H / 2 - .7), (W, 1.3, .07)); [b.pipe("steel", [(-W / 2, y + 1.6, z - H / 2 - .7 + k), (W / 2, y + 1.6, z - H / 2 - .7 + k)], .03, 6) for k in (.55, 1.05)]; [b.pipe("steel", [(x, y + 1.6, z - H / 2 - .7), (x, y + 1.6, z - H / 2 + .35)], .03, 6) for x in np.arange(-W / 2, W / 2 + .1, 1.75)]
        for x in np.arange(-8, 9, 4): b.box("lampsoft", (x, y + 1.5, z + H / 2 + .75), (.9, .26, .12), (25, 0, 0), 0); b.pipe("black", [(x, y + .5, z + H / 2 + .2), (x, y + 1.5, z + H / 2 + .78)], .03, 6)
        f = y + .47; am, wh, dim = (1, .50, .10), (1, .93, .80), (.42, .88, .95); s.clock = [bulbs(t, (0, f, z + 1.95), 2.45, am, 9., 2) for t in ([clock] if isinstance(clock, str) else clock)]; [setattr(o_, "hide_render", True) for o_ in s.clock[1:]]
        bulbs("HOME", (7.05, f, z + 2.85), 1.0, dim, 4.); bulbs("AWAY", (-7.05, f, z + 2.85), 1.0, dim, 4.); bulbs(score[0], (7.1, f, z - .55), 3.6, wh, 6., 2); bulbs(score[1], (-7.1, f, z - .55), 3.6, wh, 6., 2); bulbs(period, (0, f, z - 1.75), 1.75, wh, 5., 1)
        for k in range(4): b.cyl("lampsoft" if k < 3 else "black", (1.5 - k * 1., f, z - 3.55), .24, .05, rot=(90, 0, 0), seg=20)
        [b.box("steel", (k * 3.75, f, z), (.07, .05, H - .5), bevel=.01) for k in (-1, 1)]; b.box("steel", (0, f, z - .35), (7.4, .05, .07), bevel=.01); [b.box("dark", (x_, f - .012, z), (.03, .02, H - .1), bevel=0) for x_ in np.arange(-W / 2 + 1.5, W / 2, 1.5)]; [b.box("dark", (0, f - .012, z + zz_), (W - .1, .02, .03), bevel=0) for zz_ in np.arange(-H / 2 + 1.5, H / 2, 1.5)]
        for x_, zz_ in [(i_, k_) for i_ in (-W / 2 + .3, W / 2 - .3) for k_ in (-H / 2 + .3, 0, H / 2 - .3)]: b.cyl("steel", (x_, f, zz_ + z), .07, .05, rot=(90, 0, 0), seg=12)
        L = bpy.data.lights.new("glow", "AREA"); L.shape = "RECTANGLE"; L.size, L.size_y = W, H; L.energy = 2600; L.color = (1, .72, .42); o = link(bpy.data.objects.new("glow", L)); o.location = (0, y + 1.2, z); o.rotation_euler = (math.radians(90), 0, math.radians(0)); o.visible_camera = False; o.location.y = y + .7
    # ── above ──
    def roof(s):
        b, r = s.b, s.r
        for sx in (1, -1):
            for y in np.arange(-48, 49, 12.): b.truss("steel", (sx * (STAND + 29), y, 25), (sx * (STAND + 7.5), y, 29.5), 1.3, 9, .06); b.pipe("steel", [(sx * (STAND + 29.5), y, 0), (sx * (STAND + 29), y, 25.5)], .30, 16)
            b.truss("steel", (sx * (STAND + 8), -50, 29.3), (sx * (STAND + 8), 50, 29.3), 1.5, 40, .06); b.sheet("dark", [(sx * (STAND + 7), -51, 30.4), (sx * (STAND + 30), -51, 26.2), (sx * (STAND + 30), 51, 26.2), (sx * (STAND + 7), 51, 30.4)]); s.lamps = getattr(s, "lamps", []); under = lambda q: 30.4 - (q - 7) * 4.2 / 23 - .06
            for q in np.arange(9, 30, 2.6): b.beam("steel", (sx * (STAND + q), -51, under(q) - .12), (sx * (STAND + q), 51, under(q) - .12), .10, .24)
            for y in np.arange(-48, 49, 6.): b.beam("conc", (sx * (STAND + 8), y, under(8) - .05), (sx * (STAND + 29), y, under(29) - .05), .14, .10)
            for y in np.arange(-45, 46, 12.):
                for q in (13., 22.): b.box("lampsoft", (sx * (STAND + q), y, under(q) - .30), (.30, 1.7, .07), bevel=0); b.pipe("black", [(sx * (STAND + q), y - 6, under(q) - .27), (sx * (STAND + q), y + 6, under(q) - .27)], .03, 6)
            b.box("steel", (sx * (STAND + 9.2), 0, 27.0), (1.1, 98, .06)); [b.pipe("steel", [(sx * (STAND + 9.2 + k), -49, 28), (sx * (STAND + 9.2 + k), 49, 28)], .025, 6) for k in (-.55, .55)]; [b.box("black", (sx * (STAND + 9.2), y, 26.5), (.7, .7, 1.0), (0, 0, 0), .04) for y in np.arange(-36, 37, 12)]
            for y in (-40, -24, -8, 8, 24, 40):          # banks of floodlights that really light the field
                for i in range(7):
                    for j in range(2): p = (sx * (STAND + 6.9 - .25 * j), y - 2.7 + i * .9, 28.3 - .85 * j); b.cyl("black", p, .34, .30, .30, rot=(0, sx * 48, 0), seg=20); d = Vector((-sx * .74, 0, -.67)); b.cyl("lamp", Vector(p) + d * .012, .27, .02, rot=(0, -sx * 132 if sx > 0 else 132, 0), seg=20)
                s.lamps.append((sx * (STAND + 6.6), y, 27.8))
        s.board()
        # Goal posts and flags at the far end.
        for sy in (1, -1) if s.posts else ():
            b.pipe("amber", [(0, sy * 57, 0), (0, sy * 57, 2.0), (0, sy * 56.3, 2.8), (0, sy * 55, 3.05)], .10, 20); b.pipe("amber", [(-2.82, sy * 55, 3.05), (2.82, sy * 55, 3.05)], .08, 16); [b.pipe("amber", [(x, sy * 55, 3.05), (x, sy * 55, 13.5)], .055, 14) for x in (-2.82, 2.82)]
        for i, x in enumerate(np.arange(-24, 25, 8.)): b.pipe("steel", [(x, -93, 21), (x, -93, 29)], .06, 10)

DOTS = {"0": "01110110111101111011110111101101110", "1": "00110011100011000110001100011001111", "2": "01110110110001100110011001100011111", "3": "01110110110001100110000111101101110", "4": "00011001110111111011111110001100011", "5": "11111110001111000011000111101101110", "6": "01110110001111011011110111101101110", "7": "11111000110011000110011000110001100", "8": "01110110111101101110110111101101110", "9": "01110110111101101111000110001101110", ":": "00000001100011000000001100011000000", " ": "0" * 35, "A": "01110100011000111111100011000110001", "D": "11110100011000110001100011000111110", "E": "11111100001000011110100001000011111", "H": "10001100011000111111100011000110001", "M": "10001110111010110101100011000110001", "O": "01110100011000110001100011000101110", "S": "01111100001000001110000010000111110", "T": "11111001000010000100001000010000100", "V": "10001100011000110001100010101000100", "W": "10001100011000110101101011101110001", "Y": "10001100010101000100001000010000100", "G": "01111100001000010011100011000101111", "U": "10001100011000110001100011000101110", "R": "11110100011000111110101001001010001"}
def bulbs(txt, at, high, col, power, fine=1, name="bulbs"):
    """A line of text in round bulbs, as on a real scoreboard: the dark ones are there too. fine: bulbs per dot, each way. Read from +y."""
    on, nt = M.new("bulb"); P = M.pos(nt, "uv"); u, v, own = M.xyz(nt, P); q = math_(nt, "SQRT", M.plus(nt, M.mul(nt, u, u), M.mul(nt, v, v))); k = M.mul(nt, M.plus(nt, .55, M.mul(nt, math_(nt, "SUBTRACT", 1, q), .9)), M.plus(nt, .82, M.mul(nt, own, .30))); M.out(nt, add(nt, "ShaderNodeEmission", {0: M.rgba(col), 1: M.mul(nt, k, power)}).outputs[0]); on.cycles.emission_sampling = "NONE"
    off, nt = M.new("bulb off"); M.out(nt, M.bsdf(nt, tuple(.03 + .05 * c for c in col), .28, 0, .5, coat=.4, emit=(*col, 1), power=.035)); r = np.random.default_rng(3); s = high / (7 * fine); cols = sum(3 if c in ": " else 6 for c in txt) - 1; x0 = at[0] + cols * fine * s / 2; V, F, U, mi = [], [], [], []; cx = 0; n = 12
    for c in txt:
        w = 3 if c in ": " else 6
        for j in range(7 * fine):
            for i in range((w - 1) * fine):
                a, b = i // fine + (1 if c in ": " else 0), j // fine; lit = DOTS[c][b * 5 + a] == "1"; x = x0 - (cx + i + .5) * s; z = at[2] + high / 2 - (j + .5) * s; o = len(V); rnd = r.uniform(); lit = lit and r.uniform() > .006
                V += [(x + .43 * s * math.cos(t), at[1], z + .43 * s * math.sin(t)) for t in np.arange(n) * 2 * math.pi / n]; U += [(math.cos(t), math.sin(t), rnd) for t in np.arange(n) * 2 * math.pi / n]; F.append(tuple(range(o + n - 1, o - 1, -1))); mi.append(0 if lit else 1)
        cx += w * fine
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(on); me.materials.append(off); me.polygons.foreach_set("material_index", mi); a = me.uv_layers.new(name="UVMap"); idx = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", idx); a.data.foreach_set("uv", np.array(U)[idx][:, :2].ravel().astype(np.float32)); return link(bpy.data.objects.new(name, me))
def digits(txt, loc, size, mat, turn, col=None): return text(txt, mat, loc, size, (90, 0, turn), 0, space=1.02)
def shafts(st, focus, strength=.05):
    """Light you can see in the damp air: soft cones under each bank."""
    m, nt = M.new("shaft"); t = add(nt, "ShaderNodeAttribute", attribute_name="fade").outputs["Fac"]; W = M.pos(nt); f = add(nt, "ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]; edge = math_(nt, "POWER", M.inv(nt, f), 2.2); n = M.ramp(nt, M.noise(nt, W, .16, 4, .6), .25, .8, .35, 1.); s = M.mul(nt, t, edge, n, strength); e = add(nt, "ShaderNodeEmission", {0: (.95, .93, .84, 1), 1: s}).outputs[0]; M.out(nt, add(nt, "ShaderNodeAddShader", {0: e, 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0]}).outputs[0]); m.cycles.emission_sampling = "NONE"
    for i, p in enumerate(st.lamps):
        a = Vector(p); b = Vector((focus[0] * .5 - p[0] * .12, p[1] * .6 + focus[1] * .4, 0)); q = (b - a).to_track_quat("Z", "Y").to_matrix(); L = (b - a).length; v, f, w = [], [], []
        for j, u in enumerate(np.linspace(0, 1, 9)):
            for k in range(32): an = 2 * math.pi * k / 32; v.append(a + q @ Vector((math.cos(an) * (1.2 + 8.5 * u), math.sin(an) * (3.0 + 7.5 * u), L * u))); w.append((1 - u) ** 1.7)
        f = [(j * 32 + k, j * 32 + (k + 1) % 32, (j + 1) * 32 + (k + 1) % 32, (j + 1) * 32 + k) for j in range(8) for k in range(32)]; me = bpy.data.meshes.new("shaft"); me.from_pydata([tuple(x) for x in v], [], f); me.attributes.new("fade", "FLOAT", "POINT").data.foreach_set("value", np.array(w, np.float32)); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.materials.append(m); o = link(bpy.data.objects.new("shaft", me)); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
def flood(st, focus, key=1., cam=(0, 0, 0), warm=1.):
    """The light: two sides of floodlights, one of them the key; plus a weak sky."""
    sc = bpy.context.scene; F = Vector((*focus, .9)); out = []
    for i, p in enumerate(st.lamps):
        if abs(p[1] - focus[1]) > 34: continue
        L = bpy.data.lights.new("flood", "SPOT"); L.energy = 52000 * key * (1.0 if p[0] > 0 else .8); L.shadow_soft_size = .9; L.spot_size = math.radians(74); L.spot_blend = .8; L.color = (1, .93, .82) if p[0] > 0 else (.86, .94, 1); o = link(bpy.data.objects.new("flood", L)); o.location = p; o.rotation_euler = (Vector((focus[0] * .6, p[1] * .55 + focus[1] * .45, 0)) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); out.append(o)
    for sy in (1, -1):
        L = bpy.data.lights.new("spill", "AREA"); L.shape = "RECTANGLE"; L.size, L.size_y = 60, 4; L.energy = 13000; L.color = (1, .90, .76); o = link(bpy.data.objects.new("spill", L)); o.location = (0, sy * 48, 24); o.rotation_euler = (Vector((0, sy * 80, 6)) - o.location).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; out.append(o)
    for sx in (1, -1):         # light that spills into the stands
        L = bpy.data.lights.new("spill", "AREA"); L.shape = "RECTANGLE"; L.size, L.size_y = 4, 96; L.energy = 15000; L.color = (1, .90, .76); o = link(bpy.data.objects.new("spill", L)); o.location = (sx * 20, 0, 24); o.rotation_euler = (Vector((sx * 46, 0, 6)) - o.location).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; out.append(o)
    w = bpy.data.worlds.new("night"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); d = add(nt, "ShaderNodeTexCoord").outputs["Generated"]; z = M.xyz(nt, d)[2]; n = M.noise(nt, d, 3.2, 7, .62, .5); c = M.mix(nt, M.ramp(nt, z, 0, .5), (.030, .045, .055, 1), (.004, .008, .013, 1)); c = M.mix(nt, M.mul(nt, M.ramp(nt, n, .46, .74), M.ramp(nt, z, .9, .05), .8), c, (.050, .052, .050, 1)); add(nt, "ShaderNodeOutputWorld", {"Surface": add(nt, "ShaderNodeBackground", {0: c, 1: 1.}).outputs[0]}); return out
