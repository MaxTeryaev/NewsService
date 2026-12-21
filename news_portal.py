"""S.News: собирает новости из RSS и Telegram, отбирает их через Gemini и строит index.html.

Запуск:  GEMINI_API_KEY=... python news_portal.py
Тест без ключа:  python news_portal.py --demo   (без Gemini, берёт свежие записи как есть)
"""
import datetime
import html
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import feedparser
import requests

ROOT = Path(__file__).parent
HISTORY_FILE = ROOT / "history.json"
OUTPUT_FILE = ROOT / "index.html"

TZ = datetime.timezone(datetime.timedelta(hours=2))  # EET, как в макете
HEADERS = {"User-Agent": "Mozilla/5.0 (S.News aggregator)"}
MAX_AGE_HOURS = 36       # записи старше не берём
PER_FEED = 8             # сколько записей брать из одной ленты
PER_CATEGORY = 6         # сколько новостей категории оставить на день
MONTH_TOP = 9            # сколько новостей во вкладке «Главное за месяц»
HISTORY_DAYS = 31

# Категории: описание для Gemini, ленты и ключевые слова.
# keywords=None — лента целиком по теме, фильтр не нужен.
CATEGORIES = {
    "Искусственный интеллект": {
        "brief": "Ключевые новости ИИ за день, которые пугают, радуют или вызывают споры и не оставляют равнодушным.",
        "feeds": [
            ("The Decoder", "https://the-decoder.com/feed/", None),
            ("MIT Technology Review", "https://www.technologyreview.com/topic/artificial-intelligence/feed", None),
            ("404 Media", "https://www.404media.co/rss/", "ai"),
            ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index", "ai"),
            ("The Verge", "https://www.theverge.com/rss/index.xml", "ai"),
            ("OpenAI", "https://openai.com/news/rss.xml", None),
            ("Google AI", "https://blog.google/technology/ai/rss/", None),
            ("Хабр", "https://habr.com/ru/rss/hubs/artificial_intelligence/articles/", None),
        ],
    },
    "AI модели": {
        "brief": ("Новые ИИ-модели и инструменты, которые помогают эффективнее работать в медиа, видео, дизайне, "
                  "веб-дизайне и искусстве. В тезисах обязательно: что умеет и чем лучше конкурентов."),
        "feeds": [
            ("Hugging Face", "https://huggingface.co/blog/feed.xml", None),
            ("MarkTechPost", "https://www.marktechpost.com/feed/", None),
            ("Simon Willison", "https://simonwillison.net/atom/everything/", None),
            ("Creative Bloq", "https://www.creativebloq.com/feeds/all", "creative_ai"),
            ("No Film School", "https://nofilmschool.com/rss.xml", "creative_ai"),
            ("CineD", "https://www.cined.com/feed/", "creative_ai"),
            ("Creative Boom", "https://www.creativeboom.com/feed/", "creative_ai"),
        ],
    },
    "Гаджеты": {
        "brief": ("Только техника Apple, Samsung, Sony, RED, Canon, Nikon, Bose, Logitech, топовая игровая периферия, "
                  "главные новости о комплектующих ПК и мониторах, велосипеды GT и Cannondale. Остальное отбрасывай."),
        "feeds": [
            ("Photar", "https://photar.ru/feed/", "gadgets"),
            ("DPReview", "https://www.dpreview.com/feeds/news.xml", None),
            ("PetaPixel", "https://petapixel.com/feed/", "gadgets"),
            ("Digital Camera World", "https://www.digitalcameraworld.com/feeds/all", "gadgets"),
            ("Canon Rumors", "https://www.canonrumors.com/feed/", None),
            ("Nikon Rumors", "https://nikonrumors.com/feed/", None),
            ("Sony Alpha Rumors", "https://www.sonyalpharumors.com/feed/", None),
            ("Newsshooter", "https://www.newsshooter.com/feed/", "gadgets"),
            ("9to5Mac", "https://9to5mac.com/feed/", None),
            ("MacRumors", "https://www.macrumors.com/macrumors.xml", None),
            ("SamMobile", "https://www.sammobile.com/feed/", None),
            ("Samsung Newsroom", "https://news.samsung.com/global/feed", None),
            ("Tom's Hardware", "https://www.tomshardware.com/feeds/all", "gadgets"),
            ("Notebookcheck", "https://www.notebookcheck.net/News.152.100.html", "gadgets"),
            ("Display Ninja", "https://www.displayninja.com/feed/", None),
            ("What Hi-Fi", "https://www.whathifi.com/feeds/all", "gadgets"),
            ("3DNews", "https://3dnews.ru/news/rss/", "gadgets"),
            ("iXBT", "https://www.ixbt.com/export/news.rss", "gadgets"),
            ("Bikerumor", "https://bikerumor.com/feed/", "bikes"),
            ("Cyclingnews", "https://www.cyclingnews.com/feeds.xml", "bikes"),
            ("road.cc", "https://road.cc/rss", "bikes"),
        ],
    },
    "Новосибирск": {
        "brief": "Главные новости Новосибирска за день: то, что важно жителю города. Без рекламы и мелких происшествий.",
        "feeds": [
            ("НГС", "https://ngs.ru/rss-feeds/rss.xml", None),
            ("АиФ Новосибирск", "https://nsk.aif.ru/rss/all.php", None),
            ("Academ.info", "https://academ.info/news/rss/", None),
            ("АСТ-54", "tg:teleact54", None),
        ],
    },
    "Россия - Украина": {
        "brief": ("Только главные масштабные события конфликта России и Украины: переговоры, крупные удары, "
                  "решения лидеров, санкции. Без мелочей и локальных эпизодов."),
        "feeds": [
            ("Meduza", "https://meduza.io/rss/all", "ru_ua"),
            ("BBC Русская служба", "https://www.bbc.com/russian/index.xml", "ru_ua"),
            ("Коммерсантъ", "https://www.kommersant.ru/RSS/main.xml", "ru_ua"),
            ("ТАСС", "https://tass.ru/rss/v2.xml", "ru_ua"),
            ("РБК", "https://rssexport.rbc.ru/rbcnews/news/30/full.rss", "ru_ua"),
            ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml", "ru_ua"),
        ],
    },
    "Хайп": {
        "brief": ("Самое взрывное со всей планеты: глобальные события, вирусные темы, мемы, мировые хиты музыки, "
                  "кино и сериалов."),
        "feeds": [
            ("Billboard", "https://www.billboard.com/feed/", None),
            ("Pitchfork", "https://pitchfork.com/feed/feed-news/rss", None),
            ("Rolling Stone", "https://www.rollingstone.com/feed/", None),
            ("Variety", "https://variety.com/feed/", None),
            ("Deadline", "https://deadline.com/feed/", None),
            ("IndieWire", "https://www.indiewire.com/feed/", None),
            ("Daily Dot", "https://www.dailydot.com/feed/", None),
            ("Mashable", "https://mashable.com/feeds/rss/all", None),
            ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml", None),
        ],
    },
}

