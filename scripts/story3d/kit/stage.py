"""Puts one set of the library on stage: the set, its light by day or night,
the Runner dressed for it and doing something, and one of its three cameras.

    python -m kit.stage "tennis court" outdir [still|clip|check] [--night] [--cam 0] [--move x] [--look x]

still   two pictures: day with the first camera, night with the second
clip    3 silent seconds, low resolution: one second per camera
check   no picture: names, moving details, floating or overlapping things
"""
import json, math, os, sys, time
import numpy as np
import bpy
from mathutils import Vector, Matrix
from .core import *
from . import core, people, moves, load
import look as colours
load.all_()

def world(sc, k):
    s = k.sky_ or {}; w = bpy.data.worlds.new("w"); sc.world = w; nt = nodes(w); lp = add(nt, "ShaderNodeLightPath").outputs
    d = xyz(nt, add(nt, "ShaderNodeTexCoord").outputs["Generated"]); z = math_(nt, "MAXIMUM", d[2], 0); h = math_(nt, "EXPONENT", mul(nt, z, -4.5)); col = mixc(nt, h, srgb(s["top"]), srgb(s["low"]))
    if s.get("glow"): col = mixc(nt, mul(nt, math_(nt, "EXPONENT", mul(nt, z, -22)), .55), col, srgb(s["glow"]))
    if s.get("clouds"):
        t = core.clock(nt); c = add(nt, "ShaderNodeTexNoise", {"Vector": add(nt, "ShaderNodeMapping", {0: add(nt, "ShaderNodeTexCoord").outputs["Generated"], 1: add(nt, "ShaderNodeCombineXYZ", {0: mul(nt, t, .012)}).outputs[0], "Scale": (1, 1, 3.4)}).outputs[0], "Scale": 2.7, "Detail": 7, "Roughness": .56}).outputs[0]
        col = mixc(nt, mul(nt, stretch(nt, c, .56 - .12 * s["clouds"], .78), stretch(nt, z, .0, .12), .9 if not k.night else .35), col, (.86, .88, .88) if not k.night else srgb("#48636A"))
    if s.get("stars"):
        v = add(nt, "ShaderNodeTexVoronoi", {"Vector": add(nt, "ShaderNodeTexCoord").outputs["Generated"], "Scale": 110 if s.get("space") else 95}); on = mul(nt, math_(nt, "LESS_THAN", v.outputs["Distance"], .06), math_(nt, "GREATER_THAN", add(nt, "ShaderNodeSeparateColor", {0: v.outputs["Color"]}).outputs[0], .35 if s.get("space") else .62)); col = mixc(nt, mul(nt, on, 1 if s.get("space") else math_(nt, "SUBTRACT", 1, h)), col, (.95, .97, 1))
    amb = add(nt, "ShaderNodeBackground", {0: (*srgb(s.get("col", "#DDE9EC" if not k.night else "#8FB4C4")), 1), 1: s.get("amb", .5)}); im = bpy.data.images.load(os.path.join(people.HERE, "../../assets/hdri", "studio.exr" if s.get("inside") or not k.night else "night.exr"), check_existing=True); env = add(nt, "ShaderNodeTexEnvironment"); env.image = im; refl = add(nt, "ShaderNodeBackground", {0: env.outputs[0], 1: .10 if s.get("space") else .22}); sky = add(nt, "ShaderNodeBackground", {0: col, 1: 1.})
    add(nt, "ShaderNodeOutputWorld", {0: add(nt, "ShaderNodeMixShader", {0: lp["Is Camera Ray"], 1: add(nt, "ShaderNodeMixShader", {0: lp["Is Glossy Ray"], 1: amb.outputs[0], 2: refl.outputs[0]}).outputs[0], 2: sky.outputs[0]}).outputs[0]}); return amb

# ── in a video (scene.py): the same set, with the shots of a timeline ──
LIB = None
SEE = 40     # see-through layers in a row: smoke, cells, glass
STAR = lambda st: {q: v for q, v in st.items() if q not in ("at", "face", "move", "hold", "hand", "ride", "near", "follow", "ball") and v is not None}
def ready(name, night, opts=None, chart=None):
    """opts: what only this set understands (sets_open.py). chart: -1 or 1 hangs
    up the big price board (sets with a k.board), its line falling or rising."""
    global LIB
    core.reset(); people.reset(); LIB = k = Kit(name, night); k.opts = opts or {}; k.spec["make"](k); chart and board(k, chart); bpy.context.scene["see_through"] = SEE
    for m in bpy.data.materials: m.cycles.emission_sampling = "NONE"
    return k
