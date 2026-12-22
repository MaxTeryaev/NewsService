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
import urllib.parse
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import feedparser
import requests

ROOT = Path(__file__).parent
HISTORY_FILE = ROOT / "history.json"
BACKFILL_FILE = ROOT / "month_backfill.json"   # разовое наполнение ленты месяца
OUTPUT_FILE = ROOT / "index.html"

TZ = datetime.timezone(datetime.timedelta(hours=7))  # Новосибирск (UTC+7)
HEADERS = {"User-Agent": "Mozilla/5.0 (S.News aggregator)"}
MAX_AGE_HOURS = 36       # записи старше не берём
PER_FEED = 8             # сколько записей брать из одной ленты
PER_CATEGORY = 6         # сколько новостей категории оставить на день
MONTH_TOP = 30           # сколько новостей в ленте «Главное за <месяц>»
MONTH_PER_CATEGORY = 6   # не больше стольких новостей одной категории в ленте месяца
DAYS_SHOWN = 3           # дневные ленты: сегодня, вчера, позавчера
FUN = "Fun-facts"        # вкладка с лёгкими новостями, открывается кнопкой справа сверху
FUN_SHOWN = 40           # сколько карточек показывать во вкладке Fun-facts
MERGE_CAP = 12           # сколько новостей категории может накопиться на «Сегодня» за день
HISTORY_DAYS = 31

# Категории: описание для Gemini, ленты и ключевые слова.
# keywords=None — лента целиком по теме, фильтр не нужен.
FAVORITE_ARTISTS = [
    "ATL", "Моргенштерн", "Макан", "Years & Years", "ATNA", "Danger", "Scann-Tec", "Ape Drums", "Bob Moses",
    "Unlike Pluto", "Gorgon City", "Stalgia", "BDY", "Rawwtekk", "MARINA", "Agnes", "Moonbootica",
    "Tim Schaufert", "Seeb", "NEEV", "Swedish House Mafia", "ISHOME", "Андрей Кокошка", "Satyr", "Flume", "Sgarz",
    "Mr. FijiWiji", "Keeno", "Menual", "Yan Shaim", "Plaitum",
]

