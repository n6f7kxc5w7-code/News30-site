"""The Runner's look: the one place it is defined.

Used by scene.py (every video) and avatar.py (the channel avatar), so the
character always looks the same. Modelled here from scratch: broad, wavy,
wind-swept ribbons with lengthwise golden-brown stripes, a playful nod to
the "bacon hair" meme. Our own design: rippled, round-ended ribbons swept
back from a side-flicked fringe. Never copy, trace or import a game's hair
item (Roblox's included), nor its avatar body, logo or name.

The rest of the character is fixed too: smooth grey athletic mannequin,
no facial features. Clothes and places change with the topic (outfits.py,
places.py), always generic: no real kits, badges, names or numbers.
Pure numpy; no Blender in this file.
"""
import numpy as np

HAIR = True
GREY = (.235, .245, .255)   # linear RGB, the same in every video

# Stripe colours, from the dark to the light side of a stripe.
STRIPES = [(0.0, (.034, .010, .004)), (.40, (.105, .034, .008)), (.74, (.245, .098, .020)), (1.0, (.430, .205, .050))]

def _ease(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def hair(center, radii):
    """→ (vertices, faces, stripe tone 0-1 per vertex), in the head's rest space.

    Positions on the head: phi = ear to ear (0 = middle, + = the figure's
    left), theta = front to back (90 = face, 0 = crown, -90 = back)."""
    c = np.array(center) + [0, .003, 0]; rad = np.array(radii) * [1.0, .93, .985]; V, F, T = [], [], []
    s = np.linspace(0, 1, 60)
    def at(phi, th, lift):
        p, t = np.radians(phi), np.radians(th); d = np.stack([np.sin(p), -np.cos(p) * np.sin(t), np.cos(p) * np.cos(t)], -1)
        n = d / rad; n /= np.linalg.norm(n, axis=-1, keepdims=True); return c + d * rad + n * np.asarray(lift)[..., None], n
    def ribbon(phi, th, lift, width, thick, seed, tip=.55, seg=40):
        """A flat strip along a path, slightly domed, with a rounded end.
        tip = how wide it still is just before the end."""
        P, N = at(phi, th, lift); D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True)
        B = np.cross(D, N); B /= np.linalg.norm(B, axis=1, keepdims=True); N = np.cross(B, D); a = 2 * np.pi * np.arange(seg) / seg
        body = np.sqrt(np.clip(s / .06, 0, 1)) * (1 - (1 - tip) * _ease(.45, 1, s)) * np.sqrt(np.clip(1 - np.clip((s - .975) / .025, 0, 1) ** 2, 0, 1))
        x = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8; y = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .8; base = len(V)
        for i in range(len(P)):
            w = width * body[i]; h = thick * min(1, body[i] * 1.6)
            for k in range(seg):
                V.append(P[i] + B[i] * x[k] * w + N[i] * (y[k] * h - .30 * w * x[k] ** 2))
                # Stripes run the length of the strip and wander a little.
                q = x[k] + .07 * np.sin(4.2 * s[i] + seed * 2.1); T.append(np.clip(.50 + .30 * np.sin(2 * np.pi * (1.35 * q + .37 * seed)) + .30 * np.sin(2 * np.pi * (2.9 * q + .61 * seed)), 0, 1))
        for i in range(len(P) - 1):
            for k in range(seg): F.append((base + i * seg + k, base + i * seg + (k + 1) % seg, base + (i + 1) * seg + (k + 1) % seg, base + (i + 1) * seg + k))
    # Skull cap, so no grey shows between ribbons.
    ph = np.linspace(-84, 84, 33); pp, u = np.meshgrid(ph, np.linspace(0, 1, 41)); q = (np.abs(pp) / 84) ** 2
    g, _ = at(pp, (47 - 14 * q) * (1 - u) + (-108 + 62 * q) * u, np.full((41, 33), .005)); V += list(g.reshape(-1, 3)); T += [.12] * len(V)
    F += [(i * 33 + k, i * 33 + k + 1, (i + 1) * 33 + k + 1, (i + 1) * 33 + k) for i in range(40) for k in range(32)]

    # Broad ribbons falling from the crown: back, sides, then a second,
    # looser layer on top. Few and chunky, with blunt ends.
    ripple = lambda i, k: k * np.sin(2 * np.pi * (1.7 * s + .29 * i))
    for i, phi in enumerate((-72, -44, -15, 15, 44, 72)):
        e = abs(phi) / 72; wave = 5 * np.sin(2 * np.pi * (1.1 * s + .17 * i)) * _ease(0, .2, s)
        ribbon(phi + wave, 44 - 8 * e + (-158 + 26 * e ** 3 + 10 * (i % 2)) * s, .012 + .012 * np.exp(-((s - .2) / .2) ** 2) + ripple(i, .003) + .022 * _ease(.80, 1, s), .044 * (1 - .30 * e ** 3), .0075, i, tip=.86)
    for i, phi in enumerate((-38, 2, 40)):
        wave = 7 * np.sin(2 * np.pi * (1.0 * s + .31 * i + .3)) * _ease(0, .2, s)
        ribbon(phi + wave, 40 - 7 * abs(phi) / 70 - (120 - 16 * (i % 2)) * s, .025 + .012 * np.exp(-((s - .2) / .2) ** 2) + ripple(i + 3, .0035) + .026 * _ease(.76, 1, s), .038, .0075, i + 9, tip=.84)
    # Sides: over the ears.
    for i, sg in enumerate((-1, 1)):
        ribbon(sg * (30 + 74 * s ** .9), 14 + 10 * np.sin(np.pi * s) + 4 * sg, .024 + .010 * np.sin(np.pi * s) + ripple(i + 5, .002) + .010 * _ease(.8, 1, s), .040, .0075, i + 15, tip=.88)
    # Fringe: three wide locks flicked to one side, and a short one back.
    for i, (phi, to, drop, w) in enumerate(((-14, -52, 80, .036), (8, -14, 92, .038), (30, 34, 84, .036))):
        ribbon(phi + (to - phi) * s ** 1.3 + 3 * np.sin(2 * np.pi * .9 * s + i), 12 + (drop - 12) * s,
               .031 + .014 * np.sin(np.pi * s) + .014 * _ease(.70, 1, s) - .012 * _ease(.35, .7, s) + ripple(i, .0018), w, .0075, i + 20, tip=.84)
    ribbon(-4 + 20 * s, 34 - 46 * s, .036 + .030 * np.sin(np.pi * .75 * s), .024, .0070, 31, tip=.80)
    return np.array(V), F, T
