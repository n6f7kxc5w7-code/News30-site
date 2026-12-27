"""Bodies for the high-quality renders: skin, cloth and hair worked out per
frame and written to a cache, so everything on a figure can lag, swing and fold.

  Runner(sc, look)            the Runner, exactly as scene.figure dresses him
  Person("m3", dye="#335")    a background person (assets/people)
  who.act(take, at, start)    take(moments) → bones per moment; at: the moment each
                              frame shows, with one extra before and after
"""
import os, sys, json, gzip, struct, tempfile
import numpy as np, bpy
from scipy import sparse
import scipy.sparse.linalg
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); sys.path[:0] = [HERE, UP]
import scene, outfits, mat as M
from rig import Puppet, Skin, sparse as sparse_
from bl import add, math_, srgb
D = json.load(gzip.open(os.path.join(UP, "assets", "mannequin.json.gz"))); PEOPLE = os.path.join(UP, "assets", "people")
FACES = [tuple(q) for q in D["body"]["f"]]          # all of him: dressing takes away what clothes cover
CACHE = os.environ.get("HQ_CACHE") or tempfile.mkdtemp(prefix="hqcache"); _n = [0]
CACHE = os.path.join(CACHE, "p%d" % os.getpid()); os.makedirs(CACHE, exist_ok=True)         # two renders on one machine never share files
import atexit, shutil; atexit.register(lambda: shutil.rmtree(CACHE, ignore_errors=True))
def fresh():
    """Forget the figures of the last shot."""
    MUD[0] = 0.
    [os.remove(os.path.join(CACHE, f)) for f in os.listdir(CACHE)]
scene.secondary = lambda *a, **k: None                  # replaced by what is below
outfits.Tailor.body_faces = lambda s: [f for f in s.F if min(s.covered[i] for i in f) < .05]      # more body under the edges: cloth moves now

def pc2(path, X, first):
    with open(path, "wb") as f: f.write(struct.pack("<12siiffi", b"POINTCACHE2\0", 1, X.shape[1], float(first), 1.0, X.shape[0])); f.write(X.astype("<f4").tobytes())
def cached(o, X, first):
    """The mesh follows these positions, frame by frame."""
    _n[0] += 1; p = os.path.join(CACHE, "%05d.pc2" % _n[0]); pc2(p, X, first); m = o.modifiers.new("cache", "MESH_CACHE"); m.cache_format = "PC2"; m.filepath = p; m.frame_start = first; m.interpolation = "LINEAR"; m.deform_mode = "OVERWRITE"; m.forward_axis, m.up_axis = "POS_Y", "POS_Z"
    while o.modifiers[0] != m: bpy.ops.object.modifier_move_up({"object": o}, modifier=m.name) if False else o.modifiers.move(len(o.modifiers) - 1, 0)
    return m
def apply(o, *mods):
    bpy.context.view_layer.objects.active = o
    for m in mods: bpy.ops.object.modifier_apply(modifier=m)
def coords(o): v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); return v.reshape(-1, 3).astype(float)
def weights(o, k=5):
    n = len(o.data.vertices); wi, ww = np.zeros((n, k), np.int32), np.zeros((n, k))
    for i, v in enumerate(o.data.vertices):
        for j, g in enumerate(sorted(v.groups, key=lambda g: -g.weight)[:k]): wi[i, j], ww[i, j] = g.group, g.weight
    return wi, ww
def edges(o): e = np.empty(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get("vertices", e); return e.reshape(-1, 2)
def attr(o, n): a = np.empty(len(o.data.vertices), np.float32); o.data.attributes[n].data.foreach_get("value", a); return a.astype(float)
def tris(o): o.data.calc_loop_triangles(); t = np.empty(len(o.data.loop_triangles) * 3, np.int32); o.data.loop_triangles.foreach_get("vertices", t); return t.reshape(-1, 3)
def normals(X, T, n):
    N = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); out = np.stack([np.bincount(T.ravel(), np.repeat(N[:, j], 3), n) for j in range(3)], 1); return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)
def cotan(X, T):
    """The mesh as a sheet: stiffness that does not care how the triangles lie, and area per point."""
    n = len(X); W = sparse.csr_matrix((n, n)); ar = np.linalg.norm(np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]), axis=1); ar = np.maximum(ar, 1e-8)
    for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)): u, v = X[T[:, a]] - X[T[:, c]], X[T[:, b]] - X[T[:, c]]; k = np.clip((u * v).sum(1) / ar, .02, 6); i, j = T[:, a], T[:, b]; W = W + sparse.csr_matrix((np.concatenate([k, k]), (np.concatenate([i, j]), np.concatenate([j, i]))), (n, n))
    return (sparse.diags(np.asarray(W.sum(1)).ravel()) - W).tocsr(), np.maximum(np.bincount(T.ravel(), np.repeat(ar / 6, 3), n), 1e-9)
def seal(bm, big=.22):
    """Closes slits; openings for neck, arms, legs and waist are the long edges and stay."""
    import bmesh
    left = {e for e in bm.edges if e.is_boundary}; todo = []
    while left:
        st = [left.pop()]; c = [st[0]]
        while st:
            for v in st.pop().verts:
                for e in v.link_edges:
                    if e in left: left.remove(e); st.append(e); c.append(e)
        if sum(e.calc_length() for e in c) < big: todo += c
    if todo: bmesh.ops.holes_fill(bm, edges=todo, sides=0)
    f = [f for f in bm.faces if len(f.verts) > 4]
    if f: bmesh.ops.triangulate(bm, faces=f)
def iron(bm, c=(0, .355), r=(.155, .115)):
    """The front of a shirt is one sheet y(x, z): slits are closed, and every point of the middle laid on it."""
    import bmesh
    from scipy.interpolate import RBFInterpolator
    e_ = lambda v: ((v.co.x - c[0]) / r[0]) ** 2 + ((v.co.z - c[1]) / r[1]) ** 2; mid = [v for v in bm.verts if v.co.y < -.02 and e_(v) < 1.1]; sl = [e for e in bm.edges if e.is_boundary and all(v.co.y < -.02 and e_(v) < 1.1 for v in e.verts)]
    print("[hq] shirt: %d points on the chest, %d open edges" % (len(mid), len(sl)))
    if sl: bmesh.ops.remove_doubles(bm, verts=list({v for e in sl for v in e.verts}), dist=.0045); seal(bm)
    bm.normal_update(); mid = [v for v in bm.verts if v.co.y < -.02 and e_(v) < 1.1 and not v.is_boundary]; ring = np.array([v.co[:] for v in bm.verts if v.co.y < -.02 and 1. <= e_(v) < 1.8 and v.normal.y < -.25])
    if len(ring) < 60 or not mid: return
    q = ring[np.random.default_rng(1).permutation(len(ring))[:600]]; f = RBFInterpolator(q[:, [0, 2]], q[:, 1], kernel="thin_plate_spline", smoothing=1e-4)
    for _ in range(40): bmesh.ops.smooth_vert(bm, verts=mid, factor=.5, use_axis_x=True, use_axis_y=False, use_axis_z=True)
    w = np.clip((1.1 - np.array([e_(v) for v in mid])) / .35, 0, 1); w = w * w * (3 - 2 * w); y = f(np.array([(v.co.x, v.co.z) for v in mid]))
    for v, a, b in zip(mid, w, y): v.co.y += a * (b - v.co.y)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
