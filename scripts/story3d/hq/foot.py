"""The right foot from the inside: every bone, the tendons, and ligaments made of
single fibres that stretch and tear. Our own model, stylised, never gory.

All places are measured from the ankle joint: (outwards, forwards, up), metres."""
import math, bpy, bmesh, numpy as np
import mat as M, actor
from rig import Skin, wander
from bl import add
from build import link
from mathutils import Vector
A = lambda *v: np.array(v, float)
J = np.array(actor.D["bones"]["foot.R"]["head"], float); KN = np.array(actor.D["bones"]["lowerleg01.R"]["head"], float); NAMES = ["lowerleg01.R", "lowerleg02.R", "foot.R", "toes.R", "upperleg01.R", "upperleg02.R"]; HIP = np.array(actor.D["bones"]["upperleg01.R"]["head"], float)
thigh = lambda o, f, h: KN + (HIP - KN) / np.linalg.norm(HIP - KN) * h + A(-o, -f, 0)
P = lambda o, f, u: J + A(-o, -f, u)
UP = (KN - J) / np.linalg.norm(KN - J)
shaft = lambda o, f, h: J + UP * h + A(-o, -f, 0)
# name: (bone it moves with, balls [(centre, radii)], limbs [[(point, radius)…]…])
def bones():
    B = {"tibia": ("lowerleg02.R", [(P(-.001, .001, .012), (.021, .018, .013))], [[(shaft(-.003, .002, .40), .027), (shaft(-.002, .004, .36), .019), (shaft(-.002, .006, .28), .0135), (shaft(-.003, .005, .16), .0118), (shaft(-.003, .003, .09), .0125), (P(-.003, .002, .045), .0152), (P(-.003, .001, .016), .0200)], [(P(-.017, .001, .020), .0105), (P(-.0225, .002, .000), .0088), (P(-.0235, .003, -.013), .0062)]]),
         "fibula": ("lowerleg02.R", [(P(.0285, -.002, -.010), (.0082, .0115, .0150))], [[(shaft(.032, -.012, .37), .0088), (shaft(.030, -.012, .33), .0058), (shaft(.027, -.010, .20), .0052), (shaft(.026, -.008, .09), .0056), (P(.0265, -.005, .034), .0068), (P(.0285, -.003, .004), .0088), (P(.0280, -.004, -.024), .0058)]]),
         "talus": ("foot.R", [(P(0, .000, -.013), (.0165, .0235, .0125)), (P(.001, -.006, -.024), (.0175, .0195, .0095)), (P(-.007, .040, -.0245), (.0130, .0085, .0115))], [[(P(-.001, .014, -.021), .0115), (P(-.006, .036, -.0245), .0108)]]),
         "calcaneus": ("foot.R", [(P(.002, -.041, -.0475), (.0150, .0135, .0195)), (P(.012, .000, -.0375), (.0085, .0110, .0070))], [[(P(.008, .032, -.0445), .0125), (P(.006, .008, -.0455), .0140), (P(.003, -.034, -.0465), .0170)], [(P(.002, .010, -.040), .009), (P(-.013, .010, -.0360), .0068)]]),
         "navicular": ("foot.R", [(P(-.0095, .0550, -.0275), (.0185, .0068, .0125)), (P(-.0240, .0520, -.0330), (.0070, .0060, .0075))], []), "cuboid": ("foot.R", [(P(.0155, .0550, -.0440), (.0125, .0165, .0110))], [[(P(.013, .043, -.0435), .0095), (P(.018, .067, -.0450), .0088)]]),
         "cun1": ("foot.R", [(P(-.0205, .0735, -.0350), (.0085, .0125, .0135))], []), "cun2": ("foot.R", [(P(-.0070, .0705, -.0285), (.0070, .0092, .0095))], []), "cun3": ("foot.R", [(P(.0045, .0715, -.0315), (.0070, .0105, .0095))], [])}
    base = [(-.0195, .092, -.0380), (-.0070, .086, -.0310), (.0050, .088, -.0350), (.0160, .083, -.0410), (.0260, .078, -.0470)]; head = [(-.0255, .1370, -.0660), (-.0085, .1440, -.0660), (.0075, .1410, -.0665), (.0225, .1340, -.0680), (.0360, .1240, -.0690)]; r0 = [.0100, .0070, .0070, .0070, .0078]; r1 = [.0104, .0076, .0073, .0071, .0074]
    for i in range(5):
        a, b = A(*base[i]), A(*head[i]); mid = (a + b) / 2 + A(0, 0, .0045); q = lambda t: tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * mid + t * t * b); B["mt%d" % i] = ("foot.R", [(P(*b), (r1[i] * 1.05, r1[i] * 1.1, r1[i] * 1.05))] + ([(P(.0325, .066, -.0515), (.0070, .0100, .0065))] if i == 4 else []), [[(P(*q(t)), r) for t, r in ((0, r0[i]), (.10, r0[i] * .9), (.30, r1[i] * .60), (.55, r1[i] * .56), (.80, r1[i] * .72), (1, r1[i]))]])
        d = A(-.02 + .055 * i, 1, 0); L = [.025, .0165, .0150, .0135, .0120][i]; z = -.0705; p0 = A(b[0], b[1], z) + d * (r1[i] + .0035); p1 = p0 + d * L; B["ph%d" % i] = ("toes.R", [], [[(P(*(p0 + (p1 - p0) * t)), r * r1[i]) for t, r in ((0, .92), (.18, .78), (.5, .55), (.85, .72), (1, .80))]]); p2 = p1 + d * (r1[i] * 1.0 + .003); p3 = p2 + d * (.013 if i == 0 else .0075); B["tip%d" % i] = ("toes.R", [], [[(P(*p2), .80 * r1[i]), (P(*((p2 + p3) / 2)), .56 * r1[i]), (P(*p3), .62 * r1[i])]])
    B["femur"] = ("upperleg02.R", [(KN + A(-.021, .010, .010), (.0185, .0275, .0215)), (KN + A(.021, .010, .010), (.0185, .0275, .0215)), (KN + A(0, -.006, .022), (.030, .018, .016))], [[(thigh(0, .004, .035), .0230), (thigh(0, .006, .080), .0160), (thigh(0, .010, .16), .0135), (thigh(0, .010, .30), .0140), (thigh(.004, .004, .37), .0175), (thigh(-.010, .002, .41), .0170), (HIP + A(.036, 0, .012), .0140), (HIP + A(.052, 0, .024), .0225)]])
    B["patella"] = ("upperleg02.R", [(KN + A(0, -.046, .012), (.0190, .0090, .0205))], []); return B
