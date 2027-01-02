# Проверка темы: «поняли вас так». Один и тот же блок на главной и на странице настроек.
# Обычные строки без f-подстановок: фигурные скобки в JS и CSS одинарные.

CSS = """
.tc { margin: 4px 0 18px; font-size: 13px; line-height: 1.55; color: #000; text-align: left; }
.tc p { margin: 0 0 10px; font-size: 13px; line-height: 1.55; color: #555; }
.tc p b { color: #000; font-weight: 700; }
.tc-names { display: flex; flex-wrap: wrap; gap: 7px; margin: 0 0 12px; }
.tc-name { display: inline-flex; align-items: center; gap: 7px; border: 1px solid #000; border-radius: 999px; padding: 5px 6px 5px 13px; font-size: 12px; font-weight: 600; }
.tc-name small { font-size: 11px; font-weight: 400; color: #777; }
.tc-name.unknown { border-style: dashed; }
.tc-name button { border: 0; background: transparent; color: #000; font: inherit; font-size: 15px; line-height: 1; cursor: pointer; padding: 0 5px; }
.tc-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin: 0 0 10px; }
.tc .tc-row input { flex: 1 1 200px; width: auto; min-width: 0; margin: 0; padding: 10px 16px; border: 1px solid #D7D7D7; border-radius: 999px; font: inherit; font-size: 13px; color: #000; background: #fff; }
.tc .tc-row input:focus { outline: 0; border-color: #000; }
.tc button.tc-btn { border: 1px solid #000; border-radius: 999px; background: #fff; color: #000; font: inherit; font-size: 13px; font-weight: 600; padding: 9px 18px; cursor: pointer; }
.tc button.tc-btn.main { background: #000; color: #fff; }
.tc button.tc-btn:disabled { opacity: .35; cursor: default; }
.tc-other { border: 0; background: transparent; color: #000; font: inherit; font-size: 12px; text-decoration: underline; cursor: pointer; padding: 0; }
"""

JS = """
window.snTopicCheck = function (host, opts) {
  const el = (tag, props, ...kids) => { const n = Object.assign(document.createElement(tag), props || {}); n.append(...kids); return n; };
  const button = (text, cls, click) => { const b = el('button', { type: 'button', className: cls || 'tc-btn', textContent: text }); b.addEventListener('click', click); return b; };
  const field = (placeholder, value, enter) => {
    const i = el('input', { type: 'text', maxLength: 300, placeholder: placeholder, value: value || '' });
    i.addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter') { e.preventDefault(); enter(); } });
    return i;
  };
  const FREQ = { none: 'за месяц новостей не нашли', rare: 'пишут редко' };
  let hints = '', wrong = '', turn = 0;
  const box = el('div', { className: 'tc' });
  host.replaceChildren(box);
  const skip = text => {
    const kids = [el('p', { textContent: text })];
    if (!opts.refine) kids.push(button('Добавить без проверки', 'tc-btn main', () => opts.done({})));
    kids.push(' ', button('Проверить ещё раз', 'tc-btn', run));
    box.replaceChildren(...kids);
  };
  async function run() {
    const mine = ++turn;
    box.replaceChildren(el('p', { textContent: 'Проверяем, как мы поняли тему…' }));
    let res;
    try { res = await opts.call(hints, wrong); } catch (e) { res = { status: 'unavailable' }; }
    if (mine !== turn || !box.isConnected) return;
    if (res.status === 'ok') return show(res);
    if (res.status === 'forbidden') return box.replaceChildren(el('p', { textContent: 'Такая тема запрещена правилами сайта.' }));
    if (res.status === 'login') return skip('Проверка работает после входа в аккаунт.');
    skip(res.status === 'limit' ? 'Проверки на сегодня закончились.' : 'Проверка сейчас недоступна.');
  }
  function show(res) {
    const gone = new Set();
    const names = el('div', { className: 'tc-names' });
    (res.names || []).forEach((n, i) => {
      const note = n.known === false ? 'не узнали' : FREQ[n.freq] || n.what || '';
      const chip = el('span', { className: 'tc-name' + (n.known === false ? ' unknown' : '') }, n.name);
      if (note) chip.append(el('small', { textContent: note }));
      const x = button('×', 'tc-x', () => { gone.add(i); chip.remove(); });
      x.setAttribute('aria-label', 'Убрать ' + n.name);
      chip.append(x);
      names.append(chip);
    });
    const more = () => { const v = add.value.trim(); if (!v) return add.focus(); hints = hints ? hints + ', ' + v : v; run(); };
    const add = field('Компании, люди, продукты', '', more);
    const yes = button('Да, верно', 'tc-btn main', () => {
      if (add.value.trim()) return more();   // вписанное сначала проверяем
      yes.disabled = true;
      opts.done({ preview: res.id, keep: (res.names || []).map((n, i) => i).filter(i => !gone.has(i)) });
    });
    const no = button('Нет, не то', 'tc-btn', () => {
      const fix = () => { const v = say.value.trim(); if (!v) return say.focus(); wrong = v; run(); };
      const say = field('О чём тема на самом деле?', '', fix);
      const kids = [el('p', { textContent: 'Напишите своими словами, и мы проверим заново.' }), el('div', { className: 'tc-row' }, say, button('Проверить', 'tc-btn main', fix))];
      (res.other || []).forEach(o => kids.push(el('div', {}, button('Может быть, ' + o + '?', 'tc-other', () => { wrong = o; run(); }))));
      box.replaceChildren(...kids);
      say.focus();
    });
    const kids = [el('p', {}, 'Новости будут о: ', el('b', { textContent: res.means }))];
    if (res.names && res.names.length) kids.push(names);
    if ((res.names || []).some(n => n.freq)) kids.push(el('p', { textContent: 'Покажем новости всей отрасли, а о названных — первыми, как только они выйдут.' }));
    kids.push(el('div', { className: 'tc-row' }, add, button('Проверить', 'tc-btn', more)), el('div', { className: 'tc-row' }, yes, no));
    box.replaceChildren(...kids);
  }
  run();
};
"""