def even_(o, faces, wi, ww, names):
    """New, even squares over the same cloth; everything the points knew is carried over. → its weights"""
    from mathutils.bvhtree import BVHTree
    X0, T0 = coords(o), tris(o); W0 = np.zeros((len(X0), len(names))); [np.add.at(W0, (np.arange(len(X0)), wi[:, k]), ww[:, k]) for k in range(wi.shape[1])]; at = {}
    for t in o.data.attributes:
        if t.domain == "POINT" and t.data_type in ("FLOAT", "FLOAT_VECTOR") and t.name != "position" and not t.name.startswith("."): d = 1 if t.data_type == "FLOAT" else 3; v = np.empty(len(X0) * d, np.float32); t.data.foreach_get("value" if d == 1 else "vector", v); at[t.name] = (t.data_type, v.reshape(-1, d))
    mats = list(o.data.materials); bv = BVHTree.FromPolygons([tuple(p) for p in X0], [tuple(int(i) for i in t) for t in T0]); bpy.context.view_layer.objects.active = o; [q.select_set(False) for q in bpy.context.selected_objects]; o.select_set(True)
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008); seal(bm); bm.to_mesh(o.data); bm.free()
    bpy.ops.object.quadriflow_remesh(use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=True, smooth_normals=True, mode="FACES", target_faces=faces, seed=1); import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0012); seal(bm); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if o.name.split(".")[0] in ("jersey", "tee", "shirt"): iron(bm)
    for _ in range(3): bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(o.data); bm.free(); X = coords(o); T1 = tris(o); N0, N1 = normals(X0, T0, len(X0)), normals(X, T1, len(X)); near = [bv.find_nearest(p)[2] for p in X[::40]]
    if np.mean([N0[T0[f][0]] @ n for f, n in zip(near, N1[::40])]) < 0: o.data.flip_normals()
    B = np.empty((len(X), 3)); I = np.empty((len(X), 3), int)
    for i, p in enumerate(X): q, _, f, _ = bv.find_nearest(p); t = T0[f]; I[i] = t; u, v = X0[t[1]] - X0[t[0]], X0[t[2]] - X0[t[0]]; r = np.array(q) - X0[t[0]]; uu, uv, vv, ru, rv = u @ u, u @ v, v @ v, r @ u, r @ v; de = max(uu * vv - uv * uv, 1e-18); b, c = (vv * ru - uv * rv) / de, (uu * rv - uv * ru) / de; B[i] = np.clip((1 - b - c, b, c), 0, 1)
    B /= B.sum(1, keepdims=True); mix = lambda v: (v[I] * B[..., None]).sum(1)
    for nm, (ty, v) in at.items(): old = o.data.attributes.get(nm); old and o.data.attributes.remove(old); o.data.attributes.new(nm, ty, "POINT").data.foreach_set("value" if ty == "FLOAT" else "vector", mix(v).astype(np.float32).ravel())
    if len(o.data.materials) == 0: [o.data.materials.append(m) for m in mats]
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); o["clean"] = 1; W = Smooth(edges(o), len(X), 7)(mix(W0)); k = np.argsort(-W, 1)[:, :6]; w = np.take_along_axis(W, k, 1); return k.astype(np.int32), w / w.sum(1, keepdims=True)
_EV = {}
def even(o, faces, wi, ww, names, key):
    """even_(), worked out once for each piece of clothing."""
    if key not in _EV:
        k, w = even_(o, faces, wi, ww, names); at = [(t.name, t.data_type, np.empty(len(o.data.vertices) * (1 if t.data_type == "FLOAT" else 3), np.float32)) for t in o.data.attributes if t.domain == "POINT" and t.data_type in ("FLOAT", "FLOAT_VECTOR") and t.name != "position" and not t.name.startswith(".")]
        for n, ty, v in at: o.data.attributes[n].data.foreach_get("value" if ty == "FLOAT" else "vector", v)
        _EV[key] = (coords(o), [tuple(p.vertices) for p in o.data.polygons], at, k, w); return k, w
    X, F, at, k, w = _EV[key]; mats = list(o.data.materials); me = bpy.data.meshes.new(o.name); me.from_pydata(X.tolist(), [], F); [me.materials.append(m) for m in mats]; me.polygons.foreach_set("use_smooth", [True] * len(F))
    for n, ty, v in at: me.attributes.new(n, ty, "POINT").data.foreach_set("value" if ty == "FLOAT" else "vector", v)
    o.data = me; o["clean"] = 1; return k.copy(), w.copy()
class Smooth:
    """The soft joints the figure always had."""
    def __init__(s, E, n, it=8): i = np.concatenate([E[:, 0], E[:, 1]]); j = np.concatenate([E[:, 1], E[:, 0]]); A = sparse.csr_matrix((np.ones(len(i)), (i, j)), (n, n)); d = np.maximum(np.asarray(A.sum(1)).ravel(), 1); s.L = sparse.diags(1 / d) @ A; s.it = it
    def __call__(s, X):
        for _ in range(s.it): X = X + .5 * (s.L @ X - X)
        return X
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

class Cloth:
    """Cloth that hangs on a moving body: keeps its lengths, has weight and drag,
    and may leave its place on the skin by at most `free` (metres), never inwards."""
    def __init__(s, X0, E, T, free, inward=.007, slack=.035):
        s.n = len(X0); d = {}; s.T = T
        for a, b, c in T:         # shear and bending: the far corners of neighbouring triangles
            for p, q, r in ((a, b, c), (b, c, a), (c, a, b)): d.setdefault((min(p, q), max(p, q)), []).append(r)
        far = np.array([v for v in d.values() if len(v) == 2]); s.E = np.concatenate([E, far]); s.st = np.concatenate([np.full(len(E), 1.), np.full(len(far), .35)]); fr = np.asarray(free, float); s.free = fr[:, None]; s.inw = np.minimum(inward, fr)
        s.l = np.linalg.norm(X0[s.E[:, 0]] - X0[s.E[:, 1]], axis=1) * (1 + slack * np.minimum(1, fr[s.E].min(1) / .01)); m = len(s.E); w = (fr > 1e-4).astype(float); s.w = w; wa, wb = w[s.E[:, 0]], w[s.E[:, 1]]; sw = np.maximum(wa + wb, 1e-9); s.ka, s.kb = wa / sw, wb / sw
        cnt = np.bincount(s.E.ravel(), minlength=s.n); s.S = sparse.diags(1.6 / np.maximum(cnt, 1)) @ sparse.csr_matrix((np.concatenate([s.ka, -s.kb]), (np.concatenate([s.E[:, 0], s.E[:, 1]]), np.concatenate([np.arange(m)] * 2))), (s.n, m)); s.x = None
    def go(s, P0, P1, dt, rng):
        """One stretch of time: the body goes from P0 to P1. → the cloth"""
        k = max(1, int(np.ceil(dt * 160)))
        if s.x is None: s.x, s.v = P0.copy(), np.zeros_like(P0)
        h = dt / k
        for q in range(1, k + 1):
            P = P0 + (P1 - P0) * q / k; N = normals(P, s.T, s.n); old = s.x; vn = (s.v * N).sum(1, keepdims=True); gust = 1 + .5 * np.sin(old[:, :1] * 9 + old[:, 2:] * 13 + s.v[:, 1:2] * 3); a = np.array([0, 0, -9.81]) - np.clip(vn * np.abs(vn) * 5.5 + vn * 3, -160, 160) * N * gust
            x = old + s.v * h * (1 - 1.2 * h) + a * h * h; x = np.where(s.w[:, None] > 0, x, P)
            for _ in range(9):
                d = x[s.E[:, 0]] - x[s.E[:, 1]]; L = np.linalg.norm(d, axis=1); c = (s.l - L) * s.st; c = np.where(c > 0, c * .22, c); x = x + s.S @ (d * (c / np.maximum(L, 1e-9))[:, None])      # folds easily, hardly stretches
                r = x - P; inn = (r * N).sum(1); r = r + N * np.maximum(0, -s.inw - inn)[:, None]; g = np.linalg.norm(r, axis=1, keepdims=True); r = r * np.minimum(1, s.free / np.maximum(g, 1e-9)); x = P + r
            s.v = (x - old) / h; s.x = x
        return s.x
