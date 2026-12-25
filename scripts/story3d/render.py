"""Draws every n-th 3D frame of a timeline as JPEGs with Cycles on the CPU.

    python render.py timeline.json outdir part parts [scale%] [samples] [frames]

frames: optional comma list of video frame numbers, for quick previews.
Frozen frames are not drawn twice, and the end card has no 3D: the overlay
repeats or draws those. The look: AgX with high contrast, real motion blur
and depth of field, bloom, lens ghosts from the floodlights and haze that
grows with distance. Vignette, grain and the colour of each set come later
(overlay.html), so a change there needs no new render.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, scene
from bl import add, srgb

A = sys.argv; tl = json.load(open(A[1])); out = A[2]; part, parts = int(A[3]), int(A[4])
scale = int(A[5]) if len(A) > 5 else tl.get("scale", 100); samples = int(A[6]) if len(A) > 6 else tl.get("samples", 6)
want = [int(x) for x in A[7].split(",")] if len(A) > 7 else None
only = {i for i, s in enumerate(tl["shots"]) for f in want if s["frame0"] <= f < s["frame0"] + s["frames"]} if want else None
os.makedirs(out, exist_ok=True); t0 = time.time(); sc, track, jobs, tick = scene.build(tl, only); print("[story3d] scene built in %.1fs, %d frames" % (time.time() - t0, len(jobs)), flush=True)
if want and os.path.exists(os.path.join(out, "track.json")): track = {**json.load(open(os.path.join(out, "track.json"))), **{str(k): v for k, v in track.items()}} if isinstance(track, dict) else track
if part == 0: json.dump(track, open(os.path.join(out, "track.json"), "w"))
r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = tl["width"], tl["height"], scale; r.fps = tl["fps"]
c = sc.cycles; c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .06; c.adaptive_min_samples = 3; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_quality = "BALANCED"; c.denoising_prefilter = "FAST"
c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transmission_bounces = 0; c.transparent_max_bounces = sc.get("see_through", 14); c.min_transparent_bounces = sc.get("see_through", 0); c.sample_clamp_indirect = 3; c.sample_clamp_direct = 12; c.caustics_reflective = c.caustics_refractive = False
if sc.get("see_through"): sc.view_layers[0].pass_alpha_threshold = 1.     # library sets: smoke is no wall for the haze
r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .5
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - High Contrast"; sc.view_settings.exposure = .35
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
HAZE = {"lab": (2.5, 13, .55, srgb("#1B3A42"), .55, 0.), "place": ((8, 170, .50, srgb("#3F5F66"), .55, .06) if tl.get("place", "") not in ("open", "office", "clinic") and tl.get("look") != "office" else (30, 1800, .30, srgb("#35525A"), .35, 0.))}
if tl.get("place") and tl["place"] not in scene.places.MOOD:      # a set of the asset library brings its own haze
    from kit import stage; a_, d_, k_, c_ = stage.LIB.haze; HAZE["place"] = (a_, d_, k_, srgb(c_), .40, 0.)
    vl.use_pass_z = True; near = add(g, "ShaderNodeMath", {0: rl.outputs["Depth"], 1: 5900.}, operation="LESS_THAN"); g.links.new(add(g, "ShaderNodeMath", {0: far.outputs[0], 1: near.outputs[0]}, operation="MULTIPLY").outputs[0], mx.inputs[0])
def mood(s):
    a, d, k, col, b, gh = HAZE[s]; ms.start, ms.depth = a, d; far.inputs[1].default_value = k; mx.inputs[7].default_value = (*col, 1); bloom.inputs["Strength"].default_value = b; ghost.inputs["Strength"].default_value = gh; ghost.mute = gh == 0

mine = [j for j in jobs if j[0] in want] if want else jobs[part::parts]; took = []
for g_, f in mine:
    t = time.time(); sc.frame_set(f); tick(f); mood(sc.get("set", "place")); r.filepath = os.path.join(out, "f%05d.jpg" % g_); bpy.ops.render.render(write_still=True); took.append(time.time() - t)
    print("[story3d] frame %d %.1fs" % (g_, took[-1]), flush=True)
if took: print("[story3d] PART %d: %d frames, %.1fs a frame on average, %.0fs in all" % (part, len(took), sum(took) / len(took), time.time() - t0), flush=True)
