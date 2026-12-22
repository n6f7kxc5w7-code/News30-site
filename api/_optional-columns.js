// /api/_optional-columns.js
// Not an endpoint (leading underscore) — shared by the pipeline functions
// and scripts/upload.js.
//
// PostgREST rejects a whole update/select that names a column the table
// doesn't have. New columns are added by hand-run migrations, so without
// this a deploy that lands before the migration would stop stories from
// publishing at all. Instead: try with the new columns, and if the error
// is "no such column", retry without them and say which migration to run.
//
// Columns this currently covers (run once in Supabase → SQL editor):
//
//   alter table video_jobs
//     add column if not exists youtube_title text;
//   alter table video_jobs
//     add column if not exists key_fact text;
//   alter table published_stories
//     add column if not exists youtube_title text,
//     add column if not exists entities jsonb;
//   alter table published_stories
//     add column if not exists youtube_publish_at timestamptz;
//   notify pgrst, 'reload schema';
//
// youtube_publish_at is written by scripts/upload.js and read by
// api/seo.js, which only embeds a YouTube copy
// once it is public.

export function isMissingColumn(error, columns) {
  if (!error) return false;
  const msg = String(error.message || "") + " " + String(error.details || "");
  const code = String(error.code || "");
  const columnError = code === "PGRST204" || code === "42703" || /column/i.test(msg);
  return columnError && columns.some((c) => msg.includes(c));
}

/** For callers that throw a plain Error carrying PostgREST's message
    (e.g. api/seo.js's REST helper): same test as isMissingColumn. */
export const isMissingColumnError = (e, columns) =>
  isMissingColumn({ message: String((e && e.message) || e) }, columns);

/** update(values).eq("id", id); on a missing optional column, retries
    without that column. PostgREST names one missing column at a time, so
    this drops them one by one: an unmigrated column must never take the
    migrated ones down with it. Resolves to the final { error }. */
export async function updateWithOptional(supabase, table, id, values, optionalKeys) {
  const rest = { ...values };
  let left = optionalKeys.filter((k) => k in rest);
  for (;;) {
    const { error } = await supabase.from(table).update(rest).eq("id", id);
    const missing = left.filter((k) => isMissingColumn(error, [k]));
    if (!missing.length) return { error };
    console.warn(
      "[optional-columns] " + table + " is missing " + missing.join("/") +
      " — saved without it. Run the migration in api/_optional-columns.js."
    );
    for (const k of missing) delete rest[k];
    left = left.filter((k) => !missing.includes(k));
  }
}