def grown(name, balls, limbs, voxel=.0011):
    """Balls and limbs melted into one smooth bone."""
    bm = bmesh.new()
    def ball(c, r): q = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); [setattr(v, "co", Vector((v.co.x * r[0] + c[0], v.co.y * r[1] + c[1], v.co.z * r[2] + c[2]))) for v in q["verts"]]
    block = name in ("navicular", "cuboid", "cun1", "cun2", "cun3")          # these are blocks with faces, not eggs
    for c, r in balls:
        n0 = len(bm.verts); ball(c, r); bm.verts.ensure_lookup_table()
        if block:
            for v in bm.verts[n0:]: q = [(v.co[i] - c[i]) / r[i] for i in range(3)]; v.co = Vector([c[i] + math.copysign(abs(q[i]) ** .62, q[i]) * r[i] * 1.0 for i in range(3)])
    for l in limbs:
        pts = np.array([p for p, _ in l]); rs = np.array([r for _, r in l]); k = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); n = max(3, int(k[-1] / (rs.min() * .35)))
        from scipy.interpolate import PchipInterpolator as pc
        for u in np.linspace(0, k[-1], n): c = np.array([pc(k, pts[:, j])(u) for j in range(3)]); r = float(pc(k, rs)(u)); ball(c, (r, r, r))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new(name, me)); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; m = o.modifiers.new("s", "SMOOTH"); m.factor = .6; m.iterations = 14; dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me2; me2.polygons.foreach_set("use_smooth", [True] * len(me2.polygons)); return o
def bone_mat():
    m, nt = M.new("bone"); Q = add(nt, "ShaderNodeAttribute", attribute_name="rest").outputs["Vector"]; big = M.noise(nt, Q, 55, 5, .6); fine = M.noise(nt, Q, 420, 4, .65); pits = M.ramp(nt, M.plus(nt, M.voronoi(nt, Q, 760), M.mul(nt, M.noise(nt, Q, 90, 3), .55)), .30, .46); c = M.mix(nt, M.ramp(nt, big, .35, .7), (.66, .57, .43, 1), (.46, .34, .22, 1)); c = M.mix(nt, M.mul(nt, M.inv(nt, pits), .30), c, (.34, .22, .13, 1)); ao = add(nt, "ShaderNodeAmbientOcclusion", {"Distance": .010}, samples=6).outputs["AO"]; c = M.mix(nt, M.mul(nt, M.inv(nt, ao), .75), c, (.25, .10, .055, 1))
    h = M.plus(nt, M.mul(nt, big, .8), M.mul(nt, fine, .35), M.mul(nt, pits, .35)); s = M.bsdf(nt, c, M.plus(nt, .34, M.mul(nt, fine, .22)), 0, .5, M.bump(nt, h, .0009, .6), coat=.25, sss=.18, emit=c, power=.05); M.out(nt, s); return m