class Swing:
    """Hair: every point on its own little spring."""
    def __init__(s, w, hz=3.6, z=.26, most=.05): s.w, s.k, s.c, s.m, s.x = w[:, None], (2 * np.pi * hz) ** 2, 4 * np.pi * hz * z, most, None
    def go(s, P0, P1, dt, rng):
        if s.x is None: s.x, s.v = P0.copy(), (P1 - P0) / dt
        k = max(1, int(np.ceil(dt * 240))); h = dt / k
        for q in range(1, k + 1): P = P0 + (P1 - P0) * q / k; V = (P1 - P0) / dt; s.v = s.v + ((P - s.x) * s.k + (V - s.v) * s.c - s.v * .8) * h; s.x = s.x + s.v * h
        d = (s.x - P1) * s.w; g = np.linalg.norm(d, axis=1, keepdims=True); return P1 + d * np.tanh(g / s.m) * s.m / np.maximum(g, 1e-9)

class Tail:
    """A ponytail: hangs from its tie whatever the head does, swings late, slides over the head and never through it."""
    still = True
    def __init__(s, X, hair, hz=1.5, z=.30):
        s.X = X; s.i = np.array([i for i in hair if X[i, 1] > .042 and X[i, 2] < .86]); s.cap = np.array([i for i in hair if X[i, 1] < .03 and X[i, 2] > .78]); s.r0 = np.array([0, .062, .838]); s.c0 = np.array([0, -.022, .825]); s.o = X[s.i] - s.r0; s.L = np.linalg.norm(s.o, axis=1); s.w = step(.0, .085, s.L)[:, None]; s.d0 = s.o[s.L > .15].mean(0); s.d0 /= np.linalg.norm(s.d0); s.k, s.c, s.d = (2 * np.pi * hz) ** 2, 4 * np.pi * hz * z, None
    def go(s, P0, P1, dt, rng):
        A0, B0 = s.X[s.cap], P1[s.cap]; a, b = A0.mean(0), B0.mean(0); U, _, V = np.linalg.svd((A0 - a).T @ (B0 - b)); R = (V.T * [1, 1, np.sign(np.linalg.det(V.T @ U.T))]) @ U.T; w3 = lambda p: (p - a) @ R.T + b
        root, c = w3(s.r0), w3(s.c0); own = R @ s.d0; side = R @ np.array([1., 0, 0]); lean = np.clip(1 - own @ [0, 0, -1.], 0, 1.); to = np.array([0, 0, -1.]) + side * .55 * lean + own * .12; to /= np.linalg.norm(to); acc = np.zeros(3) if s.d is None else np.clip((root - s.root) / dt - s.vr, -1.2, 1.2) * .10
        if s.d is None: s.d, s.v, s.vr = to.copy(), np.zeros(3), np.zeros(3)
        else:
            s.vr = (root - s.root) / dt; s.v -= acc * 2 * np.pi * 1.5; n = max(1, int(np.ceil(dt * 240)))
            for _ in range(n): s.v += ((to - s.d) * s.k - s.v * s.c) * dt / n; s.d = s.d + s.v * dt / n; s.d /= np.linalg.norm(s.d)
        s.root = root; x = np.cross(own, s.d); q = float(own @ s.d); K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); T = np.eye(3) + K + K @ K / max(1 + q, .15); o = s.o @ R.T; Y = root + o * (1 - s.w) + (o @ T.T) * s.w
        e = Y - c; g = np.linalg.norm(e, axis=1, keepdims=True); need = .100 + .030 * s.w * (np.random.default_rng(5).uniform(0, 1, (len(e), 1))); Y = c + e / np.maximum(g, 1e-6) * np.maximum(g, need * s.w + g * (1 - s.w)); out = P1.copy(); out[s.i] = Y; return out
