"""Telegram-бот «в курсе»: главные новости дня, личные новости из тем и привязка аккаунта.

    python tg_bot.py          — ответить на команды, разослать главное и личное (после сборки сайта)
    python tg_bot.py --poll   — только ответить на команды (раз в минуту)

Команды: /start, /stop (отписаться от главных), /latest, /link КОД (привязать аккаунт сайта), /unlink (отвязать).
Нужны секреты TELEGRAM_BOT_TOKEN и SUPABASE_SERVICE_KEY, без них бот выключен.
Токен стоит в адресе запросов, поэтому тексты сетевых ошибок в журнал не выводим: только их тип.
"""
import copy
import datetime
import os
import re
import sys
import time

import requests

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
KEY = os.environ.get("SUPABASE_SERVICE_KEY", "").strip()
PER_RUN = 3          # главных новостей за одну сборку
PERSONAL_PER_RUN = 5  # личных новостей одному аккаунту за одну сборку
IMPORTANCE = 9       # главное — только важное
HELP = ("Пришлю самые важные новости дня и, если вы подключили аккаунт, новости из ваших тем.\n"
        "/latest — главное за сегодня\n"
        "/link КОД — подключить аккаунт (код берётся в меню аккаунта на сайте)\n"
        "/unlink — отключить личные новости\n"
        "/stop — отписаться от главных новостей\n\nСайт: https://vkurse.space/")


def telegram(method, **body):
    """(ответ, код ошибки). Сетевой сбой — (None, 0)."""
    try:
        data = requests.post(f"https://api.telegram.org/bot{TOKEN}/{method}", json=body, timeout=20).json()
    except (requests.RequestException, ValueError) as e:
        print(f"  ! telegram {method}: {type(e).__name__}", file=sys.stderr)
        return None, 0
    if data.get("ok"):
        return data.get("result"), 200
    return None, int(data.get("error_code") or 0)


def db(method, table, params=None, body=None, prefer=""):
    from news_portal import SUPABASE_URL
    headers = {"apikey": KEY, "Authorization": f"Bearer {KEY}"}
    if prefer:
        headers["Prefer"] = prefer
    resp = requests.request(method, f"{SUPABASE_URL}/rest/v1/{table}", params=params, json=body, headers=headers, timeout=20)
    resp.raise_for_status()
    return resp.json() if method == "GET" else None


def rpc(name, **args):
    from news_portal import SUPABASE_URL
    headers = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}
    resp = requests.post(f"{SUPABASE_URL}/rest/v1/rpc/{name}", json=args, headers=headers, timeout=20)
    resp.raise_for_status()
    return resp.json()


# «подвели итоги года и назвали…» — оборот, а не событие
COMMON_STEMS = {"подве", "итоги", "назва", "издан", "главн", "лучши"}


def words_of(title):
    from news_portal import title_key
    return {w for w in title_key(str(title or "")) if w not in COMMON_STEMS and not re.fullmatch(r"20\d\d", w)}


def told_before(a, sent):
    """Эта ссылка уже уходила или то же событие под другим заголовком (другое издание, другая рубрика)."""
    if a.get("url") in sent:
        return True
    key = words_of(a.get("title"))
    for line in sent:
        if not line.startswith("t:"):
            continue
        old = words_of(line[2:])
        common = len(key & old)
        # трёх общих слов мало: «выставка в Москве пройдёт» есть у любой московской выставки
        if (common >= 4 and common / max(1, min(len(key), len(old))) >= 0.5) or (common >= 3 and common / len(key | old) >= 0.4):
            return True
    return False


def pick(items, sent, limit):
    """Первые limit новостей, о которых получатель ещё не знает. Отмечает их в sent: ссылку и заголовок."""
    fresh = []
    for a in items:
        if len(fresh) >= limit:
            break
        if a.get("url") and not told_before(a, sent):
            fresh.append(a)
            sent += [a["url"], "t:" + str(a.get("title") or "")]
    return fresh


def important(today):
    """Сегодняшние главные новости основных тем, прошедшие цензуру, самые важные первыми."""
    import news_portal as n
    items = [a for a in n.load_history().get(today, [])
             if a.get("category") in n.DEFAULT_BUILTINS and int(a.get("importance") or 0) >= IMPORTANCE
             and str(a.get("url", "")).startswith("http") and not n.forbidden_article(a)
             and not n.banned_source(a.get("source"), a["url"])]
    return sorted(items, key=lambda a: -int(a["importance"]))


def message(a):
    lead = str(a.get("lead") or "").strip()
    return "\n\n".join(x for x in (a["title"], lead, a["url"].split("#")[0]) if x)


def send(chat, text):
    """False — Telegram просит подождать. Кто заблокировал бота, тот удаляется из подписчиков и из привязки."""
    _, code = telegram("sendMessage", chat_id=chat, text=text)
    if code == 403:
        db("DELETE", "tg_subscribers", {"chat_id": f"eq.{chat}"})
        db("DELETE", "tg_links", {"chat_id": f"eq.{chat}"})
    time.sleep(.05)
    return code != 429


