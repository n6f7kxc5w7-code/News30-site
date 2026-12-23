"""Channel avatar: The Runner's head and shoulders, same model and hair as
the videos, in the plain teal shirt.   python avatar.py out.png [size] [samples]
YouTube crops it to a circle, so everything that matters stays central.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, scene
from mathutils import Vector

out = os.path.abspath(sys.argv[1]); size = int(sys.argv[2]) if len(sys.argv) > 2 else 1600; samples = int(sys.argv[3]) if len(sys.argv) > 3 else 96
tl = {"fps": 30, "width": size, "height": size, "target": "hamstring", "look": "soccer", "shots": [{"kind": "sprint", "frame0": 0, "frames": 40}]}
sc, _, _ = scene.build(tl)
# Mid arm-swing, so both hands are low and out of the picture.
import gzip, json, motion
D = json.load(gzip.open(os.path.join(scene.HERE, "assets/mannequin.json.gz")))
ph = [f["phase"] for f in motion.clip(motion.Body(D["bones"], D["sole"]), "sprint", "hamstring", 40 / 30, 30, 0, 1)[:28]]
sc.frame_set(min(range(4, 28), key=lambda i: abs((ph[i] - .45 + .25) % .5 - .25)))
head = next(o for o in bpy.data.objects if o.name == "head").evaluated_get(bpy.context.evaluated_depsgraph_get())
c = head.matrix_world @ (sum((Vector(v) for v in head.bound_box), Vector()) / 8)
cam = sc.camera; cam.animation_data_clear(); cam.data.animation_data_clear(); cam.data.dof.animation_data_clear() if hasattr(cam.data.dof, "animation_data_clear") else None
view = os.environ.get("VIEW", "front"); d = {"front": (-.78, -1.62, .10), "back": (-1.1, 1.4, .3), "side": (-1.8, 0, .05), "face": (0, -1.8, .05), "top": (-.4, -1.2, 1.3)}[view]
cam.location = c + Vector(d); aim = c + Vector((0, 0, -.0085)); cam.rotation_quaternion = (aim - cam.location).to_track_quat("-Z", "Y")
cam.data.lens = 160; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 9.0; cam.data.dof.focus_distance = (c - cam.location).length - .06
r = sc.render; r.engine = "CYCLES"; r.resolution_x = r.resolution_y = size; r.use_motion_blur = False; y = sc.cycles; y.device = "CPU"; y.samples = samples; y.use_denoising = True; y.max_bounces = 4
sc.view_settings.view_transform = "Khronos PBR Neutral"; r.image_settings.file_format = "PNG"; r.filepath = out; bpy.ops.render.render(write_still=True)
