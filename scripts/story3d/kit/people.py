"""Background people: low-poly, generic and varied (skin, hair, clothes,
height), without faces. They have the Runner's skeleton, so they can do every
movement in moves.py. One mesh per look and movement, shared by all its
copies: a hundred people cost as much memory as a handful.

    k.person("type", (1, 2, 0), face=180, style="office", seat=.45)
    k.crowd(points, ("cheer", "clap"), styles)          many at once
    k.walkers(path, n, styles)                          along a line
"""
import gzip, json, math, os
import numpy as np
import bpy
from .core import *
from .core import _varied
from . import moves
import motion

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(gzip.open(os.path.join(HERE, "assets/mannequin.json.gz"))); BODY = motion.Body(D["bones"], D["sole"]); H = {n: np.array(b["head"]) for n, b in D["bones"].items()}
SKINS = ("#8D5A3C", "#C99873", "#5A3825", "#E0B794", "#A9724E", "#74482F", "#D3A57F"); HAIRS = ("#1A1310", "#3A2416", "#6A4526", "#8E8A84", "#A87B3E", "#24180F", "#5A2E1C")
TOPS = ("#2C7A84", "#C9C3B6", "#A8574A", "#D9A45A", "#3E5A7A", "#5B6B70", "#7A8E5A", "#E6E4DE", "#5D4A78", "#24383E"); LEGS = ("#1B2536", "#3A4448", "#6A5A48", "#24282A", "#8A8272")
# style: what each part is made of ("" = varied), and what is worn on top
STYLES = {
    "casual": {}, "office": dict(top=("#E6E4DE", "#9FB4BE", "#C9C3B6", "#2C5A62"), legs=("#1B2536", "#3A4448", "#24282A"), shoes="#16110E"), "suit": dict(top=("#1B2536", "#2A3338", "#3A4448"), legs=("#1B2536", "#2A3338"), shoes="#16110E", front="#E6E4DE", skirt=.10),
    "doctor": dict(top=("#E9EAE6",), legs=("#3E6E76", "#1B2536"), coat=.42, front="#7FB2C4"), "nurse": dict(top=("#3E8A92", "#2C6E8A"), legs=("#3E8A92", "#2C6E8A"), shoes="#E6E4DE"), "surgeon": dict(top=("#2F7F78",), legs=("#2F7F78",), hat="cap", hatc="#2F7F78", mask=1, long=1), "scientist": dict(top=("#E9EAE6",), legs=("#3A4448", "#6A5A48"), coat=.42, front="#C9A15A", goggles=1),
    "builder": dict(top=("#D8702A", "#E0B23A"), legs=("#24383E", "#3A4448"), hat="hard", hatc="#E0B23A", vest=1), "engineer": dict(top=("#24505A",), legs=("#24505A",), hat="hard", hatc="#E6E4DE", vest=1), "pilot": dict(top=("#1B2536",), legs=("#1B2536",), hat="peak", hatc="#1B2536", front="#E6E4DE", shoes="#16110E"), "judge": dict(top=("#15181C",), legs=("#15181C",), robe=1, front="#E6E4DE"), "chef": dict(top=("#ECEAE4",), legs=("#3A4448",), hat="chef", hatc="#F0EEE8", apron="#E6E4DE"), "waiter": dict(top=("#24282A",), legs=("#24282A",), apron="#2C7A84"),
    "student": dict(top=("#2C7A84", "#A8574A", "#D9A45A", "#3E5A7A"), legs=LEGS, pack=1), "child": dict(size=.70, pack=1), "astronaut": dict(top=("#E2E0D8",), legs=("#E2E0D8",), shoes="#8A9698", puffy=1.32, hat="helmet", pack=2, long=1), "worker": dict(top=("#3E5A7A", "#5B6B70"), legs=("#24383E",), hat="cap", hatc="#D9912B"), "guard": dict(top=("#24383E",), legs=("#1B2536",), hat="peak", hatc="#24383E"),
    "athlete": dict(top=("#2C7A84", "#C96F54", "#E6E4DE", "#D9A45A"), legs=("#17454D", "#24282A"), shorts=1, short=1), "teal": dict(top=("#2C7A84",), legs=("#E9E4D8",), shorts=1, short=1), "rust": dict(top=("#8C4A35",), legs=("#4A241C",), shorts=1, short=1), "swimmer": dict(top="skin", legs=("#17454D",), shorts=2, hat="cap", hatc="#D9A45A", barefoot=1, short=2), "boxer": dict(top="skin", legs=("#A8382C",), shorts=1, gloves="#A8382C", short=2), "referee": dict(top=("#E6E4DE",), legs=("#15181C",)), "skier": dict(top=("#C96F54", "#2C7A84", "#D9A45A"), legs=("#24282A", "#1B2536"), hat="hard", hatc="#E6E4DE", puffy=1.12, goggles=1), "winter": dict(top=("#A8574A", "#24505A", "#6A5A48", "#C9A15A"), legs=LEGS, puffy=1.18, hat="beanie", hatc="#8C4A35"), "racer": dict(top=("#C96F54",), legs=("#C96F54",), hat="full", hatc="#E6E4DE"), "mechanic": dict(top=("#24505A",), legs=("#24505A",), hat="cap", hatc="#D9912B"),
    "dress": dict(top=("#A8574A", "#2C7A84", "#5D4A78", "#D9A45A"), legs="skin", robe=.5, hair="long"), "elder": dict(size=.94, haircol="#C9C8C4", top=("#8A7A62", "#5B6B70", "#7E8A84")), "patient": dict(top=("#A9C4C9",), legs="skin", robe=.4, short=1, barefoot=1),
}
STREET = ("casual", "office", "dress", "student", "casual", "elder", "suit", "casual")
HAIR = ("short", "long", "bun", "crop", "curly", "short")
_mesh = {}
def reset(): _mesh.clear()

