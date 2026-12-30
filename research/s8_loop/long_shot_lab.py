#!/usr/bin/env python3
"""Лонги по всему рынку: связки «корзина × триггер × выход» (владелец 30.12) — только чтение.

Вопрос владельца: «затестим, придумаем, разработаем различные связки для
лонг сделок… лонг-стратегии скорее работают на низколиквидных активах,
которые выстреливают очень хорошо в лонг».

Отличие от `h24_long_lab.py` (378 фильтров над лонгами, которые выбрала
МОДЕЛЬ: 0): здесь модели нет. Вход — событие цены и оборота на любом
крипто-перпе Bybit, корзины — по месту оборота, выходы — такие, что прибыль
может бежать. Сетка, деньги и критерии объявлены в журнале 30.12 ДО прогона
и повторены константами ниже.

Момент: сигнал по закрытию часа `k` (данные часа `k` включительно), вход по
его закрытию, путь — часы `k+1…`; в первый час пути известно только
закрытие. Ядро пути — зеркало `h24_long_lab.long_exit` на матрицах (сверка
тестом), трейлинг — добавлен здесь.

Отбор — только по ПОИСКУ (входы до `SPLIT`), подтверждение — на ПРОВЕРКЕ.
Лучшая ячейка после просмотра результатом не считается: рядом стоит мера
шума (связь поиска с проверкой по ячейкам).

Запуск на VPS: run research/s8_loop/long_shot_lab.py        — корзины по обороту последних суток
               run research/s8_loop/long_shot_lab.py size   — итерация вторая и последняя: корзины по
               привычному размеру монеты (медиана оборота за 30 суток), без пола 250 тыс. $
"""
import json
import os
import subprocess
import sys
import time
import warnings

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "dca_paper"))
import asset_types as AT                                      # noqa: E402
import h24_short_lab as LAB                                   # noqa: E402
import h24_short_real as HR                                   # noqa: E402
import turn_rule as TRN                                       # noqa: E402

OUT = os.path.join(HERE, "out")
BASE, HOUR, TICKET = HR.BASE, HR.HOUR, HR.TICKET

# --- объявлено до прогона (журнал 30.12) -------------------------------------
SPLIT = LAB.SPLIT                 # поиск < 2026-11-01 ≤ проверка
LISTED_H = 168                    # записан не меньше стольких часов до сигнала
MIN_TURN = 250000.0               # оборот за 24 ч строго до часа сигнала, $
FRESH_H = 24                      # триггер «свежий»: по имени его не было столько часов
FEE_BP = HR.FLAT_ROUND_BP         # комиссия круга
SLIP_BP = LAB.SLIP_OUT_DEFAULT    # проскальзывание на сторону не меньше этого…
STRESS_BP = LAB.STRESS_BP         # …и сверх него на выходе по стопу
THRU = LAB.THRU                   # тейк засчитан при проходе уровня насквозь
MIN_N_SEARCH, CHECK_MIN_N = 300, 150
T_MIN = 2.0
NULL_MAX = 0.05
SEEDS_MIN, SEEDS_PER_K, SEEDS_CAP = 200, 20, 2000
CROSS_MIN = 20                    # имён в корзине в час, чтобы было с чем сравнить
NOISE_MIN_S, NOISE_MIN_C = 100, 50
SHOT_H = 72
SHOTS = (0.30, 0.50, 1.00)
SHOT_RATIO = 1.5                  # «стреляют чаще» — не меньше чем в полтора раза: 10.9 % против 10.5 % есть шум
WORDS_TOP = 6                     # сколько подтверждённых назвать в выводе словами; остальные — числом
MEM_LIMIT_MB = 2500
FIELDS = ("mid_close", "mid_high", "mid_low", "buy", "sell", "spread_bp", "oi_usd", "liq_short")

BIG = 10 ** 9
BUCKETS = [("ALL", "все допущенные", 1, BIG), ("B1", "места 1–20", 1, 20), ("B2", "места 21–100", 21, 100),
           ("B3", "места 101–250", 101, 250), ("B4", "ниже 250", 251, BIG)]
LOW, TOP = "B4", "B1"             # посылка владельца: низколиквидные против самых оборотных
# Итерация вторая и последняя (журнал 30.12): место по ПРИВЫЧНОМУ размеру, без пола 250 тыс. $.
SIZE_DAYS, SIZE_MIN_DAYS = 30, 7  # размер монеты: медиана оборота 24 ч по стольким суточным отсчётам до сигнала
SIZE_MIN_TURN = 25000.0           # билет 100 $ не больше 0.4 % суточного оборота
SIZE_BUCKETS = [("ALL", "все допущенные", 1, BIG), ("S1", "размер: места 1–20", 1, 20), ("S2", "размер: места 21–100", 21, 100),
                ("S3", "размер: места 101–250", 101, 250), ("S4", "размер: места 251–400", 251, 400),
                ("S5", "размер: ниже 400", 401, BIG)]
SCHEMES = {
    "turn": {"buckets": BUCKETS, "low": LOW, "top": TOP, "min_turn": MIN_TURN, "out": "LONG-shot-lab",
             "title": "корзины по обороту последних суток", "top_word": "самых оборотных"},
    "size": {"buckets": SIZE_BUCKETS, "low": "S5", "top": "S1", "min_turn": SIZE_MIN_TURN, "out": "LONG-shot-lab-size",
             "title": "корзины по привычному размеру монеты (медиана оборота за 30 суток), без пола 250 тыс. $",
             "top_word": "крупных"},
}
EXITS = [{"key": "X24", "label": "срок 24 ч", "term": 24},
         {"key": "X72", "label": "срок 72 ч", "term": 72},
         {"key": "S10", "label": "стоп −10 % по закрытию, срок 72 ч", "term": 72, "stop": 0.10},
         {"key": "TR15", "label": "трейлинг 15 % от максимума, срок 168 ч", "term": 168, "trail": 0.15},
         {"key": "TP20", "label": "тейк +20 %, стоп −10 %, срок 72 ч", "term": 72, "stop": 0.10, "take": 0.20}]
