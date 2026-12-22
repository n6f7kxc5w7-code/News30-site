"""Blender scene for the "sprint → hamstring injury" template.

    python render.py timeline.json outdir start end [--scale 100] [--samples N]

A plain grey mannequin (assets/mannequin.json.gz) in a blue grid room.
Everything else is generated here; no external files.
"""
import gzip, json, math, os
import numpy as np
import bpy
from mathutils import Matrix, Vector
import motion as M
import runner

HERE = os.path.dirname(os.path.abspath(__file__))
XR = "xray"  # driven custom property on the scene: 0 solid … 1 x-ray

def nodes(mat):
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); return nt
def add(nt, kind, inputs=None, **props):
    nd = nt.nodes.new(kind)
    for k, v in props.items(): setattr(nd, k, v)
    for k, v in (inputs or {}).items():
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, nd.inputs[k])
        else: nd.inputs[k].default_value = v
    return nd
def math_(nt, op, a, b=0.0): return add(nt, "ShaderNodeMath", {0: a, 1: b}, operation=op).outputs[0]
def value(nt, name):
    nd = add(nt, "ShaderNodeValue"); nd.label = name; return nd.outputs[0]

XRAY_VALUES, PULSE_VALUES = [], []

def body_material(name, color, rough):
    m = bpy.data.materials.new(name); nt = nodes(m)
    solid = add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": (*color, 1), "Roughness": rough})
    lw = add(nt, "ShaderNodeLayerWeight", {"Blend": .32}).outputs["Facing"]
    rim = math_(nt, "POWER", lw, 2.2)
    glow = add(nt, "ShaderNodeEmission", {"Color": (.16, .55, 1, 1), "Strength": math_(nt, "MULTIPLY", rim, 1.5)})
    clear = add(nt, "ShaderNodeBsdfTransparent", {"Color": (.80, .89, .97, 1)})
    ghost = add(nt, "ShaderNodeAddShader", {0: clear.outputs[0], 1: glow.outputs[0]})
    x = value(nt, XR); XRAY_VALUES.append(x)
    mx = add(nt, "ShaderNodeMixShader", {0: x, 1: solid.outputs[0], 2: ghost.outputs[0]})
    add(nt, "ShaderNodeOutputMaterial", {"Surface": mx.outputs[0]}); return m

def hair_material():
    m = body_material("hair", (.2, .1, .03), .42); nt = m.node_tree; ramp = add(nt, "ShaderNodeValToRGB", {0: add(nt, "ShaderNodeAttribute", attribute_name="tone").outputs["Fac"]})
    el = ramp.color_ramp.elements
    while len(el) < len(runner.STRIPES): el.new(.5)
    for e, (p, col) in zip(el, runner.STRIPES): e.position = p; e.color = (*col, 1)
    nt.links.new(ramp.outputs[0], next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]); return m

