"""Blender scene for "Story behind the headline": The Runner in a place
and an outfit that fit the story, one self-contained clip per shot (see
library.mjs).

The Runner is always the same grey mannequin with the same hair
(assets/mannequin.json.gz, runner.py). Clothes: outfits.py; places:
places.py. Everything is generated here; no external files.
X-ray: healthy tissue soft red, the injured part coral #E07A5F.
"""
import gzip, json, math, os
import numpy as np
import bpy
from mathutils import Matrix, Vector
import anatomy, motion as M
import runner

HERE = os.path.dirname(os.path.abspath(__file__))
from bl import *
from bl import XR, XRAY_VALUES, PULSE_VALUES, TEAR_VALUES
import outfits, places, organs, props, shots, sets, acts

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
def secondary(objs, clothes, hair, D, frames, fps, start):
    """What follows the movement a moment later: hair bounces, cloth
    flutters at its edges, the chest breathes. As shape keys."""
    N = len(frames); hd = np.array([f["fk"]["head"][1] + f["root"] for f in frames]); cut = np.concatenate([[True], np.abs(np.diff(hd[:, 1])) > .6]); vel = np.gradient(hd, axis=0) * fps; acc = np.clip(np.gradient(vel, axis=0) * fps, -60, 60)
    def spring(a, k=190., c=11.):
        x = v = 0.; out = []
        for i in range(N):
            if cut[i]: x = v = 0.
            for _ in range(8): v += (-k * x - c * v - (0 if cut[i] else a[i])) / (fps * 8); x += v / (fps * 8)
            out.append(x)
        return np.clip(np.array(out) / .06, -1, 1)
    def key(o, name, off, val):
        if not o.data.shape_keys: o.shape_key_add(name="Basis")
        k = o.shape_key_add(name=name); base = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", base); k.data.foreach_set("co", (base.reshape(-1, 3) + off).astype(np.float32).ravel()); k.slider_min, k.slider_max = -1, 1
        for i in range(N): k.value = float(val[i]); k.keyframe_insert("value", frame=start + i)
    co = lambda o: np.array([v.co for v in o.data.vertices]); nor = lambda o: np.array([v.normal for v in o.data.vertices])
    if hair:
        c, r = np.array(D["head"][0]), np.array(D["head"][1]); p = co(hair); w = np.clip((np.linalg.norm((p - c) / r, axis=1) - 1.02) / .30, 0, 1)[:, None] ** 1.3; key(hair, "bounce", w * [0, .004, .030], spring(acc[:, 2])); key(hair, "sway", w * [0, .032, .004], spring(acc[:, 1]))
    t = np.arange(N) / fps; run = np.clip(np.abs(vel[:, 1]) / 6, .12, 1); chest = lambda p: np.exp(-((p[:, 2] - .40) / .13) ** 2 - (p[:, 0] / .17) ** 2) * (np.abs(p[:, 0]) < .21)
    for o in clothes:
        p, n = co(o), nor(o); q = o.data.attributes.get("hem"); 
        if q is None or len(p) < 200: continue
        hem = np.empty(len(p), np.float32); q.data.foreach_get("value", hem); loose = np.exp(-np.clip(hem, 0, 1) / .085)[:, None] * (o.name.split(".")[0] not in ("socks", "under")); up_ = lambda x: .5 + .5 * x      # only ever outwards, so nothing shows through
        key(o, "flutA", n * loose * .015 * up_(np.sin(p[:, 2:3] * 34 + p[:, 0:1] * 21)), run * up_(np.sin(2 * np.pi * 3.1 * t))); key(o, "flutB", n * loose * .015 * up_(np.cos(p[:, 2:3] * 27 - p[:, 0:1] * 25)), run * up_(np.sin(2 * np.pi * 4.3 * t + 1)))
    for o in [objs[0], *clothes]: p = co(o); w = chest(p); (w.max() > .2) and key(o, "breath", nor(o) * w[:, None] * .009, .5 - .5 * np.cos(2 * np.pi * .62 * t))

def figure(sc, D, frames, look, start=0, rival=False, fps=24):
    """The mannequin, dressed and animated. rival: the other player in a
    collision: same body, no hair, other plain colours. → its objects"""
    N = len(frames); grey = body_material("grey", runner.GREY, .34, premium=True); clothes, cloth_w, bare, shoes = outfits.dress(D, look, rival)
    objs = [mesh_obj("body", D["body"]["v"], bare, [grey])]
    (hx, hy, hz), (rx_, ry_, rz_) = D["head"]; hv, hf = [], []
    for i in range(33):          # a plain egg: narrower at the chin, no face
        a = math.pi * i / 32; k = 1 - .20 * smooth01((math.cos(a) + .1) / 1.1)
        for j in range(48):
            b = 2 * math.pi * j / 48; hv.append((hx + rx_ * 1.0 * k * math.sin(a) * math.cos(b), hy + .012 * (1 - k) * -10 * .3 + ry_ * .92 * k * math.sin(a) * math.sin(b), hz - rz_ * .98 * math.cos(a)))
    hf = [(i * 48 + j, i * 48 + (j + 1) % 48, (i + 1) * 48 + (j + 1) % 48, (i + 1) * 48 + j) for i in range(32) for j in range(48)]
    objs.append(mesh_obj("head", hv, hf, [grey]))
    gv = []
    if runner.HAIR and not rival:
        gv, gf, gt = runner.hair(*D["head"])
        objs.append(mesh_obj("hair", gv, gf, [hair_material()])); tone = objs[-1].data.attributes.new("tone", "FLOAT", "POINT"); tone.data.foreach_set("value", gt)
    nb_, hd_ = np.array(D["bones"]["neck01"]["head"]), np.array(D["bones"]["head"]["head"])   # plain neck post
    nv, nf, _ = tube([(0, -.030, .572), (0, -.028, .590), (0, -.027, .608), (0, -.027, .625), (0, -.030, .66), (0, -.034, .70), (0, -.038, .74), (0, -.046, .785)], [.092, .078, .067, .0615, .0585, .0560, .054, .050]); objs.append(mesh_obj("neck", nv, nf, [grey])); nm = D["weights"]["names"]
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
    hb = D["weights"]["names"].index("head"); objs += clothes
    for o, wl in zip(objs, (D["weights"]["body"], [[[hb, 1]]] * len(hv), *([[[[hb, 1]]] * len(gv)] if len(gv) else []), neck_w, *shoe_w, *cloth_w)):
        gs = [o.vertex_groups.new(name=n) for n in D["weights"]["names"]]
        for i, lst in enumerate(wl):
            for j, w in lst: gs[j].add([i], w, "REPLACE")
        md = o.modifiers.new("rig", "ARMATURE"); md.object = arm; md.use_deform_preserve_volume = True
        if o is not objs[0] and o not in clothes or o.get("hard"): continue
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
            pb.keyframe_insert("location", frame=start + i); pb.keyframe_insert("rotation_quaternion", frame=start + i)
    secondary(objs, clothes, next((o for o in objs if o.name.startswith("hair")), None), D, frames, fps, start)
    return objs

