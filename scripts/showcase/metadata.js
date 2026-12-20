// scripts/showcase/metadata.js
// YouTube title, description and tags for the showcase Shorts. Titles
// come from a small set of hook templates per format, rotated by ISO
// week so the channel doesn't repeat itself every Sunday. The outlet's
// name appears only as credit ("reported by …"), never in a title.

import { buildTags, buildSnippet, cleanHeadline, storyUrl } from "../youtube-metadata.js";

const SITE = "https://www.news30.live";
const TITLE_SUFFIX = " #Shorts";
const MAX_TAGS = 12;
const TAGS_CHAR_LIMIT = 450;

export const TITLES = {
  quiz: [
    "Can you get 3/3 on this story?",
    "Watch the clip, then answer 3 questions",
    "3 questions on one news story. How many can you get?",
  ],
  week: [
    "This week in 30 seconds",
    "5 stories from this week, 4 seconds each",
    "Missed the news this week? Here it is in 30 seconds",
  ],
  article: [
    "What if the news took 30 seconds?",
    "No paywall, no pop-ups: the news in 30 seconds",
    "Skip the cookie banner. Get the story.",
  ],
};

export function isoWeek(d = new Date()) {
  const t = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()));
  const day = t.getUTCDay() || 7;
  t.setUTCDate(t.getUTCDate() + 4 - day);
  const y0 = new Date(Date.UTC(t.getUTCFullYear(), 0, 1));
  return Math.ceil(((t - y0) / 86400000 + 1) / 7);
}

export function showcaseTitle(format, when = new Date()) {
  const list = TITLES[format];
  return list[isoWeek(when) % list.length] + TITLE_SUFFIX;
}

const credit = (s) => (s.source ? "reported by " + String(s.source).trim() : "");

function mergeTags(lists) {
  const tags = [];
  let total = 0;
  for (const t of lists.flat()) {
    const tag = String(t || "").replace(/[<>,"]/g, "").trim();
    if (!tag || tags.some((x) => x.toLowerCase() === tag.toLowerCase())) continue;
    if (tags.length >= MAX_TAGS || total + tag.length > TAGS_CHAR_LIMIT) break;
    tags.push(tag);
    total += tag.length + 1;
  }
  return tags;
}

/** stories: the real rows shown in the video, in order. */
export function showcaseSnippet(format, stories, when = new Date()) {
  const first = "Watch the day's news in 30 seconds at " + SITE;
  const lines = [first, ""];
  if (format === "quiz") {
    const s = stories[0];
    lines.push(
      "The quiz is about this story: " + cleanHeadline(s.headline) + ".",
      "Full story, sources and the quiz: " + storyUrl(s),
      s.source ? "Source: AI-condensed summary of reporting by " + s.source + "." : "",
      "",
      "Comment your score."
    );
  } else if (format === "week") {
    lines.push("Five stories from News30 this week:");
    stories.forEach((s, i) => lines.push((i + 1) + ". " + cleanHeadline(s.headline) + (credit(s) ? " (" + credit(s) + ")" : "") + ": " + storyUrl(s)));
  } else {
    const s = stories[0];
    lines.push(
      "The article page at the start is a made-up example, not a real news site.",
      "",
      "The story in this video: " + cleanHeadline(s.headline) + ".",
      "Full story, sources and a quiz: " + storyUrl(s),
      s.source ? "Source: AI-condensed summary of reporting by " + s.source + "." : ""
    );
  }
  lines.push("", "News30: the day's news in 30 seconds, with the source credited on every story.", "", "#News #News30 #Shorts");
  const description = lines.filter((l, i, a) => !(l === "" && a[i - 1] === "")).join("\n").slice(0, 4900);

  const base = buildSnippet(stories[0]);
  return {
    title: showcaseTitle(format, when),
    description,
    tags: mergeTags([["News30", "news in 30 seconds", format === "quiz" ? "news quiz" : "news"], ...stories.map(buildTags)]),
    categoryId: format === "week" ? "25" : base.categoryId,
    defaultLanguage: "en",
    defaultAudioLanguage: "en",
  };
}
