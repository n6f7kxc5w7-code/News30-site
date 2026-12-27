"""Things that fly: turf, clods, drops, dust. Each piece has its own path under
gravity, worked out in the time of the performance, so slow motion is exact."""
import math, bpy, numpy as np
import mat as M, actor
from bl import add
from build import link
def spray(at, t0, place, push, n=200, spread=(1, 1, .8), size=(.004, .02), kind="turf", start=0, seed=1, ground=0., life=9., drag=.6):
    """n pieces that leave `place` at time t0 with speed `push` (m/s) ± spread. at: moments of the frames, as for figures."""
    r = np.random.default_rng(seed); at = np.asarray(at, float); T0 = t0 + r.gamma(1.4, .012, n); P = np.asarray(place, float) + r.normal(0, 1, (n, 3)) * [.05, .05, .004]; V = np.asarray(push, float) * r.gamma(4, .25, n)[:, None] + r.normal(0, 1, (n, 3)) * spread; V[:, 2] = np.abs(V[:, 2]); S = size[0] + (size[1] - size[0]) * r.uniform(0, 1, n) ** (3.2 if kind == "clod" else 1); ax = r.normal(size=(n, 3)); ax /= np.linalg.norm(ax, axis=1, keepdims=True); sp = r.uniform(4, 26, n); an0 = r.uniform(0, 6.3, n)
    if kind == "turf": B = np.array([[-.10, 0, -1], [.10, 0, -1], [.06, .16, .1], [-.06, .16, .1], [0, .05, 1.0]]); F = [(0, 1, 2, 3), (3, 2, 4)]; B = np.repeat(B[None], n, 0) * S[:, None, None]
    elif kind in ("drop", "spark"): q = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, -1]], float); B = q[None] * S[:, None, None]; F = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    elif kind == "fibre":          # a snippet of torn strand: a thin curled ribbon, each its own length and bend
        g = np.linspace(-1, 1, 7); ph = r.uniform(.6, 2.6, (n, 1)); L = S[:, None] * r.uniform(.7, 1.6, (n, 1)); x = np.sin(g[None] * ph) / ph * L; y = (1 - np.cos(g[None] * ph)) / ph * L; w = (.045 + .035 * r.uniform(0, 1, (n, 1))) * L * np.sqrt(1 - .85 * g[None] ** 2); B = np.stack([np.stack([x + dx * w * 0, y + dy * w, dz * w], -1) for dx, dy, dz in ((0, 1, 0), (0, -.5, .87), (0, -.5, -.87))], 2).reshape(n, 21, 3); F = [(i * 3 + j, i * 3 + (j + 1) % 3, (i + 1) * 3 + (j + 1) % 3, (i + 1) * 3 + j) for i in range(6) for j in range(3)]
    else:           # clod: a crumb of soil, no two alike, most of them tiny
        a, b = (g.ravel() for g in np.meshgrid(np.linspace(.001, 3.1406, 9), np.arange(12) * math.pi / 6, indexing="ij")); q = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], 1); F = [(i * 12 + j, i * 12 + (j + 1) % 12, (i + 1) * 12 + (j + 1) % 12, (i + 1) * 12 + j) for i in range(8) for j in range(12)]; lump = sum(np.sin(r.normal(size=(n, 1, 3)) @ q.T[None] * f_ + r.uniform(0, 6.3, (n, 1, 1)))[:, 0] * k_ for f_, k_ in ((1.6, .26), (2.6, .24), (4.4, .19), (7., .13))); B = q[None] * S[:, None, None] * .74 * np.maximum(.25, 1 + lump)[:, :, None] * r.uniform(.45, 1.25, (n, 1, 3))
    m = B.shape[1]; X = np.empty((len(at), n * m, 3), np.float32); hide = np.array([0, 0, -3.])
    for i, t in enumerate(at):
        u = np.maximum(0, t - T0); k = (1 - np.exp(-drag * u)) / drag; p = P + V * k[:, None] + np.array([0, 0, -9.81]) * (.5 * u * u)[:, None]; land = p[:, 2] < ground; tl = (V[:, 2] + np.sqrt(np.maximum(V[:, 2] ** 2 + 2 * 9.81 * (P[:, 2] - ground), 0))) / 9.81; q = np.where(land, tl, u); kk = (1 - np.exp(-drag * q)) / drag; p = np.where(land[:, None], P + V * kk[:, None], p); p[:, 2] = np.where(land, ground + S * .3, p[:, 2]); th = an0 + sp * np.minimum(u, q); c, s = np.cos(th)[:, None, None], np.sin(th)[:, None, None]; A = ax[:, None]; Y = B * c + np.cross(np.broadcast_to(A, B.shape), B) * s + A * (B * A).sum(-1, keepdims=True) * (1 - c)
        gone = (t < T0) | (u > life); X[i] = np.where(gone[:, None, None], hide, Y + p[:, None]).reshape(-1, 3)
    me = bpy.data.meshes.new(kind); me.from_pydata(X[0].tolist(), [], [tuple(i * m + q for q in f) for i in range(n) for f in F]); mt = mats(kind); [me.materials.append(x) for x in mt]; me.polygons.foreach_set("material_index", np.repeat(r.integers(0, len(mt), n), len(F)).astype(np.int32)); me.polygons.foreach_set("use_smooth", [kind != "turf"] * len(me.polygons)); o = link(bpy.data.objects.new(kind, me)); actor.cached(o, X, start - 1); return o
