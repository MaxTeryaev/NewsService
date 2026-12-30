"""Страницы «поделиться»: s/<id>.html на каждую новость сайта.

Ссылка из кнопки «Поделиться» ведёт сюда, а не к источнику: у каждого читателя своя лента, поэтому
новости нужна собственная страница. Она показывает новость целиком и приглашает собрать свою ленту.
Страницы личных тем не создаются: их содержимое видит только владелец темы.
"""
import datetime
import hashlib
import html
import re

KEEP_DAYS = 90                      # столько живёт ссылка после последнего появления новости на сайте
SLOGAN = "только те новости, которые я хочу"


def share_id(url):
    return hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]


def _e(value):
    return html.escape(str(value or ""), quote=True)


CSS = """
@font-face { font-family: 'Coolvetica'; src: url('../assets/coolvetica-rg.ttf') format('truetype'); font-display: swap; }
* { box-sizing: border-box; }
html, body { overflow-x: hidden; }
body { margin: 0; background: #fff; color: #000; font-family: 'Coolvetica', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; overflow-x: hidden; }
main { max-width: 640px; margin: 0 auto; padding: 32px 24px 48px; }
header { text-align: center; }
header a { display: inline-block; }
header img { display: block; height: 56px; width: auto; }
header p { margin: 10px 0 0; font-size: 13px; }
.hello { margin: 44px 0 18px; text-align: center; font-size: 15px; font-weight: 600; color: #7D7D7D; }
.glow { position: relative; border: 3px solid transparent; box-shadow: 0 0 22px rgba(255,194,51,.35), 0 0 34px rgba(246,181,234,.32);
  background: linear-gradient(#fff, #fff) padding-box, linear-gradient(120deg, #FFC233, #FFAE8C 35%, #FFD45C 62%, #F29BE3) border-box; }
article { border-radius: 40px; padding: 34px 34px 30px; overflow-wrap: anywhere; }
.meta { display: flex; flex-wrap: wrap; align-items: center; gap: 14px; font-size: 14px; font-weight: 600; }
.src { border: 2px solid #000; border-radius: 999px; padding: 7px 18px; color: #000; text-decoration: none; }
.src:hover { background: #000; color: #fff; }
h1 { margin: 26px 0 0; font-size: 36px; line-height: 1.08; font-weight: 700; letter-spacing: -.01em; }
.lead { margin: 18px 0 0; font-size: 18px; line-height: 1.45; color: #555; }
figure { margin: 26px 0 0; }
figure img { display: block; width: 100%; max-height: 360px; object-fit: cover; border-radius: 24px; }
figcaption { margin-top: 8px; font-size: 11px; color: #9A9A9A; }
article section { margin-top: 26px; }
article h2 { margin: 0 0 8px; font-size: 21px; line-height: 1.15; }
article section p { margin: 0; font-size: 17px; line-height: 1.5; }
.big { display: block; margin: 0 0 6px; font-size: 44px; font-weight: 700; line-height: 1; }
.pitch { margin-top: 56px; text-align: center; }
.pitch h3 { margin: 0; font-size: 34px; line-height: 1.08; letter-spacing: -.01em; }
.pitch ul { display: grid; gap: 10px; margin: 24px 0 30px; padding: 0; list-style: none; font-size: 17px; }
.cta { display: inline-flex; align-items: center; justify-content: center; min-height: 62px; padding: 0 38px; border-radius: 999px; color: #fff; font-size: 19px;
  font-weight: 700; text-decoration: none; background: linear-gradient(#000, #000) padding-box, linear-gradient(120deg, #FFC233, #FFAE8C 35%, #FFD45C 62%, #F29BE3) border-box; }
.cta:hover { transform: translateY(-2px); }
.cta { transition: transform .4s ease; }
.free { margin: 16px 0 0; font-size: 13px; color: #7D7D7D; }
.again { display: block; margin: 22px auto 0; padding: 12px 24px; border: 1.5px solid #D7D7D7; border-radius: 999px; background: #fff; color: #000; font: inherit; font-size: 15px; font-weight: 600; cursor: pointer; }
footer { margin-top: 56px; text-align: center; font-size: 12px; color: #9A9A9A; }
footer a { color: inherit; margin: 0 8px; }
.fx { position: absolute; z-index: 2; pointer-events: none; transform: translate(-50%, -50%) scale(0); animation: fx var(--life) ease-in-out forwards; }
.fx.flare { width: var(--w); height: var(--h); border-radius: 50%; rotate: var(--turn); background: radial-gradient(closest-side, var(--tone), rgba(255,255,255,0)); }
.fx.star { width: var(--w); height: var(--w); background: var(--tone); clip-path: polygon(50% 0, 60% 40%, 100% 50%, 60% 60%, 50% 100%, 40% 60%, 0 50%, 40% 40%); }
@keyframes fx { 0% { opacity: 0; transform: translate(-50%, -50%) scale(0); } 45% { opacity: 1; transform: translate(-50%, -50%) scale(1); }
  100% { opacity: 0; transform: translate(-50%, -50%) scale(.35) rotate(50deg); } }
@media (max-width: 520px) { main { padding: 24px 16px 40px; } article { padding: 26px 22px 24px; border-radius: 30px; }
  h1 { font-size: 28px; } .pitch h3 { font-size: 27px; } header img { height: 42px; } }
@media (prefers-reduced-motion: reduce) { .fx { display: none; } .cta { transition: none; } }
"""

