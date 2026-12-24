// /api/_gemini-batch.js
// Gemini's Batch API, for work that can wait: half the price, and the answer
// comes in minutes or hours (Google aims for 24 hours at most). The 3D videos
// use this for every step; news scripts and Ask AI need an answer at once and
// use _gemini.js. The same daily limit counts for both.
//
//   const job = await submit(o, model, step)   plain data, to be kept
//   const got = await collect(job)             null while Google is working
//   await book(job, got)                       puts the real cost in the books
import { requestBody, mostUsd, textOf, levelFor } from "./_gemini.js";
import { reserve, settle, usdOf, tokensOf } from "./_gemini-budget.js";

const API = "https://generativelanguage.googleapis.com/v1beta/";
// If a batch doesn't take a "latest" name, the model behind it.
const EXACT = { "gemini-flash-latest": "gemini-3.8-flash", "gemini-flash-lite-latest": "gemini-3.5-flash-lite" };
const fail = (message, reason) => Object.assign(new Error(message), { reason });

async function google(path, body) {
  if (!process.env.GEMINI_API_KEY) throw fail("GEMINI_API_KEY is not set", "no-key");
  let r; try { r = await fetch(API + path, { method: body ? "POST" : "GET", headers: { "Content-Type": "application/json", "x-goog-api-key": process.env.GEMINI_API_KEY }, signal: AbortSignal.timeout(60000), ...(body ? { body: JSON.stringify(body) } : {}) }); }
  catch (e) { throw fail("Gemini batch: " + e.name, "network"); }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) { const m = (data.error && data.error.message) || ""; throw fail("Gemini batch " + r.status + ": " + m.slice(0, 200), r.status + (/prepa(y|id)|credit/i.test(m) ? "-credits" : "")); }
  return data;
}

/** Sends one question. Throws at the day's limit, before anything is sent. */
export async function submit(o, model, what) {
  const ticket = await reserve(mostUsd(o, model, true), o.search); let q = { ...o, thinking: levelFor(model, o.thinking) }, used = model;
  const send = () => google("models/" + used + ":batchGenerateContent", { batch: { displayName: "news30 " + what, inputConfig: { requests: { requests: [{ request: { model: "models/" + used, ...requestBody(q) }, metadata: { key: "1" } }] } } } });
  try {
    for (;;) try { const r = await send(); if (!r.name) throw fail("Gemini batch: no job name in the answer", "empty"); return { name: r.name, model: used, what, ticket, at: Date.now() }; }
    catch (e) {
      if (e.reason === "400" && /thinking/i.test(e.message) && q.thinking === "minimal") q = { ...q, thinking: "low" }; // a model without "minimal"
      else if (/^40[04]$/.test(e.reason) && /model/i.test(e.message) && EXACT[used]) used = EXACT[used];
      else throw e;
    }
  } catch (e) { if (!/^(network|empty)$/.test(e.reason)) await settle(ticket, what, null); throw e; } // refused: not billed
}

/** null while Google is working on it, then
 *  { text, grounding, version, usage, searches, cut } or { error, reason, usage } */
export async function collect(job) {
  const r = await google(job.name), state = String((r.metadata && r.metadata.state) || r.state || "");
  if (!/(SUCCEEDED|FAILED|CANCELLED|EXPIRED)$/.test(state) && !r.done) return null;
  const list = [r.response, r.metadata && r.metadata.output].map((x) => x && x.inlinedResponses && (x.inlinedResponses.inlinedResponses || x.inlinedResponses)).find(Array.isArray), one = list && list[0];
  if (!one || !one.response) {
    const e = (one && one.error) || r.error || {}, m = String(e.message || state).slice(0, 200);
    return { error: m, usage: null, searches: 0, reason: /thinking/i.test(m) ? "thinking" : /prepa(y|id)|credit/i.test(m) ? "402-credits" : [3, 7, 9, 400, 403].includes(e.code) ? "refused" : "empty" };
  }
  const data = one.response, cand = (data.candidates || [])[0], grounding = (cand && cand.groundingMetadata) || null, text = textOf(data);
  return { text, grounding, version: data.modelVersion || job.model, usage: data.usageMetadata || {}, searches: ((grounding && grounding.webSearchQueries) || []).length, cut: !!cand && cand.finishReason === "MAX_TOKENS", ...(text ? {} : { error: "no text (" + ((cand && cand.finishReason) || "empty") + ")", reason: "empty" }) };
}
export const book = (job, got) => settle(job.ticket, job.what, got.usage, got.searches, job.model, true);
export const costOf = (got, model, batch) => { const t = tokensOf(got.usage); return { ...t, thinking: (got.usage || {}).thoughtsTokenCount || 0, searches: got.searches || 0, usd: usdOf(t.in, t.out, model, batch), model: got.version || model }; };
export const mostOf = (o, model) => mostUsd(o, model, true);
/** For an answer nobody will wait for any longer. */
export const cancel = (job) => google(job.name + ":cancel", {}).catch(() => {});
