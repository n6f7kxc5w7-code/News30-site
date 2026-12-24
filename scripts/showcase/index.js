// scripts/showcase/index.js
// 🎬 SHOWCASE SHORTS: YouTube-only promo Shorts that show News30
// itself. Run weekly by .github/workflows/showcase.yml.
//
// Three formats (scripts/showcase/formats.js), all built only from real
// rows in the database:
//   quiz     "Can you get 3/3?" → the story's video in a phone → its
//            real quiz with the answers revealed → "Comment your score."
//   week     the week's top 5 stories, ~4 s of each video, headline and
//            "Reported by <outlet>"
//   article  a generic made-up article page (ads, cookie banner,
//            paywall, "NOPE.") → "What if the news took 30 seconds?" →
//            the real story in the phone with callouts → end card
//
// Story picking: stories from the last 7 days ranked by how many
// distinct sessions reached video_25 (events table), among ready stories
// that still have a video_url and a 3-question quiz and have never been
// showcased. Sports, money, tech and science first; world/politics only
// if nothing else qualifies. Each story is used at most once, ever:
// published_stories.showcased_at is set after a successful upload.
//
// Every video goes up PRIVATE with publishAt on the next Monday (week),
// Wednesday (quiz) and Friday (article) at ~17:05 Oslo, so YouTube
// publishes it by itself and there is time to stop it in Studio.
// Never public at upload.
//
// Env:
//   SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
//   YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN
//   SHOWCASE_FORMATS     comma list, default "quiz,week,article"
//   SHOWCASE_MAX_UPLOADS 1-3, default 3 (quota: 1600 units each)
//   SHOWCASE_DRAFT       "true": upload as a private draft with NO
//                        publish date and don't mark stories as used
//   SHOWCASE_PUBLISH_AT  ISO time: publish then instead of on the format's
//                        own weekday, and upload only ONE video: the first
//                        format in SHOWCASE_FORMATS that has enough stories.
//                        Used by story3d.yml when no story fits a 3D shot.
//   SHOWCASE_OUT         folder to copy the rendered MP4s to (optional)
//
// Required migration (Supabase → SQL editor):
//   alter table published_stories
//     add column if not exists showcased_at timestamptz;
//   notify pgrst, 'reload schema';
//
// Exits non-zero (a red run) on any error, after cleaning up.

import { createClient } from "@supabase/supabase-js";
import fs from "fs/promises";
import os from "os";
import path from "path";
import { quizSpec, weekSpec, articleSpec, validQuiz } from "./formats.js";
import { renderShort, probe } from "./render.js";
import { showcaseSnippet } from "./metadata.js";
import { publishAtFor } from "./schedule.js";
import { getAccessToken, uploadPrivate, INSERT_UNITS } from "./youtube.js";
import { isMissingColumn } from "../../api/_optional-columns.js";

const DAYS = 7;
const HARD_MAX_UPLOADS = 3;
const ALL_FORMATS = ["quiz", "week", "article"];
const NEEDS = { quiz: 1, week: 5, article: 1 };
const MIN_VIDEO_SECONDS = { quiz: 6.3, week: 4.6, article: 8.3 };
const MIGRATION_SQL =
  "alter table published_stories add column if not exists showcased_at timestamptz;\nnotify pgrst, 'reload schema';";

// Preferred topics. Our categories are sports / finance / geopolitics;
// tech and science stories land in any of them, so the headline decides.
const PREFERRED_CATEGORIES = new Set(["sports", "finance"]);
const TECH_SCIENCE = /\b(ai|artificial intelligence|tech|technology|apple|google|microsoft|nvidia|openai|meta|amazon|tesla|chips?|semiconductors?|software|smartphones?|iphone|robots?|space|nasa|spacex|rockets?|satellites?|moon|mars|science|scientists?|researchers?|study|climate|energy|batter(y|ies)|electric vehicles?|vaccines?|medical|discovery|physics|dinosaurs?|ocean)\b/i;
export const preferred = (s) => PREFERRED_CATEGORIES.has(s.category) || TECH_SCIENCE.test(String(s.headline || ""));

const log = (...a) => console.log("[showcase]", ...a);

function env(name) {
  const v = process.env[name];
  if (!v) throw new Error("missing secret: " + name);
  return v;
}

