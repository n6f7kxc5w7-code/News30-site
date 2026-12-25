// scripts/story3d/sound.mjs
// Everything you hear except the voice, and the final mix.
//   music   synthesised here, tense, different for every story (the story
//           id picks key, tempo, chords, pattern and timbre). It builds up
//           to the injury, stops, and opens up again for the ending.
//   sfx     CC0 recordings from assets/sfx/ (see CREDITS.md there), cued
//           from the shot plan: feet on the ground, the tear on its word.
//   mix     music sits UNDER dB (15 on slow lines, 12 while it builds up)
//            below the voice while it speaks; the
//           whole mix is brought to LUFS / PEAK and measured again.
import fs from "fs/promises";
import path from "path";
import { execFile } from "child_process";
import { promisify } from "util";
import { createRequire } from "module";
import { fileURLToPath } from "url";
import { punchAt, templateOf, BLOCKS } from "./library.mjs";

const exec = promisify(execFile);
const ffmpeg = createRequire(import.meta.url)("ffmpeg-static");
const DIR = fileURLToPath(new URL("../../assets/sfx/", import.meta.url));
const RATE = 44100;
export const LUFS = -14, PEAK = -1, UNDER = 13.5, GAP_LIFT = 5;
const LEVEL = { slow: -1.5, whisper: -1.5, build: 1.5 };      // music, dB against UNDER

/* ── the pack: peak = level in dBFS, sync = seconds into the file that
      must land on the cue ── */
const feet = (k) => ({ files: [1, 2, 3, 4].map((n) => `footstep-${k}-${n}.mp3`), peak: -17 });
export const PACK = {
  tear: { files: ["tear.flac"], peak: -9, sync: 0.40 }, snap: { files: ["snap.mp3"], peak: -8, sync: 0.15 },
  impact: { files: ["impact-deep.flac"], peak: -6 }, thud: { files: ["impact-body.flac"], peak: -13 }, boom: { files: ["boom.flac"], peak: -11 },
  heartbeat: { files: ["heartbeat.mp3"], peak: -13 }, crowd: { files: ["crowd.mp3"], peak: -27, loop: true },
  whoosh: { files: ["whoosh-1.flac", "whoosh-2.flac"], peak: -19, sync: 0.12 }, slowdown: { files: ["whoosh-slow.flac"], peak: -16, sync: 0.42 },
  riser: { files: ["riser.flac"], peak: -15, sync: 1.96 }, ding: { files: ["ding.flac"], peak: -17 },
  step1: { files: ["step-1.flac"], peak: -18 }, step2: { files: ["step-2.flac"], peak: -18 }, step3: { files: ["step-3.flac"], peak: -18 },
  grass: feet("grass"), wood: feet("wood"), concrete: feet("concrete"), carpet: { ...feet("carpet"), peak: -20 },
};
const GROUND = { football: "grass", soccer: "grass", baseball: "grass", basketball: "wood", athletics: "concrete", office: "carpet", clinic: "wood", open: "concrete" };
// Same numbers as motion.py: strides per second, and the point in the
// stride where each injury happens.
const RUN = 1.75, WALK = 0.92, AT = { hamstring: .875, quadriceps: .40, groin: .55, calf: .15, achilles: .16, knee: .07, acl: .07, ankle: .07, concussion: .07 };

/** Moments the feet land, in seconds from the start of a shot. */
export function footfalls(kind, seconds, target) {
  if (kind === "feet") return [+(seconds * .22).toFixed(3)]; const phase = kind === "sprint" || kind === "engine" ? (t) => .30 + RUN * t * (kind === "engine" ? .5 : 1) : ["walk", "among"].includes(kind) ? (t) => WALK * t : null; const out = [];
  let p = kind === "pullup" ? AT[target] ?? .875 : 0; const dt = 1 / 240, sm = (x) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
  for (let t = 0; t < seconds; t += dt) {
    let a, b; if (phase) { a = phase(t); b = phase(t + dt); } else if (kind === "pullup") { a = p; b = p += RUN * .8 * (1 - sm((t - .35) / 1.75)) * dt; } else break;
    if (Math.floor(b * 2) > Math.floor(a * 2)) out.push(+t.toFixed(3));
  }
  return out;
}

