#!/usr/bin/env python3
"""Книги часового цикла (`h24`, `h24r`) в ФОРМЕ свода Ladder — для приложения.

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

# Книги, которые видит приложение (владелец 29.12). Новая — его решением.
BOOKS = ("h24", "h24r")
FAMILY = "s8"
SIZING = "compound"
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
        "notes_en": [FUNDING_NOTE,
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
                     "It is judged on the forward record about 27 Jan."),
        "notes_en": [FUNDING_NOTE,
                     "The rule was FOUND on this same history, so the “with backtest” number is "
                     "in-sample: it shows what was found, not what to expect. The forward record "
                     "starts on 28 Dec — switch to “without backtest” to see only that."],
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
    return (_num(t.get("exit_px")) or _num(t.get("fill_out"))
            or _num((t.get("cum_out") or {}).get("mid")))


def _frame(t, since):
    """Общая часть строки ноги — поля, которые читает карточка позиции."""
    at = _num(t.get("opened_at"))
    px = _entry_px(t)
    size = _num(t.get("size")) or 0.0
    qty = (size / px) if px else None
    row = {
        "at": at, "sym": t.get("sym"), "side": t.get("side"),
        "arm": t.get("arm") or "gbm", "tid": t.get("tid"),
        "lev": 1.0, "margin": round(size, 2),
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


def closed_row(t, since=None):
    """Закрытая нога с деньгами — строка списка и строка статистики разом."""
    row = _frame(t, since)
    size = _num(t.get("size")) or 0.0
    usd = _num(t.get("pnl")) or 0.0
    nb = _num(t.get("net_bp"))
    row.update({
        "exit_ts": _num(TR.money_ts(t)),
        "usd": round(usd, 4),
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
    return round(nb / 1e4, 6), round(size * nb / 1e4, 4)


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


def state_of(key, trades, man, now=None):
    """Состояние книги для кеша сборщика: строки и статистика закрытых.

    Строится при смене файлов книги; открытые держатся СДЕЛКАМИ кассы — их
    переоценивает сборщик живой ценой на каждом ответе (`open_block`).
    """
    now = time.time() if now is None else float(now)
    since = _num((man or {}).get("since_ts"))
    start = TR.start_of(man or {})
    deposit = float(len(ARMS)) * float(start)
    sp = split(trades)
    rows = sorted((closed_row(t, since) for t in sp["closed"]),
                  key=lambda r: (r["exit_ts"] or 0.0, r["at"] or 0.0))
    fwd = [r for r in rows if not r["bt"]]
    # С какого дня идёт история книги и с какого — её пересчёт (владелец
    # 29.12: метка «from 2026-12-28» у `h24r` читалась как начало бэктеста,
    # а это день начала записи ВПЕРЁД). День — по первому ВХОДУ, UTC.
    ats = [r["at"] for r in rows if r.get("at")]
    bts = [r["at"] for r in rows if r["bt"] and r.get("at")]
    return {
        "history_since": _day(min(ats)) if ats else None,
        "backtest_since": _day(min(bts)) if bts else None,
        "key": key, "built_at": now, "since": since, "start": start, "deposit": deposit,
        "rows": rows,
        "all": stats_of(rows, deposit),
        "forward": stats_of(fwd, deposit),
        "n_forward": len(fwd), "n_restored": len(rows) - len(fwd),
        "open_trades": [slim(t) for t in sp["open"]],
        "cut": sorted((cut_row(t, since) for t in sp["cut"]), key=lambda r: r["at"] or 0.0),
        "skipped": sp["skipped"], "unpriced": sp["unpriced"],
        "legs": len(trades),
        "hold_h": (man or {}).get("horizon_h"),
    }


def open_block(state, now=None, lite=False):
    """Открытые ноги книги с отметкой — блок `open` ячейки."""
    now = time.time() if now is None else float(now)
    pos = sorted((open_row(t, state["since"], now) for t in state["open_trades"]),
                 key=lambda r: r["at"] or 0.0)
    priced = [p for p in pos if p["mark_usd"] is not None]
    out = {"positions": pos, "cut": [] if lite else state["cut"][-CUT_TAIL:],
           "cut_n": len(state["cut"]),
           # Сумма — только по ПЕРЕОЦЕНЁННЫМ, и их число рядом
           "mark_usd": (round(sum(p["mark_usd"] for p in priced), 2) if priced else None),
           "priced": len(priced), "at": round(now, 1), "sizing": SIZING}
    if priced:
        w = min(priced, key=lambda p: p["mark_frac"])
        out.update({"worst_frac": w["mark_frac"], "worst_sym": w["sym"],
                    "worst_usd": round(w["mark_usd"], 2)})
    return out


def cell_key(key, deposit):
    return f"{key}:{int(deposit)}"


def cell(state, now=None, focus=True, full=False):
    """Ячейка свода: та же форма, что `books[...]` у Ladder."""
    rows = state["rows"]
    n = len(rows)
    out = {
        "deposit": state["deposit"], "ruler": state["key"],
        "ruler_title": META[state["key"]]["title"],
        "sizing": SIZING, "slots": None, "ticket": None, "parts": None,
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
                    "no_outcome": len(state["cut"]), "legs": state["legs"]},
        "single": True,
    }
    if focus:
        shown = rows[-FULL_MAX:] if full else rows[-TAIL:]
        out["trades"] = shown
        out["trades_shown"] = len(shown)
        out["trades_cap"] = FULL_MAX
    else:
        out["trades_omitted"] = True
    return out


def ruler(key, state=None):
    m = META[key]
    return {"key": key, "family": FAMILY, "rule": "single", "single": True,
            "title": m["title"], "title_en": m["title_en"], "side": m["side"],
            "plain_en": m["plain_en"], "plain_en_short": m["plain_en_short"],
            "notes_en": list(m["notes_en"]),
            "branch": {"base": key, "rule": "single", "value": None, "default": True,
                       "title_en": m["branch_en"]},
            "capital": (state or {}).get("deposit"),
            "arms": len(ARMS), "start": (state or {}).get("start")}


def summary(states, errors=None, age_h=None, now=None, focus=None, full=None):
    """Весь ответ `/s8`: линейки, депозиты, ячейки — как у `/dca`.

    `states` — словарь ключ → состояние книги; книги, которой нет (не
    построилась), в нём нет, и её причина стоит в `errors` словами.
    """
    now = time.time() if now is None else float(now)
    errors = list(errors or [])
    keys = [k for k in BOOKS if k in states]
    out = {"present": bool(keys), "journal_present": True, "source": FAMILY,
           "sizings": [SIZING], "at": round(now, 1), "errors": errors,
           "age_h": (None if age_h is None else round(age_h, 1)),
           # «не измерено» ≠ свежо: возраст неизвестен — флаг молчит, а причина в `errors`
           "stale": bool(age_h is not None and age_h > STALE_H),
           "rulers": [ruler(k, states[k]) for k in keys],
           "deposits": sorted({states[k]["deposit"] for k in keys}),
           "rules": {"RULES": TR.CASH_RULES_VERSION,
                     "HOLD_H": next((states[k]["hold_h"] for k in keys
                                     if states[k].get("hold_h")), None),
                     "RULER_SINCE": {k: _day(states[k]["since"])
                                     for k in keys if states[k]["since"]},
                     # начало истории и начало пересчёта — по первому входу
                     "HISTORY_SINCE": {k: states[k]["history_since"] for k in keys
                                       if states[k]["history_since"]},
                     "BACKTEST_SINCE": {k: states[k]["backtest_since"] for k in keys
                                        if states[k]["backtest_since"]},
                     "FAMILY_SINCE": {}, "RULER_ORDER": keys},
           "books": {}}
    if not keys:
        out["why"] = ("the model books could not be built: " + "; ".join(errors)
                      if errors else "the model books are not on this machine")
        return out
    for k in keys:
        ck = cell_key(k, states[k]["deposit"])
        out["books"][ck] = cell(states[k], now, focus=(focus is None or focus == ck),
                                full=(full == ck))
    if focus:
        out["focus"] = focus
    return out


def marks(state, now=None):
    """Ответ `/s8_marks`: отметка открытых одной книги — как `/dca_marks`.

    Строка несёт `at` и `arm`: имя у этих книг НЕ ключ позиции (две руки и
    несколько часов держат одно имя разом), и отметка по одному имени легла
    бы не на ту ногу.
    """
    blk = open_block(state, now, lite=True)
    rows = [{"sym": p["sym"], "at": p["at"], "arm": p["arm"],
             "mark_frac": p["mark_frac"], "mark_usd": p["mark_usd"]}
            for p in blk["positions"]]
    return {"book": cell_key(state["key"], state["deposit"]), "at": blk["at"],
            "known": True, "rows": rows, "n": len(rows), "priced": blk["priced"],
            "mark_usd": blk["mark_usd"]}
