// scripts/story3d/script.mjs
// Script generator for "Story behind the headline":
//   1. research    Gemini with Google Search grounding finds the facts; we
//                  fetch the pages it used and keep only reliable ones
//   2. write       three candidates, 110-140 words, using only those pages;
//                  each line says how it is spoken (delivery, pause, emphasis)
//   3. judge       a separate call scores them 1-10 on hook, tension,
//                  clarity, pacing and accuracy. Only a script with accuracy
//                  9+ and hook 8+ goes on; if there is none, three new ones,
//                  and then the story is skipped
//   4. factCheck   another Gemini call checks every line against the saved
//                  pages, and must quote the source. A quote we can't find
//                  in the page counts as unsupported. Unsupported lines are
//                  rewritten or removed, then checked again.
// No fallback to another model: without grounding there is no video.

import { geminiGenerate } from "../../api/_gemini.js";
import { SHOTS, TARGETS, LOOKS, LAST_LINE, WORDS, DELIVERY, impactOf, settle, OBJECTS, LONG, SIZE, ORGANS, AGENTS, HIT_TARGETS, TOPICS, problems, isMedical, isReliable, isInjury, LOOK_AT, avoid, targetOf, stockOf } from "./library.mjs";

const log = (...a) => console.log("[story3d]", ...a);
// Prices in USD per million tokens and per 1,000 searches (the first 5,000
// searches a month are free). Flash doubles on 1 January 2027.
const PRICE = Date.now() < Date.UTC(2027, 0, 1) ? { in: 0.75, out: 3.75, search: 14 } : { in: 1.5, out: 7.5, search: 14 };
const spent = { calls: 0, in: 0, out: 0, searches: 0, models: new Set() };
export const geminiCost = () => ({ ...spent, models: [...spent.models], tokensUsd: (spent.in * PRICE.in + spent.out * PRICE.out) / 1e6, searchUsd: (spent.searches * PRICE.search) / 1000 });
// Never spend more than this on one video, searches included. Counted before
// every call, with the most that call can cost, so the cap can't be passed.
export const MAX_USD = 2;
const worst = (o) => (o.contents.reduce((n, m) => n + (m.images || []).length, 0) * 1600 / 1e6) * PRICE.in + ((o.contents.reduce((n, m) => n + m.text.length, 0) + String(o.system || "").length) / 3 / 1e6) * PRICE.in + ((o.search ? 60000 : 0) / 1e6) * PRICE.in + (32768 / 1e6) * PRICE.out + (o.search ? (10 * PRICE.search) / 1000 : 0);
const usd = () => { const c = geminiCost(); return c.tokensUsd + c.searchUsd; };
// Always the full Flash model: Flash-Lite let false claims through the
// fact-check. When Flash is busy we wait; there is no hurry here.
const MODELS = [process.env.GEMINI_MODEL || "gemini-flash-latest"];
export const alreadySpent = (c) => { spent.calls += c.calls; spent.in += c.in; spent.out += c.out; spent.searches += c.searches; for (const m of c.models) spent.models.add(m); };
export async function ask(o) {
  // Now and then the model breaks its own JSON; then we simply ask again.
  for (let i = 1; ; i++) { const r = await askOnce(o); if (!o.json) return r; try { parse(r.text); return r; } catch (e) { if (i >= 4) throw new Error("the model returned broken JSON " + i + " times: " + e.message); log("broken JSON from the model, asking again"); } }
}
async function askOnce(o) {
  if (usd() + worst(o) > MAX_USD) throw new Error("stopped before passing the Gemini limit of $" + MAX_USD + " per video (spent $" + usd().toFixed(2) + ")");
  let r; for (let i = 0; ; i++) try { r = await geminiGenerate({ maxTokens: 32768, timeoutMs: 120000, totalMs: 240000, models: MODELS, ...o }); break; } catch (e) { if (o.thinking && /^400/.test(e.reason || "")) { log("this model does not take a thinking level"); o = { ...o, thinking: null }; continue; } if (i >= 4 || !/^(timeout|empty|network|429-(?!credits)|5\d\d)/.test(e.reason || "network")) throw e; log("gemini is busy (" + (e.reason || e.message) + "), waiting"); await new Promise((q) => setTimeout(q, 15000 * (i + 1))); }
  const u = r.usage || {}, was = usd();
  spent.calls++; spent.in += (u.promptTokenCount || 0) + (u.toolUsePromptTokenCount || 0); spent.out += (u.candidatesTokenCount || 0) + (u.thoughtsTokenCount || 0); spent.searches += ((r.grounding && r.grounding.webSearchQueries) || []).length; spent.models.add(r.version || r.model); log("$" + (usd() - was).toFixed(3), o.what || (o.search ? "research" : "call"), "(" + (u.promptTokenCount || 0) + " in, " + (u.candidatesTokenCount || 0) + " out, " + (u.thoughtsTokenCount || 0) + " thinking)"); return r;
}
export const parse = (t) => { const m = t.replace(/^```(?:json)?|```$/gm, "").match(/\{[\s\S]*\}/); if (!m) throw new Error("the model returned no JSON"); return JSON.parse(m[0]); };
const norm = (s) => String(s).toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, " ").trim();

