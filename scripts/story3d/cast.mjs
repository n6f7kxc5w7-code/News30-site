// scripts/story3d/cast.mjs
// Which set of the 3D library (kit/) a story is filmed in. Decided by the
// words in the headline and summary, so it is free, always the same for the
// same story, and known before the script is written.
//
//   node scripts/story3d/cast.mjs "headline"     shows what each template picks
//
// A template says in "sets" (templates/*.json):
//   story    the sets it may use for its people shots: names, or "group:money"
//   default  the one it uses when no word fits
//   light    "day" or "night"
//   show     { place, shots }: these shots are always filmed there, and so is
//            every people shot between the first and the last of them
//   organ    a set per organ, for the first close-up inside the body
//   outfit   keep the template's own clothes, not those that belong to the set
//   only     "headline": just the line about the headline (the sports videos
//            stay on the pitch)
import { CATALOG } from "./blocks.mjs";

export const OPEN = "open ground";
// The people shots: in a library set each becomes a "scene" shot (kit/moves.py).
export const PEOPLE = { walk: ["walk"], stand: null, shock: ["shocked"], cheer: ["celebrate"], slump: ["slump"], screen: ["look up", "point"], organ: ["look up", "point"], hold: null, down: null, spent: null };
// Clothes nobody can do without there.
const SUIT = ["orbit", "moon", "mars", "deep space", "ocean floor"];

// Where he sits or floats: only that set's own movements.
const STUCK = ["courtroom", "inside a blood vessel", "cell level"];

// He has a seat there, with things around it.
const SEATED = ["locker room"];
// Movements that look wrong without the thing in his hand or in front of him.
const PROPS = ["phone", "photo", "type", "carry", "hammer", "gavel", "write", "read", "eat", "drink", "drive", "pour", "sit", "sit talk", "sleep", "vote", "point down", "examine", "operate", "serve food", "shake hands"];

