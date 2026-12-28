// Google Analytics 4, loaded only with the visitor's consent.
//
// Norway/EEA: nothing from Google loads, and no GA cookie is set, until the
// visitor presses Accept. The choice is kept in localStorage and the banner
// is not shown again; "Cookie settings" (app sidebar/drawer, server-rendered
// footers, /#cookie-settings from the privacy page) reopens it.
//
// VITE_GA_MEASUREMENT_ID (Vercel, Production only):
//   G-XXXX   → gtag.js with that Measurement ID
//   GTM-XXXX → that Tag Manager container, with Consent Mode defaults first
//   missing  → this whole module does nothing: no banner, no link.
//
// Consent Mode v2: everything denied by default; Accept grants
// analytics_storage only. ad_storage, ad_user_data and ad_personalization
// are never granted. Never loaded for bots (see isBot).
//
// Page views: GA4 enhanced measurement counts the first page and history
// changes. The player doesn't change the URL per story, so storyView()
// sends one page_view per story shown, never twice for the same showing.

const RAW_ID = String((import.meta.env && import.meta.env.VITE_GA_MEASUREMENT_ID) || "").trim();
const GA_ID = /^(G|GTM)-[A-Z0-9]+$/i.test(RAW_ID) ? RAW_ID.toUpperCase() : "";
const IS_GTM = GA_ID.startsWith("GTM-");
const KEY = "n30-consent";

const BOT_RE = /bot|crawler|spider|crawling|googlebot|headlesschrome|lighthouse|slurp|facebookexternalhit/i;

/* The owner's own devices: open any page with ?me=1 once (?me=0 undoes it).
   Remembered in this browser only. */
const ME_KEY = "n30-me";
try {
  const me = new URLSearchParams(window.location.search).get("me");
  if (me === "1") localStorage.setItem(ME_KEY, "1");
  if (me === "0") localStorage.removeItem(ME_KEY);
} catch (e) { /* no storage */ }

export function isMe() {
  try {
    return localStorage.getItem(ME_KEY) === "1";
  } catch (e) {
    return false;
  }
}

/** Automated browsers and crawlers: no GA, no banner, no Supabase events. */
export function isBot() {
  try {
    if (typeof navigator === "undefined") return true;
    if (navigator.webdriver) return true;
    return BOT_RE.test(navigator.userAgent || "");
  } catch (e) {
    return false;
  }
}

/** GA is configured for this build and this visitor isn't a bot or the owner. */
export const consentEnabled = () => !!GA_ID && !isBot() && !isMe();

function readChoice() {
  try {
    const v = JSON.parse(localStorage.getItem(KEY) || "null");
    return v && (v.analytics === "granted" || v.analytics === "denied") ? v.analytics : null;
  } catch (e) {
    return null;
  }
}
function saveChoice(analytics) {
  try {
    localStorage.setItem(KEY, JSON.stringify({ v: 1, analytics, at: new Date().toISOString() }));
  } catch (e) { /* private mode: the choice lasts this page view only */ }
}

/* ── GA loading ─────────────────────────────────────────────────── */

let loaded = false;
let current = null; // story on screen: { path, title }
let lastSent = null; // path last counted as a page_view

function gtag() {
  window.dataLayer = window.dataLayer || [];
  // gtag.js expects the arguments object itself, not an array.
  window.dataLayer.push(arguments); // eslint-disable-line prefer-rest-params
}

function loadGA() {
  if (loaded || !consentEnabled()) return;
  loaded = true;
  window.dataLayer = window.dataLayer || [];
  window.gtag = gtag;
  const denied = {
    ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied",
    analytics_storage: "denied", functionality_storage: "denied",
    personalization_storage: "denied", security_storage: "denied",
  };
  gtag("consent", "default", denied);
  gtag("set", "ads_data_redaction", true);
  gtag("consent", "update", { analytics_storage: "granted" });

  const s = document.createElement("script");
  s.async = true;
  if (IS_GTM) {
    window.dataLayer.push({ "gtm.start": Date.now(), event: "gtm.js" });
    s.src = "https://www.googletagmanager.com/gtm.js?id=" + encodeURIComponent(GA_ID);
  } else {
    window["ga-disable-" + GA_ID] = false;
    gtag("js", new Date());
    // Sends the page_view for the page as loaded (enhanced measurement
    // then follows history changes).
    gtag("config", GA_ID, { allow_google_signals: false, allow_ad_personalization_signals: false });
    s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(GA_ID);
  }
  document.head.appendChild(s);

  lastSent = location.pathname;
  if (current) sendStoryView();
}

function sendStoryView() {
  if (!loaded || !current || current.path === lastSent) return;
  lastSent = current.path;
  const params = { page_location: location.origin + current.path, page_title: current.title };
  // GTM: the container decides; a trigger on this event can send the view.
  if (IS_GTM) window.dataLayer.push({ event: "n30_story_view", ...params });
  else gtag("event", "page_view", params);
}

/** The player is showing this story (path like /story/<slug>-<uuid>), or
 *  nothing (null) once it closes. */
export function storyView(path, title) {
  if (!GA_ID) return;
  if (!path) { current = null; lastSent = null; return; }
  current = { path, title: title || document.title };
  sendStoryView();
}

