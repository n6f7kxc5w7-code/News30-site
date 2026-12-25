"""Hospital, medicine."""
from .core import *
@prop("hospital bed", "medical")
def f(b, m="sky", raised=28):
    b.box((0, 0, .38), (.92, 2.05, .07), "white", .02); b.box((0, .1, .30), (.70, 1.5, .08), "steel"); [b.wheel((x, y, .07), .07, .04) for x in (-.36, .36) for y in (-.85, .85)]; [b.rod((x, y, .08), (x * .8, y * .8, .32), .02, "steel") for x in (-.36, .36) for y in (-.85, .85)]
    b.box((0, -.45, .48), (.86, 1.12, .14), "white", .05)
    with b.at(0, .10, .42, rx=raised): b.box((0, .42, .05), (.86, .86, .14), "white", .05); b.box((0, .62, .16), (.60, .36, .12), "cream", .06)
    b.box((0, -.50, .60), (.92, 1.02, .10), m, .05); b.box((0, -.02, .665), (.92, .16, .02), "white", .01); b.box((0, -1.05, .62), (.88, .05, .46), "cream", .03); b.box((0, 1.05, .78), (.88, .05, .70), "cream", .03)
    for s in (-1, 1): [b.rod((s * .50, y, .42), (s * .50, y, .78), .011, "steel") for y in (-.1, .1, .3, .5)]; b.rod((s * .50, -.14, .78), (s * .50, .54, .78), .016, "steel")
@prop("drip stand", "medical")
def f(b):
    [b.rod((0, 0, .08), (.28 * math.cos(a), .28 * math.sin(a), .05), .014, "steel") for a in np.arange(5) * 1.257]; [b.ball((.28 * math.cos(a), .28 * math.sin(a), .03), .03, "black", 8) for a in np.arange(5) * 1.257]; b.rod((0, 0, .05), (0, 0, 1.95), .012, "steel"); b.rod((-.16, 0, 1.92), (.16, 0, 1.92), .009, "steel")
    b.box((-.14, 0, 1.70), (.13, .04, .24), "#CFE3E6:.15", .02); b.box((.14, 0, 1.72), (.11, .04, .20), "#E8C9A0:.15", .02); b.box((.0, -.07, 1.15), (.14, .10, .20), "cream", .015); b.box((0, -.122, 1.19), (.10, .004, .05), "glow:teal:2"); b.tube([(-.14, 0, 1.58), (-.13, -.04, 1.4), (-.03, -.10, 1.26), (0, -.10, 1.05), (.10, -.10, .85), (.30, -.05, .80)], .005, "sky", 6)
@prop("vital monitor", "medical")
def f(b, h=1.25, seed=1): [b.rod((0, 0, .07), (.26 * math.cos(a), .26 * math.sin(a), .04), .014, "steel") for a in np.arange(5) * 1.257]; b.rod((0, 0, .05), (0, 0, h), .018, "steel"); b.box((0, 0, h + .17), (.44, .10, .34), "cream", .02); b.quad([(-.19, -.052, h + .04), (.19, -.052, h + .04), (.19, -.052, h + .31), (-.19, -.052, h + .31)], screen_mat("ecg", 2.2, seed)); b.box((0, 0, h * .6), (.30, .22, .14), "grey", .015); b.box((0, -.112, h * .6), (.12, .004, .04), "blink:#58C79A:4:1.1")
@prop("bedside table", "medical")
def f(b): b.box((0, 0, .42), (.45, .42, .70), "cream", .02); b.box((0, 0, .79), (.48, .45, .03), "palewood", .006); [b.box((0, -.215, z), (.40, .012, .20), "white", .004) for z in (.62, .38)]; [b.box((0, -.232, z), (.12, .02, .015), "steel") for z in (.66, .42)]; [b.wheel((x, y, .04), .04, .03) for x in (-.18, .18) for y in (-.16, .16)]
@prop("wheelchair", "medical")
def f(b): b.box((0, 0, .50), (.44, .42, .05), "deep", .015); b.box((0, .21, .74), (.44, .04, .44), "deep", .015); [_ring(b, (s * .28, .10, .30), .29) for s in (-1, 1)]; [b.wheel((s * .20, -.30, .08), .08, .035) for s in (-1, 1)]; [(b.rod((s * .23, .22, .30), (s * .23, .24, .98), .013, "steel"), b.rod((s * .23, .24, .97), (s * .23, .36, .97), .015, "black"), b.rod((s * .23, -.22, .30), (s * .23, -.22, .70), .012, "steel"), b.box((s * .23, -.02, .71), (.05, .34, .03), "black", .01), b.rod((s * .18, -.22, .46), (s * .16, -.42, .12), .012, "steel"), b.box((s * .13, -.45, .11), (.14, .20, .015), "black", .004)) for s in (-1, 1)]
def _ring(b, c, r):
    with b.at(*c, ry=90): b.lathe([(r - .02, -.014), (r, 0), (r - .02, .014), (r - .035, 0), (r - .02, -.014)], "rubber", 28, caps=False); b.lathe([(.035, -.02), (.035, .02)], "steel", 10); [b.rod((0, 0, 0), ((r - .03) * math.cos(a), (r - .03) * math.sin(a), 0), .004, "steel", seg=5) for a in np.arange(10) * .628]
