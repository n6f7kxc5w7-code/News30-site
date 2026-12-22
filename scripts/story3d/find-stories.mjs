// scripts/story3d/find-stories.mjs
// Lists recent published stories that mention an injury, with the facts
// we have on file, so a script can be written from sourced material only.
import { createClient } from "@supabase/supabase-js";
const { SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY } = process.env;
if (!SUPABASE_URL || !SUPABASE_SERVICE_ROLE_KEY) { console.error("[story3d] missing Supabase secrets"); process.exit(1); }
const db = createClient(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY);
const words = ["hamstring", "injur", "thigh", "muscle strain", "sidelined"];
const or = words.flatMap((w) => ["headline", "description", "script"].map((c) => `${c}.ilike.%${w}%`)).join(",");
const { data, error } = await db.from("published_stories")
  .select("id,created_at,article_published,category,source,article_url,headline,description,script")
  .eq("status", "ready").or(or).order("created_at", { ascending: false }).limit(60);
if (error) { console.error("[story3d]", error.message); process.exit(1); }
const score = (r) => (/hamstring/i.test(r.headline + r.description + r.script) ? 0 : 1);
for (const r of data.sort((a, b) => score(a) - score(b)).slice(0, 25)) console.log("STORY", JSON.stringify(r));
console.log("[story3d]", data.length, "matches");
