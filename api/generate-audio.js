// /api/generate-audio.js
// 🔌 STEP 2 OF THE VIDEO PIPELINE — produces the script (optionally) and
// turns it into narration audio. Server-side only, so FISH_API_KEY,
// DEEPSEEK_API_KEY and the Supabase service_role key stay out of the
// browser.
//
// Gemini (paid tier) writes the script; DeepSeek is only the backup when
// Gemini errors. Comments below that say "DeepSeek" date from the months
// it was the only model. This task — a 70-word script, three search phrases
// and three quiz questions — doesn't need frontier-model reasoning,
// which is why a Flash-class model is a good fit here.
//
// Flow: create a video_jobs row -> (optionally generate the script via
// DeepSeek) -> call Fish Audio TTS -> upload the MP3 to Supabase
// Storage -> save the public URL back onto the job row -> return it.
//
// ─── WHY IMAGE QUERIES COME FROM HERE, NOT THE KEYWORD MAP ───────────
// generate-video.js has a hardcoded keyword map for picking stock photo
// search terms, but it can only recognise vocabulary it was written
// for — headlines like "Israel and Hamas agree ceasefire framework"
// score zero triggers and fall through to generic photos.
//
// So this endpoint asks DeepSeek for the script AND three stock-photo
// search phrases in the SAME call — no extra API round-trip, which
// matters against Vercel's 60s function limit. The phrases are stored
// on the job row and read directly by generate-video.js. The keyword
// map stays there as a fallback for when this returns nothing usable.
//
// ─── WHY QUIZ QUESTIONS COME FROM HERE TOO ───────────────────────────
// Same argument, same call. The front end's fallback generator can only
// ask about metadata already visible on the card — which outlet ran the
// story, which category it sits in — so a user could score full marks
// without watching. Questions written from the script test whether the
// video actually landed. Riding along in the existing request keeps
// this effectively free: one call produces narration, visuals and
// comprehension.
//
// ─── WHY THE FIRST SENTENCE HAS ITS OWN RULE BLOCK ───────────────────
// The first three published Shorts all lost ~43% of viewers on the
// swipe, within a point of each other, across wildly different
// distribution (604 views vs 37). Retention that consistent across that
// much variance is a FORMAT problem, not a story-quality one — and on
// Shorts the format decision that matters happens in the first two
// seconds. Average view duration was fine (18-24s of a ~30s video), so
// the body holds; it is the opening that leaks. Hence the hook rules
// below carry as much prompt weight as the whole rest of the script
// spec. Change one thing at a time and compare batch averages, not
// individual videos — at 37 views a percentage is noise.
//
// ─── WHY THE SUMMARY GETS PASSED IN ──────────────────────────────────
// The word count was wildly inconsistent — measured scripts ran 18, 32,
// 48 and 57 words against a 65-75 instruction, producing 13-21 second
// videos instead of 30. That was never the model ignoring the count.
// It was only ever given the HEADLINE, and the prompt (correctly)
// forbids inventing facts, so on a thin story there was genuinely
// nothing left to write. The 18-word one was a story with almost no
// substance in its title.
//
// The fix is more source material, not a louder instruction: NewsAPI
// already returns a one-or-two-sentence `description` alongside every
// title, which ingest.js now stores and process.js now forwards. With
// real detail to work from, a full-length script becomes possible
// without fabricating anything — and the scripts get better, not just
// longer. Length is a symptom; substance was the problem.

import { createClient } from "@supabase/supabase-js";
import { enforceRateLimit } from "./_rate-limit.js";
import { geminiGenerate, geminiConfigured, geminiFailureReason } from "./_gemini.js";
import { updateWithOptional } from "./_optional-columns.js";

const DEEPSEEK_MODEL = "deepseek-chat";
const DEEPSEEK_ENDPOINT = "https://api.deepseek.com/chat/completions";
// Raised from 700: the response now carries three questions with four
// options each on top of the script, and a truncated response fails the
// JSON parse outright rather than degrading gracefully.
const MAX_TOKENS = 1400;

// Bumped when the prompt changes in a way that could move retention, so
// published_stories rows can be grouped by prompt version when comparing
// batches. Without this, two weeks of videos are indistinguishable and
// the A/B is unrecoverable.
//   v2 — hook rules added
//   v3 — NewsAPI description passed in as source material
//   v4 — quiz must hinge on narration-only details
//   v5 — youtubeTitle added (SEO title for the YouTube upload)
//   v6 — first sentence = the single most surprising concrete fact;
//        second sentence = a reason to keep watching (the catch / the
//        stakes), paid off in the second half; keyFact for the opening
//        text card. Site data: of viewers who reach 25% (~7s) only
//        10-27% reach 50% (~15s), with or without sound, so the script
//        must give a reason to stay through seconds 7-15.
const SCRIPT_PROMPT_VERSION = 6;