CATEGORIES = {
    "Искусственный интеллект": {
        "brief": ("Только масштабные события ИИ мирового значения: выход флагманских моделей ведущих компаний, "
                  "прорывы в науке, крупнейшие сделки и инвестиции, законы и решения, которые меняют отрасль. Не "
                  "брать мелкие обновления, функции отдельных приложений, частные мнения и обзоры."),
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
        "brief": ("Только громкие новинки, которые уже можно купить: новый телефон, камера, объектив, ноутбук, "
                  "наушники, монитор, велосипед брендов Apple, Samsung, Sony, RED, Canon, Nikon, Bose, Logitech, "
                  "GT, Cannondale, а также топовая игровая периферия. Плюс серьёзные инфоповоды об этих брендах "
                  "уровня мировой новости. Не брать анонсы и слухи, обновления прошивок и софта, новости о памяти "
                  "и комплектующих, мелкие новости Nvidia, коллаборации и спецсерии, фото дня, конкурсы, скидки и "
                  "подборки."),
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
        "brief": ("Только значимые события города для взыскательного читателя: большие стройки и знаковые объекты, "
                  "серьёзные происшествия, приезд важнейших людей, очень крупные и редкие события (концерты звёзд "
                  "уровня Макана, большие фестивали), открытие и закрытие заметных ресторанов, красивые и "
                  "эстетичные городские проекты, знаковые решения для города. Не брать бытовые советы, коммуналку, "
                  "погоду, статистику застолий, рядовые спортивные матчи, мелкие происшествия, рекламу и новости "
                  "для обывателя."),
        "feeds": [
            ("НГС", "https://ngs.ru/rss-feeds/rss.xml", None),
            ("АиФ Новосибирск", "https://nsk.aif.ru/rss/all.php", None),
            ("Academ.info", "https://academ.info/news/rss/", None),
            ("АСТ-54", "tg:teleact54", None),
        ],
    },
    "Кино": {
        "hours": 72,
        "brief": ("Только выход крупных мировых фильмов и сериалов, которые можно посмотреть уже сегодня: вышли в "
                  "кинотеатрах или на стриминге, вышел новый сезон. Без исключений. Не брать анонсы и даты будущих "
                  "премьер, трейлеры, кастинг, новости о режиссёрах, актёрах, студиях, скандалах и сборах, "
                  "ретроспективы и старые фильмы. Если таких новостей нет, не возвращай ничего."),
        "feeds": [
            ("Deadline", "https://deadline.com/feed/", "premiere"),
            ("IndieWire", "https://www.indiewire.com/feed/", "premiere"),
            ("Variety", "https://variety.com/feed/", "premiere"),
            ("The Hollywood Reporter", "https://www.hollywoodreporter.com/feed/", "premiere"),
            ("Slashfilm", "https://www.slashfilm.com/feed/", "premiere"),
            ("Премьеры фильмов", "https://news.google.com/rss/search?q=" + urllib.parse.quote('"состоялась премьера" фильма') + "+when:2d&hl=ru&gl=RU&ceid=RU:ru", None),
            ("Премьеры сериалов", "https://news.google.com/rss/search?q=" + urllib.parse.quote('"состоялась премьера" сериала') + "+when:2d&hl=ru&gl=RU&ceid=RU:ru", None),
            ("Movies in theaters", "https://news.google.com/rss/search?q=" + urllib.parse.quote('"hits theaters"') + "+when:2d&hl=en-US&gl=US&ceid=US:en", None),
            ("Series premieres", "https://news.google.com/rss/search?q=" + urllib.parse.quote('"premieres on" series') + "+when:2d&hl=en-US&gl=US&ceid=US:en", None),
        ],
    },
    "Музыка": {
        "hours": 168,
        "brief": ("Три типа новостей. 1) Новый трек мировой звезды, который уже стал хитом: взорвал чарты, стриминги "
                  "или соцсети. 2) Трек исполнителя без мировой известности, который разлетелся на весь мир. 3) Новый "
                  "трек, альбом или EP любимых исполнителей: " + ", ".join(FAVORITE_ARTISTS) + ". Релиз уже должен "
                  "быть доступен для прослушивания. Не брать анонсы, туры, концерты, интервью, личную жизнь, болезни, "
                  "свадьбы, рождественские чарты и подборки."),
        "feeds": [
            ("Stereogum", "https://www.stereogum.com/feed/", "music_release"),
            ("Pitchfork", "https://pitchfork.com/feed/feed-news/rss", "music_release"),
            ("Consequence", "https://consequence.net/feed/", "music_release"),
            ("Billboard", "https://www.billboard.com/feed/", "music_release"),
            ("NME", "https://www.nme.com/news/music/feed", "music_release"),
            ("New albums", "https://news.google.com/rss/search?q=" + urllib.parse.quote('"new album" "out now"') + "+when:2d&hl=en-US&gl=US&ceid=US:en", None),
            ("New singles", "https://news.google.com/rss/search?q=" + urllib.parse.quote('"new single" "out now"') + "+when:2d&hl=en-US&gl=US&ceid=US:en", None),
            ("Мировые хиты", "https://news.google.com/rss/search?q=" + urllib.parse.quote('"Billboard Hot 100" OR "viral song" OR "tops the charts" OR "Spotify Global"') + "+when:3d&hl=en-US&gl=US&ceid=US:en", None),
            ("Любимые: RU", "https://news.google.com/rss/search?q=" + urllib.parse.quote('(Моргенштерн OR Макан OR "Андрей Кокошка" OR ATL) (трек OR сингл OR альбом OR клип)') + "+when:7d&hl=ru&gl=RU&ceid=RU:ru", None),
            ("Любимые: EN 1", "https://news.google.com/rss/search?q=" + urllib.parse.quote('("Years & Years" OR "Bob Moses" OR "Unlike Pluto" OR "Gorgon City" OR Moonbootica OR "Swedish House Mafia" OR Flume OR Seeb) (single OR track OR album OR EP)') + "+when:7d&hl=en-US&gl=US&ceid=US:en", None),
            ("Любимые: EN 2", "https://news.google.com/rss/search?q=" + urllib.parse.quote('("Tim Schaufert" OR "Ape Drums" OR "Scann-Tec" OR "Mr. FijiWiji" OR "Yan Shaim" OR Stalgia OR Rawwtekk OR ISHOME OR Sgarz OR Plaitum OR Keeno OR Menual) (single OR track OR album OR EP)') + "+when:7d&hl=en-US&gl=US&ceid=US:en", None),
            ("Любимые: EN 3", "https://news.google.com/rss/search?q=" + urllib.parse.quote('(MARINA OR Agnes OR Danger OR Satyr OR NEEV OR BDY OR ATNA) ("new single" OR "new track" OR "new album" OR "new EP")') + "+when:7d&hl=en-US&gl=US&ceid=US:en", None),
        ],
    },
    "Ютуб": {
        "hours": 168,
        "brief": ("Главные новости о блогерах: их новые видео и треки, а также события из жизни — проекты, скандалы, "
                  "суды, переезды, семья, бизнес, болезни. Не брать рекламу, сплетни без подтверждения и мелочи."),
        "feeds": [
            ("Exile", "https://news.google.com/rss/search?q=Exile%20%D0%B1%D0%BB%D0%BE%D0%B3%D0%B5%D1%80+when:7d&hl=ru&gl=RU&ceid=RU:ru", "exile|экзайл"),
            ("Парадеевич", "https://news.google.com/rss/search?q=%D0%9F%D0%B0%D1%80%D0%B0%D0%B4%D0%B5%D0%B5%D0%B2%D0%B8%D1%87+when:7d&hl=ru&gl=RU&ceid=RU:ru", "парадеевич"),
            ("Лёша Кореш", "https://news.google.com/rss/search?q=%D0%9B%D1%91%D1%88%D0%B0%20%D0%9A%D0%BE%D1%80%D0%B5%D1%88+when:7d&hl=ru&gl=RU&ceid=RU:ru", "кореш"),
            ("Wylsacom", "https://news.google.com/rss/search?q=Wylsacom+when:7d&hl=ru&gl=RU&ceid=RU:ru", "wylsa|вилсаком|вильсаком"),
            ("Амиран Сардаров", "https://news.google.com/rss/search?q=%D0%90%D0%BC%D0%B8%D1%80%D0%B0%D0%BD%20%D0%A1%D0%B0%D1%80%D0%B4%D0%B0%D1%80%D0%BE%D0%B2+when:7d&hl=ru&gl=RU&ceid=RU:ru", "сардаров"),
            ("Ксения Собчак", "https://news.google.com/rss/search?q=%D0%9A%D1%81%D0%B5%D0%BD%D0%B8%D1%8F%20%D0%A1%D0%BE%D0%B1%D1%87%D0%B0%D0%BA+when:7d&hl=ru&gl=RU&ceid=RU:ru", "собчак"),
            ("Александр Купный", "https://news.google.com/rss/search?q=%D0%9A%D1%83%D0%BF%D0%BD%D1%8B%D0%B9+when:7d&hl=ru&gl=RU&ceid=RU:ru", "купн"),
            ("Itpedia", "https://news.google.com/rss/search?q=Itpedia+when:7d&hl=ru&gl=RU&ceid=RU:ru", "itpedia|итпедия"),
            ("FaZe Clan", "https://news.google.com/rss/search?q=FaZe%20Clan+when:7d&hl=ru&gl=RU&ceid=RU:ru", "faze"),
            ("Дмитрий Симонов", "https://news.google.com/rss/search?q=%D0%94%D0%BC%D0%B8%D1%82%D1%80%D0%B8%D0%B9%20%D0%A1%D0%B8%D0%BC%D0%BE%D0%BD%D0%BE%D0%B2+when:7d&hl=ru&gl=RU&ceid=RU:ru", "симонов"),
            ("Юрий Хованский", "https://news.google.com/rss/search?q=%D0%AE%D1%80%D0%B8%D0%B9%20%D0%A5%D0%BE%D0%B2%D0%B0%D0%BD%D1%81%D0%BA%D0%B8%D0%B9+when:7d&hl=ru&gl=RU&ceid=RU:ru", "хованск"),
            ("Бустер", "https://news.google.com/rss/search?q=%D0%91%D1%83%D1%81%D1%82%D0%B5%D1%80%20%D0%B1%D0%BB%D0%BE%D0%B3%D0%B5%D1%80+when:7d&hl=ru&gl=RU&ceid=RU:ru", "бустер"),
            ("Андрей Кокошка", "https://news.google.com/rss/search?q=%D0%90%D0%BD%D0%B4%D1%80%D0%B5%D0%B9%20%D0%9A%D0%BE%D0%BA%D0%BE%D1%88%D0%BA%D0%B0+when:7d&hl=ru&gl=RU&ceid=RU:ru", "кокошк"),
            ("Вдудь", "https://news.google.com/rss/search?q=%D0%92%D0%B4%D1%83%D0%B4%D1%8C+when:7d&hl=ru&gl=RU&ceid=RU:ru", "вдуд"),
            ("Моргенштерн", "https://news.google.com/rss/search?q=%D0%9C%D0%BE%D1%80%D0%B3%D0%B5%D0%BD%D1%88%D1%82%D0%B5%D1%80%D0%BD+when:7d&hl=ru&gl=RU&ceid=RU:ru", "моргенштерн"),
        ],
    },
    "Хайп": {
        "brief": ("Только события настоящего мирового масштаба, о которых говорит вся планета: вирусные явления "
                  "уровня Ice Bucket Challenge, Harlem Shake или мема «Ждун», резкие скачки биткоина, Олимпиада и "
                  "крупнейшие мировые турниры, пандемии, глобальные открытия и катастрофы. Не брать политику и "
                  "войны, светскую хронику, свадьбы знаменитостей, подборки подарков, локальные и отраслевые "
                  "новости. Если такого сегодня нет, не возвращай ничего."),
        "feeds": [
            ("Google News", "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en", None),
            ("Google News: мир", "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-US&gl=US&ceid=US:en", None),
            ("Вирусное", "https://news.google.com/rss/search?q=" + urllib.parse.quote('"goes viral" OR "viral trend" OR "internet sensation" OR challenge') + "+when:2d&hl=en-US&gl=US&ceid=US:en", None),
            ("Биткоин", "https://news.google.com/rss/search?q=" + urllib.parse.quote('bitcoin (surges OR plunges OR "record high" OR crash)') + "+when:2d&hl=en-US&gl=US&ceid=US:en", None),
            ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml", None),
        ],
    },
    FUN: {
        "tab": True,     # не чип, а отдельная вкладка
        "hours": 48,
        "pick": 8,       # сколько новых карточек брать за один запуск
        "cap": 40,       # сколько может накопиться за день
        "brief": ("Лёгкие, увлекательные и поднимающие настроение новости и факты из всех сфер жизни: наука, космос, "
                  "природа и животные, путешествия, еда, история, рекорды, изобретения, курьёзы, спорт, культура. "
                  "Примерно 70% — то, что интересно большинству людей на Земле, 30% — темы читателя: ИИ, гаджеты и "
                  "камеры, дизайн, архитектура и эстетика, электронная музыка, кино, велосипеды. Каждая новость "
                  "должна удивлять или радовать. Строго не брать: смерти, болезни, трагедии, катастрофы, "
                  "преступления, войны, политику, скандалы, рекламу и скидки. Отбирай не меньше пяти, если есть "
                  "подходящие. В заголовке — суть факта, без кликбейта."),
        "feeds": [
            ("Good News Network", "https://www.goodnewsnetwork.org/feed/", None),
            ("Atlas Obscura", "https://www.atlasobscura.com/feeds/latest", None),
            ("Smithsonian", "https://www.smithsonianmag.com/rss/smart-news/", None),
            ("ScienceDaily", "https://www.sciencedaily.com/rss/top.xml", None),
            ("Mental Floss", "https://www.mentalfloss.com/rss.xml", None),
            ("Popular Science", "https://www.popsci.com/feed/", None),
            ("New Atlas", "https://newatlas.com/index.rss", None),
            ("Space.com", "https://www.space.com/feeds/all", None),
            ("Interesting Engineering", "https://interestingengineering.com/feed", None),
            ("Naked Science", "https://naked-science.ru/feed", None),
            ("N+1", "https://nplus1.ru/rss", None),
            ("Kottke", "https://feeds.kottke.org/main", None),
            ("Colossal", "https://www.thisiscolossal.com/feed/", None),
            ("Dezeen", "https://www.dezeen.com/feed/", None),
            ("Designboom", "https://www.designboom.com/feed/", None),
            ("Yanko Design", "https://www.yankodesign.com/feed/", None),
        ],
    },
}

