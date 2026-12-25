"""Space: rockets, satellites, landers, planets. No real craft, agency or
mission; the Earth's coastlines are Natural Earth data (public domain)."""
from .core import *
from .core import _coord, _noise

LAND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "land.png")
def land(nt, lon=0.):
    """Where there is land on a ball around the origin: 0-1."""
    p = xyz(nt, add(nt, "ShaderNodeVectorMath", {0: _coord(nt)}, operation="NORMALIZE").outputs[0]); u = math_(nt, "ADD", math_(nt, "DIVIDE", math_(nt, "ARCTAN2", p[1], p[0]), 2 * math.pi), .5 + lon / 360); v = math_(nt, "ADD", math_(nt, "DIVIDE", math_(nt, "ARCSINE", p[2]), math.pi), .5)
    t = add(nt, "ShaderNodeTexImage", {0: add(nt, "ShaderNodeCombineXYZ", {0: u, 1: v}).outputs[0]}); t.image = bpy.data.images.load(LAND, check_existing=True); t.image.colorspace_settings.name = "Non-Color"; return t.outputs[0], p

def _earth(sun):
    def make(nt):
        k, p = land(nt); k = math_(nt, "GREATER_THAN", k, .5); c = _coord(nt); n = _noise(nt, c, 3.2, 8, .6); lat = math_(nt, "ABSOLUTE", p[2])
        ground = mixc(nt, stretch(nt, math_(nt, "ADD", n, mul(nt, math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", lat, .42)), .9)), .42, .72), srgb("#B08A54"), srgb("#3E6A38")); ground = mixc(nt, stretch(nt, math_(nt, "ADD", lat, mul(nt, n, .2)), .98, 1.03), ground, srgb("#E8EEF0")); sea = mixc(nt, stretch(nt, _noise(nt, c, 1.6, 4), .3, .7), srgb("#0C3A5C"), srgb("#14557A")); col = mixc(nt, k, sea, ground)
        t = clock(nt); w = add(nt, "ShaderNodeTexNoise", {"Vector": add(nt, "ShaderNodeMapping", {0: c, "Scale": (1, 1, 1.9)}).outputs[0], "W": mul(nt, t, .03), "Scale": 2.6, "Detail": 9, "Roughness": .62, "Distortion": .7}, noise_dimensions="4D").outputs[0]; col = mixc(nt, stretch(nt, w, .50, .68), col, (.90, .92, .93)); b = lit(nt, col, .7, spec=.2)
        d = add(nt, "ShaderNodeVectorMath", {0: add(nt, "ShaderNodeNewGeometry").outputs["Normal"], 1: sun}, operation="DOT_PRODUCT").outputs["Value"]; city = mul(nt, k, stretch(nt, _noise(nt, c, 34, 3, .7), .56, .70), stretch(nt, _noise(nt, c, 5, 3), .45, .62), stretch(nt, d, .08, -.12)); nt.links.new(mixc(nt, city, (0, 0, 0), srgb("#FFB45C")), b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 3.2
    return make
def _air(col, power):
    """The thin blue edge of a planet with air."""
    def make(nt): f = add(nt, "ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]; k = mul(nt, math_(nt, "POWER", f, 3.2), stretch(nt, f, 1., .86), power); old.soft("", nt, srgb(col), k)
    return make
def _planet(a, b, c, bands, seed):
    def make(nt):
        q = add(nt, "ShaderNodeMapping", {0: _coord(nt), 1: (seed, seed * 2., 0), "Scale": (1, 1, 6.) if bands else (1, 1, 1)}).outputs[0]; n = add(nt, "ShaderNodeTexNoise", {"Vector": q, "Scale": 1.4 if bands else 2.2, "Detail": 9, "Roughness": .55, "Distortion": 1.1 if bands else .3}).outputs[0]; lit(nt, mixc(nt, stretch(nt, n, .52, .72), mixc(nt, stretch(nt, n, .30, .52), srgb(a), srgb(b)), srgb(c)), .9, bump=None if bands else n, dist=.05, power=.6, spec=.1)
    return make
@prop("earth", "space")
def f(b, sun=(.5, -.6, .6)): s = V(*sun) / np.linalg.norm(sun); b.ball((0, 0, 0), 1., custom("earth%s" % (sun,), _earth(tuple(s))), 96); b.ball((0, 0, 0), 1.022, custom("air", _air("#6FB4E8", 1.5)), 64)
@prop("planet", "space")
def f(b, kind="gas", ring=False):
    """gas, rock, ice, rust; radius 1."""
    a = dict(gas=("#8A5A3A", "#C9995E", "#E3CFA6", 1, 3), rock=("#4A4B4E", "#76777A", "#9A9B9C", 0, 1), ice=("#2C6E8A", "#6FA9BE", "#C6DEE4", 1, 5), rust=("#6E3520", "#A85E38", "#C98A5E", 0, 7))[kind]; b.ball((0, 0, 0), 1., custom("planet" + kind, _planet(*a)), 72)
    if ring:
        with b.at(rx=18, ry=14): [b.lathe([(r0, -.002), (r1, -.002), (r1, .002), (r0, .002), (r0, -.002)], m, 96, caps=False) for r0, r1, m in ((1.30, 1.52, "sand"), (1.55, 1.82, "tan"), (1.88, 2.0, "sand"), (2.06, 2.14, "brown"))]
@prop("asteroid", "space")
def f(b, seed=0, m="darkrock"):
    r = np.random.default_rng(seed); L = r.normal(size=(7, 3)) * 1.9; p = r.uniform(0, 6, 7); pits = [(q / np.linalg.norm(q), k) for q, k in zip(r.normal(size=(9, 3)), r.uniform(.18, .5, 9))]
    def shape(d): return 1 + sum(.055 * math.sin(float(l @ d) * 2 + o) for l, o in zip(L, p)) - sum(.10 * k * 2 * max(0, 1 - (np.linalg.norm(d - q) / k) ** 2) for q, k in pits)
    b.ball((0, 0, 0), (1., .8, .72), m, 40, shape=shape)
@prop("comet", "space")
def f(b): b.ball((0, 0, 0), .5, "glow:#DDF2FF:7", 16); b.lathe([(.55, 0), (1.6, 9), (3.0, 22)], custom("tail", _tail), 24, caps=False)
def _tail(nt): z = xyz(nt, add(nt, "ShaderNodeTexCoord").outputs["Generated"])[2]; f = math_(nt, "SUBTRACT", 1, add(nt, "ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]); old.soft("", nt, srgb("#9FD2F0"), mul(nt, math_(nt, "POWER", f, 2.), math_(nt, "POWER", math_(nt, "SUBTRACT", 1, z), 2.4), 1.1))

def lattice(b, w, h, n, r, m="steel", d=None):
    """An open steel tower standing on the origin."""
    d = d or w; c = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]; [b.rod((*p, 0), (*p, h), r, m, seg=8) for p in c]
    for i in range(n):
        z0, z1 = h * i / n, h * (i + 1) / n
        for j in range(4): p, q = c[j], c[(j + 1) % 4]; b.rod((*p, z1), (*q, z1), r * .7, m, seg=6); p, q = (p, q) if (i + j) % 2 else (q, p); b.rod((*p, z0), (*q, z1), r * .55, m, seg=6)
@prop("rocket", "space")
def f(b, h=46., boosters=2):
    r = h * .042; cone = lambda r, z, l, m, at: b.lathe([(r * math.sqrt(max(0, 1 - t ** 1.9)), z + l * t) for t in np.linspace(0, 1, 16)], m, 40, at=at)
    for i in range(5): a = i * 2 * math.pi / 5; b.lathe([(r * .26, 0), (r * .20, r * .35), (r * .12, r * .60)], "iron", 18, at=(r * .58 * math.cos(a), r * .58 * math.sin(a), 0), caps=False); b.lathe([(0, r * .4), (r * .2, r * .38)], "black", 18, at=(r * .58 * math.cos(a), r * .58 * math.sin(a), 0))
    z = r * .55; b.lathe([(r * .9, z), (r, z + r * .3), (r, h * .56)], "white", 48); b.lathe([(r * 1.012, h * .20), (r * 1.012, h * .225)], "teal", 48, caps=False); b.lathe([(r * 1.01, h * .56), (r * 1.01, h * .60)], "dark", 48); b.lathe([(r, h * .60), (r, h * .78), (r * 1.10, h * .80), (r * 1.10, h * .86)], "white", 48); b.lathe([(r * 1.012, h * .68), (r * 1.012, h * .70)], "amber", 48, caps=False); cone(r * 1.10, h * .86, h * .14, "cream", (0, 0, 0)); b.box((r * .8, -r * .75, h * .40), (.35, .35, h * .30), "grey", .05)
    for i in range(4): a = math.pi / 4 + i * math.pi / 2; c, s = math.cos(a), math.sin(a); b.plate([(c * r * q, s * r * q, w) for q, w in ((.95, h * .12), (1.9, h * .035), (1.9, h * .012), (.95, h * .03))], r * .10, "teal")
    for i in range(boosters): a = math.pi * 2 * i / boosters; at = (r * 1.72 * math.cos(a), r * 1.72 * math.sin(a), 0); b.lathe([(r * .40, 0), (r * .30, r * .5), (r * .62, r * .7), (r * .62, h * .36)], "white", 32, at=at); cone(r * .62, h * .36, h * .07, "teal", at); b.lathe([(r * .632, h * .30), (r * .632, h * .315)], "amber", 32, at=at, caps=False); [b.rod((r * math.cos(a) * .9, 0, h * q), (at[0], 0, h * q), r * .08, "steel") for q in (.08, .33)]
@prop("rocket flame", "space")
def f(b, h=18., r=1.6):
    """Hangs from the engines: the origin is on top."""
    [b.lathe([(r * k * .55, 0), (r * k, -h * .12 * q), (r * k * .8, -h * .5 * q), (.02, -h * q)], m, 28, caps=False) for k, q, m in ((.45, .55, "glow:#FFF2D0:18"), (.75, .8, "glow:#FFC060:6"))]; b.lathe([(r * .6, 0), (r * 1.3, -h * .15), (r * 1.0, -h * .6), (.02, -h)], custom("flame", lambda nt: old.soft("", nt, srgb("#FF8A3A"), mul(nt, math_(nt, "POWER", math_(nt, "SUBTRACT", 1, add(nt, "ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]), 1.6), 3.))), 28, caps=False)
@prop("launch tower", "space")
def f(b, h=50., reach=4.4):
    """Arms point to -X."""
    w = h * .085; lattice(b, w, h, 14, .13); [b.box((0, 0, h * q), (w + .5, w + .5, .14), "iron") for q in np.linspace(.12, .98, 8)]
    for q, l in ((.36, 1.), (.58, 1.), (.79, 1.)): b.box((-w / 2 - reach / 2, 0, h * q), (reach * l, 1.0, .9), "steel", .05); b.box((-w / 2 - reach + .2, 0, h * q), (.8, 1.7, 1.7), "coral", .1)
    [b.box((0, -w / 2 - .06, h * q), (.5, .10, .10), "glow:#FFE2B0:16") for q in np.linspace(.08, .95, 9)]; b.rod((0, 0, h), (0, 0, h * 1.12), .06, "steel"); b.ball((0, 0, h * 1.12), .22, "blink:red:14:1.6", 10)
@prop("mast", "space")
def f(b, h=60.): lattice(b, 1.4, h * .8, 18, .07); b.rod((0, 0, h * .8), (0, 0, h), .10, "cream", .03); b.ball((0, 0, h * .8), .2, "blink:red:14:2", 10)
@prop("fuel tank", "space")
def f(b, r=5., m="white"): b.ball((0, 0, r * 1.45), r, m, 36); [b.rod((r * .82 * math.cos(a), r * .82 * math.sin(a), 0), (r * .92 * math.cos(a), r * .92 * math.sin(a), r * 1.3), .16, "steel") for a in np.arange(8) * math.pi / 4]; b.lathe([(r * 1.003, r * 1.36), (r * 1.003, r * 1.54)], "teal", 48, caps=False); b.tube([(0, 0, r * 2.45), (0, 0, r * 2.6), (r * .5, -r * .9, r * 2.3), (r * .6, -r * 1.1, 0)], .11, "steel")
@prop("satellite", "space")
def f(b, foil="gold", wing=4.):
    b.box((0, 0, 0), (1.3, 1.3, 1.9), foil, .06); b.box((0, 0, .98), (1.0, 1.0, .10), "white", .02)
    for s in (-1, 1): b.rod((s * .6, 0, 0), (s * 1.5, 0, 0), .05, "steel"); solar(b, (s * (1.5 + wing / 2), 0, 0), wing, 1.5)
    with b.at(0, -.7, .4, rx=70): b.lathe([(0, 0), (.45, .07), (.78, .25), (.76, .27), (.43, .10), (0, .03)], "cream", 32); b.rod((0, 0, .05), (0, 0, .5), .02, "steel"); b.ball((0, 0, .5), .05, "amber", 10)
    b.rod((.3, .2, 1.0), (.3, .2, 1.9), .015, "steel"); b.ball((.3, .2, 1.9), .06, "blink:red:14:1.4", 10)
def solar(b, c, w, h, tilt=0):
    """A panel of dark blue cells, facing -Y."""
    with b.at(*c, rx=tilt):
        b.box((0, 0, 0), (w, .04, h), "steel", .01); n, m = max(1, round(w / .5)), max(1, round(h / .5)); [b.box((-w / 2 + w * (i + .5) / n, -.022, -h / 2 + h * (j + .5) / m), (w / n * .92, .012, h / m * .92), "#12305A:.18") for i in range(n) for j in range(m)]
@prop("solar wing", "space")
def f(b, w=12., h=3.): solar(b, (0, 0, 0), w, h); b.rod((-w / 2 - .2, 0, 0), (w / 2 + .2, 0, 0), .06, "steel")
@prop("space station", "space")
def f(b, L=22.):
    """Along X, middle on the origin; the wings are apart so that they can turn."""
    r = 1.7
    with b.at(ry=90):
        for i, (z, l, m) in enumerate(((-.34, .20, "white"), (-.10, .22, "cream"), (.14, .20, "white"), (.35, .17, "cream"))): b.lathe([(r * .7, L * (z - l / 2)), (r, L * (z - l / 2) + .4), (r, L * (z + l / 2) - .4), (r * .7, L * (z + l / 2))], m, 40); b.lathe([(r * 1.01, L * z - .25), (r * 1.01, L * z + .25)], ("teal", "amber")[i % 2], 40, caps=False); [b.ball((-r * .985 * math.cos(a), r * .985 * math.sin(a), L * (z + d)), .28, "glow:#FFE2B0:2.5", 14) for a in (.9, -.9 + math.pi * 2, 1.5) for d in (-.05, .05)]
        b.lathe([(r * .55, -L * .56), (r * .55, L * .5)], "grey", 28)
    b.box((0, 0, r + .7), (L * 1.7, .5, .5), "steel", .02); [b.rod((x, 0, r * .8), (x, 0, r + .7), .10, "steel") for x in (-L * .2, L * .2)]; [b.box((x, 0, r + .7), (.5, .62, .62), "iron") for x in np.linspace(-L * .8, L * .8, 13)]
    with b.at(-L * .1, -r, 0, rx=90): b.lathe([(r * .55, 0), (r * .75, .5), (r * .75, 2.6), (r * .5, 3.2)], "white", 32); b.lathe([(r * .5, 3.2), (r * .5, 3.35)], "amber", 32)
@prop("capsule", "space")
def f(b): b.lathe([(2.0, 0), (2.1, .15), (2.05, .4), (1.0, 2.6), (.75, 2.8)], "white", 40); b.lathe([(.7, 2.8), (.7, 3.1), (0, 3.15)], "grey", 32); b.lathe([(2.0, 0), (1.4, -.35), (0, -.45)], "darkrock", 40); [b.box((1.62 * math.cos(a), 1.62 * math.sin(a), 1.45), (.5, .5, .5), "black", .12) for a in (-1.9, -1.2)]; b.lathe([(1.74, 1.05), (1.70, 1.15)], "teal", 40, caps=False)
@prop("lander", "space")
def f(b):
    """A small Moon lander on four legs."""
    b.lathe([(2.0, 1.5), (2.1, 1.7), (2.1, 2.7), (2.0, 2.9)], "gold", 8, smooth=False); b.lathe([(.55, .55), (.35, 1.1), (.25, 1.5)], "iron", 24, caps=False); b.lathe([(1.35, 2.9), (1.55, 3.3), (1.45, 4.6), (.9, 5.1), (0, 5.15)], "cream", 10, smooth=False); [b.box((x, -1.38, 4.1), (.55, .12, .55), "black", .05) for x in (-.5, .5)]; b.box((0, -1.45, 3.35), (.8, .10, .55), "grey", .03); b.rod((.6, 0, 5.1), (.6, 0, 6.0), .03, "steel"); b.ball((.6, 0, 6.0), .07, "blink:red:14:1.4", 10)
    for i in range(4): a = math.pi / 4 + i * math.pi / 2; c, s = math.cos(a), math.sin(a); b.rod((2.0 * c, 2.0 * s, 2.5), (3.3 * c, 3.3 * s, .18), .08, "gold"); b.rod((1.7 * c, 1.7 * s, 1.5), (3.1 * c, 3.1 * s, .6), .05, "steel"); b.lathe([(.5, 0), (.5, .08), (.15, .20)], "gold", 20, at=(3.35 * c, 3.35 * s, 0))
    [b.rod((x, -2.1, 1.7), (x, -3.0, .05), .03, "steel") for x in (-.25, .25)]; [b.rod((-.25, -2.1 - .9 * q, 1.7 - 1.65 * q), (.25, -2.1 - .9 * q, 1.7 - 1.65 * q), .022, "steel") for q in np.linspace(.1, .95, 6)]
@prop("rover", "space")
def f(b):
    """Six wheels, a mast with eyes, an arm. Drives to -Y."""
    b.box((0, 0, .95), (1.3, 1.9, .42), "white", .06); b.box((0, .1, 1.18), (1.6, 1.7, .05), "#12305A:.2", .01); [(b.wheel((s * .92, y, .32), .32, .30, "iron", "steel"), b.rod((s * .74, y, .34), (s * .68, y * .55, .82), .045, "steel")) for s in (-1, 1) for y in (-.95, 0, .95)]
    b.rod((.4, -.7, 1.15), (.4, -.7, 2.0), .05, "steel"); b.box((.4, -.74, 2.08), (.42, .24, .20), "white", .04); [b.ball((.4 + d, -.86, 2.08), .055, "black", 12) for d in (-.11, .11)]
    b.tube([(-.4, -.95, .95), (-.4, -1.45, 1.25), (-.35, -1.75, .75)], .05, "steel", 10); b.box((-.35, -1.77, .68), (.20, .22, .20), "amber", .03); b.lathe([(0, 1.35), (.22, 1.40), (.35, 1.50)], "cream", 24, at=(-.35, .5, 0)); b.rod((-.35, .5, 1.2), (-.35, .5, 1.37), .03, "steel"); b.ball((.4, .75, 1.35), .05, "blink:amber:14:1.2", 10); b.rod((.4, .75, 1.2), (.4, .75, 1.35), .012, "steel")
@prop("moon buggy", "space")
def f(b): b.box((0, 0, .55), (1.4, 2.9, .12), "steel", .03); [b.wheel((s * .95, y, .42), .42, .26, "iron", "steel") for s in (-1, 1) for y in (-1.1, 1.1)]; [b.box((s * .95, y, .90), (.36, .95, .04), "amber", .02) for s in (-1, 1) for y in (-1.1, 1.1)]; [(b.box((x, .15, .85), (.52, .50, .08), "deep", .03), b.box((x, .42, 1.15), (.52, .08, .55), "deep", .03)) for x in (-.35, .35)]; b.rod((0, -.6, .6), (0, -.45, 1.05), .03, "steel"); b.box((0, -.45, 1.08), (.30, .12, .06), "black", .02); b.box((0, 1.15, .85), (1.1, .6, .45), "white", .05); b.rod((.5, -1.3, .6), (.5, -1.3, 1.7), .025, "steel"); b.lathe([(0, 1.7), (.30, 1.78), (.45, 1.92)], "gold", 24, at=(.5, -1.3, 0))
@prop("habitat", "space")
def f(b, r=4.2, m="white"):
    b.lathe([(r * 1.04, 0), (r * 1.04, .35), (r, .4)] + [(r * math.cos(a), .4 + r * .82 * math.sin(a)) for a in np.linspace(.05, 1.5, 14)], m, 48); [b.tube([(r * 1.005 * math.cos(a) * math.cos(q), r * 1.005 * math.sin(a) * math.cos(q), .4 + r * .825 * math.sin(q)) for q in np.linspace(.02, 1.5, 12)], .05, "grey", 6) for a in np.arange(8) * math.pi / 4 + .39]
    b.tube([(0, -r * .8, 1.15), (0, -r - 1.7, 1.15)], 1.15, m, 28); b.box((0, -r - 1.72, 1.12), (1.15, .10, 1.9), "teal", .10); b.box((0, -r - 1.79, 1.45), (.55, .03, .45), "glow:#FFE2B0:4", .02); b.box((0, -r - 1.76, 2.45), (.5, .10, .12), "blink:amber:9:1.4", .02); [b.ball((r * .93 * math.cos(a), r * .93 * math.sin(a), 1.75), (.5, .5, .5), "glow:#FFE2B0:2.6", 18) for a in (-2.35, -.8, -.2, 3.3)]
@prop("solar table", "space")
def f(b, w=3., h=2.): b.rod((0, 0, 0), (0, 0, 1.2), .06, "steel"); solar(b, (0, 0, 1.35), w, h, -50)
@prop("dish", "space")
def f(b, r=3.):
    b.lathe([(r * .35, 0), (r * .22, r * .3), (r * .16, r * .9)], "concrete", 24); b.box((0, 0, r * .95), (r * .45, r * .4, r * .35), "grey", .08)
    with b.at(0, 0, r * 1.05, rx=48): b.lathe([(0, r * .15), (r * .4, r * .20), (r * .75, r * .36), (r, r * .60), (r * .99, r * .63), (r * .73, r * .40), (r * .4, r * .245), (0, r * .20)], "white", 48); [b.rod((r * .8 * math.cos(a), r * .8 * math.sin(a), r * .45), (0, 0, r * 1.05), r * .015, "steel") for a in (0, 2.09, 4.19)]; b.ball((0, 0, r * 1.05), r * .06, "amber", 12)
@prop("space drone", "space")
def f(b): b.box((0, 0, 0), (.42, .42, .26), "white", .05); b.rod((0, 0, .1), (0, 0, .5), .02, "steel"); b.box((0, 0, .52), (.5, .3, .02), "#12305A:.2"); [(b.rod((0, 0, -.05), (.42 * c, .42 * s, -.42), .014, "steel")) for c, s in ((1, 1), (-1, 1), (1, -1), (-1, -1))]; b.ball((0, -.2, -.05), .05, "black", 12)
@prop("rotor", "space")
def f(b, r=.75): b.box((0, 0, 0), (2 * r, .09, .012), "dark", .004); b.box((0, 0, 0), (.09, .09, .05), "steel")
@prop("sample case", "space")
def f(b): b.box((0, 0, .20), (.62, .42, .40), "white", .04); b.box((0, 0, .205), (.635, .435, .06), "teal", .02); b.tube([(-.14, 0, .40), (-.14, 0, .48), (.14, 0, .48), (.14, 0, .40)], .015, "steel", 8)
@prop("floodlamp", "space")
def f(b, h=2.6): [b.rod((0, 0, h * .55), (.6 * math.cos(a), .6 * math.sin(a), 0), .025, "steel") for a in (.5, 2.6, 4.7)]; b.rod((0, 0, h * .5), (0, 0, h), .03, "steel"); b.box((0, 0, h + .12), (.62, .16, .34), "iron", .03); b.box((0, -.085, h + .12), (.54, .02, .26), "glow:#F2F7FF:14")
@prop("still flag", "space")
def f(b, m="teal"): b.rod((0, 0, 0), (0, 0, 2.3), .022, "steel"); b.rod((0, 0, 2.28), (1.15, 0, 2.28), .012, "steel"); n = 12; [b.add([(x0, .03 * math.sin(6 * x0), 1.55), (x1, .03 * math.sin(6 * x1), 1.55), (x1, .03 * math.sin(6 * x1), 2.28), (x0, .03 * math.sin(6 * x0), 2.28)], [(0, 1, 2, 3)], m, True) for x0, x1 in zip(np.linspace(.02, 1.14, n)[:-1], np.linspace(.02, 1.14, n)[1:])]
