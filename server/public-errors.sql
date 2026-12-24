-- Separate archive: reports collected for administrators are NEVER made public.
create schema if not exists nyacro_errors;
revoke all on schema nyacro_errors from public, anon, authenticated;
grant usage on schema nyacro_errors to service_role;
create table nyacro_errors.reports (
 id uuid primary key, nickname text not null check(char_length(nickname) between 1 and 20),
 report jsonb not null check(octet_length(report::text)<=40000),
 received_at timestamptz not null default now()
);
create index reports_recent on nyacro_errors.reports(received_at desc,id);
create table nyacro_errors.limits (key text, bucket bigint, hits integer not null, primary key(key,bucket));
alter table nyacro_errors.reports enable row level security;
alter table nyacro_errors.limits enable row level security;
revoke all on all tables in schema nyacro_errors from public,anon,authenticated;
grant all on all tables in schema nyacro_errors to service_role;

create or replace function public.nyacro_errors_dispatch(body jsonb, rate_key text)
returns jsonb language plpgsql set search_path='' set statement_timeout='5s' as $$
declare op text:=body->>'op'; r jsonb; n text; rid uuid; rows jsonb; total integer; page integer; hits integer;
begin
 if coalesce(rate_key,'') !~ '^[0-9a-f]{64}$' or op is null or op not in ('errors_list','errors_read','errors_submit') then
  return jsonb_build_object('error','invalid_request'); end if;
 insert into nyacro_errors.limits values(op||':'||rate_key,floor(extract(epoch from now())/600)::bigint,1)
 on conflict(key,bucket) do update set hits=nyacro_errors.limits.hits+1 returning nyacro_errors.limits.hits into hits;
 if hits>(case when op='errors_submit' then 10 else 120 end) then return jsonb_build_object('error','rate_limit');end if;
 if op='errors_list' then
  if coalesce(body->>'offset','0') !~ '^[0-9]{1,5}$' then return jsonb_build_object('error','invalid_request');end if;
  page:=coalesce(body->>'offset','0')::integer;
  select count(*) into total from nyacro_errors.reports;
  select coalesce(jsonb_agg(jsonb_build_object('id',id,'nickname',nickname,'received_at',received_at,
   'platform',report->>'platform','app_version',report->>'app_version','stop_reason',report->>'stop_reason') order by received_at desc,id),'[]') into rows
   from (select * from nyacro_errors.reports order by received_at desc,id limit 20 offset page) q;
  return jsonb_build_object('ok',true,'reports',rows,'total',total,'offset',page);
 end if;
 if coalesce(body->>'report_id','') !~ '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$' then
  return jsonb_build_object('error','invalid_request');end if;
 rid:=(body->>'report_id')::uuid;
 if op='errors_read' then
  select report||jsonb_build_object('id',id,'nickname',nickname,'received_at',received_at) into r from nyacro_errors.reports where id=rid;
  if r is null then return jsonb_build_object('error','not_found');end if;
  return jsonb_build_object('ok',true,'report',r);
 end if;
 r:=body->'report';n:=btrim(body->>'nickname');
 if body->'consent_public' is distinct from 'true'::jsonb or jsonb_typeof(r) is distinct from 'object'
  or n is null or char_length(n) not between 1 and 20 or n ~ '[[:cntrl:]]'
  or coalesce(r->>'platform','') not in ('pc','mobile','tablet')
  or coalesce(r->>'app_version','') !~ '^[0-9A-Za-z._-]{1,32}$'
  or char_length(coalesce(r->>'stop_reason','')) not between 1 and 240
  or char_length(coalesce(r->>'logs',''))>8000
  or char_length(coalesce(r->>'content',''))>80
  or char_length(coalesce(r->>'occurred_at',''))>40
  then return jsonb_build_object('error','invalid_request');end if;
 -- Whitelist public fields and redact a second time on the server.
 r:=jsonb_build_object('platform',r->>'platform','app_version',r->>'app_version',
  'stop_reason',nyacro_players.scrub(r->>'stop_reason',240),
  'logs',nyacro_players.scrub(r->>'logs',8000),
  'content',nyacro_players.scrub(r->>'content',80),'occurred_at',left(r->>'occurred_at',40));
 -- Idempotent retries cannot replace an existing report or change its sender.
 if exists(select 1 from nyacro_errors.reports where id=rid) then
  if exists(select 1 from nyacro_errors.reports where id=rid and nickname=n and report=r) then
   return jsonb_build_object('ok',true,'report_id',rid);end if;
  return jsonb_build_object('error','conflict');end if;
 perform pg_advisory_xact_lock(767622331);
 delete from nyacro_errors.reports where received_at<now()-interval '90 days';
 delete from nyacro_errors.limits where bucket<floor(extract(epoch from now())/600)::bigint-2;
 if (select count(*) from nyacro_errors.reports)>=5000 then return jsonb_build_object('error','capacity');end if;
 insert into nyacro_errors.reports(id,nickname,report) values(rid,n,r);
 return jsonb_build_object('ok',true,'report_id',rid);
exception when invalid_text_representation or numeric_value_out_of_range or check_violation then
 return jsonb_build_object('error','invalid_request');
end;
$$;
revoke all on function public.nyacro_errors_dispatch(jsonb,text) from public,anon,authenticated;
grant execute on function public.nyacro_errors_dispatch(jsonb,text) to service_role;