@prop("curtain", "medical")
def f(b, w=2.4, h=2.1, m="sky"):
    n = 48; xs = np.linspace(-w / 2, w / 2, n); b.add([(x, .05 * math.sin(i * 1.05), z) for i, x in enumerate(xs) for z in (.35, h + .15)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)], m, True); b.rod((-w / 2 - .1, 0, h + .18), (w / 2 + .1, 0, h + .18), .014, "steel")
@prop("medicine cabinet", "medical")
def f(b, w=1.1, h=1.9):
    b.box((0, .17, h / 2), (w, .02, h), "cream"); [b.box((s * w / 2, 0, h / 2), (.03, .36, h), "cream") for s in (-1, 1)]; r = np.random.default_rng(3)
    for i in range(6):
        z = .06 + (h - .1) * i / 5; b.box((0, 0, z), (w, .36, .025), "white")
        for x in np.arange(-w / 2 + .1, w / 2 - .05, .105):
            if i < 5 and r.random() < .85: q = r.integers(3); m = ("teal", "coral", "amber", "white", "sky", "purple")[r.integers(6)]; b.lathe([(.032, 0), (.032, .10), (.022, .115), (.026, .12), (.026, .15), (0, .15)], m, 12, at=(x, -.05, z + .013)) if q else b.box((x, -.03, z + .09), (.085, .12, .15), m, .004)
    b.quad([(-w / 2, -.18, .06), (w / 2, -.18, .06), (w / 2, -.18, h), (-w / 2, -.18, h)], "glass"); b.box((0, -.185, h / 2), (.03, .02, h), "steel")
@prop("pill bottle", "medical")
def f(b, m="amber"): b.lathe([(.035, 0), (.036, .005), (.036, .075), (.026, .085), (0, .085)], m, 20); b.lathe([(.030, .082), (.030, .108), (0, .110)], "white", 20); b.lathe([(.0365, .02), (.0365, .06)], "cream", 20, caps=False)
@prop("pill", "medical")
def f(b, m="coral", m2="cream", r=.01): b.tube([(-r * 1.2, 0, r), (0, 0, r)], r, m, 14); b.tube([(0, 0, r), (r * 1.2, 0, r)], r, m2, 14); b.ball((-r * 1.2, 0, r), r, m, 14); b.ball((r * 1.2, 0, r), r, m2, 14)
@prop("syringe", "medical")
def f(b): b.rod((0, 0, .012), (.10, 0, .012), .009, "#CFE3E6:.12"); b.rod((.02, 0, .012), (.08, 0, .012), .007, "teal"); b.rod((.10, 0, .012), (.112, 0, .012), .004, "cream"); b.rod((.112, 0, .012), (.15, 0, .012), .0008, "steel"); b.rod((-.05, 0, .012), (.02, 0, .012), .003, "white"); b.rod((-.053, 0, .012), (-.05, 0, .012), .010, "white"); b.box((0, 0, .012), (.003, .032, .012), "white")
@prop("blood bag", "medical")
def f(b): b.box((0, 0, .0), (.12, .035, .18), "red", .016); b.box((0, -.0185, .02), (.08, .002, .06), "white"); b.rod((0, 0, -.09), (0, 0, -.30), .004, "red")
@prop("operating table", "medical")
def f(b): b.box((0, 0, .40), (.34, .44, .72), "steel", .03); b.box((0, 0, .04), (.55, .95, .08), "iron", .03); b.box((0, 0, .82), (.60, 2.05, .06), "steel", .01); [b.box((0, y, .89), (.56, l, .08), "dark", .03) for y, l in ((-.68, .66), (0, .66), (.62, .52))]; b.box((0, .95, .90), (.28, .24, .10), "dark", .03); [b.box((s * .52, .40, .88), (.44, .14, .05), "dark", .02) for s in (-1, 1)]
@prop("surgical lamp", "medical")
def f(b, r=.36):
    """Hangs from the origin; lights point down."""
    b.rod((0, 0, 0), (0, 0, -.55), .035, "white"); b.tube([(0, 0, -.55), (.55, 0, -.55), (.55, 0, -.72)], .028, "white", 10); b.lathe([(r * .3, -.70), (r * .96, -.76), (r, -.82), (r * .94, -.86), (0, -.85)], "white", 36, at=(.55, 0, 0)); [b.lathe([(0, -.862), (r * .19, -.866)], "glow:#F2FAFF:14", 14, at=(.55 + r * .56 * math.cos(a), r * .56 * math.sin(a), 0)) for a in np.arange(6) * 1.0472]; b.lathe([(0, -.862), (r * .22, -.866)], "glow:#F2FAFF:14", 14, at=(.55, 0, 0)); b.rod((.55, 0, -.86), (.55, 0, -.98), .018, "teal")