class Low:
    """Rings on bones: vertices with at most two bones each."""
    def __init__(s, seg): s.v, s.b, s.w, s.f, s.mi, s.mats, s.seg = [], [], [], [], [], [], seg
    def mat(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def rings(s, rs, m, seg=None, cap=(True, True), axes=None):
        """rs: (centre, rx, ry, bone, bone2, share of bone2)."""
        seg = seg or s.seg; b0 = len(s.v); mi = s.mat(m); C = np.array([r[0] for r in rs], float)
        for i, (c, rx, ry, b, b2, w) in enumerate(rs):
            if axes: a, e = axes
            else: d = C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]; d /= np.linalg.norm(d) + 1e-9; a = np.array([1., 0, 0]) - d * d[0]; a = a / np.linalg.norm(a) if np.linalg.norm(a) > .2 else np.array([0, 1., 0]) - d * d[1]; a /= np.linalg.norm(a); e = np.cross(d, a)
            for j in range(seg): t = 2 * math.pi * j / seg; s.v.append(np.array(c, float) + np.array(a) * rx * math.cos(t) + np.array(e) * ry * math.sin(t)); s.b.append((b, b2 or b)); s.w.append(w if b2 else 0.)
        for i in range(len(rs) - 1):
            for j in range(seg): p, q = b0 + i * seg + j, b0 + i * seg + (j + 1) % seg; s.f.append((p, q, q + seg, p + seg)); s.mi.append(mi)
        for k, on in ((0, cap[0]), (len(rs) - 1, cap[1])):
            if on: q = tuple(range(b0 + k * seg, b0 + (k + 1) * seg)); s.f.append(q if k else q[::-1]); s.mi.append(mi)
    def egg(s, c, r, m, bone, z0=-1., z1=1., seg=None, n=7, shape=None):
        rs = []
        for i in range(n + 1): z = z0 + (z1 - z0) * i / n; k = math.sqrt(max(0, 1 - min(1, abs(z)) ** 2)) + .02; k *= shape(z) if shape else 1; rs.append(((c[0], c[1], c[2] + r[2] * z), r[0] * k, r[1] * k, bone, None, 0))
        s.rings(rs, m, seg or s.seg, axes=((1, 0, 0), (0, 1, 0)))
