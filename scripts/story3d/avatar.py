"""Channel avatar: The Runner's head and shoulders, same model and hair as
the videos.   python avatar.py out.png [size] [samples]
YouTube crops it to a circle, so everything that matters stays central.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, scene
from mathutils import Vector

out = os.path.abspath(sys.argv[1]); size = int(sys.argv[2]) if len(sys.argv) > 2 else 1600; samples = int(sys.argv[3]) if len(sys.argv) > 3 else 96
tl = {"fps": 30, "width": size, "height": size, "shots": {"cut": 1, "slow": 2, "xray": 3, "tear": 3.5, "pull": 4, "end": 5}}
sc, _ = scene.build(tl)
# Mid arm-swing, so both hands are low and out of the picture.
import gzip, json, motion
D = json.load(gzip.open(os.path.join(scene.HERE, "assets/mannequin.json.gz")))
ph = [f["phase"] for f in motion.build(D["bones"], D["sole"], tl["shots"], 30)[:28]]
sc.frame_set(min(range(4, 28), key=lambda i: abs((ph[i] - .45 + .25) % .5 - .25)))
# Up close the neck joint shows, so melt neck and body into one surface
# (still image only: in the videos it is a few pixels wide).
dg = bpy.context.evaluated_depsgraph_get(); grey = bpy.data.materials["grey"]; vs, fs = [], []
for n in ("body", "neck"):
    o = bpy.data.objects[n]; me = o.evaluated_get(dg).to_mesh(); k = len(vs)
    vs += [o.matrix_world @ v.co for v in me.vertices]; fs += [[i + k for i in q.vertices] for q in me.polygons]; o.hide_render = True
one = scene.mesh_obj("bust", vs, fs, [grey]); bpy.context.view_layer.objects.active = one; one.select_set(True)
cz = max(v[2] for v in vs)   # keep only the bust, so the voxels can be fine
import bmesh
bm = bmesh.new(); bm.from_mesh(one.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cz - .48), plane_no=(0, 0, -1), clear_outer=True)
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bm.to_mesh(one.data); bm.free()
r_ = one.modifiers.new("r", "REMESH"); r_.mode = "VOXEL"; r_.voxel_size = .0035; r_.use_smooth_shade = True
s_ = one.modifiers.new("s", "SMOOTH"); s_.factor = .5; s_.iterations = 45
head = next(o for o in bpy.data.objects if o.name == "head").evaluated_get(bpy.context.evaluated_depsgraph_get())
c = head.matrix_world @ (sum((Vector(v) for v in head.bound_box), Vector()) / 8)
cam = sc.camera; cam.animation_data_clear(); cam.data.animation_data_clear(); cam.data.dof.animation_data_clear() if hasattr(cam.data.dof, "animation_data_clear") else None
view = os.environ.get("VIEW", "front"); d = {"front": (-.78, -1.62, .10), "back": (-1.1, 1.4, .3), "side": (-1.8, 0, .05), "face": (0, -1.8, .05), "top": (-.4, -1.2, 1.3)}[view]
cam.location = c + Vector(d); aim = c + Vector((0, 0, -.022)); cam.rotation_quaternion = (aim - cam.location).to_track_quat("-Z", "Y")
cam.data.lens = 150; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.0; cam.data.dof.focus_distance = (c - cam.location).length - .06
r = sc.render; r.engine = "CYCLES"; r.resolution_x = r.resolution_y = size; r.use_motion_blur = False; y = sc.cycles; y.device = "CPU"; y.samples = samples; y.use_denoising = True; y.max_bounces = 4
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; r.image_settings.file_format = "PNG"; r.filepath = out; bpy.ops.render.render(write_still=True)