PREMISE_EXIT = "X72"
TRIGGERS = [("ANY", "любой допущенный час"), ("BRK24", "закрытие выше максимума 24 ч"),
            ("BRK72", "закрытие выше максимума 72 ч"), ("BRK168", "закрытие выше максимума 168 ч"),
            ("IGN5", "час дал ≥ +5 %"), ("IGN10", "час дал ≥ +10 %"),
            ("VOLUP", "оборот часа ≥ 5 средних, час в плюсе"), ("VOLQ", "оборот часа ≥ 5 средних, ход < 1 %"),
            ("UP20", "рост за 24 ч ≥ 20 %"), ("UP50", "рост за 24 ч ≥ 50 %"),
            ("SQZ", "funding за сутки ≤ −0.3 %, цена выше"), ("OIUP", "открытый интерес за сутки ≥ +30 %, цена выше"),
            ("LIQS", "выкуп шортов ≥ 1 % оборота часа"), ("DIP", "≤ 0.8 максимума суток, час в плюсе"),
            ("QBRK", "размах 72 ч ≤ 10 %, час ≥ +3 %, оборот ≥ 3 средних")]
BASELINE = "ANY"
K_TERM, K_STOP, K_TAKE, K_TAKE_CLOSE = 1, 2, 3, 4


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


# --- путь -------------------------------------------------------------------

def walk(close, high, term, stop=None, trail=None, take=None):
    """Исход лонга для КАЖДОЙ клетки (имя, час сигнала) → (ход долей, часов до выхода, чем кончилось).

    Вход по закрытию часа сигнала. В каждом часе пути сначала стоп по
    закрытию, затем трейлинг от наибольшего закрытия с входа, затем тейк
    (в первый час — по закрытию, дальше — проходом максимума насквозь), в
    последний час — выход по сроку. Час без закрытия пропускается; нет
    закрытия в час срока — исход не измерен (NaN); срок выходит за конец
    данных — тоже, даже если стоп сработал бы раньше.
    """
    n, n_h = close.shape
    p0 = close.astype(np.float64)
    gross = np.full((n, n_h), np.nan, dtype=np.float32)
    off = np.zeros((n, n_h), dtype=np.int16)
    kind = np.zeros((n, n_h), dtype=np.int8)
    alive = np.isfinite(p0) & (p0 > 0)
    runmax = p0.copy() if trail is not None else None

    def put(w, hit, val, h, what):
        if hit.any():
            gross[:, :w][hit] = val[hit] if isinstance(val, np.ndarray) else val
            off[:, :w][hit] = h
            kind[:, :w][hit] = what
    for h in range(1, term + 1):
        w = n_h - h
        if w <= 0:
            break
        c, p, a = close[:, h:].astype(np.float64), p0[:, :w], alive[:, :w]
        fin = a & np.isfinite(c)
        with np.errstate(invalid="ignore", divide="ignore"):
            r = c / p - 1.0
        done = np.zeros(fin.shape, dtype=bool)
        if stop is not None:
            hit = fin & (c <= p * (1.0 - stop))
            put(w, hit, r, h, K_STOP)
            done |= hit
        if trail is not None:
            rm = runmax[:, :w]
            hit = fin & ~done & (c <= rm * (1.0 - trail))
            put(w, hit, r, h, K_STOP)
            done |= hit
            np.copyto(rm, np.where(fin & (c > rm), c, rm))
        if take is not None:
            lvl = p * (1.0 + take)
            if h == 1:
                hit = fin & ~done & (c >= lvl)
                put(w, hit, r, h, K_TAKE_CLOSE)
            else:
                hi = high[:, h:].astype(np.float64)
                hit = fin & ~done & np.isfinite(hi) & (hi >= lvl * (1.0 + THRU))
                put(w, hit, float(take), h, K_TAKE)
            done |= hit
        if h == term:
            hit = fin & ~done
            put(w, hit, r, h, K_TERM)
            done |= hit
        a &= ~done
    # Срок клетки обязан целиком лежать в данных: иначе у хвоста окна были бы измерены
    # только ранние выходы по стопу и тейку — отбор по исходу. Ядро отказывает так же.
    if term < n_h:
        gross[:, n_h - term:], off[:, n_h - term:], kind[:, n_h - term:] = np.nan, 0, 0
    else:
        gross[:], off[:], kind[:] = np.nan, 0, 0
    return gross, off, kind


def take_at(mat, off):
    """Значение матрицы в час выхода клетки: `mat[i, k + off[i, k]]`."""
    n, n_h = mat.shape
    idx = np.minimum(np.arange(n_h)[None, :] + off.astype(np.int64), mat.shape[1] - 1)
    return np.take_along_axis(mat, idx, axis=1)


def fund_mats(M, series_of):
    """Начисления funding по часам → (накопленная сумма ставок, первый и последний час ряда по имени).

    `C[i, m]` — сумма ставок начислений имени в часах ≤ m. Ряда нет —
    границы пустые: funding «не измерен», а не ноль.
    """
    n = max(M.row.values()) + 1 if M.row else 0
    n = max(n, next(iter(M.m.values())).shape[0])
    G = np.zeros((n, M.n_h), dtype=np.float64)
    lo = np.full(n, BIG, dtype=np.int64)
    hi = np.full(n, -BIG, dtype=np.int64)
    for sym, i in M.row.items():
        s = series_of(sym)
        if s is None or len(s[0]) == 0:
            continue
        tm, r = np.asarray(s[0], dtype=np.float64), np.asarray(s[1], dtype=np.float64)
        kk = np.floor((tm / 1000.0 - BASE) / HOUR).astype(np.int64)
        lo[i], hi[i] = kk[0], kk[-1]
        ok = (kk >= 0) & (kk < M.n_h)
        np.add.at(G[i], kk[ok], r[ok])
    return np.cumsum(G, axis=1), lo, hi