function deleteGACookies() {
  try {
    const names = document.cookie.split(";").map((c) => c.split("=")[0].trim()).filter((n) => /^(_ga|_gid|_gat)/.test(n));
    const parts = location.hostname.split(".");
    const domains = [""];
    for (let i = 0; i < parts.length - 1; i++) domains.push("; domain=." + parts.slice(i).join("."));
    for (const n of names) for (const d of domains) document.cookie = n + "=; Max-Age=0; path=/" + d;
  } catch (e) { /* ignore */ }
}

function withdraw() {
  deleteGACookies();
  if (!loaded) return;
  gtag("consent", "update", { analytics_storage: "denied" });
  if (IS_GTM) {
    // A container may hold tags we can't switch off one by one: reload so
    // nothing from Google runs on this page any more.
    location.reload();
    return;
  }
  window["ga-disable-" + GA_ID] = true;
}

/* ── banner ─────────────────────────────────────────────────────── */

const CSS = `
.n30-consent{position:fixed;left:0;right:0;bottom:0;z-index:85;background:#1c3339;color:#ede9e0;border-top:1px solid rgba(237,233,224,.14);box-shadow:0 -8px 24px rgba(0,0,0,.35);font:14px/1.5 "IBM Plex Sans",system-ui,-apple-system,"Segoe UI",Arial,sans-serif;padding:12px 16px calc(12px + env(safe-area-inset-bottom,0px))}
.n30-consent-in{max-width:960px;margin:0 auto;display:flex;align-items:center;gap:12px 24px;flex-wrap:wrap}
.n30-consent p{margin:0;flex:1 1 320px}
.n30-consent a{color:#ede9e0;text-decoration:underline;text-decoration-color:#9db0b0;text-underline-offset:3px}
.n30-consent-b{display:flex;gap:10px;flex:0 0 auto}
.n30-consent button{min-width:112px;height:38px;padding:0 18px;border:1px solid #ede9e0;border-radius:3px;background:transparent;color:#ede9e0;font:600 14px/1 "IBM Plex Sans",system-ui,sans-serif;cursor:pointer}
.n30-consent button:hover{background:rgba(237,233,224,.1)}
.n30-consent button:focus-visible{outline:2px solid #f2a93b;outline-offset:2px}
@media(max-width:600px){.n30-consent-b{flex:1 1 100%}.n30-consent button{flex:1 1 0;min-width:0}}
html.n30-consent-open body{padding-bottom:var(--consent-h,0px)}
body.kb-open{--consent-h:0px}
body.kb-open .n30-consent{display:none}
`;

let bar = null;
let ro = null;

function setHeight() {
  const h = bar ? Math.ceil(bar.getBoundingClientRect().height) : 0;
  document.documentElement.style.setProperty("--consent-h", h + "px");
}

function closeBanner() {
  if (ro) { ro.disconnect(); ro = null; }
  window.removeEventListener("resize", setHeight);
  if (bar) { bar.remove(); bar = null; }
  document.documentElement.classList.remove("n30-consent-open");
  document.documentElement.style.removeProperty("--consent-h");
}

function choose(analytics) {
  const before = readChoice();
  saveChoice(analytics);
  closeBanner();
  if (analytics === "granted") loadGA();
  else if (before === "granted" || loaded) withdraw();
  else deleteGACookies();
}

/** Show the banner (first visit, or "Cookie settings"). */
export function openConsent() {
  if (!consentEnabled() || bar) return;
  if (!document.getElementById("n30-consent-css")) {
    const st = document.createElement("style");
    st.id = "n30-consent-css";
    st.textContent = CSS;
    document.head.appendChild(st);
  }
  bar = document.createElement("div");
  bar.className = "n30-consent";
  bar.setAttribute("role", "region");
  bar.setAttribute("aria-label", "Cookie choice");
  bar.innerHTML =
    '<div class="n30-consent-in"><p>News30 uses Google Analytics cookies to see how the site is used. ' +
    '<a href="/privacy">Privacy policy</a></p><div class="n30-consent-b">' +
    '<button type="button" data-c="granted">Accept</button>' +
    '<button type="button" data-c="denied">Decline</button></div></div>';
  bar.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest("button[data-c]");
    if (b) choose(b.getAttribute("data-c"));
  });
  document.body.appendChild(bar);
  document.documentElement.classList.add("n30-consent-open");
  setHeight();
  if (typeof ResizeObserver !== "undefined") { ro = new ResizeObserver(setHeight); ro.observe(bar); }
  window.addEventListener("resize", setHeight);
}

/** Once per page load, before the app renders. */
export function initConsent() {
  if (!consentEnabled()) return;
  // "Cookie settings" links in server-rendered footers (and anywhere else).
  document.addEventListener("click", (e) => {
    const a = e.target.closest && e.target.closest("[data-n30-cookies]");
    if (!a) return;
    e.preventDefault();
    openConsent();
  });
  // Same page, hash link (e.g. a pasted /#cookie-settings).
  window.addEventListener("hashchange", () => {
    if (location.hash !== "#cookie-settings") return;
    try { history.replaceState(history.state, "", location.pathname + location.search); } catch (e) { /* ignore */ }
    openConsent();
  });
  let reopen = false;
  if (location.hash === "#cookie-settings") {
    reopen = true;
    try { history.replaceState(history.state, "", location.pathname + location.search); } catch (e) { /* ignore */ }
  }
  const choice = readChoice();
  if (choice === "granted") loadGA();
  if (!choice || reopen) {
    if (document.body) openConsent();
    else document.addEventListener("DOMContentLoaded", openConsent, { once: true });
  }
}