class Folds:
    """Folds in clothes: they fan out from the armpits, gather where a shirt is
    tucked in, stack up at a bent elbow, knee or hip, and come and go with the movement."""
    def __init__(s, X, bones, kind, amp=1.):
        s.P = []; h = lambda b: np.array(bones[b]["head"], float); r = np.random.default_rng(7); x, y, z = X.T
        w = lambda k, a, b: sum(np.sin(a * (r.uniform(.6, 1.6) * k) + b * (r.uniform(.6, 1.6) * k) + r.uniform(0, 6.3)) for _ in range(4)) / 2.2          # a soft random field
        fold = lambda u: (.5 + .5 * np.sin(u)) ** 2.4 - .3; add_ = lambda f, k: s.P.append((f * amp * 1.9, k))
        if kind == "top":
            th = np.arctan2(x, -y); s_ = th * .15; tr = step(.21, .15, np.abs(x)) if False else step(.215, .165, np.abs(x))
            for m, S in ((1, "L"), (-1, "R")):
                sh = h("upperarm01." + S); el = h("lowerarm01." + S)
                for front in (1, -1):
                    side = step(-.02, .05, -y * front); c = np.array([m * 1.25 * .15 if front > 0 else m * 1.9 * .15, sh[2] - .085]); dx, dz = s_ - c[0], z - c[1]; dx = np.where(front < 0, (np.where(th * m < 0, th + m * 2 * np.pi, th)) * .15 - c[0], dx); d = np.hypot(dx, dz); ph = np.arctan2(dz, -m * front * dx if front > 0 else m * dx); q = fold(ph * 8.5 + w(9, s_, z) * 1.1 + 1.3 * m) * step(.03, .10, d) * step(.36, .13, d) * side * tr * (.65 + .35 * w(8, s_, z)); add_(.0062 * q, ("fan", S))
                ax = el - sh; L = np.linalg.norm(ax); ax /= L; t = (X - sh) @ ax / L; rad = X - sh - ((X - sh) @ ax)[:, None] * ax; an = np.arctan2(rad[:, 1], rad[:, 2]); on = step(.12, .3, t) * step(.185, .205, np.abs(x)); add_(.0042 * fold(t * 21 + 1.6 * np.sin(an + m) + w(6, an * .1, t * .2)) * on * step(1.02, .8, t), ("elbow", S))
                # The sleeve itself: loose cloth hangs in slanting folds from the top of the shoulder, and is dragged into long ones when the arm goes forward or up.
                sl = step(.135, .185, x * m) * step(-.30, -.05, t) * step(1.0, .78, t); add_(.0040 * fold(t * 15 + 1.9 * an * m + w(7, an * .12, t * .25) * 1.5) * sl * (.6 + .4 * w(6, an * .1, t * .3)), None); add_(.0066 * fold(t * 8.5 - 2.6 * an * m + w(6, an * .12, t * .25) * 1.3 + 1.1) * sl * step(.95, .55, t), ("lift", S))
            g = np.exp(-((z - .135) / .055) ** 2) * tr; add_(.0050 * fold(th * 19 + w(5, th * .3, z) * 1.6) * g * step(.100, .135, z) * (.6 + .4 * w(6, th * .3, 0 * z)), None)
            d_ = np.hypot(s_, (z - .60) * .92); add_(.0066 * fold(d_ * 86 + w(7, s_, z) * 1.6) * step(.13, .19, d_) * step(.40, .27, d_) * step(.0, .05, -y) * tr * (.55 + .45 * w(9, s_, z * .5)), ("swag",))          # folded over, the front of the shirt hangs in curves under the collar
            u = z + .10 * np.sin(th * 1.0 + .6); add_(.0058 * fold(u * 74 + w(7, s_, z) * 1.5) * np.exp(-((z - .24) / .075) ** 2) * tr * (.5 + .5 * w(7, s_, z * .4)), ("curl",)); u = z * .8 + s_ * .62; add_(.0064 * fold(u * 72 + w(8, s_, z)) * np.exp(-((z - .27) / .10) ** 2) * tr * (.55 + .45 * w(8, s_, z)), ("twist", 1)); u = z * .8 - s_ * .62; add_(.0064 * fold(u * 72 + w(8, s_, z) + 2) * np.exp(-((z - .27) / .10) ** 2) * tr * (.55 + .45 * w(8, s_, z)), ("twist", -1))
        else:
            for m, S in ((1, "L"), (-1, "R")):
                hp, kn, an_ = h("upperleg01." + S), h("lowerleg01." + S), h("foot." + S); on = step(-.012, .02, x * m); th = np.arctan2(x - kn[0], -(y - kn[1])); back = .35 + .65 * step(.1, -.7, np.cos(th)); dz = z - kn[2]
                add_(.0050 * fold(dz * 88 + 1.2 * np.cos(th) + w(9, th * .06, dz) * 1.4) * np.exp(-(dz / .085) ** 2) * on * back, ("knee", S)); add_(.0020 * fold(dz * 62 + .9 * np.sin(th * 2) + w(9, th * .06, dz) * 2) * np.exp(-(dz / .13) ** 2) * on, None)
                c = np.array([m * .03, hp[2] - .045]); dx, dy = x - c[0], z - c[1]; d = np.hypot(dx, dy); ph = np.arctan2(dy, dx * m); add_(.0058 * fold(ph * 9 + w(8, x, z) * 1.2) * step(.03, .08, d) * step(.24, .09, d) * on * step(-.01, .04, -y), ("hip", S))
    def __call__(s, X, N, F):
        u = lambda v: v / max(np.linalg.norm(v), 1e-9); R = F["root"][0].T @ F["spine01"][0]; tw = np.degrees(np.arctan2(R[1, 0], R[0, 0])); cu = np.degrees(np.arctan2(R[2, 1], R[2, 2])); d = 0
        for f, k in s.P:
            if k is None: w = 1.
            elif k[0] == "twist": w = .25 + np.clip(k[1] * tw / 22, 0, 1.1)
            elif k[0] == "swag": w = np.clip((abs(cu) - 6) / 24, 0, 1.2)
            elif k[0] == "curl": w = .25 + np.clip(abs(cu) / 24, 0, 1.9)
            elif k[0] == "lift": a = u(F["lowerarm01." + k[1]][1] - F["upperarm01." + k[1]][1]); w = .15 + .95 * np.clip(np.arccos(np.clip(-(F["spine01"][0].T @ a)[2], -1, 1)) / 1.2, 0, 1)
            elif k[0] == "fan": a = u(F["lowerarm01." + k[1]][1] - F["upperarm01." + k[1]][1]); w = .5 + 1.15 * np.clip(np.arccos(np.clip(-(F["spine01"][0].T @ a)[2], -1, 1)) / 1.5, 0, 1)
            else: q, b, e = {"elbow": ("upperarm01.", "lowerarm01.", "wrist."), "knee": ("upperleg01.", "lowerleg01.", "foot."), "hip": ("spine05", "upperleg01.", "lowerleg01.")}[k[0]]; p = lambda n: F[n + k[1] if n.endswith(".") else n][1]; a = np.arccos(np.clip(u(p(b) - p(q)) @ u(p(e) - p(b)), -1, 1)); w = .2 + 1.0 * np.clip(a / 1.7, 0, 1)
            d = d + f * w
        return X + N * d[:, None]
class Figure:
    def __init__(s, bones, sole): s.pup = Puppet(bones, sole); s.parts = []; s.objs = []; s.frames = None
    def trunk(s, V, wi, ww, c, r):
        """Points that may touch the ground when he lies: not hands, feet or shins."""
        ok = np.array([n.startswith(("spine", "root", "pelvis", "neck", "head", "clav", "should", "upperleg", "upperarm", "breast")) for n in s.names]); k = np.where((ww * ok[wi]).sum(1) / np.maximum(ww.sum(1), 1e-9) > .95)[0][::9]; a = np.random.default_rng(0).normal(size=(60, 3)); h = c + a / np.linalg.norm(a, axis=1, keepdims=True) * r; hb = np.zeros((60, wi.shape[1]), int); hb[:] = s.names.index("head"); hw = np.zeros((60, wi.shape[1])); hw[:, 0] = 1
        s.pup.trunk = Skin(np.concatenate([V[k], h]), np.concatenate([wi[k], hb]), np.concatenate([ww[k], hw]), s.names, s.heads)
    def part(s, o, wi, ww, smooth=0, sim=None): s.parts.append(dict(o=o, skin=Skin(coords(o), wi, ww, s.names, s.heads), sm=Smooth(edges(o), len(o.data.vertices), smooth) if smooth else None, sim=sim)); s.objs.append(o)
    def act(s, take, at, start=0, pre=.45, relax=True):
        """Works out every frame. at[0] is the frame before `start`."""
        at = np.asarray(at, float); lead = at[0] - np.arange(int(pre * 60), 0, -1) / 60 if pre else np.zeros(0); full = np.concatenate([lead, at]); T, keep = [full[0]], []
        for a, b in zip(full[:-1], full[1:]): k = max(1, int(np.ceil(abs(b - a) * 72))); T += list(a + (b - a) * np.arange(1, k + 1) / k); keep.append(len(T) - 1)
        keep = keep[len(lead) - 1:] if len(lead) else [0] + keep; T = np.array(T); F = take(T); s.frames = [F[i] for i in keep]; ks = set(keep); first = start - 1
        for p in s.parts:
            rng = np.random.default_rng(1); sim, out, last = p["sim"], [], None
            for i, f in enumerate(F):
                if sim is None and i not in ks: continue
                X = p["skin"](f); X = p["sm"](X) if p["sm"] else X
                if sim is not None and last is not None: Y = sim.go(last, X, max(T[i] - T[i - 1], 1e-4), rng)
                else: Y = sim.go(X, X, 1 / 72, rng) if getattr(sim, "still", False) else X
                last = X
                if i in ks:
                    if p.get("heal"): i_, b_, lu, Ab = p["heal"]; Y = Y.copy(); Y[i_] = lu.solve(-(Ab @ Y[b_]))
                    if p.get("folds"): Y = p["folds"](Y, normals(Y, p["tri"], len(Y)), f)
                    out.append(Y)
            if sim is not None: sim.x = sim.d = None
            if getattr(s, "stands", False):          # shoes differ per person: whoever stands, stands on the ground
                if p is s.parts[0]: s.up_ = -float(np.percentile([y[:, 2].min() for y in out], 10)); s.up_ = s.up_ if abs(s.up_) < .06 else 0.
                out = [y + [0, 0, s.up_] for y in out]
            cached(p["o"], np.stack(out).astype(np.float32), first)
        return s
    def bone(s, name, i): R, p = s.frames[i + 1][name]; return R, p     # frame i of the shot
    def hide(s, a, b, end):
        """Only there from frame a up to b."""
        for o in s.objs:
            for f, h in ((a - 1, True), (a, False), (b, True)):
                if f < 0 or f > end: continue
                o.hide_render = h; o.keyframe_insert("hide_render", frame=f)

