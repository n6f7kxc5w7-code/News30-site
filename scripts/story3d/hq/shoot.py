"""Draws frames of a hero video.

    python shoot.py ankle timeline.json out frames [scale%] [samples] [noise]

frames: "0-35", "0-600/3" (every third), "12,40,77", or "part 3/12" (frames split evenly by weight).
"""
import sys, os, json, time, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import bpy
A = sys.argv; name, tl, out, want = A[1], json.load(open(A[2])), A[3], A[4]; scale = int(A[5]) if len(A) > 5 else 100; samples = int(A[6]) if len(A) > 6 else 128; noise = float(A[7]) if len(A) > 7 else .012
os.makedirs(out, exist_ok=True); film_ = importlib.import_module(name); shots = tl["shots"]; there = {s["frame0"] + k: i for i, s in enumerate(shots) if i in film_.SHOTS for k in range(s["frames"])}
if want.startswith("part"): p, q = map(int, want.split()[1].split("/")); fr = sorted(there); fr = fr[len(fr) * p // q:len(fr) * (p + 1) // q]
else:
    fr = []
    for w in want.split(","):
        w, _, st = w.partition("/"); a, _, b = w.partition("-"); fr += range(int(a), int(b or a) + 1, int(st or 1))
fr = [f for f in fr if f in there]; track = {}; print("[hq]", len(fr), "frames, shots", sorted({there[f] for f in fr}), flush=True)
for i in sorted({there[f] for f in fr}):
    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
    import mat, actor, film, fx
    for m in (mat.reset, actor._pm.clear, fx._m.clear): m()
    sc = bpy.context.scene; sc.world = bpy.data.worlds.new("w"); sh = shots[i]; sc.render.fps = tl["fps"]; film.look(samples, 0, (tl["width"] * scale // 100, tl["height"] * scale // 100), noise=noise); got = film_.SHOTS[i](sh["frames"]); print("[hq] shot %d built in %.0fs" % (i, time.time() - t0), flush=True)
    for f in [f for f in fr if there[f] == i]:
        k = f - sh["frame0"]; t1 = time.time(); sc.frame_set(k); sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 97; sc.render.filepath = os.path.join(out, "f%05d.jpg" % f); bpy.ops.render.render(write_still=True); track[f] = film.where(got, k); print("[hq] frame %d %.0fs" % (f, time.time() - t1), flush=True)
json.dump(track, open(os.path.join(out, "track-%d.json" % (fr[0] if fr else 0)), "w"))
