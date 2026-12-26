// scripts/story3d/slots.mjs next
// Which publish time the next video gets, and what it may not repeat.
//
//   STORY_SHORTS_PER_DAY  1 (default): 18:00 Oslo time
//                         2: 18:00 and 22:00
//                         3: 18:00, 22:00 and 01:00
//                         0: none
//
// Most viewers are in the US: these are noon, 4 pm and 7 pm in New York. So a
// "day" here is a day in New York, and 01:00 belongs to the evening before.
//
// A day opens 37.5 hours before its first video and closes 14.5 hours before
// it: then all its videos are uploaded, at least 12 hours before the first one
// goes out, and one list a day shows them all (daily-list.mjs).
//
// A slot is taken as soon as a video for it has been uploaded. That is
// remembered as an artifact on the workflow run ("slot-20261225-1700"),
// so nothing is needed in the database, and a late, doubled or repeated
// run can never put two videos in one slot. Each run fills the first free
// slot. GitHub starts scheduled runs hours late, so there are many more runs
// than slots; the spare ones stop at once.
//
// Variety: that run also leaves an artifact that says what the video is:
// "about.<template>.<category>.<set>.<set>". The videos of one day have
// different templates, categories and sets, and two videos in a row never have
// the same template.
//
// A slot without a strong story, or with 2 failed tries, stays empty. Only
// with SHOWCASE_FALLBACK=true does a showcase Short take it.
import fs from "fs/promises";
import { osloToUtc } from "../showcase/schedule.js";

export const TIMES = { 1: [[18, 0]], 2: [[18, 0], [22, 0]], 3: [[18, 0], [22, 0], [1, 0]] };
export const LEAD_HOURS = 12;          // upload to publish, at least
const WORK_HOURS = 2.5;                // voice, picture checks, render and upload
const RESUME_HOURS = 5;                // the next run may start this much later
const AHEAD_HOURS = 37.5;              // no further ahead: news gets old
export const MAX_TRIES = 2;            // failed tries before we give up on a slot

export function perDay(v = process.env.STORY_SHORTS_PER_DAY) {
  const t = String(v ?? "").trim(); if (!t) return 1;
  if (!/^[0-3]$/.test(t)) throw new Error("STORY_SHORTS_PER_DAY must be 0, 1, 2 or 3 (got " + JSON.stringify(t) + ")"); return Number(t);
}
/** Publish times between `from` and `to` (ms), oldest first. */
export function slotsBetween(from, to, n = perDay()) {
  const out = []; const d0 = new Date(from - 864e5), days = Math.ceil((to - from) / 864e5) + 3;
  for (let k = 0; n && k < days; k++) for (const [h, m] of TIMES[n]) { const t = osloToUtc(d0.getUTCFullYear(), d0.getUTCMonth(), d0.getUTCDate() + k, h, m); if (t >= from && t <= to) out.push(new Date(t)); }
  return out.sort((a, b) => a - b);
}
export const nameOf = (d) => new Date(d).toISOString().slice(0, 16).replace(/[-:]/g, "").replace("T", "-");
export const osloTime = (d) => new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Oslo", weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(d)) + " Oslo time";
/** The day a video belongs to: the date in New York, "2026-12-26". */
export const dayOf = (d) => new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York" }).format(new Date(d));
/** The first publish time of that day, in ms. */
export const firstOf = (d) => { const [y, m, day] = dayOf(d).split("-").map(Number); return osloToUtc(y, m - 1, day, ...TIMES[1][0]); };
/** All publish times of a day. */
export const slotsOf = (d, n = perDay()) => slotsBetween(firstOf(d), firstOf(d) + 12 * 36e5, n);

async function github(path) {
  const { GITHUB_REPOSITORY, GITHUB_TOKEN, GITHUB_API_URL = "https://api.github.com" } = process.env;
  const r = await fetch(GITHUB_API_URL + "/repos/" + GITHUB_REPOSITORY + "/actions/" + path, { headers: { Authorization: "Bearer " + GITHUB_TOKEN, Accept: "application/vnd.github+json" }, signal: AbortSignal.timeout(20000) });
  if (!r.ok) throw new Error("could not read the booked publish times: HTTP " + r.status); return r.json();
}
const count = async (name) => (await github("artifacts?per_page=1&name=" + encodeURIComponent(name))).total_count;

/** What a video is, as an artifact name, and back. */
export const aboutName = ({ template, category, sets }) => ["about", template, category, ...sets.map((s) => s.replace(/ /g, "_"))].join(".");
export const readAbout = (name) => { const [k, template, category, ...sets] = String(name).split("."); return k === "about" && category ? { template, category, sets: sets.map((s) => s.replace(/_/g, " ")) } : null; };
/** The video booked for a publish time: what it is, {} for a showcase Short,
 *  null when nothing is booked. */