def make(style, hair, fine=False):
    k = STYLES[style]; L = Low(12 if fine else 8); pick = lambda n, c, r=.7: c if isinstance(c, str) and c[0] != "#" else custom("folk:%s:%s" % (n, "".join(c) if not isinstance(c, str) else c), _varied(c if not isinstance(c, str) else (c, c), r)); skin = pick("skin", SKINS, .55); top = skin if k.get("top") == "skin" else pick("top", k.get("top") or TOPS); leg = skin if k.get("legs") == "skin" else pick("legs", k.get("legs") or LEGS); shoe = skin if k.get("barefoot") else pick("shoes", k.get("shoes") or ("#E6E4DE", "#24282A", "#5C3B25")); hc = pick("hair", k.get("haircol") or HAIRS); g = k.get("puffy", 1.)
    up, dn = (lambda p, q, t: H[p] + (H[q] - H[p]) * t), None
    # torso
    T = [((0, .020, -.04), .150, .110, "root", None, 0), ((0, .018, .06), .168, .118, "root", None, 0), ((0, .012, .14), .158, .112, "root", "spine05", .6), ((0, .006, .24), .143, .102, "spine04", None, 0), ((0, 0, .35), .156, .108, "spine03", None, 0), ((0, -.002, .46), .182, .116, "spine02", None, 0), ((0, -.004, .545), .186, .104, "spine01", None, 0), ((0, -.012, .598), .115, .080, "spine01", None, 0), ((0, -.02, .625), .064, .062, "neck01", None, 0)]
    cut = 3; L.rings([(c, x * g, y * g, *r) for c, x, y, *r in T[:cut]], leg, cap=(True, False)); L.rings([(c, x * g * 1.02 + (.006 if i == 0 else 0), y * g * 1.02, *r) for i, (c, x, y, *r) in enumerate(T[cut - 1:])], top, cap=(False, True))
    L.rings([((0, -.024, .60), .056, .058, "neck01", None, 0), ((0, -.036, .70), .050, .052, "neck02", None, 0), ((0, -.046, .75), .050, .054, "head", None, 0)], skin)
    c, r = np.array(D["head"][0]), np.array(D["head"][1]); L.egg(c, r, skin, "head", shape=lambda z: 1 - .17 * max(0, -z), seg=12 if fine else 10, n=9 if fine else 7)
    if k.get("front"): L.rings([((0, -.100 * g, z), w, .012, b, None, 0) for z, w, b in ((.30, .006, "spine03"), (.40, .026, "spine02"), (.50, .050, "spine01"), (.585, .046, "spine01"))], pick("front", k["front"]), 6, axes=((1, 0, 0), (0, 1, 0)))
    if k.get("vest"): L.rings([(p, x * g * 1.09, y * g * 1.10, *q) for p, x, y, *q in T[2:7]], pick("vest", ("#E0862E", "#D9C23A")), cap=(False, False)); L.rings([((0, .004, z), rx * g * 1.115, ry * g * 1.13, b, None, 0) for z, rx, ry, b in ((.26, .145, .103, "spine04"), (.30, .149, .105, "spine04"))], "glow:#E9EAE6:.5", cap=(False, False))
    if k.get("apron"): L.rings([((0, -.110 + .012 * (z < 0), z), w, .014, b, None, 0) for z, w, b in ((-.30, .16, "root"), (-.10, .16, "root"), (.08, .15, "root"), (.24, .13, "spine04"), (.42, .10, "spine02"))], pick("apron", k["apron"]), 6, axes=((1, 0, 0), (0, 1, 0)))
    if k.get("pack"): z0, z1, y, x = ((.16, .50, .165, .125) if k["pack"] == 1 else (.02, .62, .235, .19)); L.rings([((0, y, z), x * q, .075 if k["pack"] == 1 else .12, b, None, 0) for z, q, b in ((z0, .85, "spine04"), (z0 + .05, 1, "spine04"), (z1 - .06, 1, "spine02"), (z1, .8, "spine02"))], pick("pack", ("#8C4A35", "#24383E", "#D9A45A", "#2C7A84")) if k["pack"] == 1 else "cream")
    robe = k.get("robe") or k.get("coat") or k.get("skirt")
    if robe: low = {1: -.70, .5: -.36, .4: -.30, .42: -.34, .10: -.06}[robe]; n = 5; rs = [((0, .010, .20), .150 * g, .110 * g, "spine05", None, 0)]; [rs.append(((0, .016, .10 + (low - .10) * i / n), .180 + .030 * i / n + (.03 if robe == 1 else 0), .128 + .040 * i / n, "root", None, 0)) for i in range(n + 1)]; L.rings(rs, top, 14 if fine else 10, cap=(False, False)); s_ = len(L.v)
    for S, m in (("L", 1), ("R", -1)):
        a, b, w_ = H["upperarm01." + S], H["lowerarm01." + S], H["wrist." + S]; ub, fb = "upperarm01." + S, "lowerarm01." + S; sleeve = k.get("short"); sk = 1.35 if robe == 1 else 1
        A = [(a + (a - b) * .06, .058, .058, ub, "spine01", .4), (up("upperarm01." + S, "lowerarm01." + S, .25), .056, .056, ub, None, 0), (up("upperarm01." + S, "lowerarm01." + S, .7), .046, .046, ub, None, 0), (b, .041, .041, ub, fb, .5), (up("lowerarm01." + S, "wrist." + S, .4), .040, .040, fb, None, 0), (up("lowerarm01." + S, "wrist." + S, .95), .028, .028, fb, None, 0)]; A = [(p, x * g, y * g, *q) for p, x, y, *q in A]; n = 6 if fine else 6
        if sleeve == 2: L.rings(A, skin, n)
        elif sleeve: L.rings([(p, x * 1.1, y * 1.1, *q) for p, x, y, *q in A[:3]], top, n); L.rings([(p, x * .92, y * .92, *q) for p, x, y, *q in A[2:]], skin, n)
        else: L.rings([(p, x * 1.06 * (sk if i > 3 else 1), y * 1.06 * (sk if i > 3 else 1), *q) for i, (p, x, y, *q) in enumerate(A)], top, n)
        hd = H["finger3-1." + S] - w_; gl = k.get("gloves"); q = 1.9 if gl else 1; L.rings([(w_ - hd * .12, .023, .023, "wrist." + S, None, 0), (w_ + hd * .5, .036 * q, .024 * q, "wrist." + S, None, 0), (w_ + hd * 1.1, .038 * q, .022 * q, "wrist." + S, None, 0), (w_ + hd * 1.75, .024 * q, .015 * q, "wrist." + S, None, 0)], pick("gloves", gl) if gl else top if k.get("long") and g > 1.2 else skin, 6)
        h_, kn, an = H["upperleg01." + S], H["lowerleg01." + S], H["foot." + S]; ul, ll = "upperleg01." + S, "lowerleg01." + S
        G = [(h_ + [-.012 * m, .008, .03], .094, .104, ul, "root", .45), (up(ul, ll, .28), .086, .092, ul, None, 0), (up(ul, ll, .72), .066, .070, ul, None, 0), (kn, .057, .060, ul, ll, .5), (up(ll, "foot." + S, .35), .056, .062, ll, None, 0), (up(ll, "foot." + S, .97), .044, .050, ll, None, 0)]; G = [(p, x * g, y * g, *q) for p, x, y, *q in G]
        if k.get("shorts"): j = 3 if k["shorts"] == 1 else 2; L.rings([(p, x * 1.12, y * 1.10, *q) for p, x, y, *q in G[:j]], leg, L.seg); L.rings([(p, x * .92, y * .92, *q) for p, x, y, *q in G[j - 1:]], skin, L.seg)
        else: L.rings(G, leg, L.seg)
        fy, fz, sl = an[1], an[2], D["sole"]; X = lambda y: an[0] + (H["toes." + S][0] - an[0]) * np.clip((an[1] - y) / .13, 0, 1.3); fb_ = "foot." + S; tb = "toes." + S; L.rings([((X(y), y, sl + hh), wd, hh, b_, None, 0) for y, wd, hh, b_ in ((fy + .075, .030, .032, fb_), (fy + .045, .042, .045, fb_), (fy - .04, .044, .050, fb_), (H[tb][1], .050, .034, fb_), (H[tb][1] - .055, .044, .024, tb), (H[tb][1] - .085, .026, .016, tb))], shoe, 8, axes=((1, 0, 0), (0, 0, 1)))
    # hair, or what is on the head
    hat = k.get("hat"); hx = np.array([0, .010, .012]); hr = r * [1.10, 1.08, 1.10]
    if hat != "helmet" and hat != "full":
        if hair in ("short", "crop", "curly"): q = {"short": 1.03, "crop": .985, "curly": 1.16}[hair]; L.egg(c + hx + [0, .012, 0], hr * q, hc, "head", -.10, 1., 10, 5); L.rings([(c + [0, .035, -.045], .080, .078, "head", None, 0), (c + [0, .030, .02], .090 * q, .088 * q, "head", None, 0)], hc, 10)
        elif hair == "long": L.egg(c + hx + [0, .012, 0], hr * 1.05, hc, "head", -.10, 1., 10, 5); L.rings([(c + [0, .052, -.24], .078, .040, "spine01", "head", .5), (c + [0, .050, -.12], .092, .056, "head", None, 0), (c + [0, .030, .0], .094, .086, "head", None, 0)], hc, 10)
        elif hair == "bun": L.egg(c + hx + [0, .010, 0], hr * 1.03, hc, "head", -.10, 1., 10, 5); L.rings([(c + [0, .035, -.045], .078, .076, "head", None, 0), (c + [0, .030, .02], .090, .086, "head", None, 0)], hc, 10); L.egg(c + [0, .115, .075], (.045, .045, .045), hc, "head", seg=8, n=5)
    if hat: hm = pick("hat", k.get("hatc") or "#E6E4DE", .4)
    if hat == "hard": L.egg(c + [0, .004, .022], r * [1.28, 1.24, 1.12], hm, "head", 0, 1, 12, 5); L.rings([(c + [0, -.018, .020], .118, .150, "head", None, 0), (c + [0, -.018, .030], .114, .146, "head", None, 0)], hm, 12)
    elif hat in ("cap", "beanie"): L.egg(c + [0, .008, .020], r * [1.17, 1.14, 1.10], hm, "head", 0, 1, 12, 5)
    elif hat == "peak": L.rings([(c + [0, .004, .050], .100, .118, "head", None, 0), (c + [0, .004, .095], .104, .122, "head", None, 0), (c + [0, 0, .125], .128, .148, "head", None, 0), (c + [0, 0, .140], .110, .130, "head", None, 0)], hm, 12); L.rings([(c + [0, -.065, .048], .080, .080, "head", None, 0), (c + [0, -.065, .056], .080, .080, "head", None, 0)], "black", 12)
    elif hat == "chef": L.rings([(c + [0, .004, .050], .098, .114, "head", None, 0), (c + [0, .004, .135], .100, .116, "head", None, 0), (c + [0, .004, .165], .135, .148, "head", None, 0), (c + [0, .004, .235], .138, .150, "head", None, 0), (c + [0, .004, .265], .090, .100, "head", None, 0)], hm, 12)
    elif hat in ("helmet", "full"): q = 1.62 if hat == "helmet" else 1.32; L.egg(c + [0, .012, 0], r * [q, q * .92, q * .98], hm if hat == "full" else "cream", "head", seg=14, n=9); L.egg(c + [0, -.046 * q, .008], r * [q * .80, q * .60, q * .62], "gold" if hat == "helmet" else "black", "head", seg=12, n=7)
    if k.get("mask"): L.egg(c + [0, -.020, -.050], r * [1.02, .92, .46], pick("mask", "#9FC4C6"), "head", seg=10, n=4)
    if k.get("goggles"): L.rings([(c + [0, -.055, .012], .076, .062, "head", None, 0), (c + [0, -.055, .046], .076, .062, "head", None, 0)], "tintglass" if style == "scientist" else "black", 10)
    names = list(H); ix = {n: i for i, n in enumerate(names)}; v = np.array(L.v); b = np.array([[ix[x] for x in q] for q in L.b]); hd_ = np.array([H[n] for n in names]); w = np.array(L.w)[:, None]
    if robe:      # the hem follows the legs
        z = v[:, 2]; k_ = np.zeros(len(v), bool); k_[s_ - (14 if fine else 10) * 7:s_] = True; q = k_ & (z < .0); side = np.where(v[:, 0] > 0, ix["upperleg01.L"], ix["upperleg01.R"]); b[q, 1] = side[q]; w[q, 0] = np.clip(-z[q] / .28, 0, .82) * np.clip(np.abs(v[q, 0]) / .07, .35, 1)
    def skin_(F):
        R = np.array([F[n][0] for n in names]); p = np.array([F[n][1] for n in names]); q = [np.einsum("nij,nj->ni", R[b[:, i]], v - hd_[b[:, i]]) + p[b[:, i]] for i in (0, 1)]; return q[0] * (1 - w) + q[1] * w
    return L, skin_

