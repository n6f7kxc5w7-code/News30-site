"""Animals, plants, weather, sea bed. All built from a few soft shapes."""
from .core import *
from .props_body import spl

def beast(b, m, h=1., L=1.2, w=.36, d=.46, leg=.07, neck=(.25, .35), head=(.13, .15, .24), m2=None, hoof="dark", tail=.4, hump=0., ears=.09, belly=1.):
    """A four-legged animal, h at the shoulder, front to -Y. neck: how far
    forward and up its head is; head: half width, half height, length."""
    z = h - d / 2; y = L / 2; b.loft([(-y - .02, z + .04, w * .20, d * .22), (-y * .86, z + .03, w * .42, d * .44), (-y * .4, z, w * .5, d * .54), (0, z - .02 + hump * .5, w * .52 * belly, d * .50 * belly + hump), (y * .5, z, w * .5, d * .48), (y * .86, z + .02, w * .42, d * .42), (y + .02, z + .04, w * .16, d * .18)], m, 24)
    for s in (-1, 1):
        for q, e in ((-.74, -.03), (.74, .06)): b.tube([(s * w * .30, y * q, z - d * .10), (s * w * .32, y * q + e, h * .36), (s * w * .32, y * q - e * .4, .05)], [leg * 1.6, leg * 1.05, leg * .85], m2 or m, 12); b.tube([(s * w * .32, y * q - e * .4, .07), (s * w * .32, y * q - e * .4 - .02, 0)], [leg * .95, leg * 1.15], hoof, 12)
    hy, hz = -y - neck[0], z + d * .2 + neck[1]; b.tube([(0, -y * .72, z + d * .12), (0, (-y * .9 + hy) / 2, (z + hz) / 2), (0, hy + head[2] * .15, hz)], [d * .38, d * .28, head[1] * .95], m, 16); W, H, Q = head
    b.loft([(hy - Q, hz - H * .55, W * .32, H * .26), (hy - Q * .9, hz - H * .45, W * .52, H * .42), (hy - Q * .45, hz - H * .15, W * .66, H * .62), (hy, hz, W, H), (hy + W * .8, hz + .01, W * .7, H * .7), (hy + W * 1.1, hz, W * .2, H * .2)], m, 20); b.ball((0, hy - Q * 1.01, hz - H * .48), (W * .30, W * .2, W * .2), "black", 10)
    for s in (-1, 1): b.ball((s * W * .72, hy - Q * .30, hz + H * .22), W * .14, "black", 10); ears and b.ball((s * W * .75, hy + W * .3, hz + H * .9), (ears * .45, ears * .3, ears), m2 or m, 12)
    tail and b.tube([(0, y, z + d * .22), (0, y + tail * .4, z + .02), (0, y + tail * .5, z - tail * .7)], [leg * .6, leg * .45, leg * .3], m2 or m, 8); return hy, hz
@prop("polar bear", "animal")
def f(b): beast(b, "#EFEADC:.85", 1.35, 2.1, .85, .92, .16, (.36, .02), (.20, .20, .38), hoof="#D9D2C0:.8", tail=.14, ears=.10, belly=1.12)
@prop("brown bear", "animal")
def f(b): beast(b, "brown", 1.25, 1.9, .82, .9, .15, (.34, .06), (.20, .20, .34), hoof="dark", tail=.12, ears=.10, belly=1.12)
@prop("wolf", "animal")
def f(b, m="grey"): beast(b, m, .80, 1.05, .30, .36, .05, (.20, .22), (.11, .12, .26), "cream", tail=.45, ears=.11)
@prop("dog", "animal")
def f(b, m="tan"): beast(b, m, .55, .72, .24, .27, .04, (.14, .20), (.09, .10, .17), "cream", "cream", tail=.28, ears=.09)
@prop("cat", "animal")
def f(b, m="orange"): beast(b, m, .28, .42, .15, .16, .024, (.07, .10), (.062, .062, .06), "cream", "cream", tail=0, ears=.055); b.tube(spl([(0, .20, .24), (.02, .34, .30), (-.02, .40, .44), (.03, .42, .54)], 5), .016, m, 8)
@prop("horse", "animal")
def f(b, m="brown"): hy, hz = beast(b, m, 1.55, 1.65, .50, .60, .075, (.40, .62), (.13, .15, .42), tail=.9, ears=.12); b.plate([(0, hy + .12, hz + .20), (0, hy + .26, hz + .16), (0, -.42, 1.62), (0, -.60, 1.56)], .06, "dark")
@prop("cow", "animal")
def f(b): beast(b, "cream", 1.40, 1.75, .70, .78, .085, (.36, .10), (.17, .18, .34), tail=.8, ears=.12, belly=1.1); [b.ball(p, s, "dark", 18) for p, s in (((.27, -.1, 1.12), (.12, .30, .22)), ((-.28, .35, 1.08), (.11, .26, .25)), ((-.24, -.5, 1.15), (.12, .18, .16)), ((.24, .55, 1.0), (.12, .18, .2)))]; b.ball((0, .45, .60), (.17, .2, .12), "pink", 16)
@prop("reindeer", "animal")
def f(b):
    hy, hz = beast(b, "#7C6650:.85", 1.10, 1.35, .42, .50, .055, (.32, .40), (.10, .12, .30), "#A9977F:.85", tail=.12, ears=.10)
    for s in (-1, 1): p = spl([(s * .06, hy + .06, hz + .10), (s * .24, hy + .22, hz + .34), (s * .36, hy + .16, hz + .62), (s * .26, hy - .02, hz + .84)], 5); b.tube(p, .020, "sand", 8); [b.tube([p[i], tuple(V(*p[i]) + d)], [.016, .007], "sand", 6) for i, d in ((3, V(s * .02, -.20, .14)), (7, V(s * .12, .14, .10)), (10, V(s * .10, .12, .14)), (12, V(-s * .02, -.14, .12)))]