/** story_id → number of distinct sessions that reached 25% in the window. */
async function sessionsReaching25(supabase, since) {
  const sessions = new Map();
  for (let from = 0; ; from += 1000) {
    const { data, error } = await supabase
      .from("events")
      .select("story_id, session_id")
      .eq("event", "video_25")
      .gte("at", since)
      .not("story_id", "is", null)
      .order("id", { ascending: true })
      .range(from, from + 999);
    if (error) throw new Error("could not read events: " + error.message);
    for (const r of data) {
      if (!r.session_id) continue;
      if (!sessions.has(r.story_id)) sessions.set(r.story_id, new Set());
      sessions.get(r.story_id).add(r.session_id);
    }
    if (data.length < 1000) break;
  }
  return new Map([...sessions].map(([k, v]) => [k, v.size]));
}

async function candidateStories(supabase, since, draft) {
  let base = "id, headline, script, category, source, article_url, video_url, quiz, created_at, showcased_at";
  let unusedOnly = true;
  const q = (cols) => {
    let r = supabase
      .from("published_stories")
      .select(cols)
      .eq("status", "ready")
      .not("video_url", "is", null)
      .not("quiz", "is", null);
    if (unusedOnly) r = r.is("showcased_at", null);
    return r.gte("created_at", since).order("created_at", { ascending: false }).limit(500);
  };
  let { data, error } = await q(base + ", youtube_title, entities");
  if (error && isMissingColumn(error, ["youtube_title", "entities"])) ({ data, error } = await q(base));
  if (error && isMissingColumn(error, ["showcased_at"])) {
    const msg = "published_stories.showcased_at is missing. Run once in Supabase → SQL editor:\n" + MIGRATION_SQL;
    // A draft never marks stories, so it can run before the migration.
    if (!draft) throw new Error(msg);
    console.warn("[showcase] ⚠️ " + msg + "\n(draft run: continuing without the used-story filter)");
    unusedOnly = false;
    base = base.replace(", showcased_at", "");
    ({ data, error } = await q(base + ", youtube_title, entities"));
    if (error && isMissingColumn(error, ["youtube_title", "entities"])) ({ data, error } = await q(base));
  }
  if (error) throw new Error("could not read stories: " + error.message);
  return data.filter(validQuiz);
}

async function download(url, dest) {
  const res = await fetch(url);
  if (!res.ok) throw new Error("HTTP " + res.status);
  await fs.writeFile(dest, Buffer.from(await res.arrayBuffer()));
}

