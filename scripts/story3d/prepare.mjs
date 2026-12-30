// scripts/story3d/prepare.mjs <outDir> [--stub]
// Step 1 of 3. Picks a story that fits, gets a fact-checked script, makes
// the narration with word timestamps (narrate.mjs) and plans the shots into
// timeline.json, which the Blender render and the assembly both follow.
//
// Env: SUPABASE_*, GEMINI_API_KEY, FISH_API_KEY, STORY_VOICE_ID
//      STORY_ID   optional: use this story (a script in drafts.json wins
//                 over the generator)
//                 "hand:<name>" uses stories/<name>.json, a real story that is
//                 not on the site, with a script written by hand: its sources
//                 are read and every line is fact-checked before the voice
//      TEMPLATE   optional: only use stories for this template; this is how
//                 one that is still being tested gets its test draft
//      NOT_AGAIN  JSON { templates, categories, sets }: what the videos right
//                 before and after this one and the others of that day have
//                 (slots.mjs), so not again
//      VOICE_SPEED  multiplies the speed of every line (default 1.0)
//      DAYS       how far back to look for a story (default 5)
//      REUSE      "saved" (default): a script and voice we already have are
//                 used again and cost nothing; "voice": same script, new voice
//                 take; "script": write a new script
//      TEST=true  with TEMPLATE: the fixed script in fixtures/<template>.json
//                 and one saved voice take. For building and testing the
//                 picture. Never calls Gemini, never reads the database.
//      SLOT_AT    the publish time this run works for
//      BATCH_WAIT_MIN  minutes to wait for Gemini's batches (default 100)
// Gemini not ready yet is normal too: the run ends green with found=waiting,
// and the next one goes on with the same story. If no later run could make the
// publish time any more, it ends with found=false.
// No suitable story is normal: it ends green, with found=false, and the
// publish time stays empty; the score a story needs is never lowered for it.
// A day also has a limit on new scripts (perDay() + 2). Anything else that is off (no
// Fish credit, a missing key, the Gemini limit) fails the run.
// --stub: no keys, silent narration of a realistic length, for previews.
import fs from "fs/promises";
import path from "path";
import { execFile } from "child_process";
import { createRequire } from "module";
import { promisify } from "util";
import { fileURLToPath } from "url";
import { FPS, TARGETS, SHOTS, ORGANS, STRESS, isInjury, targetOf, stockOf, lookOf, subjectOf, planShots, problems, settle, wordCount } from "./library.mjs";
import { choose, makeScript, research, factCheck, logChecks, geminiCost, MAX_USD } from "./script.mjs";
import * as saved from "./saved.mjs";
import { DAY_LIMIT_GBP } from "../../api/_gemini-budget.js";
import { TEMPLATES, T, live, fill, way } from "./registry.mjs";
import { CATALOG, PLACE } from "./blocks.mjs";
import { castOf, aboutOf, clash } from "./cast.mjs";
import { published, repeats, titleProblems } from "./variety.mjs";
import { canWait, osloTime, aboutName, perDay, dayOf } from "./slots.mjs";
import { narrate, says, checkFish, fishCost } from "./narrate.mjs";
import { geminiConfigured } from "../../api/_gemini.js";

const out = process.argv[2]; const stub = process.argv.includes("--stub");
// --script <dir>: the folder of an earlier run; keep its script and its voice
const from = process.argv.includes("--script") ? process.argv[process.argv.indexOf("--script") + 1] : "", test = process.env.TEST === "true", REUSE = process.env.REUSE || "saved"; if (test) process.env.GEMINI_API_KEY = "";
const old = from ? JSON.parse(await fs.readFile(path.join(from, "script.json"), "utf8")) : test ? JSON.parse(await fs.readFile(fileURLToPath(new URL("./fixtures/" + process.env.TEMPLATE + ".json", import.meta.url)), "utf8")) : null; const oldCost = from ? JSON.parse(await fs.readFile(path.join(from, "cost.json"), "utf8").catch(() => "null")) : null;
const log = (...a) => console.log("[story3d]", ...a);
const { GITHUB_OUTPUT } = process.env; const STORY_ID = old ? old.story : process.env.STORY_ID; const DAYS = Number(process.env.DAYS || 5), ONLY = process.env.TEMPLATE || ""; if (ONLY) T(ONLY);
const NOT = { templates: [], categories: [], sets: [], ...JSON.parse(process.env.NOT_AGAIN || "{}") };
const output = async (k, v) => { if (GITHUB_OUTPUT) await fs.appendFile(GITHUB_OUTPUT, k + "=" + v + "\n"); };
const drafts = JSON.parse(await fs.readFile(fileURLToPath(new URL("./drafts.json", import.meta.url)), "utf8"));
await fs.mkdir(out, { recursive: true });

