"""Sports gear. No maker, club or league: plain colours only."""
from .core import *

@prop("soccer ball", "sport")
def f(b, r=.11):
    p = (1 + 5 ** .5) / 2; ico = np.array([(x, y * p, 0) for x in (-1, 1) for y in (-1, 1)] + [(0, x, y * p) for x in (-1, 1) for y in (-1, 1)] + [(y * p, 0, x) for x in (-1, 1) for y in (-1, 1)]); ico /= np.linalg.norm(ico[0]); b.ball((0, 0, r), r, "white", 20)
    for d in ico: a = np.cross(d, [.3, .5, .8]); a /= np.linalg.norm(a); e = np.cross(d, a); b.add([V(0, 0, r) + r * (d * 1.004 if i == 5 else (d + .36 * (a * math.cos(i * 1.2566) + e * math.sin(i * 1.2566))) / 1.0628 * 1.004) for i in range(6)], [(i, (i + 1) % 5, 5) for i in range(5)], "dark", True)
@prop("basketball", "sport")
def f(b, r=.12): b.ball((0, 0, r), r, "orange", 24); [b.tube([V(0, 0, r) + r * 1.002 * (V(*c) * math.cos(a) + V(*d) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 33)], r * .018, "black", 5, caps=False) for c, d in (((1, 0, 0), (0, 1, 0)), ((1, 0, 0), (0, 0, 1)), ((0, 1, 0), (0, 0, 1)))]
@prop("football", "sport")
def f(b, l=.28): b.loft([(y * l / 2, .09, .085 * (1 - abs(y) ** 1.8) ** .75 + .002, .085 * (1 - abs(y) ** 1.8) ** .75 + .002) for y in np.linspace(-1, 1, 17)], "brown", 18); [b.box((0, y, .175), (.03, .006, .006), "white") for y in np.linspace(-.04, .04, 5)]; b.box((0, 0, .174), (.006, .1, .006), "white"); [b.loft([(s * .092, .09, .0525, .0525), (s * .102, .09, .046, .046)], "white", 18) for s in (-1, 1)]
@prop("tennis ball", "sport")
def f(b, r=.034): b.ball((0, 0, r), r, "#C6D84A", 14); b.tube([V(0, 0, r) + r * 1.01 * V(math.cos(a) * .8, math.sin(a) * .8, .6 * math.cos(2 * a)) / np.linalg.norm(V(math.cos(a) * .8, math.sin(a) * .8, .6 * math.cos(2 * a))) for a in np.linspace(0, 2 * math.pi, 25)], r * .05, "white", 4, caps=False)
@prop("tennis racket", "sport")
def f(b, m="teal"): b.rod((0, 0, 0), (0, 0, .24), .015, "black"); [b.rod((0, 0, .24), (s * .07, 0, .40), .009, m) for s in (-1, 1)]; c = [(.13 * math.cos(a), 0, .53 + .165 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)]; b.tube(c, .011, m, 8, caps=False); [b.rod((x, 0, .53 - z), (x, 0, .53 + z), .0016, "white", seg=4) for x in np.linspace(-.11, .11, 9) for z in (.16 * math.sqrt(1 - (x / .13) ** 2),)]; [b.rod((-x, 0, .53 + z), (x, 0, .53 + z), .0016, "white", seg=4) for z in np.linspace(-.14, .14, 11) for x in (.128 * math.sqrt(1 - (z / .165) ** 2),)]
@prop("soccer goal", "sport")
def f(b, w=7.32, h=2.44, d=2.0):
    [b.rod((s * w / 2, 0, 0), (s * w / 2, 0, h), .06, "white") for s in (-1, 1)]; b.rod((-w / 2 - .06, 0, h), (w / 2 + .06, 0, h), .06, "white"); [b.tube([(s * w / 2, 0, h), (s * w / 2, d * .45, h), (s * w / 2, d, 0)], .025, "white", 8) for s in (-1, 1)]; b.rod((-w / 2, d, .03), (w / 2, d, .03), .025, "white"); x = w / 2
    b.quad([(-x, d * .45, h), (x, d * .45, h), (x, d, 0), (-x, d, 0)], "net"); b.quad([(-x, 0, h), (x, 0, h), (x, d * .45, h), (-x, d * .45, h)], "net"); [b.quad([(s * x, 0, 0), (s * x, d, 0), (s * x, d * .45, h), (s * x, 0, h)], "net") for s in (-1, 1)]
