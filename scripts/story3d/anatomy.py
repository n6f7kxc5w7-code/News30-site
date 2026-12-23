"""Stylised leg anatomy for the x-ray shots: simple tapered shapes, not a
medical model and never gory. Points are in the hanging frame of the RIGHT
thigh or shank: -x = outer side, +y = back, -z = down; L = bone length."""
import numpy as np

def bez(a, b, c, n=26):
    a, b, c = map(np.array, (a, b, c)); t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t ** 2 * c
def belly(r, peak=.45, lo=.22, n=26): return [r * (lo + (1 - lo) * np.sin(np.pi * (t ** (np.log(.5) / np.log(peak)))) ** 1.15) for t in np.linspace(0, 1, n)]

# name: (segment, group, path, radii, flatness, tissue)
def parts(Lt, Ls):
    T, S = "thigh", "shank"; m = "muscle"; t = "tendon"
    return {
        "biceps_femoris":   (T, "hamstring", bez((.012, .040, -.045), (-.030, .086, -Lt * .5), (-.042, .030, -Lt * 1.03)), belly(.0275), .86, m),
        "semitendinosus":   (T, "hamstring", bez((.020, .044, -.045), (.022, .088, -Lt * .52), (.036, .034, -Lt * 1.04)), belly(.0225), .86, m),
        "semimembranosus":  (T, "hamstring", bez((.026, .036, -.050), (.046, .066, -Lt * .55), (.044, .024, -Lt * 1.02)), belly(.0205), .86, m),
        "rectus_femoris":   (T, "quadriceps", bez((-.004, -.030, -.020), (-.006, -.088, -Lt * .48), (0, -.040, -Lt * .93)), belly(.0250, .42), .8, m),
        "vastus_lateralis": (T, "quadriceps", bez((-.030, -.004, -.060), (-.066, -.044, -Lt * .55), (-.018, -.038, -Lt * .95)), belly(.0255, .5), .8, m),
        "vastus_medialis":  (T, "quadriceps", bez((.012, -.022, -Lt * .30), (.050, -.054, -Lt * .72), (.016, -.038, -Lt * .97)), belly(.0240, .62), .8, m),
        "adductor":         (T, "groin", bez((.062, .000, -.015), (.052, .010, -Lt * .35), (.010, .008, -Lt * .72)), belly(.0245, .38), .8, m),
        "gastrocnemius_l":  (S, "calf", bez((-.022, .026, .012), (-.034, .066, -Ls * .24), (-.004, .040, -Ls * .54)), belly(.0245, .42), .85, m),
        "gastrocnemius_m":  (S, "calf", bez((.022, .026, .012), (.032, .068, -Ls * .26), (.004, .040, -Ls * .57)), belly(.0255, .42), .85, m),
        "tibialis":         (S, "shin", bez((-.018, -.016, -.040), (-.036, -.034, -Ls * .35), (.004, -.026, -Ls * .92)), belly(.0145, .35), .85, m),
        "achilles":         (S, "achilles", bez((0, .040, -Ls * .50), (0, .044, -Ls * .75), (0, .050, -Ls * 1.02)), [.0125 - .0055 * np.sin(np.pi * u) + .001 * u for u in np.linspace(0, 1, 26)], .55, t),
        "patellar":         (S, "knee", bez((0, -.036, .040), (0, -.042, 0), (0, -.030, -.055)), [.0095] * 26, .5, t),
        "lig_lateral":      (S, "knee", bez((-.031, .000, .026), (-.040, .002, -.005), (-.031, .004, -.042)), [.0074] * 26, .6, t),
        "lig_medial":       (S, "knee", bez((.031, .000, .026), (.040, .002, -.008), (.029, .000, -.055)), [.0078] * 26, .6, t),
        "lig_cross":        (S, "knee", bez((-.012, .012, .020), (0, 0, -.002), (.010, -.014, -.024)), [.0080] * 26, .8, t),
        # ACL stories: that one ligament is the hot part, a bit thicker so it
        # reads on a phone; the one crossing behind it stays healthy.
        "lig_acl":          (S, "acl", bez((-.013, .004, .026), (0, -.010, -.002), (.010, -.017, -.026)), [.0122 - .0026 * np.sin(np.pi * u) for u in np.linspace(0, 1, 26)], .8, t),
        "lig_pcl":          (S, "pcl", bez((.011, -.004, .020), (.004, .012, -.002), (-.004, .024, -.028)), [.0080] * 26, .8, t),
        "lig_ankle_front":  (S, "ankle", bez((-.026, .000, -Ls * .965), (-.034, -.018, -Ls * .995), (-.022, -.036, -Ls * 1.015)), [.0074] * 26, .6, t),
        "lig_ankle_mid":    (S, "ankle", bez((-.026, .006, -Ls * .965), (-.037, .012, -Ls * 1.01), (-.028, .022, -Ls * 1.07)), [.0074] * 26, .6, t),
        "lig_ankle_back":   (S, "ankle", bez((-.024, .010, -Ls * .965), (-.022, .030, -Ls * .99), (-.006, .040, -Ls * 1.00)), [.0066] * 26, .6, t),
    }

def shown(name, group, target):
    """The ACL sits deep in the joint: leave out what would hide it."""
    if target == "acl": return name not in ("patellar", "lig_cross")
    return group not in ("acl", "pcl")

# Where the camera looks (segment, point) and from which side:
# azimuth 0 = the runner's right, 90 = from behind, -90 = from the front.
def focus(target, Lt, Ls):
    return {"hamstring": ("thigh", (0, .045, -Lt * .52), 45), "quadriceps": ("thigh", (-.01, -.05, -Lt * .55), -42), "groin": ("thigh", (.045, 0, -Lt * .28), -72),
            "calf": ("shank", (0, .048, -Ls * .30), 52), "achilles": ("shank", (0, .046, -Ls * .80), 48), "knee": ("shank", (0, -.01, -.005), -40), "acl": ("shank", (0, -.004, -.004), -66), "ankle": ("shank", (-.030, .004, -Ls * .99), 4)}[target]
# How close the x-ray camera goes: small parts need a tighter shot.
CLOSER = {"knee": .66, "acl": .27, "ankle": .55, "achilles": .80, "calf": .90}
LABEL = {"hamstring": "Hamstring", "quadriceps": "Quad", "groin": "Groin", "calf": "Calf", "achilles": "Achilles tendon", "knee": "Knee ligaments", "acl": "ACL", "ankle": "Ankle ligaments"}
