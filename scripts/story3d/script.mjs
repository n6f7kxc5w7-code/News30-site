// scripts/story3d/script.mjs
// Script generator for "Story behind the headline":
//   1. research    Gemini with Google Search grounding finds the facts; we
//                  fetch the pages it used and keep only reliable ones
//   2. write       a 100-120 word script, using only those pages
//   3. factCheck   a second Gemini call checks every line against the saved
//                  pages, and must quote the source. A quote we can't find
//                  in the page counts as unsupported. Unsupported lines are
//                  rewritten or removed, then checked again.
// No fallback to another model: without grounding there is no video.

import { geminiGenerate } from "../../api/_gemini.js";
import { SHOTS, TARGETS, LOOKS, LAST_LINE, WORDS, OBJECTS, LONG, SIZE, ORGANS, AGENTS, HIT_TARGETS, TOPICS, problems, isMedical, isReliable, isInjury, LOOK_AT, avoid, targetOf, stockOf } from "./library.mjs";

const log = (...a) => console.log("[story3d]", ...a);
// Prices in USD per million tokens and per 1,000 searches (the first 5,000
// searches a month are free). Flash doubles on 1 January 2027.
const PRICE = Date.now() < Date.UTC(2027, 0, 1) ? { in: 0.75, out: 3.75, search: 14 } : { in: 1.5, out: 7.5, search: 14 };
const spent = { calls: 0, in: 0, out: 0, searches: 0, models: new Set() };
export const geminiCost = () => ({ ...spent, models: [...spent.models], tokensUsd: (spent.in * PRICE.in + spent.out * PRICE.out) / 1e6, searchUsd: (spent.searches * PRICE.search) / 1000 });
// Never spend more than this on one video, searches included. Counted before
// every call, with the most that call can cost, so the cap can't be passed.
export const MAX_USD = 2;
const worst = (o) => ((JSON.stringify(o.contents).length + String(o.system || "").length) / 3 / 1e6) * PRICE.in + ((o.search ? 60000 : 0) / 1e6) * PRICE.in + (16384 / 1e6) * PRICE.out + (o.search ? (10 * PRICE.search) / 1000 : 0);
const usd = () => { const c = geminiCost(); return c.tokensUsd + c.searchUsd; };
// Always the full Flash model: Flash-Lite let false claims through the
// fact-check. When Flash is busy we wait; there is no hurry here.
const MODELS = [process.env.GEMINI_MODEL || "gemini-flash-latest"];
async function ask(o) {
  if (usd() + worst(o) > MAX_USD) throw new Error("stopped before passing the Gemini limit of $" + MAX_USD + " per video (spent $" + usd().toFixed(2) + ")");
  let r; for (let i = 0; ; i++) try { r = await geminiGenerate({ maxTokens: 16384, timeoutMs: 120000, totalMs: 240000, models: MODELS, ...o }); break; } catch (e) { if (i >= 4 || !/^(timeout|empty|network|429-(?!credits)|5\d\d)/.test(e.reason || "network")) throw e; log("gemini is busy (" + (e.reason || e.message) + "), waiting"); await new Promise((q) => setTimeout(q, 15000 * (i + 1))); }
  const u = r.usage || {};
  spent.calls++; spent.in += (u.promptTokenCount || 0) + (u.toolUsePromptTokenCount || 0); spent.out += (u.candidatesTokenCount || 0) + (u.thoughtsTokenCount || 0); spent.searches += ((r.grounding && r.grounding.webSearchQueries) || []).length; spent.models.add(r.version || r.model); return r;
}
const parse = (t) => { const m = t.replace(/^```(?:json)?|```$/gm, "").match(/\{[\s\S]*\}/); if (!m) throw new Error("the model returned no JSON"); return JSON.parse(m[0]); };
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
  const { text } = await ask({ json: true, system: `You pick stories for "Story behind the headline": 40-second 3D animations that explain ONE physical thing behind a news story. Each video uses one template:
- injury: a lone runner hurts the hamstring, quadriceps, groin, calf, achilles, acl, knee or ankle, without contact. The story must be about a named athlete with that injury.
- contact: two players collide; the runner is left with a concussion or an acl, knee or ankle ligament injury. The story must be about a named athlete with that injury.
- stock: a person watches one listed company's share price clearly rise or fall by 5% or more, with a reported reason.
- scale: a person stands next to ONE real thing the story is about, shown at its real size. Only these: ${list(OBJECTS)}. Between ${SIZE.min} and ${SIZE.max} meters. For science, space, engineering and record stories where the size is surprising.
- crowd: one big number becomes something you can see: that many people, dollars (from $1 million) or miles around a person. For stories where the number itself is the news and has a surprising side.
- body: what happens inside an ordinary person's body: ${list(ORGANS)}. For health, illness, medicine, sleep, food, sport science and other science stories.
RULES
- Never: tragedies, deaths, victims, disasters, crime, courts, war, weapons, elections, politics, governments' conflicts, migration, religion, celebrity gossip, or a real person's private illness. When in doubt, leave it out.
- The template must explain the story, not just decorate it. Would someone say "oh, THAT is how it works" or "I had no idea it was that big"?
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
  const { text } = await ask({ json: true, contents: [{ role: "user", text: `From these notes only: was the injury in this story caused by contact (a tackle, collision, blow, fall onto someone)? Reply as JSON: {"contact": "yes"|"no"|"unknown", "why": "short"}\nHEADLINE: ${c.story.headline}\nNOTES:\n${notes}` }] });
  const r = parse(text), hit = r.contact === "yes" || (c.target === "concussion" && r.contact !== "no"); log("caused by contact:", r.contact, "(" + r.why + ")");
  if (hit && !HIT_TARGETS.includes(c.target)) throw Object.assign(new Error("the injury came from contact, which we can't show for this body part: " + r.why), { unfit: true });
  if (!hit && c.target === "concussion") throw Object.assign(new Error("a concussion without a collision: " + r.why), { unfit: true });
  c.topic = hit ? "contact" : "injury";
}

/* ── sources ── */
const ENT = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " ", ndash: "-", mdash: "-", rsquo: "'", lsquo: "'", ldquo: '"', rdquo: '"' };
export const htmlToText = (h) => h.replace(/<(script|style|noscript|svg|nav|footer|header|form)\b[\s\S]*?<\/\1>/gi, " ").replace(/<\/(p|li|h\d|div|tr)>/gi, "\n").replace(/<[^>]+>/g, " ")
  .replace(/&(#x?[0-9a-f]+|\w+);/gi, (m, e) => (e[0] === "#" ? String.fromCodePoint(Math.min(0x10ffff, parseInt(e.slice(e[1] === "x" ? 2 : 1), e[1] === "x" ? 16 : 10) || 32)) : ENT[e] || " ")).replace(/[ \t]+/g, " ").replace(/\s*\n\s*/g, "\n").trim();

async function fetchPage(url) {
  try {
    const r = await fetch(url, { signal: AbortSignal.timeout(15000), redirect: "follow", headers: { "User-Agent": "Mozilla/5.0 (compatible; NewsFactCheck/1.0)", Accept: "text/html" } });
    if (!r.ok || !/html/.test(r.headers.get("content-type") || "")) return { url: r.url || url, text: "", status: r.status };
    const html = (await r.text()).slice(0, 3e6); const title = (html.match(/<title[^>]*>([\s\S]*?)<\/title>/i) || [])[1];
    return { url: r.url || url, title: title ? htmlToText(title).slice(0, 140) : "", text: htmlToText(html), status: r.status };
  } catch (e) { return { url, text: "", status: e.name }; }
}

/** The usable text of a page, up to `max` characters. Injuries: only the parts
 *  about the injury. Share prices: all of it, because the reason for a move is
 *  often in a paragraph that never mentions the shares. */
function relevant(text, target, max = 9000) {
  const re = !target ? /./ : new RegExp(TARGETS[target].find.source + "|heal|recover|weeks|months|return to|recur|re-?injur|pain|pop|surgery|sprint", "i");
  let out = ""; for (const p of text.split("\n")) if (p.length > 40 && re.test(p)) { if (out.length + p.length > max) break; out += p + "\n"; } return out;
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
1. what this part of the body does, and at which moment it is most at risk, step by step
2. what the injury feels like
3. typical recovery times for mild, partial and complete injuries
4. one surprising, well-documented fact (for example how often it comes back)
5. what is actually reported about this person's injury, and whether contact caused it
Answer as a short list of facts.`;
  const sources = []; const seen = new Set(), tried = new Set(); let notes = "";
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
      seen.add(key); sources.push({ id: "S" + (sources.length + 1), url: key, title: p.title, text: body });
    }
    log("research by", model + ":", chunks.length, "search results,", sources.length, "usable sources"); for (const s of sources) log("  ", s.id, s.url);
  }
  if (lacking()) throw Object.assign(new Error(lacking()), { unfit: true });
  return { notes, sources };
}