async function nothing(why) { log("no video today:", why); console.log("::notice::3D story: " + why); await output("found", "false"); process.exit(0); }

const topicOf = (m) => m.topic || (m.target ? "injury" : "stock");
async function pick() {
  const kept = old && { ...old.pick, made: old, topic: topicOf(old), target: old.target, trend: old.trend };
  if ((stub || test) && old) return { ...kept, story: { id: old.story, headline: old.headline || old.script.headline_card, source: test ? "Test" : "ESPN", category: "sports", article_url: "https://www.espn.com/x", article_published: "2026-12-06T18:00:00Z" } };
  if (stub) { const id = STORY_ID || Object.keys(drafts)[0], d = drafts[id]; return { topic: topicOf(d), story: { id, headline: "(stub)", source: "ESPN", category: "sports", article_url: "https://www.espn.com/x", article_published: "2026-11-26T22:23:00Z" }, made: { ...d, checks: [] }, target: d.target || null, trend: d.trend }; }
  // No point in writing a script we can't have read out.
  if (!old) await checkFish();
  if (/^hand:[\w-]+$/.test(STORY_ID || "")) return byHand(STORY_ID.slice(5), kept);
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
  const use = ONLY ? [ONLY] : live().filter((t) => !NOT.templates.includes(t)); log("templates:", use.join(", ")); for (const k in NOT) if (NOT[k].length) log("not again on this day or in a row,", k + ":", NOT[k].join(", "));
  // The owner's rules on topics (variety.mjs). A run by hand may break them.
  const shorts = published((await saved.get("shorts")) || []), at = Date.parse(process.env.SLOT_AT || "") || Date.now(), again = (c) => (ONLY || STORY_ID ? "" : repeats(c, shorts, at)); for (const r of shorts.slice(0, 5)) log("shown before:", String(r.at).slice(0, 10), r.theme + (r.part ? " (" + r.part + ")" : ""), "|", r.title);
  // A video made by hand counts, too: never more a day than planned.
  if (process.env.SLOT_AT && !ONLY && !STORY_ID && shorts.filter((r) => dayOf(r.at) === dayOf(at)).length >= perDay()) await nothing("that day already has its Short");
  const id = (c) => c.story.id + ":" + c.topic, auto = !ONLY && !STORY_ID, writing = auto && (await saved.get("writing")), judge = (news) => choose(data, STORY_ID ? [] : done.map((d) => d.headline), ONLY ? [ONLY] : live(), ONLY ? [] : NOT.templates, news, shorts);
  // The set is chosen here, for free, so that no two videos of a day share one.
  const other = (c) => { const t = T(c.topic), no = again(c); if (no) return no; c.cast = castOf(t, c.story, c, ONLY ? [] : NOT.sets); if (c.cast && c.cast.taken) return "the set " + c.cast.taken; return ONLY ? "" : clash(aboutOf(t, c.story, c.cast), NOT); };
  // A script that is half done comes first: its steps are paid for, and new
  // stories would only add another wait.
  let all = writing ? (await judge(false)).filter((c) => id(c) === writing.id && !other(c)) : []; if (all.length) log("going on with the script of an earlier run"); else all = await judge(true);
  // Asked for by name: then our own text check is enough.
  if (STORY_ID && !all.length && targetOf(data[0]) && use.some(isInjury)) all.push({ story: data[0], topic: use.find((t) => isInjury(t) && T(t).targets.includes(targetOf(data[0]))) || "injury", score: 0, reason: "asked for", target: targetOf(data[0]), trend: null, sport: lookOf(data[0]) }); const fits = all.filter((c) => !ONLY || c.topic === ONLY); log(data.length, "stories,", all.length, "fit a 3D template" + (ONLY ? ", " + fits.length + " of them " + ONLY : "") + ":"); for (const c of all) log("  ", c.score + "/10, friend test " + (c.friend || "-"), c.theme || "", c.topic, "|", c.story.headline, "|", c.reason);
  if (!fits.length) await nothing("no story is strong enough for a 3D video");
  // Best first. At most two stories a run, and one that failed is never paid for again.
  const had = await saved.getMany(fits.slice(0, 40).flatMap((c) => ["script:" + id(c), "out:" + id(c)])); let tried = 0;
  const today = "started:" + new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Oslo" }).format(new Date()), most = perDay() + 2;
  for (const c of fits.slice(0, 40)) {
    const key = id(c), done = had["script:" + key], out = had["out:" + key];
    if (out && REUSE !== "script") { log("skipped, failed before:", c.story.headline, "|", out.why); continue; }
    // A finished script was written for one set, so it has to be free on this day.
    const used = done && REUSE !== "script" && !ONLY ? again(c) || clash(aboutOf(T(c.topic), c.story, done.pick.cast), NOT) : other(c); if (used) { log("kept for another day:", c.story.headline, "|", used); continue; }
    if (done && REUSE !== "script" && !ONLY && titleProblems(done.made.script.title).length) { log("skipped, its saved title breaks the rules:", done.made.script.title); continue; }
    if (done && REUSE !== "script") { log("saved script, no Gemini needed:", c.topic, "|", c.story.headline); return { ...c, ...done.pick, story: c.story, made: done.made }; }
    if (++tried > 2) break;
    // Never the whole day's Gemini money on stories that turn out too weak.
    if (auto && !(writing && writing.id === key)) { const n = Number(((await saved.get(today)) || {}).n) || 0; if (n >= most) { log(n + " scripts were started today, that is the limit"); break; } await saved.put({ [today]: { n: n + 1 } }); }
    log("trying:", c.topic, "|", c.story.headline);
    if (auto) await saved.put({ writing: { id: key } });
    try { const made = await makeScript(c), { story: _, ...pick } = c; made.sources = made.sources.map(({ text, ...x }) => x); await saved.put({ ["script:" + key]: { made, pick } }); if (auto) await saved.take("writing"); return { ...c, made }; }
    catch (e) { if (!e.unfit) throw e; log("skip:", c.story.headline, "|", e.message); await saved.put({ ["out:" + key]: { why: e.message.slice(0, 300) } }); if (auto) await saved.take("writing"); }
  }
  await nothing("no story passed the checks");
}