const ALLOWED_ORIGINS = [
  "https://news30.live",
  "https://www.news30.live",
  "http://localhost:5173",
];

// Used if DeepSeek returns nothing usable — generate-video.js then
// falls back to its own keyword map, which is the pre-existing behaviour.
const EMPTY_QUERIES = [];

const SCRIPT_PROMPT = `You write short vertical news videos.

Return ONLY valid JSON. No markdown fences, no preamble, no trailing text.
Exact shape:
{"script":"...","keyFact":"...","youtubeTitle":"...","imageQueries":["...","...","..."],"entities":["..."],"quiz":[{"q":"...","opts":["...","...","...","..."],"correct":0}]}

You are given a Headline and, usually, a Summary. The Summary is the
outlet's own one-or-two-sentence account of the story and it is the
main thing you write from — mine it for the specifics that make a
script worth watching. The Headline alone is rarely enough.

script: 65-75 words of spoken narration for a 30-second vertical news
video. Plain spoken sentences only — no headings, no bullet points, no
stage directions, no speaker labels. Write numbers as words where it
reads more naturally aloud ("four point two five percent", not
"4.25%"), since this text is sent straight to a text-to-speech engine.

USING THE SOURCE MATERIAL:
- Take every concrete detail the Headline and Summary give you: the
  figures, the names, the places, the dates, the sequence of events,
  who said what.
- Only narrate what is stated in the Headline or Summary. Do NOT invent
  specific facts, figures, quotes, or outcomes you were not given.
- Do not pad. If the source material genuinely runs out before 65
  words, write a shorter script and stop. A tight 45-word script is
  better than 70 words of restatement and filler — and far better than
  70 words containing something you made up.
- Never restate the same fact twice in different words. If you find
  yourself doing that, you have run out of material: stop.

THE FIRST TWO SENTENCES decide whether anyone watches past fifteen
seconds. Write them first, and treat them as the hardest part.

SENTENCE ONE: the single most surprising concrete fact in the story.
- A number, a name, or a consequence: the thing a viewer would repeat
  to a friend. Pick the most surprising one, not the most official one.
- Start on the fact itself. No setup, no context first, no scene-
  setting, no "today" or "this week" intro.
- Ideally 8 words or fewer, never more than 10. It must finish inside
  the first two seconds.
- Never open with: "Today", "This week", "This morning", "Breaking",
  "In a major development", "Sources say", "It has been announced",
  "Reports suggest", "Here's", "Your news", or the name of any outlet.
- No question. No second-person address.
- State it flat. The fact carries it. Do not add words like "shocking",
  "stunning", "massive", or "unprecedented" unless the source says so.

SENTENCE TWO: a reason to keep watching.
- Either a catch that the rest of the script explains ("But there's a
  catch.", "But not everyone wins.", "But it isn't signed yet."), or a
  clear stakes line saying who is affected or what could happen next
  ("That could decide who goes down.", "Millions of mortgages are tied
  to it.").
- Vary the wording from story to story. Do not open every video with
  the same phrase.
- Only promise what the source material actually delivers. The catch or
  the stakes must be stated in the Headline or Summary, and the script
  must pay it off: explain the catch or spell out the stakes in its
  second half, not in the very next sentence. Never promise a twist
  the script doesn't contain.

THE REST: concrete details in order of interest, each sentence adding
something new, building to the payoff of sentence two, and ending on
what happens next if the source says. Every sentence must be true to
the source. A punchier sentence that overstates what you were given is
wrong, not better.

GOOD: "Black Friday shoppers spent ten point eight billion dollars
       online. But the way they paid is the real story."
GOOD: "Canada's prime minister has been suspended. And his party has
       no clear successor."
BAD:  "Today, Black Friday sales figures have been released, and here
       is what you need to know about this year's shopping."
BAD:  "In a stunning turn of events, the Canadian government has
       announced a major development regarding its leadership."

keyFact: the same surprising fact as sentence one, shortened to 3-6
words for a big text card shown on screen for the first two seconds.
- Written for reading, not speaking: digits and symbols ("$10.8bn
  online on Black Friday", "40-day truce agreed", "Core inflation 2.4%").
- No full stop, no quotation marks, no emoji, no hype words.
- True to the source, and no more than the script says.

youtubeTitle: the title of this video on YouTube, where people find it
by searching. Rules:
- Maximum 60 characters, including spaces.
- Start with the main name or keyword someone would search for: the
  person, team, company, country or thing the story is about. Then say
  plainly what happened. "Arsenal held 2–2 by Newcastle", not
  "Newcastle hold Arsenal in thriller".
- Factual and true to the source. It must not claim more than the
  script does.
- No clickbait: no questions, no "you won't believe", no "here's why",
  no hype words like "shocking" or "massive", no ALL CAPS.
- No emoji, no hashtags, no quotation marks, no trailing full stop.
- Never include the name of the outlet that reported it.
- Titles are read, not spoken: use digits for scores and figures
  ("2–2", "2.4%", "$40 trillion").

GOOD: "Jannik Sinner withdraws from US Open with knee injury"
GOOD: "US debt passes $40 trillion"
BAD:  "SHOCKING: Star pulls out of major tournament?! 😱"
BAD:  "Reuters: Arsenal and Newcastle draw"

imageQueries: exactly 3 stock-photo search phrases that visually
represent this story on Pexels. Rules:
- 2 to 4 words each.
- GENERIC and PHOTOGRAPHABLE. Stock libraries hold no photos of
  specific named events, named people, or specific buildings. Convert
  the subject into a visual concept instead.
- The 3 phrases must be visually DIFFERENT from each other, so the
  finished video does not show three near-identical shots.
- No proper nouns. No dates. No numbers.

entities: 1 to 3 named things this story is about, ordered most
specific first. These are looked up in a photo archive, so they must
be things a photographer would have photographed and someone would
have catalogued. Rules:
- People, companies, organisations, teams, countries, cities,
  landmarks, stadiums, vehicles, spacecraft. Anything with a
  Wikipedia page.
- MOST SPECIFIC FIRST. If the story is about a player, name the
  player before the team. If it names a stadium, the stadium before
  the city. A photo of the actual subject beats a photo of the
  category it belongs to.
- Use the name as an encyclopedia would title it: "Jannik Sinner",
  "SpaceX", "European Central Bank", "Silverstone Circuit".
- Prefer the enduring thing over the event. "US Open" not "US Open
  2026 second round"; "Formula One" not "Sunday's Grand Prix". The
  archive has the venue and the competitor, never last night.
- The Summary often names people and places the Headline leaves out —
  check it before returning an empty array.
- If the story names NO people, organisations or places at all —
  "inflation cools", "storms hit the coast" — return an empty array.
  That is rare. Most news is about someone or somewhere. Do not
  return empty just because the story is ordinary; look again for
  the country, the city, the institution or the industry body it
  involves.
- Never include the outlet that reported it.

quiz: exactly 3 multiple-choice questions testing whether someone
actually took in the script you just wrote. Rules:
- Every question must be answerable from the script alone. Do not ask
  about anything the script does not state.
- Ask about substance: what happened, to whom, what figure was given,
  what happens next.
- No question may be answerable from the headline alone — each must
  hinge on a detail only said in the narration (a number, a name, a
  reason, what happens next). NEVER ask which outlet reported it, what category
  it belongs to, or what the headline was — those test the interface,
  not the news, and can be answered without watching.
- Exactly 4 options each. All four must be plausible to someone who
  half-watched: same type of thing, same rough magnitude. An option
  that is obviously absurd gives the answer away for free.
- "correct" is the 0-based index of the right option.
- Vary which index is correct across the three questions.

Example — Headline: "Israel and Hamas agree ceasefire framework"
Summary: "Mediators in Cairo said the two sides had accepted a phased
framework covering a forty-day truce and staged humanitarian access,
though neither delegation has signed."
Note how the script opens on the forty days (the most concrete fact),
uses the missing signatures as the reason to keep watching, and pays
that off at the end. All of it comes from the Summary:
{"script":"Israel and Hamas have accepted a forty-day truce plan. But neither side has signed it yet. Mediators in Cairo say the framework is phased, with humanitarian access opening in stages rather than all at once. Both sides have accepted the outline. The signatures are the catch: until both delegations sign, it is only a framework. What happens next depends on whether either side puts its name to the plan.","keyFact":"40-day truce plan accepted","youtubeTitle":"Israel and Hamas agree 40-day ceasefire framework","imageQueries":["diplomatic negotiation table","united nations flags","handshake formal meeting"],"entities":["Israel","Hamas","Cairo"],"quiz":[{"q":"How long is the proposed truce?","opts":["Forty days","One week","Six months","Indefinite"],"correct":0},{"q":"What stage has the agreement reached?","opts":["Fully ratified","Accepted, but not yet signed","Rejected by both sides","Awaiting a public vote"],"correct":1},{"q":"How will humanitarian access open?","opts":["All at once","In stages","Only after a vote","Not at all"],"correct":1}]}

Example — Headline: "Core inflation cools to two point four percent"
Summary: "The reading is the lowest in more than a year. Policymakers
held rates and said they want several more months of data before
committing to cuts."
No person, organisation or place is named anywhere, so entities is
empty. This is the rare case:
{"script":"Core inflation has dropped to two point four percent. But rates aren't coming down yet. That is the lowest reading in more than a year. Even so, policymakers left rates exactly where they were. They say they want several more months of data before committing to any cuts. So the wait for a first cut goes on.","keyFact":"Core inflation 2.4%","youtubeTitle":"Core inflation cools to 2.4%, rates left on hold","imageQueries":["supermarket shelves shopper","currency banknotes closeup","stock chart screen"],"entities":[],"quiz":[{"q":"What figure did core inflation reach?","opts":["Three point one percent","Two point four percent","One point eight percent","Four point two percent"],"correct":1},{"q":"What did policymakers do with rates?","opts":["Held them","Cut them","Raised them","Suspended the meeting"],"correct":0},{"q":"What do they say they need first?","opts":["A new mandate","Several more months of data","A government request","Lower unemployment"],"correct":1}]}

Example — Headline: "Jannik Sinner withdraws from US Open with knee injury"
Summary: "The world number two pulled out hours before his second-round
match. His team said scans showed no structural damage."
Note the player comes before the tournament in entities, because a photo
of him is more use than a photo of a stadium:
{"script":"Jannik Sinner has quit the US Open hours before his match. But his team says it isn't as bad as it looks. The world number two pulled out of his second-round match with a knee injury. The reason for calm: his team says scans showed no structural damage.","keyFact":"Sinner out of US Open","youtubeTitle":"Jannik Sinner withdraws from US Open with knee injury","imageQueries":["tennis racket court","athlete knee strapping","empty stadium seats"],"entities":["Jannik Sinner","US Open (tennis)","Arthur Ashe Stadium"],"quiz":[{"q":"Why did he withdraw?","opts":["A knee injury","A wrist injury","Illness","A scheduling clash"],"correct":0},{"q":"What did the scans show?","opts":["A fracture","Ligament damage","No structural damage","Nothing conclusive"],"correct":2},{"q":"When did he pull out?","opts":["Hours before his second-round match","After losing the first set","Before the tournament began","During the final"],"correct":0}]}

Example — a thin story where the source material runs out. Headline:
"Kanter Freedom is not WNBA-eligible" with no usable Summary. The
correct response is a SHORT script, not padding:
{"script":"Enes Kanter Freedom is not WNBA-eligible. But one question is still open. The former NBA centre will not play in the league, and whether he faces an arena ban remains undecided.","keyFact":"Kanter Freedom not WNBA-eligible","youtubeTitle":"Enes Kanter Freedom ruled not WNBA-eligible","imageQueries":["empty basketball arena","basketball hoop closeup","sports press conference"],"entities":["Enes Kanter Freedom","WNBA"],"quiz":[{"q":"Which league did he previously play in?","opts":["The EuroLeague","The NBA","The G League","The NCAA"],"correct":1},{"q":"What position did he play?","opts":["Point guard","Shooting guard","Small forward","Centre"],"correct":3},{"q":"What remains undecided?","opts":["His salary","His retirement date","An arena ban","A trade"],"correct":2}]}`;