const pack = (sources) => sources.map((s) => `[${s.id}] ${s.title || ""} ${s.url}\n${s.text}`).join("\n\n");

const EXAMPLE = `Your leg is about to tear itself, and you won't feel it coming. You're sprinting full speed down the wing. Every stride, your leg swings forward like a whip. At the back of your thigh, three muscles, your hamstrings, have one job: catch that leg before your knee snaps straight. So they pull back while they're being stretched. It's like braking a car while it's being towed. Usually they win. But tired, cold, or one step too fast, the fibres start to give. Pop. Thousands of tiny strands tear at once. Players say it feels like being kicked, but nobody's there. A small tear? Back in a few weeks. A full tear can mean surgery and months out. And the cruel part: once it's happened, it's more likely to happen again. That's the story behind today's headline. The rest, in 30 seconds, on news30.live.`;

const shotsFor = (topic) => Object.entries(SHOTS).filter(([, v]) => v.use[topic]).map(([k, v]) => "- " + k + ": " + v.use[topic]).join("\n");
const INJURY_STYLE = (topic) => `You write 40-second scripts for "Story behind the headline", a 3D animation that shows what happens inside the body.
STYLE
- Line 1 is the hook: a strange or alarming claim that is TRUE, about YOUR body, under 16 words. It should make someone stop scrolling. Never "today we're talking about", no greeting, no question.
- Then drop the viewer into the action. Second person, present tense ("You're sprinting full speed..."). Follow the body moment by moment: one physical step per sentence, and each sentence is one shot.
- Short, punchy, spoken sentences, most of them 4 to 10 words, with contractions ("it's", "you're"). Use 13 to 16 lines, and at least two of them very short ("Then, pop."). Say what is seen and felt, in concrete words; no medical jargon without a plain meaning.
- Build tension: things look fine, then something starts to go wrong, then it gives. The injury line says it with a word like "tears", "snaps" or "pop".
- Write for a 12-year-old. If a source says it in textbook words, say what that looks or feels like instead: "your knee caves inward", not "valgus collapse". Vivid plain verbs are welcome as long as the meaning is what the source says.
- At least one everyday comparison (your own, not one from the example) that makes the mechanics click, and one surprising twist near the end, the fact people will repeat to a friend. Set the twist up ("And the cruel part:", "Here's the strange thing:") in your own words.
- The second-to-last line ties back to the headline and may name the person. The last line is exactly: "${LAST_LINE}"
- ${WORDS.min}-${WORDS.max} words in total, last line included. One sentence per line.
FACTS
- Every factual claim must be stated in the SOURCES. If they disagree, use the more cautious one. No numbers that are not in them, no "strongest", "main" or "most" unless a source says it.
- The person's name appears only in the headline line, with only what the source says about them. The "you" is never that person, and never say or imply how that person got hurt. No "just", "today" or "now" about the news unless it is dated today.
- No gore. Plain words. American spelling. No dashes, emoji or markdown: it is read aloud.
SHOTS: give each line the template that fits what it says:
${shotsFor(topic)}
A good order: ${topic === "contact" ? "sprint, clash, xray, injury, down, recovery, down, end. The other player is just \"another player\": never blame anyone, and never say or suggest this is how the person in the news got hurt: the headline line says \"the same kind of injury\" or \"a concussion like this\", not \"that hit\"" : "sprint, slow, xray, injury, pullup, recovery, hold, end"}.
STYLE EXAMPLE (for rhythm only; do not reuse its facts, phrases or comparisons):
"${EXAMPLE}"`;

