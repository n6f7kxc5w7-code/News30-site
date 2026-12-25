"""Food and the supermarket. No real packs or labels."""
from .core import *
@prop("apple", "food")
def f(b, m="red", r=.04): b.ball((0, 0, r * .92), (r, r, r * .94), m, 18, shape=lambda d: 1 - .22 * max(0, d[2] - .72) * 3 + .02 * math.cos(5 * math.atan2(d[1], d[0]))); b.rod((0, 0, r * 1.6), (r * .15, 0, r * 2.1), r * .05, "brown", seg=6); b.plate([(0, 0, r * 1.9), (r * .4, r * .2, r * 2.2), (r * .8, 0, r * 2.15), (r * .4, -r * .2, r * 2.0)], .001, "green")
@prop("banana", "food")
def f(b, n=4): [b.tube([(.02 * i, -.09, .05), (.03 * i, -.05, .02), (.034 * i, .02, .018), (.03 * i, .08, .05), (.012 * i, .10, .085)], [.006, .017, .019, .015, .005], "yellow", 10) for i in range(-(n // 2), n - n // 2)]
@prop("orange", "food")
def f(b, r=.04): b.ball((0, 0, r), r, "orange", 16); b.ball((0, 0, 2 * r - .002), .004, "green", 6)
@prop("bread", "food")
def f(b): b.loft([(-.15, .05, .02, .02), (-.13, .055, .055, .05), (0, .06, .062, .058), (.13, .055, .055, .05), (.15, .05, .02, .02)], "tan", 18); [b.box((0, y, .115), (.07, .012, .008), "sand", .003) for y in (-.08, -.03, .02, .07)]
@prop("milk carton", "food")
def f(b, m="teal"): b.box((0, 0, .09), (.07, .07, .18), "white", .003); b.box((0, 0, .06), (.071, .071, .06), m); b.add([(-.035, -.035, .18), (.035, -.035, .18), (.035, .035, .18), (-.035, .035, .18), (-.035, 0, .215), (.035, 0, .215)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], "white"); b.box((0, 0, .222), (.07, .006, .018), "white")
@prop("cheese", "food")
def f(b): b.plate([(-.07, -.05, .035), (.09, 0, .035), (-.07, .05, .035)], .07, "yellow"); [b.ball((x, y, .068), .010, "amber", 8) for x, y in ((-.04, .01), (0, 0), (-.05, -.02))]
@prop("burger", "food")
def f(b): b.lathe([(.05, 0), (.058, .012), (.056, .024)], "tan", 24); b.lathe([(.062, .024), (.064, .028), (.060, .033)], "lime", 24); b.lathe([(.058, .033), (.060, .042), (.057, .052)], "brown", 24); b.box((0, 0, .055), (.105, .105, .005), "amber"); b.lathe([(.058, .058), (.059, .070), (.045, .092), (.02, .101), (0, .103)], "tan", 24); [b.ball((.034 * math.cos(a), .034 * math.sin(a), .097), .003, "cream", 6) for a in np.arange(7) * .9]
@prop("pizza", "food")
def f(b, r=.16): b.lathe([(r, 0), (r * 1.02, .012), (r * .95, .022), (r * .90, .014), (0, .013)], "tan", 36); b.lathe([(r * .9, .0145), (0, .0150)], "coral", 36); g = np.random.default_rng(1); [b.lathe([(.019, .015), (.018, .019), (0, .019)], m, 12, at=(q * math.cos(a), q * math.sin(a), 0)) for a, q, m in zip(g.uniform(0, 6.3, 22), r * .84 * g.random(22) ** .5, ["rust", "yellow", "red", "yellow"] * 6)]
@prop("egg box", "food")
def f(b): b.box((0, 0, .02), (.30, .10, .04), "card", .01); [b.ball((x, y, .048), (.021, .021, .027), "cream", 12) for x in np.linspace(-.12, .12, 6) for y in (-.024, .024)]
@prop("carrot", "food")
def f(b): b.tube([(0, -.09, .015), (0, 0, .017), (0, .07, .018)], [.003, .013, .018], "orange", 12); [b.rod((0, .07, .018), (.02 * s, .14, .03), .003, "green") for s in (-1, 0, 1)]
@prop("plate", "food")
def f(b): b.lathe([(.07, 0), (.12, .012), (.125, .018), (.115, .016), (.07, .006), (0, .006)], "white", 36)
def goods(b, w, h, d, r, z, tall=.26):
    """One shelf full of made-up packs, front at y = -d."""
    x = -w / 2 + .03
    while x < w / 2 - .10:
        k = r.integers(4); m = ("teal", "coral", "amber", "cream", "sky", "rust", "deep", "yellow", "green", "white", "purple")[r.integers(11)]; n = int(r.integers(2, 6)); q = r.uniform(.07, .13)
        for _ in range(n):
            if x + q > w / 2 - .02: break
            t = tall * r.uniform(.96, 1.) * (.55, .8, .95, .7)[k]
            if k == 0: b.lathe([(q * .45, z), (q * .45, z + t), (q * .4, z + t + .005)], m, 10, at=(x + q / 2, -d + .07, 0)); b.lathe([(q * .456, z + t * .25), (q * .456, z + t * .7)], "cream", 10, at=(x + q / 2, -d + .07, 0), caps=False)
            elif k == 1: b.lathe([(q * .38, z), (q * .38, z + t * .62), (q * .15, z + t * .82), (q * .15, z + t)], m, 10, at=(x + q / 2, -d + .07, 0))
            else: b.box((x + q / 2, -d + .10, z + t / 2), (q * .94, .16, t), m, .004); b.box((x + q / 2, -d + .018, z + t * .6), (q * .7, .004, t * .3), "white" if m != "white" else "coral")
            x += q
        x += .015
@prop("gondola", "shop")
def f(b, w=2.4, h=2.05, seed=0):
    """A shop shelf full of goods, front to -Y."""
    r = np.random.default_rng(seed); b.box((0, 0, h / 2), (w, .05, h), "cream"); b.box((0, -.25, .09), (w, .5, .18), "dark", .01); [b.box((s * w / 2, -.25, h / 2), (.03, .5, h), "grey", .005) for s in (-1, 1)]
    for i in range(5): z = .20 + (h - .28) * i / 5; b.box((0, -.25, z), (w, .48, .025), "white"); b.box((0, -.495, z), (w, .012, .045), "amber" if i % 2 else "white"); goods(b, w, h, .46, r, z + .014, (h - .28) / 5 - .05)
@prop("fridge wall", "shop")
def f(b, w=2.4, h=2.1, seed=0):
    r = np.random.default_rng(seed + 9); b.box((0, .2, h / 2), (w, .1, h), "#DCE8EA"); b.box((0, -.10, .12), (w, .7, .24), "dark", .02); b.box((0, -.10, h - .08), (w, .7, .16), "deep", .02); [b.box((s * w / 2, -.10, h / 2), (.05, .7, h), "deep") for s in (-1, 1)]; b.box((0, -.38, h - .18), (w - .1, .05, .03), "glow:#E9F6FF:9")
    for i in range(4): z = .28 + (h - .5) * i / 4; b.box((0, 0, z), (w - .06, .4, .02), "white"); goods(b, w - .1, h, .18, r, z + .012, (h - .5) / 4 - .06)
    [b.quad([(x + .02, -.44, .26), (x + w / 3 - .02, -.44, .26), (x + w / 3 - .02, -.44, h - .18), (x + .02, -.44, h - .18)], "glass") for x in (-w / 2, -w / 6, w / 6)]; [b.box((x, -.46, h * .5), (.03, .03, .5), "steel") for x in (-w / 6 - .08, w / 6 - .08, w / 2 - .1)]
@prop("fruit stand", "shop")
def f(b, w=2.2):
    b.box((0, .1, .35), (w, 1.0, .7), "wood", .02); r = np.random.default_rng(4); n = 4
    for i in range(n):
        for j in range(2):
            x = -w / 2 + w * (i + .5) / n; m = ("red", "orange", "lime", "yellow", "purple", "coral", "green", "amber")[i + 4 * j]
            with b.at(x, -.18 + .5 * j, .80 + .22 * j, rx=20): b.box((0, 0, -.03), (w / n - .04, .46, .10), "palewood", .01); [b.ball((-.17 + .085 * p, -.17 + .085 * q, .045 + r.uniform(0, .02)), .044, m, 10) for p in range(5) for q in range(5)]
@prop("trolley", "shop")
def f(b, full=True):
    """The handle is at +Y, on hip height."""
    [b.wheel((s * .22, y, .06), .06, .03) for s in (-1, 1) for y in (-.35, .3)]; [b.rod((s * .24, .35, .12), (s * .24, .42, 1.0), .012, "chrome") for s in (-1, 1)]; b.rod((-.26, .43, 1.0), (.26, .43, 1.0), .018, "coral"); [b.rod((s * .22, -.4, .12), (s * .22, .35, .12), .012, "chrome") for s in (-1, 1)]
    c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for z in np.linspace(.45, .92, 6): k = (z - .45) / .47; p = [((.20 + .07 * k) * x, (-.36 - .12 * k) if y < 0 else (.30 + .06 * k), z) for x, y in c]; [b.rod(p[i], p[(i + 1) % 4], .006, "chrome", seg=6) for i in range(4)]
    for i in range(4):
        for q in np.linspace(0, 1, 7)[:-1]: a, e = c[i], c[(i + 1) % 4]; lo = [((.20) * x, -.36 if y < 0 else .30, .45) for x, y in (a, e)]; hi = [((.27) * x, -.48 if y < 0 else .36, .92) for x, y in (a, e)]; b.rod(tuple(V(*lo[0]) * (1 - q) + V(*lo[1]) * q), tuple(V(*hi[0]) * (1 - q) + V(*hi[1]) * q), .004, "chrome", seg=5)
    b.quad([(-.2, -.36, .45), (.2, -.36, .45), (.2, .3, .45), (-.2, .3, .45)], "steel"); r = np.random.default_rng(5); full and [b.box((r.uniform(-.13, .13), r.uniform(-.28, .2), .54 + .11 * (i // 5)), (r.uniform(.09, .16), r.uniform(.08, .15), r.uniform(.12, .22)), ("amber", "teal", "cream", "coral", "sky", "green")[i % 6], .01) for i in range(14)]
@prop("checkout", "shop")
def f(b): b.box((0, 0, .42), (.8, 2.6, .84), "cream", .03); b.box((0, -.3, .86), (.62, 1.8, .04), "rubber", .01); b.box((0, .95, .87), (.7, .6, .05), "steel", .01); b.box((.2, .9, 1.12), (.32, .06, .26), "black", .02); b.box((.2, .867, 1.12), (.28, .004, .22), "glow:teal:2"); b.rod((.2, .93, .88), (.2, .93, 1.05), .02, "steel"); [b.box((.05 * ((i * 7) % 5 - 2), -1.0 + .22 * i, .97), (.12, .12, .18), ("coral", "teal", "amber", "cream", "sky")[i % 5], .01) for i in range(6)]; b.rod((-.35, 1.2, .84), (-.35, 1.2, 2.2), .02, "steel"); b.box((-.35, 1.2, 2.3), (.28, .10, .22), "glow:amber:5", .03)
@prop("cleaning robot", "shop")
def f(b): b.lathe([(.32, .04), (.36, .12), (.34, .5), (.22, .9), (0, .95)], "white", 32); b.lathe([(.365, .10), (.365, .18)], "teal", 32, caps=False); b.box((0, -.27, .72), (.24, .06, .14), "black", .03); [b.ball((x, -.305, .73), .02, "glow:teal:9", 10) for x in (-.05, .05)]; b.ball((0, 0, .98), .04, "blink:amber:14:.9", 10); [b.wheel((s * .2, 0, .07), .07, .05) for s in (-1, 1)]
