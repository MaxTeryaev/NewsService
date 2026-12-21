import os, json, datetime, html, feedparser, requests

RSS_FEEDS = {
    "BBC World": "".join(["http://feeds.", "bbci.co.uk", "/news/world/rss.xml"]),
    "TechCrunch": "".join(["https://", "techcrunch.com", "/feed/"]),
    "CNBC Economy": "".join(["https://search.", "cnbc.com", "/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20910258"])
}

raw_items = []
for source, url in RSS_FEEDS.items():
    feed = feedparser.parse(url)
    for entry in feed.entries[:6]:
        raw_items.append({
            "source": source,
            "title": entry.title,
            "link": entry.link,
            "desc": entry.get("summary", "")[:300]
        })

prompt = f"""
Проанализируй список свежих новостей. Отбери до 9 самых важных мировых событий по темам: ИИ, Технологии, Экономика, Мировая политика.
Верни ответ СТРОГО в формате чистого JSON (без markdown-обертки) в виде массива объектов:
[
  {{
    "category": "ИИ / Технологии / Экономика / Мир",
    "source": "Название источника",
    "title": "Заголовок на русском языке",
    "summary": ["Тезис 1 (суть события)", "Тезис 2 (цифры или почему это важно)"],
    "url": "ссылка из исходных данных"
  }}
]
Данные: {json.dumps(raw_items, ensure_ascii=False)}
"""

api_key = os.environ["GEMINI_API_KEY"]
api_host = "".join(["https://generativelanguage.", "googleapis.com"])
api_path = "/v1beta/models/gemini-3.5-flash-lite:generateContent?key="
res = requests.post(api_host + api_path + api_key, json={"contents": [{"parts": [{"text": prompt}]}]}).json()

if "candidates" not in res:
    raise RuntimeError(f"Ошибка API Gemini: {res}")

text = res["candidates"][0]["content"]["parts"][0]["text"].strip()
if text.startswith("```"):
    text = text.split("\n", 1)[1].rsplit("```", 1)[0]

articles = json.loads(text)
updated_at = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))).strftime("%d.%m.%Y %H:%M EET")

cards_html = ""
for item in articles:
    points = "".join(f"<li>{html.escape(p)}</li>" for p in item["summary"])
    cards_html += f"""
    <article class="card" data-category="{html.escape(item['category'])}">
      <div>
        <div class="meta"><span>#{html.escape(item['category'])}</span><span>{html.escape(item['source'])}</span></div>
        <h2>{html.escape(item['title'])}</h2>
        <ul>{points}</ul>
      </div>
      <a href="{html.escape(item['url'])}" target="_blank" rel="noopener">Читать первоисточник →</a>
    </article>"""

categories = ["Все"] + list(dict.fromkeys(a["category"] for a in articles))
buttons_html = "".join(
    f'<button class="{"active" if i == 0 else ""}" data-cat="{html.escape(c)}">{html.escape(c)}</button>'
    for i, c in enumerate(categories)
)

page_html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Мониторинг главных новостей</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background: #0f172a; color: #f8fafc; max-width: 1100px; margin: 0 auto; padding: 2rem 1rem; }}
    header {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; border-bottom: 1px solid #1e293b; padding-bottom: 1rem; margin-bottom: 1.5rem; gap: 1rem; }}
    .badge {{ background: #1e293b; color: #38bdf8; padding: 0.35rem 0.8rem; border-radius: 999px; font-size: 0.85rem; }}
    .filters {{ display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 2rem; }}
    button {{ background: #1e293b; color: #cbd5e1; border: 1px solid #334155; padding: 0.45rem 1rem; border-radius: 8px; cursor: pointer; font-size: 0.9rem; }}
    button.active {{ background: #0284c7; color: white; border-color: #0284c7; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 1.5rem; }}
    .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 1.25rem; display: flex; flex-direction: column; justify-content: space-between; }}
    .meta {{ display: flex; justify-content: space-between; font-size: 0.8rem; color: #94a3b8; margin-bottom: 0.75rem; }}
    h2 {{ font-size: 1.15rem; margin: 0 0 0.75rem 0; line-height: 1.4; }}
    ul {{ padding-left: 1.2rem; color: #cbd5e1; font-size: 0.95rem; line-height: 1.5; margin-bottom: 1rem; }}
    li {{ margin-bottom: 0.4rem; }}
    a {{ color: #38bdf8; text-decoration: none; font-size: 0.9rem; font-weight: 500; }}
  </style>
</head>
<body>
  <header>
    <h1>⚡ Главные новости мира</h1>
    <span class="badge">Обновлено: {updated_at}</span>
  </header>
  <div class="filters">{buttons_html}</div>
  <div class="grid">{cards_html}</div>
  <script>
    document.querySelectorAll('.filters button').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('.filters button').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        const cat = btn.dataset.cat;
        document.querySelectorAll('.card').forEach(card => {{
          card.style.display = (cat === 'Все' || card.dataset.category === cat) ? 'flex' : 'none';
        }});
      }});
    }});
  </script>
</body>
</html>"""

with open("index.html", "w", encoding="utf-8") as f:
    f.write(page_html)
