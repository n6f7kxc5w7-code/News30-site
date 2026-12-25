"""Planes, trains, ships, cranes and building machines. No real makers."""
from .core import *
from .props_space import lattice

@prop("airliner", "vehicle")
def f(b, L=38., m="teal", night=False):
    """Nose to -Y, wheels on the ground."""
    r = L * .052; z = r * 1.75; Y = lambda u: L * (u - .5); S_ = [(0, -.28, .04), (.012, -.24, .32), (.03, -.16, .58), (.06, -.07, .84), (.10, 0, 1), (.62, 0, 1), (.76, .14, .82), (.88, .38, .50), (.96, .56, .24), (1, .64, .08)]; b.loft([(Y(u), z + r * d, r * k, r * k) for u, d, k in S_], "white", 36)
    b.loft([(Y(u), z + r * d, r * k * 1.008, r * k * 1.008) for u, d, k in ((.78, .17, .78), (.88, .38, .50), (.96, .56, .24))], m, 36); g = "glow:#FFE2B0:2.2" if night else "#16262C:.08"; n = int(L * .52 / .95)
    for s in (-1, 1):
        for i in range(n): y = Y(.13) + L * .60 * i / n; b.box((s * r * .985, y, z + r * .22), (.06, .30, .42), g, .02)
        b.box((s * r * 1.0, Y(.36), z - r * .12), (.03, L * .50, .14), m); w = [(s * r * .7, Y(.36), z - r * .45), (s * L * .46, Y(.60), z + r * .35), (s * L * .46, Y(.635), z + r * .35), (s * r * .7, Y(.53), z - r * .45)]; b.plate(w, L * .008, "cream"); b.plate([(s * L * .455, Y(.605), z + r * .35), (s * L * .475, Y(.63), z + r * 1.1), (s * L * .475, Y(.645), z + r * 1.1), (s * L * .455, Y(.635), z + r * .35)], .12, m)
        
        with b.at(s * L * .155, 0, 0): b.loft([(Y(q), z - r * .98, r * k, r * k) for q, k in ((.400, .42), (.410, .50), (.465, .50), (.515, .30))], m, 24); b.loft([(Y(.398), z - r * .98, r * .40, r * .40), (Y(.402), z - r * .98, r * .40, r * .40)], "black", 24); b.box((0, Y(.47), z - r * .5), (.22, L * .06, r * .5), "cream")
        b.plate([(s * r * .2, Y(.89), z + r * .5), (s * L * .16, Y(.965), z + r * .72), (s * L * .16, Y(.985), z + r * .72), (s * r * .2, Y(.965), z + r * .5)], .16, "cream")
    b.plate([(0, Y(.80), z + r * .8), (0, Y(.93), z + r * 3.3), (0, Y(.985), z + r * 3.3), (0, Y(.955), z + r * .7)], .30, m); [b.quad([(x0 * r, Y(.034) + abs(x0) * .55, z + r * .22), (x1 * r, Y(.034) + abs(x1) * .55, z + r * .22), (x1 * r * .9, Y(.052) + abs(x1) * .5, z + r * .56), (x0 * r * .9, Y(.052) + abs(x0) * .5, z + r * .56)], "black") for x0, x1 in ((-.52, -.28), (-.25, -.01), (.01, .25), (.28, .52))]
    for x, u in ((0, .11), (-.09, .53), (.09, .53)): b.rod((x * L, Y(u), .5), (x * L, Y(u), z - r * .6), .14, "steel"); [b.wheel((x * L + d, Y(u), .48), .48, .30) for d in (-.32, .32)]
    b.ball((0, Y(.45), z + r * 1.02), .16, "blink:red:16:1.3", 10)
