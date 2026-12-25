"""Inside machines, robots, energy, laboratories. All our own shapes."""
from .core import *
from .props_space import lattice, solar

# ── inside a chip or a phone (built big: the Runner is as small as an ant) ──
@prop("die block", "chip")
def f(b, w=2., d=2., h=1.4, m="dark", glow="teal"):
    """A block of circuits: layers with a line of light between them."""
    n = max(2, int(h / .42)); q = h / n
    for i in range(n): b.box((0, 0, q * (i + .42)), (w * (1 - .03 * (i % 2)), d * (1 - .03 * (i % 2)), q * .80), m, .03); b.box((0, 0, q * (i + .91)), (w * .97, d * .97, q * .12), "glow:%s:3" % glow)
    b.box((0, 0, h + .02), (w * .7, d * .7, .04), "steel", .01); [b.box((x * w * .2, y * d * .2, h + .05), (w * .12, d * .12, .03), "gold", .01) for x in (-1, 0, 1) for y in (-1, 0, 1)]
@prop("chip package", "chip")
def f(b, w=2., d=1.4, h=.5, pins=9, m="black"):
    b.box((0, 0, h * .62), (w, d, h * .76), m, .05); b.lathe([(.08, h + .005), (0, h + .005)], "grey", 16, at=(-w * .38, -d * .34, 0))
    for i in range(pins):
        for s in (-1, 1): x = -w * .44 + w * .88 * i / (pins - 1); b.box((x, s * (d / 2 + .06), h * .5), (w * .045, .14, .05), "gold"); b.box((x, s * (d / 2 + .13), h * .26), (w * .045, .04, h * .52), "gold"); b.box((x, s * (d / 2 + .20), .02), (w * .045, .16, .04), "gold")
@prop("capacitor", "chip")
def f(b, r=.4, h=1.3, m="teal"): b.lathe([(r, .06), (r, h * .86), (r * .93, h * .89), (r, h * .92), (r, h), (r * .8, h + .02), (0, h + .02)], m, 28); b.box((0, 0, .03), (r * 2.2, r * 2.2, .06), "black", .02); b.box((0, 0, h + .025), (r * 1.3, .02, .012), "dark"); b.box((0, 0, h + .025), (.02, r * 1.3, .012), "dark")
@prop("resistor", "chip")
def f(b, w=.8, m="black"): b.box((0, 0, w * .2), (w * .62, w * .5, w * .36), m, .02); [b.box((s * w * .40, 0, w * .2), (w * .2, w * .52, w * .38), "steel", .02) for s in (-1, 1)]
@prop("via", "chip")
def f(b, r=.12): b.lathe([(r * 1.7, .012), (r * 1.7, .03), (r * .8, .03), (r * .8, .0)], "gold", 20, caps=False)
@prop("phone battery", "chip")
def f(b, w=5., d=9., h=.8): b.box((0, 0, h / 2), (w, d, h), "#23282B:.45", .10); b.box((0, d * .47, h + .005), (w * .9, d * .04, .02), "amber", .01); b.box((0, 0, h + .004), (w * .6, d * .5, .006), "#30383C:.6"); b.plate([(-.10, -.75, h + .02), (.55, .35, h + .02), (.08, .30, h + .02), (.30, 1.25, h + .02), (-.50, .05, h + .02), (0, .10, h + .02)], .02, "amber")
@prop("camera module", "chip")
def f(b, r=1.1, h=1.8): b.box((0, 0, h * .3), (r * 2.5, r * 2.5, h * .6), "dark", .08); b.lathe([(r, h * .6), (r, h), (r * .86, h), (r * .80, h * .9), (r * .5, h * .82), (r * .46, h * .7)], "iron", 40, caps=False); b.lathe([(r * .46, h * .74), (0, h * .80)], "#0B2A4A:.05", 32); b.lathe([(r * .80, h * .97), (r * .4, h * 1.0), (0, h * 1.01)], "glass", 32); [b.lathe([(r * 1.02, h * q), (r * 1.02, h * q + .05)], "amber", 40, caps=False) for q in (.68,)]
@prop("copper coil", "chip")
def f(b, r=2.2, turns=9):
    T = np.linspace(0, turns * 2 * math.pi, turns * 26); b.tube([(q * math.cos(t), q * math.sin(t), .07) for t, q in ((t, r * (.42 + .58 * t / T[-1])) for t in T)], .052 * r / 2.2, "copper", 6); b.lathe([(r * 1.06, 0), (r * 1.06, .02), (0, .02)], "dark", 40)