/** Is the story on our own site, too? Then the description links to it.
 *  "site": words from the headline that only this story has. */
async function onSite({ story, site }) {
  if (!site || !process.env.SUPABASE_URL) return story;
  const { createClient } = await import("@supabase/supabase-js");
  const { data, error } = await createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY).from("published_stories").select("id, headline, created_at").eq("status", "ready").ilike("headline", "%" + site + "%").gte("created_at", new Date(Date.parse(story.article_published) - 864e5).toISOString()).order("created_at", { ascending: true }).limit(8);
  if (error) throw new Error("could not look for the story on the site: " + error.message);
  for (const d of data) log("on our site:", d.created_at.slice(0, 16), d.id, d.headline); if (!data.length) log("on our site: nothing about", site);
  return story;
}
/** A story and script written by hand. Nothing is repaired here: a line the
 *  sources do not support stops the run, before any voice is recorded. */
async function byHand(name, kept) {
  const h = JSON.parse(await fs.readFile(fileURLToPath(new URL("./stories/" + name + ".json", import.meta.url)), "utf8")), { topic, target } = h, story = await onSite(h);
  if (kept) return { ...kept, story };
  const script = settle(h.script), bad = [...problems(script, topic), ...titleProblems(script.title)]; if (bad.length) throw new Error("script breaks the rules: " + bad.join(" "));
  const { sources } = await research({ story, topic, target, object: h.object, urls: h.urls }); for (const s of sources) if (s.id !== "S1") log("read", s.id, s.url, "|", s.text.replace(/\s+/g, " ").slice(0, 700));
  for (const re of h.show || []) for (const s of sources) { const m = s.text.match(new RegExp(".{0,160}" + re + ".{0,160}", "i")); if (m) log("in", s.id + ":", m[0]); }
  const checks = await factCheck(script, sources); logChecks(checks); const no = checks.filter((c) => c.verdict === "unsupported"); if (no.length) throw new Error(no.length + " claim(s) without a source: " + no.map((c) => c.line).join(" | "));
  return { story, topic, target, theme: h.theme, part: target || null, object: h.object, trend: null, made: { script, checks, sources: sources.map(({ text, ...x }) => x), look: h.look } };
}

