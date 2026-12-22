// /api/_queue.js
// Not an endpoint (leading underscore). The render queue's rules, shared
// by scripts/render-queue.js (GitHub Actions) and api/cron/process.js
// (the Vercel fallback), so both claim, retry and fail stories the same.
//
// published_stories.status:
//   pending → generating → ready
//                        ↘ pending (one retry) → failed

export const MAX_ATTEMPTS = 2; // one retry, then leave it alone

// Comfortably longer than any render, so a live one is never released.
const STALE_CLAIM_MINUTES = 10;

const now = () => new Date().toISOString();

/** Rows stuck in `generating` mean a worker died mid-render. */
export async function releaseStaleClaims(supabase) {
  const { error } = await supabase
    .from("published_stories")
    .update({ status: "pending", updated_at: now() })
    .eq("status", "generating")
    .lt("updated_at", new Date(Date.now() - STALE_CLAIM_MINUTES * 60000).toISOString());
  if (error) throw new Error("releasing stale claims failed: " + error.message);
}

/** Oldest pending story, or null. Oldest first keeps the queue fair. */
export async function nextPending(supabase) {
  const { data, error } = await supabase
    .from("published_stories")
    .select("*")
    .eq("status", "pending")
    .lt("attempts", MAX_ATTEMPTS)
    .order("created_at", { ascending: true })
    .limit(1)
    .maybeSingle();
  if (error) throw new Error("reading the queue failed: " + error.message);
  return data;
}

/**
 * pending → generating, atomically. The status filter is part of the
 * UPDATE, so of two workers claiming the same row Postgres lets exactly
 * one match it. Returns false when someone else got there first.
 */
export async function claimStory(supabase, story) {
  const { data, error } = await supabase
    .from("published_stories")
    .update({ status: "generating", attempts: story.attempts + 1, updated_at: now() })
    .eq("id", story.id)
    .eq("status", "pending")
    .select("id");
  if (error) throw new Error("claim failed: " + error.message);
  return (data || []).length === 1;
}

/** Back to pending for one retry; `failed` once MAX_ATTEMPTS is used up. */
export async function recordFailure(supabase, story, message) {
  const status = story.attempts + 1 >= MAX_ATTEMPTS ? "failed" : "pending";
  const { error } = await supabase
    .from("published_stories")
    .update({ status, error: String(message).slice(0, 500), updated_at: now() })
    .eq("id", story.id);
  if (error) console.error("[queue] could not record the failure:", error.message);
  return status;
}
