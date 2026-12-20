// scripts/showcase/audio.js
// Music bed and sound effects for the showcase Shorts, synthesised here
// in code: no samples, no tracks, nothing anyone else owns. Output is a
// 16-bit 44.1 kHz stereo WAV that ffmpeg mixes under the narration.
//
// Ducking: the music sits DUCK_DB (10 dB) lower inside every narration
// window, with short ramps either side, so the story's voice stays clear.
// Sound effects are not ducked (they are short and sit between lines).

import fs from "fs/promises";

const RATE = 44100;
const DUCK_DB = -10;
const DUCK_RAMP = 0.3; // seconds
const MUSIC_LEVEL = 0.16; // peak-ish amplitude of the bed before ducking

const midi = (n) => 440 * Math.pow(2, (n - 69) / 12);

// Small deterministic PRNG so a format always sounds the same.
function rng(seed) {
  let s = seed >>> 0 || 1;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}

/* Four-chord loop per format (MIDI root notes of triads), tempo and key
   chosen to feel calm-but-moving under a voice. */
const MOODS = {
  quiz: { bpm: 104, chords: [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]], seed: 3 },   // Am F C G
  week: { bpm: 112, chords: [[50, 54, 57], [55, 59, 62], [52, 55, 59], [57, 61, 64]], seed: 7 },   // D G Em A
  article: { bpm: 96, chords: [[52, 55, 59], [48, 52, 55], [55, 59, 62], [50, 54, 57]], seed: 11 }, // Em C G D
};

function duckGain(t, windows) {
  const low = Math.pow(10, DUCK_DB / 20);
  let g = 1;
  for (const [a, b] of windows) {
    let k = 0;
    if (t >= a && t <= b) k = 1;
    else if (t > a - DUCK_RAMP && t < a) k = (t - (a - DUCK_RAMP)) / DUCK_RAMP;
    else if (t > b && t < b + DUCK_RAMP) k = 1 - (t - b) / DUCK_RAMP;
    g = Math.min(g, 1 - k * (1 - low));
  }
  return g;
}

function renderMusic(L, R, seconds, mood, duck) {
  const { bpm, chords, seed } = MOODS[mood] || MOODS.quiz;
  const rand = rng(seed);
  const beat = 60 / bpm;
  const bar = beat * 4;
  const n = Math.floor(seconds * RATE);
  // Hat pattern varies a little per bar, deterministically.
  const hatSkip = Array.from({ length: 64 }, () => rand() < 0.2);
  for (let i = 0; i < n; i++) {
    const t = i / RATE;
    const barIdx = Math.floor(t / bar);
    const chord = chords[barIdx % chords.length];
    const inBar = t - barIdx * bar;
    // Pad: soft triangle-ish (sine + a little 3rd harmonic), slow swell per bar.
    const swell = Math.min(1, inBar / 0.6) * (0.75 + 0.25 * Math.cos((inBar / bar) * Math.PI * 2));
    let pad = 0;
    for (const note of chord) {
      const f = midi(note);
      pad += Math.sin(2 * Math.PI * f * t) + 0.18 * Math.sin(2 * Math.PI * 3 * f * t);
    }
    pad *= 0.16 * swell;
    // Bass: chord root an octave down, plucked on beats 1 and 3.
    const bBeat = t % (beat * 2);
    const bass = 0.32 * Math.sin(2 * Math.PI * midi(chord[0] - 12) * t) * Math.exp(-bBeat * 3.2);
    // Soft kick on every beat: pitch-dropping sine.
    const kb = t % beat;
    const kick = 0.42 * Math.sin(2 * Math.PI * (48 + 90 * Math.exp(-kb * 30)) * kb) * Math.exp(-kb * 14);
    // Hat on 8ths: short burst of noise.
    const eighth = beat / 2;
    const hb = t % eighth;
    const hatOn = !hatSkip[Math.floor(t / eighth) % hatSkip.length];
    const hat = hatOn ? (rand() * 2 - 1) * 0.07 * Math.exp(-hb * 90) : 0;
    // Gentle arpeggio an octave up on 8ths.
    const arpNote = chord[Math.floor(t / eighth) % 3] + 12;
    const arp = 0.08 * Math.sin(2 * Math.PI * midi(arpNote) * t) * Math.exp(-hb * 9);

    const fade = Math.min(1, t / 0.8, (seconds - t) / 1.2);
    const g = MUSIC_LEVEL * duckGain(t, duck) * Math.max(0, fade);
    const mono = (pad + bass + kick + arp) * g;
    // Hat and arp slightly wide.
    L[i] += mono + hat * g * 0.9 - arp * g * 0.25;
    R[i] += mono + hat * g * 1.1 + arp * g * 0.25;
  }
}

