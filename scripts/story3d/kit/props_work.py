"""Factory, warehouse, energy, voting. No real makers or parties."""
from .core import *
from .props_space import lattice, solar

@prop("conveyor", "work")
def f(b, L=6., w=.8, h=.75):
    """Along Y; the belt's top is at h."""
    b.box((0, 0, h - .05), (w, L, .08), "rubber", .02); [b.box((s * (w / 2 + .04), 0, h - .04), (.06, L, .16), "teal", .01) for s in (-1, 1)]; [b.box((s * w * .42, y, (h - .1) / 2), (.06, .06, h - .1), "steel") for s in (-1, 1) for y in np.linspace(-L / 2 + .3, L / 2 - .3, max(2, int(L / 1.8)))]; [b.rod((-w / 2, y, h - .10), (w / 2, y, h - .10), .035, "steel", seg=8) for y in np.arange(-L / 2 + .15, L / 2, .5)]
@prop("arm base", "robot")
def f(b, m="orange"): b.lathe([(.42, 0), (.42, .10), (.30, .14), (.28, .42), (.30, .46), (0, .46)], "iron", 28); b.box((0, 0, .60), (.42, .50, .34), m, .08)
@prop("arm lower", "robot")
def f(b, m="orange", L=1.15): b.rod((-.20, 0, 0), (.20, 0, 0), .20, "iron", seg=20); b.tube([(0, 0, 0), (0, 0, L)], [.17, .12], m, 16); b.rod((-.17, 0, L), (.17, 0, L), .15, "iron", seg=20); b.tube([(.19, .08, .05), (.22, .16, L * .5), (.17, .08, L)], .025, "black", 8)
@prop("arm upper", "robot")
def f(b, m="orange", L=1.05): b.tube([(0, .28, .05), (0, 0, .05), (0, -L, 0)], [.13, .14, .08], m, 16); b.rod((0, -L, 0), (0, -L - .14, 0), .085, "iron"); b.tube([(.10, .2, .14), (.13, -L * .5, .18), (.06, -L, .08)], .02, "black", 8)
@prop("gripper", "robot")
def f(b, kind="weld"):
    if kind == "weld": b.rod((0, 0, 0), (0, -.22, 0), .05, "steel"); b.tube([(0, -.22, 0), (0, -.36, -.02), (0, -.46, -.10)], [.03, .022, .008], "copper", 10)
    else: b.box((0, -.05, 0), (.26, .08, .10), "steel", .02); [b.box((s * .11, -.18, 0), (.03, .22, .08), "dark", .01) for s in (-1, 1)]
def robot_arm(k, at, rz=0, m="orange", kind="weld", phase=0., speed=1., reach=1.):
    """A working factory robot; phase and speed make each one different."""
    base = k.put("arm base", at, rz, k=reach, ok=True, m=m); lo, up, gr = (k.link(n, k.mesh(n, **o)) for n, o in (("arm lower", dict(m=m)), ("arm upper", dict(m=m)), ("gripper", dict(kind=kind)))); lo.parent, up.parent, gr.parent = base, lo, up; lo.location, up.location, gr.location = (0, 0, .62), (0, 0, 1.15), (0, -1.19, 0); r0 = math.radians(rz)
    def go(t): w = 2 * math.pi * (t * .32 * speed + phase); s = lambda q: q + .16 * math.sin(2 * q); base.rotation_euler = (0, 0, r0 + .55 * math.sin(s(w))); lo.rotation_euler = (.30 + .24 * math.sin(s(w) + 1.1), 0, 0); up.rotation_euler = (.28 + .30 * math.sin(s(w) + 2.4), 0, 0); gr.rotation_euler = (.35 * math.sin(w + .4), 1.2 * math.sin(w * 1.5), 0)
    go(0); k.ticks.append(go); k.live("working robots"); return gr
@prop("gear", "work")
def f(b, r=.4, n=16, w=.12, m="steel"):
    """Flat on the ground, axis Z; turn it with spin."""
    P = [(q * r * math.cos(2 * math.pi * (i + d) / n), q * r * math.sin(2 * math.pi * (i + d) / n), w / 2) for i in range(n) for q, d in ((.86, 0), (.86, .45), (1, .55), (1, .9))]; b.plate(P, w, m); b.lathe([(r * .3, w), (r * .3, w * 1.25), (r * .12, w * 1.25), (r * .12, w)], "iron", 20, caps=False); [b.lathe([(r * .13, w * 1.02), (0, w * 1.02)], "dark", 14, at=(r * .56 * math.cos(a), r * .56 * math.sin(a), 0)) for a in np.arange(5) * 1.2566]