/** Shot plan → [{ t, name, gain (dB), len }] */
export function cues(tl) {
  const F = tl.fps, S = tl.shots.map((s) => (s.was ? { ...s, kind: s.was } : s)), out = [], add = (t, name, gain = 0, len) => t > -1.9 && t < tl.seconds && out.push({ t: +t.toFixed(3), name, gain, len });
  const at = (s) => s.frame0 / F, dur = (s) => s.frames / F; const hitShot = S.find((s) => BLOCKS[s.kind].moment), own = templateOf(tl.topic).sfx; const I = tl.impact >= 0 && tl.lines[tl.impact] ? tl.impact : -1, hit = I >= 0 ? tl.lines[I].at + .01 : hitShot ? at(hitShot) + (hitShot.hit ?? .18) * dur(hitShot) : null, hush = I > 0 ? tl.lines[I - 1].at + tl.lines[I - 1].dur + .03 : hit;
  const place = [tl.place, tl.look].find((p) => GROUND[p]), ground = GROUND[place] || "concrete", end = S.at(-1);
  if (GROUND[place] && !["office", "clinic", "open"].includes(place) && templateOf(tl.topic).environments.includes("stadium")) { const stop = hit ?? at(end); // The stadium is far away while we are inside the body, and holds its breath.
    const quiet = S.find((s) => s.set === "lab"), q = Math.min(stop, quiet ? at(quiet) : stop); add(0, "crowd", 2, q + .3); if (hush - q > 1) add(q, "crowd", -8, hush - q); add(stop + .5, "crowd", -9, at(end) - stop - .5); for (const s of S) if (s.kind === "fans") add(at(s), "crowd", 5, dur(s) + .3); }
  let step = 0;
  S.forEach((s, i) => {
    const p = S[i - 1], t = at(s), fresh = !p || p.kind !== s.kind;
    for (const f of footfalls(s.kind, dur(s), tl.target)) add(t + f, ground, s.kind === "feet" ? 5 : s.kind === "pullup" ? -2 : (step++ % 2) * -1.5);
    if (s.kind === "slow" && fresh) add(t + .1, "slowdown"); if (s.emerge) { add(t - .28, "slowdown", 2); add(t, "boom", -5); } else if (s.wipe) add(t + .15, "riser", -6); else if (s.whip) add(t + .05, "whoosh", 3); else if (p && fresh && s.kind !== "slow" && !["end", "recovery", "figures", "rise", "many", "cash", "versus"].includes(s.kind) && !BLOCKS[s.kind].moment) add(t, "whoosh");
    // What this template adds: a sound so many seconds into a shot, at a part of it, or from the hit on.
    for (const c of own) if (c.shot === s.kind && (fresh || c.hit)) add(t + (c.hit ? (s.hit ?? .12) * dur(s) + (c.at || 0) : c.part ? Math.min(dur(s), c.within || 99) * c.part : c.at || 0), c.play, c.gain || 0);
    // The hit lands at motion.HIT; big things and big numbers build up.
    if (s.kind === "clash") { const h = t + .46 * dur(s); add(t + .1, "slowdown", -3); add(h, "riser", -4); add(h, "impact", -1); add(h + .02, "thud", 2); }
    if (s.kind === "cash" && fresh) { const n = S.slice(i).findIndex((q) => q.kind !== "cash"), all = S.slice(i, n < 0 ? undefined : i + n).reduce((m, q) => m + dur(q), 0); for (let k = 0; k < all / .16; k++) add(t + .1 + k * .16, k % 3 ? "carpet" : "thud", k % 3 ? 2 : -9); }
    if (s.kind === "many" && fresh && !s.full) { const all = S.filter((q) => q.kind === "many" && !q.full).reduce((n, q) => n + dur(q), 0); add(t + all * .87, "riser", -2); add(t + all * .87, "boom", 1); for (let k = 0; k < 12; k++) add(t + all * .87 * Math.sqrt((k + 1) / 13), "step" + (1 + (k % 3)), -6); }
    if (["scan", "organ", "trouble", "flow", "engine"].includes(s.kind)) for (let b = t + .3; b < t + dur(s) - .3; b += s.kind === "trouble" ? .8 : 1.15) add(b, "heartbeat", s.kind === "trouble" ? -2 : -5);
    if (s.kind === "down" && fresh) for (let b = t + .3; b < t + Math.min(dur(s), 2.6); b += 1.3) add(b, "heartbeat", -7);
    if (s.kind === "feet") add(t + .22 * dur(s), "thud", 1);
    if (["slow", "xray"].includes(s.kind) && (hit === null || t < hit)) for (let b = t + .25; b < Math.min(t + dur(s), hit ? hush - .1 : 1e9); b += 1.15) add(b, "heartbeat", -3);
    if (s.kind === "hold" && fresh) for (let b = t + .3; b < t + Math.min(dur(s), 2.6); b += 1.3) add(b, "heartbeat", -7);
    if (s.run && s.run[0] === 0) (tl.card.rows || []).forEach((_, n, a) => { const c = S.filter((q) => q.run), k = c.filter((q) => Math.floor((q.run[0] * a.length) / q.run[1]) <= n).pop() || c[0], first = Math.floor((k.run[0] * a.length) / k.run[1]); add(at(k) + .15 + (n - first) * .45, "step" + Math.min(3, n + 1)); });
  });
  // Every punch word gets its hit, exactly on the word.
  tl.lines.forEach((l, i) => { if (l.delivery === "punch" && i !== I) { const t = punchAt(l, i, tl.words); add(t, "impact", -3); add(t, "boom", -3); } });
  if (hit !== null && !hitShot) { add(hush, "riser"); add(hit, "impact", 1); add(hit, "boom", 1); }
  if (hit !== null && hitShot) { add(hush, "riser"); if (hitShot.kind === "injury") { add(hit, "tear"); add(hit + .02, "snap"); } add(hit, "impact"); const pull = S.find((s) => s.kind === "pullup"); if (pull) add(at(pull) + .12, "thud"); }
  // The music builds to the big moment and opens up after it.
  const peak = hush ?? (() => { const s = S.find((q) => q.kind === "rise") || S.filter((q) => q.kind === "many" && !q.full).pop() || S.find((q) => q.kind === "trouble" || q.kind === "versus"); return s ? at(s) + dur(s) * .8 : null; })();
  return { list: out.sort((a, b) => a.t - b.t), hit: peak, rest: hit === null ? null : Math.max(hit + 1.0, peak + 1.1) };
}

