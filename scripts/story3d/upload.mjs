// scripts/story3d/upload.mjs <preparedDir> <video.mp4>
// Uploads PRIVATE (1600 quota units), never public.
//   DRAFT=true  no publish date, title marked [Draft], story not marked
//   otherwise   YouTube publishes it by itself at PUBLISH_AT (see slots.mjs),
//               always at least 12 hours after the upload, so there is time
//               to stop it in Studio. If the render took so long that this is
//               no longer 12 hours away, it moves to the next free time.
//               The story gets showcased_at and is never used again.
import fs from "fs/promises";
import path from "path";
import { getAccessToken, uploadPrivate } from "../showcase/youtube.js";
import { nextSlot, nameOf, osloTime, LEAD_HOURS } from "./slots.mjs";
import { buildTags, storyUrl } from "../youtube-metadata.js";
const [prep, file] = process.argv.slice(2); const DRAFT = process.env.DRAFT !== "false";
const tl = JSON.parse(await fs.readFile(path.join(prep, "timeline.json"), "utf8")); const { story } = tl;
const clean = (s) => String(s).replace(/[<>]/g, "");
const description = clean([
  "Watch the day's news in 30 seconds at https://www.news30.live", "",
  "The story behind the headline: " + story.headline, storyUrl(story), "Reported by " + story.source + (story.article_url ? ": " + story.article_url : ""), "",
  { stock: "Illustration: the 3D person, the office and the price line are generic. They do not show any real person, company office or real price data. General information, not investment advice.",
    scale: "Illustration: the 3D model is generic and drawn at the reported size. It is not an exact model of the real thing, and the person is not a real person.",
    crowd: "Illustration: " + (tl.subject && tl.subject.key ? tl.subject.key + ". " : "") + "The people and things shown are generic and do not show any real person or place.",
    body: "Illustration: the 3D figure and the organs are simplified and do not show any real person. General information, not medical advice.",
    contact: "Illustration: the 3D players are generic figures that show how this kind of injury can happen. They do not show any real person, or how anyone in the news was hurt. The kits, stadium, score and clock are made up. General information, not medical advice.",
    injury: "Illustration: the 3D runner is a generic figure that shows how this kind of injury can happen. It does not show any real person or how anyone in the news was hurt. The kit, stadium, score and clock are made up. General information, not medical advice." }[tl.topic], "",
  "Sources:", ...tl.sources.filter((s) => s.url && s.url !== story.article_url).map((s) => "- " + (s.title ? s.title + " " : "") + s.url), "",
  "Animation: News30, made with Blender. Base figure: MakeHuman (CC0). Reflections: Poly Haven (CC0). Sound effects: Wyzowl, Kenney and OpenGameArt (CC0). Music: News30.", "", "#News #News30 #Shorts",
].join("\n")).slice(0, 4900);
const title = clean((DRAFT ? "[Draft] " : "") + tl.title).slice(0, 91) + " #Shorts";
let publishAt = null;
if (!DRAFT) {
  const at = Date.parse(process.env.PUBLISH_AT || ""); if (!at) throw new Error("PUBLISH_AT is missing");
  publishAt = new Date(at).toISOString();
  if (at - Date.now() < LEAD_HOURS * 36e5) { const s = await nextSlot(); if (!s) throw new Error("less than " + LEAD_HOURS + " hours to the publish time, and no later time is free"); console.log("::warning::The render took too long for " + osloTime(at) + "; moved to " + osloTime(s.at)); publishAt = s.at; }
}
const id = await uploadPrivate(await fs.readFile(file), { title, description, tags: buildTags(story), categoryId: { stock: "25", crowd: "25", scale: "28", body: "28" }[tl.topic] || "17", defaultLanguage: "en", defaultAudioLanguage: "en" }, publishAt, await getAccessToken());
console.log("[story3d] uploaded (private): https://studio.youtube.com/video/" + id + "/edit"); console.log("[story3d]", publishAt ? "publishes automatically " + osloTime(publishAt) + " (" + publishAt + ")" : "draft: no publish date, stays private until you change it");
const cost = JSON.parse(await fs.readFile(path.join(prep, "cost.json"), "utf8").catch(() => "null")); if (cost) console.log("[story3d] COST of this video: Gemini $" + (cost.gemini.tokensUsd + cost.gemini.searchUsd).toFixed(4) + ", Fish $" + cost.fish.usd.toFixed(4) + ", YouTube 1600 quota units");
if (!DRAFT) {
  if (process.env.GITHUB_OUTPUT) await fs.appendFile(process.env.GITHUB_OUTPUT, "slot=" + nameOf(publishAt) + "\n");
  console.log("::notice::Uploaded (private), publishes " + osloTime(publishAt) + ": https://studio.youtube.com/video/" + id + "/edit");
  const { createClient } = await import("@supabase/supabase-js");
  const { error } = await createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY).from("published_stories").update({ showcased_at: new Date().toISOString() }).eq("id", story.id);
  if (error) throw new Error("uploaded " + id + " but could not set showcased_at: " + error.message);
}