@prop("instrument table", "medical")
def f(b):
    [b.rod((x, y, .06), (x, y, .90), .012, "steel") for x in (-.36, .36) for y in (-.22, .22)]; b.box((0, 0, .91), (.80, .50, .02), "steel", .006); b.box((0, 0, .926), (.76, .46, .012), "teal", .004); r = np.random.default_rng(2); [b.wheel((x, y, .035), .035, .025) for x in (-.36, .36) for y in (-.22, .22)]
    for i in range(9): x = -.32 + .075 * i; l = r.uniform(.10, .18); b.rod((x, -.12, .938), (x, -.12 + l, .938), .004, "chrome"); i % 2 and b.lathe([(.010, 0), (.016, .004), (.010, .008)], "chrome", 12, at=(x, -.13, .934), caps=False)
    b.lathe([(.05, 0), (.08, .05), (.075, .05), (.045, .006)], "chrome", 20, at=(.26, .13, .932)); b.box((-.2, .14, .95), (.18, .10, .035), "white", .01)
@prop("anaesthesia machine", "medical")
def f(b): b.box((0, 0, .50), (.62, .56, .80), "cream", .03); [b.wheel((x, y, .05), .05, .035) for x in (-.24, .24) for y in (-.2, .2)]; b.box((0, .10, 1.10), (.62, .34, .40), "grey", .03); b.box((0, -.10, 1.62), (.50, .07, .36), "dark", .02); b.quad([(-.22, -.137, 1.47), (.22, -.137, 1.47), (.22, -.137, 1.77), (-.22, -.137, 1.77)], screen_mat("ecg", 2., 4)); b.rod((0, 0, 1.2), (0, 0, 1.6), .03, "steel"); [b.box((x, -.287, z), (.26, .01, .16), "white", .004) for x in (-.15, .15) for z in (.25, .45, .65)]; b.lathe([(.07, 0), (.075, .20), (.07, .22)], "#CFE3E6:.15", 20, at=(-.18, -.16, .92)); [b.lathe([(.055, 0), (.055, .42), (.03, .48), (.02, .54)], m, 16, at=(x, .32, .10)) for x, m in ((-.15, "teal"), (.15, "blue"))]; b.tube([(.2, -.28, 1.0), (.3, -.5, .92), (.32, -.8, 1.0)], .016, "sky", 8)
@prop("x-ray picture", "medical")
def f(b, w=.8, h=.62): b.box((0, .03, 0), (w + .06, .05, h + .06), "steel", .008); b.quad([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], "glow:#9FC4D6:.5"); [(b.tube([(s * .015, -.006, .20 - .062 * i), (s * .11, -.006, .215 - .062 * i), (s * .155, -.006, .16 - .062 * i), (s * .10, -.006, .12 - .062 * i)], .008, "glow:white:1.6", 6), b.box((0, -.006, .21 - .052 * i), (.032, .004, .036), "glow:white:1.7")) for s in (-1, 1) for i in range(6)]
@prop("sink", "medical")
def f(b, w=1.2): b.box((0, 0, .42), (w, .5, .76), "cream", .01); b.box((0, 0, .83), (w + .03, .53, .05), "white", .01); b.box((0, -.02, .862), (w * .42, .32, .012), "steel", .004); b.tube([(0, .18, .85), (0, .18, 1.08), (0, .10, 1.12), (0, .02, 1.05)], .012, "chrome", 8); b.box((w * .36, .10, .93), (.08, .08, .15), "teal", .01)
