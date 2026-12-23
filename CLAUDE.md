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
| YouTube uploads | GitHub Actions, twice a day | `upload.yml` → `scripts/upload.js` |
| Showcase Shorts | GitHub Actions, Sundays | `showcase.yml` → `scripts/showcase/` |
| 3D "Story behind the headline" | GitHub Actions, by hand only for now (not scheduled) | `story3d.yml` → `scripts/story3d/` |

**Keep heavy work off Vercel.** Anything that runs FFmpeg or waits on slow APIs belongs in Actions (free, unlimited minutes for a public repo). GitHub's schedules are best-effort and often hours late, which is why `process.yml` also starts when ingest finishes.

### Render worker

- `scripts/render-queue.js` calls `generateAudio()` and `renderVideo()` from `api/generate-audio.js` and `api/generate-video.js` in-process.
- Claiming, retries and stale claims live in `api/_queue.js`. A story is claimed atomically (`pending` → `generating`) before any work. One retry, then `failed`.
- Any failed story turns the run red; the rest of the queue still publishes.
- Secrets needed in GitHub: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, `PEXELS_API_KEY`, `FISH_API_KEY`, `FISH_VOICE_ID`, plus `DEEPSEEK_API_KEY` as backup.
- **The switch:** while `GEMINI_API_KEY` or `PEXELS_API_KEY` is missing in GitHub, `process.yml` falls back to the old Vercel worker (`api/cron/process.js`) with a warning on the run. Once Actions rendering is proven, that endpoint and the HTTP handlers in `api/generate-*.js` can be deleted.
- Kill switches: repo variable `PIPELINE_ENABLED=false` stops the Actions worker; the Vercel env var of the same name stops ingest and the Vercel endpoints.

### 3D "Story behind the headline"

`story3d.yml` (**not scheduled yet**, started by hand, makes a private draft; the cron line to add is in its header) → `scripts/story3d/`:

- `prepare.mjs` picks a story and narrates it; `script.mjs` researches (Gemini with Google Search), writes, and fact-checks against the saved sources; `library.mjs` holds the shot templates, script rules, story filters, reliable-source list and shot planner. No DeepSeek fallback: without search grounding there is no video. `script.mjs` logs every line the fact-check changed, and the Gemini cost.
- `narrate.mjs`: one Fish Audio take of the whole script at 1.1x, voice from the **repository variable** `STORY_VOICE_ID` (falls back to the news voice with a warning). `words.py` (faster-whisper) times every word; captions, shot cuts and the tear follow those times. Fish credit is checked first; out of credit ends the run cleanly.
- `sound.mjs`: tense synthesised music, different per story, about 14 dB under the voice; sound effects from `assets/sfx/` (**CC0 only**, listed in its `CREDITS.md`); final mix at -14 LUFS, max -1 dBTP, measured after encoding.
- `render.py` / `scene.py` / `motion.py` / `anatomy.py`: Blender (`bpy`, Cycles on CPU, 12 parallel runners). `assemble.mjs` + `overlay.html`: captions, cards, final video. `upload.mjs`: always private.
- Two topics: sports injuries (never ones from contact: there is no collision shot, so a lone runner would misrepresent them) and share price moves of 5% or more (no investment advice; the chart is a drawing without a scale, never real price data).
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
| YouTube Data API | Default quota | 10,000 units a day; one upload is 1,600 |

Media retention (`api/cron/ingest.js`): video and narration 45 days, thumbnails 90 days, and the newest 45 videos are never deleted. Expected steady state is 4–8 GB. The arithmetic is in that file: redo it if file sizes, story volume or retention change.

## Database changes

Migrations are run by hand in the Supabase SQL editor and end with `notify pgrst, 'reload schema';`. Code must keep working before a migration has run: see `api/_optional-columns.js`.