def long_funding_bp(C, lo, hi, off):
    """Funding лонга за срок клетки, б.п.: начисления часов k+1…k+off; NaN — ряд не покрывает.

    Та же граница, что у `HR.funding_bp` на [вход, выход): вход — начало
    часа k+1, выход — конец часа k+off; ряд обязан кончаться не раньше
    выхода.
    """
    n_h = C.shape[1]
    k = np.arange(n_h)[None, :]
    paid = take_at(C, off) - C
    covered = (lo[:, None] <= k + 1) & (hi[:, None] >= k + off + 1)
    return np.where(covered, -paid * 1e4, np.nan)


def net_bp(gross, off, kind, slip, fund):
    """Нетто лонга, б.п.: ход − комиссия − проскальзывание входа и выхода − стресс стопа + funding."""
    s_out = take_at(slip, off)
    s_out = np.where(np.isfinite(s_out), s_out, slip)
    s_out = np.where(kind == K_TAKE, 0.0, s_out)          # тейк стоит лимитом
    stress = np.where(kind == K_STOP, STRESS_BP, 0.0)
    out = gross.astype(np.float64) * 1e4 - FEE_BP - slip - s_out - stress + fund
    return np.where(kind > 0, out, np.nan).astype(np.float32)


# --- признаки и допуск --------------------------------------------------------

def lag(a, n):
    """Матрица, сдвинутая на `n` часов назад: `out[:, k] = a[:, k − n]`."""
    out = np.full(a.shape, np.nan, dtype=np.float64)
    if 0 < n < a.shape[1]:
        out[:, n:] = a[:, :-n]
    elif n == 0:
        out[:] = a
    return out


def roll_prev(a, spans, fn):
    """Экстремум за прошлые `N` часов (k−N…k−1) для каждого N из `spans`; меньше N/2 значений — NaN."""
    out, acc = {}, np.full(a.shape, np.nan, dtype=np.float64)
    cnt = np.zeros(a.shape, dtype=np.int16)
    fin = np.isfinite(a)
    for d in range(1, max(spans) + 1):
        if d < a.shape[1]:
            acc[:, d:] = fn(acc[:, d:], a[:, :-d])
            cnt[:, d:] += fin[:, :-d]
        if d in spans:
            out[d] = np.where(cnt >= d / 2.0, acc, np.nan)
    return out


def roll_next_max(a, n):
    """Наибольшее значение за следующие `n` часов (k+1…k+n); меньше n/2 значений — NaN."""
    acc = np.full(a.shape, np.nan, dtype=np.float64)
    cnt = np.zeros(a.shape, dtype=np.int16)
    fin = np.isfinite(a)
    for d in range(1, n + 1):
        if d < a.shape[1]:
            acc[:, :-d] = np.fmax(acc[:, :-d], a[:, d:])
            cnt[:, :-d] += fin[:, d:]
    return np.where(cnt >= n / 2.0, acc, np.nan)


def rank_of(val, crypto):
    """Место имени в часе по величине `val[:, k]` среди крипто: 1 + число крипто-имён со значением больше; NaN — не измерено."""
    n, n_h = val.shape
    out = np.full((n, n_h), np.nan, dtype=np.float32)
    for k in range(n_h):
        col = val[:, k]
        ok = np.isfinite(col)
        if not ok.any():
            continue
        pool = np.sort(col[crypto & ok])
        out[ok, k] = 1 + len(pool) - np.searchsorted(pool, col[ok], side="right")
    return out


def rank_matrix(t24, crypto):
    """Место по обороту за окно СТРОГО до часа сигнала (`TRN.rank_before`) — матрицей; NaN — не измерено."""
    return rank_of(lag(t24, 1), crypto)


def size_of(t24, days=SIZE_DAYS, min_days=SIZE_MIN_DAYS, chunk=64):
    """Привычный размер монеты: медиана оборота 24 ч по `days` суточным отсчётам строго до часа (k−1, k−25, …).

    Меньше `min_days` измеренных отсчётов — NaN: размер не измерен.
    """
    n, n_h = t24.shape
    out = np.full((n, n_h), np.nan, dtype=np.float64)
    for a in range(0, n, chunk):
        part = np.asarray(t24[a:a + chunk], dtype=np.float64)
        st = np.stack([lag(part, 1 + 24 * j) for j in range(days)])
        cnt = np.isfinite(st).sum(axis=0)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)       # срез из одних NaN — это и есть «не измерено»
            med = np.nanmedian(st, axis=0)
        out[a:a + chunk] = np.where(cnt >= min_days, med, np.nan)
    return out


def fresh(raw, span=FRESH_H):
    """Свежий триггер: по имени его не было `span` часов до этого часа."""
    cs = np.concatenate([np.zeros((raw.shape[0], 1), dtype=np.int32), np.cumsum(raw, axis=1, dtype=np.int32)], axis=1)
    k = np.arange(raw.shape[1])
    prior = cs[:, k] - cs[:, np.maximum(k - span, 0)]
    return raw & (prior == 0)