FREE = {"jersey": .040, "tee": .034, "pants": .020, "shorts": .034, "trousers": .026, "overall": .026, "jacket": .018, "shirt": .012, "suit": .022, "coat": .04, "gown": .05}
def drape(X, X1, neck, torso):
    """A shirt spans the hollows of a chest and hangs from its highest parts: every
    height is the taut outline round the body, and that outline changes slowly."""
    from scipy.ndimage import gaussian_filter, maximum_filter1d
    from scipy.interpolate import LinearNDInterpolator, RegularGridInterpolator
    from scipy.spatial import ConvexHull
    zc = np.linspace(X[:, 2].min(), X[:, 2].max(), 30); yc = lambda z: np.interp(z, zc, np.convolve(np.pad([np.mean(X[(np.abs(X[:, 2] - q) < .04) & (np.abs(X[:, 0]) < .12), 1]) for q in zc], 2, "edge"), np.ones(5) / 5, "valid"))
    q = torso > .6; dx, dy = X[:, 0], X[:, 1] - yc(X[:, 2]); th, r = np.arctan2(dy, dx), np.hypot(dx, dy); TH = np.linspace(-np.pi, np.pi, 145)[:-1]; Z = np.linspace(X[q, 2].min(), X[q, 2].max(), 70); P = np.concatenate([np.stack([th[q] + k * 2 * np.pi, X[q, 2] * 6], 1) for k in (-1, 0, 1)]); f = LinearNDInterpolator(P, np.tile(r[q], 3)); G = f(*np.meshgrid(TH, Z * 6)); col = np.nanmean(G, 1, keepdims=True); G = np.where(np.isnan(G), col, G); R = G.copy()
    for i in range(len(Z)):
        p = np.stack([np.cos(TH), np.sin(TH)], 1) * G[i][:, None]; h = ConvexHull(p); n = h.equations; R[i] = np.min(np.where(np.stack([np.cos(TH), np.sin(TH)], 1) @ n[:, :2].T > 1e-6, -n[:, 2] / np.maximum(np.stack([np.cos(TH), np.sin(TH)], 1) @ n[:, :2].T, 1e-6), 9), 1)
    pad = lambda g: np.concatenate([g[:, -30:], g, g[:, :30]], 1); gs = lambda g, a, b: gaussian_filter(pad(g), (a, b), mode="nearest")[:, 30:-30]
    fr = np.clip(-np.sin(TH), 0, 1) ** .6; i0, i1 = np.argmin(abs(Z - .47)), np.argmin(abs(Z - .13)); u_ = np.clip((Z - Z[i1]) / (Z[i0] - Z[i1]), 0, 1)[:, None]; line = gs(R, 2, 5.)[i1] * (1 - u_) + gs(R, 2, 5.)[i0] * u_ + .005 * np.sin(np.pi * u_); inn = ((Z > Z[i1]) & (Z < Z[i0]))[:, None]; R = np.where(inn, R * (1 - fr) + np.minimum(R, line) * fr, R); G = np.where(inn, G * (1 - fr) + np.minimum(G, R) * fr, G)
    s_ = gs(R, 7.5, 7.)
    for _ in range(5): s_ = s_ + gs(np.maximum(0, G - .003 - s_), 5., 5.) * 1.35
    s_ = gs(s_, 2.5, 2.5); w = np.clip(step(.35, .95, torso) * neck, 0, 1); rn = RegularGridInterpolator((Z, np.concatenate([TH, [np.pi]])), np.concatenate([s_, s_[:, :1]], 1), bounds_error=False, fill_value=None)(np.stack([np.clip(X1[:, 2], Z[0], Z[-1]), np.arctan2(X1[:, 1] - yc(X1[:, 2]), X1[:, 0])], 1)); X = X1; dx, dy = X[:, 0], X[:, 1] - yc(X[:, 2]); r = np.hypot(dx, dy); k = 1 + w * (rn / np.maximum(r, 1e-6) - 1); return np.stack([dx * k, yc(X[:, 2]) + dy * k, X[:, 2]], 1)
