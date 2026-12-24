"""Stylised organs for the general x-ray shots and for concussions: simple
smooth shapes in soft red, the important one in coral. Not a medical model
and never gory. Points are in the figure's rest pose (metres; +x = the
figure's left, -y = front, z = up), like assets/mannequin.json.gz.
"""
import math
import numpy as np
import bpy
from bl import *
from bl import XR, XRAY_VALUES, PULSE_VALUES
import runner

# What a script can highlight: the bone it moves with, the point the camera
# looks at, from which side (0 = the figure's right, -90 = front), how far
# away the close-up is, and the label.
FOCUS = {
    "brain": ("head", (0, -.035, .835), -38, .74, "Brain"), "concussion": ("head", (0, -.035, .835), -38, .74, "Brain"),
    "heart": ("spine02", (.012, -.050, .425), -78, .62, "Heart"), "lungs": ("spine02", (0, -.02, .425), -84, .98, "Lungs"),
    "airways": ("spine02", (0, -.045, .545), -74, .80, "Airways"), "liver": ("spine04", (-.040, -.030, .285), -62, .74, "Liver"),
    "stomach": ("spine04", (.045, -.040, .270), -112, .66, "Stomach"), "gut": ("spine05", (0, -.040, .150), -80, .80, "Gut"),
    "kidneys": ("spine04", (0, .030, .235), 62, .72, "Kidneys"), "blood": ("spine02", (.0, -.04, .400), -70, .95, "Bloodstream"),
}
FLOW = ("virus", "bacteria", "fat", "sugar", "medicine", "cells")     # what the bloodstream shot can carry

def _part(name, color, strength, hot):
    """X-ray only. hot: pulses towards coral."""
    m = bpy.data.materials.new(name); nt = nodes(m); x = value(nt, XR); XRAY_VALUES.append(x)
    facing = add(nt, "ShaderNodeLayerWeight", {"Blend": .42}).outputs["Facing"]; pos = add(nt, "ShaderNodeTexCoord").outputs["Object"]
    n = add(nt, "ShaderNodeTexNoise", {"Vector": pos, "Scale": 38, "Detail": 2}).outputs[0]
    s = math_(nt, "MULTIPLY", math_(nt, "ADD", .50, math_(nt, "MULTIPLY", facing, .80)), math_(nt, "ADD", .80, math_(nt, "MULTIPLY", n, .4))); col = (*color, 1)
    if hot:
        p = value(nt, "pulse"); PULSE_VALUES.append(p); col = add(nt, "ShaderNodeMix", {0: math_(nt, "MULTIPLY", p, .30), 6: (*color, 1), 7: (1, .62, .26, 1)}, data_type="RGBA").outputs[2]; s = math_(nt, "MULTIPLY", s, math_(nt, "ADD", 1, math_(nt, "MULTIPLY", p, .75)))
    em = add(nt, "ShaderNodeEmission", {"Color": col, "Strength": math_(nt, "MULTIPLY", s, strength)})
    add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeMixShader", {0: x, 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: em.outputs[0]}).outputs[0]}); return m

