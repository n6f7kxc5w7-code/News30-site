// /api/_gemini.js
// Shared Gemini caller for generate-audio.js (scripts) and ask-ai.js.
// The leading underscore means Vercel does NOT turn this into its own
// endpoint.
//
// Runs on the paid tier with PREPAID credits: when they run out, calls
// fail with 402 or 429 and callers fall back to DeepSeek until it's topped up.
//
// COST. "Thinking" tokens are billed as output and were 71% of all output on
// 24 December 2026. So thinking is "minimal" unless a caller asks for more,
// every call says how much it may write, and api/_gemini-budget.js refuses
// the call once the day's limit is reached.
//
// Setup in Vercel → Settings → Environment Variables:
// (and as a GitHub Actions secret, for scripts/render-queue.js):
//   GEMINI_API_KEY = key from aistudio.google.com → "Get API key"
//                    (NO "VITE_" prefix — that ships it to the browser,
//                    which is exactly what got the old key suspended)
//   GEMINI_MODEL   = optional. Leave unset to use Google's "latest Flash"
//                    alias, which moves to new versions by itself.
//
// WHY A MODEL CHAIN: Google renames and retires model IDs often, and
// every tier has per-model rate limits. Each call tries the models below in
// order and moves on when one is missing (404), rate-limited (429) or
// overloaded (5xx), so one retired name or one exhausted quota never
// stops the pipeline on its own.

import { reserve, settle, usdOf } from "./_gemini-budget.js";

const API = "https://generativelanguage.googleapis.com/v1beta/models/";

function modelChain() {
  const chain = [process.env.GEMINI_MODEL, "gemini-flash-latest", "gemini-flash-lite-latest"];
  return [...new Set(chain.filter(Boolean))];
}

// News is full of wars, crime and politics. The default filters can block
// a perfectly normal news summary, so only block what is clearly harmful.
const SAFETY = [
  "HARM_CATEGORY_HARASSMENT",
  "HARM_CATEGORY_HATE_SPEECH",
  "HARM_CATEGORY_SEXUALLY_EXPLICIT",
  "HARM_CATEGORY_DANGEROUS_CONTENT",
].map((category) => ({ category, threshold: "BLOCK_ONLY_HIGH" }));

const RETRYABLE = new Set([404, 408, 429, 500, 502, 503, 504]);

/* Why Gemini failed, as a short code that is safe to show publicly (no
   message text: Google's can name the project). Callers put it in their
   response so a silent switch to DeepSeek can be diagnosed from outside:
     no-key · timeout · empty · network
     day-limit (our own daily limit) · no-budget-check (gemini-budget.sql
     not run, or the database is down)
     429-credits, 402-credits (prepaid balance used up) · 429-free-tier (the key's
     project isn't on the paid tier) · 403-PERMISSION_DENIED · … */
function reasonFor(status, error) {
  const text = JSON.stringify(error || {});
  if ((status === 429 || status === 402) && /prepa(y|id)|credit/i.test(text)) return status + "-credits";
  if (status === 429 && /free_?tier/i.test(text)) return "429-free-tier";
  if (/API_KEY_INVALID|api key not valid/i.test(text)) return status + "-invalid-key";
  if (/API_KEY_[A-Z_]*BLOCKED/.test(text)) return status + "-key-restricted";
  if (/suspended/i.test(text)) return status + "-suspended";
  return status + "-" + String((error && error.status) || "error").replace(/[^A-Z_a-z]/g, "").slice(0, 40);
}

const failure = (message, reason) => Object.assign(new Error(message), { reason });

export function geminiFailureReason(e) {
  return (e && e.reason) || "network";
}

export function geminiConfigured() {
  return !!process.env.GEMINI_API_KEY;
}

/** The least thinking a model can do. Flash 3.8 dropped "minimal" and refuses
 *  it (seen on 24 December 2026); Flash-Lite still has it. */
export const levelFor = (model, thinking) => (thinking === "minimal" && !/lite/.test(model) ? "low" : thinking);

/** The request as Google wants it; also used by _gemini-batch.js. */
export function requestBody({ system, contents, json, search, maxTokens, thinking }) {
  return {
    contents: contents.map((m) => ({
      role: m.role === "model" || m.role === "assistant" ? "model" : "user",
      parts: [{ text: m.text }, ...(m.images || []).map((d) => ({ inlineData: { mimeType: "image/jpeg", data: d } }))],
    })),
    generationConfig: { maxOutputTokens: maxTokens, thinkingConfig: { thinkingLevel: thinking }, ...(json ? { responseMimeType: "application/json" } : {}) },
    safetySettings: SAFETY,
    ...(system ? { systemInstruction: { parts: [{ text: system }] } } : {}),
    ...(search ? { tools: [{ google_search: {} }] } : {}),
  };
}

/** The most a call can cost; 3 characters a token is on the high side. */
export function mostUsd({ system, contents, search, maxTokens }, model, batch) {
  const chars = contents.reduce((n, m) => n + m.text.length, String(system || "").length), pics = contents.reduce((n, m) => n + (m.images || []).length, 0);
  return usdOf(chars / 3 + pics * 1600 + (search ? 5000 : 0), maxTokens, model, batch);
}