async function waiting(e) {
  if (!e.waiting) throw e; const at = process.env.SLOT_AT; log(e.message);
  if (at && !canWait(at)) await nothing("Gemini's answer is not in yet and " + osloTime(at) + " is close; the script is kept for a later video");
  console.log("::notice::3D story: " + e.message + ". " + (at ? "The next run goes on from here." : "Start this run again (Re-run all jobs) to go on from here.")); await output("found", "waiting"); process.exit(0);
}
const got = await pick().catch(waiting), { story, made, target = null, trend = null, topic } = got; const script = settle(made.script);
const M = T(topic), by = (x) => (x && x.by ? x[x.by === "unit" ? (script.amount || {}).unit : got[x.by]] || Object.values(x)[1] : x);      // a fixed value, or one that depends on the story
const cast = got.cast || castOf(M, story, got), outfit = by(M.outfit), env = by(M.place), look = (cast && cast.outfit) || made.look || (outfit === "sport" ? got.sport || lookOf(story) : outfit), place = PLACE[env] ?? env;
if (cast) log("set:", cast.place + (cast.words ? " (" + cast.words + " points from the story's words)" : " (default)") + (cast.show ? ", then " + cast.show : "") + (cast.organ ? ", inside: " + cast.organ : "") + ", " + cast.light + ", outfit " + look + (cast.only ? "; only the headline line" : "")); const part = target || (got.organ === "legs" ? "quadriceps" : got.organ) || null, subject = subjectOf(topic, script, got);
log("topic:", topic, "| shows:", part || (subject && (subject.object ? subject.object + " " + subject.size + " m" : subject.ball ? subject.ball + " " + subject.move : subject.count + " " + (subject.thing || subject.unit) + ", " + subject.key)) || "", "| place and outfit:", place || look, look);
for (const r of made.scores || []) log("score:", "round " + r.round + " script " + r.n + (r.chosen ? " (chosen)" : ""), "hook", r.hook, "tension", r.tension, "clarity", r.clarity, "pacing", r.pacing, "accuracy", r.accuracy, "swipe flags", (r.flagged || []).length); const bad = problems(script, topic, trend); if (bad.length) throw new Error("script breaks the rules: " + bad.join(" "));
log("story:", story.headline, "(" + story.source + ")"); log("script:", wordCount(script.lines), "words"); if (made.note) log("note:", made.note); for (const l of script.lines) log("  ", l.shot.padEnd(9), l.delivery.padEnd(8), l.text);
// What the video is about, for the rules on topics and the results table.
const hurt = got.part || target || null, theme = got.theme || (hurt || isInjury(topic) ? "injury" : "world");
await fs.writeFile(path.join(out, "script.json"), JSON.stringify({ ...made, story: story.id, topic, target, trend, look, pick: { ...(got.cast ? { cast: got.cast } : {}), organ: got.organ, agent: got.agent, place: got.place, side: got.side, sport: got.sport, move: got.move, theme, part: hurt }, sources: (made.sources || []).map(({ text, ...x }) => x) }, null, 1));

