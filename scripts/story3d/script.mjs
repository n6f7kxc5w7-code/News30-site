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
import { SHOTS, TARGETS, LOOKS, LAST_LINE, WORDS, problems, isMedical, isReliable } from "./library.mjs";

const log = (...a) => console.log("[story3d]", ...a);
// Prices in USD per million tokens and per 1,000 searches (the first 5,000
// searches a month are free). Flash doubles on 1 January 2027.
const PRICE = Date.now() < Date.UTC(2027, 0, 1) ? { in: 0.75, out: 3.75, search: 14 } : { in: 1.5, out: 7.5, search: 14 };
const spent = { calls: 0, in: 0, out: 0, searches: 0, models: new Set() };
export const geminiCost = () => ({ ...spent, models: [...spent.models], tokensUsd: (spent.in * PRICE.in + spent.out * PRICE.out) / 1e6, searchUsd: (spent.searches * PRICE.search) / 1000 });
// Always the full Flash model: Flash-Lite let false claims through the
// fact-check. When Flash is busy we wait; there is no hurry here.
const MODELS = [process.env.GEMINI_MODEL || "gemini-flash-latest"];
async function ask(o) {
  let r; for (let i = 0; ; i++) try { r = await geminiGenerate({ maxTokens: 16384, timeoutMs: 120000, totalMs: 240000, models: MODELS, ...o }); break; } catch (e) { if (i >= 4 || !/^(timeout|empty|network|429-(?!credits)|5\d\d)/.test(e.reason || "network")) throw e; log("gemini is busy (" + (e.reason || e.message) + "), waiting"); await new Promise((q) => setTimeout(q, 15000 * (i + 1))); }
  const u = r.usage || {};
  spent.calls++; spent.in += (u.promptTokenCount || 0) + (u.toolUsePromptTokenCount || 0); spent.out += (u.candidatesTokenCount || 0) + (u.thoughtsTokenCount || 0); spent.searches += ((r.grounding && r.grounding.webSearchQueries) || []).length; spent.models.add(r.version || r.model); return r;
}
const parse = (t) => { const m = t.replace(/^```(?:json)?|```$/gm, "").match(/\{[\s\S]*\}/); if (!m) throw new Error("the model returned no JSON"); return JSON.parse(m[0]); };
const norm = (s) => String(s).toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, " ").trim();

/* ── can this story be told with our shots? ── */
export async function classify(story, { target, trend }) {
  if (!target) {
    const { text } = await ask({ json: true, contents: [{ role: "user", text: `Our 3D figure can show a person in an office watching a share price ${trend < 0 ? "fall" : "rise"}. Decide if this news story fits.
fit = true ONLY if the story is mainly about ONE named listed company or market index whose price clearly ${trend < 0 ? "fell" : "rose"}, and it reports a reason. Not a fit: stories where people died or were hurt, crypto scams, or several unrelated companies.
Reply as JSON: {"fit": true|false, "reason": "short", "name": "company or index"}
HEADLINE: ${story.headline}
SUMMARY: ${story.description || ""}
SCRIPT: ${story.script || ""}` }] });
    return parse(text);
  }
  const { text } = await ask({ json: true, contents: [{ role: "user", text: `Our 3D figure can only show a lone runner who injures the ${TARGETS[target].label.toLowerCase()} while sprinting, landing or changing direction. Decide if this news story fits.
fit = true ONLY if a real person has, or is returning from, an injury to that exact body part, and the story does not say it came from contact, a blow or a fall.
fit = false for tragedies with victims, crime, war and politics, whatever the injury.
Reply as JSON: {"fit": true|false, "reason": "short", "person": "full name", "role": "e.g. Michigan quarterback", "side": "left"|"right"|"unknown", "sport": ${LOOKS.filter((l) => l !== "office").map((l) => JSON.stringify(l)).join("|")}}
sport: "football" means American football, "soccer" means association football; "athletics" for every other sport.
HEADLINE: ${story.headline}
SUMMARY: ${story.description || ""}
SCRIPT: ${story.script || ""}` }] });
  return parse(text);
}