KEYWORDS = {
    "ai": r"\bai\b|artificial intelligence|openai|anthropic|claude|gemini|deepmind|chatgpt|\bllm|нейросет|\bии\b",
    "creative_ai": r"\bai\b|generative|midjourney|runway|kling|veo|sora|flux|firefly|figma|elevenlabs|suno|"
                   r"stable diffusion|нейросет",
    "gadgets": r"apple|iphone|ipad|\bmac|samsung|galaxy|sony|\bred\b|komodo|v-raptor|canon|nikon|bose|logitech|"
               r"razer|steelseries|corsair|nvidia|geforce|\brtx|radeon|\bamd\b|ryzen|intel|\bcpu|\bgpu|monitor|"
               r"oled|монитор|видеокарт|процессор",
    "bikes": r"cannondale|\bgt\b|gt bicycles",
    "ru_ua": r"украин|киев|зеленск|всу|сво\b|перемири|переговор|ukrain|kyiv|zelensk|kremlin|putin|путин",
}

MONTHS_RU = ["янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]


# ---------- сбор ----------

def clean(text, limit=300):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()[:limit]


def fetch_rss(source, url, kw):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"  ! {source}: {e}", file=sys.stderr)
        return []
    feed = feedparser.parse(resp.content)
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=MAX_AGE_HOURS)
    pattern = re.compile(KEYWORDS[kw], re.I) if kw else None
    items = []
    for e in feed.entries:
        stamp = e.get("published_parsed") or e.get("updated_parsed")
        if stamp and datetime.datetime(*stamp[:6], tzinfo=datetime.timezone.utc) < cutoff:
            continue
        title, desc = clean(e.get("title"), 200), clean(e.get("summary"))
        if pattern and not pattern.search(f"{title} {desc}"):
            continue
        if title and e.get("link"):
            items.append({"source": source, "title": title, "link": e.link, "desc": desc})
        if len(items) >= PER_FEED:
            break
    return items


def fetch_telegram(source, channel):
    """Публичная страница t.me/s/<канал> отдаёт последние посты без входа."""
    try:
        page = requests.get(f"https://t.me/s/{channel}", headers=HEADERS, timeout=15).text
    except requests.RequestException as e:
        print(f"  ! {source}: {e}", file=sys.stderr)
        return []
    items = []
    for block in page.split('class="tgme_widget_message_wrap')[1:]:
        post = re.search(r'data-post="([^"]+)"', block)
        text = re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>', block, re.S)
        if not (post and text):
            continue
        body = clean(text.group(1), 400)
        if len(body) < 40:
            continue
        items.append({"source": source, "title": body[:120], "link": f"https://t.me/{post.group(1)}", "desc": body})
    return items[-PER_FEED:]


def collect():
    jobs = [(cat, src, url, kw) for cat, c in CATEGORIES.items() for src, url, kw in c["feeds"]]

    def run(job):
        cat, src, url, kw = job
        items = fetch_telegram(src, url[3:]) if url.startswith("tg:") else fetch_rss(src, url, kw)
        return cat, items

    result = {cat: [] for cat in CATEGORIES}
    with ThreadPoolExecutor(max_workers=12) as pool:
        for cat, items in pool.map(run, jobs):
            result[cat].extend(items)
    for cat, items in result.items():
        seen, unique = set(), []
        for it in items:
            if it["link"] not in seen:
                seen.add(it["link"])
                unique.append(it)
        result[cat] = unique
        print(f"{cat}: {len(unique)} кандидатов")
    return result


# ---------- отбор через Gemini ----------

GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash-lite"]
GEMINI_ATTEMPTS = 4
GEMINI_PAUSE = 10  # секунд между попытками


def call_gemini(body):
    """До GEMINI_ATTEMPTS попыток. При 503 (перегрузка) переходим к следующей модели из списка."""
    model_idx, last_error = 0, None
    for attempt in range(1, GEMINI_ATTEMPTS + 1):
        model = GEMINI_MODELS[model_idx]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        try:
            resp = requests.post(url, params={"key": os.environ["GEMINI_API_KEY"]}, json=body, timeout=180)
            res = resp.json()
        except (requests.RequestException, ValueError) as e:
            last_error = f"{model}: сетевая ошибка {e}"
        else:
            if "candidates" in res:
                print(f"Gemini ({model}), попытка {attempt}")
                return res
            code = res.get("error", {}).get("code")
            last_error = f"{model}: {res}"
            if code == 503:
                model_idx = (model_idx + 1) % len(GEMINI_MODELS)
        print(f"  ! попытка {attempt}/{GEMINI_ATTEMPTS} не удалась: {last_error}", file=sys.stderr)
        if attempt < GEMINI_ATTEMPTS:
            time.sleep(GEMINI_PAUSE)
    raise RuntimeError(f"Ошибка API Gemini после {GEMINI_ATTEMPTS} попыток: {last_error}")