def loop(style, hair, name, fine=False, **o):
    """→ mesh, and a function that sets its shape for a time."""
    key = (style, hair, name, fine, tuple(sorted(o.items())))
    if key in _mesh: return _mesh[key]
    L, sk = make(style, hair, fine); per = moves.MOVES[name]["period"]; n = max(6, min(36, int(round(per * 12)))); warm = {}; bank = []
    for i in range(n): F, root, _, how = moves.pose(BODY, name, per * i / n, warm=warm, **o); bank.append(sk(F) + root)
    bank = np.array(bank, np.float32); me = bpy.data.meshes.new("folk_" + style); me.from_pydata([tuple(p) for p in bank[0]], [], L.f); [me.materials.append(m if isinstance(m, bpy.types.Material) else M(m)) for m in L.mats]; me.polygons.foreach_set("material_index", L.mi); me.polygons.foreach_set("use_smooth", [len(f) == 4 for f in L.f]); me.update(); _mesh[key] = (me, bank, per, how); return _mesh[key]

def _person(s, name, at=(0, 0, 0), face=0, style="casual", hair=None, phase=None, fine=False, size=None, ok=False, air=False, **o):
    """face: degrees; 0 looks to -Y (at the camera), 180 away."""
    hair = hair or HAIR[int(s.rng.integers(len(HAIR)))]; ph = int(s.rng.integers(6)) if phase is None else phase; key = (style, hair, name, fine, ph, tuple(sorted(o.items()))); bag = s.__dict__.setdefault("folk", {})
    if key not in bag:
        src, bank, per, how = loop(style, hair, name, fine, **o); me = src.copy(); bag[key] = me; n = len(bank); off = ph / 6 * n
        def go(t): q = (t / per * n + off) % n; i = int(q); v = bank[i] + (bank[(i + 1) % n] - bank[i]) * (q - i); me.vertices.foreach_set("co", v.ravel()); me.update()
        go(0); s.ticks.append(go)
    q = (size or STYLES[style].get("size", 1.)) * s.rng.uniform(.95, 1.04); obj = s.link("person", bag[key], at, face, q); s.placed.append((obj, air or name in ("float", "swim", "sleep") or "seat" in o or name in SEATED, ok)); s.live("people"); return obj
