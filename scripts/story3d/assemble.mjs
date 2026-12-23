// scripts/story3d/assemble.mjs <preparedDir> <framesDir> <out.mp4> [--frames 10,200,…]
// Step 3 of 3: draw captions, labels and cards over the Blender frames
// (Playwright), mix narration with synthesised music, encode.
// --frames only writes those frames as stills, for a quick look.
import fs from "fs/promises";
import path from "path";
import { execFile } from "child_process";
import { promisify } from "util";
import { createRequire } from "module";
import { fileURLToPath } from "url";
import { writeBed } from "../showcase/audio.js";
import { probe } from "../showcase/render.js";
import { SHOTS } from "./library.mjs";

const exec = promisify(execFile);
const ffmpeg = createRequire(import.meta.url)("ffmpeg-static");
const [prep, framesDir, outFile] = process.argv.slice(2);
const only = process.argv.includes("--frames") ? process.argv[process.argv.indexOf("--frames") + 1].split(",").map(Number) : null;
const tl = JSON.parse(await fs.readFile(path.join(prep, "timeline.json"), "utf8"));
const track = JSON.parse(await fs.readFile(path.join(framesDir, "track.json"), "utf8"));
const name = (i) => path.join(framesDir, "f" + String(i).padStart(5, "0") + ".jpg");
if (!only) {
  const missing = [];
  for (const s of tl.shots) if (SHOTS[s.kind].d3) for (let i = s.frame0; i < s.frame0 + s.frames; i++) await fs.access(name(i)).catch(() => missing.push(i));
  if (missing.length) throw new Error(missing.length + " 3D frames are missing, first: " + missing[0]);
}
const work = path.join(path.dirname(outFile), "story3d-work"); await fs.rm(work, { recursive: true, force: true }); await fs.mkdir(work, { recursive: true });

const pw = await import("playwright").catch(() => import(process.env.PLAYWRIGHT_MODULE));
const browser = await (pw.chromium || pw.default.chromium).launch();
const total = Math.round(tl.seconds * tl.fps); const t0 = Date.now();
try {
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const errors = []; page.on("pageerror", (e) => errors.push(e.message));
  const data = JSON.stringify({ tl, track }).replace(/</g, "\\u003c");
  const html = (await fs.readFile(fileURLToPath(new URL("./overlay.html", import.meta.url)), "utf8")).replace("</head>", () => "<script>window.DATA=" + data + "</script></head>");
  await page.setContent(html, { waitUntil: "networkidle", timeout: 60000 });
  const fonts = await page.evaluate(async () => { const f = ["700 40px Newsreader", "700 40px 'IBM Plex Sans'", "600 40px 'IBM Plex Mono'"]; await Promise.all(f.map((x) => document.fonts.load(x))); return f.every((x) => document.fonts.check(x)); });
  if (!fonts && !process.env.STORY3D_ALLOW_FALLBACK_FONTS) throw new Error("the site fonts did not load");
  if (!(await page.evaluate(() => window.ready === true))) throw new Error("overlay failed: " + errors.join("; "));
  const cdp = await page.context().newCDPSession(page);
  for (const f of only || Array.from({ length: total }, (_, i) => i)) {
    const shot = tl.shots.find((s) => f >= s.frame0 && f < s.frame0 + s.frames);
    if (shot && SHOTS[shot.kind].d3) { const b = await fs.readFile(name(f)); await page.evaluate((s) => window.setFrame(s), "data:image/jpeg;base64," + b.toString("base64")); }
    await page.evaluate((f) => window.render(f), f);
    const img = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 93 });
    await fs.writeFile(path.join(work, String(f).padStart(5, "0") + ".jpg"), Buffer.from(img.data, "base64"));
  }
  if (errors.length) throw new Error("overlay errors: " + errors.join("; "));
} finally { await browser.close(); }
console.log("[story3d] overlay:", (only || { length: total }).length, "frames in", ((Date.now() - t0) / 1000).toFixed(0) + "s");
if (only) process.exit(0);

const at = (s) => s.frame0 / tl.fps; const voices = tl.lines; const sfx = [];
tl.shots.forEach((s, i) => {
  if (s.kind === "injury") sfx.push({ t: at(s) + (0.18 * s.frames) / tl.fps, type: "stamp" });
  else if (s.kind === "shock" && tl.shots[i - 1]?.kind !== "shock") sfx.push({ t: at(s) + 0.1, type: "stamp" });
  else if (s.kind === "cheer" && tl.shots[i - 1]?.kind !== "cheer") sfx.push({ t: at(s) + 0.1, type: "ding" });
  else if (s.kind === "recovery" || s.kind === "figures") sfx.push({ t: at(s) + 0.15, type: "pop" });
  else if (i && (s.kind !== tl.shots[i - 1].kind || s.kind === "sprint")) sfx.push({ t: Math.max(0, at(s) - 0.15), type: "whoosh" });
});
await writeBed(path.join(work, "bed.wav"), { seconds: tl.seconds, mood: "article", duck: voices.map((v) => [v.at, v.at + v.dur]), sfx });
const args = ["-hide_banner", "-loglevel", "error", "-y", "-i", path.join(work, "bed.wav")]; const af = [];
voices.forEach((v, i) => { args.push("-i", path.join(prep, v.file)); const ms = Math.round(v.at * 1000); af.push(`[${i + 1}:a]aresample=44100,aformat=channel_layouts=stereo,adelay=${ms}|${ms},apad=whole_dur=${tl.seconds}[v${i}]`); });
af.push("[0:a]" + voices.map((_, i) => `[v${i}]`).join("") + `amix=inputs=${voices.length + 1}:normalize=0:duration=first,alimiter=limit=0.89[a]`);
const audio = path.join(work, "a.m4a");
await exec(ffmpeg, [...args, "-filter_complex", af.join(";"), "-map", "[a]", "-c:a", "aac", "-b:a", "160k", "-t", String(tl.seconds), audio]);
await exec(ffmpeg, ["-hide_banner", "-loglevel", "error", "-y", "-framerate", String(tl.fps), "-i", path.join(work, "%05d.jpg"), "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-r", String(tl.fps), "-c:a", "copy", "-t", String(tl.seconds), "-movflags", "+faststart", outFile], { maxBuffer: 1 << 24 });
const info = await probe(outFile); const { size } = await fs.stat(outFile);
if (!info.hasAudio || Math.abs(info.seconds - tl.seconds) > 0.5) throw new Error("bad output: " + JSON.stringify(info));
await fs.rm(work, { recursive: true, force: true });
console.log("[story3d] video:", info.seconds.toFixed(1) + "s,", (size / 1048576).toFixed(1), "MB");
