begin;
do $$
declare r jsonb; q jsonb; id uuid:=gen_random_uuid();
begin
 q:=jsonb_build_object('op','errors_submit','report_id',id,'nickname','검사냥','consent_public',true,
  'report',jsonb_build_object('platform','pc','app_version','1.1.67','stop_reason','검사 오류','logs','password=HIDDEN_TEST','content','어비스','occurred_at','2026-12-24T00:00:00Z','private_settings','NEVER_PUBLIC'));
 assert public.nyacro_errors_dispatch(q-'consent_public',repeat('b',64))->>'error'='invalid_request';
 assert public.nyacro_errors_dispatch(q||'{"nickname":""}',repeat('b',64))->>'error'='invalid_request';
 assert public.nyacro_errors_dispatch(q,repeat('b',64))->>'ok'='true';
 assert public.nyacro_errors_dispatch(q,repeat('b',64))->>'ok'='true';
 assert public.nyacro_errors_dispatch(q||'{"nickname":"다른사람"}',repeat('b',64))->>'error'='conflict';
 r:=public.nyacro_errors_dispatch(jsonb_build_object('op','errors_read','report_id',id),repeat('c',64));
 assert r->'report'->>'nickname'='검사냥';
 assert r->'report'->>'logs' not like '%HIDDEN_TEST%';
 assert not (r->'report' ? 'private_settings');
 assert public.nyacro_errors_dispatch('{"op":"errors_list","offset":0}',repeat('c',64))->>'ok'='true';
 assert not has_function_privilege('anon','public.nyacro_errors_dispatch(jsonb,text)','execute');
 assert not has_table_privilege('anon','nyacro_errors.reports','select');
 assert not has_table_privilege('authenticated','nyacro_errors.reports','insert');
 assert (select relrowsecurity from pg_class where oid='nyacro_errors.reports'::regclass);
end $$;
rollback;
