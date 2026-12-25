"""Everyday props that many sets share. All generic and ours. Real size, on
z = 0, front to -Y."""
from .core import *

# ── furniture ──
@prop("chair", "furniture")
def f(b, m="teal"):
    b.box((0, 0, .44), (.44, .44, .05), m, .02); b.box((0, .20, .74), (.42, .04, .38), m, .015)
    for x in (-.19, .19): b.rod((x, -.18, 0), (x, -.18, .43), .014, "steel"); b.rod((x, .20, 0), (x, .21, .90), .014, "steel")
@prop("office chair", "furniture")
def f(b, m="dark"):
    b.box((0, 0, .46), (.48, .48, .08), m, .035); b.box((0, .23, .82), (.44, .06, .56), m, .03); b.rod((0, 0, .08), (0, 0, .42), .028, "steel")
    for i in range(5): a = i * 2 * math.pi / 5; b.rod((0, 0, .10), (.28 * math.cos(a), .28 * math.sin(a), .06), .018, "black"); b.ball((.28 * math.cos(a), .28 * math.sin(a), .03), .03, "rubber", 8)
    for s in (-1, 1): b.rod((s * .25, .05, .46), (s * .27, .02, .66), .013, "steel"); b.box((s * .27, -.03, .67), (.05, .26, .03), "black", .01)
@prop("folding chair", "furniture")
def f(b, m="cream"):
    b.box((0, 0, .44), (.42, .40, .025), m, .01); b.box((0, .20, .76), (.40, .025, .20), m, .01)
    for x in (-.20, .20): b.rod((x, .22, .86), (x, -.24, 0), .011, "steel"); b.rod((x, -.16, .44), (x, .26, 0), .011, "steel")
@prop("stool", "furniture")
def f(b, h=.72, m="wood"):
    b.lathe([(.17, h - .04), (.18, h - .02), (.17, h)], m, 20)
    for i in range(4): a = i * math.pi / 2 + .78; b.rod((.10 * math.cos(a), .10 * math.sin(a), h - .03), (.20 * math.cos(a), .20 * math.sin(a), 0), .014, "steel")
@prop("desk", "furniture")
def f(b, w=1.5, d=.75, h=.74, top="palewood", leg="steel", drawers=True):
    b.box((0, 0, h - .02), (w, d, .04), top, .008)
    for x in (-w / 2 + .05, w / 2 - .05):
        for y in (-d / 2 + .05, d / 2 - .05): b.box((x, y, (h - .04) / 2), (.045, .045, h - .04), leg)
    b.box((0, d / 2 - .06, h * .68), (w - .12, .02, .34), leg)
    if drawers: b.box((w / 2 - .28, .04, h * .45), (.40, d - .18, h * .62), "cream", .01); [b.box((w / 2 - .28, -d / 2 + .12, h * z), (.12, .02, .02), "steel") for z in (.32, .52, .70)]
@prop("table", "furniture")
def f(b, w=1.6, d=.9, h=.74, m="wood", leg="dark"):
    b.box((0, 0, h - .025), (w, d, .05), m, .012); b.box((0, 0, h - .09), (w - .2, d - .2, .08), leg)
    for x in (-w / 2 + .08, w / 2 - .08):
        for y in (-d / 2 + .08, d / 2 - .08): b.rod((x, y, 0), (x, y, h - .05), .025, leg, .032)
@prop("round table", "furniture")
def f(b, r=.45, h=.74, m="wood"): b.lathe([(r * .98, h - .04), (r, h - .02), (r * .98, h)], m, 32); b.rod((0, 0, .03), (0, 0, h - .03), .035, "steel"); b.lathe([(r * .6, 0), (r * .58, .03), (.05, .05)], "steel", 24)
@prop("sofa", "furniture")
def f(b, w=2.0, m="teal"):
    b.box((0, .02, .24), (w, .86, .30), m, .05); b.box((0, .36, .56), (w, .22, .56), m, .08); [b.box((s * (w / 2 - .09), 0, .42), (.20, .88, .42), m, .07) for s in (-1, 1)]; n = max(1, round(w / .85)); q = (w - .44) / n
    for i in range(n): x = -w / 2 + .22 + q * (i + .5); b.box((x, -.06, .44), (q - .02, .66, .16), m, .05); b.box((x, .24, .66), (q - .04, .16, .38), m, .06)
    b.box((-w / 2 + .42, .10, .66), (.38, .14, .34), "amber", .06); [b.rod((x, y, 0), (x, y, .10), .025, "darkwood") for x in (-w / 2 + .1, w / 2 - .1) for y in (-.34, .36)]
@prop("bed", "furniture")
def f(b, w=1.5, m="petrol"):
    b.box((0, 0, .22), (w, 2.05, .24), "wood", .02); b.box((0, 0, .42), (w - .06, 2.0, .20), "white", .06); b.box((0, -.32, .50), (w + .02, 1.38, .12), m, .05); b.box((0, 1.02, .55), (w + .06, .07, 1.0), "wood", .03); [b.box((x, .70, .57), (.58, .38, .14), "cream", .06) for x in ((-w / 4, w / 4) if w > 1.2 else (0,))]; [b.box((x, y, .05), (.07, .07, .10), "darkwood") for x in (-w / 2 + .08, w / 2 - .08) for y in (-.9, .9)]