@prop("helicopter", "vehicle")
def f(b, m="amber"):
    """Hangs from its rotor head: the origin is the ground under it."""
    b.loft([(-2.6, 1.2, .1, .1), (-2.3, 1.3, .62, .55), (-1.4, 1.5, .95, .90), (0, 1.6, .98, 1.0), (1.2, 1.75, .70, .75), (2.2, 2.0, .30, .32), (5.6, 2.3, .13, .15)], m, 28); b.loft([(-2.52, 1.55, .3, .25), (-2.1, 1.75, .74, .56), (-1.3, 1.95, .86, .62)], "#16262C:.08", 24); b.plate([(0, 5.0, 2.3), (0, 5.7, 3.4), (0, 6.1, 3.4), (0, 5.7, 2.2)], .10, "deep"); b.rod((0, 0, 2.5), (0, 0, 3.0), .10, "steel")
    [(b.rod((s * .95, -1.9, .12), (s * .95, 1.3, .12), .05, "steel"), [b.rod((s * .95, y, .12), (s * .6, y, .85), .04, "steel") for y in (-1.1, .6)]) for s in (-1, 1)]; b.ball((0, 5.8, 3.45), .08, "blink:red:16:1", 10); [b.box((s * .97, -.1, 1.9), (.04, 1.0, .6), "#16262C:.08", .02) for s in (-1, 1)]
@prop("heli rotor", "vehicle")
def f(b, r=4.6): [b.box((0, 0, 0), (2 * r, .26, .03), "dark", .01)]; b.box((0, 0, 0), (.26, 2 * r, .03), "dark", .01); b.ball((0, 0, 0), .16, "steel", 12)
@prop("train", "vehicle")
def f(b, cars=4, m="teal", night=False):
    """Nose to -Y at the origin; doors to both sides."""
    q = 22.; g = "glow:#FFE2B0:%s" % (2.8 if night else .9)
    for i in range(cars):
        y0 = q * i; y1 = y0 + q - .5
        if i == 0: b.loft([(0, 1.7, 1.05, .75), (.5, 1.85, 1.28, 1.05), (1.6, 2.1, 1.42, 1.38), (3.2, 2.32, 1.46, 1.55), (y1, 2.32, 1.46, 1.55)], "white", 40, pow_=4.); b.loft([(.42, 2.25, .9, .52), (1.35, 2.62, 1.15, .66), (2.1, 2.9, 1.18, .70)], "#0E1A20:.08", 28, pow_=3.); [b.ball((s * .85, .38, 1.45), .13, "glow:#F4F7F2:12", 12) for s in (-1, 1)]; b.box((0, 1.7, .72), (2.2, 2.8, .5), "dark", .2)
        else: b.loft([(y0, 2.32, 1.46, 1.55), (y1, 2.32, 1.46, 1.55)], "white", 40, pow_=5.); b.box((0, y0 - .25, 2.2), (2.2, .6, 2.4), "black")
        a = y0 + (3.6 if i == 0 else .5)
        for s in (-1, 1): b.box((s * 1.455, (a + y1) / 2, 2.72), (.03, y1 - a - .3, .85), "black", .01); n = int((y1 - a) / 1.6); [b.box((s * 1.468, a + .9 + (y1 - a - .3) * j / n, 2.72), (.03, 1.25, .70), g, .01) for j in range(n)]; b.box((s * 1.458, (a + y1) / 2, 1.75), (.03, y1 - a, .22), m); [(b.box((s * 1.475, y, 2.0), (.03, 1.35, 2.25), m, .02), b.box((s * 1.49, y, 2.5), (.02, .9, .9), "black", .02)) for y in (a + 2.2, y1 - 2.2)]
        b.box((0, (y0 + y1) / 2, .55), (2.3, y1 - y0 - 1.5, .5), "dark", .05); [b.wheel((s * .72, y, .45), .45, .14, "iron", "steel") for s in (-1, 1) for y in (y0 + 3, y0 + 5.2, y1 - 5.2, y1 - 3)]; b.box((0, (y0 + y1) / 2, 3.95), (1.4, 5, .25), "grey", .08)