def board(k, way):
    """The price board: a stylised line without a scale, so it claims nothing.
    k.board = (x, y, z of its middle, width, height); it faces -Y."""
    import places; x, y, z, w, h = k.board; r = np.random.default_rng(4); n = 90; v = 0.; ys = []; TO = lambda t, *p: float(np.interp(t, [a for a, _ in p], [b for _, b in p]))
    for i in range(n): t = i / (n - 1); v = v * .72 + r.normal(0, .03); ys.append((TO(t, (0, .34), (.42, .84), (.53, .86), (.63, .20), (1, .10)) if way < 0 else TO(t, (0, .44), (.32, .20), (.53, .18), (.63, .78), (1, .92))) + v * (1.4 if t < .51 else .8))
    q = [(x - w / 2 + .12 + t * (w - .24), z - h / 2 + .14 + (h - .28) * min(1, max(0, a))) for t, a in zip(np.linspace(0, 1, n), ys)]
    def back(nt): uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; g = math_(nt, "MAXIMUM", *[math_(nt, "LESS_THAN", math_(nt, "FRACT", mul(nt, uv[i], m)), .025 * (1 + i)) for i, m in ((0, 14), (1, 7))]); shine(nt, mixc(nt, g, srgb("#14262B"), srgb("#2B4A52")), 1.1)
    k.build("price board", lambda b: (b.box((x, y + .10, z), (w + .16, .10, h + .16), "black", .02), b.quad([(x - w / 2, y + .04, z - h / 2), (x + w / 2, y + .04, z - h / 2), (x + w / 2, y + .04, z + h / 2), (x - w / 2, y + .04, z + h / 2)], custom("priceboard", back)), [b.rod((x + s * w * .4, y + .1, z + h / 2), (x + s * w * .4, y + .1, z + h / 2 + 3), .02, "steel") for s in (-1, 1)]))
    # The line, and the area under it; both draw themselves (scene.py).
    for nm, pw, under in (("chartfill", .55, True), ("chartline", 3.4, False)):
        vv, uu = [], []; sl = np.abs(np.gradient([c for _, c in q], [a for a, _ in q]))
        for (a, c), t, g_ in zip(q, np.linspace(0, 1, n), sl): e = .013 * h * min(4, math.sqrt(1 + g_ * g_)); vv += [(a, y + (.02 if under else .0), c + e), (a, y + (.02 if under else .0), z - h / 2 + .02 if under else c - e)]; uu += [(t, 1), (t, 0)]
        l, nt = places.mat(nm); uv = add(nt, "ShaderNodeSeparateXYZ", {0: add(nt, "ShaderNodeUVMap").outputs[0]}).outputs; pr = places.value(nt, "chart"); places.CHART_VALUES.append(pr); pr.default_value = 1; on = math_(nt, "LESS_THAN", uv[0], pr); on = mul(nt, on, uv[1], .5) if under else on
        add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeMixShader", {0: on, 1: add(nt, "ShaderNodeBsdfTransparent").outputs[0], 2: add(nt, "ShaderNodeEmission", {0: mixc(nt, math_(nt, "GREATER_THAN", pr, .55), places.AMBER, places.CORAL if way < 0 else places.AMBER), 1: pw}).outputs[0]}).outputs[0]}); places.mesh_obj(nm, vv, [(2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i) for i in range(1, n)], [l], uv=uu)
    k.area((x, y - .5, z), (x, y - 4, 1), w, 90, places.AMBER, h); k.live("price line")
def _act(k, B, sh, fps): st = k.star; m = sh.get("move") or st.get("move") or k.spec["move"]; return moves.clip(B, m, sh["frames"] / fps, fps, at=st["at"], face=st["face"] + sh.get("turn", 0), start=sh.get("start", 0.), **STAR(st))
def _view(k, var, u, root, root0): pos, to, ln = k.cams[var % len(k.cams)][1](u); go = V(root[0] - root0[0], root[1] - root0[1], 0); return V(*pos) + go, V(*to) + go, ln
Kit.act, Kit.view, Kit.mood = _act, _view, lambda k: (k.sky_["amb"], k.key["power"])