@prop("shelf", "furniture")
def f(b, w=1.0, h=1.9, d=.32, n=5, m="wood", fill="books", seed=1):
    r = np.random.default_rng(seed); [b.box((x, 0, h / 2), (.03, d, h), m) for x in (-w / 2, w / 2)]; b.box((0, d / 2 - .01, h / 2), (w, .015, h), m); cols = ("teal", "rust", "amber", "cream", "dark", "purple", "green")
    for i in range(n + 1):
        z = .06 + (h - .09) * i / n; b.box((0, 0, z), (w, d, .025), m)
        if i == n: break
        x = -w / 2 + .05; H_ = (h - .09) / n
        while x < w / 2 - .09 and fill:
            if fill == "books": q = r.uniform(.022, .05); hh = H_ * r.uniform(.55, .85); r.random() > .12 and b.box((x + q / 2, -.02, z + .013 + hh / 2), (q * .94, d * .7, hh), cols[r.integers(7)]); x += q
            elif fill == "boxes": q = r.uniform(.18, .32); hh = H_ * r.uniform(.4, .8); b.box((x + q / 2, 0, z + .013 + hh / 2), (q * .92, d * .8, hh), ("card", "cream", "teal", "card")[r.integers(4)], .006); x += q
            else: q = r.uniform(.07, .10); hh = H_ * r.uniform(.4, .72); b.lathe([(q * .42, 0), (q * .42, hh * .7), (q * .2, hh * .82), (q * .2, hh)], cols[r.integers(7)], 10, at=(x + q / 2, -.04, z + .013)); x += q * r.uniform(1.05, 1.5)
@prop("cabinet", "furniture")
def f(b, w=.9, h=1.0, d=.45, m="cream", top="wood", doors=2):
    b.box((0, 0, h / 2 + .03), (w, d, h - .06), m, .01); b.box((0, 0, h), (w + .03, d + .03, .03), top, .006); q = w / doors
    for i in range(doors): x = -w / 2 + q * (i + .5); b.box((x, -d / 2 - .008, h / 2 + .03), (q - .02, .016, h - .12), m, .005); b.box((x + q * .34, -d / 2 - .03, h * .62), (.015, .02, .12), "steel")
@prop("locker", "furniture")
def f(b, w=.9, m="petrol", seed=0):
    """An open changing-room place: shelf, bench, hanging shirt, shoes."""
    [b.box((s * w / 2, 0, 1.05), (.03, .60, 2.1), "wood") for s in (-1, 1)]; b.box((0, .29, 1.05), (w, .02, 2.1), m); b.box((0, 0, 2.08), (w, .60, .04), "wood"); b.box((0, 0, 1.72), (w - .04, .56, .03), "wood"); b.box((0, -.10, .44), (w - .02, .74, .06), "palewood", .015); b.box((0, .1, .20), (w - .04, .5, .03), "wood"); b.rod((-w / 2, .05, 1.62), (w / 2, .05, 1.62), .012, "chrome")
    c = ("teal", "cream", "teal", "amber")[seed % 4]
    with b.at(-.12, .06, 1.02): b.box((0, 0, .24), (.44, .07, .56), c, .03); [b.box((s * .26, 0, .42), (.16, .06, .20), c, .03) for s in (-1, 1)]; b.rod((0, 0, .5), (0, 0, .60), .006, "steel")
    b.box((.26, .04, 1.30), (.26, .05, .50), "white", .02); [b.box((x, -.08, .275), (.10, .27, .10), "cream" if seed % 2 else "black", .035) for x in (-.24, -.11)]; b.box((.18, .1, 1.82), (.34, .30, .16), "rust" if seed % 3 else "dark", .04); b.lathe([(.035, 0), (.035, .17), (.018, .19), (.018, .23)], "sky", 12, at=(-.24, 0, 1.735))
@prop("door", "building")
def f(b, w=1.0, h=2.1, m="wood", frame="cream", window=False):
    b.box((0, 0, h / 2), (w, .05, h), m, .006); [b.box((s * (w / 2 + .05), 0, h / 2 + .03), (.10, .10, h + .06), frame) for s in (-1, 1)]; b.box((0, 0, h + .05), (w + .2, .10, .10), frame); b.box((w * .38, -.05, 1.02), (.12, .03, .025), "chrome", .008)
    if window: b.box((0, -.005, h * .68), (w * .5, .055, h * .3), "glow:#C9D8D6:.7")
