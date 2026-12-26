"""Building sets: many parts, few objects, rounded edges everywhere.

    b = Build(); b.box("steel", (0, 0, 1), (2, .1, .1)); b.pipe("steel", pts, .02); b.done()

A material name is a key of b.mats or a material. Everything of one material
becomes one mesh; `kind` instances repeat an object without repeating its data.
"""
import math, bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
import mat as M
def link(o, col=None): (col or bpy.context.scene.collection).objects.link(o); return o
def euler(r): return Matrix.Rotation(math.radians(r[2]), 3, "Z") @ Matrix.Rotation(math.radians(r[1]), 3, "Y") @ Matrix.Rotation(math.radians(r[0]), 3, "X")
class Build:
    def __init__(s, name="set", mats=None): s.name, s.P, s.mats, s.at = name, {}, mats or {}, (Matrix.Identity(3), Vector())
    def place(s, loc=(0, 0, 0), rot=(0, 0, 0)): s.at = (euler(rot), Vector(loc)); return s
    def add(s, m, v, f, bevel=.0, smooth=False, uv=None):
        R, p = s.at; q = s.P.setdefault((m, round(bevel, 4), smooth), ([], [])); b = len(q[0]); q[0].extend(tuple(R @ Vector(x) + p) for x in v); q[1].extend(tuple(i + b for i in g) for g in f); return s
    def box(s, m, c, size, rot=(0, 0, 0), bevel=.012):
        x, y, z = (k / 2 for k in size); R = euler(rot); c = Vector(c); v = [R @ Vector((a * x, b * y, d * z)) + c for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]; return s.add(m, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], min(bevel, min(size) * .3))
    def cyl(s, m, c, r, h, r2=None, rot=(0, 0, 0), seg=32, cap=True, bevel=.0):
        """Standing on c, h high."""
        r2 = r if r2 is None else r2; R = euler(rot); c = Vector(c); a = [2 * math.pi * i / seg for i in range(seg)]; k = min(.006 if not bevel else bevel, r * .2, max(r2, .001) * .2, abs(h) * .2); prof = [(r - k, 0), (r, k), (r2, h - k), (r2 - k, h)]; v = [R @ Vector((q * math.cos(t), q * math.sin(t), z)) + c for q, z in prof for t in a]
        f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(3) for j in range(seg)]
        if cap: f += [tuple(range(seg - 1, -1, -1)), tuple(range(3 * seg, 4 * seg))]
        return s.add(m, v, f, 0, True)
    def pipe(s, m, pts, r, seg=12):
        P = [Vector(p) for p in pts]; v, f = [], []; up = Vector((0, 0, 1)); n = len(P)
        for i, p in enumerate(P):
            d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); a = d.cross(up); a = (a if a.length > .05 else d.cross(Vector((1, 0, 0)))).normalized(); b = a.cross(d); rr = r[i] if isinstance(r, (list, tuple)) else r
            v += [p + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * rr for k in range(seg)]
        f = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(n - 1) for k in range(seg)] + [tuple(range(seg - 1, -1, -1)), tuple(range((n - 1) * seg, n * seg))]; return s.add(m, v, f, 0, True)
    def cable(s, m, a, b, sag=.2, r=.012, n=14, seed=0, wob=0.):
        a, b = Vector(a), Vector(b); g = np.random.default_rng(seed); w = g.normal(0, wob, (n + 1, 2)); return s.pipe(m, [a.lerp(b, i / n) + Vector((w[i, 0], w[i, 1], -sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)], r, 8)
    def ball(s, m, c, r, squash=1., seg=24):
        c = Vector(c); v = [(0, 0, -r * squash)] + [(r * math.sin(math.pi * i / (seg // 2)) * math.cos(2 * math.pi * j / seg), r * math.sin(math.pi * i / (seg // 2)) * math.sin(2 * math.pi * j / seg), -r * squash * math.cos(math.pi * i / (seg // 2))) for i in range(1, seg // 2) for j in range(seg)] + [(0, 0, r * squash)]
        n = seg // 2 - 1; f = [(0, 1 + (j + 1) % seg, 1 + j) for j in range(seg)] + [(1 + i * seg + j, 1 + i * seg + (j + 1) % seg, 1 + (i + 1) * seg + (j + 1) % seg, 1 + (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)] + [(len(v) - 1, 1 + (n - 1) * seg + j, 1 + (n - 1) * seg + (j + 1) % seg) for j in range(seg)]; return s.add(m, [Vector(q) + c for q in v], f, 0, True)
    def sheet(s, m, pts, f=None): return s.add(m, pts, f or [tuple(range(len(pts)))])
    def beam(s, m, a, b, w=.12, h=None, bevel=.008):
        a, b = Vector(a), Vector(b); d = b - a; L = d.length; q = d.to_track_quat("X", "Z").to_matrix(); h = h or w; c = (a + b) / 2; v = [q @ Vector((x * L / 2, y * w / 2, z * h / 2)) + c for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]; return s.add(m, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], bevel)
    def truss(s, m, a, b, w=.8, n=8, r=.035):
        """A lattice girder: four rails and zigzag bracing."""
        a, b = Vector(a), Vector(b); q = (b - a).to_track_quat("X", "Z").to_matrix(); c = [q @ Vector((0, y * w / 2, z * w / 2)) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for k in c: s.pipe(m, [a + k, b + k], r, 8)
        for i in range(n):
            p, p2 = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
            for j in range(4): u, v = c[j], c[(j + 1) % 4]; s.pipe(m, [p + (u if i % 2 else v), p2 + (v if i % 2 else u)], r * .6, 6); s.pipe(m, [p + u, p + v], r * .6, 6)
        return s
    def done(s, col=None):
        out = []
        for i, ((m, bv, sm), (v, f)) in enumerate(s.P.items()):
            mt = s.mats.get(m, m) if isinstance(m, str) else m; me = bpy.data.meshes.new("%s%d" % (s.name, i)); me.from_pydata([tuple(q) for q in v], [], f); me.materials.append(mt); me.polygons.foreach_set("use_smooth", [sm] * len(me.polygons)); me.update(); o = link(bpy.data.objects.new(me.name, me), col)
            if bv > .0005: b = o.modifiers.new("b", "BEVEL"); b.width = bv; b.segments = 2; b.limit_method = "ANGLE"; b.harden_normals = False
            elif sm: e = o.modifiers.new("e", "EDGE_SPLIT"); e.split_angle = math.radians(50)
            out.append(o)
        s.P = {}; return out
def text(t, mat, loc, size, rot=(90, 0, 0), depth=.0, align="CENTER", col=None, space=1.):
    c = bpy.data.curves.new("t", "FONT"); c.body = t; c.size = size; c.align_x = align; c.align_y = "CENTER"; c.extrude = depth; c.space_character = space; c.bevel_depth = min(.004, depth * .3); c.materials.append(mat); o = bpy.data.objects.new("t", c); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; return link(o, col)
def hidden(name):
    """A collection that is only there to be instanced."""
    return bpy.data.collections.new(name)
def instance(col, loc, rot=0., scale=1., parent=None):
    o = bpy.data.objects.new(col.name, None); o.instance_type = "COLLECTION"; o.instance_collection = col; o.location = loc; o.rotation_euler = (0, 0, math.radians(rot)) if not isinstance(rot, tuple) else [math.radians(a) for a in rot]; o.scale = (scale,) * 3 if not isinstance(scale, tuple) else scale; o.empty_display_size = .01; return link(o, parent)
def scatter(name, objs, P, R, S, pick):
    """Thousands of copies by geometry nodes: points with place, turn and size."""
    n = len(P); me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P], [], []); a = me.attributes.new("turn", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.asarray(R, np.float32).ravel()); a = me.attributes.new("big", "FLOAT", "POINT"); a.data.foreach_set("value", np.asarray(S, np.float32)); a = me.attributes.new("pick", "INT", "POINT"); a.data.foreach_set("value", np.asarray(pick, np.int32))
    o = link(bpy.data.objects.new(name, me)); col = bpy.data.collections.new(name + "_src")
    for i, q in enumerate(objs):
        for c in list(q.users_collection): c.objects.unlink(q)
        q.name = "%s_%03d" % (name, i); col.objects.link(q)
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N = g.nodes.new; i_, o_ = N("NodeGroupInput"), N("NodeGroupOutput"); ip = N("GeometryNodeInstanceOnPoints"); ci = N("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = col; ci.inputs[1].default_value = True; ci.inputs[2].default_value = True
    def at(nm, t): q = N("GeometryNodeInputNamedAttribute"); q.data_type = t; q.inputs[0].default_value = nm; return q.outputs[0]
    L = g.links.new; L(i_.outputs[0], ip.inputs["Points"]); L(ci.outputs[0], ip.inputs["Instance"]); ip.inputs["Pick Instance"].default_value = True; L(at("pick", "INT"), ip.inputs["Instance Index"]); e = N("FunctionNodeEulerToRotation"); L(at("turn", "FLOAT_VECTOR"), e.inputs[0]); L(e.outputs[0], ip.inputs["Rotation"]); L(at("big", "FLOAT"), ip.inputs["Scale"]); L(ip.outputs[0], o_.inputs[0])
    md = o.modifiers.new("s", "NODES"); md.node_group = g; return o
