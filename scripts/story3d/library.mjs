// scripts/story3d/library.mjs
// "Story behind the headline": what the format can show, and the rules a
// script and a story must meet. The Blender side of every shot is in
// scene.py; the movement in motion.py; the anatomy in anatomy.py.

export const FPS = 30;
export const LAST_LINE = "The rest, in 30 seconds, on news30.live.";
export const WORDS = { min: 100, max: 120 };

// Shot templates. Every script line becomes exactly one of these.
// topic: which kind of story may use it (none = both).
export const SHOTS = {
  sprint: { topic: "injury", d3: true, variants: 5, use: "The runner at full speed. Setting the scene, the start." },
  slow: { topic: "injury", d3: true, variants: 3, use: "Slow motion of the stride just before the injury. One movement at a time." },
  xray: { topic: "injury", d3: true, variants: 4, use: "X-ray view of the leg with the important part highlighted. Anatomy, what the tissue does, comparisons." },
  injury: { topic: "injury", d3: true, variants: 1, use: "The moment the tissue gives way, in x-ray. At most ONE line." },
  pullup: { topic: "injury", d3: true, variants: 2, use: "The runner stumbles to a stop, hand on the leg. What it feels like. At most ONE line, right after injury." },
  hold: { topic: "injury", d3: true, variants: 2, use: "The runner bent over, still. The aftermath, the twist, and the line about the headline." },
  recovery: { topic: "injury", d3: false, variants: 1, use: "Recovery-time card. ONLY for lines that state healing times." },
  walk: { topic: "stock", d3: true, variants: 2, use: "Business suit, walking through the office. Setting the scene." },
  screen: { topic: "stock", d3: true, variants: 2, use: "Watching the big screen as the price line draws itself. What happened to the price, and why." },
  shock: { topic: "stock", d3: true, variants: 2, use: "Hands on head. The moment it sinks in. ONLY when the price fell; at most TWO lines." },
  cheer: { topic: "stock", d3: true, variants: 2, use: "Arms up. ONLY when the price rose; at most TWO lines." },
  slump: { topic: "stock", d3: true, variants: 2, use: "Standing still, head down. The aftermath, the twist, and the headline line when the price fell." },
  figures: { topic: "stock", d3: false, variants: 1, use: "Card with 2 or 3 key figures. ONLY for lines that state those numbers." },
  end: { d3: false, variants: 1, use: "End card. ONLY the fixed last line." },
};