async function bookedAt(d) {
  const a = (await github("artifacts?per_page=5&name=" + encodeURIComponent("slot-" + nameOf(d)))).artifacts || []; if (!a.length) return null;
  const all = ((await github("runs/" + a[0].workflow_run.id + "/artifacts?per_page=100")).artifacts || []).map((x) => x.name), t = all.find((x) => x.startsWith("template-")); // before 26 December 2026
  return all.map(readAbout).find(Boolean) || (t ? { template: t.slice(9), sets: [] } : {});
}
/** What a video for this time may not repeat: the template of the videos right
 *  before and after it, and everything the others of that day have.
 *  → { templates, categories, sets } */
export async function avoidFor(iso, { look = bookedAt, n = perDay() } = {}) {
  const at = Date.parse(iso), out = { templates: [], categories: [], sets: [] }, seen = new Map(), get = async (d) => { const k = +d; if (!seen.has(k)) seen.set(k, await look(d)); return seen.get(k); }; if (!n) return out;
  // Look past empty publish times, up to three days: on the channel those two videos follow each other.
  for (const list of [slotsBetween(at - 72 * 36e5, at - 1, n).reverse(), slotsBetween(at + 1, at + 72 * 36e5, n)]) for (const d of list) { const v = await get(d); if (v === null) continue; if (v.template) out.templates.push(v.template); break; }
  for (const d of slotsOf(at, n)) { if (+d === at) continue; const v = await get(d); if (!v) continue; if (v.template) out.templates.push(v.template); if (v.category) out.categories.push(v.category); out.sets.push(...(v.sets || [])); }
  for (const k in out) out[k] = [...new Set(out[k])]; return out;
}
/** First free publish time of a day whose first video is at least `lead` hours
 *  away. `closed`: also times that failed too often; `ok`: a last check on the
 *  time. → { at, tries } or null */
export async function nextSlot({ now = Date.now(), lead = LEAD_HOURS, counter = count, n = perDay(), closed = false, ok = async () => true } = {}) {
  for (const d of slotsBetween(now + lead * 36e5, now + (AHEAD_HOURS + 12) * 36e5, n)) {
    const first = firstOf(d) - now; if (first < lead * 36e5 || first > AHEAD_HOURS * 36e5) continue;
    if (await counter("slot-" + nameOf(d))) continue; const tries = await counter("try-" + nameOf(d));
    if (tries >= MAX_TRIES && !closed) { console.log("[slots] " + osloTime(d) + " stays empty: " + tries + " tries failed"); continue; }
    if (await ok(d.toISOString())) return { at: d.toISOString(), tries };
  }
  return null;
}
/** Gemini is still working on the script: can a later run finish it in time? */
export const canWait = (iso, now = Date.now()) => firstOf(iso) - now > (LEAD_HOURS + WORK_HOURS + RESUME_HOURS) * 36e5;
/** Which showcase formats to try for a slot, best first. */
export function fallbackFormats(iso) {
  const d = new Date(iso), k = Math.floor(d / 432e5), sunday = d.getUTCDay() === 0;
  const two = k % 2 ? ["quiz", "article"] : ["article", "quiz"]; return sunday ? ["week", ...two] : [...two, "week"]; // the weekly recap once a week
}

if (import.meta.url === "file://" + process.argv[1]) {
  const out = async (o) => { for (const [k, v] of Object.entries(o)) { console.log("[slots]", k + "=" + v); if (process.env.GITHUB_OUTPUT) await fs.appendFile(process.env.GITHUB_OUTPUT, k + "=" + v + "\n"); } };
  const showcase = process.env.SHOWCASE_FALLBACK === "true", redo = !!process.env.FRAMES_FROM; // a finished video, only its last step again: short, and not one more try
  const s = await nextSlot({ lead: LEAD_HOURS + (redo ? .7 : WORK_HOURS), closed: showcase || redo });
  if (!s) { console.log("::notice::3D story: " + (perDay() ? "nothing to fill: every publish time that is open now has a video or failed twice." : "STORY_SHORTS_PER_DAY is 0, nothing to do.")); await out({ go: "false" }); }
  else {
    const name = nameOf(s.at); console.log("::notice::This run makes the video for " + osloTime(s.at) + (s.tries ? " (try " + (s.tries + 1) + ")" : ""));
    const not = await avoidFor(s.at); for (const k in not) if (not[k].length) console.log("[slots] not again, " + k + ":", not[k].join(", "));
    await out({ go: "true", at: s.at, name, not: JSON.stringify(not), mode: s.tries >= MAX_TRIES && !redo ? "fallback" : "story", showcase, formats: fallbackFormats(s.at).join(",") });
  }
}
