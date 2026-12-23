"""Builds assets/mannequin.json.gz from the MakeHuman base assets (CC0).

Run once, by hand, only to change the body:
    python build-mannequin.py <makehuman checkout>/makehuman/data
Everything read here (base mesh, targets, default rig, weights) is CC0:
see "The license for the bundled assets" in MakeHuman's LICENSE.md. No
MakeHuman program code is used.

The result is a deliberately anonymous figure: averaged body shape, face
smoothed away, no hair, plain shorts and shoes.
Output axes: metres, Z up, facing -Y, the figure's left is +X.
"""
import gzip, json, os, sys
import numpy as np

data = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))

# ── mesh ──
verts, faces, group = [], [], None
for line in open(os.path.join(data, "3dobjs/base.obj")):
    p = line.split()
    if not p: continue
    if p[0] == "v": verts.append([float(x) for x in p[1:4]])
    elif p[0] == "g": group = p[1]
    elif p[0] == "f" and group == "body": faces.append([int(x.split("/")[0]) - 1 for x in p[1:]])
V = np.array(verts)

def target(name, w):
    for line in open(os.path.join(data, "targets/macrodetails", name + ".target")):
        if line.startswith("#") or not line.strip(): continue
        i, x, y, z = line.split()
        V[int(i)] += w * np.array([float(x), float(y), float(z)])

for r in ("african", "asian", "caucasian"): target(r + "-male-young", 1 / 3)
target("universal-male-young-maxmuscle-averageweight", 1.0)

# ── rig ──
skel = json.load(open(os.path.join(data, "rigs/default.mhskel")))
wts = json.load(open(os.path.join(data, "rigs/default_weights.mhw")))["weights"]
def conv(p): return np.array([p[..., 0], -p[..., 2], p[..., 1]]).T * 0.1
joint = lambda n: conv(V[skel["joints"][n]].mean(axis=0))

FACE = ("eye", "levator", "oculi", "orbicularis", "oris", "risorius", "temporalis", "special", "tongue", "jaw")
def keep(b):
    if b.startswith(FACE): return "head"
    if b.startswith("breast"): return "spine02"
    if b.startswith("toe"): return ("toes" + b[-2:])
    if b.startswith("metacarpal"): return "wrist" + b[-2:]
    return b
bones = {}
for b, d in skel["bones"].items():
    if keep(b) != b: continue
    par = d["parent"]
    while par and keep(par) != par: par = skel["bones"][par]["parent"]
    bones[b] = {"parent": par, "head": joint(d["head"]).tolist(), "tail": joint(d["tail"]).tolist()}
for s in (".L", ".R"):  # one bone for all toes
    h = np.mean([joint(skel["bones"][f"toe{k}-1{s}"]["head"]) for k in range(1, 6)], axis=0)
    t = np.mean([joint(skel["bones"][f"toe{k}-2{s}"]["tail"]) for k in range(1, 6)], axis=0)
    bones["toes" + s] = {"parent": "foot" + s, "head": h.tolist(), "tail": t.tolist()}
for b in bones:  # fingers hang off the wrist now that metacarpals are merged
    if b.startswith("finger") and "-1." in b: bones[b]["parent"] = "wrist" + b[-2:]

used = sorted({i for f in faces for i in f}); remap = {o: n for n, o in enumerate(used)}
F = [[remap[i] for i in f] for f in faces]
P = conv(V[used]); n = len(P)
names = list(bones); W = np.zeros((n, len(names)))
for b, lst in wts.items():
    k = keep(b)
    if k not in bones: k = "head"
    for i, w in lst:
        if i in remap: W[remap[i], names.index(k)] += w
s = W.sum(1, keepdims=True); W = W / np.where(s == 0, 1, s)

# ── anonymise: smooth the face, soften chest, turn bare feet into shoes ──
nb = [set() for _ in range(n)]
for f in F:
    for a, b in zip(f, f[1:] + f[:1]): nb[a].add(b); nb[b].add(a)
A_i = np.concatenate([[i] * len(x) for i, x in enumerate(nb)]).astype(int); A_j = np.concatenate([sorted(x) for x in nb]).astype(int)
deg = np.array([len(x) for x in nb])[:, None]
def smooth(mask, it, lam=0.6):
    global P
    for _ in range(it):
        avg = np.zeros_like(P); np.add.at(avg, A_i, P[A_j]); avg /= deg
        P = P + mask[:, None] * lam * (avg - P)
