// scripts/showcase/schedule.js
// publishAt times: the next Monday, Wednesday and Friday at ~17:00 Oslo
// time (DST-aware), always in the future. Videos go up private with
// these, so YouTube publishes them itself; nothing is public at upload.

const ZONE = "Europe/Oslo";
const HOUR = 17;
const MINUTE = 5; // a little off the hour
// Which weekday each format goes out on (0 = Sunday).
export const DAY_FOR_FORMAT = { week: 1, quiz: 3, article: 5 };
// At least this long between upload and publish, so there is always a
// window to watch the draft in Studio and stop it.
const MIN_LEAD_HOURS = 12;

/** Offset of ZONE from UTC (minutes) at instant `ms`. */
function offsetMinutes(ms) {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: ZONE, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit",
  }).formatToParts(new Date(ms));
  const v = Object.fromEntries(parts.map((p) => [p.type, p.value]));
  const asUtc = Date.UTC(+v.year, +v.month - 1, +v.day, +v.hour, +v.minute, +v.second);
  return Math.round((asUtc - ms) / 60000);
}

/** UTC instant for a wall-clock time in Oslo. */
export function osloToUtc(y, m, d, h, min) {
  let ms = Date.UTC(y, m, d, h, min);
  ms -= offsetMinutes(ms) * 60000;
  ms = Date.UTC(y, m, d, h, min) - offsetMinutes(ms) * 60000; // settle across a DST edge
  return ms;
}

/** Next `weekday` (0-6) at 17:05 Oslo that is at least MIN_LEAD_HOURS away. */
export function nextSlot(weekday, now = new Date()) {
  const nowMs = now.getTime();
  for (let add = 0; add < 15; add++) {
    const probe = new Date(nowMs + add * 86400000 + offsetMinutes(nowMs) * 60000);
    if (probe.getUTCDay() !== weekday) continue;
    const ms = osloToUtc(probe.getUTCFullYear(), probe.getUTCMonth(), probe.getUTCDate(), HOUR, MINUTE);
    if (ms - nowMs >= MIN_LEAD_HOURS * 3600000) return new Date(ms);
  }
  throw new Error("could not find a publish slot");
}

export const publishAtFor = (format, now) => nextSlot(DAY_FOR_FORMAT[format], now).toISOString();