@prop("goal posts", "sport")
def f(b): b.rod((0, 1.6, 0), (0, 1.6, 2.0), .10, "yellow"); b.tube([(0, 1.6, 2.0), (0, 1.1, 2.9), (0, 0, 3.05)], .09, "yellow", 12); b.rod((-2.82, 0, 3.05), (2.82, 0, 3.05), .06, "yellow"); [b.rod((s * 2.82, 0, 3.05), (s * 2.82, 0, 10.7), .05, "yellow") for s in (-1, 1)]; b.rod((0, 1.6, 0), (0, 1.6, 1.8), .24, "teal")
@prop("hoop", "sport")
def f(b):
    """Portable basketball stand; the ring is at y = 0."""
    b.box((0, 3.0, .32), (1.0, 1.7, .64), "teal", .08); b.tube([(0, 3.0, .6), (0, 2.6, 2.2), (0, 1.3, 3.2)], .11, "dark", 12); b.tube([(0, 3.4, .6), (0, 2.6, 2.7), (0, 1.0, 3.55)], .06, "dark", 10); b.box((0, .62, 3.42), (1.80, .05, 1.06), "glass"); [b.box((x, .60, z), d, "white") for x, z, d in ((0, 2.90, (1.84, .07, .04)), (0, 3.94, (1.84, .07, .04)), (-.91, 3.42, (.04, .07, 1.06)), (.91, 3.42, (.04, .07, 1.06)), (0, 3.52, (.60, .06, .03)), (0, 3.09, (.60, .06, .03)), (-.29, 3.30, (.03, .06, .45)), (.29, 3.30, (.03, .06, .45)))]
    b.tube([(.225 * math.cos(a), .225 * math.sin(a), 3.05) for a in np.linspace(0, 2 * math.pi, 25)], .012, "orange", 8, caps=False); b.box((0, .40, 3.05), (.14, .38, .04), "orange"); n = 12
    for i in range(n):
        for d in (1, -1): p = [(r * math.cos(2 * math.pi * (i + d * j * .5) / n), r * math.sin(2 * math.pi * (i + d * j * .5) / n), 3.04 - .11 * j) for j, r in enumerate((.225, .185, .150, .125, .120))]; b.tube(p, .004, "white", 4)
@prop("tennis net", "sport")
def f(b, w=12.8): [b.rod((s * w / 2, 0, 0), (s * w / 2, 0, 1.07), .045, "dark") for s in (-1, 1)]; n = 12; top = lambda x: .914 + .156 * (2 * x / w) ** 2; b.add([p for i in range(n + 1) for x in (-w / 2 + w * i / n,) for p in ((x, 0, .03), (x, 0, top(x) - .05))], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], "net"); b.add([p for i in range(n + 1) for x in (-w / 2 + w * i / n,) for y in (-.012, .012) for p in ((x, y, top(x) - .06), (x, y, top(x)))], [q for i in range(n) for q in ((4 * i, 4 * i + 4, 4 * i + 5, 4 * i + 1), (4 * i + 3, 4 * i + 7, 4 * i + 6, 4 * i + 2), (4 * i + 1, 4 * i + 5, 4 * i + 7, 4 * i + 3))], "white"); b.box((0, 0, .46), (.05, .02, .90), "white")
@prop("umpire chair", "sport")
def f(b): [b.rod((x * .42, y * .5, 0), (x * .26, y * .20 + .05, 1.75), .028, "green") for x in (-1, 1) for y in (-1, 1)]; [b.rod((-.38 + .03 * i, -.42 + .07 * i, .3 + .36 * i), (.38 - .03 * i, -.42 + .07 * i, .3 + .36 * i), .02, "steel") for i in range(4)]; b.box((0, .05, 1.78), (.62, .56, .06), "wood", .01); b.box((0, .30, 2.10), (.60, .04, .56), "green", .01); [b.box((s * .32, .02, 2.02), (.05, .50, .04), "wood") for s in (-1, 1)]; b.box((.42, -.10, 1.98), (.26, .20, .02), "steel"); b.rod((0, .34, 2.3), (0, .34, 3.0), .02, "steel"); b.lathe([(.95, 2.92), (.5, 3.12), (.02, 3.22)], "cream", 16)
@prop("hurdle", "sport")
def f(b, h=.99): [(b.box((s * .55, .15, .02), (.05, .60, .035), "steel"), b.box((s * .55, 0, h / 2), (.035, .035, h), "steel")) for s in (-1, 1)]; b.box((0, 0, h - .035), (1.18, .025, .07), "white"); [b.box((x, -.002, h - .035), (.15, .026, .071), "teal") for x in (-.5, -.17, .17, .5)]
@prop("starting block", "sport")
def f(b): b.box((0, .25, .03), (.07, .95, .05), "steel"); 
def _pad(b, x, y):
    with b.at(x, y, .10, rx=-42): b.box((0, 0, 0), (.13, .03, .20), "coral", .008)