def lens(sc, k, samples):
    """The same film look as render.py."""
    r, c = sc.render, sc.cycles; r.engine = "CYCLES"; c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .06; c.adaptive_min_samples = 3; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_quality = "BALANCED"; c.denoising_prefilter = "FAST"; c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transmission_bounces = 0; c.transparent_max_bounces = c.min_transparent_bounces = SEE; c.sample_clamp_indirect = 3; c.sample_clamp_direct = 12; c.caustics_reflective = c.caustics_refractive = False; r.use_persistent_data = True
    v = sc.view_settings; v.view_transform = "AgX"; v.look = "AgX - High Contrast"; v.exposure = .35; sc["look_place"] = k.name; colours.apply(sc, k.name); r.image_settings.file_format = "JPEG"; r.image_settings.quality = 92; sc.view_layers[0].pass_alpha_threshold = 1.; sc.view_layers[0].use_pass_mist = sc.view_layers[0].use_pass_z = True; ms = sc.world.mist_settings; ms.falloff = "LINEAR"; a, dep, amt, col = k.haze; ms.start, ms.depth = a, dep
    g = bpy.data.node_groups.new("lens", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); sc.compositing_node_group = g; r.compositor_device = "CPU"; r.use_compositing = True; rl = add(g, "CompositorNodeRLayers"); far = add(g, "ShaderNodeMath", {0: rl.outputs["Mist"], 1: amt}, operation="MULTIPLY"); near = add(g, "ShaderNodeMath", {0: rl.outputs["Depth"], 1: 5900.}, operation="LESS_THAN"); far = add(g, "ShaderNodeMath", {0: far.outputs[0], 1: near.outputs[0]}, operation="MULTIPLY"); mx = mixc(g, far.outputs[0], rl.outputs["Image"], srgb(col))
    n = add(g, "CompositorNodeGlare"); g.links.new(mx, n.inputs["Image"]); n.inputs["Type"].default_value = "Bloom"
    for q, x in (("Threshold", 1.1), ("Strength", .40), ("Size", .5)): n.inputs[q].default_value = x
    g.links.new(n.outputs[0], add(g, "NodeGroupOutput").inputs[0])
    colours.mood(sc, "place", colours.FROM)          # once more, now that the lens is there

def build(name, night=False, look=None, move=None, seconds=3., fps=12, runner=True, new=True):
    """→ (kit, scene, camera): everything in place, ready to tick."""
    if new: bpy.ops.wm.read_factory_settings(use_empty=True); core.CLOCKS.clear(); core.reset(); people.reset()
    import scene; sc = bpy.context.scene; k = Kit(name, night); k.spec["make"](k); st = k.star; move = move or st.get("move") or k.spec["move"]; look = look or k.spec["outfit"]
    k.frames = moves.clip(people.BODY, move, seconds, fps, at=st["at"], face=st["face"], **STAR(st)); k.fps = fps
    k.runner = scene.figure(sc, people.D, k.frames, look, start=0, fps=fps) if runner else []
    k.runner = list(k.runner) + (carry(k, k.frames) if runner else [])
    at = k.where(0.); [setattr(m.cycles, "emission_sampling", "NONE") for m in bpy.data.materials]     # the lamps light the set; what glows only has to look bright
    # Two lamps that model the Runner wherever the set's own light comes from.
    p = k.key["power"]; f = math.radians(st["face"]) * .5; side = lambda x, y, z: at + V(x * math.cos(f) - y * math.sin(f), x * math.sin(f) + y * math.cos(f), z)
    if p:
        n0 = len(k.lights); k.area(side(-2.0, -2.2, 3.0), at + V(0, 0, 1.1), 1.4, 190 * p, (1, .95, .88)); k.area(side(1.8, 2.0, 2.7), at + V(0, 0, 1.2), .9, 260 * p, (1, .78, .48) if not k.key["warm"] else (.82, .92, 1)); rig = bpy.data.objects.new("follow", None); sc.collection.objects.link(rig)
        for l in k.lights[n0:]: l.parent = rig
        for i, f_ in enumerate(k.frames): rig.location = (f_["root"][0] - at[0], f_["root"][1] - at[1], 0); rig.keyframe_insert("location", frame=i)
    world(sc, k); cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36; cd.clip_start = .03; cd.clip_end = 6000; return k, sc, cam
