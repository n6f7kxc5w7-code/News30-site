// scripts/showcase/render.js
// Turns a format spec (formats.js) into a 1080x1920, 30 fps H.264 MP4:
//   1. ffmpeg extracts each story clip as JPEG frames at the phone size.
//   2. Playwright draws every frame of scene.html with the clip frame in
//      the phone screen. Frames whose content hasn't changed are
//      hard-linked instead of re-captured.
//   3. audio.js synthesises the music + effects bed, ducked 10 dB under
//      the narration windows; ffmpeg mixes it with the stories' own
//      narration, then encodes the frames and muxes the audio.
//   (Compositing the clips in an ffmpeg filter graph instead stalled
//   whenever a clip ended before the video did, so ffmpeg only ever
//   sees a finished frame sequence.)
// Any failure throws; the caller turns that into a red run.

import { execFile } from "child_process";
import { promisify } from "util";
import fs from "fs/promises";
import path from "path";
import { fileURLToPath } from "url";
import { createRequire } from "module";
import { W, H, FPS, PHONE_BIG, PHONE_SMALL } from "./formats.js";
import { writeBed } from "./audio.js";

const execFileAsync = promisify(execFile);
const require = createRequire(import.meta.url);
const SCENE_HTML = fileURLToPath(new URL("./scene.html", import.meta.url));
const FFMPEG_TIMEOUT_MS = 8 * 60 * 1000;

function ffmpegPath() {
  const p = require("ffmpeg-static");
  if (!p) throw new Error("ffmpeg-static has no binary for this platform");
  return p;
}

async function loadPlaywright() {
  try {
    return await import("playwright");
  } catch {
    // Local runs where Playwright is installed globally.
    const g = process.env.PLAYWRIGHT_MODULE;
    if (g) return import(g);
    throw new Error("playwright is not installed (npm install playwright && npx playwright install chromium)");
  }
}

/** Duration (s) and whether the file has an audio stream. */
export async function probe(file) {
  let out = "";
  try {
    await execFileAsync(ffmpegPath(), ["-hide_banner", "-i", file], { maxBuffer: 1 << 20 });
  } catch (e) {
    out = String(e.stderr || "");
  }
  const m = out.match(/Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)/);
  if (!m) throw new Error("could not read the duration of " + path.basename(file));
  return {
    seconds: +m[1] * 3600 + +m[2] * 60 + parseFloat(m[3]),
    hasAudio: /Stream #\d+:\d+.*Audio:/.test(out),
  };
}

/* Each phone clip → JPEG frames at the phone-screen size, 30 fps. */
async function extractClipFrames(spec, videoFiles, workDir) {
  const clips = [];
  for (const [i, c] of spec.clips.entries()) {
    const file = videoFiles[c.storyId];
    if (!file) throw new Error("no video file for story " + c.storyId);
    const dir = path.join(workDir, "clip-" + spec.format + "-" + i);
    await fs.mkdir(dir, { recursive: true });
    const { w, h } = c.rect;
    await execFileAsync(ffmpegPath(), [
      "-hide_banner", "-loglevel", "error", "-y", "-ss", c.from.toFixed(3), "-t", c.dur.toFixed(3), "-i", file,
      "-vf", "scale=" + w + ":" + h + ":force_original_aspect_ratio=increase,crop=" + w + ":" + h + ",fps=" + FPS,
      "-q:v", "3", path.join(dir, "%05d.jpg"),
    ], { maxBuffer: 1 << 24, timeout: FFMPEG_TIMEOUT_MS });
    const n = (await fs.readdir(dir)).filter((f) => f.endsWith(".jpg")).length;
    if (n < Math.floor(c.dur * FPS) - 3) throw new Error("clip " + c.storyId + " gave only " + n + " frames");
    clips.push({ ...c, dir, n });
  }
  return clips;
}

async function renderFrames(spec, clips, framesDir) {
  const pw = await loadPlaywright();
  const chromium = pw.chromium || (pw.default && pw.default.chromium);
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
    const pageErrors = [];
    page.on("pageerror", (e) => pageErrors.push(e.message));
    const cdp = await page.context().newCDPSession(page);

    const SPEC = { page: spec.page, phoneBig: PHONE_BIG, phoneSmall: PHONE_SMALL };
    // JSON inside a <script>: escape "<" so text from the database can't
    // close the tag.
    const inject = "<script>window.SPEC=" + JSON.stringify(SPEC).replace(/</g, "\\u003c") + ";</script>";
    const html = (await fs.readFile(SCENE_HTML, "utf8")).replace("</head>", inject + "</head>");
    await page.setContent(html, { waitUntil: "networkidle", timeout: 60000 });
    // Scenes are built lazily, so ask for every face the frames use.
    const fontsOk = await page.evaluate(async () => {
      const faces = ["600 40px Newsreader", "700 40px Newsreader", "500 40px 'IBM Plex Sans'", "600 40px 'IBM Plex Sans'",
        "500 40px 'IBM Plex Mono'", "600 40px 'IBM Plex Mono'"];
      await Promise.all(faces.map((f) => document.fonts.load(f)));
      await document.fonts.ready;
      return faces.every((f) => document.fonts.check(f));
    });
    if (!fontsOk) throw new Error("the site fonts (Google Fonts) did not load, so the frames would use fallback fonts");
    if (!(await page.evaluate(() => window.sceneReady === true))) {
      throw new Error("scene.html failed to initialise: " + pageErrors.join("; "));
    }

    const total = Math.ceil(spec.seconds * FPS);
    let lastKey = null;
    let lastFile = null;
    let lastVideo = null;
    let captured = 0;
    for (let f = 0; f < total; f++) {
      const t = f / FPS;
      // Which clip frame (if any) the phone shows at t.
      const clip = clips.find((c) => t >= c.at && t < c.at + c.dur);
      let video = null;
      if (clip) {
        const k = Math.min(clip.n, Math.floor((t - clip.at) * FPS) + 1);
        video = path.join(clip.dir, String(k).padStart(5, "0") + ".jpg");
      }
      if (video !== lastVideo) {
        const src = video ? "data:image/jpeg;base64," + (await fs.readFile(video)).toString("base64") : null;
        await page.evaluate((s) => window.setVideoFrame(s), src);
        lastVideo = video;
      }
      const key = (await page.evaluate((tt) => window.render(tt), t)) + "|" + (video || "");
      const file = path.join(framesDir, String(f).padStart(5, "0") + ".jpg");
      if (key === lastKey && lastFile) {
        await fs.link(lastFile, file);
      } else {
        const shot = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 92 });
        await fs.writeFile(file, Buffer.from(shot.data, "base64"));
        captured++;
        lastKey = key;
        lastFile = file;
      }
    }
    if (pageErrors.length) throw new Error("scene.html errors: " + pageErrors.join("; "));
    return { total, captured };
  } finally {
    await browser.close();
  }
}