/* ── which story fits our shots best? ── */
const list = (o) => Object.entries(o).map(([k, v]) => k + " (" + v + ")").join(", ");
/** Reads all candidate headlines at once. → the stories that fit, best first:
 *  [{ story, topic, score, target, trend, organ, agent, place, sport, side, reason }] */
export async function choose(stories, made = []) {
  // In small batches: given hundreds at once, the model overlooks good ones.
  const all = stories.filter((s) => !avoid(s)).slice(0, 240), out = [];
  for (let i = 0; i < all.length; i += 40) out.push(...(await chooseFrom(all.slice(i, i + 40), made)));
  return out.sort((a, b) => b.score - a.score);
}
const hint = (s) => { const t = targetOf(s), m = !t && stockOf(s); return t ? " (our text check: " + TARGETS[t].label.toLowerCase() + " injury)" : m ? " (our text check: share price move)" : ""; };
async function chooseFrom(all, made) {
  const { text } = await ask({ json: true, what: "story pick", system: `You pick stories for "Story behind the headline": 30-second 3D animations that show ONE physical moment behind a news story. Each video uses one template:
- injury: a lone runner hurts the hamstring, quadriceps, groin, calf, achilles, acl, knee or ankle, without contact. The story must be about a named athlete with that injury.
- contact: two players collide; the runner is left with a concussion or an acl, knee or ankle ligament injury. The story must be about a named athlete with that injury.
- stock: a person watches one listed company's share price clearly rise or fall by 5% or more, with a reported reason.
- scale: a person stands next to ONE real thing the story is about, shown at its real size. Only these: ${list(OBJECTS)}. Between ${SIZE.min} and ${SIZE.max} meters. For science, space, engineering and record stories where the size is surprising.
- crowd: one big number becomes something you can see: that many people, dollars (from $1 million) or miles around a person. For stories where the number itself is the news and has a surprising side.
- body: what happens inside an ordinary person's body: ${list(ORGANS)}. For health, illness, medicine, sleep, food, sport science and other science stories.
RULES
- Never: tragedies, deaths, victims, disasters, crime, courts, war, weapons, elections, politics, governments' conflicts, migration, religion, celebrity gossip, or a real person's private illness. When in doubt, leave it out.
- The template must explain the story, not just decorate it. Is there a moment that makes someone hold their breath, or say "I had no idea it was that big"?
- Score 1 to 10: 10 = the story is exactly this, vivid and surprising; 7 = good; 5 = forced. Use each story once, with its best template.
- Go through EVERY story, one by one, and ask what physical thing is behind it: the injury in a team report, the size of the machine, the number in a business or sports headline, the organ in a health story. Two of these videos are made every day, so list all that score 6 or more, but never raise a score to fill the list.
- ALREADY MADE lists our recent videos. Never pick a story about the same event or the same person's same injury, also when another outlet reports it. Take 2 points off a story that would show the same thing (the same body part, object or organ) as one of the newest 4.
A hint from our text check means the words are there; judge the story yourself.
Reply as JSON, best first, or an empty list: {"picks": [{"n": 12, "template": "scale", "score": 9, "reason": "short", "target": "acl" (injury and contact only), "direction": "up"|"down" (stock only), "object": "rocket" (scale only), "organ": "heart", "agent": "what the blood carries, one of: ${Object.keys(AGENTS).join(", ")}" (body only), "place": "clinic"|"track" (body only: track when the story is about exercise or sport), "sport": ${LOOKS.filter((l) => l !== "office").map((l) => JSON.stringify(l)).join("|")} (injury and contact only: "football" is American football, "soccer" is association football, "athletics" every other sport), "side": "left"|"right"|"unknown" (injury and contact only)}]}`,
    contents: [{ role: "user", text: (made.length ? "ALREADY MADE, newest first\n" + made.map((h) => "- " + h).join("\n") + "\n\n" : "") + "STORIES\n" + all.map((s, i) => i + 1 + ". [" + s.category + "] " + s.headline + (s.description ? " | " + String(s.description).slice(0, 260) : "") + hint(s)).join("\n") }] });
  const out = [], used = new Set();
  for (const p of parse(text).picks || []) {
    const story = all[Number(p.n) - 1], topic = p.template, no = (why) => log("  not used:", story ? story.headline : "#" + p.n, "|", topic, "|", why);
    if (!story || used.has(story.id) || !TOPICS.includes(topic)) { no("unknown story or template"); continue; } used.add(story.id);
    const c = { story, topic, score: Number(p.score) || 0, reason: String(p.reason || ""), target: null, trend: null, side: p.side, sport: p.sport };
    if (c.score < 7) { no("score " + c.score); continue; }
    // The model proposes; our own stored text has to agree.
    if (isInjury(topic)) { c.target = targetOf(story); if (!c.target) { no("no injury our shots can show"); continue; } }
    if (topic === "stock") { c.trend = stockOf(story); if (!c.trend) { no("no clear price move of 5% or more"); continue; } }
    if (topic === "scale" && !OBJECTS[p.object]) { no("no model of " + p.object); continue; } if (topic === "scale") c.object = p.object;
    if (topic === "body") { c.organ = ORGANS[p.organ] ? p.organ : null; if (!c.organ) { no("no model of " + p.organ); continue; } c.agent = AGENTS[p.agent] ? p.agent : "cells"; c.place = p.place === "track" ? "track" : "clinic"; }
    out.push(c);
  }
  return out;
}

