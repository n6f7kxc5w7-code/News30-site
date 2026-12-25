// scripts/story3d/narrate.mjs
// The voice, line by line. Every line of the script says how it is spoken
// (delivery), so each is its own Fish Audio take with its own speed and tone
// tag; they are brought to one level, get their gain, and are joined with
// exactly the pauses the script asks for. faster-whisper then finds the time
// of every word on the joined track. A line that is misread, too fast, too
// slow or has a hole in it is recorded again; the others are kept.
//
// Env: FISH_API_KEY, STORY_VOICE_ID (repository variable; the news voice
//      FISH_VOICE_ID is used with a warning when it is missing)
//      FISH_MODEL  optional, default the free model. A paid one needs API
//                  credit, which is checked before anything is generated.
//      VOICE_SPEED  optional, multiplies every speed below (default 1.0)
import fs from "fs/promises";
import path from "path";
import { execFile } from "child_process";
import { promisify } from "util";
import { createRequire } from "module";
import { fileURLToPath } from "url";
import { decode, writeWav } from "./sound.mjs";

const exec = promisify(execFile); const ffmpeg = createRequire(import.meta.url)("ffmpeg-static");
const log = (...a) => console.log("[story3d]", ...a);
export const MODEL = process.env.FISH_MODEL || "s2.1-pro-free"; const FREE = /-free$/.test(MODEL);
const USD_PER_BYTE = 15 / 1e6;                   // paid models: $15 per million UTF-8 bytes
const RATE = 44100;
export const outOfCredit = (why) => new Error(why + ". Top up at fish.audio, then the next run continues.");

// speed: how fast; gain: dB against a normal line; room: how much reverb;
// tag: tone, for Fish's S2 models, which read [square brackets] at the start
// of a sentence as a direction and don't say them.
export const VOICE = {
  hook: { speed: 1.05, gain: .5, room: .03, tag: "[urgent, gripping]" }, normal: { speed: 1.1, gain: 0, room: .03, tag: "" },
  build: { speed: 1.15, gain: .5, room: .03, tag: "[tense, faster and faster]" }, slow: { speed: .9, gain: 0, room: .07, tag: "[slow, suspenseful]" },
  punch: { speed: 1.0, gain: 2, room: .06, tag: "[intense]" }, whisper: { speed: .95, gain: -2, room: .13, tag: "[whispering]" }, outro: { speed: 1.05, gain: 0, room: .03, tag: "[confident, warm]" },
};
const OVERALL = Number(process.env.VOICE_SPEED || 1); if (!(OVERALL >= .8 && OVERALL <= 1.3)) throw new Error("VOICE_SPEED must be between 0.8 and 1.3");
export const speedOf = (l) => Math.round(VOICE[l.delivery].speed * OVERALL * 1000) / 1000;
const say = (t) => t.replace(/news30\.live/gi, "News thirty dot live");
const TAGS = /^s2/.test(MODEL);
/** What was said and how: a take is only used again when this is the same. */
export const says = (lines, speed = process.env.VOICE_SPEED || "1.0") => JSON.stringify([lines.map((l) => [l.text, l.delivery, l.pause_after_ms]), speed]);
export const spokenText = (l, tags = true) => (tags && TAGS && VOICE[l.delivery].tag ? VOICE[l.delivery].tag + " " : "") + say(l.text);

/** Is there enough Fish credit? Throws outOfCredit if not. Never prints
 *  the balance: these logs are public. */
export async function checkFish(chars = 900) {
  const r = await fetch("https://api.fish.audio/wallet/self/api-credit", { headers: { Authorization: "Bearer " + process.env.FISH_API_KEY }, signal: AbortSignal.timeout(20000) });
  if (r.status === 401 || r.status === 403) throw new Error("Fish Audio refused the API key (HTTP " + r.status + ")");
  if (FREE) { log("fish:", MODEL, "is the free model, no credit needed"); return; }
  if (!r.ok) throw new Error("could not read the Fish credit: HTTP " + r.status);
  const j = await r.json(), have = Number(j.available_credit ?? j.credit), need = chars * USD_PER_BYTE * 3; // room for 3 takes
  if (!(have >= need)) throw outOfCredit("not enough Fish Audio API credit for " + MODEL); log("fish: enough credit for", MODEL);
}

