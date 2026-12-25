"""The open ground: where something huge stands at its real size, or where
thousands of people or blocks of money appear. Full of life all around, and
empty where the story needs the room."""
import math
import numpy as np
from .core import *
from .sets_transport import fly
from mathutils import Euler

@place("open ground", "city", "casual", "stand", ("look up", "walk", "point", "shocked", "talk", "wave", "celebrate"))
def f(k):
    """k.opts: x0, x1  free from here to here, sideways · front, back  free
    that far ahead (-Y) and behind · tall  height of what stands there ·
    kind  rocket: steam and engineers around its foot · foot  where it stands"""
    o = dict(x0=-3.4, x1=3.4, front=5., back=4., tall=20., kind="", foot=(0, -8., 2.)); o.update(k.opts); N = k.night; x0, x1, F, B, H = o["x0"], o["x1"], o["front"], o["back"], o["tall"]; ext = max(H * 1.1, F * .8, 45.); R = max(150., 1.5 * ext + 60)
    k.outdoor(az=40, el=36, clouds=.75, top="#2F6FA6", low="#BFD3D4", ntop="#0B1D25", nlow="#355761", glow="#D8924A", moon=1.7, amb=.62, namb=.42, haze=((70, 5.2 * R, .50, "#2C4A52") if N else (90, 6 * R, .50, "#B4C8CB")))
    k.sun(150, 26, 1.7 if N else .9, (1, .72, .42) if N else (1, .92, .80), 3.); q = 40 * R; k.floor("concrete" if not N else "darkconcrete", -q, q, -q, q)
    # Painted lines and a ring of ground lights, so that it is a place.
    k.build("lines", lambda b: ([b.quad([(x - .10, -5 * R, .008), (x + .10, -5 * R, .008), (x + .10, 5 * R, .008), (x - .10, 5 * R, .008)], "yellow") for x in (x0 - 1.2, x1 + 1.2)], [b.quad([(-5 * R, y - .07, .006), (5 * R, y - .07, .006), (5 * R, y + .07, .006), (-5 * R, y + .07, .006)], "white") for y in np.arange(-6 * 14, 6 * 14 + 1, 14) + 7.]))
    n = 64; k.build("ground lights", lambda b: [b.ball((x, y, .10), .13 + R * .0008, "glow:amber:%s" % (16 if N else 6), 8) for x in (x0 - 1.2, x1 + 1.2) for y in np.arange(-1.6 * R, 1.6 * R, 12)] + [b.ball((R * math.cos(a), R * math.sin(a), .2), .30 + R * .001, "blink:red:14:1.2", 8) for a in np.linspace(0, 6.28, n, endpoint=False)]); k.live("blinking ground lights")
    # Far away: a ring of buildings with lit windows, trees and hills.
    r = np.random.default_rng(5); m = 120; hs = (15, 21, 27, 36, 48, 63)
    for i in range(m):
        a = 2 * math.pi * (i + r.uniform(0, .7)) / m; d = R * r.uniform(1.9, 2.9); h = hs[int(min(5, r.exponential(1.5)))] * (1.35 if math.sin(3 * a + 1) > .5 else .8); g = max(1., R / 210); k.put("block", (d * math.cos(a), d * math.sin(a), 0), math.degrees(a) + 90, g, air=True, ok=True, w=float((14, 18, 24)[i % 3]), h=float(round(h / 3) * 3), kind=i % 4, night=N)
    k.build("hills", lambda b: b.add([p for i in range(97) for a in [2 * math.pi * i / 96] for p in ((22 * R * math.cos(a), 22 * R * math.sin(a), -9), (24 * R * math.cos(a), 24 * R * math.sin(a), R * (.9 + .5 * math.sin(i * .52) + .35 * math.sin(i * 1.18 + 2))))], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(96)], "darkleaf", True))
    for i in range(60): a = 2 * math.pi * i / 60 + r.uniform(0, .1); d = R * r.uniform(1.15, 1.7); k.put("tree", (d * math.cos(a), d * math.sin(a), 0), 40 * i, float(r.uniform(.9, 1.5)), ok=True, h=8., seed=i % 4)
    # Between here and there: a road all around with traffic, lamps, flags.
    P = [(1.06 * R * math.cos(a), 1.06 * R * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 49)]; k.along([k.put(n_, (0, 0, 0), air=True, night=N) for n_ in ("truck", "car", "van", "suv", "bus", "car", "taxi", "van") * 4], P, 13., "traffic all around")
    for i in range(18): a = 2 * math.pi * i / 18; k.put("street lamp", (1.0 * R * math.cos(a), 1.0 * R * math.sin(a), 0), math.degrees(a), 1.8, on=N, ok=True, two=True)
    for s, x in ((-1, x0 - 4.5), (1, x1 + 4.5)):
        for i in range(5): k.flag((x, -4.5 - i * max(9, F / 4.5), 0), 2.0, 1.25, ("teal", "amber", "coral")[i % 3], 7.5, 0, 1.2)
        for i in range(2): k.put("floodlight", (x + s * 14, -F * (.25 + .8 * i) - 6, 0), 0, h=26., ok=True, on=N)
    # Near him: people who came to look, a camera crew, cars, cones.
    st = ("casual", "teal", "rust", "student", "elder", "dress", "winter"); w = max(3.0, F * .28)
    for s, x in ((-1, x0 - 2.0), (1, x1 + 2.0)): k.crowd([(x + s * r.uniform(0, 4.6), -2.5 - r.uniform(0, 1) * w * 2.6, 0, 180 + s * r.uniform(10, 60)) for _ in range(15)], ("look up", "point", "photo", "stand", "clap", "talk"), st, 12, 180, 6, 0, "people who came to look")
    for s, x in ((-1, x0 - 2.4), (1, x1 + 2.4)): k.crowd([(x + s * r.uniform(0, 5), B + 1.5 + 2.2 * i, 0, 0) for i in range(5)], ("look up", "photo", "talk", "wave"), st, 5, 0, 20, 0, "people who came to look")
    if B < 4.5:      # and right behind him, so that a shot of his face is never empty
        k.crowd([(x, y, 0, a) for x, y, a in ((-1.5, 5.3, 160), (-2.5, 5.9, 200), (-3.9, 5.2, 170), (1.7, 5.5, 200), (2.9, 5.1, 165), (4.0, 6.0, 190), (.5, 6.2, 175))], ("look up", "point", "photo", "talk", "look up", "clap"), st + ("engineer", "worker"), 7, 180, 14, 0, "people right behind him"); k.put("floodlamp", (-5.2, 5.0, 0), 160); k.put("floodlamp", (5.4, 5.2, 0), -160); k.put("pickup", (-10.5, 6., 0), 74, night=N) if "pickup" in PROPS else k.put("van", (-10.5, 6., 0), 74, night=N); k.walkers([(-14, 4.6, 0), (14, 4.6, 0)], 5, st, fine=True, gap=5.)
    k.walkers([(x1 + 2.4, 26, 0), (x1 + 2.0, 6, 0), (x1 + 2.3, -9, 0), (x1 + 9, -30, 0)], 6, st, fine=True, gap=5.); k.walkers([(x0 - 9, -34, 0), (x0 - 2.3, -11, 0), (x0 - 2.0, 7, 0), (x0 - 2.6, 26, 0)], 6, st, fine=True, gap=5.)
    [k.put(*a, **q_) for a, q_ in ((("tv camera", (x1 + 1.5, -1.6, 0), 200), {}), (("van", (x1 + 7.5, 4.5, 0), 24), dict(night=N)), (("suv", (x0 - 7.5, 6.5, 0), -30), dict(night=N)), (("crate", (x0 - 1.4, -2.1, 0), 15), {}))]; k.person("operate", (x1 + 1.75, -.75, 0), 180, "teal", ok=True)
    [k.put("traffic cone", (x, y, 0), ok=True) for x in (x0 - .4, x1 + .4) for y in np.arange(-2.5, -max(9., min(F, 40.)), -4.)]
    # In the air: a helicopter, birds, clouds, and at night moving searchlights.
    c = (0, -F * .5); a0 = max(x1, -x0) + 26 + .22 * ext; z = 24 + .34 * H; fly(k, k.put("helicopter", (0, 0, 0), air=True), k.put("heli rotor", (0, 0, 0), air=True), lambda t: (c[0] + a0 * math.cos(.16 * t + 3.6), c[1] - a0 * math.sin(.16 * t + 3.6), z + 1.5 * math.sin(t * .5)), lambda t: (6, 0, -math.degrees(.16 * t + 3.6)), "a helicopter")
    k.birds(12, (0, -ext * 1.1, 16 + .45 * H), max(26, ext * .4)); k.birds(9, (ext, 10, 14 + .3 * H), max(20, ext * .3))
    if N:
        for i, (x, y) in enumerate(((x0 - 12, -F * .6 - 8), (x1 + 13, -F * .7 - 10), (x0 - 20, 24), (x1 + 21, 20))):
            j = k.beam((x, y, 0), (x, y, 1.6 * ext + 30), .5, 4 + ext * .05, power=.05); q0 = j.rotation_quaternion.copy(); k.each(lambda t, j=j, q0=q0, i=i: setattr(j, "rotation_quaternion", Euler((.20 * math.sin(t * .5 + i), .24 * math.cos(t * .42 + 2 * i), 0)).to_quaternion() @ q0))
        k.live("moving searchlights")
    if o["kind"] == "rocket":
        X, Y, W = o["foot"]
        for i, (dx, z_) in enumerate(((-1, .24), (1, .42), (-1, .60))): k.puffs((X + dx * W * .5, Y + W * .3, H * z_), 12, W * .9, W * .11, 2.2, W * .28, "cloud", (dx * W * .10, 0), "steam from the rocket", W * .05)
        for dx in (-1, 1): k.puffs((X + dx * W * .8, Y + W * .3, .6), 14, W * .9, W * .22, 2.6, W * .22, "cloud", (dx * W * .28, .1), "steam from the rocket", W * .2)
        k.crowd([(X + dx * W * .9 + r.uniform(-1.5, 1.5), Y + W * r.uniform(.6, 1.0), 0, r.uniform(120, 240)) for dx in (-1, 1) for _ in range(4)], ("point", "write", "talk", "look up"), ("engineer", "worker"), 4, 180, 40, 0, "engineers at work")
    k.push("in front of him", (-1.0, -3.4, 1.2), (-.7, -2.7, 1.25), (0, 0, 1.25), (0, 0, 1.3), 32); k.orbit("around him", (0, 0, 1.2), (28, -30), (3.4, 3.0), (.8, 1.0), 30); k.push("from above", (-3.4, -7.0, 5.0), (-2.4, -5.6, 4.3), (0, 1.5, 1.2), (0, 2, 1.3), 28)
