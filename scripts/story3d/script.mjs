// scripts/story3d/script.mjs
// Script generator for "Story behind the headline". One video is about 7
// Gemini calls, and never more than 14:
//   1. research    ONE Google Search per story, ever; we fetch the pages it
//                  used and keep only reliable ones
//   2. drafts      three short versions in one answer
//   3. scores      a separate call scores them (hook, tension, clarity,
//                  pacing, accuracy, swipe test) and lists what is wrong
//   4. final script  the only call that may "think": it writes the final
//                  version from the best draft and the editor's notes
//   5. fact-check  every line against the saved pages, with a quote that code
//                  looks up in the page; and the scores of the final text
//   6. what failed is replaced by the checker's own correction or cut, by
//      code, and only the new words are checked again. If that is not enough
//      there is ONE rewrite; then the story is skipped for good.
// Rules code can check (problems() in library.mjs) are repaired by code
// (tidy), not by asking again. Every answer is saved (saved.mjs), so a test
// or a second try never pays for the same question twice.
// All of it goes through the Batch API (half price), so a step can take
// minutes or hours; a later run picks up where this one stopped.
// No fallback to another model: without grounding there is no video.

import { geminiGenerate } from "../../api/_gemini.js";
import { submit, collect, book, cancel, costOf, mostOf } from "../../api/_gemini-batch.js";
import * as saved from "./saved.mjs";
import { SHOTS, TARGETS, LOOKS, LAST_LINE, WORDS, DELIVERY, impactOf, settle, OBJECTS, LONG, SIZE, ORGANS, AGENTS, MOVES, HIT_TARGETS, problems, isMedical, isReliable, avoid, targetOf, stockOf, headHit, STRESS, isInjury } from "./library.mjs";
import { THEMES, TITLE_RULE, titleProblems, whatWorked } from "./variety.mjs";
import { TEMPLATES, T, live, fill, way } from "./registry.mjs";

const log = (...a) => console.log("[story3d]", ...a);
const SEARCH_USD = 0.014;                          // one search, after 5,000 free ones a month
const spent = { calls: 0, in: 0, out: 0, searches: 0, retries: 0, usd: 0, models: new Set() };
export const geminiCost = () => { const { usd, ...s } = spent; return { ...s, models: [...s.models], tokensUsd: usd, searchUsd: s.searches * SEARCH_USD }; };
/** What this video cost so far. paid: a person started a finished video again
 *  (frames_from), so its old cost no longer counts for MAX_USD. */
export const alreadySpent = (c, paid = false) => { if (paid) before = c.tokensUsd || 0; spent.calls += c.calls; spent.in += c.in; spent.out += c.out; spent.searches += c.searches; spent.retries += c.retries || 0; spent.usd += c.tokensUsd || 0; for (const m of c.models) spent.models.add(m); };
const count = (c, note) => { if (!c) return; spent.calls++; spent.in += c.in; spent.out += c.out; spent.searches += c.searches; spent.usd += c.usd; spent.models.add(c.model); log("$" + c.usd.toFixed(4), note, "(" + c.model + ": " + c.in + " in, " + (c.out - c.thinking) + " out, " + c.thinking + " thinking)"); };
// Never more than this for one video. The limit for the whole day, everything
// together, is in api/_gemini-budget.js.
export const MAX_USD = 0.3;
let before = 0;                                   // spent by an earlier run; see alreadySpent
// Each step: the most it may write, "thinking" included. Only the final
// script thinks; everywhere else that was most of the bill. lite: judging, not
// writing, so the cheaper Flash-Lite may do it. Not the fact-check: Flash-Lite
// let false claims through there.
const STEPS = {
  "story pick": { max: 4000, lite: true }, research: { max: 2500 }, drafts: { max: 6500 }, scores: { max: 2500, lite: true }, "final script": { max: 16000, thinking: "medium" },
  "fact-check": { max: 4000 }, "final scores": { max: 1000, lite: true }, pictures: { max: 1500, lite: true },
};
const FLASH = process.env.GEMINI_MODEL || "gemini-flash-latest", FLASH_LITE = "gemini-flash-lite-latest";
// "compare": Flash decides, Flash-Lite answers the same question and the log
//            shows both side by side ("compare" lines). About $0.01 a video.
// "on":      Flash-Lite decides. Only after the comparison looked good.
const LITE = process.env.GEMINI_LITE || "compare";

// ONE second try per video, whatever went wrong: a broken answer, a rewrite or
// a picture. After that the run stops.
export const canRetry = () => spent.retries < 1;
export function useRetry(why) { if (!canRetry()) throw new Error("stopped: " + why + ", and the one retry for this video is used"); spent.retries++; log("the one retry for this video goes to:", why); }

// Every question goes through the Batch API: half price, answered when Google
// has room. The run waits up to BATCH_WAIT_MIN minutes in total; after that it
// throws with `waiting`, and the next run goes on where this one stopped,
// because questions, jobs and answers are all kept in the database.
const POLL = Number(process.env.BATCH_POLL_MS || 0), started = Date.now(), stopAt = () => started + Number(process.env.BATCH_WAIT_MIN || 100) * 60000, nap = (ms) => new Promise((q) => setTimeout(q, ms)), open = new Map();
/** Gives up on what is still open at Google (pictures nobody comes back for). */
export const giveUp = () => Promise.all([...open.values()].map(cancel));
/** Several questions at once; nothing is left running when one of them fails. */
export async function together(list) { const r = await Promise.allSettled(list), bad = r.find((x) => x.status === "rejected" && !x.reason.waiting) || r.find((x) => x.status === "rejected"); if (bad) throw bad.reason; return r.map((x) => x.value); }
async function answer(job, until) {
  for (let t0 = Date.now(); ; ) {
    let got = null; try { got = await collect(job); } catch (e) { if (e.reason === "404") return { error: "the job is gone", reason: "empty", usage: null, searches: 0 }; if (!/^(network|429|5\d\d)$/.test(e.reason)) throw e; }
    if (got) return got; if (Date.now() >= until()) throw Object.assign(new Error("Gemini is still working on: " + job.what), { waiting: true });
    await nap(POLL || (Date.now() - t0 < 3e5 ? 15000 : 60000));
  }
}
const send = async (q, model, what) => { for (let k = 0; ; k++) try { return await submit(q, model, what); } catch (e) { if (k > 2 || !/^(network|429|5\d\d)$/.test(e.reason)) throw e; log("could not send", what + ":", e.message); await nap(POLL || 30000 * (k + 1)); } }; // nothing was asked yet, so this is not the retry

async function question(what, o, step, model, { until = stopAt, extra = false } = {}) {
  // "new script" asks everything about the script again, once per workflow run.
  const fresh = process.env.REUSE === "script" && !["story pick", "research", "pictures"].includes(what), id = saved.hash([model, what, step.max, step.thinking, o, ...(fresh ? [process.env.GITHUB_RUN_ID] : [])]), key = "ask:" + id, tag = extra ? what + ", to compare" : what;
  const old = await saved.get(key); if (old) { count(old.cost, tag + ", answered earlier"); if (old.retried && !extra) spent.retries++; return old; }
  let low = false, retried = false;
  for (let n = 1; ; n++) {
    const slot = "job:" + id + ":" + n, q = { ...o, maxTokens: step.max, thinking: low ? "low" : step.thinking || "minimal" }; let job = await saved.get(slot), got, cost, why;
    if (job && job.why) { why = job.why; count(job.cost, tag + ", failed earlier"); }
    else {
      if (!job) {
        const most = mostOf(q, model); if (spent.usd - before + most > MAX_USD) throw new Error("stopped before passing the Gemini limit of $" + MAX_USD + " per video (spent $" + (spent.usd - before).toFixed(2) + ")");
        try { job = await send(q, model, what); } catch (e) { if (!(o.search && e.reason === "400" && /search|tool|ground/i.test(e.message))) throw e; why = "no-search"; log("the Batch API refused Google Search:", e.message); }
        if (job) { await saved.put({ [slot]: job }); log("sent to Gemini:", tag); }
      }
      if (job) {
        open.set(slot, job); got = await answer(job, until); open.delete(slot); cost = got.usage ? costOf(got, job.model, true) : null;
        if (got.reason === "402-credits") { await saved.take(slot); await book(job, got); throw new Error("Gemini: the prepaid credit is used up"); }
        if (!got.error) { try { if (o.json) parse(got.text); } catch { got.error = got.cut ? "the answer was too long" : "broken JSON"; } if (o.search && !((got.grounding || {}).groundingChunks || []).length) why = "no-search"; }
        if (got.error) why = got.reason === "thinking" ? "thinking" : o.search && got.reason === "refused" && /search|tool|ground/i.test(got.error) ? "no-search" : got.error;
        const keep = { text: got.text, grounding: got.grounding, version: got.version, cost, retried }; if (!why) await saved.put({ [key]: keep });
        if (await saved.take(slot)) await book(job, got); count(cost, tag); if (!why) return keep;
      }
      await saved.put({ [slot]: { why, cost } });
    }
    if (why === "thinking" && !low) { low = true; continue; }
    // The one exception to "batch only": a batch that can't search. One call per story.
    if (why === "no-search") { log("asking the normal API instead, for this one call"); const r = await geminiGenerate({ ...q, what, requireSearch: true, timeoutMs: 120000, totalMs: 240000, models: [model] }), g = { usage: r.usage, searches: ((r.grounding || {}).webSearchQueries || []).length, version: r.version }, keep = { text: r.text, grounding: r.grounding, version: r.version, cost: costOf(g, model, false), retried }; await saved.put({ [key]: keep }); count(keep.cost, tag); return keep; }
    if (extra) throw new Error(why); if (got && got.reason === "refused") { await saved.take(slot); throw new Error(what + ": Google refused the question: " + why); } // the same question would be refused again
    try { useRetry(what + ": " + why); retried = true; } catch (e) { for (let k = 1; k <= n; k++) await saved.take("job:" + id + ":" + k); throw e; } // the next run may ask again
  }
}