@prop("camel", "animal")
def f(b, saddle=True): beast(b, "#B98E58:.85", 1.75, 1.75, .60, .66, .075, (.62, .78), (.12, .13, .30), tail=.6, hump=.10, ears=.08); b.ball((0, .02, 1.82), (.24, .34, .34), "#B98E58:.85", 24); saddle and (b.box((0, -.02, 1.62), (.66, .52, .10), "coral", .04), [b.box((s * .36, 0, 1.36), (.08, .46, .46), ("teal", "amber")[s > 0], .03) for s in (-1, 1)])
@prop("elephant", "animal")
def f(b): m = "#767C7E:.8"; hy, hz = beast(b, m, 2.9, 2.9, 1.5, 1.75, .30, (.45, .20), (.45, .52, .40), tail=1., ears=0, belly=1.08); b.tube(spl([(0, hy - .30, hz - .15), (0, hy - .62, hz - .70), (0, hy - .58, hz - 1.35), (0, hy - .80, hz - 1.75)], 6), [.24 - .007 * i for i in range(len(spl([(0, 0, 0)] * 4, 6)))], m, 16); [(b.ball((s * .62, hy + .30, hz + .02), (.34, .07, .52), m, 24), b.tube([(s * .24, hy - .30, hz - .35), (s * .28, hy - .75, hz - .62), (s * .27, hy - 1.05, hz - .50)], [.07, .055, .015], "cream", 12)) for s in (-1, 1)]
@prop("monkey", "animal")
def f(b, m="brown"): b.ball((0, 0, .26), (.13, .12, .19), m, 20); b.ball((0, -.03, .52), .115, m, 20); b.ball((0, -.10, .50), (.080, .05, .075), "tan", 16); [(b.ball((s * .118, -.02, .53), .036, "tan", 10), b.ball((s * .032, -.145, .525), .013, "black", 8), b.tube([(s * .11, 0, .38), (s * .20, -.08, .24), (s * .10, -.18, .20)], [.036, .03, .026], m, 10), b.tube([(s * .08, -.02, .12), (s * .15, -.20, .13), (s * .11, -.24, .02)], [.045, .036, .03], m, 10)) for s in (-1, 1)]; b.tube(spl([(0, .11, .14), (.05, .30, .06), (.10, .38, .24), (.02, .34, .36)], 5), .018, m, 8)
@prop("parrot", "animal")
def f(b, m="red"): b.loft([(-.09, .20, .03, .035), (-.05, .185, .045, .05), (.02, .11, .055, .075), (.10, .0, .035, .045), (.32, -.20, .012, .008)], m, 14); b.ball((0, -.08, .205), .045, m, 14); b.tube([(0, -.115, .21), (0, -.15, .195), (0, -.148, .165)], [.022, .016, .004], "dark", 8); [b.ball((s * .036, -.098, .222), .010, "black", 8) for s in (-1, 1)]
@prop("parrot wing", "animal")
def f(b, m="blue", side=1): b.plate([(0, -.05, 0), (side * .20, -.08, 0), (side * .40, .02, 0), (side * .30, .08, 0), (side * .14, .12, 0), (0, .10, 0)], .012, m); b.plate([(0, -.05, .008), (side * .18, -.07, .008), (side * .16, .02, .008), (0, .04, .008)], .010, "amber")
def flyer(k, path, turn, m="red", w="blue", size=1., rate=3.2, what="flying parrots", phase=0.):
    """A bird with beating wings along path(t)."""
    o = k.put("parrot", (0, 0, 0), k=size, air=True, m=m); W = [k.link("parrot wing", k.mesh("parrot wing", m=w, side=s), (s * .04, 0, .14)) for s in (-1, 1)]
    for q in W: q.parent = o
    k.move(o, lambda t: (path(t), (0, 0, turn(t))), what); k.each(lambda t: [setattr(q, "rotation_euler", (0, -s * (.25 + .85 * math.sin(2 * math.pi * rate * t + phase)), 0)) for q, s in zip(W, (-1, 1))]); return o