// Injuries the 3D figure can show. `find` matches headlines and summaries.
export const TARGETS = {
  hamstring: { label: "Hamstring", find: /\bhamstrings?\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/17039-hamstring-injury", "https://www.mayoclinic.org/diseases-conditions/hamstring-injury/symptoms-causes/syc-20372985", "https://my.clevelandclinic.org/health/diseases/22336-muscle-strains", "https://medlineplus.gov/ency/patientinstructions/000551.htm", "https://orthoinfo.aaos.org/en/diseases--conditions/hamstring-muscle-injuries/"] },
  quadriceps: { label: "Quad", find: /\b(quad|quads|quadriceps)\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/22336-muscle-strains", "https://www.mayoclinic.org/diseases-conditions/muscle-strains/symptoms-causes/syc-20450507", "https://orthoinfo.aaos.org/en/diseases--conditions/muscle-strains-in-the-thigh/"] },
  groin: { label: "Groin", find: /\b(groin|adductor)\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/groin-strain", "https://my.clevelandclinic.org/health/diseases/22336-muscle-strains", "https://orthoinfo.aaos.org/en/diseases--conditions/muscle-strains-in-the-thigh/"] },
  calf: { label: "Calf", find: /\b(calf|calves|soleus)\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/21558-pulled-calf-muscle", "https://my.clevelandclinic.org/health/diseases/21696-torn-calf-muscle", "https://my.clevelandclinic.org/health/diseases/22336-muscle-strains", "https://www.mayoclinic.org/diseases-conditions/muscle-strains/symptoms-causes/syc-20450507"] },
  achilles: { label: "Achilles tendon", find: /\bachilles\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/21703-achilles-tendon-rupture", "https://www.mayoclinic.org/diseases-conditions/achilles-tendon-rupture/symptoms-causes/syc-20353234", "https://www.mayoclinic.org/diseases-conditions/achilles-tendon-rupture/diagnosis-treatment/drc-20353239", "https://medlineplus.gov/ency/patientinstructions/000546.htm"] },
  acl: { label: "ACL", find: /\b(acl|cruciate)\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/16576-acl-tear", "https://medlineplus.gov/ency/article/001074.htm", "https://my.clevelandclinic.org/health/diseases/knee-sprain", "https://orthoinfo.aaos.org/en/diseases--conditions/anterior-cruciate-ligament-acl-injuries/"] },
  knee: { label: "Knee ligaments", find: /\b(mcl|lcl|knee ligaments?|sprained (his |her |their )?(left |right )?knee|knee sprain)\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/21710-lcl-tears", "https://my.clevelandclinic.org/health/diseases/knee-sprain"] },
  ankle: { label: "Ankle ligaments", find: /\bankle\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/22048-sprained-ankle", "https://www.mayoclinic.org/diseases-conditions/sprained-ankle/symptoms-causes/syc-20353225", "https://my.clevelandclinic.org/health/diseases/22249-high-ankle-sprains", "https://medlineplus.gov/ency/patientinstructions/000574.htm"] },
};

// Where The Runner is and what they wear (outfits.py, places.py). All
// generic: never a real team's kit, stadium or office.
export const LOOKS = ["football", "soccer", "basketball", "baseball", "athletics", "office"];
const SPORTS = [
  ["football", /\b(nfl|quarterbacks?|qb|touchdown|wide receiver|running back|linebacker|cornerback|super bowl|college football|ohio state|afc|nfc)\b/i],
  ["basketball", /\b(nba|wnba|basketball|point guard|rebounds|lakers|celtics|warriors|knicks)\b/i],
  ["baseball", /\b(mlb|baseball|pitcher|shortstop|home run|innings?|outfielder|yankees|dodgers|mets)\b/i],
  ["soccer", /\b(soccer|premier league|la liga|bundesliga|serie a|ligue 1|champions league|fifa|uefa|world cup|midfielder|striker|goalkeeper|winger|mls)\b/i],
];
/** Set and outfit for a sports story; plain athletics when unsure. */
export function lookOf(story) {
  const t = [story.headline, story.description, story.script, story.article_url].filter(Boolean).join(" ").replace(/[-_/]/g, " ");
  const n = SPORTS.map(([k, re]) => [k, (t.match(new RegExp(re.source, "gi")) || []).length]).sort((a, b) => b[1] - a[1]);
  return n[0][1] > 0 && n[0][1] > n[1][1] ? n[0][0] : "athletics";
}

// Stock stories: a clear, reported price move of at least 5%.
const DOWN = /\b(fell|falls|falling|fall|drop\w*|plung\w*|slid\w*|slump\w*|tumbl\w*|sank|sinks?|crash\w*|plummet\w*|lost|down)\b/i;
const UP = /\b(rose|rises?|rising|jump\w*|surg\w*|soar\w*|climb\w*|gain\w*|rall\w*|up)\b/i;
/** \u2192 -1 (fell), 1 (rose) or null (not a stock story we can show) */
export function stockOf(story) {
  const main = [story.headline, story.description].filter(Boolean).join(" ");
  if (!/\b(shares?|stocks?)\b/i.test(main) || /\b(killed|dead|deaths?|victims?|war|attack|murder\w*|election)\b/i.test(main)) return null;
  for (const s of main.split(/(?<=[.!?;])\s+|,\s/)) {
    const pct = s.match(/(\d+(?:\.\d+)?)\s?(%|percent|per cent)/i);
    if (!pct || Number(pct[1]) < 5 || !/\b(shares?|stocks?)\b/i.test(main)) continue;
    const d = DOWN.test(s), u = UP.test(s); if (d === u) continue;
    // The headline must not point the other way ("worst drop" after a rally).
    const hd = DOWN.test(story.headline || ""), hu = UP.test(story.headline || ""); return hd !== hu && hd !== d ? null : d ? -1 : 1;
  }
  return null;
}

// Never make one of these stories into an animation: tragedies with
// victims, crime, war and politics. Checked on headline and summary.
const AVOID = /\b(killed|kills?|dead|dies|died|deaths?|deadly|fatal\w*|victims?|murder\w*|homicide|shooting|shot dead|gunman|stabb\w*|assault\w*|rape\w*|abus\w*|arrest\w*|police|charged with|indict\w*|sentenced|convict\w*|lawsuit|prison|kidnap\w*|terror\w*|war|airstrikes?|missiles?|troops|military|invasion|hostages?|protest\w*|election|elected|prime minister|congress|senate|senator|parliament|white house|earthquake|tornado|hurricane|crash(ed|es)?)\b/i;
export const avoid = (story) => AVOID.test([story.headline, story.description].filter(Boolean).join(" "));

const INJURY = /\b(injur\w*|strain\w*|tears?|tore|torn|sprain\w*|ruptur\w*|pulled|surgery|sidelined|questionable|doubtful|ruled out|injured reserve)\b/i;
// We have no collision template, so injuries from contact don't fit:
// showing a lone runner would misrepresent them.
const CONTACT = /\b(bruis\w*|contusion|collision|collided|tackle[ds]?|clattered|hit by|fractur\w*|broken|laceration|stepped on)\b/i;

/** First filter, on our own stored text. → injury type or null */
export function targetOf(story) {
  const text = [story.headline, story.description, story.script].filter(Boolean).join(" ");
  if (!INJURY.test(text) || CONTACT.test(text) || avoid(story)) return null;
  // The headline or summary must name the body part, not just the script.
  const main = [story.headline, story.description].filter(Boolean).join(" ");
  const hits = Object.keys(TARGETS).filter((t) => TARGETS[t].find.test(main));
  return hits.length === 1 ? hits[0] : null;
}

// Medical facts may only come from these (or their subdomains) …
const MEDICAL = ["nih.gov", "aaos.org", "clevelandclinic.org", "mayoclinic.org", "nhs.uk", "hopkinsmedicine.org", "medlineplus.gov", "bmj.com", "hss.edu", "sma.org.au", "aspetar.com", "massgeneral.org", "msdmanuals.com", "merckmanuals.com", "physio-pedia.com"];
// … and facts about the news itself from these or the story's own outlet.
const NEWS = ["espn.com", "apnews.com", "reuters.com", "bbc.com", "bbc.co.uk", "cnn.com", "nytimes.com", "theguardian.com", "cbssports.com", "nbcsports.com", "skysports.com", "nfl.com", "nba.com", "mlb.com", "nhl.com", "premierleague.com", "uefa.com", "fifa.com"];
const MONEY = ["sec.gov", "cnbc.com", "bloomberg.com", "ft.com", "wsj.com", "marketwatch.com", "nasdaq.com", "nyse.com", "investopedia.com", "federalreserve.gov", "businesswire.com", "prnewswire.com", "globenewswire.com"];
const hostOf = (u) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return ""; } };
const within = (h, list) => list.some((d) => h === d || h.endsWith("." + d));
// Patient forums on hospital sites are not sources.
const FORUM = /(^|\.)(connect|community|communities|forums?|blogs?)\./i;
export const isMedical = (url) => within(hostOf(url), MEDICAL) && !FORUM.test(hostOf(url));
export const isReliable = (url, story) => isMedical(url) || within(hostOf(url), NEWS) || within(hostOf(url), MONEY) || (!!hostOf(story.article_url) && hostOf(url) === hostOf(story.article_url));

export const wordCount = (lines) => lines.map((l) => l.text).join(" ").split(/\s+/).filter((w) => /\w/.test(w)).length;

// Textbook words nobody says out loud. (Say "ACL", not its full name.)
const JARGON = /\b(valgus|varus|multiplanar|eccentric\w*|concentric\w*|tibia\w*|femur|femor\w*|translation|anterior|posterior|cruciate|medial\w*|lateral\w*|proximal\w*|distal\w*|biomechanic\w*|kinematic\w*|perturbation\w*|terminal swing|deceleration|musculotendinous|myofib\w*|extensive rehabilitation|high loads?|subjected to|orthopa?edic)\b/i;

const run7 = (t) => { const w = t.toLowerCase().replace(/[^a-z0-9' ]+/g, " ").split(/\s+/).filter(Boolean); return w.slice(6).map((_, i) => w.slice(i, i + 7).join(" ")); };

/** Every rule that can be checked without a model. → list of problems
 *  example: the few-shot example, whose phrases must not be reused */
export function problems(script, topic = "injury", trend = -1, example = "") {
  const out = []; const L = script.lines || [];
  if (L.length < 9 || L.length > 18) out.push("Use 9 to 18 lines, one sentence each (got " + L.length + ").");
  if (!L.length) return out;
  const n = wordCount(L); if (n < WORDS.min || n > WORDS.max) out.push("The whole script must be " + WORDS.min + "-" + WORDS.max + " words including the last line (got " + n + ").");
  if (L[L.length - 1].text !== LAST_LINE) out.push('The last line must be exactly: "' + LAST_LINE + '"');
  if (/\btoday\b|\btalking about\b|^(in this|welcome|did you know|hello|hi)\b/i.test(L[0].text)) out.push("Line 1 must be a hook: a strange or alarming claim, no intro.");
  if (!L.slice(0, -2).some((l) => /\byou('re|r)?\b/i.test(l.text))) out.push("Write in the second person, present tense (\"You're sprinting...\").");
  if (!L.some((l) => /\b(like|as if)\b/i.test(l.text))) out.push("Add one everyday comparison (\"It's like...\").");
  for (const [i, l] of L.entries()) {
    if (!SHOTS[l.shot] || (SHOTS[l.shot].topic || topic) !== topic) out.push("Line " + (i + 1) + ': unknown shot "' + l.shot + '".');
    const parts = l.text.split(/(?<=[.?!])\s+/).filter(Boolean); if (i < L.length - 1 && (parts.length > 2 || (parts.length === 2 && parts.every((p) => p.split(/\s+/).length > 2)))) out.push("Line " + (i + 1) + " has several sentences; give each its own line.");
    if (l.text.split(/\s+/).length > 20) out.push("Line " + (i + 1) + " is too long for one shot; keep it under 20 words.");
    if (/[\u2014\u2013*#<>]/.test(l.text)) out.push("Line " + (i + 1) + ": no dashes, markdown or symbols; it is read aloud.");
  }
  for (const [i, l] of L.entries()) { const j = l.text.match(JARGON); if (j) out.push("Line " + (i + 1) + ' uses "' + j[0] + '"; say it the way you would to a 12-year-old.'); }
  if (example) { const seen = new Set(run7(example)); for (const [i, l] of L.slice(0, -1).entries()) { const hit = !l.headline && run7(l.text).find((r) => seen.has(r)); if (hit) out.push("Line " + (i + 1) + ' copies the example ("' + hit + '"); say it your own way.'); } }
  if (topic === "injury") {
    if (!L.some((l) => l.shot === "injury")) out.push("One line must use the injury shot.");
    if (!L.some((l) => l.shot === "xray")) out.push("At least one line must use the xray shot.");
  } else {
    if (!L.some((l) => l.shot === "screen")) out.push("At least one line must use the screen shot.");
    if (L.some((l) => l.shot === (trend < 0 ? "cheer" : "shock")) || (trend > 0 && L.some((l) => l.shot === "slump"))) out.push("The price " + (trend < 0 ? "fell: do not use cheer." : "rose: do not use shock or slump."));
    if (/\b(buy|sell|hold) (now|it|the stock|shares)\b|\byou should\b/i.test(L.map((l) => l.text).join(" "))) out.push("No investment advice.");
    const G = script.figures || []; if (L.some((l) => l.shot === "figures") && (G.length < 2 || G.length > 3)) out.push("Give 2 or 3 figures.");
    if (G.some((r) => !r.name || !r.value || String(r.value).length > 12 || String(r.name).length > 26)) out.push("Each figure needs a short name (under 26 characters) and a short value (under 12).");
  }
  if (!L.some((l) => l.headline)) out.push("The second-to-last line must tie back to the headline (headline: true).");
  const R = script.recovery || [];
  if (L.some((l) => l.shot === "recovery") && (R.length < 2 || R.length > 3)) out.push("Give 2 or 3 recovery rows.");
  for (const r of R) if (!(r.weeks > 0) || String(r.time).length > 18 || String(r.name).length > 16) out.push('Recovery row "' + r.name + ": " + r.time + '": name at most 16 characters, time at most 18 characters, weeks a plain number.');
  return out;
}

/**
 * Shot planner: one shot per line, from the template library.
 * lines: [{text, shot, at, dur}] and words: [{x, line, a, z}], both with
 * the times whisper heard them.
 * Repeats of a template get a new camera and carry the movement on.
 */
export function planShots(lines, total, words = []) {
  const kinds = lines.map((l, i) => (i === lines.length - 1 ? "end" : l.shot === "end" ? (lines.some((q) => q.shot === "screen") ? "screen" : "hold") : l.shot));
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
    if (kind === "screen" && kinds.indexOf("screen") === i) s.draw = true; // the line draws itself once
    if (l.headline) s.headline = true;
    // The tissue tears on the word that says so.
    if (kind === "injury") { const w = words.find((w) => w.line === i && /^\W*(pop|snap\w*|tear\w*|tore|torn|rip\w*|ruptur\w*|break\w*|gives?|fail\w*|split\w*)\W*$/i.test(w.x)); s.hit = w ? Math.max(.12, Math.min(.8, (f(w.a) - from) / (to - from))) : .18; }
    if (kind === "recovery" || kind === "figures") { s.run = [i - a, run]; }
    shots.push(s);
  });
  return shots;
}
