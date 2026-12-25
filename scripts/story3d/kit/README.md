# The 3D asset library

Sets, props, people, outfits and movements for the "Story behind the headline"
videos, so a new template only has to name what it needs. Everything is
modelled in code from simple shapes: no downloads, no real people, brands,
teams or buildings. Real size, metres.

| File | What |
| --- | --- |
| `core.py` | Toolbox: shared materials (`M("wood")`, `"glow:amber:4"`), screens, `Mold` (one mesh per prop), `Kit` (a set: put things in it, make them move, light it, film it) |
| `props_*.py` | `@prop("laptop", "tech")` |
| `sets_*.py` | `@place("press room", "sports", outfit, move)` |
| `../outfits_work.py` | The Runner's work clothes: doctor, scientist, astronaut, builder, pilot, judge, chef, student, boxer, swimmer, winter, racer. `python -m kit.wardrobe out doctor` takes their picture |
| `people.py` | Low-poly background people: 31 kinds, varied skin, hair, clothes and height. They share the Runner's skeleton |
| `moves.py` | `@move("wave", 1.2)`: movements for both the Runner and the people |
| `stage.py` | Lights, dresses, checks and films one set |
| `catalog.json` | All names, written by `python -m kit.catalog`. `blocks.mjs` and `registry.mjs` read it, so a typo in a template stops at once |

## Use it in a template

```json
"environments": ["press room", "grid lab"], "place": "press room", "light": "day",
"outfit": "office", "moves": ["talk", "point"], "shots": { "scene": "what this shot is for" }
```

`scene` films the set with its three cameras in turn, while the Runner does the
next movement. In a library set, use `scene` (and any shot in the grid lab); the
older place shots expect the older places. The Runner's look never changes.

## Look at a set

    pip install bpy==5.3.1 numpy
    cd scripts/story3d
    python -m kit.stage "press room" out still     # day and night
    python -m kit.stage "press room" out clip      # 3 s, one per camera
    python -m kit.stage "press room" out check     # no picture

## Useful when building one

- `k.terrain("moon", craters())` and `dunes()`: uneven ground, flat around the
  Runner. It returns a function that gives the height at a spot
- `k.star.update(hold="tennis racket", ride="skis")`: what he holds, what is
  under his feet
- `k.star.update(hold="box", hand="both")`: carried in front of him on both hands
- `k.put("window wall", …)`: big windows in the "window" glass, which has no
  reflections of lamps
- `custom("name", make)`: a material only this set has
- `k.along(things, path, speed)`: traffic; `k.walkers(path, 4)`: people walking
- `k.put("earth", …, k=200, sun=…)`: planets are 1 m balls, `k` makes them big

## Every set must

- have a foreground, a middle and a background, by day and by night
- have at least 5 moving details and exactly 3 camera moves
- pass `check`: nothing floating or sunk, no props inside each other, no camera
  or Runner inside something
- show no readable word, number, logo or real product

## How stories get their set

`../cast.mjs` holds the words that lead to each set. A new set needs a line there (it stops otherwise), and a template must allow it in its `sets` block. `k.focus` is where a label points inside a body set, `k.board` where the price board hangs, `k.opts` what the open ground must keep free.