@prop("snake", "animal")
def f(b, m="green"): P = [(.16 * math.sin(4.2 * y), y, .05 + (.20 * max(0, -y - .75))) for y in np.linspace(-1., 1.2, 40)]; b.tube(P, [.05 * min(1, (40 - i) / 16) for i in range(40)], m, 12); b.ball((P[0][0], -1.05, .115), (.058, .09, .042), m, 16)
@prop("frog", "animal")
def f(b): m = "#4E8E3A:.35"; b.ball((0, 0, .06), (.055, .08, .05), m, 18); [(b.ball((s * .03, -.05, .108), .018, m, 10), b.ball((s * .034, -.062, .112), .009, "black", 8), b.tube([(s * .05, .04, .05), (s * .10, -.01, .05), (s * .07, .06, .008)], [.02, .016, .01], m, 8), b.tube([(s * .04, -.05, .05), (s * .065, -.08, .008)], [.012, .010], m, 8)) for s in (-1, 1)]
@prop("seal", "animal")
def f(b, m="grey"): b.loft([(-.82, .56, .05, .05), (-.76, .56, .11, .11), (-.62, .54, .145, .14), (-.44, .38, .19, .20), (-.12, .24, .28, .24), (.35, .19, .24, .19), (.8, .12, .11, .10), (1.0, .08, .05, .04)], m, 22); b.ball((0, -.86, .575), (.035, .02, .025), "black", 10); [(b.ball((s * .08, -.74, .63), .02, "black", 8), b.plate([(s * .22, -.28, .14), (s * .55, -.12, .02), (s * .50, .06, .02), (s * .22, -.02, .12)], .03, m), b.plate([(0, .92, .08), (s * .24, 1.22, .05), (s * .06, 1.24, .05)], .025, m)) for s in (-1, 1)]
@prop("penguin", "animal")
def f(b): b.lathe([(.12, .03), (.19, .16), (.20, .36), (.15, .56), (.10, .64)], "black", 22); b.ball((0, -.060, .33), (.165, .170, .285), "white", 32); b.ball((0, 0, .72), (.105, .115, .11), "black", 20); b.tube([(0, -.10, .72), (0, -.20, .70)], [.028, .006], "amber", 8); [(b.ball((s * .05, -.095, .75), .013, "white", 8), b.plate([(s * .18, 0, .52), (s * .29, .03, .24), (s * .24, .05, .22), (s * .17, .05, .44)], .03, "black"), b.box((s * .07, -.07, .02), (.09, .17, .035), "amber", .012), b.ball((s * .075, -.05, .66), (.03, .04, .04), "amber", 10)) for s in (-1, 1)]

# ── in the sea (their middle at z = 0, nose to -Y) ──
@prop("fish", "sea animal")
def f(b, m="amber", stripe="cream", flat=.35): b.loft([(-.50, 0, .02, .03), (-.42, 0, .07 * flat / .35, .13), (-.20, .01, .12 * flat / .35, .23), (.06, .01, .12 * flat / .35, .23), (.30, 0, .06, .12), (.42, 0, .02, .05)], m, 18); b.loft([(-.16, .01, .124 * flat / .35, .238), (-.05, .01, .128 * flat / .35, .242), (.0, .01, .124 * flat / .35, .236)], stripe, 18); b.plate([(0, .38, 0), (0, .62, .22), (0, .55, 0), (0, .62, -.22)], .02, m); b.plate([(0, -.18, .20), (0, .02, .36), (0, .24, .13)], .016, stripe); [(b.ball((s * .075 * flat / .35, -.33, .05), .03, "white", 10), b.ball((s * .090 * flat / .35, -.345, .05), .017, "black", 8), b.plate([(s * .10, -.10, -.04), (s * .24, .06, -.10), (s * .11, .05, -.02)], .012, stripe)) for s in (-1, 1)]
@prop("shark", "sea animal")
def f(b): m = "#5E7480:.4"; b.loft([(-1.75, .05, .03, .03), (-1.6, .04, .16, .12), (-1.1, .02, .30, .29), (-.4, 0, .36, .38), (.3, .02, .29, .30), (1.0, .06, .13, .14), (1.45, .09, .05, .07)], m, 26); b.loft([(-1.35, -.12, .19, .10), (-.9, -.16, .26, .15), (-.2, -.19, .27, .17), (.5, -.12, .18, .11), (.9, -.03, .09, .06)], "cream", 22); b.plate([(0, -.35, .34), (0, .10, .82), (0, .22, .80), (0, .18, .28)], .05, m); b.plate([(0, 1.32, .10), (0, 1.85, .72), (0, 1.66, .10), (0, 1.75, -.30)], .045, m); [(b.plate([(s * .28, -.62, -.12), (s * .95, -.05, -.32), (s * .88, .06, -.32), (s * .26, -.18, -.14)], .04, m), b.ball((s * .20, -1.32, .09), .028, "black", 10)) for s in (-1, 1)]
@prop("whale", "sea animal")
def f(b):
    """11 m long."""
    m = "#2F5666:.45"; b.loft([(-5.5, 0, .5, .35), (-5.2, .02, 1.0, .75), (-4.0, .05, 1.35, 1.15), (-2.0, .05, 1.45, 1.30), (.5, .1, 1.15, 1.05), (3.0, .2, .55, .52), (4.7, .3, .22, .18)], m, 32); b.loft([(-5.3, -.32, .85, .45), (-4.0, -.42, 1.18, .82), (-2.0, -.46, 1.22, .92), (0, -.36, .9, .72), (1.4, -.2, .5, .42)], "cream", 28); [b.tube([(x, y, -.62 - .30 * math.cos(x * .9) * (1 - ((y + 3.4) / 2.6) ** 2) - .32) for y in np.linspace(-5.0, -1.2, 9)], .03, "grey", 6) for x in np.linspace(-.8, .8, 7)]
    for s in (-1, 1): b.plate([(0, 4.4, .3), (s * 1.9, 5.6, .35), (s * 1.6, 5.9, .35), (0, 5.2, .3)], .12, m); b.plate([(s * 1.2, -3.0, -.4), (s * 3.2, -1.4, -.9), (s * 2.9, -.9, -.9), (s * 1.2, -1.9, -.4)], .14, m); b.ball((s * 1.28, -4.3, -.05), .08, "black", 10)