def ask_gemini(candidates):
    briefs = "\n".join(f'- «{cat}»: {c["brief"]}' for cat, c in CATEGORIES.items())
    prompt = f"""Ты главный редактор новостного сайта. Для каждой категории отбери до {PER_CATEGORY} самых важных новостей из её кандидатов.
Если о событии пишут несколько источников, объедини их в одну новость и выбери лучший первоисточник. Если в категории нет достойных новостей, верни для неё меньше или ни одной.

Категории:
{briefs}

Верни JSON-массив объектов:
{{"category": "точное название категории из списка",
  "source": "название источника из данных",
  "title": "заголовок на русском, до 110 символов",
  "summary": ["тезис 1: суть события", "тезис 2: цифры или почему это важно", "тезис 3, если нужен"],
  "url": "ссылка ровно из поля link исходных данных",
  "importance": число от 1 до 10, насколько событие важно в мировом масштабе}}

Кандидаты по категориям: {json.dumps(candidates, ensure_ascii=False)}"""

    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3}}
    res = call_gemini(body)
    text = res["candidates"][0]["content"]["parts"][0]["text"].strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text)


def validate(articles, candidates):
    """Оставляем только новости с настоящими ссылками и известными категориями."""
    links = {it["link"] for items in candidates.values() for it in items}
    good, count = [], {}
    for a in articles:
        cat = a.get("category")
        if cat not in CATEGORIES or a.get("url") not in links or not a.get("title"):
            continue
        if count.get(cat, 0) >= PER_CATEGORY:
            continue
        count[cat] = count.get(cat, 0) + 1
        a["summary"] = [str(s) for s in (a.get("summary") or [])][:3]
        a["importance"] = int(a.get("importance") or 5)
        good.append(a)
    return good


def demo_pick(candidates):
    return [{"category": cat, "source": it["source"], "title": it["title"],
             "summary": [it["desc"][:160]] if it["desc"] else [], "url": it["link"], "importance": 5}
            for cat, items in candidates.items() for it in items[:PER_CATEGORY]]


# ---------- история и «Главное за месяц» ----------

def load_history():
    if HISTORY_FILE.exists():
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    return {}


def save_history(history, today, articles):
    history[today.isoformat()] = articles
    keep = {(today - datetime.timedelta(days=i)).isoformat() for i in range(HISTORY_DAYS)}
    history = {d: v for d, v in history.items() if d in keep}
    HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=1), encoding="utf-8")
    return history


def month_top(history):
    seen, pool = set(), []
    for day in sorted(history, reverse=True):
        for a in history[day]:
            if a["url"] not in seen:
                seen.add(a["url"])
                pool.append(a)
    return sorted(pool, key=lambda a: a.get("importance", 5), reverse=True)[:MONTH_TOP]


# ---------- виджеты (открытые источники) ----------

def widgets():
    w = {"pm25": "—", "temp": "—", "usd": "—"}
    nsk = {"latitude": 55.03, "longitude": 82.92, "timezone": "Asia/Novosibirsk"}
    try:
        r = requests.get("https://api.open-meteo.com/v1/forecast",
                         params={**nsk, "current": "temperature_2m"}, timeout=10).json()
        w["temp"] = f'{round(r["current"]["temperature_2m"]):+d}'.replace("+", "+ ").replace("-", "- ")
    except Exception as e:
        print(f"  ! температура: {e}", file=sys.stderr)
    try:
        r = requests.get("https://air-quality-api.open-meteo.com/v1/air-quality",
                         params={**nsk, "current": "pm2_5"}, timeout=10).json()
        w["pm25"] = str(round(r["current"]["pm2_5"]))
    except Exception as e:
        print(f"  ! PM2.5: {e}", file=sys.stderr)
    try:
        xml = requests.get("https://www.cbr.ru/scripts/XML_daily.asp", headers=HEADERS, timeout=10)
        xml.encoding = "windows-1251"
        m = re.search(r"<CharCode>USD</CharCode><Nominal>(\d+)</Nominal><Name>[^<]*</Name><Value>([\d,]+)", xml.text)
        w["usd"] = f'{float(m.group(2).replace(",", ".")) / int(m.group(1)):.1f}'.replace(".", ",")
    except Exception as e:
        print(f"  ! курс: {e}", file=sys.stderr)
    return w


# ---------- вёрстка ----------

def esc(s):
    return html.escape(str(s), quote=True)


def card(a):
    points = "".join(f"<li>{esc(p)}</li>" for p in a.get("summary", []))
    return f"""
      <article class="card" data-category="{esc(a['category'])}">
        <span class="src">{esc(a['source'])}</span>
        <h3>{esc(a['title'])}</h3>
        <ul>{points}</ul>
        <a class="more" href="{esc(a['url'])}" target="_blank" rel="noopener">Читать полностью <span>⟶</span></a>
      </article>"""


def section(title, articles, extra="", cls="day"):
    if not articles:
        return ""
    cards = "".join(card(a) for a in articles)
    return f"""
  <section class="{cls}">
    <div class="section-head"><h2>{esc(title)}</h2>{extra}</div>
    <div class="row">{cards}</div>
  </section>"""