# Запросы Google News для разового наполнения ленты месяца: (язык, запрос). Дата начала месяца добавляется сама.
BACKFILL_QUERIES = {
    "Искусственный интеллект": [("en", 'OpenAI OR Anthropic OR "Google DeepMind" OR Nvidia AI (launches OR announces OR releases)')],
    "AI модели": [("en", '"AI model" (video OR image OR design OR music) (launches OR released OR "now available")')],
    "Гаджеты": [("en", '(Apple OR Samsung OR Sony OR Canon OR Nikon OR Bose OR Logitech) (launches OR "now available" OR "goes on sale")')],
    "Новосибирск": [("ru", 'Новосибирск (открылся OR открытие OR строительство OR фестиваль OR концерт OR ресторан)')],
    "Кино": [("en", '"now in theaters" OR "now streaming" OR "opening weekend"'), ("ru", '"вышел в прокат" OR "уже в кино"')],
    "Хайп": [("en", '"took over the internet" OR "viral sensation" OR "record high" OR "world record"')],
}

KEYWORDS = {
    "premiere": r"premiere|premieres|in theaters|hits theaters|now streaming|streaming now|debuts on|arrives on|"
                r"season premiere|new season|out now|now available|opens in theaters|\\bdebut\\b|"
                r"премьер|в прокате|в кинотеатрах|вышел|вышла|выходит на|стриминг",
    "music_release": r"album|\\bsingle\\b|\\bEP\\b|out now|new music|releases|released|listen|stream|"
                     r"альбом|сингл|релиз|вышел|вышла|послушать",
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
MONTHS_NOM = ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь",
              "ноябрь", "декабрь"]


# ---------- сбор ----------

def clean(text, limit=300):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()[:limit]


def fmt_time(dt):
    """Время публикации по Новосибирску, в формате ЧЧ:ММ как в макете."""
    return dt.astimezone(TZ).strftime("%H:%M")


def entry_image(e):
    """Картинка статьи из RSS: enclosure-изображение, media:content/thumbnail или первый <img> в тексте."""
    for enc in e.get("enclosures") or []:
        if str(enc.get("type", "")).startswith("image") and enc.get("href", "").startswith("http"):
            return enc["href"]
    for key in ("media_content", "media_thumbnail"):
        for m in e.get(key) or []:
            if str(m.get("url", "")).startswith("http") and "video" not in str(m.get("type", "")):
                return m["url"]
    raw = (e.get("summary") or "") + " ".join(c.get("value", "") for c in e.get("content") or [])
    m = re.search(r'<img[^>]+src="(https?://[^"]+)"', raw)
    return html.unescape(m.group(1)) if m else ""


def fetch_rss(source, url, kw, max_age_hours=MAX_AGE_HOURS, per_feed=PER_FEED):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"  ! {source}: {e}", file=sys.stderr)
        return []
    feed = feedparser.parse(resp.content)
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=max_age_hours)
    pattern = re.compile(KEYWORDS.get(kw, kw), re.I) if kw else None
    items = []
    for e in feed.entries:
        stamp = e.get("published_parsed") or e.get("updated_parsed")
        if stamp and datetime.datetime(*stamp[:6], tzinfo=datetime.timezone.utc) < cutoff:
            continue
        title, desc = clean(e.get("title"), 200), clean(e.get("summary"))
        if pattern and not pattern.search(f"{title} {desc}"):
            continue
        if title and e.get("link"):
            dt = datetime.datetime(*stamp[:6], tzinfo=datetime.timezone.utc) if stamp else None
            items.append({"source": source, "title": title, "link": e.link, "desc": desc,
                          "time": fmt_time(dt) if dt else "", "ts": dt.isoformat() if dt else "",
                          "image": entry_image(e)})
        if len(items) >= per_feed:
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
        when = ""
        t = re.search(r'<time datetime="([^"]+)"', block)
        if t:
            try:
                when = fmt_time(datetime.datetime.fromisoformat(t.group(1)))
            except ValueError:
                pass
        items.append({"source": source, "title": body[:120], "link": f"https://t.me/{post.group(1)}",
                      "desc": body, "time": when, "image": ""})
    return items[-PER_FEED:]


def gather(jobs, limit=None):
    """jobs: (категория, источник, url, фильтр, окно в часах, записей из ленты). Возвращает кандидатов по категориям."""
    def run(job):
        cat, src, url, kw, hours, per_feed = job
        items = fetch_telegram(src, url[3:]) if url.startswith("tg:") else fetch_rss(src, url, kw, hours, per_feed)
        return cat, items

    result = {}
    with ThreadPoolExecutor(max_workers=12) as pool:
        for cat, items in pool.map(run, jobs):
            result.setdefault(cat, []).extend(items)
    for cat, items in result.items():
        seen, unique = set(), []
        for it in items:
            if it["link"] not in seen:
                seen.add(it["link"])
                unique.append(it)
        result[cat] = unique[:limit] if limit else unique
        print(f"{cat}: {len(result[cat])} кандидатов")
    return result


def collect():
    return gather([(cat, src, url, kw, c.get("hours", MAX_AGE_HOURS), PER_FEED)
                   for cat, c in CATEGORIES.items() for src, url, kw in c["feeds"]])


def collect_month(today):
    """Кандидаты за текущий месяц для разового наполнения ленты «Главное за <месяц>»."""
    start = today.replace(day=1).isoformat()
    hours = today.day * 24
    jobs = []
    for cat, c in CATEGORIES.items():
        if c.get("tab"):
            continue
        for src, url, kw in c["feeds"]:
            # У поисковых лент Google заменяем «за последние N дней» на «с начала месяца».
            jobs.append((cat, src, re.sub(r"\+when:\d+d", f"+after:{start}", url), kw, hours, 20))
        for lang, query in BACKFILL_QUERIES.get(cat, []):
            loc = "hl=ru&gl=RU&ceid=RU:ru" if lang == "ru" else "hl=en-US&gl=US&ceid=US:en"
            url = "https://news.google.com/rss/search?q=" + urllib.parse.quote(f"{query} after:{start}") + "&" + loc
            jobs.append((cat, "Google News", url, None, hours, 40))
    result = gather(jobs)
    for cat, items in result.items():
        # Берём 80 кандидатов равномерно по датам, иначе весь список займут новости последних дней.
        items.sort(key=lambda it: it.get("ts", ""))
        step = max(1, len(items) / 80)
        result[cat] = [items[int(i * step)] for i in range(min(80, len(items)))]
    return result


# ---------- отбор через Gemini ----------

GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]
GEMINI_ATTEMPTS = 4
GEMINI_PAUSE = 10  # секунд между попытками


def call_gemini(body):
    """До GEMINI_ATTEMPTS попыток. При 503 (перегрузка) переходим к следующей модели из списка.
    Модель, которую Google вернул с 404 (снята с обслуживания), убираем из ротации на этот запуск."""
    models = list(GEMINI_MODELS)
    model_idx, last_error = 0, None
    for attempt in range(1, GEMINI_ATTEMPTS + 1):
        if not models:
            break
        model = models[model_idx]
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
            if code == 404:
                models.pop(model_idx)
                model_idx = model_idx % len(models) if models else 0
                print(f"  ! {model} недоступна (404), исключена из ротации", file=sys.stderr)
            elif code == 503:
                model_idx = (model_idx + 1) % len(models)
        print(f"  ! попытка {attempt}/{GEMINI_ATTEMPTS} не удалась: {last_error}", file=sys.stderr)
        if attempt < GEMINI_ATTEMPTS and models:
            time.sleep(GEMINI_PAUSE)
    raise RuntimeError(f"Ошибка API Gemini после {GEMINI_ATTEMPTS} попыток: {last_error}")


def ask_gemini(candidates, task=None):
    briefs = "\n".join(f'- «{cat}»: {c["brief"]}' for cat, c in CATEGORIES.items() if cat in candidates)
    task = task or (f"Для каждой категории отбери до {PER_CATEGORY} самых важных новостей из её кандидатов "
                    f"(для «{FUN}» — до {CATEGORIES[FUN]['pick']}).")
    # Модели отдаём только текст: картинки и метки времени подставим сами по ссылке.
    slim = {cat: [{k: it[k] for k in ("source", "title", "link", "desc")} for it in items]
            for cat, items in candidates.items()}
    prompt = f"""Ты главный редактор новостного сайта. {task}
Если о событии пишут несколько источников, объедини их в одну новость и выбери лучший первоисточник. Если в категории нет достойных новостей, верни для неё меньше или ни одной.

Категории:
{briefs}

Верни JSON-массив объектов:
{{"category": "точное название категории из списка",
  "source": "название источника из данных",
  "title": "заголовок на русском, до 110 символов",
  "summary": ["тезис 1: суть события", "тезис 2: цифры или почему это важно", "тезис 3, если нужен"],
  "url": "ссылка ровно из поля link исходных данных",
  "image_query": "короткий запрос для поиска картинки по смыслу: имя человека, название продукта или "
                 "фильма, город или страна, либо общее понятие, если конкретного объекта нет",
  "importance": число от 1 до 10, насколько событие важно в мировом масштабе}}

Для категории «Ютуб»: если в кандидатах есть подходящие новости, отбери не меньше трёх.
Для остальных категорий, кроме «Fun-facts», строгость важнее количества: лучше ни одной новости, чем незначительная.

Правила достоверности (обязательны):
- Не добавляй фактов, цифр, имён и цитат, которых нет в исходных данных. Ничего не домысливай.
- Пиши только то, что сообщил источник. Если это заявление, а не установленный факт, так и напиши: «заявил», «по данным».
- Новости о политике, государственных органах, армии и военных действиях: только события, подтверждённые источником из списка. Без оценок, без выводов от себя, без цифр потерь и без утверждений о действиях властей, которых нет в источнике.
- Не бери сообщения из анонимных каналов, слухов и непроверенных сообщений. При сомнении не включай новость.

Кандидаты по категориям: {json.dumps(slim, ensure_ascii=False)}"""

    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3}}
    res = call_gemini(body)
    text = res["candidates"][0]["content"]["parts"][0]["text"].strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text)


def validate(articles, candidates, limit=None):
    """Оставляем только новости с настоящими ссылками и известными категориями."""
    links = {it["link"] for items in candidates.values() for it in items}
    stamps = {it["link"]: it.get("ts", "") for items in candidates.values() for it in items}
    times = {it["link"]: it.get("time", "") for items in candidates.values() for it in items}
    images = {it["link"]: it.get("image", "") for items in candidates.values() for it in items}
    good, count = [], {}
    for a in articles:
        cat = a.get("category")
        if cat not in CATEGORIES or a.get("url") not in links or not a.get("title"):
            continue
        if count.get(cat, 0) >= (limit or CATEGORIES[cat].get("pick", PER_CATEGORY)):
            continue
        count[cat] = count.get(cat, 0) + 1
        a["summary"] = [str(s) for s in (a.get("summary") or [])][:3]
        a["importance"] = int(a.get("importance") or 5)
        a["time"] = times.get(a["url"], "")
        a["ts"] = stamps.get(a["url"], "")
        a["image"] = images.get(a["url"], "")
        a["image_query"] = str(a.get("image_query") or a["title"])[:80]
        good.append(a)
    return good


def demo_pick(candidates):
    return [{"category": cat, "source": it["source"], "title": it["title"],
             "summary": [it["desc"][:160]] if it["desc"] else [], "url": it["link"], "importance": 5,
             "time": it.get("time", ""), "ts": it.get("ts", ""), "image": it.get("image", ""),
             "image_query": it["title"][:80]}
            for cat, items in candidates.items()
            # без отбора берём самые свежие, чтобы в подборке были разные источники
            for it in sorted(items, key=lambda it: it.get("ts", ""), reverse=True)[:CATEGORIES[cat].get("pick", PER_CATEGORY)]]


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


def date_label(d):
    return f"{d.day} {MONTHS_RU[d.month - 1]}"


def month_top(history, today, backfill=()):
    """Самые важные новости текущего месяца из тех, что уже были в ленте. Вместо времени на карточке — дата."""
    prefix = today.strftime("%Y-%m")
    seen, pool = set(), []
    for day in sorted((d for d in history if d.startswith(prefix)), reverse=True):
        for a in history[day]:
            if a.get("category") in CATEGORIES and not CATEGORIES[a["category"]].get("tab") and a["url"] not in seen:
                seen.add(a["url"])
                pool.append({**a, "time": date_label(datetime.date.fromisoformat(day))})
    for a in backfill:
        if a.get("category") in CATEGORIES and a["url"] not in seen:
            seen.add(a["url"])
            ts = a.get("ts")
            pool.append({**a, "time": date_label(datetime.datetime.fromisoformat(ts).astimezone(TZ)) if ts else ""})
    top, count = [], {}
    for a in sorted(pool, key=lambda a: a.get("importance", 5), reverse=True):
        if count.get(a["category"], 0) < MONTH_PER_CATEGORY and len(top) < MONTH_TOP:
            count[a["category"]] = count.get(a["category"], 0) + 1
            top.append(a)
    return top


def fun_feed(history, today, articles):
    """Вкладка Fun-facts: карточки за последние дни, свежие сверху."""
    days = [(today - datetime.timedelta(days=i)).isoformat() for i in range(1, DAYS_SHOWN)]
    pool = [a for a in articles if a["category"] == FUN]
    pool += [a for d in days for a in history.get(d, []) if a.get("category") == FUN]
    seen, unique = set(), []
    for a in sorted(pool, key=lambda a: a.get("ts", ""), reverse=True):
        if a["url"] not in seen:
            seen.add(a["url"])
            unique.append(a)
    return unique[:FUN_SHOWN]


def load_backfill(today):
    """Разовое наполнение действует только в том месяце, для которого его собрали."""
    if BACKFILL_FILE.exists():
        data = json.loads(BACKFILL_FILE.read_text(encoding="utf-8"))
        if data.get("month") == today.strftime("%Y-%m"):
            return data.get("articles", [])
    return []


