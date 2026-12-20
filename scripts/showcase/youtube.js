// scripts/showcase/youtube.js
// The same OAuth refresh-token flow and resumable upload as
// scripts/upload.js (same secrets: YOUTUBE_CLIENT_ID,
// YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN). Kept separate so the
// news upload script is untouched.

// videos.insert costs 1600 units; the default daily quota is 10,000.
export const INSERT_UNITS = 1600;

export async function getAccessToken(env = process.env) {
  const res = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      client_id: env.YOUTUBE_CLIENT_ID,
      client_secret: env.YOUTUBE_CLIENT_SECRET,
      refresh_token: env.YOUTUBE_REFRESH_TOKEN,
      grant_type: "refresh_token",
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || !data.access_token) {
    // Never log the body: it can echo credential material.
    throw new Error("YouTube token refresh failed (" + res.status + " " + (data.error || "") + ")" +
      (data.error === "invalid_grant" ? ": re-run scripts/get-refresh-token.js" : ""));
  }
  return data.access_token;
}

/**
 * Uploads as PRIVATE. With publishAt, YouTube makes it public at that
 * time by itself; without, it stays a private draft. Never "public".
 */
export async function uploadPrivate(bytes, snippet, publishAt, accessToken) {
  const status = { privacyStatus: "private", selfDeclaredMadeForKids: false };
  if (publishAt) status.publishAt = publishAt;
  const init = await fetch(
    "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
    {
      method: "POST",
      headers: {
        Authorization: "Bearer " + accessToken,
        "Content-Type": "application/json",
        "X-Upload-Content-Type": "video/mp4",
        "X-Upload-Content-Length": String(bytes.length),
      },
      body: JSON.stringify({ snippet, status }),
    }
  );
  if (!init.ok) {
    const detail = await init.text().catch(() => "");
    if (init.status === 403 && /quota/i.test(detail)) throw new Error("QUOTA_EXCEEDED");
    throw new Error("YouTube session init failed (" + init.status + "): " + detail.slice(0, 300));
  }
  const url = init.headers.get("location");
  if (!url) throw new Error("YouTube returned no upload session URL");
  const put = await fetch(url, {
    method: "PUT",
    headers: { "Content-Type": "video/mp4", "Content-Length": String(bytes.length) },
    body: bytes,
  });
  const result = await put.json().catch(() => ({}));
  if (!put.ok || !result.id) throw new Error("YouTube upload failed (" + put.status + "): " + JSON.stringify(result).slice(0, 300));
  if (result.status && result.status.privacyStatus !== "private") {
    throw new Error("YouTube reports privacy " + result.status.privacyStatus + " for " + result.id + ", expected private");
  }
  return result.id;
}
