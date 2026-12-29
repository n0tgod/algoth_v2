"""Правило книги `h24rt`: шорт книги по повтору берётся только на самых оборотных монетах.

Решение владельца 2026-12-29 («на топ20 заводи») по замеру
`turn_rank_test.py`: книга `h24r`, оставленная только на 20 самых
оборотных монетах, на истории даёт +127.0 % против +106.6 % с funding,
бьёт случайный отбор того же размера (2 нуля из 100 не хуже) и держит
обе половины окна. Порог найден на тех же данных, на которых проверен, —
это ГИПОТЕЗА, и книга заведена затем, чтобы запись вперёд её доказала
или убила.

Правило живёт в одном месте: его зовут цикл (`train.turn_echo_cycle`),
замеры (`turn_rank_test.py`, `asset_types.py`) и суд (`h24rt_judge.py`).
Модуль без тяжёлых импортов.

Оборот монеты — сумма покупок и продаж за `WINDOW_H` часов СТРОГО ДО
часа сигнала: час сигнала в момент решения ещё пишется по именам, и
место по нему судило бы по успевшим (урок 16.10). Меньше `MIN_HOURS`
записанных часов в окне — оборот не измерен, нога не проходит. Место —
среди крипто-контрактов записи: не-крипто по разметке площадки в счёт
не идут.
"""
import numpy as np

TOP = 20                # нога берётся при месте по обороту не ниже этого
WINDOW_H = 24           # окно оборота, ч, строго до часа сигнала
MIN_HOURS = 12          # меньше записанных часов в окне — оборот не измерен
SOURCE_KEY = "h24r"     # чьи выборы книга фильтрует


def turn24(buy, sell):
    """Оборот за `WINDOW_H` часов, кончая колонкой ВКЛЮЧИТЕЛЬНО: матрица имён × часов.

    Час без обеих сторон оборота не записан: в сумму не идёт и в счёт
    записанных часов тоже. Записанных меньше `MIN_HOURS` — NaN.
    """
    ok = (buy == buy) & (sell == sell)
    turn = np.where(ok, buy + sell, 0.0).astype(np.float64)
    cs = np.concatenate([np.zeros((turn.shape[0], 1)), np.cumsum(turn, axis=1)], axis=1)
    cn = np.concatenate([np.zeros((turn.shape[0], 1)), np.cumsum(ok, axis=1)], axis=1)
    n_h = turn.shape[1]
    lo = np.maximum(np.arange(n_h) - (WINDOW_H - 1), 0)
    hi = np.arange(n_h) + 1
    s24 = cs[:, hi] - cs[:, lo]
    n24 = cn[:, hi] - cn[:, lo]
    return np.where(n24 >= MIN_HOURS, s24, np.nan)


def crypto_mask(syms, non_crypto):
    """Какие строки матрицы — крипто-контракты; `non_crypto` — множество имён вне счёта."""
    return np.array([s not in non_crypto for s in syms], dtype=bool)


def rank_col(t24, crypto, i, k):
    """Место имени `i` по обороту в колонке `k` среди крипто; None — не измерено."""
    if i is None or not 0 <= k < t24.shape[1]:
        return None
    col = t24[:, k]
    own = col[i]
    if own != own:
        return None
    return 1 + int(np.sum((col > own) & crypto))


def rank_before(t24, crypto, i, k_signal):
    """Место по обороту за окно СТРОГО до часа сигнала `k_signal`; None — не измерено."""
    return rank_col(t24, crypto, i, k_signal - 1)


def passes(rank):
    """Проходит ли нога правило; неизмеренное место не проходит."""
    return rank is not None and rank <= TOP
