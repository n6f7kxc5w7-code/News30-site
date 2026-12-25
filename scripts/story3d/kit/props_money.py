"""Money, bank, court, parliament, computers."""
from .core import *
@prop("money stack", "money")
def f(b, n=10, seed=0):
    """Bundles of blank notes, 100 a bundle; no real currency."""
    r = np.random.default_rng(seed); [(b.box((r.uniform(-.004, .004), r.uniform(-.004, .004), .006 + .0125 * i), (.156, .067, .0115), "#7FA08C:.8", .001), b.box((0, 0, .006 + .0125 * i), (.032, .069, .0119), "cream")) for i in range(n)]
@prop("money pallet", "money")
def f(b, nx=7, ny=9, nz=7):
    b.box((0, 0, .07), (1.25, .85, .14), "wood", .01)
    for z in range(nz):
        for x in range(nx):
            for y in range(ny): b.box((-.53 + .175 * x, -.32 + .080 * y, .20 + .125 * z), (.160, .070, .115), "#7FA08C:.8" if (x * 3 + y + z) % 4 else "#8FB09A:.8", .003); (y in (0, ny - 1) or z == nz - 1) and b.box((-.53 + .175 * x, -.32 + .080 * y, .20 + .125 * z), (.034, .072, .117), "cream")
@prop("coins", "money")
def f(b, n=60, seed=0, spread=.35):
    r = np.random.default_rng(seed)
    for i in range(n):
        a, q = r.uniform(0, 6.3), spread * r.random() ** .7; h = max(0, .10 * (1 - q / spread)) * r.random()
        with b.at(q * math.cos(a), q * math.sin(a), h + .003, rx=r.uniform(-14, 14) * (h > .01), ry=r.uniform(-14, 14) * (h > .01)): b.lathe([(.022, 0), (.023, .001), (.023, .003), (.022, .004), (.017, .0034)], "gold", 14)