/* Models put the right answer at index 0 far too often. Shuffle the four
   options (Fisher-Yates) and move `correct` to wherever the right one
   landed, so position gives nothing away. */
function shuffleOptions(item) {
  const order = [0, 1, 2, 3];
  for (let i = order.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [order[i], order[j]] = [order[j], order[i]];
  }
  return {
    q: item.q,
    opts: order.map((k) => item.opts[k]),
    correct: order.indexOf(item.correct),
  };
}

// DeepSeek's JSON mode (response_format) makes malformed output less
// likely than plain prompting, but still parse defensively — a failure
// in the extras should cost us the extras, not the whole render.
function parseScriptResponse(raw) {
  if (!raw) return null;

  let cleaned = raw.replace(/```json/gi, "").replace(/```/g, "").trim();

  const first = cleaned.indexOf("{");
  const last = cleaned.lastIndexOf("}");
  if (first === -1 || last === -1 || last <= first) return null;
  cleaned = cleaned.slice(first, last + 1);

  let parsed;
  try {
    parsed = JSON.parse(cleaned);
  } catch {
    return null;
  }

  if (!parsed || typeof parsed.script !== "string" || !parsed.script.trim()) return null;

  const queries = Array.isArray(parsed.imageQueries)
    ? parsed.imageQueries
        .filter((q) => typeof q === "string" && q.trim().length > 1)
        .map((q) => q.trim().toLowerCase())
        .filter((q, i, arr) => arr.indexOf(q) === i) // drop duplicates
        .slice(0, 3)
    : EMPTY_QUERIES;

  // Validate every question rather than trusting the shape. A question
  // with three options, or a `correct` index pointing past the end of
  // the array, would render as a broken quiz in the player — better to
  // drop it here and let the front end fall back to its own questions.
  const quiz = Array.isArray(parsed.quiz)
    ? parsed.quiz
        .filter((item) =>
          item &&
          typeof item.q === "string" && item.q.trim().length > 5 &&
          Array.isArray(item.opts) && item.opts.length === 4 &&
          item.opts.every((o) => typeof o === "string" && o.trim()) &&
          Number.isInteger(item.correct) && item.correct >= 0 && item.correct < 4
        )
        .map((item) => shuffleOptions({
          q: item.q.trim(),
          opts: item.opts.map((o) => o.trim()),
          correct: item.correct,
        }))
        .slice(0, 3)
    : [];

  /* Named subjects for the Wikimedia Commons lookup in generate-video.js.
     Length-capped because an "entity" longer than about 60 characters is
     the model returning a sentence, which would search Commons for
     nonsense and waste a round trip. Deduped case-insensitively so
     "SpaceX" and "spacex" don't claim two of the three slots. */
  const entities = Array.isArray(parsed.entities)
    ? parsed.entities
        .filter((e) => typeof e === "string" && e.trim().length > 1 && e.trim().length <= 60)
        .map((e) => e.trim())
        .filter((e, i, arr) => arr.findIndex((x) => x.toLowerCase() === e.toLowerCase()) === i)
        .slice(0, 3)
    : [];

  return { script: parsed.script.trim(), keyFact: cleanKeyFact(parsed.keyFact), youtubeTitle: cleanYoutubeTitle(parsed.youtubeTitle), imageQueries: queries, entities, quiz };
}

