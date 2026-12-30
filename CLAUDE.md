# News30: notes for Claude

30-second AI-written news videos at https://www.news30.live. React SPA (`src/App.jsx`), server-rendered pages (`api/seo.js`), Supabase (Postgres + Storage), automated video pipeline, YouTube uploads. More detail in `README.md`; database access rules in `SECURITY.md`.

- Build check: `npm run build`. Vercel deploys production from `main`.
- The repo is **public**, and so are its Actions logs. Never print or commit secrets, and never give a secret a `VITE_` prefix (that ships it to the browser; it is how the Gemini key leaked in July 2026).

## Where things run

| What | Where | Entry point |
| --- | --- | --- |
| Pages, sitemap | Vercel | `api/seo.js` |
| Ask AI | Vercel | `api/ask-ai.js` |
| Pick and queue stories, delete old media | Vercel, called by `ingest.yml` every 4 h (and Vercel Cron, 07:00 UTC) | `api/cron/ingest.js` |
| **Script, narration, FFmpeg render, publish** | **GitHub Actions**, after each ingest and every 15 min | `process.yml` → `scripts/render-queue.js` |
| **YouTube: 3D "Story behind the headline"**, 1 a day | GitHub Actions, checked every hour | `story3d.yml` → `scripts/story3d/` |
| YouTube: regular news videos | **Off** (GitHub Actions) | `upload.yml` → `scripts/upload.js` |
| Showcase Shorts | **Off**; `showcase.yml` by hand | `scripts/showcase/` |

**Keep heavy work off Vercel.** Anything that runs FFmpeg or waits on slow APIs belongs in Actions (free, unlimited minutes for a public repo). GitHub's schedules are best-effort and often hours late, which is why `process.yml` also starts when ingest finishes.

### Render worker

- `scripts/render-queue.js` calls `generateAudio()` and `renderVideo()` from `api/generate-audio.js` and `api/generate-video.js` in-process.
- Claiming, retries and stale claims live in `api/_queue.js`. A story is claimed atomically (`pending` → `generating`) before any work. One retry, then `failed`.
- Any failed story turns the run red; the rest of the queue still publishes.
- Secrets needed in GitHub: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, `PEXELS_API_KEY`, `FISH_API_KEY`, `FISH_VOICE_ID`, plus `DEEPSEEK_API_KEY` as backup.
- **The switch:** while `GEMINI_API_KEY` or `PEXELS_API_KEY` is missing in GitHub, `process.yml` falls back to the old Vercel worker (`api/cron/process.js`) with a warning on the run. Once Actions rendering is proven, that endpoint and the HTTP handlers in `api/generate-*.js` can be deleted.
- Kill switches: repo variable `PIPELINE_ENABLED=false` stops the Actions worker; the Vercel env var of the same name stops ingest and the Vercel endpoints.

### What goes to YouTube

The site makes and publishes its own videos; YouTube gets other ones. Everything is uploaded **private** with a publish time at least 12 hours ahead, so there is time to check it in YouTube Studio and stop it.