@prop("plant", "nature")
def f(b, h=1.3, m="palm", pot="cream", seed=0):
    r = np.random.default_rng(seed); b.lathe([(.13, 0), (.18, .30), (.19, .33), (.16, .33), (.15, .28)], pot, 20); b.lathe([(0, .285), (.155, .285)], "soil", 16)
    for i in range(13):
        a = i * 2.4 + r.uniform(-.2, .2); l = h * r.uniform(.42, .72); q = r.uniform(.35, .95); p = [V(0, 0, .28) + V(math.cos(a) * q * l * t, math.sin(a) * q * l * t, l * (1.5 * t - .75 * q * t * t)) for t in (0, .35, .7, 1)]; s_ = V(-math.sin(a), math.cos(a), 0) * .055
        v = [p[0], p[1] - s_, p[1] + s_, p[2] - s_ * 1.2, p[2] + s_ * 1.2, p[3]]; b.add(v, [(0, 1, 2), (1, 3, 4, 2), (3, 5, 4)], m, True)
# ── on the table, on the wall ──
@prop("monitor", "tech")
def f(b, kind="line", w=.56, seed=0): b.box((0, 0, .36), (w, .035, w * .60), "black", .01); q = w / 2 - .012; b.quad([(-q, -.019, .36 - w * .285), (q, -.019, .36 - w * .285), (q, -.019, .36 + w * .285), (-q, -.019, .36 + w * .285)], screen_mat(kind, 1.5, seed)); b.box((0, .03, .13), (.05, .02, .26), "dark"); b.box((0, .03, .008), (.24, .17, .016), "dark", .005)
@prop("laptop", "tech")
def f(b, kind="rows", seed=0):
    b.box((0, 0, .010), (.33, .23, .016), "steel", .006); b.box((0, -.01, .0185), (.28, .11, .002), "black")
    with b.at(0, .112, .016, rx=-16): b.box((0, .005, .11), (.33, .008, .22), "steel", .004); b.quad([(-.155, -.001, .012), (.155, -.001, .012), (.155, -.001, .208), (-.155, -.001, .208)], screen_mat(kind, 1.5, seed))
@prop("phone", "tech")
def f(b, kind="ads", seed=0, h=.15):
    b.box((0, 0, h / 2), (h * .49, h * .055, h), "black", h * .025); q = h * .225; b.quad([(-q, -h * .029, h * .03), (q, -h * .029, h * .03), (q, -h * .029, h * .97), (-q, -h * .029, h * .97)], screen_mat(kind, 1.6, seed))
@prop("keyboard", "tech")
def f(b): b.box((0, 0, .01), (.42, .14, .018), "dark", .006); [b.box((-.19 + .029 * i, -.045 + .029 * j, .021), (.024, .024, .008), "grey") for i in range(14) for j in range(4)]; b.ball((.28, 0, .012), (.03, .05, .02), "dark", 10)
@prop("cup", "food")
def f(b, m="cream"): b.lathe([(.030, 0), (.040, .09), (.036, .09), (.028, .01)], m, 16); b.lathe([(0, .078), (.036, .078)], "#3A2416", 16); b.tube([(.036, 0, .07), (.062, 0, .06), (.058, 0, .03), (.034, 0, .025)], .005, m, 6)
@prop("bottle", "food")
def f(b, m="sky", h=.24): k = h / .24; b.lathe([(.030 * k, 0), (.033 * k, .01 * k), (.033 * k, .15 * k), (.014 * k, .195 * k), (.014 * k, .215 * k)], m, 14); b.lathe([(.016 * k, .212 * k), (.016 * k, .24 * k)], "white", 12)
@prop("papers", "office")
def f(b, n=5, seed=0):
    r = np.random.default_rng(seed)
    for i in range(n):
        with b.at(r.uniform(-.02, .02), r.uniform(-.02, .02), .002 + .004 * i, rz=r.uniform(-9, 9)): b.box((0, 0, 0), (.21, .297, .003), "paper"); i == n - 1 and [b.box((-.02 - (j % 3) * .01, .11 - j * .026, .002), (.14 - (j % 3) * .02, .006, .0006), "grey") for j in range(8)]
@prop("picture", "wall")
def f(b, w=.7, h=.5, kind=0, frame="wood"):
    """An abstract picture; hangs with its middle at z = 0."""
    b.box((0, 0, 0), (w + .06, .03, h + .06), frame, .006); b.box((0, -.012, 0), (w, .012, h), ("petrol", "cream", "sand", "deep")[kind % 4]); y = -.022
    if kind % 4 == 0: b.plate([(-w * .45, y, -h * .4), (0, y, h * .2), (w * .25, y, -h * .4)], .004, "teal"); b.plate([(-w * .05, y - .003, -h * .4), (w * .2, y - .003, h * .05), (w * .45, y - .003, -h * .4)], .004, "amber")
    elif kind % 4 == 1: [b.box((-w * .3 + i * w * .2, y, -h * .1 + (i % 3) * h * .1), (w * .12, .004, h * (.3 + .13 * (i % 3))), ("teal", "coral", "amber", "dark")[i]) for i in range(4)]
    elif kind % 4 == 2:
        with b.at(0, y, h * .06, rx=90): b.lathe([(0, 0), (h * .28, 0), (h * .28, .004), (0, .004)], "coral", 28)
        b.box((0, y - .003, -h * .28), (w * .9, .004, h * .22), "teal")
    else: [b.box((0, y, -h * .36 + i * h * .18), (w * (.8 - .12 * abs(i - 2)), .004, h * .08), ("amber", "cream")[i % 2]) for i in range(5)]
