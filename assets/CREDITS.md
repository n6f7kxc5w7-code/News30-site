# Assets used in the 3D videos

Everything here may be used, changed and shared freely (CC0 1.0, public domain).

| File | What | From |
| --- | --- | --- |
| `hdri/night.exr`, `hdri/studio.exr` | 512 px room light, only for reflections | [Poly Haven](https://polyhaven.com/hdris) (CC0), as packed in the npm package `@pmndrs/assets` 1.7.0 (CC0) |
| `hdri/dusk.exr`, `hdri/dusk-sky.jpg` | Evening sky; only the part over the sea, mirrored, so no real place shows | [Poly Haven](https://polyhaven.com/a/the_sky_is_on_fire) "The Sky Is On Fire" (CC0) |
| `pbr/` concrete, slab, plaster, brick, leather, linen, terrazzo, wool, oak | Scanned surfaces, 512 px, relief rebuilt by us | [Poly Haven](https://polyhaven.com/textures) (CC0), as packed in the npm package `fitout-assets` 1.2.0 |
| `pbr/` mossground, soil, planks, rock | Scanned surfaces, 1024 px, relief rebuilt by us | [Poly Haven](https://polyhaven.com/textures) (CC0), as packed in the npm package `aframe-enviropacks` 0.10.0 |
| `pbr/` brushed, worn | Scanned metal | [ambientCG](https://ambientcg.com/) Metal009 and Metal035 (CC0) |
| `sfx/` | Sound effects | See [`sfx/CREDITS.md`](sfx/CREDITS.md) (all CC0) |
| `../scripts/story3d/kit/land.png` | Where there is land on a world map, drawn by us from 1:110m coastlines | [Natural Earth](https://www.naturalearthdata.com/) (public domain), as packed in the npm package `world-atlas` 2.0.2 (ISC) |
| `../scripts/story3d/assets/mannequin.json.gz` | Base body of the Runner | MakeHuman (CC0), reshaped by us |
| `../scripts/story3d/assets/people/` | 12 generic background people (invented, not anyone real), with clothes and hair; anything like a logo painted out by us | MakeHuman core assets and community asset packs (CC0; Data Collection AB, Joel Palmius, Jonas Hauquier, Margaret Toigo, Elvaerwyn, culturalibre and others), as packed in the npm package `ara3d-data` 1.4.0 |

Made by us in code, with no outside files: the Runner's hair and outfits, the
stadiums, crowd, floodlights, flags and scoreboard, grass and dirt, the grid
lab, the anatomy, the props and the music. No real clubs, logos or sponsors.

The asset library in `scripts/story3d/kit/` (sets, props, background people,
movements, outfits, screens) is also made by us in code: no downloaded models,
textures or motion data. It only uses the two room lights, the base body and
the coastlines from the table above.

The high-quality layer in `scripts/story3d/hq/` is made by us in code too: the
movement (every pose written by hand, no motion capture), hand and foot
contact, cloth and hair movement, the foot with its bones and ligaments, the
stadium, grass, crowd, scoreboard and advertising boards, the anatomy lab, the
locker room, helmets, caps, hard hats and vests, the launch pad, the rocket
and its engines, the land around it, gulls, steam, fire, dust and sparks.
Every name on a board, a wall or the rocket is invented or our own. Its
surfaces use the scans and skies from the table above; its background people
are the invented ones from `scripts/story3d/assets/people/`.


## Stand-in voice for test renders (`fixtures/voice/`)

Recorded by us with [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (Apache 2.0, voice `am_michael`), which runs offline. The model itself is not in this repository. Only test renders use these takes; real videos use the channel's own voice.
