"""Things that fly: turf, clods, drops, dust. Each piece has its own path under
gravity, worked out in the time of the performance, so slow motion is exact."""
import math, bpy, numpy as np
import mat as M, actor
from bl import add
from build import link
def spray(at, t0, place, push, n=200, spread=(1, 1, .8), size=(.004, .02), kind="turf", start=0, seed=1, ground=0., life=9., drag=.6):
    """n pieces that leave `place` at time t0 with speed `push` (m/s) ± spread. at: moments of the frames, as for figures."""
    r = np.random.default_rng(seed); at = np.asarray(at, float); T0 = t0 + r.gamma(1.4, .012, n); P = np.asarray(place, float) + r.normal(0, 1, (n, 3)) * [.05, .05, .004]; V = np.asarray(push, float) * r.gamma(4, .25, n)[:, None] + r.normal(0, 1, (n, 3)) * spread; V[:, 2] = np.abs(V[:, 2]); S = r.uniform(*size, n) ; ax = r.normal(size=(n, 3)); ax /= np.linalg.norm(ax, axis=1, keepdims=True); sp = r.uniform(4, 26, n); an0 = r.uniform(0, 6.3, n)
    if kind == "turf": B = np.array([[-.10, 0, -1], [.10, 0, -1], [.06, .16, .1], [-.06, .16, .1], [0, .05, 1.0]]); F = [(0, 1, 2, 3), (3, 2, 4)]; B = np.repeat(B[None], n, 0) * S[:, None, None]
    elif kind in ("drop", "spark"): q = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, -1]], float); B = q[None] * S[:, None, None]; F = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    else:           # clod: a lumpy ball
        q = []; [q.append((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a))) for a in (0.001, .8, 1.6, 2.4, 3.14) for b in np.arange(6) * math.pi / 3]; q = np.array(q); F = [(i * 6 + j, i * 6 + (j + 1) % 6, (i + 1) * 6 + (j + 1) % 6, (i + 1) * 6 + j) for i in range(4) for j in range(6)]; B = q[None] * S[:, None, None] * r.uniform(.6, 1.25, (n, len(q), 1))
    m = B.shape[1]; X = np.empty((len(at), n * m, 3), np.float32); hide = np.array([0, 0, -3.])
    for i, t in enumerate(at):
        u = np.maximum(0, t - T0); k = (1 - np.exp(-drag * u)) / drag; p = P + V * k[:, None] + np.array([0, 0, -9.81]) * (.5 * u * u)[:, None]; land = p[:, 2] < ground; tl = (V[:, 2] + np.sqrt(np.maximum(V[:, 2] ** 2 + 2 * 9.81 * (P[:, 2] - ground), 0))) / 9.81; q = np.where(land, tl, u); kk = (1 - np.exp(-drag * q)) / drag; p = np.where(land[:, None], P + V * kk[:, None], p); p[:, 2] = np.where(land, ground + S * .3, p[:, 2]); th = an0 + sp * np.minimum(u, q); c, s = np.cos(th)[:, None, None], np.sin(th)[:, None, None]; A = ax[:, None]; Y = B * c + np.cross(np.broadcast_to(A, B.shape), B) * s + A * (B * A).sum(-1, keepdims=True) * (1 - c)
        gone = (t < T0) | (u > life); X[i] = np.where(gone[:, None, None], hide, Y + p[:, None]).reshape(-1, 3)
    me = bpy.data.meshes.new(kind); me.from_pydata(X[0].tolist(), [], [tuple(i * m + q for q in f) for i in range(n) for f in F]); mt = mats(kind); [me.materials.append(x) for x in mt]; me.polygons.foreach_set("material_index", np.repeat(r.integers(0, len(mt), n), len(F)).astype(np.int32)); me.polygons.foreach_set("use_smooth", [kind != "turf"] * len(me.polygons)); o = link(bpy.data.objects.new(kind, me)); actor.cached(o, X, start - 1); return o
_m = {}
def mats(kind):
    if kind in _m: return _m[kind]
    if kind == "spark": _m[kind] = [M.glow((1, .42, .20), 14., "sparkA"), M.glow((1, .75, .45), 20., "sparkB")]
    elif kind == "drop": m, nt = M.new("drop"); M.out(nt, add(nt, "ShaderNodeMixShader", {0: .35, 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: add(nt, "ShaderNodeBsdfGlossy", {"Roughness": .04}).outputs[0]}).outputs[0]); _m[kind] = [m]
    else:
        cs = [(.045, .11, .025), (.075, .16, .035), (.12, .15, .045)] if kind == "turf" else [(.055, .032, .018), (.085, .052, .030)]; out = []
        for c in cs: m, nt = M.new(kind); b = M.bsdf(nt, c, .7, 0, .3); M.out(nt, b if kind != "turf" else add(nt, "ShaderNodeMixShader", {0: .3, 1: b, 2: add(nt, "ShaderNodeBsdfTranslucent", {"Color": (*c, 1)}).outputs[0]}).outputs[0]); out.append(m)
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
