# Assets used in the 3D videos

Everything here may be used, changed and shared freely (CC0 1.0, public domain).

| File | What | From |
| --- | --- | --- |
| `hdri/night.exr`, `hdri/studio.exr` | 512 px room light, only for reflections | [Poly Haven](https://polyhaven.com/hdris) (CC0), as packed in the npm package `@pmndrs/assets` 1.7.0 (CC0) |
| `sfx/` | Sound effects | See [`sfx/CREDITS.md`](sfx/CREDITS.md) (all CC0) |
| `../scripts/story3d/kit/land.png` | Where there is land on a world map, drawn by us from 1:110m coastlines | [Natural Earth](https://www.naturalearthdata.com/) (public domain), as packed in the npm package `world-atlas` 2.0.2 (ISC) |
| `../scripts/story3d/assets/mannequin.json.gz` | Base body of the Runner | MakeHuman (CC0), reshaped by us |

Made by us in code, with no outside files: the Runner's hair and outfits, the
stadiums, crowd, floodlights, flags and scoreboard, grass and dirt, the grid
lab, the anatomy, the props and the music. No real clubs, logos or sponsors.

The asset library in `scripts/story3d/kit/` (sets, props, background people,
movements, outfits, screens) is also made by us in code: no downloaded models,
textures or motion data. It only uses the two room lights, the base body and
the coastlines from the table above.


## Stand-in voice for test renders (`fixtures/voice/`)

Recorded by us with [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (Apache 2.0, voice `am_michael`), which runs offline. The model itself is not in this repository. Only test renders use these takes; real videos use the channel's own voice.
