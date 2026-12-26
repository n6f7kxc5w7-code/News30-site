// scripts/story3d/daily-list.mjs [YYYY-MM-DD]
// The daily review list: today's videos with their Studio links and scripts,
// what is missing and why, and how many videos in a row went without a
// failure. Sent to the owner every morning by a scheduled Claude session,
// before the first video of the day goes public.
//
// Reads only GitHub (through the gh command), so it needs no other keys and
// never calls Gemini, Fish or YouTube. Prints Markdown. The day is a day in
// New York (slots.mjs); default: today.
import { execFile } from "child_process";
import { promisify } from "util";
import { slotsOf, slotsBetween, nameOf, osloTime, dayOf, firstOf, MAX_TRIES } from "./slots.mjs";

const REPO = process.env.GITHUB_REPOSITORY || "n6f7kxc5w7-code/News30-site", exec = promisify(execFile);
const gh = async (path) => (await exec("gh", ["api", "repos/" + REPO + "/actions/" + path], { maxBuffer: 1 << 28 })).stdout, json = async (path) => JSON.parse(await gh(path));
const START = Date.parse("2026-12-26T12:00:00Z");      // the first day of this schedule
const named = async (name) => (await json("artifacts?per_page=20&name=" + name)).artifacts || [];

/** The video booked for a time, from the line upload.mjs leaves in the log. */
async function video(d) {
  const a = (await named("slot-" + nameOf(d)))[0]; if (!a) return null; const run = a.workflow_run.id, { jobs } = await json("runs/" + run + "/jobs?per_page=60");
  const job = jobs.find((j) => ["assemble", "fallback"].includes(j.name) && j.conclusion === "success") || jobs.find((j) => j.name === "assemble"); if (!job) return { run };
  const log = await gh("jobs/" + job.id + "/logs"), m = log.match(/\[list\] (\{.*\})/); return { run, made: Date.parse(a.created_at), ...(m ? JSON.parse(m[1]) : { link: (log.match(/https:\/\/studio\.youtube\.com\/video\/[\w-]+\/edit/) || [])[0] }) };
}
/** Runs that should have made a video for the schedule. */
const auto = (r) => r.event === "schedule" || (r.event === "workflow_dispatch" && r.actor && r.actor.login === "github-actions[bot]");

const now = Date.now(), day = process.argv[2] || dayOf(now), noon = Date.parse(day + "T17:00:00Z"), runs = (await json("workflows/story3d.yml/runs?per_page=100")).workflow_runs || [], failed = runs.filter((r) => auto(r) && r.conclusion === "failure" && Date.parse(r.created_at) >= START - 12 * 36e5);
// How many a day: what is booked for the day shows it; the setting itself is private to GitHub.
const all = []; for (const d of slotsOf(noon, 3)) all.push({ d, v: await video(d), tries: (await named("try-" + nameOf(d))).length });
const list = all.filter((x, i) => i === 0 || x.v || x.tries || Number(process.env.STORY_SHORTS_PER_DAY || 1) > i), out = [];
out.push("# Videos for " + osloTime(firstOf(noon)).replace(/,? \d\d:\d\d Oslo time/, ""), "");
let n = 0; for (const { d, v, tries } of list) {
  out.push("## " + ++n + ". " + osloTime(d) + (v && v.title ? ": " + v.title : ""));
  if (!v) { out.push(tries >= MAX_TRIES ? "**No video: " + tries + " tries failed.** See the red runs below." : firstOf(d) - now > 14.5 * 36e5 ? "Not made yet." : "**No video.** " + (tries ? "One try failed and there was no time for another." : "No story was strong enough, or GitHub started too few runs."), ""); continue; }
  out.push("**Watch:** " + (v.link || "not found in the log of run " + v.run)); if (v.headline) out.push("**Story:** " + v.headline + " (" + v.source + ")" + (v.article ? " " + v.article : "")); if (v.category) out.push("**Kind:** " + v.category + ", template " + v.template + ", set: " + v.sets.join(" and ") + (v.seconds ? ", " + Math.round(v.seconds) + " s" : "") + (v.gemini != null ? ", Gemini $" + v.gemini.toFixed(2) : ""));
  const lead = (d - v.made) / 36e5; if (lead < 12) out.push("**Note:** uploaded only " + lead.toFixed(1) + " hours before it goes public."); if (v.lines) out.push("", ...v.lines.map((l) => "> " + l + "  ")); out.push("");
}
const recent = failed.filter((r) => now - Date.parse(r.created_at) < 26 * 36e5); if (recent.length) { out.push("## Failed runs in the last day"); for (const r of recent) out.push("- " + osloTime(r.created_at) + ": " + r.html_url); out.push(""); }
// In a row: videos whose time has passed, made after the last failed run.
const last = failed.length ? Math.max(...failed.map((r) => Date.parse(r.created_at))) : 0; let row = 0; for (const d of slotsBetween(Math.max(START, now - 20 * 864e5), now, 3)) { const a = (await named("slot-" + nameOf(d)))[0]; if (a && Date.parse(a.created_at) > last) row++; }
out.push("**Published in a row without a failed run: " + row + "**" + (row >= 3 ? " (3 or more: ready for 3 a day once you say they look good)" : " of the 3 needed for 3 a day")); console.log(out.join("\n"));