def place_of(tl, sh): return sh.get("place") or tl.get("place") or ""
def drop_at(tl):
    """The frame of the impact word, when the price moves."""
    return next((s["frame0"] for s in tl["shots"] if s.get("impact")), tl["shots"][-1]["frame0"] // 2)
def price(tl, f):
    """How much of the line on the price board is drawn (kit/stage.py board):
    calm until the impact word, then the move, then a slow tail."""
    d = drop_at(tl); a = next((s["frame0"] for s in tl["shots"] if s.get("place") == "trading floor"), 0)
    h = max(a + 1, d - 66)      # it hangs still for the last moments before
    return float(np.interp(f, [a, h, d, d + 8, d + 14, tl["shots"][-1]["frame0"]], [.14, .525, .535, .62, .65, 1.]))
def room(tl):
    """What the open ground must keep free: the thing at its real size, or
    the crowd (kit/sets_open.py)."""
    sub = tl.get("subject") or {}
    if "object" in sub:
        W, L, H = props.OBJECTS[sub["object"]](sub["size"]); bpy.context.view_layer.update(); long = sub["object"] in props.LONG
        q = np.array([o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box]); lo, hi = q.min(0), q.max(0); bpy.ops.wm.read_factory_settings(use_empty=True)
        if long: side = W / 2 + max(2.6, L * .035) + 1.3; return dict(x0=-side - 3.5, x1=W / 2 + 2., front=L + 6., back=4., tall=H, kind=sub["object"], foot=(0, -3.2 - L / 2, W))
        if sub["object"] == "rocket": return dict(x0=-.10 * H - 2.5, x1=.27 * H + 2, front=.16 * H + .1 * H + 3, back=4., tall=H, kind="rocket", foot=(0, -max(6, H * .16), H * .084))
        return dict(x0=min(-4., float(lo[0]) - 2), x1=max(4., float(hi[0]) + 2), front=-float(lo[1]) + 3, back=4., tall=H, kind=sub["object"], foot=(0, float(lo[1] + min(hi[1], 0)) / 2, W))
    if "count" in sub and "volume" not in sub and "each" in sub:
        n = sub["count"]
        if sub["unit"] == "distance": return dict(x0=-22., x1=22., front=n * 1.32 + 6, back=4., tall=3.)
        q = props.spots(n, .92, 1.25) if sub["unit"] == "people" else props.spots(math.ceil(n / (4 * max(3, min(9, round((n / 9) ** .42))))), 2.15, 2.2); return dict(x0=float(q[:, 0].min()) - 1.6, x1=float(q[:, 0].max()) + 1.6, front=-float(q[:, 1].min()) + 2, back=float(q[:, 1].max()) + 2, tall=4.)
    return {}
def build(tl, only=None, place=None):
    """only: indexes of the shots to bake (default: all 3D shots). place: only
    the shots filmed there (render.py goes from one place to the next)."""
    here_ = place if place is not None else tl.get("place") or ""; props.PLACE_ROCKET = None; bpy.ops.wm.read_factory_settings(use_empty=True); free = room(tl) if here_ == "open ground" else {}
    bpy.ops.wm.read_factory_settings(use_empty=True); XRAY_VALUES.clear(); PULSE_VALUES.clear(); TEAR_VALUES.clear(); sets.CLOCKS.clear(); places.CHART_VALUES.clear(); places.TURF.clear(); places.STAND.clear()
    sc = bpy.context.scene; fps = tl["fps"]; target = tl.get("target") or ("knee" if tl.get("contact") else None)
    # A set of the asset library (kit/) is built first: it says where the
    # Runner stands in it. Its shots are of the kind "scene".
    lib = None; old_ = set(bpy.data.objects)
    place = here_
    if here_ and here_ not in places.MOOD: from kit import core, stage; core.CLOCKS.clear(); lib = stage.ready(here_, tl.get("light", "night") == "night", free, (tl.get("trend") or None) if tl.get("topic") == "stock" and here_ == "trading floor" else None)
    lib_objs = [o for o in bpy.data.objects if o not in old_]
    D = json.load(gzip.open(os.path.join(HERE, "assets/mannequin.json.gz"))); B = M.Body(D["bones"], D["sole"])
    # Every shot is its own block of Blender frames with a spare frame at
    # each end, so motion blur never reaches across a cut.
    frames, blocks = [], []
    for i, sh in enumerate(tl["shots"]):
        if sh["kind"] not in KINDS or (only is not None and i not in only) or place_of(tl, sh) != here_: continue
        c = lib and sh["kind"] == "scene" and lib.act(B, sh, fps) or acts.clip(B, sh["kind"], sh, tl, fps) or M.clip(B, sh["kind"], "knee" if target == "acl" else target or "knee", sh["frames"] / fps, fps, sh.get("k0", 0), sh.get("k1", 1), sh.get("ramp", False)); blocks.append((sh, len(frames), len(c))); frames += c
    N = len(frames)

    look = tl.get("look", "athletics"); inside = target in organs.FOCUS; kinds = {sh["kind"] for sh, _, _ in blocks}; ticks = []; N = len(frames)
    # Things that only exist in some shots: hidden with a call per frame
    # (render.py runs them after setting the frame).
    span = {}; [span.setdefault(sh["kind"], []).append((b0, b0 + n)) for sh, b0, n in blocks]
    def only_in(objs, *ks): ticks.append(lambda f: [setattr(o, "hide_render", not any(a <= f < b for k in ks for a, b in span.get(k, []))) for o in objs])
    me = figure(sc, D, frames, look, fps=fps)
    if lib:
        held = stage.carry(lib, frames); lib_objs += held
        # What he holds belongs to one movement only: nobody shakes hands with a tray.
        if lib.star.get("hold"): ticks.append(lambda f: shot_at[f][0]["kind"] == "scene" and shot_at[f][0].get("move") != (lib.star.get("move") or lib.spec["move"]) and [setattr(o, "hide_render", True) for o in held])
    if any(k in span for k in acts.ALONE): ticks.append(lambda f: [setattr(o, "hide_render", any(a <= f < b for k in acts.ALONE for a, b in span.get(k, []))) for o in me])
    for sh, b0, n in blocks:
        if sh["kind"] == "clash": only_in(figure(sc, D, M.clash(B, sh["frames"] / fps, fps, target or "knee")[1], look, b0, True, fps), "clash")
        if sh["kind"] == "daze": [only_in(figure(sc, D, fr, look, b0, True, fps), "daze") for fr in acts.helpers(B, n, fps, sh["frame0"] / fps)]

    # ── inside the body: an organ, or the leg (below) ──
    def follow(bone, name):
        """An empty that carries things modelled in the rest pose."""
        e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.rotation_mode = "QUATERNION"; h = np.array(D["bones"][bone]["head"]); prev = None
        for i, fr in enumerate(frames):
            R, p = fr["fk"][bone]; q = Matrix(R.tolist()).to_quaternion()
            if prev and prev.dot(q) < 0: q = -q
            prev = q; e.location = p + fr["root"] - R @ h; e.rotation_quaternion = q; e.keyframe_insert("location", frame=i); e.keyframe_insert("rotation_quaternion", frame=i)
        return e
    lit = []
    if inside:
        parts_, lit = organs.build(D, target)
        for bone, obs in parts_.items():
            e = follow(bone, "in_" + bone); [setattr(o, "parent", e) for o in obs]
        only_in([o for obs in parts_.values() for o in obs], "xray", "injury", "recovery", "scan", "organ", "trouble", *acts.XRAY)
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
    leg0 = set(bpy.data.objects)
    if target and not inside:
        healthy = inner_material("healthy", HEALTHY, .60, True); hot = inner_material("injured", CORAL, 1.15, True, True); tendon = inner_material("tendon", srgb("#C9958A"), .55, True); bone = inner_material("bone", CREAM, .30)
        for nm, (seg, group, pts, r, flat, tissue) in anatomy.parts(Lt, Ls).items():
            if not anatomy.shown(nm, group, target): continue
            for side, e in (("R", eT if seg == "thigh" else eS), ("L", eTL if seg == "thigh" else eSL)):
                q = np.array(pts) * [1 if side == "R" else -1, 1, 1]; v, f, uv = tube(q, r, squash=flat)
                mesh_obj(nm + side, v, f, [hot if side == "R" and group == target else tendon if tissue == "tendon" else healthy], uv=uv).parent = e
        for e, L, tag in ((eT, Lt, "R"), (eTL, Lt, "L")):
            v, f, uv = tube([(0, 0, .012), (0, 0, -.02), (0, -.004, -L * .25), (0, -.006, -L * .5), (0, 0, -L * .8), (0, 0, -L * .94), (0, 0, -L * .99)], [.018, .022, .0135, .0125, .015, .029, .024]); mesh_obj("femur" + tag, v, f, [bone]).parent = e
        for e in (eS, eSL):
            v, f, uv = tube([(0, 0, -.012), (0, 0, -.03), (0, -.004, -Ls * .25), (0, 0, -Ls * .6), (0, 0, -Ls * .92), (0, 0, -Ls * .99)], [.026, .028, .0125, .0105, .013, .018]); mesh_obj("tibia", v, f, [bone]).parent = e
        only_in(list(set(bpy.data.objects) - leg0), "xray", "injury", "recovery", "organ", "trouble", *acts.XRAY)

    # ── place ──
    place = here_ or look; before = set(bpy.data.objects); AMB, POWER = places.build(place, tl.get("trend", -1)) if not lib else lib.mood(); C = {}; sub = tl.get("subject") or {}; sub = {} if lib and here_ != "open ground" and {"object", "count", "volume", "ball"} & set(sub) else sub;      # the huge thing stands in one place only
    props.KEEP.clear(); props.KEEP.update(o.name for o in bpy.data.objects)
    facts, tk, extra = acts.build({**tl, "subject": sub}, D, B, frames, blocks, fps); ticks += tk
    def pad(H, y):      # the same rocket as on the launch pad, at its real size
        g_ = H / 44; lib.put("rocket", (0, y, .012 * H), 0, g_, air=True, ok=True, h=44.); lib.put("launch tower", (9.6 * g_, y + g_, 0), 0, g_, air=True, ok=True, h=48., reach=5.6); lib.build("pad", lambda b: b.box((0, y, .006 * H), (.30 * H, .20 * H, .012 * H), "darkconcrete", .1))
        for s in (-1, 1): lib.area((s * .30 * H, y - .45 * H if s > 0 else y + .4 * H, 2), (0, y, H * .5), H * .1, 3.6 * H * H if lib.night else .5 * H * H, (1, .96, .88), spot=70)
    props.PLACE_ROCKET = pad if lib else None
    if "object" in sub: C = props.scale_scene(sub["object"], sub["size"]); only_in(C["refs"], "compare")
    if "each" in sub and "count" in sub and "volume" not in sub:
        rings, C["crowd"], C["tall"] = props.crowd(D, B, sub["unit"], sub["count"]); first = next((k for k, q in enumerate(tl["shots"]) if q["kind"] == "many"), None)
        def grown(f):
            """How much of the crowd is there: it fills up during the first
            run of "many" shots; before that, nobody."""
            for sh, b0, n in blocks:
                if b0 <= f < b0 + n:
                    k = tl["shots"].index(sh)
                    if first is None or sh["kind"] == "above" or sh.get("full"): return 1.
                    if k < first: return 0.
                    if sh["kind"] != "many": return 1.
                    return sh["k0"] + (sh["k1"] - sh["k0"]) * min(1, max(0, (f - b0) / max(1, n - 1) * 1.15))
            return 1.
        ticks.append(lambda f, R=rings: [setattr(c, "hide_render", (i + .5) / len(R) > grown(f) + 1e-6) for i, c in enumerate(R)]); C["grown"] = grown
    if "flow" in kinds:
        old = set(bpy.data.objects)
        for sh, b0, n in blocks:
            if sh["kind"] != "flow": continue
            for o, p0, p1, sp, r0 in organs.vessel(sub.get("agent", "cells"), 3 + b0):
                for F_, p, k in ((b0, p0, 0), (b0 + n, p1, 1)): o.location = p; o.rotation_euler = r0 + sp * k * (n / fps) / 2.5; o.keyframe_insert("location", frame=F_); o.keyframe_insert("rotation_euler", frame=F_)
                for fc in curves(o):
                    for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
            only = [o for o in bpy.data.objects if o not in old]; old |= set(only); ticks.append(lambda f, O=only, a=b0, b=b0 + n: [setattr(o, "hide_render", not a <= f < b) for o in O])
    C.update(facts)
    # ── the two sets: the place, and the grid lab for x-rays and data ──
    setof = lambda sh: sh.get("set") or ("lab" if sh["kind"] in LAB else "place"); shot_at = {}
    for sh, b0, n in blocks:
        for F_ in range(b0, b0 + n): shot_at[F_] = (sh, b0)
    now = lambda f: (lambda sh, b0: sh["frame0"] / fps + (f - b0 - 1) / fps * sh.get("rate", 1))(*shot_at[f]) if f in shot_at else 0.
    if places.STAND:
        g = tl.get("scene") or {}; objs_, tk, C["night"] = sets.night(**places.STAND, sport=look, clock_text=str(g.get("clock") or {"soccer": "89:30", "baseball": "9"}.get(look, "1:30"))[:6], score=[str(x) for x in (g.get("score") or [21, 21])], period=str(g.get("period") or {"football": "4TH", "basketball": "4TH", "baseball": "INN"}.get(look, ""))[:4], indoor=look == "basketball", shown=next((sh["frame0"] / fps for sh in tl["shots"] if sh["kind"] == "board"), 0.)); ticks += [lambda f, k=k: setof(shot_at[f][0]) == "place" and k(f, now(f)) for k in tk]
        if places.TURF and look != "baseball" and any(setof(sh) == "place" for sh, _, _ in blocks): sets.turf(lines=places.TURF.get("lines")) if look != "athletics" else None
        # Grass, dirt and sweat fly in the same slow motion as the figure.
        soft_ = {"football": ((.030, .085, .018), (.055, .13, .028), (.075, .040, .018)), "soccer": ((.030, .085, .018), (.055, .13, .028), (.075, .040, .018)), "baseball": ((.24, .11, .05), (.17, .072, .032)), "athletics": ((.20, .05, .025),)}.get(look)
        for sh, b0, n in blocks:
            if sh["kind"] not in ("sprint", "slow", "feet", "pullup", "clash") and not (sh["kind"] == "strike" and C.get("move") == "kick"): continue
            fr = frames[b0:b0 + n]; hits, sweat = [], []; ph = [f.get("run") for f in fr]; tau = np.arange(n) / fps * (.28 if sh["kind"] in ("clash", "strike") else 1)
            if ph[0] is not None: tau = np.array(ph) / M.RUN if sh["kind"] != "pullup" else np.arange(n) / fps
            for i in range(1, n):
                if ph[0] is not None and soft_:
                    for at_, up in ((0., (0, -.6, 1.3)), (.15, (0, 3.0, 2.5))):        # it lands; it pushes off
                        for G, o_ in (("R", 0.), ("L", .5)):
                            if math.floor(ph[i] - at_ - o_) > math.floor(ph[i - 1] - at_ - o_): q = B.soles(fr[i]["fk"])[G][1] + fr[i]["root"]; hits.append((tau[i], (q[0], q[1], .02), up, 70 if at_ else 34, (.75, .9, .9)))
                if int(tau[i] / .07) > int(tau[i - 1] / .07) and sh["kind"] not in ("clash", "strike"): h = fr[i]["fk"]["head"][1] + fr[i]["root"]; sweat.append((tau[i], h + [0, -.05, .04], (0, -3.6, .7), 3, (.55, .6, .5)))
            if sh["kind"] == "clash": i = int(M.HIT * n); h = fr[i]["fk"]["head"][1] + fr[i]["root"]; sweat.append((tau[i], h, (0, -1, 1.2), 46, (1.6, 1.6, 1.3))); soft_ and hits.append((tau[i], (0, h[1], .03), (0, 0, 2.2), 150, (1.4, 1.4, 1.2)))
            if sh["kind"] == "strike" and soft_: q = C["rest"]; hits.append((sh.get("hit", .12) * sh["frames"] / fps * .28, (q[0], q[1] + .05, .03), (0, -5.5, 2.6), 130, (.8, 1.1, .9)))
            for bursts, cols, size, streak in ((hits, soft_, .0062, .013), (sweat, ((.72, .80, .82),), .0034, .010)):
                ob, mv = sets.debris(bursts, cols, size=size, streak=streak) if bursts else ([], None)
                if ob: ticks.append(lambda f, o=ob[0], mv=mv, b0=b0, n=n, tau=tau: (setattr(o, "hide_render", not b0 <= f < b0 + n), mv(tau[f - b0]) if b0 <= f < b0 + n else None))
    extra_ = set(extra); world_ = [o for o in bpy.data.objects if o not in before and o not in extra_ and not o.name.startswith("debris")] + lib_objs
    if lib: ticks.append(lambda f: setof(shot_at[f][0]) == "place" and lib.tick(now(f)))
    lab_ = []
    if any(setof(sh) == "lab" for sh, _, _ in blocks): lab_, tk = sets.lab(); lab_ += extra; ticks += [lambda f, k=k: setof(shot_at[f][0]) == "lab" and k(f, now(f)) for k in tk]
    here = {}
    def swap(f):
        """Only one set is there at a time; hidden things cost nothing."""
        s_ = setof(shot_at[f][0])
        if here.get("set") == s_: return
        here["set"] = sc["set"] = s_
        for o in lab_: o.hide_render = s_ != "lab"
        for o in world_:
            if s_ == "lab": o.hide_render, o["was"] = True, o.hide_render if "was" not in o else o["was"]
            elif "was" in o: o.hide_render = bool(o["was"])
    ticks.insert(0, swap); ticks.append(lambda f: [setattr(v, "default_value", now(f)) for v in sets.CLOCKS])
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; wn = nodes(w)
    bg = add(wn, "ShaderNodeBackground", {0: (.90, .97, 1, 1), 1: AMB}); sky = add(wn, "ShaderNodeBackground", {0: (*PETROL, 1), 1: .8}) if place in ("office", "clinic") else places.night_sky(wn, 0. if place == "open" else 1.)
    # Shiny things reflect a real room at night (CC0, assets/CREDITS.md).
    im = bpy.data.images.load(os.path.join(HERE, "../../assets/hdri", "studio.exr" if place in ("office", "clinic") else "night.exr"), check_existing=True); env = add(wn, "ShaderNodeTexEnvironment"); env.image = im; refl = add(wn, "ShaderNodeBackground", {0: env.outputs[0], 1: .55 if place in ("office", "clinic") else 1.1}); lp = add(wn, "ShaderNodeLightPath").outputs
    add(wn, "ShaderNodeOutputWorld", {0: add(wn, "ShaderNodeMixShader", {0: lp["Is Camera Ray"], 1: add(wn, "ShaderNodeMixShader", {0: lp["Is Glossy Ray"], 1: bg.outputs[0], 2: refl.outputs[0]}).outputs[0], 2: sky.outputs[0]}).outputs[0]})
    if lib: bg = stage.world(sc, lib)

    # ── lights and camera follow the figure ──
    rig = bpy.data.objects.new("follow", None); sc.collection.objects.link(rig)
    def area(nm, loc, size, power, col):
        l = bpy.data.lights.new(nm, "AREA"); l.size = size; l.energy = power; l.color = col; o = bpy.data.objects.new(nm, l); o.location = loc
        o.rotation_euler = (Vector((0, 0, .9)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); o.parent = rig; return l
    low = .68 if place in ("office", "clinic") else 1   # under the ceiling
    LIGHTS = {area("key", (-2.6, -2.4, 4.2 * low), 1.6, 1, (1, .95, .88)): 270, area("rim", (2.4 * low, 3.0 * low, 3.4 * low * 1.2), 1.2, 1, (.86, .93, 1) if place in ("office", "clinic") else (1, .78, .48)): 220 if place in ("office", "clinic") else 640, area("fill", (3.2, -2.6, 2.2), 2.5, 1, (.80, .93, 1)): 130}
    cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam; cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 36; cam_d.clip_end = 6000; cam_d.clip_start = .02
    cam.rotation_mode = "QUATERNION"; cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 4.0; S = M.smoothstep; track = {}; jobs = []
    if inside: fb, spot, az0, near_, _ = organs.FOCUS[target]; al = np.eye(3); off = np.array(spot) - D["bones"][fb]["head"]
    else: seg, off, az0 = anatomy.focus(target or "knee", Lt, Ls); near_ = 1; fb, al = ("upperleg01.R", B.al["thighR"]) if seg == "thigh" else ("lowerleg01.R", B.al["shankR"])
    chest0 = np.array([0, -.02, .40]) - D["bones"]["spine02"]["head"]
    for sh, b0, n in blocks:
        fr = frames[b0:b0 + n]; ys = np.array([f["root"][1] for f in fr]); k = np.exp(-.5 * (np.arange(-9, 10) / 4) ** 2); k /= k.sum()
        ysm = np.convolve(np.interp(np.arange(-9, n + 9), np.arange(n), ys) + np.concatenate([(np.arange(-9, 0)) * (ys[1] - ys[0]), np.zeros(n), np.arange(1, 10) * (ys[-1] - ys[-2])]), k, "valid")
        ys0 = [(float(a), float(b)) for a, b in zip(*(np.convolve(np.pad([f["root"][j] for f in fr], 9, mode="edge"), k, "valid") for j in (0, 1)))]; kind, var = sh["kind"], sh.get("variant", 0); prevq = None; at = lambda bone, al_, o, f: f["fk"][bone][1] + f["root"] + (f["fk"][bone][0] @ al_.T) @ np.array(o)
        for i, f in enumerate(fr):
            t = (i - 1) / fps; u = min(1, max(0, t * fps / max(1, sh["frames"] - 1))); hip = np.array([0, ysm[i], .92]); mid = C["spin"] if kind == "spin" and "spin" in C else at(fb, al, off, f); lens = 50
            def orbit(c, az, r, dz): a = math.radians(az); r *= anatomy.CLOSER.get(target, near_ if inside else 1) if kind in ("xray", "injury") and c is mid else 1; p_ = c + np.array([-math.cos(a) * r, math.sin(a) * r, dz]); p_[2] = max(p_[2], .13); return p_
            chest = at("spine02", np.eye(3), chest0, f)
            foot = B.soles(fr[-2]['fk'])['R' if fr[-2].get('phase', 0) < .5 else 'L'][1] + fr[-2]['root'] if kind == 'feet' else hip
            look_ = dict(C, foot=foot, low=target != "concussion", hip=hip, mid=mid, chest=chest, az=az0, close=near_, orbit=orbit, grow=C["grown"](b0 + i) if "grown" in C else 1., fresh=not sh.get("k0", 0))
            new = acts.camera(kind, var, u, look_, b0 + i) or shots.camera(kind, var, sh.get("k0", 0) + (sh.get("k1", 1) - sh.get("k0", 0)) * u if kind == "rise" else u, look_)
            if new: pos, aim, lens = new
            elif kind == "scene": pos, aim, lens = lib.view(var, u, f["root"], fr[1]["root"])
            elif kind == "flow": pos, aim, lens = organs.AT + [.25 * math.sin(2 * u), 3.0 - 1.6 * u, .15 * math.cos(2.4 * u)], organs.AT + [.35, -9., .1], 30
            elif kind == "sprint":
                pos, aim, lens = [(hip + [1.25 - .35 * u, -3.9 + 1.0 * u, -.50 + .1 * u], hip + [0, 0, .20 - .08 * u], 45), (hip + [-3.9, -.75 + .6 * u, .05], hip + [0, -.1, .06], 50),
                    (hip + [.95 - .3 * u, 3.6 - .6 * u, -.40], hip + [0, 0, .10], 46), (hip + [-2.1 + .2 * u, -.75, -.70], hip + [0, -.12, -.42], 42), (hip + [-1.9, -3.3 + .4 * u, .95], hip + [0, 0, .05], 48)][var % 5]
            elif kind == "slow":
                c = mid * .55 + (hip + [0, 0, -.15]) * .45
                pos, aim = [(orbit(c, az0 - 38 + 30 * u, 2.7 - .55 * u, .02), c), (orbit(c, -52 + 14 * u, 2.7 - .3 * u, -.25), c), (orbit(c, 112 - 28 * u, 2.5 - .3 * u, -.10), c)][var % 3]
            elif kind == "xray":
                if target == "concussion": var = var % 3
                knee = at("lowerleg01.R", B.al["shankR"], (0, 0, 0), f)
                pos, aim = [(orbit(mid, az0 - 24 + 30 * u, 1.75 - .22 * u, -.06), mid), (orbit(mid, az0 + 30 - 22 * u, 1.38 - .14 * u, .12), mid), (orbit(mid, az0 - 10 + 16 * u, 1.06 - .16 * u, .03), mid), (orbit(knee, az0 - 14 + 26 * u, 2.7 - .2 * u, .05), knee + [0, 0, .05])][var % 4]
            elif kind == "injury": pos, aim = orbit(mid, az0 - 4 + 14 * u, 1.22 - .22 * S(0, .5, u), .02), mid
            elif kind == "pullup":
                yend = ysm[-1]; follow = hip[1] * .55 + yend * .45; pos, aim, lens = [(np.array([-3.15 + .35 * u, follow + 1.35 - .15 * u, 1.0]), np.array([0, hip[1] - .12, .82 - .06 * u]), 46 + 4 * u), (np.array([-2.2, follow - 3.0 + .3 * u, .75]), np.array([0, hip[1] - .1, .84]), 46)][var % 2]
            elif kind == "walk": pos, aim, lens = [(np.array([-1.15, -1.9 + .2 * u, .55]), hip + [0, 0, .20 + .05 * u], 34), (hip + [-2.75, -.35 + .5 * u, .15], hip + [0, -.15, .08], 34)][var % 2]
            elif kind == "screen": pos, aim, lens = [(hip + [-.95 + .25 * u, 2.45 - .75 * u, .66], np.array([.10, -3.6, 1.62]), 30 + 4 * u), (hip + [1.05 - .2 * u, 2.3 - .7 * u, .70], np.array([-.05, -3.6, 1.62]), 31),
                                                             (np.array([1.5 - 1.5 * u, -1.75, 1.75 - .15 * u]), np.array([.55 - 1.35 * u, -3.6, 1.72 - .28 * u]), 34),      # along the falling (or rising) line
                                                             (hip + [.62 - .5 * u, -1.35, .52], hip + [0, 0, .60], 44)][var % 4]                                               # the face, lit by it
            elif kind in ("shock", "cheer"): pos, aim, lens = [(hip + [-.75 + .1 * u, -2.35 + .55 * u, .34], hip + [0, 0, .42 + .06 * u], 34), (hip + [-2.1 + .2 * u, .95, .42], hip + [0, -.1, .30], 34)][var % 2]
            elif kind == "slump": pos, aim, lens = [(hip + [-2.35 + .2 * u, 1.35 + .1 * u, .55], hip + [0, -.55, .16], 30), (hip + [-1.2, -2.25 + .3 * u, .10], hip + [0, 0, .26], 34)][var % 2]
            else: pos, aim, lens = [(hip + [-2.5 + .3 * u, 1.75 - .2 * u, .12], hip + [0, -.16, -.08], 47), (hip + [-1.7 + .2 * u, -2.9 + .3 * u, .0], hip + [0, -.12, -.08], 47)][var % 2]
            if sh.get("headline"): pos, aim, lens = (np.array([-1.5 + .1 * u, -2.75 + .15 * u, .62]), np.array([0, -.2, 1.02]), 40) if kind == "down" else (hip + [-.62 + .06 * u, -2.95 + .15 * u, .20], hip + [0, 0, .42], 32) if tl.get("topic") in ("crowd", "scale") else (hip + [-1.2 + .1 * u, -2.75 + .15 * u, .20], hip + [0, 0, .42], 30) if place in ("office", "clinic") else (hip + [-1.9 + .2 * u, -3.5 + .3 * u, .25], hip + [0, -.12, .26], 46)  # room for the headline card above the head
            if lib and kind == "scene":
                hd = f["fk"]["head"][1] + f["root"]
                if sh.get("was") == "organ" and hasattr(lib, "focus"): mid = np.array(lib.focus, float)
                # Room for the headline card: his head in the middle of the picture, nothing cut off.
                if sh.get("headline"): st_ = np.array([ys0[i][0], ys0[i][1], hd[2]]); pos, aim, lens = lib.view(0, .3 + .5 * u, f["root"], fr[1]["root"]); d_ = np.array(pos) - st_; d_[2] *= .5; r_ = float(np.linalg.norm(d_)); pos = st_ + d_ * max(1., 3.1 / r_) + [0, 0, .05]; aim = st_ + [0, 0, .06]; lens = min(lens, 34)
            if kind in ("figures", "recovery"):
                face = lambda g: g["fk"]["head"][1] + g["root"] + [0, 0, .11]
                if i == 0: face_ = np.mean([face(g) for g in fr], axis=0)
                pos, aim, lens = shots.beside(kind, u, face_, mid)
            pos, aim, lens, roll = shots.alive(sh, t, sh["frames"] / fps, pos, aim, lens, mid)
            if lib and kind in ("scene", "meet") and not (sh.get("whip") and t < .4): pos, aim = shots.framed(pos, aim, lens, f["root"], kind == "scene" and var % 3 == 2)
            F_ = b0 + i; cam.location = pos; q = (Vector(aim) - Vector(pos)).to_track_quat("-Z", "Y") @ Matrix.Rotation(math.radians(roll), 3, "Z").to_quaternion()
            if prevq and prevq.dot(q) < 0: q = -q
            prevq = q; cam.rotation_quaternion = q; cam_d.lens = lens; far_ = float(np.linalg.norm(np.array(aim) - pos)); cam_d.dof.focus_distance = far_; cam_d.dof.aperture_fstop = 4.0 if far_ < 6 and kind != "flow" else 40.; rig.location = tuple(C["ball"][F_][0] - [0, 0, .9]) if kind == "flight" and F_ in C.get("ball", {}) else (0, ysm[i], 0) if not lib else (f["root"][0], f["root"][1], lib.star["at"][2])
            if 1 <= i <= sh["frames"] - sh.get("freeze", 0):
                c = q.conjugated() @ (Vector(mid) - Vector(pos)); z_ = lens / 36 / max(1e-6, -c.z); g = sh["frame0"] + i - 1; jobs.append((g, F_))
                track[g] = [round(.5 + c.x * z_ * tl["height"] / tl["width"], 4), round(.5 - c.y * z_, 4)]   # where the label points
                if kind in ("figures", "recovery"): h_ = q.conjugated() @ (Vector(face(f)) - Vector(pos)); k_ = lens / 36 / max(1e-6, -h_.z); track[g] += [None, [round(.5 + h_.x * k_ * tl["height"] / tl["width"], 4), round(.5 - h_.y * k_, 4), round(.21 * k_, 4)]]      # his head, which the card stays off
                elif C.get("marks") is not None:      # size comparison: names of the things
                    def spot_(p3): w_ = q.conjugated() @ (Vector(p3) - Vector(pos)); k_ = lens / 36 / max(1e-6, -w_.z); return [round(.5 + w_.x * k_ * tl["height"] / tl["width"], 4), round(.5 - w_.y * k_, 4)] if w_.z < -.01 else None
                    track[g].append([[nm, spot_(p3)] for nm, p3 in [("", C["tip"]), ("You", (0, ysm[i], 1.92)), *C["marks"]]])
            x = 0. if kind not in ("xray", "injury", "recovery", "scan", "organ", "trouble", *acts.XRAY) else .27 + .73 * S(.02, .55, t) if sh.get("wipe") else 1.
            tear = pulse = 0.
            if kind == "jolt": h = sh.get("hit", .12); pulse = min(1, max(0, (u - h + .02) / .05)) * (.70 + .30 * math.cos(2 * math.pi * 1.8 * t))
            elif kind == "engine": pulse = x * (.30 + .45 * u + .22 * math.cos(2 * math.pi * 1.75 * t))
            elif kind == "injury": h = sh.get("hit", .18); tear = S(0, .24, t - h * sh["frames"] / fps); pulse = min(1, max(0, (u - h + .04) / .06)) * (.62 + .38 * math.cos(2 * math.pi * 1.6 * t))  # hit: when the word is said
            elif kind == "recovery": tear = 1 - u; pulse = .35 + .2 * math.cos(2 * math.pi * .8 * t)
            elif kind == "xray" and sh.get("after"): tear = 1.; pulse = .45 + .25 * math.cos(2 * math.pi * .9 * t)
            elif kind in ("scan", "organ"): pulse = x * (.26 + .26 * math.cos(2 * math.pi * 1.1 * t))
            elif kind == "trouble": pulse = min(1, max(0, (t - .15) / .3)) * (.68 + .32 * math.cos(2 * math.pi * 1.7 * t))
            if inside and target == "concussion" and kind == "jolt":      # the head stops, the brain goes on: forward, back, and settles
                q_ = max(0, t - h * sh["frames"] / fps); b_ = math.exp(-2.6 * q_) * math.sin(15 * q_); [(setattr(o, "location", (0, -.017 * b_, .004 * b_)), o.keyframe_insert("location", frame=F_)) for o in lit]
            elif inside and target == "concussion" and kind == "injury": bump = math.exp(-5 * max(0, t - h * sh["frames"] / fps)) * math.sin(26 * max(0, t - h * sh["frames"] / fps)) if u > h else 0; [(setattr(o, "location", (.004 * bump, -.020 * bump, 0)), o.keyframe_insert("location", frame=F_)) for o in lit]
            elif lit and target in ("heart", "lungs", "airways") and kind in ("scan", "organ", "trouble", "engine"):   # it beats, it breathes
                w_ = (.055 * max(0, math.sin(2 * math.pi * (1.25 if kind != "trouble" else 2.1) * t)) ** 3 if target == "heart" else .035 * math.sin(2 * math.pi * (.30 if kind != "trouble" else .62) * t)); c_ = np.array(organs.FOCUS[target][1])
                for o in lit: o.scale = (1 + w_,) * 3; o.location = -c_ * w_; o.keyframe_insert("scale", frame=F_); o.keyframe_insert("location", frame=F_)
            for lst, val in ((XRAY_VALUES, x), (PULSE_VALUES, pulse), (TEAR_VALUES, tear)):
                for s_ in lst: s_.default_value = val; s_.keyframe_insert("default_value", frame=F_)
            for s_ in places.CHART_VALUES: s_.default_value = price(tl, sh["frame0"] + i) if lib else min(1, .12 + 1.0 * u) if sh.get("draw") else 1.; s_.keyframe_insert("default_value", frame=F_)
            for l, e in LIGHTS.items(): l.energy = e * (POWER if setof(sh) == "place" else .62) * (1 - .70 * x); l.keyframe_insert("energy", frame=F_)
            bg.inputs[1].default_value = (AMB if setof(sh) == "place" else .26) * (1 - .45 * x); bg.inputs[1].keyframe_insert("default_value", frame=F_)
            for o, path in ((cam, "location"), (cam, "rotation_quaternion"), (cam_d, "lens"), (cam_d.dof, "focus_distance"), (cam_d.dof, "aperture_fstop"), (rig, "location")): o.keyframe_insert(path, frame=F_)
    # Things that glow are only seen, not used as lamps: the area lights do
    # that. Saves about half the time. Rooms are lit by their ceiling panels.
    for m in bpy.data.materials:
        if places.STAND or m.name.split(".")[0] in ("labfloor", "labwall", "beamA", "beamC", "dust") or m.name.startswith("panel") and place not in ("office", "clinic"): m.cycles.emission_sampling = "NONE"
    for m in (o for o in bpy.data.materials if any(k in o.name for k in ("grey", "hair", "healthy", "injured", "tendon", "bone"))): m.cycles.emission_sampling = "NONE"
    sc.cycles.use_light_tree = not places.STAND
    return sc, track, jobs, lambda f: [t(f) for t in ticks]

def curves(o):
    """F-curves of an object, wherever this Blender version keeps them."""
    a = o.animation_data.action
    if hasattr(a, "fcurves"): return list(a.fcurves)
    return [fc for l in a.layers for st in l.strips for bag in st.channelbags for fc in bag.fcurves]

LAB = ("xray", "injury", "scan", "organ", "trouble", "recovery", "figures")
KINDS = acts.KINDS + ("scene", "feet", "sprint", "slow", "xray", "injury", "pullup", "hold", "clash", "down", "among") + M.OFFICE + M.STILL
