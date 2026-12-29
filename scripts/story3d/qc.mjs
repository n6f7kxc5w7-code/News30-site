// scripts/story3d/qc.mjs: Gemini looks at the pictures before anything goes up.
//   node qc.mjs shots <prep>        one small test frame per 3D shot, before
//       the long render. A shot that looks broken or empty gets another
//       camera and is looked at once more. Still broken: a plain shot takes
//       its place, or the run stops here.
//   node qc.mjs final <prep> <dir>  the six stills of the finished video.
//       Anything broken stops the upload. One call, and a second look only if
//       this video's one retry is still free.
// The answer comes through the Batch API, so this can wait BATCH_WAIT_MIN
// minutes. No answer by then stops the run: nothing goes up unseen.
// Only for videos that go to YouTube; test renders are not sent to Gemini.
// Ratings: premium, fine, empty, broken.
import fs from "fs/promises";
import path from "path";
import { execFile } from "child_process";
import { promisify } from "util";
import { fileURLToPath } from "url";
import { ask, parse, geminiCost, alreadySpent, canRetry, useRetry, giveUp } from "./script.mjs";
import { SHOTS, templateOf } from "./library.mjs";

const exec = promisify(execFile), log = (...a) => console.log("[story3d]", ...a), [mode, prep, dir] = process.argv.slice(2);
const file = path.join(prep, "timeline.json"), tl = JSON.parse(await fs.readFile(file, "utf8")), costs = path.join(prep, "cost.json"), cost = JSON.parse(await fs.readFile(costs, "utf8")); alreadySpent(cost.gemini, !!process.env.FRAMES_FROM);

process.on("uncaughtException", async (e) => { if (e.waiting) { await giveUp(); console.error("::error::3D story: Gemini did not look at the pictures in time" + (mode === "final" ? ". The video is ready: run again with frames_from = " + (process.env.GITHUB_RUN_ID || "this run") : "")); } else console.error(e); process.exit(1); });
const LOOK = `You check frames of a stylised 3D animation before it is published. This is what is NORMAL and never a fault: a smooth grey mannequin without a face, with chunky striped brown hair and a plain turquoise and cream outfit; strong, saturated colours with one main colour per place, such as purple, gold, red or deep blue, and coloured rim light; a low-poly crowd; glass-like see-through bodies in electric blue and cyan, with the part it is about in amber or coral-red; a dark room with a blue grid; motion blur; strong close-ups that crop the body; sparks, grass and water drops in the air.
Rate each picture:
- "premium": clear subject, good composition and light.
- "fine": nothing wrong, but not special.
- "empty": no clear subject: mostly sky, floor or blank wall, or the thing it should show is missing or tiny.
- "broken": a visible fault. Arms straight out to the sides (T-pose), a limb bent or stretched impossibly, feet floating well above or sunk in the ground while standing, body parts or clothes through each other in an obvious way, the camera inside an object, pink or black missing surfaces, or text that is cut off or unreadable.
${mode === "shots" ? "These are raw test frames: labels, captions, numbers, bars and logos are drawn on later. Their absence is NEVER a fault; judge only the 3D picture.\n" : ""}Be strict about real faults and do not invent any; a runner in mid-stride has both feet in the air.
Reply as JSON: {"pictures": [{"n": 1, "rating": "...", "why": "short"}]}`;
async function rate(pics) {
  const out = []; for (let i = 0; i < pics.length; i += 20) {
    const part = pics.slice(i, i + 20), images = await Promise.all(part.map(async (p) => (await fs.readFile(p.file)).toString("base64")));
    const { text } = await ask({ json: true, what: "pictures", system: LOOK, contents: [{ role: "user", text: part.map((p, k) => "Picture " + (k + 1) + ": " + p.about).join("\n"), images }] }), got = parse(text).pictures || [];
    part.forEach((p, k) => { const g = got.find((x) => Number(x.n) === k + 1) || { rating: "broken", why: "not rated" }; out.push({ ...p, rating: g.rating, why: String(g.why || "") }); });
  }
  return out;
}
const save = async () => { cost.gemini = geminiCost(); await fs.writeFile(costs, JSON.stringify(cost, null, 1)); }, bad = (r) => ["broken", "empty"].includes(r.rating);
// Only what the 3D picture itself shows: the descriptions also tell the
// writer about texts, and those are drawn on after the render.
// A person shot in a set does what the set asks for (s.move), not what the
// script first asked for (s.was): "sits on the ground" is wrong on a bench.
const picture = (s) => s.kind === "scene" && s.move ? "The person in the set \"" + s.place + "\", movement: " + s.move + (/^(sit|type|eat|drive)/.test(s.move) ? " (on a seat, feet on the floor)" : "") : (s.was === "organ" ? "The person, tiny, inside the body (set: " + s.place + ")" : (s.was ? "Set: " + s.place + ". " : "") + (SHOTS[s.was || s.kind].use[tl.topic] || "")).split(".").slice(0, s.was && s.was !== "organ" ? 2 : 1).join(".").replace(/,? (its|with its) name[^,.]*|,? with (2 or 3 key figures|its size written on it)( ON SCREEN)?|while the (recovery-time bars fill up|number counts up) ON SCREEN|ON SCREEN/gi, "").trim();
const about = (s) => (s.was || s.kind) + ": " + picture(s) + '. Said here: "' + tl.lines[s.line].text + '"';