@prop("rails", "vehicle")
def f(b, L=160.): b.quad([(-1.9, 0, .01), (1.9, 0, .01), (1.9, L, .01), (-1.9, L, .01)], "gravel"); [b.box((0, y, .05), (2.5, .26, .12), "concrete") for y in np.arange(.4, L, .75)]; [b.box((s * .72, L / 2, .16), (.07, L, .14), "steel") for s in (-1, 1)]
@prop("container", "cargo")
def f(b, L=12.2):
    """Along Y; a different colour for every copy."""
    b.box((0, 0, 1.30), (2.40, L, 2.55), "boxes", .02); [b.box((s * 1.215, y, 1.30), (.03, .10, 2.25), "boxes") for s in (-1, 1) for y in np.arange(-L / 2 + .4, L / 2 - .2, .34)]; [b.box((x, s * (L / 2 + .02), 1.30), (.05, .04, 2.3), "steel") for s in (-1, 1) for x in (-.7, -.25, .25, .7)]; [b.box((x, y, z), (.18, .18, .14), "iron") for x in (-1.13, 1.13) for y in (-L / 2 + .09, L / 2 - .09) for z in (.07, 2.53)]
COL = ("teal", "coral", "sand", "deep", "cream", "rust", "sky")
@prop("container ship", "vehicle")
def f(b, L=170., seed=1):
    """Bow to -Y, waterline at z = 0."""
    B = L * .075; d = L * .055; r = np.random.default_rng(seed); prof = [(-.50, .03), (-.47, .32), (-.41, .72), (-.32, 1.), (.38, 1.), (.46, .94), (.5, .84)]
    for z0, z1, k0, k1, m in ((-2, d * .18, .86, .93, "rust"), (d * .18, d, .93, 1., "deep")): v = [(s * B * w * (k0 if z == z0 else k1), y * L - (0 if y > -.4 else (z + 2) * .35), z) for y, w in prof for z in (z0, z1) for s in (-1, 1)]; n = 4; b.add(v, [q for i in range(len(prof) - 1) for q in ((i * n, i * n + 2, i * n + 2 + n, i * n + n), (i * n + 1, i * n + 1 + n, i * n + 3 + n, i * n + 3))] + [(0, 1, 3, 2), ((len(prof) - 1) * n, (len(prof) - 1) * n + 2, (len(prof) - 1) * n + 3, (len(prof) - 1) * n + 1)], m)
    b.add([(s * B * w, y * L - (0 if y > -.4 else (d + 2) * .35), d - .05) for y, w in prof for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)], "grey"); cl, cw = 12.6, 2.5; nx = int(2 * B * .96 / cw)
    for i in range(int(L * .68 / cl)):
        for j in range(nx):
            h = int(r.integers(3, 6)); y = -L * .36 + cl * (i + .5)
            for q in range(h): b.box(((j - (nx - 1) / 2) * cw, y, d + 1.35 + 2.65 * q), (2.4, 12.0, 2.55), COL[r.integers(7)])
    y = L * .40; b.box((0, y, d + 8), (B * 1.7, 9, 16), "white", .2); [b.box((0, y - 4.52, d + 2.2 + 2.7 * q), (B * 1.5, .06, .9), "glow:#FFE2B0:1.4") for q in range(5)]; b.box((0, y - 1, d + 17), (B * 2.05, 6, 2.6), "white", .2); b.box((0, y - 4.03, d + 17.3), (B * 2.0, .06, 1.1), "black"); b.box((0, y + 8, d + 9), (6, 5, 12), "teal", .5); b.rod((0, y, d + 18), (0, y, d + 26), .3, "steel"); b.ball((0, y, d + 26), .5, "blink:red:14:2", 10)
@prop("boat", "vehicle")
def f(b, m="coral"):
    """A small working boat, bow to -Y."""
    prof = [(-5, .05), (-4, .62), (-2.4, .92), (2, 1), (4.4, .86)]; v = [(s * 1.7 * w * k, y * (1 if k == 1 else .93), z) for y, w in prof for z, k in ((-.5, .6), (1.25 + .10 * max(0, -y - 1), 1.)) for s in (-1, 1)]; b.add(v, [q for i in range(4) for q in ((i * 4, i * 4 + 2, i * 4 + 6, i * 4 + 4), (i * 4 + 1, i * 4 + 5, i * 4 + 7, i * 4 + 3))] + [(16, 18, 19, 17), (0, 1, 3, 2)], m); b.add([(s * 1.62 * w, y * .98, 1.05) for y, w in prof for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(4)], "decking")
    b.box((0, .8, 2.1), (1.9, 2.4, 2.1), "white", .1); b.box((0, -.42, 2.5), (1.7, .06, .7), "#16262C:.08"); [b.box((s * .96, .8, 2.5), (.04, 1.8, .6), "#16262C:.08") for s in (-1, 1)]; b.rod((0, 1.2, 3.1), (0, 1.2, 5.2), .05, "steel"); b.ball((0, 1.2, 5.2), .09, "blink:amber:14:1.4", 10); [b.wheel((s * 1.72, y, .7), .32, .18) for s in (-1, 1) for y in (-1.6, 0, 1.6)]
