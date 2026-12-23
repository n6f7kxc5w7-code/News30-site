// scripts/story3d/library.mjs
// "Story behind the headline": what the format can show, and the rules a
// script and a story must meet. The Blender side of every shot is in
// scene.py; the movement in motion.py; the anatomy in anatomy.py.

export const FPS = 30;
export const LAST_LINE = "The rest, in 30 seconds, on news30.live.";
export const WORDS = { min: 100, max: 120 };

// Shot templates. Every script line becomes exactly one of these.
export const SHOTS = {
  sprint: { d3: true, variants: 5, use: "The runner at full speed. Setting the scene, the start." },
  slow: { d3: true, variants: 3, use: "Slow motion of the stride just before the injury. One movement at a time." },
  xray: { d3: true, variants: 4, use: "X-ray view of the leg with the important part highlighted. Anatomy, what the tissue does, comparisons." },
  injury: { d3: true, variants: 1, use: "The moment the tissue gives way, in x-ray. At most ONE line." },
  pullup: { d3: true, variants: 2, use: "The runner stumbles to a stop, hand on the leg. What it feels like. At most ONE line, right after injury." },
  hold: { d3: true, variants: 2, use: "The runner bent over, still. The aftermath, the twist, and the line about the headline." },
  recovery: { d3: false, variants: 1, use: "Recovery-time card. ONLY for lines that state healing times." },
  end: { d3: false, variants: 1, use: "End card. ONLY the fixed last line." },
};

// Injuries the 3D figure can show. `find` matches headlines and summaries.
export const TARGETS = {
  hamstring: { label: "Hamstring", find: /\bhamstrings?\b/i, curated: ["https://orthoinfo.aaos.org/en/diseases--conditions/hamstring-muscle-injuries/", "https://www.ncbi.nlm.nih.gov/books/NBK558936/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC2867336/"] },
  quadriceps: { label: "Quad", find: /\b(quad|quads|quadriceps)\b/i, curated: ["https://orthoinfo.aaos.org/en/diseases--conditions/muscle-strains-in-the-thigh/"] },
  groin: { label: "Groin", find: /\b(groin|adductor)\b/i, curated: ["https://orthoinfo.aaos.org/en/diseases--conditions/muscle-strains-in-the-thigh/"] },
  calf: { label: "Calf", find: /\b(calf|calves|soleus)\b/i, curated: [] },
  achilles: { label: "Achilles tendon", find: /\bachilles\b/i, curated: [] },
  knee: { label: "Knee ligaments", find: /\b(acl|mcl|lcl|cruciate|knee ligament)\b/i, curated: ["https://orthoinfo.aaos.org/en/diseases--conditions/anterior-cruciate-ligament-acl-injuries/"] },
  ankle: { label: "Ankle ligaments", find: /\bankle\b/i, curated: ["https://orthoinfo.aaos.org/en/diseases--conditions/sprained-ankle/", "https://my.clevelandclinic.org/health/diseases/22249-high-ankle-sprains", "https://www.ncbi.nlm.nih.gov/books/NBK459212/"] },
};
const INJURY = /\b(injur\w*|strain\w*|tears?|tore|torn|sprain\w*|ruptur\w*|pulled|surgery|sidelined|questionable|doubtful|ruled out|injured reserve)\b/i;
// We have no collision template, so injuries from contact don't fit:
// showing a lone runner would misrepresent them.
const CONTACT = /\b(bruis\w*|contusion|collision|collided|tackle[ds]?|clattered|hit by|fractur\w*|broken|laceration|stepped on)\b/i;

/** First filter, on our own stored text. → injury type or null */
export function targetOf(story) {
  const text = [story.headline, story.description, story.script].filter(Boolean).join(" ");
  if (!INJURY.test(text) || CONTACT.test(text)) return null;
  // The headline or summary must name the body part, not just the script.
  const main = [story.headline, story.description].filter(Boolean).join(" ");
  const hits = Object.keys(TARGETS).filter((t) => TARGETS[t].find.test(main));
  return hits.length === 1 ? hits[0] : null;
}

// Medical facts may only come from these (or their subdomains) …
const MEDICAL = ["nih.gov", "aaos.org", "clevelandclinic.org", "mayoclinic.org", "nhs.uk", "hopkinsmedicine.org", "medlineplus.gov", "bmj.com", "hss.edu", "sma.org.au", "aspetar.com", "massgeneral.org", "msdmanuals.com", "merckmanuals.com", "physio-pedia.com"];
// … and facts about the news itself from these or the story's own outlet.
const NEWS = ["espn.com", "apnews.com", "reuters.com", "bbc.com", "bbc.co.uk", "cnn.com", "nytimes.com", "theguardian.com", "cbssports.com", "nbcsports.com", "skysports.com", "nfl.com", "nba.com", "mlb.com", "nhl.com", "premierleague.com", "uefa.com", "fifa.com"];
const hostOf = (u) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return ""; } };
const within = (h, list) => list.some((d) => h === d || h.endsWith("." + d));
export const isMedical = (url) => within(hostOf(url), MEDICAL);
export const isReliable = (url, story) => isMedical(url) || within(hostOf(url), NEWS) || (!!hostOf(story.article_url) && hostOf(url) === hostOf(story.article_url));