/** One question of the chain. → { text, grounding, version } */
export async function ask({ what, ...o }) {
  const step = STEPS[what]; if (!step) throw new Error("no output limit set for the step " + what);
  if (!step.lite || LITE === "on") return question(what, o, step, step.lite ? FLASH_LITE : FLASH);
  let end = Infinity; const main = question(what, o, step, FLASH), other = question(what, o, step, FLASH_LITE, { extra: true, until: () => Math.min(end, stopAt()) }).catch((e) => ({ error: e.message }));
  main.then(() => (end = Date.now() + 4 * 60000), () => (end = 0)); const r = await main, l = await other; compare(what, r, l); return r;
}
/** Flash and Flash-Lite side by side, one line each, for a person to read. */
function compare(what, a, b) {
  const say = (t) => log("compare", what + ":", t); if (b.error) return say("Flash-Lite gave no answer: " + b.error);
  try {
    if (what === "story pick") { const get = (r) => Object.fromEntries((r.text.match(/\{[^{}]*"n"[^{}]*\}/g) || []).map((m) => { try { const p = JSON.parse(m); return [p.n, p.template === "skip" ? "skip" : p.template + " " + p.fit]; } catch { return [0, ""]; } })), x = get(a), y = get(b), odd = Object.keys(x).filter((n) => x[n] !== y[n]); say(Object.keys(x).length + " stories, " + odd.length + " differ (Flash | Flash-Lite)"); for (const n of odd) say("  story " + n + ": " + x[n] + " | " + (y[n] || "no answer")); return; }
    const x = parse(a.text), y = parse(b.text), rows = (r) => r.pictures || r.scores || [], one = (r) => (!r ? "no answer" : r.rating ? r.rating + (/broken|empty/.test(r.rating) ? " (" + r.why + ")" : "") : ["hook", "tension", "clarity", "pacing", "accuracy"].map((k) => r[k]).join("/") + ", flagged " + ((r.flagged || []).map((f) => f.line).join(",") || "none"));
    rows(x).forEach((r, i) => say(i + 1 + ": " + one(r) + " | " + one(rows(y)[i]) + (i ? "" : "   (Flash | Flash-Lite)")));
  } catch { say("Flash-Lite's answer could not be read"); }
}
export const parse = (t) => { const m = t.replace(/^```(?:json)?|```$/gm, "").match(/\{[\s\S]*\}/); if (!m) throw new Error("the model returned no JSON"); return JSON.parse(m[0]); };
const norm = (s) => String(s).toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, " ").trim();

/* ── which story fits which template? ── */
const list = (o) => Object.entries(o).map(([k, v]) => k + " (" + v + ")").join(", "), any = (a) => a.map((k) => JSON.stringify(k)).join("|");
export const FRIEND = 8;   // the friend test, out of 10; below this there is no video either
export const FIT = 7;      // out of 10; below this there is no video
const SPORT = LOOKS.filter((l) => l !== "office");
// What a template can ask the picker to add, and what our own text and models
// have to say about it. check: → true, or why the story can't be used.
const FIELDS = {
  target: { ask: (t) => `"target": ${any(t.targets)}`, check: (c, p, t) => { c.target = targetOf(c.story) || (t.heads && headHit(c.story) ? "concussion" : null); return !c.target ? "no injury our shots can show" : t.targets.includes(c.target) || "this template can't show: " + c.target; } },
  sport: { ask: () => `"sport": ${any(SPORT)} ("football" is American football, "soccer" is association football, "athletics" every other sport)`, check: (c, p) => { c.sport = SPORT.includes(p.sport) ? p.sport : "athletics"; return true; } },
  side: { ask: () => `"side": "left"|"right"|"unknown"`, check: (c, p) => { c.side = p.side; return true; } },
  direction: { ask: () => `"direction": "up"|"down"`, check: (c) => { c.trend = stockOf(c.story); return !!c.trend || "no clear price move of 5% or more"; } },
  object: { ask: () => `"object": ${any(Object.keys(OBJECTS))}`, check: (c, p) => { c.object = p.object; return !!OBJECTS[p.object] || "no model of " + p.object; } },
  organ: { ask: (t) => `"organ": ${any(t.organs || Object.keys(ORGANS))}`, check: (c, p, t) => { c.organ = p.organ; return (t.organs || Object.keys(ORGANS)).includes(p.organ) || "no model of " + p.organ; } },
  agent: { ask: () => `"agent": what the blood carries, ${any(Object.keys(AGENTS))}`, check: (c, p) => { c.agent = AGENTS[p.agent] ? p.agent : "cells"; return true; } },
  place: { ask: () => `"place": "clinic"|"track" (track when the story is about exercise or sport)`, check: (c, p) => { c.place = p.place === "track" ? "track" : "clinic"; return true; } },
  move: { ask: () => `"move": ${any(Object.keys(MOVES))}, with the right sport: ${Object.entries(MOVES).map(([k, m]) => k + " (" + m.sports.join(", ") + ")").join(", ")}`, check: (c, p) => { c.move = p.move; return (!!MOVES[p.move] && MOVES[p.move].sports.includes(p.sport)) || "no model of a " + p.sport + " " + p.move; } },
};
const catalog = (ids) => ids.map((id) => { const t = T(id), v = { objects: list(OBJECTS), organs: list(ORGANS), ...SIZE }; return "- " + id + ": " + fill(t.fits, v) + (t.pick || []).filter((k) => FIELDS[k]).map((k, i) => (i ? "; " : " ALSO GIVE ") + FIELDS[k].ask(t)).join("") + (t.pick && t.pick.length ? "." : ""); }).join("\n");

/** Reads every candidate story ONCE; the answer is kept, so a run only pays
 *  for stories that are new since the last one. → the ones that fit, best
 *  first: [{ story, topic, score, reason, target, trend, organ, … }]
 *  use: the templates in the list; not: the templates of the videos next to
 *  this one. A story whose best template is taken waits for a later slot.
 *  news: false = only stories judged before; asks nothing. */
