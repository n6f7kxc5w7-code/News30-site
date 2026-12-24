// scripts/story3d/prepare.mjs <outDir> [--stub]
// Step 1 of 3. Picks a story that fits, gets a fact-checked script, makes
// the narration with word timestamps (narrate.mjs) and plans the shots into
// timeline.json, which the Blender render and the assembly both follow.
//
// Env: SUPABASE_*, GEMINI_API_KEY, FISH_API_KEY, STORY_VOICE_ID
//      STORY_ID   optional: use this story (a script in drafts.json wins
//                 over the generator)
//      TEMPLATE   optional: only use stories for this template; this is how
//                 one that is still being tested gets its test draft
//      NOT_TEMPLATES  comma list: used by the videos right before and after
//                 this one, so not again (slots.mjs)
//      VOICE_SPEED  multiplies the speed of every line (default 1.0)
//      DAYS       how far back to look for a story (default 5)
// No suitable story is normal: it ends green, with found=false, and the
// workflow makes a showcase Short instead. Anything else that is off (no
// Fish credit, a missing key, the Gemini limit) fails the run.
// --stub: no keys, silent narration of a realistic length, for previews.
import fs from "fs/promises";
import path from "path";
import { fileURLToPath } from "url";
import { FPS, TARGETS, SHOTS, ORGANS, STRESS, isInjury, targetOf, stockOf, lookOf, subjectOf, planShots, problems, settle, wordCount } from "./library.mjs";
import { choose, makeScript, geminiCost, MAX_USD } from "./script.mjs";
import { TEMPLATES, T, live, fill, way } from "./registry.mjs";
import { PLACE } from "./blocks.mjs";
import { narrate, checkFish, fishCost } from "./narrate.mjs";
import { geminiConfigured } from "../../api/_gemini.js";

const out = process.argv[2]; const stub = process.argv.includes("--stub");
// --script <dir>: the folder of an earlier run; keep its script, record a new voice
const from = process.argv.includes("--script") ? process.argv[process.argv.indexOf("--script") + 1] : ""; const old = from ? JSON.parse(await fs.readFile(path.join(from, "script.json"), "utf8")) : null; const oldCost = from ? JSON.parse(await fs.readFile(path.join(from, "cost.json"), "utf8").catch(() => "null")) : null;
const log = (...a) => console.log("[story3d]", ...a);
const { GITHUB_OUTPUT } = process.env; const STORY_ID = old ? old.story : process.env.STORY_ID; const DAYS = Number(process.env.DAYS || 5), ONLY = process.env.TEMPLATE || "", NOT = (process.env.NOT_TEMPLATES || "").split(",").filter(Boolean); if (ONLY) T(ONLY);
const output = async (k, v) => { if (GITHUB_OUTPUT) await fs.appendFile(GITHUB_OUTPUT, k + "=" + v + "\n"); };
const drafts = JSON.parse(await fs.readFile(fileURLToPath(new URL("./drafts.json", import.meta.url)), "utf8"));
await fs.mkdir(out, { recursive: true });

async function nothing(why) { log("no video today:", why); console.log("::notice::3D story: " + why); await output("found", "false"); process.exit(0); }