if (mode === "shots") {
  const swap = templateOf(tl.topic).plain; let todo = tl.shots.map((s, i) => i).filter((i) => SHOTS[tl.shots[i].kind].d3); const notes = [], was = {};
  for (let round = 1; todo.length && round <= 2; round++) {
    const frame = (i) => { const s = tl.shots[i], n = s.frames - (s.freeze || 0); return s.frame0 + Math.min(n - 1, Math.round(n * (s.wipe || s.emerge ? .75 : .55))); }, out = path.join(prep, "check" + round), t = Date.now();
    await exec(process.env.PYTHON || "python", [fileURLToPath(new URL("./render.py", import.meta.url)), file, out, "0", "1", "40", "4", todo.map(frame).join(",")], { maxBuffer: 1 << 28 });
    const r = await rate(todo.map((i) => ({ i, file: path.join(out, "f" + String(frame(i)).padStart(5, "0") + ".jpg"), about: about(tl.shots[i]) + (was[i] ? ". From another camera a reviewer said: \"" + was[i] + "\". Look for that same fault first; if it is still there, even faintly, the picture is broken" : "") }))); log("test frames round " + round + ":", todo.length, "in", ((Date.now() - t) / 1000).toFixed(0) + "s"); for (const x of r) { log("  shot " + (x.i + 1), tl.shots[x.i].kind, "→", x.rating, "|", x.why); notes.push({ round, shot: x.i, kind: tl.shots[x.i].kind, rating: x.rating, why: x.why }); }
    const fails = r.filter(bad), hard = []; for (const x of fails) {
      if (x.rating === "broken") was[x.i] = String(x.why || "").slice(0, 160); const s = tl.shots[x.i], v = SHOTS[s.kind].variants;
      const plain = () => { s.kind = swap; s.variant = 0; for (const k of ["ramp", "rate", "dive"]) delete s[k]; log("  shot " + (x.i + 1) + ": replaced by " + swap); }, can = !s.impact && !s.was && s.kind !== swap && s.set === "place";
      if (round === 1 && v > 1) { s.variant = (s.variant + 1) % v; log("  shot " + (x.i + 1) + ": another camera"); }
      else if (can) plain();
      else hard.push(x);
    }
    // "Empty" is a matter of taste; a real fault is not.
    const broken = hard.filter((x) => x.rating === "broken"); if (broken.length) { await save(); throw new Error("shots still broken: " + broken.map((x) => x.i + 1 + " " + tl.shots[x.i].kind + " (" + x.why + ")").join(", ")); }
    todo = fails.filter((x) => !hard.includes(x)).map((x) => x.i);
  }
  await fs.writeFile(file, JSON.stringify(tl, null, 1)); await fs.writeFile(path.join(prep, "qc-shots.json"), JSON.stringify(notes, null, 1)); await save(); log("test frames: all shots good, Gemini $" + (geminiCost().tokensUsd + geminiCost().searchUsd).toFixed(4) + " so far");
} else {
  const names = (await fs.readdir(dir)).filter((n) => n.endsWith(".jpg")).sort(), what = { "1-hook": "the opening", "2-slow": "time slows down", "3-impact": "the impact, a frozen and partly dark blue picture with one huge caption word is intended", "4-inside": "the explanation", "5-twist": "the twist", "6-end": "the end card: text over a blurred picture is intended" };
  const pics = names.map((n) => ({ name: n, file: path.join(dir, n), about: what[n.replace(".jpg", "")] + ". The captions, labels and the news30.live mark on top belong there." })); let r = await rate(pics);
  if (r.some(bad) && canRetry()) { useRetry("a second look at the pictures"); pics.forEach((p) => (p.about += " Second look: be sure before you call it broken.")); const again = await rate(pics); r = r.map((x, i) => (bad(x) && !bad(again[i]) ? again[i] : x)); } // one bad call is not enough
  for (const x of r) log("still", x.name, "→", x.rating, "|", x.why); await fs.writeFile(path.join(dir, "ratings.json"), JSON.stringify(r.map(({ name, rating, why }) => ({ name, rating, why })), null, 1)); await save();
  const broken = r.filter((x) => x.rating === "broken"); if (broken.length) throw new Error("not uploaded, broken pictures: " + broken.map((x) => x.name + " (" + x.why + ")").join(", ")); if (r.filter((x) => x.rating === "empty").length > 1) throw new Error("not uploaded, too many empty pictures");
}
