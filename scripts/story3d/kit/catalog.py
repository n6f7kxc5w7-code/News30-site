"""Writes catalog.json: every name of the asset library, for the templates
(blocks.mjs, registry.mjs), and checks every set while doing it.

    python -m kit.catalog            all sets, about 5 s each
    python -m kit.catalog --names    only the names, keeps what is known of the sets
"""
import json, os, sys
import bpy
from .core import *
from . import core, people, moves, stage
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalog.json")
if __name__ == "__main__":
    import outfits; old_ = json.load(open(P))["sets"] if os.path.exists(P) else {}; sets_ = {}
    for n, s in SETS.items():
        if "--names" in sys.argv and n in old_: sets_[n] = old_[n]; continue
        k, sc, cam = stage.build(n, runner=True); bad = stage.check(k, sc, cam); [print("!", n + ":", b) for b in bad]
        sets_[n] = dict(group=s["group"], indoor=s["indoor"], outfit=s["outfit"], moves=[s["move"], *s["also"]], cameras=[c[0] for c in k.cams], life=k.living)
        for m in sets_[n]["moves"]: assert m in moves.MOVES, (n, m)
        assert s["outfit"] in outfits.LOOKS, (n, s["outfit"]); print(n, len(k.living), flush=True)
    out = dict(sets=sets_, props={g: sorted(n for n, p in PROPS.items() if p["group"] == g) for g in sorted({p["group"] for p in PROPS.values()})}, outfits=list(outfits.LOOKS), moves=sorted(moves.MOVES), people=sorted(people.STYLES), screens=list(SCREENS))
    out["props"] = {n: g for g, l in out["props"].items() for n in l}; json.dump(out, open(P, "w"), indent=1); print(len(sets_), "sets,", len(PROPS), "props,", len(out["outfits"]), "outfits,", len(out["moves"]), "movements,", len(out["people"]), "kinds of people")
