// scripts/story3d/library.mjs
// "Story behind the headline": what the format can show, and the rules a
// script and a story must meet. The Blender side of every shot is in
// scene.py; the movement in motion.py; the anatomy in anatomy.py.

export const FPS = 30;
export const LAST_LINE = "The rest, in 30 seconds, on news30.live.";
export const WORDS = { min: 100, max: 120 };

// What a video can be about. Every topic has its own shots, script style
// (script.mjs) and rules (problems, below).
//   injury   a sports injury without contact    contact  one from a hit
//   stock    a share price move                 scale    how big something is
//   crowd    a big number of people, dollars or miles
//   body     what happens inside the body (health, illness, science)
export const TOPICS = ["injury", "contact", "stock", "scale", "crowd", "body"];
export const isInjury = (t) => t === "injury" || t === "contact";

// Shot templates. Every script line becomes exactly one of these.
// use: which topics have it, and what for.
export const SHOTS = {
  sprint: { d3: true, variants: 5, use: { injury: "The runner at full speed. Setting the scene, the start.", contact: "The runner at full speed. Setting the scene, before the hit." } },
  slow: { d3: true, variants: 3, use: { injury: "Slow motion of the stride just before the injury. One movement at a time." } },
  clash: { d3: true, variants: 1, use: { contact: "Slow motion: another player runs in and hits the runner. EXACTLY ONE line, the moment of contact." } },
  xray: { d3: true, variants: 4, use: { injury: "X-ray view of the leg with the important part highlighted. Anatomy, what the tissue does, comparisons.", contact: "X-ray view of the injured part. Anatomy, what it does, what the force does to it, comparisons." } },
  injury: { d3: true, variants: 1, use: { injury: "The moment the tissue gives way, in x-ray. At most ONE line.", contact: "The moment the damage happens inside, in x-ray. At most ONE line, after clash." } },
  pullup: { d3: true, variants: 2, use: { injury: "The runner stumbles to a stop, hand on the leg. What it feels like. At most ONE line, right after injury." } },
  hold: { d3: true, variants: 2, use: { injury: "The runner bent over, still. The aftermath, the twist, and the line about the headline." } },
  down: { d3: true, variants: 2, use: { contact: "Sitting on the ground, holding the hurt part. What it feels like, the aftermath, the twist, and the line about the headline." } },
  recovery: { d3: false, variants: 1, use: { injury: "Recovery-time card. ONLY for lines that state healing times.", contact: "Recovery-time card. ONLY for lines that state healing times." } },
  walk: { d3: true, variants: 2, use: { stock: "Business suit, walking through the office. Setting the scene.", body: "Walking through the room. Setting the scene. At most ONE line." } },
  screen: { d3: true, variants: 2, use: { stock: "Watching the big screen as the price line draws itself. What happened to the price, and why." } },
  stand: { d3: true, variants: 3, use: { scale: "Close on the person, alone. A pause, the twist, and the line about the headline.", crowd: "The person alone, close up. The hook, a pause, the twist, and the line about the headline.", body: "The person standing in the room. The hook, a pause, the twist, and the line about the headline." } },
  meet: { d3: true, variants: 3, use: { scale: "From behind the person, looking up at the thing towering over them. The hook, standing next to it." } },
  rise: { d3: true, variants: 1, use: { scale: "The camera pulls back until the whole thing fits. How enormous it is. ONE or TWO lines." } },
  compare: { d3: true, variants: 1, use: { scale: "Seen from far away next to something familiar, with its size written on it. ONLY for lines that say how big it is." } },
  around: { d3: true, variants: 2, use: { scale: "Moving along the thing. What it is made of, what it does, how it works." } },
  many: { d3: true, variants: 1, use: { crowd: "They appear around the person until the whole amount is there, while the number counts up. The big number. ONE or TWO lines in a row." } },
  above: { d3: true, variants: 1, use: { crowd: "The whole amount seen from high above. How much that is, everyday comparisons." } },
  among: { d3: true, variants: 2, use: { crowd: "Walking through the middle of it. What it means, who it is, where it goes." } },
  scan: { d3: true, variants: 1, use: { body: "The body turns see-through and the organ lights up. Where it is and what it does. ONE or TWO lines." } },
  organ: { d3: true, variants: 3, use: { body: "Close-up of the working organ, in x-ray. How it works, step by step, comparisons." } },
  trouble: { d3: true, variants: 3, use: { body: "Close-up of the organ under strain, glowing. What goes wrong, or what the new treatment changes. At most THREE lines." } },
  flow: { d3: true, variants: 1, use: { body: "Inside a blood vessel, cells rushing past, with what the story is about drifting among them. ONLY for lines about the blood or something carried in it." } },
  shock: { d3: true, variants: 2, use: { stock: "Hands on head. The moment it sinks in. ONLY when the price fell; at most TWO lines.", scale: "Hands on head. The moment the size sinks in. At most ONE line.", crowd: "Hands on head. The moment the number sinks in. At most ONE line." } },
  cheer: { d3: true, variants: 2, use: { stock: "Arms up. ONLY when the price rose; at most TWO lines.", crowd: "Arms up. ONLY for good news; at most ONE line." } },
  slump: { d3: true, variants: 2, use: { stock: "Standing still, head down. The aftermath, the twist, and the headline line when the price fell.", body: "Head down, tired. What it feels like. At most TWO lines." } },
  figures: { d3: false, variants: 1, use: { stock: "Card with 2 or 3 key figures. ONLY for lines that state those numbers.", scale: "Card with 2 or 3 key figures. ONLY for lines that state those numbers.", crowd: "Card with 2 or 3 key figures. ONLY for lines that state those numbers.", body: "Card with 2 or 3 key figures. ONLY for lines that state those numbers." } },
  end: { d3: false, variants: 1, use: Object.fromEntries(TOPICS.map((t) => [t, "End card. ONLY the fixed last line."])) },
};
// Shots that can fill any gap of a topic.
const PLAIN = { injury: "hold", contact: "down", stock: "screen", scale: "stand", crowd: "stand", body: "stand" };