@prop("turtle", "sea animal")
def f(b): b.ball((0, 0, .02), (.42, .52, .24), "#5A6B34:.5", 28, shape=lambda d: 1 + .03 * math.sin(9 * d[0]) * math.sin(9 * d[1])); b.ball((0, 0, -.03), (.40, .50, .13), "sand", 24); b.ball((0, -.66, .03), (.12, .17, .11), "#7E8F52:.5", 18); [(b.ball((s * .085, -.74, .07), .02, "black", 8), b.plate([(s * .26, -.36, 0), (s * .95, -.20, -.02), (s * .90, .0, -.02), (s * .30, -.14, 0)], .05, "#7E8F52:.5"), b.plate([(s * .24, .34, 0), (s * .50, .66, 0), (s * .30, .64, 0)], .04, "#7E8F52:.5")) for s in (-1, 1)]
@prop("jellyfish", "sea animal")
def f(b, col="#F0A79A"):
    from .props_body import film
    M = film("jelly " + col, col, 1.3, .10, 1.6); b.lathe([(0, .30), (.16, .28), (.30, .18), (.36, .02), (.33, -.05), (.24, .02), (0, .06)], M, 28, caps=False); b.ball((0, 0, .12), (.13, .13, .08), "glow:%s:1.6" % col, 12)
    for i in range(12): a = i * .5236; b.tube([(.30 * math.cos(a) * (1 - .3 * q) + .05 * math.sin(7 * q + i), .30 * math.sin(a) * (1 - .3 * q) + .05 * math.cos(6 * q + i), -.04 - 1.3 * q) for q in np.linspace(0, 1, 9)], .010, M, 5)
    for i in range(4): a = i * 1.57; b.tube([(.09 * math.cos(a) + .06 * math.sin(6 * q + i), .09 * math.sin(a) + .06 * math.cos(5 * q + i), .04 - .85 * q) for q in np.linspace(0, 1, 8)], [.05 - .005 * j for j in range(8)], M, 7)
@prop("octopus", "sea animal")
def f(b): m = "coral"; b.ball((0, .05, .52), (.24, .27, .30), m, 26); b.ball((0, 0, .24), (.20, .20, .15), m, 20); [(b.ball((s * .13, -.15, .33), .058, "cream", 12), b.ball((s * .14, -.195, .335), .028, "black", 10)) for s in (-1, 1)]; [b.tube(spl([(.13 * math.cos(a), .13 * math.sin(a), .18), (.36 * math.cos(a), .36 * math.sin(a), .07), (.62 * math.cos(a + .25), .62 * math.sin(a + .25), .06), (.72 * math.cos(a + .6), .72 * math.sin(a + .6), .16)], 5), [.075 - .0042 * j for j in range(len(spl([(0, 0, 0)] * 4, 5)))], m, 10) for a in np.arange(8) * .785 + .3]
@prop("crab", "sea animal")
def f(b): m = "red"; b.ball((0, 0, .12), (.17, .12, .07), m, 20); [([b.tube([(s * .13, y, .11), (s * .26, y * 1.3, .17), (s * .33, y * 1.6, .01)], [.02, .016, .006], m, 7) for y in (-.05, .02, .09)], b.tube([(s * .12, -.08, .12), (s * .22, -.18, .13), (s * .16, -.27, .14)], .02, m, 8), b.ball((s * .15, -.30, .14), (.05, .07, .04), m, 12), b.ball((s * .05, -.11, .20), .017, "black", 8), b.rod((s * .05, -.10, .14), (s * .05, -.11, .19), .007, m, seg=6)) for s in (-1, 1)]
@prop("coral bush", "sea bed")
def f(b, m="coral", seed=0):
    r = np.random.default_rng(seed)
    def arm(p, d, l, q, n):
        e = p + d * l; b.tube([tuple(p), tuple((p + e) / 2 + r.normal(0, .02, 3)), tuple(e)], [q, q * .88, q * .78], m, 9)
        if n: [arm(e, (lambda v: v / np.linalg.norm(v))(d + r.normal(0, .5, 3) + [0, 0, .2]), l * .78, q * .74, n - 1) for _ in range(2)]
        else: b.ball(tuple(e), q * 1.05, "cream", 8)
    [arm(V(r.uniform(-.1, .1), r.uniform(-.1, .1), -.05), (lambda v: v / np.linalg.norm(v))(V(math.cos(a) * .6, math.sin(a) * .6, 1.)), .30, .065, 3) for a in np.arange(4) * 1.57 + r.uniform(0, 1)]
