// scripts/story3d/assemble.mjs <preparedDir> <framesDir> <out.mp4> [--frames 10,200,…]
// Step 3 of 3: draw captions, labels and cards over the Blender frames
// (Playwright), mix the sound (sound.mjs), encode.
// --frames only writes those frames as stills, for a quick look.
import fs from "fs/promises";
import path from "path";
import { execFile } from "child_process";
import { promisify } from "util";
import { createRequire } from "module";
import { fileURLToPath } from "url";
import { mix } from "./sound.mjs";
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
  for (const s of tl.shots) if (SHOTS[s.kind].d3) for (let i = s.frame0; i < s.frame0 + s.frames - (s.freeze || 0); i++) await fs.access(name(i)).catch(() => missing.push(i));
  if (missing.length) throw new Error(missing.length + " 3D frames are missing, first: " + missing[0]);
}
// A frozen moment repeats its last drawn frame; the end card blurs the last one.
const drawn = tl.shots.filter((s) => SHOTS[s.kind].d3), sourceOf = (f) => { const s = tl.shots.find((s) => f >= s.frame0 && f < s.frame0 + s.frames) || tl.shots.at(-1), q = SHOTS[s.kind].d3 ? s : drawn.at(-1); return Math.min(SHOTS[s.kind].d3 ? f : 1e9, q.frame0 + q.frames - (q.freeze || 0) - 1); };
const work = path.join(path.dirname(outFile), "story3d-work"); await fs.rm(work, { recursive: true, force: true }); await fs.mkdir(work, { recursive: true });

const pw = await import("playwright").catch(() => import(process.env.PLAYWRIGHT_MODULE));
const browser = await (pw.chromium || pw.default.chromium).launch();
const total = Math.round(tl.seconds * tl.fps); const t0 = Date.now();
try {
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const errors = []; page.on("pageerror", (e) => errors.push(e.message));
  const data = JSON.stringify({ tl, track, vivid: Number(process.env.HQ_VIVID || track.look || 0) }).replace(/</g, "\\u003c");
  const html = (await fs.readFile(fileURLToPath(new URL("./overlay.html", import.meta.url)), "utf8")).replace("</head>", () => "<script>window.DATA=" + data + "</script></head>");
  await page.setContent(html, { waitUntil: "networkidle", timeout: 60000 });
  const fonts = await page.evaluate(async () => { const f = ["700 40px Newsreader", "700 40px 'IBM Plex Sans'", "600 40px 'IBM Plex Mono'", "700 40px Inter"]; await Promise.all(f.map((x) => document.fonts.load(x))); return f.every((x) => document.fonts.check(x)); });
  if (!fonts && !process.env.STORY3D_ALLOW_FALLBACK_FONTS) throw new Error("the site fonts did not load");
  if (!(await page.evaluate(() => window.ready === true))) throw new Error("overlay failed: " + errors.join("; "));
  const cdp = await page.context().newCDPSession(page);
  let shown = -1;
  for (const f of only || Array.from({ length: total }, (_, i) => i)) {
    const src = sourceOf(f); if (src !== shown) { shown = src; const b = await fs.readFile(name(src)); await page.evaluate((s) => window.setFrame(s), "data:image/jpeg;base64," + b.toString("base64")); }
    await page.evaluate((f) => window.render(f), f);
    const img = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 96 });
    await fs.writeFile(path.join(work, String(f).padStart(5, "0") + ".jpg"), Buffer.from(img.data, "base64"));
  }
  if (errors.length) throw new Error("overlay errors: " + errors.join("; "));
  const card = await page.evaluate(() => window.cardAt || null); if (card) { console.log("[story3d] card: from", Math.round(card.top), "to", Math.round(card.bottom), "px, size", card.size.toFixed(2) + (card.heads ? "" : ", his head is out of its way")); if (card.size < .7) console.log("::warning::3D story: the card had to become small to stay off his face"); }
} finally { await browser.close(); }
console.log("[story3d] overlay:", (only || { length: total }).length, "frames in", ((Date.now() - t0) / 1000).toFixed(0) + "s");
if (only) process.exit(0);

const audio = path.join(work, "a.m4a"); const r = await mix({ tl, voice: path.join(prep, tl.narration), speech: tl.lines.map((l) => [l.at, l.at + l.dur]), out: audio, work });
console.log("[story3d] sound:", r.lufs, "LUFS,", r.peak, "dBTP, music", r.musicUnderVoice, "dB under the voice,", r.cues.length, "effects; music:", JSON.stringify(r.recipe));
console.log("[story3d] cues:", r.cues.map((c) => c.t.toFixed(2) + " " + c.name).join(", "));
// The pictures are JPEG (BT.601, full range). An HD video is read as BT.709, so it is converted and says so;
// without that YouTube guesses, and every colour shifts. aq-mode 3 gives dark skies more bits: no banding.
await exec(ffmpeg, ["-hide_banner", "-loglevel", "error", "-y", "-framerate", String(tl.fps), "-i", path.join(work, "%05d.jpg"), "-i", audio, "-map", "0:v", "-map", "1:a", "-vf", "scale=in_color_matrix=bt601:in_range=full:out_color_matrix=bt709:out_range=limited:flags=accurate_rnd+full_chroma_int,unsharp=5:5:0.45:5:5:0,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-x264-params", "aq-mode=3", "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-r", String(tl.fps), "-c:a", "copy", "-t", String(tl.seconds), "-movflags", "+faststart", outFile], { maxBuffer: 1 << 24 });
const info = await probe(outFile); const { size } = await fs.stat(outFile);
if (!info.hasAudio || Math.abs(info.seconds - tl.seconds) > 0.5) throw new Error("bad output: " + JSON.stringify(info));
// Six stills for the quality check (qc.mjs), and to look at afterwards.
// Never while a label is still opening (.3 s): half a word looks like a fault.
const opened = (f) => { const t = f / tl.fps, o = (tl.overlays || []).find((o) => o.type === "label" && t >= o.from && t < o.from + .35); return o ? Math.min(Math.ceil((o.from + .35) * tl.fps), Math.floor((o.to - .12) * tl.fps)) : f; };
const L = tl.lines, S = tl.shots, cut = (s, k) => s && Math.min(s.frame0 + s.frames - 1, opened(Math.round(s.frame0 + s.frames * k))), slow = L.findIndex((l) => l.delivery === "slow"), twist = L.findIndex((l, i) => i > tl.impact && l.delivery === "punch"), hitShot = S.find((s) => s.impact);
const stills = { "1-hook": cut(S[0], .7), "2-slow": cut(S.find((s) => s.line === slow), .5), "3-impact": hitShot && Math.min(hitShot.frame0 + hitShot.frames - 1, Math.round(hitShot.frame0 + (hitShot.shakeat + .55) * tl.fps)), "4-inside": cut(S.find((s) => ["xray", "organ", "figures", "around", "many", "spin", "engine", "versus"].includes(s.kind) && s.line > slow && !s.wipe), .6), "5-twist": cut(S.find((s) => s.line === twist), .6), "6-end": cut(S.at(-1), .8) };
const dir = path.join(path.dirname(outFile), "stills"); await fs.mkdir(dir, { recursive: true }); for (const [n, f] of Object.entries(stills)) if (f != null) await fs.copyFile(path.join(work, String(f).padStart(5, "0") + ".jpg"), path.join(dir, n + ".jpg"));
await fs.rm(work, { recursive: true, force: true });
console.log("[story3d] video:", info.seconds.toFixed(1) + "s,", (size / 1048576).toFixed(1), "MB");
