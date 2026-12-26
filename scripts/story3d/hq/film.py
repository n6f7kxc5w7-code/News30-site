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
    cd = bpy.data.cameras.new("cam"); o = link(bpy.data.objects.new("cam", cd)); bpy.context.scene.camera = o; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36; cd.clip_start, cd.clip_end = .02, 900; F = np.arange(-1, n + 1); t = F / fps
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
    c.max_bounces = bounces; c.diffuse_bounces = min(3, bounces); c.glossy_bounces = min(4, bounces); c.transmission_bounces = bounces; c.transparent_max_bounces = 24; c.volume_bounces = 0; c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0; c.blur_glossy = .6; c.caustics_reflective = c.caustics_refractive = False; c.use_light_tree = True
    r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100; r.use_motion_blur = blur > 0; r.motion_blur_shutter = blur; r.use_persistent_data = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = exposure; r.image_settings.file_format = "PNG"