@prop("big screw", "chip")
def f(b, r=.34):
    b.lathe([(r * 1.4, 0), (r * 1.4, .05), (r, .06), (r, .18), (r * .8, .24), (0, .24)], "steel", 28); [b.box((0, 0, .245), (r * 1.2 if i else r * .22, r * .22 if i else r * 1.2, .02), "black") for i in (0, 1)]
@prop("speaker unit", "chip")
def f(b, w=3., d=2.): b.box((0, 0, .5), (w, d, 1.), "dark", .10); b.lathe([(d * .40, 1.02), (d * .36, 1.0), (d * .2, .86), (0, .92)], "petrol", 32); b.lathe([(d * .44, 1.0), (d * .44, 1.05), (d * .40, 1.05)], "gold", 32, caps=False)

# ── robots ──
@prop("helper robot", "robot")
def f(b, m="cream", trim="teal"):
    """A friendly standing robot of nobody's make, 1.6 m, face -Y."""
    for s in (-1, 1): b.box((s * .13, -.03, .035), (.13, .27, .07), "dark", .03); b.tube([(s * .13, 0, .07), (s * .125, -.02, .42)], [.05, .06], m, 14); b.ball((s * .125, -.02, .45), .062, "iron"); b.tube([(s * .125, -.01, .48), (s * .10, 0, .80)], [.062, .08], m, 14)
    b.box((0, 0, .86), (.34, .22, .14), "iron", .05); b.lathe([(.13, .90), (.155, 1.0), (.20, 1.18), (.21, 1.28), (.15, 1.36), (.06, 1.38)], m, 28); b.box((0, -.185, 1.17), (.17, .05, .11), trim, .02); b.ball((0, -.215, 1.17), .022, "glow:amber:8", 10); b.lathe([(.045, 1.36), (.045, 1.43)], "iron", 14); b.ball((0, 0, 1.54), (.135, .13, .145), m, 28); b.ball((0, -.045, 1.545), (.112, .10, .085), "#0C1A1F:.06", 24); [b.ball((s * .045, -.142, 1.555), (.017, .008, .024), "glow:teal:10", 10) for s in (-1, 1)]; [b.rod((s * .13, 0, 1.55), (s * .155, 0, 1.55), .045, trim) for s in (-1, 1)]
    for s in (-1, 1): b.ball((s * .245, 0, 1.27), .072, trim); b.tube([(s * .26, 0, 1.22), (s * .28, .02, .98)], [.045, .05], m, 12); b.ball((s * .28, .02, .95), .05, "iron"); b.tube([(s * .28, .01, .93), (s * .25, -.20, .84)], [.045, .035], m, 12); b.box((s * .245, -.25, .82), (.05, .07, .08), "iron", .015); [b.box((s * .245 + q, -.31, .81), (.014, .08, .02), "dark", .005) for q in (-.018, .018)]
@prop("robot dog", "robot")
def f(b, m="amber"):
    b.box((0, 0, .50), (.24, .70, .16), m, .05); b.box((0, -.42, .54), (.18, .16, .13), "dark", .03); b.box((0, -.505, .55), (.13, .01, .04), "glow:teal:8")
    for s in (-1, 1):
        for y in (-.27, .27): b.ball((s * .15, y, .47), .06, "iron"); b.tube([(s * .16, y, .46), (s * .16, y + .11, .26)], [.04, .03], m, 10); b.tube([(s * .16, y + .11, .26), (s * .16, y - .02, .03)], [.026, .018], "dark", 10); b.ball((s * .16, y - .02, .028), .028, "rubber", 10)
@prop("work bench", "work")
def f(b, w=2.2, d=.85): b.box((0, 0, .86), (w, d, .06), "palewood", .01); [b.box((x, y, .42), (.07, .07, .83), "teal") for x in (-w / 2 + .08, w / 2 - .08) for y in (-d / 2 + .08, d / 2 - .08)]; b.box((0, .05, .25), (w - .1, d - .15, .04), "steel"); b.box((0, d / 2 - .02, 1.35), (w, .03, .9), "deep", .01); r = np.random.default_rng(4); [b.box((x, d / 2 - .055, 1.2 + r.uniform(0, .35)), (.04, .03, r.uniform(.16, .28)), ("steel", "amber", "coral")[i % 3], .008) for i, x in enumerate(np.linspace(-w * .42, w * .42, 9))]; [b.box((x, 0, .34), (.4, .5, .16), m, .02) for x, m in ((-w * .3, "amber"), (w * .1, "blue"))]

