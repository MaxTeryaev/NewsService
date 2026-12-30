
(() => {
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const tones = ['#FFC233', '#FFAE8C', '#FFD45C', '#F29BE3', '#F6B5EA'];
  const rnd = (a, b) => a + Math.random() * (b - a);
  function point(w, h, r) {
    const a = w - 2 * r, b = h - 2 * r, arc = Math.PI * r / 2;
    let d = rnd(0, 2 * a + 2 * b + 4 * arc);
    const sides = [[a, t => [r + t, 0, 0]], [arc, t => corner(w - r, r, -Math.PI / 2 + t / r)], [b, t => [w, r + t, Math.PI / 2]],
      [arc, t => corner(w - r, h - r, t / r)], [a, t => [w - r - t, h, 0]], [arc, t => corner(r, h - r, Math.PI / 2 + t / r)],
      [b, t => [0, h - r - t, Math.PI / 2]], [arc, t => corner(r, r, Math.PI + t / r)]];
    function corner(x, y, q) { return [x + r * Math.cos(q), y + r * Math.sin(q), q + Math.PI / 2]; }
    for (const [len, at] of sides) { if (d <= len) return at(d); d -= len; }
    return [r, 0, 0];
  }
  document.querySelectorAll('[data-spark]').forEach(box => {
    (function spark() {
      if (!document.hidden && !still.matches && box.querySelectorAll('.fx').length < Number(box.dataset.spark)) {
        const w = box.offsetWidth, h = box.offsetHeight;
        const [x, y, turn] = point(w, h, Math.min(parseFloat(getComputedStyle(box).borderTopLeftRadius) || 0, h / 2, w / 2));
        const star = Math.random() < .45, out = star ? rnd(-5, 5) : 0, node = document.createElement('span');
        node.className = 'fx ' + (star ? 'star' : 'flare');
        node.style.cssText = 'left:' + (x + out - 3) + 'px;top:' + (y + out - 3) + 'px;--w:' + (star ? rnd(5, 10) : rnd(16, 34)) + 'px;--h:' + rnd(6, 11)
          + 'px;--turn:' + turn + 'rad;--tone:' + tones[Math.floor(rnd(0, tones.length))] + ';--life:' + rnd(.8, 1.8) + 's';
        node.addEventListener('animationend', () => node.remove());
        box.append(node);
      }
      setTimeout(spark, rnd(90, 300));
    })();
  });
  const again = document.querySelector('.again');
  again.addEventListener('click', async () => {
    const url = location.href.split('#')[0];
    try {
      if (navigator.share) await navigator.share({ title: document.title, url: url });
      else { await navigator.clipboard.writeText(url); again.textContent = 'Ссылка скопирована'; }
    } catch (e) { if (e.name !== 'AbortError') again.textContent = 'Скопируйте адрес из строки браузера'; }
  });
})();
