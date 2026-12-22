"""The Runner's signature hair: the one place it is defined.

Used by scene.py (every video) and avatar.py (the channel avatar), so the
character always looks the same. Modelled here from scratch: chunky,
wind-swept wavy locks in striped browns, a playful nod to the "bacon hair"
meme. It is not based on, traced from or shaped like any game's hair item.

The rest of the character is fixed too: smooth grey athletic mannequin,
no facial features, plain shorts and shoes, no kits, badges or names.
Pure numpy; no Blender in this file.
"""
import numpy as np

DARK, MID, LIGHT = (.042, .017, .009), (.125, .050, .021), (.265, .118, .046)
COLORS = [DARK, MID, LIGHT]

def _ease(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def hair(center, radii):
    """→ (vertices, quads, colour index per face), in the head's rest space.

    Positions on the head: phi = ear to ear (0 = middle, + = the figure's
    left), theta = front to back (90 = face, 0 = crown, -90 = back)."""
    c = np.array(center) + [0, .003, 0]; rad = np.array(radii) * [1.0, .93, .985]; V, F, C = [], [], []
    def at(phi, th, lift):
        p, t = np.radians(phi), np.radians(th); d = np.stack([np.sin(p), -np.cos(p) * np.sin(t), np.cos(p) * np.cos(t)], -1)
        n = d / rad; n /= np.linalg.norm(n, axis=-1, keepdims=True); return c + d * rad + n * np.asarray(lift)[..., None], n
    def lock(phi, th, lift, width, height, color, seg=22):
        """One lock: a flattened, finely grooved tube along a path."""
        P, N = at(phi, th, lift); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
        B = np.cross(T, N); B /= np.linalg.norm(B, axis=1, keepdims=True); N = np.cross(B, T); a = 2 * np.pi * np.arange(seg) / seg
        g = 1 + .055 * np.cos(6 * a); base = len(V)
        for i in range(len(P)):
            for k in range(seg): V.append(P[i] + B[i] * np.cos(a[k]) * width[i] * g[k] + N[i] * np.sin(a[k]) * height[i] * g[k])
        for i in range(len(P) - 1):
            for k in range(seg): F.append((base + i * seg + k, base + i * seg + (k + 1) % seg, base + (i + 1) * seg + (k + 1) % seg, base + (i + 1) * seg + k)); C.append(color)
    # Skull cap, so no grey shows between locks.
    ph = np.linspace(-84, 84, 33); base = len(V); pp, u = np.meshgrid(ph, np.linspace(0, 1, 41)); q = (np.abs(pp) / 84) ** 2; g, _ = at(pp, (47 - 14 * q) * (1 - u) + (-108 + 62 * q) * u, np.full((41, 33), .005)); V += list(g.reshape(-1, 3))
    F += [(base + i * 33 + k, base + i * 33 + k + 1, base + (i + 1) * 33 + k + 1, base + (i + 1) * 33 + k) for i in range(40) for k in range(32)]; C += [0] * 1280

    s = np.linspace(0, 1, 46)
    # Swept back over the head: broad wavy locks, striped dark / light.
    lanes = [(-72, 1), (-54, 2), (-37, 0), (-20, 2), (-2, 1), (16, 2), (33, 0), (50, 2), (68, 1)]
    for i, (phi, col) in enumerate(lanes):
        e = abs(phi) / 74; end = -128 + 26 * e ** 3 + 7 * (i % 2); start = 56 - 12 * e
        wave = (8.5 - 5.5 * e) * np.sin(2 * np.pi * (1.55 * s + .07 * i)) * _ease(0, .15, s)
        lift = .013 + (.021 - .016 * e) * np.exp(-((s - .14) / .15) ** 2) + .0045 * np.sin(2 * np.pi * (2.3 * s + .31 * i)) + .034 * _ease(.80, 1, s)
        body = np.sqrt(np.clip(s / .07, 0, 1)) * (1 - _ease(.70, 1, s) * .94)
        lock(phi + wave, start + (end - start) * s, lift, .0225 * (1 - .42 * e ** 3) * body, .0165 * (1 - .42 * e ** 3) * body, col)
    # Narrow ridges riding on top, in the opposite tone: the "stripes".
    for i, (phi, col) in enumerate([(-65, 0), (-47, 0), (-29, 2), (-11, 0), (7, 0), (25, 2), (43, 0), (61, 0)]):
        e = abs(phi) / 74; q = np.linspace(.03, .93, 46); start, end = 54 - 12 * e, -120 + 12 * e
        wave = (8.5 - 5.5 * e) * np.sin(2 * np.pi * (1.55 * q + .07 * (i + .5))) * _ease(0, .15, q)
        lift = .021 + (.021 - .016 * e) * np.exp(-((q - .14) / .15) ** 2) + .022 * _ease(.84, 1, q)
        body = np.sqrt(np.clip(s / .08, 0, 1)) * (1 - _ease(.70, 1, s) * .95); lock(phi + wave, start + (end - start) * q, lift, .0105 * (1 - .3 * e) * body, .0105 * (1 - .3 * e) * body, col)
    # Fringe: four chunky locks flicked across the forehead to one side.
    for phi, to, drop, col, w in ((-30, -47, 70, 2, .017), (-12, -31, 77, 0, .019), (8, -8, 80, 2, .020), (27, 17, 74, 1, .018)):
        body = np.sqrt(np.clip(s / .12, 0, 1)) * (1 - _ease(.42, 1, s) * .95)
        lock(phi + (to - phi) * s ** 1.4 + 5 * np.sin(2 * np.pi * 1.1 * s), 30 + (drop - 30) * s, .024 + .012 * np.sin(np.pi * s) + .016 * _ease(.72, 1, s) - .010 * _ease(.3, .7, s), w * body, .0135 * body, col)
    return np.array(V), F, C