MUD = [0.]          # how much of the field sticks to his clothes in this shot
class Runner(Figure):
    """The mannequin with his hair and clothes from scene.figure: same shapes, same colours."""
    def __init__(s, sc, look, rival=False, fine=1):
        super().__init__(D["bones"], D["sole"]); s.look = look; s.names = D["weights"]["names"]; s.heads = np.array([D["bones"][n]["head"] for n in s.names]); rest = {n: (np.eye(3), np.array(b["head"], float)) for n, b in D["bones"].items()}
        for o in scene.figure(sc, D, [{"fk": rest, "root": np.zeros(3)}], look, rival=rival):
            n = o.name.split(".")[0]; arm = next(m.object for m in o.modifiers if m.type == "ARMATURE"); soft = any(m.type == "CORRECTIVE_SMOOTH" for m in o.modifiers); o.modifiers.clear(); o.shape_key_clear(); garment = "hem" in o.data.attributes and n not in ("socks", "under", "belt", "collar", "skirt")
            if soft: q = o.modifiers.new("fine", "SUBSURF"); q.levels = q.render_levels = 1; apply(o, "fine")
            wi, ww = weights(o); sim = None
            if n.startswith("hair"): c, r = np.array(D["head"][0]), np.array(D["head"][1]); w = np.clip((np.linalg.norm((coords(o) - c) / r, axis=1) - 1.03) / .32, 0, 1) ** 1.2; sim = Swing(w)
            elif garment:
                X = coords(o)
                if n in ("jersey", "tee", "overall", "shirt", "coat", "gown", "suit"):       # cloth spans the chest instead of tracing it
                    X1 = X; L = Smooth(edges(o), len(X), 1).L; m = (np.exp(-((X[:, 2] - .38) / .13) ** 4) * np.exp(-(X[:, 0] / .19) ** 6) * (X[:, 1] < .0))[:, None]          # the body under it has knots of tiny faces: even them out
                    for _ in range(400): X1 = X1 + .6 * m * (L @ X1 - X1)
                    X = X1 if look == "astronaut" else drape(X, X1, step(.02, .06, attr(o, "neck")), 1 - sum((ww * (wi == k)).sum(1) for k, q in enumerate(s.names) if q.startswith(("upperarm", "shoulder", "lowerarm"))))
                    if n == "overall" and look == "astronaut": zz = X[:, 2]; X = X - normals(X, tris(o), len(X)) * (.010 * step(.02, .10, zz) * step(.34, .22, zz) * (np.abs(X[:, 0]) < .19))[:, None]
                    if n in ("jersey", "tee"): fr_ = step(-.03, -.09, X[:, 1]); X = X.copy(); X[:, 1] += fr_ * (.022 * np.exp(-((X[:, 2] - .355) / .075) ** 2) * np.exp(-(X[:, 0] / .17) ** 4) - .002 * np.exp(-((X[:, 2] - .20) / .07) ** 2) * np.exp(-(X[:, 0] / .14) ** 4))
                    if n == "jersey": X = X - normals(X, tris(o), len(X)) * (.005 * step(.125, .095, X[:, 2]))[:, None]        # tucked in
                    ed = edges(o); Xo = coords(o); le = np.linalg.norm(Xo[ed[:, 0]] - Xo[ed[:, 1]], axis=1); le = np.bincount(ed.ravel(), np.repeat(le, 2), len(X)) / np.maximum(np.bincount(ed.ravel(), minlength=len(X)), 1); q = np.where((Xo[:, 1] < -.03) & (np.abs(Xo[:, 0] - .09) < .06) & (np.abs(Xo[:, 2] - .38) < .09))[0]; k = q[np.argsort(le[q])[:6]]; s.knot = X[k].mean(0) if look != "astronaut" else None; s.raw0 = Xo; s.sleeve = sum((ww * (wi == k)).sum(1) for k, q in enumerate(s.names) if q.startswith(("upperarm", "lowerarm")))
                o.data.vertices.foreach_set("co", X.astype(np.float32).ravel()); o.data.update()
                if look != "astronaut" and n in ("jersey", "tee", "shirt", "pants", "trousers") and fine: wi, ww = even(o, 15000 if n in ("jersey", "tee", "shirt") else 11000, wi, ww, s.names, (str(look), n)); s.knot = None
                sim = s.cloth(o, n)
            elif n == "neck": X = coords(o); k = step(.612, .575, X[:, 2])[:, None]; X = np.concatenate([X[:, :2] * (1 - .42 * k) + [[0, .002]] * k, X[:, 2:] - .012 * k], 1); o.data.vertices.foreach_set("co", X.astype(np.float32).ravel()); o.data.update()
            elif n == "belt": X = coords(o); r = X.reshape(4, -1, 3); c = r[0].mean(0); d = r[0] - c; d[:, 2] = 0; d /= np.linalg.norm(d, axis=1, keepdims=True); r[1] = r[0] + d * .0075; r[2] = r[0] + d * .0075 + (r[2] - r[1]) * [0, 0, 1]; o.data.vertices.foreach_set("co", X.astype(np.float32).ravel()); o.data.update()
            s.part(o, wi, ww, 9 if soft else 0, sim); s.parts[-1]["heal"] = getattr(s, "heal", None) if garment else None; s.heal = None
            if garment and look != "astronaut": s.parts[-1]["folds"] = Folds(coords(o), D["bones"], "top" if n in ("jersey", "tee", "shirt", "overall") else "leg") if n in ("jersey", "tee", "shirt", "pants", "trousers") else None; s.parts[-1]["tri"] = tris(o)
            if fine and (soft or garment): q = o.modifiers.new("sub", "SUBSURF"); q.levels = q.render_levels = fine
        # His own chest and shoulders under the collar, so nobody looks into an empty shirt.
        V = np.array(D["body"]["v"], float).reshape(-1, 3); BF = FACES; wb = sparse_(D["weights"]["body"]); T_ = np.array([(q[0], q[1], q[2]) for q in BF] + [(q[0], q[2], q[3]) for q in BF if len(q) > 3]); Nb = normals(V, T_, len(V)); deep = np.maximum(step(.545, .50, V[:, 2]), step(.085, .115, np.abs(V[:, 0])) * step(.60, .55, V[:, 2]))[:, None]; Vi = V - Nb * (.0005 + .020 * deep); ok = (V[:, 2] > .43) & (V[:, 2] < .66) & (np.abs(V[:, 0]) < .185); keep = [q for q in BF if all(ok[i] for i in q)]; used = np.unique([i for q in keep for i in q]); at_ = -np.ones(len(V), int); at_[used] = np.arange(len(used)); grey = next(m for o in s.objs for m in o.data.materials if m.name.startswith("grey")); y = scene.mesh_obj("yoke", Vi[used].tolist(), [tuple(int(at_[i]) for i in q) for q in keep], [grey]); s.part(y, wb[0][used], wb[1][used], 0)
        bpy.data.objects.remove(arm); s.shade(); s.trunk(np.array(D["body"]["v"], float), *sparse_(D["weights"]["body"]), np.array(D["head"][0]), np.array(D["head"][1]))
    def cloth(s, o, n):
        X = coords(o); hem, neck, z = attr(o, "hem"), attr(o, "neck"), X[:, 2]; f = np.full(len(X), FREE.get(n, .02)); f *= step(.03, .10, neck)
        if n in ("jersey", "tee", "overall", "shirt"): f *= step(.115, .20, z) if n != "tee" else 1
        if n == "jersey": sh = D["bones"]["upperarm01.L"]["head"]; f *= 1 - .75 * np.exp(-((np.abs(X[:, 0]) - sh[0] * .95) / .075) ** 2 - ((z - sh[2] - .02) / .09) ** 2)
        s.heal = None
        if getattr(s, "knot", None) is not None:          # the front of the chest is one sheet stretched between its edges
            T = tris(o); W, mass = cotan(getattr(s, "raw0"), T); I = (X[:, 1] < -.012) & (np.abs(X[:, 0]) < .172 - .10 * step(.40, .47, z)) & (z > .225) & (z < .475) & (neck > .035) & (s.sleeve < .35); A_ = (W @ sparse.diags(1 / mass) @ W).tocsr(); i, b = np.where(I)[0], np.where(~I)[0]; s.heal = (i, b, sparse.linalg.splu(A_[i][:, i].tocsc()), A_[i][:, b]); s.knot = None
        if n in ("pants", "shorts", "trousers"): f *= step(.075, .0, z); crotch = np.exp(-(X[:, 0] / .05) ** 2 - ((z + .09) / .08) ** 2); f *= 1 - .8 * crotch
        if n == "pants": f *= .06 + .94 * step(.0, .09, hem)
        return Cloth(X, edges(o), tris(o), f, inward=.0015 if n in ("jersey", "tee", "overall", "shirt") else .004)
    def shade(s):
        """Same colours; the surface gets the grain a camera would see up close."""
        done = set()
        for o in s.objs:
            for m in o.data.materials:
                if m in done: continue
                done.add(m); nt = m.node_tree; b = next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)
                if not b: continue
                n = m.name.split(".")[0]; P = M.pos(nt, "object") if not o.data.attributes.get("rest") else add(nt, "ShaderNodeAttribute", attribute_name="rest").outputs["Vector"]; nl = b.inputs["Normal"].links; before = nl[0].from_socket if nl and not o.get("clean") else None
                if n in ("overall", "trousers") and "astronaut" in str(s.look):          # quilted cloth: weave, stitched lines, creases, a little dust at the knees
                    x_, y_, z_ = M.xyz(nt, P); st = lambda v, k: M.math_(nt, "ABSOLUTE", M.math_(nt, "SUBTRACT", M.math_(nt, "FRACT", M.mul(nt, v, k)), .5)); wa = M.mul(nt, M.math_(nt, "SUBTRACT", M.noise(nt, P, 5, 3), .5), .05); ln = M.math_(nt, "MINIMUM", st(M.plus(nt, z_, wa), 9.5), st(M.plus(nt, x_, y_, wa), 8.)); q_ = M.ramp(nt, ln, 0., .13); wv = M.noise(nt, P, 420, 2); cr = M.noise(nt, P, 13, 7, .62, 1.6, (1, 1, 2.2)); h_ = M.plus(nt, M.mul(nt, q_, .55), M.mul(nt, cr, .85), M.mul(nt, wv, .05)); bc = b.inputs["Base Color"]; src = bc.links[0].from_socket if bc.links else tuple(bc.default_value); dm = M.mul(nt, M.ramp(nt, M.noise(nt, P, 4, 7, .7), .46, .74), M.ramp(nt, z_, .2, -.75, .25, .75)); src = M.mix(nt, M.mul(nt, M.inv(nt, q_), .30), src, (.16, .15, .13, 1)); M.put(nt, bc, M.mix(nt, dm, src, (.20, .175, .14, 1))); M.put(nt, b.inputs["Roughness"], M.plus(nt, .62, M.mul(nt, cr, .25))); b.inputs["Sheen Weight"].default_value = .25; nt.links.new(M.bump(nt, h_, .011, .8, before), b.inputs["Normal"])
                elif n == "grey": r = M.plus(nt, .30, M.mul(nt, M.noise(nt, P, 14, 5, .6), .14)); M.put(nt, b.inputs["Roughness"], r)
                elif n.startswith("hair"): b.inputs["Coat Weight"].default_value = .05; b.inputs["Coat Roughness"].default_value = .4; b.inputs["Roughness"].default_value = .46; b.inputs["Specular IOR Level"].default_value = .35
                elif n == "shoes":        # the same shoe: knit on top, a rubber sole, a seam, a little dirt from the field
                    c0 = tuple(b.inputs["Base Color"].default_value); h = math_(nt, "SUBTRACT", M.xyz(nt, P)[2], float(D["sole"])); sole = M.inv(nt, M.ramp(nt, h, .0135, .0150)); seam = M.mul(nt, M.ramp(nt, h, .0135, .0150), M.inv(nt, M.ramp(nt, h, .0165, .0180))); knit = M.voronoi(nt, P, 520); dirt = M.mul(nt, M.ramp(nt, M.plus(nt, M.noise(nt, P, 26, 5, .65), M.mul(nt, h, -5)), .30, .55), .5)
                    c = M.mix(nt, sole, c0, tuple(x * 1.9 + .012 for x in c0[:3])); c = M.mix(nt, M.mul(nt, seam, .8), c, tuple(x * .3 for x in c0[:3])); c = M.mix(nt, dirt, c, (.055, .042, .024)); M.put(nt, b.inputs["Base Color"], c); M.put(nt, b.inputs["Roughness"], M.plus(nt, .52, M.mul(nt, sole, .1), M.mul(nt, dirt, .3))); tread = M.mul(nt, sole, math_(nt, "SINE", M.mul(nt, M.xyz(nt, P)[1], 900))); nt.links.new(M.bump(nt, M.plus(nt, M.mul(nt, knit, M.inv(nt, sole)), M.mul(nt, seam, -1.5), M.mul(nt, tread, .5)), .0009, .6), b.inputs["Normal"])
                elif o.name.split(".")[0] in ("jersey", "tee", "pants", "shorts", "socks"):       # sports mesh: rows of little holes, threads, seams with stitches, sweat, and what the field leaves behind
                    x, y, z = M.xyz(nt, P); top = o.name.split(".")[0] in ("jersey", "tee"); ab = lambda v: math_(nt, "ABSOLUTE", v); u = M.mul(nt, math_(nt, "ARCTAN2", y, x), .15) if top else M.plus(nt, x, y); fr = lambda v, k, o_=0.: math_(nt, "SUBTRACT", math_(nt, "FRACT", M.plus(nt, M.mul(nt, v, k), o_)), .5); k = 1 / .0025; row = M.mul(nt, math_(nt, "FLOOR", M.mul(nt, z, k)), .5)
                    d = math_(nt, "SQRT", M.plus(nt, math_(nt, "POWER", fr(u, k, row), 2), math_(nt, "POWER", fr(z, k), 2))); sock = o.name.split(".")[0] == "socks"; hole = 0. if sock else M.mul(nt, M.ramp(nt, d, .30, .16), M.ramp(nt, add(nt, "ShaderNodeCameraData").outputs[1], 2.3, 1.1)); th = M.mul(nt, M.noise(nt, P, 900, 1, .5, 0, (1, 1, .3)), M.noise(nt, P, 900, 1, .5, 0, (.3, .3, 1))); bc = b.inputs["Base Color"]; src = bc.links[0].from_socket if bc.links else tuple(bc.default_value)
                    wide = M.noise(nt, P, 9, 5, .65); src = M.mix(nt, M.mul(nt, hole, .20), src, M.mix(nt, .72, src, (.004, .006, .007, 1))); src = M.mix(nt, M.mul(nt, M.ramp(nt, wide, .38, .7), .14), src, (.02, .03, .03, 1)); hs = M.plus(nt, M.mul(nt, math_(nt, "SINE", M.mul(nt, math_(nt, "ARCTAN2", M.plus(nt, y, .02), math_(nt, "SUBTRACT", ab(x), .14)), 46)), .6), M.mul(nt, th, .6)) if sock else M.plus(nt, M.mul(nt, hole, -.5), M.mul(nt, th, .5))
                    if top:       # a yoke seam over the chest and one down each side, double stitched
                        wv = M.mul(nt, math_(nt, "SUBTRACT", M.noise(nt, P, 5, 2), .5), .004); s1 = M.plus(nt, z, M.mul(nt, ab(x), .10), wv, -.455); s2 = M.plus(nt, y, wv, -.004); on = M.ramp(nt, ab(x), .235, .225); bk = math_(nt, "GREATER_THAN", y, .0); f1, f2 = (M.ramp(nt, ab(q), .0026, .0010) for q in (s1, s2)); st = lambda q, a: M.mul(nt, M.ramp(nt, ab(math_(nt, "SUBTRACT", ab(q), .0052)), .0011, .0005), math_(nt, "GREATER_THAN", math_(nt, "FRACT", M.mul(nt, a, 240)), .35)); seam = M.mul(nt, math_(nt, "MAXIMUM", M.mul(nt, f1, bk), M.mul(nt, f2, M.ramp(nt, z, .44, .40))), on); sti = M.mul(nt, math_(nt, "MAXIMUM", M.mul(nt, st(s1, x), bk), M.mul(nt, st(s2, z), M.ramp(nt, z, .44, .40))), on)
                        src = M.mix(nt, M.mul(nt, seam, .55), src, (.006, .02, .022, 1)); src = M.mix(nt, M.mul(nt, sti, .35), src, (.75, .78, .74, 1)); hs = M.plus(nt, hs, M.mul(nt, seam, -3.), M.mul(nt, sti, 1.2)); wet = M.mul(nt, M.ramp(nt, M.plus(nt, M.mul(nt, wide, .8), M.mul(nt, ab(x), -1.8), M.mul(nt, ab(M.plus(nt, z, -.40)), -1.6)), .24, .42), .42); src = M.mix(nt, wet, src, M.mix(nt, .55, src, (.004, .012, .013, 1)))
                    ro = M.plus(nt, .66, M.mul(nt, M.noise(nt, P, 7, 4), .22))
                    if MUD[0]:    # grass and earth where he hit the ground
                        KZ = float(D["bones"]["lowerleg01.L"]["head"][2]); g_ = lambda c, r_: M.ramp(nt, math_(nt, "SQRT", M.plus(nt, *(math_(nt, "POWER", M.mul(nt, math_(nt, "SUBTRACT", a_, c_), 1 / q_), 2) for a_, c_, q_ in zip((x, y, z), c, r_)))), 1.15, .25)
                        spots = [((-.17, 0, .30), (.10, .20, .16)), ((.02, -.12, .22), (.16, .10, .10))] if top else [((.10, -.10, KZ), (.10, .11, .13)), ((-.11, -.10, KZ - .02), (.10, .11, .15)), ((-.17, .02, -.06), (.08, .15, .17)), ((-.05, .13, -.03), (.16, .09, .10)), ((-.13, -.04, KZ - .27), (.09, .12, .16)), ((.13, .02, KZ - .20), (.08, .12, .20))]
                        a = g_(*spots[0])
                        for q in spots[1:]: a = math_(nt, "MAXIMUM", a, g_(*q))
                        n1, n2 = M.noise(nt, P, 24, 8, .72, .8, (1.6, 1, .5)), M.noise(nt, P, 55, 6, .7, .5, (.5, 1, 2.2)); a1 = M.mul(nt, a, M.ramp(nt, n1, .44, .60), .80 * MUD[0]); a2 = M.mul(nt, a, M.ramp(nt, n2, .53, .66), .85 * MUD[0]); src = M.mix(nt, a1, src, (.060, .100, .022, 1)); src = M.mix(nt, a2, src, (.050, .034, .018, 1)); ro = M.plus(nt, ro, M.mul(nt, a2, .2)); hs = M.plus(nt, hs, M.mul(nt, a2, n2, 2.))
                    M.put(nt, bc, src); M.put(nt, b.inputs["Roughness"], ro); b.inputs["Sheen Weight"].default_value = .18; b.inputs["Sheen Roughness"].default_value = .4; nt.links.new(M.bump(nt, hs, .0011, .55, before), b.inputs["Normal"])
                else:       # woven: two sets of threads, a little fluff
                    q = M.xyz(nt, P); w = M.mul(nt, M.noise(nt, P, 900, 1, .5, 0, (1, 1, .3)), M.noise(nt, P, 900, 1, .5, 0, (.3, .3, 1))); nm = M.bump(nt, w, .0008, .30, before); nt.links.new(nm, b.inputs["Normal"]); M.put(nt, b.inputs["Roughness"], M.plus(nt, .62, M.mul(nt, M.noise(nt, P, 7, 4), .3)))
                    if before is not None and before.node.type == "BUMP": before.node.inputs["Strength"].default_value = .25     # real folds now, fewer painted ones