SEATED = ("sit", "type", "sit talk", "sit cheer", "drive", "gavel", "eat")
def _crowd(s, points, names=("stand", "talk", "phone"), styles=STREET, variants=14, face=None, spread=25, z=0, what="crowd", ok=True, **o):
    """points: (x, y[, z[, face]]). variants: how many different people."""
    look = [(names[int(s.rng.integers(len(names)))], styles[i % len(styles)], HAIR[i % len(HAIR)], int(s.rng.integers(6))) for i in range(variants)]; s.live(what); out = []
    for p in points: n, st, h, ph = look[int(s.rng.integers(variants))]; f = p[3] if len(p) > 3 else (face or 0); out.append(_person(s, n, (p[0], p[1], p[2] if len(p) > 2 else z), f + s.rng.uniform(-spread, spread), st, h, ph, ok=ok, **o))
    return out
def _walkers(s, path, n=6, styles=STREET, name="walk", what="people walking", fine=False, carry=None, gap=None, **o):
    """n people one after another along a path, at the speed of their steps."""
    obs = [_person(s, name, (0, 0, 0), 0, styles[i % len(styles)], ok=True, air=True, fine=fine, size=STYLES[styles[i % len(styles)]].get("size", 1.), **o) for i in range(n)]; go = moves.pose(BODY, name, 0)[3].get("go", 1.3); s.along(obs, path, go, what, gap=gap)
    if carry:
        for q in obs: b = s.link(carry, s.mesh(carry), (0, -.42, 1.02)); b.parent = q
    return obs
Kit.person, Kit.crowd, Kit.walkers = _person, _crowd, _walkers