const topicOf = (m) => m.topic || (m.target ? "injury" : "stock");
async function pick() {
  const kept = old && { ...old.pick, made: old, topic: topicOf(old), target: old.target, trend: old.trend };
  if (stub && old) return { ...kept, story: { id: old.story, headline: old.script.headline_card, source: "ESPN", category: "sports", article_url: "https://www.espn.com/x", article_published: "2026-12-06T18:00:00Z" } };
  if (stub) { const id = STORY_ID || Object.keys(drafts)[0], d = drafts[id]; return { topic: topicOf(d), story: { id, headline: "(stub)", source: "ESPN", category: "sports", article_url: "https://www.espn.com/x", article_published: "2026-11-26T22:23:00Z" }, made: { ...d, checks: [] }, target: d.target || null, trend: d.trend }; }
  // No point in writing a script we can't have read out.
  await checkFish();
  const { createClient } = await import("@supabase/supabase-js");
  const db = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY);
  let q = db.from("published_stories").select("*");
  q = STORY_ID ? (/^[0-9a-f-]{36}$/i.test(STORY_ID) ? q.eq("id", STORY_ID) : q.ilike("headline", "%" + STORY_ID.replace(/[%_\\]/g, " ") + "%").order("created_at", { ascending: false }).limit(1)) : q.eq("status", "ready").is("showcased_at", null).gte("created_at", new Date(Date.now() - DAYS * 864e5).toISOString()).order("created_at", { ascending: false }).limit(ONLY ? 1000 : 400);
  const { data, error } = await q; if (error) throw new Error("could not read stories: " + error.message + (/showcased_at/.test(error.message) ? ". Run in Supabase: alter table published_stories add column if not exists showcased_at timestamptz; notify pgrst, 'reload schema';" : ""));
  if (STORY_ID && !data.length) throw new Error("story not found: " + STORY_ID);
  if (kept) return { ...kept, story: data[0] };
  if (STORY_ID && drafts[data[0].id]) { const d = drafts[data[0].id]; return { story: data[0], made: d, topic: topicOf(d), target: d.target || null, trend: d.trend }; }
  if (!geminiConfigured()) throw new Error("GEMINI_API_KEY is not set; scripts can't be written without it");
  if (!data.length) await nothing("no unused stories from the last " + DAYS + " days");
  const { data: done, error: e2 } = await db.from("published_stories").select("headline").gte("showcased_at", new Date(Date.now() - 14 * 864e5).toISOString()).order("showcased_at", { ascending: false }).limit(40); if (e2) throw new Error("could not read the stories already used: " + e2.message);
  const use = ONLY ? [ONLY] : live().filter((t) => !NOT.includes(t)); log("templates:", use.join(", ") + (NOT.length ? " (not twice in a row: " + NOT.join(", ") + ")" : ""));
  const all = await choose(data, STORY_ID ? [] : done.map((d) => d.headline), use);
  // Asked for by name: then our own text check is enough.
  if (STORY_ID && !all.length && targetOf(data[0]) && use.some(isInjury)) all.push({ story: data[0], topic: use.find((t) => isInjury(t) && T(t).targets.includes(targetOf(data[0]))) || "injury", score: 0, reason: "asked for", target: targetOf(data[0]), trend: null, sport: lookOf(data[0]) }); const fits = all.filter((c) => !ONLY || c.topic === ONLY); log(data.length, "stories,", all.length, "fit a 3D template" + (ONLY ? ", " + fits.length + " of them " + ONLY : "") + ":"); for (const c of all) log("  ", c.score + "/10", c.topic, "|", c.story.headline, "|", c.reason);
  if (!fits.length) await nothing("no story fits the 3D templates");
  // Best first. A story whose facts can't be confirmed gives way to the next.
  for (const c of fits.slice(0, 5)) {
    log("trying:", c.topic, "|", c.story.headline);
    try { return { ...c, made: await makeScript(c) }; }
    catch (e) { if (!e.unfit) throw e; log("skip:", c.story.headline, "|", e.message); }
  }
  await nothing("no story passed the checks");
}

const got = await pick(), { story, made, target = null, trend = null, topic } = got; const script = settle(made.script);
const M = T(topic), by = (x) => (x && x.by ? x[x.by === "unit" ? (script.amount || {}).unit : got[x.by]] || Object.values(x)[1] : x);      // a fixed value, or one that depends on the story
const outfit = by(M.outfit), env = by(M.place), look = made.look || (outfit === "sport" ? got.sport || lookOf(story) : outfit), place = PLACE[env]; const part = target || (got.organ === "legs" ? "quadriceps" : got.organ) || null, subject = subjectOf(topic, script, got);
log("topic:", topic, "| shows:", part || (subject && (subject.object ? subject.object + " " + subject.size + " m" : subject.ball ? subject.ball + " " + subject.move : subject.count + " " + (subject.thing || subject.unit) + ", " + subject.key)) || "", "| place and outfit:", place || look, look);
for (const r of made.scores || []) log("score:", "round " + r.round + " script " + r.n + (r.chosen ? " (chosen)" : ""), "hook", r.hook, "tension", r.tension, "clarity", r.clarity, "pacing", r.pacing, "accuracy", r.accuracy, "swipe flags", (r.flagged || []).length); const bad = problems(script, topic, trend); if (bad.length) throw new Error("script breaks the rules: " + bad.join(" "));
log("story:", story.headline, "(" + story.source + ")"); log("script:", wordCount(script.lines), "words"); if (made.note) log("note:", made.note); for (const l of script.lines) log("  ", l.shot.padEnd(9), l.delivery.padEnd(8), l.text);
await fs.writeFile(path.join(out, "script.json"), JSON.stringify({ ...made, story: story.id, topic, target, trend, look, pick: { organ: got.organ, agent: got.agent, place: got.place, side: got.side, sport: got.sport, move: got.move }, sources: (made.sources || []).map(({ text, ...x }) => x) }, null, 1));