/**
 * @param spec      from formats.js
 * @param videoFiles map storyId → local mp4 path
 * @param outPath   output .mp4
 * @param workDir   scratch folder (deleted by the caller)
 */
export async function renderShort(spec, videoFiles, outPath, workDir) {
  const framesDir = path.join(workDir, "frames-" + spec.format);
  await fs.mkdir(framesDir, { recursive: true });
  for (const c of spec.clips) {
    if (!videoFiles[c.storyId]) throw new Error("no video file for story " + c.storyId);
    const info = await probe(videoFiles[c.storyId]);
    if (c.audio && !info.hasAudio) throw new Error("story " + c.storyId + " video has no audio track (narration expected)");
  }
  const t0 = Date.now();
  const clips = await extractClipFrames(spec, videoFiles, workDir);
  const { total, captured } = await renderFrames(spec, clips, framesDir);
  console.log("[showcase] frames:", total, "(" + captured + " captured) in", ((Date.now() - t0) / 1000).toFixed(1) + "s");

  const bedPath = path.join(workDir, "bed-" + spec.format + ".wav");
  await writeBed(bedPath, { seconds: spec.seconds, mood: spec.mood, duck: spec.duck, sfx: spec.sfx });

  // Audio: the bed plus each clip's own narration at its place in the
  // timeline (padded with silence to the full length).
  const aArgs = ["-hide_banner", "-loglevel", "error", "-y"];
  const af = [];
  const labels = [];
  let aIdx = 0;
  for (const [i, c] of spec.clips.entries()) {
    if (!c.audio) continue;
    aArgs.push("-ss", c.from.toFixed(3), "-t", c.dur.toFixed(3), "-i", videoFiles[c.storyId]);
    const ms = Math.round(c.at * 1000);
    af.push(
      "[" + aIdx++ + ":a]aresample=44100,aformat=channel_layouts=stereo,afade=t=in:d=0.12,afade=t=out:st=" +
      Math.max(0, c.dur - 0.45).toFixed(3) + ":d=0.45,adelay=" + ms + "|" + ms +
      ",apad=whole_dur=" + spec.seconds.toFixed(3) + "[a" + i + "]"
    );
    labels.push("[a" + i + "]");
  }
  aArgs.push("-i", bedPath);
  af.push("[" + aIdx + ":a]" + labels.join("") + "amix=inputs=" + (1 + labels.length) +
    ":normalize=0:duration=first,alimiter=limit=0.95[aout]");
  const audioOnly = path.join(workDir, "a-" + spec.format + ".m4a");
  aArgs.push("-filter_complex", af.join(";"), "-map", "[aout]", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
    "-t", spec.seconds.toFixed(3), audioOnly);

  const t1 = Date.now();
  const run = (a) => execFileAsync(ffmpegPath(), a, { maxBuffer: 1 << 24, timeout: FFMPEG_TIMEOUT_MS });
  await run(aArgs);
  // Video: the finished frames, no filter graph. Then the audio muxed in.
  await run([
    "-hide_banner", "-loglevel", "error", "-y",
    "-framerate", String(FPS), "-i", path.join(framesDir, "%05d.jpg"), "-i", audioOnly,
    "-map", "0:v", "-map", "1:a",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", String(FPS),
    "-c:a", "copy", "-t", spec.seconds.toFixed(3), "-movflags", "+faststart", outPath,
  ]);
  console.log("[showcase] encode:", ((Date.now() - t1) / 1000).toFixed(1) + "s");

  // Sanity check before anything is uploaded.
  const stat = await fs.stat(outPath);
  const out = await probe(outPath);
  if (stat.size < 200 * 1024) throw new Error("rendered file is suspiciously small (" + stat.size + " bytes)");
  if (Math.abs(out.seconds - spec.seconds) > 0.6) {
    throw new Error("rendered length " + out.seconds.toFixed(2) + "s ≠ planned " + spec.seconds.toFixed(2) + "s");
  }
  if (!out.hasAudio) throw new Error("rendered file has no audio");
  await fs.rm(framesDir, { recursive: true, force: true });
  for (const c of clips) await fs.rm(c.dir, { recursive: true, force: true });
  await fs.rm(audioOnly, { force: true });
  return { bytes: stat.size, seconds: out.seconds };
}