def muscle_mat():
    """Bundles of fibres you can count, with thin pale skin between them: wet, not plastic."""
    m, nt = M.new("muscle"); Q = add(nt, "ShaderNodeAttribute", attribute_name="along").outputs["Vector"]; big = M.noise(nt, Q, 1, 3, .5, .5, (26, 1.1, 1)); f = M.noise(nt, Q, 1, 3, .6, .3, (95, 2.6, 1)); c = M.mix(nt, M.ramp(nt, f, .32, .66), (.20, .026, .020, 1), (.50, .095, .062, 1)); c = M.mix(nt, M.mul(nt, M.ramp(nt, big, .56, .66), .45), c, (.66, .34, .25, 1)); ao = add(nt, "ShaderNodeAmbientOcclusion", {"Distance": .012}, samples=6).outputs["AO"]; c = M.mix(nt, M.mul(nt, M.inv(nt, ao), .7), c, (.12, .012, .010, 1))
    h = M.plus(nt, M.mul(nt, f, .8), M.mul(nt, big, .9)); M.out(nt, M.bsdf(nt, c, M.plus(nt, .34, M.mul(nt, f, .2)), 0, .45, M.bump(nt, h, .0024, .8), coat=.18, sss=.12)); return m
def tendon_mat(col=(.74, .60, .47), name="tendon"):
    m, nt = M.new(name); Q = add(nt, "ShaderNodeAttribute", attribute_name="along").outputs["Vector"]; f = M.noise(nt, Q, 1, 3, .6, .3, (260, 4, 1)); c = M.mix(nt, M.ramp(nt, f, .35, .65), tuple(x * .55 for x in col), col); M.out(nt, M.bsdf(nt, c, .30, 0, .6, M.bump(nt, f, .0006, .7), coat=.5, sss=.2, emit=c, power=.05)); return m
def ghost(power=1., col=(.30, .62, .70), lines=.10, solid=None, sweep=None):
    """Skin as an X-ray sees it: nothing in the middle, light along the edges.
    solid: material to change from; sweep: [(frame, height)]: the plane that turns it to glass on its way down."""
    m, nt = (M.new("ghost") if solid is None else (solid, solid.node_tree)); lw = add(nt, "ShaderNodeLayerWeight", {"Blend": .30}).outputs["Facing"]; rim = M.math_(nt, "POWER", lw, 2.8); thin = M.math_(nt, "POWER", lw, 8.); W = M.pos(nt); ln = M.math_(nt, "POWER", M.math_(nt, "ABSOLUTE", M.math_(nt, "SINE", M.mul(nt, M.xyz(nt, W)[2], 3.14159 / .012))), 24)
    e = add(nt, "ShaderNodeEmission", {0: (*col, 1), 1: M.mul(nt, M.plus(nt, M.mul(nt, rim, .42), M.mul(nt, thin, 1.7), M.mul(nt, ln, lines, M.plus(nt, .25, lw))), power)}).outputs[0]; back = add(nt, "ShaderNodeNewGeometry").outputs["Backfacing"]; t = add(nt, "ShaderNodeBsdfTransparent", {0: (.93, .965, .97, 1)}).outputs[0]; g = add(nt, "ShaderNodeBsdfGlossy", {"Roughness": .16, "Color": (.6, .8, .85, 1)}).outputs[0]; s = add(nt, "ShaderNodeMixShader", {0: M.mul(nt, thin, .35), 1: t, 2: g}).outputs[0]; s = add(nt, "ShaderNodeAddShader", {0: s, 1: add(nt, "ShaderNodeMixShader", {0: M.mul(nt, back, .65), 1: e, 2: add(nt, "ShaderNodeBsdfTransparent", {0: (0, 0, 0, 1)}).outputs[0]}).outputs[0]}).outputs[0]
    if solid is None: M.out(nt, s); m.cycles.emission_sampling = "NONE"; return m
    o = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); old = o.inputs["Surface"].links[0].from_socket; v = add(nt, "ShaderNodeValue"); z = M.xyz(nt, W)[2]
    for f, h in sweep: v.outputs[0].default_value = h; v.outputs[0].keyframe_insert("default_value", frame=f)
    d = M.math_(nt, "SUBTRACT", M.plus(nt, z, M.mul(nt, M.math_(nt, "SUBTRACT", M.noise(nt, W, 60, 3), .5), .012)), v.outputs[0]); k = M.ramp(nt, d, -.004, .004); band = M.math_(nt, "EXPONENT", M.mul(nt, d, d, -26000)); q = add(nt, "ShaderNodeMixShader", {0: k, 1: old, 2: s}).outputs[0]; nt.links.new(add(nt, "ShaderNodeAddShader", {0: q, 1: add(nt, "ShaderNodeEmission", {0: (1, .50, .11, 1), 1: M.mul(nt, band, M.math_(nt, "POWER", M.inv(nt, M.math_(nt, "ABSOLUTE", M.xyz(nt, add(nt, "ShaderNodeNewGeometry").outputs["Normal"])[2])), 1.6), 7)}).outputs[0]}).outputs[0], o.inputs["Surface"]); m.cycles.emission_sampling = "NONE"; return m