@prop("pallet rack", "work")
def f(b, w=2.8, h=6., n=4, d=1.1, seed=0):
    r = np.random.default_rng(seed); [b.box((s * w / 2, y, h / 2), (.09, .09, h), "deep") for s in (-1, 1) for y in (-d / 2, d / 2)]; [b.rod((s * w / 2, -d / 2, h * q / 6), (s * w / 2, d / 2, h * (q + 1) / 6), .02, "deep", seg=6) for s in (-1, 1) for q in range(6)]
    for i in range(n):
        z = .14 + i * (h / n); [b.box((0, y, z), (w, .06, .12), "orange") for y in (-d / 2, d / 2)] if i else None
        for x in (-w * .24, w * .24):
            if r.random() < .88:
                k = r.integers(3); H = (h / n - .45) * r.uniform(.6, .95); z1 = z + .06 if i else 0; b.box((x, 0, z1 + .07), (1.15, .95, .13), "palewood")
                if k == 0: b.box((x, 0, z1 + .14 + H / 2), (1.08, .9, H), ("card", "sand", "tan")[r.integers(3)], .01); [b.box((x, -.455, z1 + .14 + H * q), (1.08, .006, .012), "brown") for q in (.33, .66)]; b.box((x + .25, -.457, z1 + .14 + H * .5), (.22, .006, .15), "white")
                elif k == 1: [b.box((x - .36 + .36 * p, -.2 + .4 * q, z1 + .14 + H / 4 + H / 2 * e), (.34, .38, H / 2 - .01), ("teal", "card", "coral", "cream")[r.integers(4)], .01) for p in range(3) for q in range(2) for e in range(2)]
                else: [b.lathe([(.23, 0), (.24, .02), (.24, min(H, .8)), (.23, min(H, .8) + .02), (0, min(H, .8) + .02)], ("blue", "teal", "amber")[r.integers(3)], 14, at=(x + p, q, z1 + .14)) for p in (-.27, .27) for q in (-.22, .22)]
@prop("carrier robot", "robot")
def f(b, m="amber"): b.box((0, 0, .17), (.8, 1.05, .22), m, .06); b.box((0, 0, .29), (.7, .9, .03), "dark", .01); [b.wheel((s * .33, y, .08), .08, .06) for s in (-1, 1) for y in (-.35, .35)]; b.box((0, -.53, .18), (.5, .01, .05), "glow:teal:9"); b.box((0, .53, .18), (.5, .01, .05), "blink:red:10:1")
@prop("roller door", "building")
def f(b, w=4., h=4.4, up=.75): b.box((0, 0, h + .2), (w + .5, .35, .5), "iron", .03); [b.box((s * (w / 2 + .1), 0, h / 2), (.2, .3, h), "amber") for s in (-1, 1)]; [b.box((0, 0, h - h * (1 - up) * q), (w, .05, h * (1 - up) / 6 * .94), "steel", .01) for q in np.linspace(.08, .92, 6)]
@prop("ladder", "work")
def f(b, h=2.4): [b.rod((s * .22, 0, 0), (s * .19, .45, h), .02, "steel") for s in (-1, 1)]; [b.rod((s * .24, .95, 0), (s * .19, .5, h), .016, "steel") for s in (-1, 1)]; [b.box((0, .45 * q, h * q), (.42, .08, .025), "steel") for q in np.linspace(.12, .95, 7)]
@prop("gas bottles", "work")
def f(b): [(b.lathe([(.11, 0), (.115, .02), (.115, 1.15), (.07, 1.32), (.03, 1.36), (.03, 1.45), (0, 1.46)], m, 18, at=(x, 0, 0))) for x, m in ((-.13, "teal"), (.13, "coral"))]; b.box((0, .14, .6), (.5, .04, 1.2), "steel"); [b.wheel((s * .27, .14, .13), .13, .05) for s in (-1, 1)]; b.tube([(-.13, 0, 1.46), (.1, -.3, 1.2), (.3, -.35, .5), (.5, -.3, .03)], .012, "black", 6)
@prop("pipework", "energy")
def f(b, L=10., h=2.4):
    """A rack of pipes along X with valves."""
    [(b.box((x, y, h / 2), (.14, .14, h), "iron")) for x in np.linspace(-L / 2 + .3, L / 2 - .3, max(2, int(L / 3))) for y in (-.6, .6)]; [b.box((x, 0, h * q), (.14, 1.35, .12), "iron") for x in np.linspace(-L / 2 + .3, L / 2 - .3, max(2, int(L / 3))) for q in (.55, 1.)]
    for q, y, r, m in ((.55, -.35, .13, "teal"), (.55, .05, .10, "cream"), (.55, .40, .13, "coral"), (1., -.3, .18, "steel"), (1., .25, .14, "amber")): z = h * q + .06 + r; b.rod((-L / 2, y, z), (L / 2, y, z), r, m, seg=16); [b.rod((x, y, z), (x + .10, y, z), r * 1.35, m, seg=16) for x in np.arange(-L / 2 + 1, L / 2, 2.4)]
    for x, y, z in ((-L * .22, -.35, h * .55 + .32), (L * .15, -.35, h * .55 + .32)): b.rod((x, y, z), (x, y, z + .28), .03, "steel"); b.lathe([(.17, -.02), (.19, 0), (.17, .02), (.15, 0), (.17, -.02)], "red", 20, at=(x, y, z + .28), caps=False); [b.rod((x, y, z + .28), (x + .17 * math.cos(a), y + .17 * math.sin(a), z + .28), .010, "red", seg=6) for a in (0, 2.09, 4.19)]