class Person(Figure):
    """dye: colours for the clothes (top first); skin, hair and cut come with the person."""
    def __init__(s, name, dye=None, hair=None, fine=0, hat=True):
        s.stands = True; z = np.load(os.path.join(PEOPLE, name + ".npz")); names = [str(b) for b in z["bones"]]; par = {b: D["bones"][b]["parent"] for b in names}; s.names, s.heads = names, z["jh"].astype(float)
        sole = float(z["v"][:, 2].min()); super().__init__({b: dict(parent=par[b], head=list(map(float, z["jh"][i])), tail=list(map(float, z["jt"][i]))) for i, b in enumerate(names)}, sole)
        s.pup.k = float(s.pup.hipc[2] - s.pup.floor) / .940          # movements are written for one leg length: everyone else does them at their own
        me = bpy.data.meshes.new(name); me.from_pydata(z["v"].tolist(), [], z["f"].tolist()); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", z["uv"].astype(np.float32).ravel()); me.polygons.foreach_set("material_index", z["m"].astype(np.int32)); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); mats = json.loads(str(z["mats"])); dye = list(dye or []); k = 0
        for q in mats:
            col = None
            if q["diffuse"].startswith("outfit") and q.get("dye") and k < len(dye): col = dye[k]; k += 1
            if q["diffuse"].startswith("hair") and hair: col = hair
            me.materials.append(person_mat(q, col))
        me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); s.raw = (z["wi"].astype(np.int32), z["ww"].astype(float) / 255); tail = next((i for i, q in enumerate(mats) if "ponytail" in q["diffuse"]), None); s.part(o, *s.raw, 0, Tail(z["v"].astype(float), np.unique(z["f"][z["m"] == tail])) if tail is not None and fine else None); h = s.heads[names.index("head")]; s.trunk(z["v"].astype(float), z["wi"].astype(np.int32), z["ww"].astype(float) / 255, h + [0, -.01, .10], np.array([.075, .095, .115]))
        if fine: q = o.modifiers.new("sub", "SUBSURF"); q.levels = q.render_levels = fine
