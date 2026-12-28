// scripts/story3d/library.mjs
// "Story behind the headline": what the format can show, and the rules a
// script and a story must meet. The Blender side of every shot is in
// scene.py; the movement in motion.py; the anatomy in anatomy.py.

import { BLOCKS } from "./blocks.mjs";
import { TEMPLATES, T, cameraOf } from "./registry.mjs";
import { OPEN, PEOPLE, moveFor } from "./cast.mjs";
export { BLOCKS, TEMPLATES };
export const templateOf = T;

export const FPS = 24;
export const LAST_LINE = "The rest of the story, in 30 seconds, on news30.live.";
export const WORDS = { min: 70, max: 100 };

// How a line is said (narrate.mjs sets speed, level and pauses from this).
export const DELIVERY = ["hook", "normal", "build", "slow", "punch", "whisper", "outro"];
export const PAUSE = { hook: 160, normal: 90, build: 70, slow: 320, punch: 320, whisper: 260, outro: 0 };   // ms, when the script gives none
export const BEFORE_IMPACT = 400, AFTER_IMPACT = 600;

// What a video can be about: one file per template (templates/*.json), made
// from shared blocks (blocks.mjs). "topic" everywhere below = a template's id.
export const TOPICS = Object.keys(TEMPLATES);
export const isInjury = (t) => T(t).card.rows === "recovery";
// Every script line becomes exactly one of these shots.
// use: which templates have it, and what for.
export const SHOTS = Object.fromEntries(Object.entries(BLOCKS).map(([k, b]) => [k, { ...b, variants: b.cameras.length, use: k === "end" ? Object.fromEntries(TOPICS.map((t) => [t, "End card. ONLY the fixed last line."])) : Object.fromEntries(TOPICS.filter((t) => T(t).shots[k]).map((t) => [t, T(t).shots[k]])) }]));
// What the one-word line in the middle shows.
export const IMPACT = Object.fromEntries(TOPICS.map((t) => [t, T(t).script.impact.shots]));

// What the figure can stand next to (props.py), and what each is.
export const OBJECTS = { rocket: "a rocket", skyscraper: "a skyscraper or tall building", tower: "a tower, mast or spire", turbine: "a wind turbine", tree: "a tree", plane: "an airplane", ship: "a ship", train: "a train", truck: "a truck", whale: "a whale", shark: "a shark or other big fish", snake: "a snake", asteroid: "an asteroid or space rock" };
export const LONG = ["plane", "ship", "train", "truck", "whale", "shark", "snake"]; // measured lying down
export const SIZE = { min: 3, max: 1000 };                                          // metres
// What a big number can count, and what stands for it on screen.
export const UNITS = { people: { one: "figure", of: "people" }, money: { one: "block", of: "" }, distance: { one: "light", of: "miles" } };
// Organs that can light up (organs.py), and what the blood can carry.
export const ORGANS = { brain: "Brain", heart: "Heart", lungs: "Lungs", airways: "Airways", liver: "Liver", stomach: "Stomach", gut: "Gut", kidneys: "Kidneys", blood: "Bloodstream" };
export const AGENTS = { virus: "a virus", bacteria: "bacteria", fat: "fat or cholesterol", sugar: "sugar", medicine: "a medicine or vaccine", cells: "white blood cells, or nothing special" };

// What can be thrown, kicked or shot (acts.py), in which sport.
export const MOVES = {
  kick: { name: "kick", doing: "kicks the ball", sports: ["soccer", "football"], goal: { soccer: "the goal", football: "the posts" } },
  throw: { name: "throw", doing: "throws the ball", sports: ["football", "baseball"], goal: { football: "the end zone", baseball: "the catcher" } },
  shot: { name: "shot", doing: "shoots", sports: ["basketball"], goal: { basketball: "the hoop" } },
};
// What a body under stress can show.
export const STRESS = { heart: "Heart", lungs: "Lungs", brain: "Brain", legs: "Leg muscles" };
// What a sum of money can be turned into (acts.py).
export const THINGS = { house: "houses", car: "cars", plane: "private jets", worker: "people, each for one year of pay" };

const POWERS = { hundred: 1e2, thousand: 1e3, million: 1e6, billion: 1e9, trillion: 1e12 };
/** "$10.8 billion" → 10800000000; "397 feet" → 397; null without a number */
export function numberIn(text) { const m = String(text).replace(/(\d),(?=\d{3})/g, "$1").match(/(\d+(?:\.\d+)?)\s*(hundred|thousand|million|billion|trillion)?/i); return m ? Number(m[1]) * (m[2] ? POWERS[m[2].toLowerCase()] : 1) : null; }
/** "397 feet" → 121 (metres); null without a unit of length */
export function metersIn(text) { const n = numberIn(text), t = String(text); if (n === null) return null; return /\b(feet|foot|ft)\b/i.test(t) ? n * .3048 : /\b(kilomet\w+|km)\b/i.test(t) ? n * 1000 : /\b(miles?)\b/i.test(t) ? n * 1609.34 : /\b(met(er|re)s?|m)\b/i.test(t) ? n : null; }
const short = (v) => { for (const [k, p] of Object.entries(POWERS).reverse()) if (p >= 1e6 && v >= p) return +(v / p).toFixed(2) + " " + k; return Math.round(v).toLocaleString("en-US"); };
/** A pile of money at its real size. One note is 156 x 66 x 0.11 mm; the
 *  biggest note that still gives a pile you can see. */
