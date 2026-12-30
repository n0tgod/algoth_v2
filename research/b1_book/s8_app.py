#!/usr/bin/env python3
"""Книги часового цикла (`h24`, `h24r`, `h24rt`, `h48b`) в ФОРМЕ свода Ladder — для приложения.

Решение владельца 29.12: «добавь h24 и h24r в приложение». Экран книги в
приложении читает свод Ladder (`/dca`): линейки, депозиты, ячейки
`books["линейка:депозит"]` с разрезами `all` / `forward`, открытыми и
хвостом сделок. Этот модуль перекладывает сделки кассы часового цикла в ту
же форму — отдельным ответом (`/s8`), свод Ladder он не трогает.

Чего здесь НЕТ — второй формулы денег:
  * деньги ноги, её размер и нетто — поля сделки, проставленные кассой
    (`trades.account`: `pnl`, `size`, `net_bp`); модуль их только читает;
  * итог, просадка, дни, концентрация — `book_stats.stats`, тот же код,
    что у книг Ladder;
  * отметка открытой — `size × unreal_net_bp / 1e4`, то же выражение, что
    у `trades.summary` (тест сверяет сумму с `unreal_pnl` числом).

Единица списка — НОГА (один выбор модели на 24 ч со своим размером и своим
сроком), как в кассе. Нога без денег (предел доли имени: размер 0) сделкой
не является и в счёт не входит — её число едет отдельным полем `skipped`.

Чем эти книги отличаются от Ladder — и что свод обязан сказать сам:
одиночный вход без лестницы и без плеча; капитал свой (две руки модели по
`START_BALANCE`), а не депозит на выбор; **funding в деньгах НЕ учтён**
(комиссия и проскальзывание — учтены): `notes_en` линейки.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(os.path.dirname(HERE), "s8_loop"),
           os.path.join(os.path.dirname(HERE), "dca_paper")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import trades as TR                                           # noqa: E402
import book_stats as BS                                       # noqa: E402
import rules as R                                             # noqa: E402

# Книги, которые видит приложение (владелец 29.12). Новая — его решением.
BOOKS = ("h24", "h24r", "h24rt", "h48b")
FAMILY = "s8"
# Депозиты и форматы размера — те же, что у книг Ladder (владелец 29.12:
# «чтобы депозит подстраивался под переключатели сверху»): один список на
# оба семейства, иначе переключатель каталога попадал бы в пустую ячейку.
# Депозит книги делится между руками модели поровну; каждая ячейка — СВОЙ
# прогон кассы (`recash`), а не умножение чисел: исполнение крупной ноги по
# лесенке дороже, потолок на имя и нехватка кассы режут по-разному.
DEPOSITS = tuple(R.DEPOSITS)
SIZINGS = tuple(R.SIZINGS)
SIZING = R.DEFAULT_SIZING
# Минимальный ордер площадки в кассе ЯЧЕЕК (владелец 29.12: «если сделка
# меньше $5, добавляем маржу, чтобы было $5, чтобы она открылась»): нога
# мельче пола поднимается до пола; не помещается в свободные деньги или в
# потолок имени — не открывается (`trades.account(min_size=)`). Записанная
# книга на капитале манифеста этим правилом НЕ считается: по ней идёт суд
# `h24r`, и её кассу до суда не трогают.
MIN_SIZE = float(R.MIN_NOTIONAL)
# Потолок имени не ниже ОДНОГО минимального ордера (решение владельца 29.12
# после замера `s8_loop/min_order_test.py`: «включаю минимальный ордер на
# имя сверх лимита 10 %»). Без этого рука на сложном проценте, чей счёт
# упал ниже 50 $, переставала торговать навсегда: 10 % счёта меньше 5 $.
# От 1000 $ правило не меняет ни цента.
MIN_OVER_CAP = True
MIN_RULE_EN = (f"Exchange minimum order ${MIN_SIZE:g}: a leg the cash sized smaller is raised to "
               f"${MIN_SIZE:g}. One ${MIN_SIZE:g} order per name is always allowed, even where "
               f"10 % of the account is less than ${MIN_SIZE:g}; a pick whose ${MIN_SIZE:g} does "
               "not fit the free cash is not opened.")
# Доля ног, ПОДНЯТЫХ до пола площадки, с которой ячейка несёт оговорку
# словами. Порог 10 % объявлен до прогона; мера сменена 29.12 после первого
# взгляда, и причина записана: прежняя («выборы, не открытые из-за пола»)
# считала и те выборы, которым потолок имени не давал денег и БЕЗ правила
# — у `h24r` таких 40 % в самой записанной книге, и оговорка горела на
# ячейках, где правило не изменило ни одной ноги. Поднятая нога — прямой
# счёт ядра (`min_bumped`): она забирает больше кассы, чем отводит книга,
# и именно это сужает состав.
BELOW_MIN_WARN = 0.10
TAIL = 200                     # хвост списка закрытых, как у свода Ladder
# Предел списка «целиком». У `h24` 24.5 тыс. закрытых ног: все разом — это
# 11 МБ ответа раз в минуту на телефон (свод Ladder на 71 МБ уже клал
# приложение, 06.11). Предел назван полем `trades_cap`, а статистика
# ячейки считается по ВСЕМ ногам и от него не зависит.
FULL_MAX = 3000
# Ноги «без исхода» (разбор не смог оценить выход) строками — только
# последние: у `h24` их 1874 с августа (сверка 29.12), и в списке позиций
# они вытеснили бы живое. Их ЧИСЛО едет целиком (`cut_n`,
# `skipped.no_outcome`): денег этих ног в результате книги нет.
CUT_TAIL = 50
STALE_H = 3.0                  # тот же порог, что у семейств Ladder
ARMS = ("gbm", "nn")

# Дальний жёсткий уровень шортов (владелец 29.12: «давай 285»). Числа — из
# правила `s8_loop/short_guard_rule.py`, а не из текста: уровень вход × 3.85.
GUARD_NOTE = ("Hard level on shorts, since 30 Dec: a short is closed when the hourly high reaches "
              "entry × 3.85 (a rise of 285 %), with a loss of exactly 3 position sizes (exit "
              "“liquidation”). Of 27 protection formats tested on 29 Dec only this far level kept the "
              "income; any closer exit cost 10–50 % of it. It is a floor for the rare coin that keeps "
              "rising, not a stop: a short can still lose up to three times its size.")
GUARD_NOTE_H24 = ("Hard level on shorts picked since 30 Dec: closed when the hourly high reaches "
                  "entry × 3.85 (a rise of 285 %), loss exactly 3 position sizes (exit “liquidation”). "
                  "Shorts picked before that day ran without it; this book’s history is not recomputed.")
GUARD_NOTE_BACK = ("The whole history is recomputed with this level. On it the level never fired "
                   "(largest rise against a short: 189 %), so the numbers are those of the book before.")

FUNDING_NOTE = ("Funding is NOT charged in this book’s money; fees and slippage are. "
                "In the 28 Dec review funding took about half of the short side’s result.")

META = {
    "h24": {
        "title": "24 ч · модель", "title_en": "24h model", "side": "both",
        "branch_en": "single entry · no leverage",
        "plain_en_short": "one entry per pick, no ladder, no leverage · 24 h term",
        "plain_en": ("The hourly model ranks every Bybit perpetual by its 24-hour forecast; two "
                     "independent model arms each take the top picks on both sides. One entry per "
                     "pick, no averaging, no leverage, exit when the 24-hour term ends. Each arm "
                     "keeps its own account, so one name can be held by both arms at once."),
        "notes_en": [FUNDING_NOTE, GUARD_NOTE_H24,
                     "Both sides are in this book. In the 28 Dec review its longs were at a loss and "
                     "shorts carried the result; the per-side tiles and daily rows show the split now."],
    },
    "h24r": {
        "title": "24 ч · шорт · повтор", "title_en": "24h model · repeat", "side": "short",
        "branch_en": "short · repeat ≥ 12 in 24 h",
        "plain_en_short": "shorts of the 24h model, only when the same name was picked ≥ 12 times in 24 h",
        "plain_en": ("A filter over the 24h model book: it takes a short only when the model has "
                     "picked the same name at least 12 times within the last 24 hours. One entry "
                     "per pick, no averaging, no leverage, exit when the 24-hour term ends. The rule "
                     "was found on 28 Dec; everything before that day is the same rule recomputed "
                     "over history (“with backtest”), and only later trades are a forward record. "
                     "It is judged on the forward record about 29 Jan."),
        "notes_en": [FUNDING_NOTE,
                     "The rule was FOUND on this same history, so the “with backtest” number is "
                     "in-sample: it shows what was found, not what to expect. The forward record "
                     "restarted on 30 Dec with the hard level — switch to “without backtest” to see "
                     "only that.",
                     GUARD_NOTE, GUARD_NOTE_BACK],
    },
    # Книга по обороту (владелец 29.12: «на топ20 заводи»): ноги книги по
    # повтору на 20 самых оборотных монетах. Правило — `s8_loop/turn_rule.py`.
    "h24rt": {
        "title": "24 ч · шорт · повтор · топ-20", "title_en": "24h model · repeat · top-20",
        "side": "short",
        "branch_en": "short · repeat ≥ 12 · top-20 by turnover",
        "plain_en_short": "shorts of the repeat book, only in the 20 most traded coins of the last 24 h",
        "plain_en": ("A filter over the repeat book: it keeps a short only when the coin is among the "
                     "20 most traded Bybit crypto perpetuals by turnover over the 24 hours before the "
                     "signal. Everything else is the repeat book: one entry per pick, no averaging, "
                     "no leverage, exit when the 24-hour term ends. The rule was found on 29 Dec; "
                     "everything before that day is the same rule recomputed over history "
                     "(“with backtest”), and only later trades are a forward record. "
                     "It is judged on the forward record about 29 Jan."),
        "notes_en": [FUNDING_NOTE,
                     "The top-20 cut was FOUND on this same history, so the “with backtest” number "
                     "is in-sample: it shows what was found, not what to expect. The forward record "
                     "restarted on 30 Dec with the hard level — switch to “without backtest” to see "
                     "only that.",
                     GUARD_NOTE, GUARD_NOTE_BACK,
                     "Most traded today does not mean large: the top-20 list changes every hour and "
                     "is mostly coins that are trading wildly right now."],
    },
    # Книга по повтору покупки (владелец 29.12: «Завести книгу»): шорт монеты,
    # которую модель ≥ 12 раз за сутки звала покупать; срок 48 ч. Правило —
    # `s8_loop/buy_repeat_rule.py`.
    "h48b": {
        "title": "48 ч · шорт · повтор покупки", "title_en": "24h model · buy repeat · 48h",
        "side": "short",
        "branch_en": "short against a repeated buy signal · 48 h",
        "plain_en_short": "short a coin the 24h model has called a buy ≥ 12 times in 24 h · 48 h term",
        "plain_en": ("This book trades AGAINST the 24h model. When the model has put the same coin among "
                     "its buy picks at least 12 times within the last 24 hours, the book shorts that coin "
                     "at the hour of the next buy signal. One entry per signal, no averaging, no leverage, "
                     "exit when the 48-hour term ends. A position cannot lose more than its own margin: "
                     "if the price rises 95 % above the entry, it is closed as a liquidation at −100 %. "
                     "The model's long picks lose money, and the more it "
                     "repeats a buy call, the more they lose; this book takes the other side. The rule was "
                     "found on 29 Dec; everything before that day is the same rule recomputed over history "
                     "(“with backtest”), and only later trades are a forward record. "
                     "It is judged on the forward record about 29 Jan."),
        "notes_en": ["Funding is NOT charged in this book’s money; fees and slippage are. "
                     "In the 29 Dec measurement funding cost this short about 0.4 % per trade.",
                     "The threshold and the 48-hour term were FOUND on this same history, so the "
                     "“with backtest” number is in-sample: it shows what was found, not what to expect. "
                     "The forward record restarted on 30 Dec with the loss cap — switch to “without backtest” "
                     "to see only that.",
                     "Recomputed trades are priced close to close with a flat 0.11 % round cost; forward "
                     "trades are priced on the recorded order book at entry and exit.",
                     "Loss cap, since 30 Dec: each position is an isolated 1× short. When the hourly high "
                     "reaches entry × 1.95 the position is closed with a loss of exactly its margin "
                     "(exit “liquidation”). The entry here is the close of the signal hour. "
                     "The whole history is recomputed with this cap.",
                     "The cap costs money in calm cases: on the history 50 positions hit it. 41 of them had "
                     "run to the 48-hour term before the cap, and there it turned a loss of 2 699 $ into "
                     "4 100 $ (100 $ tickets, 30 Dec recount). It is there for the rare coin that keeps "
                     "rising: without it eight shorts of one coin cost more than the book had ever earned."],
    },
}

CUT_WHY = ("the hourly review could not price the outcome: a gap in the record or the name "
           "left the universe")
WAIT_WHY = "term ended, waiting for the hourly review"


def _num(x):
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def _day(ts):
    return time.strftime("%Y-%m-%d", time.gmtime(float(ts)))


def sized(t):
    """Нога с деньгами: касса дала ей размер. Нулевой размер — отказ кассы."""
    return (_num(t.get("size")) or 0.0) > 0.0


def _entry_px(t):
    # У закрытой — цена исполнения по лесенке входа (её и считала касса);
    # у открытой её ещё нет, там цена входа сделки — от неё же идёт отметка.
    return _num(t.get("fill_in")) or _num(t.get("entry_px")) or _num(t.get("px_live"))


def _exit_px(t):
    # `thru_px` — цена уровня у ноги, закрытой пределом убытка: лесенки
    # выхода у неё нет, а точка выхода на графике нужна.
    return (_num(t.get("exit_px")) or _num(t.get("fill_out"))
            or _num((t.get("cum_out") or {}).get("mid"))
            or _num(t.get("thru_px")))


def _frame(t, since):
    """Общая часть строки ноги — поля, которые читает карточка позиции."""
    at = _num(t.get("opened_at"))
    px = _entry_px(t)
    size = _num(t.get("size")) or 0.0
    qty = (size / px) if px else None
    row = {
        "at": at, "sym": t.get("sym"), "side": t.get("side"),
        "arm": t.get("arm") or "gbm", "tid": t.get("tid"),
        "lev": 1.0, "margin": round(size, 4),
        "entry_px": px, "avg": px, "depth": 1,
        "fills": [[at, px, 1.0]],
        "walk": [{"at": at, "px": px, "w": 1.0, "avg": px, "dq": qty, "qty": qty}],
        "levels": {"avg": px, "term_ts": _num(t.get("closes_at")), "depth": 1,
                   "side": t.get("side")},
        # одиночный вход: у графика нет ответа `/dca_trades`, и это не дефект
        "single": True,
        # запись вперёд — с часа заведения книги (`since_ts` манифеста), то же
        # правило, что у суда `h24r_judge.rows_of`
        "bt": bool(since is not None and at is not None and at < since),
    }
    return row


def money_of(t):
    """Деньги закрытой ноги — ТЕМ ЖЕ выражением, что у кассы, до округления.

    Касса пишет в сделку копию, округлённую до цента (`pnl`), а счёт ведёт
    по неокруглённой: `size × net_bp / 1e4`. На депозите 100 $ нога стоит
    десятки центов, и её деньги округлились бы в ноль — статистика по
    округлённым копиям показала бы пустую книгу. Здесь то же выражение на
    тех же полях кассы; расхождение с кассой ловит `recash` числом: сумма
    по руке обязана дать её итоговый баланс.
    """
    return (_num(t.get("size")) or 0.0) * (_num(t.get("net_bp")) or 0.0) / 1e4


def closed_row(t, since=None):
    """Закрытая нога с деньгами — строка списка и строка статистики разом."""
    row = _frame(t, since)
    size = _num(t.get("size")) or 0.0
    usd = money_of(t)
    nb = _num(t.get("net_bp"))
    row.update({
        "exit_ts": _num(TR.money_ts(t)),
        "usd": round(usd, 6),
        # доля своего размера: нетто кассы в б.п.; у строки без него — деньги к размеру
        "pnl_frac": (round(nb / 1e4, 6) if nb is not None
                     else (round(usd / size, 6) if size else None)),
        "exit": t.get("exit_reason") or "срок",
        "exit_px": _exit_px(t), "tail": False,
    })
    return row


def mark_of(t):
    """(доля, доллары) отметки открытой ноги либо (None, None)."""
    nb, size = _num(t.get("unreal_net_bp")), _num(t.get("size")) or 0.0
    if nb is None or not size or t.get("state") != "открыта":
        return None, None
    return round(nb / 1e4, 6), round(size * nb / 1e4, 6)


def open_row(t, since=None, now=None):
    row = _frame(t, since)
    frac, usd = mark_of(t)
    row.update({"mark_frac": frac, "mark_usd": usd, "state": "open",
                "last_ts": now, "sched_end": _num(t.get("closes_at")),
                "cut_why": None})
    row["bt"] = False                       # у открытой пометки пересчёта не бывает
    if t.get("state") != "открыта":
        row["wait"] = WAIT_WHY
    return row


def cut_row(t, since=None):
    row = _frame(t, since)
    row.update({"mark_frac": None, "mark_usd": None, "state": "cut", "cut_why": CUT_WHY})
    row["bt"] = False
    return row


# Поля открытой ноги, которые читают `open_row`, `mark_of` и переоценка
# кассы (`trades.mark`): в кеше сборщика живёт только это — лесенки стакана
# в каждой ноге весят на порядок больше и показу не нужны.
OPEN_KEYS = ("state", "side", "sym", "arm", "tid", "hour", "opened_at", "closes_at",
             "size", "entry_px", "px_live", "fill_in", "cur_px", "unreal_bp",
             "unreal_net_bp")


def slim(t):
    return {k: t.get(k) for k in OPEN_KEYS if k in t}


def split(trades):
    """Ноги книги по состояниям; без денег — счётом, а не строками."""
    out = {"closed": [], "open": [], "cut": [], "skipped": 0, "unpriced": 0}
    for t in trades:
        st = t.get("state")
        if not sized(t):
            out["skipped"] += 1
            continue
        if st == "закрыта":
            if t.get("pnl") is None:
                out["unpriced"] += 1        # закрыта, а денег касса не поставила
            else:
                out["closed"].append(t)
        elif st == "без исхода":
            out["cut"].append(t)
        else:                               # открыта | ждёт разбора | вышла, ждёт разбора
            out["open"].append(t)
    return out


def _sides(rows):
    """Деньги и число ног по сторонам — сумма полей кассы, без новой меры."""
    got = {}
    for r in rows:
        g = got.setdefault(r.get("side") or "?", {"n": 0, "usd": 0.0, "wins": 0})
        g["n"] += 1
        g["usd"] += float(r["usd"])
        g["wins"] += 1 if float(r["usd"]) > 0 else 0
    return {k: {"n": g["n"], "usd": round(g["usd"], 2),
                "win": round(g["wins"] / g["n"], 3)} for k, g in got.items()}


def stats_of(rows, deposit):
    st = BS.stats(rows, deposit, ahead_of=lambda r: not r.get("bt"))
    if st is not None:
        st["sides"] = _sides(rows)
    return st


def recash(trades, man, deposit, sizing=SIZING, hold=None, **core):
    """Прогон КАССЫ книги на другом депозите и формате размера.

    Касса — чистая функция от сделок и стартового капитала, поэтому
    ячейка «депозит × формат» есть её повторный прогон на тех же сделках,
    а не пересчёт чисел здесь. Аргументы — те же, с какими книгу считает
    сборщик (`_book_view`): слоты и правило размера из манифеста. Депозит
    делится между руками поровну.

    Возвращает баланс по рукам. Касса правит сделки на месте — прежний
    срез `name_capped` снимается здесь, иначе он пережил бы прогон.

    `core` — ручки ядра для ЗАМЕРОВ правила минимального ордера
    (`min_size`, `min_over_cap`, `min_bump`); ячейки приложения их не
    передают и считаются действующим правилом (`MIN_SIZE`, `MIN_OVER_CAP`).
    """
    start = float(deposit) / len(ARMS)
    for t in trades:
        for k in ("name_capped", "min_bumped", "below_min"):
            t.pop(k, None)
    return {a: TR.account(trades, a, hold_h=hold or TR.HOLD_H,
                          slots=(man or {}).get("slots"),
                          sizing=(man or {}).get("sizing"), start=start,
                          compound=(sizing != R.SIZING_FIXED),
                          **{"min_size": MIN_SIZE, "min_over_cap": MIN_OVER_CAP,
                             **core})[1]
            for a in ARMS}


def state_of(key, trades, man, now=None, deposit=None, sizing=SIZING, balances=None):
    """Состояние ячейки для кеша сборщика: строки и статистика закрытых.

    Сделки — как их оставил прогон кассы ЭТОЙ ячейки (`recash`); без
    `deposit` — как посчитал сборщик, на капитале манифеста. Открытые
    держатся сделками кассы: их переоценивает сборщик живой ценой на
    каждом ответе (`open_block`). Строк в состоянии — только хвост
    (`FULL_MAX`): статистика считается здесь по всем, а держать все ноги
    всех ячеек в памяти сборщика незачем.
    """
    now = time.time() if now is None else float(now)
    since = _num((man or {}).get("since_ts"))
    if deposit is None:
        deposit = float(len(ARMS)) * float(TR.start_of(man or {}))
    deposit = float(deposit)
    start = deposit / len(ARMS)
    sp = split(trades)
    rows = sorted((closed_row(t, since) for t in sp["closed"]),
                  key=lambda r: (r["exit_ts"] or 0.0, r["at"] or 0.0))
    fwd = [r for r in rows if not r["bt"]]
    # С какого дня идёт история книги и с какого — её пересчёт (владелец
    # 29.12: метка «from 2026-12-28» у `h24r` читалась как начало бэктеста,
    # а это день начала записи ВПЕРЁД). День — по первому ВХОДУ, UTC.
    ats = [r["at"] for r in rows if r.get("at")]
    bts = [r["at"] for r in rows if r["bt"] and r.get("at")]
    # Размер ноги против пола площадки и против записанной лесенки: обе
    # меры — поля кассы, здесь только счёт. Нога мельче минимального ордера
    # не могла бы быть выставлена; нога крупнее записанной глубины оценена
    # по неполной лесенке (`filled: false`) — цена исполнения оптимистична.
    sizes = sorted(_num(t.get("size")) or 0.0 for t in sp["closed"])
    errors = []
    if balances:
        for a in ARMS:
            got = sum(money_of(t) for t in sp["closed"] if (t.get("arm") or "gbm") == a)
            want = float(balances.get(a, start)) - start
            if abs(got - want) > 0.02:
                errors.append(f"{R.cell_key(key, deposit, sizing)}: рука {a}: сумма ног "
                              f"{got:.2f} $ не равна итогу кассы {want:.2f} $")
    if balances and any(v < MIN_SIZE - 1e-9 for v in sizes):
        errors.append(f"{R.cell_key(key, deposit, sizing)}: после правила пола остались ноги "
                      f"мельче {MIN_SIZE:g} $")
    return {
        "history_since": _day(min(ats)) if ats else None,
        "backtest_since": _day(min(bts)) if bts else None,
        "key": key, "built_at": now, "since": since, "start": start, "deposit": deposit,
        "sizing": sizing, "cell": R.cell_key(key, deposit, sizing),
        "rows": rows[-FULL_MAX:], "n_rows": len(rows),
        "all": stats_of(rows, deposit),
        "forward": stats_of(fwd, deposit),
        "n_forward": len(fwd), "n_restored": len(rows) - len(fwd),
        "open_trades": [slim(t) for t in sp["open"]],
        "cut": sorted((cut_row(t, since) for t in sp["cut"]),
                      key=lambda r: r["at"] or 0.0)[-CUT_TAIL:],
        "cut_n": len(sp["cut"]),
        "skipped": sp["skipped"], "unpriced": sp["unpriced"],
        "legs": len(trades),
        "size_med": (round(sizes[len(sizes) // 2], 4) if sizes else None),
        # после правила пола таких быть не должно — число остаётся проверкой
        "below_min": sum(1 for v in sizes if v < R.MIN_NOTIONAL - 1e-9),
        # поднятые до пола — среди ног с деньгами; не открытые из-за пола —
        # среди ВСЕХ выборов книги (они без размера и в `skipped`)
        "bumped": sum(1 for t in trades if t.get("min_bumped") and sized(t)),
        "unplaced": sum(1 for t in trades if t.get("below_min")),
        "thin": sum(1 for t in sp["closed"] if t.get("filled") is False),
        "errors": errors,
        "hold_h": (man or {}).get("horizon_h"),
    }


def hold_common(one, keys):
    """Срок позиции, общий для всех книг ответа; сроки разные — None."""
    got = {one[k].get("hold_h") for k in keys if one[k].get("hold_h")}
    return got.pop() if len(got) == 1 else None


def canon_of(key, trades, man, cap=None):
    """Записанная книга — на капитале манифеста, как её посчитал сборщик.

    Не ячейка, а мерка: её деньги — сумма копий кассы (`pnl`, центы), та
    же, что у страниц сборщика (`book_days`). Свод несёт её рядом с
    ячейками, чтобы «ячейки считаны с тех же сделок, что страница» можно
    было сверить числом, а не поверить.
    """
    sp = split(trades)
    start = float(TR.start_of(man or {}))
    out = {"deposit": float(len(ARMS)) * start, "n": len(sp["closed"]),
           "usd": round(sum(_num(t.get("pnl")) or 0.0 for t in sp["closed"]), 2)}
    if cap:
        vals = [cap.get(a) for a in ARMS]
        out["balance"] = (round(sum(vals), 2) if all(v is not None for v in vals) else None)
    return out


def build_cells(key, trades, man, hold=None, now=None):
    """Все ячейки книги: депозит × формат, каждая — своим прогоном кассы."""
    out = {}
    for sizing in SIZINGS:
        for dep in DEPOSITS:
            bal = recash(trades, man, dep, sizing, hold)
            st = state_of(key, trades, man, now=now, deposit=dep, sizing=sizing, balances=bal)
            out[st["cell"]] = st
    return out


def open_block(state, now=None, lite=False):
    """Открытые ноги книги с отметкой — блок `open` ячейки."""
    now = time.time() if now is None else float(now)
    pos = sorted((open_row(t, state["since"], now) for t in state["open_trades"]),
                 key=lambda r: r["at"] or 0.0)
    priced = [p for p in pos if p["mark_usd"] is not None]
    # У ячейки не в фокусе позиции строками не едут (у `h24` их под двести на
    # каждую из восьми ячеек) — число `n` и сумма отметок остаются.
    out = {"positions": [] if lite else pos, "n": len(pos),
           "cut": [] if lite else state["cut"],
           "cut_n": state["cut_n"],
           # Сумма — только по ПЕРЕОЦЕНЁННЫМ, и их число рядом
           "mark_usd": (round(sum(p["mark_usd"] for p in priced), 2) if priced else None),
           "priced": len(priced), "at": round(now, 1), "sizing": state["sizing"]}
    if priced:
        w = min(priced, key=lambda p: p["mark_frac"])
        out.update({"worst_frac": w["mark_frac"], "worst_sym": w["sym"],
                    "worst_usd": round(w["mark_usd"], 2)})
    return out


def note_of(state):
    """Оговорка ячейки словами: (длинная, короткая) либо (None, None).

    Горит, когда заметная доля ног с деньгами поднята до пола площадки:
    каждая такая нога забирает больше кассы, чем отводит книга, и денег
    хватает меньшему числу выборов — ячейка торгует более узким составом,
    чем записанная книга. Рядом — сколько выборов осталось без денег всего.
    """
    picks = state["legs"]
    funded = picks - state["skipped"]
    if picks and funded <= 0:
        # Ни одной ноги с деньгами — доли считать не от чего, но молчать
        # нельзя: это самый тяжёлый случай, а не отсутствие оговорки.
        return ((f"At this deposit none of the {picks} picks could be opened: the ${MIN_SIZE:g} "
                 "exchange minimum does not fit the free cash."),
                f"no pick could be opened: ${MIN_SIZE:g} minimum does not fit this deposit")
    if funded <= 0 or state["bumped"] / funded < BELOW_MIN_WARN:
        return None, None
    pct = round(100.0 * state["bumped"] / funded)
    out = round(100.0 * state["skipped"] / picks)
    return ((f"At this deposit {state['bumped']} of {funded} legs ({pct} %) are raised to the "
             f"${MIN_SIZE:g} exchange minimum. Each takes more of the cash than the book intends, "
             f"so {state['skipped']} of {picks} picks ({out} %) get no money: this cell trades a "
             "narrower set of names than the recorded book."),
            f"{pct} % of legs raised to ${MIN_SIZE:g} minimum · {out} % of picks not funded")


def cell(state, now=None, focus=True, full=False):
    """Ячейка свода: та же форма, что `books[...]` у Ladder."""
    rows = state["rows"]
    n = state["n_rows"]
    note, note_short = note_of(state)
    out = {
        "deposit": state["deposit"], "ruler": state["key"],
        "ruler_title": META[state["key"]]["title"],
        "sizing": state["sizing"], "slots": None, "ticket": None, "parts": None,
        "arms": len(ARMS), "arm_start": state["start"],
        "all": state["all"], "forward": state["forward"],
        "forward_since": state["since"],
        "history_since": state["history_since"],
        "backtest_since": state["backtest_since"],
        "n_forward": state["n_forward"], "n_restored": state["n_restored"],
        # Комиссия и проскальзывание вычтены кассой у каждой ноги; funding —
        # нет, и это названо словами (`notes_en`), а не нулём в издержках.
        "costs": {"n": n, "applied": n, "not_measured": 0, "no_funding": 0,
                  "funding": "not charged"},
        "live_known": True,
        "open": open_block(state, now, lite=not focus),
        "n_journal": n,
        "trades_total": n,
        "skipped": {"no_size": state["skipped"], "unpriced": state["unpriced"],
                    "no_outcome": state["cut_n"], "legs": state["legs"]},
        "legs": {"size_med": state["size_med"], "below_min": state["below_min"],
                 "min_notional": R.MIN_NOTIONAL, "thin_book": state["thin"], "n": n,
                 "bumped": state["bumped"], "picks": state["legs"],
                 # Причину «без денег» по одной ноге честно не разделить (потолок
                 # имени, пустая касса и пол площадки связаны): общее число — в
                 # `skipped.no_size`, отдельного счёта «из-за пола» свод не несёт.
                 "unplaced": None},
        # Прежние поля оговорки (`warn_*`: «ноги мельче ордера — не выставить»)
        # пусты: сборка приложения 203–204 дописывала к ним «not tradable», а с
        # правилом пола это неправда. Новая оговорка — своими полями.
        "warn_en": None, "warn_short_en": None,
        "note_en": note, "note_short_en": note_short,
        "min_rule_en": MIN_RULE_EN,
        "single": True,
    }
    if focus:
        shown = rows if full else rows[-TAIL:]
        out["trades"] = shown
        out["trades_shown"] = len(shown)
        out["trades_cap"] = FULL_MAX
    else:
        out["trades_omitted"] = True
    return out


def ruler(key):
    m = META[key]
    return {"key": key, "family": FAMILY, "rule": "single", "single": True,
            "title": m["title"], "title_en": m["title_en"], "side": m["side"],
            "plain_en": m["plain_en"], "plain_en_short": m["plain_en_short"],
            "notes_en": list(m["notes_en"]),
            "branch": {"base": key, "rule": "single", "value": None, "default": True,
                       "title_en": m["branch_en"]},
            "arms": len(ARMS)}


BUILDING_EN = ("The model books are being rebuilt after a server restart; "
               "this takes about a minute.")
NOT_STARTED_EN = ("This book is registered, but the hourly cycle has not written it yet; "
                  "it appears after the next hourly pass.")


def summary(states, errors=None, age_h=None, now=None, focus=None, full=None, building=None,
            canon=None):
    """Весь ответ `/s8`: линейки, депозиты, ячейки — как у `/dca`.

    `states` — словарь ключ книги → {ключ ячейки → состояние}; книги,
    которой нет (не построилась), в нём нет, и её причина стоит в `errors`
    словами. `building` — книги, чьи ячейки сейчас строятся: без прошлого
    состояния их нет вовсе, и это сказано словами, а не пустым списком.
    """
    now = time.time() if now is None else float(now)
    errors = list(errors or [])
    building = [k for k in (building or []) if k in BOOKS]
    keys = [k for k in BOOKS if states.get(k)]
    for k in keys:
        for st in states[k].values():
            errors.extend(st.get("errors") or [])
    one = {k: next(iter(states[k].values())) for k in keys}
    deps = sorted({st["deposit"] for k in keys for st in states[k].values()})
    sizs = [z for z in SIZINGS if any(st["sizing"] == z for k in keys for st in states[k].values())]
    out = {"present": bool(keys), "journal_present": True, "source": FAMILY,
           "sizings": sizs or [SIZING], "at": round(now, 1), "errors": errors,
           "building": building,
           # записанная книга на своём капитале — мерка для сверки со страницей
           "canon": {k: v for k, v in (canon or {}).items() if k in keys},
           "age_h": (None if age_h is None else round(age_h, 1)),
           # «не измерено» ≠ свежо: возраст неизвестен — флаг молчит, а причина в `errors`
           "stale": bool(age_h is not None and age_h > STALE_H),
           "rulers": [ruler(k) for k in keys],
           "deposits": deps,
           "rules": {"RULES": TR.CASH_RULES_VERSION,
                     # Срок общий, пока он у всех книг один; разный — общего
                     # числа нет, и срок каждой книги едет в `RULER_HOLD_H`
                     # (с `h48b` сроки 24 и 48 ч: одно число на всех врало бы).
                     "HOLD_H": hold_common(one, keys),
                     "RULER_HOLD_H": {k: one[k]["hold_h"] for k in keys
                                      if one[k].get("hold_h")},
                     "RULER_SINCE": {k: _day(one[k]["since"])
                                     for k in keys if one[k]["since"]},
                     # начало истории и начало пересчёта — по первому входу
                     "HISTORY_SINCE": {k: one[k]["history_since"] for k in keys
                                       if one[k]["history_since"]},
                     "BACKTEST_SINCE": {k: one[k]["backtest_since"] for k in keys
                                        if one[k]["backtest_since"]},
                     "MIN_NOTIONAL": R.MIN_NOTIONAL, "MIN_RULE_EN": MIN_RULE_EN,
                     "FAMILY_SINCE": {}, "RULER_ORDER": keys},
           "books": {}}
    if not keys:
        out["why"] = (BUILDING_EN if building and not errors
                      else ("the model books could not be built: " + "; ".join(errors)
                            if errors else "the model books are not on this machine"))
        return out
    for k in keys:
        for ck, st in states[k].items():
            out["books"][ck] = cell(st, now, focus=(focus is None or focus == ck),
                                    full=(full == ck))
    if focus:
        out["focus"] = focus
    return out


def marks(state, now=None):
    """Ответ `/s8_marks`: отметка открытых одной ячейки — как `/dca_marks`.

    Строка несёт `at` и `arm`: имя у этих книг НЕ ключ позиции (две руки и
    несколько часов держат одно имя разом), и отметка по одному имени легла
    бы не на ту ногу.
    """
    blk = open_block(state, now)
    rows = [{"sym": p["sym"], "at": p["at"], "arm": p["arm"],
             "mark_frac": p["mark_frac"], "mark_usd": p["mark_usd"]}
            for p in blk["positions"]]
    return {"book": state["cell"], "at": blk["at"],
            "known": True, "rows": rows, "n": len(rows), "priced": blk["priced"],
            "mark_usd": blk["mark_usd"]}