@prop("tank", "energy")
def f(b, r=1.2, h=4., m="cream"): b.lathe([(r, .3), (r, h), (r * .85, h + r * .28), (r * .4, h + r * .42), (0, h + r * .45)], m, 36); [b.box((r * .75 * math.cos(a), r * .75 * math.sin(a), .2), (.2, .2, .4), "iron") for a in (.8, 2.4, 3.9, 5.5)]; b.lathe([(r * 1.01, h * .55), (r * 1.01, h * .68)], "teal", 36, caps=False); [b.rod((x, -r - .18, .1), (x, -r - .18, h + .9), .02, "steel", seg=6) for x in (-.2, .2)]; [b.rod((-.2, -r - .18, z), (.2, -r - .18, z), .014, "steel", seg=6) for z in np.arange(.3, h + .8, .3)]
@prop("derrick", "energy")
def f(b, h=38., w=9.):
    c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; n = 9; k = lambda q: w / 2 * (1 - .74 * q)
    for i in range(n):
        a, e = i / n, (i + 1) / n
        for j in range(4): p, q = c[j], c[(j + 1) % 4]; b.rod((p[0] * k(a), p[1] * k(a), h * a), (p[0] * k(e), p[1] * k(e), h * e), .20, "amber", seg=8); b.rod((p[0] * k(e), p[1] * k(e), h * e), (q[0] * k(e), q[1] * k(e), h * e), .12, "amber", seg=6); b.rod((p[0] * k(a), p[1] * k(a), h * a), (q[0] * k(e), q[1] * k(e), h * e), .09, "amber", seg=6); b.rod((q[0] * k(a), q[1] * k(a), h * a), (p[0] * k(e), p[1] * k(e), h * e), .09, "amber", seg=6)
    b.box((0, 0, h + .3), (3.4, 3.4, .6), "iron"); b.ball((0, 0, h + 1.1), .4, "blink:red:16:1.8", 10); b.rod((0, 0, 0), (0, 0, h), .10, "steel"); [b.box((s * k(q) * .9, -k(q) - .1, h * q), (.4, .2, .3), "glow:#FFE2B0:14") for q in (.2, .5, .8) for s in (-1, 1)]
@prop("oil platform", "energy")
def f(b, night=False):
    """A whole platform seen from afar; the sea is at z = 0."""
    [b.tube([(x * 1.15, y * 1.15, -3), (x, y, 26)], 1.6, "cream", 18) for x in (-20, 20) for y in (-15, 15)]; [b.rod((x * 1.1, -16, 8), (-x * 1.03, -15.6, 22), .5, "cream") for x in (-20, 20)]; [b.box((0, 0, 27 + 6 * i), (52 - 5 * i, 40 - 4 * i, 1.4), "iron", .1) for i in range(3)]; r = np.random.default_rng(3); [b.box((x, y, 31 + 6 * i), (r.uniform(5, 9), r.uniform(5, 8), 5), ("cream", "teal", "grey", "amber")[r.integers(4)], .1) for i in range(2) for x in np.linspace(-19, 19, 5) for y in (-13, 10)]
    with b.at(6, 0, 40): PROPS["derrick"]["make"](b, 34., 10.)
    b.box((-17, -4, 46), (14, 14, 11), "white", .2); [b.box((-17, -11.06, 42.5 + 2.6 * i), (12, .08, 1.0), "glow:#FFE2B0:%s" % (3 if night else 1)) for i in range(4)]; b.lathe([(8, 53), (9, 54), (0, 54)], "teal", 8, at=(-19, -8, 0)); b.tube([(24, 4, 40), (44, 6, 60)], .5, "steel", 8); [b.rod((24 + 4 * i, 4 + .4 * i, 40 + 4 * i), (28 + 4 * i, 4.4 + .4 * i, 41.5 + 4 * i), .2, "steel", seg=6) for i in range(5)]
