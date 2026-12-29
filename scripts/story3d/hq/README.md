# The high-quality renders

Two hero videos, staged, acted and filmed by hand: `ankle.py` (sport) and `rocket.py` (not sport). They are the standard the other sets and movements will be brought up to. **Only on the working branch, not used by the daily video.** No Gemini, no Fish, no upload: voice and timing are saved in `stories/<video>/`.

## What is where

| File | What it does |
| --- | --- |
| `ankle.py`, `rocket.py` | One function per shot: scene, performance, camera, light. `WEIGHT` = how slow a frame of each shot is |
| `moves.py`, `rig.py` | Performances as keys in real seconds; planted feet and hands, hips that carry the weight, springs that make chest, head and hands arrive late |
| `actor.py` | The Runner and the background people: cloth, hair and skin, worked out for every frame. His design comes from `scene.py` and never changes |
| `folk.py` | What background people do, each from its own seed, so nobody moves in sync |
| `stadium.py`, `locker.py`, `lab.py`, `pad.py` | The sets |
| `mat.py`, `build.py` | Surfaces with wear, dirt, damp and rounded edges; many parts in few objects |
| `foot.py` | The ankle from the inside |
| `fx.py`, `film.py` | Soil, sparks, steam; camera with ease and hand-held life, haze, film look |
| `shoot.py` | Draws the frames |

## Rendering

- **At home:** `python shoot.py ankle stories/ankle/timeline.json out "412,452" 50 24 .05` draws single frames at half size. The first frame of a stadium shot takes about 3 minutes to build.
- **On GitHub:** a push that changes `run.json` starts `hq.yml`. `parts` is 12 at most: the account runs 20 jobs at once and the daily video needs 15. A job stops itself before the 6-hour limit; put that run's id in `run` to go on with its frames.
- 64 samples at noise .02 look the same as 160 at .008. `transparent_max_bounces` must stay high (160), or steam gets torn edges.

## Rules learnt the hard way

- **Measure, don't guess.** Do the feet stay, do hands land where they should, does a seated figure touch the ground? He once sat 6 cm above the grass and it only showed as "something is off".
- **Watch the frames in order** and list the ten weakest things. Each round found faults that single stills had hidden.
- The caption sits at about 67 % of the height, the card between 9 % and 24 % (43 % for recovery times). Keep the action between them.
- Slow motion is more moments, never stretched frames (`ramp()`).
- A garment that folds double can show its inside: trace the point with a ray before changing the light.
- No motion capture: the free libraries we can reach are not CC0. Everything is keyed by hand.

## Colours

`vivid.py` changes a finished scene: Khronos PBR Neutral, a hero colour for the place, lamps in opposite colours, blue x-rays. A video opens at strength 3 and ends at strength 1 (`strength()` in `../look.py`). A film file names its places in `WHERE`; a new place needs a line in `PLACE`. `HQ_VIVID=0` = the old look.
