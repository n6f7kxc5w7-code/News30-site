// scripts/render-queue.js
// 🎬 STAGE 2 OF THE PIPELINE — turns queued stories into published videos.
// Run by .github/workflows/process.yml on GitHub Actions, not on Vercel:
// FFmpeg is the only CPU-heavy work in the project, and this repo is
// public, so its Actions minutes are free.
//
// For each `pending` story, oldest first: claim it (api/_queue.js), write
// the script and narration (api/generate-audio.js), render, upload and
// publish (api/generate-video.js). Same functions the Vercel endpoints
// use, called in-process, so the output is identical.
//
// One bad story doesn't stop the rest: it goes back for one retry, the
// queue continues, and the run still ends red (exit 1) at the end.
//
// Secrets: SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, GEMINI_API_KEY,
//   PEXELS_API_KEY, FISH_API_KEY, FISH_VOICE_ID
// Optional: DEEPSEEK_API_KEY (backup script model), GEMINI_MODEL
// Kill switch: repo VARIABLE PIPELINE_ENABLED=false (the Vercel variable
//   of the same name only stops the Vercel endpoints).

import { createClient } from "@supabase/supabase-js";
import { claimStory, nextPending, recordFailure, releaseStaleClaims } from "../api/_queue.js";

// Stop starting new stories after this; the job's own timeout is longer.
const TIME_BUDGET_MS = 25 * 60000;

const env = process.env;
if (env.PIPELINE_ENABLED === "false") {
  console.log("[render-queue] PIPELINE_ENABLED=false — not rendering");
  process.exit(0);
}

// The shared modules read the Vercel name for this one.
env.VITE_SUPABASE_URL ||= env.SUPABASE_URL;

const missing = [
  "VITE_SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "GEMINI_API_KEY",
  "PEXELS_API_KEY", "FISH_API_KEY", "FISH_VOICE_ID",
].filter((k) => !env[k]);
if (missing.length) {
  console.error("[render-queue] missing secrets:", missing.join(", "));
  process.exit(1);
}
if (!env.DEEPSEEK_API_KEY) {
  console.warn("::warning::DEEPSEEK_API_KEY is not set, so there is no backup if Gemini fails");
}

const { generateAudio } = await import("../api/generate-audio.js");
const { renderVideo } = await import("../api/generate-video.js");
const supabase = createClient(env.VITE_SUPABASE_URL, env.SUPABASE_SERVICE_ROLE_KEY);

/* A rejected key would otherwise burn both attempts of every queued
   story before anyone noticed. Checked before the first claim; neither
   call costs anything. */
async function checkKeys() {
  const bad = [];
  const probe = async (name, url, headers) => {
    const r = await fetch(url, { headers, signal: AbortSignal.timeout(20000) }).catch(() => null);
    if (r && [400, 401, 403].includes(r.status)) bad.push(name + " (" + r.status + ")");
  };
  await Promise.all([
    probe("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1", { "x-goog-api-key": env.GEMINI_API_KEY }),
    probe("PEXELS_API_KEY", "https://api.pexels.com/v1/search?query=city&per_page=1", { Authorization: env.PEXELS_API_KEY }),
  ]);
  if (bad.length) throw new Error("key rejected: " + bad.join(", "));
}

async function processStory(story) {
  const audio = await generateAudio({
    storyId: story.id,
    headline: story.headline,
    description: story.description || null,
    category: story.category,
  });
  const video = await renderVideo({ jobId: audio.jobId, headline: story.headline, category: story.category });

  // renderVideo logs a failed publish instead of throwing (the video is
  // already safe in storage). Here that must count as a failure.
  const { data, error } = await supabase
    .from("published_stories").select("status, video_url").eq("id", story.id).single();
  if (error) throw new Error("could not confirm the publish: " + error.message);
  if (data.status !== "ready" || !data.video_url) {
    throw new Error("rendered but not published (status " + data.status + ")");
  }
  return { model: audio.scriptModel, words: audio.script.split(/\s+/).filter(Boolean).length, seconds: video.durationSeconds };
}

async function main() {
  const started = Date.now();
  let done = 0;
  const failures = [];

  await releaseStaleClaims(supabase);
  let story = await nextPending(supabase);
  if (!story) {
    console.log("[render-queue] queue empty");
    return;
  }
  await checkKeys();

  for (; story; story = await nextPending(supabase)) {
    if (Date.now() - started > TIME_BUDGET_MS) {
      console.log("[render-queue] time budget used — the rest waits for the next run");
      break;
    }
    if (!(await claimStory(supabase, story))) {
      console.log("[render-queue] already claimed elsewhere:", story.id);
      continue;
    }
    const t = Date.now();
    console.log("\n[render-queue] ▶", story.category, "—", story.headline.slice(0, 80));
    try {
      const r = await processStory(story);
      done++;
      console.log(
        "[render-queue] ✅", story.id, "—", r.words + "w,", r.seconds + "s video, script by", r.model + ",",
        "took", ((Date.now() - t) / 1000).toFixed(0) + "s"
      );
      if (!String(r.model).startsWith("gemini")) {
        console.warn("::warning::[render-queue] script for " + story.id + " came from the backup (" + r.model + ") — check the Gemini credits");
      }
    } catch (e) {
      const message = String((e && e.message) || e);
      const status = await recordFailure(supabase, story, message);
      failures.push(story.id);
      console.error("::error::[render-queue] story " + story.id + " failed (now " + status + "): " + message.replace(/\s+/g, " ").slice(0, 300));
    }
  }

  console.log("\n[render-queue] done —", done, "published,", failures.length, "failed");
  if (failures.length) process.exitCode = 1;
}

main().catch((e) => {
  console.error("::error::[render-queue] " + String((e && e.message) || e));
  process.exitCode = 1;
});
