"""Опрос «Создайте свою ленту»: каталог тем, вопросы и страница survey.html.

Темы каталога составлены заранее и не требуют модерации. Новости по теме собираются, только когда её добавил хотя бы
один пользователь (см. load_catalog в news_portal.py): так расход нейросетей не растёт впустую.
"""
import json

import topic_check

# название: (правило отбора, запрос на русском, запрос на английском)
CATALOG = {
    # наука и технологии
    "Космос": ("Запуски, миссии и открытия, которые расширяют представления о Вселенной.", "космос миссия открытие", "space mission discovery"),
    "Роботы": ("Новые роботы и заметные прорывы робототехники.", "робот представили", "humanoid robot unveiled"),
    "Электромобили": ("Новые электромобили и технологии батарей.", "электромобиль новинка", "new electric car unveiled"),
    "Кибербезопасность": ("Крупные уязвимости и защита данных, которые касаются обычных людей. Без инструкций по взлому.", "защита данных уязвимость", "major security vulnerability patch"),
    "Медицина": ("Прорывы в лечении и диагностике, подтверждённые исследованиями. Без советов по лечению.", "учёные новый метод лечения", "medical breakthrough study"),
    "Физика и кванты": ("Открытия физики и квантовые технологии простым языком.", "физики открыли квантовый", "quantum physics breakthrough"),
    "Мозг и биология": ("Открытия о мозге, генах и живой природе.", "учёные мозг гены открытие", "neuroscience genetics discovery"),
    "Археология и история": ("Находки археологов и новое о прошлом.", "археологи нашли", "archaeologists discover"),
    "Экология": ("Заметные новости о климате, природе и технологиях её сохранения.", "экология природа технология", "climate nature breakthrough"),
    # большие темы: фразы точные, чтобы поиск находил именно их
    "Бизнес": ("Крупные сделки, компании, запуски и решения, которые меняют рынки.",
               '"крупная сделка" OR "купила компанию" OR "выручка компании" OR "российский бизнес"',
               '"acquisition deal" OR "merger agreement" OR "record revenue" OR "raises funding"'),
    "Экономика": ("Главные экономические показатели, решения и тенденции.",
                  '"экономика России" OR "мировая экономика" OR "ВВП" OR "инфляция"', '"global economy" OR "GDP growth" OR "inflation data"'),
    "Финансы": ("Крупные новости банков, рынков и денег. Без инвестиционных советов.",
                '"банки" OR "фондовый рынок" OR "ключевая ставка" OR "курс рубля"', '"banking industry" OR "financial markets" OR "central bank rate"'),
    "Наука": ("Крупные открытия и исследования во всех областях науки.",
              '"учёные открыли" OR "учёные обнаружили" OR "новое исследование учёных"', '"scientists discover" OR "breakthrough study"'),
    "Технологии": ("Заметные технологии и изобретения, меняющие повседневную жизнь.",
                   '"новая технология" OR "разработали технологию" OR "технологический прорыв"', '"new technology" OR "tech breakthrough"'),
    "Здоровье": ("Исследования о здоровье и долголетии. Без советов по лечению и рекламы.",
                 '"учёные о здоровье" OR "исследование здоровья" OR "долголетие"', '"health study" OR "longevity research"'),
    "Образование": ("Заметные изменения в школах, университетах и обучении.",
                    '"университеты" OR "школьное образование" OR "образовательная программа"', '"universities" OR "education system"'),
    "Спорт": ("Главные спортивные события, рекорды и победы.",
              '"чемпионат мира" OR "мировой рекорд" OR "финал турнира" OR "олимпийский чемпион"', '"world record" OR "championship final" OR "Olympic champion"'),
    "Культура": ("Крупные события культуры: выставки, премьеры, премии.",
                 '"премия в области культуры" OR "открылась выставка" OR "театральная премьера"', '"art exhibition opens" OR "cultural award"'),
    "Энергетика": ("Крупные проекты и технологии энергетики.",
                   '"электростанция" OR "энергетический проект" OR "энергетика будущего"', '"renewable energy" OR "power station" OR "energy storage"'),
    "Промышленность": ("Новые заводы, производства и крупные промышленные проекты.",
                       '"открыли завод" OR "запустили производство" OR "новый завод"', '"new factory" OR "manufacturing plant opens"'),
    "Строительство": ("Крупные стройки, знаковые здания и инфраструктура.",
                      '"масштабная стройка" OR "небоскрёб" OR "инфраструктурный проект"', '"megaproject" OR "skyscraper construction" OR "infrastructure project"'),
    "Транспорт": ("Новые маршруты, дороги, поезда и самолёты.",
                  '"новый маршрут" OR "скоростная магистраль" OR "новый самолёт" OR "метро открыли"', '"high-speed rail" OR "new airline route" OR "metro line opens"'),
    "Сельское хозяйство": ("Крупные проекты и технологии сельского хозяйства.",
                           '"сельское хозяйство" OR "агротехнологии" OR "урожай зерна"', '"agriculture technology" OR "crop harvest"'),
    # работа и деньги
    "Инвестиции": ("Крупные движения рынков и компаний. Без инвестиционных советов.", "биржа инвестиции рынок акций", "stock market record"),
    "Криптовалюты": ("Значимые события крипторынка. Без рекламы и призывов покупать.", "биткоин криптовалюта рынок", "bitcoin crypto market"),
    "Стартапы": ("Крупные раунды и необычные новые компании.", "стартап привлёк инвестиции", "startup raises funding round"),
    "Малый бизнес": ("Полезные новости для предпринимателя.", "малый бизнес предприниматели", "small business trends"),
    "Маркетинг": ("Заметные рекламные кампании и новые инструменты продвижения.", "маркетинг бренд кампания", "brand marketing campaign"),
    "Карьера": ("Изменения на рынке труда и новые профессии.", "рынок труда профессии", "future of work careers"),
    # экран и музыка
    "Сериалы": ("Премьеры и продления заметных сериалов.", "сериал премьера сезон", "series premiere new season"),
    "Аниме": ("Крупные аниме-премьеры и студии.", "аниме премьера", "anime premiere"),
    "Театр": ("Заметные премьеры и гастроли.", "театр премьера спектакль", "theatre premiere broadway"),
    "Электронная музыка": ("Релизы и фестивали электронной музыки.", "электронная музыка фестиваль альбом", "electronic music album festival"),
    "Хип-хоп": ("Крупные релизы хип-хопа.", "рэпер новый альбом", "hip hop new album"),
    "Рок": ("Релизы и туры рок-групп.", "рок-группа альбом тур", "rock band album tour"),
    "Классическая музыка": ("Премьеры и выдающиеся исполнители.", "классическая музыка концерт премьера", "classical music premiere"),
    "Виниловые пластинки": ("Переиздания, коллекции и аудиотехника.", "виниловые пластинки переиздание", "vinyl reissue record"),
    # спорт
    "Футбол": ("Главные матчи, трансферы и турниры.", "футбол трансфер финал", "football transfer champions league"),
    "Хоккей": ("КХЛ, НХЛ и крупные турниры.", "хоккей КХЛ НХЛ", "NHL hockey"),
    "Теннис": ("Турниры «Большого шлема» и лидеры рейтинга.", "теннис турнир финал", "tennis grand slam"),
    "Баскетбол": ("Главное из НБА и крупных турниров.", "баскетбол НБА", "NBA basketball"),
    "Формула-1": ("Гонки, команды и пилоты.", "Формула-1 гран-при", "Formula 1 grand prix"),
    "Единоборства": ("Главные бои и турниры.", "бокс UFC бой", "UFC boxing fight"),
    "Шахматы": ("Турниры и выдающиеся партии.", "шахматы турнир гроссмейстер", "chess tournament"),
    "Киберспорт": ("Крупные турниры и команды.", "киберспорт турнир", "esports tournament"),
    "Бег": ("Марафоны, рекорды и экипировка.", "марафон рекорд бег", "marathon record running"),
    "Велоспорт": ("Крупные гонки и новые велосипеды.", "велосипед гонка новинка", "cycling race new bike"),
    "Фитнес и йога": ("Исследования о тренировках и восстановлении.", "фитнес тренировки исследование", "fitness exercise study"),
    "Горы и лыжи": ("Горные лыжи, сноуборд и альпинизм.", "горные лыжи альпинизм курорт", "ski resort mountaineering"),
    "Серфинг": ("Турниры, волны и споты.", "серфинг соревнования", "surfing competition"),
    # эстетика
    "Архитектура": ("Знаковые здания и проекты.", "архитектура проект здание", "architecture new building"),
    "Интерьер": ("Красивые интерьеры и предметы.", "интерьер дизайн проект", "interior design project"),
    "Дизайн": ("Выдающиеся работы и тренды дизайна.", "дизайн проект премия", "design award project"),
    "Искусство": ("Выставки, музеи и аукционы.", "выставка музей искусство", "art exhibition auction"),
    "Фотография": ("Конкурсы, камеры и сильные снимки.", "фотография конкурс камера", "photography award camera"),
    "Мода": ("Показы и коллекции ведущих домов.", "мода показ коллекция", "fashion show collection"),
    "Часы": ("Новинки часовых домов.", "часы новинка мануфактура", "new watch release"),
    "Парфюмерия": ("Новые ароматы и дома.", "аромат парфюм новинка", "new fragrance launch"),
    "Яхты": ("Новые яхты и регаты.", "яхта регата новинка", "new yacht unveiled regatta"),
    "Мотоциклы": ("Новые модели мотоциклов.", "мотоцикл новинка", "new motorcycle unveiled"),
    # образ жизни
    "Путешествия": ("Новые маршруты, отели и места.", "путешествия открылся отель маршрут", "travel destinations new hotel"),
    "Рестораны": ("Открытия и награды заметных ресторанов.", "ресторан открытие шеф", "restaurant opening michelin"),
    "Кофе": ("Новости кофейной культуры.", "кофе кофейня обжарка", "coffee culture roaster"),
    "Кулинария": ("Интересные блюда и техники.", "кулинария шеф рецепт", "chef recipe food trend"),
    "Природа и кемпинг": ("Национальные парки и походы.", "национальный парк поход кемпинг", "national park hiking camping"),
    "Рыбалка": ("Снасти, места и трофеи.", "рыбалка улов", "fishing record catch"),
    "Сад и дача": ("Растения и участок без бытовщины.", "сад растения дача идеи", "gardening plants ideas"),
    "Домашние животные": ("Добрые и полезные новости о питомцах.", "питомцы собаки кошки исследование", "pets dogs cats study"),
    "Книги": ("Новые книги и литературные премии.", "книги новинка литературная премия", "new book release literary prize"),
    "Психология": ("Исследования о поведении и отношениях.", "психологи исследование", "psychology study"),
    "Сон и продуктивность": ("Исследования о сне, внимании и привычках.", "сон продуктивность исследование", "sleep productivity research"),
    "Здоровое питание": ("Исследования о питании без диет-рекламы.", "питание исследование учёные", "nutrition study"),
    "Воспитание детей": ("Исследования о развитии и обучении детей.", "развитие детей образование исследование", "parenting child development research"),
    # места
    "Санкт-Петербург": ("Крупные городские события, стройки, культура.", "Петербург открытие фестиваль проект", "Saint Petersburg culture museum"),
    "Сочи": ("Курорт: открытия и крупные события.", "Сочи открытие курорт фестиваль", "Sochi resort"),
    "Дубай": ("Крупные проекты и события Дубая.", "Дубай открытие проект", "Dubai opens new project"),
    "Япония": ("Технологии, культура и путешествия по Японии.", "Япония культура технологии", "Japan culture technology travel"),
}

# Темы, которые уже есть на сайте и тоже могут попасть в подборку
BUILTIN_POOL = ["Искусственный интеллект", "AI модели", "Кремниевая долина", "Гаджеты", "Apple", "Игры",
                "Игровая периферия", "Атомная энергетика", "Авто", "Кино", "Музыка", "Ютуб", "Хайп", "Планета",
                "Новосибирск", "Москва", "Бали", "Недвижимость", "Афиша"]

# чем добрать подборку, если ответов «да» было мало
POPULAR = ["Планета", "Космос", "Путешествия", "Дизайн", "Архитектура", "Книги", "Медицина", "Рестораны",
           "Хайп", "Искусственный интеллект", "Гаджеты", "Сериалы", "Археология и история", "Фотография",
           "Кино", "Стартапы", "Психология", "Роботы", "Искусство", "Природа и кемпинг", "Экология", "Мозг и биология",
           "Формула-1", "Интерьер", "Электромобили", "Кофе", "Ютуб", "AI модели", "Физика и кванты"]


def _opt(text, add=(), also=()):
    return {"t": text, "add": list(add), "also": list(also)}


def _yes(add, also=()):
    return [_opt("Да", add, also), _opt("Нет")]