def run_backfill(today):
    """Один раз собираем главные новости с начала месяца по каждой категории. Повторно не запускается."""
    candidates = collect_month(today)
    month = MONTHS_NOM[today.month - 1]
    task = (f"Это разовая подборка главных событий за {month} {today.year} года. Для каждой категории отбери до "
            f"{MONTH_PER_CATEGORY} самых значимых событий месяца из её кандидатов, строго по правилам категории. "
            f"Оценку importance ставь честно: по ней новости попадут в общий рейтинг месяца.")
    articles = fill_images(validate(ask_gemini(candidates, task), candidates, limit=MONTH_PER_CATEGORY))
    BACKFILL_FILE.write_text(json.dumps({"month": today.strftime("%Y-%m"), "articles": articles},
                                        ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Разовое наполнение месяца: {len(articles)} новостей")
    return articles


# ---------- виджеты (открытые источники) ----------

# Уровни PM2.5 (µg/m³, среднесуточные границы US EPA). Цвет индикатора берётся отсюда.
AIR_LEVELS = [
    (12.0, "Хорошо", "#2DB36A"),
    (35.4, "Умеренно", "#F5C400"),
    (55.4, "Вредно для чувствительных", "#FF7E00"),
    (150.4, "Вредно", "#E5312E"),
    (250.4, "Очень вредно", "#8F3F97"),
    (float("inf"), "Опасно", "#7E0023"),
]


def air_level(pm25):
    for limit, label, color in AIR_LEVELS:
        if pm25 <= limit:
            return label, color
    return AIR_LEVELS[-1][1], AIR_LEVELS[-1][2]


def widgets():
    w = {"pm25": "—", "pm25_level": "", "pm25_color": "#ffb300", "temp": "—", "usd": "—"}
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
        value = float(r["current"]["pm2_5"])
        w["pm25"] = str(round(value))
        w["pm25_level"], w["pm25_color"] = air_level(value)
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


def card_style(url):
    """Параметры карточки из ссылки: смещение зерна и скорость (у соседних карточек шум разный)."""
    h = zlib.crc32(url.encode("utf-8"))
    return f"--seed:{round((h % 10000) / 10000, 4)};--gdur:{0.4 + ((h >> 8) % 4) * 0.1:.1f}s"


def card(a, i=0):
    points = "".join(f"<p>{esc(p)}</p>" for p in a.get("summary", []))
    photo = (f'<img class="photo" src="{esc(a["image"])}" alt="" loading="lazy" referrerpolicy="no-referrer">'
             if a.get("image") else "")
    return f"""
      <article class="card" data-category="{esc(a['category'])}" data-url="{esc(a['url'])}" style="--i:{i};{card_style(a['url'])}">
        {photo}
        <div class="top"><span class="time">{esc(a.get('time', ''))}</span><span class="src">{esc(a['source'])}</span></div>
        <h3>{esc(a['title'])}</h3>
        <div class="points">{points}</div>
        <a class="more" href="{esc(a['url'])}" target="_blank" rel="noopener">Читать полностью <span>⟶</span></a>
        <span class="unread"><i></i></span>
      </article>"""


def section(title, articles, extra="", cls="day"):
    if not articles:
        return ""
    cards = "".join(card(a, i) for i, a in enumerate(articles))
    nav = ('<div class="nav"><button class="arr" type="button" data-dir="-1" aria-label="Назад">←</button>'
           '<button class="arr" type="button" data-dir="1" aria-label="Вперёд">→</button></div>')
    return f"""
  <section class="{cls}">
    <div class="section-head"><h2>{esc(title)}</h2>{extra}</div>
    <div class="row">{cards}</div>
    {nav}
  </section>"""


ASSETS = Path(__file__).parent / "assets"


def asset_uri(name, mime):
    """Вкладываем файл из assets/ прямо в HTML. Нет файла — предупреждаем и обходимся без него."""
    import base64
    path = ASSETS / name
    if not path.exists():
        print(f"  ! нет файла {path}, пропускаю", file=sys.stderr)
        return ""
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def svg_uri(name, viewbox=None, recolor=None):  # recolor: список пар (старый цвет, новый цвет)
    """SVG из assets/. viewbox — обрезка пустых полей вокруг кнопки/логотипа."""
    import base64
    path = ASSETS / name
    if not path.exists():
        print(f"  ! нет файла {path}, пропускаю", file=sys.stderr)
        return ""
    text = path.read_text(encoding="utf-8")
    for old_color, new_color in (recolor or []):
        text = text.replace(old_color, new_color)
    if viewbox:
        text = re.sub(r'viewBox="[^"]*"', f'viewBox="{viewbox}"', text, count=1)
        text = re.sub(r'\s(width|height)="[^"]*"', "", text, count=2)
    return "data:image/svg+xml;base64," + base64.b64encode(text.encode("utf-8")).decode("ascii")


def render(days, month_title, month, fun, w, updated):
    """days: список (заголовок, новости) для лент «Сегодня», «Вчера», «Позавчера»."""
    chips = "".join(
        f'<button class="chip{" active" if i == 0 else ""}" data-cat="{esc(c)}">{esc(c)}'
        f'{" <i>⚡</i>" if c == "Хайп" else ""}<span class="badge" hidden></span></button>'
        for i, c in enumerate(c for c in CATEGORIES if not CATEGORIES[c].get("tab")))
    font_src = asset_uri("coolvetica-rg.ttf", "font/ttf")
    logo_src = asset_uri("logo-icon.png", "image/png")
    font_face = (f'@font-face {{ font-family: "Coolvetica"; src: url({font_src}) format("truetype"); '
                 f'font-weight: 100 900; font-display: block; }}') if font_src else ""
    logo_img = f'<img class="logo-icon" src="{logo_src}" alt="">' if logo_src else ""
    logo_svg = svg_uri("logo.svg", viewbox="38 32 484 96")
    arrows = ""
    if (ASSETS / "month-button.svg").exists():
        m = re.search(r'<path d="(M509\.705[^"]*)"', (ASSETS / "month-button.svg").read_text(encoding="utf-8"))
        if m:
            arrows = f'<svg class="arrows" viewBox="493 113 38 30" aria-hidden="true"><path d="{m.group(1)}"/></svg>'
    icon_src = svg_uri("icon.svg")
    logo_block = (f'<a class="logo" href="./"><img src="{logo_svg}" alt="S.News"></a>' if logo_svg
                  else f'<a class="logo" href="./">{logo_img}S.News</a>')
    fun_btn = f'<button class="fun-btn" type="button"><span>{FUN}</span>{arrows}</button>'
    widgets_html = f"""<div class="widgets">
      <div class="widget" title="Уровень: {esc(w['pm25_level'])}"><b class="dot" style="background:{esc(w['pm25_color'])}"></b><strong>{esc(w['pm25'])}</strong><sup>PM 2.5</sup></div>
      <div class="widget"><strong>{esc(w['temp'])}</strong><sup>°C<small>НСК</small></sup></div>
      <div class="widget"><strong>$ = {esc(w['usd'])}</strong><sup>RUB</sup></div>
    </div>"""
    body = ("".join(section(title, arts, cls="day today" if i == 0 else "day") for i, (title, arts) in enumerate(days))
            + section(month_title, month, cls="month")
            + section(FUN, fun, cls="fun"))

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>S.News — главное за день</title>
<link rel="icon" type="image/svg+xml" href="{icon_src}">
<style>
  {font_face}
  :root {{ --chip-w: 1.5px; --chip-ring-hover: 1px; --chip-ring-active: .5px; --chip-ring-active-hover: 1.5px; }}
  * {{ box-sizing: border-box; font-family: "Coolvetica", sans-serif; }}
  body {{ margin: 0; background: #fff; color: #000;
         -webkit-font-smoothing: antialiased; }}
  .wrap {{ max-width: 1840px; margin: 0 auto; padding: 64px 80px 96px; zoom: var(--z, 1); }}
  .topbar {{ display: flex; align-items: center; justify-content: space-between; gap: 24px; flex-wrap: wrap; }}
  .brand {{ display: flex; flex-direction: column; align-items: center; gap: 18px; margin: 110px 0 0; }}
  .updated {{ color: #c8c8c8; font-size: 18px; letter-spacing: 0; }}
  .fun-btn {{ display: flex; align-items: center; gap: 14px; height: 52px; padding: 0 22px 0 26px; border-radius: 999px;
              background: #FEB200; border: 2px solid #FFD676; color: #fff; cursor: pointer; font-family: inherit;
              font-size: 21px; font-weight: 600; line-height: 1; transition: background .3s ease, border-color .3s ease; }}
  .fun-btn.on {{ background: #000; border-color: #2A2A2A; }}
  .fun-btn .arrows {{ height: 15px; width: auto; fill: #fff; transition: transform .5s cubic-bezier(.2, .7, .2, 1); }}
  .fun-btn.on .arrows {{ transform: scaleX(-1); }}
  .logo {{ display: flex; align-items: center; gap: 28px; font-size: 56px; font-weight: 800; letter-spacing: 0; }}
  .logo img {{ height: 63px; width: auto; display: block; }}
  .logo .logo-icon {{ height: 28px; width: auto; }}  /* иконка ≈ половина высоты надписи, как в макете */
  .logo-icon {{ height: 64px; width: auto; display: block; }}
  .chips {{ display: flex; gap: 12px; flex-wrap: wrap; justify-content: center; margin: 64px 0 120px; }}
  .chip {{ background: #fff; border: var(--chip-w) solid #D7D7D7; border-radius: 999px; padding: 14px 28px;
          font-family: inherit; font-size: 18px; font-weight: 600; line-height: 1; color: #000; cursor: pointer; }}
  /* Толщина меняется внутренней тенью, а не border: размер чипа не прыгает */
  .chip:hover {{ border-color: #7D7D7D; box-shadow: inset 0 0 0 var(--chip-ring-hover) #7D7D7D; }}
  .chip.active {{ border-color: #1C38D3; box-shadow: inset 0 0 0 var(--chip-ring-active) #1C38D3; }}
  .chip.active:hover {{ border-color: #A1ADF2; box-shadow: inset 0 0 0 var(--chip-ring-active-hover) #A1ADF2; }}
  .chip i {{ color: #ffb300; font-style: normal; }}
  .section-head {{ display: flex; align-items: center; justify-content: space-between; gap: 24px; flex-wrap: wrap;
                  margin-bottom: 56px; }}
  h2 {{ font-size: 48px; font-weight: 800; letter-spacing: 0; margin: 0; }}
  section {{ margin-bottom: 104px; }}
  .widgets {{ display: flex; gap: 16px; }}
  .widget {{ display: flex; align-items: flex-start; gap: 6px; border: 1.5px solid #ececec; border-radius: 999px;
            padding: 14px 24px; }}
  .widget strong {{ font-size: 24px; font-weight: 600; letter-spacing: 0; }}
  .widget sup {{ font-size: 10px; font-weight: 600; line-height: 1.2; display: flex; flex-direction: column; }}
  .widget small {{ font-size: 6px; font-weight: 500; }}
  .disclaimer {{ max-width: 1100px; margin: 0 auto 48px; padding: 0 24px; font-size: 13px; line-height: 1.5;
                color: #8A8A8A; text-align: center; }}
  .chip {{ position: relative; }}
  .badge {{ position: absolute; top: -12px; right: -10px; min-width: 28px; height: 28px; padding: 0 7px;
           border-radius: 999px; background: #000; color: #fff; font-size: 15px; font-weight: 700; line-height: 28px;
           text-align: center; box-sizing: border-box; }}
  .badge[hidden] {{ display: none; }}
  /* Индикатор непрочитанной новости: пульсирует, плавно гаснет, когда новость засчитана */
  .card .unread {{ display: none; position: absolute; left: 64px; bottom: 66px; z-index: 2; width: 5px; height: 5px;
                  transition: opacity .8s ease; pointer-events: none; }}
  .card.fresh .unread {{ display: block; }}
  .card.fresh.read .unread {{ opacity: 0; }}
  .card .unread i {{ display: block; width: 100%; height: 100%; border-radius: 50%; background: #fff;
                    animation: unreadPulse 2.8s ease-in-out infinite; }}
  @keyframes unreadPulse {{ 0%, 100% {{ opacity: .25; }} 50% {{ opacity: 1; }} }}
  @media (prefers-reduced-motion: reduce) {{ .card .unread i {{ animation: none; opacity: .8; }} }}
  .dot {{ width: 10px; height: 10px; background: #ffb300; border-radius: 50%; align-self: center; }}
  .row {{ display: flex; gap: 16px; overflow-x: auto; padding: 24px 0 8px;
         margin-top: -24px; margin-right: 0; scrollbar-width: none; cursor: default; }}
  .row.grabbing {{ cursor: grabbing; user-select: none; }}
  @keyframes cardIn {{ from {{ opacity: 0; transform: translateY(-14px); }} to {{ opacity: 1; transform: none; }} }}
  .row::-webkit-scrollbar {{ display: none; }}
  .card {{ flex: 0 0 500px; min-height: 660px; scroll-snap-align: start; border-radius: 40px; padding: 40px 40px 56px 64px;
          background: linear-gradient(180deg, #000 0%, #02030c 30%, #060c3a 70%, #08135e 100%); color: #fff; position: relative;
          overflow: hidden; isolation: isolate;
          display: flex; flex-direction: column; animation: cardIn .7s cubic-bezier(.2, .7, .2, 1) both;
          animation-delay: calc(min(var(--i, 0), 8) * 70ms); }}
  .card[hidden] {{ display: none; }}
  /* Фон: статичный градиент, фото статьи 10 %, анимированное зерно поверх */
  .card > * {{ position: relative; z-index: 1; }}
  .card > .photo {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover;
                   opacity: .1; z-index: 0; pointer-events: none; border-radius: inherit; }}
  .card::after {{
    content: ""; position: absolute; inset: 0; z-index: 0; pointer-events: none; opacity: .32;
    mix-blend-mode: overlay; border-radius: inherit;
    background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.2 -.1'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
    animation: grain var(--gdur, .5s) steps(6) infinite;
    animation-delay: calc(var(--seed, .5) * -1s);
  }}
  @keyframes grain {{
    0%   {{ background-position: 0 0; }}
    17%  {{ background-position: -22px 14px; }}
    33%  {{ background-position: 37px -9px; }}
    50%  {{ background-position: -11px 41px; }}
    67%  {{ background-position: 52px 23px; }}
    83%  {{ background-position: -30px -36px; }}
    100% {{ background-position: 0 0; }}
  }}
  .more {{ position: relative; transition: opacity .25s ease; }}
  .more::after {{
    content: ""; position: absolute; left: 0; right: 0; bottom: -8px; height: 1.5px; background: currentColor;
    transform: scaleX(0); transform-origin: right; transition: transform .5s cubic-bezier(.2, .7, .2, 1);
  }}
  .more:hover {{ opacity: .72; }}
  .more:hover::after {{ transform: scaleX(1); transform-origin: left; }}
  .top {{ display: flex; justify-content: space-between; align-items: center; gap: 16px; }}
  .time {{ font-size: 16px; font-weight: 600; }}
  .src {{ border: 1px solid rgba(255, 255, 255, .35); border-radius: 999px; padding: 8px 18px;
         font-size: 16px; font-weight: 600; }}
  .card h3 {{ font-size: 24px; line-height: 1.02; letter-spacing: 0; font-weight: 700; margin: 56px 24px 0 0; }}
  .points {{ margin: 48px 40px 0 0; font-size: 16px; line-height: 1.25; font-weight: 600; }}
  .points p {{ margin: 0 0 18px; }}
  .more {{ margin-top: auto; align-self: flex-end; color: #fff; text-decoration: none; font-size: 17px; font-weight: 600;
          display: flex; gap: 24px; align-items: center; }}
  .more span {{ font-weight: 300; }}
  .empty {{ color: #999; font-size: 18px; }}
  .nav {{ display: flex; justify-content: flex-end; gap: 12px; margin-top: 32px; }}
  .arr {{ width: 64px; height: 64px; border-radius: 50%; border: 1.5px solid #D7D7D7; background: #fff;
         font-size: 24px; cursor: pointer; }}
  .arr:hover {{ border-color: #7D7D7D; }}
  /* Вкладка Fun-facts заменяет ленты; чипы категорий в ней не нужны */
  body.fun-mode section.day, body.fun-mode section.month, body:not(.fun-mode) section.fun {{ display: none; }}
  body.fun-mode .chips {{ visibility: hidden; }}
  /* Лента «Главное за месяц»: красный градиент вместо синего */
  .month .card {{ background: linear-gradient(180deg, #000 0%, #0c0203 30%, #3a060b 70%, #5e0812 100%); }}
  @media (prefers-reduced-motion: reduce) {{ .card {{ animation: none; }} .card::after {{ animation: none; }} }}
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
  <div class="topbar">
    {widgets_html}
    {fun_btn}
  </div>
  <header class="brand">
    {logo_block}
    <span class="updated">Обновлено: {esc(updated)}</span>
  </header>
  <nav class="chips">{chips}</nav>
  {body or '<p class="empty">Новостей пока нет.</p>'}
</div>
<script>
  const chips = document.querySelectorAll('.chip');
  const funBtn = document.querySelector('.fun-btn');

  // Масштаб: макет рассчитан на ширину ~2200 px, меньшие окна уменьшаем пропорционально.
  function fitScale() {{
    document.documentElement.style.setProperty('--z', Math.min(1, window.innerWidth / 2200).toFixed(3));
    fitRows();
  }}
  // Ленты тянутся до правого края окна, чтобы было видно все карточки.
  function fitRows() {{
    const z = parseFloat(document.documentElement.style.getPropertyValue('--z')) || 1;
    const contentLeft = document.querySelector('.topbar').getBoundingClientRect().left;
    const vw = document.documentElement.clientWidth;
    document.querySelectorAll('.row').forEach(row => {{
      row.style.marginLeft = (-contentLeft / z) + 'px';
      row.style.paddingLeft = (contentLeft / z) + 'px';
      row.style.width = (vw / z) + 'px';
    }});
  }}
  fitScale();
  window.addEventListener('resize', fitScale);

  // Протаскивание ленты мышью: правой кнопкой (ПКМ) или левой. Левая кнопка двигает ленту только
  // если мышь реально сдвинулась, иначе клик по карточке открывает ссылку как обычно.
  const zoom = () => parseFloat(document.documentElement.style.getPropertyValue('--z')) || 1;
  const blockClick = e => {{ e.preventDefault(); e.stopPropagation(); }};
  document.querySelectorAll('.row').forEach(row => {{
    let drag = null;
    row.addEventListener('contextmenu', e => e.preventDefault());
    row.addEventListener('pointerdown', e => {{
      if (e.pointerType !== 'mouse' || (e.button !== 0 && e.button !== 2)) return;
      drag = {{ id: e.pointerId, button: e.button, x: e.clientX, left: row.scrollLeft, moved: false }};
      if (e.button === 2) e.preventDefault();
    }});
    row.addEventListener('pointermove', e => {{
      if (!drag || e.pointerId !== drag.id) return;
      const dx = e.clientX - drag.x;
      if (!drag.moved && Math.abs(dx) < 5 && drag.button === 0) return;
      if (!drag.moved) {{
        drag.moved = true;
        row.classList.add('grabbing');
        try {{ row.setPointerCapture(e.pointerId); }} catch (err) {{ /* указатель уже не активен */ }}
      }}
      row.scrollLeft = drag.left - dx / zoom();
    }});
    const end = e => {{
      if (!drag || e.pointerId !== drag.id) return;
      const wasMoved = drag.moved && drag.button === 0;
      drag = null;
      row.classList.remove('grabbing');
      if (wasMoved) {{
        // Отпускание после протаскивания не должно открывать ссылку карточки.
        row.addEventListener('click', blockClick, {{ capture: true, once: true }});
        setTimeout(() => row.removeEventListener('click', blockClick, {{ capture: true }}), 0);
      }}
    }};
    row.addEventListener('pointerup', end);
    row.addEventListener('pointercancel', end);
  }});

  // Кнопки прокрутки ленты
  document.querySelectorAll('.arr').forEach(btn => {{
    btn.addEventListener('click', () => {{
      const row = btn.closest('section').querySelector('.row');
      row.scrollBy({{ left: Number(btn.dataset.dir) * row.clientWidth * 0.6, behavior: 'smooth' }});
    }});
  }});

  // Появление карточек: задержка считается только по видимым карточкам, поэтому у каждой категории она короткая.
  function playIn() {{
    let k = 0;
    document.querySelectorAll('.card').forEach(card => {{
      if (card.hidden || card.offsetParent === null) return;
      card.style.setProperty('--i', k++);
      card.style.animation = 'none';
      void card.offsetWidth;
      card.style.animation = '';
    }});
  }}

  function applyFilter(cat) {{
    document.querySelectorAll('.row').forEach(r => r.scrollLeft = 0);
    document.querySelectorAll('section:not(.fun) .card').forEach(c => c.hidden = !!cat && c.dataset.category !== cat);
    document.querySelectorAll('section:not(.fun)').forEach(s => {{
      s.style.opacity = s.querySelector('.card:not([hidden])') ? '' : '.35';
    }});
    playIn();
  }}

  chips.forEach(chip => chip.addEventListener('click', () => {{
    const wasActive = chip.classList.contains('active');
    chips.forEach(c => c.classList.remove('active'));
    if (!wasActive) chip.classList.add('active');
    applyFilter(wasActive ? null : chip.dataset.cat);
  }}));

  funBtn.addEventListener('click', () => {{
    const on = document.body.classList.toggle('fun-mode');
    funBtn.classList.toggle('on', on);
    document.querySelectorAll('.row').forEach(r => r.scrollLeft = 0);
    fitRows();
    playIn();
  }});

  // Непросмотренные новости: карточка считается просмотренной, если она на экране не меньше 2,5 секунды.
  // Прочитанные ссылки запоминаем в localStorage, чтобы перезагрузка страницы не возвращала счётчики.
  const SEEN_KEY = 'snews-seen';
  const seen = new Set(JSON.parse(localStorage.getItem(SEEN_KEY) || '[]'));
  const dwell = new Map();

  function saveSeen() {{
    localStorage.setItem(SEEN_KEY, JSON.stringify([...seen].slice(-1000)));
  }}

  function updateBadges() {{
    const unseen = {{}};
    document.querySelectorAll('section.today .card').forEach(card => {{
      if (seen.has(card.dataset.url)) return;
      (unseen[card.dataset.category] ||= new Set()).add(card.dataset.url);
    }});
    chips.forEach(chip => {{
      const n = unseen[chip.dataset.cat]?.size || 0;
      const badge = chip.querySelector('.badge');
      badge.hidden = n === 0;
      badge.textContent = n;
    }});
  }}

  const viewObserver = new IntersectionObserver(entries => {{
    entries.forEach(e => {{
      const url = e.target.dataset.url;
      if (seen.has(url)) return;
      if (e.isIntersecting) {{
        if (!dwell.has(url)) dwell.set(url, setTimeout(() => {{
          dwell.delete(url);
          seen.add(url);
          saveSeen();
          document.querySelectorAll('.card').forEach(c => {{
            if (c.dataset.url === url) c.classList.add('read');
          }});
          updateBadges();
        }}, 2500));
      }} else {{
        clearTimeout(dwell.get(url));
        dwell.delete(url);
      }}
    }});
  }}, {{ threshold: 0.5 }});

  document.querySelectorAll('section.today .card').forEach(card => {{
    card.classList.add('fresh');
    if (seen.has(card.dataset.url)) card.classList.add('read');
    viewObserver.observe(card);
  }});
  updateBadges();

  applyFilter(document.querySelector('.chip.active')?.dataset.cat);
</script>
<footer class="disclaimer">
  Сайт собирает ссылки на материалы сторонних изданий и авторов. Права на тексты и изображения принадлежат их
  правообладателям. Новости ведут на первоисточники. По запросу правообладателя материал будет удалён.
</footer>
</body>
</html>"""


TRANSLATE_CACHE = Path(__file__).parent / "translations.json"


def is_ru(text):
    return bool(re.search(r"[А-Яа-яЁё]", text))


def translate_texts(texts):
    """Перевод через MyMemory (бесплатно, без ключа). Результаты кэшируем; ошибки и лимит не кэшируем."""
    cache = json.loads(TRANSLATE_CACHE.read_text(encoding="utf-8")) if TRANSLATE_CACHE.exists() else {}
    for text in dict.fromkeys(t for t in texts if t):
        if text in cache or is_ru(text):
            continue
        try:
            resp = requests.get("https://api.mymemory.translated.net/get", headers=HEADERS, timeout=10,
                                params={"q": text, "langpair": "en|ru"})
            data = resp.json()
        except (requests.RequestException, ValueError):
            break
        out = data.get("responseData", {}).get("translatedText", "")
        if data.get("responseStatus") == 200 and out and "MYMEMORY" not in out.upper():
            cache[text] = html.unescape(out)
    TRANSLATE_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    return cache


def translate_articles(articles):
    cache = translate_texts([a["title"] for a in articles] + [p for a in articles for p in a["summary"]])
    for a in articles:
        a["title"] = cache.get(a["title"], a["title"])
        a["summary"] = [cache.get(p, p) for p in a["summary"]]
    return articles


def og_image(url):
    """Картинка статьи: og:image со страницы публикации."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=8)
        resp.raise_for_status()
    except requests.RequestException:
        return ""
    page = resp.text[:300000]
    m = (re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', page)
         or re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', page))
    img = html.unescape(m.group(1)) if m else ""
    return img if img.startswith("http") else ""


def local_photo(texts):
    """Ручные фото людей: файл assets/people/<имя>.jpg|png, имя ищем в заголовке и запросе (без учёта регистра)."""
    import base64
    folder = ASSETS / "people"
    if not folder.exists():
        return ""
    haystack = " ".join(texts).lower()
    for f in sorted(folder.iterdir()):
        mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}.get(f.suffix.lower())
        if mime and len(f.stem) >= 3 and f.stem.lower() in haystack:
            return f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode()
    return ""


def wiki_image(query, strict=True):
    """Картинка по смыслу: главное изображение статьи Википедии по запросу (ru, затем en).
    strict: берём только статьи, в заголовке которых есть запрос, иначе поиск даёт случайные фото."""
    first = query.lower().split()[0] if query.split() else ""
    for host in ("ru", "en"):
        try:
            resp = requests.get(f"https://{host}.wikipedia.org/w/api.php", headers=HEADERS, timeout=8, params={
                "action": "query", "generator": "search", "gsrsearch": query, "gsrlimit": 1,
                "prop": "pageimages", "piprop": "thumbnail", "pithumbsize": 800, "format": "json"})
            pages = resp.json().get("query", {}).get("pages", {})
        except (requests.RequestException, ValueError):
            continue
        for page in pages.values():
            src = page.get("thumbnail", {}).get("source", "")
            title = page.get("title", "").lower()
            if src.startswith("http") and (not strict or (first and first in title)):
                return src
    return ""


def fill_images(articles):
    """Для карточек без картинки: ручное фото, потом страница статьи, потом Википедия по image_query и категории."""
    for a in articles:
        if not a.get("image"):
            a["image"] = local_photo([a["title"], a.get("image_query", "")])
    with ThreadPoolExecutor(8) as ex:
        missing = [a for a in articles if not a.get("image")]
        for a, img in zip(missing, ex.map(lambda a: og_image(a["url"]), missing)):
            a["image"] = img
        missing = [a for a in articles if not a.get("image")]
        for a, img in zip(missing, ex.map(lambda a: wiki_image(a.get("image_query") or a["title"]), missing)):
            a["image"] = img
        missing = [a for a in articles if not a.get("image")]
        for a, img in zip(missing, ex.map(lambda a: wiki_image(a["category"], strict=False), missing)):
            a["image"] = img
    print(f"Картинки без фото: {sum(1 for a in articles if not a.get('image'))} из {len(articles)}")
    return articles


def merge_today(articles, previous):
    """Новости, уже показанные сегодня, остаются на странице; новый отбор добавляется к ним."""
    seen, count, merged = set(), {}, []
    for a in previous + articles:
        cat = a.get("category")
        if cat not in CATEGORIES or a.get("url") in seen or count.get(cat, 0) >= CATEGORIES[cat].get("cap", MERGE_CAP):
            continue
        seen.add(a["url"])
        count[cat] = count.get(cat, 0) + 1
        merged.append(a)
    return merged


def main():
    demo = "--demo" in sys.argv
    now = datetime.datetime.now(TZ)
    today = now.date()

    candidates = collect()
    fallback = demo
    if demo:
        articles = demo_pick(candidates)
    else:
        try:
            articles = validate(ask_gemini(candidates), candidates)
        except RuntimeError as e:
            # Gemini недоступен: показываем сырые новости в новом дизайне, без отбора и перевода.
            print(f"! Gemini недоступен, резервный режим без отбора: {e}", file=sys.stderr)
            articles, fallback = demo_pick(candidates), True
    print(f"Отобрано: {len(articles)}{' (резервный режим)' if fallback else ''}")
    if fallback:
        articles = translate_articles(articles)
    articles = fill_images(articles)

    history = load_history()
    articles = merge_today(articles, history.get(today.isoformat(), []))
    print(f"На сайте за сегодня: {len(articles)}")
    if not fallback:
        # В резервном режиме историю не пишем, чтобы сырые новости не попали в ленту месяца.
        history = save_history(history, today, articles)

    # Разовое наполнение ленты месяца: только с Gemini и только пока нет файла month_backfill.json.
    backfill = load_backfill(today)
    if not fallback and not BACKFILL_FILE.exists():
        try:
            backfill = run_backfill(today)
        except (RuntimeError, ValueError, KeyError) as e:
            print(f"! Разовое наполнение месяца не удалось, повторим в следующий запуск: {e}", file=sys.stderr)

    def plain(arts):
        return [a for a in arts if a.get("category") in CATEGORIES and not CATEGORIES[a["category"]].get("tab")]

    titles = ["Сегодня", "Вчера", "Позавчера"]
    days = []
    for i in range(DAYS_SHOWN):
        d = today - datetime.timedelta(days=i)
        arts = plain(articles if i == 0 else history.get(d.isoformat(), []))
        days.append((titles[i] if i == 0 else f"{titles[i]}, {date_label(d)}", arts))

    # В резервном режиме сырые новости в рейтинг месяца не идут, кроме пустой истории (локальный просмотр).
    month = month_top(history, today, backfill)
    if fallback and not month:
        month = month_top({today.isoformat(): articles}, today)
    month_title = f"Главное за {MONTHS_NOM[today.month - 1]}"

    page = render(days, month_title, month, fun_feed(history, today, articles), widgets(),
                  now.strftime("%d.%m.%Y %H:%M НСК"))
    OUTPUT_FILE.write_text(page, encoding="utf-8")
    print(f"Готово: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