# ── energy ──
@prop("cooling tower", "energy")
def f(b, h=110.):
    P = [(h * q, h * z) for q, z in ((.37, .06), (.33, .20), (.28, .40), (.235, .60), (.225, .74), (.235, .88), (.25, 1.))]; b.lathe(P + [(h * .243, h), (h * .218, h * .74)], "#A7A89F:.85", 64, caps=False); [b.lathe([(h * .2515, h * .955), (h * .2525, h * .995)], "coral", 64, caps=False)]; [b.rod((h * .39 * math.cos(a), h * .39 * math.sin(a), 0), (h * .37 * math.cos(a + d), h * .37 * math.sin(a + d), h * .065), h * .008, "#A7A89F:.85", seg=6) for a in np.linspace(0, 6.283, 32, endpoint=False) for d in (-.1, .1)]
    [b.ball((h * .256 * math.cos(a), h * .256 * math.sin(a), h * .99), h * .006, "blink:red:14:1.7", 8) for a in np.arange(6) * 1.047]
@prop("chimney", "energy")
def f(b, h=80.): b.lathe([(h * .045, 0), (h * .03, h), (h * .025, h)], "#A7A89F:.85", 32, caps=False); [b.lathe([(h * (.045 - .015 * q) * 1.02, h * q), (h * (.045 - .015 * (q + .07)) * 1.02, h * (q + .07))], "coral", 32, caps=False) for q in (.72, .88)]; [b.ball((h * .034 * math.cos(a), h * .034 * math.sin(a), h * .97), h * .007, "blink:red:14:1.3", 8) for a in (0, 2.1, 4.2)]
@prop("power line tower", "energy")
def f(b, h=34.):
    """Wires leave along Y at x = ±4, ±6.2, ±4.6 (heights .62, .76, .90 of h)."""
    with b.at(): lattice(b, 5., h * .5, 4, .11, "steel")
    c = lambda q: [(-q, -q), (q, -q), (q, q), (-q, q)]; [b.rod((*p, h * .5), (*q, h * .98), .09, "steel", seg=6) for p, q in zip(c(2.5), c(.5))]; [b.rod((*p, z), (*q, z), .05, "steel", seg=6) for z, w in ((h * .62, 2.0), (h * .76, 1.4), (h * .90, .85)) for p, q in zip(c(w), c(w)[1:] + c(w)[:1])]
    for z, L in ((.62, 4.), (.76, 6.2), (.90, 4.6)):
        for s in (-1, 1): [b.rod((s * .5, y, h * z), (s * L, 0, h * z), .06, "steel", seg=6) for y in (-1, 1)]; b.rod((s * .6, 0, h * z + 1.8), (s * L, 0, h * z), .05, "steel", seg=6); [b.lathe([(.05, 0), (.17, .06), (.05, .12)], "teal", 12, at=(s * L, 0, h * z - .3 - .17 * i), caps=False) for i in range(5)]
WIRES = [(s * L, z) for z, L in ((.62, 4.), (.76, 6.2), (.90, 4.6)) for s in (-1, 1)]
def wires(k, spots, rz=0., h=34., sag=3.):
    """Cables between towers standing at spots (all turned by rz)."""
    a = math.radians(rz); T = [V(*p) for p in spots]
    k.build("wires", lambda b: [b.tube([tuple(p + (q - p) * u + [x * math.cos(a), x * math.sin(a), h * z - 1.2 - sag * 4 * u * (1 - u)]) for u in np.linspace(0, 1, 15)], .035, "black", 5) for p, q in zip(T, T[1:]) for x, z in WIRES])
