"""Draws every n-th 3D frame of a timeline as JPEGs with Cycles on the CPU.

    python render.py timeline.json outdir part parts [scale%] [samples] [frames]

frames: optional comma list of video frame numbers, for quick previews.
Frozen frames are not drawn twice, and the end card has no 3D: the overlay
repeats or draws those. A video can be filmed in several places: the set of one
place is built, its frames are drawn, then comes the next one. The look: strong, clean colours (look.py), real motion blur
and depth of field, bloom, lens ghosts from the floodlights and haze that
grows with distance. Vignette, grain and the colour of each set come later
(overlay.html), so a change there needs no new render.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, scene, look
from bl import add, srgb

A = sys.argv; tl = json.load(open(A[1])); out = A[2]; part, parts = int(A[3]), int(A[4])
scale = int(A[5]) if len(A) > 5 else tl.get("scale", 100); samples = int(A[6]) if len(A) > 6 else tl.get("samples", 6)
want = [int(x) for x in A[7].split(",")] if len(A) > 7 else None
only = {i for i, s in enumerate(tl["shots"]) for f in want if s["frame0"] <= f < s["frame0"] + s["frames"]} if want else None
# Which frames have a 3D picture, and in which place each is filmed.
shot3d = [s for s in tl["shots"] if s["kind"] in scene.KINDS]; frames = {f: scene.place_of(tl, s) for s in shot3d for f in range(s["frame0"], s["frame0"] + s["frames"] - s.get("freeze", 0))}
# How strong the colours are, and whether what we look at is hurt (coral-red) or still holds (amber).
power = {f: (look.strength(shot3d, i), not (s["kind"] in ("scan", "organ", "engine") or s["kind"] == "xray" and not s.get("after"))) for i, s in enumerate(shot3d) for f in range(s["frame0"], s["frame0"] + s["frames"])}
mine = [f for f in sorted(frames) if f in want] if want else sorted(frames)[part::parts]
# The first part also writes down where the labels point, for the whole video.
todo = list(dict.fromkeys(frames[f] for f in (sorted(frames) if part == 0 and not want else mine)))
os.makedirs(out, exist_ok=True); t0 = time.time(); track = {}; took = []

def ready(sc, place):
    """Picture settings and the lens. → mood(set), called for every frame."""
    r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = tl["width"], tl["height"], scale; r.fps = tl["fps"]
    c = sc.cycles; c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .06; c.adaptive_min_samples = 3; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_quality = "BALANCED"; c.denoising_prefilter = "FAST"
    c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transmission_bounces = 0; c.transparent_max_bounces = sc.get("see_through", 14); c.sample_clamp_indirect = 3; c.sample_clamp_direct = 12; c.caustics_reflective = c.caustics_refractive = False
    if sc.get("see_through"): c.min_transparent_bounces = sc["see_through"]; sc.view_layers[0].pass_alpha_threshold = 1.     # library sets: smoke is no wall for the haze
    r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .5
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - High Contrast"; sc.view_settings.exposure = .35
    sc["look_place"] = place or tl.get("look") or "football"; look.apply(sc, sc["look_place"])          # strong colours (look.py)
    r.image_settings.file_format = "JPEG"; r.image_settings.quality = 95

    # ── lens: haze, bloom, ghosts, a trace of colour fringing ──
    vl = sc.view_layers[0]; vl.use_pass_mist = True; ms = sc.world.mist_settings; ms.falloff = "LINEAR"
    g = bpy.data.node_groups.new("lens", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); sc.compositing_node_group = g; r.compositor_device = "CPU"; r.use_compositing = True
    rl = add(g, "CompositorNodeRLayers"); mx = add(g, "ShaderNodeMix", data_type="RGBA"); far = add(g, "ShaderNodeMath", {0: rl.outputs["Mist"]}, operation="MULTIPLY"); g.links.new(far.outputs[0], mx.inputs[0]); g.links.new(rl.outputs["Image"], mx.inputs[6])
    def glare(kind, src, **kw):
        n = add(g, "CompositorNodeGlare"); n.inputs["Type"].default_value = kind; n.inputs["Quality"].default_value = "Medium"; g.links.new(src, n.inputs["Image"])
        for k, v in kw.items(): n.inputs[k].default_value = v
        return n
    ghost = glare("Ghosts", mx.outputs[2], Threshold=14., Strength=.05); bloom = glare("Bloom", ghost.outputs[0], Threshold=1.1, Strength=.5, Size=.55); lens = add(g, "CompositorNodeLensdist"); lens.inputs["Dispersion"].default_value = .006; g.links.new(bloom.outputs[0], lens.inputs["Image"]); g.links.new(lens.outputs[0], add(g, "NodeGroupOutput").inputs[0])
    HAZE = {"lab": (2.5, 13, .55, srgb("#1B3A42"), .55, 0.), "place": ((8, 170, .50, srgb("#3F5F66"), .55, .06) if place not in ("open", "office", "clinic") and tl.get("look") != "office" else (30, 1800, .30, srgb("#35525A"), .35, 0.))}
    if place and place not in scene.places.MOOD:      # a set of the asset library brings its own haze
        from kit import stage; a_, d_, k_, c_ = stage.LIB.haze; HAZE["place"] = (a_, d_, k_, srgb(c_), .40, 0.)
        vl.use_pass_z = True; near = add(g, "ShaderNodeMath", {0: rl.outputs["Depth"], 1: 5900.}, operation="LESS_THAN"); g.links.new(add(g, "ShaderNodeMath", {0: far.outputs[0], 1: near.outputs[0]}, operation="MULTIPLY").outputs[0], mx.inputs[0])
    def mood(s, *power):
        a, d, k, col, b, gh = HAZE[s]; col, k = look.haze(col, k); look.mood(sc, s, *power); ms.start, ms.depth = a, d; far.inputs[1].default_value = k; mx.inputs[7].default_value = (*col, 1); bloom.inputs["Strength"].default_value = b; ghost.inputs["Strength"].default_value = gh; ghost.mute = gh == 0
    return mood

for place in todo:
    t1 = time.time(); sc, tr, jobs, tick = scene.build(tl, only, place); track.update(tr); at = dict(jobs); own = [f for f in mine if frames[f] == place]; print("[story3d] %s: built in %.1fs, %d of my %d frames" % (place or tl.get("look", "place"), time.time() - t1, len(own), len(mine)), flush=True)
    if not own: continue
    mood = ready(sc, place); r = sc.render
    for g_ in own:
        t = time.time(); sc.frame_set(at[g_]); tick(at[g_]); mood(sc.get("set", "place"), *power[g_]); r.filepath = os.path.join(out, "f%05d.jpg" % g_); bpy.ops.render.render(write_still=True); took.append(time.time() - t)
        print("[story3d] frame %d %.1fs" % (g_, took[-1]), flush=True)
if want and os.path.exists(os.path.join(out, "track.json")): track = {**json.load(open(os.path.join(out, "track.json"))), **{str(k): v for k, v in track.items()}}
if look.LEVEL: track["look"] = look.LEVEL          # tells overlay.html to leave the colours alone
if part == 0: json.dump(track, open(os.path.join(out, "track.json"), "w"))
if took: print("[story3d] PART %d: %d frames, %.1fs a frame on average, %.0fs in all" % (part, len(took), sum(took) / len(took), time.time() - t0), flush=True)