def rest(o, X): o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(X, np.float32).ravel())
def bake(o, X, frames, wi, ww, start, names, heads): sk = Skin(X * ([1, 1, 1] if names[0][-1] == "R" else [-1, 1, 1]), wi, ww, names, heads); names[0][-1] == "L" and o.data.flip_normals(); actor.cached(o, np.stack([sk(F) for F in frames]).astype(np.float32), start - 1)
def tube(path, r, flat=1., side=None, seg=10):
    """A band of several strands' width along a path. → points, faces, (across, along)"""
    p = np.asarray(path, float); n = len(p); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); s0 = np.asarray(side if side is not None else (1, 0, 0), float); a = s0 - d * (d @ s0)[:, None]; a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(d, a); th = np.linspace(0, 2 * np.pi, seg, endpoint=False); r = np.broadcast_to(r, n)
    v = p[:, None] + (a[:, None] * np.cos(th)[None, :, None] + b[:, None] * np.sin(th)[None, :, None] * flat) * r[:, None, None]; f = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(n - 1) for k in range(seg)]; k = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); uv = np.stack([np.tile(th / 6.2832, n), np.repeat(k * 10, seg), np.zeros(n * seg)], 1); return v.reshape(-1, 3), f, uv
def blunt(c, r, k=6):
    """Round, closed ends: a muscle runs out into the bone, it is not a cut pipe."""
    out, rr = [], []
    for c0, d, r0 in ((c[0], c[0] - c[1], r[0]), (c[-1], c[-1] - c[-2], r[-1])):
        d = d / np.linalg.norm(d); an = np.linspace(0, np.pi / 2, k + 1)[1:]; out.append(c0 + d * (np.sin(an) * r0 * 1.3)[:, None]); rr.append(np.maximum(np.cos(an) * r0, r0 * .02))
    return np.concatenate([out[0][::-1], c, out[1]]), np.concatenate([rr[0][::-1], r, rr[1]])
def line(pts, n=40):
    from scipy.interpolate import CubicSpline
    p = np.array(pts, float); k = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) ** .5)]); return CubicSpline(k, p)(np.linspace(0, k[-1], n))
# (name, start: outwards forwards up on the lower leg, end on the foot, width, thickness, how far it bows out, fibres)
LIGS = [("ATFL", (.0300, .0080, -.0100), (.0140, .0260, -.0190), .0120, .0036, .0060, 74), ("CFL", (.0310, -.0040, -.0240), (.0185, -.0180, -.0440), .0090, .0034, .0060, 60), ("PTFL", (.0220, -.0130, -.0180), (.0050, -.0260, -.0200), .0080, .0030, .0040, 40), ("AITFL", (.0150, .0170, .0160), (.0285, .0085, .0020), .0110, .0026, .0035, 44), ("DELT1", (-.0270, .0060, -.0120), (-.0190, .0300, -.0300), .0100, .0030, .0040, 40), ("DELT2", (-.0280, .0000, -.0140), (-.0170, .0020, -.0370), .0110, .0030, .0040, 44)]
def lig_mat(key, hot):
    """Glowing fibres. hot: [(frame, 0-1)]: from calm amber to coral-white."""
    m, nt = M.new("lig" + key); v = add(nt, "ShaderNodeValue"); r = add(nt, "ShaderNodeAttribute", attribute_name="own").outputs["Fac"]
    for f, h in hot: v.outputs[0].default_value = h; v.outputs[0].keyframe_insert("default_value", frame=f)
    k = v.outputs[0]; c = M.mix(nt, k, (.95, .50, .20, 1), (1, .150, .070, 1)); c = M.mix(nt, M.mul(nt, r, .45), c, (1, .55, .28, 1)); b = M.bsdf(nt, c, .28, 0, .6, coat=.6, emit=c, power=M.plus(nt, .10, M.mul(nt, k, .75, M.plus(nt, .55, M.mul(nt, r, .9))))); M.out(nt, b); m.cycles.emission_sampling = "NONE"; return m