const STOCK_STYLE = `You write 40-second scripts for "Story behind the headline", a 3D animation. This one follows a person in an office on the day a share price moves.
STYLE
- Line 1 is a hook: a strange or alarming claim that is TRUE. Never "today we're talking about", no greeting, no question.
- Second person, present tense ("You look up at the screen..."). One step per sentence. Short, spoken sentences. "You" is an ordinary person watching, never a real person or an insider.
- At least one everyday comparison and one surprising twist near the end.
- The second-to-last line ties back to the headline and names the company. The last line is exactly: "${LAST_LINE}"
- ${WORDS.min}-${WORDS.max} words in total, last line included. One sentence per line, 9 to 18 lines.
FACTS
- Every factual claim must be stated in the SOURCES. If they disagree, use the more cautious one. No numbers that are not in them. Say when it happened if it was not today.
- Only give a reason for the move that the sources report. No predictions of your own and no advice to buy, sell or hold.
- Plain words. American spelling. No dashes, emoji or markdown: it is read aloud.
SHOTS: give each line the template that fits what it says:
${shotsFor("stock")}
A good order when the price fell: walk, screen, shock, screen, figures, slump, end. When it rose: walk, screen, cheer, screen, figures, screen, end.`;
const STOCK_SHAPE = `Reply as JSON:
{"title": "YouTube title, under 70 characters, a hook", "lines": [{"text": "...", "shot": "walk", "headline": false}],
 "figures": [{"name": "One-day move", "value": "-12%"}], "headline_card": "the headline in under 70 characters, company named"}
figures: 2 or 3 numbers, all from the sources and all said in the lines that use the figures shot. headline: true only on the second-to-last line.`;