/* keyFact goes on the opening text card in generate-video.js, big, for
   about two seconds, so it must be short. Anything over 8 words or 48
   characters is dropped (null) and the video falls back to the YouTube
   title or the first sentence. */
function cleanKeyFact(raw) {
  if (typeof raw !== "string") return null;
  const t = raw
    .replace(/[\p{Extended_Pictographic}\u200d\ufe0f]/gu, "")
    .replace(/[<>"“”]/g, "")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/[.\s]+$/, "");
  const words = t.split(" ").filter(Boolean).length;
  if (t.length < 4 || t.length > 48 || words > 8) {
    if (t) console.warn("[generate-audio] keyFact rejected:", t.slice(0, 90));
    return null;
  }
  return t;
}

/* The prompt asks for <= 60 chars, no emoji/hashtags/quotes, but models
   drift — enforce it here. Anything still over the limit after cleaning
   is dropped (null) rather than cut mid-phrase; scripts/upload.js then
   falls back to the cleaned headline. */
const YOUTUBE_TITLE_MAX = 60;
function cleanYoutubeTitle(raw) {
  if (typeof raw !== "string") return null;
  const t = raw
    .replace(/[\p{Extended_Pictographic}\u200d\ufe0f]/gu, "")
    .replace(/#\S+/g, "")
    .replace(/[<>"“”]/g, "")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/[.\s]+$/, "");
  if (t.length < 10 || t.length > YOUTUBE_TITLE_MAX) {
    if (t) console.warn("[generate-audio] youtubeTitle rejected (" + t.length + " chars):", t.slice(0, 90));
    return null;
  }
  return t;
}

/* Cheap sanity check on the opening line. Not a hard failure — a script
   that opens weakly is still publishable, and rejecting it would mean
   paying for a second DeepSeek call to fix a cosmetic problem. But it
   needs to show up in the logs, because the whole point of the prompt
   change is that the first two seconds are where retention is lost. If
   these warnings are frequent, the prompt is not landing and the fix is
   the prompt, not the parser. */
const WEAK_OPENERS = [
  /^in a (major|stunning|dramatic|significant)/i,
  /^(today|this week|this morning|recently|breaking|your news)\b/i,
  /^(sources say|reports suggest|it has been announced)/i,
  /^here'?s (what|why|how)/i,
  /^did you know/i,
];

function checkHook(script) {
  const firstSentence = (script.split(/(?<=[.!?])\s/)[0] || "").trim();
  const words = firstSentence.split(/\s+/).filter(Boolean).length;
  const weak = WEAK_OPENERS.some((re) => re.test(firstSentence));

  if (weak) {
    console.warn("[generate-audio] hook uses a banned opener:", firstSentence);
  } else if (words > 10) {
    console.warn("[generate-audio] hook is long (" + words + " words):", firstSentence);
  } else {
    console.log("[generate-audio] hook (" + words + "w):", firstSentence);
  }
  // Sentence two is the reason to keep watching (catch or stakes).
  const second = (script.split(/(?<=[.!?])\s/)[1] || "").trim();
  if (second) console.log("[generate-audio] keep-watching line:", second);
}

/* Script length is the number to watch after this change. It is logged
   next to whether a summary was available, because that is the whole
   hypothesis: no summary should correlate with short scripts, and a
   summary should let the model reach full length honestly. If scripts
   stay short WITH a summary present, the prompt is the problem. If they
   are only short without one, the fix is upstream — get better source
   material into ingest.js. */
function checkLength(script, hadDescription) {
  const words = script.split(/\s+/).filter(Boolean).length;
  const source = hadDescription ? "headline+summary" : "headline only";
  if (words < 40) {
    console.warn("[generate-audio] script is short (" + words + "w, " + source + ")");
  } else {
    console.log("[generate-audio] script " + words + "w (" + source + ")");
  }
}

/* Gemini first (paid tier), DeepSeek only when Gemini errors. Either way
   the same prompt and the same parser are used, so the scripts, image
   queries and quiz come out in the same shape. Returns which model wrote
   it, so the worker's log shows whether Gemini is really being used. */
async function callScriptModel(prompt, deepseekKey) {
  let fallback = "no-key";
  if (geminiConfigured()) {
    try {
      const { text, model } = await geminiGenerate({
        contents: [{ role: "user", text: prompt }],
        json: true,
        what: "news script",
        maxTokens: 2500,   // script, quiz and picture queries are about 900
        timeoutMs: 22000,
        totalMs: 34000,    // leave the rest of Vercel's 60s for narration
      });
      console.log("[generate-audio] script by", model);
      return { text, model };
    } catch (e) {
      console.error("[generate-audio] Gemini failed:", String(e.message || e).slice(0, 200));
      fallback = geminiFailureReason(e);
      if (!deepseekKey) throw new Error("Script generation failed (Gemini)");
    }
  }
  if (!deepseekKey) throw new Error("No script model configured (set GEMINI_API_KEY)");

  const upstream = await fetch(DEEPSEEK_ENDPOINT, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + deepseekKey, // header, never a query string
    },
    body: JSON.stringify({
      model: DEEPSEEK_MODEL,
      max_tokens: MAX_TOKENS,
      response_format: { type: "json_object" },
      messages: [{ role: "user", content: prompt }],
    }),
  });
  const data = await upstream.json().catch(() => ({}));
  if (!upstream.ok) {
    // Logged, never returned — upstream error payloads can echo request
    // context back. 402 here = DeepSeek balance is empty.
    console.error("[generate-audio] DeepSeek error", upstream.status, JSON.stringify(data));
    throw new Error("Script generation failed (DeepSeek " + upstream.status + ")");
  }
  console.log("[generate-audio] script by DeepSeek (backup)");
  const text = (data.choices && data.choices[0] && data.choices[0].message && data.choices[0].message.content || "").trim();
  return { text, model: DEEPSEEK_MODEL + " (gemini: " + fallback + ")" };
}

async function generateScript(headline, category, apiKey, description) {
  /* The summary is the difference between a 70-word script and an
     18-word one. Without it the model has only the headline to work
     from and correctly refuses to invent detail, so it stops early.
     Trimmed and length-capped: NewsAPI sometimes returns a truncated
     paragraph with a "[+1423 chars]" tail, and there is no value in
     paying for tokens on boilerplate. */
  const summary = (description || "").trim().slice(0, 600);

  const prompt =
    SCRIPT_PROMPT +
    "\n\nHeadline: " + headline +
    (summary ? "\nSummary: " + summary : "") +
    "\nCategory: " + (category || "news");

  const { text, model } = await callScriptModel(prompt, apiKey);
  const raw = text.trim();

  const parsed = parseScriptResponse(raw);
  if (!parsed) {
    console.error("[generate-audio] could not parse script response:", raw.slice(0, 400));
    throw new Error("Script generation returned an unusable response");
  }

  if (!parsed.imageQueries.length) {
    console.warn("[generate-audio] model returned no usable imageQueries; falling back to keyword map");
  }
  if (!parsed.quiz.length) {
    console.warn("[generate-audio] model returned no usable quiz; front end will fall back to generated questions");
  }
  // Not a warning — plenty of stories genuinely have no named subject,
  // and forcing entities onto those is the failure mode to watch for.
  console.log("[generate-audio] keyFact:", parsed.keyFact || "(none — video falls back to the YouTube title)");
  console.log("[generate-audio] youtubeTitle:", parsed.youtubeTitle || "(none — upload falls back to headline)");
  console.log(
    "[generate-audio] entities:",
    parsed.entities.length ? parsed.entities.join(" | ") : "(none — thematic story)"
  );

  checkHook(parsed.script);
  checkLength(parsed.script, !!summary);

  return { ...parsed, model };
}

export default async function handler(req, res) {
  /* This endpoint spends money on every call — DeepSeek, then Fish Audio
     narration billed per character — and it's the entry point to the
     whole render chain. It used to be reachable by anyone who found the
     URL, which meant one person with curl could drain the month's budget
     in an afternoon.

     Two callers are legitimate. process.js sends x-pipeline-secret (the
     same header that bypasses the rate limit further down), and anything
     calling in from outside the pipeline would use a bearer token. Accept
     either, reject everything else. */
  const secret = process.env.CRON_SECRET;
  if (!secret) {
    console.error("[generate-audio] CRON_SECRET not configured — refusing to run");
    res.status(500).json({ error: "Not configured" });
    return;
  }
  const pipelineSecret = process.env.PIPELINE_SECRET || secret;
  const bearerOk = req.headers.authorization === "Bearer " + secret;
  const pipelineOk =
    req.headers["x-pipeline-secret"] === secret ||
    req.headers["x-pipeline-secret"] === pipelineSecret;
  if (!bearerOk && !pipelineOk) {
    res.status(401).json({ error: "Unauthorized" });
    return;
  }

  const origin = req.headers.origin;
  if (origin && ALLOWED_ORIGINS.includes(origin)) {
    res.setHeader("Access-Control-Allow-Origin", origin);
  }
  res.setHeader("Vary", "Origin");
  res.setHeader("Access-Control-Allow-Methods", "POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type");
  if (req.method === "OPTIONS") { res.status(200).end(); return; }

  if (req.method !== "POST") {
    res.status(405).json({ error: "Use POST" });
    return;
  }

  // Kill switch — set PIPELINE_ENABLED=false in Vercel to stop all
  // generation instantly, no redeploy needed.
  if (process.env.PIPELINE_ENABLED === "false") {
    res.status(503).json({ error: "Pipeline is currently disabled" });
    return;
  }

  // Much tighter than ask-ai: every call spends DeepSeek AND Fish Audio
  // credits, and narration is billed per character. The pipeline worker
  // bypasses this via x-pipeline-secret — see _rate-limit.js.
  if (!(await enforceRateLimit(req, res, "generate-audio", 5, 60))) return;

  // Two accepted call shapes:
  //   { storyId, script }                             — script supplied (test harness)
  //   { storyId, headline, description, category }    — generate script + queries + quiz
  // Passing a script explicitly always wins, so the test page keeps
  // working exactly as before and stays useful for isolating TTS issues
  // without spending an AI call. Note that path produces no quiz — there
  // is no generated script for the model to write questions from.
  //
  // `description` is optional: older queued rows predate the column, and
  // NewsAPI occasionally returns an article with no summary at all. Both
  // fall back to headline-only generation, which is exactly the old
  // behaviour — shorter scripts, but never a failed render.
  try {
    res.status(200).json(await generateAudio(req.body || {}));
  } catch (e) {
    res.status(e.status || 500).json({ error: e.message || "Audio generation failed", jobId: e.jobId });
  }
}

const fail = (status, message, extra) => Object.assign(new Error(message), { status }, extra);

/**
 * The actual work: script + narration for one story, saved on a new
 * video_jobs row. Called by the endpoint above and, in-process, by
 * scripts/render-queue.js on GitHub Actions. Throws on any failure.
 */
export async function generateAudio({ storyId, script: providedScript, headline, category, description, imageQueries: providedQueries }) {
  if (!storyId) throw fail(400, "storyId is required");
  if (!providedScript && !headline) throw fail(400, "Either script or headline is required");

  const fishKey = process.env.FISH_API_KEY;
  const voiceId = process.env.FISH_VOICE_ID;
  const supabaseUrl = process.env.VITE_SUPABASE_URL;
  const serviceKey = process.env.SUPABASE_SERVICE_ROLE_KEY;
  const deepseekKey = process.env.DEEPSEEK_API_KEY;

  if (!fishKey || !voiceId || !supabaseUrl || !serviceKey) {
    console.error("[generate-audio] missing config", {
      FISH_API_KEY: !!fishKey,
      FISH_VOICE_ID: !!voiceId,
      VITE_SUPABASE_URL: !!supabaseUrl,
      SUPABASE_SERVICE_ROLE_KEY: !!serviceKey,
    });
    throw fail(500, "Server is not configured for audio generation");
  }
  if (!providedScript && !deepseekKey && !geminiConfigured()) {
    console.error("[generate-audio] no GEMINI_API_KEY or DEEPSEEK_API_KEY, but script generation was requested");
    throw fail(500, "Server is not configured for script generation");
  }

  const supabase = createClient(supabaseUrl, serviceKey);

  // Create the job row up front so there's a record even if a later step fails.
  const { data: job, error: insertErr } = await supabase
    .from("video_jobs")
    .insert({ story_id: storyId, status: "generating_script" })
    .select()
    .single();

  if (insertErr) {
    console.error("[generate-audio] job insert failed:", insertErr);
    throw fail(500, "Failed to create job");
  }

  try {
    // 1) Script + image queries + quiz.
    let script = providedScript;
    let imageQueries = Array.isArray(providedQueries) ? providedQueries.slice(0, 3) : [];
    let entities = [];
    let quiz = [];
    let youtubeTitle = null;
    let keyFact = null;
    // Only meaningful when we generated the script ourselves — a supplied
    // script came from the test harness and belongs to no prompt version.
    let promptVersion = null;
    let scriptModel = null;

    if (!script) {
      const generated = await generateScript(headline, category, deepseekKey, description);
      script = generated.script;
      if (!imageQueries.length) imageQueries = generated.imageQueries;
      entities = generated.entities;
      quiz = generated.quiz;
      youtubeTitle = generated.youtubeTitle;
      keyFact = generated.keyFact;
      promptVersion = SCRIPT_PROMPT_VERSION;
      scriptModel = generated.model;
    }

    // Persist all three before TTS — if narration fails, the script,
    // queries and questions survive on the row and the job can be
    // retried cheaply without paying for another AI call.
    // youtube_title is optional: if the column hasn't been migrated yet,
    // the rest still saves (a failed update here would lose the script).
    await updateWithOptional(supabase, "video_jobs", job.id, {
      script,
      youtube_title: youtubeTitle,
      key_fact: keyFact,
      image_queries: imageQueries.length ? imageQueries : null,
      entities: entities.length ? entities : null,
      quiz: quiz.length ? quiz : null,
      script_prompt_version: promptVersion,
      status: "generating_audio",
      updated_at: new Date().toISOString(),
    }, ["youtube_title", "key_fact"]);

    // 2) Fish Audio TTS — returns raw MP3 bytes in the response body.
    const ttsRes = await fetch("https://api.fish.audio/v1/tts", {
      method: "POST",
      headers: {
        Authorization: "Bearer " + fishKey,
        "Content-Type": "application/json",
        model: "s2.1-pro-free", // 🔌 Free under fair use through end of July 2026 — switch to "s2-pro" before real launch (no uptime/latency guarantee on the free tier).
      },
      body: JSON.stringify({
        text: script,
        reference_id: voiceId,
        format: "mp3",
      }),
    });

    if (!ttsRes.ok) {
      const detail = await ttsRes.text().catch(() => "");
      console.error("[generate-audio] Fish Audio failed:", ttsRes.status, detail.slice(0, 400));
      throw new Error("Narration failed (" + ttsRes.status + ")");
    }

    const audioBuffer = Buffer.from(await ttsRes.arrayBuffer());

    // 3) Upload the MP3 to the public "media" bucket.
    const filePath = "narration/" + job.id + ".mp3";
    const { error: uploadErr } = await supabase.storage
      .from("media")
      .upload(filePath, audioBuffer, { contentType: "audio/mpeg", upsert: true });

    if (uploadErr) {
      console.error("[generate-audio] storage upload failed:", uploadErr);
      throw new Error("Storage upload failed");
    }

    // 4) Public URL — bucket is public, so this link is stable.
    const { data: publicUrlData } = supabase.storage.from("media").getPublicUrl(filePath);
    const audioUrl = publicUrlData.publicUrl;

    // 5) Ready for video assembly.
    await supabase
      .from("video_jobs")
      .update({ status: "audio_ready", audio_url: audioUrl, updated_at: new Date().toISOString() })
      .eq("id", job.id);

    return { jobId: job.id, audioUrl, script, keyFact, youtubeTitle, imageQueries, entities, quiz, scriptPromptVersion: promptVersion, scriptModel };
  } catch (e) {
    console.error("[generate-audio] failed:", e);
    await supabase
      .from("video_jobs")
      .update({ status: "failed", error: String(e).slice(0, 500), updated_at: new Date().toISOString() })
      .eq("id", job.id);

    throw fail(500, e.message || "Audio generation failed", { jobId: job.id });
  }
}