_sb = PROPS["starting block"]["make"]
PROPS["starting block"]["make"] = lambda b: (_sb(b), _pad(b, -.10, .05), _pad(b, .10, .32))
@prop("high jump", "sport")
def f(b, h=1.9): b.box((0, 1.9, .35), (5.0, 3.0, .70), "teal", .10); b.box((0, 1.9, .71), (4.6, 2.6, .04), "cream", .02); [(b.rod((s * 2.05, 0, 0), (s * 2.05, 0, 2.5), .03, "steel"), b.box((s * 2.05, 0, .03), (.5, .6, .06), "dark", .02), b.box((s * 2.02, 0, h - .03), (.08, .06, .02), "black")) for s in (-1, 1)]; b.rod((-2.0, 0, h), (2.0, 0, h), .015, "amber"); [b.rod((x, 0, h), (x + .5, 0, h), .0155, "white") for x in (-1.6, .1, 1.1)]
@prop("cooler", "sport")
def f(b): b.lathe([(.22, 0), (.24, .05), (.25, .48), (.24, .52)], "orange", 24); b.lathe([(.26, .50), (.26, .58), (.10, .62)], "white", 24); b.box((0, -.26, .10), (.05, .08, .05), "white")
@prop("bottle rack", "sport")
def f(b): b.box((0, 0, .06), (.42, .28, .03), "dark"); [b.box((x, 0, .12), (.02, .28, .14), "dark") for x in (-.20, .20)]; b.box((0, 0, .30), (.42, .02, .02), "dark"); b.rod((-.2, 0, .1), (-.2, 0, .30), .008, "dark"); b.rod((.2, 0, .1), (.2, 0, .30), .008, "dark"); [b.lathe([(.034, 0), (.034, .16), (.02, .19), (.012, .22)], "teal" if (i + j) % 2 else "white", 10, at=(-.13 + .13 * i, -.07 + .14 * j, .075)) for i in range(3) for j in range(2)]
@prop("kit bag", "sport")
def f(b, m="teal"): b.loft([(-.36, .17, .13, .13), (-.34, .17, .165, .165), (.34, .17, .165, .165), (.36, .17, .13, .13)], m, 18); [b.tube([(-.17, y, .22), (-.10, y, .40), (.10, y, .40), (.17, y, .22)], .012, "cream", 6) for y in (-.14, .14)]; [b.loft([(y - .02, .17, .168, .168), (y + .02, .17, .168, .168)], "cream", 18) for y in (-.14, .14)]
@prop("trophy", "sport")
def f(b): b.box((0, 0, .05), (.20, .20, .10), "darkwood", .01); b.lathe([(.06, .10), (.025, .15), (.022, .22), (.07, .28), (.13, .38), (.14, .50), (.13, .50), (.11, .38), (0, .30)], "gold", 28); [b.tube([(s * .13, 0, .46), (s * .21, 0, .44), (s * .20, 0, .34), (s * .10, 0, .32)], .010, "gold", 8) for s in (-1, 1)]
@prop("boots", "sport")
def f(b, m="cream"):
    """A pair, toes to the front."""
    for x, r in ((-.07, 6), (.07, -10)):
        with b.at(x, 0, 0, rz=r): b.loft([(-.15, .035, .026, .018), (-.13, .040, .038, .030), (-.06, .046, .045, .036), (.01, .062, .040, .052), (.06, .075, .037, .066), (.11, .078, .034, .066), (.135, .072, .024, .050)], m, 14); b.box((0, -.01, .009), (.078, .27, .018), "black", .006); b.box((0, .075, .142), (.044, .07, .006), "black"); [b.box((0, -.05 + .022 * q, .092 + .010 * q), (.05, .006, .006), "teal") for q in range(4)]