@prop("coral fan", "sea bed")
def f(b, m="purple", seed=0): r = np.random.default_rng(seed); b.rod((0, 0, -.05), (0, 0, .2), .04, m); [b.tube([(0, 0, .15), (math.sin(a) * .35, .02 * math.sin(3 * a), .15 + math.cos(a) * .35), (math.sin(a * 1.15) * L, .05 * math.sin(5 * a), .15 + math.cos(a * 1.15) * L)], [.026, .018, .006], m, 6) for a, L in zip(np.linspace(-1.25, 1.25, 19), r.uniform(.72, .95, 19))]; [b.tube([(math.sin(a) * q, .02, .15 + math.cos(a) * q) for a in np.linspace(-1.2, 1.2, 14)], .008, m, 5) for q in (.35, .5, .65)]
@prop("brain coral", "sea bed")
def f(b, m="teal"): b.ball((0, 0, 0), (.5, .46, .38), m, 48, True, shape=lambda d: 1 + .035 * math.sin(16 * d[0] + 4 * math.sin(9 * d[1])) + .02 * math.sin(14 * d[1]))
@prop("sponge", "sea bed")
def f(b, m="amber"): [b.lathe([(r * .7, 0), (r, h * .5), (r * .95, h), (r * .65, h), (r * .55, h * .6), (0, h * .55)], m, 18, at=(x, y, -.03)) for x, y, r, h in ((0, 0, .16, .75), (.26, .08, .13, .52), (-.22, .12, .12, .60), (.05, -.24, .10, .36))]
@prop("kelp", "sea bed")
def f(b, h=5., seed=0):
    r = np.random.default_rng(seed); P = [(.18 * math.sin(1.7 * z + seed), .14 * math.cos(1.3 * z + seed), z) for z in np.linspace(0, h, 18)]; b.tube(P, [.035 - .0015 * i for i in range(18)], "#4F6B2A:.5", 7)
    for i in range(1, 18):
        for s in (-1, 1): p = V(*P[i]); a = r.uniform(0, 6.3); d = V(math.cos(a), math.sin(a), .55) * r.uniform(.35, .6); q = V(-math.sin(a), math.cos(a), 0) * .055; b.add([tuple(p), tuple(p + d * .5 + q), tuple(p + d), tuple(p + d * .5 - q)], [(0, 1, 2, 3)], ("#5F7F33:.5", "#7C9A3E:.5")[i % 2])
@prop("starfish", "sea bed")
def f(b, m="orange"): b.plate([((.22 if i % 2 == 0 else .085) * math.sin(i * .6283), (.22 if i % 2 == 0 else .085) * math.cos(i * .6283), .03) for i in range(10)], .05, m)
@prop("ship wreck", "sea bed")
def f(b):
    """The front half of an old wooden ship, leaning. 9 m."""
    def hull(y): q = min(1, (y + 4.5) / 4); return 1.9 * q ** .6
    Y = np.linspace(-4.4, 4.2, 15)
    for i, y in enumerate(Y): w = hull(y); b.tube([(-w, y, 2.8), (-w * .92, y, 1.2), (-w * .5, y, .15), (0, y, -.1), (w * .5, y, .15), (w * .92, y, 1.2), (w, y, 2.8 if i % 3 else 1.9)], .10, "darkwood", 8)
    for z, k in ((.35, .62), (.85, .82), (1.35, .94), (1.85, .97), (2.35, 1.), (2.8, 1.02)):
        for s in (-1, 1):
            for a, c in ((-4.4, -1.6), (-1.2, 1.4), (1.5, 4.2)):
                if (int(z * 10) + int(a) + s) % 5 == 0: continue
                b.tube([(s * hull(y) * k, y, z) for y in np.linspace(a, c, 6)], .085, "wood", 6)
    b.rod((0, -1., 0), (.6, -.6, 6.2), .16, "darkwood"); b.rod((-1.6, -.8, 4.4), (2.2, -.7, 4.9), .09, "darkwood"); b.rod((0, -4.3, 2.6), (0, -6.6, 3.8), .10, "darkwood"); b.add([(-1.4, -.78, 4.3), (.3, -.75, 4.6), (.1, -.5, 2.6), (-1.2, -.4, 2.9)], [(0, 1, 2, 3)], "sand")
@prop("mini submarine", "sea bed")
def f(b, m="amber"): b.loft([(-1.0, 0, .45, .45), (-.6, 0, .78, .74), (.2, 0, .78, .74), (1.0, 0, .45, .42), (1.4, 0, .18, .18)], m, 28); b.ball((0, -.78, .04), .60, "glass", 28); b.ball((0, -.74, .02), (.50, .50, .50), "#16262C:.1", 22); b.lathe([(.32, .60), (.32, 1.0), (.26, 1.06), (0, 1.06)], m, 22); [(b.rod((s * .75, -.9, -.62), (s * .75, 1.0, -.62), .10, "dark"), b.rod((s * .62, -.8, .42), (s * .62, -1.05, .42), .13, "iron"), b.ball((s * .62, -1.05, .42), .10, "glow:#FFF1D0:18", 12), b.box((s * .55, 1.1, 0), (.5, .3, .05), "dark", .02)) for s in (-1, 1)]; b.tube([(.45, -1.0, -.45), (.55, -1.45, -.35), (.35, -1.75, -.55)], .05, "steel", 10)
@prop("smoking vent", "sea bed")
def f(b, h=2.4): b.lathe([(.75, 0), (.5, h * .3), (.42, h * .55), (.26, h * .85), (.24, h), (.14, h), (.12, h * .9)], "darkrock", 14); b.lathe([(.35, 0), (.25, h * .3), (.14, h * .6), (.07, h * .6)], "darkrock", 12, at=(.8, .3, 0)); b.lathe([(.13, h * .97), (0, h * .97)], "glow:#FF8A3C:9", 12)