QUESTIONS = [
    {"q": "Зачем вы открываете новости?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Быть в курсе технологий", ["Искусственный интеллект", "Гаджеты"], ["Роботы", "Кремниевая долина"]),
        _opt("Для работы и денег", ["Бизнес", "Инвестиции"], ["Стартапы", "Экономика"]),
        _opt("Отдохнуть и отвлечься", ["Кино", "Хайп"], ["Ютуб", "Путешествия"]),
        _opt("Узнавать новое о мире", ["Планета", "Космос"], ["Археология и история", "Мозг и биология"]),
        _opt("Что происходит в городах", ["Афиша"], ["Недвижимость", "Москва"])]},
    {"q": "Какие большие темы вам важны?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Бизнес", ["Бизнес"], ["Малый бизнес", "Стартапы"]), _opt("Экономика", ["Экономика"], ["Мировая экономика"]),
        _opt("Финансы", ["Финансы"], ["Инвестиции", "Личные финансы"]), _opt("Наука", ["Наука"], ["Наука простым языком"]),
        _opt("Технологии", ["Технологии"], ["Гаджеты"]), _opt("Здоровье", ["Здоровье"], ["Медицина"]),
        _opt("Образование", ["Образование"]), _opt("Спорт", ["Спорт"]), _opt("Культура", ["Культура"], ["Искусство"]),
        _opt("Энергетика", ["Энергетика"], ["Атомная энергетика"]), _opt("Промышленность", ["Промышленность"]),
        _opt("Стройки и города", ["Строительство"], ["Архитектура"]), _opt("Транспорт", ["Транспорт"]),
        _opt("Сельское хозяйство", ["Сельское хозяйство"])]},
    {"q": "Следите за искусственным интеллектом?", "options": _yes(["Искусственный интеллект"], ["AI модели", "Кремниевая долина", "Роботы"])},
    {"q": "Создаёте ли вы что-то сами: видео, дизайн, фото, музыку?", "options": _yes(["AI модели"], ["Дизайн", "Фотография"])},
    {"q": "Какая техника вам интересна?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Смартфоны и гаджеты", ["Гаджеты"]), _opt("Всё от Apple", ["Apple"]),
        _opt("Мыши, клавиатуры, наушники", ["Игровая периферия"]), _opt("Роботы", ["Роботы"]),
        _opt("Безопасность в интернете", ["Кибербезопасность"])]},
    {"q": "Вы интересуетесь машинами?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Новые автомобили", ["Авто"]), _opt("Электромобили", ["Электромобили"]),
        _opt("Мотоциклы", ["Мотоциклы"]), _opt("Гонки", ["Формула-1"])]},
    {"q": "Играете в видеоигры?", "options": [
        _opt("Да, регулярно", ["Игры", "Игровая периферия"]), _opt("Иногда", ["Игры"]),
        _opt("Больше смотрю турниры", ["Киберспорт"], ["Игры"]), _opt("Нет")]},
    {"q": "Что вы смотрите по вечерам?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Фильмы", ["Кино"]), _opt("Сериалы", ["Сериалы"]), _opt("Ютуб", ["Ютуб"]), _opt("Аниме", ["Аниме"]),
        _opt("Хожу в театр", ["Театр"], ["Афиша"])]},
    {"q": "Какую музыку вы слушаете?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Главные хиты", ["Музыка"]), _opt("Электронную", ["Электронная музыка"], ["Музыка"]),
        _opt("Хип-хоп", ["Хип-хоп"]), _opt("Рок", ["Рок"]), _opt("Классику", ["Классическая музыка"]),
        _opt("Собираю пластинки", ["Виниловые пластинки"])]},
    {"q": "За каким спортом следите?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Футбол", ["Футбол"]), _opt("Хоккей", ["Хоккей"]), _opt("Теннис", ["Теннис"]),
        _opt("Баскетбол", ["Баскетбол"]), _opt("Единоборства", ["Единоборства"]), _opt("Шахматы", ["Шахматы"])]},
    {"q": "А сами чем занимаетесь?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Бег", ["Бег"]), _opt("Велосипед", ["Велоспорт"]), _opt("Зал или йога", ["Фитнес и йога"]),
        _opt("Горы и лыжи", ["Горы и лыжи"]), _opt("Серфинг и вода", ["Серфинг"], ["Яхты"])]},
    {"q": "Что вам важно в деньгах и работе?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Инвестиции", ["Инвестиции"]), _opt("Криптовалюты", ["Криптовалюты"]), _opt("Стартапы", ["Стартапы"], ["Кремниевая долина"]),
        _opt("Своё дело", ["Бизнес", "Малый бизнес"], ["Маркетинг"]), _opt("Карьерный рост", ["Карьера"]),
        _opt("Недвижимость", ["Недвижимость"])]},
    {"q": "Какая наука вас увлекает?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Космос", ["Космос"]), _opt("Медицина", ["Медицина"]), _opt("Физика и энергия", ["Физика и кванты", "Атомная энергетика"]),
        _opt("Мозг и живая природа", ["Мозг и биология"], ["Экология"]), _opt("Прошлое человечества", ["Археология и история"])]},
    {"q": "Какая красота вас притягивает?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Архитектура", ["Архитектура"]), _opt("Интерьеры", ["Интерьер"]), _opt("Дизайн и фото", ["Дизайн", "Фотография"]),
        _opt("Искусство", ["Искусство"]), _opt("Мода", ["Мода"]), _opt("Часы и ароматы", ["Часы", "Парфюмерия"])]},
    {"q": "Как вы любите проводить выходные?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Путешествия", ["Путешествия"]), _opt("Рестораны и кофе", ["Рестораны", "Кофе"]), _opt("Готовлю дома", ["Кулинария"]),
        _opt("Природа и рыбалка", ["Природа и кемпинг", "Рыбалка"]), _opt("Дача и сад", ["Сад и дача"]),
        _opt("Концерты и выставки", ["Афиша"], ["Искусство"])]},
    {"q": "Что читаете для себя?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Книги", ["Книги"]), _opt("Про психологию", ["Психология"]), _opt("Про сон и продуктивность", ["Сон и продуктивность"]),
        _opt("Про питание", ["Здоровое питание"])]},
    {"q": "Кто есть у вас дома?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Дети", ["Воспитание детей"]), _opt("Питомцы", ["Домашние животные"])]},
    {"q": "Какие места вам небезразличны?", "hint": "Можно выбрать несколько", "many": True, "options": [
        _opt("Москва", ["Москва"]), _opt("Санкт-Петербург", ["Санкт-Петербург"]), _opt("Новосибирск", ["Новосибирск"]),
        _opt("Сочи", ["Сочи"]), _opt("Дубай", ["Дубай"]), _opt("Бали", ["Бали"]), _opt("Япония", ["Япония"])]},
    {"q": "Хотите видеть то, о чём сейчас говорит весь мир?", "options": _yes(["Планета", "Хайп"])},
]