def inner_material(name, color, strength, fibres=False, pulse=False):
    """Muscle and bone: invisible until the x-ray turns on."""
    m = bpy.data.materials.new(name); nt = nodes(m)
    x = value(nt, XR); XRAY_VALUES.append(x)
    facing = add(nt, "ShaderNodeLayerWeight", {"Blend": .45}).outputs["Facing"]
    s = math_(nt, "ADD", .55, math_(nt, "MULTIPLY", facing, .75))
    col = add(nt, "ShaderNodeRGB").outputs[0]; col.default_value = (*color, 1)
    if fibres:
        uv = add(nt, "ShaderNodeUVMap").outputs[0]; sep = add(nt, "ShaderNodeSeparateXYZ", {0: uv})
        w = math_(nt, "SINE", math_(nt, "MULTIPLY", sep.outputs[0], 2 * math.pi * 17))
        s = math_(nt, "MULTIPLY", s, math_(nt, "ADD", .84, math_(nt, "MULTIPLY", w, .16)))
        if pulse:
            p = value(nt, "pulse"); PULSE_VALUES.append(p)
            d = math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", sep.outputs[1], .42))
            hot = math_(nt, "MULTIPLY", math_(nt, "EXPONENT", math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", d, d), -95)), p)
            col = add(nt, "ShaderNodeMix", {0: hot, 6: col, 7: (1, .80, .42, 1)}, data_type="RGBA").outputs[2]
            s = math_(nt, "ADD", s, math_(nt, "MULTIPLY", hot, 1.7))
    em = add(nt, "ShaderNodeEmission", {"Color": col, "Strength": math_(nt, "MULTIPLY", s, strength)})
    tr = add(nt, "ShaderNodeBsdfTransparent")
    mx = add(nt, "ShaderNodeMixShader", {0: x, 1: tr.outputs[0], 2: em.outputs[0]})
    add(nt, "ShaderNodeOutputMaterial", {"Surface": mx.outputs[0]}); return m

def grid_material(name, base, line, axes, rough):
    m = bpy.data.materials.new(name); nt = nodes(m)
    pos = add(nt, "ShaderNodeNewGeometry").outputs["Position"]; sep = add(nt, "ShaderNodeSeparateXYZ", {0: pos}); masks = []
    for ax in axes:
        for size, width, k in ((1.0, .017, 1.0), (.25, .006, .28)):
            f = math_(nt, "FRACT", math_(nt, "ADD", math_(nt, "DIVIDE", sep.outputs[ax], size), .5))
            d = math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", f, .5)); masks.append(math_(nt, "MULTIPLY", math_(nt, "LESS_THAN", d, width / size), k))
    g = masks[0]
    for q in masks[1:]: g = math_(nt, "MAXIMUM", g, q)
    col = add(nt, "ShaderNodeMix", {0: g, 6: (*base, 1), 7: (*line, 1)}, data_type="RGBA").outputs[2]
    b = add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": rough, "Emission Color": (*line, 1), "Emission Strength": math_(nt, "MULTIPLY", g, .34)})
    add(nt, "ShaderNodeOutputMaterial", {"Surface": b.outputs[0]}); return m

def mesh_obj(name, v, f, mats, idx=None, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], [tuple(q) for q in f])
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if idx is not None: me.polygons.foreach_set("material_index", idx)
    if uv is not None:
        lay = me.uv_layers.new(name="UVMap")
        for lp in me.loops: lay.data[lp.index].uv = uv[lp.vertex_index]
    me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def tube(points, radii, seg=28, squash=1.0, side=Vector((1, 0, 0))):
    """Surface of varying radius along a polyline, with (around, along) UVs."""
    v, f, uv = [], [], []; pts = [Vector(p) for p in points]; n = len(pts)
    for i, (p, r) in enumerate(zip(pts, radii)):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); a = (side - d * side.dot(d)).normalized(); b = d.cross(a)
        for k in range(seg):
            t = 2 * math.pi * k / seg; v.append(p + a * math.cos(t) * r + b * math.sin(t) * r * squash); uv.append((k / seg, i / (n - 1)))
    for i in range(n - 1):
        for k in range(seg): f.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
    f += [tuple(range(seg - 1, -1, -1)), tuple(range((n - 1) * seg, n * seg))]
    return v, f, uv

def shoe_obj(name, pts, sole, mat):
    """A plain slip-on: hull of the foot, thickened, rounded, flat-soled."""
    import bmesh
    bm = bmesh.new()
    for p in pts: bm.verts.new(p)
    g = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    r = o.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = .009; sm = o.modifiers.new("s", "SMOOTH"); sm.factor = .5; sm.iterations = 9
    o.select_set(True)
    for m in ("r", "s"): bpy.ops.object.modifier_apply(modifier=m)
    top = max(v.co.z for v in o.data.vertices)
    for v in o.data.vertices:
        v.co = c + (v.co - c) * 1.0 + v.normal * .009; v.co.z = max(v.co.z, sole)
    for poly in o.data.polygons: poly.use_smooth = True
    o.data.materials.append(mat); o.data.update(); return o