def link(chat, words):
    """/link КОД: проверяем код на сайте и привязываем чат. Код одноразовый и живёт 10 минут."""
    if len(words) < 2:
        return send(chat, "Чтобы подключить аккаунт, возьмите код в меню аккаунта на сайте и отправьте: /link КОД")
    answer = rpc("tg_consume", p_code=words[1], p_chat=chat)
    if answer == "ok":
        return send(chat, "Готово. Буду присылать новости из ваших тем. Отключить: /unlink")
    return send(chat, "Код не подошёл или устарел. Получите новый в меню аккаунта на сайте.")


def answer(state, today):
    updates, _ = telegram("getUpdates", offset=state.get("offset", 0), timeout=0, allowed_updates=["message"])
    for u in updates or []:
        state["offset"] = u["update_id"] + 1
        msg = u.get("message") or {}
        chat = (msg.get("chat") or {}).get("id")
        if not chat or (msg.get("chat") or {}).get("type") != "private":
            continue
        words = str(msg.get("text") or "").split()
        command = words[0].split("@")[0].lower() if words else ""
        if command == "/start":
            db("POST", "tg_subscribers", body={"chat_id": chat}, prefer="resolution=ignore-duplicates")
            send(chat, "Вы подписаны. " + HELP)
        elif command == "/stop":
            db("DELETE", "tg_subscribers", {"chat_id": f"eq.{chat}"})
            send(chat, "Вы отписаны от главных новостей. Вернуться: /start")
        elif command == "/latest":
            found = pick(important(today), [], 5)
            send(chat, "\n\n———\n\n".join(message(a) for a in found) if found
                 else "Сегодня самого важного пока не было. Всё остальное: https://vkurse.space/")
        elif command == "/link":
            link(chat, words)
        elif command == "/unlink":
            db("DELETE", "tg_links", {"chat_id": f"eq.{chat}"})
            send(chat, "Личные новости отключены. Подключить снова: /link КОД")
        else:
            send(chat, HELP)


def broadcast(state, today):
    sent = list(state.get("sent") or [])
    fresh = pick(important(today), sent, PER_RUN)   # без подписчиков тоже отмечаем: новый не получит вчерашнее
    if not fresh:
        return
    chats = [r["chat_id"] for r in db("GET", "tg_subscribers", {"select": "chat_id", "limit": "1000"})]
    for a in fresh:
        for chat in chats:
            if not send(chat, message(a)):
                break
    state["sent"] = sent[-600:]


def personal():
    """Новые новости из тем каждого подключённого аккаунта. Что уже отправлено, хранится в tg_links.sent."""
    for link_row in db("GET", "tg_links", {"select": "user_id,chat_id,sent", "limit": "1000"}):
        items = rpc("tg_items", p_user=link_row["user_id"])
        sent = list(link_row.get("sent") or [])
        fresh = pick(items, sent, PERSONAL_PER_RUN)
        if not fresh:
            continue
        for a in fresh:
            text = f"{a.get('topic', '')}\n\n" + "\n\n".join(x for x in (a.get("title"), a.get("lead"), a["url"].split('#')[0]) if x)
            if not send(link_row["chat_id"], text.strip()):
                break
        db("PATCH", "tg_links", {"user_id": f"eq.{link_row['user_id']}"}, body={"sent": sent[-600:]})


def main():
    if not TOKEN or not KEY:
        # молчать нельзя: без строки не видно, почему бот не отвечает
        print("  бот выключен: нет " + ("TELEGRAM_BOT_TOKEN" if not TOKEN else "SUPABASE_SERVICE_KEY"))
        return
    from news_portal import TZ
    today = datetime.datetime.now(TZ).date().isoformat()
    try:
        rows = db("GET", "tg_state", {"select": "data", "id": "eq.1"})
        state = dict(rows[0]["data"]) if rows else {}
        before = copy.deepcopy(state)
        try:
            answer(state, today)
            if "--poll" not in sys.argv:
                broadcast(state, today)
                personal()
            print(f"  бот: проверено, команд {'есть' if state.get('offset') != before.get('offset') else 'нет'}, "
                  f"подписчиков {len(db('GET', 'tg_subscribers', {'select': 'chat_id', 'limit': '1000'}))}, "
                  f"привязанных {len(db('GET', 'tg_links', {'select': 'chat_id', 'limit': '1000'}))}")
        finally:   # даже при сбое запоминаем, на что уже ответили и что отправили
            if state != before:
                db("POST", "tg_state", body={"id": 1, "data": state}, prefer="resolution=merge-duplicates")
    except (requests.RequestException, ValueError, KeyError) as e:
        print(f"  ! бот: {type(e).__name__} (выполнен ли новый auth.sql?)", file=sys.stderr)


if __name__ == "__main__":
    main()