# те же всполохи, что на выбранной теме на главной, но по контуру прямоугольника со скруглёнными углами
JS = """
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
"""


def page(site, article, source, date, lead, points, photo):
    """Одна страница. points — мысли новости [{h, t, n}], photo — {u, c} или None."""
    url = article["url"].split("#")[0]
    link = url if re.match(r"https?://", url) else site
    title = article["title"]
    address = f"{site}s/{share_id(article['url'])}.html"
    blocks = []
    for x in points:
        if not x.get("t") or x["t"].strip() == lead.strip():
            continue
        big = f'<span class="big">{_e(x["n"])}</span>' if x.get("n") else ""
        head = f'<h2>{_e(x["h"])}</h2>' if x.get("h") else ""
        blocks.append(f"<section>{big}{head}<p>{_e(x['t'])}</p></section>")
    figure = ""
    if photo:
        src = photo["u"] if photo["u"].startswith("https://") else "../" + photo["u"]
        figure = (f'<figure><img src="{_e(src)}" alt="" referrerpolicy="no-referrer" onerror="this.parentNode.remove()">'
                  f'<figcaption>{_e(photo.get("c") or "Wikimedia Commons")}</figcaption></figure>')
    return f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<!-- d:{datetime.date.today().isoformat()} -->
<title>{_e(title)} — вкурсе.</title>
<meta name="description" content="{_e(lead)}">
<meta name="referrer" content="no-referrer">
<link rel="canonical" href="{_e(address)}">
<meta property="og:type" content="article"><meta property="og:site_name" content="вкурсе.">
<meta property="og:title" content="{_e(title)}"><meta property="og:description" content="{_e(lead)}">
<meta property="og:url" content="{_e(address)}"><meta property="og:image" content="{_e(site)}assets/og.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../assets/icon.svg">
<link rel="stylesheet" href="share.css"></head><body><main>
<header><a href="../?from=share"><img src="logo.svg" alt="вкурсе."></a><p>{SLOGAN}</p></header>
<p class="hello">Вам поделились новостью</p>
<article class="glow" data-spark="14">
  <div class="meta"><a class="src" href="{_e(link)}" target="_blank" rel="noopener noreferrer">{_e(source)}</a><span>{_e(date)}</span></div>
  <h1>{_e(title)}</h1>
  <p class="lead">{_e(lead)}</p>
  {figure}
  {''.join(blocks)}
</article>
<div class="pitch">
  <h3>А какие новости хотите вы?</h3>
  <ul><li>Только выбранные вами темы</li><li>Без политики и информационного шума</li><li>Суть за минуту: новость листается слайдами</li></ul>
  <a class="cta glow" data-spark="9" href="../?from=share">Собрать свою ленту</a>
  <p class="free">Бесплатный тариф. Войти можно без почты и телефона.</p>
  <button type="button" class="again">Поделиться этой новостью</button>
</div>
<footer><a href="../privacy.html">Политика</a><a href="../rules.html">Правила</a>18+</footer>
</main><script src="share.js"></script></body></html>
"""


def write(folder, pages, today, logo_svg):
    """Записывает страницы {id: html} и убирает те, что не появлялись на сайте KEEP_DAYS дней."""
    folder.mkdir(exist_ok=True)
    # стили, скрипт и логотип общие для всех страниц, иначе папка росла бы в разы быстрее
    for name, text in (("share.css", CSS), ("share.js", JS), ("logo.svg", logo_svg)):
        path = folder / name
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
    for key, text in pages.items():
        path = folder / f"{key}.html"
        # дата внутри страницы не повод переписывать файл каждый запуск
        stamp = re.compile(r"<!-- d:[\d-]+ -->")
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        if stamp.sub("", old) != stamp.sub("", text):
            path.write_text(text, encoding="utf-8")
    limit = (today - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    for path in folder.glob("*.html"):
        if path.stem in pages:
            continue
        found = re.search(r"<!-- d:([\d-]+) -->", path.read_text(encoding="utf-8")[:600])
        if found and found.group(1) < limit:
            path.unlink()
