// scripts/story3d/blocks.mjs
// The building blocks every template is put together from. A template file
// (templates/*.json) names them; library.mjs refuses a name that is not here.
// How each one looks is in Python (places, sets, shots, acts, organs …),
// overlay.html and sound.mjs.

import fs from "fs";

// The asset library (kit/): sets, props, outfits, movements and people, all
// by name. Written by `python -m kit.catalog`; see kit/README.md.
export const CATALOG = JSON.parse(fs.readFileSync(new URL("./kit/catalog.json", import.meta.url), "utf8"));

// Where it can happen. Two sets per video: a place, and the grid lab.
export const ENVIRONMENTS = {
  stadium: "a stadium at night for the sport of the story: crowd, floodlights, scoreboard, turf",
  track: "an athletics track at night", office: "a modern office with a big screen that shows a price line",
  city: "an open square at night with a city skyline: room for something huge or for thousands of people",
  clinic: "a calm, bright room", "grid lab": "the dark petrol room with the amber grid, for x-rays, close-ups and data", bloodstream: "inside a blood vessel",
  ...Object.fromEntries(Object.entries(CATALOG.sets).map(([k, v]) => [k, "library set (" + v.group + "): " + v.life.join(", ")])),
};
// What the place is called in places.py. "stadium" becomes the sport.
export const PLACE = { stadium: "", track: "athletics", office: "", city: "open", clinic: "clinic" };

// What can be written or drawn over the picture (overlay.html).
export const OVERLAYS = {
  label: "a name with a line to the glowing part", speed: "a speed meter", meter: "a round meter that fills up to one number from the sources", tension: "a heartbeat that climbs to the impact", slowmo: "the slow-motion mark",
  count: "a big number that counts up", versus: "the big number, and what it could buy", marks: "names on the things in a size comparison", recovery: "bars with healing times", figures: "two or three key figures", double: "double vision",
};
// How one shot can lead into the next, besides a hard cut.
export const TRANSITIONS = { dive: "through the skin: the camera flies into the body and comes out in the lab", wipe: "an x-ray line sweeps down the body", whip: "the camera whips in from the side" };

// Every shot: where it happens, its camera moves (the default order), and what
// the planner must know.
//   least    milliseconds of silence it needs after the words, to play out
//   once     at most one shot of this kind; later ones become `else`, or the template's plain shot
//   moment   the thing everything builds up to: once, later ones become `after`
//   busy     needs its own time: never entered with a whip
//   steady   as the impact: does not freeze or tilt
//   label    a name can point at something in it
//   strict   the frame must be good; no other shot can stand in for it
const lab = (cameras, o = {}) => ({ d3: true, set: "lab", cameras, ...o }), place = (cameras, o = {}) => ({ d3: true, set: "place", cameras, ...o });
export const BLOCKS = {
  // the match
  board: place(["push in", "close, from below"], { once: true, else: "fans", busy: true }), fans: place(["along the left stand", "along the right stand"]), feet: place(["ground level"]),
  sprint: place(["run-in", "alongside", "from behind", "low at the feet", "from above"]), slow: place(["half circle", "from the front, low", "from behind"], { ramp: true }),
  clash: place(["side, closing in"], { once: true, least: 500 }), pullup: place(["side", "front"], { once: true }), hold: place(["behind", "front"]), down: place(["side", "front, low"]),
  daze: place(["through his eyes", "through his eyes, looking up"]), spent: place(["side", "front, low"]),
  address: place(["behind the ball", "low beside the ball"]), windup: place(["side", "front, low"], { ramp: true }), strike: place(["side, close"], { moment: true, after: "flight" }), flight: place(["chasing the ball", "from the side", "from the target"], { busy: true }),
  // inside the body
  xray: lab(["orbit in", "orbit, closer", "tight", "the joint"], { label: true }), injury: lab(["push in"], { moment: true, after: "xray", label: true }), scan: lab(["half circle"], { label: true, wipes: true }), organ: lab(["slow orbit", "from above", "tight"], { label: true }), trouble: lab(["from above", "tight", "slow orbit"], { label: true }),
  jolt: lab(["side, tight"], { moment: true, after: "xray", label: true }), engine: lab(["orbit", "from the front", "low, from behind"], { label: true }), flow: place(["down the vessel"], { busy: true }),
  // people and rooms
  walk: place(["front", "side"]), screen: place(["over the shoulder", "over the other shoulder", "along the line", "the face"]), stand: place(["front", "side", "front, low"]), shock: place(["front", "behind"]), cheer: place(["front", "behind"]), slump: place(["behind", "front"]),
  // size and number
  meet: place(["behind, looking up", "low, looking up", "face"]), rise: place(["pull back"], { least: 600, busy: true }), compare: place(["side, far"], { least: 700, busy: true, steady: true }), around: place(["circle", "low circle"]),
  many: place(["pull back"], { least: 420, busy: true }), above: place(["high above"], { least: 420, busy: true, steady: true }), among: place(["front", "low"]),
  cash: place(["pull back", "along the pile"], { least: 420, busy: true }), rain: place(["front", "looking up"]), versus: lab(["pull back over the rows"], { least: 700, busy: true, steady: true, bare: true }),
  // the ball in the lab
  spin: lab(["slow orbit", "tight"], { label: true, bare: true }),
  // any set of the asset library: its three cameras, a movement from kit/moves.py
  scene: place(["camera 1", "camera 2", "camera 3"]),
  // data
  recovery: lab(["behind"], { least: 380, card: true, label: false }), figures: lab(["front"], { least: 380, card: true, bare: true }),
  end: { d3: false, set: "place", cameras: ["still"], busy: true },
};
