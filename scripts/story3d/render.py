"""Renders frames [start, end) of a timeline as JPEGs with Cycles on the CPU.

    python render.py timeline.json outdir start end [step] [scale%] [samples]
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, scene

tl = json.load(open(sys.argv[1])); out = sys.argv[2]; start, end = int(sys.argv[3]), int(sys.argv[4])
step = int(sys.argv[5]) if len(sys.argv) > 5 else 1; scale = int(sys.argv[6]) if len(sys.argv) > 6 else 100; samples = int(sys.argv[7]) if len(sys.argv) > 7 else tl.get("samples", 10)
os.makedirs(out, exist_ok=True); t0 = time.time(); sc, track = scene.build(tl); print("[story3d] scene built in %.1fs" % (time.time() - t0), flush=True)
if start == 0: json.dump(track, open(os.path.join(out, "track.json"), "w"))
end = min(end, len(track) - 1)
r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = tl["width"], tl["height"], scale; r.fps = tl["fps"]
c = sc.cycles; c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transmission_bounces = 0; c.transparent_max_bounces = 14; c.sample_clamp_indirect = 3; c.caustics_reflective = c.caustics_refractive = False
r.use_persistent_data = True; r.motion_blur_shutter = .45
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
r.image_settings.file_format = "JPEG"; r.image_settings.quality = 95
cut = set(scene.cuts(tl))
for f in range(start, end, step):
    # Frames either side of a cut must not blur across it.
    r.use_motion_blur = not (f in cut or f + 1 in cut or f - 1 in cut)
    t = time.time(); sc.frame_set(f); r.filepath = os.path.join(out, "f%05d.jpg" % f); bpy.ops.render.render(write_still=True)
    print("[story3d] frame %d %.1fs" % (f, time.time() - t), flush=True)