/* ── music ── */
const hash = (s) => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const hz = (n) => 440 * 2 ** ((n - 69) / 12);
// Chords as [root offset, third]: all minor-key, all uneasy.
const TENSE = [[[0, 3], [0, 3], [8, 4], [7, 4]], [[0, 3], [1, 4], [0, 3], [10, 3]], [[0, 3], [8, 4], [5, 3], [7, 4]], [[0, 3], [5, 3], [8, 4], [1, 4]], [[0, 3], [10, 4], [8, 4], [7, 4]]];
const OPEN = [[[8, 4], [10, 4], [0, 3], [3, 4]], [[3, 4], [10, 4], [8, 4], [0, 3]], [[5, 3], [8, 4], [3, 4], [10, 4]]];
const STEPS = [[0, 7, 12, 7, 0, 7, 15, 7], [0, 0, 12, 0, 0, 7, 0, 12], [0, 12, 7, 12, 3, 12, 7, 12], [0, null, 7, 0, null, 7, 12, null], [12, 7, 3, 7, 12, 7, 3, 0], [0, 7, 0, null, 12, 0, 7, null]];

export function recipe(id) {
  const r = rng(hash(id)), pick = (a) => a[Math.floor(r() * a.length)];
  return { root: 38 + Math.floor(r() * 10), bpm: 92 + Math.floor(r() * 27), tense: pick(TENSE), open: pick(OPEN), steps: pick(STEPS), timbre: pick(["pluck", "strings", "glass"]), kick: pick([[0, .5], [0, 1.5], [0, .75, 2]]), tick: pick([.5, .25]), seed: hash(id + "#") };
}