_m = {}
def mats(kind):
    if kind in _m: return _m[kind]
    if kind == "spark": _m[kind] = [M.glow((1, .30, .14), 5., "sparkA"), M.glow((1, .55, .25), 6., "sparkB")]
    elif kind == "fibre":
        _m[kind] = []
        for c, e in (((.80, .30, .20), .5), ((.86, .52, .38), .25), ((.70, .17, .11), .9)): m, nt = M.new("fibre"); M.out(nt, M.bsdf(nt, c, .4, 0, .5, coat=.2, sss=.2, emit=(1, .34, .2, 1), power=e)); _m[kind].append(m)
    elif kind == "drop": m, nt = M.new("drop"); M.out(nt, add(nt, "ShaderNodeMixShader", {0: .35, 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: add(nt, "ShaderNodeBsdfGlossy", {"Roughness": .04}).outputs[0]}).outputs[0]); _m[kind] = [m]
    else:
        cs = [(.045, .11, .025), (.075, .16, .035), (.12, .15, .045)] if kind == "turf" else [(.034, .021, .013), (.054, .034, .021)]; out = []
        for c in cs: m, nt = M.new(kind); g = None if kind == "turf" else M.noise(nt, M.pos(nt), 420, 6, .7); b = M.bsdf(nt, c, .7, 0, .3) if g is None else M.bsdf(nt, M.mix(nt, M.ramp(nt, g, .35, .65), tuple(q * .45 for q in c), tuple(q * 1.5 for q in c)), .92, 0, .2, M.bump(nt, g, .0016, 1.)); M.out(nt, b if kind != "turf" else add(nt, "ShaderNodeMixShader", {0: .3, 1: b, 2: add(nt, "ShaderNodeBsdfTranslucent", {"Color": (*c, 1)}).outputs[0]}).outputs[0]); out.append(m)
        _m[kind] = out
    return _m[kind]
def football():
    """A plain leather ball: pebbled, seams, stripes, laces. No maker's mark."""
    m, nt = M.new("ball"); P = M.pos(nt, "object"); x, y, z = M.xyz(nt, P); A = lambda a: M.math_(nt, "ABSOLUTE", a); lt = lambda a, b: M.math_(nt, "LESS_THAN", a, b); c = M.mix(nt, M.noise(nt, P, 14, 5, .6), (.20, .066, .026, 1), (.115, .034, .014, 1)); c = M.mix(nt, M.mul(nt, M.ramp(nt, M.noise(nt, P, 22, 5), .55, .7), .5), c, (.05, .03, .018, 1)); st = lt(A(M.math_(nt, "SUBTRACT", A(y), .083)), .010); c = M.mix(nt, st, c, (.62, .60, .54, 1)); seam = M.math_(nt, "MINIMUM", A(x), A(z)); sm = M.ramp(nt, seam, .0006, .0022); peb = M.voronoi(nt, P, 420); h = M.plus(nt, M.mul(nt, peb, .5), M.mul(nt, sm, 1.4)); c = M.mix(nt, M.mul(nt, M.inv(nt, sm), .7), c, (.02, .012, .008, 1)); M.out(nt, M.bsdf(nt, c, .42, 0, .5, M.bump(nt, h, .0009, .8), coat=.15))
    n, k = 48, 40; v, f = [], []
    for i in range(k + 1): u = -1 + 2 * i / k; rr = .086 * max(0, 1 - abs(u) ** 2.0) ** .82; v += [(rr * math.cos(2 * math.pi * j / n), u * .142, rr * math.sin(2 * math.pi * j / n)) for j in range(n)]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k) for j in range(n)]; me = bpy.data.meshes.new("ball"); me.from_pydata(v, [], f); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.materials.append(m); o = link(bpy.data.objects.new("ball", me))
    from build import Build
    b = Build("lace", dict(w=M.paint("#d8d2c2", .6, .3, 0, rust=0))); b.pipe("w", [(0, -.048 + .012 * i, .0865 - .0016 * abs(i - 4) ** 1.2 * .4) for i in range(9)], .0022, 8); [b.pipe("w", [(-.013, -.040 + .0114 * i, .0853), (0, -.040 + .0114 * i, .0885), (.013, -.040 + .0114 * i, .0853)], .0021, 8) for i in range(8)]; [setattr(q, "parent", o) for q in b.done()]; o.rotation_mode = "QUATERNION"; return o