@prop("coin stack", "money")
def f(b, n=18, seed=0): r = np.random.default_rng(seed); [b.lathe([(.022, 0), (.023, .001), (.023, .003), (.022, .004)], "gold", 16, at=(r.uniform(-.002, .002), r.uniform(-.002, .002), .0045 * i)) for i in range(n)]
@prop("gold bars", "money")
def f(b, n=5):
    """A pyramid of bars."""
    for r in range(n):
        for i in range(n - r): x = (i - (n - r - 1) / 2) * .13; z = .068 * r; b.add([(x + sx * (.058 if k else .066), sy * (.118 if k else .128), z + .064 * k) for k in (0, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "gold")
@prop("safe deposit wall", "money")
def f(b, w=3.2, h=2.8, m="steel"):
    b.box((0, .1, h / 2), (w, .2, h), "iron"); nx, nz = int(w / .32), int(h / .20)
    for i in range(nx):
        for j in range(nz): x, z = -w / 2 + w * (i + .5) / nx, h * (j + .5) / nz; b.box((x, -.008, z), (w / nx - .014, .03, h / nz - .014), m, .004); b.box((x + .09, -.028, z), (.022, .014, .045), "gold"); b.box((x - .05, -.026, z), (.09, .006, .035), "cream")
@prop("vault door", "money")
def f(b, r=1.25):
    """Round door, standing open; hinge at x = -r."""
    with b.at(0, 0, r + .12, rx=90):
        b.lathe([(r, -.18), (r, .10), (r * .93, .20), (r * .60, .22), (r * .58, .27), (0, .27)], "steel", 48); b.lathe([(r * .82, .205), (r * .84, .235), (r * .76, .235), (r * .78, .205), (r * .82, .205)], "gold", 48, caps=False)
        [b.rod((r * .98 * math.cos(a), r * .98 * math.sin(a), -.06), (r * 1.09 * math.cos(a), r * 1.09 * math.sin(a), -.06), .055, "chrome") for a in np.arange(16) * math.pi / 8]; [b.ball((r * .69 * math.cos(a), r * .69 * math.sin(a), .22), .035, "chrome", 10) for a in np.arange(12) * math.pi / 6]
        b.lathe([(.34, .40), (.37, .43), (.34, .46), (.31, .43), (.34, .40)], "chrome", 36, caps=False); [b.rod((0, 0, .43), (.42 * math.cos(a), .42 * math.sin(a), .43), .022, "chrome") for a in np.arange(5) * 1.2566]; b.lathe([(.09, .27), (.09, .46), (0, .48)], "gold", 20)
@prop("server rack", "tech")
def f(b, h=2.1, seed=0):
    b.box((0, .02, h / 2), (.60, .95, h), "black", .01); r = np.random.default_rng(seed); n = 20
    for i in range(n):
        z = .10 + (h - .18) * i / n; q = (h - .18) / n; k = r.integers(4); b.box((0, -.465, z + q / 2), (.52, .03, q * .86), "dark" if k else "iron", .003)
        for j in range(8): m = ("blink:#58C79A:5:%.1f" % r.choice([.5, .9, 1.4]), "blink:amber:4:%.1f" % r.choice([.4, .7]), "glow:teal:3", "black")[r.choice([0, 0, 1, 2, 2, 3, 3])]; b.box((-.21 + .035 * j, -.482, z + q * .62), (.014, .006, .012), m)
        k == 0 and b.box((.13, -.482, z + q / 2), (.20, .004, q * .5), "grill")
    b.box((-.285, -.475, h / 2), (.012, .02, h - .1), "glow:teal:2.4")
@prop("cable tray", "tech")
def f(b, L=8.):
    [b.rod((s * .22, -L / 2, 0), (s * .22, L / 2, 0), .012, "steel") for s in (-1, 1)]; [b.rod((-.22, y, 0), (.22, y, 0), .008, "steel", seg=6) for y in np.arange(-L / 2, L / 2, .3)]; r = np.random.default_rng(1)
    for i in range(9): x = -.18 + .045 * i; b.tube([(x + r.uniform(-.02, .02), y, .025 + r.uniform(0, .03)) for y in np.linspace(-L / 2, L / 2, 14)], .016, ("teal", "amber", "black", "coral", "sky")[i % 5], 6)
@prop("parliament bench", "furniture")
def f(b, w=1.5, m="deep"): b.box((0, -.42, .52), (w, .05, .60), "wood", .01); b.box((0, -.30, .83), (w, .34, .04), "darkwood", .01); b.box((0, .28, .40), (w - .06, .44, .12), m, .04); b.box((0, .52, .76), (w - .06, .10, .66), m, .04); b.box((0, .30, .17), (w - .06, .40, .34), "darkwood"); [(b.box((x, -.34, .855), (.05, .05, .02), "black"), b.tube([(x, -.34, .86), (x, -.32, 1.0), (x, -.24, 1.08)], .006, "black", 6), b.ball((x, -.23, 1.085), .014, "blink:red:3:%s" % (2.4 + i), 8)) for i, x in enumerate((-w / 4, w / 4))]
@prop("judge bench", "furniture")
def f(b, w=3.6, h=1.45): b.box((0, 0, h / 2), (w, .9, h), "darkwood", .02); b.box((0, -.06, h + .03), (w + .16, 1.1, .07), "wood", .02); [b.box((x, -.462, h * .52), (w / 5 - .10, .03, h * .66), "wood", .015) for x in (np.arange(5) - 2) * w / 5]; b.box((0, -.48, h * .93), (w, .04, .06), "gold", .01)
@prop("witness stand", "furniture")
def f(b): b.box((0, 0, .10), (1.3, 1.3, .20), "darkwood", .01); b.box((0, -.60, .65), (1.3, .08, .95), "wood", .015); [b.box((s * .61, -.1, .65), (.08, 1.0, .95), "wood", .015) for s in (-1, 1)]; b.box((0, -.60, 1.14), (1.38, .20, .05), "darkwood", .01)
@prop("gavel", "office")
def f(b): b.rod((0, 0, .055), (.24, 0, .055), .010, "wood", .014); b.tube([(-.01, -.055, .055), (-.01, -.045, .055), (-.01, .045, .055), (-.01, .055, .055)], [.028, .034, .034, .028], "darkwood", 18); b.tube([(-.01, -.012, .055), (-.01, .012, .055)], .036, "gold", 18); b.lathe([(.07, 0), (.075, .01), (.07, .018)], "darkwood", 24, at=(-.01, 0, 0))
@prop("scales", "office")
def f(b, h=.7):
    b.lathe([(.14, 0), (.14, .03), (.05, .06), (.018, .10), (.014, h * .9), (.03, h * .95), (0, h)], "gold", 24); b.tube([(-.30, 0, h * .86), (0, 0, h * .92), (.30, 0, h * .86)], .012, "gold", 8)
    for s in (-1, 1): [b.rod((s * .30, 0, h * .86), (s * .30 + .10 * math.cos(a), .10 * math.sin(a), h * .42), .003, "gold", seg=5) for a in (0, 2.09, 4.19)]; b.lathe([(0, h * .36), (.07, h * .38), (.12, h * .43), (.115, h * .435), (.06, h * .39), (0, h * .37)], "gold", 24, at=(s * .30, 0, 0))
@prop("column", "building")
def f(b, h=6., r=.34, m="marble"): b.box((0, 0, .15), (r * 2.8, r * 2.8, .3), m, .03); b.lathe([(r * 1.25, .3), (r * 1.25, .42), (r * 1.02, .5), (r, .6), (r * .86, h - .6), (r * 1.1, h - .45), (r * 1.25, h - .3)], m, 28); b.box((0, 0, h - .15), (r * 2.8, r * 2.8, .3), m, .03)
@prop("jury box", "furniture")
def f(b, w=4.2): b.box((0, -.62, .50), (w, .07, 1.0), "wood", .015); b.box((0, -.62, 1.02), (w + .06, .18, .05), "darkwood", .01); [b.box((s * w / 2, .5, .50), (.07, 2.3, 1.0), "wood", .015) for s in (-1, 1)]; b.box((0, .95, .15), (w, 1.3, .30), "darkwood")