def carry(k, frames, start=0):
    """What the set gives the Runner: star["hold"] in his hand (its handle at
    z = 0, pointing up; with hand="both" it rests on both hands, like a box;
    hold_as = options for the prop), star["ride"] under his feet."""
    st = k.star; b = people.BODY.b; out = []
    if st.get("ride"):
        o = k.link("ride", k.mesh(st["ride"])); out.append(o)
        for i, f in enumerate(frames): R = f["fk"]["root"][0]; o.location = (f["root"][0], f["root"][1], st["at"][2]); o.rotation_euler = (0, 0, math.radians(st["face"])); o.keyframe_insert("location", frame=start + i); o.keyframe_insert("rotation_euler", frame=start + i)
    if not st.get("hold"): return out
    if st.get("hand") == "both":
        o = k.link("held", k.mesh(st["hold"], **st.get("hold_as", {}))); out.append(o); tip = lambda f, S: f["fk"]["wrist." + S][1] + f["root"] + f["fk"]["wrist." + S][0] @ (b["finger3-1." + S]["h"] - b["wrist." + S]["h"])
        for i, f in enumerate(frames): l, r = tip(f, "L"), tip(f, "R"); a = math.atan2(l[1] - r[1], l[0] - r[0]); o.location = (l + r) / 2 + V(0, 0, st.get("lift", 0)); o.rotation_euler = (0, 0, a); o.keyframe_insert("location", frame=start + i); o.keyframe_insert("rotation_euler", frame=start + i)
        return out
    S = st.get("hand", "R"); o = k.link("held", k.mesh(st["hold"], **st.get("hold_as", {}))); o.rotation_mode = "QUATERNION"; prev = None; out.append(o)
    for i, f in enumerate(frames):
        W, p = f["fk"]["wrist." + S]; hd = W @ (b["finger3-1." + S]["h"] - b["wrist." + S]["h"]); ax = W @ b["fingeraxis" + S]; z = -ax / np.linalg.norm(ax); y = hd - z * (hd @ z); y /= np.linalg.norm(y); R = np.stack([np.cross(y, z), y, z], 1); q = Matrix(R.tolist()).to_quaternion()
        if prev and prev.dot(q) < 0: q = -q
        prev = q; o.location = p + f["root"] + hd * 1.15; o.rotation_quaternion = q; o.keyframe_insert("location", frame=start + i); o.keyframe_insert("rotation_quaternion", frame=start + i)
    return out
def where(k, u):
    """Where the Runner is on the ground (he may be running)."""
    f = k.frames[int(round(u * (len(k.frames) - 1)))]["root"]; return V(f[0], f[1], k.star["at"][2])
Kit.where = where