# ── plants ──
@prop("jungle tree", "nature")
def f(b, h=16., seed=0):
    r = np.random.default_rng(seed); q = h * .035; b.tube(spl([(0, 0, -.2), (.1, 0, h * .3), (-.1, .1, h * .62), (0, 0, h * .86)], 6), [q * (1.05 - .025 * i) for i in range(len(spl([(0, 0, 0)] * 4, 6)))], "brown", 16)
    for i in range(6): a = i * 1.05 + r.uniform(-.2, .2); d = V(math.cos(a), math.sin(a), 0); e = V(-math.sin(a), math.cos(a), 0) * .07; b.add([tuple(d * q * .5 + e + [0, 0, h * .13]), tuple(d * q * .5 - e + [0, 0, h * .13]), tuple(d * q * 3.2 + e * .6 + [0, 0, -.05]), tuple(d * q * 3.2 - e * .6 + [0, 0, -.05]), tuple(d * q * .4 + [0, 0, -.1])], [(0, 2, 3, 1), (0, 4, 2), (1, 3, 4)], "brown")
    for i in range(12): a = i * 2.4; w = h * .20 * r.uniform(.4, 1.3); L = r.normal(size=(4, 3)) * 2.4; p = r.uniform(0, 6, 4); s = h * r.uniform(.10, .16); b.ball((w * math.cos(a), w * math.sin(a), h * r.uniform(.72, 1.0)), (s, s, s * .62), ("darkleaf", "leaf")[i % 3 == 0], 16, shape=lambda d, L=L, p=p: 1 + .10 * float(np.sin(L @ d + p).sum()))
@prop("fern", "nature")
def f(b, s=1., seed=0, m="leaf"):
    r = np.random.default_rng(seed)
    for i in range(11):
        a = i * 2 * math.pi / 11 + r.uniform(-.2, .2); L = s * r.uniform(.8, 1.15); d = V(math.cos(a), math.sin(a), 0); e = V(-math.sin(a), math.cos(a), 0); P = [d * L * t + [0, 0, s * (1.9 * t - 1.35 * t * t)] for t in np.linspace(0, 1, 12)]; b.tube([tuple(p) for p in P], .010 * s, m, 5)
        for j in range(1, 11): w = .24 * s * math.sin(math.pi * (j / 11) ** .8) + .02; t = (P[j + 1] - P[j]) * .55; [b.add([tuple(P[j]), tuple(P[j] + e * q * w * .6 + t * 1.2 + [0, 0, .02]), tuple(P[j] + e * q * w + t - [0, 0, .03 * s]), tuple(P[j] + e * q * w * .5 - t * .1)], [(0, 1, 2, 3)], m) for q in (-1, 1)]
@prop("big leaf plant", "nature")
def f(b, s=1., seed=0, m="darkleaf"):
    r = np.random.default_rng(seed)
    for i in range(8):
        a = i * .785 + r.uniform(-.25, .25); h = s * r.uniform(.8, 1.5); L = s * r.uniform(.55, .8); d = V(math.cos(a), math.sin(a), 0); e = V(-math.sin(a), math.cos(a), 0); q = d * h * .45 + [0, 0, h]; b.tube([(0, 0, 0), tuple(d * h * .16 + [0, 0, h * .6]), tuple(q)], .014 * s, "leaf", 6); P = [(t, w) for t, w in ((0, 0), (.12, .22), (.35, .33), (.65, .24), (1, 0))]; v = [q + d * L * t + [0, 0, -.55 * L * t * t] for t, _ in P]
        b.add([tuple(p) for p in v] + [tuple(p + e * w * L + [0, 0, .06 * L]) for p, (_, w) in zip(v, P)] + [tuple(p - e * w * L + [0, 0, .06 * L]) for p, (_, w) in zip(v, P)], [f_ for j in range(4) for f_ in ((j, j + 1, 5 + j + 1, 5 + j), (j, 10 + j, 10 + j + 1, j + 1))], m, True)
@prop("liana", "nature")
def f(b, L=6., seed=0): r = np.random.default_rng(seed); P = [(.10 * math.sin(1.4 * z + seed), .08 * math.cos(1.1 * z), -z) for z in np.linspace(0, L, 16)]; b.tube(P, .025, "#4C5A2C:.8", 7); [b.add([tuple(V(*P[i])), tuple(V(*P[i]) + [.12 * math.cos(a), .12 * math.sin(a), .02]), tuple(V(*P[i]) + [.2 * math.cos(a + .2), .2 * math.sin(a + .2), -.10])], [(0, 1, 2)], "leaf") for i, a in enumerate(r.uniform(0, 6.3, 16))]
@prop("cactus", "nature")
def f(b, h=3.2):
    m = "#5B7F4B:.7"; rib = lambda P, q: b.tube(P, q, m, 18); rib([(0, 0, -.1), (0, 0, h * .5), (0, 0, h * .93), (0, 0, h * .99)], [.20, .22, .19, .06]); [b.rod((.215 * math.cos(a), .215 * math.sin(a), 0), (.205 * math.cos(a), .205 * math.sin(a), h * .92), .022, "#456A3C:.7", seg=6) for a in np.arange(10) * .628]
    for s, z, e in ((-1, .42, .34), (1, .55, .28)): rib(spl([(s * .1, 0, h * z), (s * .45, 0, h * z + .02), (s * .62, 0, h * z + .25), (s * .62, 0, h * (z + e))], 5), [.12] * (len(spl([(0, 0, 0)] * 4, 5)) - 1) + [.05])
    b.ball((0, 0, h), .06, "pink", 10)