// What the figure can stand next to (props.py), and what each is.
export const OBJECTS = { rocket: "a rocket", skyscraper: "a skyscraper or tall building", tower: "a tower, mast or spire", turbine: "a wind turbine", tree: "a tree", plane: "an airplane", ship: "a ship", train: "a train", truck: "a truck", whale: "a whale", shark: "a shark or other big fish", snake: "a snake", asteroid: "an asteroid or space rock" };
export const LONG = ["plane", "ship", "train", "truck", "whale", "shark", "snake"]; // measured lying down
export const SIZE = { min: 3, max: 1000 };                                          // metres
// What a big number can count, and what stands for it on screen.
export const UNITS = { people: { one: "figure", of: "people" }, money: { one: "block", of: "" }, distance: { one: "light", of: "miles" } };
// Organs that can light up (organs.py), and what the blood can carry.
export const ORGANS = { brain: "Brain", heart: "Heart", lungs: "Lungs", airways: "Airways", liver: "Liver", stomach: "Stomach", gut: "Gut", kidneys: "Kidneys", blood: "Bloodstream" };
export const AGENTS = { virus: "a virus", bacteria: "bacteria", fat: "fat or cholesterol", sugar: "sugar", medicine: "a medicine or vaccine", cells: "white blood cells, or nothing special" };

const POWERS = { hundred: 1e2, thousand: 1e3, million: 1e6, billion: 1e9, trillion: 1e12 };
/** "$10.8 billion" → 10800000000; "397 feet" → 397; null without a number */
export function numberIn(text) { const m = String(text).replace(/(\d),(?=\d{3})/g, "$1").match(/(\d+(?:\.\d+)?)\s*(hundred|thousand|million|billion|trillion)?/i); return m ? Number(m[1]) * (m[2] ? POWERS[m[2].toLowerCase()] : 1) : null; }
/** "397 feet" → 121 (metres); null without a unit of length */
export function metersIn(text) { const n = numberIn(text), t = String(text); if (n === null) return null; return /\b(feet|foot|ft)\b/i.test(t) ? n * .3048 : /\b(kilomet\w+|km)\b/i.test(t) ? n * 1000 : /\b(miles?)\b/i.test(t) ? n * 1609.34 : /\b(met(er|re)s?|m)\b/i.test(t) ? n : null; }
const short = (v) => { for (const [k, p] of Object.entries(POWERS).reverse()) if (p >= 1e6 && v >= p) return +(v / p).toFixed(2) + " " + k; return Math.round(v).toLocaleString("en-US"); };
/** What the 3D scene needs to know about the thing in the script. */
export function subjectOf(topic, script, pick = {}) {
  if (topic === "scale") { const o = script.object || {}; return { object: o.kind, size: Number(o.meters), name: o.name, say: o.say }; }
  if (topic === "crowd") {
    const a = script.amount || {}, value = Number(a.value); let each = 1; while (value / each >= 2000) each *= 10; // same rule as props.units
    const u = UNITS[a.unit] || UNITS.people; return { unit: a.unit, value, say: a.say, each, count: Math.round(value / each), key: "1 " + u.one + " = " + (a.unit === "money" ? "$" + short(each) : short(each) + " " + (each === 1 ? { people: "person", distance: "mile" }[a.unit] : u.of)) };
  }
  if (topic === "body") return { organ: pick.organ, agent: pick.agent || "cells" }; return null;
}