const SHAPE = `Reply as JSON. First write 5 different hooks, then use the most alarming one that is fully true as line 1:
{"hooks": ["...", "...", "...", "...", "..."], "title": "YouTube title, under 70 characters, a hook, no person's name", "lines": [{"text": "...", "shot": "sprint", "headline": false}],
 "recovery": [{"name": "Mild strain", "time": "up to 3 weeks", "weeks": 3}], "headline_card": "the headline in under 70 characters, person's name included"}
recovery: 2 or 3 rows from mild to severe, all from the sources. name: at most 16 characters. time: at most 18 characters, like "4 to 6 months". weeks: the upper end as a plain number, only used to draw the bar. If the sources give no healing times, leave recovery empty and do not use the recovery shot. headline: true only on the second-to-last line.`;

// The three newer topics share the voice; what they show differs.
const ABOUT = {
  scale: (c) => ({ what: `This one puts the viewer next to ${OBJECTS[c.object]}, at its real size`, order: "meet, meet, rise, compare, shock, around, around, figures, around, stand, end",
    extra: `- "You" is an ordinary person standing next to it. Start at your feet, then let it grow: "You tip your head back. You still can't see the top."
- Say its size once, in feet, and make it felt with things everyone knows (buses, houses, people standing on each other's shoulders). A comparison with a number must follow from the sources or be simple arithmetic from the size.`,
    shape: `"object": {"kind": "${c.object}", "name": "its short name, under 25 characters", "meters": 121, "say": "397 feet"}, "figures": [{"name": "Weight", "value": "5,000 tons"}],`,
    rules: `object: the thing the video shows. meters: its ${LONG.includes(c.object) ? "length" : "height"}, as a number. say: the same size in feet, as written on screen.` }),
  crowd: () => ({ what: "This one takes the big number in the story and makes it visible: that many people, dollars or miles appear around the viewer", order: "stand, stand, many, many, above, shock, among, among, figures, stand, stand, end",
    extra: `- "You" is an ordinary person. Start with just you and one of it, then let the number grow around you.
- Make the number felt with things everyone knows: how long it takes to count, how many stadiums, what one person's share is. A comparison with a number must follow from the sources or be simple arithmetic from the number.
- Never mention the shapes on screen ("each block is..."): the label explains them.`,
    shape: `"amount": {"unit": "people"|"money"|"distance", "value": 10800000000, "say": "$10.8 billion"}, "figures": [{"name": "Per person", "value": "$32"}],`,
    rules: `amount: the ONE number the video shows. value: the full number (dollars, people or miles). say: the same number, short, as written on screen: "$10.8 billion", "45,000 people" or "26,000 miles".` }),
  body: (c) => ({ what: `This one shows what happens inside an ordinary body. The part that lights up is: ${ORGANS[c.organ]}`, order: `stand, scan, organ, organ, ${["virus", "bacteria", "fat", "sugar", "medicine"].includes(c.agent) ? "flow, " : ""}trouble, trouble, slump, organ, stand, end`,
    extra: `- "You" is an ordinary person. Follow the body moment by moment, one step per sentence: "You take a breath. The air races down..."
- Only the organ named above lights up; say what IT does. ${c.agent === "cells" ? "" : "In the flow shot, " + AGENTS[c.agent] + " drifts among the blood cells."}
- No medical advice, no scare tactics, no promises of a cure. Say how sure the finding is when it is early ("in a small study", "in mice"). Never about a named person's illness.`,
    shape: `"figures": [{"name": "Beats a day", "value": "100,000"}],`, rules: "" }),
};
const NEW_STYLE = (c) => { const a = ABOUT[c.topic](c); return `You write 40-second scripts for "Story behind the headline", a 3D animation. ${a.what}.
STYLE
- Line 1 is the hook: a strange or alarming claim that is TRUE, under 16 words. It should make someone stop scrolling. Never "today we're talking about", no greeting, no question.
- Then drop the viewer into the scene. Second person, present tense. One step per sentence, and each sentence is one shot.
${a.extra}
- Short, punchy, spoken sentences, most of them 4 to 10 words, with contractions ("it's", "you're"). Use 13 to 16 lines, and at least two of them very short.
- Write for a 12-year-old: concrete words, things you can see and feel, no jargon.
- At least one everyday comparison with "like" that makes it click (your own, not one from the example), and one surprising twist near the end, the fact people will repeat to a friend, set up in your own words.
- The second-to-last line ties back to the headline. The last line is exactly: "${LAST_LINE}"
- ${WORDS.min}-${WORDS.max} words in total, last line included. One sentence per line.
FACTS
- Every factual claim must be stated in the SOURCES. If they disagree, use the more cautious one. No numbers that are not in them, except simple arithmetic the viewer could do. No "biggest", "first" or "most" unless a source says it.
- Names of people or companies only in the headline line, with only what the source says about them. No "just", "today" or "now" about the news unless it is dated today. No politics, no blame, no opinion.
- Plain words. American spelling. No dashes, emoji or markdown: it is read aloud.
SHOTS: give each line the template that fits what it says:
${shotsFor(c.topic)}
A good order: ${a.order}.
STYLE EXAMPLE, about something else (for rhythm only; do not reuse its facts, phrases or comparisons):
"${EXAMPLE}"`; };
const NEW_SHAPE = (c) => { const a = ABOUT[c.topic](c); return `Reply as JSON. First write 5 different hooks, then use the most surprising one that is fully true as line 1:
{"hooks": ["...", "...", "...", "...", "..."], "title": "YouTube title, under 70 characters, a hook", "lines": [{"text": "...", "shot": "stand", "headline": false}],
 ${a.shape} "headline_card": "the headline in under 70 characters"}
${a.rules}
figures: 2 or 3 numbers, all from the sources and all said in the lines that use the figures shot; if you have none, leave it empty and do not use the figures shot. name: under 26 characters, value: under 12. headline: true only on the second-to-last line.`; };
const styleOf = (c) => (isInjury(c.topic) ? INJURY_STYLE(c.topic) : c.topic === "stock" ? STOCK_STYLE : NEW_STYLE(c));
const shapeOf = (c) => (isInjury(c.topic) ? SHAPE : c.topic === "stock" ? STOCK_SHAPE : NEW_SHAPE(c));