# Кнопка «Ещё»: для каждого вопроса порции по 3–7 вариантов (не больше 10 порций).
# Вариант = тема каталога «название=английский запрос»; русский запрос — само название плюс уточнение из первой строки.
MORE = {
    "Зачем вы открываете новости?": ("главное", [
        "Изобретения=new invention; Добрые новости=good news uplifting; Рекорды=world record",
        "Открытия недели=scientific discovery this week; Тренды=consumer trends; Люди и истории=inspiring people stories",
        "Технологии будущего=future technology; Наука простым языком=science explained; Большие стройки=megaproject construction",
        "Знаменитости=celebrity news; Королевские семьи=royal family; Награды и премии=awards ceremony winner",
        "Полезные сервисы=useful new app; Законы для жизни=consumer rights; Безопасные покупки=consumer product recall",
        "Необычные профессии=unusual jobs; Выдающиеся женщины=women achievements; Молодые таланты=young talent prodigy",
        "Благотворительность=charity donation; Волонтёры=volunteers community; Спасение животных=animal rescue"]),
    "Какая техника вам интересна?": ("новинка", [
        "Ноутбуки=new laptop; Телевизоры=new TV; Умный дом=smart home; Фотоаппараты=new camera",
        "Наушники=new headphones; Умные часы=smartwatch launch; Планшеты=new tablet; VR и AR=VR AR headset",
        "Дроны=new drone; Электросамокаты=electric scooter; Бытовая техника=home appliance innovation",
        "Процессоры и чипы=new chip processor; Видеокарты=new graphics card; 3D-печать=3D printing",
        "Google Pixel=Google Pixel; Samsung Galaxy=Samsung Galaxy; Xiaomi=Xiaomi new; Huawei=Huawei new device",
        "Умные очки=smart glasses; Электронные книги=e-reader; Складные смартфоны=foldable phone",
        "Колонки и аудио=speaker hi-fi audio; Проекторы=home projector; Игровые консоли=game console",
        "Роботы-пылесосы=robot vacuum; Кофемашины=coffee machine; Климатическая техника=air purifier air conditioner",
        "Зарядки и батареи=battery charging technology; Мониторы=new monitor display; Микрофоны и свет=creator microphone lighting",
        "Ретротехника=retro computers; Гаджеты для спорта=fitness gadget; Гаджеты для путешествий=travel gadget"]),
    "Вы интересуетесь машинами?": ("новости", [
        "Суперкары=supercar unveiled; Внедорожники=new SUV off-road; Классические авто=classic car auction",
        "Китайские автомобили=Chinese car brand new model; Беспилотные авто=self-driving car; Тюнинг=car tuning",
        "Ралли=WRC rally; MotoGP=MotoGP race; Кемперы=camper van motorhome",
        "Porsche=Porsche new; BMW=BMW new model; Mercedes-Benz=Mercedes-Benz new model; Tesla=Tesla new",
        "Audi=Audi new model; Lexus=Lexus new; Toyota=Toyota new model; Volvo=Volvo new",
        "Ferrari=Ferrari new; Lamborghini=Lamborghini new; Rolls-Royce=Rolls-Royce car; Bugatti=Bugatti",
        "Российские автомобили=Russian car Lada; Корейские автомобили=Hyundai Kia Genesis new; Японская классика=JDM classic",
        "Пикапы=new pickup truck; Грузовики=electric truck; Автобусы=new bus electric",
        "Автодизайн=car design concept; Автовыставки=auto show; Ретромобили=vintage car restoration",
        "24 часа Ле-Мана=24 Hours of Le Mans WEC; Дрифт=drifting championship; Картинг=karting; NASCAR=NASCAR"]),
    "Что вы смотрите по вечерам?": ("премьера", [
        "Документальное кино=documentary film; Мультфильмы=animated movie; Кинофестивали=film festival award",
        "Российское кино=Russian film premiere; Корейские дорамы=K-drama; Стендап=stand-up comedy special",
        "Netflix=Netflix new release; Marvel=Marvel Studios; Звёздные войны=Star Wars; Фантастика=sci-fi movie",
        "Балет=ballet premiere; Опера=opera premiere; Мюзиклы=musical premiere",
        "Оскар=Oscars; Каннский фестиваль=Cannes film festival; Золотой глобус=Golden Globes; Венецианский фестиваль=Venice film festival",
        "HBO=HBO series; Disney=Disney movie; Pixar=Pixar; Studio Ghibli=Studio Ghibli",
        "DC и Бэтмен=DC Batman movie; Гарри Поттер=Harry Potter series; Властелин колец=Lord of the Rings; Джеймс Бонд=James Bond film",
        "Триллеры=thriller movie; Комедии=comedy film; Исторические фильмы=historical drama film; Мистика=mystery supernatural series",
        "Авторское кино=arthouse film; Короткий метр=short film award; Классика кино=classic film restoration",
        "Шоу и конкурсы=talent show TV; Подкасты=podcast; Стриминг=streaming platform; Видеоэссе=video essay"]),
    "Какую музыку вы слушаете?": ("альбом концерт", [
        "Поп-музыка=pop album release; Инди=indie music album; Джаз=jazz album; Метал=metal band album",
        "K-pop=K-pop comeback; R&B и соул=R&B soul album; Русский рок=Russian rock band; Музыка из кино=film soundtrack",
        "Музыкальные фестивали=music festival lineup; Музыкальные инструменты=new musical instrument; Диджеинг=DJ gear",
        "Блюз=blues album; Фолк=folk music album; Эмбиент=ambient album",
        "Техно=techno music; Хаус=house music; Драм-н-бейс=drum and bass; Транс=trance music",
        "Альтернатива=alternative rock album; Панк=punk rock band; Постпанк=post-punk; Шугейз=shoegaze",
        "Русский рэп=Russian rapper; Русская поп-музыка=Russian pop singer; Инди на русском=Russian indie band",
        "Латино=latin music reggaeton; Афробит=afrobeats; Регги=reggae; Кантри=country music album",
        "Лоу-фай=lo-fi music; Саундтреки игр=video game soundtrack; Неоклассика=neoclassical composer; Хоровая музыка=choir concert",
        "Грэмми=Grammy awards; Евровидение=Eurovision; Музыкальные чарты=Billboard chart record"]),
    "За каким спортом следите?": ("турнир", [
        "Волейбол=volleyball tournament; Биатлон=biathlon world cup; Фигурное катание=figure skating; Гандбол=handball",
        "Лёгкая атлетика=athletics championship; Плавание=swimming championship; Гимнастика=gymnastics championship",
        "Гольф=golf tournament; Падел=padel; Настольный теннис=table tennis; Бадминтон=badminton",
        "Регби=rugby; Бейсбол=MLB baseball; Американский футбол=NFL",
        "Лыжные гонки=cross-country skiing; Конный спорт=equestrian; Парусный спорт=sailing race",
        "Дартс=darts championship; Снукер=snooker; Бильярд=billiards tournament",
        "Лига чемпионов=Champions League; РПЛ=Russian Premier League football; Английская премьер-лига=Premier League; Ла Лига=La Liga",
        "НХЛ=NHL; НБА=NBA; UFC=UFC; Бокс=boxing title fight",
        "Олимпийские игры=Olympic Games; Чемпионат мира по футболу=FIFA World Cup; Паралимпийский спорт=Paralympic",
        "Горнолыжный спорт=alpine skiing World Cup; Прыжки с трамплина=ski jumping; Сноубординг=snowboarding World Cup; Бобслей и сани=bobsleigh luge"]),
    "А сами чем занимаетесь?": ("новости", [
        "Плавание на открытой воде=open water swimming; Триатлон=triathlon; Трейлраннинг=trail running",
        "Скалолазание=climbing; Скейтбординг=skateboarding; Сноуборд=snowboard; Коньки=ice skating",
        "Танцы=dance; Бокс для себя=boxing fitness; Пилатес=pilates; Гиревой спорт=strength training",
        "Дайвинг=scuba diving; Сапсёрфинг=stand up paddleboarding; Кайтсёрфинг=kitesurfing",
        "Мототуризм=motorcycle touring; Альпинизм=mountaineering expedition; Охота за полярным сиянием=aurora forecast",
        "Марафоны=marathon; Ходьба и хайкинг=walking hiking health; Горный велосипед=mountain bike; Самокат и ролики=inline skating scooter",
        "Йога=yoga; Растяжка=stretching mobility study; Калистеника=calisthenics; CrossFit=CrossFit Games",
        "Теннис для себя=recreational tennis; Гольф для себя=golf equipment; Футбол во дворе=grassroots football",
        "Парусные прогулки=sailing cruise; Каякинг=kayaking; Вейкбординг=wakeboarding; Фридайвинг=freediving record",
        "Парашютный спорт=skydiving; Параплан=paragliding; Воздушные шары=hot air balloon"]),
    "Что вам важно в деньгах и работе?": ("рынок", [
        "Личные финансы=personal finance; Налоги и вычеты=tax changes; Банки и карты=banking fintech",
        "Нефть и газ=oil gas market; Золото=gold price; IPO=IPO listing",
        "Удалённая работа=remote work; Фриланс=freelance economy; Менеджмент=management leadership",
        "E-commerce=e-commerce marketplace; Франшизы=franchise business; Продажи=sales strategy",
        "IT-индустрия=tech industry jobs; Логистика=logistics industry; Ритейл=retail industry",
        "Технологические компании=big tech company; Крупные сделки=merger acquisition; Венчурный рынок=venture capital",
        "Акции США=US stocks S&P 500; Российские акции=Moscow exchange stocks; Облигации=bond market; Дивиденды=dividend",
        "Экономика Китая=China economy; Мировая экономика=global economy; Валюты=currency exchange rate",
        "Дизайн-карьера=design jobs industry; Программирование=programming languages; Работа с ИИ=AI at work productivity",
        "Ресторанный бизнес=restaurant business; Гостиничный бизнес=hotel industry; Стройка и девелопмент=real estate development"]),
    "Какая наука вас увлекает?": ("учёные открытие", [
        "Астрономия=astronomy telescope; Марс=Mars mission; Луна=Moon mission",
        "Океан=deep sea discovery; Палеонтология=dinosaur fossil; Вулканы и Земля=volcano geology",
        "Химия и материалы=new material chemistry; Математика=mathematics breakthrough; Генетика=genetics CRISPR",
        "Животный мир=wildlife animals discovery; Арктика и Антарктика=Antarctic Arctic research; Лингвистика=linguistics language",
        "Чёрные дыры=black hole; Экзопланеты=exoplanet; Телескоп Джеймса Уэбба=James Webb telescope; Астероиды=asteroid mission",
        "Долголетие=longevity research; Вакцины и вирусы=vaccine research; Нейроинтерфейсы=brain computer interface",
        "Термоядерный синтез=nuclear fusion; Солнечная энергия=solar energy breakthrough; Водород=hydrogen energy; Батареи будущего=battery breakthrough",
        "Эволюция=evolution fossil study; Динозавры=dinosaur discovery; Древние люди=ancient humans Neanderthal",
        "Погода и климат=extreme weather climate; Леса и растения=forest plants study; Птицы=birds study; Насекомые=insects study",
        "Социология=sociology study; Экономические исследования=economics research study; Нобелевская премия=Nobel Prize"]),
    "Какая красота вас притягивает?": ("выставка новинка", [
        "Уличное искусство=street art mural; Скульптура=sculpture installation; Керамика=ceramics craft",
        "Ювелирные изделия=high jewelry collection; Кроссовки=sneaker release; Красота и уход=beauty skincare launch",
        "Типографика=typography design; Иллюстрация=illustration art; Ландшафтный дизайн=landscape architecture",
        "Антиквариат=antiques auction; Музеи=museum opening; Коллекционирование=collectibles auction",
        "Сумки и аксессуары=luxury handbag; Очки=eyewear collection; Уличная мода=streetwear; Свадебная мода=bridal fashion",
        "Chanel=Chanel; Dior=Dior; Gucci=Gucci; Louis Vuitton=Louis Vuitton",
        "Мебель=furniture design; Свет и лампы=lighting design; Посуда=tableware design; Текстиль=textile design",
        "Современное искусство=contemporary art; Импрессионисты=impressionist painting; Цифровое искусство=digital art; Стекло=glass art",
        "Дворцы и усадьбы=palace restoration; Небоскрёбы=skyscraper; Частные дома=private house architecture; Сады мира=famous garden",
        "Макияж=makeup launch; Причёски=hair trends; Татуировки=tattoo art"]),
    "Как вы любите проводить выходные?": ("идеи новости", [
        "Настольные игры=board games; Квесты и парки=theme park new attraction; Гастрофестивали=food festival",
        "Выпечка и десерты=pastry dessert chef; Чай=tea culture; Гриль и барбекю=barbecue grilling",
        "Рукоделие=knitting crafts; Ремонт своими руками=DIY home renovation; Модели и конструкторы=LEGO new set",
        "Пешие маршруты=hiking trail; Круизы=cruise travel; Железные дороги=train travel",
        "Зоопарки=zoo newborn; Ботанические сады=botanical garden; Ярмарки и рынки=market fair",
        "Бани и спа=spa wellness; Глэмпинг=glamping; Загородные отели=country hotel; Термальные источники=hot springs",
        "Аквапарки=water park; Парки развлечений=amusement park; Цирк=circus show; Планетарии=planetarium",
        "Букинистика=rare books; Блошиные рынки=flea market vintage; Аукционы=auction record",
        "Фотопрогулки=photo walk city; Экскурсии=walking tour; Замки=castle; Маяки=lighthouse",
        "Пикники=picnic park; Наблюдение за звёздами=stargazing meteor shower; Грибы и ягоды=mushroom foraging"]),
    "Что читаете для себя?": ("новое", [
        "Фантастика и фэнтези=fantasy sci-fi book; Детективы=crime novel; Комиксы и манга=comics manga",
        "Нон-фикшн=nonfiction book; Биографии=biography book; Поэзия=poetry prize",
        "Иностранные языки=language learning; Онлайн-образование=online education; Философия=philosophy",
        "Саморазвитие=self improvement research; Осознанность=mindfulness meditation study; Этикет и общение=communication skills",
        "Букеровская премия=Booker Prize; Русская литература=Russian literature; Скандинавские детективы=Nordic noir; Романы=new novel",
        "Бизнес-книги=business book; Научпоп=popular science book; Мемуары=memoir; Детские книги=children's book",
        "Привычки=habits study; Память и внимание=memory attention study; Мотивация=motivation research; Стресс=stress research",
        "Английский язык=learning English; Китайский язык=learning Chinese; Университеты=university ranking; Школы будущего=education innovation"]),
    "Кто есть у вас дома?": ("советы исследование", [
        "Собаки=dogs; Кошки=cats; Аквариум=aquarium fish; Комнатные растения=houseplants",
        "Подростки=teenagers research; Малыши=baby development research; Пожилые родители=healthy aging research",
        "Птицы дома=pet birds; Грызуны и кролики=pet rabbits hamsters; Рептилии=pet reptiles",
        "Игрушки=new toys; Детское здоровье=children health study; Семейные поездки=family travel; Детские развивающие игры=educational games",
        "Породы собак=dog breeds; Породы кошек=cat breeds; Дрессировка=dog training; Приюты для животных=animal shelter",
        "Лошади=horses; Необычные питомцы=exotic pets; Пчёлы и пасека=beekeeping"]),
    "Какие места вам небезразличны?": ("город открытие", [
        "Казань=Kazan; Екатеринбург=Yekaterinburg; Нижний Новгород=Nizhny Novgorod; Красноярск=Krasnoyarsk",
        "Калининград=Kaliningrad; Владивосток=Vladivostok; Алтай=Altai mountains; Байкал=Lake Baikal",
        "Краснодар=Krasnodar; Самара=Samara Russia; Омск=Omsk; Томск=Tomsk; Тюмень=Tyumen",
        "Уфа=Ufa; Пермь=Perm Russia; Воронеж=Voronezh; Ростов-на-Дону=Rostov-on-Don; Иркутск=Irkutsk",
        "Камчатка=Kamchatka; Карелия=Karelia; Мурманск=Murmansk; Ярославль=Yaroslavl",
        "Таиланд=Thailand travel; Вьетнам=Vietnam travel; Турция=Turkey travel; Египет=Egypt travel; Мальдивы=Maldives",
        "Грузия=Georgia Tbilisi travel; Армения=Armenia Yerevan; Казахстан=Kazakhstan; Узбекистан=Uzbekistan travel",
        "Китай=China travel culture; Южная Корея=South Korea culture; Сингапур=Singapore; Индия=India travel culture",
        "Италия=Italy travel culture; Франция=France travel culture; Испания=Spain travel culture; Швейцария=Switzerland",
        "Лондон=London new opening; Нью-Йорк=New York City opening; Стамбул=Istanbul; Австралия=Australia travel"]),
}


# Вопросы, у которых варианты — сразу темы: первая порция видна сразу, остальные открывает «Ещё»
TOPIC_QUESTIONS = [
    ("О каких компаниях хотите узнавать первым?", "новости", [
        "Google=Google; Microsoft=Microsoft; Samsung=Samsung; OpenAI=OpenAI; Яндекс=Yandex",
        "Tesla=Tesla new; SpaceX=SpaceX; NVIDIA=NVIDIA; Amazon=Amazon company",
        "Сбер=Sber; Т-Банк=T-Bank Russia; Ozon=Ozon marketplace; Wildberries=Wildberries",
        "Sony=Sony; Nintendo=Nintendo; Xiaomi=Xiaomi new; Huawei=Huawei new device",
        "IKEA=IKEA; LEGO=LEGO new set; Nike=Nike; Adidas=Adidas",
        "Airbus=Airbus; Boeing=Boeing; Росатом=Rosatom; Роскосмос=Roscosmos",
        "Netflix=Netflix new release; Spotify=Spotify; Telegram=Telegram app; YouTube=YouTube platform"]),
    ("Какие истории вас цепляют?", "история", [
        "Научные загадки=scientific mystery; Клады и находки=treasure found; Невероятные спасения=incredible rescue; Рекорды Гиннесса=Guinness World Record",
        "Экспедиции=expedition explorers; Затонувшие корабли=shipwreck discovery; Заброшенные места=abandoned places",
        "Истории успеха=success story founder; Второй шанс=life changing story; Долгожители=oldest person centenarian",
        "Тайны искусства=lost painting found; Старинные карты=ancient map manuscript; Легенды и мифы=myth legend study",
        "Необычные законы=unusual law; Странные находки=strange discovery; Удивительные совпадения=amazing coincidence",
        "Животные-герои=hero dog animal; Дружба людей и животных=human animal friendship; Редкие животные=rare animal spotted"]),
    ("Что любите пробовать?", "вкус новинка", [
        "Шоколад=chocolate; Сыр=cheese award; Выпечка=bakery bread; Мороженое=ice cream; Уличная еда=street food",
        "Итальянская кухня=Italian cuisine; Японская кухня=Japanese cuisine sushi; Грузинская кухня=Georgian cuisine; Французская кухня=French cuisine",
        "Азиатская кухня=Asian cuisine; Мексиканская кухня=Mexican cuisine; Русская кухня=Russian cuisine; Индийская кухня=Indian cuisine",
        "Мишленовские рестораны=Michelin star restaurant; Знаменитые шефы=celebrity chef; Молекулярная кухня=molecular gastronomy",
        "Веганская еда=vegan food; Морепродукты=seafood; Бургеры=burger; Пицца=pizza championship",
        "Матча=matcha; Специи=spices; Мёд=honey; Оливковое масло=olive oil"]),
    ("Какое будущее вам интересно?", "технологии будущего", [
        "Города будущего=future city; Полёты на Марс=Mars mission crew; Роботы-помощники=home robot assistant; Летающие такси=flying taxi eVTOL",
        "Продление жизни=longevity research; Искусственные органы=artificial organ; Экзоскелеты=exoskeleton; Бионические протезы=bionic prosthesis",
        "Квантовые компьютеры=quantum computer; Нейросети в медицине=AI medicine diagnosis; Цифровые двойники=digital twin",
        "Чистая энергия=clean energy breakthrough; Искусственное мясо=cultivated meat; Вертикальные фермы=vertical farming; Переработка пластика=plastic recycling technology",
        "Космический туризм=space tourism; Лунная база=lunar base; Спутниковый интернет=satellite internet",
        "Умная одежда=smart clothing; Голограммы=hologram display; Дома из 3D-принтера=3D printed house"]),
    ("Какая эпоха вам ближе?", "история находка", [
        "Древний Египет=ancient Egypt discovery; Древний Рим=ancient Rome discovery; Средневековье=medieval discovery; Викинги=Viking discovery",
        "Древняя Греция=ancient Greece discovery; Майя и ацтеки=Maya Aztec discovery; Древний Китай=ancient China archaeology",
        "Эпоха Возрождения=Renaissance art discovery; Российская империя=Russian Empire history; Эпоха открытий=age of exploration",
        "Советская эстетика=Soviet design architecture; Ретро 80-х=1980s nostalgia; Девяностые=1990s nostalgia; Двухтысячные=Y2K nostalgia",
        "Каменный век=Stone Age discovery; Золото скифов=Scythian gold; Шёлковый путь=Silk Road archaeology"]),
    ("Какой транспорт вас восхищает?", "новинка", [
        "Авиация=aviation new aircraft; Скоростные поезда=high-speed train; Корабли=new ship; Метро мира=metro opening",
        "Круизные лайнеры=new cruise ship; Частные самолёты=private jet; Вертолёты=helicopter new",
        "Парусники=tall ship; Подводные аппараты=submersible; Суда на подводных крыльях=hydrofoil boat",
        "Авиакомпании=airline new route; Аэропорты=new airport terminal; Мосты и тоннели=bridge tunnel opening",
        "Электробайки=electric bike; Мопеды и скутеры=scooter moped new; Снегоходы=snowmobile"]),
]


