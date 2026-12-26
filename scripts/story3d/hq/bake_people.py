"""Makes the background people (assets/people/) from the CC0 MakeHuman data in
the npm package ara3d-data 1.4.0. A tool for us, not part of a render.

    python bake_people.py <package>/assets <out>

Each person is our own mix of body shape, skin, hair and clothes: nobody real.
One .npz each: rest vertices, faces, uv, material per face, joints, weights.
"""
import gzip, json, os, struct, sys
import numpy as np
A, OUT = sys.argv[1].rstrip("/") + "/", sys.argv[2]; os.makedirs(OUT, exist_ok=True)
T = {"Uint32Array": "u4", "Float32Array": "f4", "Uint8Array": "u1", "Uint16Array": "u2"}
def load(p):
    b = gzip.decompress(open(p, "rb").read()); n = struct.unpack("<I", b[4:8])[0]; h = json.loads(b[8:8 + n]); o = 8 + n
    return h["meta"], {a["name"]: np.frombuffer(b, T[a["type"]], a["length"], o + a["offset"]) for a in h["arrays"]}
IX = json.load(open(A + "web/index.json"))["targets"]; META, BASE = load(A + "base.pack"); CAT = json.load(open(A + "catalog.json"))
KEEP = json.load(gzip.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "mannequin.json.gz")))["bones"]
def target(name):
    m, a = load(A + "web/targets/" + IX[name]); off, n, k = m["targets"][name]; i = np.cumsum(a["idx"][off:off + n].astype(np.int64))
    ax = lambda c: np.cumsum((a[c + "lo"][off:off + n].astype(np.uint16) | (a[c + "hi"][off:off + n].astype(np.uint16) << 8)).astype(np.int16)).astype(np.int16) * k      # each value is the step from the one before
    d = np.zeros((META["vertexCount"], 3)); d[i] = np.stack([ax("x"), ax("y"), ax("z")], 1); return d
def body(sex, race, age="young", muscle="average", weight="average", extra=()):
    P = BASE["positions"].reshape(-1, 3).astype(float).copy()
    for n, w in [("macrodetails/universal-%s-%s-%smuscle-%sweight" % (sex, age, muscle, weight), 1), ("macrodetails/%s-%s-%s" % (race, sex, age), 1), ("macrodetails/proportions/%s-%s-%smuscle-%sweight-idealproportions" % (sex, age, muscle, weight), .6), *extra]:
        if n in IX: P += w * target(n)
        else: print("  no target", n)
    return P