// One voice take per script: record it once, then keep it. A test render only
// ever uses the take in fixtures/voice/ (a free stand-in voice): no Fish.
const said = says(script.lines);
async function kept(dir) {
  if (stub || !dir || REUSE === "voice") return null; const wav = path.join(dir, "narration.wav"); if (!(await fs.stat(wav).catch(() => null))) return null;
  let v = JSON.parse(await fs.readFile(path.join(dir, "voice.json"), "utf8").catch(() => "null")); // runs from before voice.json: the same is in the timeline
  if (!v) { const t = JSON.parse(await fs.readFile(path.join(dir, "timeline.json"), "utf8").catch(() => "null")); if (t) v = { said: says(t.lines), seconds: t.seconds, words: t.words, lines: t.lines }; }
  if (!v || v.said !== said) return null; await fs.copyFile(wav, path.join(out, "narration.wav")); log("voice: the saved take, nothing recorded"); return v;
}
async function standIn() {
  const f = (x) => fileURLToPath(new URL("./fixtures/voice/" + topic + x, import.meta.url)), v = JSON.parse(await fs.readFile(f(".json"), "utf8").catch(() => "null"));
  if (!v || v.said !== said) throw new Error("no saved test voice for " + topic + (v ? " with this script" : "") + "; record it once with: node scripts/story3d/fixtures/voice.mjs " + topic);
  await promisify(execFile)(createRequire(import.meta.url)("ffmpeg-static"), ["-y", "-v", "error", "-i", f(".ogg"), "-ar", "44100", "-ac", "2", path.join(out, "narration.wav")]); log("voice:", v.by + "; Fish Audio is not called"); return v;
}
let voice = test && !stub ? await standIn() : await kept(from); if (!voice) { if (!stub && from) await checkFish(); voice = { said, ...(await narrate(script.lines, out, { stub })) }; }
await fs.writeFile(path.join(out, "voice.json"), JSON.stringify(voice));
const { lines, words } = voice;
const total = Math.round(voice.seconds * FPS) / FPS; const label = target ? TARGETS[target].label : subject && subject.name ? subject.name + " " + subject.say : subject && subject.organ ? { ...ORGANS, ...STRESS }[subject.organ] : ""; const plan = planShots(lines, total, words, topic, script, label, cast), { shots, check } = plan;
log("change check: something new at", check.changes, "moments, on average every " + check.average + "s, longest gap " + check.longest + "s (limit " + check.window + "s)" + (check.added.length ? "; added: " + check.added.join(", ") : "; nothing to add")); if (!check.ok) console.log("::warning::3D story: a gap of " + check.longest + "s without a change is left");
const pub = story.article_published || story.created_at; const row = Object.fromEntries(["id", "headline", "description", "source", "category", "article_url", "slug", "created_at", "entities"].filter((k) => story[k] != null).map((k) => [k, story[k]]));
const about = aboutOf(M, story, cast, place || look); // also in the timeline, for a redo of the last step
const tl = {
  about: aboutName(about), theme, part: hurt, fps: FPS, width: 1080, height: 1920, samples: 5, seconds: total, voiceSpeed: Number(process.env.VOICE_SPEED || 1), topic, contact: !!M.shots.clash, look, place, light: M.light || (cast && cast.light) || undefined, target: part, trend, subject, label, scene: script.scene || null, impact: plan.impact, lines, words, shots, overlays: plan.overlays, check, narration: "narration.wav",
  card: M.card.rows === "recovery" ? { kick: TARGETS[target].name || TARGETS[target].label + " injury", title: M.card.title, rows: script.recovery, note: M.card.note }
    : { kick: "By the numbers", big: true, rows: script.figures || [], title: script.card_title || way(M.card.title, trend), note: fill(M.card.note, { key: subject && subject.key ? (/^Real size/.test(subject.key) ? subject.key : "In this video, " + subject.key) : "" }) },
  show: M.overlays,
  headline: { text: script.headline_card, by: test ? "Test video, not a real story" : "Reported by " + story.source + (pub ? ", " + new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric" }).format(new Date(pub)) : "") },
  title: script.title, sources: (made.sources || []).map(({ id, title, url }) => ({ id, title, url })), story: row,
};
await fs.writeFile(path.join(out, "timeline.json"), JSON.stringify(tl, null, 1));
log(total.toFixed(1) + "s video,", shots.filter((s) => SHOTS[s.kind].d3).reduce((n, s) => n + s.frames - (s.freeze || 0), 0), "3D frames in", shots.length, "shots:", shots.map((s) => (s.was ? s.was + (s.move ? "=" + s.move : "") + " @" + s.place : s.kind) + " " + (s.frames / FPS).toFixed(1)).join(", "));
if (total < 22 || total > 50) throw new Error("video length out of range: " + total.toFixed(1) + "s");
const g = (oldCost && oldCost.gemini) || geminiCost(), v = fishCost(); const cost = { gemini: g, fish: v };
if (!stub) { log("COST gemini:", g.calls, "calls,", g.in, "tokens in,", g.out, "out (" + g.models.join(", ") + ") = $" + g.tokensUsd.toFixed(4), "+", g.searches, "searches = $" + g.searchUsd.toFixed(4), "(free within the first 5,000 a month); retries", (g.retries || 0) + "; limits $" + MAX_USD + " a video, £" + DAY_LIMIT_GBP + " a day"); log("COST fish:", v.bytes, "bytes with", v.model, "= $" + v.usd.toFixed(4)); }
await fs.writeFile(path.join(out, "cost.json"), JSON.stringify(cost, null, 1));
await output("found", "true"); await output("template", topic); log("this video:", about.category, "|", topic, "|", about.sets.join(", ")); await output("about", aboutName(about));
