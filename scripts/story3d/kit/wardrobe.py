"""Pictures of The Runner's outfits: python -m kit.wardrobe out [outfit ...] [--move walk]"""
import os, sys
from .core import *
from . import core, people, moves, stage
if __name__ == "__main__":
    import outfits; a = sys.argv[1:]; mv = a[a.index("--move") + 1] if "--move" in a else "stand"; a = a[:a.index("--move")] if "--move" in a else a; out = a[0]; os.makedirs(out, exist_ok=True)
    @place("fitting room", "test", "casual", "stand", indoor=True)
    def f(k): k.indoor(.5); k.floor("petrolwall", -9, 9, -9, 9); k.build("wall", lambda b: b.quad([(-9, 3, 0), (9, 3, 0), (9, 3, 6), (-9, 3, 6)], "petrolwall")); k.area((-2, -3, 3.4), (0, 0, 1), 2, 260); k.push("a", (.9, -3.3, 1.35), (.9, -3.3, 1.35), (0, 0, .92), None, 50); k.push("b", (-1.6, 3.0 - .3, 1.5), (-1.6, 2.7, 1.5), (0, 0, .95), None, 40); k.push("c", (0, -1, 1), (0, -1, 1), (0, 0, 1), None, 40)
    for L in a[1:] or outfits.LOOKS:
        k, sc, cam = stage.build("fitting room", look=L, move=mv, seconds=1); stage.lens(sc, k, 12); r = sc.render; r.resolution_x, r.resolution_y = 300, 480; sc.frame_set(7); k.tick(.4); cam.data.dof.use_dof = False
        for c in (0, 1): stage.aim(k, cam, c, 0); r.filepath = os.path.join(out, "%s-%d.jpg" % (L, c)); bpy.ops.render.render(write_still=True)
        print("outfit", L, flush=True)