@prop("wall clock", "wall")
def f(b, r=.18):
    with b.at(rx=90): b.lathe([(r, -.02), (r, .03), (r * .92, .03)], "dark", 32, caps=False); b.lathe([(r, -.02), (0, -.02)], "dark", 32); b.lathe([(0, .02), (r * .93, .02)], "white", 32, caps=False)
    [b.box((r * .78 * math.sin(a), -.024, r * .78 * math.cos(a)), (.012, .004, .012) if i % 3 else (.018, .004, .03), "black") for i, a in enumerate(2 * math.pi * j / 12 for j in range(12))]
@prop("clock hand", "wall")
def f(b, l=.13, m="black", w=.008): b.box((0, 0, l / 2 - .02), (w, .004, l), m)
@prop("whiteboard", "office")
def f(b, w=1.8, h=1.1, kind="plan"):
    b.box((0, 0, 1.0 + h / 2), (w, .03, h), "white", .008); [b.box((0, -.005, 1.0 + z), (w + .04, .05, .03), "steel") for z in (0, h)]; b.box((0, -.05, 1.0), (w * .4, .07, .015), "steel"); y = -.020
    for s in (-1, 1): b.rod((s * w * .42, .02, 1.0), (s * w * .42, .02, .05), .018, "steel"); b.box((s * w * .42, .02, .04), (.05, .55, .04), "steel", .01)
    if kind == "plan":      # arrows and crosses, like a coach draws them
        r = np.random.default_rng(3); b.box((0, y, 1.0 + h / 2), (.01, .003, h * .86), "teal"); [b.tube([(x + .05 * math.cos(a), y, z + .05 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)], .006, "coral", 5, caps=False) for x, z in ((-.6, 1.3), (-.35, 1.7), (-.62, 1.9), (.3, 1.45))]
        [(b.rod((x - .04, y, z - .04), (x + .04, y, z + .04), .006, "teal", seg=5), b.rod((x - .04, y, z + .04), (x + .04, y, z - .04), .006, "teal", seg=5)) for x, z in ((.15, 1.75), (.55, 1.62), (.6, 1.25), (-.15, 1.28))]; b.tube([(-.55, y, 1.32), (-.3, y, 1.42), (-.1, y, 1.55), (.12, y, 1.60)], .007, "amber", 5); b.plate([(.10, y, 1.57), (.19, y, 1.615), (.10, y, 1.65)], .004, "amber")
    else: [b.box((-w * .3 + (i % 3) * w * .28, y, 1.0 + h * (.72 - .3 * (i // 3))), (w * .20, .004, h * .18), ("teal", "amber", "coral", "cream", "teal", "amber")[i]) for i in range(6)]; [b.rod((-w * .19 + i * w * .28, y, 1.0 + h * .72), (-w * .12 + i * w * .28, y, 1.0 + h * .72), .006, "dark", seg=5) for i in range(2)]
@prop("lamp", "furniture")
def f(b, h=1.5, warm=True): b.lathe([(.15, 0), (.14, .025), (.02, .04)], "dark", 20); b.rod((0, 0, .03), (0, 0, h - .2), .012, "steel"); b.lathe([(.18, h - .28), (.12, h)], "glow:%s:2.2" % ("#FFD9A6" if warm else "#F4F7F2"), 24)
@prop("bin", "street")
def f(b, m="dark"): b.lathe([(.19, 0), (.22, .62), (.23, .64), (.20, .64), (.17, .05)], m, 20); b.lathe([(.225, .52), (.228, .56)], "steel", 20)
@prop("suitcase", "travel")
def f(b, m="boxes", h=.62): b.box((0, 0, h / 2 + .05), (h * .68, .25, h), m, .05); [b.box((x * h, -.127, h / 2 + .05), (.02, .012, h * .86), "dark") for x in (-.2, 0, .2)]; [b.rod((s * .10, .08, h + .04), (s * .10, .08, h + .38), .008, "steel") for s in (-1, 1)]; b.box((0, .08, h + .39), (.24, .03, .03), "black", .01); [b.ball((x * h, y, .025), .026, "rubber", 8) for x in (-.27, .27) for y in (-.08, .08)]
@prop("crate", "work")
def f(b, s=.8, m="palewood"): b.box((0, 0, s / 2), (s * .94, s * .94, s * .94), m); [b.box((x * s * .47, y * s * .47, s / 2), (s * .09, s * .09, s), "wood") for x in (-1, 1) for y in (-1, 1)]; [b.box((0, y * s * .485, z * s), (s, s * .03, s * .1), "wood") for y in (-1, 1) for z in (.06, .94)]; [b.box((x * s * .485, 0, z * s), (s * .03, s, s * .1), "wood") for x in (-1, 1) for z in (.06, .94)]
@prop("box", "work")
def f(b, w=.45, d=.35, h=.32, m="card"): b.box((0, 0, h / 2), (w, d, h), m, .006); b.box((0, 0, h + .0005), (.05, d, .002), "sand"); b.box((0, -d / 2 - .0005, h * .85), (.05, .002, h * .3), "sand"); b.box((w * .28, -d / 2 - .001, h * .4), (w * .2, .002, h * .2), "paper")
@prop("barrel", "work")
def f(b, m="teal"): b.lathe([(.28, 0), (.29, .02), (.285, .28), (.30, .30), (.285, .32), (.285, .57), (.30, .59), (.285, .61), (.29, .87), (.28, .89), (.27, .87)], m, 28); b.lathe([(0, .872), (.27, .872)], m, 28)
@prop("traffic cone", "street")
def f(b, h=.5): b.box((0, 0, .015), (h * .72, h * .72, .03), "black", .01); b.lathe([(h * .25, .03), (h * .17, h * .36)], "orange", 20); b.lathe([(h * .17, h * .36), (h * .12, h * .58)], "white", 20); b.lathe([(h * .12, h * .58), (h * .04, h)], "orange", 20)
@prop("barrier", "street")
def f(b, w=2.0): [b.rod((s * w / 2, 0, 0), (s * w / 2, 0, 1.05), .02, "steel") for s in (-1, 1)]; [b.rod((-w / 2, 0, z), (w / 2, 0, z), .02, "steel") for z in (.18, 1.05)]; [b.rod((-w / 2 + w * i / 14, 0, .18), (-w / 2 + w * i / 14, 0, 1.05), .009, "steel", seg=6) for i in range(1, 14)]; [b.box((s * w * .42, 0, .02), (.05, .55, .03), "steel") for s in (-1, 1)]
@prop("rope post", "building")
def f(b, l=1.6): b.lathe([(.16, 0), (.15, .03), (.03, .05)], "gold", 20); b.rod((0, 0, .04), (0, 0, .92), .02, "gold"); b.ball((0, 0, .95), .035, "gold", 10); b.tube([(l * t, 0, .88 - 1.0 * t * (1 - t)) for t in np.linspace(0, 1, 9)], .018, "red", 8)
@prop("tv camera", "media")
def f(b):
    for i in range(3): a = i * 2 * math.pi / 3 + .5; b.rod((0, 0, 1.0), (.42 * math.cos(a), .42 * math.sin(a), 0), .018, "black")
    b.rod((0, 0, .8), (0, 0, 1.3), .03, "iron"); b.box((0, .02, 1.46), (.20, .50, .26), "dark", .03); b.box((0, .06, 1.62), (.05, .22, .05), "black", .01); b.rod((0, -.22, 1.46), (0, -.44, 1.46), .07, "black", .095, 18)
    with b.at(0, -.441, 1.46, rx=90): b.lathe([(0, 0), (.075, .0)], "#1B3A52:.05", 18)
    b.box((.17, .12, 1.52), (.12, .03, .09), "black", .005); b.ball((.07, -.20, 1.60), .012, "blink:red:8:1.4", 8)
@prop("photographer light", "media")
def f(b):
    for i in range(3): a = i * 2 * math.pi / 3; b.rod((0, 0, .7), (.45 * math.cos(a), .45 * math.sin(a), 0), .012, "black")
    b.rod((0, 0, .3), (0, 0, 2.2), .014, "black"); b.box((0, 0, 2.3), (.60, .12, .42), "black", .03); b.quad([(-.27, -.062, 2.12), (.27, -.062, 2.12), (.27, -.062, 2.48), (-.27, -.062, 2.48)], "glow:#FFF1DC:7")
@prop("microphone", "media")
def f(b, m="teal"): b.rod((0, 0, 0), (0, 0, .14), .012, "black", .016); b.ball((0, 0, .17), (.026, .026, .032), "dark", 12); b.box((0, 0, .125), (.055, .055, .045), m, .006)
@prop("lectern", "office")
def f(b, m="wood", mics=5):
    b.box((0, 0, .52), (.62, .42, 1.04), m, .02); b.box((0, -.215, .60), (.50, .02, .62), "petrol", .01); b.plate([(-.04, -.232, .48), (0, -.232, .76), (.13, -.232, .48)], .01, "amber"); b.box((0, 0, .03), (.70, .50, .06), "darkwood", .01)
    with b.at(0, -.02, 1.08, rx=14): b.box((0, 0, 0), (.74, .52, .04), m, .01)
    for i in range(mics):
        x = (i - (mics - 1) / 2) * .095
        with b.at(x, -.20, 1.05): b.tube([(0, 0, 0), (0, .02, .10), (0, .06, .17)], .008, "black", 6)
        with b.at(x, -.14, 1.20, rx=-50, rz=(i - 2) * 4): b.rod((0, 0, 0), (0, 0, .11), .013, "black", .017); b.ball((0, 0, .14), (.026, .026, .030), "dark", 10); b.box((0, 0, .085), (.05, .05, .04), ("teal", "coral", "amber", "cream", "rust")[i % 5], .005)
# ── outside ──
@prop("block", "building")
def f(b, w=10, h=24, kind=0, night=False, d=None):
    """A plain building with windows."""
    d = d or w * .8; wall = ("#8E9A98", "#A8957C", "#6E8288", "#B5B0A2")[kind % 4]; b.box((0, 0, h / 2), (w, d, h), _facade(wall, night, 1.5 + .3 * (kind % 3), 3.0)); b.box((0, 0, h + .2), (w + .3, d + .3, .5), "concrete"); b.box((w * .2, d * .1, h + 1.2), (w * .25, d * .3, 1.8), "grey"); kind % 2 and b.rod((-w * .25, 0, h), (-w * .25, 0, h + 5), .06, "iron"); kind % 2 and b.ball((-w * .25, 0, h + 5), .18, "blink:red:9:2.2", 8)
    b.box((0, 0, 1.6), (w + .15, d + .15, .25), "concrete")
def _facade(wall, night, wx, wy):
    def make(nt):
        g = add(nt, "ShaderNodeNewGeometry"); q, n = xyz(nt, _coordp(nt)), xyz(nt, g.outputs["Normal"]); u = math_(nt, "ADD", mul(nt, q[0], math_(nt, "ABSOLUTE", n[1])), mul(nt, q[1], math_(nt, "ABSOLUTE", n[0]))); a, c = math_(nt, "DIVIDE", u, wx), math_(nt, "DIVIDE", q[2], wy); inn = lambda x, lo, hi: mul(nt, math_(nt, "GREATER_THAN", x, lo), math_(nt, "LESS_THAN", x, hi)); pane = mul(nt, inn(math_(nt, "FRACT", a), .18, .82), inn(math_(nt, "FRACT", c), .26, .84), math_(nt, "LESS_THAN", math_(nt, "ABSOLUTE", n[2]), .5))
        r = add(nt, "ShaderNodeTexWhiteNoise", {"Vector": add(nt, "ShaderNodeCombineXYZ", {0: math_(nt, "FLOOR", a), 1: math_(nt, "FLOOR", c), 2: math_(nt, "ADD", mul(nt, n[0], 3), mul(nt, add(nt, "ShaderNodeObjectInfo").outputs["Random"], 91))}).outputs[0]}).outputs["Value"]; s = add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": mixc(nt, pane, srgb(wall), srgb("#1E3A44")), "Roughness": math_(nt, "SUBTRACT", .8, mul(nt, pane, .65))}); s.inputs["Emission Color"].default_value = (1, .74, .40, 1); nt.links.new(mul(nt, pane, math_(nt, "GREATER_THAN", r, .52 if night else .95), 1.7 if night else .5), s.inputs["Emission Strength"]); add(nt, "ShaderNodeOutputMaterial", {"Surface": s.outputs[0]})
    m = custom("facade%s%s%s%s" % (wall, night, wx, wy), make); m.cycles.emission_sampling = "NONE"; return m
def _coordp(nt): return add(nt, "ShaderNodeTexCoord").outputs["Object"]
@prop("tree", "nature")
def f(b, h=6., m="leaf", seed=0):
    r = np.random.default_rng(seed); b.tube([(0, 0, 0), (.05, 0, h * .25), (0, .05, h * .5)], [h * .035, h * .024, h * .014], "brown", 10)
    for i in range(9): a = i * 2.4; q = h * .17 * (1 if i else 0) * r.uniform(.8, 1.25); z = h * r.uniform(.52, .84); s = h * r.uniform(.15, .22); L = r.normal(size=(5, 3)) * 2.2; p = r.uniform(0, 6, 5); b.ball((q * math.cos(a), q * math.sin(a), z), (s, s, s * .82), m, 14, shape=lambda d: 1 + sum(.09 * math.sin(float(l @ d) * 2 + o) for l, o in zip(L, p))); i % 3 == 0 and b.rod((0, .05, h * .45), (q * math.cos(a) * .9, q * math.sin(a) * .9, z), h * .010, "brown", h * .005, 6)
@prop("pine", "nature")
def f(b, h=9., m="darkleaf", snow=False):
    b.rod((0, 0, 0), (0, 0, h * .9), h * .022, "brown", h * .006); n = 7
    for i in range(n): z = h * (.12 + .74 * i / n); r = h * .20 * (1 - i / n) ** .85 + h * .02; b.lathe([(r, z), (r * .55, z + h * .09), (.01, z + h * .21)], m, 14); snow and b.lathe([(r * .80, z + h * .050), (r * .45, z + h * .115), (.01, z + h * .222)], "snow", 14)
@prop("palm tree", "nature")
def f(b, h=7., seed=0):
    r = np.random.default_rng(seed); b.tube([(0, 0, 0), (.2, 0, h * .35), (.5, .1, h * .7), (.7, .1, h)], [.20, .15, .12, .10], "tan", 10)
    for i in range(12):
        a = i * 2 * math.pi / 12 + r.uniform(-.1, .1); l = r.uniform(1.8, 2.6); p = [V(.7, .1, h) + V(math.cos(a) * l * t, math.sin(a) * l * t, .9 * t - 1.9 * t * t * r.uniform(.8, 1.2)) for t in (0, .25, .5, .75, 1)]; s = V(-math.sin(a), math.cos(a), 0); w = (.05, .24, .28, .2, .02); b.add([q for c, k in zip(p, w) for q in (c - s * k - [0, 0, k * .5], c, c + s * k - [0, 0, k * .5])], [f_ for j in range(4) for f_ in ((3 * j, 3 * j + 3, 3 * j + 4, 3 * j + 1), (3 * j + 1, 3 * j + 4, 3 * j + 5, 3 * j + 2))], "palm", True)
@prop("bush", "nature")
def f(b, s=.7, m="leaf", seed=0): r = np.random.default_rng(seed); [b.ball((r.uniform(-.5, .5) * s, r.uniform(-.4, .4) * s, s * r.uniform(.28, .42)), s * r.uniform(.34, .5), m, 12, shape=lambda d, p=r.uniform(0, 6): 1 + .12 * math.sin(7 * d[0] + p) * math.sin(6 * d[1] + p)) for _ in range(5)]
@prop("rocks", "nature")
def f(b, s=1., m="rock", seed=0, n=4):
    r = np.random.default_rng(seed)
    for i in range(n): L, p = r.normal(size=(6, 3)) * 1.7, r.uniform(0, 6, 6); q = s * (r.uniform(.3, .6) if i else .8); b.ball((r.uniform(-1, 1) * s * (i > 0), r.uniform(-.7, .7) * s * (i > 0), q * .38), (q, q * .85, q * .75), m, 18, shape=lambda d: 1 + sum(.10 * math.sin(float(l @ d) * 2.4 + o) for l, o in zip(L, p)))
@prop("grass tuft", "nature")
def f(b, h=.35, m="lime", seed=0):
    r = np.random.default_rng(seed)
    for i in range(16): a, l, q = r.uniform(0, 6.3), h * r.uniform(.5, 1.2), r.uniform(0, .12); x, y = q * math.cos(a), q * math.sin(a); e = V(math.cos(a), math.sin(a), 0) * l * .4; s = V(-math.sin(a), math.cos(a), 0) * .008; b.add([V(x, y, 0) - s, V(x, y, 0) + s, V(x, y, l) + e], [(0, 1, 2)], m)
@prop("bench", "street")
def f(b, w=1.8, back=True): [b.box((0, -.16 + i * .11, .45), (w, .09, .035), "wood", .008) for i in range(4)]; back and [b.box((0, .24 + i * .02, .62 + i * .12), (w, .03, .09), "wood", .008) for i in range(3)]; [(b.box((s * w * .4, 0, .22), (.05, .42, .44), "iron", .01), back and b.box((s * w * .4, .27, .64), (.04, .03, .50), "iron")) for s in (-1, 1)]
@prop("street lamp", "street")
def f(b, h=5.5, on=False, two=False):
    b.lathe([(.12, 0), (.10, .5), (.055, .6), (.04, h)], "iron", 14)
    for s in ((-1, 1) if two else (1,)): b.tube([(0, 0, h - .1), (s * .3, 0, h + .15), (s * 1.0, 0, h + .18)], .028, "iron", 8); b.box((s * 1.15, 0, h + .16), (.6, .22, .09), "iron", .03); b.box((s * 1.15, 0, h + .10), (.5, .17, .03), "glow:#FFD9A0:%s" % (14 if on else .8))
@prop("traffic light", "street")
def f(b, phase=1.): b.rod((0, 0, 0), (0, 0, 3.4), .05, "iron"); b.box((0, 0, 3.0), (.30, .24, .86), "black", .04); [b.ball((0, -.12, 3.0 + d), .085, m, 12) for d, m in ((.27, "blink:red:7:%s" % (4 * phase)), (0, "blink:amber:.6:3"), (-.27, "blink:#5CC08A:5:%s" % (5 * phase)))]
def _car(b, L, W, H_, body, cab, m="cars", night=False):
    """body, cab: outlines from the side as (y, z); cab narrower on top."""
    g = lambda pts, w, w1, mat: _prism(b, pts, w, w1, mat); g(body, W, W * .97, m); g(cab, W * .90, W * .74, "#16262C:.08"); z1 = max(z for _, z in cab); ys = [y for y, z in cab if z > z1 - .06]; b.box((0, (min(ys) + max(ys)) / 2, z1 + .012), (W * .72, max(ys) - min(ys) + .05, .05), m, .02)
    for s in (-1, 1):
        for y in (-L * .31, L * .31): b.wheel((s * (W / 2 - .09), y, .32), .32, .20)
        b.box((s * W * .34, -L / 2 - .002, .66), (.32, .05, .13), "glow:#FFF3DC:%s" % (9 if night else 1.8), .02); b.box((s * W * .36, L / 2, .74), (.26, .04, .12), "glow:#E0301E:%s" % (4 if night else 1.2), .02); b.box((s * W * .495, -L * .13, .98), (.20, .10, .12), m, .03)
    b.box((0, -L / 2 - .01, .42), (W * .8, .06, .16), "black", .02); b.box((0, L / 2 + .01, .42), (W * .8, .06, .16), "black", .02); b.box((0, 0, .30), (W * .9, L * .9, .16), "black")
def _prism(b, pts, w, w1, m):
    """An outline (y, z) with a width that narrows towards the top."""
    z = [p[1] for p in pts]; lo, hi = min(z), max(z); f = lambda q: (w + (w1 - w) * (q - lo) / (hi - lo)) / 2; n = len(pts); v = [(-f(q), y, q) for y, q in pts] + [(f(q), y, q) for y, q in pts]; b.add(v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], m)
@prop("car", "vehicle")
def f(b, m="cars", night=False): _car(b, 4.4, 1.82, 1.45, [(-2.2, .36), (-2.2, .72), (-2.05, .84), (-1.0, .95), (1.75, .98), (2.15, .92), (2.2, .60), (2.18, .36)], [(-1.05, .93), (-.30, 1.42), (.95, 1.44), (1.75, .97)], m, night)
@prop("small car", "vehicle")
def f(b, m="cars", night=False): _car(b, 3.6, 1.70, 1.5, [(-1.8, .36), (-1.8, .74), (-1.65, .88), (-.95, .98), (1.72, 1.02), (1.8, .8), (1.8, .36)], [(-1.0, .96), (-.35, 1.48), (1.25, 1.50), (1.72, 1.0)], m, night)
@prop("suv", "vehicle")
def f(b, m="cars", night=False): _car(b, 4.6, 1.92, 1.72, [(-2.3, .42), (-2.3, .92), (-2.15, 1.04), (-1.05, 1.10), (2.25, 1.12), (2.3, .9), (2.3, .42)], [(-1.1, 1.08), (-.50, 1.66), (1.95, 1.68), (2.25, 1.1)], m, night)
@prop("van", "vehicle")
def f(b, m="white", night=False): _car(b, 5.2, 1.98, 2.1, [(-2.6, .42), (-2.6, .95), (-2.45, 1.08), (-1.85, 1.16), (-1.35, 2.05), (2.55, 2.08), (2.6, .9), (2.6, .42)], [(-1.88, 1.18), (-1.42, 2.0), (-.75, 2.0), (-.70, 1.18)], m, night)
@prop("taxi", "vehicle")
def f(b, night=False): PROPS["car"]["make"](b, "yellow", night); b.box((0, .3, 1.54), (.42, .18, .13), "glow:#FFE7B0:%s" % (4 if night else 1.5), .02)
@prop("ambulance", "vehicle")
def f(b, night=False): PROPS["van"]["make"](b, "white", night); [b.box((s * .992, .75, 1.35), (.012, 3.2, .26), "coral") for s in (-1, 1)]; [b.box((s * .55, -1.1, 2.17), (.42, .22, .14), "blink:#3E8AE0:14:.5", .03) for s in (-1, 1)]; [(b.box((s * 1.0, 1.1, 1.72), (.012, .12, .40), "teal"), b.box((s * 1.0, 1.1, 1.72), (.012, .40, .12), "teal")) for s in (-1, 1)]
@prop("bus", "vehicle")
def f(b, m="teal", night=False):
    b.box((0, 0, 1.72), (2.5, 11.6, 2.7), m, .14); [b.box((s * 1.253, .1, 2.05), (.012, 10.6, 1.0), "glow:#FFE3B0:%s" % (1.3 if night else .35)) for s in (-1, 1)]; [b.box((s * 1.262, -5 + i * 1.5, 2.05), (.012, .10, 1.02), m) for s in (-1, 1) for i in range(8)]; b.box((0, -5.80, 1.95), (2.2, .02, 1.3), "#16262C:.08"); b.box((0, -5.81, 2.82), (1.5, .02, .26), "glow:amber:2.5"); [b.wheel((s * 1.12, y, .48), .48, .28) for s in (-1, 1) for y in (-3.7, 3.3)]
    [b.box((s * .95, -5.81, .72), (.34, .03, .18), "glow:#FFF3DC:%s" % (9 if night else 2), .02) for s in (-1, 1)]; [b.box((s * 1.0, 5.81, .9), (.24, .03, .34), "glow:#E0301E:2", .02) for s in (-1, 1)]
@prop("truck", "vehicle")
def f(b, m="cream", cab="teal", night=False):
    b.box((0, 1.9, 2.45), (2.5, 10.6, 2.75), m, .05); b.box((0, 1.6, .92), (1.0, 11.2, .26), "iron"); b.box((0, -4.9, 1.95), (2.45, 2.2, 2.6), cab, .16); b.box((0, -6.005, 2.45), (2.15, .02, 1.0), "#16262C:.08"); b.box((0, -5.98, .72), (2.4, .22, .50), "dark", .05); [b.box((s * .92, -6.10, .78), (.40, .03, .18), "glow:#FFF3DC:%s" % (10 if night else 2), .02) for s in (-1, 1)]; [b.wheel((s * 1.02, y, .50), .50, .34) for s in (-1, 1) for y in (-4.9, -2.6, 4.2, 5.3, 6.4)]; [b.box((s * 1.0, 7.21, .95), (.3, .03, .2), "glow:#E0301E:2.5") for s in (-1, 1)]; [b.box((s * 1.255, 1.9, 1.5), (.012, 10.2, .16), "amber") for s in (-1, 1)]
