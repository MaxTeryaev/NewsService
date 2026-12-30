"""Страница тарифов plans.html. Цены, лимиты и состояние подписки приходят из Supabase; оплаты пока нет."""
import json


def render(font_src, logo_src, supabase_url, supabase_key):
    config = json.dumps({"url": supabase_url, "key": supabase_key}, ensure_ascii=False).replace("</", "<\\/")
    font = (f'@font-face {{ font-family: "Coolvetica"; src: url({font_src}) format("truetype"); font-weight: 100 900; '
            f'font-display: block; }}') if font_src else ""
    logo = f'<img src="{logo_src}" alt="вкурсе.">' if logo_src else "вкурсе."
    return PAGE.replace("__FONT__", font).replace("__LOGO__", logo).replace("__CONFIG__", config)


PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:; connect-src https://hlmmxkczocqwfmvlpcfi.supabase.co; base-uri 'none'; form-action 'none'">
<script>if (top !== self) top.location = self.location;</script>
<title>вкурсе.: тарифы</title>
<style>
  __FONT__
  * { box-sizing: border-box; font-family: "Coolvetica", -apple-system, sans-serif; }
  body { margin: 0; background: #fff; color: #000; -webkit-font-smoothing: antialiased; -webkit-user-select: none; user-select: none; }
  input { -webkit-user-select: text; user-select: text; }
  [hidden] { display: none !important; }
  .page { max-width: 1240px; margin: 0 auto; padding: 36px 32px 96px; }
  header { display: flex; align-items: center; justify-content: space-between; gap: 20px; margin-bottom: 72px; }
  header img { display: block; height: 38px; }
  h1 { margin: 0 0 12px; font-size: 56px; line-height: 1.04; font-weight: 800; text-align: center; }
  .sub { margin: 0 auto 48px; max-width: 560px; font-size: 18px; line-height: 1.45; color: #6E6E6E; text-align: center; }
  .btn { display: inline-flex; align-items: center; justify-content: center; height: 46px; padding: 0 22px; border: 1.5px solid #D7D7D7; border-radius: 999px;
    background: #fff; color: #000; font-size: 16px; font-weight: 600; text-decoration: none; cursor: pointer; white-space: nowrap; transition: border-color .4s ease, background .4s ease; }
  .btn:hover { border-color: #7D7D7D; }
  .btn.dark { border-color: #000; background: #000; color: #fff; }
  .btn.dark:hover { background: #2B2B2B; }
  .btn:disabled { opacity: .4; cursor: default; }
  .plans { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
  .plan { display: flex; flex-direction: column; min-width: 0; padding: 36px; border-radius: 40px; background: #F4F4F4; }
  .plan.now { background: linear-gradient(#fff, #fff) padding-box, linear-gradient(120deg, #FFC233, #FFAE8C 35%, #FFE27A 62%, #F6B5EA) border-box;
    border: 2px solid transparent; padding: 34px; box-shadow: 0 0 34px rgba(255,194,51,.28), 0 0 44px rgba(246,181,234,.26); }
  .name { display: flex; align-items: center; justify-content: space-between; gap: 12px; min-height: 32px; font-size: 25px; font-weight: 700; }
  .name span { padding: 6px 13px; border-radius: 999px; background: #000; color: #fff; font-size: 14px; font-weight: 600; }
  .price { display: flex; align-items: baseline; gap: 12px; margin: 22px 0 28px; font-size: 52px; line-height: 1; font-weight: 800; font-variant-numeric: tabular-nums; }
  .price s { font-size: 25px; font-weight: 600; color: #A8A8A8; } .price small { font-size: 17px; font-weight: 500; color: #8A8A8A; }
  ul { flex: 1; margin: 0 0 32px; padding: 0; list-style: none; font-size: 17px; line-height: 1.35; }
  li { padding: 13px 0; border-top: 1px solid rgba(0,0,0,.09); }
  .plan .btn { width: 100%; height: 56px; font-size: 17px; }
  .plan .note { min-height: 20px; margin: 12px 0 0; font-size: 14px; line-height: 1.4; color: #8A8A8A; text-align: center; }
  .promo { display: flex; align-items: center; justify-content: space-between; gap: 24px; margin-top: 16px; padding: 30px 36px; border-radius: 40px; background: #F4F4F4; }
  .promo h2 { margin: 0 0 4px; font-size: 25px; } .promo p { margin: 0; font-size: 16px; line-height: 1.4; color: #6E6E6E; }
  .promo p.bad { color: #000; font-weight: 600; }
  .promo form { display: flex; gap: 10px; flex: 0 1 460px; }
  .promo input { flex: 1; min-width: 0; height: 56px; padding: 0 24px; border: 1.5px solid #D7D7D7; border-radius: 999px; background: #fff; color: #000;
    font-size: 17px; text-transform: uppercase; outline: 0; }
  .promo input::placeholder { text-transform: none; } .promo input:focus { border-color: #000; }
  .promo .btn { height: 56px; padding: 0 28px; }
  .small { margin: 28px auto 0; max-width: 640px; font-size: 14px; line-height: 1.5; color: #8A8A8A; text-align: center; }
  @media (max-width: 900px) { .plans { grid-template-columns: minmax(0, 1fr); } .promo { flex-direction: column; align-items: stretch; } .promo form { flex: none; } ul { margin-bottom: 24px; } }
  @media (max-width: 560px) { .page { padding: 18px 12px 60px; } header { margin: 0 4px 44px; } header img { height: 29px; } h1 { font-size: 38px; }
    .sub { margin-bottom: 30px; font-size: 16px; } .plan { padding: 26px 24px; border-radius: 32px; } .plan.now { padding: 24px 22px; } .promo { padding: 26px 24px; border-radius: 32px; }
    .promo form { flex-direction: column; } .promo input, .promo .btn { flex: none; width: 100%; } }
</style>
</head>
<body>
<div class="page">
  <header><a href="./">__LOGO__</a><a class="btn" href="./">На сайт</a></header>
  <h1>Тарифы</h1>
  <p class="sub" id="sub">Загружаем…</p>
  <main hidden>
    <div class="plans"></div>
    <section class="promo"><div><h2>Промокод</h2><p id="promo-note">Скидка или бесплатный период.</p></div>
      <form><input type="text" maxlength="40" placeholder="Введите код" autocomplete="off" autocapitalize="characters" aria-label="Промокод"><button class="btn dark">Применить</button></form></section>
    <p class="small">Оплата пока не подключена. При отмене или переходе на тариф ниже всё оплаченное время остаётся за вами, а темы сверх лимита
      не удаляются: они ждут на паузе.</p>
  </main>
</div>
<script>window.PLANS = __CONFIG__;</script>
<script>
(() => {
  const CFG = window.PLANS;
  const token = localStorage.getItem('snSession');
  const $ = s => document.querySelector(s);
  let me = null, list = [];
  async function rpc(name, args) {
    const r = await fetch(CFG.url + '/rest/v1/rpc/' + name, { method: 'POST',
      headers: { apikey: CFG.key, Authorization: 'Bearer ' + CFG.key, 'Content-Type': 'application/json' }, body: JSON.stringify(args || {}) });
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }
  const make = (tag, props, ...children) => { const x = Object.assign(document.createElement(tag), props || {}); x.append(...children); return x; };
  const day = v => new Date(v).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' }).replace(/ г\\.$/, '');
  const money = n => Number(n).toLocaleString('ru-RU') + ' ₽';
  const plural = (n, one, few, many) => (n % 10 === 1 && n % 100 !== 11 ? one : n % 10 > 1 && n % 10 < 5 && (n % 100 < 10 || n % 100 > 20) ? few : many);
  const often = h => (h >= 24 ? 'раз в день' : Math.round(24 / h) + ' ' + plural(Math.round(24 / h), 'раз', 'раза', 'раз') + ' в день');

  function draw(quotes) {
    const mine = me && me.plan;
    const owner = me && me.role === 'owner';
    const current = mine && !owner ? list.find(p => p.code === mine.code) : null;
    $('#sub').textContent = owner ? 'Вы владелец: лимиты на вас не распространяются. Так страницу видят читатели.'
      : !me ? 'Войдите на сайте, чтобы выбрать тариф или применить промокод.'
      : 'Сейчас у вас «' + mine.title + '»' + (mine.until ? ' до ' + day(mine.until) : '') + (mine.next ? '. Потом — «' + list.find(p => p.code === mine.next).title + '»' : '') + '.';
    $('.plans').replaceChildren(...list.map(p => {
      const now = current && current.code === p.code;
      const sale = mine && mine.discount && p.price ? Math.round(p.price * (100 - mine.discount) / 100) : null;
      const price = make('div', { className: 'price' }, money(sale === null ? p.price : sale));
      if (sale !== null) price.append(make('s', { textContent: money(p.price) }));
      if (p.price) price.append(make('small', { textContent: 'в месяц' }));
      const lines = [p.ready >= 60 ? 'Все готовые темы' : 'До ' + p.ready + ' готовых тем', p.own + ' ' + plural(p.own, 'своя тема', 'свои темы', 'своих тем'),
        'Свои темы обновляются ' + often(p.hours), p.notes ? 'Объясняйте оценки своими словами' : 'Оценки настраивают вашу ленту'];
      const button = make('button', { type: 'button', className: 'btn' });
      let note = '';
      if (!current) { button.textContent = me ? 'Недоступно владельцу' : 'Войти'; button.disabled = !!me; if (!me) button.addEventListener('click', () => location.assign('./')); }
      else if (now && mine.next) { button.textContent = 'Оставить этот тариф'; button.classList.add('dark'); bind(button, p.code); }
      else if (now) { button.textContent = 'Ваш тариф'; button.disabled = true; }
      else if (p.level > current.level) { button.textContent = 'Оплата скоро'; button.disabled = true; const q = quotes[p.code];
        note = q !== undefined && q !== null && q !== (sale === null ? p.price : sale) ? 'К доплате сейчас: ' + money(q) : ''; }
      else if (mine.next === p.code) { button.textContent = 'Начнётся ' + day(mine.until); button.disabled = true; }
      else { button.textContent = p.level ? 'Перейти на этот тариф' : 'Отменить подписку';
        note = mine.until ? 'Сменится ' + day(mine.until) : 'Сменится сразу'; bind(button, p.code, p.title); }
      return make('article', { className: 'plan' + (now ? ' now' : '') }, make('div', { className: 'name' }, p.title, now ? make('span', { textContent: 'сейчас' }) : ''),
        price, make('ul', {}, ...lines.map(x => make('li', { textContent: x }))), button, make('p', { className: 'note', textContent: note }));
    }));
    $('.promo').hidden = !me || owner;
    $('main').hidden = false;
  }
  function bind(button, code, title) {
    button.addEventListener('click', async () => {
      if (title && !confirm('Перейти на «' + title + '»? ' + (me.plan.until ? 'Текущий тариф останется до ' + day(me.plan.until) + '.' : 'Изменение вступит в силу сразу.'))) return;
      button.disabled = true;
      try { await rpc('change_plan', { p_token: token, p_plan: code }); await load(); } catch (e) { button.disabled = false; button.textContent = 'Не вышло, ещё раз'; }
    });
  }
  async function load() {
    [list, me] = await Promise.all([rpc('plans_list'), token ? rpc('me', { p_token: token }) : null]);
    const quotes = {};
    if (me && me.role !== 'owner') await Promise.all(list.filter(p => p.level > me.plan.level).map(async p => { quotes[p.code] = await rpc('plan_quote', { p_token: token, p_plan: p.code }); }));
    if (me) localStorage.setItem('snMe', JSON.stringify(me));
    draw(quotes);
  }
  const ERRORS = { wrong: 'Такого кода нет, или он уже закончился.', used: 'Вы уже применяли этот код.', better: 'У вас уже есть условия не хуже.',
    tries: 'Слишком много попыток. Попробуйте завтра.', login: 'Войдите заново.', owner: 'Владельцу промокоды не нужны.' };
  $('.promo form').addEventListener('submit', async e => {
    e.preventDefault();
    const input = $('.promo input'), note = $('#promo-note'), button = $('.promo .btn');
    if (!input.value.trim()) return;
    const say = (text, bad) => { note.textContent = text; note.className = bad ? 'bad' : ''; };
    button.disabled = true;
    try {
      const res = await rpc('redeem', { p_token: token, p_code: input.value });
      if (res.error) return say(ERRORS[res.error] || 'Не получилось.', true);
      input.value = '';
      await load();
      say(res.kind === 'discount' ? 'Скидка ' + res.percent + '% сохранена: применится при первой оплате.' : 'Тариф «' + res.plan + '» включён' + (res.until ? ' до ' + day(res.until) : ' бессрочно') + '.');
    } catch (err) { say('Нет связи с сервером.', true); } finally { button.disabled = false; }
  });
  load().catch(() => { $('#sub').textContent = 'Тарифы пока недоступны. Попробуйте позже.'; });
})();
</script>
</body>
</html>
"""
