// scripts/story3d/registry.mjs
// The template library: one JSON file per template in templates/, checked
// against the building blocks (blocks.mjs) as soon as anything loads it, so
// a typo stops the run in the first second and not in the middle of a render.
//
//   node scripts/story3d/registry.mjs      lists the templates
//
// status: "live"  in the daily rotation
//         "test"  only by hand (workflow input `template`), until a test
//                 draft made from a real story has passed the quality check
import fs from "fs";
import { fileURLToPath } from "url";
import { BLOCKS, CATALOG, ENVIRONMENTS, OVERLAYS, TRANSITIONS } from "./blocks.mjs";

const DIR = fileURLToPath(new URL("./templates/", import.meta.url));
const SOUNDS = ["tear", "snap", "impact", "thud", "boom", "heartbeat", "whoosh", "slowdown", "riser", "ding", "step1", "step2", "step3"];
export const PICKS = ["target", "sport", "side", "direction", "object", "organ", "agent", "place", "move"];   // what the picker can add (script.mjs)

function check(t, file) {
  const bad = [], known = (list, all, what) => { for (const k of list || []) if (!(Array.isArray(all) ? all.includes(k) : k in all)) bad.push("unknown " + what + ' "' + k + '"'); };
  for (const k of ["id", "name", "group", "status", "fits", "environments", "shots", "plain", "overlays", "sfx", "script", "limits", "card", "research", "sources", "youtube"]) if (t[k] === undefined) bad.push("missing " + k);
  if (t.id + ".json" !== file) bad.push("id is " + t.id); if (!["live", "test"].includes(t.status)) bad.push("status must be live or test"); if (bad.length) throw new Error("template " + file + ": " + bad.join(", "));
  known(t.environments, ENVIRONMENTS, "environment"); known(t.overlays, OVERLAYS, "overlay"); known(t.transitions, TRANSITIONS, "transition"); known(t.pick, PICKS, "pick"); known(Object.keys(t.shots), BLOCKS, "shot"); known(t.sfx.map((s) => s.play), SOUNDS, "sound");
  // The asset library: props, movements and outfits by name; its sets are filmed with "scene".
  known(t.props, CATALOG.props, "prop"); known(t.moves, CATALOG.moves, "movement"); if (t.light && !["day", "night"].includes(t.light)) bad.push("light must be day or night");
  if (typeof t.place === "string" && t.place in CATALOG.sets) { known([t.outfit].filter((x) => typeof x === "string"), CATALOG.outfits, "outfit"); for (const k of Object.keys(t.shots)) if (k !== "scene" && BLOCKS[k].set === "place") bad.push(k + " can't be filmed in " + t.place + ", only scene"); } else if (t.shots.scene) bad.push("scene needs a place from the asset library");
  // Which sets of the library its stories can be filmed in (cast.mjs).
  if (t.sets) { const s = t.sets, all = (l) => l.filter((x) => !x.startsWith("group:")); for (const g of (s.story || []).filter((x) => x.startsWith("group:"))) if (!Object.values(CATALOG.sets).some((q) => q.group === g.slice(6))) bad.push("unknown " + g); known([...all(s.story || []), s.default, ...(s.show ? [s.show.place] : []), ...Object.values(s.organ || {}), ...Object.values(s.by || {})], CATALOG.sets, "set"); known([s.outfit].filter(Boolean), CATALOG.outfits, "outfit"); known((s.show || {}).shots, t.shots, "shot in this template"); if (!["day", "night"].includes(s.light)) bad.push("sets.light must be day or night"); if (s.only && s.only !== "headline") bad.push("sets.only can only be headline"); }
  const own = { ...t.shots, end: 1 }, L = t.limits; known([t.plain, ...(t.cutaways || []), ...(t.onlyBefore || []), ...t.sfx.map((s) => s.shot), ...t.script.impact.shots, ...(L.need || []), ...(L.any || []), ...(L.open || []), ...Object.keys(L.most || {}), ...Object.keys(L.exactly || {}), ...(L.before || []).flat()], own, "shot in this template");
  for (const [k, names] of Object.entries(t.camera || {})) known(names, (BLOCKS[k] || { cameras: [] }).cameras, "camera for " + k);
  for (const k of Object.keys(t.shots)) if (BLOCKS[k].once && BLOCKS[k].else && !own[BLOCKS[k].else]) bad.push(k + " needs " + BLOCKS[k].else);
  if (!t.shots[t.card.rows]) bad.push("no " + t.card.rows + " shot"); if (!t.overlays.includes(t.card.rows)) bad.push("no " + t.card.rows + " overlay");
  if (bad.length) throw new Error("template " + file + ": " + bad.join(", ")); return t;
}
export const TEMPLATES = Object.fromEntries(fs.readdirSync(DIR).filter((f) => f.endsWith(".json")).sort().map((f) => { let t; try { t = JSON.parse(fs.readFileSync(DIR + f, "utf8")); } catch (e) { throw new Error("template " + f + ": " + e.message); } return [t.id, check(t, f)]; }));
export const T = (topic) => { const t = TEMPLATES[topic]; if (!t) throw new Error("no template called " + topic + "; there are " + Object.keys(TEMPLATES).join(", ")); return t; };
export const live = () => Object.values(TEMPLATES).filter((t) => t.status === "live").map((t) => t.id);

/** Fills in {name}; what is not known stays empty. */
export const fill = (text, v = {}) => String(text).replace(/\{(\w+)\}/g, (m, k) => (k in v ? String(v[k] ?? "") : m));
/** A value that depends on the direction of a price move, or is just a value. */
export const way = (x, trend) => (x && typeof x === "object" && !Array.isArray(x) && "up" in x ? x[trend < 0 ? "down" : "up"] : x);
/** The camera of the n-th shot of this kind: an index into blocks.cameras. */
export const cameraOf = (topic, kind, n) => { const all = BLOCKS[kind].cameras, own = (T(topic).camera || {})[kind]; return own ? all.indexOf(own[n % own.length]) : n % all.length; };

if (import.meta.url === "file://" + process.argv[1]) for (const t of Object.values(TEMPLATES)) console.log(t.status.padEnd(5), t.group.padEnd(10), t.id.padEnd(15), t.name, "|", t.environments.join(", "));