@prop("transformer", "energy")
def f(b, m="grey"):
    b.box((0, 0, .15), (3.6, 2.6, .3), "concrete"); b.box((0, 0, 1.45), (2.4, 1.5, 2.3), m, .06); [b.box((x, s * 1.0, 1.4), (.05, .5, 1.9), m, .01) for x in np.linspace(-1.05, 1.05, 12) for s in (-1, 1)]; b.rod((-1.1, .4, 3.1), (1.1, .4, 3.1), .28, m); [b.rod((x, .4, 2.6), (x, .4, 2.95), .05, m) for x in (-.7, .7)]
    for x in (-.75, 0, .75): [b.lathe([(.07, 0), (.17, .05), (.07, .10)], "rust", 16, at=(x, -.35, 2.62 + .13 * i), caps=False) for i in range(8)]; b.rod((x, -.35, 2.6), (x, -.35, 3.85), .055, "rust"); b.ball((x, -.35, 3.88), .08, "copper", 12)
    b.plate([(-.05, -.77, 1.2), (.17, -.77, 1.75), (.03, -.77, 1.72), (.12, -.77, 2.15), (-.18, -.77, 1.6), (-.02, -.77, 1.63)], .012, "amber")
@prop("cooling fan", "energy")
def f(b, r=.42, m="steel"):
    """Flat, axis Z; turn it with spin."""
    for i in range(5):
        with b.at(rz=72 * i): b.plate([(.08, -.02, 0), (r, -.12, .05), (r, .12, -.03), (.08, .07, 0)], .012, m)
    b.lathe([(.09, -.03), (.09, .04), (0, .05)], "iron", 16)
@prop("switch gear", "energy")
def f(b, w=6., h=5.):
    [b.box((s * w / 2, 0, h / 2), (.22, .22, h), "steel") for s in (-1, 1)]; b.box((0, 0, h), (w + .8, .25, .25), "steel")
    for x in (-w * .3, 0, w * .3): [b.lathe([(.06, 0), (.15, .05), (.06, .10)], "rust", 14, at=(x, 0, h - .3 - .13 * i), caps=False) for i in range(7)]; b.rod((x, 0, h), (x, 0, h - 1.3), .035, "steel"); b.ball((x, 0, h - 1.32), .07, "copper", 10)
@prop("turbine hall", "energy")
def f(b, w=60., d=30., h=20., night=False): b.box((0, 0, h / 2), (w, d, h), "cladding"); b.box((0, 0, h + .3), (w + 1, d + 1, .8), "teal"); [b.box((x, -d / 2 - .04, h * .62), (w / 14, .1, h * .28), "glow:#FFE2B0:%s" % (2.6 if night else .7)) for x in np.linspace(-w * .44, w * .44, 11)]; b.box((0, -d / 2 - .05, 2.6), (6, .15, 5.2), "amber"); b.box((0, -d / 2 - .02, .6), (w + .1, .12, 1.2), "petrol")
@prop("turbine tower", "energy")
def f(b, h=60.): b.lathe([(h * .032, 0), (h * .017, h)], "white", 32, caps=False); b.loft([(-h * .045, h + h * .018, h * .012, h * .014), (-h * .03, h + h * .02, h * .021, h * .022), (h * .05, h + h * .022, h * .021, h * .021), (h * .075, h + h * .022, h * .014, h * .014)], "white", 20); b.box((0, -h * .0325, h * .022), (h * .02, .1, h * .04), "teal"); b.ball((0, h * .05, h * 1.05), h * .006, "blink:red:14:1.8", 8); b.lathe([(h * .06, 0), (h * .06, .3), (0, .3)], "concrete", 24)
@prop("turbine rotor", "energy")
def f(b, r=26.):
    """In the X-Z plane, facing -Y; turn about Y."""
    b.loft([(-r * .05, 0, .002, .002), (-r * .04, 0, r * .02, r * .02), (0, 0, r * .038, r * .038), (r * .02, 0, r * .035, r * .035)], "white", 20)
    for i in range(3):
        with b.at(ry=120 * i): b.add([(x * r, y * r, z * r) for z, w, t in ((.03, .016, .016), (.12, .042, .013), (.35, .034, .008), (.7, .022, .004), (.97, .010, .002)) for x, y in ((-w * .35, 0), (0, -t), (w * .65, 0), (0, t))], [(4 * j + a, 4 * j + (a + 1) % 4, 4 * j + 4 + (a + 1) % 4, 4 * j + 4 + a) for j in range(4) for a in range(4)] + [(16, 17, 18, 19)], "white", True)