async function main() {
  const DRAFT = /^(1|true|yes)$/i.test(process.env.SHOWCASE_DRAFT || "");
  const formats = (process.env.SHOWCASE_FORMATS || ALL_FORMATS.join(","))
    .split(",").map((s) => s.trim().toLowerCase()).filter(Boolean);
  for (const f of formats) if (!ALL_FORMATS.includes(f)) throw new Error("unknown format: " + f);
  const slot = process.env.SHOWCASE_PUBLISH_AT || "";
  if (slot && !(Date.parse(slot) - Date.now() >= 12 * 3600000)) throw new Error("SHOWCASE_PUBLISH_AT must be at least 12 hours ahead: " + slot);
  const maxUploads = slot ? 1 : Math.min(HARD_MAX_UPLOADS, Math.max(0, parseInt(process.env.SHOWCASE_MAX_UPLOADS || "3", 10) || 0));
  log("formats:", formats.join(", "), "| max uploads:", maxUploads, "(" + maxUploads * INSERT_UNITS + " quota units)", DRAFT ? "| DRAFT mode" : "");

  const supabase = createClient(env("SUPABASE_URL"), env("SUPABASE_SERVICE_ROLE_KEY"));
  const since = new Date(Date.now() - DAYS * 86400000).toISOString();

  const [counts, stories] = await Promise.all([sessionsReaching25(supabase, since), candidateStories(supabase, since, DRAFT)]);
  const rank = (a, b) => (counts.get(b.id) || 0) - (counts.get(a.id) || 0) || String(b.created_at).localeCompare(String(a.created_at));
  const pref = stories.filter(preferred).sort(rank);
  const rest = stories.filter((s) => !preferred(s)).sort(rank);
  const ordered = [...pref, ...rest];
  log(stories.length, "candidate stories (" + pref.length + " sports/money/tech/science), sessions data for", counts.size);

  const workDir = await fs.mkdtemp(path.join(process.env.RUNNER_TEMP || os.tmpdir(), "showcase-"));
  const errors = [];
  let uploaded = 0;
  try {
    const used = new Set();
    const videos = {}; // id → { file, seconds }
    async function take(n, minSeconds) {
      const out = [];
      for (const s of ordered) {
        if (out.length >= n) break;
        if (used.has(s.id)) continue;
        try {
          if (!videos[s.id]) {
            const file = path.join(workDir, s.id + ".mp4");
            await download(s.video_url, file);
            const info = await probe(file);
            videos[s.id] = { file, ...info };
          }
          if (videos[s.id].seconds < minSeconds || !videos[s.id].hasAudio) {
            log("skip", s.id, "(video " + videos[s.id].seconds.toFixed(1) + "s" + (videos[s.id].hasAudio ? "" : ", no audio") + ")");
            continue;
          }
          out.push(s);
          used.add(s.id);
        } catch (e) {
          log("skip", s.id, "(video not downloadable: " + (e.message || e) + ")");
          used.add(s.id);
        }
      }
      return out;
    }

    let token = null;
    for (const format of formats) {
      if (slot && uploaded) break;
      try {
        const picked = await take(NEEDS[format], MIN_VIDEO_SECONDS[format]);
        if (picked.length < NEEDS[format]) {
          if (slot && format !== formats[formats.length - 1]) {
            log("not enough stories for", format + ", trying the next format");
            for (const s of picked) used.delete(s.id);
            continue;
          }
          throw new Error("not enough eligible stories for " + format + " (need " + NEEDS[format] + ", found " + picked.length + ")");
        }
        log("──", format, "→", picked.map((s) => (s.headline || "").slice(0, 50) + " [" + (counts.get(s.id) || 0) + " sessions]").join(" | "));

        const secs = picked.map((s) => videos[s.id].seconds);
        const spec =
          format === "quiz" ? quizSpec(picked[0], secs[0]) :
          format === "article" ? articleSpec(picked[0], secs[0]) :
          weekSpec(picked, secs, weekRange(new Date()));
        const files = Object.fromEntries(picked.map((s) => [s.id, videos[s.id].file]));
        const outPath = path.join(workDir, "showcase-" + format + ".mp4");
        const r = await renderShort(spec, files, outPath, workDir);
        log("rendered", format, (r.bytes / 1048576).toFixed(1) + " MB,", r.seconds.toFixed(1) + "s");
        if (process.env.SHOWCASE_OUT) {
          await fs.mkdir(process.env.SHOWCASE_OUT, { recursive: true });
          await fs.copyFile(outPath, path.join(process.env.SHOWCASE_OUT, "showcase-" + format + ".mp4"));
        }

        if (uploaded >= maxUploads) {
          log("not uploading", format, "(max uploads for this run reached)");
          continue;
        }
        const snippet = showcaseSnippet(format, picked);
        if (DRAFT) snippet.title = ("[Draft] " + snippet.title).slice(0, 100);
        const publishAt = DRAFT ? null : slot ? new Date(slot).toISOString() : publishAtFor(format);
        token = token || (await getAccessToken());
        const id = await uploadPrivate(await fs.readFile(outPath), snippet, publishAt, token);
        uploaded++;
        log("✅ uploaded (private)", format + ":", "https://studio.youtube.com/video/" + id + "/edit");
        log("   title:", snippet.title);
        log("   " + (publishAt ? "publishes automatically at " + publishAt : "draft: no publish date, stays private until you change it"));

        if (!DRAFT) {
          const { error } = await supabase
            .from("published_stories")
            .update({ showcased_at: new Date().toISOString() })
            .in("id", picked.map((s) => s.id));
          if (error) throw new Error("uploaded " + id + " but could not set showcased_at: " + error.message);
        }
      } catch (e) {
        const msg = String((e && e.message) || e);
        errors.push(format + ": " + msg);
        console.error("[showcase] ❌", format + ":", msg);
        if (msg === "QUOTA_EXCEEDED") {
          console.error("[showcase] YouTube quota exhausted; stopping.");
          break;
        }
      }
    }
  } finally {
    await fs.rm(workDir, { recursive: true, force: true });
  }

  log("done:", uploaded, "uploaded,", uploaded * INSERT_UNITS, "quota units used,", errors.length, "error(s)");
  if (errors.length) {
    console.error("[showcase] failed:\n  " + errors.join("\n  "));
    process.exit(1);
  }
}

/** "14–20 December 2026": the 7 days the stories come from. */
export function weekRange(now) {
  const end = now;
  const start = new Date(now.getTime() - (DAYS - 1) * 86400000);
  const f = (d, o) => new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Oslo", ...o }).format(d);
  const sameMonth = f(start, { month: "long" }) === f(end, { month: "long" });
  return sameMonth
    ? f(start, { day: "numeric" }) + "–" + f(end, { day: "numeric", month: "long", year: "numeric" })
    : f(start, { day: "numeric", month: "long" }) + " – " + f(end, { day: "numeric", month: "long", year: "numeric" });
}

if (import.meta.url === "file://" + process.argv[1]) {
  main().catch((e) => {
    console.error("[showcase] fatal:", (e && e.message) || e);
    process.exit(1);
  });
}
