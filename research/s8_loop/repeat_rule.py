"""Правило книги `h24r`: шорт берётся, только когда имя уже давно в листе.

Решение владельца 2026-12-28 («Завести бумажную книгу») по замеру
`h24_short_lab.py` / `h24_short_repeat.py`: у шортов книги 24 ч весь доход
живёт во входах, когда имя уже ≥ 12 раз стояло в шортах листа за
предыдущие сутки (обе руки, по часу); первые входы в имя дают ноль с
хвостом −603 %. Признак найден после просмотра 41 фильтра — это ГИПОТЕЗА,
и книга заведена затем, чтобы запись вперёд её доказала или убила.

Правило живёт в одном месте: его зовут и цикл (`train.repeat_echo_cycle`),
и суд (`h24r_judge.py`). Модуль без тяжёлых импортов.

Счёт знает только прошлое: считаются выборы источника за часы СТРОГО до
часа решения, в окне `WINDOW_H`. Выбор с нулевым размером — тоже решение
руки (как у согласной книги): устойчивость меряет модель, а не кассу.
"""
import bisect
import calendar
import time

MIN = 12                # столько раз имя стояло в шортах листа за окно
WINDOW_H = 24           # окно счёта, ч, строго до часа решения
SIDE = "short"          # книга берёт только шорты; лонгов в ней нет
SOURCE_KEY = "h24"      # чьи выборы она фильтрует


def hour_ts(hour):
    """Начало часа по ярлыку `ГГГГ-ММ-ДД-ЧЧ`; негодный ярлык — None."""
    try:
        return calendar.timegm(time.strptime(hour, "%Y-%m-%d-%H"))
    except (TypeError, ValueError):
        return None


def index(picks, side=SIDE):
    """{имя: [начала часов по возрастанию]} — по одному на (руку, час, имя)."""
    seen, by = set(), {}
    for p in picks or []:
        h0 = hour_ts(p.get("hour"))
        if h0 is None:
            continue
        arm = p.get("arm") or "gbm"
        for leg in p.get(side) or []:
            sym = leg.get("sym")
            k = (arm, h0, sym)
            if not sym or k in seen:
                continue
            seen.add(k)
            by.setdefault(sym, []).append(h0)
    for v in by.values():
        v.sort()
    return by


def count_at(idx, sym, hour, window_h=WINDOW_H):
    """Сколько раз имя стояло в листе за `window_h` часов СТРОГО до часа."""
    h1 = hour if isinstance(hour, (int, float)) else hour_ts(hour)
    ts = idx.get(sym)
    if h1 is None or not ts:
        return 0
    return bisect.bisect_left(ts, h1) - bisect.bisect_left(ts, h1 - window_h * 3600)


def keep(picks, hour, idx=None):
    """{имя: счёт} для имён, проходящих правило в этот час."""
    idx = index(picks) if idx is None else idx
    out = {}
    for sym in idx:
        n = count_at(idx, sym, hour)
        if n >= MIN:
            out[sym] = n
    return out