smooth01 = lambda x: float(M.smoothstep(0, 1, x))
def bez(a, b, c, n=26):
    a, b, c = map(np.array, (a, b, c)); t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t ** 2 * c
belly = lambda r, n=26, lo=.22, peak=.45: [r * (lo + (1 - lo) * math.sin(math.pi * (t ** (math.log(.5) / math.log(peak)))) ** 1.15) for t in np.linspace(0, 1, n)]

def build(tl):
    bpy.ops.wm.read_factory_settings(use_empty=True); XRAY_VALUES.clear(); PULSE_VALUES.clear()
    sc = bpy.context.scene; fps = tl["fps"]; T = tl["shots"]
    D = json.load(gzip.open(os.path.join(HERE, "assets/mannequin.json.gz"))); frames = M.build(D["bones"], D["sole"], T, fps); B = frames[0]["body"]
    N = len(frames)

    # ── figure ──
    grey = body_material("grey", (.235, .25, .275), .40); shorts = body_material("shorts", (.035, .085, .10), .7); shoes = body_material("shoes", (.80, .78, .72), .5)
    objs = [mesh_obj("body", D["body"]["v"], D["body"]["f"], [grey]), mesh_obj("shorts", D["shorts"]["v"], D["shorts"]["f"], [shorts])]
    (hx, hy, hz), (rx_, ry_, rz_) = D["head"]; hv, hf = [], []
    for i in range(33):          # a plain egg: narrower at the chin, no face
        a = math.pi * i / 32; k = 1 - .20 * smooth01((math.cos(a) + .1) / 1.1)
        for j in range(48):
            b = 2 * math.pi * j / 48; hv.append((hx + rx_ * 1.0 * k * math.sin(a) * math.cos(b), hy + .012 * (1 - k) * -10 * .3 + ry_ * .92 * k * math.sin(a) * math.sin(b), hz - rz_ * .98 * math.cos(a)))
    hf = [(i * 48 + j, i * 48 + (j + 1) % 48, (i + 1) * 48 + (j + 1) % 48, (i + 1) * 48 + j) for i in range(32) for j in range(48)]
    objs.append(mesh_obj("head", hv, hf, [grey]))
    gv, gf, gt = runner.hair(*D["head"])   # the signature hair, the same in every video
    objs.append(mesh_obj("hair", gv, gf, [hair_material()])); tone = objs[-1].data.attributes.new("tone", "FLOAT", "POINT"); tone.data.foreach_set("value", gt)
    nb_, hd_ = np.array(D["bones"]["neck01"]["head"]), np.array(D["bones"]["head"]["head"])   # plain neck post
    nv, nf, _ = tube([(0, -.026, .610), (0, -.030, .66), (0, -.034, .70), (0, -.038, .74), (0, -.046, .785)], [.052, .060, .0560, .054, .050]); objs.append(mesh_obj("neck", nv, nf, [grey])); nm = D["weights"]["names"]
    neck_w = [[[nm.index("head"), k], [nm.index("neck01"), 1 - k]] for k in (smooth01((v[2] - nb_[2]) / (hd_[2] - nb_[2])) for v in nv)]
    shoe_w = []
    for S in "LR":
        o = shoe_obj("shoe" + S, D["shoes"][S], D["sole"], shoes); objs.append(o); ty = D["bones"]["toes." + S]["head"][1]; nm = D["weights"]["names"]
        shoe_w.append([[[nm.index("toes." + S), k], [nm.index("foot." + S), 1 - k]] for k in (smooth01((ty + .03 - v.co.y) / .06) for v in o.data.vertices)])
    ad = bpy.data.armatures.new("rig"); arm = bpy.data.objects.new("rig", ad); sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
    for n, b in D["bones"].items():
        e = ad.edit_bones.new(n); e.head = b["head"]; e.tail = Vector(b["head"]) + Vector((0, 0, .05))  # axis-aligned: pose = plain rotation
    bpy.ops.object.mode_set(mode="OBJECT")
    hb = D["weights"]["names"].index("head")
    for o, wl in zip(objs, (D["weights"]["body"], D["weights"]["shorts"], [[[hb, 1]]] * len(hv), [[[hb, 1]]] * len(gv), neck_w, *shoe_w)):
        gs = [o.vertex_groups.new(name=n) for n in D["weights"]["names"]]
        for i, lst in enumerate(wl):
            for j, w in lst: gs[j].add([i], w, "REPLACE")
        md = o.modifiers.new("rig", "ARMATURE"); md.object = arm; md.use_deform_preserve_volume = True
        if o.name not in ("body", "shorts"): continue
        cs = o.modifiers.new("soft", "CORRECTIVE_SMOOTH"); cs.factor = .5; cs.iterations = 5; cs.use_only_smooth = True
        ss = o.modifiers.new("sub", "SUBSURF"); ss.levels = ss.render_levels = 1
    rest = {n: ad.bones[n].matrix_local.copy() for n in D["bones"]}
    act = bpy.data.actions.new("move"); arm.animation_data_create(); arm.animation_data.action = act
    for pb in arm.pose.bones: pb.rotation_mode = "QUATERNION"
    # No parents in Blender: every bone is keyed in armature space directly.
    chans = {}
    for i, fr in enumerate(frames):
        for n, (R, p) in fr["fk"].items():
            m = rest[n].inverted() @ (Matrix.Translation(Vector(p + fr["root"] - [0, 0, 0])) @ Matrix(R.tolist()).to_4x4() @ rest[n].to_3x3().to_4x4())
            q = m.to_quaternion(); L = chans.setdefault(n, ([], []))
            if L[1] and L[1][-1].dot(q) < 0: q = -q
            L[0].append(m.to_translation()); L[1].append(q)
    for n, (loc, quat) in chans.items():
        pb = arm.pose.bones[n]
        for i in range(N):
            pb.location = loc[i]; pb.rotation_quaternion = quat[i]
            pb.keyframe_insert("location", frame=i); pb.keyframe_insert("rotation_quaternion", frame=i)

    # ── inside the thigh: stylised muscles and bones, right leg ──
    def thigh_empty(bone, name):
        e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.rotation_mode = "QUATERNION"; al = B.al[{"upperleg01.R": "thighR", "upperleg01.L": "thighL", "lowerleg01.R": "shankR", "lowerleg01.L": "shankL"}[bone]]
        prev = None
        for i, fr in enumerate(frames):
            R, p = fr["fk"][bone]; q = Matrix((R @ al.T).tolist()).to_quaternion()
            if prev and prev.dot(q) < 0: q = -q
            prev = q; e.location = p + fr["root"]; e.rotation_quaternion = q; e.keyframe_insert("location", frame=i); e.keyframe_insert("rotation_quaternion", frame=i)
        return e
    eT = thigh_empty("upperleg01.R", "thighR"); eS = thigh_empty("lowerleg01.R", "shankR"); eTL = thigh_empty("upperleg01.L", "thighL"); eSL = thigh_empty("lowerleg01.L", "shankL")
    Lt = np.linalg.norm(np.array(D["bones"]["lowerleg01.R"]["head"]) - np.array(D["bones"]["upperleg01.R"]["head"])); Ls = np.linalg.norm(np.array(D["bones"]["foot.R"]["head"]) - np.array(D["bones"]["lowerleg01.R"]["head"]))
    hot = inner_material("muscle_hot", (1, .13, .055), 2.1, True, True); warm = inner_material("muscle", (.92, .17, .10), 1.15, True); bone = inner_material("bone", (.50, .76, 1), .62)
    # Hanging frame of the RIGHT thigh: -X = outer side, +Y = back, -Z = down.
    for nm, pts, r, mat in (
        ("biceps_femoris", bez((.012, .040, -.045), (-.030, .086, -Lt * .5), (-.042, .030, -Lt * 1.03)), .0275, hot),
        ("semitendinosus", bez((.020, .044, -.045), (.022, .088, -Lt * .52), (.036, .034, -Lt * 1.04)), .0225, warm),
        ("semimembranosus", bez((.026, .036, -.050), (.046, .066, -Lt * .55), (.044, .024, -Lt * 1.02)), .0205, warm)):
        v, f, uv = tube(pts, belly(r), squash=.86); o = mesh_obj(nm, v, f, [mat], uv=uv); o.parent = eT
    for e, L, tag in ((eT, Lt, "R"), (eTL, Lt, "L")):
        v, f, uv = tube([(0, 0, .012), (0, 0, -.02), (0, -.004, -L * .25), (0, -.006, -L * .5), (0, 0, -L * .8), (0, 0, -L * .94), (0, 0, -L * .99)], [.018, .022, .0135, .0125, .015, .029, .024]); mesh_obj("femur" + tag, v, f, [bone]).parent = e
    for e in (eS, eSL):
        v, f, uv = tube([(0, 0, -.012), (0, 0, -.03), (0, -.004, -Ls * .25), (0, 0, -Ls * .6), (0, 0, -Ls * .92), (0, 0, -Ls * .99)], [.026, .028, .0125, .0105, .013, .018]); mesh_obj("tibia", v, f, [bone]).parent = e

    # ── room: long enough for the whole run, open top for soft light ──
    y1 = frames[-1]["root"][1] - 11; y0 = 16; hw, ht = 4.5, 7.0
    floor = grid_material("floor", (.030, .135, .33), (.42, .74, 1), (0, 1), .34); wall = grid_material("wall", (.035, .165, .40), (.42, .74, 1), (1, 2), .6); end = grid_material("end", (.035, .165, .40), (.42, .74, 1), (0, 2), .6)
    z0 = 0
    for nm, q, mt in (("floor", [(-hw, y0, z0), (hw, y0, z0), (hw, y1, z0), (-hw, y1, z0)], floor), ("wl", [(-hw, y0, z0), (-hw, y1, z0), (-hw, y1, ht), (-hw, y0, ht)], wall), ("wr", [(hw, y1, z0), (hw, y0, z0), (hw, y0, ht), (hw, y1, ht)], wall), ("e1", [(-hw, y1, z0), (hw, y1, z0), (hw, y1, ht), (-hw, y1, ht)], end), ("e0", [(hw, y0, z0), (-hw, y0, z0), (-hw, y0, ht), (hw, y0, ht)], end)):
        mesh_obj(nm, q, [(0, 1, 2, 3)], [mt])
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; wn = nodes(w)
    bg = add(wn, "ShaderNodeBackground", {0: (.55, .74, 1, 1), 1: .85}); sky = add(wn, "ShaderNodeBackground", {0: (.030, .13, .32, 1), 1: .8})
    add(wn, "ShaderNodeOutputWorld", {0: add(wn, "ShaderNodeMixShader", {0: add(wn, "ShaderNodeLightPath").outputs["Is Camera Ray"], 1: bg.outputs[0], 2: sky.outputs[0]}).outputs[0]})

    # ── lights and camera follow the figure ──
    rig = bpy.data.objects.new("follow", None); sc.collection.objects.link(rig)
    def area(nm, loc, size, power, col):
        l = bpy.data.lights.new(nm, "AREA"); l.size = size; l.energy = power; l.color = col; o = bpy.data.objects.new(nm, l); o.location = loc
        o.rotation_euler = (Vector((0, 0, .9)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); o.parent = rig; return l
    key = area("key", (-2.6, -2.4, 4.2), 1.6, 330, (1, .93, .84)); rim = area("rim", (2.4, 3.0, 3.4), 1.2, 260, (.55, .80, 1)); fill = area("fill", (3.2, -2.6, 2.2), 2.5, 70, (.75, .88, 1))
    cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam; cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 36
    cam.rotation_mode = "QUATERNION"; cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 4.0
    ys = np.array([f["root"][1] for f in frames]); k = np.exp(-.5 * (np.arange(-9, 10) / 4) ** 2); k /= k.sum(); ysm = np.convolve(np.pad(ys, 9, mode="reflect", reflect_type="odd"), k, "valid")
    S = M.smoothstep; prevq = None; track = []
    for i, fr in enumerate(frames):
        t = i / fps; hip = np.array([0, ysm[i], .92]); th = B.al["thighR"]; R, p = fr["fk"]["upperleg01.R"]; mid = p + fr["root"] + (R @ th.T) @ np.array([0, .03, -Lt * .52])
        if t < T["cut"]:   # low, in front, letting the figure come closer
            u = t / T["cut"]; pos = hip + [1.25 - .35 * u, -3.9 + 1.0 * u, -.50 + .1 * u]; aim = hip + [0, 0, .27 - .12 * u]; lens = 45
        elif t < T["pull"]:  # right side, then round behind the thigh as time slows
            a = S(T["slow"] + .05, T["xray"] + .25, t); b = S(T["xray"], T["pull"], t); u = (t - T["cut"]) / (T["slow"] - T["cut"])
            side = hip + [-3.9, -.75 + .6 * min(u, 1), .05]; ang = math.radians(8 + 40 * a + 13 * b); r = 1.62 - .22 * b
            near = mid + np.array([-math.cos(ang) * r, math.sin(ang) * r, -.16 + .05 * b]); pos = side * (1 - a) + near * a; aim = (hip + [0, -.1, .06]) * (1 - a) + (mid + [0, .02, -.02]) * a; lens = 50
        else:              # wide, behind right, so the hand on the thigh reads
            u = (t - T["pull"]) / (T["end"] - T["pull"]); yend = ysm[-1]; follow = hip[1] * .55 + yend * .45
            pos = np.array([-3.15 + .35 * u, follow + 1.35 - .15 * u, 1.0]); aim = np.array([0, hip[1] - .12, .80 - .06 * u]); lens = 46 + 4 * u
        cam.location = pos; q = (Vector(aim) - Vector(pos)).to_track_quat("-Z", "Y")
        if prevq and prevq.dot(q) < 0: q = -q
        c = q.conjugated() @ (Vector(mid) - Vector(pos)); k = lens / 36 / max(1e-6, -c.z)  # where the muscle is on screen, for the label
        track.append([round(.5 + c.x * k * tl["height"] / tl["width"], 4), round(.5 - c.y * k, 4)])
        prevq = q; cam.rotation_quaternion = q; cam_d.lens = lens; cam_d.dof.focus_distance = float(np.linalg.norm(aim - pos))
        rig.location = (0, ysm[i], 0)
        x = S(T["xray"], T["xray"] + .45, t) * (1 - S(T["pull"] - .28, T["pull"] - .02, t)); tt = max(0, t - T["tear"])
        pulse = 0 if t < T["tear"] else (.55 + .45 * math.cos(2 * math.pi * tt * 1.5)) * min(1, tt / .08)
        for s in XRAY_VALUES: s.default_value = x; s.keyframe_insert("default_value", frame=i)
        for s in PULSE_VALUES: s.default_value = pulse; s.keyframe_insert("default_value", frame=i)
        for l, e in ((key, 330), (rim, 260), (fill, 70)): l.energy = e * (1 - .72 * x); l.keyframe_insert("energy", frame=i)
        bg.inputs[1].default_value = .85 * (1 - .74 * x); bg.inputs[1].keyframe_insert("default_value", frame=i)
        for o, path in ((cam, "location"), (cam, "rotation_quaternion"), (cam_d, "lens"), (cam_d.dof, "focus_distance"), (rig, "location")): o.keyframe_insert(path, frame=i)
    return sc, track

def cuts(tl):
    return [int(round(tl["shots"][k] * tl["fps"])) for k in ("cut", "pull")]