/** After the research: skip it if the injury came from contact. */
async function assertNoContact(story, notes) {
  const { text } = await ask({ json: true, contents: [{ role: "user", text: `From these notes only: was the injury in this story caused by contact (a tackle, collision, blow, awkward fall onto someone)? Reply as JSON: {"contact": "yes"|"no"|"unknown", "why": "short"}\nHEADLINE: ${story.headline}\nNOTES:\n${notes}` }] });
  const r = parse(text); log("caused by contact:", r.contact, "(" + r.why + ")");
  if (r.contact !== "no" && r.contact !== "unknown") throw Object.assign(new Error("the injury came from contact, which our shots can't show: " + r.why), { unfit: true });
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

export async function research(story, target) {
  const { text, grounding, version: model } = await ask({ search: true, requireSearch: true, contents: [{ role: "user", text: !target ? STOCK_RESEARCH(story) : `Use Google Search. Research the ${TARGETS[target].label.toLowerCase()} injury behind this news story, for a short explainer video.
HEADLINE: ${story.headline}
SUMMARY: ${story.description || ""}
Find, from medical sources (NIH/PubMed, AAOS OrthoInfo, Cleveland Clinic, Mayo Clinic, NHS, Johns Hopkins) and major news outlets only:
1. what this tissue does while running, and at which moment it is most at risk, step by step
2. what the injury feels like
3. typical recovery times for mild, partial and complete injuries
4. one surprising, well-documented fact (for example how often it comes back)
5. what is actually reported about this person's injury, and whether contact caused it
Answer as a short list of facts.` }] });
  const chunks = ((grounding && grounding.groundingChunks) || []).map((c) => c.web && c.web.uri).filter(Boolean);
  if (!chunks.length) throw new Error("Gemini answered without Google Search sources");
  const urls = [...new Set([story.article_url, ...(target ? TARGETS[target].curated : []), ...chunks].filter(Boolean))].slice(0, 24);
  const pages = await Promise.all(urls.map(fetchPage)); const sources = []; const seen = new Set();
  // Our own stored summary of the outlet's report always counts as a source.
  sources.push({ id: "S1", url: story.article_url, title: story.source + ": " + story.headline, text: [story.headline, story.description].filter(Boolean).join("\n") });
  for (const p of pages) {
    const key = p.url.split(/[?#]/)[0]; const ok = isReliable(p.url, story); const body = ok ? relevant(p.text, target) : "";
    if (!ok || body.length < 200 || seen.has(key)) { if (!seen.has(key)) log("source skipped:", key.slice(0, 110), ok ? "(no usable text, " + p.status + ")" : "(not on the reliable list)"); seen.add(key); continue; }
    seen.add(key); sources.push({ id: "S" + (sources.length + 1), url: key, title: p.title, text: body });
  }
  log("research by", model + ":", chunks.length, "search results,", sources.length, "usable sources"); for (const s of sources) log("  ", s.id, s.url);
  if (!target && sources.length < 3) throw Object.assign(new Error("fewer than 2 reliable outlets could be read"), { unfit: true });
  if (target && sources.filter((s) => isMedical(s.url)).length < 2) throw Object.assign(new Error("fewer than 2 reliable medical sources could be read"), { unfit: true });
  return { notes: text, sources };
}

const pack = (sources) => sources.map((s) => `[${s.id}] ${s.title || ""} ${s.url}\n${s.text}`).join("\n\n");

const EXAMPLE = `Your leg is about to tear itself, and you won't feel it coming. You're sprinting full speed down the wing. Every stride, your leg swings forward like a whip. At the back of your thigh, three muscles, your hamstrings, have one job: catch that leg before your knee snaps straight. So they pull back while they're being stretched. It's like braking a car while it's being towed. Usually they win. But tired, cold, or one step too fast, the fibres start to give. Pop. Thousands of tiny strands tear at once. Players say it feels like being kicked, but nobody's there. A small tear? Back in a few weeks. A full tear can mean surgery and months out. And the cruel part: once it's happened, it's more likely to happen again. That's the story behind today's headline. The rest, in 30 seconds, on news30.live.`;

const STYLE = `You write 40-second scripts for "Story behind the headline", a 3D animation that shows what happens inside the body.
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
${Object.entries(SHOTS).filter(([, v]) => (v.topic || "injury") === "injury").map(([k, v]) => "- " + k + ": " + v.use).join("\n")}
A good order: sprint, slow, xray, injury, pullup, recovery, hold, end.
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
${Object.entries(SHOTS).filter(([, v]) => (v.topic || "stock") === "stock").map(([k, v]) => "- " + k + ": " + v.use).join("\n")}
A good order when the price fell: walk, screen, shock, screen, figures, slump, end. When it rose: walk, screen, cheer, screen, figures, screen, end.`;
const STOCK_SHAPE = `Reply as JSON:
{"title": "YouTube title, under 70 characters, a hook", "lines": [{"text": "...", "shot": "walk", "headline": false}],
 "figures": [{"name": "One-day move", "value": "-12%"}], "headline_card": "the headline in under 70 characters, company named"}
figures: 2 or 3 numbers, all from the sources and all said in the lines that use the figures shot. headline: true only on the second-to-last line.`;

const SHAPE = `Reply as JSON. First write 5 different hooks, then use the most alarming one that is fully true as line 1:
{"hooks": ["...", "...", "...", "...", "..."], "title": "YouTube title, under 70 characters, a hook, no person's name", "lines": [{"text": "...", "shot": "sprint", "headline": false}],
 "recovery": [{"name": "Mild strain", "time": "up to 3 weeks", "weeks": 3}], "headline_card": "the headline in under 70 characters, person's name included"}
recovery: 2 or 3 rows from mild to severe, all from the sources. name: at most 16 characters. time: at most 18 characters, like "4 to 6 months". weeks: the upper end as a plain number, only used to draw the bar. If the sources give no healing times, leave recovery empty and do not use the recovery shot. headline: true only on the second-to-last line.`;

async function write(story, target, trend, sources, notes, previous, feedback) {
  const { text, version: model } = await ask({ json: true, system: target ? STYLE : STOCK_STYLE, contents: [{ role: "user", text: `${target ? "INJURY: " + TARGETS[target].label : "THE PRICE " + (trend < 0 ? "FELL" : "ROSE")}\nHEADLINE: ${story.headline} (${story.source}, ${String(story.article_published || story.created_at || "").slice(0, 10)}; today is ${new Date().toISOString().slice(0, 10)})\n\nSOURCES\n${pack(sources)}\n\nRESEARCH NOTES (only usable where the sources say the same)\n${notes}\n\n${previous ? "YOUR LAST VERSION\n" + JSON.stringify(previous) + "\n\nFIX THIS\n- " + feedback.join("\n- ") + "\n\n" : ""}${target ? SHAPE : STOCK_SHAPE}` }] });
  const s = parse(text); s.lines = (s.lines || []).map((l) => ({ text: String(l.text || "").trim(), shot: l.shot, headline: !!l.headline })); s.recovery = ((target && s.recovery) || []).map((r) => ({ ...r, weeks: Number(r.weeks) || Math.max(0, ...(String(r.weeks).match(/[\d.]+/g) || []).map(Number)) })); s.figures = (!target && s.figures) || []; s.model = model; return s;
}

/** Second pass. → [{ i, line, verdict, source, quote, fix, why }] */
export async function factCheck(script, sources) {
  const items = [...script.lines.slice(0, -1).map((l) => l.text), ...script.recovery.map((r) => "Recovery card: " + r.name + ": " + r.time), ...(script.figures || []).map((r) => "Figures card: " + r.name + ": " + r.value), "Headline card: " + script.headline_card, "Title: " + script.title];
  const { text, version: model } = await ask({ json: true, system: `You are a strict fact-checker for a news channel. Judge each numbered item ONLY against the SOURCES, not your own knowledge.
verdict:
- "supported": the sources state it, in these or other words. Copy a quote of 6 to 30 consecutive words, exactly as written, that proves it.
- "no_claim": it makes no checkable claim (setting the scene like "You're sprinting", or a comparison or figure of speech, such as "It's like...", "acts like a seatbelt").
- "unsupported": a fact the sources do not state, or state differently. Give "fix": a rewrite that the sources DO support, or "" to remove it.
HOW STRICT
- This is spoken storytelling for a general audience. Judge the MEANING, not the wording. Plain or vivid words for the same event are fine: a rupture "snaps", "tears", "gives way" or "rips"; a knee that collapses "caves in" or "buckles"; the body part may be called by an everyday name. Do not fail a line for tone, for leaving out detail, or because the exact phrase is not in a source.
- Be strict about substance: numbers, times, how often or how likely something is, causes, which body part does what, superlatives ("most", "main", "only"), what a patient feels, and everything about a named person must match a source. A claim that is broader, more certain or more severe than the source is unsupported.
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
export async function makeScript(story, { target = null, trend = null }) {
  const topic = target ? "injury" : "stock"; const { notes, sources } = await research(story, target); if (target) await assertNoContact(story, notes); let script = null, feedback = []; const history = [];
  for (let round = 1; round <= 5; round++) {
    script = await write(story, target, trend, sources, notes, script, feedback); let bad = problems(script, topic, trend, EXAMPLE);
    if (bad.length) { log("round " + round + ": rules not met:", bad.join(" ")); feedback = bad; continue; }
    let checks = await factCheck(script, sources); history.push({ round, checks }); logChecks(checks, "round " + round);
    const fails = checks.filter((c) => c.verdict === "unsupported"); if (!fails.length) return { script, checks, sources, history, changes: logChanges(history) };
    // Let the checker's own rewrites and removals stand if the result
    // still meets the rules and passes a fresh check.
    const n = script.lines.length - 1; const fixed = { ...script, lines: script.lines.map((l, i) => { const f = fails.find((c) => c.i === i); return f ? { ...l, text: f.fix } : l; }).filter((l) => l.text) };
    if (fails.length <= 2 && fails.every((c) => c.i > 0 && c.i < n) && !problems(fixed, topic, trend, EXAMPLE).length) {
      checks = await factCheck(fixed, sources); history.push({ round: round + "b", checks }); logChecks(checks, "round " + round + " after fixes");
      if (checks.every((c) => c.verdict !== "unsupported")) return { script: fixed, checks, sources, history, changes: logChanges(history) };
    }
    feedback = fails.map((c) => `"${c.line}" is not supported by the sources (${c.why}). ${c.fix ? "This would be supported, but say it in your own punchy way: " + c.fix : "Remove or replace it with something the sources say."}`); feedback.push("Keep every other line that already worked, and keep the energy.");
  }
  throw Object.assign(new Error("no script passed the fact-check after 5 rounds"), { unfit: true });
}
