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
| **YouTube: 3D "Story behind the headline"**, 2 a day | GitHub Actions, checked every 3 h | `story3d.yml` → `scripts/story3d/` |
| YouTube: regular news videos | **Off** (GitHub Actions) | `upload.yml` → `scripts/upload.js` |
| Showcase Shorts | Fallback inside `story3d.yml`; `showcase.yml` by hand | `scripts/showcase/` |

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

- **Main:** 3D "Story behind the headline", live at **12:05 and 19:05 Oslo time** (`scripts/story3d/slots.mjs`). Each run takes the next free publish time and the best-fitting unused story from the last 5 days.
- **No story fits:** a showcase Short (quiz, article, weekly top 5) takes that publish time.
- **Errors are red.** A failed try is repeated by the next run; after 2 failed tries that publish time gets a showcase Short.
- Booked times and tries are workflow artifacts (`slot-<time>`, `try-<time>`), not database rows. Deleting a `slot-…` artifact frees its time.
- Quota: 2 uploads = 3,200 of 10,000 units a day at the old price of 1,600 per upload (10 uploads in one quota day went through in December 2026, so it is lower now).

| Variable (GitHub → Settings → Secrets and variables → Actions → Variables) | Default | Effect |
| --- | --- | --- |
| `STORY_SHORTS_PER_DAY` | `2` | `1` = only 19:05, `0` = none |
| `UPLOAD_NEWS_SHORTS` | off | `true` uploads the regular news videos again. Mind the quota: 6 a day fit in total |
| `SHOWCASE_WEEKLY` | off | `true` brings back the separate Sunday batch of 3 showcase Shorts |
| `STORY_VOICE_ID` | news voice | Fish voice (ID or its page link) |
| `PIPELINE_ENABLED` | on | `false` stops this and the site pipeline |

With news uploads off, new stories have no YouTube copy, so story pages older than the video retention become plain transcript pages.

### 3D "Story behind the headline"

`story3d.yml` → `scripts/story3d/`. By hand it makes a private draft without a date, unless `publish` is on.

- **Templates** (`TOPICS` and `SHOTS` in `library.mjs`): `injury` (alone), `contact` (tackle: concussion, ACL, knee, ankle), `stock` (share price moves of 5% or more), `scale` (next to a rocket, ship, whale… at its real size, 3 to 1,000 m), `crowd` (a big number as people, money or miles), `body` (an organ or the bloodstream). `choose()` in `script.mjs` scores all recent stories in one call; the best first, 7/10 or more.
- **Never** a real person, tragedies with victims, crime, war or politics: `avoid()` filters our stored text, and the picker is told the same.
- **Spending:** at most $2 of Gemini per video (`MAX_USD`, checked before every call); Fish credit is checked before the script is written. Either one stops the run red.
- `prepare.mjs` picks a story and narrates it; `script.mjs` researches (Gemini with Google Search), writes, and fact-checks against the saved sources; `library.mjs` holds the shot templates, script rules, story filters, reliable-source list and shot planner. No DeepSeek fallback: without search grounding there is no video. `script.mjs` logs every line the fact-check changed, and the Gemini cost.
- `narrate.mjs`: one Fish Audio take of the whole script at 1.1x, voice from the **repository variable** `STORY_VOICE_ID` (falls back to the news voice with a warning). `words.py` (faster-whisper) times every word; captions, shot cuts and the tear follow those times. Out of credit fails the run.
- `sound.mjs`: tense synthesised music, different per story, about 14 dB under the voice; sound effects from `assets/sfx/` (**CC0 only**, listed in its `CREDITS.md`); final mix at -14 LUFS, max -1 dBTP, measured after encoding.
- `render.py` / `scene.py` / `shots.py` (cameras) / `motion.py` / `anatomy.py` (legs) / `organs.py` / `props.py` (rockets, ships, crowds, money): Blender (`bpy`, Cycles on CPU, 12 parallel runners). `assemble.mjs` + `overlay.html`: captions, cards, final video. `upload.mjs`: always private.
- No bones breaking and no cuts: those stories are skipped. Share prices: no investment advice; the chart is a drawing without a scale. Scale and crowd: the size or number on screen is fact-checked, and the label says what one figure or block stands for. Body: no medical advice, never a named person's illness.
- Read a script before rendering it: run with `script_only`, then again with `script_from` = that run id (keeps the script, records a new voice take). ACL stories have their own close-up (`acl` in `anatomy.py`): only that ligament tears.
- `drafts.json`: hand-written scripts by story id, which win over the generator in manual runs.
- The character, "The Runner", is the same in every video and in the channel avatar: smooth grey athletic mannequin, no face, and the chunky striped hair from `runner.py` (our own design). Clothes and place follow the story: `outfits.py` and `places.py` (football, soccer, basketball, baseball, athletics, office), chosen by `lookOf()` in `library.mjs`. Always generic: teal and cream, no real kits, badges, names, numbers, stadiums or company offices. Never model a real person. Never use or imitate Roblox's hair, avatar body, logo or name. No gore.
- Colours: night sky and office in the brand petrol, amber trim, healthy tissue soft red, injured part coral `#E07A5F`, labels amber `#F2A93B`.

## AI models

Gemini first (paid tier, prepaid credits), DeepSeek only when Gemini errors, for both scripts and Ask AI. Shared caller: `api/_gemini.js`. To check which one answered: `script by …` in the render log, or the `X-AI-Model` response header on `/api/ask-ai`. When it is DeepSeek, `X-AI-Fallback` (or the `gemini: …` note in the log) says why, e.g. `no-key`, `429-credits`, `429-free-tier`; the codes are in `api/_gemini.js`.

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