// Two points for each different word in the headline, one in the summary.
export const WORDS = {
  "football stadium": /\b(nfl|touchdown|quarterback|super bowl)\b/g, "soccer stadium": /\b(world cup|premier league|champions league|soccer)\b/g, "basketball arena": /\b(nba|wnba|basketball|arena)\b/g, "tennis court": /\b(tennis|wimbledon|grand slam)\b/g, "athletics track": /\b(runners?|running|sprint\w*|marathon|jog\w*|exercis\w*|workouts?|fitness|athletes?|olympic\w*|steps a day|walking)\b/g, "boxing ring": /\b(box(ing|er)|ufc|mma|heavyweight)\b/g, "race track": /\b(formula|f1|nascar|grand prix|race car)\b/g, "swimming pool": /\b(swim\w*|pools?|diving)\b/g, "ski slope": /\b(ski\w*|snowboard\w*|avalanche)\b/g, "locker room": /\b(teammates?|coach|injur\w*|strain\w*|sidelined|surgery)\b/g, "press room": /\b(sign\w*|contract|deal|transfer\w*|statement|announc\w*|press conference|interview)\b/g,
  street: /\b(cit(y|ies)|street\w*|pedestrian\w*|residents|downtown|tourists?|population|people)\b/g, apartment: /\b(homes?|hous(e|es|ing)|rents?|mortgages?|sleep\w*|streaming|tv|couch|famil(y|ies)|smartwatch\w*|insomnia)\b/g, supermarket: /\b(grocer\w*|supermarket\w*|food\w*|shopp\w*|retail\w*|stores?|egg|eggs|prices|inflation|snacks?|ultra-?processed|sugary?|consumers?|walmart|costco|target corp\w*|holiday sales|black friday)\b/g, school: /\b(schools?|students?|teachers?|classrooms?|universit\w*|colleges?|exams?|tuition)\b/g, "open-plan office": /\b(office|workers?|jobs?|hiring|layoffs?|employ\w*|startups?|remote work|unemployment|software)\b/g, airport: /\b(air(line|lines|port|ports|bus|craft|plane|planes)|flights?|boeing|passengers|travel\w*|pilots?)\b/g, "train station": /\b(trains?|rail\w*|subway|commut\w*|metro)\b/g, port: /\b(ports?|shipping|cargo|containers?|tariffs?|exports?|imports?|trade|cruise|ships?|supply chain)\b/g, motorway: /\b(cars?|vehicles?|traffic|highways?|drivers?|driving|roads?|tesla|ev|evs|trucks?|gasoline|gas prices)\b/g, [OPEN]: /$^/g,
  "trading floor": /\b(stocks?|shares?|wall street|nasdaq|dow|s&p|market\w*|investors?|trad(er|ers|ing)|ipo|earnings|bonds?)\b/g, "bank vault": /\b(banks?|banking|gold|fed|federal reserve|interest rates?|savings|reserves|loans?|debt|bitcoin|crypto\w*|billionaires?|fortune|jackpot|lottery)\b/g, "factory line": /\b(factor(y|ies)|manufactur\w*|plants?|production|assembl\w*|automak\w*|carmak\w*|machines?)\b/g, warehouse: /\b(warehouses?|amazon|deliver\w*|packages?|parcels?|logistics|online|orders?|e-commerce)\b/g, "oil rig": /\b(oil|crude|opec|gas|petrol\w*|drill\w*|exxon\w*|chevron|barrels?|offshore)\b/g, "construction site": /\b(construct\w*|build(ing|ers?|s)?|bridges?|skyscrapers?|towers?|infrastructure|homebuild\w*|tallest)\b/g,
  "server room": /\b(ai|artificial intelligence|data cent(er|re)s?|cloud|servers?|hack\w*|cyber\w*|breach\w*|nvidia|chatbots?|openai|microsoft|google|outage|passwords?)\b/g, "inside a chip": /\b(chips?|chipmak\w*|semiconductors?|processors?|nvidia|intel|amd|tsmc|transistors?)\b/g, "robot lab": /\b(robots?|robotics?|humanoids?|automation)\b/g, "phone interior": /\b((smart)?phones?|iphones?|apple|samsung|batter(y|ies)|gadgets?|wearables?|devices?)\b/g, "power station": /\b(power (plants?|stations?|grid)|electric(ity)?|nuclear|reactors?|grid|blackouts?|utilit(y|ies)|energy)\b/g, "wind and solar farm": /\b(wind (farms?|power|turbines?)|turbines?|solar|renewables?|clean energy|green energy)\b/g,
  "launch pad": /\b(rockets?|launch(es|ed|ing)?|starship|falcon|spacex|boosters?|liftoff|blue origin|artemis|new glenn)\b/g, orbit: /\b(orbit\w*|satellites?|space station|iss|astronauts?|starlink|spacewalk\w*|telescopes?)\b/g, moon: /\b(moon|lunar|artemis)\b/g, mars: /\b(mars|martian|rovers?)\b/g, "deep space": /\b(galax(y|ies)|black holes?|stars?|planets?|exoplanets?|asteroids?|comets?|universe|telescopes?|webb|hubble|solar system)\b/g, "research lab": /\b(research\w*|scientists?|stud(y|ies)|trials?|drugs?|vaccines?|labs?|pharma\w*|biotech|gene\w*|experiment\w*|medicines?|discover\w*)\b/g, "ocean floor": /\b(oceans?|sea|seas|deep-sea|reefs?|corals?|whales?|sharks?|shipwrecks?|underwater|marine|submarines?|titanic)\b/g, volcano: /\b(volcan\w*|lava|erupt\w*|magma)\b/g, arctic: /\b(arctic|antarctic\w*|ice|glaciers?|polar|greenland|penguins?|icebergs?)\b/g, rainforest: /\b(rainforests?|jungle|amazon rainforest|species|forests?|wildlife|frogs?|birds?|trees?|deforest\w*)\b/g, desert: /\b(deserts?|heat ?waves?|heat|drought|hottest|sahara|sand|temperatures?)\b/g, "storm sky": /\b(storms?|hurricanes?|tornado\w*|lightning|typhoons?|cyclones?|blizzards?|weather|rain\w*|floods?)\b/g,
  "hospital room": /\b(hospitals?|patients?|doctors?|health|disease\w*|illness|virus|flu|covid|infect\w*|symptoms?|diagnos\w*|nurses?|cancer|treatments?|medicare|insur(ance|ers?))\b/g, "operating theatre": /\b(surger(y|ies)|surgeons?|transplant\w*|operation|implants?)\b/g, "inside a blood vessel": /\b(blood\w*|arter(y|ies)|clots?|strokes?|cholesterol)\b/g, heart: /\b(hearts?|cardiac|cardio\w*|heartbeats?|palpitations?)\b/g, lungs: /\b(lungs?|breath\w*|asthma|pneumonia|vap(e|ing)|smok\w*)\b/g, brain: /\b(brains?|alzheimer\w*|dementia|memory|neuro\w*|concussion\w*)\b/g, stomach: /\b(stomach\w*|gut|digest\w*|ozempic|wegovy|weight.loss|appetite|obesity)\b/g, "cell level": /\b(cells?|dna|gene|genes|genetic\w*|immune|bacteria|tumou?rs?)\b/g,
  "3D globe": /\b(world|global|countries|international|planet|climate|nations)\b/g, "flat map table": /\b(maps?|borders?|routes?|region\w*|canal|strait|territor\w*)\b/g, parliament: /\b(parliament|congress|senate|lawmakers?|bill|law|budget|government|shutdown|tax|taxes)\b/g, courtroom: /\b(courts?|judges?|rul(ed|ing)|supreme court|antitrust|fine|fined|settlement)\b/g, "summit table": /\b(summit|leaders|agreement|treaty|talks|negotiat\w*|g7|g20|un|nato)\b/g, "polling station": /\b(vot(e|es|ers|ing)|elections?|ballots?|polls?|referendum)\b/g,
};
for (const k of Object.keys(CATALOG.sets)) if (!WORDS[k]) throw new Error("cast.mjs: no words for the set " + k);
for (const k of Object.keys(WORDS)) if (!CATALOG.sets[k]) throw new Error("cast.mjs: there is no set called " + k);

