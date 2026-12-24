"""Draws every n-th 3D frame of a timeline as JPEGs with Cycles on the CPU.

    python render.py timeline.json outdir part parts [scale%] [samples] [frames]

frames: optional comma list of video frame numbers, for quick previews.
Card shots (recovery, figures, end) have no 3D frames; the overlay draws those.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, scene

A = sys.argv; tl = json.load(open(A[1])); out = A[2]; part, parts = int(A[3]), int(A[4])
scale = int(A[5]) if len(A) > 5 else tl.get("scale", 100); samples = int(A[6]) if len(A) > 6 else tl.get("samples", 10)
want = [int(x) for x in A[7].split(",")] if len(A) > 7 else None
only = {i for i, s in enumerate(tl["shots"]) for f in want if s["frame0"] <= f < s["frame0"] + s["frames"]} if want else None
os.makedirs(out, exist_ok=True); t0 = time.time(); sc, track, jobs, tick = scene.build(tl, only); print("[story3d] scene built in %.1fs, %d frames" % (time.time() - t0, len(jobs)), flush=True)
if part == 0: json.dump(track, open(os.path.join(out, "track.json"), "w"))
r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = tl["width"], tl["height"], scale; r.fps = tl["fps"]
c = sc.cycles; c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transmission_bounces = 0; c.transparent_max_bounces = 20; c.sample_clamp_indirect = 3; c.caustics_reflective = c.caustics_refractive = False
r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .45
sc.view_settings.view_transform = "Khronos PBR Neutral"
r.image_settings.file_format = "JPEG"; r.image_settings.quality = 95
for g, f in ([j for j in jobs if j[0] in want] if want else jobs[part::parts]):
    t = time.time(); sc.frame_set(f); tick(f); r.filepath = os.path.join(out, "f%05d.jpg" % g); bpy.ops.render.render(write_still=True)
    print("[story3d] frame %d %.1fs" % (g, time.time() - t), flush=True)
