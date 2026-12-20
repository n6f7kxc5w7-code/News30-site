// scripts/showcase/formats.js
// Timelines for the three showcase formats. Pure functions: given real
// story rows (and each video's real duration) they return everything the
// renderer needs: what the page draws when, which video clips play where
// inside the phone, the sound effects, and the narration windows the
// music ducks under. Nothing here invents a fact: every headline, outlet,
// quiz question and option comes from the database row.

import { cleanHeadline } from "../youtube-metadata.js";

export const W = 1080;
export const H = 1920;
export const FPS = 30;

// Phone screens (the hole the real video shows through). Both sit inside
// the Shorts safe area: below the top 220px, above the bottom 420px and
// clear of the right 140px (x + w + bezel <= 940).
export const PHONE_BIG = { x: 210, y: 300, w: 520, h: 924 };
export const PHONE_SMALL = { x: 255, y: 250, w: 430, h: 764 };

export const CATEGORY_LABEL = { sports: "Sports", finance: "Money", geopolitics: "World" };

function quizOf(story) {
  let q = story.quiz;
  if (typeof q === "string") {
    try { q = JSON.parse(q); } catch { q = null; }
  }
  if (!Array.isArray(q)) return [];
  return q.filter((x) =>
    x && typeof x.q === "string" && x.q.trim() &&
    Array.isArray(x.opts) && x.opts.length === 4 && x.opts.every((o) => typeof o === "string" && o.trim()) &&
    Number.isInteger(x.correct) && x.correct >= 0 && x.correct < 4
  ).map((x) => ({ q: x.q.trim(), opts: x.opts.map((o) => o.trim()), correct: x.correct }));
}
export const validQuiz = (story) => quizOf(story).length >= 3;

const storyCard = (s) => ({
  headline: cleanHeadline(s.headline),
  source: String(s.source || "").trim(),
  category: CATEGORY_LABEL[s.category] || "News",
});

/* 1 · Quiz challenge
   0.0  hook: "Can you get 3/3?"
   2.5  the story's video in the phone, with its narration (up to 11 s)
   …    three real quiz questions, 3 s each, answer revealed at 1.9 s
   …    "Comment your score. news30.live" */
export function quizSpec(story, videoSeconds) {
  const quiz = quizOf(story).slice(0, 3);
  if (quiz.length < 3) throw new Error("story " + story.id + " has no usable 3-question quiz");
  const HOOK = 2.5;
  const VID = Math.min(11, Math.max(6, videoSeconds - 0.3));
  if (videoSeconds < 6.3) throw new Error("video too short for the quiz format (" + videoSeconds.toFixed(1) + "s)");
  const Q = 3.0, REVEAL = 1.9, END = 2.5;
  const qStart = HOOK + VID;
  const seconds = qStart + quiz.length * Q + END;
  const sfx = [{ t: 0.05, type: "whoosh" }, { t: HOOK - 0.2, type: "whoosh" }, { t: qStart - 0.15, type: "whoosh" }];
  quiz.forEach((_, i) => {
    sfx.push({ t: qStart + i * Q + 0.05, type: "pop" });
    sfx.push({ t: qStart + i * Q + REVEAL, type: "ding" });
  });
  sfx.push({ t: qStart + quiz.length * Q, type: "whoosh" });
  return {
    format: "quiz",
    mood: "quiz",
    seconds,
    duck: [[HOOK, HOOK + VID]],
    sfx,
    clips: [{ storyId: story.id, from: 0, dur: VID, at: HOOK, rect: PHONE_BIG, audio: true }],
    page: {
      format: "quiz",
      story: storyCard(story),
      quiz,
      t: { HOOK, VID, Q, REVEAL, END, qStart, seconds },
    },
  };
}

/* 2 · This week in 30 seconds
   0.0  title card with the real date range
   2.2  five stories, ~4 s of each video, headline and "Reported by …"
   …    end card. Story audio is not used (five cut-off narrations would
        be noise); the music carries it. */
export function weekSpec(stories, videoSeconds, range) {
  if (stories.length < 5) throw new Error("the weekly format needs 5 stories");
  const TITLE = 2.2, EACH = 4, END = 2.8;
  const seconds = TITLE + stories.length * EACH + END;
  const sfx = [{ t: 0.05, type: "whoosh" }];
  const clips = stories.map((s, i) => {
    const vs = videoSeconds[i];
    if (!(vs >= EACH + 0.6)) throw new Error("video too short for the weekly format: " + s.id);
    sfx.push({ t: TITLE + i * EACH - 0.15, type: "whoosh" });
    return { storyId: s.id, from: 0.5, dur: EACH, at: TITLE + i * EACH, rect: PHONE_SMALL, audio: false };
  });
  sfx.push({ t: TITLE + stories.length * EACH - 0.1, type: "pop" });
  return {
    format: "week",
    mood: "week",
    seconds,
    duck: [],
    sfx,
    clips,
    page: {
      format: "week",
      stories: stories.map(storyCard),
      range,
      t: { TITLE, EACH, END, seconds },
    },
  };
}

/* 3 · Article vs News30
   0.0  a generic, made-up article page scrolls: ads, cookie banner,
        paywall, then a "NOPE." stamp (no real outlet, no real branding)
   7.0  "What if the news took 30 seconds?"
   9.6  the real story in the phone, with its narration, and three
        callouts about the site
   …    news30.live end card
   No reading time is shown: we don't store the original article's
   length, so any number would be made up. */
export function articleSpec(story, videoSeconds) {
  const PAGE = 7.0, ASK = 2.6, END = 3.2;
  const VID = Math.min(12, Math.max(8, videoSeconds - 0.3));
  if (videoSeconds < 8.3) throw new Error("video too short for the article format (" + videoSeconds.toFixed(1) + "s)");
  const vStart = PAGE + ASK;
  const seconds = vStart + VID + END;
  const q = quizOf(story);
  return {
    format: "article",
    mood: "article",
    seconds,
    duck: [[vStart, vStart + VID]],
    sfx: [
      { t: 0.9, type: "pop" },     // cookie banner
      { t: 2.2, type: "tick" },    // ad
      { t: 3.6, type: "pop" },     // paywall
      { t: 5.2, type: "stamp" },   // NOPE.
      { t: PAGE - 0.15, type: "whoosh" },
      { t: vStart - 0.15, type: "whoosh" },
      { t: vStart + 0.4, type: "tick" },
      { t: vStart + VID / 3, type: "tick" },
      { t: vStart + (2 * VID) / 3, type: "tick" },
      { t: vStart + VID - 0.1, type: "whoosh" },
    ],
    clips: [{ storyId: story.id, from: 0, dur: VID, at: vStart, rect: PHONE_BIG, audio: true }],
    page: {
      format: "article",
      story: storyCard(story),
      quizCount: q.length,
      t: { PAGE, ASK, VID, END, vStart, seconds },
    },
  };
}