// The voice ID, also when the whole fish.audio/m/<id> link was pasted.
export const voiceId = (v) => { const t = String(v || "").trim(); return (t.match(/fish\.audio\/(?:[a-z-]+\/)?m\/([A-Za-z0-9_-]+)/i) || [])[1] || t; };

let bytes = 0; export const fishCost = () => ({ model: MODEL, bytes, usd: FREE ? 0 : bytes * USD_PER_BYTE });
// Since 25 December 2026 Fish's free model refuses a speaking speed, so the
// take comes at normal speed and is sped up or slowed down here, same pitch.
export async function tempo(mp3, file, speed) {
  await fs.writeFile(file + ".raw", mp3); await exec(ffmpeg, ["-y", "-v", "error", "-i", file + ".raw", "-af", "atempo=" + speed, "-c:a", "libmp3lame", "-b:a", "256k", file]); await fs.rm(file + ".raw");
}
async function take(text, file, speed) {
  const voice = voiceId(process.env.STORY_VOICE_ID) || voiceId(process.env.FISH_VOICE_ID); let err;
  for (let i = 0; i < 5; i++) {
    const r = await fetch("https://api.fish.audio/v1/tts", { method: "POST", signal: AbortSignal.timeout(180000), headers: { Authorization: "Bearer " + process.env.FISH_API_KEY, "Content-Type": "application/json", model: MODEL }, body: JSON.stringify({ text, reference_id: voice, format: "mp3", mp3_bitrate: 192, latency: "normal", language: "en", chunk_length: 300, temperature: 0.7, top_p: 0.7, ...(FREE ? {} : { prosody: { speed, volume: 0 } }) }) }).catch((e) => ({ ok: false, status: e.name }));
    if (r.ok) { const b = Buffer.from(await r.arrayBuffer()); bytes += Buffer.byteLength(text); if (b.length > 4000) return FREE && speed !== 1 ? tempo(b, file, speed) : fs.writeFile(file, b); err = "only " + b.length + " bytes"; }
    else { err = "HTTP " + r.status; if (r.status === 402) throw outOfCredit("Fish Audio is out of credit (402)"); if ([400, 401, 403, 404, 422].includes(r.status)) throw new Error("Fish Audio refused the request: " + err + " " + (await r.text()).slice(0, 200)); await new Promise((q) => setTimeout(q, 6000 * (i + 1))); }
  }
  if (/429/.test(err)) throw outOfCredit("Fish Audio's rate limit or fair-use limit is reached (429)"); throw new Error("Fish Audio failed: " + err);
}

/* ── match what whisper heard to the script ── */
const NUM = Object.fromEntries("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(" ").map((w, i) => [w, String(i)])); Object.assign(NUM, { thirty: "30", forty: "40", fifty: "50", sixty: "60", seventy: "70", eighty: "80", ninety: "90", hundred: "100" });
// "396", "5,000" and "9.6" as spoken, one word per part, so digits and
// number words match whichever way either side writes them.
const ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(" "), TENS = "- - twenty thirty forty fifty sixty seventy eighty ninety".split(" ");
const spell = (n) => { for (const [v, w] of [[1e12, "trillion"], [1e9, "billion"], [1e6, "million"], [1e3, "thousand"], [100, "hundred"]]) if (n >= v) return [...spell(Math.floor(n / v)), w, ...(n % v ? spell(n % v) : [])]; return n < 20 ? [ONES[n]] : [TENS[Math.floor(n / 10)], ...(n % 10 ? [ONES[n % 10]] : [])]; };
export const spoken = (p) => { const m = p.replace(/^[^\w]+|[^\w%]+$/g, "").match(/^(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?$/); if (!m) return [p]; const n = Number(m[1].replace(/,/g, "")); return n < 1e15 ? [...spell(n), ...(m[2] ? ["point", ...[...m[2]].map((d) => ONES[d])] : [])] : [p]; };
const key = (w) => { const k = w.toLowerCase().replace(/%/g, "percent").replace(/[^a-z0-9.]/g, "").replace(/^\.+|\.+$/g, ""); return NUM[k] || k; };
function close(a, b) { if (a === b) return 1; if (!a || !b) return 0; const n = a.length, m = b.length, d = Array.from({ length: n + 1 }, (_, i) => [i]); for (let j = 0; j <= m; j++) d[0][j] = j; for (let i = 1; i <= n; i++) for (let j = 1; j <= m; j++) d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] !== b[j - 1])); return 1 - d[n][m] / Math.max(n, m); }