_pm = {}
# What a crowd wears: mostly dark and muted, some teal and cream for the home side.
WEAR = ["#1f2a30", "#2c7a84", "#3a3f45", "#d9d2c2", "#17454d", "#6b5a48", "#2b3550", "#8c4a35", "#4c5a4e", "#e9e4d8", "#24292c", "#79808a", "#2c7a84", "#a08a5c", "#37424a", "#5a2f2a"]
def from_crowd(nt, turn):
    """Another colour for every instance."""
    r = add(nt, "ShaderNodeTexWhiteNoise", {"W": M.plus(nt, M.mul(nt, M.rnd(nt), 91.7), turn)}, noise_dimensions="1D").outputs[0]; n = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(r, n.inputs[0]); e = n.color_ramp; e.interpolation = "CONSTANT"
    while len(e.elements) < len(WEAR): e.elements.new(.5)
    for i, x in enumerate(e.elements): x.position = i / len(WEAR); x.color = M.rgba(WEAR[i])
    return n.outputs[0]
def person_mat(q, col):
    k = (q["diffuse"], str(col))
    if k in _pm: return _pm[k]
    m, nt = M.new("person"); f = lambda n, data=False: (lambda t: (setattr(t, "image", M.image(os.path.join(PEOPLE, n), data)), t)[1])(nt.nodes.new("ShaderNodeTexImage")); c = f(q["diffuse"]); a = c.outputs["Alpha"]; c = c.outputs[0]; skin = q.get("kind") == "skin"; nrm = None
    if col is not None and q.get("dye"): dy = f(q["dye"], True).outputs[0]; g = add(nt, "ShaderNodeRGBToBW", {0: c}).outputs[0]; c = M.mix(nt, dy, c, M.mix(nt, 1., from_crowd(nt, len(_pm) * 3.1) if col == "crowd" else M.rgba(col), add(nt, "ShaderNodeCombineColor", {i: M.plus(nt, .25, M.mul(nt, g, 1.9)) for i in range(3)}).outputs[0], "MULTIPLY"))
    if q.get("normal"): nrm = add(nt, "ShaderNodeNormalMap", {"Color": f(q["normal"], True).outputs[0]}).outputs[0]
    P = M.pos(nt, "uv"); r = M.plus(nt, q.get("roughness", .6) - .08, M.mul(nt, M.noise(nt, P, 40, 4), .16)); b = M.bsdf(nt, c, r, 0, .4 if skin else .3, nrm, sss=.12 if skin else 0, sheen=0 if skin else .15)
    if q.get("alpha") == "mask": b = add(nt, "ShaderNodeMixShader", {0: M.ramp(nt, a, .35, .6), 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: b}).outputs[0]
    M.out(nt, b); _pm[k] = m; return m
