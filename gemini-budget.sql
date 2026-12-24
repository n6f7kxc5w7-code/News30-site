-- gemini-budget.sql. Run once in Supabase → SQL editor. Safe to run again.
--
-- 1. The daily hard stop for Gemini (api/_gemini-budget.js). Every call, from
--    the website, the news pipeline and the 3D videos, first reserves the most
--    it can cost. No reservation, no call. Until this has run, nothing calls
--    Gemini: news scripts and Ask AI use DeepSeek, and the 3D videos stop.
-- 2. gemini_saved: answers, so the same question is never paid for twice.
--
-- What was spent, by step:  select * from gemini_usage order by day desc;

create table if not exists gemini_usage (
  day      date primary key,
  usd      numeric not null default 0,      -- spent, plus what running calls have reserved
  calls    integer not null default 0,
  searches integer not null default 0,
  steps    jsonb   not null default '{}'    -- {"fact-check": {"calls": 2, "in": …, "out": …, "usd": …}}
);
create table if not exists gemini_saved (
  key        text primary key,
  value      jsonb not null,
  created_at timestamptz not null default now()
);
-- No policies: only the server's service role gets in.
alter table gemini_usage enable row level security;
alter table gemini_saved enable row level security;

-- Google's first 5,000 searches a month are free, then $14 per 1,000. We count
-- them as paid from 4,500, and hold room for 10 searches per call.
create or replace function gemini_search_usd(p_day date) returns numeric
language sql stable set search_path = public as $$
  select case when coalesce(sum(searches), 0) >= 4500 then 0.014 else 0 end
  from gemini_usage where day >= date_trunc('month', p_day)::date and day <= p_day;
$$;

-- → what was reserved, or null when it would pass the day's limit
create or replace function gemini_reserve(p_day date, p_usd numeric, p_limit numeric, p_search boolean default false)
returns numeric language plpgsql set search_path = public as $$
declare need numeric := p_usd + case when p_search then 10 * gemini_search_usd(p_day) else 0 end;
begin
  insert into gemini_usage (day) values (p_day) on conflict (day) do nothing;
  update gemini_usage set usd = usd + need, calls = calls + 1 where day = p_day and usd + need <= p_limit;
  if found then return need; end if;
  return null;
end $$;

-- Swaps the reservation for what the call really cost. p_usd null: nothing was billed.
create or replace function gemini_settle(p_day date, p_reserved numeric, p_usd numeric, p_step text default 'other', p_in integer default 0, p_out integer default 0, p_searches integer default 0)
returns void language plpgsql set search_path = public as $$
declare cost numeric := coalesce(p_usd, 0) + p_searches * gemini_search_usd(p_day);
begin
  update gemini_usage set
    usd = greatest(0, usd - p_reserved + cost), calls = calls - case when p_usd is null then 1 else 0 end, searches = searches + p_searches,
    steps = case when p_usd is null then steps else jsonb_set(steps, array[p_step], jsonb_build_object(
      'calls', coalesce((steps->p_step->>'calls')::int, 0) + 1, 'in', coalesce((steps->p_step->>'in')::int, 0) + p_in,
      'out', coalesce((steps->p_step->>'out')::int, 0) + p_out, 'usd', round(coalesce((steps->p_step->>'usd')::numeric, 0) + cost, 5))) end
  where day = p_day;
end $$;

-- Functions are open to everyone by default; these are for the server only.
revoke execute on function gemini_search_usd(date), gemini_reserve(date, numeric, numeric, boolean), gemini_settle(date, numeric, numeric, text, integer, integer, integer) from public, anon, authenticated;
grant execute on function gemini_search_usd(date), gemini_reserve(date, numeric, numeric, boolean), gemini_settle(date, numeric, numeric, text, integer, integer, integer) to service_role;

notify pgrst, 'reload schema';