/** → { words: [{ x, line, a, z }], matched (0-1), extra (0-1) } */
export function align(lines, raw) {
  // whisper sometimes cuts numbers in two: "5" ",000", "10" ".8"
  const heard = []; for (const h of raw) { const p = heard.at(-1); if (p && /\d$/.test(p.w) && /^[.,]\d/.test(h.w.trim())) { p.w += h.w.trim(); p.z = h.z; } else heard.push({ ...h }); }
  const want = []; lines.forEach((l, line) => l.text.split(/\s+/).forEach((x, i) => { const parts = say(x).split(/\s+|-/).filter((p) => /\w/.test(p)).flatMap(spoken); if (!parts.length) return; const w = { x, line, first: i === 0, a: null, z: null }; parts.forEach((p) => want.push({ k: key(p), w })); }));
  const got = heard.flatMap((h) => { const p = say(h.w).split(/-|\s+/).filter((q) => /\w|%/.test(q)).flatMap((q) => (/^\W*[\d.,]+%/.test(q) ? [...spoken(q.replace("%", "")), "percent"] : spoken(q))); return p.map((q, i) => ({ k: key(q), a: h.a + ((h.z - h.a) * i) / p.length, z: h.a + ((h.z - h.a) * (i + 1)) / p.length })); });
  const N = want.length, M = got.length, S = Array.from({ length: N + 1 }, () => new Float64Array(M + 1)), B = Array.from({ length: N + 1 }, () => new Uint8Array(M + 1));
  for (let i = 1; i <= N; i++) { S[i][0] = -i * .6; B[i][0] = 1; } for (let j = 1; j <= M; j++) { S[0][j] = -j * .6; B[0][j] = 2; }
  for (let i = 1; i <= N; i++) for (let j = 1; j <= M; j++) { const c = close(want[i - 1].k, got[j - 1].k), o = [S[i - 1][j - 1] + (c > .55 ? c : -1), S[i - 1][j] - .6, S[i][j - 1] - .6], b = o[0] >= o[1] && o[0] >= o[2] ? 0 : o[1] >= o[2] ? 1 : 2; S[i][j] = o[b]; B[i][j] = b; }
  let i = N, j = M, hits = 0, extra = 0; while (i || j) { const b = B[i][j]; if (b === 0 && i && j) { const c = close(want[i - 1].k, got[j - 1].k); if (c > .55) { hits++; want[i - 1].w.ok = true; const w = want[i - 1].w, g = got[j - 1]; w.a = w.a === null ? g.a : Math.min(w.a, g.a); w.z = w.z === null ? g.z : Math.max(w.z, g.z); } i--; j--; } else if (b === 1) i--; else { extra++; j--; } }
  const words = [...new Set(want.map((q) => q.w))];
  // Words whisper missed share the time between their neighbours.
  for (let a = 0; a < words.length; a++) if (words[a].a === null) { let b = a; while (b < words.length && words[b].a === null) b++; const t0 = a ? words[a - 1].z : 0, t1 = b < words.length ? words[b].a : (heard.at(-1)?.z ?? 0), n = b - a; for (let k = a; k < b; k++) { words[k].a = t0 + ((t1 - t0) * (k - a)) / n; words[k].z = t0 + ((t1 - t0) * (k - a + 1)) / n; } a = b; }
  for (let k = 1; k < words.length; k++) { words[k].a = Math.max(words[k].a, words[k - 1].a + .02); words[k].z = Math.max(words[k].z, words[k].a + .04); if (words[k - 1].z > words[k].a) words[k - 1].z = words[k].a; }
  return { words, matched: hits / N, extra: extra / Math.max(1, M) };
}

