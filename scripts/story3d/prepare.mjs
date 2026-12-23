// scripts/story3d/prepare.mjs <outDir> [--stub]
// Step 1 of 3. Picks a story that fits, gets a fact-checked script, makes
// the narration (one Fish Audio clip per line) and plans the shots into
// timeline.json, which the Blender render and the assembly both follow.
//
// Env: SUPABASE_*, GEMINI_API_KEY, FISH_API_KEY, FISH_VOICE_ID
//      STORY_ID   optional: use this story (a script in drafts.json wins
//                 over the generator)
//      DAYS       how far back to look for a story (default 3)
// No suitable story is normal: it ends green, with found=false.
// --stub: no keys, silent narration of a realistic length, for previews.
import fs from "fs/promises";
import path from "path";
import { execFile } from "child_process";
import { promisify } from "util";
import { createRequire } from "module";
import { fileURLToPath } from "url";
import { FPS, TARGETS, SHOTS, targetOf, stockOf, lookOf, planShots, problems, wordCount } from "./library.mjs";
import { classify, makeScript } from "./script.mjs";
import { geminiConfigured } from "../../api/_gemini.js";
import { probe } from "../showcase/render.js";

const exec = promisify(execFile);
const ffmpeg = createRequire(import.meta.url)("ffmpeg-static");
const out = process.argv[2]; const stub = process.argv.includes("--stub");
const log = (...a) => console.log("[story3d]", ...a);
const { STORY_ID, GITHUB_OUTPUT } = process.env; const DAYS = Number(process.env.DAYS || 3);
const output = async (k, v) => { if (GITHUB_OUTPUT) await fs.appendFile(GITHUB_OUTPUT, k + "=" + v + "\n"); };
const drafts = JSON.parse(await fs.readFile(fileURLToPath(new URL("./drafts.json", import.meta.url)), "utf8"));
await fs.mkdir(out, { recursive: true });

async function nothing(why) { log("no video today:", why); console.log("::notice::3D story: " + why); await output("found", "false"); process.exit(0); }

async function pick() {
  if (stub) { const id = STORY_ID || Object.keys(drafts)[0]; return { story: { id, headline: "(stub)", source: "ESPN", category: "sports", article_url: "https://www.espn.com/x", article_published: "2026-11-26T22:23:00Z" }, made: { ...drafts[id], checks: [] }, target: drafts[id].target ? process.env.TARGET || drafts[id].target : null, trend: drafts[id].trend }; }
  const { createClient } = await import("@supabase/supabase-js");
  const db = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY);
  let q = db.from("published_stories").select("*");
  q = STORY_ID ? q.eq("id", STORY_ID) : q.eq("status", "ready").is("showcased_at", null).gte("created_at", new Date(Date.now() - DAYS * 864e5).toISOString()).order("created_at", { ascending: false }).limit(400);
  const { data, error } = await q; if (error) throw new Error("could not read stories: " + error.message + (/showcased_at/.test(error.message) ? ". Run in Supabase: alter table published_stories add column if not exists showcased_at timestamptz; notify pgrst, 'reload schema';" : ""));
  if (STORY_ID && !data.length) throw new Error("story not found: " + STORY_ID);
  if (STORY_ID && drafts[STORY_ID]) return { story: data[0], made: drafts[STORY_ID], target: drafts[STORY_ID].target || null, trend: drafts[STORY_ID].trend };
  // Injuries first (rarer), then the big share price moves.
  const all = data.map((story) => { const target = targetOf(story); return { story, target, trend: target ? null : stockOf(story) }; }); const fits = [...all.filter((c) => c.target), ...all.filter((c) => c.trend)];
  log(data.length, "stories,", all.filter((c) => c.target).length, "mention an injury and", all.filter((c) => c.trend).length, "a share price move our shots can show"); if (!fits.length) await nothing("no story fits the templates");
  if (!geminiConfigured()) { console.log("::warning::3D story: add the GEMINI_API_KEY repo secret; scripts can't be written without it."); await nothing("GEMINI_API_KEY is not set"); }
  for (const c of fits.slice(0, 6)) {
    const info = await classify(c.story, c); log(info.fit ? "fits:" : "skip:", c.story.headline, "|", info.reason); if (!info.fit) continue;
    try { return { ...c, made: { ...(await makeScript(c.story, c)), side: info.side, look: info.sport } }; }
    catch (e) { if (!e.unfit) throw e; log("skip:", c.story.headline, "|", e.message); }
  }
  await nothing("no story passed the checks");
}

