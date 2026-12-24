// scripts/story3d/narrate.mjs
// The voice: one energetic Fish Audio take of the whole script (so it
// flows), then word timestamps from faster-whisper. Lines, captions and
// shot cuts all follow those timestamps.
//
// Env: FISH_API_KEY, STORY_VOICE_ID (repository variable; the news voice
//      FISH_VOICE_ID is used with a warning when it is missing)
//      FISH_MODEL  optional, default the free model. A paid one needs API
//                  credit, which is checked before anything is generated.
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
const SPEED = 1.1, USD_PER_BYTE = 15 / 1e6;      // paid models: $15 per million UTF-8 bytes
const RATE = 44100;
export const outOfCredit = (why) => new Error(why + ". Top up at fish.audio, then the next run continues.");

// Delivery cues for Fish's S2 models, at the start of a line. Not spoken.
const CUES = { hook: "[urgent, energetic]", slow: "[suspenseful]", injury: "[intense]", big: "[amazed]", twist: "[surprised]", end: "[upbeat]" };
const cueFor = (lines, i) => { const s = lines[i].shot, first = lines.findIndex((l) => l.shot === s) === i; return i === 0 ? CUES.hook : i === lines.length - 1 ? CUES.end : s === "injury" || s === "clash" ? CUES.injury : ["rise", "many", "trouble"].includes(s) && first ? CUES.big : (s === "slow" || s === "screen") && first ? CUES.slow : s === "hold" && first ? CUES.twist : ""; };
const say = (t) => t.replace(/news30\.live/gi, "News thirty dot live");
export const spokenText = (lines, tags = true) => lines.map((l, i) => (tags && cueFor(lines, i) ? cueFor(lines, i) + " " : "") + say(l.text)).join(" ");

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
async function take(text, file) {
  const voice = voiceId(process.env.STORY_VOICE_ID) || voiceId(process.env.FISH_VOICE_ID); let err;
  for (let i = 0; i < 3; i++) {
    const r = await fetch("https://api.fish.audio/v1/tts", { method: "POST", signal: AbortSignal.timeout(180000), headers: { Authorization: "Bearer " + process.env.FISH_API_KEY, "Content-Type": "application/json", model: MODEL }, body: JSON.stringify({ text, reference_id: voice, format: "mp3", mp3_bitrate: 192, latency: "normal", language: "en", chunk_length: 300, temperature: 0.75, top_p: 0.75, prosody: { speed: SPEED, volume: 0 } }) }).catch((e) => ({ ok: false, status: e.name }));
    if (r.ok) { const b = Buffer.from(await r.arrayBuffer()); bytes += Buffer.byteLength(text); if (b.length > 20000) return fs.writeFile(file, b); err = "only " + b.length + " bytes"; }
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
  let i = N, j = M, hits = 0, extra = 0; while (i || j) { const b = B[i][j]; if (b === 0 && i && j) { const c = close(want[i - 1].k, got[j - 1].k); if (c > .55) { hits++; const w = want[i - 1].w, g = got[j - 1]; w.a = w.a === null ? g.a : Math.min(w.a, g.a); w.z = w.z === null ? g.z : Math.max(w.z, g.z); } i--; j--; } else if (b === 1) i--; else { extra++; j--; } }
  const words = [...new Set(want.map((q) => q.w))];
  // Words whisper missed share the time between their neighbours.
  for (let a = 0; a < words.length; a++) if (words[a].a === null) { let b = a; while (b < words.length && words[b].a === null) b++; const t0 = a ? words[a - 1].z : 0, t1 = b < words.length ? words[b].a : (heard.at(-1)?.z ?? 0), n = b - a; for (let k = a; k < b; k++) { words[k].a = t0 + ((t1 - t0) * (k - a)) / n; words[k].z = t0 + ((t1 - t0) * (k - a + 1)) / n; } a = b; }
  for (let k = 1; k < words.length; k++) { words[k].a = Math.max(words[k].a, words[k - 1].a + .02); words[k].z = Math.max(words[k].z, words[k].a + .04); if (words[k - 1].z > words[k].a) words[k - 1].z = words[k].a; }
  return { words, matched: hits / N, extra: extra / Math.max(1, M) };
}

/* ── cut the take at the pauses and lay the lines out ── */
export async function layOut(take, lines, words, out, { minimum, lead = .2, tail = 1.1 }) {
  const P = await decode(take), n = P.L.length, hop = Math.round(.01 * RATE), env = new Float32Array(Math.ceil(n / hop)); let top = 0; for (let k = 0; k < env.length; k++) { let s = 0; for (let i = k * hop; i < Math.min(n, (k + 1) * hop); i++) s += P.L[i] ** 2; env[k] = Math.sqrt(s / hop); top = Math.max(top, env[k]); }
  const by = lines.map((_, i) => words.filter((w) => w.line === i)); const quiet = (k) => env[k] < top * .02, F = (t) => Math.max(0, Math.min(env.length - 1, Math.round(t * 100)));
  // Quietest spot around each line break, and how far that silence reaches.
  const breaks = lines.slice(1).map((_, i) => { const a = by[i].at(-1), b = by[i + 1][0], lo = F(Math.max(a.a + .06, a.z - .12)), hi = Math.max(lo + 1, F(Math.min(b.z - .06, b.a + .10))); let best = lo; for (let k = lo; k <= hi; k++) { const s = (q) => env[q] + (env[q - 1] || 0) + (env[q + 1] || 0); if (s(k) < s(best)) best = k; } let p = best, q = best; while (p > lo && quiet(p - 1)) p--; while (q < hi + 25 && q < env.length - 1 && quiet(q + 1)) q++; return { p: p / 100, q: q / 100, m: best / 100 }; });
  let first = F(by[0][0].a); while (first > 0 && !quiet(first)) first--; let last = F(by.at(-1).at(-1).z); while (last < env.length - 1 && !quiet(last)) last++;
  const seg = lines.map((_, i) => { const B = breaks[i - 1], E = breaks[i]; return { a: B ? (B.q - B.p > .3 ? B.q - .12 : B.m) : Math.max(0, first / 100 - .03), z: E ? (E.q - E.p > .3 ? E.p + .16 : E.m) : Math.min(n / RATE, last / 100 + .05) }; });
  let t = lead; const at = seg.map((s, i) => { const x = t; t += Math.max(s.z - s.a, minimum(lines[i], s.z - s.a)); return x; }); const seconds = at.at(-1) + (seg.at(-1).z - seg.at(-1).a) + tail;
  const O = { L: new Float32Array(Math.ceil(seconds * RATE)), R: null }, fade = Math.round(.006 * RATE); seg.forEach((s, i) => { const a = Math.round(s.a * RATE), len = Math.round((s.z - s.a) * RATE), o = Math.round(at[i] * RATE); for (let k = 0; k < len && a + k < n; k++) O.L[o + k] += ((P.L[a + k] + P.R[a + k]) / 2) * Math.min(1, k / fade, (len - k) / fade); }); O.R = O.L; await writeWav(out, O);
  const moved = words.map((w) => ({ x: w.x, line: w.line, a: +(w.a - seg[w.line].a + at[w.line]).toFixed(3), z: +(w.z - seg[w.line].a + at[w.line]).toFixed(3) }));
  return { seconds, words: moved, lines: lines.map((l, i) => { const w = moved.filter((q) => q.line === i), a = Math.max(at[i], w[0].a), z = Math.max(a + .3, w.at(-1).z); return { ...l, at: +a.toFixed(3), dur: +(z - a).toFixed(3) }; }) };
}

/** The whole step. stub: silent, evenly spoken stand-in without any keys. */
export async function narrate(lines, dir, { minimum, stub }) {
  const raw = path.join(dir, "take.mp3"), json = path.join(dir, "words.json"), out = path.join(dir, "narration.wav"); let best = null;
  if (stub) {
    const heard = []; let t = .1; for (const l of lines) { for (const x of say(l.text).split(/\s+/)) { const d = .12 + .045 * x.length; heard.push({ w: x, a: t, z: t + d }); t += d; } t += .3; }
    const n = Math.ceil((t + .3) * RATE), L = new Float32Array(n); let ph = 0; for (const h of heard) for (let i = Math.floor(h.a * RATE); i < h.z * RATE; i++) { ph += (2 * Math.PI * 130) / RATE; let v = 0; for (let k = 1; k < 14; k++) v += Math.sin(ph * k) / k; L[i] = .2 * v * Math.sin((Math.PI * (i - h.a * RATE)) / ((h.z - h.a) * RATE)); }
    await writeWav(raw + ".wav", { L, R: L }); const r = align(lines, heard); return { ...(await layOut(raw + ".wav", lines, r.words, out, { minimum })), matched: r.matched, extra: r.extra };
  }
  if (!process.env.FISH_API_KEY || !(process.env.STORY_VOICE_ID || process.env.FISH_VOICE_ID)) throw new Error("FISH_API_KEY or the voice is not set");
  if (!process.env.STORY_VOICE_ID) console.log("::warning::3D story: the repository variable STORY_VOICE_ID is empty, so the normal news voice was used.");
  for (let k = 0; k < 3; k++) {
    // If a take is off, the last try leaves out the delivery cues.
    await take(spokenText(lines, k < 2), raw); const wav = path.join(dir, "take16k.wav"); await exec(ffmpeg, ["-y", "-v", "error", "-i", raw, "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav]);
    await exec(process.env.PYTHON || "python", [fileURLToPath(new URL("./words.py", import.meta.url)), wav, json], { maxBuffer: 1 << 26 });
    const heard = JSON.parse(await fs.readFile(json, "utf8")), r = align(lines, heard); log("take " + (k + 1) + ":", heard.length, "words heard,", Math.round(r.matched * 100) + "% of the script matched,", Math.round(r.extra * 100) + "% extra");
    if (r.matched >= .93 && r.extra <= .05) { best = r; break; }
    log("  heard:", heard.map((h) => h.w).join(" "));
  }
  if (!best) throw new Error("Fish Audio did not read the script correctly in 3 takes"); const r = await layOut(raw, lines, best.words, out, { minimum }); for (const f of [raw, path.join(dir, "take16k.wav")]) await fs.rm(f, { force: true });
  const pace = best.words.length / r.lines.reduce((s, l) => s + l.dur, 0); log("voice:", pace.toFixed(1), "words a second,", r.seconds.toFixed(1) + "s"); if (pace < 1.8 || pace > 5.5) throw new Error("odd narration speed: " + pace.toFixed(1) + " words a second"); return r;
}
