# mannequin.json.gz

Generic grey mannequin for the 3D story templates, made by
`../build-mannequin.py` from the MakeHuman base mesh, body targets, default
skeleton and weights. MakeHuman releases those assets as **CC0** (its
LICENSE.md, section C), so this file can live in a public repo and be used
commercially. None of MakeHuman's program code (AGPL) is used here.

The face, jaw and neck are removed and replaced by plain shapes in
`../scene.py`. The figure is not based on any real person. All movement is
hand-written in `../motion.py`: no motion-capture or Mixamo data.

# the-runner-avatar.jpg

Channel avatar, rendered by `../avatar.py` from the same model, colours and
room as the videos. If the Runner's look changes in `../runner.py`,
re-render it. `the-runner-avatar-hair.jpg` is the earlier version with the
striped hair (our own design), which the videos no longer use.