class Foot:
    """frames: the figure's frames (one before the shot to one after). at: their moments.
    tear: {ligament: (moment it starts, how long it takes, how much of it goes)}; hot: {ligament: [(frame, 0-1)]}"""
    def __init__(s, frames, at, start=0, tear={}, hot={}, muscles=True, side="R"):
        s.side = side; s.names = [q[:-1] + side for q in NAMES]; s.heads = np.array([actor.D["bones"][q]["head"] for q in s.names], float); s.frames, s.at, s.start = frames, np.asarray(at, float), start; s.objs = []; bm = bone_mat()
        for n, (b, balls, limbs) in bones().items():
            o = grown(n, balls, limbs); X = np.empty((len(o.data.vertices), 3), np.float32); o.data.vertices.foreach_get("co", X.ravel()); X = X.astype(float); o.data.materials.clear(); o.data.materials.append(bm); rest(o, X); wi = np.zeros((len(X), 1), int) + NAMES.index(b); bake(o, X, frames, wi, np.ones((len(X), 1)), start, s.names, s.heads); s.objs.append(o)
        if muscles: s.soft()
        r = np.random.default_rng(6)
        for q in LIGS: s.lig(*q, tear.get(q[0]), hot.get(q[0], [(0, .0)]), r)
    def soft(s):
        """Tendons run over the joint: they bend with it."""
        T = {"achilles": ([shaft(.000, -.030, .30), shaft(0, -.040, .18), shaft(0, -.042, .08), P(0, -.044, .010), P(.001, -.050, -.030), P(.001, -.052, -.046)], [.007, .0095, .0066, .0056, .0078, .0085], .55), "tibant": ([shaft(.010, .016, .30), shaft(.004, .021, .16), P(-.006, .024, .050), P(-.012, .034, .000), P(-.021, .058, -.022), P(-.029, .076, -.036)], [.013, .0075, .0038, .0036, .0038, .0045], .6), "peron": ([shaft(.036, -.016, .30), shaft(.033, -.017, .14), P(.0335, -.015, .030), P(.0335, -.0165, -.012), P(.0290, .002, -.0380), P(.0310, .040, -.0500), P(.0350, .062, -.0500)], [.010, .0060, .0034, .0032, .0032, .0032, .0038], .7), "exthal": ([shaft(.004, .016, .20), P(-.001, .026, .040), P(-.007, .040, -.004), P(-.020, .085, -.020), P(-.0255, .137, -.0545), P(-.0260, .168, -.0610)], [.0060, .0030, .0028, .0025, .0025, .0025], .6)}
        for i, (hx, hy, z) in enumerate(((-.0085, .144, -.0575), (.0075, .141, -.0585), (.0225, .134, -.0600), (.0360, .124, -.0615))): T["ext%d" % i] = ([shaft(.010, .014, .20), P(.008 + .002 * i, .026, .040), P(.008 + .003 * i, .040, -.006), P(hx * .7 + .004, .085, -.0225 - .004 * i), P(hx, hy, z), P(hx, hy + .022, z - .005)], [.0050, .0021, .0020, .0018, .0018, .0018], .6)
        mt = tendon_mat(); mus = muscle_mat()
        for n, (pts, rs, fl) in T.items():
            c = line(pts, 60); r = np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, len(rs)), rs); c, r = blunt(c, r); v, f, uv = tube(c, r, fl, (1, 0, 0) if n != "peron" else (0, 1, 0), 14); s.mesh(n, v, f, uv, mus if n == "calf" else mt)
        for n, pts, rs, fl in (("calf1", [shaft(-.012, -.030, .40), shaft(-.016, -.052, .33), shaft(-.010, -.046, .24), shaft(-.002, -.041, .17)], [.016, .030, .022, .006], .8), ("calf2", [shaft(.018, -.030, .40), shaft(.020, -.050, .34), shaft(.012, -.045, .25), shaft(.003, -.041, .18)], [.016, .028, .020, .006], .8), ("soleus", [shaft(.012, -.026, .34), shaft(.012, -.034, .24), shaft(.006, -.036, .15), shaft(0, -.040, .07)], [.014, .027, .017, .005], .7), ("shin", [shaft(.012, .010, .40), shaft(.014, .016, .30), shaft(.008, .020, .20), shaft(.002, .022, .12)], [.010, .0145, .011, .004], .8), ("side", [shaft(.036, -.010, .38), shaft(.038, -.012, .28), shaft(.034, -.015, .18), shaft(.033, -.016, .10)], [.009, .0125, .009, .004], .8)):
            c = line(pts, 40); r = np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(rs)), rs); c, r = blunt(c, r); v, f, uv = tube(c, r, fl, (1, 0, 0), 24); s.mesh(n, v, f, uv, mus)
        for n, pts, rs, fl in (("quad1", [thigh(-.004, .030, .36), thigh(.002, .052, .22), thigh(.002, .046, .10), KN + A(0, -.044, .030)], [.012, .030, .021, .008], .8), ("quad2", [thigh(.034, .014, .34), thigh(.048, .026, .20), thigh(.036, .030, .08), KN + A(-.020, -.036, .024)], [.012, .031, .024, .007], .8), ("quad3", [thigh(-.024, .020, .26), thigh(-.038, .026, .14), thigh(-.034, .030, .06), KN + A(.020, -.036, .012)], [.010, .029, .026, .007], .8), ("ham1", [thigh(.004, -.030, .37), thigh(.022, -.052, .22), thigh(.028, -.036, .08), KN + A(-.034, .030, -.020)], [.010, .029, .018, .006], .85), ("ham2", [thigh(-.018, -.030, .37), thigh(-.024, -.052, .22), thigh(-.026, -.038, .08), KN + A(.034, .028, -.024)], [.010, .029, .019, .006], .85), ("add", [thigh(-.052, -.006, .38), thigh(-.044, -.010, .26), thigh(-.022, -.008, .12)], [.016, .027, .008], .85), ("patl", [KN + A(0, -.046, .004), KN + A(0, -.045, -.020), KN + A(0, -.034, -.052)], [.0085, .0075, .0080], .45)):
            c = line(pts, 40); r = np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(rs)), rs); c, r = blunt(c, r); v, f, uv = tube(c, r, fl, (1, 0, 0), 24); s.mesh(n, v, f, uv, mt if n == "patl" else mus, True)
    def mesh(s, n, v, f, uv, m, up=False):
        me = bpy.data.meshes.new(n); me.from_pydata(v.tolist(), [], f); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.materials.append(m); o = link(bpy.data.objects.new(n, me)); me.attributes.new("along", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", uv.astype(np.float32).ravel()); rest(o, v)
        h = (v - J) @ UP; k = np.clip((.024 - h) / .042, 0, 1); k = k * k * (3 - 2 * k); t = np.clip((-(v[:, 1] - J[1]) - .128) / .020, 0, 1) * k; wi = np.tile([1, 2, 3], (len(v), 1)); bake(o, v, s.frames, wi, np.stack([1 - k, k - t, t], 1), s.start, s.names, s.heads) if not up else bake(o, v, s.frames, np.tile([5], (len(v), 1)), np.ones((len(v), 1)), s.start, s.names, s.heads); s.objs.append(o)
    def pt(s, bone, X, i): bone = bone[:-1] + s.side; R, p = s.frames[i][bone]; return (X * ([1, 1, 1] if s.side == "R" else [-1, 1, 1]) - np.array(actor.D["bones"][bone]["head"])) @ R.T + p
    def lig(s, name, a, b, wide, thick, bow, n, tear, hot, r):
        """Single fibres between two bones. When it tears they part one after another, whip back and stay frayed."""
        K, SEG = 15, 6; a, b = P(*a), P(*b); d = (b - a) / np.linalg.norm(b - a); out = A(-1 if a[0] < J[0] else 1, -.25, 0); w = np.cross(d, out); w /= np.linalg.norm(w); out = np.cross(w, d); u = r.uniform(-1, 1, n); h = r.normal(0, .5, n); a0 = a + w * (u * wide * .5)[:, None] + out * (h * thick * .5)[:, None]; u2 = u + r.normal(0, .10, n); b0 = b + w * (u2 * wide * .46)[:, None] + out * (h * thick * .4)[:, None]; L0 = np.linalg.norm(b0 - a0, axis=1); rad = r.uniform(.00042, .00078, n); T = np.linspace(0, 1, K); own = r.uniform(0, 1, n); wob = r.normal(0, 1, (n, 2)); N = len(s.frames); V = np.empty((N, n, K, 3)); Rr = np.empty((N, n, K)); cut = r.normal(.5, .11, n).clip(.22, .78); curl = r.normal(0, 1, (n, 3)); s.strain = getattr(s, "strain", {}); s.strain[name] = []
        t0, long_, part = tear or (9e9, 1, 0); order = np.argsort(np.argsort(-u + r.normal(0, .35, n))) / n; tb = np.where(order < part, t0 + long_ * (order / max(part, 1e-6)) ** 1.25, 9e9)
        for i in range(N):
            p, q = s.pt("lowerleg02.R", a0, i), s.pt("foot.R", b0, i); e = q - p; L = np.linalg.norm(e, axis=1); e /= L[:, None]; o_ = s.frames[i]["foot." + s.side][0] @ (out * ([1, 1, 1] if s.side == "R" else [-1, 1, 1])); o_ = o_ - e * (e @ o_)[:, None]; o_ /= np.linalg.norm(o_, axis=1, keepdims=True); st = L / L0; s.strain[name].append(float(st.mean())); slack = np.clip(1.05 - st, 0, .3); B = np.sin(np.pi * T); side = np.cross(e, o_)
            X = p[:, None] + (q - p)[:, None] * T[None, :, None] + o_[:, None] * (B[None, :, None] * (bow * np.clip(1.6 - .6 * st, .5, 1.3) + slack * L0 * 1.3)[:, None, None]) + side[:, None] * (np.sin(2 * np.pi * T + wob[:, :1] * 3) * .0005 * wob[:, 1:])[..., None]; hold = np.exp(-T / .07) + np.exp(-(1 - T) / .07); fan = np.exp(-T / .12) + np.exp(-(1 - T) / .12); X = X - o_[:, None] * (hold * (.0030 + .0016 * own[:, None]))[..., None] + side[:, None] * ((u * wide * .24)[:, None] * fan)[..., None] - e[:, None] * ((np.exp(-T / .07) - np.exp(-(1 - T) / .07))[None] * (.0022 * curl[:, 2:].clip(-1, 1.6)))[..., None]; thin = np.repeat(1 / np.sqrt(np.maximum(st, .6))[:, None], K, 1); R_ = rad[:, None] * thin
            u_ = s.at[i] - tb; go = u_ > 0
            if go.any():
                w_ = np.maximum(u_, 0)[:, None]; back = (1 - np.exp(-w_ / .0045)) * (1 + .5 * np.exp(-w_ / .010) * np.sin(w_ * 520)); jj = T[None, :]; first = jj < cut[:, None]; near = np.where(first, jj / cut[:, None], (1 - jj) / (1 - cut[:, None])); pull = near * near * (.20 + .30 * own[:, None]) * back * L0[:, None] * np.maximum(1, st[:, None]); sgn = np.where(first, -1, 1); Y = X + e[:, None] * (pull * sgn)[..., None]; cr = near ** 2.2 * back * .0042; Y = Y + (o_[:, None] * (.7 + .5 * curl[:, :1]) [..., None] + side[:, None] * curl[:, 1:2][..., None] * .8) * cr[..., None]; X = np.where(go[:, None, None], Y, X); gap = np.abs(jj - cut[:, None]) < .5 / (K - 1) + 1e-6; R_ = np.where(go[:, None], R_ * np.clip(1.25 - near ** 5 * .9, .1, 1.3), R_)
            V[i], Rr[i] = X, R_
        # Two tubes per fibre from the start (they touch until it breaks), so nothing pops.
        th = np.linspace(0, 2 * np.pi, SEG, endpoint=False); cs, sn = np.cos(th), np.sin(th); D_ = np.gradient(V, axis=2); D_ /= np.maximum(np.linalg.norm(D_, axis=-1, keepdims=True), 1e-9); ref = np.array([.31, .17, .93]); a_ = np.cross(D_, ref); a_ /= np.linalg.norm(a_, axis=-1, keepdims=True); b_ = np.cross(D_, a_); X = V[..., None, :] + (a_[..., None, :] * cs[:, None] + b_[..., None, :] * sn[:, None]) * Rr[..., None, None]; X = X.reshape(N, -1, 3); F = []
        for j in range(n):
            c = int(np.searchsorted(T, cut[j])) if tb[j] < 9e8 else 99
            for k in range(K - 1):
                if k + 1 == c: continue
                for m in range(SEG): F.append((((j * K + k) * SEG + m), ((j * K + k) * SEG + (m + 1) % SEG), ((j * K + k + 1) * SEG + (m + 1) % SEG), ((j * K + k + 1) * SEG + m)))
        me = bpy.data.meshes.new(name); me.from_pydata(X[0].tolist(), [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(lig_mat(name, hot)); me.materials[0]["torn"] = bool(tear); me.attributes.new("own", "FLOAT", "POINT").data.foreach_set("value", np.repeat(own, K * SEG).astype(np.float32)); o = link(bpy.data.objects.new(name, me)); actor.cached(o, X.astype(np.float32), s.start - 1); s.objs.append(o); s.mid = getattr(s, "mid", {}); s.mid[name] = V.mean((1, 2))
def pelvis(frames, start=0):
    """Hip bones, sacrum and the lowest vertebrae: enough to hold the legs up."""
    H = HIP * [1, 1, 1]; bm = bone_mat(); out = []; q = lambda x, y, z: A(x, H[1] + y, H[2] + z)
    for k in (-1, 1):
        B = [(q(k * .100, .000, .010), (.030, .030, .032))]; L = [[(q(k * .092, .006, .035), .020), (q(k * .100, .020, .075), .016), (q(k * .112, .010, .115), .013)], [(q(k * .092, .010, .035), .020), (q(k * .080, .040, .070), .017), (q(k * .060, .066, .092), .015)], [(q(k * .112, -.022, .118), .0115), (q(k * .125, .010, .138), .0110), (q(k * .108, .046, .132), .0115), (q(k * .066, .068, .100), .0135)], [(q(k * .110, .000, .10), .010), (q(k * .100, .030, .11), .010), (q(k * .080, .050, .10), .011)], [(q(k * .085, -.022, -.004), .0125), (q(k * .045, -.044, -.010), .0095), (q(k * .012, -.050, -.018), .0120)], [(q(k * .012, -.050, -.022), .0110), (q(k * .042, -.030, -.055), .0085), (q(k * .066, .012, -.078), .0135)], [(q(k * .066, .014, -.075), .0135), (q(k * .088, .020, -.02), .0130)]]; out.append(("hip%d" % k, B, L))
    out.append(("sacrum", [(q(0, .066, .085), (.042, .018, .030)), (q(0, .078, .050), (.030, .014, .030)), (q(0, .078, .010), (.014, .010, .024))], [])); [out.append(("vert%d" % i, [(q(0, .040 - .004 * i, .128 + .040 * i), (.0255, .0195, .0140)), (q(0, .074 - .003 * i, .122 + .040 * i), (.0070, .0150, .0100))], [[(q(-.036, .058, .128 + .04 * i), .0055), (q(.036, .058, .128 + .04 * i), .0055)]])) for i in range(4)]
    for n, b, l in out:
        o = grown(n, b, l, .0018); X = actor.coords(o); o.data.materials.clear(); o.data.materials.append(bm); rest(o, X); sk = Skin(X, np.zeros((len(X), 1), int), np.ones((len(X), 1)), ["root"], np.array([actor.D["bones"]["root"]["head"]], float)); actor.cached(o, np.stack([sk(F) for F in frames]).astype(np.float32), start - 1)
def over_bones(X, k, gap=.0085):
    """Skin lies over the ankle bones, a few millimetres clear of them: they show as the bumps they are."""
    B = bones(); C, R = [], []
    for n in ("tibia", "fibula", "calcaneus", "talus"):
        _, balls, limbs = B[n]; [(C.append(c), R.append(max(r))) for c, r in balls]
        for l in limbs:
            for (a, ra), (b, rb) in zip(l[:-1], l[1:]): [(C.append(np.array(a) * (1 - t) + np.array(b) * t), R.append(ra * (1 - t) + rb * t)) for t in np.linspace(0, 1, 9)]
    C, R = np.array(C, float) * [1 if k < 0 else -1, 1, 1], np.array(R); X = X.copy()
    for _ in range(6): d = X[:, None] - C[None]; g = np.linalg.norm(d, axis=2); m = R + gap - g; j = m.argmax(1); q = np.arange(len(X)); X += d[q, j] / g[q, j][:, None] * np.maximum(m[q, j], 0)[:, None] * .8
    return X
class Shell(actor.Figure):
    """Only the lower legs and shoes of the figure, as glass."""
    def __init__(s, sides="R", power=1., shoe=.5, cut=-.18):
        D = actor.D; super().__init__(D["bones"], D["sole"]); s.names = D["weights"]["names"]; s.heads = np.array([D["bones"][n]["head"] for n in s.names]); V = np.array(D["body"]["v"], float); wi, ww = actor.sparse_(D["weights"]["body"]); g = ghost(power)
        for S in sides:
            k = -1 if S == "R" else 1; ok = (V[:, 0] * k > .02) & (V[:, 2] < cut); F = [q for q in actor.FACES if all(ok[i] for i in q)]; used = np.unique([i for q in F for i in q]); at = -np.ones(len(V), int); at[used] = np.arange(len(used)); me = bpy.data.meshes.new("skin" + S); me.from_pydata(over_bones(V[used], k).tolist(), [], [tuple(int(at[i]) for i in q) for q in F]); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(g); o = link(bpy.data.objects.new("skin" + S, me)); q = o.modifiers.new("sub", "SUBSURF"); q.levels = q.render_levels = 2; s.part(o, wi[used], ww[used])
            import scene
            if shoe: o = scene.shoe_obj("shoe" + S, D["shoes"][S], D["sole"], ghost(shoe, (.95, .55, .22), 0)); o.modifiers.clear(); X = actor.coords(o); ty = D["bones"]["toes." + S]["head"][1]; t = np.clip((ty + .012 - X[:, 1]) / .024, 0, 1); q = s.names; s.part(o, np.tile([q.index("foot." + S), q.index("toes." + S)], (len(X), 1)), np.stack([1 - t, t], 1)); q = o.modifiers.new("sub", "SUBSURF"); q.levels = q.render_levels = 1
