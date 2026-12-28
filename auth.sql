-- Регистрация и личные темы. Supabase → SQL Editor → вставить весь файл → Run. Можно запускать повторно.
-- СНАЧАЛА впишите свои идентификаторы приложений (это не секреты) в двух строках ниже.

create extension if not exists http with schema extensions;

create table if not exists public.app_config (key text primary key, value text not null);

insert into public.app_config (key, value) values
  ('yandex_client_id', '822cc186749f404d8fc93af824b65c8a'),   -- ← ClientID приложения с oauth.yandex.ru
  ('vk_app_id', ''),          -- ← ID приложения с id.vk.ru
  ('redirect_uri', 'https://maxteryaev.github.io/NewsService/')
on conflict (key) do update set value = excluded.value where excluded.value <> '';

-- случайная «соль»: вместо номера аккаунта Яндекс/VK в базе лежит только его хэш
insert into public.app_config (key, value)
values ('salt', replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', ''))
on conflict (key) do nothing;

create table if not exists public.app_users (
  id uuid primary key default gen_random_uuid(),
  provider text not null check (provider in ('yandex', 'vk')),
  provider_hash text not null unique,
  role text not null default 'user' check (role in ('user', 'owner', 'blocked')),
  builtins text[] not null default array['Искусственный интеллект', 'Гаджеты', 'Москва', 'Недвижимость', 'Афиша',
                                         'Авто', 'Кино', 'Игры', 'Музыка', 'Хайп'],
  adds_day date,
  adds int not null default 0,
  consent_at timestamptz not null default now(),
  created_at timestamptz not null default now()
);

create table if not exists public.app_sessions (
  token_hash text primary key,
  user_id uuid not null references public.app_users on delete cascade,
  expires_at timestamptz not null
);

create table if not exists public.user_topics (
  id bigint generated always as identity primary key,
  user_id uuid not null references public.app_users on delete cascade,
  name text not null check (char_length(name) between 2 and 40),
  status text not null default 'new' check (status in ('new', 'moderation', 'approved', 'ready', 'forbidden', 'failed')),
  brief text,
  feeds jsonb,
  items jsonb not null default '[]',
  next_try timestamptz not null default now(),
  created_at timestamptz not null default now()
);
create unique index if not exists user_topics_name on public.user_topics (user_id, lower(name));

-- Напрямую из браузера таблицы недоступны: только через функции ниже.
alter table public.app_config enable row level security;
alter table public.app_users enable row level security;
alter table public.app_sessions enable row level security;
alter table public.user_topics enable row level security;
revoke all on public.app_config, public.app_users, public.app_sessions, public.user_topics from anon, authenticated;
grant select, update on public.user_topics to service_role;

create or replace function public.app_hash(t text) returns text language sql immutable set search_path = '' as
$$ select encode(sha256(convert_to(t, 'utf8')), 'hex') $$;

create or replace function public.app_user_id(p_token text) returns uuid
language sql stable security definer set search_path = '' as $$
  select u.id from public.app_sessions s join public.app_users u on u.id = s.user_id
  where s.token_hash = public.app_hash(p_token) and s.expires_at > now() and u.role <> 'blocked'
$$;

-- Создаёт пользователя и сеанс. Из браузера вызвать нельзя: только из функций входа после проверки.
create or replace function public.app_open_session(p_provider text, p_id text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare v_hash text; v_user uuid; v_token text := replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '');
begin
  v_hash := public.app_hash(p_provider || ':' || p_id || ':' || (select value from public.app_config where key = 'salt'));
  insert into public.app_users (provider, provider_hash) values (p_provider, v_hash)
    on conflict (provider_hash) do nothing;
  select id into v_user from public.app_users where provider_hash = v_hash;
  delete from public.app_sessions where expires_at < now();
  insert into public.app_sessions values (public.app_hash(v_token), v_user, now() + interval '60 days');
  return jsonb_build_object('token', v_token);
end $$;

create or replace function public.auth_yandex(p_token text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare res extensions.http_response; info jsonb; app text;
begin
  select value into app from public.app_config where key = 'yandex_client_id';
  if coalesce(app, '') = '' or length(p_token) not between 10 and 800 or p_token !~ '^[A-Za-z0-9_.\-]+$'
  then raise exception 'bad request'; end if;
  res := extensions.http(('GET', 'https://login.yandex.ru/info?format=json',
           array[extensions.http_header('Authorization', 'OAuth ' || p_token)], null, null)::extensions.http_request);
  if res.status <> 200 then raise exception 'yandex refused'; end if;
  info := res.content::jsonb;
  -- токен, выданный чужому приложению, не принимаем
  if info->>'client_id' is distinct from app or coalesce(info->>'id', '') = '' then raise exception 'foreign token'; end if;
  return public.app_open_session('yandex', info->>'id');
end $$;

create or replace function public.auth_vk(p_code text, p_verifier text, p_device text, p_state text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare res extensions.http_response; data jsonb; app text; back text;
begin
  select value into app from public.app_config where key = 'vk_app_id';
  select value into back from public.app_config where key = 'redirect_uri';
  if coalesce(app, '') = '' or length(p_code) > 2000 or length(p_verifier) > 128 or length(p_device) > 500
     or length(p_state) > 128 then raise exception 'bad request'; end if;
  res := extensions.http_post('https://id.vk.ru/oauth2/auth',
           'grant_type=authorization_code&code=' || extensions.urlencode(p_code::varchar)
           || '&code_verifier=' || extensions.urlencode(p_verifier::varchar)
           || '&client_id=' || app
           || '&device_id=' || extensions.urlencode(p_device::varchar)
           || '&redirect_uri=' || extensions.urlencode(back::varchar)
           || '&state=' || extensions.urlencode(p_state::varchar),
           'application/x-www-form-urlencoded');
  data := res.content::jsonb;
  if res.status <> 200 or data ? 'error' or coalesce(data->>'user_id', '') = '' then raise exception 'vk refused'; end if;
  return public.app_open_session('vk', data->>'user_id');
end $$;

create or replace function public.me(p_token text) returns jsonb
language sql stable security definer set search_path = '' as $$
  select jsonb_build_object('id', u.id, 'role', u.role, 'builtins', u.builtins, 'topics', coalesce(
    (select jsonb_agg(jsonb_build_object('id', t.id, 'name', t.name, 'status', t.status, 'items', t.items) order by t.id)
     from public.user_topics t where t.user_id = u.id), '[]'::jsonb))
  from public.app_users u where u.id = public.app_user_id(p_token)
$$;

create or replace function public.set_builtins(p_token text, p_names text[]) returns text
language plpgsql security definer set search_path = '' as $$
begin
  if coalesce(array_length(p_names, 1), 0) > 60 or exists (select 1 from unnest(p_names) n where char_length(n) > 40)
  then raise exception 'bad request'; end if;
  update public.app_users set builtins = p_names where id = public.app_user_id(p_token);
  return case when found then 'ok' else 'login' end;
end $$;

create or replace function public.add_topic(p_token text, p_name text) returns text
language plpgsql security definer set search_path = '' as $$
declare v_user uuid := public.app_user_id(p_token); v_name text := btrim(p_name); v_today date := current_date; v_adds int;
begin
  if v_user is null then return 'login'; end if;
  if v_name is null or v_name !~ '^[A-Za-zА-Яа-яЁё0-9 .,:()&+\-]{2,40}$' then return 'forbidden'; end if;
  select case when adds_day = v_today then adds else 0 end into v_adds
    from public.app_users where id = v_user for update;
  if exists (select 1 from public.user_topics where user_id = v_user and lower(name) = lower(v_name)) then
    return 'exists'; end if;
  -- ограничения под бесплатные лимиты нейросетей: 2 темы на человека, 30 всего, 5 попыток в сутки
  if (select count(*) from public.user_topics where user_id = v_user) >= 2
     or (select count(*) from public.user_topics where status <> 'forbidden') >= 30 or v_adds >= 5 then
    return 'limit'; end if;
  insert into public.user_topics (user_id, name) values (v_user, v_name);
  update public.app_users set adds_day = v_today, adds = v_adds + 1 where id = v_user;
  return 'ok';
end $$;

create or replace function public.delete_topic(p_token text, p_id bigint) returns text
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.user_topics where id = p_id and user_id = public.app_user_id(p_token);
  return 'ok';
end $$;

create or replace function public.logout(p_token text) returns text
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.app_sessions where token_hash = public.app_hash(p_token);
  return 'ok';
end $$;

-- удаление аккаунта и всех данных по просьбе пользователя (152-ФЗ)
create or replace function public.delete_account(p_token text) returns text
language plpgsql security definer set search_path = '' as $$
begin
  delete from public.app_users where id = public.app_user_id(p_token) and role <> 'owner';
  return 'ok';
end $$;

-- одобрение тем владельцем
create or replace function public.moderation_list(p_token text) returns jsonb
language sql stable security definer set search_path = '' as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', t.id, 'name', t.name) order by t.id), '[]'::jsonb)
  from public.user_topics t
  where t.status = 'moderation'
    and exists (select 1 from public.app_users where id = public.app_user_id(p_token) and role = 'owner')
$$;

create or replace function public.moderate(p_token text, p_id bigint, p_ok boolean) returns text
language plpgsql security definer set search_path = '' as $$
begin
  if not exists (select 1 from public.app_users where id = public.app_user_id(p_token) and role = 'owner')
  then return 'login'; end if;
  update public.user_topics set status = case when p_ok then 'approved' else 'forbidden' end, next_try = now()
    where id = p_id and status = 'moderation';
  return 'ok';
end $$;

revoke execute on function public.app_hash(text), public.app_user_id(text), public.app_open_session(text, text)
  from public, anon, authenticated;
grant execute on function public.auth_yandex(text), public.auth_vk(text, text, text, text), public.me(text),
  public.set_builtins(text, text[]), public.add_topic(text, text), public.delete_topic(text, bigint),
  public.logout(text), public.delete_account(text), public.moderation_list(text),
  public.moderate(text, bigint, boolean) to anon;

-- ПОСЛЕ первого входа на сайт: сделайте себя владельцем. ID аккаунта показан в окне «Профиль».
--   update public.app_users set role = 'owner' where id = 'ваш-id';