export async function choose(stories, made = [], use = live(), not = [], news = true, shorts = []) {
  const rules = saved.hash([catalog(use), use, THEMES, "friend test 1"]), key = (s) => "pick:" + rules + ":" + s.id, all = stories.filter((s) => !avoid(s, use)).slice(0, use.length > 1 ? 240 : 160), known = await saved.getMany(all.map(key));
  const fresh = all.filter((s) => !(key(s) in known)); log("picker:", all.length, "stories,", all.length - fresh.length, "already judged");
  // A list that was sent has to be asked for again word for word, also when
  // there are newer stories by now: so the lists are kept until they are answered.
  const asked = "picking:" + rules; let parts = await saved.get(asked);
  if (!news) parts = null; else if (!parts && fresh.length) { parts = []; for (let i = 0; i < Math.min(fresh.length, 120); i += 40) { const part = fresh.slice(i, i + 40); parts.push({ ids: part.map((s) => s.id), o: pickQuestion(part, made, use, shorts) }); } await saved.put({ [asked]: parts }); }
  if (parts) { let got; try { got = await together(parts.map((p) => pickFrom(p))); } catch (e) { if (!e.waiting) await saved.take(asked); throw e; } const put = Object.fromEntries(parts.flatMap((p, k) => p.ids.map((id, i) => ["pick:" + rules + ":" + id, got[k][i] || { template: "skip", fit: 0, reason: "no answer" }]))); await saved.put(put); await saved.take(asked); Object.assign(known, put); }
  const out = []; for (const s of all) { const p = known[key(s)], c = p && settlePick(s, p, use); if (c && !not.includes(c.topic) && !made.some((h) => sameEvent(s, h))) out.push(c); }
  return out.sort((a, b) => b.friend + b.score - a.friend - a.score);
}
/** Our own check against recent videos, because a saved answer is older. */
const big = (t) => new Set(String(t).toLowerCase().replace(/['’]s\b/g, "").split(/[^a-z0-9$]+/).filter((w) => w.length > 3));
export function sameEvent(s, headline) { const people = (s.entities && s.entities.people) || []; if (people.some((p) => p && headline.toLowerCase().includes(String(p).toLowerCase()))) return true; const a = big(s.headline), b = big(headline), n = [...a].filter((w) => b.has(w)).length; return n >= 3 && n / Math.min(a.size, b.size) >= .5; }
const hint = (s) => { const t = targetOf(s), m = !t && stockOf(s); return t ? " (our text check: " + TARGETS[t].label.toLowerCase() + " injury)" : m ? " (our text check: share price move)" : ""; };
async function pickFrom({ ids, o }) {
  const { text } = await ask({ what: "story pick", ...o });
  // Read entry by entry, so one broken entry does not cost the whole answer.
  const out = []; for (const m of text.match(/\{[^{}]*"n"[^{}]*\}/g) || []) try { const p = JSON.parse(m); if (ids[p.n - 1]) out[p.n - 1] ??= p; } catch { /* that story counts as skipped */ } if (!out.some(Boolean)) throw new Error("the story picker gave no usable answer"); return out;
}
function pickQuestion(all, made, use, shorts) {
  return { system: `You pick stories for "Story behind the headline": 30-second 3D animations that show ONE physical moment behind a news story. Read EVERY story and give it the one template that shows it best, or "skip".
TEMPLATES
${catalog(use)}
RULES
- "skip" when the story is mainly about deaths or victims, violent crime, war violence or terror, also when a template would technically fit. A disaster only if the story is about the science, not the people hurt. "skip" celebrity gossip and a real person's private illness. When in doubt, skip.
- The template must explain the story, not just decorate it. Is there a moment that makes someone hold their breath, or say "I had no idea"?
- fit, 1 to 10: 10 = the story is exactly this, vivid and surprising; 7 = good, worth a video; 5 = forced. Be honest: only 7 and higher gets made, and a day without a strong story simply has no video. Never raise a score to fill the list.
- friend, 1 to 10, is THE FRIEND TEST: did something huge, surprising or almost unbelievable really happen this week, and would a 15-year-old tell a friend about it today? 10 = "no way, that's real?" (a tower caught a whole rocket in mid-air); 8 = they would bring it up themselves; 5 = interesting if you follow the subject; 2 = routine (a normal injury report, a price move, a lottery draw, advice, plans, opinions). Judge what happened, not how loud the headline is. Only 8 and higher gets made.
- theme: what the story is about. ${Object.entries(THEMES).map(([k, v]) => k + " = " + v).join("; ")}.
- If several templates fit, take the one that shows this story most directly. The more special template wins from a general one.
- Go through the stories one by one and ask what physical thing is behind each: the injury in a team report, the ball in a record kick, the money in a transfer, the size of the machine, the organ in a health story.
- ALREADY MADE lists our recent videos. "skip" a story about the same event or the same person's same injury, also when another outlet reports it. Take 2 points off a story that would show the same thing (the same body part, object or organ) as one of the newest 4.
A hint from our text check means the words are there; judge the story yourself.
Reply as JSON with one entry for EVERY story, in order: {"stories": [{"n": 1, "template": "skip", "fit": 0, "friend": 2, "theme": "world", "reason": "at most 5 words"}, {"n": 2, "template": "${use[0]}", "fit": 8, "friend": 9, "theme": "space", "reason": "at most 10 words", …what that template says to also give}]}`,
    contents: [{ role: "user", text: whatWorked(shorts) + (made.length ? "ALREADY MADE, newest first\n" + made.map((h) => "- " + h).join("\n") + "\n\n" : "") + "STORIES\n" + all.map((s, i) => i + 1 + ". [" + s.category + "] " + s.headline + (s.description ? " | " + String(s.description).slice(0, 260) : "") + hint(s)).join("\n") }] };
}
/** One saved answer → a candidate, or null. The model proposes; our own
 *  stored text and models have to agree. */
function settlePick(story, p, use) {
  const no = (why) => { log("  not used:", story.headline, "|", p.template, "|", why); return null; }; if (p.template === "skip") return null; if (!use.includes(p.template)) return no("not a template we can use now");
  const c = { story, topic: p.template, score: Number(p.fit) || 0, reason: String(p.reason || ""), target: null, trend: null }; if (c.score < FIT) return no("fit " + c.score + ": " + c.reason);
  c.friend = Number(p.friend) || 0; if (c.friend < FRIEND) return no("friend test " + c.friend + ": " + c.reason);
  const t = T(c.topic), why = (t.pick || []).filter((k) => FIELDS[k]).map((k) => FIELDS[k].check(c, p, t)).find((r) => r !== true); if (why) return no(why);
  // Our own text check decides what an injury is, not the model.
  c.part = targetOf(story) || c.target || null; c.theme = c.part || p.theme === "injury" || isInjury(c.topic) ? "injury" : THEMES[p.theme] ? p.theme : "world"; return c;
}

/** After the research: a hit needs the collision shots, and only then. */
function settleContact(c, notes) {
  const m = notes.match(/CONTACT:\W*(yes|no|unknown)\W*(.*)/i) || [], r = { contact: (m[1] || "unknown").toLowerCase(), why: (m[2] || "").slice(0, 120) };
  const hit = r.contact === "yes" || (c.target === "concussion" && r.contact !== "no"); log("caused by contact:", r.contact, "(" + r.why + ")");
  if (hit && !HIT_TARGETS.includes(c.target)) throw Object.assign(new Error("the injury came from contact, which we can't show for this body part: " + r.why), { unfit: true });
  if (!hit && c.target === "concussion") throw Object.assign(new Error("a concussion without a collision: " + r.why), { unfit: true });
  if (!(hit && T(c.topic).shots.clash)) c.topic = hit ? "contact" : "injury";
}

/* ── sources ── */
const ENT = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " ", ndash: "-", mdash: "-", rsquo: "'", lsquo: "'", ldquo: '"', rdquo: '"' };
export const htmlToText = (h) => h.replace(/<(script|style|noscript|svg|nav|footer|header|form)\b[\s\S]*?<\/\1>/gi, " ").replace(/<\/(p|li|h\d|div|tr)>/gi, "\n").replace(/<[^>]+>/g, " ")
  .replace(/&(#x?[0-9a-f]+|\w+);/gi, (m, e) => (e[0] === "#" ? String.fromCodePoint(Math.min(0x10ffff, parseInt(e.slice(e[1] === "x" ? 2 : 1), e[1] === "x" ? 16 : 10) || 32)) : ENT[e] || " ")).replace(/[ \t]+/g, " ").replace(/\s*\n\s*/g, "\n").trim();

// Medical journal articles: PubMed Central's own public API for programs
// (its web pages are for people). At most 3 requests a second.
let nextPmc = 0;
async function fetchArticle(id) {
  const url = "https://pmc.ncbi.nlm.nih.gov/articles/PMC" + id + "/", at = Math.max(Date.now(), nextPmc); nextPmc = at + 400; await new Promise((q) => setTimeout(q, at - Date.now()));
  try {
    const r = await fetch("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=" + id, { signal: AbortSignal.timeout(25000) }); if (!r.ok) return { url, text: "", status: r.status };
    const xml = (await r.text()).slice(0, 4e6), get = (t) => (xml.match(new RegExp("<" + t + "\\b[^>]*>([\\s\\S]*?)</" + t + ">")) || [])[1] || "";
    const main = (get("abstract") + "\n" + get("body")).replace(/<(table-wrap|fig|xref|disp-formula|ref-list)\b[\s\S]*?<\/\1>/g, " "); return { url, title: htmlToText(get("article-title")).slice(0, 140), text: htmlToText(main), status: r.status };
  } catch (e) { return { url, text: "", status: e.name }; }
}

async function fetchPage(url) {
  const pmc = url.match(/ncbi\.nlm\.nih\.gov\/(?:pmc\/)?articles\/PMC(\d+)/i); if (pmc) return fetchArticle(pmc[1]);
  try {
    const r = await fetch(url, { signal: AbortSignal.timeout(15000), redirect: "follow", headers: { "User-Agent": "Mozilla/5.0 (compatible; NewsFactCheck/1.0)", Accept: "text/html" } });
    if ((!r.ok || !/html/.test(r.headers.get("content-type") || "")) && !/ncbi\.nlm\.nih\.gov\/(?:pmc\/)?articles\/PMC\d/i.test(r.url || "")) return { url: r.url || url, text: "", status: r.status };
    const moved = (r.url || "").match(/ncbi\.nlm\.nih\.gov\/(?:pmc\/)?articles\/PMC(\d+)/i); if (moved) return fetchArticle(moved[1]);
    const html = (await r.text()).slice(0, 3e6); const title = (html.match(/<title[^>]*>([\s\S]*?)<\/title>/i) || [])[1];
    return { url: r.url || url, title: title ? htmlToText(title).slice(0, 140) : "", text: htmlToText(html), status: r.status };
  } catch (e) { return { url, text: "", status: e.name }; }
}

/** The usable text of a page, up to `max` characters. Injuries: only the parts
 *  about the injury. Share prices: all of it, because the reason for a move is
 *  often in a paragraph that never mentions the shares. */
function relevant(text, target, max = 9000) {
  const re = !target ? /./ : new RegExp(TARGETS[target].find.source + "|heal|recover|weeks|months|return to|recur|re-?injur|pain|pop|surgery|sprint|swing|stride|stretch|lengthen|eccentric|decelerat|mechanism", "i");
  // First what is about the injury; then, while there is room, the paragraphs
  // around it (how the body part is built is often explained without its name).
  const ps = text.split("\n").filter((p) => p.length > 40), hits = ps.map((p) => re.test(p)), keep = new Set(); let used = 0; if (target && !hits.some(Boolean)) return "";
  const take = (i) => { if (i >= 0 && i < ps.length && !keep.has(i) && used + ps[i].length <= max) { keep.add(i); used += ps[i].length + 1; } };
  hits.forEach((h, i) => h && take(i)); for (const d of [1, 2, 3]) hits.forEach((h, i) => { if (h) { take(i - d); take(i + d); } });
  return [...keep].sort((x, y) => x - y).map((i) => ps[i]).join("\n");
}

/** What a template's texts can fill in about this story. */
const vars = (c) => ({
  headline: c.story.headline, summary: c.story.description || "", falls: c.trend < 0 ? "falls" : "rises", injury: c.target ? TARGETS[c.target].label.toLowerCase() : "",
  kind: c.object, object: OBJECTS[c.object], measure: LONG.includes(c.object) ? "length" : "height", organ: c.organ && T(c.topic).id === "body" ? ORGANS[c.organ] : STRESS[c.organ], carries: !c.agent || c.agent === "cells" ? "" : "In the flow shot, " + AGENTS[c.agent] + " drifts among the blood cells.", inside: ["virus", "bacteria", "fat", "sugar", "medicine"].includes(c.agent) ? "flow, " : "organ, ",
  sport: { football: "American football" }[c.sport] || c.sport, ...(MOVES[c.move] ? { move: MOVES[c.move].name, moving: MOVES[c.move].doing, ball: { football: "football", soccer: "soccer ball", basketball: "basketball", baseball: "baseball" }[c.sport], goal: MOVES[c.move].goal[c.sport] } : {}),
});
const PAGE = 5000;         // characters kept of one page: every call after this reads them all
export async function research(c) {
  const { story, target } = c;
  const M = T(c.topic), question = M.research.map((l) => fill(l, vars(c))).join("\n");
  const sources = []; let papers = 0; const seen = new Set(), tried = new Set(); let notes = "";
  // Our own stored summary of the outlet's report always counts as a source.
  sources.push({ id: "S1", url: story.article_url, title: story.source + ": " + story.headline, text: [story.headline, story.description, "This news story was reported by " + story.source + "."].filter(Boolean).join("\n") });
  const medical = () => sources.filter((s) => isMedical(s.url)).length;
  // Some templates need more than the news story itself: the record, the physics, the price of a house.
  const host = (u) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return ""; } }, others = () => sources.filter((s) => host(s.url) !== host(story.article_url)).length;
  const known = (u) => (M.sources.also || []).some((d) => (d[0] === "." ? host(u).endsWith(d) : host(u) === d || host(u).endsWith("." + d)));
  const lacking = () => (M.sources.need === "other sites" && others() < 2 ? "fewer than 2 reliable pages from other sites could be read" : target ? medical() < 2 && "fewer than 2 reliable medical sources could be read" : sources.length < 3 ? "fewer than 2 reliable outlets could be read" : M.sources.need === "medical once" && !medical() && "no reliable medical source could be read");
  // One search per story, ever. So it also names good places to look.
  const kept = await saved.get("research:" + story.id); if (kept) { log("research: saved earlier,", kept.sources.length, "sources"); if (kept.lacking) throw Object.assign(new Error(kept.lacking), { unfit: true }); return kept; }
  const { text, grounding, version: model } = await ask({ what: "research", search: true, requireSearch: true, contents: [{ role: "user", text: question + "\nGood places to look: " + M.sources.lookAt.join(", ") + ". Use at least 3 different sites. Answer in at most 500 words." + (target ? '\nEnd with one line: "CONTACT: yes", "CONTACT: no" or "CONTACT: unknown", and in a few words why: was the injury in this story caused by a tackle, a collision, a blow or a fall onto someone?' : "") }] }); notes = text;
  const chunks = ((grounding && grounding.groundingChunks) || []).map((c) => c.web && c.web.uri).filter(Boolean);
  if (!chunks.length) throw new Error("Gemini answered without Google Search sources");
  const urls = [...new Set([story.article_url, ...(c.urls || []), ...(target ? TARGETS[target].curated : []), ...chunks].filter(Boolean))].slice(0, 24);
  const pages = await Promise.all(urls.filter((u) => !tried.has(u)).map((u) => (tried.add(u), fetchPage(u))));
  for (const p of pages) {
    const key = p.url.split(/[?#]/)[0]; const ok = isReliable(p.url, story) || known(p.url); const body = ok ? relevant(p.text, target, PAGE) : "";
    if (!ok || body.length < 200 || seen.has(key)) { if (!seen.has(key)) log("source skipped:", key.slice(0, 110), ok ? "(no usable text, " + p.status + ")" : "(not on the reliable list)"); seen.add(key); continue; }
    // Four papers are plenty; every page is read again in each check.
    if (/\/articles\/PMC/.test(key) && ++papers > 4) { seen.add(key); continue; }
    seen.add(key); if (sources.length < 9) sources.push({ id: "S" + (sources.length + 1), url: key, title: p.title, text: body });
  }
  log("research by", model + ":", chunks.length, "search results,", sources.length, "usable sources"); for (const s of sources) log("  ", s.id, s.url);
  await saved.put({ ["research:" + story.id]: { notes, sources, lacking: lacking() || "" } });
  if (lacking()) throw Object.assign(new Error(lacking()), { unfit: true });
  return { notes, sources };
}

const pack = (sources) => sources.map((s) => `[${s.id}] ${s.title || ""} ${s.url}\n${s.text}`).join("\n\n");

// Style only: their facts, phrases and comparisons may not be reused.
const EXAMPLES = [`Ninety seconds left. Score tied. And his leg is about to betray him. He sprints. Full speed. Let's slow time down. His leg whips forward like a catapult… and the muscles behind it slam on the brakes. He's tired. So are they. Pop. Players say it feels like being shot from behind. Nobody's there. And the cruel part? Once it tears… it's more likely to tear again. That's what happened this week. The rest of the story, in 30 seconds, on news30.live.`,
  `One wrong step. That's all it takes to lose a season. He plants his foot. Turns. His body twists. His foot doesn't. Freeze. Inside his knee, one small ligament is holding everything together. Snap. Many players say they hear it. And the brutal part? Nobody even touched him. That's what happened this week. The rest of the story, in 30 seconds, on news30.live.`];

const shotsFor = (topic) => Object.entries(SHOTS).filter(([, v]) => v.use[topic]).map(([k, v]) => "- " + k + ": " + v.use[topic]).join("\n");

const FIGURES = `\nfigures: 2 or 3 numbers, all from the sources, seen on screen and never said; if you have none, leave it empty and do not use the figures shot. name: under 26 characters, value: under 12.`;
/** What each kind of story shows, and what is special about writing it. */
const about = (c) => { const a = T(c.topic).script, f = (x) => fill(way(x, c.trend), vars(c)); return { what: f(a.what), who: a.who.map(f).join("\n"), order: f(a.order), impact: f(a.impact.words), shape: f(a.shape), rules: a.rules.map(f).join("\n") }; };

const styleOf = (c) => { const a = about(c); return `You write 30-second scripts for "Story behind the headline", 3D animations people can't stop watching. ${a.what}. It is a scene from a thriller, never a lesson: the moment a viewer feels taught, they swipe.
THE THREE LAWS
1. Story first. Every line moves the story forward: something happens, or something is about to. Cut any line that only explains, defines or gives background. You get ONE short explaining idea in the whole script, one comparison or one look inside, and it has to happen as action ("His leg whips forward like a catapult…"). No second one.
2. Show, don't say. Names of body parts, numbers, sizes and healing times are written on the screen (labels, bars, figures), and the voice NEVER says them. Say "his leg", "his knee", "his head". No "It's called the...", no "Its job is...", no "weeks", "months" or percentages. The only numbers in the voice are the made-up clock, score and steps before time stops.
3. Short. ${WORDS.min}-${WORDS.max} words in total, last line included (aim for 85 to 95: an editor may still cut a line); 14 to 20 lines; 2 to 10 words per line. Fragments are good: "Score tied." "Full speed." "Freeze."
STRUCTURE
1. A moment with stakes, 2 to 4 lines. Line 1 makes someone stop scrolling in two seconds; within three lines, tease what is coming, in your own words (the examples say "his leg is about to betray him"; do not use "betray").
   HOOK CRAFT: first write 6 different openings for yourself and keep the strongest. A strong one names a concrete threat, a contradiction or something the viewer can feel in their own body, and leaves a question open. A clock or a tied score alone is background: the same line or the next must turn it into danger. Never "today we're talking about", no greeting, no filler such as "fans hold their breath".
2. Action, 2 to 4 lines. Quick.
3. One line with delivery "slow" stops time: "Freeze.", "Let's slow time down.", or your own.
4. One to four short lines until it happens, one movement each. The last one has delivery "build", often broken off with "…"; the ones before it may be "build" too.
5. The impact: ONE word alone on its own line, delivery "punch": ${a.impact}.
6. ONE reaction: how it feels, sounds or looks. A second fragment may follow ("Nobody's there.").
7. The twist, set up as its own line with delivery "punch" ("And the brutal part?", in your own words), then the fact people repeat to a friend, in 1 or 2 short lines.
8. The tie-in, one short line that connects to the headline and, if you can, echoes line 1. It has headline: true. The headline itself is on the screen.
9. The last line is exactly: "${LAST_LINE}"
THE SWIPE TEST: read it back as a bored 15-year-old, line by line. At every line where you would swipe or feel lectured, cut it or turn it into something that happens. An editor will do the same test and rejects the script over two such lines.
STYLE
- Present tense. One sentence or fragment per line. Every line is one shot, so every line shows something new.
${a.who}
- Concrete words, what is seen and felt. No jargon. Contractions. Rhythm comes from full stops and "…", never from capital letters. American spelling. No dashes, brackets, emoji or markdown: it is read aloud.
FACTS
- The drama comes from pacing, never from made-up facts. Before you answer, find the source sentence behind every line, label, bar and figure that states something about the body, the injury or the thing itself. If there is none, change it, however well known it seems. "Most", "often" and "more likely" need a source too. If sources disagree, use the more cautious one. A range on screen keeps both ends.
- Never say a real person's name in any line: names belong only in headline_card and title. The tie-in says what kind of news this is ("That's the injury in this week's headline."), never that the scene is what happened to someone. No "today", "just" or "now" about the news; "this week" only if it is dated in the last 7 days.
- No gore, no blame, no politics.
SHOTS: give each line the template that shows what it says:
${shotsFor(c.topic)}${c.cast && !c.cast.only ? "\nThe shots with a person are filmed in this set: " + c.cast.place + (c.cast.show ? "; the " + c.cast.shots.join(", ") + " shots, and what happens between them, in: " + c.cast.show : "") + ". Never place them anywhere else." : ""}
A good order: ${a.order}.
STYLE EXAMPLES (rhythm, length and structure only; do not reuse their facts, phrases or comparisons):
${EXAMPLES.map((e, i) => i + 1 + '. "' + e + '"').join("\n")}`; };

const ANGLES = ["Open on time running out.", "Open on one small, ordinary movement that is about to go wrong.", "Open with the body or the thing itself as the danger nobody sees coming."];
const shapeOf = (c) => { const a = about(c); return `Reply as JSON:
{"title": "YouTube title, ${TITLE_RULE.replace(/"/g, "'")}", "lines": [{"text": "...", "shot": "...", "delivery": "${DELIVERY.join('"|"')}", "pause_after_ms": 120, "emphasis": ["word"], "label": "", "headline": false}],
 ${a.shape} "headline_card": "the headline in under 70 characters, with the name"}
delivery: line 1 "hook"; the line that stops time "slow"; the last one or more before the impact "build"; the impact and the line that sets up the twist "punch"; one chilling, quiet line may be "whisper"; the last "outro"; everything else "normal".
pause_after_ms: silence after the line, 60 to 400. emphasis: 1 or 2 key words exactly as they stand in the line, or none.
label: for lines in x-ray or organ shots: 1 to 4 words written next to the glowing part. This is where the names and numbers go that the voice leaves out ("Hamstring", "ACL", "3 muscles", "8x body weight"), true according to the sources. The first one names the part. Give a new one to each x-ray or organ line that has something worth knowing.
${a.rules}${T(c.topic).card.rows === "recovery" ? "" : FIGURES}
headline: true only on the second-to-last line.`; };

const task = (c, sources, notes) => { const { story, target, trend, topic } = c; return `${target ? "INJURY: " + (TARGETS[target].name || TARGETS[target].label) : trend ? "THE PRICE " + (trend < 0 ? "FELL" : "ROSE") : "TEMPLATE: " + topic}\nHEADLINE: ${story.headline} (${story.source}, ${String(story.article_published || story.created_at || "").slice(0, 10)})\n\nSOURCES\n${pack(sources)}\n\nRESEARCH NOTES (only usable where the sources say the same)\n${notes}\n\n`; };
/** The model's JSON → a script our code can work with. */
function read(s, c) {
  const { target, topic } = c; s.lines = (s.lines || []).map((l) => ({ text: String(l.text || "").replace(/\.\.\./g, "…").trim(), shot: l.shot, delivery: l.delivery, pause_after_ms: l.pause_after_ms, emphasis: l.emphasis, ...(l.label ? { label: l.label } : {}), headline: !!l.headline })).filter((l) => l.text); s.recovery = ((target && s.recovery) || []).map((r) => ({ ...r, weeks: Number(r.weeks) || Math.max(0, ...(String(r.weeks).match(/[\d.]+/g) || []).map(Number)) })); s.figures = (!target && s.figures) || []; if (s.object) s.object.meters = Number(s.object.meters); if (s.amount) s.amount.value = Number(String(s.amount.value).replace(/[^\d.]/g, "")); if (!s.speed || !Number(s.speed.value)) delete s.speed; if (s.versus) s.versus.price = Number(String(s.versus.price).replace(/[^\d.]/g, "")); if (s.meter) { s.meter.value = Number(String(s.meter.value).replace(/[^\d.]/g, "")); if (!s.meter.value) delete s.meter; } if (!T(topic).environments.includes("stadium")) delete s.scene; return settle(s);
}
/** Three versions in one answer. */
async function drafts(c, sources, notes) {
  const angles = T(c.topic).script.angles || ANGLES, one = shapeOf(c), { text } = await ask({ json: true, what: "drafts", system: styleOf(c), contents: [{ role: "user", text: task(c, sources, notes) + "Write THREE versions that differ as much as possible.\n" + [0, 1, 2].map((n) => "Version " + (n + 1) + ": " + angles[n % angles.length]).join("\n") + "\n\nEach version has this shape. " + one + '\nPut the three in one JSON object: {"versions": [version 1, version 2, version 3]}' }] });
  return (parse(text).versions || []).slice(0, 3).map((v) => tidy(read(v, c), c)).filter((v) => v.lines.length > 6);
}
/** The final version, or its one rewrite: the only call that may think. */
async function final(c, sources, notes, best, feedback, second) {
  const { text, version: model } = await ask({ json: true, what: "final script", system: styleOf(c), contents: [{ role: "user", text: task(c, sources, notes) + (second ? "YOUR LAST VERSION" : "THE STRONGEST DRAFT SO FAR") + "\n" + JSON.stringify(best) + "\n\n" + (second ? "FIX THIS, and keep every line that already works" : "AN EDITOR READ THE DRAFTS. Write the final version: keep what is strong, fix all of this, and check every rule yourself before you answer. It needs hook 8+ and accuracy 9+ out of 10, with no line that bores or lectures") + "\n- " + feedback.join("\n- ") + "\n\n" + shapeOf(c) }] });
  const v = tidy(read(parse(text), c), c); v.model = model; return v;
}
/** Every rule code can check, names included. */
function broken(s, c) {
  const bad = [...problems(s, c.topic, c.trend, EXAMPLES), ...titleProblems(s.title)];
  for (const p of (c.story.entities && c.story.entities.people) || []) if (p && s.lines.some((l) => l.text.toLowerCase().includes(String(p).toLowerCase()))) bad.push("Take the name " + p + " out of the lines; it belongs in headline_card.");
  return bad;
}
/** Repairs the slips that need no writer: form, shots, delivery, and a line
 *  too many. It never writes new words. */
export function tidy(s, c) {
  const M = T(c.topic), Q = M.limits, plain = M.plain, allowed = (k) => SHOTS[k] && SHOTS[k].use[c.topic], short = (t) => String(t).replace(/\bweeks\b/gi, "wks").replace(/\bweek\b/gi, "wk").replace(/\bmonths\b/gi, "mos").replace(/\b(about|around|roughly|approximately) /gi, "").trim();
  s.lines = s.lines.flatMap((l) => { const t = l.text.replace(/\s*[\u2014\u2013]\s*/g, ", ").replace(/[*#<>\[\]]/g, "").trim(), parts = l.text === LAST_LINE || (Q.exactly || {})[l.shot] ? [t] : t.split(/(?<=[.?!])\s+/).filter((p) => /\w/.test(p)); return parts.map((text, i) => ({ ...l, text, ...(i ? { label: undefined } : {}) })); });
  const L = s.lines; if (!L.length) return s; if (/news30/i.test(L.at(-1).text)) L.at(-1).text = LAST_LINE; else L.push({ text: LAST_LINE, shot: "end", delivery: "outro", emphasis: [], headline: false }); L.forEach((l, i) => { l.headline = i === L.length - 2; if (!allowed(l.shot)) l.shot = i === L.length - 1 ? "end" : plain; });
  const hit = impactOf(L); if (hit > 0) {
    const shots = M.script.impact.shots; if (!shots.includes(L[hit].shot)) { L[hit].shot = shots[0]; } if (L[hit - 1].delivery !== "slow") L[hit - 1].delivery = "build";
    let tw = L.findIndex((l, i) => i > hit && l.delivery === "punch" && l.text.split(/\s+/).length > 2); if (tw < 0) { tw = L.findIndex((l, i) => i > hit && i < L.length - 2 && /\?$/.test(l.text)); if (tw > 0) L[tw].delivery = "punch"; }
    L.forEach((l, i) => { if (l.delivery === "punch" && i !== hit && i !== tw) l.delivery = "normal"; });
    L.forEach((l, i) => { if (i < hit && ["recovery", "figures"].includes(l.shot)) l.shot = plain; });
  }
  for (const [k, n] of [...Object.entries(Q.most || {}), ...Object.entries(Q.exactly || {})]) { let seen = 0; const from = (Q.exactly || {})[k] && hit > 0 && L[hit].shot === k ? hit : -1; L.forEach((l, i) => { if (l.shot === k && (from >= 0 ? i !== from : ++seen > n)) l.shot = plain; }); }
  s.recovery = (s.recovery || []).map((r) => ({ ...r, name: String(r.name).slice(0, 16).trim(), time: String(r.time).length > 18 ? short(r.time) : r.time })).filter((r, i, all) => r.weeks > 0 && (all.length <= 2 || r.time.length <= 18)).slice(0, 3); if (s.headline_card && s.headline_card.length > 90 && c.story.headline.length <= 90) s.headline_card = c.story.headline;
  settle(s);
  // A line that breaks a rule goes, if the script is better without it.
  for (let k = 0; k < 4; k++) { const now = broken(s, c).length; if (!now) break; let best = null; s.lines.forEach((l, i) => { if (i < 1 || i >= s.lines.length - 2 || i === impactOf(s.lines)) return; const t = settle({ ...s, lines: s.lines.filter((_, j) => j !== i).map((q) => ({ ...q })) }), n = broken(t, c).length; if (n < now && (!best || n < best.n)) best = { n, t, l }; }); if (!best) break; log("  cut by code:", JSON.stringify(best.l.text)); s = best.t; }
  return s;
}

/* ── the judge ── */
export const NEED = { accuracy: 9, hook: 8, flagged: 1 };
const MARKS = ["hook", "tension", "clarity", "pacing", "accuracy"];
const onScreen = (s) => [...s.lines.filter((l) => l.label).map((l) => "label " + JSON.stringify(l.label)), ...s.recovery.map((r) => r.name + ": " + r.time), ...s.figures.map((r) => r.name + ": " + r.value), ...(s.meter ? [s.meter.name + ": " + s.meter.value + " " + s.meter.unit] : []), ...(s.versus ? [s.amount.say + " = " + s.versus.say + " at " + s.versus.each + " each"] : [])];
/** Scores candidates 1-10 and runs the swipe test on every line.
 *  → [{ n, hook, tension, clarity, pacing, accuracy, total, notes, flagged: [{ i, line, why, fix }] }] */
async function judge(list, sources, topic) {
  const { text } = await ask({ json: true, what: list.length > 1 ? "scores" : "final scores", system: `You are the hardest editor of a big short-video channel. You did not write these scripts. Score each one from 1 to 10, using the whole scale (5 = average, 8 = clearly better than most of what is on YouTube Shorts, 10 = perfect):
- hook: would a bored 20-year-old stop scrolling within 2 seconds of line 1 and still be there at line 3?
- tension: does it keep climbing to the impact word, and does the twist land?
- clarity: would a 15-year-old follow the story, hearing it once, with the on-screen texts?
- pacing: short lines, varied rhythm, something new to see in every line, no filler?
- accuracy: is every number, medical claim, cause and "most" or "usually", spoken or on screen, in the SOURCES, without exaggeration? 10 = all of it, 9 = all of it with one harmless simplification, 8 or lower = at least one claim that is not there or is stronger than the source. The made-up scene (a nameless player, time left, a tied score, being tired) is allowed and does not count against accuracy. Neither does a comparison ("like a ..."), as long as the thing it describes is in the SOURCES; name it if it is not.
THE SWIPE TEST. Go through each script line by line as a 15-year-old with a thumb on the screen. Flag every line where they would get bored or feel lectured:
- it explains, defines, names or gives background instead of moving the story;
- it says a number, size, healing time or medical name that belongs on the screen;
- it repeats what was already said or seen, or is filler anyone could write.
A script may have ONE short explaining idea (one comparison or one look inside the body, at most two lines that belong together). Do not flag that one; flag every other line that explains. Do not flag a line for being short, for being a fragment, or for setting up the twist. Do not flag the line that stops time ("Freeze.", "Let's slow time down."), the one-word impact, the line that ties back to the headline or the last line. Do not invent flags: a tight script has none.
${T(topic).script.opening || "The opening has to warn that something is about to go wrong."} If the line that does so is weak, never answer with a cut: give a sharper "fix".
For each flag give "why" (a few words) and "fix": a rewrite of at most 10 words that moves the story and claims nothing new, or "" if the script is better without the line.
Say in "notes" what would make the script better, and every claim you could not find.
Reply as JSON: {"scores": [{"n": 1, "hook": 7, "tension": 7, "clarity": 8, "pacing": 7, "accuracy": 9, "flagged": [{"line": 6, "why": "explains", "fix": ""}], "notes": "short"}]}`,
    contents: [{ role: "user", text: `SOURCES\n${pack(sources)}\n\n${list.map((s, i) => `SCRIPT ${i + 1}\n${s.lines.map((l, k) => k + 1 + ". " + l.text).join("\n")}${onScreen(s).length ? "\nOn screen, not spoken: " + onScreen(s).join("; ") : ""}`).join("\n\n")}` }] });
  const got = parse(text).scores || []; return list.map((s, i) => {
    const g = got.find((x) => Number(x.n) === i + 1); if (!g) return { n: i + 1, notes: "not scored", flagged: [], ...Object.fromEntries(MARKS.map((m) => [m, 0])), total: 0 };
    const r = { n: i + 1, notes: String(g.notes || "") }; for (const m of MARKS) r[m] = Math.max(0, Math.min(10, Number(g[m]) || 0)); r.total = MARKS.reduce((n, m) => n + r[m], 0);
    const hit = impactOf(s.lines); r.flagged = (Array.isArray(g.flagged) ? g.flagged : []).map((f) => ({ i: Number(f.line) - 1, why: String(f.why || ""), fix: String(f.fix || "").trim() })).filter((f, k, all) => s.lines[f.i] && f.i !== hit && !(s.lines[f.i].delivery === "slow" && f.i < hit) && f.i < s.lines.length - 1 && !s.lines[f.i].headline && all.findIndex((q) => q.i === f.i) === k).map((f) => ({ ...f, line: s.lines[f.i].text }));
    return r;
  });
}
const logScore = (label, r) => { log(`scores ${label}: ${MARKS.map((m) => m + " " + r[m]).join(", ")}, swipe test ${r.flagged.length ? r.flagged.length + " flagged" : "clean"} | "${r.first}" | ${r.notes}`); for (const f of r.flagged) log("  swipe test:", JSON.stringify(f.line), "|", f.why, f.fix ? "→ " + f.fix : "→ cut"); };
/** The script with these lines rewritten (fix) or cut, or null if that breaks a rule. */
const mend = (c, s, list) => { const m = tidy(settle({ ...s, lines: s.lines.map((l, i) => { const f = list.find((q) => q.i === i); return f ? { ...l, text: f.fix || "" } : { ...l }; }).filter((l) => l.text) }), c); return broken(m, c).length ? null : m; };
const swipeNotes = (flagged) => flagged.map((f) => `"${f.line}" fails the swipe test (${f.why}). Cut it, or turn it into something that happens.`);

/** Everything a viewer hears or reads. */
const itemsOf = (script) => [...script.lines.slice(0, -1).map((l) => l.text), ...script.recovery.map((r) => "Recovery card: " + r.name + ": " + r.time), ...script.lines.filter((l) => l.label).map((l) => 'Label on screen, next to the highlighted part, during "' + l.text + '": ' + l.label), ...(script.speed ? ["Speed meter on screen: " + script.speed.value + " " + script.speed.unit] : []), ...(script.figures || []).map((r) => "Figures card: " + r.name + ": " + r.value), ...(script.object ? ["Label on screen: " + script.object.name + ", " + script.object.say] : []), ...(script.meter ? ["Meter on screen: " + script.meter.name + " " + script.meter.value + " " + script.meter.unit] : []), ...(script.amount ? ["Label on screen: " + script.amount.say] : []), ...(script.versus ? ["Label on screen: " + script.amount.say + " is about " + script.versus.say + ", at " + script.versus.each + " each"] : []), "Headline card: " + script.headline_card, "Title: " + script.title];
const textsOf = (s) => itemsOf(s).map(norm);
/** Second pass. → [{ i, line, verdict, source, quote, fix, why }] */
/** only: a set of texts; nothing else is asked about. */
export async function factCheck(script, sources, only = null) {
  const items = itemsOf(script).map((line, i) => ({ line, i })).filter((x) => !only || only.has(norm(x.line)));
  if (!items.length) return [];
  const { text, version: model } = await ask({ json: true, what: "fact-check", system: `You are a strict fact-checker for a news channel. Judge each numbered item ONLY against the SOURCES, not your own knowledge.
verdict:
- "supported": the sources state it, in these or other words. Copy a quote of 6 to 30 consecutive words, exactly as written, that proves it.
- "no_claim": it makes no checkable claim (setting the scene like "He breaks into a sprint", or a comparison or figure of speech, such as "It's like...", "acts like a seatbelt").
- "unsupported": a fact the sources do not state, or state differently. Give "fix": a rewrite that the sources DO support, or "" to remove it.
HOW STRICT
- This is spoken storytelling for a general audience. Judge the MEANING, not the wording. Plain or vivid words for the same event are fine: a rupture "snaps", "tears", "gives way" or "rips"; a knee that collapses "caves in" or "buckles"; the body part may be called by an everyday name. Do not fail a line for tone, for leaving out detail, or because the exact phrase is not in a source.
- Be strict about substance: numbers, times, how often or how likely something is, causes, which body part does what, superlatives ("most", "main", "only"), what a patient feels, and everything about a named person must match a source. A claim that is broader, more certain or more severe than the source is unsupported.
- The group must match: a source about children, one team, mice or one study does not support "most people" or "you". Fix it by naming the group, or with a source about people in general.
- Ranges keep both ends: "several weeks to months" is not "several months", and "4 to 8 weeks" is not "8 weeks". This goes for the cards too.
- Every claim in the sentence must be covered. If the quote proves only half of it, the item is unsupported: fix it by dropping the other half.
- Simple arithmetic from a number in the sources (doubling, dividing by a well-known size or population, unit conversion, rounding) is "supported" if it is correct: quote the number it starts from and show the sum in "why". Check the sum yourself.
- The scene is made up: a nameless player ("he", "she") or an ordinary person ("you"), the time left, a tied score, the crowd, being tired. That is "no_claim". But what happens inside the body, and anything about players or people in general, must be in the sources.
- The line about the headline must not say or suggest that this made-up scene is what happened to the person in the news. Echoing the opening's wording is fine as long as it only names the kind of injury or event; a correction keeps that echo.
- A one-word sound like "Pop." or "Snap." is "no_claim" if a source says the injury can pop, snap or tear.
- The title and the hook may be dramatic but must be true. A title needs no quote of its own words, only a source for what it claims, and it says what really happened: "first", "biggest", "entire" or "nobody" need a source. A fix for a title has 3 to 7 everyday words, no colon.
- A fix keeps the script's voice: a short line of the story, present tense, 2 to 10 words. It never explains, defines or lectures, and a spoken line never gets a number, a healing time or a medical name (those are only for labels, cards and the title). If a spoken line can only be saved by explaining more, give "".
Reply as JSON: {"checks": [{"n": 1, "verdict": "...", "source": "S2", "quote": "...", "fix": "", "why": "short"}]}`, contents: [{ role: "user", text: `SOURCES\n${pack(sources)}\n\nITEMS\n${items.map((t, i) => i + 1 + ". " + t.line).join("\n")}` }] });
  const got = parse(text).checks || []; const pages = Object.fromEntries(sources.map((s) => [s.id, norm(s.text)]));
  log("fact-check by", model);
  return items.map(({ line, i }, k) => {
    const c = got.find((x) => Number(x.n) === k + 1) || { verdict: "unsupported", why: "not checked by the model", fix: "" };
    let verdict = ["supported", "no_claim"].includes(c.verdict) ? c.verdict : "unsupported", why = c.why || "";
    if (/^\W*(then,? )?(pop|snap|tear)\W*$/i.test(line) && sources.some((s) => /\b(pop|popping|snap|snapping|tears?|torn|tearing)\b/i.test(s.text))) { verdict = "no_claim"; why = ""; }
    // Trust the quote, not the verdict: it has to be in the saved page.
    if (verdict === "supported") { const q = norm(c.quote || ""); if (q.split(" ").length < 5 || !(pages[c.source] || "").includes(q)) { verdict = "unsupported"; why = "the quote is not in " + (c.source || "any source"); } }
    return { i, line, verdict, source: c.source || "", quote: c.quote || "", fix: String(c.fix || "").trim(), why };
  });
}

export function logChecks(checks, label = "fact-check") {
  for (const c of checks) log(label, c.verdict === "supported" ? "OK  " + c.source : c.verdict === "no_claim" ? "--    " : "FAIL  ", "|", c.line, c.verdict === "supported" ? '| "' + c.quote.slice(0, 120) + '"' : c.verdict === "unsupported" ? "| " + c.why + (c.fix ? " → " + c.fix : " → remove") : "");
}

/** What the fact-check did to the script, line by line. */
function logChanges(history) {
  const all = history.flatMap((h) => h.checks.filter((c) => c.verdict === "unsupported").map((c) => ({ round: h.round, before: c.line, after: c.fix || "(removed or rewritten)", why: c.why })));
  log("fact-check changes:", all.length || "none, every line was supported"); for (const c of all) log("  round " + c.round + ":", JSON.stringify(c.before), "→", JSON.stringify(c.after), "|", c.why); return all;
}

/** Texts that are only on the screen: the checker's own correction is taken
 *  over as it is, without a new script. The next check reads it again.
 *  → [script, what is left to repair] */
function repairScreen(c, script, fails) {
  const s = { ...script, lines: script.lines.map((l) => ({ ...l })) }, left = [];
  for (const f of fails) {
    const kind = (String(f.line).match(/^(Title|Headline card|Recovery card|Figures card|Meter on screen|Label on screen, next to)/) || [])[1], fix = String(f.fix || "").replace(/^(Title|Headline card|Recovery card|Figures card|Label[^:]*): */i, "").replace(/^"|"$|\.$/g, "").trim();
    if (kind === "Title" && !titleProblems(fix).length) s.title = fix;
    else if (kind === "Headline card" && (fix.length >= 10 ? fix.length <= 90 : c.story.headline.length <= 90)) s.headline_card = fix.length >= 10 ? fix : c.story.headline;
    else if (kind === "Meter on screen") delete s.meter;
    else if (kind === "Recovery card" || kind === "Figures card") {
      // The corrected row, if it still fits on the card; otherwise the row goes.
      const list = kind === "Recovery card" ? "recovery" : "figures", val = list === "recovery" ? "time" : "value", rows = (s[list] || []).map((r) => ({ ...r })), k = rows.findIndex((r) => String(f.line).endsWith(r.name + ": " + r[val])), m = fix.match(/^([^:]{2,26}): *(.{1,18})$/); if (k < 0) { left.push(f); continue; }
      if (m) { const nums = (m[2].match(/[\d.]+/g) || []).map(Number); rows[k] = { ...rows[k], name: m[1].trim(), [val]: m[2].trim(), ...(list === "recovery" && nums.length ? { weeks: Math.max(...nums) * (/mo/i.test(m[2]) ? 4.3 : /da/i.test(m[2]) ? 1 / 7 : /y/i.test(m[2]) ? 52 : 1) } : {}) }; } else rows.splice(k, 1); s[list] = rows;
    }
    else if (kind === "Label on screen, next to") { const l = s.lines.find((l) => l.label && String(f.line).includes('"' + l.text + '": ' + l.label)); if (!l) { left.push(f); continue; } if (fix && fix.length <= 26) l.label = fix; else delete l.label; }
    else { left.push(f); continue; }
    log("  on screen, corrected:", String(f.line).slice(0, 90), "→", kind === "Meter on screen" ? "no meter" : fix || "(removed or standard text)");
  }
  return left.length < fails.length && !broken(settle(s), c).length ? [settle(s), left] : [script, fails];
}

/** The whole chain for one story. Throws with unfit when the story gives no
 *  script that passes; it is then never tried again (prepare.mjs). */
export async function makeScript(c) {
  const { notes, sources } = await research(c); if (c.target) settleContact(c, notes); const history = [], scores = [], refused = new Map(), unfit = (why) => Object.assign(new Error(why), { unfit: true, scores });
  const list = await drafts(c, sources, notes); if (!list.length) throw unfit("no usable draft");
  const rated = await judge(list, sources, c.topic), bads = list.map((s) => broken(s, c)); rated.forEach((r, i) => { r.round = 1; r.first = list[i].lines[0].text; scores.push(r); logScore("draft " + r.n + (bads[i].length ? " (" + bads[i].length + " rules broken)" : ""), r); });
  const k = rated.map((r, i) => ({ i, v: r.total + r.hook - 2 * r.flagged.length - bads[i].length })).sort((a, b) => b.v - a.v)[0].i, best = list[k]; rated[k].chosen = true; log("best draft:", k + 1);
  const others = list.filter((_, i) => i !== k).map((s, i) => "Another draft, to borrow a stronger line from: " + s.lines.slice(0, -1).map((l) => l.text).join(" "));
  let script = await final(c, sources, notes, best, [...bads[k], "Editor: hook " + rated[k].hook + ", accuracy " + rated[k].accuracy + ". " + rated[k].notes, ...swipeNotes(rated[k].flagged), ...others], false);
  const again = async (why, feedback) => { if (!canRetry()) throw unfit(why + ", and the one rewrite is used"); useRetry(why); script = await final(c, sources, notes, script, feedback, true); const bad = broken(script, c); if (bad.length) throw unfit("the rewrite still breaks rules: " + bad.join(" ")); };
  const check = async (only, label) => {
    const checks = await factCheck(script, sources, only); for (const q of checks) { const was = refused.get(norm(q.line)); if (was && q.verdict !== "unsupported") Object.assign(q, { verdict: "unsupported", why: was.why + " (refused before)", fix: was.fix }); else if (q.verdict === "unsupported") refused.set(norm(q.line), q); }
    history.push({ round: label, checks }); logChecks(checks, label); return checks.filter((q) => q.verdict === "unsupported");
  };
  const bad = broken(script, c); if (bad.length) await again("rules not met: " + bad.join(" "), bad);
  for (;;) {
    let [fails, [r]] = await together([check(null, canRetry() ? "check" : "check 2"), judge([script], sources, c.topic)]); r.round = "final"; r.first = script.lines[0].text; scores.push(r); logScore("of the final text", r);
    // Every claim is checked separately, so here the opening and the dull lines count.
    const weak = r.hook < NEED.hook && !(r.hook === NEED.hook - 1 && scores.some((q) => q.first === r.first && q.hook >= NEED.hook)); let ok = !weak;
    // First by code: the checker's corrections, and dull lines out. Only new words are checked again.
    if (ok) for (const cutOnly of [false, true]) {
      const before = new Set(textsOf(script)); let left = fails; if (fails.length) [script, left] = repairScreen(c, script, cutOnly ? fails.map((f) => ({ ...f, fix: "" })) : fails);
      const list = [...left.filter((f) => f.i >= 0 && f.i < script.lines.length - 1).map((f) => ({ i: script.lines.findIndex((l) => l.text === f.line), fix: cutOnly ? "" : f.fix })), ...(cutOnly ? [] : r.flagged.map((f) => ({ i: script.lines.findIndex((l) => l.text === f.line), fix: f.i < 4 ? f.fix : "" })))].filter((f, n, all) => f.i >= 0 && all.findIndex((q) => q.i === f.i) === n);
      if (left.some((f) => !script.lines.some((l, i) => l.text === f.line && (i > 0 || (f.fix && !cutOnly))))) { ok = false; break; }
      if (list.length) { const m = mend(c, script, list) || (cutOnly ? null : mend(c, script, list.map((f) => ({ ...f, fix: "" })))); if (!m) { ok = false; break; } script = m; log("repaired by code:", list.length, "line(s)"); }
      const added = textsOf(script).filter((t) => !before.has(t)); if (!added.length) { fails = []; break; }
      fails = await check(new Set(added), "check of the new words"); if (!fails.length) break;
    }
    if (ok && !fails.length) { if (broken(script, c).length) throw unfit("the repaired script breaks a rule: " + broken(script, c).join(" ")); return { script: settle(script), checks: history.flatMap((h) => h.checks), sources, history, scores, changes: logChanges(history) }; }
    await again(weak ? "the opening scored " + r.hook : "claims without a source", [...fails.map((f) => `"${f.line}" is not supported by the sources (${f.why}). ${f.fix ? "This would be supported, but say it in your own punchy way: " + f.fix : "Remove or replace it with something the sources say."}`), ...swipeNotes(r.flagged), ...(weak ? ["An editor scored the opening " + r.hook + " (needed " + NEED.hook + "). Write new first lines. " + (T(c.topic).script.opening || "Lines 1 to 3 need a concrete danger nobody has seen coming yet.") + " " + r.notes] : []), "Never add an explanation, a number or a medical name to a spoken line."]);
  }
}
