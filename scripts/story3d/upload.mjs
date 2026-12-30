// scripts/story3d/upload.mjs <preparedDir> <video.mp4>
// Uploads PRIVATE (1600 quota units), never public.
//   DRAFT=true  no publish date, title marked [Draft], story not marked
//   APPROVED_TITLE  (with DRAFT) the owner has seen this video and said yes:
//               this title, and YouTube makes it public 10 minutes later
//               (time to finish processing). By hand only.
//   otherwise   YouTube publishes it by itself at PUBLISH_AT (see slots.mjs),
//               always at least 12 hours after the upload, so there is time
//               to stop it in Studio. If the render took so long that this is
//               no longer 12 hours away, it moves to the next free time on
//               a day where it repeats nothing (ABOUT).
//               The story gets showcased_at and is never used again.
import fs from "fs/promises";
import path from "path";
import { getAccessToken, uploadPrivate } from "../showcase/youtube.js";
import { nextSlot, avoidFor, readAbout, aboutName, nameOf, osloTime, LEAD_HOURS } from "./slots.mjs";
import { clash, aboutOf } from "./cast.mjs";
import { templateOf } from "./library.mjs";
import { fill } from "./registry.mjs";
import * as saved from "./saved.mjs";
import { buildTags, storyUrl } from "../youtube-metadata.js";
const [prep, file] = process.argv.slice(2); const DRAFT = process.env.DRAFT !== "false";
const tl = JSON.parse(await fs.readFile(path.join(prep, "timeline.json"), "utf8")); const { story } = tl;
const ABOUT = process.env.ABOUT || tl.about || aboutName(aboutOf(templateOf(tl.topic), story, null, tl.place || tl.look));
const clean = (s) => String(s).replace(/[<>]/g, "");
const description = clean([
  "Watch the day's news in 30 seconds at https://www.news30.live", "",
  "The story behind the headline: " + story.headline, ...(/^hand:/.test(story.id) ? [] : [storyUrl(story)]), "Reported by " + story.source + (story.article_url ? ": " + story.article_url : ""), "",
  fill(templateOf(tl.topic).youtube.note, { key: (tl.subject && tl.subject.key) || "Generic models" }), "",
  "Sources:", ...tl.sources.filter((s) => s.url && s.url !== story.article_url).map((s) => "- " + (s.title ? s.title + " " : "") + s.url), "",
  "Animation: News30, made with Blender. Base figure: MakeHuman (CC0). Reflections: Poly Haven (CC0). Sound effects: Wyzowl, Kenney and OpenGameArt (CC0). Music: News30.", "", "#News #News30 #Shorts",
].join("\n")).slice(0, 4900);
const APPROVED = DRAFT ? (process.env.APPROVED_TITLE || "").trim() : "";
const title = clean(APPROVED || (DRAFT ? "[Draft] " : "") + tl.title).slice(0, 91) + " #Shorts";
let publishAt = APPROVED ? new Date(Date.now() + 10 * 6e4).toISOString() : null;
if (!DRAFT) {
  const at = Date.parse(process.env.PUBLISH_AT || ""); if (!at) throw new Error("PUBLISH_AT is missing");
  publishAt = new Date(at).toISOString();
  if (at - Date.now() < LEAD_HOURS * 36e5) { const about = readAbout(ABOUT), s = await nextSlot({ ok: async (at) => !about || !clash(about, await avoidFor(at)) }); if (!s) throw new Error("less than " + LEAD_HOURS + " hours to the publish time, and no later time is free for it"); console.log("::warning::The render took too long for " + osloTime(at) + "; moved to " + osloTime(s.at)); publishAt = s.at; }
}
const id = await uploadPrivate(await fs.readFile(file), { title, description, tags: buildTags(story), categoryId: templateOf(tl.topic).youtube.category, defaultLanguage: "en", defaultAudioLanguage: "en" }, publishAt, await getAccessToken());
console.log("[story3d] uploaded (private): https://studio.youtube.com/video/" + id + "/edit"); console.log("[story3d]", publishAt ? "publishes automatically " + osloTime(publishAt) + " (" + publishAt + ")" : "draft: no publish date, stays private until you change it");
const cost = JSON.parse(await fs.readFile(path.join(prep, "cost.json"), "utf8").catch(() => "null")); if (cost) console.log("[story3d] COST of this video: Gemini $" + (cost.gemini.tokensUsd + cost.gemini.searchUsd).toFixed(4) + ", Fish $" + cost.fish.usd.toFixed(4) + ", YouTube 1600 quota units");
if (!DRAFT) {
  // One line for the daily review list (daily-list.mjs).
  const about = readAbout(ABOUT) || {}; console.log("[list] " + JSON.stringify({ link: "https://studio.youtube.com/video/" + id + "/edit", at: publishAt, title: tl.title, headline: story.headline, source: story.source, article: story.article_url, ...about, seconds: tl.seconds, gemini: cost ? cost.gemini.tokensUsd + cost.gemini.searchUsd : null, lines: tl.lines.map((l) => l.text) }));
  if (process.env.GITHUB_OUTPUT) await fs.appendFile(process.env.GITHUB_OUTPUT, "slot=" + nameOf(publishAt) + "\nabout=" + ABOUT + "\n");
  console.log("::notice::Uploaded (private), publishes " + osloTime(publishAt) + ": https://studio.youtube.com/video/" + id + "/edit");
}
// For the rules on topics (variety.mjs). results.json has the views.
if (!DRAFT || APPROVED) {
  const had = (await saved.get("shorts")) || [], row = { at: publishAt, id, theme: tl.theme || "world", part: tl.part || null, title: APPROVED || tl.title, opening: tl.lines[0].text };
  await saved.put({ shorts: [...had.filter((r) => r.id !== id), row].slice(-60) }); console.log("[results] " + JSON.stringify(row));
}
// A story that was used is never picked again.
if ((!DRAFT || APPROVED) && !/^hand:/.test(story.id)) {
  const { createClient } = await import("@supabase/supabase-js");
  const { error } = await createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY).from("published_stories").update({ showcased_at: new Date().toISOString() }).eq("id", story.id);
  if (error) throw new Error("uploaded " + id + " but could not set showcased_at: " + error.message);
}
