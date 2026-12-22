// scripts/story3d/upload.mjs <preparedDir> <video.mp4>
// Uploads as a PRIVATE draft with no publish date (1600 quota units).
import fs from "fs/promises";
import path from "path";
import { getAccessToken, uploadPrivate } from "../showcase/youtube.js";
import { buildTags, storyUrl } from "../youtube-metadata.js";
import { TITLE, SOURCES } from "./story.mjs";
const [prep, file] = process.argv.slice(2);
const { story } = JSON.parse(await fs.readFile(path.join(prep, "timeline.json"), "utf8"));
const description = [
  "Watch the day's news in 30 seconds at https://www.news30.live", "",
  "Illustration only: the animation uses a generic mannequin to show how hamstring strains usually happen. It does not show Bryce Underwood or how that injury occurred. Recovery times are a general guide, not medical advice.", "",
  "The story: " + story.headline, storyUrl(story), "Reported by " + story.source + (story.article_url ? ": " + story.article_url : ""), "", ...SOURCES, "",
  "Animation: News30, made with Blender. Base figure: MakeHuman (CC0).", "", "#News #News30 #Shorts",
].join("\n");
const id = await uploadPrivate(await fs.readFile(file), { title: TITLE, description, tags: buildTags(story), categoryId: "17", defaultLanguage: "en", defaultAudioLanguage: "en" }, null, await getAccessToken());
console.log("[story3d] private draft: https://studio.youtube.com/video/" + id + "/edit");