- **Main:** 3D "Story behind the headline", live at **18:00 Oslo time**; at 3 a day also **22:00 and 01:00** (noon, 4 pm and 7 pm in New York: most viewers are in the US). `scripts/story3d/slots.mjs`.
- **3 a day only when the owner says so:** after 3 in a row were published without a failed run **and** the owner said they look good. Then set `STORY_SHORTS_PER_DAY` to `3`.
- **Variety:** the videos of one day (a New York date, so 01:00 belongs to the evening before) have different categories, templates and main sets, at most one sports video, and never the same template twice in a row. `aboutOf()` and `clash()` in `cast.mjs`. `scale` and `crowd` both use `open ground`, so they never share a day.
- **Topics** (`variety.mjs`, the owner's rules): at most 1 injury video in every 5, the same body part never twice within 14 days. The first 5 Shorts from 30 December 2026 on have 5 different themes: space or giant machines, nature, money, tech, a sports story without an injury (`plan` in `results.json`); after that never the same theme twice in a row. Runs that name a story or template by hand skip this.
- **The friend test:** the picker also scores 1-10 whether something huge, surprising or almost unbelievable really happened this week and a 15-year-old would tell a friend. Under 8 = no video (`FRIEND` in `script.mjs`).
- **Titles** (`titleProblems()`): 3 to 7 words, say what happened, no colon, no question, no textbook words, completely true. Model: "SpaceX just caught an entire rocket".
- **Results table:** `scripts/story3d/results.json`, printed by `node scripts/story3d/variety.mjs`. Views are filled in by hand, because our YouTube login can't read them; the picker sees the best ones. The file is public. Shorts uploaded later are also in `gemini_saved`, key `shorts`, and as a `[results]` line in the upload log: copy that row into the file when the numbers come in.
- **Quality first:** no strong story (7/10 and every check passed) = no video at that time. Never lower a score to fill it. At most per-day + 2 new scripts are started a day.
- **All videos of a day are uploaded 12 hours before its first one goes public.** A day opens 37.5 hours ahead. A run that booked a video starts the next run (job `again`), because GitHub starts far fewer scheduled runs than planned.
- **Daily list:** a scheduled Claude session runs `node scripts/story3d/daily-list.mjs` at 07:44 Oslo time and sends the owner the links, scripts, failures and the "in a row" count.
- **Errors are red.** A failed try is repeated by the next run; after 2 failed tries that time stays empty. If only the last step failed (picture check, upload), run by hand with `publish` and `frames_from` = that run: the finished frames are reused and it does not count as a try.
- Booked times and tries are workflow artifacts (`slot-<time>`, `try-<time>`), not database rows. Deleting a `slot-…` artifact frees its time.
- Quota: Google now counts uploads in their own bucket, 100 a day by default. Even at the old price of 1,600 units, 3 a day = 4,800 of 10,000.

| Variable (GitHub → Settings → Secrets and variables → Actions → Variables) | Default | Effect |
| --- | --- | --- |
| `STORY_SHORTS_PER_DAY` | `1` | `2` = 18:00 and 22:00, `3` = also 01:00, `0` = none |
| `SHOWCASE_FALLBACK` | off | `true`: a showcase Short (quiz, article, weekly top 5) takes a time without a 3D video |
| `UPLOAD_NEWS_SHORTS` | off | `true` uploads the regular news videos again. Mind the quota: 6 a day fit in total |
| `SHOWCASE_WEEKLY` | off | `true` brings back the separate Sunday batch of 3 showcase Shorts |
| `STORY_VOICE_ID` | news voice | Fish voice (ID or its page link) |
| `PIPELINE_ENABLED` | on | `false` stops this and the site pipeline |

With news uploads off, new stories have no YouTube copy, so story pages older than the video retention become plain transcript pages.

### 3D "Story behind the headline"

`story3d.yml` → `scripts/story3d/`. By hand it makes a private draft without a date, unless `publish` is on. 1080×1920, 24 fps, about 30 s.

- **Templates:** one JSON file each in `templates/`, see "Template library" below.
- **Never** a real person, tragedies with victims, crime, war or politics: `avoid()` filters our stored text, and the picker is told the same. A real name appears only on the headline card and in the title, never in the narration.
- **Script** (`script.mjs`), 70-100 words, about 30 s, lines of 2-10 words. **Story first, never a lesson:** at most one short explaining idea or comparison. Body part names, numbers and healing times are labels, bars and figures on screen, never spoken; `problems()` in `library.mjs` rejects "it's called", "its job is" and spoken numbers (only the made-up clock and score may be said). Structure: a moment with stakes, action, "slow down / freeze", one impact word alone, one reaction, the twist, the tie-in, the fixed last line.
- **How a script is made** (`script.mjs`, about 7 Gemini calls, all batches): one Google Search → 3 drafts in one answer → a separate call scores them on hook, tension, clarity, pacing and accuracy and runs the **swipe test** (it flags every line where a 15-year-old would get bored or feel lectured) → **the final script, the only call that may think** → fact-check against the saved sources + scores of the final text (hook 8+). Slips in form are repaired by code (`tidy()`), refused claims get the checker's own correction or are cut, and only new words are checked again. If that is not enough there is **one** rewrite, then the story is out for good.
- **Made up on purpose:** the nameless player, the scoreboard's clock and score. Everything else on screen or said must be in the sources.
- **Voice** (`narrate.mjs`): one Fish take per line; each line's `delivery` sets speed, level, reverb and tone tag (`VOICE`). Joined with the exact pauses: 400 ms before the impact word, 600 ms after. A bad line is recorded again on its own. `VOICE_SPEED` (workflow input `voice_speed`) multiplies all speeds. Voice from the **repository variable** `STORY_VOICE_ID`.
- **Shot plan** (`planShots()`): sets (place or grid lab), camera moves, freeze, transitions, overlays, and the log line `change check`: something new at least every 2.5 s, or a cutaway is added.
- **Picture:** `sets.py` (night stadium with crowd, floodlights and scoreboard; the grid lab; grass, dirt and sweat), `places.py`, `scene.py`, `shots.py` (cameras), `motion.py` (movement, foot lock), `anatomy.py` / `organs.py`, `props.py`, `outfits.py`. `render.py`: Cycles on CPU, Khronos PBR Neutral, bloom, 15 parallel runners. `overlay.html`: captions, callouts, meters, freeze look, grade, grain.
- **Sound** (`sound.mjs`): tense synthesised music, different per story, about 13.5 dB under the voice (15 on slow lines, 12 while it builds up); effects from `assets/sfx/` (**CC0 only**), one exactly on every punch word; -14 LUFS, max -1 dBTP, measured after encoding.
- **The card** (healing times, key figures) never covers his head: `beside()` in `shots.py` frames those shots for it, and `clearOfFace()` in `overlay.html` moves or shrinks the card by where his head really is (4th value in `track.json`). The log line `card:` says where it ended up.
- **Quality check** (`qc.mjs`), only for videos that get uploaded: Gemini looks at one test frame per shot before the render (a broken shot gets another camera, then a plain shot) and at six stills of the finished video (artifact `stills`). Broken pictures stop the upload.
- **Spending:** see "Gemini costs" below. Fish credit is checked before the script is written; no credit stops the run red. No DeepSeek fallback: without search grounding there is no video.
- No bones breaking and no cuts: those stories are skipped. Share prices: no investment advice; the chart is a drawing without a scale. Scale and crowd: the size or number on screen is fact-checked, and the label says what one figure or block stands for. Body: no medical advice, never a named person's illness. ACL stories have their own close-up: only that ligament tears.
- Read a script before rendering it: run with `script_only`, then again with `script_from` = that run id. Script **and** voice are kept; `make: new voice` records a new take.
- `drafts.json`: hand-written scripts by story id, which win over the generator in manual runs.
- The character, "The Runner", is the same in every video and in the channel avatar: smooth grey athletic mannequin, no face, and the chunky striped hair from `runner.py` (our own design). Clothes and place follow the story, chosen by `lookOf()` in `library.mjs`. Always generic: teal and cream, no real kits, badges, names, numbers, stadiums or company offices. Never model a real person. Never use or imitate Roblox's hair, avatar body, logo or name. No gore.
- **Colours: strong and clean, made in the render** (`look.py`; high-quality scenes: `hq/vivid.py`), view transform Khronos PBR Neutral. The owner's choice: a video **opens at strength 3 ("maximum") and is down to strength 1 ("vibrant") in its last shot**, a little less colour and light at every cut (`strength()`, `FROM`, `TO`, `EXPOSURE`, `DEPTH`). Every place has one hero colour (`FAMILY`, `PLACE`: a new set needs a line there) and a rim light in the opposite colour. The Runner's turquoise is his alone: other teal things take the cool colour of the place, and his navy suit is turquoise. X-ray: healthy tissue electric blue and cyan, amber while it holds, coral-red once it is hurt. Skin stays natural at every strength. No saturation filter afterwards: `overlay.html` leaves frames alone when `track.json` says `look`. Labels amber, key word in the captions `#FFB01F`. `STORY_LOOK=0` / `HQ_VIVID=0` = the old look.
- **Export is tagged Rec.709** and converted to it (`assemble.mjs`), so YouTube shows the same colours.
- Outside files and their licences: `assets/CREDITS.md` (CC0 only).

### Template library

`scripts/story3d/templates/<id>.json` is a template; `node scripts/story3d/registry.mjs` lists and checks them all. A file names what it is for (`fits`), what the picker must choose (`pick`), its shots and what each is for, places, props (`assets`), overlays, sound cues, camera order, the writer's brief, its hard limits, the research questions and the YouTube note.

- **Building blocks** (`blocks.mjs`): every place, overlay, transition and shot with its camera moves. A template may only use names from there. How they look: `places.py`, `sets.py`, `shots.py`, `acts.py`, `organs.py`, `props.py` (3D), `overlay.html`, `sound.mjs`.
- **Picker** (`choose()` in `script.mjs`): Gemini reads every new story once (the answer is saved) and returns a template, a reason and a fit score, or "skip" with a reason. 7/10 or more is made, best fit first. Reasons are in the log.
- **`status`:** `live` = in the daily rotation. `test` = only used when a manual run names it (`template` input). **A new template starts as `test` and becomes `live` only after its private test draft, made from a real recent story, passed QC and was looked at.**
- **Never the same template twice in a row**, nor twice a day: each run leaves an artifact `about.<template>.<category>.<sets>`; `slots.mjs` reads those of the videos around it and the picker leaves them out. If nothing else fits, the time stays empty.
- **Rules for every template:** no real people, brands, logos, kits or products; generic models only; facts from the saved sources only. Stories mainly about deaths or victims, violent crime, war violence or terror are filtered out by `avoid()` before any model reads them. Politics and disasters are out too, unless a template says `"allows": ["politics"]` or `["disaster"]` (map explainer, how a decision works, Earth forces: the science or the process, never sides or casualties).
- **Adding one:** write the JSON and a fixed script in `fixtures/<id>.json`; new shots go in `blocks.mjs` and `acts.py`; preview locally (`--stub`); then `make: test render` as often as needed (**no Gemini, no Fish, no upload**: it uses the free stand-in voice saved in `fixtures/voice/`, made once per script with `fixtures/voice.mjs`; the finished video is also in the log as base64). Only when the picture is right: one real script and its private draft; then set `live`. **Never write new scripts to test the picture:** on 24 December 2026 that used up the whole Gemini credit in half an hour.

| Template | Group | Fits | Status |
| --- | --- | --- | --- |
| `injury` | Sports | injury without contact | live |
| `contact` | Sports | tackle or collision: knee, ankle, ACL | live |
| `head-impact` | Sports | concussion, helmets, head-injury rules | test |
| `ball-physics` | Sports | one kick, throw or shot (football, soccer, basketball, baseball) | test |
| `transfer-money` | Sports | fee, contract, salary: the pile at real size, then houses, cars… | test |
| `body-stress` | Sports | what extreme effort does to heart, lungs, brain, legs | test |
| `stock` | Money | share price moves of 5% or more | live |
| `scale` | Universal | one thing at its real size, 3 to 1,000 m | live |
| `crowd` | Universal | a big number as people, money or miles | live |
| `body` | Health | an organ or the bloodstream | live |

**Still to build, in this order,** about 4 per batch: record crowd (Sports); where the money goes, factory (Money); how it works, data and hacks (never real hacking steps), energy and EVs, new gadget (Tech); rocket and orbit, space scale, weather, Earth forces, nature discovery (Science); how a medicine works, health study (Health); map explainer, how a decision works (World: neutral, no politicians, no sides). New places they need: space, map and globe, trading floor, factory, nature.

### 3D asset library

`scripts/story3d/kit/`: finished sets, props, people, outfits and movements, so a new template only names what it needs. All modelled in code (no downloads), so there is nothing to license; how to use and add things: `kit/README.md`. All names: `kit/catalog.json` (`python -m kit.catalog` writes it; `registry.mjs` stops on a name that is not there).

- **Every set** has day and night light, at least 5 moving details and exactly 3 camera moves, and passes `python -m kit.stage "<set>" out check`. Look at two stills and the 3-second clip before committing one.
- **What is there:** 59 sets (sports, city and home, money, tech, space, nature, health, world), 354 props, 20 Runner outfits, 51 movements, 31 kinds of background people.
- **How a template gets its set** (`cast.mjs`, block `sets` in the template): words in the headline and summary choose among the sets that template allows, else its `default`. Free, always the same for the same story, decided before the script is written, and told to the writer. Try it: `node scripts/story3d/cast.mjs "headline"`.
- **Several places in one video:** each shot has its own `place`; `render.py` builds one set after the other. People shots are filmed in the story's set, huge things and crowds in `open ground`, the price line on the board of the `trading floor`, the first look inside the body in that organ's set. In the sports templates only the headline line leaves the pitch.
- **A person shot in a set** becomes kind `scene` (`was` = what the script asked for), with a movement that belongs there and that set's own three cameras.
- Building or testing sets needs no Gemini, no Fish and no upload.
- One broken `sets_*.py` or `props_*.py` breaks them all (every file is loaded), so run a check after each edit.

### High-quality renders (working branch only)

`scripts/story3d/hq/`: two hero videos (an ankle tackle, a rocket on its pad) made by hand as the new standard for animation and backgrounds. Not used by the daily video. How it works and what we learnt: `scripts/story3d/hq/README.md`. **After the owner's yes** every other set and movement is brought up to it, one at a time, and nothing goes to `main` before the owner says so.

## AI models

Gemini first (paid tier, prepaid credits), DeepSeek only when Gemini errors, for both scripts and Ask AI. Shared caller: `api/_gemini.js`. To check which one answered: `script by …` in the render log, or the `X-AI-Model` response header on `/api/ask-ai`. When it is DeepSeek, `X-AI-Fallback` (or the `gemini: …` note in the log) says why, e.g. `no-key`, `429-credits`, `429-free-tier`; the codes are in `api/_gemini.js`.

### Gemini costs

- **Daily hard stop: £0.50 for the whole project** (`DAY_LIMIT_GBP` in `api/_gemini-budget.js`; a day is midnight to midnight, Oslo). Every call first books the most it can cost in the table `gemini_usage`. No room, or no table (`gemini-budget.sql` not run): **no call**. News scripts and Ask AI then use DeepSeek (`day-limit` / `no-budget-check` in the log or `X-AI-Fallback`); a 3D run stops red. Never call Gemini any other way than through `api/_gemini.js` (at once) or `api/_gemini-batch.js` (can wait).
- **The 3D chain uses the Batch API: half price,** answers in minutes or hours. News scripts and Ask AI use the normal API. Only exception: if a batch can't do the Google Search, that one call goes to the normal API.
- **Waiting is not failing.** A run waits up to 100 minutes, then ends green (`found=waiting`), and the next run goes on with the same story; questions, jobs and answers are in `gemini_saved`, so nothing is asked or paid for twice. A day opens 37.5 hours before its first video and its scripts have about 18 hours; after that the time stays empty (`canWait()` in `slots.mjs`). The picture checks wait inside their own job (2 and 3 hours) and never let a video through unseen.
- **Flash writes and checks facts. Flash-Lite is for picking, scoring and the picture check** (`lite: true` in `STEPS`, `script.mjs`). `LITE` is now `"compare"`: Flash decides, Flash-Lite answers the same question, and the log shows both (`compare` lines). **Set it to `"on"` only when a few real videos show that they agree.** Never for the fact-check: Flash-Lite let false claims through.
- **Spent, by step and day:** `select * from gemini_usage order by day desc;`
- **Thinking is as low as the model allows** (`levelFor()`: `low` on Flash 3.8, which refuses `minimal`; `minimal` on Flash-Lite), except for the final 3D script (`medium`). Thinking counts as output, the expensive part. Every step has its own output limit (`STEPS`).
- **At most one retry per video**, whatever failed, and $0.30 a video (`MAX_USD`). At most two stories a run.
- **Nothing is paid for twice:** answers, picks, research, finished scripts and failed stories are in the table `gemini_saved` (`scripts/story3d/saved.mjs`).
- Estimated cost of a 3D video from 1 January 2027, when Flash doubles in price: about £0.08 with Flash-Lite `"on"`, £0.11 while comparing; one with a rewrite £0.12 or £0.16. Prices: `api/_gemini-budget.js`.

## Plans and limits (December 2026)

| Service | Plan | Limits |
| --- | --- | --- |
| Supabase | Pro | 100 GB storage, 250 GB egress a month, **spend cap on**: going over restricts the project instead of billing |
| Vercel | Pro, $20/month with $20 usage credit | Spend budgets: $30 team, $25 project |
| GitHub Actions | Public repo | Free minutes |
| YouTube Data API | Default quota | 10,000 units a day; one upload was 1,600, now less (see above) |

Media retention (`api/cron/ingest.js`): video and narration 45 days, thumbnails 90 days, and the newest 45 videos are never deleted. Expected steady state is 4–8 GB. The arithmetic is in that file: redo it if file sizes, story volume or retention change.

## Database changes

Migrations are run by hand in the Supabase SQL editor and end with `notify pgrst, 'reload schema';`. Code must keep working before a migration has run: see `api/_optional-columns.js`.