def turbine(k, at, h=60., rz=0., speed=70., phase=0.):
    k.put("turbine tower", at, rz, air=True, h=h); o = k.put("turbine rotor", at, air=True, r=h * .44); a = math.radians(rz); p = V(*at) + [math.sin(a) * h * .052, -math.cos(a) * h * .052, h * 1.02]; q = Matrix.Rotation(a, 3, "Z"); k.move(o, lambda t: (p, [math.degrees(x) for x in (q @ Matrix.Rotation(math.radians(phase + speed * t), 3, "Y")).to_euler()]), "turning wind turbines")
@prop("solar row", "energy")
def f(b, n=6, tilt=-52): [(solar(b, (2.15 * (i - (n - 1) / 2), 0, 1.35), 2.05, 3.2, tilt), b.rod((2.15 * (i - (n - 1) / 2), .1, 0), (2.15 * (i - (n - 1) / 2), .1, 1.3), .05, "steel")) for i in range(n)]; b.rod((-1.07 * n, .06, 1.27), (1.07 * n, .06, 1.27), .05, "steel")
@prop("battery container", "energy")
def f(b, L=6.): b.box((0, 0, 1.45), (2.3, L, 2.6), "white", .03); b.box((0, 0, .08), (2.4, L + .1, .16), "concrete"); [b.box((s * 1.16, y, 1.5), (.03, L / 5 * .86, 2.2), "cream", .02) for s in (-1, 1) for y in np.linspace(-L * .38, L * .38, 5)]; [b.box((s * 1.185, y, 2.3), (.02, .3, .05), "glow:#58C79A:6") for s in (-1, 1) for y in np.linspace(-L * .38, L * .38, 5)]; b.box((0, -L / 2 - .01, 1.5), (1.9, .04, 2.2), "teal", .02); b.plate([(-.08, -L / 2 - .05, 1.1), (.28, -L / 2 - .05, 1.75), (.05, -L / 2 - .05, 1.70), (.18, -L / 2 - .05, 2.15), (-.28, -L / 2 - .05, 1.5), (-.03, -L / 2 - .05, 1.55)], .02, "amber")

