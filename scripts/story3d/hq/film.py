"""Camera, haze and film look for the high-quality renders."""
import math, os, bpy, numpy as np
from mathutils import Vector
from rig import curve, wander
from build import link
def ease(keys, t):
    """{second: value} → smooth, starts and stops softly."""
    ts = np.array(sorted(keys), float); V = np.stack([np.atleast_1d(np.asarray(keys[k], float)) for k in sorted(keys)]); return curve(ts, V, np.atleast_1d(t))
def camera(n, fps, eye, aim, lens=40, focus=None, fstop=2.8, hand=1., start=0, seed=1, roll=0., shake=None):
    """eye, aim: {second: (x, y, z)} or functions of the frame. hand: how much a
    person holding the camera shows. shake: {second: strength} for a blow."""
    cd = bpy.data.cameras.new("cam"); o = link(bpy.data.objects.new("cam", cd)); bpy.context.scene.camera = o; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36; cd.clip_start, cd.clip_end = .02, 7000; F = np.arange(-1, n + 1); t = F / fps
    get = lambda q: np.stack([np.asarray(q(i), float) for i in F]) if callable(q) else ease(q, t)
    E, T = get(eye), get(aim); lens = {0: lens} if not isinstance(lens, dict) else lens; Ln = ease(lens, t)[:, 0]; d = np.linalg.norm(T - E, axis=1, keepdims=True); w = lambda j, hz: wander(t, seed * 17 + j, hz); k = hand * d[:, 0] * 35 / np.maximum(Ln, 10)
    T = T + np.stack([w(1, .7) * .0060 * k, w(2, .8) * .0060 * k, w(3, .9) * .0065 * k], 1); E = E + np.stack([w(4, .5) * .006, w(5, .6) * .006, w(6, .9) * .005], 1) * hand; rl = roll + w(7, .6) * .35 * hand
    for s0, a in (shake or {}).items(): q = np.where(t >= s0, np.exp(-(t - s0) * 7) * a, 0); T = T + np.stack([np.sin(t * 95) * q, np.cos(t * 83) * q, np.sin(t * 107 + 1) * q], 1) * .035 * d; rl = rl + np.sin(t * 88) * q * 1.6
    cd.dof.use_dof = fstop is not None; o.rotation_mode = "QUATERNION"; last = None; R = np.broadcast_to(rl, len(F))
    for i, f in enumerate(F):
        q = (Vector(T[i]) - Vector(E[i])).to_track_quat("-Z", "Y"); q = q @ __import__("mathutils").Quaternion((0, 0, 1), math.radians(R[i])); q = -q if last is not None and last.dot(q) < 0 else q; last = q; o.location = E[i]; o.rotation_quaternion = q; cd.lens = Ln[i]; fr = start + int(f); o.keyframe_insert("location", frame=fr); o.keyframe_insert("rotation_quaternion", frame=fr); cd.keyframe_insert("lens", frame=fr)
        if fstop is not None: p = np.asarray(focus(int(f)), float) if callable(focus) else (np.asarray(focus) if focus is not None else T[i]); a = (T[i] - E[i]) / np.linalg.norm(T[i] - E[i]); cd.dof.focus_distance = max(.05, float((p - E[i]) @ a)); cd.dof.aperture_fstop = fstop; cd.dof.keyframe_insert("focus_distance", frame=fr)
    return o
def look(samples=128, exposure=0., res=(1080, 1920), bounces=6, blur=.5, noise=.012, threads=0):
    sc = bpy.context.scene; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = noise; c.adaptive_min_samples = 24; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_prefilter = "ACCURATE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    try: c.denoising_quality = "HIGH"
    except Exception: pass
    c.max_bounces = bounces; c.diffuse_bounces = min(3, bounces); c.glossy_bounces = min(4, bounces); c.transmission_bounces = bounces; c.transparent_max_bounces = 160; c.volume_bounces = 0; c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0; c.blur_glossy = .6; c.caustics_reflective = c.caustics_refractive = False; c.use_light_tree = True
    r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100; r.use_motion_blur = blur > 0; r.motion_blur_shutter = blur; r.use_persistent_data = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - High Contrast"; sc.view_settings.exposure = exposure; r.image_settings.file_format = "PNG"

def lens(haze=(12, 200, .27, (.030, .078, .095)), bloom=.45, ghosts=.05, fringe=.004, streaks=0.):
    """Haze that grows with distance, glow around lamps, lens ghosts."""
    from bl import add
    sc = bpy.context.scene; r = sc.render; vl = sc.view_layers[0]; vl.use_pass_mist = True; ms = sc.world.mist_settings; ms.falloff = "LINEAR"; ms.start, ms.depth = haze[0], haze[1]
    g = bpy.data.node_groups.new("lens", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); sc.compositing_node_group = g; r.compositor_device = "CPU"; r.use_compositing = True; r.compositor_denoise_final_quality = "HIGH"
    rl = add(g, "CompositorNodeRLayers"); mx = add(g, "ShaderNodeMix", data_type="RGBA"); far = add(g, "ShaderNodeMath", {0: rl.outputs["Mist"], 1: haze[2]}, operation="MULTIPLY"); g.links.new(far.outputs[0], mx.inputs[0]); g.links.new(rl.outputs["Image"], mx.inputs[6]); mx.inputs[7].default_value = (*haze[3], 1); src = mx.outputs[2]
    def glare(kind, src, **kw):
        n = add(g, "CompositorNodeGlare"); n.inputs["Type"].default_value = kind; n.inputs["Quality"].default_value = "High"; g.links.new(src, n.inputs["Image"])
        for k, v in kw.items(): n.inputs[k].default_value = v
        return n.outputs[0]
    if ghosts: src = glare("Ghosts", src, Threshold=14., Strength=ghosts)
    if streaks: src = glare("Streaks", src, Threshold=10., Strength=streaks, Streaks=2)
    if bloom: src = glare("Bloom", src, Threshold=1.2, Strength=bloom, Size=.6)
    if fringe: q = add(g, "CompositorNodeLensdist"); q.inputs["Dispersion"].default_value = fringe; g.links.new(src, q.inputs["Image"]); src = q.outputs[0]
    g.links.new(src, add(g, "NodeGroupOutput").inputs[0])
def where(got, k):
    """What the overlay needs: the label's point, and his head (x, y, radius), as fractions of the picture."""
    from bpy_extras.object_utils import world_to_camera_view as see
    sc = bpy.context.scene; cam = sc.camera; out = [.5, .5]
    if got.get("label"): p = see(sc, cam, Vector(got["label"](k))); out = [round(p.x, 4), round(1 - p.y, 4)]
    if got.get("head"):
        c, r = got["head"](k); p = see(sc, cam, Vector(c)); up = cam.matrix_world.to_3x3() @ Vector((0, 1, 0)); q = see(sc, cam, Vector(c) + up * r)
        if p.z > 0: out += [None, [round(p.x, 4), round(1 - p.y, 4), round(abs(q.y - p.y), 4)]]
    if got.get("marks"): out = out[:2] + [[[nm, [round((q := see(sc, cam, Vector(p))).x, 4), round(1 - q.y, 4)]] for nm, p in got["marks"](k)]] + out[3:]
    return out
def curves_of(idb):
    """All curves of something that has just been keyed."""
    a = idb.animation_data; act = a and a.action
    if not act: return []
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])): return list(act.fcurves)
    return [fc for l in act.layers for st in l.strips for bag in st.channelbags if a.action_slot is None or bag.slot_handle == a.action_slot.handle for fc in bag.fcurves]
