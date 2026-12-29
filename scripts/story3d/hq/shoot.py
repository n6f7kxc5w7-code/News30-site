"""Draws frames of a hero video.

    python shoot.py ankle timeline.json out frames [scale%] [samples] [noise]

frames: "0-35", "0-600/3" (every third), "12,40,77", or "part 3/12" (split evenly by
how heavy each shot is: WEIGHT in the video's file). Frames that are already in `out`
are kept, so a second run goes on where the first one stopped (HQ_MINUTES = when to stop).
"""
import sys, os, json, time, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import bpy, vivid
A = sys.argv; name, tl, out, want = A[1], json.load(open(A[2])), A[3], A[4]; scale = int(A[5]) if len(A) > 5 else 100; samples = int(A[6]) if len(A) > 6 else 128; noise = float(A[7]) if len(A) > 7 else .012
os.makedirs(out, exist_ok=True); film_ = importlib.import_module(name); shots = tl["shots"]; have = set(os.listdir(os.environ["HQ_HAVE"])) if os.path.isdir(os.environ.get("HQ_HAVE", "")) else set(); there = {s["frame0"] + k: i for i, s in enumerate(shots) if i in film_.SHOTS for k in range(s["frames"])}; there = {f: i for f, i in there.items() if "f%05d.jpg" % f not in have}          # drawn in an earlier run
if want.startswith("part"):
    p, q = map(int, want.split()[1].split("/")); fr = sorted(there); W = [getattr(film_, "WEIGHT", {}).get(there[f], 1.) for f in fr]; T = sum(W); acc = 0; mine = []
    for f, w in zip(fr, W):
        if int((acc + w / 2) / T * q) == p: mine.append(f)
        acc += w
    fr = mine
else:
    fr = []
    for w in want.split(","):
        w, _, st = w.partition("/"); a, _, b = w.partition("-"); fr += range(int(a), int(b or a) + 1, int(st or 1))
fr = [f for f in fr if f in there and not os.path.exists(os.path.join(out, "f%05d.jpg" % f))]; track = {}; START, LIMIT = time.time(), float(os.environ.get("HQ_MINUTES", 9e9)) * 60; print("[hq]", len(fr), "frames, shots", sorted({there[f] for f in fr}), flush=True)
for i in sorted({there[f] for f in fr}):
    if time.time() - START > LIMIT: break
    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
    import mat, actor, film, fx
    for m in (mat.reset, actor._pm.clear, fx._m.clear, actor.fresh): m()
    sc = bpy.context.scene; sc.world = bpy.data.worlds.new("w"); sh = shots[i]; sc.render.fps = tl["fps"]; film.look(samples, 0, (tl["width"] * scale // 100, tl["height"] * scale // 100), noise=noise); got = film_.SHOTS[i](sh["frames"]); vivid.LEVEL and vivid.apply(getattr(film_, "WHERE", {}).get(i) or ("lab" if sh.get("set") == "lab" else "stadium"), vivid.strength([q for j, q in enumerate(shots) if j in film_.SHOTS], [j for j in range(len(shots)) if j in film_.SHOTS].index(i))); print("[hq] shot %d built in %.0fs" % (i, time.time() - t0), flush=True)
    for f in [f for f in fr if there[f] == i]:
        if time.time() - START > LIMIT: print("[hq] time is up at frame", f, flush=True); break
        k = f - sh["frame0"]; t1 = time.time(); sc.frame_set(k); sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 97; sc.render.filepath = os.path.join(out, "f%05d.jpg" % f); bpy.ops.render.render(write_still=True); track[f] = film.where(got, k); print("[hq] frame %d %.0fs" % (f, time.time() - t1), flush=True)
if track and vivid.LEVEL: track["look"] = vivid.LEVEL          # tells overlay.html to leave the colours alone
if track: json.dump(track, open(os.path.join(out, "track-%d.json" % (fr[0] if fr else 0)), "w"))