const NOTE = .1559 * .0663 * .00011, NOTES = [100, 50, 20, 10, 5, 1];
export function cashOf(script) {
  const a = script.amount || {}, v = script.versus || {}, value = Number(a.value), sign = (String(a.say).match(/[$€£]/) || ["$"])[0], note = NOTES.find((n) => (value / n) * NOTE >= .7) || 1;
  return { unit: "money", value, say: a.say, sign, note, volume: +((value / note) * NOTE).toFixed(3), key: "Real size, in " + sign + note + (sign === "$" ? " bills" : " notes"), thing: v.thing, count: Math.round(value / Number(v.price)), versus: v.say, each: v.each };
}
/** What the 3D scene needs to know about the thing in the script. */
export function subjectOf(topic, script, pick = {}) {
  const has = (k) => (T(topic).data || []).includes(k);
  if (has("object")) { const o = script.object || {}; return { object: o.kind, size: Number(o.meters), name: o.name, say: o.say }; }
  if (has("versus")) return cashOf(script);
  if (has("amount")) {
    const a = script.amount || {}, value = Number(a.value); let each = 1; while (value / each >= 2000) each *= 10; // same rule as props.units
    const u = UNITS[a.unit] || UNITS.people; return { unit: a.unit, value, say: a.say, each, count: Math.round(value / each), key: "1 " + u.one + " = " + (a.unit === "money" ? "$" + short(each) : short(each) + " " + (each === 1 ? { people: "person", distance: "mile" }[a.unit] : u.of)) };
  }
  if (has("ball")) return { ball: pick.sport, move: pick.move };
  if (has("organ")) return { organ: pick.organ, agent: pick.agent || "cells" }; return null;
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

// Never make one of these stories into an animation: deaths and victims,
// crime, war violence and terror. Checked on headline and summary, before any
// model sees the story. A template's "allows" lifts only the second list.
const AVOID = /\b(killed|kills?|dead|dies|died|deaths?|deadly|fatal\w*|victims?|murder\w*|homicide|shooting|shot dead|gunman|stabb\w*|assault\w*|rape\w*|abus\w*|arrest\w*|police|charged with|indict\w*|sentenced|convict\w*|lawsuit|prison|kidnap\w*|terror\w*|war|airstrikes?|missiles?|troops|military|invasion|hostages?|protest\w*|crash(ed|es)?)\b/i;
const ONLY_IF = { politics: /\b(election|elected|prime minister|congress|senate|senator|parliament|white house)\b/i, disaster: /\b(earthquake|tornado|hurricane)\b/i };
/** use: the templates in play. Politics and disasters only pass if one of them is made for it. */
export const avoid = (story, use = []) => { const t = [story.headline, story.description].filter(Boolean).join(" "); return AVOID.test(t) || Object.entries(ONLY_IF).some(([k, re]) => re.test(t) && !use.some((id) => (T(id).allows || []).includes(k))); };

const INJURY = /\b(injur\w*|strain\w*|tears?|tore|torn|sprain\w*|ruptur\w*|pulled|surgery|sidelined|questionable|doubtful|ruled out|injured reserve)\b/i;
// No shot shows broken bones or cuts.
const NO_SHOT = /\b(fractur\w*|broken|broke|laceration|stepped on|dislocat\w*)\b/i;
// Hurt by a hit: these can use the collision shots.
export const HIT_TARGETS = ["concussion", "acl", "knee", "ankle"];

/** Hits to the head: also stories about helmets, rules and research. */
export const headHit = (story) => { const t = [story.headline, story.description].filter(Boolean).join(" "); return /\b(concuss\w*|head (injur\w*|impacts?|knocks?|trauma)|brain injur\w*|helmets?)\b/i.test(t) && !NO_SHOT.test(t) && !avoid(story); };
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
const MEDICAL = ["nih.gov", "aaos.org", "orthoinfo.org", "clevelandclinic.org", "mayoclinic.org", "nhs.uk", "hopkinsmedicine.org", "medlineplus.gov", "bmj.com", "hss.edu", "sma.org.au", "aspetar.com", "massgeneral.org", "who.int", "cdc.gov", "fda.gov", "heart.org", "lung.org", "cancer.org", "kidney.org", "niddk.nih.gov", "health.harvard.edu", "nejm.org", "thelancet.com", "jamanetwork.com", "msdmanuals.com", "merckmanuals.com", "physio-pedia.com"];
// … and facts about the news itself from these or the story's own outlet.
const NEWS = ["espn.com", "apnews.com", "reuters.com", "bbc.com", "bbc.co.uk", "cnn.com", "nytimes.com", "theguardian.com", "cbssports.com", "nbcsports.com", "skysports.com", "nfl.com", "nba.com", "mlb.com", "nhl.com", "premierleague.com", "uefa.com", "fifa.com"];
const MONEY = ["sec.gov", "cnbc.com", "bloomberg.com", "ft.com", "wsj.com", "marketwatch.com", "nasdaq.com", "nyse.com", "investopedia.com", "federalreserve.gov", "businesswire.com", "prnewswire.com", "globenewswire.com"];
// Science, engineering, records and official statistics.
const SCIENCE = ["nasa.gov", "esa.int", "noaa.gov", "usgs.gov", "si.edu", "smithsonianmag.com", "britannica.com", "nature.com", "science.org", "sciencenews.org", "nationalgeographic.com", "scientificamerican.com", "newscientist.com", "space.com", "spacenews.com", "nhm.ac.uk", "amnh.org", "ctbuh.org", "guinnessworldrecords.com", "energy.gov", "faa.gov", "nps.gov", "ieee.org", "census.gov", "bls.gov", "bea.gov", "treasury.gov", "un.org", "worldbank.org", "imf.org", "oecd.org", "europa.eu", "ourworldindata.org", "pewresearch.org", "statista.com", "forbes.com", "fortune.com", "npr.org", "washingtonpost.com", "politico.com", "aljazeera.com", "dw.com", "euronews.com", "theathletic.com", "olympics.com", "ncaa.com", "thehill.com", "ctvnews.ca", "engadget.com", "arstechnica.com", "theverge.com", "wired.com", "popularmechanics.com", "newatlas.com", "aviationweek.com", "flightglobal.com", "gcaptain.com",
  // makers, for the size of their own things
  "spacex.com", "blueorigin.com", "ulalaunch.com", "rocketlabusa.com", "arianespace.com", "boeing.com", "airbus.com", "maersk.com", "msc.com", "royalcaribbean.com", "vestas.com", "siemensgamesa.com", "gevernova.com"];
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

const count_ = (t) => t.split(/\s+/).filter((w) => /\w/.test(w)).length;
/** The one-word line everything builds up to. → its index or -1 */
export const impactOf = (L) => L.findIndex((l, i) => i > 2 && i < L.length - 2 && l.delivery === "punch" && count_(l.text) <= 2);

/** When a punch line lands: on its key word, or on its first word. */
export function punchAt(line, i, words) { const w = words.filter((q) => q.line === i); if (!w.length) return line.at; const bare = (t) => String(t).toLowerCase().replace(/[^a-z0-9]/g, ""), k = bare(String((line.emphasis || [])[0] || "").split(/\s+/)[0]); return (w.find((q) => k && bare(q.x) === k) || w[0]).a; }

/** Fills in what follows from the rules, so the model is not asked again
 *  about things code can settle: delivery of the first and last line, the
 *  exact pauses, key words that really are in the line. */
export function settle(script) {
  const L = script.lines; if (!L.length) return script;
  L.forEach((l) => { if (!DELIVERY.includes(l.delivery)) l.delivery = "normal"; }); L[0].delivery = "hook"; L.at(-1).delivery = "outro"; const hit = impactOf(L);
  // The first thing on screen is always the character, never the crowd or the board alone.
  if (["fans", "board", "feet"].includes(L[0].shot)) L[0].shot = "sprint";
  // He is not hurt or worn out before it has happened (26 December 2026: he sat
  // on the grass while "his cleat catches the turf").
  if (hit > 0) L.slice(0, hit).forEach((l) => { if (["down", "hold", "pullup", "spent", "daze"].includes(l.shot)) l.shot = "feet"; });
  L.forEach((l, i) => {
    const said = l.text.toLowerCase().replace(/[^a-z0-9%$.' -]/g, ""); l.emphasis = (Array.isArray(l.emphasis) ? l.emphasis : [l.emphasis]).filter(Boolean).map((e) => String(e).trim()).filter((e) => said.includes(e.toLowerCase().replace(/[^a-z0-9%$.' -]/g, ""))).slice(0, 2);
    const p = Number(l.pause_after_ms); l.pause_after_ms = Math.round(Math.max(40, Math.min(700, Number.isFinite(p) && p > 0 ? p : PAUSE[l.delivery]))); if (i === L.length - 1) l.pause_after_ms = 0;
    // Shots that have to play out need a moment more than their words.
    const least = (BLOCKS[l.shot] || {}).least; if (least) l.pause_after_ms = Math.max(l.pause_after_ms, least);
    if (l.label) l.label = String(l.label).trim().slice(0, 26);
  });
  // Nobody reads the bars or figures aloud, so they need time to be read:
  // one short line is not enough, and the line before it joins in.
  if (hit > 0) for (const k of ["recovery", "figures"]) { const on = L.map((l, i) => (l.shot === k ? i : -1)).filter((i) => i > hit), i = on[0]; if (on.length === 1 && i - 1 > hit && count_(L[i].text) < 10 && !L[i - 1].headline) L[i - 1].shot = k; }
  if (hit > 0) { L[hit - 1].pause_after_ms = BEFORE_IMPACT; L[hit].pause_after_ms = Math.max(AFTER_IMPACT, (BLOCKS[L[hit].shot] || {}).steady ? 900 : 0); L[hit].emphasis = [L[hit].text.replace(/[^\w' -]/g, "").trim()]; }
  return script;
}

// What belongs on the screen, not in the voice.
const LECTURE = /\b(it'?s called|(is|are|we) call(ed)?|known as|(its|their|whose|one|only) (only )?(job|task|role)|which means|(that|this) means|that'?s (because|why|how)|the reason|(made|built) (up )?of|consists? of|responsible for|designed to|in other words|basically|works? (by|like)|did you know|on average|doctors (call|say)|experts)\b/i;
const PART = /\b(hamstrings?|quads?|quadriceps|adductors?|achilles|gastrocnemius|soleus|menisc\w+|[AMLP]CL|concuss\w+)\b/i;
const AMOUNT = /\d|%|\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|(thir|four|fif|six|seven|eigh|nine)teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|[mbtr]+illions?|dozens?|percent|weeks|months|years|half)\b/i;
// The only numbers that may be said: the made-up scene (time left, steps).
const SCENE = /\b(left|to go|seconds?|minutes?|innings?|quarter|half|overtime|score|tied|steps?|strides?|yards?|inch(es)?|o'clock|morning|night)\b/i;
const LIKE = /\b(like|as if|as though|as \w+ as)\b/i, FEELS = /\b(feels?|felt|sounds?|looks?)( \w+)? (like|as if|as though)\b/i;

/** Every rule that can be checked without a model. → list of problems
 *  examples: the style examples, whose phrases must not be reused */
export function problems(script, topic = "injury", trend = -1, examples = []) {
  const out = []; const L = script.lines || [], hit = impactOf(L);
  if (L.length < 12 || L.length > 24) out.push("Use 14 to 20 lines, one sentence or fragment each (got " + L.length + ").");
  if (!L.length) return out;
  const n = wordCount(L); if (n < WORDS.min || n > WORDS.max) out.push("The whole script must be " + WORDS.min + "-" + WORDS.max + " words including the last line (got " + n + ")." + (n > WORDS.max ? " Cut lines that explain; do not squeeze them." : " Add action, not explanation."));
  if (L[L.length - 1].text !== LAST_LINE) out.push('The last line must be exactly: "' + LAST_LINE + '"');
  if (/\btoday\b|\btalking about\b|^(in this|welcome|did you know|hello|hi)\b/i.test(L[0].text)) out.push("Line 1 must drop us into a moment with stakes, no intro.");
  // Story first: one short idea at most, and the facts go on the screen.
  if (L.filter((l) => LIKE.test(l.text) && !FEELS.test(l.text)).length > 1) out.push("Keep only ONE comparison in the whole script; cut the others.");
  L.slice(0, -1).forEach((l, i) => {
    const lec = l.text.match(LECTURE), part = l.text.match(PART), num = l.text.match(AMOUNT);
    if (lec) out.push("Line " + (i + 1) + ' lectures ("' + lec[0] + '"). Cut it, or show what happens instead.');
    if (part) out.push("Line " + (i + 1) + ' says "' + part[0] + '". Say it the everyday way (his leg, his knee, his head) and put the name in a label.');
    const slow = L.findIndex((q) => q.delivery === "slow"); if (num && !((slow < 0 || i < slow || l.headline) && (i < 8 || l.headline) && SCENE.test(l.text))) out.push("Line " + (i + 1) + ' says a number or a length of time ("' + num[0] + '"). Those go on screen only: labels, bars or figures.');
  });
  const slow = L.findIndex((l, i) => i > 1 && (hit < 0 || i < hit) && l.delivery === "slow" && /\b(slow|freeze|pause|stop|rewind|zoom|look|hold|wait)\w*\b/i.test(l.text));
  if (slow < 0) out.push('Before the impact there must be a line with delivery "slow" that stops time, like "Freeze." or "Let\'s slow time down."');
  if (hit < 0) out.push('One line must be the impact: ONE word alone ("Pop.", "Snap."), delivery "punch", in the middle of the script.');
  else {
    if (!IMPACT[topic].includes(L[hit].shot)) out.push('The impact line ("' + L[hit].text + '") must use the shot ' + IMPACT[topic].join(" or ") + ".");
    if (L[hit - 1].delivery !== "build") out.push('The line right before the impact must climb to it, with delivery "build".');
    if (slow >= 0 && hit - slow - 1 > 5) out.push("Too much happens between the line that stops time and the impact: at most 4 short lines, or it turns into a lesson.");
    if (slow > 9) out.push("Stop time sooner: at most 8 short lines before it.");
    const twist = L.findIndex((l, i) => i > hit && l.delivery === "punch" && count_(l.text) > 2);
    if (twist < 0) out.push('After the impact there must be one twist line, set up with something like "And the brutal part?", with delivery "punch".');
    else if (twist - hit - 1 > 2) out.push("One reaction after the impact (at most 2 short lines), then the twist.");
    if (twist > 0 && L.length - 2 - twist > 4) out.push("After the twist: at most 3 short lines, then the line about the headline.");
    if (L.filter((l) => l.delivery === "punch").length > 3) out.push("Use delivery punch only for the impact and the twist.");
  }
  for (const [i, l] of L.entries()) {
    if (!SHOTS[l.shot] || !SHOTS[l.shot].use[topic]) out.push("Line " + (i + 1) + ': unknown shot "' + l.shot + '".');
    if (i < L.length - 1 && l.text.split(/(?<=[.?!])\s+/).filter((p) => /\w/.test(p)).length > 1) out.push("Line " + (i + 1) + " has several sentences; give each its own line.");
    if (i < L.length - 1 && count_(l.text) > 11) out.push("Line " + (i + 1) + " is too long; 2 to 10 words.");
    if (/[\u2014\u2013*#<>\[\]()]/.test(l.text)) out.push("Line " + (i + 1) + ": no dashes, brackets, markdown or symbols; it is read aloud.");
    if ((l.text.match(/\b[A-Z]{3,}\b/g) || []).some((w) => !/^(ACL|MCL|LCL|PCL|NFL|NBA|MLB|NHL|MLS|WNBA|NCAA|UEFA|FIFA|DNA|RNA|NASA|ESA|USA|CEO|LED|MRI|GPS|FDA|CDC|NIH)$/.test(w))) out.push("Line " + (i + 1) + ": no words in capital letters.");
  }
  for (const [i, l] of L.entries()) { const j = l.text.match(JARGON); if (j) out.push("Line " + (i + 1) + ' uses "' + j[0] + '"; say it the everyday way, or put it in a label.'); }
  if (examples.length) { const seen = new Set(examples.flatMap(run7)); for (const [i, l] of L.slice(0, -1).entries()) { const hit = !l.headline && run7(l.text).find((r) => seen.has(r)); if (hit) out.push("Line " + (i + 1) + ' copies an example ("' + hit + '"); say it your own way.'); } }
  const has = (k) => L.some((l) => l.shot === k), count = (k) => L.filter((l) => l.shot === k).length, need = (k) => { if (!has(k)) out.push("At least one line must use the " + k + " shot."); }, most = (k, n) => { if (count(k) > n) out.push("Use the " + k + " shot for at most " + n + " line" + (n > 1 ? "s" : "") + "."); };
  // The template's own limits.
  const M = T(topic), Q = M.limits, dir = trend < 0 ? "down" : "up";
  for (const [k, n] of Object.entries(Q.exactly || {})) if (count(k) !== n) out.push("Exactly " + (n === 1 ? "one line" : n + " lines") + " must use the " + k + " shot.");
  for (const k of Q.need || []) need(k); for (const [k, n] of Object.entries(Q.most || {})) most(k, n);
  if (Q.any && !Q.any.some(has)) out.push("At least one line must use the " + Q.any.join(" or ") + " shot.");
  if (Q.open && !L.slice(0, 6).some((l) => Q.open.includes(l.shot))) out.push("Start at the stadium, not in the lab.");
  for (const [a, b] of Q.before || []) { const i = L.findIndex((l) => l.shot === a), j = L.findIndex((l) => l.shot === b); if (i >= 0 && j >= 0 && i > j) out.push("The first " + a + " line must come before the first " + b + " line."); }
  for (const w of Q.ban || []) { const m = L.map((l) => l.text).join(" ").match(new RegExp("\\b" + w + "\\b", "i")); if (m) out.push('Never say "' + m[0] + '" in this video.'); }
  for (const k of (Q.never || {})[dir] || []) if (has(k)) out.push("The price " + (trend < 0 ? "fell" : "rose") + ": do not use " + k + ".");
  if (script.speed && !(Number(script.speed.value) > 0 && String(script.speed.unit).length < 16)) out.push("speed needs a number and a unit, both from the sources, or leave it out.");
  const data = M.data || [];
  if (data.includes("object")) {
    const o = script.object || {}, m = metersIn(o.say);
    if (!OBJECTS[o.kind]) out.push("object.kind must be one of: " + Object.keys(OBJECTS).join(", ") + ".");
    if (!o.name || String(o.name).length > 24) out.push("object.name must be short (under 25 characters).");
    if (!(o.meters >= SIZE.min && o.meters <= SIZE.max)) out.push("object.meters must be the real size, between " + SIZE.min + " and " + SIZE.max + ".");
    if (m === null || !(Math.abs(m - o.meters) <= .03 * o.meters)) out.push('object.say must be the same size as object.meters, with its unit, like "397 feet".');
  }
  if (data.includes("amount")) {
    const a = script.amount || {}, v = numberIn(a.say);
    if (!UNITS[a.unit]) out.push("amount.unit must be people, money or distance.");
    const cash = data.includes("versus"); if (cash && (a.unit !== "money" || !(a.value >= 1e6 && a.value <= 5e9))) out.push("amount must be money, from 1 million to 5 billion.");
    if (!(a.value >= 20 && a.value <= 1e15)) out.push("amount.value must be the full number, at least 20.");
    if (v === null || !(Math.abs(v - a.value) <= .02 * a.value) || String(a.say).length > 26) out.push('amount.say must be the same number as amount.value, short, like "$10.8 billion" or "45,000 people".');
    if (a.unit === "distance" && !/\bmiles?\b/i.test(a.say || "")) out.push("Give a distance in miles.");
    if (a.unit === "money" && !(cash ? /^[$€£]/ : /^\$/).test(a.say || "")) out.push("Give money in US dollars, starting with $.");
  }
  if (data.includes("versus")) {
    const a = script.amount || {}, v = script.versus || {}, n = numberIn(v.say), each = numberIn(v.each), sum = a.value / v.price;
    if (!THINGS[v.thing]) out.push("versus.thing must be one of: " + Object.keys(THINGS).join(", ") + ".");
    if (!(sum >= 3 && sum <= 5000)) out.push("versus: the money must buy between 3 and 5,000 of them; choose something cheaper or more expensive.");
    else if (n === null || Math.abs(n - sum) > .05 * sum) out.push("versus.say must hold the right number: " + a.value + " divided by " + v.price + " is about " + Math.round(sum) + ".");
    if (each === null || Math.abs(each - v.price) > .02 * v.price || !/^[$€£]/.test(v.each || "") || String(v.each).length > 14) out.push('versus.each must be the price of one, the same as versus.price, like "$420,000".');
    if (String(v.each)[0] !== String(a.say)[0]) out.push("versus: the price must be in the same currency as the amount."); if (String(v.say || "").length > 30) out.push("versus.say must be short (30 characters at most).");
  }
  if (script.meter && !(script.meter.value > 0 && script.meter.name && String(script.meter.name).length <= 18 && String(script.meter.unit || "").length <= 12)) out.push("meter needs a short name, a number and a short unit, all from the sources; or leave it out.");
  if (/\b(buy|sell|hold) (now|it|the stock|shares)\b|\byou should\b/i.test(L.map((l) => l.text).join(" "))) out.push("No advice to the viewer: no investment advice, no medical advice, no \"you should\".");
  if (M.card.rows === "figures") {
    const G = script.figures || []; if (has("figures") && (G.length < 2 || G.length > 3)) out.push("Give 2 or 3 figures.");
    if (G.some((r) => !r.name || !r.value || String(r.value).length > 12 || String(r.name).length > 26)) out.push("Each figure needs a short name (under 26 characters) and a short value (under 12).");
  }
  if (!L.some((l) => l.headline)) out.push("The second-to-last line must tie back to the headline (headline: true).");
  const R = script.recovery || [], late = (k) => L.some((l, i) => l.shot === k && i < hit);
  if (Q.labels && !L.some((l) => l.label && (BLOCKS[l.shot] || {}).label)) out.push("Give at least one x-ray or organ line a label: what the voice leaves out is written there.");
  if (R.length > 1 && !L.some((l) => l.shot === "recovery")) out.push("The recovery times are only seen if a line uses the recovery shot: put the twist or the reaction on it.");
  if (M.card.rows === "figures" && (script.figures || []).length > 1 && !L.some((l) => l.shot === "figures")) out.push("The figures are only seen if a line uses the figures shot: put the twist or the reaction on it.");
  if (hit > 0 && (late("recovery") || late("figures"))) out.push("Use the recovery and figures shots only after the impact.");
  if (L.some((l) => l.shot === "recovery") && (R.length < 2 || R.length > 3)) out.push("Give 2 or 3 recovery rows.");
  for (const r of R) if (!(r.weeks > 0) || String(r.time).length > Math.max(18, 34 - r.name.length) || String(r.name).length > 16) out.push('Recovery row "' + r.name + ": " + r.time + '": name at most 16 characters, time at most 18 characters, weeks a plain number.');
  return out;
}

/**
 * Shot planner: one shot per line, from the template library, then
 * everything that keeps the picture moving.
 * lines: [{text, shot, delivery, at, dur, label}] and words: [{x, line, a, z}],
 * both with the times whisper heard them.
 * → { shots, overlays, check }  (check: the log of the 2.5-second rule)
 */
const WINDOW = 2.5;
/** People shots in a set of the asset library: its own three cameras, a
 *  movement that belongs there, and the same movement going on after a cut. */
function film(shots, lines, cast, impact) {
  const turn = {}, count = {}; let last = null, stay = "";
  for (const s of shots) {
    if (s.set === "lab") { s.place = stay || undefined; last = null; continue; }      // the x-ray is of the same man, dressed the same
    if (!s.place) { last = null; continue; } stay = s.place;
    if (s.place === OPEN || !(s.kind in PEOPLE)) { last = null; continue; }
    const l = lines[s.line], same = last && last.line === s.line && last.place === s.place; s.was = s.kind; s.kind = "scene"; delete s.closer;
    if (same) { s.move = last.move; s.start = +(last.start + last.frames / FPS).toFixed(3); } else { count[s.was] = (count[s.was] ?? -1) + 1; s.move = moveFor(s.place, s.was, count[s.was], l); s.start = 0; }
    // Watching the board: mostly from behind him, now and then his face.
    if (s.was === "screen") { if (same) s.turn = last.turn; else if (count.screen % 3 !== 1) s.turn = 180; if (!s.turn) delete s.turn; if (s.turn && s.move === "point") s.move = "look up"; }
    const p = last && last.place === s.place ? last.variant : -1; let v = turn[s.place] ?? 0; const near = s.headline || s.line === impact || s.was === "shock"; for (let k = 0; k < 3 && (v === p || (near && v === 2)); k++) v = (v + 1) % 3; s.variant = v; turn[s.place] = (v + 1) % 3; last = s;
  }
  const first = shots.find((s) => s.place); if (first) for (const s of shots) if (s.set === "lab" && !s.place) s.place = first.place;
}
export function planShots(lines, total, words = [], topic = "injury", script = {}, label = "", cast = null) {
  const M = T(topic), plain = M.plain, data_ = M.data || [], own = (k) => M.overlays.includes(k), f = (t) => Math.round(t * FPS), last = lines.length - 1, impact = impactOf(lines), kinds = lines.map((l, i) => (i === last ? "end" : l.shot === "end" ? plain : l.shot));
  // The moment comes once (the injury, the kick); later ones show what follows.
  const hit = kinds.findIndex((k) => BLOCKS[k].moment); kinds.forEach((k, i) => { if (BLOCKS[k].moment && i !== hit) kinds[i] = M.shots[BLOCKS[k].after] ? BLOCKS[k].after : plain; });
  for (const one of Object.keys(BLOCKS).filter((k) => BLOCKS[k].once)) { const n = kinds.indexOf(one); kinds.forEach((k, i) => { if (k === one && i !== n) kinds[i] = BLOCKS[one].else || plain; }); }
  // What only makes sense before it (running, winding up) is over after it.
  const over = kinds.indexOf("clash") >= 0 ? kinds.indexOf("clash") : hit; kinds.forEach((k, i) => { if (over >= 0 && i > over && (M.onlyBefore || []).includes(k)) kinds[i] = i < hit && M.shots.feet ? "feet" : plain; }); // hit, but not hurt yet: the shoe, not him on the ground
  const grown = kinds.indexOf("many"), seen = {}, shots = [], set = (k) => BLOCKS[k].set;
  const variant = (k) => { const v = cameraOf(topic, k, seen[k] || 0); seen[k] = (seen[k] || 0) + 1; return v; };
  // Where each shot is filmed (cast.mjs). Nothing: the template's older place.
  const showing = cast && cast.show ? kinds.map((k, i) => (cast.shots.includes(k) ? i : -1)).filter((i) => i >= 0) : [], inside_ = cast && cast.organ ? kinds.indexOf("organ") : -1;
  const placeOf = (i) => { const k = kinds[i]; if (!cast || k === "end") return ""; if (i === inside_) return cast.organ; if (set(k) !== "place" || (cast.only === "headline" && !lines[i].headline)) return ""; return showing.length && !lines[i].headline && i >= showing[0] && i <= showing.at(-1) ? cast.show : cast.place; };
  lines.forEach((l, i) => {
    const kind = kinds[i], from = i ? f(l.at - .06) : 0, to = i < last ? f(lines[i + 1].at - .06) : f(total); let a = i, b = i; while (a > 0 && kinds[a - 1] === kind) a--; while (b < last && kinds[b + 1] === kind) b++;
    const run = b - a + 1, s = { kind, line: i, frame0: from, frames: to - from, variant: variant(kind), k0: (i - a) / run, k1: (i - a + 1) / run, set: set(kind) };
    // In a crowd there is only room for the camera straight ahead.
    if (data_.includes("amount") && !data_.includes("versus")) { if (["stand", "shock", "cheer"].includes(kind)) s.variant = 0; if (kind === "slump") s.variant = 1; if (kind === "many" && a !== grown) s.full = true; }
    if (kind === "xray" && hit >= 0 && i > hit) s.after = true;
    if (kind === "screen" && kinds.indexOf("screen") === i) s.draw = true; // the line draws itself once
    if (kind === "scene") s.move = l.move || (M.moves || [])[(seen.scene - 1) % (M.moves || [0]).length] || undefined;   // kit/moves.py
    if (l.headline) s.headline = true; const where = placeOf(i); if (where) { s.place = where; if (i === inside_) s.set = "place"; }
    if (kind === "recovery" || kind === "figures") s.run = [i - a, run];
    // Two or three words are too short for a shot of their own next to the same shot.
    const p = shots.at(-1); if (p && p.kind === kind && p.place === s.place && s.frames < .75 * FPS && i !== impact && p.line !== impact && l.delivery === "normal" && !l.headline && !s.run && !l.label) { p.frames += s.frames; p.k1 = s.k1; return; }
    shots.push(s);
  });
  // One movement over several shots, also when another shot comes in between:
  // the pile keeps growing, the leg keeps swinging, the ball keeps flying.
  for (const kind of ["cash", "windup", "flight"]) {
    const own_ = shots.filter((s) => s.kind === kind), all = own_.reduce((n, s) => n + s.frames, 0); let sofar = 0;
    for (const s of shots) if (s.kind === kind) { s.k0 = sofar / all; sofar += s.frames; s.k1 = sofar / all; } else if (kind === "cash" && s.kind === "rain") s.k0 = s.k1 = all ? sofar / all : 0;
  }
  const dur = (s) => s.frames / FPS, at = (s) => s.frame0 / FPS, inside = (s) => s.set === "lab" && !BLOCKS[s.kind].bare, may = (k) => (M.transitions || []).includes(k); let entries = 0;
  shots.forEach((s, i) => {
    const l = lines[s.line], p = shots[i - 1];
    if (BLOCKS[s.kind].ramp && (!p || p.kind !== s.kind)) s.ramp = true;              // full speed, then the brakes
    if (l.delivery === "slow" || BLOCKS[s.kind].ramp) s.rate = .3;                     // the whole stadium slows down with it
    if (inside(s) && p && !inside(p)) { if (entries++ === 0 && p.set === "place" && dur(p) >= .7 && !p.headline && may("dive")) { p.dive = true; s.emerge = true; } else s.wipe = true; }
    if (i === impact) {
      s.hit = Math.max(.03, Math.min(.8, (l.at + .02 - at(s)) / dur(s))); s.shakeat = s.hit * dur(s); s.impact = true; s.dutch = 9; s.freeze = Math.max(0, s.frames - Math.ceil((s.shakeat + .30) * FPS)); if (BLOCKS[s.kind].steady) { s.freeze = 0; s.dutch = 0; }
      // Time stands still in the silence before it.
      if (p && BLOCKS[s.kind].moment) p.freeze = Math.max(0, Math.min(f(BEFORE_IMPACT / 1000 - .08), p.frames - 8));
    } else if (l.delivery === "punch") { s.dutch = -7; s.shakeat = Math.max(0, punchAt(l, s.line, words) - at(s)); }
    else if (l.delivery === "build") s.dutch = (s.line % 2 ? -1 : 1) * 3;
    if (BLOCKS[s.kind].moment && s.hit === undefined) s.hit = .12;
    if (p && s.set === "place" && p.set === "place" && p.kind !== s.kind && ["normal", "hook"].includes(l.delivery) && !s.ramp && !p.dive && !BLOCKS[s.kind].busy && may("whip") && i % 2 === 0) s.whip = i % 4 ? 1 : -1;
  });

  // What is written on the picture. Everything here was fact-checked.
  const overlays = [], end = (s) => at(s) + dur(s); let named = false;
  for (const s of shots) { const l = lines[s.line]; if (!BLOCKS[s.kind].label) continue; const text = l.label || (!named ? label : ""); if (!text) continue; named = true; overlays.push({ type: "label", text, from: at(s) + (s.emerge || s.wipe ? Math.min(.4, .2 * dur(s)) : .12), to: end(s), line: s.line }); }
  if (own("speed") && script.speed && script.speed.value) { const s = shots.find((q) => q.set === "place" && /\b(miles?|kilomet\w+|mph|km)\b/i.test(lines[q.line].text)) || shots.find((q) => q.kind === "sprint"); if (s) overlays.push({ type: "speed", value: Number(script.speed.value), unit: script.speed.unit, from: at(s) + .1, to: end(s) }); }
  if (own("meter") && script.meter && script.meter.value) { const q = shots.filter((s) => ["flight", "engine"].includes(s.kind) && !s.insert); if (q[0]) overlays.push({ type: "meter", name: script.meter.name, value: Number(script.meter.value), unit: script.meter.unit, from: at(q[0]) + .15, to: end(q.reduce((l, x) => (Math.abs(at(x) - end(l)) < .01 ? x : l), q[0])) }); }
  if (own("double")) for (const s of shots) if (s.kind === "daze") overlays.push({ type: "double", from: at(s), to: end(s) });
  const slow = lines.findIndex((l) => l.delivery === "slow");
  if (impact > 0) { const b = Math.max(0, impact - 3, slow + 1), h = shots.find((s) => s.line === impact); overlays.push({ type: "tension", from: lines[b].at, to: at(h) + (h.shakeat || 0) }); }
  if (slow > 0) overlays.push({ type: "slowmo", from: lines[slow].at, to: Math.min(total, lines[slow].at + 1.5, slow === impact - 1 ? total : Math.max(lines[slow].at + .7, lines[slow + 1].at)) });

  // At least one change in every 2.5 seconds: a cut, something new on
  // screen, or an effect. The drifting camera does not count. Where it is
  // missing, the shot is cut in two and gets a cutaway or a new angle.
  const changes = () => [...new Set([...shots.flatMap((s) => [at(s), ...(s.shakeat !== undefined ? [at(s) + s.shakeat] : []), ...(s.ramp ? [at(s) + dur(s) * .4] : []), ...(s.wipe ? [at(s) + .5] : []), ...(s.freeze ? [end(s) - s.freeze / FPS] : []), ...(s.dive ? [end(s) - .3] : []), ...(s.run ? [at(s) + .3] : [])]), ...overlays.flatMap((o) => [o.from]), total].map((t) => +t.toFixed(2)))].sort((a, b) => a - b);
  const fixes = [], cutaways = M.cutaways || [];
  for (let guard = 0; guard < 12; guard++) {
    const c = changes(), g = c.findIndex((t, i) => i && t - c[i - 1] > WINDOW + .01); if (g < 0) break; const mid = (c[g] + c[g - 1]) / 2, k = shots.findIndex((s) => mid >= at(s) && mid < end(s)), s = shots[k];
    if (s.kind === "end") { overlays.push({ type: "sweep", from: mid, to: mid + .6 }); fixes.push(mid.toFixed(1) + "s: light sweep on the end card"); continue; }
    const w = words.filter((w) => w.line === s.line).map((w) => w.a).filter((a) => a > at(s) + .7 && a < end(s) - .7).sort((x, y) => Math.abs(x - mid) - Math.abs(y - mid))[0] ?? mid, cut = f(w - .04), rest = s.frame0 + s.frames - cut;
    const away = s.set === "place" && !s.headline && (impact < 0 || s.line < impact) && cutaways.find((q) => !shots.some((o) => o.kind === q)); const kind = away || s.kind, q = { ...s, kind, frame0: cut, frames: rest, variant: away ? variant(away) : (s.variant + 1) % SHOTS[s.kind].variants, set: away ? set(kind) : s.set, insert: true };
    for (const x of ["enter", "emerge", "wipe", "ramp", "whip", "shakeat", "hit", "impact", "draw"]) delete q[x]; if (!away && SHOTS[s.kind].variants < 2) q.closer = true; const m = s.k0 + (s.k1 - s.k0) * (cut - s.frame0) / s.frames; q.k0 = m; s.k1 = m; s.frames = cut - s.frame0; delete s.dive; delete s.freeze; shots.splice(k + 1, 0, q); fixes.push((cut / FPS).toFixed(1) + "s: " + (away ? "cutaway to " + away : (q.closer ? "cut closer on " : "new angle on ") + s.kind));
  }
  // After a split, never the same camera twice in a row.
  shots.forEach((s, i) => { const p = shots[i - 1], n = shots[i + 1], v = SHOTS[s.kind].variants; if (!p || p.kind !== s.kind || p.variant !== s.variant || v < 2) return; for (let k = 1; k < v; k++) { const c = (s.variant + k) % v; if (c !== p.variant && !(n && n.kind === s.kind && n.variant === c && v > 2)) { s.variant = c; break; } } });
  if (cast) film(shots, lines, cast, impact);
  const c = changes(), gaps = c.slice(1).map((t, i) => t - c[i]); return { shots, overlays, impact, check: { window: WINDOW, changes: c.length, longest: +Math.max(...gaps).toFixed(2), average: +(total / c.length).toFixed(2), added: fixes, ok: Math.max(...gaps) <= WINDOW + .01 } };
}