/** "group:money" → its sets. */
export const expand = (list) => [...new Set((list || []).flatMap((x) => (x.startsWith("group:") ? Object.keys(CATALOG.sets).filter((k) => CATALOG.sets[k].group === x.slice(6) && k !== OPEN) : [x])))];
const hits = (re, text) => new Set(String(text || "").toLowerCase().match(re) || []).size;

/** → { place, light, outfit, show, shots, organ, only } for one story, or null.
 *  `not`: sets the other videos of that day have; if nothing else fits the
 *  story, there is no cast ({ taken: the set it needs }). */
export function castOf(t, story, got = {}, not = []) {
  const S = t.sets; if (!S) return null; const all = expand(S.story), show = S.show || {}, free = (k) => !not.includes(k); let best = "", top = 0; const fixed = S.by && S.by[got.place];
  if (show.place && !free(show.place)) return { taken: show.place };
  if (fixed) { if (!free(fixed)) return { taken: fixed }; best = fixed; }
  for (const k of all) { if (k === show.place || !free(k) && !S.only) continue; const n = 2 * hits(WORDS[k], story.headline) + hits(WORDS[k], story.description); if (n > top) { top = n; if (!fixed) best = k; } }
  if (!best) { if (!free(S.default) && !S.only) return { taken: S.default }; best = S.default; }
  const own = CATALOG.sets[best].outfit;
  return { place: best, light: S.light || "night", outfit: SUIT.includes(best) || CATALOG.sets[best].group === "sports" && !S.only ? own : S.outfit || (S.only ? "" : own), show: show.place || "", shots: show.shots || [], organ: (S.organ || {})[got.organ] || "", only: S.only || "", words: top };
}

const KIND = { space: "science", nature: "science", science: "science", tech: "tech", money: "money", health: "health", world: "world" };
const FEED = { sports: "sports", finance: "money", geopolitics: "world" };
/** What a video is, for "different every time": its template, category and main
 *  sets. A sports story or a sports template is always "sports". The general
 *  templates (scale, crowd) take the category of the set their story needs. */
export function aboutOf(t, story, cast, pitch = "") {
  const group = cast && CATALOG.sets[cast.place] && CATALOG.sets[cast.place].group, category = t.group === "sports" || story.category === "sports" || group === "sports" ? "sports" : t.group !== "universal" ? t.group : (cast && cast.words && KIND[group]) || FEED[story.category] || "world";
  return { template: t.id, category, sets: cast && !cast.only ? [cast.place, cast.show].filter(Boolean) : [pitch || "pitch"] };
}
/** Why a video can't be shown on the same day as those in `not`, or "". */
export const clash = (a, not) => (not.templates.includes(a.template) ? "the template " + a.template : not.categories.includes(a.category) ? "the category " + a.category : a.sets.find((s) => not.sets.includes(s)) ? "the set " + a.sets.find((s) => not.sets.includes(s)) : "");

/** What a people shot does in a set: a movement that belongs there. */
export function moveFor(place, was, n, line = {}) {
  if (line.headline && place === "courtroom") return "sit talk"; const M = CATALOG.sets[place].moves, stuck = STUCK.includes(place); if (stuck) return M[(was === "stand" ? n + 1 : n) % M.length];      // sitting, floating, on skis
  if (SEATED.includes(place)) return line.headline ? "sit talk" : "sit";
  const want = PEOPLE[was]; if (want) { const w = want[n % want.length]; if (w !== "walk" || M.includes("walk")) return w; }
  if (line.headline) return "talk"; if (line.delivery === "slow") return "look up";
  const calm = M.filter((m) => !["walk", "run", "jog", "shocked", "celebrate", "limp", "fall", "jump", "kick", "throw", "wave", "serve", "shoot", "box", ...PROPS].includes(m)); if (!calm.includes("stand")) calm.push("stand"); return calm[n % calm.length];
}

if (import.meta.url === "file://" + process.argv[1]) {
  const { TEMPLATES } = await import("./registry.mjs"); const headline = process.argv.slice(2).join(" ");
  for (const t of Object.values(TEMPLATES)) { const c = castOf(t, { headline }); if (c) console.log(t.id.padEnd(15), (c.place + (c.words ? "" : " (default)")).padEnd(34), c.light.padEnd(6), c.outfit || "(its own clothes)", c.show ? "| then: " + c.show : "", c.only ? "| only the headline line" : ""); }
}
