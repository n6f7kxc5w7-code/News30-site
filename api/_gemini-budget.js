// /api/_gemini-budget.js
// The daily hard stop for Gemini. Not an endpoint (leading underscore).
//
// Only api/_gemini.js and api/_gemini-batch.js call Gemini, and they ask here first:
// reserve() books the MOST a call can cost, in one database step, so calls
// running at the same time can't pass the limit together. settle() swaps that
// for the real cost. Tables and functions: gemini-budget.sql.
//
// Fails CLOSED. If the database can't be reached or the SQL has not been run,
// there is no call: the news scripts and Ask AI go to DeepSeek, and the 3D
// videos stop with a message.

// Lower or higher: change this number. A day runs from midnight, Oslo time.
export const DAY_LIMIT_GBP = 0.5;
const USD_PER_GBP = 1.25;                          // on the low side on purpose, so we stop early rather than late
export const DAY_LIMIT_USD = DAY_LIMIT_GBP * USD_PER_GBP;

// USD per million tokens. Flash doubles on 1 January 2027. The Batch API is
// half price for both.
const PRICE = (model) => (/lite/.test(model || "") ? { in: 0.3, out: 2.5 } : Date.now() < Date.UTC(2027, 0, 1) ? { in: 0.75, out: 3.75 } : { in: 1.5, out: 7.5 });
export const usdOf = (tokensIn, tokensOut, model, batch) => { const p = PRICE(model); return ((tokensIn * p.in + tokensOut * p.out) / 1e6) * (batch ? 0.5 : 1); };
export const tokensOf = (usage) => { const u = usage || {}; return { in: (u.promptTokenCount || 0) + (u.toolUsePromptTokenCount || 0), out: (u.candidatesTokenCount || 0) + (u.thoughtsTokenCount || 0) }; };

const base = () => process.env.SUPABASE_URL || process.env.VITE_SUPABASE_URL;
const today = () => new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Oslo" }).format(new Date());

/** One request to our own database with the service role. */
export async function db(path, { method = "GET", body, prefer } = {}) {
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY;
  if (!base() || !key) throw new Error("Supabase is not configured");
  const r = await fetch(base().replace(/\/$/, "") + "/rest/v1/" + path, {
    method, signal: AbortSignal.timeout(8000),
    headers: { apikey: key, Authorization: "Bearer " + key, "Content-Type": "application/json", ...(prefer ? { Prefer: prefer } : {}) },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  });
  const text = await r.text();
  if (!r.ok) throw new Error("HTTP " + r.status + (r.status === 404 ? ": run gemini-budget.sql in the Supabase SQL editor" : ""));
  return text ? JSON.parse(text) : null;
}

const stop = (message, reason) => Object.assign(new Error(message), { reason });

/** Books the most a call can cost. Throws when there is no room today. */
export async function reserve(usd, search) {
  const day = today(); let booked;
  try { booked = await db("rpc/gemini_reserve", { method: "POST", body: { p_day: day, p_usd: usd, p_limit: DAY_LIMIT_USD, p_search: !!search } }); }
  catch (e) { throw stop("Gemini not called, the day's spending could not be checked: " + e.message, "no-budget-check"); }
  if (booked === null) throw stop("Gemini not called: today's limit of £" + DAY_LIMIT_GBP.toFixed(2) + " is reached", "day-limit");
  return { day, usd: Number(booked) };
}

/** What the call really cost. usage null: nothing was billed. If this fails,
 *  the higher reservation stays, which is the safe side. */
export async function settle(ticket, step, usage, searches = 0, model = "", batch = false) {
  const { in: tin, out: tout } = tokensOf(usage);
  try { await db("rpc/gemini_settle", { method: "POST", body: { p_day: ticket.day, p_reserved: ticket.usd, p_usd: usage ? usdOf(tin, tout, model, batch) : null, p_step: step, p_in: tin, p_out: tout, p_searches: searches } }); }
  catch (e) { console.error("[gemini] could not book the real cost:", e.message); }
}