/** → { L, R } at full, unducked level */
export function music(id, seconds, hit, endAt, back) {
  const m = recipe(id), n = Math.ceil(seconds * RATE), L = new Float32Array(n), R = new Float32Array(n), beat = 60 / m.bpm, bar = 4 * beat, noise = rng(m.seed), jitter = rng(m.seed + 1);
  const H = hit ?? endAt * .55, rest = back ?? H + Math.max(1.1, 2 * beat);
  const note = (t0, len, f, g, { harm = [1], dec = 0, att = .005, pan = 0, vib = 0 } = {}) => {
    const a = Math.max(0, Math.floor(t0 * RATE)), b = Math.min(n, Math.floor((t0 + len) * RATE)), l = g * Math.min(1, 1 - pan), r = g * Math.min(1, 1 + pan), w = 2 * Math.PI * f / RATE;
    for (let i = a; i < b; i++) { const t = (i - a) / RATE, left = len - t; let v = 0; for (let h = 0; h < harm.length; h++) if (f * (h + 1) < 9000) v += harm[h] * Math.exp(-dec * h * .55 * t) * Math.sin(w * (h + 1) * (i - a) + (vib ? vib * Math.sin(2 * Math.PI * 5.1 * t) * (h + 1) : 0)); v *= Math.min(1, t / att) * Math.min(1, left / .03) * Math.exp(-dec * t); L[i] += v * l; R[i] += v * r; }
  };
  const TIMBRE = { pluck: { harm: [1, .5, .32, .2, .12, .07], dec: 7 }, strings: { harm: [1, .6, .5, .34, .26, .18, .12], dec: 4.5, att: .018 }, glass: { harm: [1, .08, .4, .04, .16], dec: 6 } }[m.timbre];
  const cut = (t) => t >= H - .02 && t < rest;                 // silence after the tear
  for (let k = 0, t = 0; t < seconds; k++, t = k * bar) {
    const after = t + bar * .5 >= rest, prog = after ? m.open : m.tense, [o, third] = prog[k % 4], root = m.root + o, power = after ? .62 : .55 + .45 * Math.min(1, t / Math.max(1, H));
    for (const [semi, g, pan] of [[0, .30, 0], [7, .17, -.4], [12, .13, .4], [12 + third, after ? .12 : .08, .15]]) { const s = Math.max(t, t < H && t + bar > H ? t : t < rest ? rest : t), stop = t < H ? Math.min(t + bar, H) : t + bar; if (stop - s > .1) note(s, stop - s + (stop === H ? 0 : .02), hz(root + semi), g * power, { harm: [1, .35, .22, .1], att: .22, pan, vib: .05 }); }
    for (let e = 0; e < 8; e++) { const s = t + e * beat / 2 + jitter() * .004, st = m.steps[e]; if (st === null || cut(s) || s > endAt) continue; const up = !after && s > H * .6 ? 12 : 0; note(s, beat * .9, hz(root + 24 + (st === 3 || st === 15 ? st - 3 + third : st) + up), .17 * power * (e % 2 ? .75 : 1), { ...TIMBRE, pan: e % 2 ? .35 : -.35 }); }
    for (const q of m.kick) for (const h of [0, 2]) { const s = t + (q + h) * beat; if (q + h >= 4 || cut(s) || s > endAt) continue; const a = Math.floor(s * RATE); for (let i = 0; i < RATE * .28 && a + i < n; i++) { const x = i / RATE, v = .55 * power * Math.sin(2 * Math.PI * (46 * x + 2.2 * (1 - Math.exp(-x * 32)))) * Math.exp(-x * 13); L[a + i] += v; R[a + i] += v; } }
    if (!after) for (let s = t; s < t + bar; s += m.tick * beat) { if (cut(s)) continue; const a = Math.floor(s * RATE); let last = 0; for (let i = 0; i < 1300 && a + i < n; i++) { const w = noise() * 2 - 1, v = (w - last) * .035 * power * Math.exp(-i / 190); last = w; L[a + i] += v * .8; R[a + i] += v * 1.2; } }
  }
  // Rising semitone cluster in the last seconds before the tear.
  const c0 = Math.max(0, H - 4), a = Math.floor(c0 * RATE), b = Math.min(n, Math.floor(H * RATE)); let ph = 0, ph2 = 0; for (let i = a; i < b; i++) { const u = (i - a) / (b - a), f = hz(m.root + 36 + 5 * u * u); ph += 2 * Math.PI * f / RATE; ph2 += 2 * Math.PI * f * 1.0595 / RATE; const v = .10 * u * u * (Math.sin(ph) + Math.sin(ph2)) * (.7 + .3 * Math.sin(2 * Math.PI * (6 + 5 * u) * i / RATE)); L[i] += v; R[i] += v * .9; }
  for (const [s, g] of [[0, .3], [7, .2], [12, .2], [16, .16], [19, .1]]) note(endAt, seconds - endAt, hz(m.root + 3 + 12 + s), g, { harm: [1, .4, .2, .1], att: .02, dec: .8, pan: (s % 5 - 2) / 6 });
  const fade = (i) => Math.min(1, i / (.4 * RATE), (n - i) / (.7 * RATE)); for (let i = 0; i < n; i++) { L[i] = Math.tanh(L[i] * .8) * fade(i); R[i] = Math.tanh(R[i] * .8) * fade(i); }
  return { L, R };
}