def aim(k, cam, c, u, at=None):
    """at: how far the shot is (0-1), when that is not the same as u."""
    at = u if at is None else at; name, f = k.cams[c]; pos, to, ln = f(u); go = (k.where(at) - k.where(0)) if k.star.get("follow", True) else 0; pos, to = V(*pos) + go, V(*to) + go; cam.location = pos; cam.rotation_euler = (Vector(to) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = ln; return pos, to

def check(k, sc, cam):
    """What a glance can miss. → list of complaints"""
    bad = list(k.warn); t0 = .4; sc.frame_set(1); k.tick(t0); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); hide = set(k.runner)
    if len(k.living) < 5: bad.append("only %d moving details: %s" % (len(k.living), ", ".join(k.living)))
    if len(k.cams) != 3: bad.append("%d cameras" % len(k.cams))
    box = {}
    for o, air, ok in k.placed:
        c = np.array([o.matrix_world @ Vector(q) for q in o.bound_box]); box[o] = lo, hi = c.min(0), c.max(0)
        if air: continue
        if lo[2] > .012:      # something must carry it
            p = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0)); found = False
            for dx, dy in ((0, 0), (.3, .3), (-.3, .3), (.3, -.3), (-.3, -.3)):
                q = Vector((p.x + dx * (hi[0] - lo[0]), p.y + dy * (hi[1] - lo[1]), lo[2] + .004)); h, loc, _, _, ob, _ = sc.ray_cast(dg, q + Vector((0, 0, .001)), Vector((0, 0, -1)), distance=.06)
                if h or ob == o: found = True; break
            if not found: bad.append("floating: %s at (%.1f, %.1f), %.2f m up" % (o.name, p.x, p.y, lo[2]))
        elif lo[2] < -.08 and not ok: bad.append("in the ground: %s at (%.1f, %.1f), %.2f m" % (o.name, o.location.x, o.location.y, lo[2]))
    solid = [(o, *box[o]) for o, air, ok in k.placed if not ok and not air]; st = [k.where(u) for u in (0, .5, 1)]
    for i, (a, l1, h1) in enumerate(solid):
        for b, l2, h2 in solid[i + 1:]:
            q = np.minimum(h1, h2) - np.maximum(l1, l2)
            if (q > .02).all() and np.prod(q) > .12 * min(np.prod(h1 - l1), np.prod(h2 - l2)): bad.append("overlap: %s and %s at (%.1f, %.1f)" % (a.name, b.name, a.location.x, a.location.y))
        if k.star.get("seat") is None and not k.star.get("near"):
            for p in st:
                if (p[:2] > l1[:2] - .12).all() and (p[:2] < h1[:2] + .12).all() and h1[2] > p[2] + .05 and l1[2] < p[2] + 1.6: bad.append("the Runner stands in %s" % a.name); break
    for c in range(len(k.cams)):
        for u in (0, .5, 1):
            pos, to = aim(k, cam, c, u); d = Vector(to) - Vector(pos); h, loc, _, _, ob, _ = sc.ray_cast(dg, Vector(pos), d.normalized(), distance=max(.1, d.length * .8))
            if h and ob not in hide and not ob.name.startswith(("beam", "puff", "swarm")) and (loc - Vector(pos)).length < min(1.2, d.length * .5): bad.append("camera %d (%s) looks into %s at %.0f%%" % (c + 1, k.cams[c][0], ob.name, u * 100))
    return bad

def shoot(k, sc, cam, c, u, frame, path, w, h, samples):
    if "comp" not in k.__dict__: lens(sc, k, samples); k.comp = 1
    sc.cycles.samples = samples; r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; sc.frame_set(frame); k.tick(frame / k.fps); pos, to = aim(k, cam, c, u, min(1., frame / (len(k.frames) - 1))); cam.data.dof.use_dof = True; cam.data.dof.focus_distance = float(np.linalg.norm(to - pos)); cam.data.dof.aperture_fstop = 5.6; r.filepath = path; bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
    A = [a for a in sys.argv[1:] if not a.startswith("--")]; opt = lambda n, d=None: sys.argv[sys.argv.index("--" + n) + 1] if "--" + n in sys.argv else d
    for v in ("cam", "move", "look", "fps", "size"): v_ = opt(v); v_ is not None and v_ in A and A.remove(v_)
    name, out, what = A[0], A[1], A[2] if len(A) > 2 else "still"; os.makedirs(out, exist_ok=True); tag = name.replace(" ", "-").replace("/", "-"); t0 = time.time(); W = int(opt("size", 450))
    nights = [True] if "--night" in sys.argv else [False] if "--day" in sys.argv else [False, True] if what == "still" else [False]
    for ng in nights:
        fps = int(opt("fps", 8)); k, sc, cam = build(name, ng, opt("look"), opt("move"), 3., fps); t1 = time.time() - t0
        if what in ("check", "still", "clip") and not ng: bad = check(k, sc, cam); print("[kit] %s: %d objects, %dk faces, %d moving details (%s), cameras: %s" % (name, len(bpy.data.objects), sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH") // 1000, len(k.living), ", ".join(k.living), "; ".join(c[0] for c in k.cams))); [print("[kit]   ! " + b) for b in bad[:14]]
        if what == "still": c = int(opt("cam", 1 if ng else 0)); shoot(k, sc, cam, c, .35, int(1 + fps * 1.2), os.path.join(out, "%s-%s.jpg" % (tag, "night" if ng else "day")), W, W * 16 // 9, 14)
        if what == "clip":
            for i in range(3 * fps): c = i // fps; shoot(k, sc, cam, c, (i % fps) / fps * .6 + .2, i + 1, os.path.join(out, tag, "f%03d.jpg" % i), 216, 384, 6)
        print("[kit] %s %s: built in %.0f s, done after %.0f s" % (name, "night" if ng else "day", t1, time.time() - t0), flush=True)