class Feat:
    """Всё, что известно по закрытию часа сигнала, и кто допущен."""

    def __init__(self, M, crypto, C, scheme="turn"):
        sch = SCHEMES[scheme]
        g = lambda f: M.m[f].astype(np.float64)               # noqa: E731
        self.close, self.high, self.low = g("mid_close"), g("mid_high"), g("mid_low")
        buy, sell = g("buy"), g("sell")
        self.turn_h = np.where(np.isfinite(buy) & np.isfinite(sell), buy + sell, np.nan)
        self.t24 = TRN.turn24(M.m["buy"], M.m["sell"])
        self.turn_prev = lag(self.t24, 1)                     # оборот 24 ч строго до часа сигнала
        if scheme == "size":
            self.size = size_of(self.t24)
            self.rank = rank_of(self.size, crypto)
        else:
            self.rank = rank_matrix(self.t24, crypto)
        with np.errstate(invalid="ignore", divide="ignore"):
            self.ret_1 = self.close / lag(self.close, 1) - 1.0
            self.ret_24 = self.close / lag(self.close, 24) - 1.0
            self.turn_rel = self.turn_h / (self.turn_prev / float(TRN.WINDOW_H))
            self.oi_24 = g("oi_usd") / lag(g("oi_usd"), 24) - 1.0
            self.liq_share = g("liq_short") / self.turn_h
        self.hi_prev = roll_prev(self.high, (24, 72, 168), np.fmax)
        self.lo_prev = roll_prev(self.low, (72,), np.fmin)
        self.fund_24 = C - lag(C, 24)                         # сумма ставок за сутки до сигнала
        sp = g("spread_bp")
        self.spread = sp
        self.slip = np.where(np.isfinite(sp), np.maximum(SLIP_BP, sp / 2.0), np.nan)
        n, n_h = self.close.shape
        first = np.full(n, BIG, dtype=np.int64)
        for sym, i in M.row.items():
            first[i] = M.first.get(sym, BIG)
        k = np.arange(n_h)[None, :]
        self.why = {"не крипто": ~crypto[:, None] & np.isfinite(self.close),
                    "записан меньше 168 ч": (k - first[:, None] < LISTED_H) & np.isfinite(self.close),
                    "оборот не измерен": ~np.isfinite(self.turn_prev) & np.isfinite(self.close),
                    "оборот ниже порога": (self.turn_prev < sch["min_turn"]) & np.isfinite(self.close),
                    "размер не измерен": ~np.isfinite(self.rank) & np.isfinite(self.turn_prev) & np.isfinite(self.close),
                    "спред не измерен": ~np.isfinite(self.slip) & np.isfinite(self.close)}
        self.elig = (crypto[:, None] & np.isfinite(self.close) & (self.close > 0)
                     & (k - first[:, None] >= LISTED_H) & np.isfinite(self.turn_prev)
                     & (self.turn_prev >= sch["min_turn"]) & np.isfinite(self.slip) & np.isfinite(self.rank))


def triggers(F):
    """Сырые триггеры (до свежести и допуска): имя → булева матрица. NaN в признаке — триггера нет."""
    with np.errstate(invalid="ignore"):
        c, r1, r24 = F.close, F.ret_1, F.ret_24
        rng72 = F.hi_prev[72] / F.lo_prev[72] - 1.0
        raw = {
            "BRK24": c > F.hi_prev[24], "BRK72": c > F.hi_prev[72], "BRK168": c > F.hi_prev[168],
            "IGN5": r1 >= 0.05, "IGN10": r1 >= 0.10,
            "VOLUP": (F.turn_rel >= 5.0) & (r1 > 0), "VOLQ": (F.turn_rel >= 5.0) & (np.abs(r1) < 0.01),
            "UP20": r24 >= 0.20, "UP50": r24 >= 0.50,
            "SQZ": (F.fund_24 <= -0.003) & (r24 > 0),
            "OIUP": (F.oi_24 >= 0.30) & (r24 > 0),
            "LIQS": (F.liq_share >= 0.01) & (F.turn_h > 0),
            "DIP": (c <= 0.8 * F.hi_prev[24]) & (r1 > 0),
            "QBRK": (rng72 <= 0.10) & (r1 >= 0.03) & (F.turn_rel >= 3.0),
        }
    out = {k: fresh(np.asarray(v, dtype=bool)) for k, v in raw.items()}
    out[BASELINE] = np.ones(F.close.shape, dtype=bool)
    return out


# --- счёт ячейки --------------------------------------------------------------

def t_days(day, usd):
    """t среднего дневной суммы по дням с выходами; меньше 5 дней — None."""
    if len(day) == 0:
        return None
    _, inv = np.unique(day, return_inverse=True)
    s = np.bincount(inv, weights=usd)
    if len(s) < 5 or float(np.std(s, ddof=1)) == 0.0:
        return None
    return float(np.mean(s) / (np.std(s, ddof=1) / np.sqrt(len(s))))