/* ── one line ── */
/** Cuts off the silence around a take and evens it out. → { x: samples,
 *  seconds, hole: longest silence inside } */
export async function clean(file) {
  const P = await decode(file, "highpass=f=75,acompressor=threshold=-22dB:ratio=2.5:attack=6:release=110"), n = P.L.length, hop = Math.round(.005 * RATE), env = new Float32Array(Math.ceil(n / hop)); let top = 0;
  for (let k = 0; k < env.length; k++) { let s = 0; for (let i = k * hop; i < Math.min(n, (k + 1) * hop); i++) s += ((P.L[i] + P.R[i]) / 2) ** 2; env[k] = Math.sqrt(s / hop); top = Math.max(top, env[k]); }
  const on = (k) => env[k] > top * .025; let a = 0, z = env.length - 1; while (a < z && !on(a)) a++; while (z > a && !on(z)) z--; let hole = 0; for (let k = a, run = 0; k <= z; k++) { run = on(k) ? 0 : run + 1; hole = Math.max(hole, run); }
  const from = Math.max(0, (a - 1) * hop), to = Math.min(n, (z + 3) * hop), x = new Float32Array(to - from), f1 = .003 * RATE, f2 = .012 * RATE; let e = 0, c = 0, m = 0;
  for (let i = 0; i < x.length; i++) { const v = ((P.L[from + i] + P.R[from + i]) / 2) * Math.min(1, i / f1, (x.length - i) / f2); x[i] = v; if (on(Math.min(env.length - 1, Math.floor((from + i) / hop)))) { e += v * v; c++; } m = Math.max(m, Math.abs(v)); }
  // The same loudness for every line, so the gains mean something.
  const g = c && m ? Math.min(.11 / Math.sqrt(e / c), .89 / m) : 0; for (let i = 0; i < x.length; i++) x[i] *= g; return { x, seconds: x.length / RATE, hole: hole * .005 };
}

/** A small room: a few early reflections and a short tail. */
function reverb(x, tail = .9) {
  const n = x.length + Math.round(tail * RATE), out = new Float32Array(n);
  for (const [ms, fb] of [[29.7, .72], [37.1, .70], [41.1, .68], [43.7, .66]]) { const d = Math.round(ms / 1000 * RATE), b = new Float32Array(d); let lp = 0; for (let i = 0; i < n; i++) { const y = b[i % d]; lp = y * .55 + lp * .45; b[i % d] = (i < x.length ? x[i] : 0) + lp * fb; out[i] += y * .5; } }
  for (const [ms, g] of [[5, .7], [1.7, .7]]) { const d = Math.round(ms / 1000 * RATE), b = new Float32Array(d); for (let i = 0; i < n; i++) { const y = b[i % d], v = out[i] + g * y; b[i % d] = v; out[i] = y - g * v; } }
  return out;
}

/** Joins the lines with exactly their pauses. */
export async function join(lines, takes, out, { lead = .12, tail = 1.0 } = {}) {
  let t = lead; const at = takes.map((k, i) => { const x = t; t += k.seconds + lines[i].pause_after_ms / 1000; return x; }), seconds = at.at(-1) + takes.at(-1).seconds + tail, L = new Float32Array(Math.ceil(seconds * RATE));
  takes.forEach((k, i) => { const v = VOICE[lines[i].delivery], g = 10 ** (v.gain / 20), o = Math.round(at[i] * RATE), wet = (k.wet ??= reverb(k.x)); for (let j = 0; j < k.x.length; j++) L[o + j] += k.x[j] * g; for (let j = 0; j < wet.length && o + j < L.length; j++) L[o + j] += wet[j] * g * v.room; });
  let m = 0; for (const v of L) m = Math.max(m, Math.abs(v)); if (m > .97) for (let i = 0; i < L.length; i++) L[i] *= .97 / m; await writeWav(out, { L, R: L }); return { at, seconds };
}