def render(today_articles, yesterday_articles, yesterday, month, w, updated):
    chips = "".join(
        f'<button class="chip{" active" if i == 0 else ""}" data-cat="{esc(c)}">{esc(c)}'
        f'{" <i>⚡</i>" if c == "Хайп" else ""}</button>'
        for i, c in enumerate(CATEGORIES))
    widgets_html = f"""<div class="widgets">
      <div class="widget"><b class="dot"></b><strong>{esc(w['pm25'])}</strong><sup>PM 2.5</sup></div>
      <div class="widget"><strong>{esc(w['temp'])}</strong><sup>°C<small>в Новосибирске</small></sup></div>
      <div class="widget"><strong>$ = {esc(w['usd'])}</strong><sup>RUB</sup></div>
    </div>"""
    y_title = f"Вчера, {yesterday.day} {MONTHS_RU[yesterday.month - 1]}"
    body = (section("Сегодня", today_articles, widgets_html)
            + section(y_title, yesterday_articles)
            + section("Главное за месяц", month, cls="month"))

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>S.News — главное за день</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: #fff; color: #000; font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
         -webkit-font-smoothing: antialiased; }}
  .wrap {{ max-width: 1840px; margin: 0 auto; padding: 64px 80px 96px; }}
  header {{ display: flex; align-items: center; justify-content: space-between; gap: 24px; flex-wrap: wrap; }}
  .left {{ display: flex; align-items: center; gap: 32px; flex-wrap: wrap; }}
  .updated {{ color: #c8c8c8; font-size: 18px; letter-spacing: -0.02em; }}
  .month-btn {{ background: #ffb300; color: #fff; border: 0; border-radius: 999px; padding: 14px 28px;
               font-family: inherit; font-size: 18px; font-weight: 600; line-height: 1; cursor: pointer;
               box-shadow: 0 4px 14px rgba(255, 179, 0, .35); }}
  .month-btn.on {{ background: #0b1a6b; box-shadow: none; }}
  .logo {{ display: flex; align-items: center; gap: 16px; font-size: 56px; font-weight: 800; letter-spacing: -0.05em; }}
  .logo svg {{ width: 24px; height: 24px; }}
  .chips {{ display: flex; gap: 12px; flex-wrap: wrap; margin: 40px 0 96px; }}
  .chip {{ background: #fff; border: 1.5px solid #e2e2e2; border-radius: 999px; padding: 14px 28px;
          font-family: inherit; font-size: 18px; font-weight: 600; line-height: 1; color: #000; cursor: pointer; }}
  .chip.active {{ border: 2px solid #0b1a6b; }}
  .chip i {{ color: #ffb300; font-style: normal; }}
  .section-head {{ display: flex; align-items: center; justify-content: space-between; gap: 24px; flex-wrap: wrap;
                  margin-bottom: 56px; }}
  h2 {{ font-size: 48px; font-weight: 800; letter-spacing: -0.04em; margin: 0; }}
  section {{ margin-bottom: 104px; }}
  .widgets {{ display: flex; gap: 16px; }}
  .widget {{ display: flex; align-items: flex-start; gap: 6px; border: 1.5px solid #ececec; border-radius: 999px;
            padding: 14px 24px; }}
  .widget strong {{ font-size: 24px; font-weight: 600; letter-spacing: -0.03em; }}
  .widget sup {{ font-size: 10px; font-weight: 600; line-height: 1.2; display: flex; flex-direction: column; }}
  .widget small {{ font-size: 6px; font-weight: 500; }}
  .dot {{ width: 10px; height: 10px; background: #ffb300; border-radius: 50%; align-self: center; }}
  .row {{ display: flex; gap: 16px; overflow-x: auto; scroll-snap-type: x mandatory; padding-bottom: 8px;
         margin-right: -80px; scrollbar-width: none; }}
  .row::-webkit-scrollbar {{ display: none; }}
  .card {{ flex: 0 0 500px; min-height: 660px; scroll-snap-align: start; border-radius: 40px; padding: 40px 40px 56px 64px;
          background: linear-gradient(180deg, #02030c 0%, #08135e 100%); color: #fff;
          display: flex; flex-direction: column; }}
  .card[hidden] {{ display: none; }}
  .src {{ align-self: flex-end; border: 1px solid rgba(255, 255, 255, .35); border-radius: 999px; padding: 8px 18px;
         font-size: 16px; font-weight: 600; }}
  .card h3 {{ font-size: 24px; line-height: 1.02; letter-spacing: -0.03em; font-weight: 700; margin: 56px 24px 0 0; }}
  .card ul {{ margin: 48px 40px 0 0; padding-left: 14px; font-size: 13px; line-height: 1.12; font-weight: 600; }}
  .card li {{ margin-bottom: 16px; }}
  .more {{ margin-top: auto; color: #fff; text-decoration: none; font-size: 17px; font-weight: 600;
          display: flex; gap: 24px; align-items: center; }}
  .more span {{ font-weight: 300; }}
  .empty {{ color: #999; font-size: 18px; }}
  body.month-mode section.day, body:not(.month-mode) section.month {{ display: none; }}
  @media (max-width: 720px) {{
    .wrap {{ padding: 32px 20px 64px; }}
    .logo {{ font-size: 40px; }}
    h2 {{ font-size: 34px; }}
    .row {{ margin-right: -20px; }}
    .card {{ flex-basis: 86vw; min-height: 560px; padding: 32px 28px 40px 36px; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="left">
      <span class="updated">Обновлено: {esc(updated)}</span>
      <button class="month-btn" type="button">Главное за месяц ⏪</button>
    </div>
    <div class="logo">
      <svg viewBox="0 0 24 24" fill="none" stroke="#0b1a6b" stroke-width="1.6"><rect x="2" y="2" width="20" height="20" rx="6"/><path d="M8 10h8M8 14h8M14 7l-4 10"/></svg>
      S.News
    </div>
  </header>
  <nav class="chips">{chips}</nav>
  {body or '<p class="empty">Новостей пока нет.</p>'}
</div>
<script>
  const chips = document.querySelectorAll('.chip');
  function applyFilter(cat) {{
    document.querySelectorAll('.card').forEach(c => c.hidden = cat && c.dataset.category !== cat);
    document.querySelectorAll('section').forEach(s => {{
      s.style.opacity = s.querySelector('.card:not([hidden])') ? '' : '.35';
    }});
  }}
  chips.forEach(chip => chip.addEventListener('click', () => {{
    const wasActive = chip.classList.contains('active');
    chips.forEach(c => c.classList.remove('active'));
    if (!wasActive) chip.classList.add('active');
    applyFilter(wasActive ? null : chip.dataset.cat);
  }}));
  const monthBtn = document.querySelector('.month-btn');
  monthBtn.addEventListener('click', () => {{
    const on = document.body.classList.toggle('month-mode');
    monthBtn.classList.toggle('on', on);
    monthBtn.textContent = on ? 'Вернуться к сегодня ⏩' : 'Главное за месяц ⏪';
  }});
  applyFilter(document.querySelector('.chip.active')?.dataset.cat);
</script>
</body>
</html>"""


def main():
    demo = "--demo" in sys.argv
    now = datetime.datetime.now(TZ)
    today, yesterday = now.date(), now.date() - datetime.timedelta(days=1)

    candidates = collect()
    articles = demo_pick(candidates) if demo else validate(ask_gemini(candidates), candidates)
    print(f"Отобрано: {len(articles)}")

    history = load_history()
    if not demo:
        history = save_history(history, today, articles)
    yesterday_articles = history.get(yesterday.isoformat(), [])
    month = month_top({**history, today.isoformat(): articles})

    page = render(articles, yesterday_articles, yesterday, month, widgets(), now.strftime("%d.%m.%Y %H:%M EET"))
    OUTPUT_FILE.write_text(page, encoding="utf-8")
    print(f"Готово: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
"""S.News: собирает новости из RSS и Telegram, отбирает их через Gemini и строит index.html.

Запуск:  GEMINI_API_KEY=... python news_portal.py
Тест без ключа:  python news_portal.py --demo   (без Gemini, берёт свежие записи как есть)
"""
import datetime
import html
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import feedparser
import requests

ROOT = Path(__file__).parent
HISTORY_FILE = ROOT / "history.json"
OUTPUT_FILE = ROOT / "index.html"

TZ = datetime.timezone(datetime.timedelta(hours=2))  # EET, как в макете
HEADERS = {"User-Agent": "Mozilla/5.0 (S.News aggregator)"}
MAX_AGE_HOURS = 36       # записи старше не берём
PER_FEED = 8             # сколько записей брать из одной ленты
PER_CATEGORY = 6         # сколько новостей категории оставить на день
MONTH_TOP = 9            # сколько новостей во вкладке «Главное за месяц»
HISTORY_DAYS = 31

# Категории: описание для Gemini, ленты и ключевые слова.
# keywords=None — лента целиком по теме, фильтр не нужен.
CATEGORIES = {
    "Искусственный интеллект": {
        "brief": "Ключевые новости ИИ за день, которые пугают, радуют или вызывают споры и не оставляют равнодушным.",
        "feeds": [
            ("The Decoder", "https://the-decoder.com/feed/", None),
            ("MIT Technology Review", "https://www.technologyreview.com/topic/artificial-intelligence/feed", None),
            ("404 Media", "https://www.404media.co/rss/", "ai"),
            ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index", "ai"),
            ("The Verge", "https://www.theverge.com/rss/index.xml", "ai"),
            ("OpenAI", "https://openai.com/news/rss.xml", None),
            ("Google AI", "https://blog.google/technology/ai/rss/", None),
            ("Хабр", "https://habr.com/ru/rss/hubs/artificial_intelligence/articles/", None),
        ],
    },
    "AI модели": {
        "brief": ("Новые ИИ-модели и инструменты, которые помогают эффективнее работать в медиа, видео, дизайне, "
                  "веб-дизайне и искусстве. В тезисах обязательно: что умеет и чем лучше конкурентов."),
        "feeds": [
            ("Hugging Face", "https://huggingface.co/blog/feed.xml", None),
            ("MarkTechPost", "https://www.marktechpost.com/feed/", None),
            ("Simon Willison", "https://simonwillison.net/atom/everything/", None),
            ("Creative Bloq", "https://www.creativebloq.com/feeds/all", "creative_ai"),
            ("No Film School", "https://nofilmschool.com/rss.xml", "creative_ai"),
            ("CineD", "https://www.cined.com/feed/", "creative_ai"),
            ("Creative Boom", "https://www.creativeboom.com/feed/", "creative_ai"),
        ],
    },
    "Гаджеты": {
        "brief": ("Только техника Apple, Samsung, Sony, RED, Canon, Nikon, Bose, Logitech, топовая игровая периферия, "
                  "главные новости о комплектующих ПК и мониторах, велосипеды GT и Cannondale. Остальное отбрасывай."),
        "feeds": [
            ("Photar", "https://photar.ru/feed/", "gadgets"),
            ("DPReview", "https://www.dpreview.com/feeds/news.xml", None),
            ("PetaPixel", "https://petapixel.com/feed/", "gadgets"),
            ("Digital Camera World", "https://www.digitalcameraworld.com/feeds/all", "gadgets"),
            ("Canon Rumors", "https://www.canonrumors.com/feed/", None),
            ("Nikon Rumors", "https://nikonrumors.com/feed/", None),
            ("Sony Alpha Rumors", "https://www.sonyalpharumors.com/feed/", None),
            ("Newsshooter", "https://www.newsshooter.com/feed/", "gadgets"),
            ("9to5Mac", "https://9to5mac.com/feed/", None),
            ("MacRumors", "https://www.macrumors.com/macrumors.xml", None),
            ("SamMobile", "https://www.sammobile.com/feed/", None),
            ("Samsung Newsroom", "https://news.samsung.com/global/feed", None),
            ("Tom's Hardware", "https://www.tomshardware.com/feeds/all", "gadgets"),
            ("Notebookcheck", "https://www.notebookcheck.net/News.152.100.html", "gadgets"),
            ("Display Ninja", "https://www.displayninja.com/feed/", None),
            ("What Hi-Fi", "https://www.whathifi.com/feeds/all", "gadgets"),
            ("3DNews", "https://3dnews.ru/news/rss/", "gadgets"),
            ("iXBT", "https://www.ixbt.com/export/news.rss", "gadgets"),
            ("Bikerumor", "https://bikerumor.com/feed/", "bikes"),
            ("Cyclingnews", "https://www.cyclingnews.com/feeds.xml", "bikes"),
            ("road.cc", "https://road.cc/rss", "bikes"),
        ],
    },
    "Новосибирск": {
        "brief": "Главные новости Новосибирска за день: то, что важно жителю города. Без рекламы и мелких происшествий.",
        "feeds": [
            ("НГС", "https://ngs.ru/rss-feeds/rss.xml", None),
            ("АиФ Новосибирск", "https://nsk.aif.ru/rss/all.php", None),
            ("Academ.info", "https://academ.info/news/rss/", None),
            ("АСТ-54", "tg:teleact54", None),
        ],
    },
    "Россия - Украина": {
        "brief": ("Только главные масштабные события конфликта России и Украины: переговоры, крупные удары, "
                  "решения лидеров, санкции. Без мелочей и локальных эпизодов."),
        "feeds": [
            ("Meduza", "https://meduza.io/rss/all", "ru_ua"),
            ("BBC Русская служба", "https://www.bbc.com/russian/index.xml", "ru_ua"),
            ("Коммерсантъ", "https://www.kommersant.ru/RSS/main.xml", "ru_ua"),
            ("ТАСС", "https://tass.ru/rss/v2.xml", "ru_ua"),
            ("РБК", "https://rssexport.rbc.ru/rbcnews/news/30/full.rss", "ru_ua"),
            ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml", "ru_ua"),
        ],
    },
    "Хайп": {
        "brief": ("Самое взрывное со всей планеты: глобальные события, вирусные темы, мемы, мировые хиты музыки, "
                  "кино и сериалов."),
        "feeds": [
            ("Billboard", "https://www.billboard.com/feed/", None),
            ("Pitchfork", "https://pitchfork.com/feed/feed-news/rss", None),
            ("Rolling Stone", "https://www.rollingstone.com/feed/", None),
            ("Variety", "https://variety.com/feed/", None),
            ("Deadline", "https://deadline.com/feed/", None),
            ("IndieWire", "https://www.indiewire.com/feed/", None),
            ("Daily Dot", "https://www.dailydot.com/feed/", None),
            ("Mashable", "https://mashable.com/feeds/rss/all", None),
            ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml", None),
        ],
    },
}

KEYWORDS = {
    "ai": r"\bai\b|artificial intelligence|openai|anthropic|claude|gemini|deepmind|chatgpt|\bllm|нейросет|\bии\b",
    "creative_ai": r"\bai\b|generative|midjourney|runway|kling|veo|sora|flux|firefly|figma|elevenlabs|suno|"
                   r"stable diffusion|нейросет",
    "gadgets": r"apple|iphone|ipad|\bmac|samsung|galaxy|sony|\bred\b|komodo|v-raptor|canon|nikon|bose|logitech|"
               r"razer|steelseries|corsair|nvidia|geforce|\brtx|radeon|\bamd\b|ryzen|intel|\bcpu|\bgpu|monitor|"
               r"oled|монитор|видеокарт|процессор",
    "bikes": r"cannondale|\bgt\b|gt bicycles",
    "ru_ua": r"украин|киев|зеленск|всу|сво\b|перемири|переговор|ukrain|kyiv|zelensk|kremlin|putin|путин",
}

MONTHS_RU = ["янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]


# ---------- сбор ----------

def clean(text, limit=300):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()[:limit]


def fetch_rss(source, url, kw):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"  ! {source}: {e}", file=sys.stderr)
        return []
    feed = feedparser.parse(resp.content)
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=MAX_AGE_HOURS)
    pattern = re.compile(KEYWORDS[kw], re.I) if kw else None
    items = []
    for e in feed.entries:
        stamp = e.get("published_parsed") or e.get("updated_parsed")
        if stamp and datetime.datetime(*stamp[:6], tzinfo=datetime.timezone.utc) < cutoff:
            continue
        title, desc = clean(e.get("title"), 200), clean(e.get("summary"))
        if pattern and not pattern.search(f"{title} {desc}"):
            continue
        if title and e.get("link"):
            items.append({"source": source, "title": title, "link": e.link, "desc": desc})
        if len(items) >= PER_FEED:
            break
    return items


def fetch_telegram(source, channel):
    """Публичная страница t.me/s/<канал> отдаёт последние посты без входа."""
    try:
        page = requests.get(f"https://t.me/s/{channel}", headers=HEADERS, timeout=15).text
    except requests.RequestException as e:
        print(f"  ! {source}: {e}", file=sys.stderr)
        return []
    items = []
    for block in page.split('class="tgme_widget_message_wrap')[1:]:
        post = re.search(r'data-post="([^"]+)"', block)
        text = re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>', block, re.S)
        if not (post and text):
            continue
        body = clean(text.group(1), 400)
        if len(body) < 40:
            continue
        items.append({"source": source, "title": body[:120], "link": f"https://t.me/{post.group(1)}", "desc": body})
    return items[-PER_FEED:]


def collect():
    jobs = [(cat, src, url, kw) for cat, c in CATEGORIES.items() for src, url, kw in c["feeds"]]

    def run(job):
        cat, src, url, kw = job
        items = fetch_telegram(src, url[3:]) if url.startswith("tg:") else fetch_rss(src, url, kw)
        return cat, items

    result = {cat: [] for cat in CATEGORIES}
    with ThreadPoolExecutor(max_workers=12) as pool:
        for cat, items in pool.map(run, jobs):
            result[cat].extend(items)
    for cat, items in result.items():
        seen, unique = set(), []
        for it in items:
            if it["link"] not in seen:
                seen.add(it["link"])
                unique.append(it)
        result[cat] = unique
        print(f"{cat}: {len(unique)} кандидатов")
    return result


# ---------- отбор через Gemini ----------

def ask_gemini(candidates):
    briefs = "\n".join(f'- «{cat}»: {c["brief"]}' for cat, c in CATEGORIES.items())
    prompt = f"""Ты главный редактор новостного сайта. Для каждой категории отбери до {PER_CATEGORY} самых важных новостей из её кандидатов.
Если о событии пишут несколько источников, объедини их в одну новость и выбери лучший первоисточник. Если в категории нет достойных новостей, верни для неё меньше или ни одной.

Категории:
{briefs}

Верни JSON-массив объектов:
{{"category": "точное название категории из списка",
  "source": "название источника из данных",
  "title": "заголовок на русском, до 110 символов",
  "summary": ["тезис 1: суть события", "тезис 2: цифры или почему это важно", "тезис 3, если нужен"],
  "url": "ссылка ровно из поля link исходных данных",
  "importance": число от 1 до 10, насколько событие важно в мировом масштабе}}

Кандидаты по категориям: {json.dumps(candidates, ensure_ascii=False)}"""

    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3}}
    res = requests.post(url, params={"key": os.environ["GEMINI_API_KEY"]}, json=body, timeout=180).json()
    if "candidates" not in res:
        raise RuntimeError(f"Ошибка API Gemini: {res}")
    text = res["candidates"][0]["content"]["parts"][0]["text"].strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text)


def validate(articles, candidates):
    """Оставляем только новости с настоящими ссылками и известными категориями."""
    links = {it["link"] for items in candidates.values() for it in items}
    good, count = [], {}
    for a in articles:
        cat = a.get("category")
        if cat not in CATEGORIES or a.get("url") not in links or not a.get("title"):
            continue
        if count.get(cat, 0) >= PER_CATEGORY:
            continue
        count[cat] = count.get(cat, 0) + 1
        a["summary"] = [str(s) for s in (a.get("summary") or [])][:3]
        a["importance"] = int(a.get("importance") or 5)
        good.append(a)
    return good


def demo_pick(candidates):
    return [{"category": cat, "source": it["source"], "title": it["title"],
             "summary": [it["desc"][:160]] if it["desc"] else [], "url": it["link"], "importance": 5}
            for cat, items in candidates.items() for it in items[:PER_CATEGORY]]


# ---------- история и «Главное за месяц» ----------

def load_history():
    if HISTORY_FILE.exists():
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    return {}


def save_history(history, today, articles):
    history[today.isoformat()] = articles
    keep = {(today - datetime.timedelta(days=i)).isoformat() for i in range(HISTORY_DAYS)}
    history = {d: v for d, v in history.items() if d in keep}
    HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=1), encoding="utf-8")
    return history


def month_top(history):
    seen, pool = set(), []
    for day in sorted(history, reverse=True):
        for a in history[day]:
            if a["url"] not in seen:
                seen.add(a["url"])
                pool.append(a)
    return sorted(pool, key=lambda a: a.get("importance", 5), reverse=True)[:MONTH_TOP]


# ---------- виджеты (открытые источники) ----------

def widgets():
    w = {"pm25": "—", "temp": "—", "usd": "—"}
    nsk = {"latitude": 55.03, "longitude": 82.92, "timezone": "Asia/Novosibirsk"}
    try:
        r = requests.get("https://api.open-meteo.com/v1/forecast",
                         params={**nsk, "current": "temperature_2m"}, timeout=10).json()
        w["temp"] = f'{round(r["current"]["temperature_2m"]):+d}'.replace("+", "+ ").replace("-", "- ")
    except Exception as e:
        print(f"  ! температура: {e}", file=sys.stderr)
    try:
        r = requests.get("https://air-quality-api.open-meteo.com/v1/air-quality",
                         params={**nsk, "current": "pm2_5"}, timeout=10).json()
        w["pm25"] = str(round(r["current"]["pm2_5"]))
    except Exception as e:
        print(f"  ! PM2.5: {e}", file=sys.stderr)
    try:
        xml = requests.get("https://www.cbr.ru/scripts/XML_daily.asp", headers=HEADERS, timeout=10)
        xml.encoding = "windows-1251"
        m = re.search(r"<CharCode>USD</CharCode><Nominal>(\d+)</Nominal><Name>[^<]*</Name><Value>([\d,]+)", xml.text)
        w["usd"] = f'{float(m.group(2).replace(",", ".")) / int(m.group(1)):.1f}'.replace(".", ",")
    except Exception as e:
        print(f"  ! курс: {e}", file=sys.stderr)
    return w


# ---------- вёрстка ----------

def esc(s):
    return html.escape(str(s), quote=True)


def card(a):
    points = "".join(f"<li>{esc(p)}</li>" for p in a.get("summary", []))
    return f"""
      <article class="card" data-category="{esc(a['category'])}">
        <span class="src">{esc(a['source'])}</span>
        <h3>{esc(a['title'])}</h3>
        <ul>{points}</ul>
        <a class="more" href="{esc(a['url'])}" target="_blank" rel="noopener">Читать полностью <span>⟶</span></a>
      </article>"""


def section(title, articles, extra="", cls="day"):
    if not articles:
        return ""
    cards = "".join(card(a) for a in articles)
    return f"""
  <section class="{cls}">
    <div class="section-head"><h2>{esc(title)}</h2>{extra}</div>
    <div class="row">{cards}</div>
  </section>"""


def render(today_articles, yesterday_articles, yesterday, month, w, updated):
    chips = "".join(
        f'<button class="chip{" active" if i == 0 else ""}" data-cat="{esc(c)}">{esc(c)}'
        f'{" <i>⚡</i>" if c == "Хайп" else ""}</button>'
        for i, c in enumerate(CATEGORIES))
    widgets_html = f"""<div class="widgets">
      <div class="widget"><b class="dot"></b><strong>{esc(w['pm25'])}</strong><sup>PM 2.5</sup></div>
      <div class="widget"><strong>{esc(w['temp'])}</strong><sup>°C<small>в Новосибирске</small></sup></div>
      <div class="widget"><strong>$ = {esc(w['usd'])}</strong><sup>RUB</sup></div>
    </div>"""
    y_title = f"Вчера, {yesterday.day} {MONTHS_RU[yesterday.month - 1]}"
    body = (section("Сегодня", today_articles, widgets_html)
            + section(y_title, yesterday_articles)
            + section("Главное за месяц", month, cls="month"))

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>S.News — главное за день</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: #fff; color: #000; font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
         -webkit-font-smoothing: antialiased; }}
  .wrap {{ max-width: 1840px; margin: 0 auto; padding: 64px 80px 96px; }}
  header {{ display: flex; align-items: center; justify-content: space-between; gap: 24px; flex-wrap: wrap; }}
  .left {{ display: flex; align-items: center; gap: 32px; flex-wrap: wrap; }}
  .updated {{ color: #c8c8c8; font-size: 18px; letter-spacing: -0.02em; }}
  .month-btn {{ background: #ffb300; color: #fff; border: 0; border-radius: 999px; padding: 14px 28px;
               font-family: inherit; font-size: 18px; font-weight: 600; line-height: 1; cursor: pointer;
               box-shadow: 0 4px 14px rgba(255, 179, 0, .35); }}
  .month-btn.on {{ background: #0b1a6b; box-shadow: none; }}
  .logo {{ display: flex; align-items: center; gap: 16px; font-size: 56px; font-weight: 800; letter-spacing: -0.05em; }}
  .logo svg {{ width: 24px; height: 24px; }}
  .chips {{ display: flex; gap: 12px; flex-wrap: wrap; margin: 40px 0 96px; }}
  .chip {{ background: #fff; border: 1.5px solid #e2e2e2; border-radius: 999px; padding: 14px 28px;
          font-family: inherit; font-size: 18px; font-weight: 600; line-height: 1; color: #000; cursor: pointer; }}
  .chip.active {{ border: 2px solid #0b1a6b; }}
  .chip i {{ color: #ffb300; font-style: normal; }}
  .section-head {{ display: flex; align-items: center; justify-content: space-between; gap: 24px; flex-wrap: wrap;
                  margin-bottom: 56px; }}
  h2 {{ font-size: 48px; font-weight: 800; letter-spacing: -0.04em; margin: 0; }}
  section {{ margin-bottom: 104px; }}
  .widgets {{ display: flex; gap: 16px; }}
  .widget {{ display: flex; align-items: flex-start; gap: 6px; border: 1.5px solid #ececec; border-radius: 999px;
            padding: 14px 24px; }}
  .widget strong {{ font-size: 24px; font-weight: 600; letter-spacing: -0.03em; }}
  .widget sup {{ font-size: 10px; font-weight: 600; line-height: 1.2; display: flex; flex-direction: column; }}
  .widget small {{ font-size: 6px; font-weight: 500; }}
  .dot {{ width: 10px; height: 10px; background: #ffb300; border-radius: 50%; align-self: center; }}
  .row {{ display: flex; gap: 16px; overflow-x: auto; scroll-snap-type: x mandatory; padding-bottom: 8px;
         margin-right: -80px; scrollbar-width: none; }}
  .row::-webkit-scrollbar {{ display: none; }}
  .card {{ flex: 0 0 500px; min-height: 660px; scroll-snap-align: start; border-radius: 40px; padding: 40px 40px 56px 64px;
          background: linear-gradient(180deg, #02030c 0%, #08135e 100%); color: #fff;
          display: flex; flex-direction: column; }}
  .card[hidden] {{ display: none; }}
  .src {{ align-self: flex-end; border: 1px solid rgba(255, 255, 255, .35); border-radius: 999px; padding: 8px 18px;
         font-size: 16px; font-weight: 600; }}
  .card h3 {{ font-size: 24px; line-height: 1.02; letter-spacing: -0.03em; font-weight: 700; margin: 56px 24px 0 0; }}
  .card ul {{ margin: 48px 40px 0 0; padding-left: 14px; font-size: 13px; line-height: 1.12; font-weight: 600; }}
  .card li {{ margin-bottom: 16px; }}
  .more {{ margin-top: auto; color: #fff; text-decoration: none; font-size: 17px; font-weight: 600;
          display: flex; gap: 24px; align-items: center; }}
  .more span {{ font-weight: 300; }}
  .empty {{ color: #999; font-size: 18px; }}
  body.month-mode section.day, body:not(.month-mode) section.month {{ display: none; }}
  @media (max-width: 720px) {{
    .wrap {{ padding: 32px 20px 64px; }}
    .logo {{ font-size: 40px; }}
    h2 {{ font-size: 34px; }}
    .row {{ margin-right: -20px; }}
    .card {{ flex-basis: 86vw; min-height: 560px; padding: 32px 28px 40px 36px; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="left">
      <span class="updated">Обновлено: {esc(updated)}</span>
      <button class="month-btn" type="button">Главное за месяц ⏪</button>
    </div>
    <div class="logo">
      <svg viewBox="0 0 24 24" fill="none" stroke="#0b1a6b" stroke-width="1.6"><rect x="2" y="2" width="20" height="20" rx="6"/><path d="M8 10h8M8 14h8M14 7l-4 10"/></svg>
      S.News
    </div>
  </header>
  <nav class="chips">{chips}</nav>
  {body or '<p class="empty">Новостей пока нет.</p>'}
</div>
<script>
  const chips = document.querySelectorAll('.chip');
  function applyFilter(cat) {{
    document.querySelectorAll('.card').forEach(c => c.hidden = cat && c.dataset.category !== cat);
    document.querySelectorAll('section').forEach(s => {{
      s.style.opacity = s.querySelector('.card:not([hidden])') ? '' : '.35';
    }});
  }}
  chips.forEach(chip => chip.addEventListener('click', () => {{
    const wasActive = chip.classList.contains('active');
    chips.forEach(c => c.classList.remove('active'));
    if (!wasActive) chip.classList.add('active');
    applyFilter(wasActive ? null : chip.dataset.cat);
  }}));
  const monthBtn = document.querySelector('.month-btn');
  monthBtn.addEventListener('click', () => {{
    const on = document.body.classList.toggle('month-mode');
    monthBtn.classList.toggle('on', on);
    monthBtn.textContent = on ? 'Вернуться к сегодня ⏩' : 'Главное за месяц ⏪';
  }});
  applyFilter(document.querySelector('.chip.active')?.dataset.cat);
</script>
</body>
</html>"""


def main():
    demo = "--demo" in sys.argv
    now = datetime.datetime.now(TZ)
    today, yesterday = now.date(), now.date() - datetime.timedelta(days=1)

    candidates = collect()
    articles = demo_pick(candidates) if demo else validate(ask_gemini(candidates), candidates)
    print(f"Отобрано: {len(articles)}")

    history = load_history()
    if not demo:
        history = save_history(history, today, articles)
    yesterday_articles = history.get(yesterday.isoformat(), [])
    month = month_top({**history, today.isoformat(): articles})

    page = render(articles, yesterday_articles, yesterday, month, widgets(), now.strftime("%d.%m.%Y %H:%M EET"))
    OUTPUT_FILE.write_text(page, encoding="utf-8")
    print(f"Готово: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
