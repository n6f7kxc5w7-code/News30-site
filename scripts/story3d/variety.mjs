// scripts/story3d/variety.mjs
// What the channel already had, and what the next Short may be about.
//
// The owner's rules (30 December 2026; the SpaceX Short got 909 views in two
// hours, the injury Shorts 1 to 318):
//   - at most one injury video in every 5
//   - never the same body part within 2 weeks
//   - the first 5 Shorts from results.json "plan.from" on have 5 different
//     themes: space, nature, money, tech and a sports story without an injury
//   - after that: never the same theme twice in a row
//   - titles under 8 words that say what happened (titleProblems)
//
// results.json is the results table: one row per Short, views filled in by
// hand. Shorts uploaded since then are also in gemini_saved, key "shorts".
//
// node scripts/story3d/variety.mjs prints the table.
import fs from "fs/promises";
import { fileURLToPath } from "url";

export const THEMES = {
  space: "space, rockets, giant machines, ships, planes, huge buildings",
  nature: "animals, volcanoes, the sea, weather, discoveries in nature",
  money: "money, prices, companies, lotteries, record sales",
  tech: "robots, AI, computers, phones, hacks, energy",
  sport: "a sports story that is NOT about an injury",
  injury: "any story whose main point is that someone got hurt",
  health: "illness, medicine, the body, without an injury",
  world: "anything else",
};
export const INJURY_IN = 5, PART_DAYS = 14;
const RESULTS = JSON.parse(await fs.readFile(fileURLToPath(new URL("./results.json", import.meta.url)), "utf8"));

/** All Shorts, newest first. more: rows from the database. */
export function published(more = []) {
  const all = new Map(more.map((r) => [r.id, r])); for (const r of RESULTS.shorts) all.set(r.id, { ...all.get(r.id), ...r });
  return [...all.values()].sort((a, b) => Date.parse(b.at) - Date.parse(a.at));
}
/** Why a story can't be the next Short, or "" when it can.
 *  at: its publish time in ms; shorts: published() */
export function repeats({ theme, part }, shorts, at = Date.now(), plan = RESULTS.plan) {
  if (part) { const same = shorts.find((r) => r.part === part && Math.abs(at - Date.parse(r.at)) < PART_DAYS * 864e5); if (same) return "the " + part + " was shown less than " + PART_DAYS + " days ago"; }
  if (theme === "injury" && shorts.slice(0, INJURY_IN - 1).some((r) => r.theme === "injury")) return "there is an injury in the last " + (INJURY_IN - 1) + " videos";
  const since = shorts.filter((r) => Date.parse(r.at) >= Date.parse(plan.from)).map((r) => r.theme), left = plan.themes.filter((t) => !since.includes(t));
  if (left.length) return left.includes(theme) ? "" : "the next videos are about " + left.join(", ");
  return shorts[0] && shorts[0].theme === theme ? "the last video was also about " + theme : "";
}

/* ── titles ── */
export const TITLE_RULE = 'like "SpaceX just caught an entire rocket": 3 to 7 words, says what happened, in the words a 15-year-old would use to tell a friend. No colon, no question, no textbook words ("the science of", "what actually happens", "explained"). Completely true: no word stronger than the sources';
const TEXTBOOK = /\b(the science|science of|physics of|anatomy|explain(s|ed|er)?|understanding|inside look|a look at|behind the|what (actually|really)? ?happens|how .* works?|millisecond|split-second|phenomenon|mechanism|biomechanic\w*|ligaments?|hamstrings?|magnitude|effusion|unprecedented|significant(ly)?|amid|facts? about|everything you)\b/i;
/** Every title rule that code can check. */
export function titleProblems(title) {
  const t = String(title || "").trim(), n = t.split(/\s+/).filter((w) => /\w/.test(w)).length, out = [];
  if (n < 3 || n > 7) out.push("The title must have 3 to 7 words (got " + n + ").");
  if (/[:;|\u2013\u2014]/.test(t)) out.push("No colon or dash in the title.");
  if (/\?/.test(t)) out.push("The title says what happened; it is not a question.");
  const w = t.match(TEXTBOOK); if (w) out.push('The title sounds like a textbook ("' + w[0] + '").');
  return out.length ? [out.join(" ") + " Title: " + TITLE_RULE + "."] : [];
}

/* ── what worked ── */
const score = (r) => r.views24h ?? r.views2h;
/** For the picker and the writer: our Shorts with known views, best first. */
export function whatWorked(shorts) {
  const known = shorts.filter((r) => score(r) != null).sort((a, b) => score(b) - score(a)).slice(0, 8); if (!known.length) return "";
  return "HOW OUR OWN SHORTS DID, best first\n" + known.map((r) => "- " + [r.views2h != null && r.views2h + " views after 2 hours", r.views24h != null && r.views24h + " after 24 hours", r.stayed != null && r.stayed + "% stayed to watch"].filter(Boolean).join(", ") + " | " + r.theme + " | " + r.title + (r.opening ? ' | opens with "' + r.opening + '"' : "")).join("\n") + "\n" + RESULTS.also + "\n\n";
}
/** The results table as Markdown. */
export function table(shorts) {
  const v = (x, u = "") => (x == null ? "" : x + u);
  return ["| Date | Topic | Title | Opening | Views 2 h | Views 24 h | Stayed to watch | Average watched |", "| --- | --- | --- | --- | --- | --- | --- | --- |", ...shorts.map((r) => "| " + [String(r.at).slice(0, 10), r.theme + (r.part ? " (" + r.part + ")" : ""), "[" + r.title + "](https://www.youtube.com/shorts/" + r.id + ")", v(r.opening), v(r.views2h), v(r.views24h), v(r.stayed, "%"), v(r.watched, "%")].join(" | ") + " |")].join("\n");
}
if (import.meta.url === "file://" + process.argv[1]) console.log(table(published()));