async function write(c, sources, notes, previous, feedback) {
  const { story, target, trend, topic } = c;
  const { text, version: model } = await ask({ json: true, system: styleOf(c), contents: [{ role: "user", text: `${target ? "INJURY: " + (TARGETS[target].name || TARGETS[target].label) : topic === "stock" ? "THE PRICE " + (trend < 0 ? "FELL" : "ROSE") : "TEMPLATE: " + topic}\nHEADLINE: ${story.headline} (${story.source}, ${String(story.article_published || story.created_at || "").slice(0, 10)}; today is ${new Date().toISOString().slice(0, 10)})\n\nSOURCES\n${pack(sources)}\n\nRESEARCH NOTES (only usable where the sources say the same)\n${notes}\n\n${previous ? "YOUR LAST VERSION\n" + JSON.stringify(previous) + "\n\nFIX THIS\n- " + feedback.join("\n- ") + "\n\n" : ""}${shapeOf(c)}` }] });
  const s = parse(text); s.lines = (s.lines || []).map((l) => ({ text: String(l.text || "").trim(), shot: l.shot, headline: !!l.headline })); s.recovery = ((target && s.recovery) || []).map((r) => ({ ...r, weeks: Number(r.weeks) || Math.max(0, ...(String(r.weeks).match(/[\d.]+/g) || []).map(Number)) })); s.figures = (!target && s.figures) || []; if (s.object) s.object.meters = Number(s.object.meters); if (s.amount) s.amount.value = Number(String(s.amount.value).replace(/[^\d.]/g, "")); s.model = model; return s;
}

