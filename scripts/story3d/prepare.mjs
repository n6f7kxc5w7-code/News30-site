// scripts/story3d/prepare.mjs <outDir> [--stub]
// Step 1 of 3. Picks a story that fits, gets a fact-checked script, makes
// the narration with word timestamps (narrate.mjs) and plans the shots into
// timeline.json, which the Blender render and the assembly both follow.
//
// Env: SUPABASE_*, GEMINI_API_KEY, FISH_API_KEY, STORY_VOICE_ID
//      STORY_ID   optional: use this story (a script in drafts.json wins
//                 over the generator)
//      DAYS       how far back to look for a story (default 3)
// No suitable story is normal: it ends green, with found=false.
// --stub: no keys, silent narration of a realistic length, for previews.
import fs from "fs/promises";
import path from "path";
import { fileURLToPath } from "url";
import { FPS, TARGETS, SHOTS, targetOf, stockOf, lookOf, planShots, problems, wordCount } from "./library.mjs";
import { classify, makeScript, geminiCost } from "./script.mjs";
import { narrate, checkFish, fishCost } from "./narrate.mjs";
import { geminiConfigured } from "../../api/_gemini.js";

const out = process.argv[2]; const stub = process.argv.includes("--stub");
// --script <dir>: the folder of an earlier run; keep its script, record a new voice
const from = process.argv.includes("--script") ? process.argv[process.argv.indexOf("--script") + 1] : ""; const old = from ? JSON.parse(await fs.readFile(path.join(from, "script.json"), "utf8")) : null; const oldCost = from ? JSON.parse(await fs.readFile(path.join(from, "cost.json"), "utf8").catch(() => "null")) : null;
const log = (...a) => console.log("[story3d]", ...a);
const { GITHUB_OUTPUT } = process.env; const STORY_ID = old ? old.story : process.env.STORY_ID; const DAYS = Number(process.env.DAYS || 3);
const output = async (k, v) => { if (GITHUB_OUTPUT) await fs.appendFile(GITHUB_OUTPUT, k + "=" + v + "\n"); };
const drafts = JSON.parse(await fs.readFile(fileURLToPath(new URL("./drafts.json", import.meta.url)), "utf8"));
await fs.mkdir(out, { recursive: true });

async function nothing(why) { log("no video today:", why); console.log("::notice::3D story: " + why); await output("found", "false"); process.exit(0); }

async function pick() {
  const kept = old && { made: old, target: old.target, trend: old.trend };
  if (stub && old) return { ...kept, story: { id: old.story, headline: old.script.headline_card, source: "ESPN", category: "sports", article_url: "https://www.espn.com/x", article_published: "2026-12-06T18:00:00Z" } };
  if (stub) { const id = STORY_ID || Object.keys(drafts)[0]; return { story: { id, headline: "(stub)", source: "ESPN", category: "sports", article_url: "https://www.espn.com/x", article_published: "2026-11-26T22:23:00Z" }, made: { ...drafts[id], checks: [] }, target: drafts[id].target ? process.env.TARGET || drafts[id].target : null, trend: drafts[id].trend }; }
  // No point in writing a script we can't have read out.
  try { await checkFish(); } catch (e) { if (e.outOfCredit) { console.log("::warning::3D story: " + e.message + ". Top up at fish.audio."); await nothing(e.message); } throw e; }
  const { createClient } = await import("@supabase/supabase-js");
  const db = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY);
  let q = db.from("published_stories").select("*");
  q = STORY_ID ? q.eq("id", STORY_ID) : q.eq("status", "ready").is("showcased_at", null).gte("created_at", new Date(Date.now() - DAYS * 864e5).toISOString()).order("created_at", { ascending: false }).limit(400);
  const { data, error } = await q; if (error) throw new Error("could not read stories: " + error.message + (/showcased_at/.test(error.message) ? ". Run in Supabase: alter table published_stories add column if not exists showcased_at timestamptz; notify pgrst, 'reload schema';" : ""));
  if (STORY_ID && !data.length) throw new Error("story not found: " + STORY_ID);
  if (kept) return { ...kept, target: old.target && (targetOf(data[0]) || old.target), story: data[0] };
  if (STORY_ID && drafts[STORY_ID]) return { story: data[0], made: drafts[STORY_ID], target: drafts[STORY_ID].target || null, trend: drafts[STORY_ID].trend };
  // Sports injuries first, then big share price moves. Science, space, tech,
  // animals, weather and engineering need shot templates of their own first.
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
await fs.writeFile(path.join(out, "script.json"), JSON.stringify({ ...made, story: story.id, topic, target, trend, look, sources: (made.sources || []).map(({ text, ...x }) => x) }, null, 1));

// Shots that need time to play out get a short pause after their line.
// The beat of silence after the tear is on purpose.
const minimum = (l, spoken) => (l.shot === "injury" ? Math.max(1.9, spoken + 0.45) : ({ pullup: 2.1, screen: 1.8, shock: 1.8, cheer: 1.8 })[l.shot] || 0.9);
let voice; try { voice = await narrate(script.lines, out, { minimum, stub }); } catch (e) { if (e.outOfCredit) { console.log("::warning::3D story: " + e.message + ". Top up at fish.audio."); await nothing(e.message); } throw e; }
const { lines, words } = voice;
const total = Math.round(voice.seconds * FPS) / FPS; const shots = planShots(lines, total, words);
const pub = story.article_published || story.created_at; const row = Object.fromEntries(["id", "headline", "description", "source", "category", "article_url", "slug", "created_at", "entities"].filter((k) => story[k] != null).map((k) => [k, story[k]]));
const tl = {
  fps: FPS, width: 720, height: 1280, samples: 8, seconds: total, topic, look, target, trend, label: target ? TARGETS[target].label : "", flip: made.side === "left", lines, words, shots, narration: "narration.wav",
  card: target ? { kick: TARGETS[target].label + " injury", title: "How long does it take to heal?", rows: script.recovery, note: "General guide, not about any one player" } : { kick: "By the numbers", title: trend < 0 ? "How big was the fall?" : "How big was the jump?", rows: script.figures, note: "The chart in this video is an illustration, not real price data" },
  headline: { text: script.headline_card, by: "Reported by " + story.source + (pub ? ", " + new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric" }).format(new Date(pub)) : "") },
  title: script.title, sources: (made.sources || []).map(({ id, title, url }) => ({ id, title, url })), story: row,
};
await fs.writeFile(path.join(out, "timeline.json"), JSON.stringify(tl, null, 1));
log(total.toFixed(1) + "s video,", shots.filter((s) => SHOTS[s.kind].d3).reduce((n, s) => n + s.frames, 0), "3D frames in", shots.length, "shots:", shots.map((s) => s.kind + " " + (s.frames / FPS).toFixed(1)).join(", "));
if (total < 25 || total > 58) throw new Error("video length out of range: " + total.toFixed(1) + "s");
const g = (oldCost && oldCost.gemini) || geminiCost(), v = fishCost(); const cost = { gemini: g, fish: v };
if (!stub) { log("COST gemini:", g.calls, "calls,", g.in, "tokens in,", g.out, "out (" + g.models.join(", ") + ") = $" + g.tokensUsd.toFixed(4), "+", g.searches, "searches = $" + g.searchUsd.toFixed(4), "(free within the first 5,000 a month)"); log("COST fish:", v.bytes, "bytes with", v.model, "= $" + v.usd.toFixed(4)); }
await fs.writeFile(path.join(out, "cost.json"), JSON.stringify(cost, null, 1));
await output("found", "true");