const voice = await narrate(script.lines, out, { stub });
const { lines, words } = voice;
const total = Math.round(voice.seconds * FPS) / FPS; const label = target ? TARGETS[target].label : subject && subject.name ? subject.name + " " + subject.say : subject && subject.organ ? { ...ORGANS, ...STRESS }[subject.organ] : ""; const plan = planShots(lines, total, words, topic, script, label), { shots, check } = plan;
log("change check: something new at", check.changes, "moments, on average every " + check.average + "s, longest gap " + check.longest + "s (limit " + check.window + "s)" + (check.added.length ? "; added: " + check.added.join(", ") : "; nothing to add")); if (!check.ok) console.log("::warning::3D story: a gap of " + check.longest + "s without a change is left");
const pub = story.article_published || story.created_at; const row = Object.fromEntries(["id", "headline", "description", "source", "category", "article_url", "slug", "created_at", "entities"].filter((k) => story[k] != null).map((k) => [k, story[k]]));
const tl = {
  fps: FPS, width: 1080, height: 1920, samples: 5, seconds: total, voiceSpeed: Number(process.env.VOICE_SPEED || 1), topic, contact: !!M.shots.clash, look, place, target: part, trend, subject, label, scene: script.scene || null, impact: plan.impact, lines, words, shots, overlays: plan.overlays, check, narration: "narration.wav",
  card: M.card.rows === "recovery" ? { kick: TARGETS[target].name || TARGETS[target].label + " injury", title: M.card.title, rows: script.recovery, note: M.card.note }
    : { kick: "By the numbers", big: true, rows: script.figures || [], title: way(M.card.title, trend), note: fill(M.card.note, { key: subject && subject.key ? (/^Real size/.test(subject.key) ? subject.key : "In this video, " + subject.key) : "" }) },
  show: M.overlays,
  headline: { text: script.headline_card, by: "Reported by " + story.source + (pub ? ", " + new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric" }).format(new Date(pub)) : "") },
  title: script.title, sources: (made.sources || []).map(({ id, title, url }) => ({ id, title, url })), story: row,
};
await fs.writeFile(path.join(out, "timeline.json"), JSON.stringify(tl, null, 1));
log(total.toFixed(1) + "s video,", shots.filter((s) => SHOTS[s.kind].d3).reduce((n, s) => n + s.frames - (s.freeze || 0), 0), "3D frames in", shots.length, "shots:", shots.map((s) => s.kind + " " + (s.frames / FPS).toFixed(1)).join(", "));
if (total < 22 || total > 50) throw new Error("video length out of range: " + total.toFixed(1) + "s");
const g = (oldCost && oldCost.gemini) || geminiCost(), v = fishCost(); const cost = { gemini: g, fish: v };
if (!stub) { log("COST gemini:", g.calls, "calls,", g.in, "tokens in,", g.out, "out (" + g.models.join(", ") + ") = $" + g.tokensUsd.toFixed(4), "+", g.searches, "searches = $" + g.searchUsd.toFixed(4), "(free within the first 5,000 a month); limit $" + MAX_USD); log("COST fish:", v.bytes, "bytes with", v.model, "= $" + v.usd.toFixed(4)); }
await fs.writeFile(path.join(out, "cost.json"), JSON.stringify(cost, null, 1));
await output("found", "true"); await output("template", topic);