@prop("sailboat", "vehicle")
def f(b): b.loft([(-3.6, .5, .05, .05), (-2.5, .35, .7, .45), (0, .3, 1.1, .55), (2.8, .35, .85, .5), (3.1, .4, .7, .42)], "white", 20); b.rod((0, -.4, .6), (0, -.4, 9.5), .06, "steel"); b.add([(0, -.3, 1.3), (.35, 1.4, 1.35), (0, 3.0, 1.4), (.4, .9, 5), (0, -.35, 9.3)], [(0, 1, 3, 4), (1, 2, 3), (2, 4, 3)], "cream", True); b.add([(0, -3.5, .8), (.35, -1.7, 1.1), (0, -.5, 1.2), (0, -.45, 8.0)], [(0, 1, 3), (1, 2, 3)], "coral", True)
@prop("port crane", "work")
def f(b, h=32., reach=34.):
    """The boom points to +Y; legs stand on the quay."""
    [b.box((x, y, h / 2), (1.0, 1.2, h), "teal", .05) for x in (-7, 7) for y in (0, 13)]; [(b.box((0, y, h * q), (14, .9, 1.1), "teal", .05)) for y in (0, 13) for q in (.35, 1.)]; [(b.box((x, 6.5, h * .35), (.8, 13, 1.0), "teal", .05), b.rod((x, 0, h * .35), (x, 13, h), .30, "teal")) for x in (-7, 7)]
    [b.box((x, 13 + reach / 2 - 10, h + 1.2), (.7, reach + 24, 1.3), "cream", .05) for x in (-2, 2)]; [b.box((0, y, h + 1.2), (4, .3, .5), "cream") for y in np.arange(-6, 13 + reach, 4)]; [b.rod((x, 13, h), (0, 11, h + 13), .28, "teal") for x in (-7, 7)]; [b.rod((s * 2, y, h + 1.8), (0, 11, h + 13), .10, "steel") for s in (-1, 1) for y in (13 + reach * .5, 13 + reach * .95, -6)]; b.box((0, -4, h + 3), (5, 6, 3.4), "white", .1); b.ball((0, 11, h + 13.4), .4, "blink:red:16:1.8", 10); [b.box((x, 13.7, h - .4), (.7, .2, .4), "glow:#FFE2B0:14") for x in (-5, 0, 5)]
@prop("crane trolley", "work")
def f(b, drop=14.):
    """Hangs below z = 0: ropes, spreader and one container."""
    b.box((0, 0, 0), (4.6, 3, .8), "amber", .05); [b.rod((x, y, 0), (x, y, -drop), .05, "black", seg=6) for x in (-1, 1) for y in (-1.6, 1.6)]; b.box((0, 0, -drop), (2.4, 9, .4), "amber", .05); b.box((0, 0, -drop - 1.6), (2.42, 12.2, 2.6), "coral", .02); [b.box((s * 1.225, y, -drop - 1.6), (.03, .10, 2.3), "rust") for s in (-1, 1) for y in np.arange(-5.8, 5.9, .4)]
