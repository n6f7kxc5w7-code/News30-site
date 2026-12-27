"""The locker room after the match: worn oak cubicles, damp floor, tired light."""
import math, bpy, numpy as np
from mathutils import Vector
import mat as M, film, folk
from bl import add
from build import *
def cloth_mat(col, kind="linen", size=1.): return M.surf(kind, tint=col, size=size, dirt=.25, space="object")
def hanging(name, mat, p, w, h, yaw=0., seed=0, sleeves=False, thick=.05, stripes=None):
    """Cloth on a hook: gathers at the top, falls in folds."""
    r = np.random.default_rng(seed); nx, nz = 60, 50; ph = r.uniform(0, 6.3, 4); f = r.uniform(3, 6, 2); parts = [(0, w, h, 0)] + ([(-w * .47, w * .32, h * .44, -.22), (w * .47, w * .32, h * .44, .22)] if sleeves else [])
    for k, (x0, ww, hh, lean) in enumerate(parts):
        V = []
        for j in range(nz + 1):
            v = j / nz
            for i in range(nx + 1):
                u = i / nx * 2 - 1; g = (.90 if sleeves or k else .16) + (.10 if sleeves or k else .84) * min(1, v * 2.2) ** .8; fold = thick * (.35 + .65 * v) * (math.sin(f[0] * math.pi * u + ph[0] + .6 * v) * .6 + .4 * math.sin(f[1] * 1.9 * u + ph[1] - .8 * v) + .22 * math.sin(17 * u + ph[2] + 2 * v)); V.append((x0 + ww / 2 * u * g + lean * v * hh * .35, fold - .02 + (.014 if k else 0), -v * hh - ((.085 * abs(u) ** 1.3 + .055 * math.exp(-(u / .24) ** 2) * (1 - v) ** 6) * (w / .5) if sleeves and not k else (.060 + .030 * u * (1 if k == 2 else -1)) * (w / .5) if k else 0) - .012 * math.sin(5 * u + ph[3]) * v))
        F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(mat)
        if stripes: me.materials.append(stripes); me.polygons.foreach_set("material_index", [1 if (k and .62 < (j + .5) / nz < .9) or (not k and False) else 0 for j in range(nz) for i in range(nx)])
        o = link(bpy.data.objects.new(name, me)); o.location = p; o.rotation_euler = (0, 0, math.radians(yaw)); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = .003
def folded(b, m, p, w=.30, d=.22, n=4, seed=0):
    r = np.random.default_rng(seed); z = p[2]
    for i in range(n): h = r.uniform(.022, .034); b.box(m[i % len(m)], (p[0] + r.normal(0, .008), p[1] + r.normal(0, .006), z + h / 2), (w * r.uniform(.94, 1), d * r.uniform(.94, 1), h), (0, 0, r.normal(0, 3)), h * .45); z += h
def bottle(b, m, p, lie=None, k=1.):
    q = b.at; b.place(p, (90, 0, lie) if lie is not None else (0, 0, 0)); z = -.0 if lie is None else 0
    b.cyl(m, (0, .035 * k if lie is not None else 0, z), .035 * k, .16 * k, seg=28); b.cyl(m, (0, .035 * k if lie is not None else 0, .16 * k), .035 * k, .02 * k, .018 * k, seg=28); b.cyl("black", (0, .035 * k if lie is not None else 0, .18 * k), .018 * k, .025 * k, seg=20); b.at = q