/* ── files and measuring ── */
export async function writeWav(file, { L, R }) {
  const n = L.length, d = Buffer.alloc(44 + n * 8); d.write("RIFF", 0); d.writeUInt32LE(36 + n * 8, 4); d.write("WAVEfmt ", 8); d.writeUInt32LE(16, 16); d.writeUInt16LE(3, 20); d.writeUInt16LE(2, 22); d.writeUInt32LE(RATE, 24); d.writeUInt32LE(RATE * 8, 28); d.writeUInt16LE(8, 32); d.writeUInt16LE(32, 34); d.write("data", 36); d.writeUInt32LE(n * 8, 40);
  for (let i = 0; i < n; i++) { d.writeFloatLE(L[i], 44 + i * 8); d.writeFloatLE(R[i], 48 + i * 8); } await fs.writeFile(file, d);
}
export async function decode(file, filter) {
  const { stdout } = await exec(ffmpeg, ["-v", "error", "-i", file, ...(filter ? ["-af", filter] : []), "-f", "f32le", "-ac", "2", "-ar", String(RATE), "-"], { encoding: "buffer", maxBuffer: 1 << 28 });
  const x = new Float32Array(stdout.buffer.slice(stdout.byteOffset, stdout.byteOffset + stdout.length - (stdout.length % 8))), n = x.length / 2, L = new Float32Array(n), R = new Float32Array(n); for (let i = 0; i < n; i++) { L[i] = x[2 * i]; R[i] = x[2 * i + 1]; } return { L, R };
}
/** Integrated loudness (LUFS) and true peak (dBTP) */
export async function loudness(file) {
  const { stderr } = await exec(ffmpeg, ["-hide_banner", "-nostats", "-i", file, "-af", "ebur128=peak=true", "-f", "null", "-"], { maxBuffer: 1 << 26 }); const t = stderr.slice(stderr.lastIndexOf("Summary:"));
  const i = Number((t.match(/I:\s+(-?[\d.]+|-inf) LUFS/) || [])[1]), p = Number((t.match(/Peak:\s+(-?[\d.]+|-?inf) dBFS/) || [])[1]); if (!Number.isFinite(i) || !Number.isFinite(p)) throw new Error("could not measure the loudness of " + path.basename(file)); return { i, p };
}
const db = (x) => 10 ** (x / 20);

async function sfxStem(list, seconds) {
  const n = Math.ceil(seconds * RATE), L = new Float32Array(n), R = new Float32Array(n), cache = {}, turn = {};
  for (const c of list) {
    const p = PACK[c.name]; if (!p) throw new Error("unknown sound: " + c.name); const k = (turn[c.name] = (turn[c.name] ?? -1) + 1) % p.files.length, f = p.files[k];
    const s = (cache[f] ??= await decode(path.join(DIR, f)).then((s) => { let m = 0; for (const ch of [s.L, s.R]) for (const v of ch) m = Math.max(m, Math.abs(v)); return { ...s, k: 1 / m }; }));
    const g = s.k * db(p.peak + c.gain), a = Math.round((c.t - (p.sync || 0)) * RATE), len = p.loop ? Math.round(c.len * RATE) : s.L.length;
    // Loops fade in and out; and overlap themselves so the seam is not heard.
    const seam = RATE, span = s.L.length - seam; for (let i = 0; i < len; i++) { const o = a + i; if (o < 0 || o >= n) continue; let l, r; if (p.loop) { const q = i % span, w = q < seam && i >= span ? q / seam : 1; l = s.L[q] * w + (w < 1 ? s.L[q + span] * (1 - w) : 0); r = s.R[q] * w + (w < 1 ? s.R[q + span] * (1 - w) : 0); const e = Math.min(1, i / (.5 * RATE), (len - i) / (.35 * RATE)); l *= e; r *= e; } else { l = s.L[i]; r = s.R[i]; } L[o] += l * g; R[o] += r * g; }
  }
  return { L, R };
}