@prop("forklift", "vehicle")
def f(b, m="amber"):
    b.box((0, .4, .55), (1.1, 1.7, .6), m, .08); b.box((0, .95, .95), (1.05, .7, .5), "dark", .08); [b.wheel((s * .5, y, r), r, .2) for s in (-1, 1) for y, r in ((-.5, .30), (.95, .24))]; [b.rod((x, y, .8), (x, y * .8 + .05, 2.05), .03, "black") for x in (-.48, .48) for y in (-.35, 1.0)]; b.box((0, .3, 2.07), (1.1, 1.3, .05), "black", .02); b.box((0, .45, .95), (.46, .44, .12), "deep", .03); [b.box((x, -.72, 1.1), (.09, .12, 2.1), "iron") for x in (-.32, .32)]; [b.box((x, -1.35, .10), (.13, 1.15, .05), "steel") for x in (-.26, .26)]; b.box((0, -.80, .45), (.85, .05, .6), "iron"); b.ball((.45, .9, 2.16), .06, "blink:amber:16:.8", 10); b.rod((0, -.12, .8), (0, .02, 1.2), .02, "black")
@prop("pallet load", "cargo")
def f(b, h=3, m="card", seed=0): b.box((0, 0, .07), (1.2, .85, .14), "palewood", .01); r = np.random.default_rng(seed); [b.box((-.4 + .4 * i, -.21 + .42 * j, .32 + .36 * q), (.385, .405, .35), m, .006) for q in range(h) for i in range(3) for j in range(2)]
@prop("tower crane", "work")
def f(b, h=42.): lattice(b, 1.8, h, 22, .09, "amber"); b.box((0, 0, h + .5), (2.4, 2.4, 1.), "iron", .1)
@prop("crane jib", "work")
def f(b, reach=30.):
    """Turns about its origin; the arm points to -Y."""
    b.rod((0, 0, 0), (0, 0, 6), .14, "amber"); b.box((1.4, -.6, .6), (1.4, 1.8, 1.8), "white", .1); b.box((1.4, -1.52, .8), (1.2, .05, .9), "#16262C:.08"); n = 20
    for i in range(n): y0, y1 = -reach * i / n, -reach * (i + 1) / n; [b.rod((x, y0, z), (x, y1, z), .07, "amber", seg=6) for x, z in ((-.7, .2), (.7, .2), (0, 1.5))]; [b.rod((x, y0, .2), (0, (y0 + y1) / 2, 1.5), .04, "amber", seg=5) for x in (-.7, .7)]; [b.rod((x, y1, .2), (0, (y0 + y1) / 2, 1.5), .04, "amber", seg=5) for x in (-.7, .7)]
    b.box((0, 5, .3), (1.6, 10, .3), "amber"); b.box((0, 9, -.6), (2, 2.2, 2.2), "concrete", .05); [b.rod((0, 0, 6), (0, y, 1.4), .04, "steel", seg=6) for y in (-reach * .55, -reach * .9, 9)]; b.ball((0, 0, 6.1), .25, "blink:red:16:1.6", 10); y = -reach * .72; [b.rod((x, y, .1), (x * .3, y, -14), .03, "black", seg=6) for x in (-.4, .4)]; b.box((0, y, -14.2), (.4, .4, .6), "iron", .05); [b.box((dx, y, -15.3 - .25 * i), (.5, 5, .22), "steel") for i in range(2) for dx in (-.3, .3)]; [b.rod((0, y, -14.4), (0, y + d, -15.2), .025, "black", seg=6) for d in (-1.8, 1.8)]
@prop("excavator", "vehicle")
def f(b, m="amber"):
    """Body and tracks; the arm is the prop "excavator arm" at (0, -.9, 1.5)."""
    for s in (-1, 1): b.tube([(s * 1.05, -1.7, .45), (s * 1.05, 1.7, .45)], .45, "rubber", 16, 1.); b.box((s * 1.05, 0, .45), (.62, 3.3, .88), "rubber", .3); [b.wheel((s * 1.37, y, .42), .30, .06, "iron", "steel") for y in (-1.3, -.45, .45, 1.3)]
    b.lathe([(.9, .8), (.9, 1.1)], "iron", 24); b.box((0, .5, 1.75), (2.3, 2.9, 1.2), m, .15); b.box((0, 1.75, 1.8), (2.3, .5, 1.3), "dark", .15); b.box((-.68, -.6, 2.35), (.95, 1.35, 1.7), "black", .08); b.box((-.68, -1.29, 2.5), (.8, .04, 1.2), "#5F8A98:.08"); b.box((-1.17, -.55, 2.55), (.04, 1.0, 1.0), "#5F8A98:.08"); b.ball((-.6, .1, 3.25), .08, "blink:amber:16:.9", 10)