def carry(ball, who, S, n, start=0, off=(0, 0, 0)):
    """In the crook of the arm: point in the palm, tail in the elbow, against the ribs."""
    from mathutils import Matrix, Vector
    out = []
    for i in range(-1, n + 1):
        F = who.frames[i + 1]; e, w, k = F["lowerarm01." + S][1], F["wrist." + S][1], F["finger3-1." + S][1]; d = w - e; d /= np.linalg.norm(d); c = F["spine02"][1]; inn = c - (w + e) / 2; inn[2] *= .3; inn = inn - d * (inn @ d); inn /= np.linalg.norm(inn); z = np.cross(inn, d); p = w - d * .055 + inn * .088 + z * .0 + np.array(off); out.append((p, np.stack([np.cross(d, z), d, z], 1)))
    return out
def put(o, poses, start=0):
    from mathutils import Matrix
    last = None
    for i, (p, R) in enumerate(poses):
        q = Matrix(np.asarray(R).tolist()).to_quaternion(); q = -q if last is not None and last.dot(q) < 0 else q; last = q; o.location = p; o.rotation_quaternion = q; o.keyframe_insert("location", frame=start - 1 + i); o.keyframe_insert("rotation_quaternion", frame=start - 1 + i)

def steam(n, fps, eye, sources, t0=0., seed=1, look=(.85, .87, .9), light=.20, name="steam", bank=1., hull=0., ground=.8):
    """Clouds of lit steam: soft cards that always face the camera (thin close to it), each with the
    shading of a round puff. eye(frame): where the camera is. sources: dicts with
    at, push (m/s), spread, size (from, to), life, n, dense."""
    r = np.random.default_rng(seed); P, V, S, L, O, D, Q = [], [], [], [], [], [], []
    for s in sources:
        k = s.get("n", 30); P.append(np.asarray(s["at"], float) + r.normal(0, 1, (k, 3)) * s.get("box", .3)); V.append(np.asarray(s["push"], float) * r.uniform(.6, 1.3, (k, 1)) + r.normal(0, 1, (k, 3)) * s.get("spread", .4)); a, b = s.get("size", (.5, 3)); S.append(np.stack([a * r.uniform(.7, 1.3, k), b * r.uniform(.7, 1.3, k)], 1)); L.append(np.full(k, s.get("life", 4.))); O.append((np.arange(k) + r.uniform(0, 1, k)) / k); D.append(np.full(k, s.get("dense", .5))); Q.append(np.full(k, s.get("rise", 0.)))
    P, V, S, L, O, D, Q = (np.concatenate(x) for x in (P, V, S, L, O, D, Q)); k = len(P); spin = r.uniform(-.25, .25, k); turn = r.uniform(0, 6.28, k); C_ = 8; g_ = np.arange(C_) * 2 * np.pi / C_; w = np.stack([np.cos(g_), np.sin(g_)], 1) * 1.02; X = np.empty((n + 2, k * C_, 3), np.float32)
    for i in range(-1, n + 1):
        t = t0 + i / fps; u = (t / L + O) % 1; sec = u * L; p = P + V * ((1 - np.exp(-.32 * sec)) / .32)[:, None]; p[:, 2] += Q * sec ** 1.3; p[:, 0] += .35 * sec * np.sin(.7 * O * 40); z = S[:, 0] + (S[:, 1] - S[:, 0]) * u ** .85; e = np.asarray(eye(i), float); d = e - p; d /= np.linalg.norm(d, axis=1)[:, None]; a = np.cross([0, 0, 1.], d); a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9; b = np.cross(d, a); g = turn + spin * sec; A_ = a * np.cos(g)[:, None] + b * np.sin(g)[:, None]; B_ = -a * np.sin(g)[:, None] + b * np.cos(g)[:, None]
        X[i + 1] = (p[:, None] + (A_[:, None] * w[None, :, :1] + B_[:, None] * w[None, :, 1:]) * z[:, None, None]).reshape(-1, 3)
    me = bpy.data.meshes.new(name); me.from_pydata(X[0].tolist(), [], [tuple(range(C_ * i, C_ * i + C_)) for i in range(k)]); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.tile((w * .5 + .5).ravel(), k).astype(np.float32))
    for nm, v in (("off", O), ("life", L), ("dense", D), ("id", np.arange(k) * 1.37)): me.attributes.new(nm, "FLOAT", "POINT").data.foreach_set("value", np.repeat(v, C_).astype(np.float32))
    m, nt = M.new(name); F = M.math_; at = lambda q: add(nt, "ShaderNodeAttribute", attribute_name=q).outputs["Fac"]; from lab import clock; T = clock(nt, n, fps, t0); age = F(nt, "FRACT", M.plus(nt, F(nt, "DIVIDE", T, at("life")), at("off"))); q = M.xyz(nt, M.pos(nt, "uv")); x, y = (F(nt, "SUBTRACT", M.mul(nt, q[i], 2), 1) for i in (0, 1)); idv = at("id"); N1 = add(nt, "ShaderNodeTexNoise", {"Vector": M.vec(nt, x, y, M.plus(nt, idv, M.mul(nt, age, .8))), "Scale": 2.4, "Detail": 11, "Roughness": .62, "Distortion": .55}); n1 = N1.outputs[0]
    rr = M.plus(nt, F(nt, "SQRT", M.plus(nt, M.mul(nt, x, x), M.mul(nt, y, y))), M.mul(nt, F(nt, "SUBTRACT", n1, .5), 1.1)); al = M.mul(nt, M.ramp(nt, rr, 1.0, .0), M.ramp(nt, F(nt, "SQRT", M.plus(nt, M.mul(nt, x, x), M.mul(nt, y, y))), 1., .82), M.ramp(nt, add(nt, "ShaderNodeCameraData").outputs[1], .6, 4.5), M.ramp(nt, n1, .34, .74), M.ramp(nt, age, 0, .10), M.math_(nt, "POWER", M.inv(nt, age), 1.5), at("dense"))
    wp = M.xyz(nt, M.pos(nt)); al = M.mul(nt, al, M.ramp(nt, wp[2], 0, ground)) if ground else al          # soft where it meets the ground and the hull
    if hull: al = M.mul(nt, al, M.ramp(nt, F(nt, "SQRT", M.plus(nt, M.mul(nt, wp[0], wp[0]), M.mul(nt, wp[1], wp[1]))), hull, hull + 2.2))
    c3 = M.xyz(nt, N1.outputs[1]); g = lambda a, b: M.plus(nt, M.mul(nt, a, .5 * .75), M.mul(nt, F(nt, "SUBTRACT", b, .5), 1.0), .5); nr = add(nt, "ShaderNodeNormalMap", {"Color": M.vec(nt, g(x, c3[0]), g(y, c3[1]), .80), "Strength": 1.}).outputs[0]
    sh = add(nt, "ShaderNodeAddShader", {0: add(nt, "ShaderNodeBsdfDiffuse", {"Color": (*(q * .26 for q in look), 1), "Normal": nr}).outputs[0], 1: add(nt, "ShaderNodeBsdfTranslucent", {"Color": (*(q * .20 for q in look), 1), "Normal": nr}).outputs[0]}).outputs[0]
    if light: sh = add(nt, "ShaderNodeAddShader", {0: sh, 1: add(nt, "ShaderNodeEmission", {0: (*look, 1), 1: light}).outputs[0]}).outputs[0]
    M.out(nt, add(nt, "ShaderNodeMixShader", {0: al, 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: sh}).outputs[0]); me.materials.append(m); o = link(bpy.data.objects.new(name, me)); actor.cached(o, X, -1); o.visible_shadow = False; return o