@prop("tumbleweed", "nature")
def f(b): r = np.random.default_rng(3); [b.tube([tuple(.42 * (V(math.cos(a + t) * math.sin(c), math.sin(a + t) * math.sin(c), math.cos(c)) * math.cos(.3 * t) + V(0, 0, .15 * math.sin(2 * t)))) for t in np.linspace(0, 4.6, 14)], .008, "tan", 5) for a, c in zip(r.uniform(0, 6.3, 34), r.uniform(.4, 2.7, 34))]
@prop("rock arch", "nature")
def f(b, m="clay"): b.tube(spl([(-5, 0, -1), (-4.6, 0, 4), (-2.2, .2, 7.6), (1.5, 0, 8.0), (4.0, 0, 5.2), (5.0, 0, 1.6), (5.4, 0, -1)], 5), [2.2 - .9 * math.sin(math.pi * i / 30) + .18 * math.sin(i * 2.1) for i in range(31)], m, 16)
@prop("iceberg", "nature")
def f(b, seed=0, size=10.):
    s = size; r = np.random.default_rng(seed); D = r.normal(size=(16, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; q = r.uniform(.62, 1., 16); b.ball((0, 0, 0), (s, s * .8, s * .85), "ice", 30, True, shape=lambda d: float(min(1.25, np.min(np.where(D @ d > .08, q / np.maximum(D @ d, .08), 9))))); b.ball((0, 0, s * .03), (s * .96, s * .77, s * .86), "snow", 30, True, shape=lambda d: float(min(1.25, np.min(np.where(D @ d > .08, q / np.maximum(D @ d, .08), 9)))) * (1.02 if d[2] > .45 else .90))
@prop("snow scooter", "vehicle")
def f(b, m="amber"): b.loft([(-1.1, .55, .10, .06), (-.8, .60, .30, .16), (-.3, .66, .34, .20), (.4, .58, .26, .14), (1.2, .56, .24, .12)], m, 18); b.box((0, .45, .74), (.42, 1.3, .16), "black", .06); b.box((0, .4, .22), (.40, 1.7, .36), "rubber", .12); b.plate([(-.26, -.62, .80), (.26, -.62, .80), (.20, -.42, 1.12), (-.20, -.42, 1.12)], .015, "tintglass"); b.rod((-.36, -.28, 1.0), (.36, -.28, 1.0), .02, "black"); [(b.tube([(s * .42, -1.55, .16), (s * .42, -1.35, .04), (s * .42, -.35, .03)], .05, "dark", 8), b.rod((s * .42, -.8, .06), (s * .22, -.75, .5), .03, "steel"), b.ball((s * .12, -1.08, .60), .05, "glow:#FFF1D0:9", 10)) for s in (-1, 1)]
@prop("dome tent", "building")
def f(b, m="orange", r=1.8): b.lathe([(r, 0), (r * .96, r * .35), (r * .78, r * .66), (r * .45, r * .87), (0, r * .94)], m, 10, smooth=False); b.plate([(-.5, -r * .955, 0), (.5, -r * .955, 0), (.42, -r * .86, .95), (0, -r * .80, 1.18), (-.42, -r * .86, .95)], .05, "dark"); [b.tube([(r * 1.01 * math.cos(a) * math.cos(t), r * 1.01 * math.sin(a) * math.cos(t), r * .96 * math.sin(t)) for t in np.linspace(0, math.pi, 13)], .022, "cream", 6) for a in (.3, 1.35, 2.4)]
@prop("cabin", "building")
def f(b, m="red", w=6., d=4.5, night=False, snow=True):
    b.box((0, 0, 1.45), (w, d, 2.5), m, .02); [b.box((x, -d / 2 - .01, 1.45), (.03, .03, 2.5), "dark") for x in np.arange(-w / 2 + .3, w / 2, .3)]; [b.quad([(s * (w / 2 + .3), -d / 2 - .4, 2.55), (s * (w / 2 + .3), d / 2 + .4, 2.55), (0, d / 2 + .4, 4.1), (0, -d / 2 - .4, 4.1)], "snow" if snow else "dark") for s in (-1, 1)]; [b.add([(-w / 2, y, 2.7), (w / 2, y, 2.7), (0, y, 4.05)], [(0, 1, 2)], m) for y in (-d / 2, d / 2)]
    b.box((-.9, -d / 2 - .03, 1.25), (1.0, .08, 2.0), "white", .01); [(b.box((x, -d / 2 - .03, 1.65), (1.0, .07, 1.0), "white", .01), b.box((x, -d / 2 - .06, 1.65), (.84, .05, .84), "glow:#FFD9A0:%s" % (5 if night else 1.2)), b.box((x, -d / 2 - .09, 1.65), (.04, .03, .84), "white"), b.box((x, -d / 2 - .09, 1.65), (.84, .03, .04), "white")) for x in (1.0, 2.2, -2.2)]; [b.box((x, y, .1), (.3, .3, .3), "dark") for x in (-w / 2 + .3, 0, w / 2 - .3) for y in (-d / 2 + .3, d / 2 - .3)]; b.box((1.6, .6, 4.0), (.45, .45, 1.3), "brick")

# ── weather ──
@prop("lightning bolt", "weather")
def f(b, h=60., seed=0):
    r = np.random.default_rng(seed); P = [V(0, 0, h)]
    while P[-1][2] > 0: P.append(P[-1] + V(r.normal(0, h * .035), r.normal(0, h * .02), -h * r.uniform(.03, .07)))
    P[-1][2] = 0; b.tube([tuple(p) for p in P], h * .0050, "glow:#DCE8FF:60", 6)
    for i in range(3, len(P) - 3, 3):
        q = [P[i]]; [q.append(q[-1] + V(r.normal(0, h * .02) + (-1) ** i * h * .035, 0, -h * r.uniform(.02, .05))) for _ in range(r.integers(3, 6))]; b.tube([tuple(p) for p in q], h * .0022, "glow:#C6D8FF:34", 5)
@prop("tornado", "weather")
def f(b, h=70.):
    """Its funnel; turn it with spin and add puffs at its foot."""
    def m(nt): P = add(nt, "ShaderNodeTexCoord").outputs["Object"]; w = add(nt, "ShaderNodeTexNoise", {"Vector": add(nt, "ShaderNodeMapping", {0: P, "Scale": (.16, .16, .045)}).outputs[0], "Scale": 1., "Detail": 6}).outputs[0]; f = add(nt, "ShaderNodeLayerWeight", {"Blend": .4}).outputs["Facing"]; k = mul(nt, math_(nt, "SUBTRACT", 1, math_(nt, "POWER", f, 2.5)), stretch(nt, w, .12, .42), math_(nt, "SUBTRACT", 1, stretch(nt, xyz(nt, add(nt, "ShaderNodeTexCoord").outputs["Generated"])[2], .30, .62))); e = add(nt, "ShaderNodeEmission", {0: mixc(nt, stretch(nt, w, .3, .7), srgb("#141C1F"), srgb("#56625F") if not NIGHT[0] else srgb("#A9B8B8")), 1: .42 if NIGHT[0] else .62}); add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeMixShader", {0: k, 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: e.outputs[0]}).outputs[0]})
    M_ = custom("tornado", m); P = [(h * .05 * math.sin(3.2 * z), h * .03 * math.sin(2.1 * z), h * z) for z in np.linspace(0, 1, 24)]; [b.tube(P, [h * s * (.018 + .16 * (i / 23) ** 2.1) for i in range(24)], M_, 28) for s in (1., .72)]
@prop("weather station", "weather")
def f(b, h=3.2): b.rod((0, 0, 0), (0, 0, h), .04, "white"); [b.rod((.7 * math.cos(a), .7 * math.sin(a), 0), (0, 0, h * .45), .018, "steel") for a in (.5, 2.6, 4.7)]; b.rod((-.55, 0, h - .25), (.55, 0, h - .25), .02, "white"); [b.lathe([(.13, h * .58 + .05 * i), (.15, h * .58 + .02 + .05 * i), (.06, h * .58 + .04 + .05 * i)], "white", 20, caps=False) for i in range(6)]; b.box((0, -.10, h * .38), (.30, .16, .40), "cream", .02); b.box((0, -.185, h * .40), (.2, .01, .13), "glow:teal:3"); b.box((.32, 0, h * .72), (.5, .03, .34), "#12263E:.15")
@prop("wind cups", "weather")
def f(b): b.rod((0, 0, -.12), (0, 0, .04), .018, "steel"); [(b.rod((0, 0, 0), (.20 * math.cos(a), .20 * math.sin(a), 0), .009, "steel", seg=6), b.ball((.23 * math.cos(a), .23 * math.sin(a), 0), .055, "coral", 12)) for a in (0, 2.094, 4.189)]
@prop("wind vane", "weather")
def f(b): b.rod((0, -.25, 0), (0, .22, 0), .012, "steel"); b.lathe([(.035, 0), (0, .10)], "coral", 10, at=(0, -.25, -.05)); b.plate([(0, .10, -.02), (0, .30, -.10), (0, .30, .14), (0, .10, .02)], .012, "coral")
@prop("snowflake", "weather")
def f(b, r=.5): [([b.rod((0, 0, 0), (r * math.cos(a), 0, r * math.sin(a)), r * .035, "ice", seg=6)] + [b.rod((r * q * math.cos(a), 0, r * q * math.sin(a)), (r * q * math.cos(a) + r * L * math.cos(a + s * .9), 0, r * q * math.sin(a) + r * L * math.sin(a + s * .9)), r * .028, "ice", seg=6) for q, L in ((.45, .28), (.72, .20)) for s in (-1, 1)]) for a in np.arange(6) * 1.0472]
@prop("thermometer", "weather")
def f(b, h=1.6, fill=.7): b.box((0, .05, h / 2), (.34, .05, h), "cream", .03); b.rod((0, 0, .16), (0, 0, h - .12), .045, "white"); b.ball((0, 0, .15), .09, "red", 18); b.rod((0, -.02, .16), (0, -.02, .16 + (h - .34) * fill), .034, "red"); [b.box((.10, .02, .28 + (h - .5) * i / 10), (.08 if i % 5 else .13, .01, .008), "dark") for i in range(11)]
@prop("umbrella", "weather")
def f(b, m="coral"): b.rod((0, 0, 0), (0, 0, 1.0), .012, "steel"); b.lathe([(.55, .82), (.42, .95), (.22, 1.02), (0, 1.04)], m, 8, smooth=False); b.tube([(0, 0, 0), (0, -.03, -.06), (0, -.08, -.05)], .016, "darkwood", 8)
@prop("lava bomb", "volcano")
def f(b): b.ball((0, 0, 0), 1., "glow:#FF6A24:7", 12, shape=lambda d: 1 + .2 * math.sin(4 * d[0]) * math.sin(5 * d[1] + 1)); [b.ball((.35 * math.cos(a), .35 * math.sin(a), .3 * math.sin(3 * a)), .72, "darkrock", 8) for a in (0, 1.6, 3.1, 4.6)]