def _shell(name, color):
    """X-ray only: just the outline shows, so what is inside stays visible."""
    m = bpy.data.materials.new(name); nt = nodes(m); x = value(nt, XR); XRAY_VALUES.append(x); f = add(nt, "ShaderNodeLayerWeight", {"Blend": .30}).outputs["Facing"]
    g = add(nt, "ShaderNodeAddShader", {0: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 1: add(nt, "ShaderNodeEmission", {"Color": (*color, 1), "Strength": math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", math_(nt, "POWER", f, 2.6), .42), x)}).outputs[0]}); add(nt, "ShaderNodeOutputMaterial", {"Surface": g.outputs[0]}); return m

def blob(name, c, r, mat, shape=None, seg=40):
    """An ellipsoid, bent into shape by shape(unit direction) → (scale, offset)."""
    v = []; n = seg // 2
    for i in range(n + 1):
        for j in range(seg):
            a, b = math.pi * i / n, 2 * math.pi * j / seg; d = np.array([math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)]); k, o = shape(d) if shape else (1, 0); v.append(np.array(c) + d * np.array(r) * k + o)
    return mesh_obj(name, v, [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n) for j in range(seg)], [mat])
def pipe(name, pts, r, mat, seg=14):
    from mathutils import Vector
    v, f, _ = tube(pts, r if isinstance(r, (list, tuple)) else [r] * len(pts), seg=seg); return mesh_obj(name, v, f, [mat])
def spline(pts, n=10):
    p = np.array(pts, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=i == len(q) - 3): out.append(.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t ** 2 + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3))
    return [tuple(x) for x in out]

def build(D, focus):
    """→ {bone: [objects]}, and the objects of the highlighted organ."""
    focus = "brain" if focus == "concussion" else focus; soft, dim = _part("tissue", HEALTHY, .42, False), _part("tissuedim", HEALTHY, .20, False); hot = _part("focus", CORAL, 1.0, True); bone = _part("bones", CREAM, .16, False); out, lit = {}, []
    M_ = lambda *k: hot if focus in k else soft
    def put(b, o, *k):
        out.setdefault(b, []).append(o)
        if focus in k: lit.append(o)
        return o
    # Skeleton, very faint: it says "this is an x-ray" and hides nothing.
    for i in range(17): z = .10 + i * .031; put("spine02" if z > .32 else "spine04", blob("vert", (0, .036 + .014 * math.sin(i * .35), z), (.019, .017, .0125), bone, seg=16))
    for i in range(9):
        z = .560 - i * .032; w = (.052, .074, .088, .096, .101, .103, .101, .096, .088)[i]
        for s in (-1, 1): put("spine02", pipe("rib", spline([(s * .012, .042, z + .016), (s * w * .80, .040, z + .012), (s * w * 1.02, -.018, z - .010), (s * w * .70, -.082, z - .032), (s * .022, -.098, z - .030 + .012 * (i > 5))][: 5 if i < 7 else 4], 7), .0052, bone, 10))
    (hx, hy, hz), (rx, ry, rz) = D["head"]
    put("head", blob("skull", (hx, hy + .004, hz + .022), (rx * .90, ry * .90, rz * .78), _shell("skull", CREAM), lambda d: (1 - .16 * max(0, -d[2]), 0)))
    # Two halves with folds; the folds are what makes it read as a brain.
    def folds(s): return lambda d: (1 + .045 * math.sin(11 * d[1] + 5 * math.sin(6 * d[2] + s)) + .035 * math.sin(15 * d[2] + 4 * math.sin(7 * d[1])), 0)
    for s in (-1, 1): put("head", blob("brain", (s * .0285, hy + .006, hz + .044), (.0315, .070, .050), M_("brain"), folds(s), 72), "brain")
    put("head", blob("cerebellum", (0, hy + .046, hz + .006), (.036, .026, .021), M_("brain"), lambda d: (1 + .04 * math.sin(40 * d[2]), 0), 48), "brain"); put("head", pipe("stem", [(0, hy + .024, hz + .010), (0, hy + .026, hz - .030), (0, hy + .032, hz - .065)], [.013, .010, .008], M_("brain")), "brain")
    # Chest
    for s in (-1, 1): put("spine02", blob("lung", (s * .058, -.018, .425), (.043, .062, .112), M_("lungs") if focus in ("lungs", "airways") else dim, lambda d, s=s: (1 - .30 * max(0, d[2]) ** 2 - (.16 if s > 0 else .06) * max(0, -s * d[0]) * max(0, -d[1]), 0), 48), "lungs")
    air = M_("airways", "lungs"); put("spine02", pipe("windpipe", [(0, -.035, .66), (0, -.036, .60), (0, -.030, .530)], [.0095, .0095, .0092], air), "airways")
    for s in (-1, 1):
        put("spine02", pipe("bronchus", spline([(0, -.030, .532), (s * .018, -.026, .508), (s * .040, -.022, .478)], 6), [.0085 - .0002 * i for i in range(12)], air), "airways")
        for a, b in (((.040, .478), (.062, .500)), ((.040, .478), (.070, .440)), ((.040, .478), (.050, .400)), ((.052, .455), (.082, .415)), ((.047, .430), (.066, .370))): put("spine02", pipe("twig", [(s * a[0], -.022, a[1]), (s * (a[0] + b[0]) / 2, -.026, (a[1] + b[1]) / 2 + .003), (s * b[0], -.022, b[1])], [.0050, .0042, .0030], air, 10), "airways")
    put("spine02", blob("heart", (.014, -.052, .420), (.034, .031, .044), M_("heart"), lambda d: (1 - .22 * max(0, -d[2]) + .05 * max(0, d[2]), np.array([.014 * max(0, -d[2]), -.008 * max(0, -d[2]), 0])), 48), "heart")
    red = hot if focus in ("heart", "blood") else soft; vessels = hot if focus == "blood" else soft
    put("spine02", pipe("aorta", spline([(.008, -.048, .452), (.004, -.046, .492), (.018, -.018, .508), (.020, .010, .480), (.014, .018, .400), (.010, .016, .300), (.004, .012, .170)], 9), .0088, red), "heart", "blood"); put("spine02", pipe("cava", spline([(-.018, -.036, .520), (-.020, -.036, .450), (-.016, -.010, .380), (-.012, .008, .280), (-.010, .010, .170)], 8), .0082, vessels), "blood")
    put("spine02", pipe("pulm", spline([(-.024, -.052, .462), (.0, -.058, .476), (.030, -.040, .474)], 7), .0074, red), "heart")
    for s in (-1, 1):
        put("spine02", pipe("neckv", spline([(s * .004, -.040, .505), (s * .022, -.036, .560), (s * .030, -.034, .640), (s * .032, -.036, .715)], 7), .0050, vessels, 10), "blood")
        put("spine02", pipe("armv", spline([(s * .012, -.034, .525), (s * .070, -.034, .560), (s * .150, -.026, .555), (s * .205, -.018, .525)], 7), .0048, vessels, 10), "blood"); put("spine05", pipe("legv", spline([(s * .003, .012, .175), (s * .034, .0, .120), (s * .078, -.012, .060), (s * .096, -.016, -.03)], 7), .0062, vessels, 10), "blood")
        for z, x in ((.36, .060), (.27, .055), (.21, .070)): put("spine02" if z > .32 else "spine04", pipe("side", spline([(.012, .010, z), (s * x * .6, -.012, z + .010), (s * x * 1.3, -.030, z - .012)], 6), [.0042 - .00016 * i for i in range(12)], vessels, 8), "blood")
    # Belly
    put("spine04", blob("liver", (-.034, -.030, .292), (.070, .050, .036), M_("liver"), lambda d: (1 - .34 * max(0, d[0]), np.array([0, 0, .012 * max(0, d[0])])), 48), "liver")
    st = spline([(.012, -.030, .335), (.034, -.036, .318), (.062, -.042, .286), (.052, -.050, .246), (.014, -.052, .236), (-.012, -.050, .244)], 9); n = len(st); put("spine04", pipe("stomach", st, [.0075 + .0225 * math.sin(math.pi * min(1, (i / (n - 1)) ** .85)) ** .8 for i in range(n)], M_("stomach"), 28), "stomach"); put("spine02", pipe("gullet", [(0, -.022, .64), (0, -.016, .50), (.010, -.026, .345)], .0055, M_("stomach")), "stomach")
    for s in (-1, 1): put("spine04", blob("kidney", (s * .050, .026, .236), (.018, .015, .034), M_("kidneys"), lambda d, s=s: (1 - .25 * max(0, -s * d[0]) ** 2, 0), 32), "kidneys"); put("spine04", pipe("ureter", spline([(s * .038, .024, .222), (s * .030, .016, .160), (s * .016, -.010, .075)], 6), .0030, M_("kidneys"), 8), "kidneys")
    pts = []
    for i in range(7): x = .052 if i % 2 == 0 else -.052; z = .206 - i * .0175; pts += [(x, -.046, z), (x * .4, -.064, z - .004), (-x * .4, -.064, z - .009)]
    put("spine05", pipe("smallgut", spline(pts, 6), .0100, M_("gut"), 14), "gut"); put("spine05", pipe("colon", spline([(-.074, -.024, .092), (-.080, -.028, .150), (-.076, -.034, .212), (-.030, -.052, .222), (.030, -.052, .222), (.078, -.034, .214), (.082, -.026, .150), (.070, -.020, .092), (.020, -.010, .070)], 7), [.0150 + .0022 * math.sin(i * 1.9) for i in range(9 * 7 - 7)][: 8 * 7], M_("gut"), 18), "gut")
    return out, lit

# ── inside a blood vessel ──
AT = np.array([0., 0., -400.])     # far below the ground, where nothing else is
def vessel(agent, seed=3):
    """A tube along -Y with cells drifting towards the camera.
    → [(object, start, end, spin)] to be keyframed over the shot."""
    rng = np.random.default_rng(seed)
    def lit(name, col, k=.9, rough=1.0):
        m = bpy.data.materials.new(name); nt = nodes(m); f = add(nt, "ShaderNodeLayerWeight", {"Blend": .35}).outputs["Facing"]; e = add(nt, "ShaderNodeEmission", {"Color": (*col, 1), "Strength": math_(nt, "MULTIPLY", k, math_(nt, "ADD", .34, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", 1, f), .80)))})
        gl = add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": (*col, 1), "Roughness": .35}); add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeAddShader", {0: e.outputs[0], 1: gl.outputs[0]}).outputs[0]}); return m
    wall = bpy.data.materials.new("vwall"); nt = nodes(wall); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; n = add(nt, "ShaderNodeTexNoise", {"Vector": add(nt, "ShaderNodeNewGeometry").outputs["Position"], "Scale": 1.6, "Detail": 3}).outputs[0]
    far = math_(nt, "EXPONENT", math_(nt, "MULTIPLY", add(nt, "ShaderNodeCameraData").outputs["View Distance"], -.075)); rings = math_(nt, "ADD", .86, math_(nt, "MULTIPLY", math_(nt, "SINE", math_(nt, "MULTIPLY", uv[1], 210)), .10)); k = math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", rings, math_(nt, "ADD", .45, n)), math_(nt, "ADD", .10, math_(nt, "MULTIPLY", far, .62)))
    add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeEmission", {"Color": (*srgb("#A9544A"), 1), "Strength": k}).outputs[0]})
    bend = lambda y: np.array([1.1 * math.sin(y * .06) * min(1, max(0, -y - 4) / 16) * 1.6, y, .9 * (1 - math.cos(y * .05)) * min(1, max(0, -y - 4) / 16)])
    ys = np.linspace(8, -62, 60); v, f, uvs = tube([tuple(AT + bend(y)) for y in ys], [2.35 + .10 * math.sin(i * 1.3) for i in range(60)], seg=40); mesh_obj("vessel", v, f[:-2], [wall], uv=uvs)
    from mathutils import Vector
    def disc(name, m):       # a red blood cell: a disc with a dip on both sides
        prof = [(0, .055), (.10, .062), (.20, .098), (.29, .108), (.36, .075), (.385, 0), (.36, -.075), (.29, -.108), (.20, -.098), (.10, -.062), (0, -.055)]; return lathe(name, prof, m, 28)
    def lathe(name, prof, m, seg):
        vv = [(r * math.cos(2 * math.pi * j / seg), r * math.sin(2 * math.pi * j / seg), z) for r, z in prof for j in range(seg)]; return mesh_obj(name, vv, [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(len(prof) - 1) for j in range(seg)], [m])
    red = disc("cell", lit("cellm", srgb("#C2483F"), .8)); kinds = []
    if agent == "virus":
        m = lit("virusm", srgb("#F2A93B"), 1.0); o = blob("virus", (0, 0, 0), (.20, .20, .20), m, seg=24); vs, fs = [tuple(q.co) for q in o.data.vertices], [tuple(q.vertices) for q in o.data.polygons]; bpy.data.objects.remove(o)
        for i in range(34):   # knobs all around, evenly spread
            z = 1 - 2 * (i + .5) / 34; a = i * 2.39996; r = math.sqrt(1 - z * z); d = np.array([r * math.cos(a), r * math.sin(a), z]); tv, tf, _ = tube([tuple(d * .18), tuple(d * .26), tuple(d * .275), tuple(d * .30), tuple(d * .315)], [.013, .013, .034, .036, .016], seg=8, side=Vector((.3, .5, .81))); b = len(vs); vs += [tuple(q) for q in tv]; fs += [tuple(x + b for x in q) for q in tf]
        kinds = [mesh_obj("virus", vs, fs, [m])]
    elif agent == "bacteria": m = lit("bactm", srgb("#F2A93B"), .95); v, f, _ = tube([(0, -.30, 0), (0, -.285, 0), (0, -.24, 0), (0, -.12, .012), (0, .12, .012), (0, .24, 0), (0, .285, 0), (0, .30, 0)], [.02, .07, .115, .13, .13, .115, .07, .02], seg=20); kinds = [mesh_obj("bact", v, f, [m])]
    elif agent == "fat": m = lit("fatm", srgb("#F0C46A"), 1.0); kinds = [blob("fat", (0, 0, 0), (r, r * .94, r), m, seg=24) for r in (.13, .20, .28)]
    elif agent == "sugar": m = lit("sugarm", srgb("#EDE9E0"), 1.0); from places import box; kinds = [box("sugar", (0, 0, 0), (.21, .21, .21), m, .03)]
    elif agent == "medicine": m = lit("medm", srgb("#6FD0C8"), 1.0); kinds = [blob("med", (0, 0, 0), (.095, .095, .095), m, seg=20), blob("med2", (0, 0, 0), (.13, .13, .13), m, seg=20)]
    else: m = lit("whitem", srgb("#EDE9E0"), .85); kinds = [blob("white", (0, 0, 0), (.42, .42, .42), m, lambda d: (1 + .05 * math.sin(9 * d[0] + 3) * math.sin(8 * d[1]) + .04 * math.sin(11 * d[2]), 0), 40)]
    out = []; coll = bpy.context.scene.collection
    def drift(o, r, y0, speed):
        a = rng.uniform(0, 2 * math.pi); s0, s1 = bend(y0), bend(min(6, y0 + speed)); q = np.array([r * math.cos(a), 0, r * math.sin(a)]); out.append((o, AT + s0 + q, AT + s1 + q, rng.uniform(-2.2, 2.2, 3), rng.uniform(0, 6.28, 3)))
    for i in range(150): o = bpy.data.objects.new("cell", red.data); coll.objects.link(o); drift(o, 1.95 * math.sqrt(rng.uniform(.10, 1)), -rng.uniform(-2, 46), rng.uniform(4.5, 7.5)); o.scale = (1, 1, 1)
    bpy.data.objects.remove(red); count = 6 if agent == "cells" else 26
    for i in range(count): k = kinds[i % len(kinds)]; o = bpy.data.objects.new("agent", k.data); [o.modifiers.new("b", "BEVEL") for _ in range(0)]; coll.objects.link(o); drift(o, 1.5 * math.sqrt(rng.uniform(.03, 1)), -rng.uniform(1.5, 26), rng.uniform(3.6, 5.6)); q = rng.uniform(.85, 1.35); o.scale = (q, q, q)
    for k in kinds: bpy.data.objects.remove(k)
    return out
