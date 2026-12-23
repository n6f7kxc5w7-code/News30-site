"""Blender scene for "Story behind the headline": The Runner in the
News30 grid room, one self-contained clip per shot (see library.mjs).

The Runner is a plain grey mannequin (assets/mannequin.json.gz, look fixed
in runner.py). Everything else is generated here; no external files.
Brand: petrol room #14262B, amber grid #F2A93B; x-ray: healthy tissue soft
red, the injured part coral #E07A5F.
"""
import gzip, json, math, os
import numpy as np
import bpy
from mathutils import Matrix, Vector
import anatomy, motion as M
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

def srgb(h): return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))
PETROL, AMBER, CORAL, CREAM, HEALTHY = srgb("#14262B"), srgb("#F2A93B"), srgb("#E07A5F"), srgb("#EDE9E0"), srgb("#C67F77")
XRAY_VALUES, PULSE_VALUES, TEAR_VALUES = [], [], []

def body_material(name, color, rough):
    m = bpy.data.materials.new(name); nt = nodes(m)
    solid = add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": (*color, 1), "Roughness": rough})
    lw = add(nt, "ShaderNodeLayerWeight", {"Blend": .32}).outputs["Facing"]
    rim = math_(nt, "POWER", lw, 2.2)
    glow = add(nt, "ShaderNodeEmission", {"Color": (.40, .62, .66, 1), "Strength": math_(nt, "MULTIPLY", rim, .75)})
    clear = add(nt, "ShaderNodeBsdfTransparent", {"Color": (.86, .91, .92, 1)})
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
            p = value(nt, "pulse"); PULSE_VALUES.append(p); tear = value(nt, "tear"); TEAR_VALUES.append(tear)
            # Each strand gives way at its own place and moment.
            su = math_(nt, "MULTIPLY", sep.outputs[0], 34); strand = math_(nt, "FLOOR", su); mid_ = math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", math_(nt, "FRACT", su), .5)); rnd = add(nt, "ShaderNodeTexWhiteNoise", {"W": strand}, noise_dimensions="1D"); r1 = rnd.outputs["Value"]
            r2 = add(nt, "ShaderNodeSeparateColor", {0: rnd.outputs["Color"]}).outputs[1]
            at = math_(nt, "ADD", .40, math_(nt, "MULTIPLY", r1, .10)); d = math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", sep.outputs[1], at))
            open_ = math_(nt, "MULTIPLY", math_(nt, "MAXIMUM", 0, math_(nt, "SUBTRACT", math_(nt, "MULTIPLY", tear, 1.5), r2)), math_(nt, "SUBTRACT", .066, math_(nt, "MULTIPLY", mid_, .085)))
            gap = math_(nt, "LESS_THAN", d, open_)
            edge = math_(nt, "SUBTRACT", d, open_); hot = math_(nt, "MULTIPLY", math_(nt, "EXPONENT", math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", edge, edge), -140)), p)
            col = add(nt, "ShaderNodeMix", {0: hot, 6: col, 7: (1, .72, .30, 1)}, data_type="RGBA").outputs[2]
            s = math_(nt, "MULTIPLY", math_(nt, "ADD", s, math_(nt, "MULTIPLY", hot, .55)), math_(nt, "SUBTRACT", 1, math_(nt, "MULTIPLY", gap, .93)))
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
    b = add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": rough, "Emission Color": (*line, 1), "Emission Strength": math_(nt, "MULTIPLY", g, .22)})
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
def build(tl, only=None):
    """only: indexes of the shots to bake (default: all 3D shots)."""
    bpy.ops.wm.read_factory_settings(use_empty=True); XRAY_VALUES.clear(); PULSE_VALUES.clear(); TEAR_VALUES.clear()
    sc = bpy.context.scene; fps = tl["fps"]; target = tl["target"]
    D = json.load(gzip.open(os.path.join(HERE, "assets/mannequin.json.gz"))); B = M.Body(D["bones"], D["sole"])
    # Every shot is its own block of Blender frames with a spare frame at
    # each end, so motion blur never reaches across a cut.
    frames, blocks = [], []
    for i, sh in enumerate(tl["shots"]):
        if sh["kind"] not in KINDS or (only is not None and i not in only): continue
        c = M.clip(B, sh["kind"], target, sh["frames"] / fps, fps, sh.get("k0", 0), sh.get("k1", 1)); blocks.append((sh, len(frames), len(c))); frames += c
    N = len(frames)

    # ── figure ──
    grey = body_material("grey", runner.GREY, .42); shorts = body_material("shorts", runner.SHORTS, .7); shoes = body_material("shoes", runner.SHOES, .55)
    objs = [mesh_obj("body", D["body"]["v"], D["body"]["f"], [grey]), mesh_obj("shorts", D["shorts"]["v"], D["shorts"]["f"], [shorts])]
    (hx, hy, hz), (rx_, ry_, rz_) = D["head"]; hv, hf = [], []
    for i in range(33):          # a plain egg: narrower at the chin, no face
        a = math.pi * i / 32; k = 1 - .20 * smooth01((math.cos(a) + .1) / 1.1)
        for j in range(48):
            b = 2 * math.pi * j / 48; hv.append((hx + rx_ * 1.0 * k * math.sin(a) * math.cos(b), hy + .012 * (1 - k) * -10 * .3 + ry_ * .92 * k * math.sin(a) * math.sin(b), hz - rz_ * .98 * math.cos(a)))
    hf = [(i * 48 + j, i * 48 + (j + 1) % 48, (i + 1) * 48 + (j + 1) % 48, (i + 1) * 48 + j) for i in range(32) for j in range(48)]
    objs.append(mesh_obj("head", hv, hf, [grey]))
    gv = []
    if runner.HAIR:
        gv, gf, gt = runner.hair(*D["head"])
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
    for o, wl in zip(objs, (D["weights"]["body"], D["weights"]["shorts"], [[[hb, 1]]] * len(hv), *([[[[hb, 1]]] * len(gv)] if len(gv) else []), neck_w, *shoe_w)):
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
    healthy = inner_material("healthy", HEALTHY, .60, True); hot = inner_material("injured", CORAL, 1.15, True, True); tendon = inner_material("tendon", srgb("#C9958A"), .55, True); bone = inner_material("bone", CREAM, .30)
    for nm, (seg, group, pts, r, flat, tissue) in anatomy.parts(Lt, Ls).items():
        for side, e in (("R", eT if seg == "thigh" else eS), ("L", eTL if seg == "thigh" else eSL)):
            q = np.array(pts) * [1 if side == "R" else -1, 1, 1]; v, f, uv = tube(q, r, squash=flat)
            mesh_obj(nm + side, v, f, [hot if side == "R" and group == target else tendon if tissue == "tendon" else healthy], uv=uv).parent = e
    for e, L, tag in ((eT, Lt, "R"), (eTL, Lt, "L")):
        v, f, uv = tube([(0, 0, .012), (0, 0, -.02), (0, -.004, -L * .25), (0, -.006, -L * .5), (0, 0, -L * .8), (0, 0, -L * .94), (0, 0, -L * .99)], [.018, .022, .0135, .0125, .015, .029, .024]); mesh_obj("femur" + tag, v, f, [bone]).parent = e
    for e in (eS, eSL):
        v, f, uv = tube([(0, 0, -.012), (0, 0, -.03), (0, -.004, -Ls * .25), (0, 0, -Ls * .6), (0, 0, -Ls * .92), (0, 0, -Ls * .99)], [.026, .028, .0125, .0105, .013, .018]); mesh_obj("tibia", v, f, [bone]).parent = e

    # ── room: petrol walls, soft amber grid, open top for soft light ──
    y1 = min(f["root"][1] for f in frames) - 12; y0 = 12; hw, ht = 4.5, 7.0; base = tuple(c * 2.3 for c in PETROL); soft = tuple(.72 * p_ * 2.3 + .28 * a_ for p_, a_ in zip(PETROL, AMBER))
    floor = grid_material("floor", base, soft, (0, 1), .50); wall = grid_material("wall", base, soft, (1, 2), .75); end = grid_material("end", base, soft, (0, 2), .75)
    for nm, q, mt in (("floor", [(-hw, y0, 0), (hw, y0, 0), (hw, y1, 0), (-hw, y1, 0)], floor), ("wl", [(-hw, y0, 0), (-hw, y1, 0), (-hw, y1, ht), (-hw, y0, ht)], wall), ("wr", [(hw, y1, 0), (hw, y0, 0), (hw, y0, ht), (hw, y1, ht)], wall), ("e1", [(-hw, y1, 0), (hw, y1, 0), (hw, y1, ht), (-hw, y1, ht)], end), ("e0", [(hw, y0, 0), (-hw, y0, 0), (-hw, y0, ht), (hw, y0, ht)], end)):
        mesh_obj(nm, q, [(0, 1, 2, 3)], [mt])
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; wn = nodes(w); AMB = 1.0
    bg = add(wn, "ShaderNodeBackground", {0: (.90, .97, 1, 1), 1: AMB}); sky = add(wn, "ShaderNodeBackground", {0: (*PETROL, 1), 1: .8})
    add(wn, "ShaderNodeOutputWorld", {0: add(wn, "ShaderNodeMixShader", {0: add(wn, "ShaderNodeLightPath").outputs["Is Camera Ray"], 1: bg.outputs[0], 2: sky.outputs[0]}).outputs[0]})

    # ── lights and camera follow the figure ──
    rig = bpy.data.objects.new("follow", None); sc.collection.objects.link(rig)
    def area(nm, loc, size, power, col):
        l = bpy.data.lights.new(nm, "AREA"); l.size = size; l.energy = power; l.color = col; o = bpy.data.objects.new(nm, l); o.location = loc
        o.rotation_euler = (Vector((0, 0, .9)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); o.parent = rig; return l
    LIGHTS = {area("key", (-2.6, -2.4, 4.2), 1.6, 1, (1, .95, .88)): 330, area("rim", (2.4, 3.0, 3.4), 1.2, 1, (1, .78, .48)): 330, area("fill", (3.2, -2.6, 2.2), 2.5, 1, (.80, .93, 1)): 80}
    cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam; cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 36
    cam.rotation_mode = "QUATERNION"; cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 4.0; S = M.smoothstep; track = {}; jobs = []
    seg, off, az0 = anatomy.focus(target, Lt, Ls); fb, al = ("upperleg01.R", B.al["thighR"]) if seg == "thigh" else ("lowerleg01.R", B.al["shankR"])
    for sh, b0, n in blocks:
        fr = frames[b0:b0 + n]; ys = np.array([f["root"][1] for f in fr]); k = np.exp(-.5 * (np.arange(-9, 10) / 4) ** 2); k /= k.sum()
        ysm = np.convolve(np.interp(np.arange(-9, n + 9), np.arange(n), ys) + np.concatenate([(np.arange(-9, 0)) * (ys[1] - ys[0]), np.zeros(n), np.arange(1, 10) * (ys[-1] - ys[-2])]), k, "valid")
        kind, var = sh["kind"], sh.get("variant", 0); prevq = None; at = lambda bone, al_, o, f: f["fk"][bone][1] + f["root"] + (f["fk"][bone][0] @ al_.T) @ np.array(o)
        for i, f in enumerate(fr):
            t = (i - 1) / fps; u = min(1, max(0, t * fps / max(1, sh["frames"] - 1))); hip = np.array([0, ysm[i], .92]); mid = at(fb, al, off, f); lens = 50
            def orbit(c, az, r, dz): a = math.radians(az); r *= anatomy.CLOSER.get(target, 1) if kind != "slow" and c is mid else 1; p_ = c + np.array([-math.cos(a) * r, math.sin(a) * r, dz]); p_[2] = max(p_[2], .13); return p_
            if kind == "sprint":
                pos, aim, lens = [(hip + [1.25 - .35 * u, -3.9 + 1.0 * u, -.50 + .1 * u], hip + [0, 0, .20 - .08 * u], 45), (hip + [-3.9, -.75 + .6 * u, .05], hip + [0, -.1, .06], 50),
                    (hip + [.95 - .3 * u, 3.6 - .6 * u, -.40], hip + [0, 0, .10], 46), (hip + [-2.1 + .2 * u, -.75, -.70], hip + [0, -.12, -.42], 42), (hip + [-1.9, -3.3 + .4 * u, .95], hip + [0, 0, .05], 48)][var % 5]
            elif kind == "slow":
                c = mid * .55 + (hip + [0, 0, -.15]) * .45
                pos, aim = [(orbit(c, az0 - 38 + 30 * u, 2.7 - .55 * u, .02), c), (orbit(c, -52 + 14 * u, 2.7 - .3 * u, -.25), c), (orbit(c, 112 - 28 * u, 2.5 - .3 * u, -.10), c)][var % 3]
            elif kind == "xray":
                knee = at("lowerleg01.R", B.al["shankR"], (0, 0, 0), f)
                pos, aim = [(orbit(mid, az0 - 24 + 30 * u, 1.75 - .22 * u, -.06), mid), (orbit(mid, az0 + 30 - 22 * u, 1.38 - .14 * u, .12), mid), (orbit(mid, az0 - 10 + 16 * u, 1.06 - .16 * u, .03), mid), (orbit(knee, az0 - 14 + 26 * u, 2.7 - .2 * u, .05), knee + [0, 0, .05])][var % 4]
            elif kind == "injury": pos, aim = orbit(mid, az0 - 4 + 14 * u, 1.22 - .22 * S(0, .5, u), .02), mid
            elif kind == "pullup":
                yend = ysm[-1]; follow = hip[1] * .55 + yend * .45; pos, aim, lens = [(np.array([-3.15 + .35 * u, follow + 1.35 - .15 * u, 1.0]), np.array([0, hip[1] - .12, .82 - .06 * u]), 46 + 4 * u), (np.array([-2.2, follow - 3.0 + .3 * u, .75]), np.array([0, hip[1] - .1, .84]), 46)][var % 2]
            else: pos, aim, lens = [(hip + [-2.5 + .3 * u, 1.75 - .2 * u, .12], hip + [0, -.16, -.08], 47), (hip + [-1.7 + .2 * u, -2.9 + .3 * u, .0], hip + [0, -.12, -.08], 47)][var % 2]
            if sh.get("headline"): pos, aim, lens = hip + [-1.9 + .2 * u, -3.5 + .3 * u, .25], hip + [0, -.12, .26], 46  # room for the headline card above the head
            F_ = b0 + i; cam.location = pos; q = (Vector(aim) - Vector(pos)).to_track_quat("-Z", "Y")
            if prevq and prevq.dot(q) < 0: q = -q
            prevq = q; cam.rotation_quaternion = q; cam_d.lens = lens; cam_d.dof.focus_distance = float(np.linalg.norm(np.array(aim) - pos)); rig.location = (0, ysm[i], 0)
            if 1 <= i <= sh["frames"]:
                c = q.conjugated() @ (Vector(mid) - Vector(pos)); z_ = lens / 36 / max(1e-6, -c.z); g = sh["frame0"] + i - 1; jobs.append((g, F_))
                track[g] = [round(.5 + c.x * z_ * tl["height"] / tl["width"], 4), round(.5 - c.y * z_, 4)]   # where the label points
            x = 0. if kind not in ("xray", "injury") else S(-.05, .40, t) if sh.get("enter") else 1.
            tear = pulse = 0.
            if kind == "injury": tear = S(.18, .75, u); pulse = min(1, max(0, (u - .14) / .06)) * (.62 + .38 * math.cos(2 * math.pi * 1.6 * t))
            elif kind == "xray" and sh.get("after"): tear = 1.; pulse = .45 + .25 * math.cos(2 * math.pi * .9 * t)
            for lst, val in ((XRAY_VALUES, x), (PULSE_VALUES, pulse), (TEAR_VALUES, tear)):
                for s_ in lst: s_.default_value = val; s_.keyframe_insert("default_value", frame=F_)
            for l, e in LIGHTS.items(): l.energy = e * (1 - .70 * x); l.keyframe_insert("energy", frame=F_)
            bg.inputs[1].default_value = AMB * (1 - .45 * x); bg.inputs[1].keyframe_insert("default_value", frame=F_)
            for o, path in ((cam, "location"), (cam, "rotation_quaternion"), (cam_d, "lens"), (cam_d.dof, "focus_distance"), (rig, "location")): o.keyframe_insert(path, frame=F_)
    return sc, track, jobs

KINDS = ("sprint", "slow", "xray", "injury", "pullup", "hold")