/** After the research: a hit needs the collision shots, and only then. */
async function settleContact(c, notes) {
  const { text } = await ask({ json: true, thinking: "low", what: "contact check", contents: [{ role: "user", text: `From these notes only: was the injury in this story caused by contact (a tackle, collision, blow, fall onto someone)? Reply as JSON: {"contact": "yes"|"no"|"unknown", "why": "short"}\nHEADLINE: ${c.story.headline}\nNOTES:\n${notes}` }] });
  const r = parse(text), hit = r.contact === "yes" || (c.target === "concussion" && r.contact !== "no"); log("caused by contact:", r.contact, "(" + r.why + ")");
  if (hit && !HIT_TARGETS.includes(c.target)) throw Object.assign(new Error("the injury came from contact, which we can't show for this body part: " + r.why), { unfit: true });
  if (!hit && c.target === "concussion") throw Object.assign(new Error("a concussion without a collision: " + r.why), { unfit: true });
  c.topic = hit ? "contact" : "injury";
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

const STOCK_RESEARCH = (story) => `Use Google Search. Research the share price move behind this news story, for a short explainer video.
HEADLINE: ${story.headline}
SUMMARY: ${story.description || ""}
Find, from major financial news outlets, company filings and exchanges only:
1. how far the price moved, when, and what it was reported to mean in market value
2. the reported reason, step by step
3. what analysts or the company said, with names
4. one surprising, well-documented fact that puts the move in perspective
5. how a price move like this works, in plain words
Answer as a short list of facts, each with its date.`;

const FIND = {
  scale: (c) => `Research the size of ${OBJECTS[c.object]} in this news story, for a short explainer video that shows it at its real size next to a person.
Find, from the makers, space agencies, science institutions, record keepers and major news outlets only:
1. its exact ${LONG.includes(c.object) ? "length" : "height"} (in feet and meters), and its weight or other key numbers
2. two or three everyday things of a similar or much smaller size, with numbers
3. how it works or what it does, step by step, in plain words
4. one surprising, well-documented fact about its size or power
5. what exactly is reported in the news story`,
  crowd: () => `Research the big number in this news story, for a short explainer video that makes the number visible.
Find, from official statistics, company filings, major institutions and major news outlets only:
1. the exact number, what it counts, for which period, and who reported it
2. what it can be compared with: other well-known numbers (populations, budgets, prices, distances), each with its value
3. how it came about, step by step, in plain words
4. one surprising, well-documented fact that puts the number in perspective
5. what exactly is reported in the news story`,
  body: (c) => `Research what happens inside the body in this news story, for a short explainer video. The part shown is: ${ORGANS[c.organ]}.
Find, from medical and scientific sources (NIH, CDC, WHO, Cleveland Clinic, Mayo Clinic, NHS, Johns Hopkins, medical journals) and major news outlets only:
1. what this organ normally does, step by step, with a surprising number
2. what goes wrong or changes in this story, step by step, in plain words
3. what it feels like, or what you would notice
4. one surprising, well-documented fact
5. what exactly is reported in the news story: who found it, in how many people, and how certain it is`,
};
export async function research(c) {
  const { story, target } = c;
  const question = FIND[c.topic] ? "Use Google Search. " + FIND[c.topic](c) + "\nHEADLINE: " + story.headline + "\nSUMMARY: " + (story.description || "") + "\nAnswer as a short list of facts, each with its source." : !target ? STOCK_RESEARCH(story) : `Use Google Search. Research the ${TARGETS[target].label.toLowerCase()} injury behind this news story, for a short explainer video.
HEADLINE: ${story.headline}
SUMMARY: ${story.description || ""}
Find, from medical sources (NIH/PubMed, AAOS OrthoInfo, Cleveland Clinic, Mayo Clinic, NHS, Johns Hopkins) and major news outlets only:
1. how it works while running, step by step: what it does in each part of the stride, what pulls against what, at which exact moment it is most at risk and why (search for a sports medicine review on the injury mechanism)
2. what the injury feels like
3. typical recovery times for mild, partial and complete injuries
4. two or three surprising, well-documented facts (how often it comes back, how fast it happens, how big the forces are, who gets it most)
5. what is actually reported about this person's injury, and whether contact caused it
Answer as a short list of facts.`;
  const sources = []; let papers = 0; const seen = new Set(), tried = new Set(); let notes = "";
  // Our own stored summary of the outlet's report always counts as a source.
  sources.push({ id: "S1", url: story.article_url, title: story.source + ": " + story.headline, text: [story.headline, story.description, "This news story was reported by " + story.source + "."].filter(Boolean).join("\n") });
  const medical = () => sources.filter((s) => isMedical(s.url)).length;
  const lacking = () => (target ? medical() < 2 && "fewer than 2 reliable medical sources could be read" : sources.length < 3 ? "fewer than 2 reliable outlets could be read" : c.topic === "body" && !medical() && "no reliable medical source could be read");
  // A second search names good places to look, if the first found too little.
  for (const round of [1, 2]) {
    if (round === 2) { if (!lacking()) break; log("searching again:", lacking()); }
    const { text, grounding, version: model } = await ask({ search: true, requireSearch: true, contents: [{ role: "user", text: question + (round === 2 ? "\nUse pages from these sites, and search for each of them by name: " + (LOOK_AT[c.topic] || LOOK_AT.injury).join(", ") + "." : "") }] }); notes += text + "\n";
    const chunks = ((grounding && grounding.groundingChunks) || []).map((c) => c.web && c.web.uri).filter(Boolean);
    if (!chunks.length) throw new Error("Gemini answered without Google Search sources");
    const urls = [...new Set([story.article_url, ...(target ? TARGETS[target].curated : []), ...chunks].filter(Boolean))].slice(0, 24);
    const pages = await Promise.all(urls.filter((u) => !tried.has(u)).map((u) => (tried.add(u), fetchPage(u))));
    for (const p of pages) {
      const key = p.url.split(/[?#]/)[0]; const ok = isReliable(p.url, story); const body = ok ? relevant(p.text, target) : "";
      if (!ok || body.length < 200 || seen.has(key)) { if (!seen.has(key)) log("source skipped:", key.slice(0, 110), ok ? "(no usable text, " + p.status + ")" : "(not on the reliable list)"); seen.add(key); continue; }
      // Four papers are plenty; every page is read again in each check.
      if (/\/articles\/PMC/.test(key) && ++papers > 4) { seen.add(key); continue; }
      seen.add(key); sources.push({ id: "S" + (sources.length + 1), url: key, title: p.title, text: body });
    }
    log("research by", model + ":", chunks.length, "search results,", sources.length, "usable sources"); for (const s of sources) log("  ", s.id, s.url);
  }
  if (lacking()) throw Object.assign(new Error(lacking()), { unfit: true });
  return { notes, sources };
}

const pack = (sources) => sources.map((s) => `[${s.id}] ${s.title || ""} ${s.url}\n${s.text}`).join("\n\n");

// Style only: their facts, phrases and comparisons may not be reused.
const EXAMPLES = [`Ninety seconds left. Score tied. And his leg is about to betray him. He sprints. Full speed. Let's slow time down. His leg whips forward like a catapult… and the muscles behind it slam on the brakes. He's tired. So are they. Pop. Players say it feels like being shot from behind. Nobody's there. And the cruel part? Once it tears… it's more likely to tear again. That's what happened this week. The rest of the story, in 30 seconds, on news30.live.`,
  `One wrong step. That's all it takes to lose a season. He plants his foot. Turns. His body twists. His foot doesn't. Freeze. Inside his knee, one small ligament is holding everything together. Snap. Many players say they hear it. And the brutal part? Nobody even touched him. That's what happened this week. The rest of the story, in 30 seconds, on news30.live.`];

const shotsFor = (topic) => Object.entries(SHOTS).filter(([, v]) => v.use[topic]).map(([k, v]) => "- " + k + ": " + v.use[topic]).join("\n");

// What each kind of story shows, and what is special about writing it.
const ABOUT = {
  injury: () => ({ what: "This one follows a made-up player into the moment a body part gives way, and cuts inside the leg for the second it happens",
    who: `- The character is "he" ("she" if the story is about women's sport): a nameless, made-up player in a made-up match. Never the person in the news.
- scene: the match clock and score on our scoreboard are fiction, and the ONLY things you may invent. Say at most the time left and that the score is tied, and put the same in "scene". Line 1 shows the runner himself (shot "sprint").`,
    order: "sprint, board, sprint, feet, sprint, slow (time slows down), xray, slow, xray, injury (the one word), pullup, hold, hold (the twist is set up), recovery (the twist, while the bars fill), hold (headline), end",
    impact: `"Pop.", "Snap." or "Tear."`,
    shape: `"scene": {"clock": "1:30", "score": [21, 21], "period": "4TH"}, "speed": {"value": 19, "unit": "mph"} (a meter on screen, only if a source gives a sprint speed; no line says it; otherwise leave it out), "recovery": [{"name": "Mild strain", "time": "up to 3 weeks", "weeks": 3}],`,
    rules: `scene: fits the sport. American football: "1:30", "4TH". Soccer: "89:30", "". Basketball: "0:45", "4TH". Baseball: "9" as clock, "INN". Other sports: a clock and "".
recovery: 2 or 3 rows from mild to severe, all from the sources. name: at most 16 characters. time: at most 18 characters, like "4 to 6 months", with both ends of a range. weeks: the upper end as a plain number, only used to draw the bar. If the sources give no healing times, leave recovery empty and do not use the recovery shot. These bars are the only place for healing times.` }),
  contact: () => { const a = ABOUT.injury(); return { ...a, what: "This one follows a made-up player into a collision, and cuts inside the body for the second it happens",
    order: "sprint, board, sprint, feet, sprint (another player closes in), xray (time stops), clash, xray, injury (the one word), down, down (the twist is set up), recovery (the twist, while the bars fill), down (headline), end",
    who: a.who + `\n- The other player is only "another player": never blame anyone, and never say or suggest this is how the person in the news got hurt.`, impact: `"Crack." only if it is not a bone; better "Snap.", "Pop." or "Impact."` }; },
  stock: (c) => ({ what: `This one follows an ordinary person in an office on the day a share price ${c.trend < 0 ? "falls" : "rises"}`, who: `- The character is "he" or "she", an ordinary person watching, never a real person or an insider.\n- Only give a reason for the move that the sources report. No predictions and no advice to buy, sell or hold.`,
    order: c.trend < 0 ? "walk, screen, walk, screen, screen (time slows down), screen, screen, shock (the one word), slump, slump (the twist is set up), figures (the twist, while the numbers show), slump (headline), end" : "walk, screen, walk, screen, screen (time slows down), screen, screen, cheer (the one word), walk, screen (the twist is set up), figures (the twist, while the numbers show), screen (headline), end", impact: c.trend < 0 ? `"Gone.", "Down."` : `"Up.", "Boom."`,
    shape: `"figures": [{"name": "One-day move", "value": "-12%"}],`, rules: "" }),
  scale: (c) => ({ what: `This one puts a small human next to ${OBJECTS[c.object]}, at its real size`, who: `- The character is "you", an ordinary person standing next to it. Start at your feet, then let it grow.
- Never say its size: the screen shows it. Make it felt with what happens to you: your neck, your steps, your shadow. The one comparison names a thing everyone knows and must follow from the size.
- The slow line stops time to look up or look closer ("Now let's stop, and look up.").`,
    order: "stand, meet, stand, meet, meet (time stops), rise, rise, compare (the one word), shock, around (the twist is set up), figures (the twist, while the numbers show), stand (headline), end", impact: `"Enormous.", "Gigantic."`,
    shape: `"object": {"kind": "${c.object}", "name": "its short name, under 25 characters", "meters": 121, "say": "397 feet"}, "figures": [{"name": "Weight", "value": "5,000 tons"}],`,
    rules: `object: the thing the video shows. meters: its ${LONG.includes(c.object) ? "length" : "height"}, as a number. say: the same size in feet, as written on screen.` }),
  crowd: () => ({ what: "This one takes the big number in the story and makes it visible: that many people, dollars or miles appear around one person", who: `- The character is "you", an ordinary person. Start with just you and one of it, then let the number grow around you.
- Never say the number: it counts up on the screen. The voice says what it is like to stand in it. The one comparison names a thing everyone knows and must follow from the number.
- Never mention the shapes on screen ("each block is..."): the label explains them.`,
    order: "stand, stand, stand, stand (time slows down), many, many, above (the one word), shock, among (the twist is set up), figures (the twist, while the numbers show), stand (headline), end", impact: `"All.", "Everyone.", "Gone."`,
    shape: `"amount": {"unit": "people"|"money"|"distance", "value": 10800000000, "say": "$10.8 billion"}, "figures": [{"name": "Per person", "value": "$32"}],`,
    rules: `amount: the ONE number the video shows. value: the full number (dollars, people or miles). say: the same number, short, as written on screen: "$10.8 billion", "45,000 people" or "26,000 miles".` }),
  body: (c) => ({ what: `This one goes inside an ordinary body. The part that lights up is: ${ORGANS[c.organ]}`, who: `- The character is "you", an ordinary person in an ordinary moment that turns out to matter.
- Only the organ named above lights up, with its name on screen; show what happens to it, never what it is for. ${c.agent === "cells" ? "" : "In the flow shot, " + AGENTS[c.agent] + " drifts among the blood cells."}
- No medical advice, no scare tactics, no promises of a cure. Say how sure the finding is when it is early ("in a small study", "in mice"). Never about a named person's illness.`,
    order: `stand, walk, stand, scan (time slows down), ${["virus", "bacteria", "fat", "sugar", "medicine"].includes(c.agent) ? "flow, " : "organ, "}organ, trouble (the one word), slump, stand (the twist is set up), figures (the twist, while the numbers show), stand (headline), end`, impact: `"Stop.", "Blocked.", "Gone."`,
    shape: `"figures": [{"name": "Beats a day", "value": "100,000"}],`, rules: "" }),
};
const FIGURES = `\nfigures: 2 or 3 numbers, all from the sources, seen on screen and never said; if you have none, leave it empty and do not use the figures shot. name: under 26 characters, value: under 12.`;

const styleOf = (c) => { const a = ABOUT[c.topic](c); return `You write 30-second scripts for "Story behind the headline", 3D animations people can't stop watching. ${a.what}. It is a scene from a thriller, never a lesson: the moment a viewer feels taught, they swipe.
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
${shotsFor(c.topic)}
A good order: ${a.order}.
STYLE EXAMPLES (rhythm, length and structure only; do not reuse their facts, phrases or comparisons):
${EXAMPLES.map((e, i) => i + 1 + '. "' + e + '"').join("\n")}`; };

const ANGLES = ["Open on time running out.", "Open on one small, ordinary movement that is about to go wrong.", "Open with the body or the thing itself as the danger nobody sees coming."];
const shapeOf = (c) => { const a = ABOUT[c.topic](c); return `Reply as JSON:
{"title": "YouTube title, under 70 characters, a hook, true", "lines": [{"text": "...", "shot": "...", "delivery": "${DELIVERY.join('"|"')}", "pause_after_ms": 120, "emphasis": ["word"], "label": "", "headline": false}],
 ${a.shape} "headline_card": "the headline in under 70 characters, with the name"}
delivery: line 1 "hook"; the line that stops time "slow"; the last one or more before the impact "build"; the impact and the line that sets up the twist "punch"; one chilling, quiet line may be "whisper"; the last "outro"; everything else "normal".
pause_after_ms: silence after the line, 60 to 400. emphasis: 1 or 2 key words exactly as they stand in the line, or none.
label: for lines in x-ray or organ shots: 1 to 4 words written next to the glowing part. This is where the names and numbers go that the voice leaves out ("Hamstring", "ACL", "3 muscles", "8x body weight"), true according to the sources. The first one names the part. Give a new one to each x-ray or organ line that has something worth knowing.
${a.rules}${isInjury(c.topic) ? "" : FIGURES}
headline: true only on the second-to-last line.`; };

async function write(c, sources, notes, { previous, feedback = [], angle = "" } = {}) {
  const { story, target, trend, topic } = c;
  const { text, version: model } = await ask({ json: true, what: previous ? "repair" : "script", thinking: previous ? "low" : "medium", system: styleOf(c), contents: [{ role: "user", text: `${target ? "INJURY: " + (TARGETS[target].name || TARGETS[target].label) : topic === "stock" ? "THE PRICE " + (trend < 0 ? "FELL" : "ROSE") : "TEMPLATE: " + topic}\nHEADLINE: ${story.headline} (${story.source}, ${String(story.article_published || story.created_at || "").slice(0, 10)}; today is ${new Date().toISOString().slice(0, 10)})\n\nSOURCES\n${pack(sources)}\n\nRESEARCH NOTES (only usable where the sources say the same)\n${notes}\n\n${angle ? "ANGLE FOR THIS VERSION: " + angle + "\n\n" : ""}${previous ? "YOUR LAST VERSION\n" + JSON.stringify(previous) + "\n\n" : ""}${feedback.length ? "FIX THIS\n- " + feedback.join("\n- ") + "\n\n" : ""}${shapeOf(c)}` }] });
  const s = parse(text); s.lines = (s.lines || []).map((l) => ({ text: String(l.text || "").replace(/\.\.\./g, "…").trim(), shot: l.shot, delivery: l.delivery, pause_after_ms: l.pause_after_ms, emphasis: l.emphasis, ...(l.label ? { label: l.label } : {}), headline: !!l.headline })).filter((l) => l.text); s.recovery = ((target && s.recovery) || []).map((r) => ({ ...r, weeks: Number(r.weeks) || Math.max(0, ...(String(r.weeks).match(/[\d.]+/g) || []).map(Number)) })); s.figures = (!target && s.figures) || []; if (s.object) s.object.meters = Number(s.object.meters); if (s.amount) s.amount.value = Number(String(s.amount.value).replace(/[^\d.]/g, "")); if (!s.speed || !Number(s.speed.value)) delete s.speed; if (!isInjury(topic)) delete s.scene; s.model = model; return settle(s);
}

/** One candidate that meets every rule code can check, or null. */
async function candidate(c, sources, notes, n, feedback) {
  let s = null, bad = [];
  for (let k = 0; k < 4; k++) {
    s = await write(c, sources, notes, { previous: s, feedback: k ? bad : feedback, angle: ANGLES[(n - 1) % ANGLES.length] }); bad = problems(s, c.topic, c.trend, EXAMPLES); const name = (c.story.entities && c.story.entities.people) || [];
    for (const p of name) if (p && s.lines.some((l) => l.text.toLowerCase().includes(String(p).toLowerCase()))) bad.push("Take the name " + p + " out of the lines; it belongs in headline_card.");
    if (!bad.length) return s;
  }
  log("candidate " + n + " dropped:", bad.join(" ")); return null;
}

/* ── the judge ── */
export const NEED = { accuracy: 9, hook: 8, flagged: 1 };
const MARKS = ["hook", "tension", "clarity", "pacing", "accuracy"];
const onScreen = (s) => [...s.lines.filter((l) => l.label).map((l) => "label " + JSON.stringify(l.label)), ...s.recovery.map((r) => r.name + ": " + r.time), ...s.figures.map((r) => r.name + ": " + r.value)];
/** Scores candidates 1-10 and runs the swipe test on every line.
 *  → [{ n, hook, tension, clarity, pacing, accuracy, total, notes, flagged: [{ i, line, why, fix }] }] */
async function judge(list, sources) {
  const { text } = await ask({ json: true, what: "scores", system: `You are the hardest editor of a big short-video channel. You did not write these scripts. Score each one from 1 to 10, using the whole scale (5 = average, 8 = clearly better than most of what is on YouTube Shorts, 10 = perfect):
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
The opening has to warn that something is about to go wrong. If the line that does so is weak, never answer with a cut: give a sharper "fix".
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
const passes = (r) => r.accuracy >= NEED.accuracy && r.hook >= NEED.hook && r.flagged.length <= NEED.flagged;
const logScore = (label, r) => { log(`scores ${label}: ${MARKS.map((m) => m + " " + r[m]).join(", ")}, swipe test ${r.flagged.length ? r.flagged.length + " flagged" : "clean"} | "${r.first}" | ${r.notes}`); for (const f of r.flagged) log("  swipe test:", JSON.stringify(f.line), "|", f.why, f.fix ? "→ " + f.fix : "→ cut"); };
/** Best of three; once more with the judge's notes; then the story is out. */
async function bestOf(c, sources, notes) {
  let feedback = []; const all = [];
  for (const round of [1, 2]) {
    const list = (await Promise.all([1, 2, 3].map((n) => candidate(c, sources, notes, n, feedback)))).filter(Boolean); if (!list.length) { feedback = []; continue; }
    const scores = await judge(list, sources); scores.forEach((r, i) => { r.round = round; r.first = list[i].lines[0].text; all.push(r); logScore(`round ${round}, script ${r.n}`, r); });
    const ok = scores.map((r, i) => ({ r, s: list[i] })).filter((x) => passes(x.r)).sort((a, b) => a.r.flagged.length - b.r.flagged.length || b.r.total - a.r.total || b.r.hook - a.r.hook);
    if (ok.length) { ok[0].r.chosen = true; log("chosen: round", round + ", script", ok[0].r.n + ", total", ok[0].r.total + "/50"); return { script: ok[0].s, flagged: ok[0].r.flagged, scores: all }; }
    log("no script reached accuracy " + NEED.accuracy + " and hook " + NEED.hook + " with at most " + NEED.flagged + " flagged line"); const top = scores.map((r, i) => ({ r, s: list[i] })).sort((a, b) => b.r.total - 3 * b.r.flagged.length - a.r.total + 3 * a.r.flagged.length)[0];
    feedback = ["An editor turned down the first versions. Needed: hook " + NEED.hook + "+, accuracy " + NEED.accuracy + "+, and at most " + NEED.flagged + " line that bores or lectures. Write a clearly better one, with a new opening. Take out or correct everything the editor could not find in the sources. The notes were:", ...scores.map((r) => "hook " + r.hook + ", accuracy " + r.accuracy + ", opening \"" + r.first + "\": " + r.notes + (r.flagged.length ? " Boring or lecturing: " + r.flagged.map((f) => '"' + f.line + '" (' + f.why + ")").join("; ") : "")), "The strongest version so far, to build on:\n" + top.s.lines.map((l) => l.text).join("\n")];
  }
  throw Object.assign(new Error("no script scored accuracy " + NEED.accuracy + "+ and hook " + NEED.hook + "+ with at most " + NEED.flagged + " flagged line in two rounds"), { unfit: true, scores: all });
}
/** The script with the flagged lines rewritten or cut, or null if that breaks a rule. */
const mend = (c, s, flagged) => { const m = settle({ ...s, lines: s.lines.map((l, i) => { const f = flagged.find((q) => q.i === i); return f ? { ...l, text: f.fix } : { ...l }; }).filter((l) => l.text) }); return problems(m, c.topic, c.trend, EXAMPLES).length ? null : m; };
const swipeNotes = (flagged) => flagged.map((f) => `"${f.line}" fails the swipe test (${f.why}). Cut it, or turn it into something that happens.`);

/** Second pass. → [{ i, line, verdict, source, quote, fix, why }] */
export async function factCheck(script, sources) {
  const items = [...script.lines.slice(0, -1).map((l) => l.text), ...script.recovery.map((r) => "Recovery card: " + r.name + ": " + r.time), ...script.lines.filter((l) => l.label).map((l) => 'Label on screen, next to the highlighted part, during "' + l.text + '": ' + l.label), ...(script.speed ? ["Speed meter on screen: " + script.speed.value + " " + script.speed.unit] : []), ...(script.figures || []).map((r) => "Figures card: " + r.name + ": " + r.value), ...(script.object ? ["Label on screen: " + script.object.name + ", " + script.object.say] : []), ...(script.amount ? ["Label on screen: " + script.amount.say] : []), "Headline card: " + script.headline_card, "Title: " + script.title];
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
- The title and the hook may be dramatic but must be true. A title needs no quote of its own words, only a source for what it claims.
- A fix keeps the script's voice: a short line of the story, present tense, 2 to 10 words. It never explains, defines or lectures, and a spoken line never gets a number, a healing time or a medical name (those are only for labels, cards and the title). If a spoken line can only be saved by explaining more, give "".
Reply as JSON: {"checks": [{"n": 1, "verdict": "...", "source": "S2", "quote": "...", "fix": "", "why": "short"}]}`, contents: [{ role: "user", text: `SOURCES\n${pack(sources)}\n\nITEMS\n${items.map((t, i) => i + 1 + ". " + t).join("\n")}` }] });
  const got = parse(text).checks || []; const pages = Object.fromEntries(sources.map((s) => [s.id, norm(s.text)]));
  log("fact-check by", model);
  return items.map((line, i) => {
    const c = got.find((x) => Number(x.n) === i + 1) || { verdict: "unsupported", why: "not checked by the model", fix: "" };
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

/** The whole chain. Throws if no version passes every check. */
export async function makeScript(c) {
  const { trend } = c, { notes, sources } = await research(c); if (c.target) await settleContact(c, notes); const topic = c.topic, best = await bestOf(c, sources, notes), { scores } = best; let script = best.script, feedback = []; const history = [], refused = new Map();
  const done = (s, checks) => ({ script: settle(s), checks, sources, history, scores, changes: logChanges(history) });
  // What the checker refused once stays refused, even if a later check lets it through.
  const check = async (s, round, label) => {
    const checks = await factCheck(s, sources); for (const k of checks) { const was = refused.get(norm(k.line)); if (was && k.verdict !== "unsupported") Object.assign(k, { verdict: "unsupported", why: was.why + " (refused in an earlier round)", fix: was.fix }); else if (k.verdict === "unsupported" && !/^the quote is not in/.test(k.why)) refused.set(norm(k.line), k); }
    history.push({ round, checks }); logChecks(checks, label); return checks;
  };
  // A flagged line never stays as it is: it is rewritten or cut.
  if (best.flagged.length) { const m = mend(c, script, best.flagged); if (m) { script = m; log("swipe test: flagged line rewritten or cut"); } else feedback = [...swipeNotes(best.flagged), "Keep every other line."]; }
  // The last word on the final text. → true, or the script goes round again.
  let mends = 0; const swipe = async () => {
    const [r] = await judge([script], sources); r.round = "final"; r.first = script.lines[0].text; scores.push(r); logScore("of the final text", r); // Every claim has just passed the fact-check, so here only the opening counts.
    const opening = (q) => q.lines.slice(0, 4).map((l) => l.text).join("|"), weak = r.hook < NEED.hook && !(mends && r.hook === NEED.hook - 1 && opening(script) === opening(best.script));   // an opening that already scored 8 may get a 7 on the second look
    if (!weak && (!r.flagged.length || (mends > 1 && r.flagged.length <= NEED.flagged))) return true;
    if (++mends > 3) throw Object.assign(new Error("the final text did not pass the swipe test"), { unfit: true, scores });
    const m = !weak && mend(c, script, r.flagged); if (m && r.flagged.every((f) => !f.fix && f.i > 3)) { script = m; log("swipe test: cut"); return r.flagged.length <= NEED.flagged || swipe(); }   // only cuts after the opening: nothing new to check
    if (m) { script = m; feedback = []; } else feedback = [...swipeNotes(r.flagged), ...(weak ? ["An editor scored the opening " + r.hook + " (needed " + NEED.hook + "). Write new first lines: a concrete danger nobody has seen coming yet, in lines 1 to 3. " + r.notes] : []), "Keep every other line."];
    return false;
  };
  for (let round = 1; round <= 7; round++) {
    if (feedback.length) { script = await write(c, sources, notes, { previous: script, feedback }); const bad = problems(script, topic, trend, EXAMPLES); if (bad.length) { log("round " + round + ": rules not met:", bad.join(" ")); feedback = [...feedback.filter((f) => /not supported|swipe test/.test(f)), ...bad]; continue; } }
    let checks = await check(script, round, "round " + round);
    let fails = checks.filter((c) => c.verdict === "unsupported"); if (!fails.length) { if (await swipe()) return done(script, checks); continue; }
    // Let the checker's own rewrites and removals stand if the result
    // still meets the rules and passes a fresh check.
    const n = script.lines.length - 1; const fixed = settle({ ...script, lines: script.lines.map((l, i) => { const f = fails.find((c) => c.i === i); return f ? { ...l, text: f.fix } : { ...l }; }).filter((l) => l.text) });
    if (fails.length <= 3 && fails.every((c) => c.i > 0 && c.i < n) && !problems(fixed, topic, trend, EXAMPLES).length) {
      checks = await check(fixed, round + "b", "round " + round + " after fixes"); script = fixed; fails = checks.filter((k) => k.verdict === "unsupported"); // go on from the better version
      if (!fails.length) { feedback = []; if (await swipe()) return done(script, checks); continue; }
    }
    feedback = fails.map((c) => `"${c.line}" is not supported by the sources (${c.why}). ${c.fix ? "This would be supported, but say it in your own punchy way: " + c.fix : "Remove or replace it with something the sources say."}`); feedback.push("Keep every other line that already worked, and keep the energy. Never add an explanation, a number or a medical name to a spoken line.");
  }
  throw Object.assign(new Error("no script passed the fact-check after 7 rounds"), { unfit: true });
}