/* One-shot effects, each a function of local time τ (seconds). */
const SFX = {
  tick: { len: 0.06, gain: 0.35, fn: (τ) => Math.sin(2 * Math.PI * 2200 * τ) * Math.exp(-τ * 90) },
  pop: { len: 0.18, gain: 0.45, fn: (τ) => Math.sin(2 * Math.PI * (520 + 900 * Math.exp(-τ * 40)) * τ) * Math.exp(-τ * 22) },
  ding: {
    len: 0.9, gain: 0.32,
    fn: (τ) => (Math.sin(2 * Math.PI * 988 * τ) + 0.6 * Math.sin(2 * Math.PI * 1480 * τ) + 0.3 * Math.sin(2 * Math.PI * 1976 * τ)) * Math.exp(-τ * 5),
  },
  stamp: {
    len: 0.5, gain: 0.7,
    fn: (τ, r) => (Math.sin(2 * Math.PI * (60 + 70 * Math.exp(-τ * 25)) * τ) * Math.exp(-τ * 9) + (r() * 2 - 1) * 0.5 * Math.exp(-τ * 30)),
  },
  whoosh: {
    len: 0.45, gain: 0.22,
    // Noise through a one-pole low-pass whose cutoff sweeps up then down.
    stateful: true,
  },
};

function addSfx(L, R, at, type, rand) {
  const s = SFX[type];
  if (!s) throw new Error("unknown sound effect: " + type);
  const start = Math.floor(at * RATE);
  const len = Math.floor(s.len * RATE);
  let lp = 0;
  for (let k = 0; k < len; k++) {
    const i = start + k;
    if (i < 0 || i >= L.length) continue;
    const τ = k / RATE;
    let v;
    if (type === "whoosh") {
      const x = τ / s.len;
      const cutoff = 0.02 + 0.25 * Math.sin(Math.PI * x);
      lp += cutoff * ((rand() * 2 - 1) - lp);
      v = lp * Math.sin(Math.PI * x) * 3;
    } else {
      v = s.fn(τ, rand);
    }
    v *= s.gain;
    L[i] += v;
    R[i] += v;
  }
}

/**
 * Writes the music + effects bed.
 * @param {string} outPath  .wav
 * @param {{seconds:number, mood:string, duck:[number,number][], sfx:{t:number,type:string}[]}} spec
 */
export async function writeBed(outPath, { seconds, mood, duck = [], sfx = [] }) {
  const n = Math.ceil(seconds * RATE);
  const L = new Float32Array(n);
  const R = new Float32Array(n);
  renderMusic(L, R, seconds, mood, duck);
  const rand = rng(99);
  for (const e of sfx) addSfx(L, R, e.t, e.type, rand);

  const data = Buffer.alloc(n * 4);
  for (let i = 0; i < n; i++) {
    // Soft clip, then 16-bit.
    const l = Math.tanh(L[i] * 1.1);
    const r = Math.tanh(R[i] * 1.1);
    data.writeInt16LE(Math.round(l * 32000), i * 4);
    data.writeInt16LE(Math.round(r * 32000), i * 4 + 2);
  }
  const header = Buffer.alloc(44);
  header.write("RIFF", 0);
  header.writeUInt32LE(36 + data.length, 4);
  header.write("WAVE", 8);
  header.write("fmt ", 12);
  header.writeUInt32LE(16, 16);
  header.writeUInt16LE(1, 20); // PCM
  header.writeUInt16LE(2, 22); // stereo
  header.writeUInt32LE(RATE, 24);
  header.writeUInt32LE(RATE * 4, 28);
  header.writeUInt16LE(4, 32);
  header.writeUInt16LE(16, 34);
  header.write("data", 36);
  header.writeUInt32LE(data.length, 40);
  await fs.writeFile(outPath, Buffer.concat([header, data]));
}

export const DUCK = { DUCK_DB, DUCK_RAMP };