const letters = (l) => say(l.text).replace(/\d+/g, (d) => spoken(d).join(" ")).replace(/[^A-Za-z%]/g, "").length;
const median = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)];
/** What is wrong with single lines. → [{ i, why }] */
export function faults(lines, takes, words, heard, at) {
  const rate = lines.map((l, i) => letters(l) / takes[i].seconds / speedOf(l)), mid = median(rate.filter((_, i) => letters(lines[i]) > 12)), out = [];
  lines.forEach((l, i) => {
    const w = words.filter((q) => q.line === i), a = at[i], z = a + takes[i].seconds, n = heard.filter((h) => (h.a + h.z) / 2 > a - .05 && (h.a + h.z) / 2 < z + .05).length, r = rate[i] / mid, bad = (why) => out.push({ i, why }), short = letters(l) <= 12;
    if (takes[i].seconds < .15 || (short ? takes[i].seconds > 1.9 : r > 1.6)) return bad(short ? "lasts " + takes[i].seconds.toFixed(2) + "s" : "too fast (" + r.toFixed(2) + "x the others)"); if (!short && r < .55) return bad("too slow (" + r.toFixed(2) + "x the others)");
    if (takes[i].hole > .75) return bad("has a silence of " + takes[i].hole.toFixed(2) + "s inside");
    if (w.length >= 3 && w.filter((q) => q.ok).length / w.length < .7) return bad("misread"); if (n > w.length * 1.5 + 2) bad("says more than the script");
  });
  return out;
}

/** The time of every word. Lines are where we put them; whisper says where
 *  the words are inside. */
export function timings(lines, takes, at, words) {
  const all = []; lines.forEach((l, i) => {
    const w = words.filter((q) => q.line === i), a = at[i], z = a + takes[i].seconds, fits = w.some((q) => q.ok) && w.every((q) => q.a >= a - .25 && q.z <= z + .35);
    if (!fits || w.length === 1) { const len = w.map((q) => q.x.length + 1), sum = len.reduce((x, y) => x + y, 0); let t = a; w.forEach((q, k) => { q.a = t; t += (takes[i].seconds * len[k]) / sum; q.z = t; }); }
    w.forEach((q, k) => { q.a = Math.min(z - .04, Math.max(a, q.a)); if (k) q.a = Math.max(q.a, w[k - 1].a + .03); if (k) w[k - 1].z = Math.min(w[k - 1].z, q.a); q.z = Math.max(q.a + .04, Math.min(z, q.z)); });
    w.forEach((q) => all.push({ x: q.x, line: i, a: +q.a.toFixed(3), z: +q.z.toFixed(3) }));
  }); return all;
}

async function pool(list, n, f) { const q = [...list]; await Promise.all(Array.from({ length: n }, async () => { while (q.length) await f(q.shift()); })); }

