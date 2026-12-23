// scripts/story3d/upload.mjs <preparedDir> <video.mp4>
// Uploads PRIVATE (1600 quota units), never public.
//   DRAFT=true  no publish date, title marked [Draft], story not marked
//   otherwise   publishes itself tomorrow at ~19:05 Oslo (showcase Shorts
//               use 17:05 on Mon/Wed/Fri), so there is time to stop it in
//               Studio; the story gets showcased_at and is never reused
import fs from "fs/promises";
import path from "path";
import { getAccessToken, uploadPrivate } from "../showcase/youtube.js";
import { osloToUtc } from "../showcase/schedule.js";
import { buildTags, storyUrl } from "../youtube-metadata.js";
const [prep, file] = process.argv.slice(2); const DRAFT = process.env.DRAFT !== "false";
const tl = JSON.parse(await fs.readFile(path.join(prep, "timeline.json"), "utf8")); const { story } = tl;
const clean = (s) => String(s).replace(/[<>]/g, "");
const description = clean([
  "Watch the day's news in 30 seconds at https://www.news30.live", "",
  "The story behind the headline: " + story.headline, storyUrl(story), "Reported by " + story.source + (story.article_url ? ": " + story.article_url : ""), "",
  tl.topic === "stock" ? "Illustration: the 3D person, the office and the price line are generic. They do not show any real person, company office or real price data. General information, not investment advice." : "Illustration: the 3D runner is a generic figure that shows how this kind of injury usually happens. It does not show any real person or how anyone in the news was hurt. The kit and stadium are made up. General information, not medical advice.", "",
  "Sources:", ...tl.sources.filter((s) => s.url && s.url !== story.article_url).map((s) => "- " + (s.title ? s.title + " " : "") + s.url), "",
  "Animation: News30, made with Blender. Base figure: MakeHuman (CC0). Sound effects: Wyzowl, Kenney and OpenGameArt (CC0). Music: News30.", "", "#News #News30 #Shorts",
].join("\n")).slice(0, 4900);
const title = clean((DRAFT ? "[Draft] " : "") + tl.title).slice(0, 91) + " #Shorts";
let publishAt = null;
if (!DRAFT) { const d = new Date(Date.now() + 864e5); publishAt = new Date(osloToUtc(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate(), 19, 5)).toISOString(); }
const id = await uploadPrivate(await fs.readFile(file), { title, description, tags: buildTags(story), categoryId: tl.topic === "stock" ? "25" : "17", defaultLanguage: "en", defaultAudioLanguage: "en" }, publishAt, await getAccessToken());
console.log("[story3d] uploaded (private): https://studio.youtube.com/video/" + id + "/edit"); console.log("[story3d]", publishAt ? "publishes automatically at " + publishAt : "draft: no publish date, stays private until you change it");
const cost = JSON.parse(await fs.readFile(path.join(prep, "cost.json"), "utf8").catch(() => "null")); if (cost) console.log("[story3d] COST of this video: Gemini $" + (cost.gemini.tokensUsd + cost.gemini.searchUsd).toFixed(4) + ", Fish $" + cost.fish.usd.toFixed(4) + ", YouTube 1600 quota units");
if (!DRAFT) {
  const { createClient } = await import("@supabase/supabase-js");
  const { error } = await createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY).from("published_stories").update({ showcased_at: new Date().toISOString() }).eq("id", story.id);
  if (error) throw new Error("uploaded " + id + " but could not set showcased_at: " + error.message);
}