const { story, made, target, trend } = await pick(); const { script } = made; const topic = target ? "injury" : "stock";
const look = target ? made.look || lookOf(story) : "office"; log("topic:", topic, "| place and outfit:", look);
const bad = problems(script, topic, trend); if (bad.length) throw new Error("script breaks the rules: " + bad.join(" "));
log("story:", story.headline, "(" + story.source + ")"); log("script:", wordCount(script.lines), "words"); if (made.note) log("note:", made.note); for (const l of script.lines) log("  ", l.shot.padEnd(9), l.text);
await fs.writeFile(path.join(out, "script.json"), JSON.stringify({ story: story.id, topic, target, look, ...made, sources: (made.sources || []).map(({ text, ...x }) => x) }, null, 1));

const spoken = (t) => t.replace(/news30\.live/gi, "News thirty dot live");
async function speak(text, file) {
  if (stub) return exec(ffmpeg, ["-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", String(text.split(/\s+/).length / 3.05), file]);
  const { FISH_API_KEY, FISH_VOICE_ID } = process.env; if (!FISH_API_KEY || !FISH_VOICE_ID) throw new Error("FISH_API_KEY / FISH_VOICE_ID are not set");
  let buf, err;
  for (let i = 0; i < 3 && !buf; i++) {
    const res = await fetch("https://api.fish.audio/v1/tts", { method: "POST", headers: { Authorization: "Bearer " + FISH_API_KEY, "Content-Type": "application/json", model: "s2.1-pro-free" }, body: JSON.stringify({ text: spoken(text), reference_id: FISH_VOICE_ID, format: "mp3" }) });
    if (res.ok) { const b = Buffer.from(await res.arrayBuffer()); if (b.length > 1000) buf = b; else err = "only " + b.length + " bytes"; } else { err = "HTTP " + res.status; await new Promise((r) => setTimeout(r, 4000 * (i + 1))); }
  }
  if (!buf) throw new Error("Fish Audio failed: " + err);
  await fs.writeFile(file + ".raw.mp3", buf); const cut = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03";
  await exec(ffmpeg, ["-y", "-i", file + ".raw.mp3", "-af", cut + ",areverse," + cut + ",areverse", "-ar", "44100", "-b:a", "160k", file]); await fs.rm(file + ".raw.mp3");
}

let t = 0.25; const lines = [];
for (const [i, l] of script.lines.entries()) {
  const file = "l" + String(i).padStart(2, "0") + ".mp3"; await speak(l.text, path.join(out, file)); const { seconds } = await probe(path.join(out, file));
  // Speech should be 1.5-7 words a second; anything else is a bad clip.
  const rate = spoken(l.text).split(/\s+/).length / seconds; if (rate < 1.2 || rate > 7) throw new Error("odd narration length for line " + (i + 1) + ": " + seconds.toFixed(1) + "s");
  lines.push({ ...l, file, at: +t.toFixed(3), dur: +seconds.toFixed(3) }); t += Math.max(seconds + 0.17, l.shot === "pullup" ? 2.1 : ["injury", "screen", "shock", "cheer"].includes(l.shot) ? 1.8 : 1.0);
}
const total = Math.round((lines.at(-1).at + lines.at(-1).dur + 1.1) * FPS) / FPS; const shots = planShots(lines, total);
const pub = story.article_published || story.created_at; const row = Object.fromEntries(["id", "headline", "description", "source", "category", "article_url", "slug", "created_at", "entities"].filter((k) => story[k] != null).map((k) => [k, story[k]]));
const tl = {
  fps: FPS, width: 720, height: 1280, samples: 8, seconds: total, topic, look, target, trend, label: target ? TARGETS[target].label : "", flip: made.side === "left", lines, shots,
  card: target ? { kick: TARGETS[target].label + " injury", title: "How long does it take to heal?", rows: script.recovery, note: "General guide, not about any one player" } : { kick: "By the numbers", title: trend < 0 ? "How big was the fall?" : "How big was the jump?", rows: script.figures, note: "The chart in this video is an illustration, not real price data" },
  headline: { text: script.headline_card, by: "Reported by " + story.source + (pub ? ", " + new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric" }).format(new Date(pub)) : "") },
  title: script.title, sources: (made.sources || []).map(({ id, title, url }) => ({ id, title, url })), story: row,
};
await fs.writeFile(path.join(out, "timeline.json"), JSON.stringify(tl, null, 1));
log(total.toFixed(1) + "s video,", shots.filter((s) => SHOTS[s.kind].d3).reduce((n, s) => n + s.frames, 0), "3D frames in", shots.length, "shots:", shots.map((s) => s.kind + " " + (s.frames / FPS).toFixed(1)).join(", "));
if (total < 25 || total > 58) throw new Error("video length out of range: " + total.toFixed(1) + "s");
await output("found", "true");
