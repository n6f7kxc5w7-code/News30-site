"""Office and trading floor."""
from .core import *
@prop("trading desk", "furniture")
def f(b, w=1.8, seed=0, rows=2):
    """Desk with a wall of screens, seen from behind the trader (-Y side)."""
    PROPS["desk"]["make"](b, w=w, d=.8, top="petrol", drawers=False); r = np.random.default_rng(seed); K = ("line", "bars", "rows", "line", "map", "rows")
    for i in range(3):
        for j in range(rows):
            x = (i - 1) * .56
            with b.at(x, .16 + (.04 if i != 1 else .08), .78 + .20 + .37 * j, rz=-(i - 1) * 16): b.box((0, .02, 0), (.54, .035, .33), "black", .008); b.quad([(-.255, 0, -.15), (.255, 0, -.15), (.255, 0, .15), (-.255, 0, .15)], screen_mat(K[int(r.integers(6))], 1.6, int(r.integers(40))))
    b.rod((0, .27, .74), (0, .27, 1.5), .02, "steel"); b.box((0, -.18, .75), (.42, .14, .02), "black", .005); b.box((.34, -.16, .75), (.06, .10, .025), "black", .01); b.box((-.62, -.12, .78), (.20, .20, .06), "dark", .02); b.rod((-.70, -.14, .82), (-.56, -.14, .82), .018, "black")
@prop("desk phone", "office")
def f(b, m="dark"): b.box((0, 0, .025), (.19, .20, .05), m, .015); b.box((-.06, 0, .065), (.05, .20, .035), "black", .014); b.box((.035, .03, .053), (.09, .06, .006), "glow:teal:1.5"); [b.box((.01 + .03 * i, -.02 - .025 * j, .053), (.02, .015, .008), "cream") for i in range(3) for j in range(3)]
@prop("ticker", "money")
def f(b, w=12., h=.6): b.box((0, .05, 0), (w + .2, .10, h + .16), "black", .02); b.quad([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], custom("ticker%s" % w, lambda nt: _ticker(nt, w, h)))
def _ticker(nt, w, h):
    """Running little bars and arrows: looks like prices, says nothing."""
    P = xyz(nt, add(nt, "ShaderNodeTexCoord").outputs["Object"]); x = math_(nt, "ADD", P[0], mul(nt, clock(nt), .9)); cell = math_(nt, "FLOOR", math_(nt, "DIVIDE", x, h * 2.4)); fx = math_(nt, "FRACT", math_(nt, "DIVIDE", x, h * 2.4)); z = math_(nt, "ADD", math_(nt, "DIVIDE", P[2], h), .5)
    rnd = lambda a, b_: add(nt, "ShaderNodeTexWhiteNoise", {"Vector": add(nt, "ShaderNodeCombineXYZ", {0: a, 1: b_, 2: 0}).outputs[0]}).outputs["Value"]; inn = lambda q, a, c: mul(nt, math_(nt, "GREATER_THAN", q, a), math_(nt, "LESS_THAN", q, c)); up = math_(nt, "GREATER_THAN", rnd(cell, 3.), .45)
    g = math_(nt, "FLOOR", mul(nt, fx, 14.)); txt = mul(nt, inn(fx, .08, .62), math_(nt, "LESS_THAN", math_(nt, "FRACT", mul(nt, fx, 14.)), .62), inn(z, .28, math_(nt, "ADD", .5, mul(nt, rnd(math_(nt, "ADD", g, mul(nt, cell, 31.)), 7.), .24))))
    tri = lambda q: mul(nt, inn(q, .28, .72), math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", fx, .76)), mul(nt, math_(nt, "SUBTRACT", .72, q), .20))); t = math_(nt, "ADD", mul(nt, up, tri(z)), mul(nt, math_(nt, "SUBTRACT", 1, up), tri(math_(nt, "SUBTRACT", 1, z)))); on = math_(nt, "MINIMUM", math_(nt, "ADD", txt, t), 1)
    shine(nt, mixc(nt, on, (.004, .010, .012), mixc(nt, up, srgb("#E07A5F"), srgb("#58B89A"))), math_(nt, "ADD", .5, mul(nt, on, 3.2)))
@prop("printer", "office")
def f(b): b.box((0, 0, .30), (.60, .55, .60), "cream", .03); b.box((0, 0, .80), (.62, .57, .36), "grey", .04); b.box((0, -.05, 1.0), (.58, .50, .05), "dark", .02); b.box((.20, -.27, .93), (.16, .02, .10), "glow:teal:1.5"); b.box((0, -.30, .72), (.44, .20, .015), "white", .004); b.box((0, -.32, .735), (.30, .21, .012), "paper")
@prop("water cooler", "office")
def f(b): b.box((0, 0, .5), (.32, .32, 1.0), "white", .04); b.lathe([(.06, 1.0), (.13, 1.06), (.14, 1.12), (.14, 1.38), (.12, 1.42), (0, 1.43)], "sky", 20); b.box((0, -.165, .78), (.20, .02, .14), "dark", .01); [b.box((x, -.19, .80), (.03, .05, .03), m) for x, m in ((-.04, "blue"), (.04, "coral"))]
@prop("coffee machine", "office")
def f(b): b.box((0, .04, .20), (.30, .34, .40), "dark", .03); b.box((0, -.12, .36), (.28, .14, .10), "dark", .02); b.box((0, -.13, .02), (.26, .20, .03), "steel", .005); b.box((0, -.192, .37), (.12, .01, .05), "glow:amber:2"); b.lathe([(.034, 0), (.04, .09)], "cream", 14, at=(0, -.13, .035))
@prop("folders", "office")
def f(b, n=5, seed=0): r = np.random.default_rng(seed); [b.box((r.uniform(-.02, .02), r.uniform(-.02, .02), .02 + .035 * i), (.24, .32, .03), ("teal", "coral", "amber", "cream", "purple")[(i + seed) % 5], .004) for i in range(n)]
@prop("sticky notes", "office")
def f(b, w=1.4, h=.8, seed=0): r = np.random.default_rng(seed); [b.box((x + r.uniform(-.02, .02), -.004, z + r.uniform(-.02, .02)), (.09, .006, .09), ("amber", "coral", "sky", "lime")[int(r.integers(4))]) for x in np.arange(-w / 2, w / 2, .14) for z in np.arange(-h / 2, h / 2, .15) if r.random() < .62]
@prop("glass wall", "building")
def f(b, w=3., h=2.7, n=3): b.box((0, 0, h - .03), (w, .06, .06), "black"); b.box((0, 0, .03), (w, .06, .06), "black"); [b.box((x, 0, h / 2), (.05, .06, h), "black") for x in np.linspace(-w / 2, w / 2, n + 1)]; b.quad([(-w / 2, 0, .05), (w / 2, 0, .05), (w / 2, 0, h - .05), (-w / 2, 0, h - .05)], "glass"); b.box((0, -.004, 1.25), (w, .004, .06), "teal")
@prop("window wall", "building")
def f(b, w=9., h=3., n=6): [b.box((x, 0, h / 2), (.07, .12, h), "dark") for x in np.linspace(-w / 2, w / 2, n + 1)]; [b.box((0, 0, z), (w, .12, .07), "dark") for z in (.035, .85, h - .035)]; b.box((0, .02, .43), (w, .06, .8), "petrolwall"); b.quad([(-w / 2, .02, .85), (w / 2, .02, .85), (w / 2, .02, h), (-w / 2, .02, h)], "window")
