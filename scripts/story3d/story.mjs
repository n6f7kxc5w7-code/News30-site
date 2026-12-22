// scripts/story3d/story.mjs
// The one test story for the "sprint → hamstring injury" template.
//
// Written by hand from the ESPN report stored in our database (STORY_ID)
// plus general medical guidance. Rules for this format:
//  - The person's name appears only in narration and text. The figure is a
//    generic mannequin and every shot carries an "Illustration" label.
//  - The report does not say how the injury happened or how bad it was, so
//    the animation explains how hamstring strains USUALLY happen and the
//    recovery times are labelled as a general guide.

export const STORY_ID = "6dc3f48e-cf65-474c-b954-57dcf5d6198f";

// The run stops if the stored story no longer says what the script claims.
export const MUST_MENTION = ["Underwood", "hamstring", "expected to start", "Ohio State", "ESPN"];

// One narration clip per beat, so picture and voice always line up.
export const BEATS = [
  { id: "sprint", text: "A hamstring can give out in one stride. Michigan quarterback Bryce Underwood had been dealing with a hamstring injury." },
  { id: "slow", text: "It usually happens here: the leg swings forward, and the stretched hamstring has to brake it." },
  { id: "xray", text: "Overload it, and muscle fibers tear. That's a strain." },
  { id: "pull", text: "The runner pulls up." },
  { id: "card", text: "Mild strains can heal within three weeks. Partial tears take four to eight. A full tear, three months or more." },
  { id: "story", text: "ESPN's sources still expected Underwood to start against Ohio State." },
];

export const RECOVERY = [
  { name: "Mild strain", time: "up to ~3 weeks", weeks: 3, color: "#F2A93B" },
  { name: "Partial tear", time: "4–8 weeks", weeks: 8, color: "#E9924A" },
  { name: "Full tear", time: "3 months or more", weeks: 13, color: "#E07A5F", open: true },
];

export const STORY_CARD = { name: "Bryce Underwood", role: "Michigan quarterback", line: "Expected to start vs. Ohio State, sources told ESPN", foot: "ESPN report, 26 Nov 2026" };

export const TITLE = "[Draft] How a hamstring gives out in one stride #Shorts";
export const SOURCES = [
  "Recovery times (general guide): Cleveland Clinic https://my.clevelandclinic.org/health/articles/hamstring",
  "Sports Medicine Australia https://sma.org.au/resources/injury-fact-sheets/hamstring-strain/",
  "Healthline https://www.healthline.com/health/hamstring-tear",
];