@prop("floodlight", "sport")
def f(b, h=32., on=True): [b.rod((x, y, 0), (x * .35, y * .35, h), .14, "steel") for x in (-1, 1) for y in (-1, 1)]; [b.rod((-(1 - .65 * z), -(1 - .65 * z), h * z), ((1 - .65 * z), (1 - .65 * z), h * (z + .1)), .05, "steel", seg=6) for z in np.arange(.05, .9, .1)]; b.box((0, 0, h + 1.8), (6.4, .5, 4.4), "iron", .1); [b.box((-2.5 + i * 1.0, -.30, h + .4 + j * .95), (.78, .14, .72), "glow:#FFF4DE:%s" % (30 if on else 1.1), .05) for i in range(6) for j in range(4)]
@prop("ad board", "sport")
def f(b, w=6., kind=0, h=.95):
    """A board of plain shapes: no name, no logo."""
    c = ("teal", "cream", "petrol", "amber")[kind % 4]; d = ("cream", "teal", "amber", "dark")[kind % 4]; b.box((0, 0, h / 2), (w, .08, h), c, .02); b.box((0, .25, .04), (w, .5, .05), "iron"); y = -.045
    if kind % 3 == 0: [b.plate([(x, y, h * .15), (x + .5, y, h * .15), (x + .85, y, h * .85), (x + .35, y, h * .85)], .01, d) for x in np.arange(-w / 2 + .3, w / 2 - 1, 1.3)]
    elif kind % 3 == 1:
        for x in np.arange(-w / 2 + .8, w / 2 - .4, 1.5):
            with b.at(x, y, h / 2, rx=90): b.lathe([(0, 0), (h * .3, 0), (h * .3, .01), (0, .01)], d, 24)
    else: b.box((0, y, h * .5), (w * .9, .01, h * .18), d); b.box((-w * .2, y, h * .78), (w * .4, .01, h * .08), d)
@prop("seat row", "sport")
def f(b, n=20, m="seats"): [(b.box((-n * .25 + .25 + i * .5, 0, .40), (.42, .38, .05), m, .015), b.box((-n * .25 + .25 + i * .5, .19, .60), (.42, .04, .38), m, .015)) for i in range(n)]; b.box((0, .10, .19), (n * .5 - .1, .05, .38), "iron")
@prop("dugout", "sport")
def f(b, w=5.): b.box((0, .3, .04), (w, 1.9, .08), "dark"); b.plate([(-w / 2, 1.2, 0), (w / 2, 1.2, 0), (w / 2, 1.2, 1.4), (-w / 2, 1.2, 1.4)], .04, "tintglass"); b.plate([(-w / 2, 1.2, 1.4), (w / 2, 1.2, 1.4), (w / 2, -.3, 2.1), (-w / 2, -.3, 2.1)], .04, "tintglass"); [b.tube([(x, 1.2, 0), (x, 1.2, 1.42), (x, -.3, 2.12)], .03, "white", 8) for x in np.linspace(-w / 2, w / 2, 4)]; [(b.box((x, .75, .45), (.5, .48, .09), "teal", .03), b.box((x, .98, .82), (.5, .09, .70), "teal", .03)) for x in np.linspace(-w / 2 + .5, w / 2 - .5, int(w / .62))]
@prop("scoreboard", "sport")
def f(b, w=9., h=4.5, z=9., legs=True): b.box((0, .3, z + h / 2), (w + .5, .5, h + .5), "black", .08); b.quad([(-w / 2, 0, z), (w / 2, 0, z), (w / 2, 0, z + h), (-w / 2, 0, z + h)], screen_mat("video", 1.8, 4)); legs and [b.rod((s * w * .35, .3, 0), (s * w * .35, .3, z), .2, "steel") for s in (-1, 1)]
@prop("javelin", "sport")
def f(b): b.rod((0, -1.3, 0), (0, 1.3, 0), .014, "cream"); b.rod((0, -1.3, 0), (0, -1.55, 0), .014, "steel", .002); b.rod((0, -.12, 0), (0, .12, 0), .018, "teal")
@prop("dumbbells", "sport")
def f(b): b.box((0, 0, .35), (1.8, .5, .05), "iron"); b.box((0, .1, .72), (1.8, .4, .05), "iron"); [b.box((s * .85, .05, .42), (.05, .5, .84), "iron") for s in (-1, 1)]; [((lambda x, z, y: [b.rod((x - .13, y, z), (x + .13, y, z), .016, "chrome"), *[b.rod((x + s * .08, y, z), (x + s * .15, y, z), .06, "black") for s in (-1, 1)]])(-.65 + .33 * i, .44 + .37 * j, .1 * j)) for i in range(5) for j in range(2)]