@prop("flare flame", "energy")
def f(b, h=9.): [b.lathe([(.4 * k, 0), (1.5 * k, h * .2 * q), (1.2 * k, h * .5 * q), (.05, h * q)], m, 20, caps=False) for k, q, m in ((.5, .6, "glow:#FFE9B0:16"), (1., 1., "glow:#FF9A3C:5"))]
@prop("ballot box", "voting")
def f(b, h=.62): b.box((0, 0, .02), (.56, .46, .04), "teal", .01); [b.quad([(p[0], p[1], .04), (q[0], q[1], .04), (q[0], q[1], h), (p[0], p[1], h)], "glass") for p, q in zip([(-.26, -.21), (.26, -.21), (.26, .21), (-.26, .21)], [(.26, -.21), (.26, .21), (-.26, .21), (-.26, -.21)])]; [b.box((s * .26, t * .21, h / 2), (.025, .025, h), "teal") for s in (-1, 1) for t in (-1, 1)]; [b.box((0, t, h + .02), (.56, .20, .05), "teal", .01) for t in (-.125, .125)]; r = np.random.default_rng(1); [_slip(b, r, .06 + .010 * i) for i in range(28)]; b.plate([(-.09, -.236, h * .55), (-.03, -.236, h * .46), (.11, -.236, h * .72), (.08, -.236, h * .75), (-.03, -.236, h * .55), (-.06, -.236, h * .6)], .006, "amber")
def _slip(b, r, z):
    with b.at(r.uniform(-.14, .14), r.uniform(-.10, .10), z, rx=r.uniform(-18, 18), ry=r.uniform(-18, 18), rz=r.uniform(0, 180)): b.box((0, 0, 0), (.19, .12, .003), "paper")
@prop("ballot", "voting")
def f(b): b.box((0, 0, .04), (.13, .003, .18), "paper"); [b.box((-.035, -.003, -.01 + .035 * i), (.018, .002, .018), "dark") for i in range(4)]; [b.box((.02, -.003, -.01 + .035 * i), (.06, .002, .006), "grey") for i in range(4)]
@prop("voting booth", "voting")
def f(b, w=.9, m="petrol"): [b.box((s * w / 2, 0, 1.0), (.03, .75, 2.0), "cream", .01) for s in (-1, 1)]; b.box((0, .37, 1.0), (w, .03, 2.0), "cream"); b.box((0, .18, 1.0), (w - .04, .36, .03), "palewood"); n = 16; xs = np.linspace(-w / 2 + .03, w / 2 - .03, n); b.add([(x, -.36 + .025 * math.sin(i * 1.6), z) for i, x in enumerate(xs) for z in (.75, 1.95)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)], m, True); b.rod((-w / 2, -.36, 1.96), (w / 2, -.36, 1.96), .014, "steel")
@prop("name plate", "office")
def f(b, m="teal"): b.add([(-.13, -.035, 0), (.13, -.035, 0), (.13, .035, 0), (-.13, .035, 0), (-.13, 0, .09), (.13, 0, .09)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], "white"); b.box((0, -.020, .045), (.18, .012, .018), m)
@prop("table mic", "media")
def f(b): b.box((0, 0, .015), (.10, .12, .03), "black", .01); b.tube([(0, .02, .03), (0, .03, .18), (0, -.06, .32)], .006, "black", 6); b.ball((0, -.07, .33), .014, "glow:red:6", 8)
@prop("model ship", "office")
def f(b, m="cream"): b.loft([(-.10, .012, .002, .008), (-.07, .012, .012, .012), (.06, .012, .015, .012), (.09, .012, .012, .012)], m, 12); b.box((0, .05, .035), (.018, .03, .03), "amber", .002)
@prop("model plane", "office")
def f(b, m="amber"): b.loft([(-.07, 0, .001, .001), (-.05, 0, .008, .008), (.04, 0, .008, .008), (.08, .006, .002, .003)], m, 10); [b.plate([(0, -.02, 0), (s * .085, .025, .004), (s * .085, .035, .004), (0, .012, 0)], .003, m) for s in (-1, 1)]; [b.plate([(0, .055, .004), (s * .03, .075, .004), (s * .03, .08, .004), (0, .075, .004)], .002, m) for s in (-1, 1)]; b.plate([(0, .05, .004), (0, .078, .032), (0, .084, .032), (0, .078, .004)], .002, m)
@prop("pin", "office")
def f(b, m="coral", h=.16): b.rod((0, 0, 0), (0, 0, h), .003, "steel", seg=6); b.ball((0, 0, h), .016, m, 12)
