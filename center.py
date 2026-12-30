"""Центр управления владельца: страница center.html.

Сама страница публичная, но пустая: все данные приходят из Supabase только по сеансу владельца (функции admin_*),
состояние сборки — из закрытого журнала app_journal.
"""
import json


def render(font_src, logo_src, supabase_url, supabase_key, gemini_cap, openrouter_cap):
    config = json.dumps({"url": supabase_url, "key": supabase_key, "gemini": gemini_cap, "openrouter": openrouter_cap},
                        ensure_ascii=False).replace("</", "<\\/")
    font = (f'@font-face {{ font-family: "Coolvetica"; src: url({font_src}) format("truetype"); font-weight: 100 900; '
            f'font-display: block; }}') if font_src else ""
    logo = f'<img src="{logo_src}" alt="вкурсе.">' if logo_src else "вкурсе."
    return PAGE.replace("__FONT__", font).replace("__LOGO__", logo).replace("__CONFIG__", config)


PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:; connect-src 'self' https://hlmmxkczocqwfmvlpcfi.supabase.co; base-uri 'none'; form-action 'none'">
<script>if (top !== self) top.location = self.location;</script>
<title>вкурсе.: центр управления</title>
<style>
  __FONT__
  * { box-sizing: border-box; font-family: "Coolvetica", -apple-system, sans-serif; }
  body { margin: 0; background: #fff; color: #000; -webkit-font-smoothing: antialiased; font-size: 16px; line-height: 1.4; }
  [hidden] { display: none !important; }
  .page { max-width: 1240px; margin: 0 auto; padding: 36px 32px 96px; }
  header { display: flex; align-items: center; justify-content: space-between; gap: 20px; margin-bottom: 56px; }
  header img { display: block; height: 38px; }
  h1 { margin: 0 0 8px; font-size: 44px; line-height: 1.06; font-weight: 800; }
  .sub { margin: 0 0 36px; color: #8A8A8A; }
  h2 { margin: 0; font-size: 25px; font-weight: 700; }
  .btn { display: inline-flex; align-items: center; justify-content: center; height: 42px; padding: 0 20px; border: 1.5px solid #D7D7D7; border-radius: 999px;
    background: #fff; color: #000; font-size: 15px; font-weight: 600; text-decoration: none; cursor: pointer; white-space: nowrap; }
  .btn:hover { border-color: #7D7D7D; }
  .btn.dark { border-color: #000; background: #000; color: #fff; }
  .btn:disabled { opacity: .4; cursor: default; }
  .btn.small { height: 34px; padding: 0 14px; font-size: 14px; }
  .tiles { display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin-bottom: 12px; }
  .tile { padding: 22px 22px 20px; border-radius: 26px; background: #F4F4F4; color: #6E6E6E; font-size: 14px; line-height: 1.3; }
  .tile b { display: block; margin-bottom: 8px; font-size: 38px; line-height: 1; font-weight: 700; color: #000; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  .box { min-width: 0; padding: 30px; border-radius: 32px; background: #F4F4F4; }
  .box.wide { grid-column: 1 / -1; }
  .head { display: flex; align-items: center; justify-content: space-between; gap: 14px; margin-bottom: 20px; }
  .head small { color: #8A8A8A; font-size: 14px; }
  .empty { margin: 0; color: #8A8A8A; }
  .line { display: flex; align-items: center; gap: 12px; padding: 12px 0; border-top: 1px solid #E3E3E3; }
  .line:first-of-type { border-top: 0; }
  .line > div { flex: 1; min-width: 0; font-weight: 600; overflow-wrap: anywhere; }
  .line small { display: block; font-weight: 500; font-size: 14px; color: #8A8A8A; }
  .line a { color: inherit; }
  .mark { flex: none; font-size: 14px; font-weight: 600; padding: 4px 11px; border-radius: 999px; background: #fff; color: #000; }
  .count { flex: none; font-weight: 700; font-variant-numeric: tabular-nums; }
  /* столбики по дням: одна серия, один цвет, подпись — в заголовке */
  .chart { position: relative; height: 210px; padding: 24px 0; }
  .bars { display: flex; align-items: flex-end; gap: 2px; height: 100%; border-bottom: 1px solid #CFCFCF; }
  .bar { flex: 1; height: 100%; display: flex; align-items: flex-end; justify-content: center; border: 0; padding: 0; background: transparent; cursor: default; }
  .bar i { display: block; width: 100%; max-width: 22px; min-height: 0; border-radius: 4px 4px 0 0; background: #000; }
  .bar:hover i, .bar:focus-visible i { background: #6E6E6E; }
  .bar:focus-visible { outline: 2px solid #000; outline-offset: 1px; }
  .axis { position: absolute; left: 0; right: 0; bottom: 0; display: flex; justify-content: space-between; font-size: 13px; color: #8A8A8A; }
  .peak { position: absolute; left: 0; top: -4px; font-size: 13px; color: #8A8A8A; }
  #tip { position: fixed; z-index: 9; padding: 9px 13px; border-radius: 12px; background: #000; color: #fff; font-size: 14px; pointer-events: none; transform: translate(-50%, -100%); white-space: nowrap; }
  .rank { display: grid; grid-template-columns: minmax(0, 1fr) 96px 30px; align-items: center; gap: 12px; padding: 7px 0; font-weight: 600; }
  .rank i { display: block; height: 8px; border-radius: 0 4px 4px 0; background: #000; }
  .rank span:last-child { text-align: right; font-variant-numeric: tabular-nums; }
  .meter { margin-bottom: 18px; }
  .meter p { display: flex; justify-content: space-between; margin: 0 0 8px; font-weight: 600; }
  .meter div { height: 8px; border-radius: 8px; background: #DEDEDE; overflow: hidden; }
  .meter i { display: block; height: 100%; border-radius: 8px; background: #000; }
  .scroll { overflow-x: auto; max-height: 460px; overflow-y: auto; }
  table { width: 100%; border-collapse: collapse; font-size: 15px; }
  th { position: sticky; top: 0; background: #F4F4F4; text-align: left; font-size: 13px; font-weight: 600; color: #8A8A8A; }
  th, td { padding: 11px 14px 11px 0; border-bottom: 1px solid #E3E3E3; white-space: nowrap; }
  td:last-child, th:last-child { text-align: right; padding-right: 0; }
  details { margin-top: 16px; } summary { cursor: pointer; color: #6E6E6E; font-size: 14px; }
  .form { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 18px; }
  .form select, .form input { height: 42px; min-width: 0; padding: 0 16px; border: 1.5px solid #D7D7D7; border-radius: 999px; background: #fff; color: #000; font-size: 15px; font-weight: 600; outline: 0; }
  .form input { width: 170px; } .code { font-weight: 700; letter-spacing: .06em; user-select: all; }
  .gate { min-height: 60vh; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; gap: 22px; }
  .gate p { margin: 0; max-width: 460px; font-size: 18px; color: #555; }
  @media (max-width: 900px) { .tiles { grid-template-columns: repeat(3, 1fr); } .grid { grid-template-columns: minmax(0, 1fr); } }
  @media (max-width: 560px) {
    .page { padding: 18px 12px 60px; } header { margin: 0 4px 32px; } header img { height: 29px; }
    h1 { font-size: 32px; margin-left: 4px; } .sub { margin: 0 4px 22px; } .tiles { grid-template-columns: 1fr 1fr; gap: 8px; } .grid { gap: 8px; }
    .tile { padding: 17px; border-radius: 22px; } .tile b { font-size: 31px; } .box { padding: 22px 18px; border-radius: 26px; }
    .line { flex-wrap: wrap; } .line > div { flex-basis: 60%; }
  }
</style>
</head>
<body>
<div class="page">
  <header><a href="./">__LOGO__</a><a class="btn" href="./">На сайт</a></header>
  <div class="gate"><p>Загружаем…</p></div>
  <main hidden>
    <h1>Центр управления</h1>
    <p class="sub" id="updated"></p>
    <div class="tiles" id="tiles"></div>
    <div class="grid">
      <section class="box wide" id="pending"></section>
      <section class="box" id="visits"></section>
      <section class="box" id="joined"></section>
      <section class="box" id="system"></section>
      <section class="box" id="errors"></section>
      <section class="box" id="topics"></section>
      <section class="box" id="liked"></section>
      <section class="box wide" id="support"></section>
      <section class="box wide" id="own"></section>
      <section class="box wide" id="promos"></section>
      <section class="box wide" id="people"></section>
      <section class="box wide" id="journal"></section>
    </div>
  </main>
</div>
<div id="tip" hidden></div>
<script>window.CENTER = __CONFIG__;</script>
<script>
(() => {
  const CFG = window.CENTER;
  const token = localStorage.getItem('snSession');
  const $ = s => document.querySelector(s);
  const gate = $('.gate');
  const VIA = { yandex: 'Яндекс ID', vk: 'VK ID', login: 'логин и пароль', key: 'ключ' };
  const STATUS = { new: 'проверяется', moderation: 'ждёт вас', approved: 'собирается', ready: 'готова', forbidden: 'запрещена', failed: 'не получилась' };
  let stats = null;
  let promos = [];

  async function rpc(name, args) {
    const r = await fetch(CFG.url + '/rest/v1/rpc/' + name, { method: 'POST',
      headers: { apikey: CFG.key, Authorization: 'Bearer ' + CFG.key, 'Content-Type': 'application/json' },
      body: JSON.stringify({ p_token: token, ...args }) });
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }
  // весь текст вставляется как текст, а не как разметка
  const make = (tag, props, ...children) => { const x = Object.assign(document.createElement(tag), props || {}); x.append(...children); return x; };
  const date = (v, time) => new Date(v).toLocaleString('ru-RU', { day: 'numeric', month: 'short', ...(time ? { hour: '2-digit', minute: '2-digit' } : {}) });
  const fill = (id, title, note, ...nodes) => $('#' + id).replaceChildren(
    make('div', { className: 'head' }, make('h2', { textContent: title }), note instanceof Node ? note : make('small', { textContent: note || '' })), ...nodes);
  const none = text => make('p', { className: 'empty', textContent: text });
  function button(label, action, cls) {
    const b = make('button', { type: 'button', className: 'btn small ' + (cls || ''), textContent: label });
    b.addEventListener('click', async () => {
      b.disabled = true;
      try { await action(); await load(); } catch (e) { b.textContent = 'Не вышло'; setTimeout(() => { b.textContent = label; b.disabled = false; }, 1800); }
    });
    return b;
  }
  const line = (title, note, ...tail) => make('div', { className: 'line' }, make('div', {}, title, make('small', { textContent: note || '' })), ...tail);

  function chart(days, field, unit) {
    const top = Math.max(1, ...days.map(d => d[field]));
    const tip = $('#tip');
    const bars = make('div', { className: 'bars' });
    days.forEach(d => {
      const bar = make('button', { type: 'button', className: 'bar' }, make('i'));
      const label = date(d.day + 'T12:00:00') + ': ' + d[field] + ' ' + unit;
      bar.setAttribute('aria-label', label);
      bar.firstChild.style.height = d[field] ? Math.max(3, d[field] / top * 100) + '%' : '0';
      const show = () => { const r = bar.getBoundingClientRect(); tip.textContent = label; tip.hidden = false;
        const half = tip.offsetWidth / 2 + 6; tip.style.left = Math.min(innerWidth - half, Math.max(half, r.left + r.width / 2)) + 'px'; tip.style.top = r.top + 'px'; };
      bar.addEventListener('pointerenter', show); bar.addEventListener('focus', show);
      ['pointerleave', 'blur'].forEach(n => bar.addEventListener(n, () => { tip.hidden = true; }));
      bars.append(bar);
    });
    const table = make('table', {}, make('tr', {}, make('th', { textContent: 'День' }), make('th', { textContent: unit })),
      ...days.slice().reverse().map(d => make('tr', {}, make('td', { textContent: date(d.day + 'T12:00:00') }), make('td', { textContent: d[field] }))));
    return [make('div', { className: 'chart' }, bars, make('span', { className: 'peak', textContent: 'максимум ' + top }),
      make('div', { className: 'axis' }, make('span', { textContent: date(days[0].day + 'T12:00:00') }), make('span', { textContent: 'сегодня' }))),
      make('details', {}, make('summary', { textContent: 'Таблицей' }), make('div', { className: 'scroll' }, table))];
  }

  function draw() {
    const s = stats;
    $('#tiles').replaceChildren(...[[s.visits_today, 'посетителей сегодня'], [s.active_week, 'посетителей за 7 дней'], [s.users, 'аккаунтов всего'],
      [s.new_today, 'новых сегодня'], [s.votes.up + s.votes.down, 'оценок за 7 дней'], [s.pending.length, 'тем на одобрение']]
      .map(([n, label]) => make('div', { className: 'tile' }, make('b', { textContent: n }), label)));

    fill('pending', 'Темы на одобрение', s.pending.length ? '' : 'всё разобрано', ...(s.pending.length ? s.pending.map(t =>
      line(t.name, [t.about, (t.tags || []).join(', ')].filter(Boolean).join(' · '), button('Разрешить', () => rpc('moderate', { p_id: t.id, p_ok: true }), 'dark'), button('Запретить', () => rpc('moderate', { p_id: t.id, p_ok: false }))))
      : [none('Когда читатель предложит свою тему, она появится здесь.')]));
    fill('visits', 'Посетители', '30 дней', ...chart(s.days, 'visits', 'посетителей'));
    fill('joined', 'Регистрации', '30 дней', ...chart(s.days, 'users', 'регистраций'));

    const top = Math.max(1, ...s.topics.map(t => t.n));
    fill('topics', 'Популярные темы', 'сколько читателей выбрали', ...(s.topics.length ? s.topics.slice(0, 12).map(t => {
      const bar = make('i'); bar.style.width = t.n / top * 100 + '%';
      return make('div', { className: 'rank' }, make('span', { textContent: t.name }), make('span', {}, bar), make('span', { textContent: t.n }));
    }) : [none('Появятся, когда зарегистрируются читатели.')]));
    fill('liked', 'Лучшие новости недели', '👍 ' + s.votes.up + ' · 👎 ' + s.votes.down + ' · ★ ' + s.votes.fav, ...(s.top.length ? s.top.map(t => {
      const a = make('a', { textContent: t.title, target: '_blank', rel: 'noopener noreferrer' });
      if (/^https?:[/][/]/.test(t.url)) a.href = t.url;
      return line(a, t.category, make('span', { className: 'count', textContent: '+' + t.n }));
    }) : [none('Оценок за неделю нет.')]));

    fill('errors', 'Ошибки у посетителей', s.errors.length ? button('Очистить', () => rpc('admin_clear_errors', {})) : 'за 3 дня', ...(s.errors.length
      ? s.errors.map(e => line(e.message, date(e.at, true), make('span', { className: 'count', textContent: '×' + e.hits }))) : [none('Ошибок не было.')]));

    fill('own', 'Свои темы читателей', 'всего ' + s.user_topics.length, ...(s.user_topics.length ? s.user_topics.map(t =>
      line(t.name, 'аккаунт ' + t.num + ' · новостей: ' + t.items, make('span', { className: 'mark', textContent: STATUS[t.status] || t.status }),
        button('Удалить', async () => { if (!confirm('Удалить тему «' + t.name + '» у читателя?')) return; await rpc('admin_topic_delete', { p_id: t.id }); }))) : [none('Пока никто не создал свою тему.')]));

    const table = make('table', {}, make('tr', {}, ...['ID', 'Вход', 'Регистрация', 'Тариф', 'Тем', 'Своих', ''].map(x => make('th', { textContent: x }))));
    s.people.forEach(p => {
      const act = p.role === 'owner' ? make('span', { className: 'mark', textContent: 'это вы' })
        : p.role === 'blocked' ? button('Разблокировать', () => rpc('admin_block', { p_num: p.num, p_block: false }))
        : button('Заблокировать', async () => { if (!confirm('Заблокировать аккаунт ' + p.num + '? Он выйдет на всех устройствах.')) return; await rpc('admin_block', { p_num: p.num, p_block: true }); });
      table.append(make('tr', {}, ...[p.num, VIA[p.via] || p.via, date(p.at, true), p.plan + (p.until ? ' до ' + date(p.until) : ''), p.builtins, p.own].map(x => make('td', { textContent: x })), make('td', {}, act)));
    });
    const open = s.registration;
    fill('people', 'Аккаунты', button(open ? 'Закрыть регистрацию' : 'Открыть регистрацию', async () => {
      if (open && !confirm('Закрыть регистрацию? Новые люди не смогут создать аккаунт, остальные продолжат пользоваться сайтом.')) return;
      await rpc('admin_registration', { p_open: !open }); }, open ? '' : 'dark'),
      make('p', { className: 'sub', textContent: (open ? 'Регистрация открыта' : 'Регистрация закрыта') + ' · ' + Object.entries(s.sources).map(([k, n]) => (VIA[k] || k) + ': ' + n).join(' · ') }),
      make('div', { className: 'scroll' }, table));
    // промокоды: скидка на первую оплату или бесплатный тариф
    const select = pairs => make('select', {}, ...pairs.map(([v, t]) => make('option', { value: v, textContent: t })));
    const what = select([['plan:plus', 'Бесплатно «Плюс»'], ['plan:pro', 'Бесплатно «Про»'], ['discount:30', 'Скидка 30%'], ['discount:50', 'Скидка 50%'], ['discount:70', 'Скидка 70%']]);
    const days = select([['30', 'на 30 дней'], ['90', 'на 90 дней'], ['365', 'на год'], ['', 'бессрочно']]);
    const uses = make('input', { type: 'number', min: 1, max: 100000, value: 1 });
    uses.title = 'Сколько человек смогут применить'; uses.setAttribute('aria-label', uses.title);
    const valid = select([['30', 'код живёт 30 дней'], ['90', 'код живёт 90 дней'], ['', 'код без срока']]);
    what.addEventListener('change', () => { days.hidden = what.value.startsWith('discount'); });
    fill('promos', 'Промокоды', 'число — сколько человек применят', make('div', { className: 'form' }, what, days, uses, valid, button('Создать код', async () => {
      const [kind, value] = what.value.split(':');
      const code = await rpc('admin_promo_create', { p_kind: kind, p_percent: kind === 'discount' ? Number(value) : null, p_plan: kind === 'plan' ? value : null,
        p_days: kind === 'plan' && days.value ? Number(days.value) : null, p_uses: Math.max(1, Number(uses.value) || 1), p_valid_days: valid.value ? Number(valid.value) : null });
      if (!/^[0-9A-F]{10}$/.test(code)) throw new Error('promo');
    }, 'dark')), ...(promos.length ? promos.slice(0, 40).map(c => line(make('span', { className: 'code', textContent: c.code }),
      (c.kind === 'discount' ? 'скидка ' + c.percent + '%' : '«' + c.plan + '» ' + (c.days ? 'на ' + c.days + ' дн.' : 'бессрочно')) + ' · применили ' + c.used + ' из ' + c.max
        + (c.expires ? ' · до ' + date(c.expires) : ''), c.closed ? make('span', { className: 'mark', textContent: 'закрыт' }) : button('Закрыть', () => rpc('admin_promo_close', { p_code: c.code }))))
      : [none('Кодов пока нет.')]));
    $('#updated').textContent = 'Обновлено ' + date(Date.now(), true);
  }

  async function system() {
    let runs;
    try { runs = await rpc('admin_journal', {}); } catch (e) { runs = null; }
    if (!runs || !runs.length) { $('#journal').hidden = true; return fill('system', 'Сборка сайта', '', none('Журнал появится после следующей сборки.')); }
    $('#journal').hidden = false;
    const last = runs[runs.length - 1];
    const day = last.at.slice(0, 10);
    const today = runs.filter(r => r.at.slice(0, 10) === day);
    const age = Math.round((Date.now() - Date.parse(last.at)) / 60000);
    const meter = (label, used, cap, unit) => { const bar = make('i'); bar.style.width = Math.min(100, used / cap * 100) + '%';
      return make('div', { className: 'meter' }, make('p', {}, make('span', { textContent: label }), make('span', { textContent: used + ' из ' + cap + (unit || '') + (used >= cap ? ' · исчерпан' : '') })), make('div', {}, bar)); };
    const news = runs.slice().reverse().find(r => r.mode === 'новости' && r.on_site !== undefined);
    const warnings = new Map();
    today.forEach(r => r.warnings.forEach(([text, n]) => { const key = text.split(':')[0]; warnings.set(key, (warnings.get(key) || 0) + n); }));
    fill('system', 'Сборка сайта', age < 90 ? 'работает' : 'давно не обновлялся',
      line('Последний запуск: ' + (age < 60 ? age + ' мин назад' : Math.round(age / 60) + ' ч назад'), last.error || last.mode + ' · ' + last.seconds + ' с'),
      line('Новостей за сегодня: ' + (news ? news.on_site : '—'), news ? 'последний сбор ' + date(news.at, true) : ''),
      ...(last.rub && last.rub.key ? [meter('ProxyAPI сегодня', last.rub.day, last.rub.day_cap, ' ₽'), meter('ProxyAPI за месяц', last.rub.month, last.rub.month_cap, ' ₽'),
        make('p', { className: 'empty', textContent: Object.entries(last.rub.by).sort((a, b) => b[1] - a[1]).map(([k, n]) => k + ': ' + n + ' ₽').join(' · ') })]
        : [line('Платные модели не подключены', 'Добавьте секрет PROXYAPI_KEY в GitHub')]),
      meter('Gemini, запросов сегодня', last.gemini, CFG.gemini), meter('OpenRouter, запросов сегодня', last.openrouter, CFG.openrouter),
      make('details', {}, make('summary', { textContent: 'Замечания сборки за день: ' + [...warnings.values()].reduce((a, b) => a + b, 0) }),
        ...[...warnings].sort((a, b) => b[1] - a[1]).slice(0, 12).map(([text, n]) => line(text, '', make('span', { className: 'count', textContent: '×' + n })))));
    const log = make('table', {}, make('tr', {}, ...['Время', 'Тип', 'Отобрано', 'Подробно', 'С фото', 'Длился', 'Замечаний', 'Итог'].map(x => make('th', { textContent: x }))));
    runs.slice(-40).reverse().forEach(r => log.append(make('tr', {}, ...[date(r.at, true), r.mode, Object.values(r.selected || {}).reduce((a, b) => a + b, 0),
      r.details ? r.details.done + ' из ' + r.details.all : '—', r.pictures ? r.pictures.with + ' из ' + r.pictures.all : '—', r.seconds + ' с',
      r.warnings.reduce((a, b) => a + b[1], 0), r.error ? 'сбой' : r.retry ? 'повтор' : 'ок'].map(x => make('td', { textContent: x })))));
    const notes = new Map();
    today.forEach(r => r.warnings.forEach(([text, n]) => notes.set(text, (notes.get(text) || 0) + n)));
    fill('journal', 'Журнал сборок', 'виден только вам', make('div', { className: 'scroll' }, log),
      make('details', {}, make('summary', { textContent: 'Все замечания за день' }), ...[...notes].sort((a, b) => b[1] - a[1]).slice(0, 60).map(([text, n]) =>
        line(text, '', make('span', { className: 'count', textContent: '×' + n })))));
  }

  function refuse(text, login) {
    gate.hidden = false; $('main').hidden = true;
    gate.replaceChildren(make('p', { textContent: text }), make('a', { className: 'btn dark', href: './', textContent: login ? 'Войти на сайте' : 'На сайт' }));
  }
  async function support() {
    let list;
    try { list = await rpc('admin_support', {}); } catch (e) { list = null; }
    if (!list) return fill('support', 'Поддержка', '', none('Заработает после выполнения нового auth.sql.'));
    const open = list.filter(x => !x.done).length;
    fill('support', 'Поддержка', open ? 'ждут ответа: ' + open : 'всё разобрано', ...(list.length ? list.map(x => {
      const mail = make('a', { textContent: x.email, href: 'mailto:' + encodeURIComponent(x.email).replace('%40', '@') });
      return line(x.message, date(x.at, true) + (x.num ? ' · аккаунт ' + x.num : ' · гость'), mail,
        x.done ? button('Удалить', () => rpc('admin_support_done', { p_id: x.id, p_delete: true }))
          : button('Отвечено', () => rpc('admin_support_done', { p_id: x.id, p_delete: false }), 'dark'));
    }) : [none('Обращений пока нет.')]));
  }
  async function load() {
    const data = await rpc('admin_stats', {});
    if (!data) return refuse('Эта страница доступна только владельцу сайта.', true);
    stats = data;
    try { promos = await rpc('admin_promos', {}) || []; } catch (e) { promos = []; }
    gate.hidden = true; $('main').hidden = false;
    draw();
    await support();
  }
  if (!token) return refuse('Войдите в аккаунт владельца, чтобы открыть центр управления.', true);
  load().then(system).catch(() => refuse('Данные не загрузились. Проверьте, что новый auth.sql выполнен в Supabase, и обновите страницу.'));
  setInterval(() => { if (!document.hidden && stats) { load().catch(() => {}); system(); } }, 120000);
})();
</script>
</body>
</html>
"""