/** Second pass. → [{ i, line, verdict, source, quote, fix, why }] */
export async function factCheck(script, sources) {
  const items = [...script.lines.slice(0, -1).map((l) => l.text), ...script.recovery.map((r) => "Recovery card: " + r.name + ": " + r.time), ...(script.figures || []).map((r) => "Figures card: " + r.name + ": " + r.value), ...(script.object ? ["Label on screen: " + script.object.name + ", " + script.object.say] : []), ...(script.amount ? ["Label on screen: " + script.amount.say] : []), "Headline card: " + script.headline_card, "Title: " + script.title];
  const { text, version: model } = await ask({ json: true, system: `You are a strict fact-checker for a news channel. Judge each numbered item ONLY against the SOURCES, not your own knowledge.
verdict:
- "supported": the sources state it, in these or other words. Copy a quote of 6 to 30 consecutive words, exactly as written, that proves it.
- "no_claim": it makes no checkable claim (setting the scene like "You're sprinting", or a comparison or figure of speech, such as "It's like...", "acts like a seatbelt").
- "unsupported": a fact the sources do not state, or state differently. Give "fix": a rewrite that the sources DO support, or "" to remove it.
HOW STRICT
- This is spoken storytelling for a general audience. Judge the MEANING, not the wording. Plain or vivid words for the same event are fine: a rupture "snaps", "tears", "gives way" or "rips"; a knee that collapses "caves in" or "buckles"; the body part may be called by an everyday name. Do not fail a line for tone, for leaving out detail, or because the exact phrase is not in a source.
- Be strict about substance: numbers, times, how often or how likely something is, causes, which body part does what, superlatives ("most", "main", "only"), what a patient feels, and everything about a named person must match a source. A claim that is broader, more certain or more severe than the source is unsupported.
- The group must match: a source about children, one team, mice or one study does not support "most people" or "you". Fix it by naming the group, or with a source about people in general.
- Ranges keep both ends: "several weeks to months" is not "several months", and "4 to 8 weeks" is not "8 weeks". This goes for the cards too.
- Every claim in the sentence must be covered. If the quote proves only half of it, the item is unsupported: fix it by dropping the other half.
- Simple arithmetic from a number in the sources (doubling, dividing by a well-known size or population, unit conversion, rounding) is "supported" if it is correct: quote the number it starts from and show the sum in "why". Check the sum yourself.
- "You" is an ordinary viewer in a made-up scene. "You look up" or "They appear around you" is "no_claim".
- A one-word sound like "Pop." or "Snap." is "no_claim" if a source says the injury can pop, snap or tear.
- The title and the hook may be dramatic but must be true. A title needs no quote of its own words, only a source for what it claims.
- A fix keeps the script's voice: short, spoken, second person, under 14 words, no medical jargon, no copied textbook sentences.
Reply as JSON: {"checks": [{"n": 1, "verdict": "...", "source": "S2", "quote": "...", "fix": "", "why": "short"}]}`, contents: [{ role: "user", text: `SOURCES\n${pack(sources)}\n\nITEMS\n${items.map((t, i) => i + 1 + ". " + t).join("\n")}` }] });
  const got = parse(text).checks || []; const pages = Object.fromEntries(sources.map((s) => [s.id, norm(s.text)]));
  log("fact-check by", model);
  return items.map((line, i) => {
    const c = got.find((x) => Number(x.n) === i + 1) || { verdict: "unsupported", why: "not checked by the model", fix: "" };
    let verdict = ["supported", "no_claim"].includes(c.verdict) ? c.verdict : "unsupported", why = c.why || "";
    if (/^\W*(then,? )?(pop|snap)\W*$/i.test(line) && sources.some((s) => /\b(pop|popping|snap|snapping)\b/i.test(s.text))) { verdict = "no_claim"; why = ""; }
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
  const { trend } = c, { notes, sources } = await research(c); if (c.target) await settleContact(c, notes); const topic = c.topic; let script = null, feedback = []; const history = [], refused = new Map();
  // What the checker refused once stays refused, even if a later check lets it through.
  const check = async (s, round, label) => {
    const checks = await factCheck(s, sources); for (const k of checks) { const was = refused.get(norm(k.line)); if (was && k.verdict !== "unsupported") Object.assign(k, { verdict: "unsupported", why: was.why + " (refused in an earlier round)", fix: was.fix }); else if (k.verdict === "unsupported" && !/^the quote is not in/.test(k.why)) refused.set(norm(k.line), k); }
    history.push({ round, checks }); logChecks(checks, label); return checks;
  };
  for (let round = 1; round <= 5; round++) {
    script = await write(c, sources, notes, script, feedback); let bad = problems(script, topic, trend, EXAMPLE);
    if (bad.length) { log("round " + round + ": rules not met:", bad.join(" ")); feedback = bad; continue; }
    let checks = await check(script, round, "round " + round);
    let fails = checks.filter((c) => c.verdict === "unsupported"); if (!fails.length) return { script, checks, sources, history, changes: logChanges(history) };
    // Let the checker's own rewrites and removals stand if the result
    // still meets the rules and passes a fresh check.
    const n = script.lines.length - 1; const fixed = { ...script, lines: script.lines.map((l, i) => { const f = fails.find((c) => c.i === i); return f ? { ...l, text: f.fix } : l; }).filter((l) => l.text) };
    if (fails.length <= 2 && fails.every((c) => c.i > 0 && c.i < n) && !problems(fixed, topic, trend, EXAMPLE).length) {
      checks = await check(fixed, round + "b", "round " + round + " after fixes");
      if (checks.every((c) => c.verdict !== "unsupported")) return { script: fixed, checks, sources, history, changes: logChanges(history) };
      script = fixed; fails = checks.filter((k) => k.verdict === "unsupported"); // go on from the better version
    }
    feedback = fails.map((c) => `"${c.line}" is not supported by the sources (${c.why}). ${c.fix ? "This would be supported, but say it in your own punchy way: " + c.fix : "Remove or replace it with something the sources say."}`); feedback.push("Keep every other line that already worked, and keep the energy.");
  }
  throw Object.assign(new Error("no script passed the fact-check after 5 rounds"), { unfit: true });
}