export const wordCount = (lines) => lines.map((l) => l.text).join(" ").split(/\s+/).filter((w) => /\w/.test(w)).length;

/** Every rule that can be checked without a model. → list of problems */
export function problems(script) {
  const out = []; const L = script.lines || [];
  if (L.length < 9 || L.length > 18) out.push("Use 9 to 18 lines, one sentence each (got " + L.length + ").");
  if (!L.length) return out;
  const n = wordCount(L); if (n < WORDS.min || n > WORDS.max) out.push("The whole script must be " + WORDS.min + "-" + WORDS.max + " words including the last line (got " + n + ").");
  if (L[L.length - 1].text !== LAST_LINE) out.push('The last line must be exactly: "' + LAST_LINE + '"');
  if (/\btoday\b|\btalking about\b|^(in this|welcome|did you know|hello|hi)\b/i.test(L[0].text)) out.push("Line 1 must be a hook: a strange or alarming claim, no intro.");
  if (!L.slice(0, -2).some((l) => /\byou('re|r)?\b/i.test(l.text))) out.push("Write in the second person, present tense (\"You're sprinting...\").");
  if (!L.some((l) => /\b(like|as if)\b/i.test(l.text))) out.push("Add one everyday comparison (\"It's like...\").");
  for (const [i, l] of L.entries()) {
    if (!SHOTS[l.shot]) out.push("Line " + (i + 1) + ': unknown shot "' + l.shot + '".');
    if ((l.text.match(/[.?!](\s|$)/g) || []).length > 2 && i < L.length - 1) out.push("Line " + (i + 1) + " has several sentences; split it.");
    if (/[\u2014\u2013*#<>]/.test(l.text)) out.push("Line " + (i + 1) + ": no dashes, markdown or symbols; it is read aloud.");
  }
  if (!L.some((l) => l.shot === "injury")) out.push("One line must use the injury shot.");
  if (!L.some((l) => l.shot === "xray")) out.push("At least one line must use the xray shot.");
  if (!L.some((l) => l.headline)) out.push("The second-to-last line must tie back to the headline (headline: true).");
  const R = script.recovery || [];
  if (L.some((l) => l.shot === "recovery") && (R.length < 2 || R.length > 3)) out.push("Give 2 or 3 recovery rows.");
  if (R.some((r) => !(r.weeks > 0) || String(r.time).length > 18 || String(r.name).length > 16)) out.push("Each recovery row needs a short name, a short time and weeks (a number).");
  return out;
}

/**
 * Shot planner: one shot per line, from the template library.
 * lines: [{text, shot, at, dur}] with the narration timing filled in.
 * Repeats of a template get a new camera and carry the movement on.
 */
export function planShots(lines, total) {
  const kinds = lines.map((l, i) => (i === lines.length - 1 ? "end" : l.shot === "end" ? "hold" : l.shot));
  // One injury moment only; later ones become x-ray shots of the damage.
  const hit = kinds.indexOf("injury"); kinds.forEach((k, i) => { if (k === "injury" && i !== hit) kinds[i] = "xray"; });
  const stop = kinds.indexOf("pullup"); kinds.forEach((k, i) => { if (k === "pullup" && i !== stop) kinds[i] = "hold"; if (hit >= 0 && i > hit && ["sprint", "slow"].includes(kinds[i])) kinds[i] = "hold"; });
  const seen = {}; const f = (t) => Math.round(t * FPS); const shots = [];
  lines.forEach((l, i) => {
    const kind = kinds[i]; const from = i ? f(l.at - 0.08) : 0; const to = i < lines.length - 1 ? f(lines[i + 1].at - 0.08) : f(total);
    let a = i, b = i; while (a > 0 && kinds[a - 1] === kind) a--; while (b < kinds.length - 1 && kinds[b + 1] === kind) b++;
    const run = b - a + 1; const s = { kind, line: i, frame0: from, frames: to - from, variant: (seen[kind] || 0) % SHOTS[kind].variants, k0: (i - a) / run, k1: (i - a + 1) / run };
    seen[kind] = (seen[kind] || 0) + 1;
    if (kind === "xray") { if (hit >= 0 && i > hit) s.after = true; if (!["xray", "injury"].includes(kinds[i - 1])) s.enter = true; }
    if (l.headline) s.headline = true;
    if (kind === "recovery") { s.run = [i - a, run]; }
    shots.push(s);
  });
  return shots;
}
