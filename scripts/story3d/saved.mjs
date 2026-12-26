// scripts/story3d/saved.mjs
// Answers we already paid for, in the table gemini_saved (gemini-budget.sql):
//   ask:<hash>            one Gemini answer, by the exact question
//   job:<hash>:<n>        try n of that question: the batch job at Google we wait
//                         for, or why it gave nothing
//   picking:<rules>       the story lists sent to the picker, until it answers
//   writing               the story whose script is being written, so the next
//                         run goes on with it
//   pick:<rules>:<story>  which template a story got
//   research:<story>      the one Google Search for a story, with its pages
//   script:<story>:<tpl>  the finished, checked script
//   out:<story>           a story that gave no good script; not tried again
//   started:<day>         how many new scripts were started that day
import { db } from "../../api/_gemini-budget.js";
import { createHash } from "crypto";

export const hash = (x) => createHash("sha256").update(typeof x === "string" ? x : JSON.stringify(x)).digest("hex").slice(0, 24);
export async function getMany(keys) {
  const out = {}; for (let i = 0; i < keys.length; i += 50) for (const r of (await db("gemini_saved?select=key,value&key=in.(" + keys.slice(i, i + 50).map((k) => encodeURIComponent('"' + k + '"')).join(",") + ")")) || []) out[r.key] = r.value;
  return out;
}
export const get = async (key) => (await getMany([key]))[key] ?? null;
export async function put(entries) {
  const rows = Object.entries(entries).map(([key, value]) => ({ key, value }));
  if (rows.length) await db("gemini_saved?on_conflict=key", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: rows });
}
/** Removes a key. → what it held, or null when it was gone already, so that
 *  of two runs only one gets it. */
export const take = async (key) => { const r = await db("gemini_saved?key=eq." + encodeURIComponent(key), { method: "DELETE", prefer: "return=representation" }); return r && r[0] ? r[0].value : null; };
