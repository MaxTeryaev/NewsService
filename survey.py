"""Опрос «Создайте свою ленту»: каталог тем, вопросы и страница survey.html.

Темы каталога составлены заранее и не требуют модерации. Новости по теме собираются, только когда её добавил хотя бы
один пользователь (см. load_catalog в news_portal.py): так расход нейросетей не растёт впустую.
"""
import json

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
        _opt("Для работы и денег", ["Инвестиции", "Стартапы"], ["Маркетинг", "Карьера"]),
        _opt("Отдохнуть и отвлечься", ["Кино", "Хайп"], ["Ютуб", "Путешествия"]),
        _opt("Узнавать новое о мире", ["Планета", "Космос"], ["Археология и история", "Мозг и биология"]),
        _opt("Что происходит в городах", ["Афиша"], ["Недвижимость", "Москва"])]},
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
        _opt("Своё дело", ["Малый бизнес"], ["Маркетинг"]), _opt("Карьерный рост", ["Карьера"]),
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


def render(font_src, logo_src, supabase_url, supabase_key, site=(), own=()):
    config = json.dumps({"url": supabase_url, "key": supabase_key, "questions": QUESTIONS, "popular": POPULAR,
                         "max": MAX_PICK,
                         "site": list(site), "own": list(own), "catalog": list(CATALOG)}, ensure_ascii=False).replace("</", "<\\/")
    font = (f'@font-face {{ font-family: "Coolvetica"; src: url({font_src}) format("truetype"); font-weight: 100 900; '
            f'font-display: block; }}') if font_src else ""
    logo = f'<img src="{logo_src}" alt="вкурсе.">' if logo_src else "вкурсе."
    return (PAGE.replace("__FONT__", font).replace("__LOGO__", logo)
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

  /* подборка: темы мягко проявляются на живом градиентном фоне, выбранные заливаются тем же градиентом */
  @property --ax { syntax: "<percentage>"; inherits: false; initial-value: 0%; }
  @property --ay { syntax: "<percentage>"; inherits: false; initial-value: 0%; }
  @property --bx { syntax: "<percentage>"; inherits: false; initial-value: 100%; }
  @property --by { syntax: "<percentage>"; inherits: false; initial-value: 15%; }
  @property --cx { syntax: "<percentage>"; inherits: false; initial-value: 30%; }
  @property --cy { syntax: "<percentage>"; inherits: false; initial-value: 100%; }
  @property --dx { syntax: "<percentage>"; inherits: false; initial-value: 100%; }
  @property --dy { syntax: "<percentage>"; inherits: false; initial-value: 100%; }
  @keyframes mesh {
    33% { --ax: 60%; --ay: 25%; --bx: 85%; --by: 75%; --cx: 0%; --cy: 65%; --dx: 45%; --dy: 100%; }
    66% { --ax: 90%; --ay: 0%; --bx: 20%; --by: 90%; --cx: 10%; --cy: 10%; --dx: 100%; --dy: 45%; }
    100% { --ax: 30%; --ay: 80%; --bx: 0%; --by: 10%; --cx: 80%; --cy: 30%; --dx: 75%; --dy: 100%; } }
  .group { margin: 44px 0 0; font-size: 12px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: #9A9A9A; }
  .pool { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px 8px; margin: 40px auto 0; max-width: 860px; }
  .group + .pool { margin-top: 18px; }
  /* такие же таблетки с серой обводкой, как темы на главной */
  .pick { border: 0; border-radius: 999px; background: #F1F1F1; color: #000; font: inherit; font-size: 15px; font-weight: 600;
    padding: 11px 19px; cursor: pointer; animation: arrive .9s cubic-bezier(.16,1,.3,1) backwards;
    animation-delay: calc(min(var(--i), 44) * 18ms); transition: background .45s ease; }
  .pill { display: inline-flex; align-items: center; gap: 6px; border-radius: 999px; background: #000; color: #fff;
    font-size: 15px; font-weight: 600; padding: 11px 8px 11px 19px; animation: arrive .9s cubic-bezier(.16,1,.3,1) backwards;
    animation-delay: calc(min(var(--i), 44) * 18ms); }
  .x { flex: none; width: 28px; height: 28px; border: 0; border-radius: 50%; background: #E9E9E9; color: #000;
    font: inherit; font-size: 18px; line-height: 28px; padding: 0; cursor: pointer; transition: background .3s ease; }
  .x:hover { background: #D8D8D8; }
  .pill .x { background: rgba(255,255,255,.2); color: #fff; }
  .pill .x:hover { background: rgba(255,255,255,.34); }
  .rows { display: flex; flex-direction: column; gap: 12px; max-width: 720px; margin: 20px auto 0; }
  .row { background: #F6F6F6; border-radius: 20px; padding: 16px 18px 16px; animation: arrive .9s cubic-bezier(.16,1,.3,1) backwards; }
  .row-head { display: flex; align-items: center; gap: 10px; }
  .row-name { flex: 1 1 auto; min-width: 0; font-size: 17px; font-weight: 600; overflow-wrap: anywhere; }
  .row-status { font-size: 13px; color: #8A8A8A; white-space: nowrap; }
  .row-sets { display: flex; flex-direction: column; gap: 10px; margin-top: 14px; }
  .set { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .set-label { width: 92px; font-size: 13px; color: #8A8A8A; }
  .seg { display: flex; flex-wrap: wrap; gap: 4px; background: #EAEAEA; border-radius: 999px; padding: 3px; }
  .seg button { border: 0; border-radius: 999px; background: transparent; color: #333; font: inherit; font-size: 14px;
    font-weight: 600; padding: 7px 13px; cursor: pointer; transition: background .3s ease, color .3s ease; }
  .seg button:hover { color: #000; }
  .seg button.on { background: #000; color: #fff; }
  .row-own { display: flex; gap: 8px; margin-top: 10px; }
  .row-own input { flex: 1 1 auto; min-width: 0; border: 0; border-radius: 999px; background: #fff; color: #000; font: inherit;
    font-size: 15px; padding: 9px 16px; outline: none; }
  .row-own button { border: 0; border-radius: 999px; background: #000; color: #fff; font: inherit; font-size: 14px;
    font-weight: 600; padding: 9px 16px; cursor: pointer; }
  .row-note { font-size: 13px; color: #8A8A8A; margin-top: 10px; }
  .row-note:empty { display: none; }
  .row-note.problem { color: #000; }
  .hint-line { font-size: 13px; line-height: 1.45; color: #8A8A8A; margin: 12px auto 0; max-width: 620px; text-align: center; }
  .advice { font-size: 13px; line-height: 1.45; color: #555; margin-top: 10px; }
  .advice:empty { display: none; }
  .advice button { border: 0; border-radius: 999px; background: #000; color: #fff; font: inherit; font-size: 13px; font-weight: 600; padding: 6px 13px; margin-left: 8px; cursor: pointer; }
  .plus { width: 44px; height: 44px; border: 0; border-radius: 50%; background: #F1F1F1; color: #000; font: inherit;
    font-size: 22px; line-height: 44px; padding: 0; cursor: pointer; align-self: center; margin-top: 8px; }
  .plus:hover { background: #E4E4E4; }
  @keyframes arrive { from { opacity: 0; transform: translateY(10px); filter: blur(4px); } }
  .pick:hover { background: #E4E4E4; }
  .own { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 8px; max-width: 460px;
    margin: 16px auto 0; }
  .own input { flex: 1 1 200px; min-width: 0; border: 0; border-radius: 999px; background: #F1F1F1; color: #000;
    font: inherit; font-size: 16px; padding: 12px 18px; outline: none; }
  .own input:focus { background: #E9E9E9; }
  .own input.secret { -webkit-text-security: disc; }
  .own button { border: 0; border-radius: 999px; background: #000; color: #fff; font: inherit; font-size: 15px; font-weight: 600;
    padding: 12px 22px; cursor: pointer; }
  .own p { flex: 1 1 100%; margin: 4px 0 0; font-size: 13px; line-height: 1.4; color: #9A9A9A; }
  .redo { border: 0; border-radius: 999px; background: #F1F1F1; color: #000; font: inherit; font-size: 16px;
    font-weight: 600; padding: 13px 26px; cursor: pointer; transition: background .45s ease, color .45s ease; }
  .redo:hover { background: #000; color: #fff; }
  .halo { position: fixed; inset: 0; pointer-events: none; z-index: 0; opacity: 0; transition: opacity 1.8s ease;
    background: radial-gradient(ellipse 60% 60% at var(--ax) var(--ay), #FFC233, rgba(255,194,51,0)),
      radial-gradient(ellipse 62% 62% at var(--bx) var(--by), #FFAE8C, rgba(255,174,140,0)),
      radial-gradient(ellipse 66% 66% at var(--cx) var(--cy), #FFE27A, rgba(255,226,122,0)),
      radial-gradient(ellipse 56% 56% at var(--dx) var(--dy), #F6B5EA, rgba(246,181,234,0)), #FFF1CC;
    -webkit-mask: radial-gradient(ellipse 78% 62% at 50% 44%, #000 12%, transparent 76%);
    mask: radial-gradient(ellipse 78% 62% at 50% 44%, #000 12%, transparent 76%); }
  .magic .halo { opacity: .7; animation: mesh 16s ease-in-out infinite alternate; }
  .bar { position: fixed; left: 0; right: 0; bottom: 0; z-index: 3; display: flex; flex-direction: column; align-items: center;
    gap: 2px; padding: 26px 16px 18px; background: linear-gradient(rgba(255,255,255,0), #fff 26px); }
  .problem { color: #000; font-size: 14px; }
  body.intro main { padding-bottom: 64px; }
  @media (max-width: 720px) {
    header { padding-top: 24px; } header img { height: 32px; }
    main { padding: 36px 16px 190px; }
    body.intro main { padding-bottom: 40px; }
    h1 { font-size: 28px; } .lead { font-size: 16px; }
    .opt { font-size: 16px; padding: 14px 20px; }
    .pool { gap: 8px 6px; margin-top: 28px; } .pick, .pill { font-size: 14px; padding: 9px 14px; }
    .pill { padding-right: 6px; } .set-label { width: 100%; } .row { padding: 14px 14px; }
    .group { margin-top: 32px; } .group + .pool { margin-top: 14px; } .own input { font-size: 16px; }
    .black { font-size: 17px; padding: 16px 30px; }
  }
  @media (prefers-reduced-motion: reduce) {
    .step, .opt.fresh { animation: none; }
    .pick, .magic .halo { animation: none; }
  }
</style>
</head>
<body class="intro">
<div class="halo"></div>
<header><a href="./">__LOGO__</a></header>
<main>
  <section id="start" class="step">
    <h1>Соберём вашу ленту</h1>
    <p class="lead">Ответьте на __COUNT__ коротких вопросов, и мы предложим темы, которые стоит читать именно вам.</p>
    <button type="button" class="black" id="begin">Начать</button>
    <p class="small">Опрос займёт 3–5 минут. Ответы не сохраняются: в вашем профиле останутся только выбранные темы, а список предложенных — в вашем браузере.</p>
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
      <button type="button" class="redo" id="again">&#8635;&ensp;Пройти опрос заново</button>
    </div>
    <p class="group" id="keep-title" hidden>В ленте</p>
    <div class="pool" id="keep" hidden></div>
    <p class="group">Мои темы</p>
    <p class="hint-line" id="mine-hint" hidden>Мало новостей — ослабьте строгость до «Всё». Слишком неважно — усильте до «Главное» или «Только главное».</p>
    <div class="rows" id="mine"></div>
    <form class="own" id="own" hidden autocomplete="off">
      <input id="own-name" type="text" maxlength="40" placeholder="Например, космический туризм">
      <input id="own-code" type="text" class="secret" autocomplete="off" autocapitalize="none" spellcheck="false" maxlength="100" placeholder="Код владельца" hidden>
      <button type="submit">Добавить</button>
      <p id="own-note"></p>
    </form>
    <p class="group" id="more-title" hidden>Можно добавить</p>
    <div class="pool" id="more"></div>
  </section>
</main>
<div class="bar" hidden>
  <button type="button" class="black" id="save" disabled>Выберите темы</button>
  <div class="small" id="note"></div>
</div>
<script>window.SURVEY = __CONFIG__;</script>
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
  const COUNTRIES = [['local', 'По местоположению'], ['world', 'Мир'], ['usa', 'США'], ['china', 'Китай'], ['india', 'Индия'], ['own', 'Своя…']];
  const COUNTRY_CODES = ['local', 'world', 'usa', 'china', 'india'];
  const KINDS = [['all', 'Все'], ['news', 'Новости'], ['analysis', 'Аналитика'], ['releases', 'Релизы'], ['opinion', 'Мнения']];
  const STRICTNESS = [[1, 'Всё'], [2, 'Важное'], [3, 'Главное'], [4, 'Только главное']];
  const SCHEDULES = [['daily', 'Каждый день'], ['weekdays', 'По будням'], ['every2', 'Раз в 2 дня']];
  const STATE = [[false, 'Идёт'], [true, 'Пауза']];
  const CUSTOM_COUNTRY = /^[A-Za-zА-Яа-яЁё][A-Za-zА-Яа-яЁё .-]{1,39}$/;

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
    $('#note').textContent = most() < 60 ? 'Готовых тем: ' + base + ' из ' + most() : pool.length ? 'За раз можно добавить до ' + CFG.max + ' тем' : '';
    $('#note').className = 'small';
  }

  // выбор в одном ряду: подсвечиваем нажатое сразу, без галочек и снятия выбора
  function seg(options, current, pick) {
    const box = make('div', { className: 'seg' });
    options.forEach(([value, label]) => {
      const b = make('button', { type: 'button', className: value === current ? 'on' : '', textContent: label });
      b.addEventListener('click', () => {
        box.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b));
        pick(value);
      });
      box.append(b);
    });
    return box;
  }
  function setting(label, options, current, pick) {
    const wrap = make('div', { className: 'set' });
    wrap.append(make('span', { className: 'set-label', textContent: label }), seg(options, current, pick));
    return wrap;
  }

  // строка своей темы: название, статус, страна / тип / строгость; удаляется только крестиком
  function topicRow(t) {
    const id = String(t.id);
    const row = make('div', { className: 'row' });
    const head = make('div', { className: 'row-head' });
    head.append(make('span', { className: 'row-name', textContent: t.name }));
    if (WORDS[t.status]) head.append(make('span', { className: 'row-status', textContent: WORDS[t.status] }));
    const x = make('button', { type: 'button', className: 'x', textContent: '×', title: 'Удалить тему' });
    x.setAttribute('aria-label', 'Удалить тему «' + t.name + '»');
    x.addEventListener('click', () => { drop.add(id); board(true); });
    head.append(x);

    const note = make('div', { className: 'row-note' });
    const custom = !COUNTRY_CODES.includes(t.country);
    const own = make('div', { className: 'row-own', hidden: !custom });
    const input = make('input', { type: 'text', maxLength: 40, placeholder: 'Страна или регион', value: custom ? t.country : '' });
    const accept = make('button', { type: 'button', textContent: 'Принять' });
    own.append(input, accept);

    const apply = async (patch, done) => {
      const cur = { country: t.country, kind: t.kind || 'all', strict: t.strict || 1, schedule: t.schedule || 'daily', paused: !!t.hold };
      const next = Object.assign({}, cur, patch);
      if (JSON.stringify(next) === JSON.stringify(cur)) return;
      note.className = 'row-note';
      note.textContent = 'Сохраняем…';
      try {
        if (next.country !== cur.country || next.kind !== cur.kind) {
          const r = await rpc('set_topic_settings', { p_token: token, p_id: Number(id), p_country: next.country, p_kind: next.kind });
          if (r !== 'ok') throw new Error(r);
        }
        if (next.strict !== cur.strict) {
          const r = await rpc('set_topic_strict', { p_token: token, p_id: Number(id), p_level: next.strict });
          if (r !== 'ok') throw new Error(r);
        }
        if (next.schedule !== cur.schedule || next.paused !== cur.paused) {
          const r = await rpc('set_topic_schedule', { p_token: token, p_id: Number(id), p_paused: next.paused, p_schedule: next.schedule });
          if (r !== 'ok') throw new Error(r);
        }
        Object.assign(t, next, { hold: next.paused });
        board(true);
        $('#note').textContent = done;
      } catch (e) {
        note.className = 'row-note problem';
        note.textContent = 'Не сохранилось: проверьте связь и попробуйте ещё раз.';
      }
    };
    accept.addEventListener('click', () => {
      const text = input.value.split(' ').filter(Boolean).join(' ');
      if (!CUSTOM_COUNTRY.test(text)) {
        note.className = 'row-note problem';
        note.textContent = 'Напишите название страны или региона буквами, от 2 до 40 знаков.';
        return;
      }
      apply({ country: text }, 'Принято: новости по стране «' + text + '». Тема пересоберётся при следующем обновлении.');
    });
    const countrySet = setting('Страна', COUNTRIES, custom ? 'own' : t.country, value => {
      if (value === 'own') { own.hidden = false; input.focus(); return; }
      own.hidden = true;
      apply({ country: value }, 'Сохранено. Тема пересоберётся при следующем обновлении.');
    });
    const sets = make('div', { className: 'row-sets' });
    sets.append(
      countrySet,
      setting('Тип', KINDS, t.kind || 'all', value => apply({ kind: value }, 'Сохранено. Тема пересоберётся при следующем обновлении.')),
      setting('Строгость', STRICTNESS, t.strict || 1, value => apply({ strict: Number(value) }, 'Сохранено. Тема пересоберётся при следующем обновлении.')),
      setting('Обновление', SCHEDULES, t.schedule || 'daily', value => apply({ schedule: value }, 'Расписание сохранено.')),
      setting('Сборка', STATE, !!t.hold, value => apply({ paused: value }, value ? 'Тема на паузе: новости не собираются.' : 'Сборка снова идёт.')));
    // подсказки: мало новостей — ослабить; много неинтересного по оценкам — усилить
    const advice = make('div', { className: 'advice' });
    const strict = t.strict || 1;
    const items = Array.isArray(t.items) ? t.items.length : 0;
    if (t.status === 'ready' && !t.hold) {
      if (items < 3) {
        advice.append('Новостей мало. ');
        if (strict > 1) {
          const b = make('button', { type: 'button', textContent: 'Ослабить строгость' });
          b.addEventListener('click', () => apply({ strict: strict - 1 }, 'Строгость ослаблена. Тема пересоберётся.'));
          advice.append(b);
        } else advice.append('Попробуйте тип «Все» и страну «Мир».');
      } else if (t.dislike != null && t.dislike >= 50 && strict < 4) {
        advice.append('По вашим оценкам много неинтересного (' + t.dislike + '%). ');
        const b = make('button', { type: 'button', textContent: 'Усилить строгость' });
        b.addEventListener('click', () => apply({ strict: strict + 1 }, 'Строгость усилена. Тема пересоберётся.'));
        advice.append(b);
      }
    }
    row.append(head, sets, advice, own, note);
    return row;
  }

  function fixedRow(name, status) {   // тема владельца: без настроек, удаляется на главной
    const row = make('div', { className: 'row' });
    const head = make('div', { className: 'row-head' });
    head.append(make('span', { className: 'row-name', textContent: name }));
    if (status) head.append(make('span', { className: 'row-status', textContent: status }));
    row.append(head);
    return row;
  }

  // пилюля темы в ленте: убрать можно только крестиком
  function pill(name, i, remove) {
    const p = make('span', { className: 'pill' });
    p.style.setProperty('--i', i);
    p.append(make('span', { textContent: name }));
    const x = make('button', { type: 'button', className: 'x', textContent: '×' });
    x.setAttribute('aria-label', 'Убрать «' + name + '» из ленты');
    x.addEventListener('click', () => { remove(); board(true); });
    p.append(x);
    return p;
  }
  function dropFeed(name) {
    if (keep.has(name)) keep.delete(name); else picked.delete(name);
    if (!pool.includes(name)) pool.push(name);
  }
  function offerPill(name, i) {   // предложенная тема: нажатие добавляет, снять нельзя — только удалить крестиком в ленте
    const b = make('button', { type: 'button', className: 'pick', textContent: name });
    b.style.setProperty('--i', i);
    b.addEventListener('click', () => { if (!room(true)) return; picked.add(name); board(true); });
    return b;
  }

  function paintMine() {
    const rows = topics.filter(t => !drop.has(String(t.id))).map(topicRow);
    if (owner) {
      CFG.own.forEach(n => rows.push(fixedRow(n, '')));
      pendingOwn().filter(p => !CFG.own.includes(p.name))
        .forEach(p => rows.push(fixedRow(p.name, p.error ? 'не получилось' : 'собираем')));
    }
    $('#mine-hint').hidden = !topics.length;
    const plus = make('button', { type: 'button', className: 'plus', textContent: '+', title: 'Добавить свою тему' });
    plus.setAttribute('aria-label', 'Добавить свою тему');
    plus.addEventListener('click', openOwn);
    $('#mine').replaceChildren(...rows, plus);
  }

  function openOwn() {
    $('#own').hidden = !$('#own').hidden;
    if ($('#own').hidden) return;
    $('#own-code').hidden = !owner || !!localStorage.getItem('snTopicsCode');
    tell(owner ? 'ИИ составит правило отбора и подберёт источники.'
      : 'Тема проходит проверку правил и появляется после одобрения. Новости по ней видите только вы, название видит '
        + 'владелец сайта. Не указывайте персональные данные.');
    $('#own-name').focus();
  }
  const tell = (text, bad) => { $('#own-note').textContent = text; $('#own-note').className = bad ? 'problem' : ''; };
  const ERRORS = { forbidden: 'Такая тема запрещена правилами сайта.', exists: 'Такая тема уже есть.',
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
    adding = true;
    try {
      if (owner) {
        if (CFG.own.concat(pendingOwn().map(p => p.name)).some(n => same(n, name))) return tell(ERRORS.exists, true);
        const code = localStorage.getItem('snTopicsCode') || $('#own-code').value.trim();
        if (!code) { $('#own-code').hidden = false; return tell('Введите код владельца.', true); }
        const rid = Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
        const r = await fetch(CFG.url + '/rest/v1/topic_requests', { method: 'POST',
          headers: { apikey: CFG.key, Authorization: 'Bearer ' + CFG.key, 'Content-Type': 'application/json', Prefer: 'return=minimal' },
          body: JSON.stringify({ rid: rid, action: 'add', name: name, code: code }) });
        if (!r.ok) return tell('Не отправилось (' + r.status + ').', true);
        localStorage.setItem('snTopicsCode', code);
        let list = [];
        try { list = JSON.parse(localStorage.getItem('snTopicsPending')) || []; } catch (e) {}
        list.push({ rid: rid, name: name, kind: 'news', at: Date.now() });
        localStorage.setItem('snTopicsPending', JSON.stringify(list));
      } else {
        const result = await rpc('add_topic', { p_token: token, p_name: name });
        if (result === 'limit') return tell(plan ? 'На тарифе «' + plan.title + '» своих тем: ' + plan.own + '. Больше — на странице «Тариф» в меню аккаунта.'
          : 'Лимит: две свои темы и пять попыток в день.', true);
        if (result !== 'ok') return tell(ERRORS[result] || 'Не получилось.', true);
        const me = await rpc('me', { p_token: token });
        topics = me && me.topics || topics;
        if (me) localStorage.setItem('snMe', JSON.stringify(me));
      }
      added = true;
      $('#own-name').value = '';
      $('#own').hidden = true;
      paintMine();
      update();
    } catch (e) { tell('Нет связи с сервером.', true); }
    finally { adding = false; }
  }

  // экран выбора: сверху лента (пилюли с крестиком), затем свои темы, затем что ещё можно добавить
  function board(stay) {
    if (!stay) show('result');
    $('#title').hidden = editing;
    $('#sub').textContent = editing ? 'Темы в ленте, их страна, тип новостей и строгость. Убрать тему — крестиком.'
                                    : 'Нажмите на темы, которые хотите добавить в ленту.';
    const inFeed = [...keep, ...picked];
    $('#keep-title').hidden = !inFeed.length;
    $('#keep').hidden = !inFeed.length;
    $('#keep').replaceChildren(...inFeed.map((name, i) => pill(name, i, () => dropFeed(name))));
    paintMine();
    const taken = owner ? CFG.own.concat(pendingOwn().map(p => p.name)) : [];   // уже есть среди своих
    const offer = pool.filter(n => !keep.has(n) && !picked.has(n) && !taken.some(t => same(t, n)));
    $('#more-title').hidden = !offer.length;
    $('#more').replaceChildren(...offer.map((name, i) => offerPill(name, i)));
    update();
  }

  function results() {
    pool = rank();
    // «предложенные опросом» — только то, что следует из ответов, без добавленных для полноты популярных
    try { localStorage.setItem('snPool', JSON.stringify(pool.filter(n => fromAnswers.has(n)))); } catch (e) {}
    picked = new Set();
    board();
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
  $('#own').addEventListener('submit', e => { e.preventDefault(); addOwn(); });
  $('#again').addEventListener('click', () => { step = 0; answers = []; shown = []; show('quiz'); question(); });
  $('#save').addEventListener('click', save);
})();
</script>
</body>
</html>
"""
