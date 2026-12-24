// scripts/story3d/slots.mjs next
// Which publish time the next Short gets.
//
//   STORY_SHORTS_PER_DAY  2 (default): 12:05 and 19:05 Oslo time
//                         1: 19:05 only.  0: none
//
// A slot is taken as soon as a video for it has been uploaded. That is
// remembered as an artifact on the workflow run ("slot-20261225-1905"),
// so nothing is needed in the database, and a late, doubled or repeated
// run can never put two videos in one slot. Each run fills the first free
// slot that is far enough away. GitHub starts scheduled runs hours late,
// so there are many more runs than slots; the spare ones stop at once.
//
// Variety: the run that made a video also leaves an artifact with the name of
// its 3D template ("template-injury"). The videos right before and right after
// a slot may not have the same one (neighbours).
import fs from "fs/promises";
import { osloToUtc } from "../showcase/schedule.js";

export const TIMES = { 1: [[19, 5]], 2: [[12, 5], [19, 5]] };
export const LEAD_HOURS = 12;          // upload to publish, at least
const WORK_HOURS = 2.5;                // voice, picture checks, render and upload
const RESUME_HOURS = 5;                // the next run may start this much later
const AHEAD_HOURS = 37.5;              // no further ahead: news gets old
export const MAX_TRIES = 2;            // failed 3D tries before the fallback

export function perDay(v = process.env.STORY_SHORTS_PER_DAY) {
  const t = String(v ?? "").trim(); if (!t) return 2;
  if (!/^[012]$/.test(t)) throw new Error("STORY_SHORTS_PER_DAY must be 0, 1 or 2 (got " + JSON.stringify(t) + ")"); return Number(t);
}
/** Publish times between `from` and `to` (ms), oldest first. */
export function slotsBetween(from, to, n = perDay()) {
  const out = []; const d0 = new Date(from - 864e5);
  for (let k = 0; n && k < 5; k++) for (const [h, m] of TIMES[n]) { const t = osloToUtc(d0.getUTCFullYear(), d0.getUTCMonth(), d0.getUTCDate() + k, h, m); if (t >= from && t <= to) out.push(new Date(t)); }
  return out.sort((a, b) => a - b);
}
export const nameOf = (d) => new Date(d).toISOString().slice(0, 16).replace(/[-:]/g, "").replace("T", "-");
export const osloTime = (d) => new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Oslo", weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(d)) + " Oslo time";

async function github(path) {
  const { GITHUB_REPOSITORY, GITHUB_TOKEN, GITHUB_API_URL = "https://api.github.com" } = process.env;
  const r = await fetch(GITHUB_API_URL + "/repos/" + GITHUB_REPOSITORY + "/actions/" + path, { headers: { Authorization: "Bearer " + GITHUB_TOKEN, Accept: "application/vnd.github+json" }, signal: AbortSignal.timeout(20000) });
  if (!r.ok) throw new Error("could not read the booked publish times: HTTP " + r.status); return r.json();
}
const count = async (name) => (await github("artifacts?per_page=1&name=" + encodeURIComponent(name))).total_count;
/** The template of the 3D video booked for a publish time; "" for a showcase
 *  Short; null when nothing is booked. */
async function templateAt(d) {
  const a = (await github("artifacts?per_page=5&name=" + encodeURIComponent("slot-" + nameOf(d)))).artifacts || []; if (!a.length) return null;
  const run = await github("runs/" + a[0].workflow_run.id + "/artifacts?per_page=100"), t = (run.artifacts || []).find((x) => x.name.startsWith("template-")); return t ? t.name.slice(9) : "";
}
/** Templates of the videos right before and right after a publish time. */
export async function neighbours(iso, { look = templateAt, n = perDay() } = {}) {
  const at = Date.parse(iso), out = []; if (!n) return out;
  // Look past empty publish times, up to three days: on the channel those two videos follow each other.
  for (const list of [slotsBetween(at - 72 * 36e5, at - 1, n).reverse(), slotsBetween(at + 1, at + 72 * 36e5, n)]) for (const d of list) { const t = await look(d); if (t === null) continue; if (t) out.push(t); break; }
  return [...new Set(out)];
}
/** First free slot at least `lead` hours away. → { at, tries } or null */
export async function nextSlot({ now = Date.now(), lead = LEAD_HOURS, counter = count, n = perDay() } = {}) {
  for (const d of slotsBetween(now + lead * 36e5, now + AHEAD_HOURS * 36e5, n)) if (!(await counter("slot-" + nameOf(d)))) return { at: d.toISOString(), tries: await counter("try-" + nameOf(d)) };
  return null;
}
/** Gemini is still working on the script: can a later run finish it in time?
 *  A publish time opens 37.5 hours ahead, so the script has about 18 hours. */
export const canWait = (iso, now = Date.now()) => Date.parse(iso) - now > (LEAD_HOURS + WORK_HOURS + RESUME_HOURS) * 36e5;
/** Which showcase formats to try for a slot, best first. */
export function fallbackFormats(iso) {
  const d = new Date(iso), k = Math.floor(d / 432e5), sunday = d.getUTCDay() === 0 && d.getUTCHours() < 15;
  const two = k % 2 ? ["quiz", "article"] : ["article", "quiz"]; return sunday ? ["week", ...two] : [...two, "week"]; // the weekly recap once a week
}

if (import.meta.url === "file://" + process.argv[1]) {
  const out = async (o) => { for (const [k, v] of Object.entries(o)) { console.log("[slots]", k + "=" + v); if (process.env.GITHUB_OUTPUT) await fs.appendFile(process.env.GITHUB_OUTPUT, k + "=" + v + "\n"); } };
  const s = await nextSlot({ lead: LEAD_HOURS + WORK_HOURS });
  if (!s) { console.log("::notice::3D story: " + (perDay() ? "every publish time in the next day and a half already has a video." : "STORY_SHORTS_PER_DAY is 0, nothing to do.")); await out({ go: "false" }); }
  else {
    const name = nameOf(s.at); console.log("::notice::This run makes the Short for " + osloTime(s.at) + (s.tries ? " (try " + (s.tries + 1) + ")" : ""));
    if (s.tries >= MAX_TRIES) console.log("::warning::3D story: " + s.tries + " earlier tries for this publish time failed, so it gets a showcase video instead. See the red runs.");
    const near = await neighbours(s.at); if (near.length) console.log("[slots] the videos before and after this one use:", near.join(", "));
    await out({ go: "true", at: s.at, name, not: near.join(","), mode: s.tries >= MAX_TRIES ? "fallback" : "story", formats: fallbackFormats(s.at).join(",") });
  }
}