def _topic_questions():
    ready = []
    for question, hint, batches in TOPIC_QUESTIONS:
        MORE[question] = (hint, batches)
        names = [item.split("=")[0] for item in batches[0].split("; ")]
        ready.append({"q": question, "hint": "Можно выбрать несколько", "many": True,
                      "options": [_opt(name, [name]) for name in names]})
    return ready


_ready = _topic_questions()
# новые вопросы идут вперемешку с прежними, чтобы опрос не казался однообразным
for _place, _item in zip((4, 8, 12, 16, 19, 21), _ready):
    QUESTIONS.insert(_place, _item)


def _more():
    """Разбирает MORE: добавляет темы в каталог и возвращает порции названий по вопросам."""
    result = {}
    for question, (hint, batches) in MORE.items():
        result[question] = []
        for batch in batches:
            names = []
            for item in batch.split("; "):
                name, en = item.split("=")
                CATALOG.setdefault(name, (f"Главные и интересные новости по теме «{name}».", f"{name} {hint}", en))
                names.append(name)
            result[question].append(names)
    return result


EXTRA = _more()
for _question in QUESTIONS:
    _shown = {_o["t"] for _o in _question["options"]}  # первая порция новых вопросов уже показана
    _question["more"] = [_b for _b in EXTRA.get(_question["q"], []) if not _shown & set(_b)][:10]

MAX_PICK = 15  # столько тем из подборки можно добавить за раз: бесплатные лимиты нейросетей общие для всех


def category(name, news_query):
    """Описание темы каталога в том же виде, что и обычные категории сайта."""
    brief, ru, en = CATALOG[name]
    return {"brief": brief + " Значимость оценивай в масштабе темы. Рекламу, политику и происшествия не брать.",
            "feeds": [("Google News", news_query(ru, "ru"), None), ("Google News", news_query(en, "en"), None)],
            "hours": 96, "window": True, "per_feed": 12, "catalog": True}


def render(font_src, logo_src, supabase_url, supabase_key, site=(), own=(), means=None):
    config = json.dumps({"url": supabase_url, "key": supabase_key, "questions": QUESTIONS, "popular": POPULAR,
                         "max": MAX_PICK,
                         "site": list(site), "own": list(own), "catalog": list(CATALOG), "means": means or {}}, ensure_ascii=False).replace("</", "<\\/")
    font = (f'@font-face {{ font-family: "Coolvetica"; src: url({font_src}) format("truetype"); font-weight: 100 900; '
            f'font-display: block; }}') if font_src else ""
    logo = f'<img src="{logo_src}" alt="вкурсе.">' if logo_src else "вкурсе."
    return (PAGE.replace("__CHECK_CSS__", topic_check.CSS).replace("__CHECK_JS__", topic_check.JS).replace("__FONT__", font).replace("__LOGO__", logo)
            .replace("__COUNT__", str(len(QUESTIONS))).replace("__CONFIG__", config))


PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:; connect-src https://hlmmxkczocqwfmvlpcfi.supabase.co; base-uri 'none'; form-action 'none'">
<title>вкурсе.: создайте свою ленту</title>
<style>
  __FONT__
  * { box-sizing: border-box; font-family: "Coolvetica", -apple-system, sans-serif; }
  body { margin: 0; background: #fff; color: #000; -webkit-font-smoothing: antialiased; min-height: 100vh;
    min-height: 100dvh; display: flex; flex-direction: column; }
  /* первый экран — целиком по центру окна; вопросы — по центру под логотипом */
  body.intro, body.quizzing { justify-content: center; }
  body.intro header, body.quizzing header { padding-top: 24px; }
  body.quizzing main { padding-bottom: 48px; }
  header { display: flex; justify-content: center; padding: 40px 16px 0; position: relative; z-index: 2; }
  header a { color: #000; text-decoration: none; font-size: 32px; font-weight: 800; }
  header img { display: block; height: 46px; }
  main { position: relative; z-index: 2; width: 100%; max-width: 1100px; margin: 0 auto; padding: 56px 20px 180px; text-align: center; }
  [hidden] { display: none !important; }
  __CHECK_CSS__
  .step { animation: rise .9s cubic-bezier(.16,1,.3,1) both; }
  @keyframes rise { from { opacity: 0; transform: translateY(-14px); } to { opacity: 1; transform: none; } }
  h1 { font-size: 44px; line-height: 1.08; font-weight: 800; margin: 0 auto 18px; max-width: 760px; }
  .lead { font-size: 19px; line-height: 1.45; color: #555; max-width: 560px; margin: 0 auto 36px; }
  .small { font-size: 13px; color: #A8A8A8; margin-top: 16px; }
  .black { border: 0; border-radius: 999px; background: #000; color: #fff; font-size: 20px; font-weight: 600;
    padding: 19px 44px; cursor: pointer; transition: transform .45s cubic-bezier(.16,1,.3,1), opacity .45s ease; }
  .black:hover { transform: translateY(-2px); }
  .black:disabled { opacity: .35; cursor: default; transform: none; }
  .link { border: 0; background: transparent; color: #8A8A8A; font-size: 16px; font-weight: 600; cursor: pointer; padding: 10px 14px; }
  .link:hover { color: #000; }
  .track { max-width: 420px; height: 4px; margin: 0 auto 10px; border-radius: 4px; background: #EFEFEF; overflow: hidden; }
  .track i { display: block; height: 100%; background: #000; transition: width .9s cubic-bezier(.16,1,.3,1); }
  .num { font-size: 13px; color: #A8A8A8; margin-bottom: 40px; }
  .hint { font-size: 14px; color: #A8A8A8; margin: 0; }
  .options { display: flex; flex-wrap: wrap; justify-content: center; gap: 14px; max-width: 820px; margin: 36px auto 48px; }
  .opt { border: 1.5px solid #D7D7D7; border-radius: 999px; background: #fff; color: #000; font-size: 19px; font-weight: 600;
    padding: 18px 30px; cursor: pointer; transition: background .45s ease, color .45s ease, border-color .45s ease; }
  .opt:hover { border-color: #7D7D7D; }
  .opt.extra { border-style: dashed; color: #6E6E6E; }
  .opt.fresh { animation: rise .9s cubic-bezier(.16,1,.3,1) both; animation-delay: calc(var(--i) * 90ms); }
  .opt.on { background: #000; border-color: #000; color: #fff; }
  .nav { display: flex; justify-content: center; align-items: center; gap: 10px; flex-wrap: wrap; }

  /* страница ленты: белый фон, деликатные заголовки по центру, тонкие линии и серые рамки, как на главной */
  #result { max-width: 860px; margin: 0 auto; zoom: 1.12; }
  .bar > * { zoom: 1.1; }
  #result h1 { font-size: 32px; font-weight: 700; margin-bottom: 8px; }
  #result .lead { color: #9A9A9A; font-size: 14px; margin-bottom: 6px; }
  .redo { display: inline-flex; align-items: center; gap: 9px; border: 0; background: transparent; color: #000; font: inherit;
    font-size: 13px; font-weight: 600; padding: 8px 6px; cursor: pointer; }
  .redo svg { width: 15px; height: 15px; fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round;
    transition: transform .6s cubic-bezier(.16,1,.3,1); }
  .redo:hover svg, .redo:focus-visible svg { transform: rotate(120deg); }
  .block { margin-top: 104px; }
  #block-mine { margin-top: 56px; }
  .group { margin: 0 0 10px; font-size: 18px; font-weight: 700; }
  .hint-line { font-size: 12px; line-height: 1.6; color: #9A9A9A; max-width: 460px; margin: 0 auto; }
  .list { margin-top: 32px; text-align: left; border-top: 1px solid #ECECEC; }
  .item { display: grid; grid-template-columns: 220px minmax(0, 1fr); column-gap: 40px; padding: 34px 0; border-bottom: 1px solid #ECECEC;
    animation: arrive .7s cubic-bezier(.16,1,.3,1) backwards; animation-delay: calc(min(var(--i, 0), 30) * 16ms); }
  .title { font-size: 15px; font-weight: 700; line-height: 1.5; overflow-wrap: anywhere; }
  .x { display: inline-block; vertical-align: top; margin-left: 6px; height: 24px; min-width: 24px; border: 0; border-radius: 999px; background: transparent; color: #B5B5B5;
    font: inherit; font-size: 17px; line-height: 1; padding: 0; cursor: pointer; transition: background .3s ease, color .3s ease; }
  .x:hover { background: #000; color: #fff; }
  .x.sure { background: #000; color: #fff; font-size: 12px; font-weight: 600; padding: 0 11px; }
  .status { font-size: 11.5px; line-height: 1.5; color: rgba(0,0,0,.4); margin-top: 6px; }
  .status:empty { display: none; }
  .means { font-size: 11.5px; line-height: 1.5; color: #555; margin-top: 8px; }
  #own-check { max-width: 440px; margin: 14px auto 0; }
  .about { max-width: 520px; margin: 18px auto 14px; font-size: 16px; line-height: 1.55; }
  .about p { margin: 0 0 12px; }
  .about .about-head { font-size: 11.5px; color: #A8A8A8; margin-bottom: 6px; }
  .about .about-top { font-weight: 700; }
  .about-row { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 8px; }
  .about-row button { border: 1px solid #000; border-radius: 999px; background: #fff; color: #000; font: inherit; font-size: 12px; font-weight: 600; padding: 7px 15px; cursor: pointer; }
  .about-row button.on { background: #000; color: #fff; }
  .about-row button.quiet { border: 0; color: #8A8A8A; padding: 7px 4px; }
  .about textarea { box-sizing: border-box; width: 100%; margin: 0 0 10px; padding: 12px 16px; border: 1px solid #D7D7D7; border-radius: 18px; font: inherit; font-size: 13px; resize: vertical; }
  .check-row { grid-column: 1 / -1; width: 100%; max-width: 520px; margin: 0 auto; }
  .check-row:not(:empty) { padding-top: 22px; }
  .ask { margin-top: 14px; font-size: 12px; line-height: 1.4; font-weight: 700; }
  .ask b { display: block; font-weight: 700; color: transparent; -webkit-background-clip: text; background-clip: text;
    background-image: linear-gradient(90deg, #E69A00, #F2704A 50%, #D958B8); }
  .ask button { border: 1px solid #E2E2E2; border-radius: 999px; background: #fff; color: #000; font: inherit; font-size: 12px;
    font-weight: 600; padding: 5px 13px; margin: 7px 6px 0 0; cursor: pointer; }
  .ask button:hover { border-color: #000; }
  .controls { min-width: 0; }
  .set { display: grid; grid-template-columns: 82px minmax(0, 1fr); column-gap: 18px; align-items: center; margin-bottom: 26px; }
  .set:last-child { margin-bottom: 0; }
  .set-label { font-size: 11.5px; color: #A8A8A8; }
  .set.tall > .set-label { align-self: end; padding-bottom: 4px; }
  .steps { max-width: 460px; }
  .marks { display: grid; grid-auto-flow: column; grid-auto-columns: 1fr; align-items: end; }
  .marks button { border: 0; background: transparent; color: #B0B0B0; font: inherit; font-size: 11.5px; font-weight: 600; line-height: 1.2;
    padding: 0 2px 7px; cursor: pointer; transition: color .25s ease; }
  .marks button:hover, .marks button.on { color: #000; }
  .track2 { position: relative; height: 22px; width: calc(100% - 100% / var(--n) + 22px); margin-left: calc(50% / var(--n) - 11px); }
  .rail, .fill { position: absolute; left: 11px; top: 10.5px; height: 1px; pointer-events: none; }
  .rail { right: 11px; background: #DCDCDC; }
  .fill { width: calc((100% - 22px) * var(--v)); background: #000; transition: width .35s cubic-bezier(.16,1,.3,1); }
  .slider { -webkit-appearance: none; appearance: none; position: absolute; inset: 0; width: 100%; height: 100%; margin: 0;
    background: transparent; cursor: pointer; }
  .slider::-webkit-slider-thumb { -webkit-appearance: none; width: 22px; height: 22px; opacity: 0; }
  .slider::-moz-range-thumb { width: 22px; height: 22px; border: 0; opacity: 0; }
  /* точка: от простой чёрной до пылающей градиентной на верхнем уровне */
  .knob { position: absolute; top: 11px; left: calc(11px + (100% - 22px) * var(--v)); width: 10px; height: 10px; border-radius: 50%;
    transform: translate(-50%, -50%); pointer-events: none; background: #000;
    transition: left .35s cubic-bezier(.16,1,.3,1), width .35s ease, height .35s ease, box-shadow .5s ease; }
  .knob[data-lv="1"] { width: 12px; height: 12px; background: linear-gradient(#000, #000) padding-box,
    linear-gradient(120deg, #FFC233, #FFAE8C 45%, #F29BE3) border-box; border: 2px solid transparent; }
  .knob[data-lv="2"], .knob[data-lv="3"] { width: 14px; height: 14px; background: linear-gradient(120deg, #FFC233, #FFAE8C, #FFD45C, #F29BE3, #FFC233);
    background-size: 300% 300%; animation: flow 4s linear infinite; }
  .knob[data-lv="2"] { box-shadow: 0 0 8px rgba(255,194,51,.45); }
  .knob[data-lv="3"] { width: 17px; height: 17px; animation: flow 2.2s linear infinite, burn 1.6s ease-in-out infinite; }
  .knob[data-lv="3"]::before, .knob[data-lv="3"]::after { content: ""; position: absolute; left: 50%; top: 50%; width: 30px; height: 12px;
    border-radius: 50%; pointer-events: none; transform: translate(-50%, -50%); animation: flare 1.9s ease-in-out infinite;
    background: radial-gradient(closest-side, rgba(255,194,51,.8), rgba(255,255,255,0)); }
  .knob[data-lv="3"]::after { animation-delay: -.95s; rotate: 70deg; background: radial-gradient(closest-side, rgba(242,155,227,.8), rgba(255,255,255,0)); }
  .track2:focus-within .knob { outline: 1px solid #000; outline-offset: 3px; }
  @keyframes flow { from { background-position: 0% 50%; } to { background-position: 300% 50%; } }
  @keyframes burn { 0%, 100% { box-shadow: 0 0 10px rgba(255,194,51,.6), 0 0 18px rgba(246,181,234,.45); }
    50% { box-shadow: 0 0 18px rgba(255,194,51,.9), 0 0 30px rgba(246,181,234,.75); } }
  @keyframes flare { 0%, 100% { opacity: 0; scale: .4; } 45% { opacity: 1; scale: 1.15; } }
  /* шестерёнка с живым фирменным градиентом */
  .controls.geared { position: relative; }
  .geared > .set { margin-bottom: 0; }
  .gear { position: absolute; right: 0; top: 16px; width: 32px; height: 32px; border: 0; border-radius: 50%; background: transparent;
    padding: 5px; cursor: pointer; }
  .gear i { display: block; width: 22px; height: 22px; background: linear-gradient(120deg, #FFB300, #FF8A5C, #FFD45C, #EE7FDB, #FFB300);
    background-size: 300% 300%; animation: flow 6s linear infinite; transition: transform 1.4s cubic-bezier(.22,.8,.24,1), filter .6s ease;
    -webkit-mask: url("data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%2024%2024'%3E%3Cpath%20fill-rule='evenodd'%20d='M19.32%209.97%20L22.48%2010.42%20L22.48%2013.58%20L19.32%2014.03%20L18.61%2015.75%20L20.53%2018.29%20L18.29%2020.53%20L15.75%2018.61%20L14.03%2019.32%20L13.58%2022.48%20L10.42%2022.48%20L9.97%2019.32%20L8.25%2018.61%20L5.71%2020.53%20L3.47%2018.29%20L5.39%2015.75%20L4.68%2014.03%20L1.52%2013.58%20L1.52%2010.42%20L4.68%209.97%20L5.39%208.25%20L3.47%205.71%20L5.71%203.47%20L8.25%205.39%20L9.97%204.68%20L10.42%201.52%20L13.58%201.52%20L14.03%204.68%20L15.75%205.39%20L18.29%203.47%20L20.53%205.71%20L18.61%208.25Z%20M15.4%2012a3.4%203.4%200%201%200-6.8%200a3.4%203.4%200%201%200%206.8%200Z'/%3E%3C/svg%3E") center / contain no-repeat; mask: url("data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%2024%2024'%3E%3Cpath%20fill-rule='evenodd'%20d='M19.32%209.97%20L22.48%2010.42%20L22.48%2013.58%20L19.32%2014.03%20L18.61%2015.75%20L20.53%2018.29%20L18.29%2020.53%20L15.75%2018.61%20L14.03%2019.32%20L13.58%2022.48%20L10.42%2022.48%20L9.97%2019.32%20L8.25%2018.61%20L5.71%2020.53%20L3.47%2018.29%20L5.39%2015.75%20L4.68%2014.03%20L1.52%2013.58%20L1.52%2010.42%20L4.68%209.97%20L5.39%208.25%20L3.47%205.71%20L5.71%203.47%20L8.25%205.39%20L9.97%204.68%20L10.42%201.52%20L13.58%201.52%20L14.03%204.68%20L15.75%205.39%20L18.29%203.47%20L20.53%205.71%20L18.61%208.25Z%20M15.4%2012a3.4%203.4%200%201%200-6.8%200a3.4%203.4%200%201%200%206.8%200Z'/%3E%3C/svg%3E") center / contain no-repeat; }
  .gear:hover i { transform: rotate(90deg); }
  .gear.on i { transform: rotate(180deg); }
  .gear.on:hover i { transform: rotate(270deg); }
  .gear.on { animation: warm 2.6s ease-in-out infinite; }
  @keyframes warm { 0%, 100% { filter: drop-shadow(0 0 2px rgba(255,194,51,.45)); }
    50% { filter: drop-shadow(0 0 5px rgba(255,170,90,.75)) drop-shadow(0 0 9px rgba(242,155,227,.45)); } }
  .fold { display: grid; grid-template-rows: 0fr; opacity: 0; visibility: hidden;
    transition: grid-template-rows .65s cubic-bezier(.4,0,.2,1), opacity .45s ease, visibility 0s .65s; }
  .fold.open { grid-template-rows: 1fr; opacity: 1; visibility: visible;
    transition: grid-template-rows .65s cubic-bezier(.4,0,.2,1), opacity .6s ease .12s, visibility 0s; }
  .fold-in { min-height: 0; overflow: hidden; padding-top: 0; }
  .fold.done .fold-in { overflow: visible; }
  .fold-in > :first-child { margin-top: 26px; }
  .geared .steps { max-width: 440px; }
  .tags { position: relative; display: flex; flex-wrap: wrap; gap: 10px 8px; align-items: center; }
  .tag, .more { border: 1px solid #E2E2E2; border-radius: 999px; background: #fff; color: #000; font: inherit; font-size: 12px;
    font-weight: 600; line-height: 1; padding: 8px 13px; cursor: pointer; transition: border-color .25s ease, background .25s ease; }
  .tag:hover, .more:hover { border-color: #000; }
  .tag.on { background: #000; border-color: #000; color: #fff; }
  .more { width: 29px; height: 29px; padding: 0; font-size: 15px; font-weight: 400; }
  .drop { position: absolute; left: 0; top: calc(100% + 8px); z-index: 20; width: 260px; background: #fff; border-radius: 18px;
    box-shadow: 0 0 0 1px rgba(0,0,0,.05), 0 18px 50px rgba(0,0,0,.14); padding: 8px; }
  .drop input { width: 100%; border: 0; border-bottom: 1px solid #E2E2E2; background: transparent; color: #000; font: inherit;
    font-size: 13px; padding: 7px 8px 9px; outline: none; }
  .drop input:focus { border-color: #000; }
  .drop p { font-size: 11px; color: #A8A8A8; margin: 6px 8px 0; }
  .drop .opts { max-height: 210px; overflow-y: auto; margin-top: 6px; }
  .drop .opts button { display: flex; justify-content: space-between; width: 100%; border: 0; border-radius: 10px; background: transparent;
    color: #000; font: inherit; font-size: 13px; font-weight: 600; text-align: left; padding: 8px; cursor: pointer; }
  .drop .opts button:hover { background: #000; color: #fff; }
  .drop .opts button.on::after { content: "✓"; }
  .wait, .none { font-size: 13px; color: #A8A8A8; }
  .none { text-align: center; padding: 20px 0; border-bottom: 1px solid #ECECEC; }
  .add { border: 1px solid #E2E2E2; border-radius: 999px; background: #fff; color: #000; font: inherit; font-size: 13px; font-weight: 600;
    padding: 10px 20px; margin-top: 32px; cursor: pointer; transition: border-color .25s ease; }
  .add:hover { border-color: #000; }
  .pool { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 18px 12px; max-width: 760px; margin: 36px auto 0; }
  .pick { border: 1px solid #DEDEDE; border-radius: 999px; background: #fff; color: #000; font: inherit; font-size: 13px; font-weight: 600;
    height: 44px; flex: none; padding: 0 20px 0 22px; cursor: pointer; animation: arrive .7s cubic-bezier(.16,1,.3,1) backwards;
    animation-delay: calc(min(var(--i), 44) * 12ms); transition: border-color .25s ease, background .25s ease, color .25s ease; }
  .pick::after { content: "+"; margin-left: 9px; color: #B5B5B5; font-weight: 400; }
  .pick:hover { background: #000; border-color: #000; color: #fff; }
  .pick:hover::after { color: #fff; }
  @keyframes arrive { from { opacity: 0; transform: translateY(8px); } }
  .own { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 10px; max-width: 460px; margin: 16px auto 0; }
  .own input { flex: 1 1 220px; min-width: 0; border: 0; border-bottom: 1px solid #000; border-radius: 0; background: transparent;
    color: #000; font: inherit; font-size: 15px; padding: 9px 0; outline: none; }
  .own input.secret { -webkit-text-security: disc; }
  .own button { border: 0; border-radius: 999px; background: #000; color: #fff; font: inherit; font-size: 13px; font-weight: 600;
    padding: 9px 18px; cursor: pointer; }
  .own p { flex: 1 1 100%; margin: 0; font-size: 12px; line-height: 1.45; color: #9A9A9A; }
  .bar { position: fixed; left: 0; right: 0; bottom: 0; z-index: 30; display: flex; flex-direction: column; align-items: center;
    padding: 30px 16px 12px; background: linear-gradient(rgba(255,255,255,0), #fff 30px); pointer-events: none; }
  .bar > * { pointer-events: auto; }
  .bar .black { font-size: 14px; padding: 13px 30px; }
  .bar .small { margin-top: 6px; font-size: 12px; }
  .problem { color: #000; font-size: 13px; }
  body.intro main { padding-bottom: 64px; }
  @media (max-width: 720px) {
    header { padding-top: 24px; } header img { height: 32px; }
    main { padding: 36px 16px 190px; }
    body.intro main { padding-bottom: 40px; }
    h1 { font-size: 28px; } .lead { font-size: 16px; }
    .opt { font-size: 16px; padding: 14px 20px; }
    .black { font-size: 17px; padding: 16px 30px; }
    #result { zoom: 1.05; } .bar > * { zoom: 1; }
    #result h1 { font-size: 26px; }
    .block { margin-top: 72px; } #block-mine { margin-top: 40px; }
    .item { grid-template-columns: minmax(0, 1fr); row-gap: 24px; padding: 28px 0; }
    .set { grid-template-columns: minmax(0, 1fr); row-gap: 10px; }
    .set.tall > .set-label { align-self: start; padding: 0; }
    .gear { top: -38px; }
    .geared .steps { max-width: none; }
    .drop { width: min(260px, 100%); }
    .pool { gap: 12px 8px; } .pick { height: 40px; padding: 0 15px 0 17px; }
  }
  @media (prefers-reduced-motion: reduce) {
    .step, .opt.fresh, .item, .pick, .knob, .knob::before, .knob::after, .gear, .gear i { animation: none; }
    .fold, .fold.open, .gear i, .knob, .fill { transition: none; }
  }
</style>
</head>
<body class="intro">
<header><a href="./">__LOGO__</a></header>
<main>
  <section id="start" class="step">
    <h1>Соберём вашу ленту</h1>
    <p class="lead">Ответьте на __COUNT__ коротких вопросов, и мы предложим темы, которые стоит читать именно вам.</p>
    <button type="button" class="black" id="begin">Начать</button>
    <p class="small">Опрос займёт 3–5 минут. После опроса появится описание ваших интересов. Оно и темы по вашим ответам сохраняются в аккаунте, видны только вам и удаляются одной кнопкой. Для текста описания названия тем без сведений о вас передаются ИИ-сервису.</p>
    <p class="small">Подбор выполняют <a href="rules.html#reco" style="color:inherit">рекомендательные технологии</a>.</p>
  </section>
  <section id="quiz" hidden>
    <div class="track"><i></i></div>
    <div class="num"></div>
    <div class="step" id="card">
      <h1></h1>
      <p class="hint"></p>
      <div class="options"></div>
    </div>
    <div class="nav">
      <button type="button" class="link" id="back">Назад</button>
      <button type="button" class="black" id="next">Дальше</button>
    </div>
  </section>
  <section id="result" hidden>
    <div class="step">
      <h1 id="title">Ваша повестка</h1>
      <p class="lead" id="sub"></p>
      <div class="about" id="about" hidden></div>
      <button type="button" class="redo" id="again"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12a8 8 0 1 1-2.34-5.66"/><path d="M20 3.5v4.8h-4.8"/></svg><span>Пройти опрос заново</span></button>
    </div>
    <section class="block" id="block-mine">
      <h2 class="group">Мои темы</h2>
      <p class="hint-line">Темы, которые вы добавили сами: для каждой свои страны, правило отбора и частота.</p>
      <div class="list" id="mine"></div>
      <button type="button" class="add" id="plus">+ Добавить тему</button>
      <form class="own" id="own" hidden autocomplete="off">
        <input id="own-name" type="text" maxlength="40" placeholder="Например, космический туризм">
        <input id="own-code" type="text" class="secret" autocomplete="off" autocapitalize="none" spellcheck="false" maxlength="100" placeholder="Код владельца" hidden>
        <button type="submit">Добавить</button>
        <p id="own-note"></p>
      </form>
      <div id="own-check"></div>
    </section>
    <section class="block" id="block-feed" hidden>
      <h2 class="group">В ленте</h2>
      <div class="list" id="keep"></div>
    </section>
    <section class="block" id="block-more" hidden>
      <h2 class="group">Можно добавить</h2>
      <p class="hint-line">Нажмите на тему, чтобы включить её в ленту.</p>
      <div class="pool" id="more"></div>
    </section>
  </section>
</main>
<div class="bar" hidden>
  <button type="button" class="black" id="save" disabled>Выберите темы</button>
  <div class="small" id="note"></div>
</div>
<script>window.SURVEY = __CONFIG__;</script>
<script>__CHECK_JS__</script>
<script>
(() => {
  const CFG = window.SURVEY;
  const token = localStorage.getItem('snSession');
  if (!token) return location.replace('./');
  const $ = s => document.querySelector(s);
  const views = ['start', 'quiz', 'result'].map(id => document.getElementById(id));
  let have = [];
  let step = 0;
  let answers = [];
  let shown = [];   // сколько порций «Ещё» открыто в каждом вопросе
  let picked = new Set();   // новые темы из предложенных
  let keep = new Set();     // темы, которые уже в ленте и остаются в ней
  let pool = [];
  let editing = false;      // лента уже собрана: меняем выбор, а не добавляем
  let topics = [];          // свои темы аккаунта (созданы через «+»)
  let levels = {};          // строгость категорий ленты, 1–4
  let strictAll = 1;        // общая строгость из меню
  let cats = {};            // настройки категорий владельца
  const opened = new Set(); // раскрытые строки ленты
  let plan = null;          // тариф: сколько тем можно
  const most = () => (owner || !plan ? 60 : Math.min(60, plan.ready));
  let drop = new Set();     // номера своих тем, отмеченных на удаление
  let owner = false;
  let added = false;
  let fromAnswers = new Set();
  const wantEdit = /[?&]edit=/.test(location.search) || localStorage.getItem('snFeedDone') === '1';

  async function rpc(name, args) {
    const r = await fetch(CFG.url + '/rest/v1/rpc/' + name, {
      method: 'POST',
      headers: { apikey: CFG.key, Authorization: 'Bearer ' + CFG.key, 'Content-Type': 'application/json' },
      body: JSON.stringify(args) });
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }
  rpc('me', { p_token: token }).then(me => {
    if (!me) { localStorage.removeItem('snSession'); return location.replace('./'); }
    have = me.builtins || [];
    topics = me.topics || [];
    levels = me.levels || {};
    strictAll = me.strict || 1;
    cats = me.cats || {};
    plan = me.plan || null;
    owner = me.role === 'owner';
    if (wantEdit) edit();
  }).catch(() => { if (wantEdit) show('start'); });

  const make = (tag, props) => Object.assign(document.createElement(tag), props);
  const show = id => {
    views.forEach(v => { v.hidden = v.id !== id; });
    $('.bar').hidden = id !== 'result';
    document.body.classList.toggle('magic', id === 'result');
    document.body.classList.toggle('intro', id === 'start');
    document.body.classList.toggle('quizzing', id === 'quiz');
    scrollTo(0, 0);
  };
  if (wantEdit) { views.forEach(v => { v.hidden = true; }); document.body.classList.remove('intro'); }
  const restart = el => { el.style.animation = 'none'; void el.offsetWidth; el.style.animation = ''; };

  function question() {
    const q = CFG.questions[step];
    const chosen = answers[step] || (answers[step] = new Set());
    $('.track i').style.width = (step / CFG.questions.length * 100) + '%';
    $('.num').textContent = 'Вопрос ' + (step + 1) + ' из ' + CFG.questions.length;
    $('#card h1').textContent = q.q;
    $('#card .hint').textContent = q.hint || '';
    const option = (text, i) => {
      const b = make('button', { type: 'button', className: 'opt' + (chosen.has(i) ? ' on' : ''), textContent: text });
      b.addEventListener('click', () => {
        if (!q.many) { chosen.clear(); chosen.add(i); b.classList.add('on'); setTimeout(forward, 220); return; }
        if (chosen.has(i)) chosen.delete(i); else chosen.add(i);
        b.classList.toggle('on', chosen.has(i));
        label();
      });
      return b;
    };
    const texts = () => q.options.map(o => o.t).concat(q.more.slice(0, shown[step] || 0).flat());
    $('.options').replaceChildren(...texts().map(option));
    const batches = Math.min(q.more.length, 10);
    if ((shown[step] || 0) < batches) {
      const extra = make('button', { type: 'button', className: 'opt extra', textContent: '+ Ещё' });
      extra.addEventListener('click', () => {
        const from = texts().length;
        shown[step] = (shown[step] || 0) + 1;
        const fresh = texts().slice(from).map((text, n) => {
          const b = option(text, from + n);
          b.classList.add('fresh');
          b.style.setProperty('--i', n);
          return b;
        });
        fresh.forEach(b => extra.before(b));
        if (shown[step] >= batches) extra.remove();
        balance();
      });
      $('.options').append(extra);
    }
    const label = () => { $('#next').textContent = chosen.size ? 'Дальше' : 'Пропустить'; };
    $('#next').hidden = !q.many;
    label();
    restart($('#card'));
    balance();
  }

  // ряды вариантов одинаковой ширины: сужаем блок, пока не добавляется новый ряд
  function balance() {
    const box = $('.options');
    box.style.maxWidth = '';
    const height = box.offsetHeight;
    if (!height) return;
    let low = 240, high = box.offsetWidth;
    while (high - low > 4) {
      const middle = (low + high) / 2;
      box.style.maxWidth = middle + 'px';
      if (box.offsetHeight > height) low = middle; else high = middle;
    }
    box.style.maxWidth = Math.ceil(high) + 'px';
  }

  let moving = false;
  function forward() {
    if (moving) return;
    moving = true;
    setTimeout(() => { moving = false; }, 250);
    step += 1;
    if (step < CFG.questions.length) return question();
    step = CFG.questions.length - 1;
    results();
  }

  function rank() {
    const score = new Map();
    const bump = (name, value) => score.set(name, (score.get(name) || 0) + value);
    CFG.questions.forEach((q, n) => (answers[n] || new Set()).forEach(i => {
      const option = q.options[i];
      // вариант из «Ещё» — это и есть название темы
      if (!option) return bump(q.more.flat()[i - q.options.length], 4);
      option.add.forEach(name => bump(name, 3));
      option.also.forEach(name => bump(name, 1));
    }));
    fromAnswers = new Set(score.keys());
    CFG.popular.forEach(name => { if (score.size < 34 && !score.has(name)) score.set(name, 0.5); });
    return [...score.entries()].sort((a, b) => b[1] - a[1]).map(x => x[0]).filter(n => !have.includes(n)).slice(0, 48);
  }

  const problem = text => { $('#note').textContent = text; $('#note').className = 'problem'; return false; };
  // места для новой темы хватает: не больше CFG.max новых за раз и 60 тем всего
  const room = fresh => {
    if (fresh && picked.size >= CFG.max) return problem('Уже выбрано ' + CFG.max + ' новых тем: снимите одну, чтобы добавить другую');
    const base = editing ? keep.size : have.length;
    if (base + picked.size >= most()) return problem((most() < 60 ? 'На тарифе «' + plan.title + '» в ленте до ' + most() + ' готовых тем'
      : 'В ленте помещается до 60 тем') + ': снимите одну, чтобы добавить другую');
    return true;
  };

  // темы из аккаунта и «+»: всё, что добавлено не из предложений опроса
  const lastPool = () => {
    try { const x = JSON.parse(localStorage.getItem('snPool')); return Array.isArray(x) ? x : []; } catch (e) { return []; }
  };
  const pendingOwn = () => {
    try { return (JSON.parse(localStorage.getItem('snTopicsPending')) || []).filter(p => p.kind !== 'fact'); }
    catch (e) { return []; }
  };
  const same = (a, b) => a.toLowerCase() === b.toLowerCase();

  const WORDS = { new: 'проверяется', approved: 'собираем', moderation: 'на проверке', forbidden: 'запрещена', failed: 'не получилось' };
  // сколько новостей сегодня скрыл фильтр (считает главная страница)
  const hiddenToday = (() => { try { const x = JSON.parse(localStorage.getItem('snHiddenToday') || '{}'); return x.day === new Date().toDateString() ? x.counts || {} : {}; } catch (e) { return {}; } })();
  const plural = n => n % 10 === 1 && n % 100 !== 11 ? 'новость' : [2, 3, 4].includes(n % 10) && ![12, 13, 14].includes(n % 100) ? 'новости' : 'новостей';
  const skipped = name => hiddenToday[name] ? 'сегодня фильтр скрыл ' + hiddenToday[name] + ' ' + plural(hiddenToday[name]) : '';
  const COUNTRY_MAIN = [['world', 'Мир'], ['local', 'Россия'], ['usa', 'США'], ['china', 'Китай'], ['india', 'Индия']];
  const COUNTRY_ALL = ['Беларусь', 'Казахстан', 'Армения', 'Грузия', 'Узбекистан', 'Киргизия', 'Германия', 'Франция', 'Италия',
    'Испания', 'Великобритания', 'Нидерланды', 'Швейцария', 'Австрия', 'Польша', 'Чехия', 'Сербия', 'Черногория', 'Греция', 'Кипр',
    'Финляндия', 'Швеция', 'Норвегия', 'Дания', 'Португалия', 'Турция', 'ОАЭ', 'Саудовская Аравия', 'Израиль', 'Египет', 'Япония',
    'Южная Корея', 'Таиланд', 'Вьетнам', 'Индонезия', 'Малайзия', 'Сингапур', 'Австралия', 'Новая Зеландия', 'Канада', 'Мексика',
    'Бразилия', 'Аргентина', 'Чили', 'ЮАР'];
  const CUSTOM_COUNTRY = /^[A-Za-zА-Яа-яЁё][A-Za-zА-Яа-яЁё .-]{1,39}$/;
  const CUSTOM_RULE = /^[A-Za-zА-Яа-яЁё0-9 .&+\-]{2,24}$/;
  const STRICTNESS = [[1, 'Всё'], [2, 'Важное'], [3, 'Главное'], [4, 'Только главное']];
  const FREQUENCY = [['pause', 'Пауза'], ['every2', 'Раз в 2 дня'], ['weekdays', 'По будням'], ['daily', 'Каждый день']];
  // направления для «Правила»: из того, как темы описаны для отбора
  const CITY = ['Стройки и высотки', 'Снос и реконструкция', 'Рестораны', 'Концерты и фестивали', 'Городские проекты', 'Знаковые события'];
  const IDEAS = {
    'Новосибирск': CITY,
    'Москва': CITY.concat('Приезд важных людей'),
    'Бали': ['Отели и рестораны', 'Стройки и проекты', 'Концерты и фестивали', 'Природные события', 'Эстетичные проекты'],
    'Недвижимость': ['ЖК класса люкс', 'Клубные дома', 'Курорты', 'Общественные места', 'Архитектура', 'Рестораны'],
    'СГУГиТ': ['Открытия и проекты', 'Гранты', 'Новые центры', 'Назначения'],
    'Красноглинное': ['Дороги', 'Стройки', 'Газ и коммуникации', 'Школы'],
    'ЖК Ричмонд': ['Стройка и сдача', 'Инфраструктура', 'Транспорт', 'Застройщик'],
    'ЖК Европейский берег': ['Стройка и сдача', 'Школы', 'Набережная', 'Транспорт'],
    'Гаджеты': ['Старт продаж', 'Apple', 'Samsung', 'Камеры', 'Аудио', 'Велосипеды'],
    'Искусственный интеллект': ['Новые модели', 'Инструменты', 'Исследования', 'Сделки компаний'],
    'AI модели': ['Релизы моделей', 'Бенчмарки', 'Открытые модели', 'Цены и API'],
    'Кино': ['Премьеры', 'Трейлеры', 'Фестивали', 'Кастинг', 'Сериалы'],
    'Музыка': ['Новые альбомы', 'Синглы', 'Клипы', 'Туры'],
    'Афиша': ['Концерты', 'Театр и балет', 'Выставки', 'Фестивали', 'Матчи'],
    'Авто': ['Новые модели', 'Электромобили', 'Суперкары', 'Технологии'],
    'Космос': ['Запуски', 'Луна и Марс', 'Телескопы', 'Частный космос'],
    'Альпинизм': ['Восхождения', 'Рекорды', 'Экспедиции', 'Снаряжение'],
    'Чернобыль': ['Саркофаг и АЭС', 'Зона отчуждения', 'Исследования', 'Природа зоны'],
    'Эль-Ниньо': ['Прогнозы', 'Влияние на погоду', 'Океан', 'Урожай'],
  };
  const ANY_IDEAS = ['Крупные события', 'Новые проекты', 'Открытия', 'Релизы и анонсы', 'Аналитика', 'Мнения'];

  const say = text => { $('#note').textContent = text; $('#note').className = 'small'; };

  function update() {
    const save = $('#save');
    const total = keep.size + picked.size;
    const own = topics.filter(t => !drop.has(String(t.id))).length;
    if (editing) {
      save.disabled = !total && !own && !CFG.own.length && !drop.size;
      save.textContent = total ? 'Сохранить ленту · ' + total : 'Сохранить ленту';
    } else {
      save.disabled = !picked.size && !drop.size && !added;
      save.textContent = picked.size ? 'Добавить в ленту · ' + picked.size : save.disabled ? 'Выберите темы' : 'Готово';
    }
    const base = editing ? total : have.length + picked.size;
    say(most() < 60 ? 'Готовых тем: ' + base + ' из ' + most() : pool.length ? 'За раз можно добавить до ' + CFG.max + ' тем' : '');
  }

  function setting(label, control, tall) {
    const wrap = make('div', { className: 'set' + (tall ? ' tall' : '') });
    wrap.append(make('span', { className: 'set-label', textContent: label }), control);
    return wrap;
  }

  // ползунок с подписью над каждым положением; save получает значение и функцию отката
  function steps(label, options, current, save) {
    const box = make('div', { className: 'steps' });
    box.style.setProperty('--n', options.length);
    const marks = make('div', { className: 'marks' });
    const range = make('input', { type: 'range', min: 0, max: options.length - 1, step: 1, className: 'slider' });
    range.setAttribute('aria-label', label);
    let index = Math.max(0, options.findIndex(o => o[0] === current));
    const track = make('div', { className: 'track2' });
    const knob = make('i', { className: 'knob' });
    track.append(make('i', { className: 'rail' }), make('i', { className: 'fill' }), knob, range);
    const paint = i => {
      range.value = i;
      track.style.setProperty('--v', i / (options.length - 1));
      knob.dataset.lv = i;
      range.setAttribute('aria-valuetext', options[i][1]);
      [...marks.children].forEach((b, n) => b.classList.toggle('on', n === i));
    };
    const choose = i => {
      paint(i);
      if (i === index) return;
      const before = index;
      index = i;
      save(options[i][0], () => { index = before; paint(before); });
    };
    options.forEach(([, text], i) => {
      const b = make('button', { type: 'button', textContent: text });
      b.addEventListener('click', () => choose(i));
      marks.append(b);
    });
    range.addEventListener('input', () => paint(Number(range.value)));
    range.addEventListener('change', () => choose(Number(range.value)));
    box.append(marks, track);
    paint(index);
    return box;
  }

  // метки с выбором нескольких и «+»: выпадающий список и свой вариант
  function tags(o) {
    const box = make('div', { className: 'tags' });
    let chosen = o.chosen.slice();
    let panel = null;
    const name = v => (o.names && o.names[v]) || v;
    const commit = next => {
      const before = chosen;
      chosen = next;
      paint();
      o.save(next, () => { chosen = before; paint(); });
    };
    const toggle = v => {
      if (chosen.includes(v)) {
        if (chosen.length <= o.min) return say('Нужен хотя бы один вариант.');
        return commit(chosen.filter(x => x !== v));
      }
      if (chosen.length >= o.max) return say('Не больше ' + o.max + ' вариантов: снимите один.');
      commit(chosen.concat(v));
    };
    const close = () => { if (panel) panel.remove(); panel = null; document.removeEventListener('click', away, true); };
    const away = e => { if (!box.contains(e.target)) close(); };
    const fill = list => {
      list.replaceChildren(...o.all.map(v => {
        const b = make('button', { type: 'button', className: chosen.includes(v) ? 'on' : '', textContent: name(v) });
        b.addEventListener('click', e => { e.stopPropagation(); toggle(v); });
        return b;
      }));
    };
    const open = () => {
      if (panel) return close();
      panel = make('div', { className: 'drop' });
      const input = make('input', { type: 'text', maxLength: o.length, placeholder: o.own });
      const list = make('div', { className: 'opts' });
      const hint = make('p', { textContent: 'Впишите свой вариант и нажмите Enter.' });
      input.addEventListener('keydown', e => {
        if (e.key === 'Escape') return close();
        if (e.key !== 'Enter') return;
        e.preventDefault();
        const text = input.value.split(' ').filter(Boolean).join(' ');
        if (!o.pattern.test(text)) { hint.textContent = o.wrong; return; }
        input.value = '';
        const known = Object.keys(o.names || {}).find(k => same(o.names[k], text));   // «Россия» — это уже кнопка
        if (!chosen.includes(known || text)) toggle(known || text);
        hint.textContent = 'Принято: «' + text + '».';
      });
      panel.append(input, hint, list);
      box.append(panel);
      fill(list);
      document.addEventListener('click', away, true);
    };
    function paint() {
      const shown = o.main.concat(chosen.filter(v => !o.main.includes(v)));
      [...box.children].filter(el => el !== panel).forEach(el => el.remove());
      const chips = shown.map(v => {
        const b = make('button', { type: 'button', className: 'tag' + (chosen.includes(v) ? ' on' : ''), textContent: name(v) });
        b.setAttribute('aria-pressed', chosen.includes(v));
        b.addEventListener('click', () => toggle(v));
        return b;
      });
      const plus = make('button', { type: 'button', className: 'more', textContent: '+', title: o.title });
      plus.setAttribute('aria-label', o.title);
      plus.addEventListener('click', open);
      chips.concat(plus).forEach(el => panel ? box.insertBefore(el, panel) : box.append(el));
      if (panel) fill(panel.querySelector('.opts'));
    }
    paint();
    return box;
  }

  const countries = (chosen, min, save) => tags({ chosen: chosen, min: min, max: 8, save: save, length: 40,
    names: Object.fromEntries(COUNTRY_MAIN), main: COUNTRY_MAIN.map(c => c[0]), all: COUNTRY_ALL, title: 'Добавить страну',
    own: 'Своя страна или регион', pattern: CUSTOM_COUNTRY, wrong: 'Только буквы, от 2 до 40 знаков.' });
  const rules = (chosen, ideas, save) => tags({ chosen: chosen, min: 0, max: 6, save: save, length: 24, main: ideas.slice(0, 4),
    all: [...new Set(ideas.concat(ANY_IDEAS))], title: 'Другие правила', own: 'Своё правило',
    pattern: CUSTOM_RULE, wrong: 'От 2 до 24 знаков: буквы и цифры.' });

  // строка списка: слева название с крестиком и состояние, справа настройки
  function line(name, i, status) {
    const item = make('div', { className: 'item' });
    item.style.setProperty('--i', i);
    const info = make('div');
    const title = make('div', { className: 'title' });
    const x = make('button', { type: 'button', className: 'x', textContent: '×' });
    x.setAttribute('aria-label', 'Убрать «' + name + '»');
    title.append(make('span', { textContent: name }), x);
    info.append(title, make('div', { className: 'status', textContent: status || '' }));
    const controls = make('div', { className: 'controls' });
    item.append(info, controls);
    return { item, info, controls, x };
  }

  // строгость категории сохраняется сразу
  function saveLevel(name, level, reset) {
    const before = levels[name];
    levels[name] = level;
    rpc('set_category_level', { p_token: token, p_name: name, p_level: level })
      .then(r => { if (r !== 'ok') throw new Error(r); say('Сохранено: ' + name); })
      .catch(() => { levels[name] = before; reset(); say('Не сохранилось: проверьте связь.'); });
  }
  const strictSet = name => setting('Строгость', steps('Строгость: ' + name, STRICTNESS, levels[name] || strictAll,
    (level, reset) => saveLevel(name, level, reset)), true);

  // шестерёнка: за ней страны, правило и частота; раскрывается плавно
  function gear(controls, key, build) {
    const fold = make('div', { className: 'fold' });
    const inner = make('div', { className: 'fold-in' });
    fold.append(inner);
    const b = make('button', { type: 'button', className: 'gear' });
    b.setAttribute('aria-label', 'Страны, правило, частота');
    b.title = 'Страны, правило, частота';
    b.append(make('i'));
    const set = (open, now) => {
      if (open && !inner.children.length) inner.append(...build());
      b.classList.toggle('on', open);
      b.setAttribute('aria-expanded', open);
      fold.classList.remove('done');
      if (now) { fold.classList.add('open', 'done'); return; }
      void fold.offsetHeight;
      fold.classList.toggle('open', open);
    };
    fold.addEventListener('transitionend', e => { if (e.target === fold && fold.classList.contains('open')) fold.classList.add('done'); });
    b.addEventListener('click', () => {
      const open = !b.classList.contains('on');
      if (open) opened.add(key); else opened.delete(key);
      set(open);
    });
    b.setAttribute('aria-expanded', false);
    controls.classList.add('geared');
    controls.append(b, fold);
    if (opened.has(key)) set(true, true);
  }

  // страны, правило и частота категории: только у владельца, их читает сборщик сайта
  function catSets(name) {
    const saved = () => cats[name] || {};
    const save = (patch, reset) => {
      const before = saved();
      cats[name] = Object.assign({}, before, patch);
      rpc('set_category_settings', { p_token: token, p_name: name, p_settings: cats[name] })
        .then(r => { if (r !== 'ok') throw new Error(r); say('Сохранено. Подействует со следующего сбора.'); })
        .catch(() => { cats[name] = before; reset(); say('Не сохранилось: проверьте связь.'); });
    };
    return [
      setting('Страны', countries(saved().countries || [], 0, (list, reset) => save({ countries: list }, reset))),
      setting('Правило', rules(saved().rules || [], IDEAS[name] || ANY_IDEAS, (list, reset) => save({ rules: list }, reset))),
      setting('Обновлять', steps('Обновлять: ' + name, FREQUENCY, saved().freq || 'daily', (v, reset) => save({ freq: v }, reset)), true),
    ];
  }

  function catRow(name, i, saved) {
    const { item, controls, x } = line(name, i, skipped(name));
    x.addEventListener('click', () => { dropFeed(name); board(true); });
    if (!saved) { controls.append(make('span', { className: 'wait', textContent: 'Добавится после сохранения' })); return item; }
    controls.append(strictSet(name));
    if (owner) gear(controls, name, () => catSets(name));
    return item;
  }

  const previewCall = name => (hints, wrong) => rpc('topic_preview', { p_token: token, p_name: name, p_hints: hints, p_wrong: wrong });
  // «Поняли так: …» под названием своей темы; уточнение открывает ту же проверку, что и при создании
  function refine(info, name, means, save) {
    const line3 = make('div', { className: 'means' });
    const host = make('div');
    const b = make('button', { type: 'button', className: 'tc-other', textContent: means ? 'Уточнить' : 'Уточнить, о чём искать' });
    if (means) line3.append('Поняли так: ' + means + ' ');
    line3.append(b);
    b.addEventListener('click', () => {
      if (host.firstChild) return host.replaceChildren();
      snTopicCheck(host, { refine: true, call: previewCall(name), done: async choice => {
        try { await save(choice); host.replaceChildren(); }
        catch (e) { host.replaceChildren(); say('Не сохранилось: проверьте связь.'); }
      } });
    });
    info.append(line3);
    host.className = 'check-row';   // сама проверка — во всю ширину строки темы, а не в узкой колонке названия
    info.parentElement.append(host);
  }

  // своя тема читателя
  function topicRow(t, i) {
    const id = String(t.id);
    const { item, info, controls, x } = line(t.name, i, t.hold ? 'на паузе' : WORDS[t.status]);
    x.addEventListener('click', () => { drop.add(id); board(true); });
    const rebuilt = 'Сохранено. Тема пересоберётся при следующем обновлении.';
    const call = async (name, args, reset, done) => {
      try {
        const r = await rpc(name, Object.assign({ p_token: token, p_id: Number(id) }, args));
        if (r !== 'ok' && r !== 'check') throw new Error(r);
        say(r === 'check' ? 'Свой вариант принят и проходит проверку.' : done || rebuilt);
        return true;
      } catch (e) {
        if (reset) reset();
        say(e.message === 'forbidden' ? 'Такой вариант запрещён правилами сайта.' : 'Не сохранилось: проверьте связь.');
        return false;
      }
    };
    const chosen = String(t.country || 'local').split(',').filter(Boolean);
    const strictSave = async (level, reset) => {
      if (!await call('set_topic_strict', { p_level: level }, reset)) return;
      t.strict = level;
      const ask = info.querySelector('.ask');   // подсказка считалась для прежнего уровня
      if (ask) ask.remove();
    };
    const countrySave = async (list, reset) => {
      if (await call('set_topic_settings', { p_country: list.join(','), p_kind: t.kind || 'all' }, reset)) t.country = list.join(',');
    };
    controls.append(setting('Строгость', steps('Строгость: ' + t.name, STRICTNESS, t.strict || 1, strictSave), true));
    const details = [
      setting('Страны', countries(chosen, 1, countrySave)),
      setting('Правило', rules(t.tags || [], Array.isArray(t.ideas) && t.ideas.length ? t.ideas : IDEAS[t.name] || ANY_IDEAS,
        async (list, reset) => { if (await call('set_topic_rules', { p_tags: list }, reset)) t.tags = list; })),
      setting('Обновлять', steps('Обновлять: ' + t.name, FREQUENCY, t.hold ? 'pause' : t.schedule || 'daily', async (v, reset) => {
        const next = { p_paused: v === 'pause', p_schedule: v === 'pause' ? t.schedule || 'daily' : v };
        if (await call('set_topic_schedule', next, reset, v === 'pause' ? 'Тема на паузе: новости не собираются.' : 'Расписание сохранено.')) {
          t.hold = next.p_paused; t.schedule = next.p_schedule;
        }
      }), true)];
    gear(controls, 'topic' + id, () => details);
    refine(info, t.name, t.means, async choice => {
      const r = await rpc('topic_confirm', { p_token: token, p_id: Number(id), p_preview: choice.preview, p_keep: choice.keep });
      if (r !== 'ok') throw new Error(r);
      const me = await rpc('me', { p_token: token });
      topics = me && me.topics || topics;
      say('Сохранено. Тема пройдёт проверку и пересоберётся.');
      board(true);
    });
    // оценка работы и предложение в виде вопроса
    const strict = t.strict || 1;
    const quiet = 'snNoAdvice' + id;
    const advise = (text, question, yes) => {
      const box = make('div', { className: 'ask' });
      const no = make('button', { type: 'button', textContent: 'Нет' });
      const ok = make('button', { type: 'button', textContent: 'Да' });
      ok.addEventListener('click', yes);
      no.addEventListener('click', () => { localStorage.setItem(quiet, '1'); box.remove(); });
      box.append(make('b', { textContent: question }), ok, no);
      info.querySelector('.status').textContent = text;
      info.append(box);
    };
    const redo = async (name, args, patch) => { if (await call(name, args)) { Object.assign(t, patch); board(true); } };
    if (t.status === 'ready' && !t.hold && !localStorage.getItem(quiet)) {
      if ((Array.isArray(t.items) ? t.items.length : 0) < 3) {
        if (strict > 1) advise('Новостей мало', 'Ослабить строгость?', () => redo('set_topic_strict', { p_level: strict - 1 }, { strict: strict - 1 }));
        else if (!chosen.includes('world') && chosen.length < 8) advise('Новостей мало', 'Искать по всему миру?', () => {
          const list = chosen.concat('world').join(',');
          redo('set_topic_settings', { p_country: list, p_kind: t.kind || 'all' }, { country: list });
        });
      } else if (t.dislike != null && t.dislike >= 50 && strict < 4) {
        advise('Много неинтересного по вашим оценкам', 'Усилить строгость?', () => redo('set_topic_strict', { p_level: strict + 1 }, { strict: strict + 1 }));
      }
    }
    return item;
  }

  // темы владельца удаляются заявкой, как крестиком на главной: сначала переспрашиваем
  const goneOwn = () => {
    try { return JSON.parse(localStorage.getItem('snTopicsDeleted')) || []; } catch (e) { return []; }
  };
  function ownerRow(name, i) {
    const { item, controls, x } = line(name, i, skipped(name));
    controls.append(strictSet(name));
    gear(controls, name, () => catSets(name));
    refine(item.querySelector('.title').parentElement, name, (CFG.means || {})[name], async choice => {
      const code = localStorage.getItem('snTopicsCode');
      if (!code) { say('Сначала добавьте на главной любую тему с кодом владельца.'); throw new Error('code'); }
      const rid = Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
      const r = await fetch(CFG.url + '/rest/v1/topic_requests', { method: 'POST',
        headers: { apikey: CFG.key, Authorization: 'Bearer ' + CFG.key, 'Content-Type': 'application/json', Prefer: 'return=minimal' },
        body: JSON.stringify({ rid: rid, action: 'add', name: name, code: code, preview: choice.preview, keep: choice.keep }) });
      if (!r.ok) throw new Error(r.status);
      say('Сохранено. Тема «' + name + '» пересоберётся за несколько минут.');
    });
    let timer = null;
    const calm = () => { x.textContent = '×'; x.classList.remove('sure'); };
    x.addEventListener('click', async () => {
      clearTimeout(timer);
      if (!x.classList.contains('sure')) {
        x.textContent = 'Удалить?';
        x.classList.add('sure');
        timer = setTimeout(calm, 4000);
        return;
      }
      const code = localStorage.getItem('snTopicsCode');
      if (!code) { calm(); say('Удалите эту тему крестиком на главной: там спросят код.'); return; }
      const rid = Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
      try {
        const r = await fetch(CFG.url + '/rest/v1/topic_requests', { method: 'POST',
          headers: { apikey: CFG.key, Authorization: 'Bearer ' + CFG.key, 'Content-Type': 'application/json', Prefer: 'return=minimal' },
          body: JSON.stringify({ rid: rid, action: 'delete', name: name, code: code }) });
        if (!r.ok) throw new Error(r.status);
      } catch (e) { calm(); say('Не отправилось: проверьте связь.'); return; }
      localStorage.setItem('snTopicsDeleted', JSON.stringify(goneOwn().concat({ rid: rid, name: name, kind: 'news' })));
      board(true);
      say('Тема «' + name + '» удаляется.');
    });
    return item;
  }

  function dropFeed(name) {
    if (keep.has(name)) keep.delete(name); else picked.delete(name);
    if (!pool.includes(name)) pool.push(name);
  }
  function offerPill(name, i) {   // предложенная тема: нажатие добавляет в ленту
    const b = make('button', { type: 'button', className: 'pick', textContent: name });
    b.style.setProperty('--i', i);
    b.addEventListener('click', () => { if (!room(true)) return; picked.add(name); board(true); });
    return b;
  }

  function paintMine() {
    const rows = topics.filter(t => !drop.has(String(t.id))).map(topicRow);
    if (owner) {
      const gone = goneOwn().filter(r => r.kind !== 'fact').map(r => r.name);
      CFG.own.filter(n => !gone.includes(n)).forEach(n => rows.push(ownerRow(n, rows.length)));
      pendingOwn().filter(p => !CFG.own.includes(p.name)).forEach(p => {
        const { item, x } = line(p.name, rows.length, p.error ? 'не получилось' : 'собираем');
        x.hidden = true;
        rows.push(item);
      });
    }
    $('#mine').replaceChildren(...(rows.length ? rows : [make('div', { className: 'none', textContent: 'Своих тем пока нет.' })]));
  }

  function openOwn() {
    $('#own').hidden = !$('#own').hidden;
    $('#own-check').replaceChildren();
    if ($('#own').hidden) return;
    $('#own-code').hidden = !owner || !!localStorage.getItem('snTopicsCode');
    tell(owner ? 'ИИ составит правило отбора и подберёт источники.'
      : 'Тема проходит проверку правил и появляется после одобрения. Новости по ней видите только вы, название видит '
        + 'владелец сайта. Не указывайте персональные данные.');
    $('#own-name').focus();
  }
  const tell = (text, bad) => { $('#own-note').textContent = text; $('#own-note').className = bad ? 'problem' : ''; };
  const ERRORS = { forbidden: 'Тема не прошла проверку правил сайта. Уточните, о чём новости, или выберите другое название.', exists: 'Такая тема уже есть.',
    login: 'Войдите заново.', tries: 'На сегодня изменений достаточно: попробуйте завтра.',
    full: 'Сейчас новые темы не принимаются: все места на сайте заняты.' };

  let adding = false;
  async function addOwn() {
    const name = $('#own-name').value.split(' ').filter(Boolean).join(' ');
    if (adding) return;
    if (name.length < 2) return tell('Напишите название темы.', true);
    const known = have.concat(CFG.site, CFG.catalog).find(n => same(n, name));
    if (known) {   // такая тема на сайте уже есть: просто включаем её в ленту
      if (keep.has(known) || picked.has(known)) return tell('Эта тема уже выбрана.', true);
      if (!room(false)) return;
      if (have.includes(known)) keep.add(known);
      else { picked.add(known); if (!pool.includes(known)) pool.unshift(known); }
      $('#own-name').value = '';
      $('#own').hidden = true;
      return board(true);
    }
    if (owner && CFG.own.concat(pendingOwn().map(p => p.name)).some(n => same(n, name))) return tell(ERRORS.exists, true);
    if (owner && !(localStorage.getItem('snTopicsCode') || $('#own-code').value.trim())) { $('#own-code').hidden = false; return tell('Введите код владельца.', true); }
    snTopicCheck($('#own-check'), { call: previewCall(name), done: choice => sendOwn(name, choice) });
  }

  async function sendOwn(name, choice) {
    if (adding) return;
    adding = true;
    try {
      if (owner) {
        const code = localStorage.getItem('snTopicsCode') || $('#own-code').value.trim();
        const rid = Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
        const r = await fetch(CFG.url + '/rest/v1/topic_requests', { method: 'POST',
          headers: { apikey: CFG.key, Authorization: 'Bearer ' + CFG.key, 'Content-Type': 'application/json', Prefer: 'return=minimal' },
          body: JSON.stringify({ rid: rid, action: 'add', name: name, code: code, ...choice }) });
        if (!r.ok) return tell('Не отправилось (' + r.status + ').', true);
        localStorage.setItem('snTopicsCode', code);
        let list = [];
        try { list = JSON.parse(localStorage.getItem('snTopicsPending')) || []; } catch (e) {}
        list.push({ rid: rid, name: name, kind: 'news', at: Date.now() });
        localStorage.setItem('snTopicsPending', JSON.stringify(list));
      } else {
        const result = await rpc('add_topic', { p_token: token, p_name: name, ...(choice.preview ? { p_preview: choice.preview, p_keep: choice.keep } : {}) });
        if (result === 'limit') return tell(plan ? 'На тарифе «' + plan.title + '» своих тем: ' + plan.own + '. Больше — на странице «Тариф» в меню аккаунта.'
          : 'Лимит: две свои темы и пять попыток в день.', true);
        if (result !== 'ok') return tell(ERRORS[result] || 'Не получилось.', true);
        const me = await rpc('me', { p_token: token });
        topics = me && me.topics || topics;
        if (me) localStorage.setItem('snMe', JSON.stringify(me));
      }
      added = true;
      $('#own-name').value = '';
      $('#own-check').replaceChildren();
      $('#own').hidden = true;
      paintMine();
      update();
    } catch (e) { tell('Нет связи с сервером.', true); }
    finally { adding = false; }
  }

  // экран выбора: сверху лента, затем свои темы, затем что ещё можно добавить
  function board(stay) {
    if (!stay) show('result');
    $('#title').hidden = $('#sub').hidden = editing;
    $('#sub').textContent = 'Нажмите на темы, которые хотите добавить в ленту.';
    const inFeed = [...keep, ...picked];
    $('#block-feed').hidden = !inFeed.length;
    $('#keep').replaceChildren(...inFeed.map((name, i) => catRow(name, i, keep.has(name))));
    paintMine();
    const taken = owner ? CFG.own.concat(pendingOwn().map(p => p.name)) : [];   // уже есть среди своих
    const offer = pool.filter(n => !keep.has(n) && !picked.has(n) && !taken.some(t => same(t, n)));
    $('#block-more').hidden = !offer.length;
    $('#more').replaceChildren(...offer.map((name, i) => offerPill(name, i)));
    update();
  }

  // «что мы о вас поняли»: появляется после опроса и остаётся на странице
  let mine = null;   // темы по ответам последнего опроса
  function paintAbout(data) {
    const box = $('#about');
    box.hidden = !data;
    if (!data) return box.replaceChildren();
    const btn = (text, cls, click) => { const b = make('button', { type: 'button', className: cls, textContent: text }); b.addEventListener('click', click); return b; };
    const yes = btn('Да, похоже', data.agree === true ? 'on' : '', () => {
      data.agree = true; rpc('profile_rate', { p_token: token, p_ok: true }).catch(() => {}); paintAbout(data);
    });
    const no = btn('Не про меня', data.agree === false ? 'on' : '', () => {
      rpc('profile_rate', { p_token: token, p_ok: false }).catch(() => {});
      const say2 = make('textarea', { rows: 2, maxLength: 300, placeholder: 'Что не так или чего не хватает?' });
      box.replaceChildren(say2, make('div', { className: 'about-row' }));
      box.lastChild.append(btn('Переписать', 'on', () => { const v = say2.value.trim(); if (!v) return say2.focus(); describe(v, data); }),
        btn('Отмена', 'quiet', () => paintAbout(data)));
      say2.focus();
    });
    const drop2 = btn('Удалить', 'quiet', async () => {
      try { await rpc('profile_delete', { p_token: token }); } catch (e) { return say('Не удалилось: проверьте связь.'); }
      paintAbout(null);
    });
    const row = make('div', { className: 'about-row' });
    row.append(yes, no, drop2);
    const parts = [make('p', { className: 'about-head', textContent: 'Что мы о вас поняли' }), make('p', { textContent: data.about })];
    if (data.top) parts.push(make('p', { className: 'about-top', textContent: 'Такой широкий и редкий круг интересов — у ' + data.top + '% прошедших опрос.' }));
    box.replaceChildren(...parts, row);
  }
  async function describe(wrong, back) {
    const box = $('#about');
    box.hidden = false;
    box.replaceChildren(make('p', { className: 'about-head', textContent: 'Разбираемся в ваших ответах…' }));
    try {
      const r = await rpc('profile_save', { p_token: token, p_picks: mine || [], p_wrong: wrong });
      if (r.status === 'ok') return paintAbout(r);
      paintAbout(back || null);
      if (r.status === 'limit') say('Сегодня описание уже переписывали несколько раз: попробуйте завтра.');
    } catch (e) { paintAbout(back || null); }   // сервер без новой функции: страница работает по-прежнему
  }
  rpc('my_profile', { p_token: token }).then(d => { if (d && !mine) paintAbout(d); }).catch(() => {});

  function results() {
    pool = rank();
    // «предложенные опросом» — только то, что следует из ответов, без добавленных для полноты популярных
    try { localStorage.setItem('snPool', JSON.stringify(pool.filter(n => fromAnswers.has(n)))); } catch (e) {}
    picked = new Set();
    board();
    mine = pool.filter(n => fromAnswers.has(n));
    const chosen = have.filter(n => fromAnswers.has(n));   // уже добавленные в ленту тоже часть интересов
    mine = chosen.concat(mine).slice(0, 60);
    if (mine.length) describe('');
  }

  // лента уже собрана: показываем её темы и то, что предлагалось в прошлый раз
  function edit() {
    editing = true;
    keep = new Set(have);
    pool = lastPool().concat(CFG.popular).filter((n, i, all) => typeof n === 'string' && all.indexOf(n) === i && !have.includes(n))
                     .slice(0, 48);
    picked = new Set();
    board();
  }

  async function save() {
    const button = $('#save');
    button.disabled = true;
    try {
      const me = await rpc('me', { p_token: token });
      if (!me) throw new Error('session');
      const names = (editing ? [...keep, ...picked] : [...new Set([...me.builtins, ...picked])]).slice(0, 60);
      const saved = await rpc('set_builtins', { p_token: token, p_names: names });
      if (saved === 'limit') { button.disabled = false; return problem('На тарифе «' + plan.title + '» в ленте до ' + most() + ' готовых тем: снимите лишние.'); }
      if (saved !== 'ok') throw new Error('save');
      for (const id of drop) await rpc('delete_topic', { p_token: token, p_id: Number(id) });
      me.builtins = names;
      me.topics = (me.topics || []).filter(t => !drop.has(String(t.id)));
      localStorage.setItem('snMe', JSON.stringify(me));
      localStorage.setItem('snFeedDone', '1');
      location.assign('./?feed=' + Date.now());
    } catch (e) {
      button.disabled = false;
      problem('Не получилось сохранить. Проверьте связь и нажмите ещё раз.');
    }
  }

  addEventListener('resize', balance);

  $('#begin').addEventListener('click', () => { show('quiz'); question(); });
  $('#next').addEventListener('click', forward);
  $('#back').addEventListener('click', () => { if (step === 0) return editing ? board() : show('start'); step -= 1; question(); });
  $('#own-name').addEventListener('input', () => $('#own-check').replaceChildren());
  $('#own').addEventListener('submit', e => { e.preventDefault(); addOwn(); });
  $('#plus').addEventListener('click', openOwn);
  $('#again').addEventListener('click', () => { step = 0; answers = []; shown = []; show('quiz'); question(); });
  $('#save').addEventListener('click', save);
})();
</script>
</body>
</html>
"""