/**
 * voice: the finished narration track (starts at 0, as long as the video)
 * speech: [[from, to]] in seconds. → m4a at out, and what was measured
 */
export async function mix({ tl, voice, speech, out, work }) {
  const f = (n) => path.join(work, n), { list, hit, rest } = cues(tl), endAt = tl.shots.at(-1).frame0 / tl.fps;
  await exec(ffmpeg, ["-y", "-v", "error", "-i", voice, "-af", "aformat=channel_layouts=stereo,apad", "-ar", String(RATE), "-t", String(tl.seconds), "-c:a", "pcm_f32le", f("v0.wav")]);
  const v = await loudness(f("v0.wav")), vg = db(-16 - v.i), V = await decode(f("v0.wav"));
  const M = music(tl.story.id, tl.seconds, hit, endAt, rest); await writeWav(f("m0.wav"), M); const mg = db(-16 - UNDER - (await loudness(f("m0.wav"))).i);
  const X = await sfxStem(list, tl.seconds), n = Math.min(V.L.length, M.L.length), L = new Float32Array(n), R = new Float32Array(n), lift = db(GAP_LIFT); let g = lift, si = 0; const duck = new Float32Array(n);
  for (let i = 0; i < n; i++) { const t = i / RATE; while (si < speech.length - 1 && t > speech[si][1] + .12) si++; const talking = t > speech[si][0] - .18 && t < speech[si][1] + .12; const want = (talking ? 1 : lift) * db(LEVEL[(tl.lines[si] || {}).delivery] || 0); g += (want - g) * (talking ? 1 / (.05 * RATE) : 1 / (.22 * RATE)); duck[i] = g * mg; L[i] = V.L[i] * vg + M.L[i] * duck[i] + X.L[i]; R[i] = V.R[i] * vg + M.R[i] * duck[i] + X.R[i]; }
  await writeWav(f("mix.wav"), { L, R });
  // To the target loudness, with a true-peak limiter; measured after the
  // AAC encode, because encoding can push peaks up.
  let gain = LUFS - (await loudness(f("mix.wav"))).i, limit = PEAK - .6, r;
  for (let k = 0; k < 6; k++) {
    await exec(ffmpeg, ["-y", "-v", "error", "-i", f("mix.wav"), "-af", `volume=${gain.toFixed(2)}dB,aresample=176400,alimiter=limit=${db(limit).toFixed(4)}:attack=3:release=60:level=disabled,aresample=${RATE}`, "-c:a", "aac", "-b:a", "192k", "-t", String(tl.seconds), out]);
    r = await loudness(out); if (Math.abs(r.i - LUFS) <= .3 && r.p <= PEAK) break; if (Math.abs(r.i - LUFS) > .3) gain += LUFS - r.i; if (r.p > PEAK) limit -= r.p - PEAK + .1;
  }
  if (Math.abs(r.i - LUFS) > 1 || r.p > PEAK) throw new Error(`the mix misses its target: ${r.i} LUFS, ${r.p} dBTP`);
  // Check the ducking on the real signals: energy while the voice speaks.
  let ev = 0, em = 0, c = 0; for (const [a, b] of speech) for (let i = Math.floor(a * RATE); i < Math.min(n, b * RATE); i++) { ev += (V.L[i] * vg) ** 2; em += (M.L[i] * duck[i]) ** 2; c++; }
  return { lufs: r.i, peak: r.p, musicUnderVoice: +(10 * Math.log10(ev / em)).toFixed(1), cues: list, recipe: recipe(tl.story.id) };
}