def cell_stats(I, K, net, off, mu, n_h):
    """Числа связки на наборе клеток: по периодам `search`, `check`, `all`."""
    out = {}
    r_all = net[I, K].astype(np.float64)
    ok = np.isfinite(r_all)
    out["unmeasured"] = int((~ok).sum())
    I, K, r = I[ok], K[ok], r_all[ok]
    o = off[I, K].astype(np.int64)
    t_in = BASE + (K + 1) * HOUR
    day = ((BASE + (K + o + 1) * HOUR) // 86400).astype(np.int64)
    usd = r / 1e4 * TICKET
    ex = r - mu[K]
    late_ok = (K + 1) < n_h
    r_late = np.full(len(r), np.nan)
    r_late[late_ok] = net[I[late_ok], K[late_ok] + 1]
    for per, m in (("search", t_in < SPLIT), ("check", t_in >= SPLIT), ("all", np.ones(len(r), dtype=bool))):
        n = int(m.sum())
        if n == 0:
            out[per] = {"n": 0}
            continue
        rr, uu, ii = r[m], usd[m], I[m]
        by_name = np.bincount(ii, weights=uu)
        top3 = float(np.sort(by_name)[-3:].sum()) if len(by_name) else 0.0
        by_day = np.bincount(np.unique(day[m], return_inverse=True)[1], weights=uu)
        e_ok = m & np.isfinite(ex)
        late = r_late[m]
        late = late[np.isfinite(late)]
        out[per] = {"n": n, "mean_pct": float(np.mean(rr)) / 100.0, "median_pct": float(np.median(rr)) / 100.0,
                    "sum_usd": float(uu.sum()), "t_day": t_days(day[m], uu), "win": float(np.mean(rr > 0)),
                    "worst_pct": float(rr.min()) / 100.0, "worst_day_usd": float(by_day.min()),
                    "shots": float(np.mean(rr >= 3000.0)), "names": int((by_name != 0).sum()),
                    "no_top3_usd": float(uu.sum()) - top3,
                    "ex_mean_pct": float(np.mean(ex[e_ok])) / 100.0 if e_ok.any() else None,
                    "t_ex": t_days(day[e_ok], ex[e_ok] / 1e4 * TICKET) if e_ok.any() else None,
                    "late_n": int(len(late)), "late_sum_usd": float(late.sum()) / 1e4 * TICKET if len(late) else None,
                    "late_mean_pct": float(np.mean(late)) / 100.0 if len(late) else None}
    return out


def cross_mean(net, bm):
    """Среднее нетто корзины по часу сигнала; меньше `CROSS_MIN` имён — NaN."""
    ok = bm & np.isfinite(net)
    cnt = ok.sum(axis=0)
    s = np.where(ok, net, 0.0).sum(axis=0, dtype=np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(cnt >= CROSS_MIN, s / np.maximum(cnt, 1), np.nan)


def is_selected(c):
    s = c["search"]
    return bool(c["trigger"] != BASELINE and s.get("n", 0) >= MIN_N_SEARCH and s["mean_pct"] > 0
                and (s["t_day"] or 0) >= T_MIN and (s["t_ex"] or 0) >= T_MIN)


def null_share(I, K, net, bm, seeds, rng):
    """Доля случайных наборов не хуже: те же корзина, дни входа и число входов в день; период — проверка."""
    r = net[I, K].astype(np.float64)
    t_in = BASE + (K + 1) * HOUR
    m = np.isfinite(r) & (t_in >= SPLIT)
    if not m.any():
        return None
    real = float(np.mean(r[m]))
    d_tr = ((BASE + (K[m] + 1) * HOUR) // 86400).astype(np.int64)
    days, cnt = np.unique(d_tr, return_counts=True)
    pi, pk = np.nonzero(bm & np.isfinite(net))
    pd_ = ((BASE + (pk + 1) * HOUR) // 86400).astype(np.int64)
    tot = np.zeros(seeds)
    n = 0
    for d, c in zip(days, cnt):
        pool = net[pi[pd_ == d], pk[pd_ == d]].astype(np.float64)
        if len(pool) == 0:
            continue
        tot += pool[rng.integers(0, len(pool), size=(seeds, int(c)))].sum(axis=1)
        n += int(c)
    if n == 0:
        return None
    return float(np.mean(tot / n >= real))


def check_of(c, k_sel):
    v = c["check"]
    if not v.get("n"):
        return {"n": False, "sum_pos": False, "t_day": False, "t_ex": False, "no_top3": False, "late": False, "null": False}
    return {"n": v["n"] >= CHECK_MIN_N, "sum_pos": v["sum_usd"] > 0, "t_day": (v["t_day"] or 0) >= T_MIN,
            "t_ex": (v["t_ex"] or 0) >= T_MIN, "no_top3": v["no_top3_usd"] > 0,
            "late": (v["late_sum_usd"] or 0) > 0,
            "null": c.get("null") is not None and c["null"] <= NULL_MAX / max(k_sel, 1)}


def spearman(a, b):
    if len(a) < 5:
        return None
    ra, rb = np.argsort(np.argsort(a)).astype(float), np.argsort(np.argsort(b)).astype(float)
    if np.std(ra) == 0 or np.std(rb) == 0:
        return None
    return float(np.corrcoef(ra, rb)[0, 1])


def noise_of(cells):
    """Отличим ли перебор от шума: связь поиска с проверкой по ячейкам (ANY не в счёт).

    Мера — ПРЕВЫШЕНИЕ над своей корзиной в тот же час, а не сама сделка: ход
    рынка, помноженный на срок выхода, одинаков у половин и связывает ячейки
    сам по себе (на случайном блуждании со сносом сырая связь +0.55).
    """
    use = [c for c in cells if c["trigger"] != BASELINE and c["search"].get("n", 0) >= NOISE_MIN_S
           and c["check"].get("n", 0) >= NOISE_MIN_C and c["search"].get("ex_mean_pct") is not None
           and c["check"].get("ex_mean_pct") is not None]
    if len(use) < 5:
        return {"cells": len(use), "corr": None}
    s = np.array([c["search"]["ex_mean_pct"] for c in use])
    k = np.array([c["check"]["ex_mean_pct"] for c in use])
    ps, pc = float(np.mean(s > 0)), float(np.mean(k > 0))
    return {"cells": len(use), "corr": spearman(s, k), "pos_search": int((s > 0).sum()), "pos_check": int((k > 0).sum()),
            "pos_both": int(((s > 0) & (k > 0)).sum()), "pos_both_expected": round(len(use) * ps * pc, 1)}


def shoots_more(lo, hi):
    """П1: доля часов перед выстрелом у нижней корзины больше, чем у верхней, не меньше чем в `SHOT_RATIO` раз — в ОБЕИХ половинах."""
    pairs = [(lo.get("shot_" + p), hi.get("shot_" + p)) for p in ("search", "check")]
    return all(a is not None and b is not None and a > 0 and a >= SHOT_RATIO * b for a, b in pairs)


def premise(F, masks, cells, scheme="turn"):
    """Посылка владельца: стреляют ли низколиквидные чаще и зарабатывает ли на них лонг сам по себе."""
    with np.errstate(invalid="ignore", divide="ignore"):
        up = roll_next_max(F.high, SHOT_H) / F.close - 1.0
    k = np.arange(F.close.shape[1])[None, :]
    t_in = BASE + (k + 1) * HOUR
    rows = {}
    any_of = {(c["bucket"], c["exit"]): c for c in cells if c["trigger"] == BASELINE}
    sch = SCHEMES[scheme]
    LOW, TOP = sch["low"], sch["top"]
    for key, label, _, _ in sch["buckets"]:
        bm = masks[key]
        ok = bm & np.isfinite(up)
        row = {"label": label, "names_per_hour": float(np.median(bm.sum(axis=0)[bm.sum(axis=0) > 0])) if bm.any() else None,
               "spread_bp": float(np.nanmedian(np.where(bm, F.spread, np.nan))) if bm.any() else None,
               "turn_usd": float(np.nanmedian(np.where(bm, F.turn_prev, np.nan))) if bm.any() else None,
               "shots": {str(s): (float(np.mean(up[ok] >= s)) if ok.any() else None) for s in SHOTS}}
        for per, pm in (("search", t_in < SPLIT), ("check", t_in >= SPLIT)):
            c = any_of.get((key, PREMISE_EXIT))
            row[per] = (c or {}).get(per, {"n": 0})
            okp = ok & pm
            row["shot_" + per] = float(np.mean(up[okp] >= SHOTS[0])) if okp.any() else None
        rows[key] = row
    lo, hi = rows[LOW], rows[TOP]
    p1 = shoots_more(lo, hi)
    have = all(rows[b][p].get("n", 0) > 0 for b in (LOW, TOP) for p in ("search", "check"))
    p2 = have and all(rows[LOW][p]["mean_pct"] > rows[TOP][p]["mean_pct"] for p in ("search", "check"))
    p3 = have and all(rows[LOW][p]["mean_pct"] > 0 for p in ("search", "check"))
    return {"rows": rows, "low": LOW, "top": TOP, "P1_shoot_more": bool(p1), "P2_low_beats_top": bool(p2), "P3_low_positive": bool(p3),
            "measured": bool(have)}


def run(M, crypto, series_of, say=log, seed=20261230, scheme="turn"):
    BUCKETS = SCHEMES[scheme]["buckets"]
    C, lo, hi = fund_mats(M, series_of)
    F = Feat(M, crypto, C, scheme)
    say(f"признаки готовы: клеток допущено {int(F.elig.sum())}, память {AT.mem_mb():.0f} МБ")
    excluded = {k: int(v.sum()) for k, v in F.why.items()}
    masks = {key: F.elig & (F.rank >= a) & (F.rank <= b) for key, _, a, b in BUCKETS}
    trig = triggers(F)
    n_h = F.close.shape[1]
    cells, keep = [], {}
    no_fund = {}
    for ex in EXITS:
        gross, off, kind = walk(M.m["mid_close"], M.m["mid_high"], ex["term"], ex.get("stop"), ex.get("trail"), ex.get("take"))
        fund = long_funding_bp(C, lo, hi, off)
        net = net_bp(gross, off, kind, F.slip, fund)
        no_fund[ex["key"]] = int((F.elig & (kind > 0) & ~np.isfinite(fund)).sum())
        del gross, kind, fund
        for bkey, _, _, _ in BUCKETS:
            bm = masks[bkey]
            mu = cross_mean(net, bm)
            for tkey, _ in TRIGGERS:
                I, K = np.nonzero(trig[tkey] & bm)
                c = {"bucket": bkey, "trigger": tkey, "exit": ex["key"], "key": f"{tkey}/{bkey}/{ex['key']}"}
                c.update(cell_stats(I, K, net, off, mu, n_h))
                c["selected"] = is_selected(c)
                if c["selected"]:
                    keep[c["key"]] = (I, K, net, bm)
                cells.append(c)
        if not any(v[2] is net for v in keep.values()):
            del net
        say(f"выход {ex['key']}: ячеек {len(cells)}, отобрано {len(keep)}, память {AT.mem_mb():.0f} МБ")
        if AT.mem_mb() > MEM_LIMIT_MB:
            raise MemoryError(f"память {AT.mem_mb():.0f} МБ выше предела {MEM_LIMIT_MB}")
    k_sel = len(keep)
    seeds = min(SEEDS_CAP, max(SEEDS_MIN, SEEDS_PER_K * k_sel))
    rng = np.random.default_rng(seed)
    for c in cells:
        if c["selected"]:
            I, K, net, bm = keep[c["key"]]
            c["null"] = null_share(I, K, net, bm, seeds, rng)
            c["crit"] = check_of(c, k_sel)
            c["confirmed"] = all(c["crit"].values())
    prem = premise(F, masks, cells, scheme)
    return {"scheme": scheme, "cells": cells, "selected": k_sel, "seeds": seeds, "null_floor": 1.0 / seeds,
            "confirmed": [c["key"] for c in cells if c.get("confirmed")],
            "noise": noise_of(cells), "premise": prem, "excluded": excluded, "no_funding": no_fund,
            "eligible": int(F.elig.sum()), "names": int(F.elig.any(axis=1).sum()),
            "hours": [int(np.nonzero(F.elig.any(axis=0))[0].min()), int(np.nonzero(F.elig.any(axis=0))[0].max())]
            if F.elig.any() else None}


# --- отчёт --------------------------------------------------------------------

def _p(x, nd=2):
    return "—" if x is None else f"{x:+.{nd}f} %".replace("-", "−")


def _u(x):
    return "—" if x is None else f"{x:+,.0f} $".replace(",", " ")


def _t(x):
    return "—" if x is None else f"{x:+.1f}"


def _s(x):
    return "—" if x is None else f"{x * 100:.2f} %"


SAID = {"n": f"сделок ≥ {CHECK_MIN_N}", "sum_pos": "Σ > 0", "t_day": f"t по дням ≥ {T_MIN:g}",
        "t_ex": f"t над своей корзиной ≥ {T_MIN:g}", "no_top3": "Σ без трёх лучших имён > 0",
        "late": "вход часом позже: Σ > 0", "null": "случайные наборы не лучше"}
TNAME = dict(TRIGGERS)
BNAME = {k: lab for sch in SCHEMES.values() for k, lab, _, _ in sch["buckets"]}
XNAME = {e["key"]: e["label"] for e in EXITS}


def words(res):
    """Вывод словами — только из чисел результата."""
    L = []
    pr = res["premise"]
    if not pr["measured"]:
        L.append("Посылка не измерена: в одной из корзин или половин нет сделок.")
    else:
        lo, hi = pr["rows"][pr["low"]], pr["rows"][pr["top"]]
        top_word = SCHEMES[res.get("scheme", "turn")]["top_word"]
        L.append(f"Посылка «низколиквидные стреляют чаще» (не меньше чем в {SHOT_RATIO:g} раза в обеих половинах): "
                 f"{'ДА' if pr['P1_shoot_more'] else 'НЕТ'} — рост на ≥ "
                 f"{SHOTS[0] * 100:.0f} % за {SHOT_H} ч следует за {_s(lo['shot_search'])} часов в поиске и {_s(lo['shot_check'])} в проверке "
                 f"у корзины «{lo['label']}» против {_s(hi['shot_search'])} и {_s(hi['shot_check'])} у «{hi['label']}».")
        L.append(f"Посылка «лонг на низколиквидных зарабатывает сам по себе» ({XNAME[PREMISE_EXIT]}, после издержек): "
                 f"{'ДА' if pr['P3_low_positive'] else 'НЕТ'} — на сделку {_p(lo['search']['mean_pct'])} в поиске и "
                 f"{_p(lo['check']['mean_pct'])} в проверке; у {top_word} {_p(hi['search']['mean_pct'])} и {_p(hi['check']['mean_pct'])}. "
                 f"Лучше {top_word} в обеих половинах: {'ДА' if pr['P2_low_beats_top'] else 'НЕТ'}.")
    k = res["selected"]
    if k == 0:
        L.append("По поиску не отобрано ни одной связки: ни одна ячейка из сетки не дала одновременно плюс на сделку, "
                 f"t по дням ≥ {T_MIN:g} и превышение над своей корзиной с t ≥ {T_MIN:g} при ≥ {MIN_N_SEARCH} сделках.")
    else:
        conf = [c for c in res["cells"] if c.get("confirmed")]
        conf.sort(key=lambda c: -(c["check"]["t_day"] or 0))
        named = [f"{TNAME[c['trigger']]} · {BNAME[c['bucket']]} · {XNAME[c['exit']]} ({_p(c['check']['mean_pct'])} на сделку в проверке)"
                 for c in conf[:WORDS_TOP]]
        more = f"; и ещё {len(conf) - WORDS_TOP}" if len(conf) > WORDS_TOP else ""
        L.append(f"По поиску отобрано связок: {k}. На проверке подтверждено: {len(conf)}"
                 + (f" — {'; '.join(named)}{more}." if conf else ". Ни одна отобранная связка проверку не прошла."))
    nz = res["noise"]
    if nz.get("corr") is None:
        L.append(f"Мера шума не измерена: ячеек с достаточным числом сделок {nz['cells']}.")
    else:
        L.append(f"Мера шума (превышение над своей корзиной): ранговая связь поиска с проверкой по {nz['cells']} ячейкам "
                 f"{nz['corr']:+.2f}; выше корзины в обеих половинах {nz['pos_both']} ячеек при ожидаемых {nz['pos_both_expected']} "
                 f"у независимых половин.")
    return L


def report(res, meta):
    sch = SCHEMES[res.get("scheme", "turn")]
    BUCKETS = sch["buckets"]
    L = [f"# Лонги по всему рынку: связки «корзина × триггер × выход» — {sch['title']}", "",
         f"Прогон {meta['computed_at']} UTC · {meta['secs']:.0f} с · билет {TICKET:.0f} $ · издержки и funding учтены · "
         f"поиск до 2026-11-01, проверка после.", "", "## Вывод", ""]
    L += [f"- {x}" for x in words(res)]
    L += ["", f"Допущено клеток «имя × час»: {res['eligible']} по {res['names']} именам. Вне счёта (не ноль, а не измерено или не допущено): "
          + "; ".join(f"{k} — {v}" for k, v in res["excluded"].items()) + ". Funding не покрывает срок: "
          + "; ".join(f"{k} — {v}" for k, v in res["no_funding"].items()) + ".", ""]
    pr = res["premise"]
    L += ["## Посылка: корзины по обороту сами по себе", "",
          "| корзина | имён в час | спред, б.п. | оборот 24 ч | " + " | ".join(f"рост ≥ {s * 100:.0f} % за {SHOT_H} ч" for s in SHOTS)
          + f" | {PREMISE_EXIT} поиск: на сделку | медиана | {PREMISE_EXIT} проверка: на сделку | медиана |",
          "|---|--:|--:|--:|" + "--:|" * len(SHOTS) + "--:|--:|--:|--:|"]
    for key, _, _, _ in BUCKETS:
        r = pr["rows"][key]
        L.append(f"| {r['label']} | {r['names_per_hour'] or 0:.0f} | {r['spread_bp'] or 0:.1f} | {_u(r['turn_usd']).replace('+', '')} | "
                 + " | ".join(_s(r["shots"][str(s)]) for s in SHOTS)
                 + f" | {_p(r['search'].get('mean_pct'))} | {_p(r['search'].get('median_pct'))} | "
                 f"{_p(r['check'].get('mean_pct'))} | {_p(r['check'].get('median_pct'))} |")
    L += ["", "Среднее и медиана стоят рядом намеренно: расхождение знака — подпись редких выстрелов при убыточной обычной сделке.", ""]
    sel = [c for c in res["cells"] if c["selected"]]
    L += [f"## Отобранные по поиску: {len(sel)}", ""]
    if sel:
        L += ["| связка | поиск: сделок | на сделку | t дни | t над корзиной | проверка: сделок | на сделку | Σ | t дни | t над корзиной | без 3 имён | часом позже | нуль | итог |",
              "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|---|"]
        for c in sorted(sel, key=lambda c: -(c["search"]["t_day"] or 0)):
            s, v = c["search"], c["check"]
            bad = [SAID[k] for k, ok in c["crit"].items() if not ok]
            nul = "—" if c.get("null") is None else f"{c['null']:.3f}"
            end = "**ПОДТВЕРЖДЕНА**" if c.get("confirmed") else "нет: " + "; ".join(bad)
            L.append(f"| {TNAME[c['trigger']]} · {BNAME[c['bucket']]} · {XNAME[c['exit']]} | {s['n']} | {_p(s['mean_pct'])} | {_t(s['t_day'])} | "
                     f"{_t(s['t_ex'])} | {v.get('n', 0)} | {_p(v.get('mean_pct'))} | {_u(v.get('sum_usd'))} | {_t(v.get('t_day'))} | "
                     f"{_t(v.get('t_ex'))} | {_u(v.get('no_top3_usd'))} | {_u(v.get('late_sum_usd'))} | {nul} | {end} |")
        L += ["", f"Порог нуля: ≤ {NULL_MAX:g} / {res['selected']} = {NULL_MAX / max(res['selected'], 1):.4f}; зёрен {res['seeds']}, "
              f"разрешение доли {res['null_floor']:.4f}.", ""]
    by = {(c["trigger"], c["bucket"], c["exit"]): c for c in res["cells"]}
    L += ["## Карта сетки: на сделку в поиске / в проверке", "",
          f"Пусто — меньше {NOISE_MIN_S} сделок в поиске или {NOISE_MIN_C} в проверке. Это описание, не отбор. В скобках — "
          "превышение над своей корзиной в тот же час: сама сделка несёт ход рынка за срок, превышение — нет.", ""]
    for ex in EXITS:
        L += [f"### {ex['label']}", "", "| триггер | " + " | ".join(lab for _, lab, _, _ in BUCKETS) + " |",
              "|---|" + "--:|" * len(BUCKETS)]
        for tkey, tlab in TRIGGERS:
            row = []
            for bkey, _, _, _ in BUCKETS:
                c = by[(tkey, bkey, ex["key"])]
                if c["search"].get("n", 0) < NOISE_MIN_S or c["check"].get("n", 0) < NOISE_MIN_C:
                    row.append("")
                else:
                    e = "" if c["search"].get("ex_mean_pct") is None or c["check"].get("ex_mean_pct") is None else \
                        f" ({c['search']['ex_mean_pct']:+.2f} / {c['check']['ex_mean_pct']:+.2f})"
                    row.append(f"{c['search']['mean_pct']:+.2f} / {c['check']['mean_pct']:+.2f}{e}")
            L.append(f"| {tlab} | " + " | ".join(row) + " |")
        L.append("")
    L += ["## Чего здесь нет", "",
          "- Вход спустя минуты после закрытия часа не измерен; есть только столбец «часом позже».",
          f"- Билет {TICKET:.0f} $: исполнение крупнее на тонком стакане не измерено, проскальзывание взято как половина спреда часа.",
          "- Кассы с потолком на имя нет: это следующий шаг только для подтверждённой связки.",
          "- Проверочная половина уже использовалась стендами шортов и лонгов модели.", ""]
    tail = "\n".join(["ВЫВОД"] + [f"- {x}" for x in words(res)])
    return "\n".join(L), tail


def main():
    t0 = time.time()
    try:
        with open("/proc/meminfo") as f:
            avail = next(int(x.split()[1]) // 1024 for x in f if x.startswith("MemAvailable"))
    except (OSError, StopIteration):
        avail = None
    if avail is not None and avail < 3000:
        print(f"свободной памяти {avail} МБ < 3000 — прогон не начат, чтобы не мешать циклу")
        return
    import costs as C                                         # noqa: E402
    ctx = C.context(log=log)
    if ctx.get("error") or not ctx.get("funding"):
        print(f"funding не загружен: {ctx.get('error')} — прогон остановлен, нулём не подменяется")
        return
    funding, to_asset = ctx["funding"], ctx["to_asset"]
    scheme = sys.argv[1] if len(sys.argv) > 1 else "turn"
    if scheme not in SCHEMES:
        print(f"схема корзин «{scheme}» не объявлена: есть {sorted(SCHEMES)} — прогон не начат")
        return
    log(f"схема корзин: {scheme} — {SCHEMES[scheme]['title']}")
    inst = AT.instruments()
    log(f"справочник площадки: {len(inst)} контрактов")
    if not inst:
        print("справочник площадки пуст — крипто от не-крипто не отличить, прогон остановлен")
        return
    names = {d for d in os.listdir(HR.SUMMARY_DIR) if os.path.isdir(os.path.join(HR.SUMMARY_DIR, d))}
    M = LAB.Mats(HR.SUMMARY_DIR, names, fields=FIELDS)
    log(f"имён со сводками {len(M.row)}, часов {M.n_h}, память {AT.mem_mb():.0f} МБ")
    if AT.mem_mb() > MEM_LIMIT_MB:
        print(f"память {AT.mem_mb():.0f} МБ выше предела {MEM_LIMIT_MB} — стоп")
        return
    n = next(iter(M.m.values())).shape[0]
    crypto = np.zeros(n, dtype=bool)
    for sym, i in M.row.items():
        crypto[i] = (inst.get(sym) or {}).get("symbol_type") not in AT.NON_CRYPTO
    try:
        res = run(M, crypto, lambda s: funding.get(to_asset.get(s, s)), scheme=scheme)
    except MemoryError as e:
        print(f"{e} — стоп, отчёт не пишется")
        return
    meta = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "secs": round(time.time() - t0, 1),
            "declared": {"split": "2026-11-01", "listed_h": LISTED_H, "min_turn": SCHEMES[scheme]["min_turn"], "fresh_h": FRESH_H, "scheme": scheme,
                         "min_n_search": MIN_N_SEARCH, "check_min_n": CHECK_MIN_N, "t_min": T_MIN, "null_max": NULL_MAX,
                         "buckets": [(k, a, b) for k, _, a, b in SCHEMES[scheme]["buckets"]], "exits": EXITS, "triggers": [k for k, _ in TRIGGERS]}}
    res["meta"] = meta
    text, tail = report(res, meta)
    os.makedirs(OUT, exist_ok=True)
    stem = SCHEMES[scheme]["out"]
    for name, body in ((stem + ".json", json.dumps(res, ensure_ascii=False, default=str)), (stem + ".md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)                                               # в лог идёт хвост в 400 строк: главное — в конце
    print(tail)
    print(f"полный отчёт: research/s8_loop/out/{stem}.md; готово за {meta['secs']:.0f} с, пик памяти {AT.mem_mb():.0f} МБ")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), f"S8: связки лонгов по всему рынку ({stem})"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