@prop("excavator arm", "vehicle")
def f(b, m="amber"): b.tube([(0, 0, 0), (0, -1.4, 1.9), (0, -3.0, 1.9)], [.24, .26, .18], m, 12); b.tube([(0, -2.8, 2.05), (0, -4.0, -.1)], [.20, .13], m, 12); b.rod((0, -.4, .9), (0, -1.6, 2.2), .07, "chrome"); b.rod((0, -1.8, 2.3), (0, -2.9, 2.35), .07, "chrome"); b.plate([(0, -4.1, .1), (0, -4.7, -.5), (0, -4.3, -1.1), (0, -3.6, -1.0), (0, -3.7, -.2)], .9, "iron"); [b.box((x, -4.75, -.55), (.10, .22, .10), "steel") for x in (-.36, -.12, .12, .36)]
@prop("concrete mixer", "vehicle")
def f(b, night=False): PROPS["truck"]["make"](b, "grey", "teal", night)
@prop("mixer drum", "work")
def f(b):
    """A small mixer's drum; turns about its own Z axis."""
    b.lathe([(.10, -.42), (.36, -.30), (.42, .05), (.28, .42), (.30, .45), (.26, .45), (.38, .05)], "orange", 24); [b.box((.40 * math.cos(a), .40 * math.sin(a), -.05), (.04, .04, .5), "rust") for a in np.arange(6) * 1.047]
@prop("mixer frame", "work")
def f(b): [b.rod((x, y, 0), (x * .7, 0, .85), .03, "iron") for x in (-.5, .5) for y in (-.4, .4)]; [b.wheel((s * .5, .42, .16), .16, .07) for s in (-1, 1)]; b.box((.55, 0, .85), (.28, .4, .45), "deep", .04)
@prop("scaffold", "work")
def f(b, w=9., h=6., d=1.1):
    n = int(w / 2.25); [b.rod((x, y, 0), (x, y, h + 1), .028, "steel", seg=8) for x in np.linspace(-w / 2, w / 2, n + 1) for y in (-d / 2, d / 2)]
    for z in np.arange(2., h + .1, 2.): b.box((0, 0, z), (w, d, .05), "wood"); [b.rod((-w / 2, -d / 2, z + q), (w / 2, -d / 2, z + q), .022, "amber", seg=8) for q in (.5, 1.)]
    [b.rod((-w / 2 + w / n * i, -d / 2, 2 * j), (-w / 2 + w / n * (i + 1), -d / 2, 2 * j + 2), .018, "steel", seg=6) for i in range(n) for j in range(int(h / 2)) if (i + j) % 2]
