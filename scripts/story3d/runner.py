"""The Runner's look: the one place it is defined.

The standard Runner has NO hair (HAIR = False). The striped hair below is
kept as an option; switching it on changes every video and the avatar.

Used by scene.py (every video) and avatar.py (the channel avatar), so the
character always looks the same. Modelled here from scratch: broad, wavy,
wind-swept ribbons with lengthwise golden-brown stripes, a playful nod to
the "bacon hair" meme. Our own design: rippled, round-ended ribbons swept
back from a side-flicked fringe. Never copy, trace or import a game's hair
item (Roblox's included), nor its avatar body, logo or name.

The rest of the character is fixed too: smooth grey athletic mannequin,
no facial features, plain shorts and shoes, no kits, badges or names.
Pure numpy; no Blender in this file.
"""
import numpy as np

HAIR = False
GREY, SHORTS, SHOES = (.235, .245, .255), (.036, .040, .043), (.62, .61, .57)   # linear RGB, the same in every video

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
        body = np.sqrt(np.clip(s / .06, 0, 1)) * (1 - (1 - tip) * _ease(.45, 1, s)) * np.sqrt(np.clip(1 - np.clip((s - .93) / .07, 0, 1) ** 2, 0, 1))
        x = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8; y = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .8; base = len(V)
        for i in range(len(P)):
            w = width * body[i]; h = thick * min(1, body[i] * 1.6)
            for k in range(seg):
                V.append(P[i] + B[i] * x[k] * w + N[i] * (y[k] * h - .30 * w * x[k] ** 2))
                # Stripes run the length of the strip and wander a little.
                q = x[k] + .10 * np.sin(5.2 * s[i] + seed * 2.1); T.append(np.clip(.52 + .34 * np.sin(2 * np.pi * (1.05 * q + .37 * seed)) + .26 * np.sin(2 * np.pi * (2.3 * q + .61 * seed)), 0, 1))
        for i in range(len(P) - 1):
            for k in range(seg): F.append((base + i * seg + k, base + i * seg + (k + 1) % seg, base + (i + 1) * seg + (k + 1) % seg, base + (i + 1) * seg + k))
    # Skull cap, so no grey shows between ribbons.
    ph = np.linspace(-84, 84, 33); pp, u = np.meshgrid(ph, np.linspace(0, 1, 41)); q = (np.abs(pp) / 84) ** 2
    g, _ = at(pp, (47 - 14 * q) * (1 - u) + (-108 + 62 * q) * u, np.full((41, 33), .005)); V += list(g.reshape(-1, 3)); T += [.12] * len(V)
    F += [(i * 33 + k, i * 33 + k + 1, (i + 1) * 33 + k + 1, (i + 1) * 33 + k) for i in range(40) for k in range(32)]

    # Swept back over the head: two layers of rippled ribbons.
    ripple = lambda i, k: k * np.sin(2 * np.pi * (2.6 * s + .29 * i))
    for i, phi in enumerate((-70, -48, -25, 0, 25, 48, 69)):
        e = abs(phi) / 70; wave = (7 - 4 * e) * np.sin(2 * np.pi * (1.5 * s + .13 * i)) * _ease(0, .15, s)
        lift = .011 + (.016 - .011 * e) * np.exp(-((s - .15) / .16) ** 2) + ripple(i, .0035) + .020 * _ease(.80, 1, s)
        ribbon(phi + wave, 52 - 10 * e + (-172 + 34 * e ** 3 + 9 * (i % 2)) * s, lift, .0330 * (1 - .45 * e ** 3), .0062, i, tip=.70)
    for i, phi in enumerate((-33, 0, 33)):
        e = abs(phi) / 70; wave = 8 * np.sin(2 * np.pi * (1.4 * s + .21 * i + .3)) * _ease(0, .15, s)
        lift = .021 + (.017 - .010 * e) * np.exp(-((s - .16) / .17) ** 2) + ripple(i + 3, .004) + .024 * _ease(.76, 1, s)
        ribbon(phi + wave, 46 - 8 * e - (138 - 14 * (i % 2)) * s, lift, .0290, .0060, i + 9, tip=.70)
    # Fringe: ribbons flicked across the forehead to one side.
    for i, (phi, to, drop, w) in enumerate(((-30, -60, 74, .026), (-6, -31, 86, .029), (20, 3, 77, .030), (42, 40, 90, .027))):
        ribbon(phi + (to - phi) * s ** 1.3 + 4.5 * np.sin(2 * np.pi * 1.15 * s + i), 16 + (drop - 16) * s,
               .027 + .013 * np.sin(np.pi * s) + .013 * _ease(.70, 1, s) - .012 * _ease(.35, .7, s) + ripple(i, .0022), w, .0060, i + 20, tip=.72)
    return np.array(V), F, T
