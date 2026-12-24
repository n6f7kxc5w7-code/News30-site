"""Plain bystanders for the crowd shots: the same mannequin, no hair, few
faces, frozen in a handful of standing poses, in muted plain clothes."""
import numpy as np
import bpy
from bl import *
import motion as M

SHIRTS = ("#2C7A84", "#C9C3B6", "#5B6B70", "#D9A45A", "#17454D", "#A8574A", "#8A9698", "#3A4E55")
def people(D, B):
    m = bpy.data.materials.new("bystander"); nt = nodes(m); r = add(nt, "ShaderNodeObjectInfo").outputs["Random"]; z = add(nt, "ShaderNodeAttribute", attribute_name="zone").outputs["Fac"]; ramp = add(nt, "ShaderNodeValToRGB", {0: r}); c = ramp.color_ramp; c.interpolation = "CONSTANT"
    while len(c.elements) < len(SHIRTS): c.elements.new(.5)
    for i, (e, h) in enumerate(zip(c.elements, SHIRTS)): e.position = i / len(SHIRTS); e.color = (*srgb(h), 1)
    mix = lambda k, a, b: add(nt, "ShaderNodeMix", {0: k, 6: a, 7: b}, data_type="RGBA").outputs[2]; legs = mix(math_(nt, "FRACT", math_(nt, "MULTIPLY", r, 7.3)), (*srgb("#1B2A33"), 1), (*srgb("#4A5358"), 1)); col = mix(math_(nt, "GREATER_THAN", z, .5), (.235, .245, .255, 1), ramp.outputs[0]); col = mix(math_(nt, "GREATER_THAN", z, 1.5), col, legs)
    add(nt, "ShaderNodeOutputMaterial", {"Surface": add(nt, "ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": .8}).outputs[0]})
    V = np.array(D["body"]["v"]); F = D["body"]["f"]; W = D["weights"]["body"]; names = D["weights"]["names"]; n = len(V); J = np.zeros((n, 4), int); K = np.zeros((n, 4))
    for i, l in enumerate(W):
        for j, (b, w) in enumerate(sorted(l, key=lambda q: -q[1])[:4]): J[i, j] = b; K[i, j] = w
    K /= K.sum(1, keepdims=True); arm = sum(K[:, j] * np.array([names[b].startswith(("upperarm", "lowerarm", "wrist", "finger", "meta")) for b in J[:, j]]) for j in range(4)); low = np.array([names[b].startswith(("lowerarm02", "wrist", "finger", "meta")) for b in J[:, 0]]); zone = np.where(V[:, 2] < .10, 2, np.where((V[:, 2] < .60) & ~low, 1, 0)); zone = np.where((arm > .5) & ~low, 1, np.where(arm > .5, 0, zone))
    (hx, hy, hz), (rx, ry, rz) = D["head"]; out = []
    poses = [dict(), dict(chest_yaw=12, head=8, shR=22, elR=96, saR=6), dict(shR=30, elR=105, shL=30, elL=105, saR=2, saL=2, chest_yaw=0), dict(head=-10, hipL=8, kneeL=10, ankleL=2), dict(chest_yaw=-16, side=4, shL=-8, elL=40, saL=26)]
    for q in poses:
        f = B.fk({**M.STAND, **q}); gz = -min(p[:, 2].min() for p in B.soles(f).values()); P = np.zeros((n, 3))
        for b in np.unique(J): R, p = f[names[b]]; h = B.b[names[b]]["h"]; P += ((V - h) @ R.T + p) * (K * (J == b)).sum(1)[:, None]
        R, p = f["head"]; h = B.b["head"]["h"]; e, ef = [], []
        for i in range(13):
            for j in range(16): a, b = np.pi * i / 12, 2 * np.pi * j / 16; k = 1 - .20 * np.clip((np.cos(a) + .1) / 1.1, 0, 1); e.append(((np.array([hx + rx * k * np.sin(a) * np.cos(b), hy + ry * .92 * k * np.sin(a) * np.sin(b), hz - rz * .98 * np.cos(a)]) - h) @ R.T + p))
        ef = [(n + i * 16 + j, n + i * 16 + (j + 1) % 16, n + (i + 1) * 16 + (j + 1) % 16, n + (i + 1) * 16 + j) for i in range(12) for j in range(16)]
        o = mesh_obj("by", np.vstack([P, np.array(e)]) + [0, 0, gz], [tuple(x) for x in F] + ef, [m]); at = o.data.attributes.new("zone", "FLOAT", "POINT"); at.data.foreach_set("value", np.concatenate([zone, np.zeros(len(e))]).astype(float))
        d = o.modifiers.new("d", "DECIMATE"); d.ratio = .16; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); bpy.data.objects.remove(o); out.append(me)
    return out