def normals():
    N = np.zeros_like(P)
    for f in F:
        a, b, c = P[f[0]], P[f[1]], P[f[2]]; m = np.cross(b - a, c - a); N[f] += m
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
w = lambda *b: sum(W[:, names.index(x)] for x in b)
# Head: drop it entirely; scene.py puts a plain egg on the neck instead.
hd = P[w("head") > .9]; HEAD = [((hd.max(0) + hd.min(0)) / 2).tolist(), ((hd.max(0) - hd.min(0)) / 2).tolist()]
smooth(np.clip(w("spine02", "spine01", "spine03") * 1.2, 0, 1), 6, .5)
# A plain front: replace chest and belly detail with a smooth surface
# (a local quadratic fit of depth over x and z, evened out for mesh density).
ramp = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)
Nn = normals(); Nn = Nn * np.sign((Nn * (P - [0, 0, 0]))[np.abs(P[:, 2] - .3) < .15].sum() or 1)
front = (Nn[:, 1] < -.15) & (P[:, 1] < .0) & (P[:, 2] > -.06) & (P[:, 2] < .56) & (np.abs(P[:, 0]) < .21) & (w("upperarm01.L", "upperarm01.R", "upperarm02.L", "upperarm02.R", "lowerarm01.L", "lowerarm01.R", "wrist.L", "wrist.R", "head") < .3)
Q = P[front][:, [0, 2]]; Y = P[front][:, 1]; d2 = ((Q[:, None] - Q[None]) ** 2).sum(2); dens = np.exp(-d2 / (2 * .012 ** 2)).sum(1); fit = Y.copy()
for i in range(len(Q)):
    g = np.exp(-d2[i] / (2 * .046 ** 2)) / dens; q = Q - Q[i]; A = np.c_[np.ones(len(Q)), q, q ** 2, q[:, 0] * q[:, 1]] * np.sqrt(g)[:, None]
    fit[i] = np.linalg.lstsq(A, Y * np.sqrt(g), rcond=None)[0][0]
mix = ramp(Q[:, 1], .0, .05) * ramp(-Q[:, 1], -.50, -.42) * ramp(-np.abs(Q[:, 0]), -.18, -.13) * ramp(-Nn[front][:, 1], .15, .45)
P[np.flatnonzero(front), 1] = Y + mix * (fit - Y); print("front", int(front.sum()), "moved up to %.1f mm" % (1000 * np.abs(mix * (fit - Y)).max()))
smooth(np.bincount(np.flatnonzero(front), mix, n), 6, .5)
feet = np.clip(w("foot.L", "foot.R", "toes.L", "toes.R") * 1.5 - .25, 0, 1)
# Feet: scene.py wraps a plain shoe around these points; the bare foot goes.
sole = float(P[feet > .8][:, 2].min()) - .010

# ── shorts: a copy of the hip surface, smoothed and lifted off the skin ──
ZC = np.clip(w("pelvis.L", "pelvis.R", "root", "spine05", "upperleg01.L", "upperleg01.R") * 1.3, 0, 1); smooth(ZC, 16, .5)
N = normals()
zc = {b: np.array(bones[b]["head"])[2] for b in names}
hip, knee = zc["upperleg01.L"], zc["lowerleg01.L"]
top, hem = hip + .115, hip - (hip - knee) * .42
arm = w(*[b for b in names if b.startswith(("upperarm", "lowerarm", "wrist", "finger", "shoulder"))])
in_shorts = (P[:, 2] < top) & (P[:, 2] > hem) & (arm < .1)
chin = HEAD[0][2] - HEAD[1][2] * .97
F = [f for f in F if not all(P[i, 2] > chin or (P[i, 2] > .652 and P[i, 1] < -.066) for i in f)]  # head, jaw and upper neck: scene.py adds plain ones
SHOE = {}
for S in (".L", ".R"):
    m = w("foot" + S, "toes" + S); SHOE[S[1]] = P[(m > .55) & (P[:, 2] < bones["foot.L"]["head"][2] + .012)].round(4).tolist()
F = [f for f in F if not all(feet[i] > .7 and P[i, 2] < bones["foot.L"]["head"][2] - .012 for i in f)]
SF = [f for f in F if all(in_shorts[i] for i in f)]
su = sorted({i for f in SF for i in f}); sm = {o: k for k, o in enumerate(su)}
SP = P[su] + N[su] * .016
out = {
    "source": "MakeHuman base mesh, targets, default rig and weights (CC0 1.0)",
    "bones": bones, "head": HEAD, "sole": sole, "shoes": SHOE,
    "body": {"v": P.round(5).tolist(), "f": F},
    "shorts": {"v": SP.round(5).tolist(), "f": [[sm[i] for i in f] for f in SF]},
    "weights": {"names": names, "body": [[[int(j), round(float(r[j]), 4)] for j in np.argsort(-r)[:4] if r[j] > .003] for r in W],
                "shorts": [[[int(j), round(float(W[i][j]), 4)] for j in np.argsort(-W[i])[:4] if W[i][j] > .003] for i in su]},
}
dst = os.path.join(here, "assets/mannequin.json.gz")
with gzip.GzipFile(dst, "wb", mtime=0) as z: z.write(json.dumps(out, separators=(",", ":")).encode())
print("verts", n, "faces", len(F), "bones", len(bones), "height %.2f" % np.ptp(P[:, 2]), "sole %.3f" % sole, os.path.getsize(dst) // 1024, "KB")
for b in ("root","spine05","pelvis.L","upperleg01.L","upperleg02.L","lowerleg01.L","lowerleg02.L","foot.L","toes.L","upperarm01.L","lowerarm01.L","wrist.L","neck01","head"): print(b, np.round(bones[b]["head"],3), np.round(bones[b]["tail"],3), bones[b]["parent"])