def faces(a, n): s = np.concatenate([[0], np.cumsum(a["faceSizes"].astype(np.int64))]).astype(np.int64) if "faceSizes" in a else np.arange(len(a["faceVerts"]) // 4 + 1) * 4; return s
def weights():
    """The base body's weights on the bones we use; others go to their parent."""
    names = [b["name"] for b in META["bones"]]; par = {b["name"]: b["parent"] for b in META["bones"]}; my = list(KEEP)
    def to(n):
        if n.startswith("toe"): return my.index("toes." + n[-1])
        while n and n not in KEEP: n = par[n]
        return my.index(n) if n else my.index("root")
    mp = np.array([to(n) for n in names]); W = np.zeros((META["vertexCount"], len(my)), np.float32); v = np.repeat(np.arange(META["vertexCount"]), np.diff(BASE["wOff"].astype(int))); np.add.at(W, (v, mp[BASE["wBone"]]), BASE["wVal"]); return my, W / np.maximum(W.sum(1, keepdims=True), 1e-6)
BONES, W0 = weights()
def proxy(pack, P):
    m, a = load(A + pack); r = a["refs"].reshape(-1, 3); w = a["weights"].reshape(-1, 3); o = a["offsets"].reshape(-1, 3).astype(float).copy()
    for i, (v0, v1, d) in enumerate(m.get("scale", [])): o[:, i] *= abs(P[v0, i] - P[v1, i]) / d
    V = np.einsum("ij,ijk->ik", w, P[r]) + o; W = np.einsum("ij,ijk->ik", w, W0[r]); return m, a, V, W
def person(name, base, parts, skin):
    P = body(**base); V, F, U, MI, W, mats = [], [], [], [], [], []; hide = np.zeros(len(P), bool); n = 0; got = []
    for kind, pid in parts:
        it = next(x for x in CAT[{"outfit": "outfits", "shoes": "shoes", "hair": "hair", "hat": "hats", "brow": "eyebrows"}[kind]] if x["id"] == pid); m, a, v, w = proxy(it["file"], P); got.append((it["material"], a, v, w))
        if "deleteVerts" in a and kind != "hair": hide[a["deleteVerts"]] = True
    eye = CAT["eyes"]; col = {"m1": "blue", "m4": "grey", "f1": "green", "m6": "brownlight", "w1": "blue"}.get(name, "darkbrown"); m, a, v, w = proxy(CAT["eyeMesh"], P); got.append(({**next(x for x in eye if x["id"] == col)["material"], "alpha": "mask"}, a, v, w))
    # Body: only what the clothes leave free (and the skin, not the helper shapes).
    fv = BASE["faceVerts"].reshape(-1, 4).astype(int); fu = BASE["faceUVs"].reshape(-1, 4).astype(int); uv = BASE["uvs"].reshape(-1, 2); ok = (fv < 13380).all(1) & ~hide[fv].all(1)
    layers = [(dict(diffuse=skin, roughness=.5, kind="skin"), fv[ok], fu[ok], uv, P, W0)]
    for m, a, v, w in got: s = faces(a, 0); q = np.stack([a["faceVerts"][s[:-1] + j if j < 3 else np.minimum(s[:-1] + 3, s[1:] - 1)] for j in range(4)], 1).astype(int); qu = np.stack([a["faceUVs"][s[:-1] + j if j < 3 else np.minimum(s[:-1] + 3, s[1:] - 1)] for j in range(4)], 1).astype(int); layers.append((m, q, qu, a["uvs"].reshape(-1, 2), v, w))
    for i, (m, q, qu, uv_, v, w) in enumerate(layers):
        u = np.unique(q); mp = np.full(len(v), -1); mp[u] = np.arange(len(u)); V.append(v[u]); W.append(w[u]); F.append(mp[q] + n); U.append(uv_[qu].reshape(-1, 2)); MI.append(np.full(len(q), i)); n += len(u)
        mats.append({k: m[k] for k in ("diffuse", "normal", "dye", "roughness", "alpha", "kind") if k in m})
    V, W, F, U, MI = map(np.concatenate, (V, W, F, U, MI)); conv = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1) * .1
    J = {b["name"]: [conv(P[META["joints"][b[k]]].mean(0)) for k in ("head", "tail")] for b in META["bones"] if b["name"] in KEEP}; toe = {b["name"]: b for b in META["bones"] if b["name"].startswith("toe3-")}
    for S in "LR": J["toes." + S] = [conv(P[META["joints"][toe["toe3-1." + S]["head"]]].mean(0)), conv(P[META["joints"][toe["toe3-3." + S]["tail"]]].mean(0))]
    q = HIGH[name] / np.ptp(conv(P[:13380])[:, 2]); V = V * q; J = {b: [x * q for x in v] for b, v in J.items()}
    k = np.argsort(-W, 1)[:, :4]; wv = np.take_along_axis(W, k, 1); wv /= wv.sum(1, keepdims=True)
    tri = F[:, 2] == F[:, 3]; print(name, len(V), "points", len(F), "faces,", tri.sum(), "triangles, height %.2f" % HIGH[name], [m["diffuse"] for m in mats])
    np.savez_compressed(os.path.join(OUT, name + ".npz"), v=conv(V).astype(np.float32), f=F.astype(np.int32), uv=U.astype(np.float16), m=MI.astype(np.uint8), wi=k.astype(np.uint8), ww=(wv * 255).astype(np.uint8), jh=np.array([J[b][0] for b in KEEP], np.float32), jt=np.array([J[b][1] for b in KEEP], np.float32), bones=np.array(list(KEEP)), mats=json.dumps(mats))
    return [m.get(k) for m in mats for k in ("diffuse", "normal", "dye") if m.get(k)]
from people_list import PEOPLE, CLEAN, HIGH
if __name__ == "__main__":
    from PIL import Image
    tex = set()
    for p in PEOPLE: tex |= set(person(*p))
    for t in sorted(tex):
        im = Image.open(A + "textures/" + t); im.thumbnail((256, 256) if t.startswith("eyes_") else (1024, 1024)); w, h = im.size
        for (x0, y0, x1, y1), (dx, dy) in CLEAN.get(t, []):
            b = tuple(int(q * (w, h)[i % 2]) for i, q in enumerate((x0 + dx, y0 + dy, x1 + dx, y1 + dy))); im.paste(im.crop(b), (int(x0 * w), int(y0 * h)))
        if t.endswith(".png"): im.convert("RGBA").quantize(256).save(os.path.join(OUT, t), optimize=True) if "hair" in t else im.save(os.path.join(OUT, t), optimize=True)
        else: im.convert("RGB").save(os.path.join(OUT, t), quality=86)
