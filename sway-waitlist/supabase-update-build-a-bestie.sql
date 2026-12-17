-- Build a Bestie update: run this ONCE in Supabase → SQL Editor → New query → Run.
-- It adds the new questions to your existing waitlist table. Existing sign-ups are kept.

alter table public.waitlist add column if not exists area          text;  -- part of Dublin
alter table public.waitlist add column if not exists new_to_dublin text;  -- e.g. "Just moved here"
alter table public.waitlist add column if not exists life_stage    text;  -- Studying / Working / Both
alter table public.waitlist add column if not exists vibe          text;  -- e.g. "Sporty, Creative"
alter table public.waitlist add column if not exists languages     text;  -- e.g. "English, Arabic"

-- Sign-ups per part of Dublin, biggest first
create or replace view public.signups_per_area
with (security_invoker = true) as
select
  coalesce(area, 'Not given') as area,
  count(*)                    as signups,
  max(created_at)             as latest_signup
from public.waitlist
group by 1
order by signups desc, area;

revoke all on public.signups_per_area from anon, authenticated;

-- Tell Supabase to notice the new columns straight away
notify pgrst, 'reload schema';