@prop("bricks", "work")
def f(b, nx=4, ny=3, nz=6): b.box((0, 0, .06), (1.1, .8, .12), "palewood"); [b.box((-.39 + .26 * i + (.03 if q % 2 else 0), -.24 + .24 * j, .165 + .08 * q), (.24, .22, .07), "rust" if (i + j + q) % 3 else "coral", .005) for i in range(nx) for j in range(ny) for q in range(nz)]
@prop("pipes stack", "work")
def f(b, L=4., m="steel"): [b.rod((-.6 + .3 * i + .15 * q, -L / 2, .15 + .26 * q), (-.6 + .3 * i + .15 * q, L / 2, .15 + .26 * q), .145, m, seg=16) for q in range(3) for i in range(5 - q)]
@prop("wheelbarrow", "work")
def f(b): b.add([(-.32, -.5, .72), (.32, -.5, .72), (.32, .45, .72), (-.32, .45, .72), (-.2, -.25, .38), (.2, -.25, .38), (.2, .3, .38), (-.2, .3, .38)], [(4, 7, 6, 5), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "teal"); b.box((0, 0, .66), (.52, .8, .05), "sand", .02); b.wheel((0, -.62, .2), .2, .09); [(b.rod((s * .16, -.62, .2), (s * .28, 1.0, .78), .02, "steel"), b.rod((s * .22, .3, .42), (s * .22, .38, 0), .018, "steel")) for s in (-1, 1)]
@prop("seat bank", "furniture")
def f(b, n=4, m="deep"): b.box((0, 0, .34), (n * .58, .08, .06), "steel"); [b.rod((x, 0, 0), (x, 0, .34), .03, "steel") for x in (-n * .24, n * .24)]; [b.box((x, 0, .02), (.06, .55, .04), "steel") for x in (-n * .24, n * .24)]; [(b.box(((i - (n - 1) / 2) * .58, -.02, .42), (.52, .48, .06), m, .025), b.box(((i - (n - 1) / 2) * .58, .25, .72), (.52, .06, .52), m, .025)) for i in range(n)]; [b.box(((i - n / 2) * .58, 0, .60), (.04, .36, .03), "steel", .01) for i in range(n + 1)]
@prop("check-in desk", "furniture")
def f(b, m="teal"): b.box((0, 0, .55), (1.7, .6, 1.1), "cream", .03); b.box((0, -.02, 1.12), (1.8, .72, .05), "dark", .01); b.box((0, -.31, .55), (1.5, .02, .5), m); b.box((1.25, -.1, .16), (.72, 1.2, .32), "steel", .02); b.box((1.25, -.1, .33), (.6, 1.16, .02), "rubber")
@prop("baggage cart", "vehicle")
def f(b, n=2): b.box((0, 0, .6), (1.3, 2.0, .6), "white", .1); b.box((0, .3, 1.25), (1.2, .8, .7), "#16262C:.08", .1); [b.wheel((s * .6, y, .25), .25, .18) for s in (-1, 1) for y in (-.65, .65)]; [(b.box((0, 2.9 + 3 * i, .45), (1.5, 2.5, .1), "steel"), b.box((0, 2.9 + 3 * i, 1.85), (1.5, 2.5, .06), "teal"), [b.wheel((s * .65, 2.9 + 3 * i + d, .2), .2, .12) for s in (-1, 1) for d in (-.9, .9)], [b.rod((s * .7, 2.9 + 3 * i + d, .5), (s * .7, 2.9 + 3 * i + d, 1.85), .03, "steel") for s in (-1, 1) for d in (-1.2, 1.2)], [b.box((x, 2.9 + 3 * i + y, z), (.55, .7, .4), ("coral", "deep", "amber", "sky")[(i + int(y * 3) + int(z * 2)) % 4], .05) for x in (-.35, .35) for y in (-.7, .1, .85) for z in (.72, 1.15)]) for i in range(n)]
@prop("road sign", "street")
def f(b, w=16., h=6.5):
    """A gantry over the road; arrows only, no words."""
    [b.rod((s * w / 2, 0, 0), (s * w / 2, 0, h), .16, "steel") for s in (-1, 1)]; [b.box((0, 0, h - q), (w, .25, .2), "steel") for q in (0, 1.2)]
    for x, m in ((-w * .27, "deep"), (w * .06, "deep"), (w * .34, "blue")): b.box((x, -.25, h - .5), (w * .27, .10, 2.3), m, .05); b.box((x, -.31, h - 1.05), (.16, .02, .8), "white"); b.plate([(x - .38, -.31, h - .75), (x + .38, -.31, h - .75), (x, -.31, h - .2)], .02, "white"); b.box((x + w * .06, -.31, h + .25), (w * .10, .02, .22), "white", .01)
@prop("guard rail", "street")
def f(b, L=120.): b.box((0, L / 2, .62), (.06, L, .30), "steel", .02); b.box((-.04, L / 2, .62), (.05, L, .08), "iron"); [b.box((.08, y, .38), (.10, .12, .76), "iron") for y in np.arange(.5, L, 2.)]
@prop("warning triangle", "street")
def f(b): [b.rod(p, q, .022, "red") for p, q in (((-.25, 0, .04), (.25, 0, .04)), ((.25, 0, .04), (0, .08, .46)), ((0, .08, .46), (-.25, 0, .04)))]; b.box((0, .04, .02), (.5, .22, .02), "black")