def helmet(p, rot, col, stripe, worn=False):
    """A plain shell with a cage: no badge, no maker."""
    sh = M.paint(col, .16, .25, .3, 0, 0, .8, "object"); st = M.paint(stripe, .2, .2, .2, 0, 0, .6, "object"); V, F, Mi = [], [], []; nu, nv = 48, 28
    for j in range(nv + 1):
        th = math.pi * .70 * j / nv
        for i in range(nu): a = 2 * math.pi * i / nu; V.append((.125 * math.sin(th) * math.cos(a), .150 * math.sin(th) * math.sin(a) + .012, .135 * math.cos(th)))
    for j in range(nv):
        for i in range(nu):
            a = 2 * math.pi * (i + .5) / nu; th = math.pi * .70 * (j + .5) / nv
            if abs(((a + math.pi / 2 + math.pi) % (2 * math.pi)) - math.pi) < 1.02 and th > 1.22: continue
            F.append((j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i)); Mi.append(1 if abs(math.sin(th) * math.cos(a)) < .13 else 0)
    me = bpy.data.meshes.new("helmet"); me.from_pydata(V, [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(sh); me.materials.append(st); me.polygons.foreach_set("material_index", Mi); o = link(bpy.data.objects.new("helmet", me)); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = .012; o.modifiers.new("v", "SUBSURF").render_levels = 1; b = Build("cage", dict(w=M.paint("#c9c6bb", .35, .3, .5), pad=M.paint("#15191a", .7, .3, 0, rust=0)))
    for z, y in ((-.02, -.165), (-.055, -.178), (-.088, -.170)): b.pipe("w", [(x, y + .9 * abs(x) ** 1.6 * 2.2, z) for x in np.linspace(-.118, .118, 15)], .0042, 8)
    for x in (-.035, .035): b.pipe("w", [(x, -.158, -.012), (x, -.172, -.055), (x, -.163, -.092)], .0042, 8)
    worn or b.ball("pad", (0, .012, -.02), .108, .75, 24); q = b.done()
    for e in q: e.parent = o
    o.location = p; o.rotation_euler = [math.radians(a) for a in rot]; return o
class Locker:
    def __init__(s, n, fps=24, seed=2):
        r = np.random.default_rng(seed); m = dict(oak=M.surf("oak", dirt=.45, wear=.35, low=.35), dark=M.surf("oak", tint="#4a3626", dirt=.5, wear=.3), steel=M.surf("brushed", tint="#8b9496", dirt=.4, wear=.3), wall=M.surf("plaster", tint="#2a5058", dirt=.5, low=.9), white=M.surf("plaster", tint="#a9a493", dirt=.55, low=.5), brick=M.surf("brick", tint="#7d8380", dirt=.5), conc=M.surf("concrete", tint="#6d7270", dirt=.5), rubber=M.surf("terrazzo", tint="#43504f", dirt=.7, wet=.62, size=1.3), black=M.paint("#101516", .55, .4, .3), teal=M.paint("#1d5a63", .4, .4, .5), amber=M.paint("#c98a2c", .45, .4, .4), red=M.paint("#a84a36", .5, .4, .4), clear=M.paint("#8fb3b5", .12, .1, 0, 0, 0, .6), cup=M.paint("#cfcabd", .6, .3, 0, 0, 0), towel=cloth_mat("#b9b3a3", "wool", 2.), towel2=cloth_mat("#2f6d76", "wool", 2.), bag=cloth_mat("#1c2a2d", "linen", 2.), leather=M.surf("leather", tint="#2b3436", size=2., dirt=.4, space="object"), tube=M.glow((1, .92, .78), 14., "tube"), exit=M.glow((.30, .85, .75), 3., "exit"), pipe=M.paint("#5d6a68", .45, .6, .6, .3))
        s.b = b = Build("locker", m); Y = 1.25          # the cubicles stand here
        me = bpy.data.meshes.new("floor"); me.from_pydata([(-9, -7, 0), (9, -7, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m["rubber"]); link(bpy.data.objects.new("floor", me))
        b.box("white", (0, Y + .72, 1.6), (12, .12, 3.2), bevel=.01); b.box("brick", (-4.6, -1, 1.6), (.2, 9, 3.2), bevel=.01); b.box("conc", (0, 0, 3.22), (13, 13, .2), bevel=.01)
        W = .92
        for i in range(-5, 4):
            x = i * W + .46; b.box("oak", (x - W / 2, Y + .33, 1.05), (.035, .62, 2.10), bevel=.005); b.box("dark", (x, Y + .635, 1.05), (W, .02, 2.10), bevel=0); b.box("oak", (x, Y + .30, 2.10), (W, .68, .04), bevel=.006); b.box("oak", (x, Y + .34, 1.72), (W - .04, .58, .028), bevel=.005); b.box("oak", (x, Y + .30, .46), (W - .04, .64, .045), bevel=.008); b.box("dark", (x, Y + .10, .23), (W - .04, .03, .42), bevel=.004); b.box("steel", (x, Y - .035, 2.10), (.26, .006, .07), bevel=.002); [b.pipe("steel", [(x + k, Y + .62, 1.62), (x + k, Y + .54, 1.60), (x + k, Y + .53, 1.65)], .006, 8) for k in (-.28, 0, .28)]; b.box("tube", (x, Y + .10, 1.695), (.55, .02, .012), bevel=0) if i % 2 == 0 else None
            k = (i * 7 + 3) % 5
            if i != 0: hanging("shirt", cloth_mat("#2c7f8a" if i % 3 else "#c9c2b0"), (x + r.uniform(-.1, .1), Y + .47, 1.60), .46, .66, r.uniform(-12, 12), i + 20, True, .035, cloth_mat("#d8d2c4"))
            if k in (0, 3): folded(b, ["towel", "towel2", "towel"], (x - .18, Y + .36, 1.735), seed=i + 9)
            if k in (1, 3): helmet((x + .2, Y + .33, 1.735 + .115), (8, 0, r.uniform(-40, 40)), "#24717c", "#e4ddcd")
            if k == 2: b.box("bag", (x, Y + .33, .62), (.62, .34, .28), (0, 0, r.uniform(-6, 6)), .10); b.pipe("black", [(x - .14, Y + .20, .74), (x - .12, Y + .16, .86), (x + .12, Y + .16, .86), (x + .14, Y + .20, .74)], .012)
            if k in (0, 4): [bottle(b, q, (x + .24 + j * .09, Y + .30 + .03 * j, 1.735)) for j, q in enumerate(("amber", "clear"))]
            if k in (1, 4): s.shoes(b, (x + r.uniform(-.1, .1), Y + .25, .485), r.uniform(-20, 20))
        # The bench he sits on, and a second one near the camera.
        s.bench(0, .40, 2.9); s.bench(1.55, -2.35, 2.2, 82)
        # Ceiling: ducts, pipes, tubes that hum.
        b.pipe("steel", [(-4.4, .2, 2.86), (6, .2, 2.86)], .15, 24); [b.pipe("steel", [(x, .2, 2.70), (x, .04, 2.86), (x, .2, 3.02), (x, .36, 2.86), (x, .2, 2.70)], .012, 6) for x in np.arange(-4, 6, 1.4)]; [b.pipe("pipe", [(-4.4, y, 3.04), (6, y, 3.04)], .028, 10) for y in (-.35, -.46, .75)]; [b.pipe("pipe", [(x, -5, 2.98), (x, 1.8, 2.98)], .02, 8) for x in (-2.3, 2.6)]
        for x, y in ((-2.4, -.9), (0, -.9), (2.4, -.9), (0, -3.2), (2.4, -3.2)): b.box("steel", (x, y, 2.95), (1.35, .22, .07), bevel=.01); b.box("tube", (x, y, 2.905), (1.22, .045, .03), bevel=.005); b.box("tube", (x, y + .06, 2.905), (1.22, .03, .02), bevel=.004); [b.pipe("steel", [(x + k, y, 2.98), (x + k, y, 3.12)], .006, 6) for k in (-.5, .5)]
        # Above the cubicles: a painted band with the team's line, a clock, bags and boxes on top, tubes under the ceiling.
        from build import text
        b.box("teal", (0, Y + .655, 2.66), (11.8, .012, .40), bevel=.002); [b.box("amber", (0, Y + .653, z), (11.8, .014, .022), bevel=.002) for z in (2.44, 2.88)]; pt = M.paint("#d9d2c0", .6, .7, .8, rust=0, space="object")
        for x in (-3.9, .32, 4.4): t = text("LEAVE IT ALL OUT THERE", pt, (x, Y + .645, 2.655), .25, (90, 0, 0), .001, space=1.1); t.data.offset = .010
        for x in (-1.62, 2.55):
            b.cyl("black", (x, Y + .62, 2.66), .185, .05, rot=(90, 0, 0), seg=48); b.cyl("cup", (x, Y + .572, 2.66), .165, .008, rot=(90, 0, 0), seg=48)
            for k in range(12): a_ = math.radians(30 * k); b.box("black", (x + .14 * math.sin(a_), Y + .560, 2.66 + .14 * math.cos(a_)), (.008 if k % 3 else .014, .004, .026), (0, 30 * k, 0), 0)
            for l, a_, w_ in ((.085, 292, .013), (.125, 48, .009)): a_ = math.radians(a_); b.box("black", (x + l / 2 * math.sin(a_), Y + .558, 2.66 + l / 2 * math.cos(a_)), (w_, .004, l), (0, math.degrees(a_), 0), 0)
        for x, w_, h_, k_ in ((-2.7, .62, .26, "bag"), (-.72, .46, .24, "dark"), (.98, .66, .27, "bag"), (1.62, .38, .20, "towel"), (3.2, .60, .26, "bag")): b.box(k_, (x, Y + .28, 2.12 + h_ / 2), (w_, .34, h_), (0, 0, r.uniform(-7, 7)), .09 if k_ == "bag" else .012 if k_ == "dark" else .05)
        for x in (-2.5, -.35, 1.9): b.box("steel", (x, .72, 3.02), (1.35, .20, .07), bevel=.01); b.box("tube", (x, .72, 2.975), (1.22, .045, .03), bevel=.005); [b.pipe("steel", [(x + k, .72, 3.05), (x + k, .72, 3.12)], .006, 6) for k in (-.5, .5)]
        # The far side: a wall with a door to the tunnel, a tactics board, a trolley.
        b.box("wall", (4.35, 2.4, 1.6), (.16, 2.3, 3.2)); b.box("wall", (4.35, -3.4, 1.6), (.16, 5.0, 3.2)); b.box("wall", (4.35, .1, 2.75), (.16, 2.4, .9)); b.box("steel", (4.30, 1.22, 1.15), (.22, .07, 2.3)); b.box("steel", (4.30, -.90, 1.15), (.22, .07, 2.3)); b.box("steel", (4.30, .16, 2.31), (.22, 2.19, .07)); b.box("exit", (4.22, .16, 2.55), (.03, .42, .16), bevel=.01)
        b.box("conc", (8, .1, 1.5), (.2, 6, 3)); b.box("wall", (6.3, 1.7, 1.5), (4, .2, 3)); b.box("wall", (6.3, -1.5, 1.5), (4, .2, 3)); [b.box("tube", (x, .1, 2.8), (.10, 1.1, .04), bevel=0) for x in (5.4, 7.0)]; b.pipe("amber", [(4.4, 1.56, .95), (7.9, 1.56, .95)], .025)
        b.place((4.25, -2.2, 1.55), (0, 0, -90)); b.box("steel", (0, 0, 0), (1.7, .03, 1.05), bevel=.01); b.box("cup", (0, -.02, 0), (1.62, .01, .97), bevel=0); g = "teal"
        for x, z in ((-.5, .2), (-.3, -.1), (-.05, .28), (.2, .05)): b.pipe("red", [(x - .04, -.03, z - .04), (x + .04, -.03, z + .04)], .006, 6); b.pipe("red", [(x + .04, -.03, z - .04), (x - .04, -.03, z + .04)], .006, 6)
        for x, z in ((-.42, -.25), (.05, -.22), (.42, .25), (.55, -.1)): b.pipe(g, [(x + .045 * math.cos(a), -.03, z + .045 * math.sin(a)) for a in np.linspace(0, 6.3, 17)], .006, 6)
        b.pipe("black", [(-.42 + .1 * t, -.03, -.2 + .30 * math.sin(t * .8)) for t in np.linspace(0, 6, 20)], .005, 6); b.place()
        b.place((3.35, -1.55, 0), (0, 0, 20)); [b.pipe("steel", [(x, y, .12), (x, y, .85)], .016) for x in (-.4, .4) for y in (-.28, .28)]; b.pipe("steel", [(-.4, -.28, .85), (.4, -.28, .85), (.4, .28, .85), (-.4, .28, .85), (-.4, -.28, .85)], .016); b.box("bag", (0, 0, .50), (.76, .52, .62), bevel=.07); [b.cyl("black", (x, y - .02, .06), .055, .04, rot=(90, 0, 0), seg=20) for x in (-.4, .4) for y in (-.28, .28)]
        for i in range(9): b.box(("towel", "towel2")[i % 3 == 0], (r.uniform(-.25, .25), r.uniform(-.15, .15), .84 + .035 * (i % 4)), (r.uniform(.2, .4), r.uniform(.15, .3), .07), (r.uniform(-25, 25), r.uniform(-25, 25), r.uniform(0, 180)), .033)
        b.place()
        # Things people leave: tape, cups, bottles, a towel, an ice box, crutches, a ball.
        for i in range(26): x, y = r.uniform(-2.6, 3.2), r.uniform(-2.4, .9); b.box(("cup", "towel", "amber")[i % 5 // 2], (x, y, .004), (r.uniform(.02, .09), r.uniform(.012, .025), .003), (r.uniform(-8, 8), r.uniform(-10, 10), r.uniform(0, 180)), .001)
        for x, y, l in ((.95, -.35, 40), (-1.5, -.6, None), (1.9, .05, None), (-.9, .1, 200), (2.3, -1.0, 110)): bottle(b, "clear" if l else "amber", (x, y, 0), l)
        for x, y in ((-1.15, -.95), (1.35, -.75), (.55, -1.5)): b.place((x, y, .032), (90, 0, r.uniform(0, 360))); b.cyl("cup", (0, 0, 0), .032, .085, .026, seg=24); b.place()
        b.box("red", (-.78, .02, .17), (.44, .30, .30), (0, 0, 8), .03); b.box("cup", (-.78, .02, .345), (.46, .32, .05), (0, 0, 8), .015); b.pipe("cup", [(-.96, -.10, .30), (-.80, -.16, .40), (-.62, -.06, .31)], .010)
        for k, (x, a) in enumerate(((.92, 9), (1.05, 13))):
            b.place((x, .58, 0), (-14, a * .4, 0)); [b.pipe("steel", [(q, 0, 1.18), (q * .9, 0, .62), (0, 0, .22)], .011) for q in (-.075, .075)]; b.pipe("steel", [(0, 0, .30), (0, 0, .03)], .012); b.cyl("black", (0, 0, 0), .022, .05); b.pipe("black", [(-.085, 0, 1.19), (0, 0, 1.225), (.085, 0, 1.19)], .024, 14); b.pipe("black", [(-.068, 0, .80), (.068, 0, .80)], .017, 14); b.place()
        s.tape(b, (.42, .33, .475)); s.tape(b, (.50, .40, .475), 0); folded(b, ["towel"], (.72, .42, .475), n=2, seed=4); b.done(); helmet((-.50, .42, .475 + .115), (6, 0, 28), "#24717c", "#e4ddcd"); hanging("towel", m["towel"], (1.62, -2.3, .50), .34, .30, 82, 8, thick=.02)
        s.light(n, fps)
    def shoes(s, b, p, yaw):
        for k in (-.06, .06): b.place(p, (0, 0, yaw)); b.box("black", (k, 0, .035), (.085, .25, .055), (0, 0, k * 60), .026); b.box("cup", (k, 0, .008), (.088, .26, .014), (0, 0, k * 60), .005); b.ball("black", (k, .06, .065), .045, .9, 18); b.place()
    def tape(s, b, p, lie=1): [b.pipe("cup", [(p[0] + q * math.cos(a), p[1] + q * math.sin(a), p[2] + .012 + .024 * k) for a in np.linspace(0, 6.3, 28)], .013, 10) for q in (.034, .026) for k in range(2)]
    def bench(s, x, y, L, yaw=0):
        b = s.b; b.place((x, y, 0), (0, 0, yaw)); [b.box("oak", (0, k, .45), (L, .088, .038), bevel=.010) for k in (-.145, -.048, .049, .146)]
        for q in np.linspace(-L / 2 + .25, L / 2 - .25, 3): b.box("steel", (q, 0, .415), (.05, .36, .025), bevel=.004); [b.beam("steel", (q, k * .15, .41), (q, k * .20, .015), .035) for k in (-1, 1)]; b.box("steel", (q, 0, .012), (.06, .50, .018), bevel=.004); [b.cyl("steel", (q, k, .468), .008, .003, seg=10) for k in (-.145, -.048, .049, .146)]
        b.place()
    def light(s, n, fps):
        w = bpy.context.scene.world; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); add(nt, "ShaderNodeOutputWorld", {0: add(nt, "ShaderNodeBackground", {0: (.030, .048, .054, 1), 1: .7}).outputs[0]})
        def a(p, to, e, sx, sy, col, blink=None):
            L = bpy.data.lights.new("a", "AREA"); L.shape = "RECTANGLE"; L.size, L.size_y, L.energy, L.color = sx, sy, e, col; o = link(bpy.data.objects.new("a", L)); o.location = p; o.rotation_euler = (Vector(to) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False
            for f, v in (blink or {}).items(): L.energy = v * e; L.keyframe_insert("energy", frame=f)
        for x, y, e in ((-2.4, -.9, 30), (0, -.9, 46), (2.4, -.9, 26), (0, -3.2, 26), (2.4, -3.2, 10)): a((x, y, 2.86), (x, y, 0), e, 1.2, .2, (1, .90, .74), {0: 1, 13: 1, 14: .55, 15: 1.05, 17: .8, 18: 1} if x == 2.4 else None)
        a((5.6, .1, 2.6), (3, .1, .3), 190, .4, 1.2, (.55, .88, .96)); a((4.0, .1, 1.5), (0, .3, .8), 55, .8, 1.9, (.55, .86, .95)); a((-3.6, -2.6, 2.2), (0, .5, .8), 60, 1.2, 1.2, (1, .78, .52)); film.lens(haze=(2., 15., .30, (.050, .105, .118)), bloom=.4, ghosts=.02)