// Injuries the 3D figure can show. `find` matches headlines and summaries.
export const TARGETS = {
  hamstring: { label: "Hamstring", find: /\bhamstrings?\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/17039-hamstring-injury", "https://www.mayoclinic.org/diseases-conditions/hamstring-injury/symptoms-causes/syc-20372985", "https://my.clevelandclinic.org/health/diseases/22336-muscle-strains", "https://medlineplus.gov/ency/patientinstructions/000551.htm", "https://orthoinfo.aaos.org/en/diseases--conditions/hamstring-muscle-injuries/"] },
  quadriceps: { label: "Quad", find: /\b(quad|quads|quadriceps)\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/22336-muscle-strains", "https://www.mayoclinic.org/diseases-conditions/muscle-strains/symptoms-causes/syc-20450507", "https://orthoinfo.aaos.org/en/diseases--conditions/muscle-strains-in-the-thigh/"] },
  groin: { label: "Groin", find: /\b(groin|adductor)\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/groin-strain", "https://my.clevelandclinic.org/health/diseases/22336-muscle-strains", "https://orthoinfo.aaos.org/en/diseases--conditions/muscle-strains-in-the-thigh/"] },
  calf: { label: "Calf", find: /\b(calf|calves|soleus)\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/21558-pulled-calf-muscle", "https://my.clevelandclinic.org/health/diseases/21696-torn-calf-muscle", "https://my.clevelandclinic.org/health/diseases/22336-muscle-strains", "https://www.mayoclinic.org/diseases-conditions/muscle-strains/symptoms-causes/syc-20450507"] },
  achilles: { label: "Achilles tendon", find: /\bachilles\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/21703-achilles-tendon-rupture", "https://www.mayoclinic.org/diseases-conditions/achilles-tendon-rupture/symptoms-causes/syc-20353234", "https://www.mayoclinic.org/diseases-conditions/achilles-tendon-rupture/diagnosis-treatment/drc-20353239", "https://medlineplus.gov/ency/patientinstructions/000546.htm"] },
  acl: { label: "ACL", find: /\b(acl|cruciate)\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/16576-acl-tear", "https://medlineplus.gov/ency/article/001074.htm", "https://my.clevelandclinic.org/health/diseases/knee-sprain", "https://orthoinfo.aaos.org/en/diseases--conditions/anterior-cruciate-ligament-acl-injuries/"] },
  knee: { label: "Knee ligaments", find: /\b(mcl|lcl|knee ligaments?|sprained (his |her |their )?(left |right )?knee|knee sprain)\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/21710-lcl-tears", "https://my.clevelandclinic.org/health/diseases/knee-sprain"] },
  concussion: { label: "Brain", name: "Concussion", find: /\bconcuss\w*\b/i, curated: ["https://my.clevelandclinic.org/health/diseases/15038-concussion", "https://www.mayoclinic.org/diseases-conditions/concussion/symptoms-causes/syc-20355594", "https://medlineplus.gov/ency/article/000799.htm", "https://www.cdc.gov/heads-up/about/index.html"] },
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
// No shot shows broken bones or cuts.
const NO_SHOT = /\b(fractur\w*|broken|broke|laceration|stepped on|dislocat\w*)\b/i;
// Hurt by a hit: these can use the collision shots.
export const HIT_TARGETS = ["concussion", "acl", "knee", "ankle"];

/** First filter, on our own stored text. → injury type or null */
export function targetOf(story) {
  const text = [story.headline, story.description, story.script].filter(Boolean).join(" ");
  if ((!INJURY.test(text) && !/concuss/i.test(text)) || NO_SHOT.test(text) || avoid(story)) return null;
  // The headline or summary must name the body part, not just the script.
  const main = [story.headline, story.description].filter(Boolean).join(" ");
  const hits = Object.keys(TARGETS).filter((t) => TARGETS[t].find.test(main));
  return hits.length === 1 ? hits[0] : null;
}

// Medical facts may only come from these (or their subdomains) …
const MEDICAL = ["nih.gov", "aaos.org", "clevelandclinic.org", "mayoclinic.org", "nhs.uk", "hopkinsmedicine.org", "medlineplus.gov", "bmj.com", "hss.edu", "sma.org.au", "aspetar.com", "massgeneral.org", "who.int", "cdc.gov", "fda.gov", "heart.org", "lung.org", "cancer.org", "kidney.org", "niddk.nih.gov", "health.harvard.edu", "nejm.org", "thelancet.com", "jamanetwork.com", "msdmanuals.com", "merckmanuals.com", "physio-pedia.com"];
// … and facts about the news itself from these or the story's own outlet.
const NEWS = ["espn.com", "apnews.com", "reuters.com", "bbc.com", "bbc.co.uk", "cnn.com", "nytimes.com", "theguardian.com", "cbssports.com", "nbcsports.com", "skysports.com", "nfl.com", "nba.com", "mlb.com", "nhl.com", "premierleague.com", "uefa.com", "fifa.com"];
const MONEY = ["sec.gov", "cnbc.com", "bloomberg.com", "ft.com", "wsj.com", "marketwatch.com", "nasdaq.com", "nyse.com", "investopedia.com", "federalreserve.gov", "businesswire.com", "prnewswire.com", "globenewswire.com"];
// Science, engineering, records and official statistics.
const SCIENCE = ["nasa.gov", "esa.int", "noaa.gov", "usgs.gov", "si.edu", "smithsonianmag.com", "britannica.com", "nature.com", "science.org", "sciencenews.org", "nationalgeographic.com", "scientificamerican.com", "newscientist.com", "space.com", "spacenews.com", "nhm.ac.uk", "amnh.org", "ctbuh.org", "guinnessworldrecords.com", "energy.gov", "faa.gov", "nps.gov", "ieee.org", "census.gov", "bls.gov", "bea.gov", "treasury.gov", "un.org", "worldbank.org", "imf.org", "oecd.org", "europa.eu", "ourworldindata.org", "pewresearch.org", "statista.com", "forbes.com", "fortune.com", "npr.org", "washingtonpost.com", "politico.com", "aljazeera.com", "dw.com", "euronews.com", "theathletic.com", "olympics.com", "ncaa.com", "thehill.com", "ctvnews.ca", "engadget.com", "arstechnica.com", "theverge.com", "wired.com", "popularmechanics.com", "newatlas.com", "aviationweek.com", "flightglobal.com", "gcaptain.com",
  // makers, for the size of their own things
  "spacex.com", "blueorigin.com", "ulalaunch.com", "rocketlabusa.com", "arianespace.com", "boeing.com", "airbus.com", "maersk.com", "msc.com", "royalcaribbean.com", "vestas.com", "siemensgamesa.com", "gevernova.com"];
// Where to look when a first search finds too little.
export const LOOK_AT = {
  scale: ["nasa.gov", "space.com", "britannica.com", "nationalgeographic.com", "guinnessworldrecords.com", "the maker's own website"], crowd: ["census.gov", "bls.gov", "reuters.com", "cnbc.com", "npr.org", "worldbank.org", "britannica.com"],
  body: ["my.clevelandclinic.org", "mayoclinic.org", "nih.gov", "medlineplus.gov", "nhs.uk", "cdc.gov"], stock: ["cnbc.com", "reuters.com", "marketwatch.com", "finance.yahoo.com", "investopedia.com"], injury: ["my.clevelandclinic.org", "mayoclinic.org", "orthoinfo.aaos.org", "medlineplus.gov"],
};
const hostOf = (u) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return ""; } };
const within = (h, list) => list.some((d) => h === d || h.endsWith("." + d));
// Patient forums on hospital sites are not sources.
const FORUM = /(^|\.)(connect|community|communities|forums?|blogs?)\./i;
export const isMedical = (url) => within(hostOf(url), MEDICAL) && !FORUM.test(hostOf(url));
export const isReliable = (url, story) => isMedical(url) || within(hostOf(url), NEWS) || within(hostOf(url), MONEY) || within(hostOf(url), SCIENCE) || (!!hostOf(story.article_url) && hostOf(url) === hostOf(story.article_url));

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
    if (!SHOTS[l.shot] || !SHOTS[l.shot].use[topic]) out.push("Line " + (i + 1) + ': unknown shot "' + l.shot + '".');
    const parts = l.text.split(/(?<=[.?!])\s+/).filter(Boolean); if (i < L.length - 1 && (parts.length > 2 || (parts.length === 2 && parts.every((p) => p.split(/\s+/).length > 2)))) out.push("Line " + (i + 1) + " has several sentences; give each its own line.");
    if (l.text.split(/\s+/).length > 20) out.push("Line " + (i + 1) + " is too long for one shot; keep it under 20 words.");
    if (/[\u2014\u2013*#<>]/.test(l.text)) out.push("Line " + (i + 1) + ": no dashes, markdown or symbols; it is read aloud.");
  }
  for (const [i, l] of L.entries()) { const j = l.text.match(JARGON); if (j) out.push("Line " + (i + 1) + ' uses "' + j[0] + '"; say it the way you would to a 12-year-old.'); }
  if (example) { const seen = new Set(run7(example)); for (const [i, l] of L.slice(0, -1).entries()) { const hit = !l.headline && run7(l.text).find((r) => seen.has(r)); if (hit) out.push("Line " + (i + 1) + ' copies the example ("' + hit + '"); say it your own way.'); } }
  const has = (k) => L.some((l) => l.shot === k), count = (k) => L.filter((l) => l.shot === k).length, need = (k) => { if (!has(k)) out.push("At least one line must use the " + k + " shot."); }, most = (k, n) => { if (count(k) > n) out.push("Use the " + k + " shot for at most " + n + " line" + (n > 1 ? "s" : "") + "."); };
  if (isInjury(topic)) { if (count("injury") !== 1) out.push("Exactly one line must use the injury shot."); need("xray"); }
  if (topic === "contact") { if (count("clash") !== 1) out.push("Exactly one line must use the clash shot."); else if (has("injury") && L.findIndex((l) => l.shot === "clash") > L.findIndex((l) => l.shot === "injury")) out.push("The clash line must come before the injury line."); need("down"); }
  if (topic === "stock") {
    need("screen"); if (L.some((l) => l.shot === (trend < 0 ? "cheer" : "shock")) || (trend > 0 && has("slump"))) out.push("The price " + (trend < 0 ? "fell: do not use cheer." : "rose: do not use shock or slump."));
  }
  if (topic === "scale") {
    need("rise"); need("compare"); most("rise", 2); most("compare", 2); most("shock", 1); const o = script.object || {}, m = metersIn(o.say);
    if (!OBJECTS[o.kind]) out.push("object.kind must be one of: " + Object.keys(OBJECTS).join(", ") + ".");
    if (!o.name || String(o.name).length > 24) out.push("object.name must be short (under 25 characters).");
    if (!(o.meters >= SIZE.min && o.meters <= SIZE.max)) out.push("object.meters must be the real size, between " + SIZE.min + " and " + SIZE.max + ".");
    if (m === null || !(Math.abs(m - o.meters) <= .03 * o.meters)) out.push('object.say must be the same size as object.meters, with its unit, like "397 feet".');
  }
  if (topic === "crowd") {
    need("many"); most("many", 2); most("shock", 1); most("cheer", 1); const a = script.amount || {}, v = numberIn(a.say);
    if (!UNITS[a.unit]) out.push("amount.unit must be people, money or distance.");
    if (!(a.value >= 20 && a.value <= 1e15)) out.push("amount.value must be the full number, at least 20.");
    if (v === null || !(Math.abs(v - a.value) <= .02 * a.value) || String(a.say).length > 26) out.push('amount.say must be the same number as amount.value, short, like "$10.8 billion" or "45,000 people".');
    if (a.unit === "distance" && !/\bmiles?\b/i.test(a.say || "")) out.push("Give a distance in miles.");
    if (a.unit === "money" && !/^\$/.test(a.say || "")) out.push("Give money in US dollars, starting with $.");
    const i = L.map((l) => l.shot === "many").indexOf(true); if (i > 0 && L.slice(0, i).some((l) => ["above", "among"].includes(l.shot))) out.push("Do not use above or among before the first many line.");
  }
  if (topic === "body") { need("scan"); if (!has("organ") && !has("trouble")) out.push("At least one line must use the organ or trouble shot."); most("scan", 2); most("trouble", 3); most("walk", 1); }
  if (/\b(buy|sell|hold) (now|it|the stock|shares)\b|\byou should\b/i.test(L.map((l) => l.text).join(" "))) out.push("No advice to the viewer: no investment advice, no medical advice, no \"you should\".");
  if (!isInjury(topic)) {
    const G = script.figures || []; if (has("figures") && (G.length < 2 || G.length > 3)) out.push("Give 2 or 3 figures.");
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
export function planShots(lines, total, words = [], topic = "injury") {
  const plain = PLAIN[topic], kinds = lines.map((l, i) => (i === lines.length - 1 ? "end" : l.shot === "end" ? plain : l.shot));
  // One hit and one injury moment only; later ones show the damage.
  const hit = kinds.indexOf("injury"); kinds.forEach((k, i) => { if (k === "injury" && i !== hit) kinds[i] = "xray"; });
  for (const one of ["pullup", "clash"]) { const n = kinds.indexOf(one); kinds.forEach((k, i) => { if (k === one && i !== n) kinds[i] = plain; }); }
  const over = kinds.indexOf("clash") >= 0 ? kinds.indexOf("clash") : hit; kinds.forEach((k, i) => { if (over >= 0 && i > over && ["sprint", "slow"].includes(k)) kinds[i] = plain; });
  const XRAY = ["xray", "injury", "scan", "organ", "trouble"], grown = kinds.indexOf("many");
  const seen = {}; const f = (t) => Math.round(t * FPS); const shots = [];
  lines.forEach((l, i) => {
    const kind = kinds[i]; const from = i ? f(l.at - 0.08) : 0; const to = i < lines.length - 1 ? f(lines[i + 1].at - 0.08) : f(total);
    let a = i, b = i; while (a > 0 && kinds[a - 1] === kind) a--; while (b < kinds.length - 1 && kinds[b + 1] === kind) b++;
    const run = b - a + 1; const s = { kind, line: i, frame0: from, frames: to - from, variant: (seen[kind] || 0) % SHOTS[kind].variants, k0: (i - a) / run, k1: (i - a + 1) / run };
    // In a crowd there is only room for the camera straight ahead.
    if (topic === "crowd") { if (["stand", "shock", "cheer"].includes(kind)) s.variant = 0; if (kind === "slump") s.variant = 1; if (kind === "many" && a !== grown) s.full = true; }
    seen[kind] = (seen[kind] || 0) + 1;
    if (kind === "xray" && hit >= 0 && i > hit) s.after = true;
    if (XRAY.includes(kind) && kind !== "injury" && !XRAY.includes(kinds[i - 1])) s.enter = true;
    if (kind === "screen" && kinds.indexOf("screen") === i) s.draw = true; // the line draws itself once
    if (l.headline) s.headline = true;
    // The tissue tears on the word that says so.
    if (kind === "injury") { const w = words.find((w) => w.line === i && /^\W*(pop|snap\w*|tear\w*|tore|torn|rip\w*|ruptur\w*|break\w*|gives?|fail\w*|split\w*|slam\w*|hits?|smash\w*|bounc\w*|shak\w*|twist\w*|stretch\w*)\W*$/i.test(w.x)); s.hit = w ? Math.max(.12, Math.min(.8, (f(w.a) - from) / (to - from))) : .18; }
    if (kind === "recovery" || kind === "figures") { s.run = [i - a, run]; }
    shots.push(s);
  });
  return shots;
}