/** The visible text of an answer. */
export const textOf = (data) => ((data.candidates && data.candidates[0] && data.candidates[0].content && data.candidates[0].content.parts) || []).filter((p) => !p.thought).map((p) => p.text || "").join("").trim();

/**
 * @param {object} o
 * @param {string}  [o.system]     system instruction
 * @param {Array}   o.contents     [{ role: "user"|"model", text, images? }] images: base64 JPEGs
 * @param {boolean} [o.json]       ask for a JSON response
 * @param {boolean} [o.search]     ground answers with Google Search
 * @param {boolean} [o.requireSearch] with search: fail rather than answer
 *                                 without grounding
 * @param {string}  [o.thinking]   "minimal" (default), "low", "medium", "high":
 *          hidden "thinking" tokens, which are billed as output
 * @param {number}  [o.maxTokens]  output cap, "thinking" tokens included
 * @param {string}  [o.what]       name of this step in gemini_usage
 * @param {number}  [o.timeoutMs]  per-attempt timeout
 * @param {number}  [o.totalMs]    budget for ALL attempts together (Vercel
 *                                 kills functions at 60s, so this matters)
 * @param {string[]} [o.models]   use exactly these models instead of the
 *                                 usual chain with its Flash-Lite backup
 * @returns {Promise<{ text: string, model: string, grounding: object|null, usage: object|null, version: string }>}
 *          grounding: Google's groundingMetadata (the web sources) when
 *          search was used; cut: stopped at maxTokens; usage: token counts; version: the exact model
 *          behind a "latest" alias
 */
export async function geminiGenerate({ system, contents, json = false, search = false, requireSearch = false, maxTokens = 2048, timeoutMs = 25000, totalMs = 45000, models = null, thinking = "minimal", what = "other" }) {
  const deadline = Date.now() + totalMs;
  const key = process.env.GEMINI_API_KEY;
  if (!key) throw failure("GEMINI_API_KEY not set", "no-key");


  let lastErr = null;
  for (const model of models || modelChain()) {
    let attemptBody = requestBody({ system, contents, json, search, maxTokens, thinking: levelFor(model, thinking) }); const most = mostUsd({ system, contents, search, maxTokens }, model);
    for (let attempt = 0; attempt < 3; attempt++) {
      const left = deadline - Date.now();
      if (left < 3000) throw lastErr || failure("Gemini: out of time", "timeout");
      const ticket = await reserve(most, !!attemptBody.tools); // throws at the day's limit
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), Math.min(timeoutMs, left));
      try {
        const r = await fetch(API + encodeURIComponent(model) + ":generateContent", {
          method: "POST",
          headers: { "Content-Type": "application/json", "x-goog-api-key": key },
          body: JSON.stringify(attemptBody),
          signal: ctrl.signal,
        });
        const data = await r.json().catch(() => ({}));

        if (!r.ok) {
          await settle(ticket, what, null); // refused calls are not billed
          const msg = (data.error && data.error.message) || "";
          // A model without "minimal": the next lowest, never its default.
          if (r.status === 400 && /thinking/i.test(msg) && attemptBody.generationConfig.thinkingConfig.thinkingLevel === "minimal") {
            attemptBody = { ...attemptBody, generationConfig: { ...attemptBody.generationConfig, thinkingConfig: { thinkingLevel: "low" } } };
            continue;
          }
          // Search grounding not allowed on this model/key → same model, no search.
          if (r.status === 400 && attemptBody.tools && !requireSearch) {
            const { tools, ...rest } = attemptBody;
            attemptBody = rest;
            continue;
          }
          lastErr = failure("Gemini " + model + " " + r.status + ": " + msg.slice(0, 160), reasonFor(r.status, data.error));
          console.error("[gemini]", lastErr.message);
          if (RETRYABLE.has(r.status)) break; // next model
          throw lastErr;                       // 400/401/403: config problem, stop
        }

        const cand = data.candidates && data.candidates[0];
        const grounding = (cand && cand.groundingMetadata) || null;
        await settle(ticket, what, data.usageMetadata || {}, ((grounding && grounding.webSearchQueries) || []).length, model);
        const text = textOf(data);

        if (!text) {
          const why = (data.promptFeedback && data.promptFeedback.blockReason) || (cand && cand.finishReason) || "empty";
          lastErr = failure("Gemini " + model + " returned no text (" + why + ")", "empty");
          console.error("[gemini]", lastErr.message);
          break; // next model
        }
        return { text, model, grounding, cut: !!cand && cand.finishReason === "MAX_TOKENS", usage: data.usageMetadata || null, version: data.modelVersion || model };
      } catch (e) {
        // The reservation stays: Google may bill a call we stopped waiting for.
        if (e && e.name === "AbortError") {
          lastErr = failure("Gemini " + model + " timed out", "timeout");
          console.error("[gemini]", lastErr.message);
          break; // next model
        }
        throw e;
      } finally {
        clearTimeout(timer);
      }
    }
  }
  throw lastErr || new Error("Gemini: no model available");
}
