// node scripts/story3d/fixtures/voice.mjs <template> <model.onnx> <voices.bin>
// Records the fixed test script of a template with a free offline stand-in
// voice, once, into fixtures/voice/. Test renders use that take, so they never
// call Fish Audio. Only needed again when the test script changes. Real
// videos never use this voice.
//
// Needs: pip install kokoro-onnx pocketsphinx (PYTHON = that Python), and the
// two model files from github.com/thewh1teagle/kokoro-onnx (release
// model-files-v1.0): kokoro-v1.0.int8.onnx and voices-v1.0.bin.
import fs from "fs/promises";
import os from "os";
import path from "path";
import { execFile } from "child_process";
import { promisify } from "util";
import { createRequire } from "module";
import { fileURLToPath } from "url";
import { settle } from "../library.mjs";
import { align, clean, join, says, spokenText, speedOf, timings } from "../narrate.mjs";
import { writeWav } from "../sound.mjs";

const exec = promisify(execFile), ffmpeg = createRequire(import.meta.url)("ffmpeg-static"), here = path.dirname(fileURLToPath(import.meta.url)), [topic, model, voices] = process.argv.slice(2), py = (...a) => exec(process.env.PYTHON || "python", [path.join(here, "voice.py"), ...a], { maxBuffer: 1 << 26 });
const { script } = JSON.parse(await fs.readFile(path.join(here, topic + ".json"), "utf8")); settle(script); const L = script.lines, dir = await fs.mkdtemp(path.join(os.tmpdir(), "voice-")), list = path.join(dir, "lines.json");
await fs.writeFile(list, JSON.stringify(L.map((l) => ({ say: spokenText(l, false), speed: speedOf(l) })))); await py("say", list, dir, path.resolve(model), path.resolve(voices));
const takes = []; for (let i = 0; i < L.length; i++) { const k = await clean(path.join(dir, i + ".wav")); takes.push(k); await writeWav(path.join(dir, i + "-c.wav"), { L: k.x, R: k.x }); await exec(ffmpeg, ["-y", "-v", "error", "-i", path.join(dir, i + "-c.wav"), "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", path.join(dir, i + "-16k.wav")]); }
console.log((await py("times", list, dir)).stdout.trim()); const wav = path.join(dir, "all.wav"), { at, seconds } = await join(L, takes, wav), times = JSON.parse(await fs.readFile(path.join(dir, "times.json"), "utf8"));
const r = align(L, times.flatMap((q, i) => q.map((w) => ({ w: w.w, a: at[i] + w.a, z: at[i] + w.z })))), out = path.join(here, "voice"); await fs.mkdir(out, { recursive: true });
await exec(ffmpeg, ["-y", "-v", "error", "-i", wav, "-ac", "1", "-c:a", "libopus", "-b:a", "96k", path.join(out, topic + ".ogg")]);
await fs.writeFile(path.join(out, topic + ".json"), JSON.stringify({ said: says(L), by: "Kokoro stand-in voice, only for test renders", seconds, words: timings(L, takes, at, r.words), lines: L.map((l, i) => ({ ...l, at: +at[i].toFixed(3), dur: +takes[i].seconds.toFixed(3) })) }));
console.log(topic + ":", seconds.toFixed(1) + "s,", Math.round(r.matched * 100) + "% of the words timed"); await fs.rm(dir, { recursive: true, force: true });