# ── laboratory ──
LIQ = {"teal": "#1FA3A0:.08", "amber": "#F2A93B:.08", "coral": "#E07A5F:.08", "green": "#58C79A:.08", "purple": "#8E6BB8:.08"}
@prop("lab bench", "lab")
def f(b, w=2.4, d=.8, h=.9): b.box((0, 0, h - .02), (w, d, .05), "dark", .01); b.box((0, 0, .06), (w - .1, d - .1, .12), "dark"); n = max(2, int(w / .6)); [(b.box((-w / 2 + w / n * (i + .5), -d / 2 + .03, .49), (w / n - .03, .03, .74), "white", .01), b.box((-w / 2 + w / n * (i + .5), -d / 2 + .005, .78), (.16, .02, .02), "steel")) for i in range(n)]; b.box((0, .03, .49), (w - .02, d - .06, .76), "cream")
@prop("flask", "lab")
def f(b, m="teal", h=.24, fill=.45): r = h * .42; P = [(r * .9, .004), (r, .012), (r * .22, h * .72), (r * .22, h), (r * .30, h)]; b.lathe(P, "glass", 24, caps=False); q = 1 - .78 * fill; b.lathe([(0, .008), (r * .94, .012), (r * q, h * .72 * fill), (0, h * .72 * fill)], LIQ[m], 24)
@prop("beaker", "lab")
def f(b, m="amber", h=.18, r=.065): b.lathe([(r, 0), (r, h), (r * 1.08, h)], "glass", 24, caps=False); b.lathe([(0, .005), (r * .95, .005), (r * .95, h * .55), (0, h * .55)], LIQ[m], 24)
@prop("test tubes", "lab")
def f(b, n=6): b.box((0, 0, .012), (.05 * n + .03, .07, .024), "teal"); b.box((0, 0, .10), (.05 * n + .03, .07, .012), "teal"); [b.box((s * (.025 * n + .01), 0, .055), (.01, .07, .1), "teal") for s in (-1, 1)]; [(b.lathe([(0, .02), (.012, .03), (.013, .20)], "glass", 12, at=(.05 * (i - (n - 1) / 2), 0, 0), caps=False), b.lathe([(0, .022), (.011, .032), (.011, .09 + .012 * (i * 5 % 4)), (0, .09 + .012 * (i * 5 % 4))], list(LIQ.values())[i % 5], 12, at=(.05 * (i - (n - 1) / 2), 0, 0))) for i in range(n)]
@prop("microscope", "lab")
def f(b): b.box((0, 0, .02), (.20, .28, .04), "white", .015); b.tube([(0, .10, .04), (0, .13, .22), (0, .06, .38)], [.035, .032, .035], "white", 14); b.box((0, -.02, .16), (.15, .15, .02), "black", .005); b.rod((0, -.03, .20), (0, -.03, .36), .026, "dark"); b.lathe([(.035, .19), (.035, .215)], "steel", 18, at=(0, -.03, 0)); b.box((0, 0, .39), (.09, .17, .07), "white", .02); [b.rod((s * .03, .02, .41), (s * .035, .12, .50), .017, "black") for s in (-1, 1)]; b.ball((0, -.02, .13), .02, "glow:#FFF1D0:10", 10); [b.rod((s * .03, .13, .15), (s * .06, .13, .15), .028, "black") for s in (-1, 1)]
@prop("centrifuge", "lab")
def f(b): b.box((0, 0, .15), (.44, .46, .30), "white", .04); b.lathe([(.17, .30), (.17, .325), (.14, .325)], "teal", 32, caps=False); b.lathe([(.14, .285), (0, .285)], "dark", 24); b.quad([(-.09, -.236, .10), (.09, -.236, .10), (.09, -.236, .19), (-.09, -.236, .19)], "glow:teal:3")
@prop("centrifuge rotor", "lab")
def f(b): b.lathe([(.05, 0), (.05, .04), (0, .05)], "steel", 16); [(b.rod((0, 0, .02), (.10 * math.cos(a), .10 * math.sin(a), .02), .012, "steel"), b.rod((.10 * math.cos(a), .10 * math.sin(a), .01), (.115 * math.cos(a), .115 * math.sin(a), .045), .016, ("coral", "amber")[i % 2])) for i, a in enumerate(np.arange(8) * .785)]
@prop("fume hood", "lab")
def f(b, w=1.7): b.box((0, .05, .44), (w, .8, .88), "white", .02); b.box((0, 0, .90), (w, .85, .05), "dark"); [b.box((s * (w / 2 - .04), 0, 1.6), (.08, .85, 1.4), "white", .02) for s in (-1, 1)]; b.box((0, .39, 1.6), (w, .06, 1.4), "cream"); b.box((0, 0, 2.38), (w, .85, .22), "teal", .02); b.quad([(-w / 2 + .08, -.38, 1.45), (w / 2 - .08, -.38, 1.45), (w / 2 - .08, -.38, 2.27), (-w / 2 + .08, -.38, 2.27)], "glass"); b.box((0, -.38, 1.44), (w - .16, .03, .04), "steel"); b.box((0, -.2, 2.26), (w * .6, .1, .02), "glow:#EAF6F4:8")
@prop("dna strand", "lab")
def f(b, h=2.2, r=.26, turns=2.2):
    A = lambda z: z / h * turns * 2 * math.pi; Z = np.linspace(0, h, 70); [b.tube([(r * math.cos(A(z) + p), r * math.sin(A(z) + p), z) for z in Z], .035, m, 10) for p, m in ((0, "teal"), (2.4, "amber"))]
    for i, z in enumerate(np.linspace(.04, h - .04, int(h * 10))): p, q = V(r * math.cos(A(z)), r * math.sin(A(z)), z), V(r * math.cos(A(z) + 2.4), r * math.sin(A(z) + 2.4), z); c = (p + q) / 2; b.rod(p, c, .016, ("coral", "cream", "sky", "purple")[i % 4], seg=8); b.rod(c, q, .016, ("cream", "coral", "purple", "sky")[i % 4], seg=8)
@prop("glow tank", "lab")
def f(b, h=2.1, r=.45, m="teal"): b.lathe([(r * 1.12, 0), (r * 1.12, .28), (r, .32)], "steel", 40); b.lathe([(r * 1.12, h), (r * 1.12, h - .2), (r, h - .24)], "steel", 40); b.lathe([(r, .3), (r, h - .22)], "glass", 40, caps=False); b.lathe([(r * .98, .33), (0, .33)], "glow:%s:8" % m, 32); b.lathe([(r * 1.125, .10), (r * 1.125, .16)], "glow:%s:6" % m, 40, caps=False)
