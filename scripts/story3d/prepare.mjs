// scripts/story3d/prepare.mjs <outDir> [--stub]
// Step 1 of 3: check the story against the database, make the narration
// (one Fish Audio clip per beat) and write timeline.json, which the
// Blender render and the assembly both follow. --stub uses silent clips
// of a realistic length, for local previews without any keys.
import fs from "fs/promises";
import path from "path";
import { execFile } from "child_process";
import { promisify } from "util";
import { createRequire } from "module";
import { STORY_ID, MUST_MENTION, BEATS } from "./story.mjs";
import { probe } from "../showcase/render.js";

const exec = promisify(execFile);
const ffmpeg = createRequire(import.meta.url)("ffmpeg-static");
const out = process.argv[2]; const stub = process.argv.includes("--stub");
const FPS = 30, GAP = 0.22, LEAD = 0.35;
await fs.mkdir(out, { recursive: true });
let story = { id: STORY_ID, headline: "(stub)", source: "ESPN", category: "sports" };

if (!stub) {
  const { createClient } = await import("@supabase/supabase-js");
  const { createCtaClipLoader } = await import("../youtube-cta.js");
  const db = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY);
  const { data, error } = await db.from("published_stories").select("*").eq("id", STORY_ID).single();
  if (error || !data) throw new Error("story not found: " + (error && error.message));
  const text = [data.headline, data.description, data.script, data.source].join(" ").toLowerCase();
  for (const m of MUST_MENTION) if (!text.includes(m.toLowerCase())) throw new Error("the stored story no longer mentions: " + m);
  story = Object.fromEntries(["id", "headline", "description", "source", "category", "article_url", "slug", "created_at"].filter((k) => data[k] != null).map((k) => [k, data[k]]));
  const cta = await createCtaClipLoader(db)();
  await fs.writeFile(path.join(out, "cta.mp3"), Buffer.isBuffer(cta) ? cta : cta.bytes || cta.buffer);
} else {
  await exec(ffmpeg, ["-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "1.9", path.join(out, "cta.mp3")]);
}

async function speak(text, file) {
  if (stub) return exec(ffmpeg, ["-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", String(text.split(/\s+/).length / 2.75), file]);
  const { FISH_API_KEY, FISH_VOICE_ID } = process.env;
  if (!FISH_API_KEY || !FISH_VOICE_ID) throw new Error("FISH_API_KEY / FISH_VOICE_ID are not set");
  const res = await fetch("https://api.fish.audio/v1/tts", {
    method: "POST",
    headers: { Authorization: "Bearer " + FISH_API_KEY, "Content-Type": "application/json", model: "s2.1-pro-free" },
    body: JSON.stringify({ text, reference_id: FISH_VOICE_ID, format: "mp3" }),
  });
  if (!res.ok) throw new Error("Fish Audio failed (" + res.status + ")");
  const buf = Buffer.from(await res.arrayBuffer());
  if (buf.length < 1000) throw new Error("Fish Audio returned only " + buf.length + " bytes");
  await fs.writeFile(file + ".raw.mp3", buf);
  // Trim silence at both ends so the beats sit tight.
  const cut = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04";
  await exec(ffmpeg, ["-y", "-i", file + ".raw.mp3", "-af", cut + ",areverse," + cut + ",areverse", "-ar", "44100", "-b:a", "160k", file]);
  await fs.rm(file + ".raw.mp3");
}

let t = LEAD; const beats = [];
for (const b of BEATS) {
  const file = b.id + ".mp3"; await speak(b.text, path.join(out, file));
  const { seconds } = await probe(path.join(out, file)); beats.push({ ...b, file, at: +t.toFixed(3), dur: +seconds.toFixed(3) });
  // The pull-up needs time to play out before the card covers it.
  t += Math.max(seconds + GAP, { pull: 2.9, xray: 3.8 }[b.id] || 0);
}
const at = Object.fromEntries(beats.map((b) => [b.id, b]));
const ctaDur = (await probe(path.join(out, "cta.mp3"))).seconds;
const shots = {
  cut: +(at.sprint.at + at.sprint.dur * 0.34).toFixed(3),   // front view → side view
  slow: +(at.slow.at - 0.15).toFixed(3),
  xray: +(at.xray.at - 0.55).toFixed(3),
  tear: +(at.xray.at + at.xray.dur * 0.42).toFixed(3),
  pull: +(at.pull.at - 0.1).toFixed(3),
  end: +(at.card.at - 0.1).toFixed(3),
};
const endCard = +t.toFixed(3);
const seconds = +(endCard + 0.15 + Math.max(2, ctaDur) + 0.6).toFixed(3);
const tl = { fps: FPS, width: 1080, height: 1920, samples: 10, seconds, frames3d: Math.ceil(shots.end * FPS) + 1, shots, endCard, ctaDur, beats, story };
await fs.writeFile(path.join(out, "timeline.json"), JSON.stringify(tl, null, 1));
console.log("[story3d]", seconds.toFixed(1) + "s video,", tl.frames3d, "3D frames; beats:", beats.map((b) => b.id + " " + b.dur.toFixed(1) + "s").join(", "));
if (seconds > 58) throw new Error("too long for a Short");