/** The whole step. stub: silent, evenly spoken stand-in without any keys. */
export async function narrate(lines, dir, { stub }) {
  const work = path.join(dir, "takes"), out = path.join(dir, "narration.wav"), json = path.join(dir, "words.json"); await fs.mkdir(work, { recursive: true }); const takes = lines.map(() => null);
  if (stub) {
    const heard = []; lines.forEach((l, i) => { const ws = say(l.text).split(/\s+/), secs = ws.reduce((n, x) => n + .11 + .042 * x.length, 0) / speedOf(l) * 1.1, x = new Float32Array(Math.ceil(secs * RATE)); let ph = 0; for (let k = 0; k < x.length; k++) { ph += (2 * Math.PI * 130) / RATE; let v = 0; for (let h = 1; h < 14; h++) v += Math.sin(ph * h) / h; x[k] = .15 * v * (.6 + .4 * Math.sin((2 * Math.PI * 4 * k) / RATE)); } takes[i] = { x, seconds: secs, hole: 0 }; });
    const { at, seconds } = await join(lines, takes, out); lines.forEach((l, i) => { const ws = say(l.text).split(/\s+/), sum = ws.reduce((n, x) => n + x.length + 2, 0); let t = at[i]; for (const w of ws) { const d = (takes[i].seconds * (w.length + 2)) / sum; heard.push({ w, a: t, z: t + d }); t += d; } });
    const r = align(lines, heard); await fs.rm(work, { recursive: true, force: true }); return { seconds, words: timings(lines, takes, at, r.words), lines: lines.map((l, i) => ({ ...l, at: +at[i].toFixed(3), dur: +takes[i].seconds.toFixed(3) })) };
  }
  if (!process.env.FISH_API_KEY || !(process.env.STORY_VOICE_ID || process.env.FISH_VOICE_ID)) throw new Error("FISH_API_KEY or the voice is not set");
  if (!process.env.STORY_VOICE_ID) console.log("::warning::3D story: the repository variable STORY_VOICE_ID is empty, so the normal news voice was used.");
  let todo = lines.map((_, i) => i), best = null;
  for (let round = 1; round <= 5; round++) {
    // The last tries leave out the tone tags, in case one is read aloud.
    await pool(todo, 3, async (i) => { const f = path.join(work, i + ".mp3"); await take(spokenText(lines[i], round < 4), f, speedOf(lines[i])); takes[i] = await clean(f); });
    const { at, seconds } = await join(lines, takes, out), wav = path.join(work, "16k.wav"); await exec(ffmpeg, ["-y", "-v", "error", "-i", out, "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav]);
    await exec(process.env.PYTHON || "python", [fileURLToPath(new URL("./words.py", import.meta.url)), wav, json], { maxBuffer: 1 << 26 });
    const heard = JSON.parse(await fs.readFile(json, "utf8")), r = align(lines, heard), bad = faults(lines, takes, r.words, heard, at); log("voice round " + round + ":", todo.length, "lines recorded,", Math.round(r.matched * 100) + "% of the script heard,", bad.length ? "again: " + bad.map((b) => b.i + 1 + " (" + b.why + ")").join(", ") : "all lines good");
    // Keep the version with the fewest faults in case it never gets to none.
    if (!best || bad.length < best.bad.length || (bad.length === best.bad.length && r.matched > best.r.matched)) best = { bad, r, at, seconds, takes: [...takes] };
    if (!bad.length && r.matched >= .92) break; todo = bad.map((b) => b.i); if (!todo.length) todo = lines.map((_, i) => i).filter((i) => r.words.some((w) => w.line === i && !w.ok)); if (!todo.length) break;
  }
  if (best.r.matched < .9 || best.bad.some((b) => /misread|more than/.test(b.why))) throw new Error("Fish Audio did not read the script correctly in 5 rounds: line " + best.bad.map((b) => b.i + 1 + " " + b.why).join(", "));
  await join(lines, best.takes, out); await fs.rm(work, { recursive: true, force: true }); const words = timings(lines, best.takes, best.at, best.r.words);
  log("lines (delivery, speed, seconds, pause after):"); lines.forEach((l, i) => log("  " + l.delivery.padEnd(7), speedOf(l).toFixed(2), best.takes[i].seconds.toFixed(2) + "s", String(l.pause_after_ms).padStart(3) + "ms", l.text));
  const pace = words.length / best.takes.reduce((s, k) => s + k.seconds, 0); log("voice:", pace.toFixed(1), "words a second while speaking,", best.seconds.toFixed(1) + "s in all"); if (pace < 1.6 || pace > 5.8) throw new Error("odd narration speed: " + pace.toFixed(1) + " words a second");
  return { seconds: best.seconds, words, lines: lines.map((l, i) => ({ ...l, at: +best.at[i].toFixed(3), dur: +best.takes[i].seconds.toFixed(3) })) };
}
