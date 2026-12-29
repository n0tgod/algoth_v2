#!/usr/bin/env python3
"""Лонги книг моделей: перебор вариантов (владелец 29.12) — только чтение.

Вопрос владельца: «посмотрим ещё на лонг стратегии, сделаем что-то
похожее как эти шорт стратегии, но с обратными условиями на лонг, нужно
найти что-то стабильное, может тоже фильтровать по топ ликвидности,
перебери все варианты».

Источники лонгов (объявлены до прогона):
  L24  — лонги `h24`, как записаны ядром;
  L4, LZ, LSIT, LSLO — лонги книг `h4`, `z`, `sit`, `sit_lo` (свои
         решения, не эхо `h24`), как записаны ядром;
  REV  — ЛОНГ по шортам `h24`: та же монета в тот же час, но в другую
         сторону, выход через 24 ч по часовому пути.
На каждый источник — одна и та же сетка фильтров входа (зеркало сетки
шортов `h24_short_lab.py` плюс повтор и место по обороту правилом книги
`h24rt`, `turn_rule.py`) и двенадцать сочетаний «повтор × место». У L24
дополнительно выходы по пути, предел позиций на имя и хедж рынком.

Деньги — нетто ядра (`trades.py`) либо путь с теми же комиссией и
проскальзыванием, плюс funding Bybit со знаком лонга; равный билет без
реинвеста. Окно делится на ПОИСК (входы до `SPLIT`) и ПРОВЕРКУ (после).

Пороги (объявлены в журнале 29.12 ДО прогона и повторены константами).
Вариант ОТБИРАЕТСЯ только по поиску: сделок ≥ `MIN_N_SEARCH`, на сделку
> 0, t по дням ≥ `T_MIN`, у фильтров — доля случайных наборов «имя ×
сутки» того же размера из того же источника не хуже ≤ `NULL_MAX`.
Отобранных K. Вариант ПОДТВЕРЖДЁН на проверке, если: сделок ≥
`CHECK_MIN_N`, Σ > 0, t по дням ≥ `T_MIN`, Σ без трёх лучших имён > 0,
у фильтров нуль ≤ `NULL_MAX` / K (поправка на число отобранных). Лучшая
ячейка после просмотра результатом не считается: таблица «в плюсе в
обеих половинах» — описание, и рядом стоит мера, отличим ли перебор от
шума (связь поиска с проверкой).

Запуск на VPS: run research/s8_loop/h24_long_lab.py
"""
import json
import os
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "dca_paper"))
import asset_types as AT                                      # noqa: E402
import h24_short_lab as LAB                                   # noqa: E402
import h24_short_real as HR                                   # noqa: E402

OUT = os.path.join(HERE, "out")
BASE, HOUR, TICKET = HR.BASE, HR.HOUR, HR.TICKET

# --- объявлено до прогона ---------------------------------------------------
SPLIT = LAB.SPLIT                 # поиск < 2026-11-01 ≤ проверка
SEEDS = 1000
MIN_N_SEARCH = 300
CHECK_MIN_N = 150
T_MIN = 2.0
NULL_MAX = 0.05
RANK_CORR_MIN = 0.3
BOTH_MIN_N = 150                  # описательная таблица: сделок в каждой половине
HORIZONS = (4, 8, 12, 24, 48)
TAKES = (0.05, 0.10, 0.20)
STOPS_CLOSE = (0.10, 0.20, 0.30)
CAPS = (1, 2, 3, 6, 12)
HEDGE_BETAS = (0.4, 1.0)
COMBO_REPEATS = (3, 6, 12)
CROSS_MIN_NAMES = 50
MEM_LIMIT_MB = 2500
FIELDS = LAB.FIELDS + ("liq_long",)
THRU, STRESS_BP, SLIP = LAB.THRU, LAB.STRESS_BP, LAB.SLIP_OUT_DEFAULT

# (ключ, каталог книги, сторона записи, обратная?, подпись)
SOURCES = [
    ("L24", "model_h24", "long", False, "лонги `h24` (24 ч)"),
    ("L4", "model", "long", False, "лонги `h4` (4 ч)"),
    ("LZ", "model_h24z", "long", False, "лонги `z` (24 ч, порядок per σ)"),
    ("LSIT", "model_sit", "long", False, "лонги `sit` (ситуационная)"),
    ("LSLO", "model_sit_lo", "long", False, "лонги `sit_lo` (ситуационная, низкий RR)"),
    ("REV", "model_h24", "short", True, "ЛОНГ по шортам `h24` (обратная сторона)"),
]

# Ситуационные книги входят и выходят по уровням ВНУТРИ часа: ход имени между
# закрытиями часов сделку не описывает (первый прогон: брутто −0.12 % при «ходе
# имени» −0.91 %), и «сверх всех монет» у них не печатается.
LEVEL_BOOKS = ("LSIT", "LSLO")
NOT_COMPARABLE = "не сопоставимо"

# фильтры: (ключ, группа, подпись, признак, условие) — зеркало сетки шортов
FILTERS = [
    ("fr_le0", "funding", "funding за час ≤ 0 (лонгу платят)", "fr_h", lambda v: v <= 0),
    ("fr_le_p0025", "funding", "funding за час ≤ +0.0025 %", "fr_h", lambda v: v <= 0.000025),
    ("fr_le_p0125", "funding", "funding за час ≤ +0.0125 %", "fr_h", lambda v: v <= 0.000125),
    ("fr_gt_p0125", "funding", "funding за час > +0.0125 %", "fr_h", lambda v: v > 0.000125),
    ("fr_lt_m0125", "funding", "funding за час < −0.0125 %", "fr_h", lambda v: v < -0.000125),
    ("dump_ge20", "dump", "падение за 24 ч ≥ 20 %", "ret_24", lambda v: v <= -0.20),
    ("dump_ge10", "dump", "падение за 24 ч ≥ 10 %", "ret_24", lambda v: v <= -0.10),
    ("dump_lt10", "dump", "падение за 24 ч < 10 %", "ret_24", lambda v: v > -0.10),
    ("up_ge0", "dump", "рост за 24 ч ≥ 0", "ret_24", lambda v: v >= 0),
    ("up_ge20", "dump", "рост за 24 ч ≥ 20 %", "ret_24", lambda v: v >= 0.20),
    ("h1_ge0", "turn", "последний час ≥ 0", "ret_1", lambda v: v >= 0),
    ("h1_le_m5", "turn", "последний час ≤ −5 %", "ret_1", lambda v: v <= -0.05),
    ("low_ge10", "turn", "от минимума суток ≥ +10 %", "off_low", lambda v: v >= 0.10),
    ("low_ge20", "turn", "от минимума суток ≥ +20 %", "off_low", lambda v: v >= 0.20),
    ("low_lt5", "turn", "от минимума суток < +5 %", "off_low", lambda v: v < 0.05),
    ("rep_0", "repeat", "первый вход за 24 ч", "repeats", lambda v: v == 0),
    ("rep_ge1", "repeat", "повтор ≥ 1", "repeats", lambda v: v >= 1),
    ("rep_ge3", "repeat", "повтор ≥ 3", "repeats", lambda v: v >= 3),
    ("rep_ge6", "repeat", "повтор ≥ 6", "repeats", lambda v: v >= 6),
    ("rep_ge12", "repeat", "повтор ≥ 12", "repeats", lambda v: v >= 12),
    ("rep_ge18", "repeat", "повтор ≥ 18", "repeats", lambda v: v >= 18),
    ("rep_ge24", "repeat", "повтор ≥ 24", "repeats", lambda v: v >= 24),
    ("agree", "strength", "обе руки согласны", "agree", lambda v: v >= 1),
    ("rank_le3", "strength", "ранг ≤ 3", "rank", lambda v: v <= 3),
    ("rank_le10", "strength", "ранг ≤ 10", "rank", lambda v: v <= 10),
    ("rank_gt10", "strength", "ранг > 10", "rank", lambda v: v > 10),
    ("arm_gbm", "arm", "рука: деревья", "arm_nn", lambda v: v < 1),
    ("arm_nn", "arm", "рука: сеть", "arm_nn", lambda v: v >= 1),
    ("mkt24_ge0", "market", "рынок за 24 ч ≥ 0", "mkt_24", lambda v: v >= 0),
    ("mkt24_lt0", "market", "рынок за 24 ч < 0", "mkt_24", lambda v: v < 0),
    ("mkt24_le_m5", "market", "рынок за 24 ч ≤ −5 %", "mkt_24", lambda v: v <= -0.05),
    ("mkt4_ge_m2", "market", "рынок за 4 ч ≥ −2 %", "mkt_4", lambda v: v >= -0.02),
    ("turn_ge5m", "liquidity", "оборот суток ≥ 5 млн $", "turn_24", lambda v: v >= 5e6),
    ("turn_lt1m", "liquidity", "оборот суток < 1 млн $", "turn_24", lambda v: v < 1e6),
    ("spr_le10", "liquidity", "спред ≤ 0.10 %", "spread", lambda v: v <= 10.0),
    ("spr_gt20", "liquidity", "спред > 0.20 %", "spread", lambda v: v > 20.0),
    ("top20", "place", "место по обороту: топ-20", "place", lambda v: v <= 20),
    ("top50", "place", "место по обороту: топ-50", "place", lambda v: v <= 50),
    ("p51_150", "place", "место по обороту: 51–150", "place", lambda v: 50 < v <= 150),
    ("p151", "place", "место по обороту: ниже 150", "place", lambda v: v > 150),
    ("oi_ge20", "oi", "открытый интерес за 24 ч ≥ +20 %", "oi_24", lambda v: v >= 0.20),
    ("oi_le0", "oi", "открытый интерес за 24 ч ≤ 0", "oi_24", lambda v: v <= 0),
    ("liql_yes", "liq", "ликвидации лонгов за 4 ч есть", "liql_4", lambda v: v > 0),
    ("liql_no", "liq", "ликвидаций лонгов за 4 ч нет", "liql_4", lambda v: v == 0),
    ("buy_ge55", "flow", "доля покупок часа ≥ 0.55", "buy_share", lambda v: v >= 0.55),
    ("buy_le45", "flow", "доля покупок часа ≤ 0.45", "buy_share", lambda v: v <= 0.45),
    ("crowd_le474", "crowd", "доля длинных Bybit ≤ 0.474", "crowd", lambda v: v <= 0.474),
    ("crowd_gt474", "crowd", "доля длинных Bybit > 0.474", "crowd", lambda v: v > 0.474),
    ("crowd_ge60", "crowd", "доля длинных Bybit ≥ 0.6", "crowd", lambda v: v >= 0.6),
    ("new_le7", "age", "листинг ≤ 7 суток", "is_new", lambda v: v >= 1),
    ("not_new", "age", "листинг старше 7 суток", "is_new", lambda v: v < 1),
]
COMBO_PLACES = [("top20", "топ-20", lambda v: v <= 20), ("top50", "топ-50", lambda v: v <= 50),
                ("p51", "ниже 50", lambda v: v > 50), ("p151", "ниже 150", lambda v: v > 150)]


KEEP = ("sym", "side", "arm", "state", "opened_at", "decided_at", "closes_at", "exit_ts", "net_bp", "rank",
        "fee_bp", "slip_out_bp", "fill_in", "px_live", "entry_px")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


hour_ix = HR.hour_ix


def features(trades, side_all, M, X, series_of, crowd_of=None):
    """Признаки входа, известные в час сигнала. Общая часть — та же функция,
    что у сетки шортов; сверху повтор по ВСЕМ ногам стороны (и открытым),
    расстояние от минимума суток, ликвидации лонгов, место по обороту, рука."""
    feats = LAB.features(trades, M, series_of, crowd_of)
    by_name = {}
    for t in side_all:
        by_name.setdefault(t["sym"], []).append(float(t["opened_at"]))
    by_name = {s: np.array(sorted(v)) for s, v in by_name.items()}
    for t, f in zip(trades, feats):
        sym, T = t["sym"], float(t["opened_at"])
        s = hour_ix(T) - 1
        ts = by_name.get(sym)
        f["repeats"] = float(np.sum((ts >= T - 24 * HOUR) & (ts < T))) if ts is not None else 0.0
        c = M.v("mid_close", sym, s)
        lo = M.window("mid_low", sym, s - 23, s)
        lo = lo[(lo == lo) & (lo > 0)] if len(lo) else lo
        f["off_low"] = (c / float(lo.min()) - 1.0) if (c and len(lo) >= 12) else None
        lq = M.window("liq_long", sym, s - 3, s)
        lq = lq[lq == lq] if len(lq) else lq
        f["liql_4"] = float(lq.sum()) if len(lq) else None
        i = M.row.get(sym)
        f["place"] = X.rank(i, s) if i is not None else None
        f["arm_nn"] = {"gbm": 0.0, "nn": 1.0}.get(t.get("arm"))
    return feats


def long_exit(t, M, horizon=24, take=None, stop_close=None):
    """→ (нетто б.п. лонга без funding, момент выхода) по часовому пути; None — не измерено.

    Зеркало `h24_short_lab.path_exit`: стоп по закрытию часа, тейк засчитан
    при проходе уровня насквозь по максимуму часа; в час входа известно
    только закрытие."""
    i = M.row.get(t["sym"])
    p0 = HR.entry_px(t)
    if i is None or not p0:
        return None
    fee = float(t["fee_bp"]) if t.get("fee_bp") is not None else HR.FLAT_ROUND_BP
    slip = float(t["slip_out_bp"]) if t.get("slip_out_bp") is not None else SLIP
    T = float(t["opened_at"])
    h0, last = hour_ix(HR.t_in_of(t)), hour_ix(T) + horizon - 1
    if last >= M.n_h:
        return None
    close, high = M.m["mid_close"][i], M.m["mid_high"][i]
    for k in range(max(h0, 0), last + 1):
        c = float(close[k])
        if c != c:
            continue
        end = BASE + (k + 1) * HOUR
        if stop_close is not None and c <= p0 * (1.0 - stop_close):
            return (c / p0 - 1.0) * 1e4 - fee - slip - STRESS_BP, end
        if take is not None:
            lvl = p0 * (1.0 + take)
            if k == h0:
                if c >= lvl:
                    return (c / p0 - 1.0) * 1e4 - fee - slip, end
            else:
                hi = float(high[k])
                if hi == hi and hi >= lvl * (1.0 + THRU):
                    return take * 1e4 - fee, end
    c = float(close[last])
    if c != c:
        return None
    return (c / p0 - 1.0) * 1e4 - fee - slip, BASE + (last + 1) * HOUR


def as_long(t):
    """Шорт книги как лонг: вход по живой цене решения плюс проскальзывание против."""
    q = dict(t)
    p = t.get("px_live") or t.get("entry_px")
    q["fill_in"] = float(p) * (1.0 + SLIP / 1e4) if p else None
    q["entry_px"] = q["px_live"] = None if not p else float(p)
    return q


def long_fund(fund_of, t, e):
    """Funding лонга, б.п.: знак обратен шорту; None — ряд не покрывает."""
    if e != e:
        return np.nan
    v = fund_of(t["sym"], HR.t_in_of(t), e)
    return np.nan if v is None else -v


def table_recorded(trades, fund_of):
    net = [float(t["net_bp"]) for t in trades]
    ex = [HR.t_out_of(t) for t in trades]
    return LAB.Table(trades, net, [long_fund(fund_of, t, e) for t, e in zip(trades, ex)], ex)


def table_path(trades, M, fund_of, **kw):
    nets, exits = [], []
    for t in trades:
        r = long_exit(t, M, **kw)
        nets.append(np.nan if r is None else r[0])
        exits.append(np.nan if r is None else r[1])
    return LAB.Table(trades, nets, [long_fund(fund_of, t, e) for t, e in zip(trades, exits)], exits)


def per_mask(tab, period):
    if period == "search":
        return tab.T < SPLIT
    if period == "check":
        return tab.T >= SPLIT
    return np.ones(len(tab.T), dtype=bool)


def stats(tab, period):
    """Статистика сетки шортов плюс имена и Σ без трёх лучших имён."""
    s = LAB.stats(tab, period)
    if s.get("n", 0) < 5:
        return s
    sel = tab.mask & per_mask(tab, period)
    by = {}
    for j in np.where(sel)[0]:
        by[tab.sym[j]] = by.get(tab.sym[j], 0.0) + float(tab.tot[j]) / 1e4 * TICKET
    v = sorted(by.values())
    s["names"] = len(v)
    s["wo_top3n"] = round(sum(v[:-3]), 1) if len(v) > 3 else None
    return s


class Pool:
    """Наборы «имя × сутки входа» источника в периоде — нуль отбора сделок.

    Сделки одного имени за одни сутки ходят вместе; случайный набор того же
    размера собирается такими же связками, а не отдельными сделками."""

    def __init__(self, tab, period):
        idx = np.where(tab.mask & per_mask(tab, period))[0]
        self.total = len(idx)
        if not len(idx):
            self.S = self.N = np.array([])
            return
        ix = {}
        code = np.array([ix.setdefault(tab.sym[j], len(ix)) for j in idx], dtype=np.int64) * 100000 \
            + (tab.T[idx] // 86400).astype(np.int64) - int(tab.T[idx].min() // 86400)
        _u, inv = np.unique(code, return_inverse=True)
        self.S = np.bincount(inv, weights=tab.tot[idx])
        self.N = np.bincount(inv).astype(float)

    def share(self, n, obs, rng):
        """Доля случайных наборов того же размера с доходом на сделку не хуже; None — не судится."""
        if n < 5 or not len(self.S) or n >= self.total:
            return None
        hit = 0
        for _ in range(SEEDS):
            p = rng.permutation(len(self.S))
            cn = np.cumsum(self.N[p])
            j = int(np.searchsorted(cn, n))
            hit += 1 if float(np.cumsum(self.S[p][:j + 1])[-1] / cn[j]) >= obs else 0
        return round(hit / SEEDS, 4)


def cross_excess(tab, M, X):
    """Ход имени за срок сделки против всех крипто-монет записи за те же часы.

    → (ход имени, среднее сечения, медиана сечения) долями; NaN — не измерено."""
    c = M.m["mid_close"]
    n = len(tab.T)
    own, mean, med = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    cache = {}
    for j in range(n):
        if not tab.mask[j]:
            continue
        i = M.row.get(tab.sym[j])
        k0, k1 = hour_ix(tab.T[j]) - 1, hour_ix(tab.exit[j]) - 1
        if i is None or k0 < 0 or k1 <= k0 or k1 >= M.n_h:
            continue
        a, b = float(c[i, k0]), float(c[i, k1])
        if not (a == a and b == b and a > 0):
            continue
        if (k0, k1) not in cache:
            c0, c1 = c[:, k0].astype(np.float64), c[:, k1].astype(np.float64)
            ok = X.crypto & (c0 == c0) & (c1 == c1) & (c0 > 0)
            mv = c1[ok] / c0[ok] - 1.0
            cache[(k0, k1)] = (float(mv.mean()), float(np.median(mv))) if ok.sum() >= CROSS_MIN_NAMES else (np.nan, np.nan)
        own[j] = b / a - 1.0
        mean[j], med[j] = cache[(k0, k1)]
    return own, mean, med


def excess_stats(tab, own, mean, med, period):
    sel = tab.mask & per_mask(tab, period) & (own == own) & (mean == mean)
    n = int(sel.sum())
    if n < 5:
        return {"n": n}
    ex = (own - mean)[sel] * 1e4
    days = {}
    for T, u in zip(tab.T[sel], ex):
        d = int(T // 86400)
        days.setdefault(d, []).append(float(u))
    dv = np.array([float(np.mean(v)) for v in days.values()])
    t = HR.tstat(dv)
    return {"n": n, "own_pct": round(float(own[sel].mean()) * 100, 3),
            "cross_mean_pct": round(float(mean[sel].mean()) * 100, 3),
            "cross_median_pct": round(float(med[sel].mean()) * 100, 3),
            "excess_mean_pct": round(float(ex.mean()) / 100, 3),
            "excess_median_pct": round(float(((own - med)[sel]).mean()) * 100, 3),
            "t_day": None if t is None else round(float(t), 2)}


def variant(src, kind, key, label, group, tab, pools=None, rng=None, unmeasured=None):
    v = {"src": src, "kind": kind, "key": key, "label": label, "group": group,
         "search": stats(tab, "search"), "check": stats(tab, "check"), "all": stats(tab, "all"),
         "null_search": None, "null_check": None, "unmeasured": unmeasured}
    if pools is not None:
        for p in ("search", "check"):
            s = v[p]
            if s.get("n", 0) >= 5:
                v["null_" + p] = pools[p].share(s["n"], s["per_trade_pct"] * 100.0, rng)
    return v


def is_selected(v):
    s = v["search"]
    if s.get("n", 0) < MIN_N_SEARCH or s.get("t_day") is None:
        return False
    if not (s["per_trade_pct"] > 0 and s["t_day"] >= T_MIN):
        return False
    return v["kind"] != "filter" or (v["null_search"] is not None and v["null_search"] <= NULL_MAX)


def check_of(v, k):
    c = v["check"]
    out = {"n": c.get("n", 0) >= CHECK_MIN_N,
           "sum_pos": (c.get("usd") or 0) > 0,
           "t_day": (c.get("t_day") or 0) >= T_MIN,
           "wo_top3n": (c.get("wo_top3n") or 0) > 0}
    if v["kind"] == "filter":
        out["null"] = v["null_check"] is not None and v["null_check"] <= NULL_MAX / max(k, 1)
    return out


def load_side(book_dir, side):
    """→ (закрытые сделки стороны, все ноги стороны) либо (None, причина)."""
    import side_split as SS                                   # noqa: E402
    said = []
    tr, _m = SS.load_trades(os.path.join(OUT, book_dir), log=said.append)
    if tr is None:
        return None, "; ".join(str(x) for x in said) or "книги нет"
    # Пять книг разом в памяти: от сделки остаются только поля, которые читает замер.
    side_all = [{k: t.get(k) for k in KEEP} for t in tr
                if t.get("side") == side and t.get("sym") and t.get("opened_at")]
    del tr
    closed = [t for t in side_all if t.get("state") == "закрыта" and t.get("net_bp") is not None]
    return closed, side_all


def run(sources, M, X, fund_of, series_of, crowd_of=None, say=log):
    """sources: {ключ: (закрытые, все ноги стороны, обратная?, подпись)}."""
    rng = np.random.default_rng(29)
    res = {"sources": {}, "variants": [], "skipped": {}}
    for key, (closed, side_all, reverse, label) in sources.items():
        if reverse:
            trades = [as_long(t) for t in closed if (t.get("px_live") or t.get("entry_px"))]
            base = table_path(trades, M, fund_of, horizon=24)
        else:
            trades = closed
            base = table_recorded(trades, fund_of)
        if int(base.mask.sum()) < 50:
            res["skipped"][key] = f"сделок с исходом {int(base.mask.sum())} < 50"
            continue
        feats = features(trades, side_all, M, X, series_of, crowd_of)
        pools = {p: Pool(base, p) for p in ("search", "check")}
        own, mean, med = cross_excess(base, M, X)
        src = {"label": label, "reverse": reverse, "n": int(base.mask.sum()),
               "fund_cover": round(float(np.mean(base.fund[base.mask] == base.fund[base.mask])), 4),
               "gross_pct": round(float(base.net[base.mask].mean()) / 100, 3),
               "excess": {p: excess_stats(base, own, mean, med, p) for p in ("search", "check", "all")},
               "cover": {k: round(sum(1 for f in feats if f.get(k) is not None) / max(len(feats), 1), 3)
                         for k in sorted({k for f in feats for k in f})}}
        res["sources"][key] = src
        res["variants"].append(variant(key, "base", "base", "все сделки источника", "base", base))
        masks = {}
        for fk, group, flabel, feat, cond in FILTERS:
            m, unk = LAB.filter_mask(feats, feat, cond)
            masks[fk] = m
            res["variants"].append(variant(key, "filter", fk, flabel, group, base.with_mask(m), pools, rng, unk))
        rep = np.array([np.nan if f.get("repeats") is None else f["repeats"] for f in feats])
        plc = np.array([np.nan if f.get("place") is None else f["place"] for f in feats])
        for r in COMBO_REPEATS:
            for pk, plabel, cond in COMBO_PLACES:
                with np.errstate(invalid="ignore"):
                    m = (rep >= r) & (plc == plc) & cond(np.where(plc == plc, plc, 1e9))
                res["variants"].append(variant(key, "filter", f"rep{r}_{pk}", f"повтор ≥ {r} и место {plabel}",
                                               "combo", base.with_mask(m), pools, rng, int((plc != plc).sum())))
        say(f"{key}: сделок {src['n']}, вариантов отбора {len(FILTERS) + len(COMBO_REPEATS) * len(COMBO_PLACES)}")
        if key != "L24":
            continue
        # --- только у лонгов h24: выходы по пути, предел на имя, хедж рынком ---
        exits = {"h24_path": ("срок 24 ч по пути (сверка с записью)", dict(horizon=24))}
        for h in HORIZONS:
            if h != 24:
                exits[f"h{h}"] = (f"срок {h} ч", dict(horizon=h))
        for x in TAKES:
            exits[f"take{int(x * 100)}"] = (f"тейк {int(x * 100)} %", dict(horizon=24, take=x))
        for x in STOPS_CLOSE:
            exits[f"stopc{int(x * 100)}"] = (f"стоп по закрытию часа {int(x * 100)} %", dict(horizon=24, stop_close=x))
        for ek, (elabel, kw) in exits.items():
            res["variants"].append(variant(key, "exit", ek, elabel, "exit", table_path(trades, M, fund_of, **kw)))
        for k in CAPS:
            res["variants"].append(variant(key, "cap", f"cap{k}", f"не больше {k} открытых на имя", "cap",
                                           base.with_mask(LAB.cap_mask(base, k))))
        for beta in HEDGE_BETAS:
            hn = []
            for j, t in enumerate(trades):
                w = M.market(hour_ix(float(t["opened_at"])) - 1, hour_ix(base.exit[j]) - 1)
                hn.append(np.nan if w is None else float(base.net[j]) - beta * w * 1e4 - beta * LAB.HEDGE_COST_BP)
            res["variants"].append(variant(key, "hedge", f"hedge{beta}", f"лонг минус рынок, β {beta}", "hedge",
                                           LAB.Table(trades, hn, base.fund, base.exit)))
        say(f"{key}: выходов {len(exits)}, пределов {len(CAPS)}, хеджей {len(HEDGE_BETAS)}")

    V = res["variants"]
    base_of = {v["src"]: v for v in V if v["kind"] == "base"}
    # --- отбор по поиску и суд на проверке ---
    cand = [v for v in V if is_selected(v)]
    k = len(cand)
    for v in cand:
        v["criteria"] = check_of(v, k)
        v["holds"] = all(v["criteria"].values())
    res["selected"] = [(v["src"], v["key"]) for v in cand]
    res["confirmed"] = [(v["src"], v["key"]) for v in cand if v["holds"]]
    # --- отличим ли перебор от шума: связь поиска и проверки сверх своего источника ---
    xs, ys = [], []
    up, dn = [0, 0], [0, 0]
    for v in V:
        if v["kind"] != "filter":
            continue
        s, c = v["search"], v["check"]
        if s.get("n", 0) < 100 or c.get("n", 0) < 100:
            continue
        b = base_of[v["src"]]
        xs.append(s["per_trade_pct"] - b["search"]["per_trade_pct"])
        ys.append(c["per_trade_pct"] - b["check"]["per_trade_pct"])
        side = up if s["per_trade_pct"] > 0 else dn
        side[0] += 1
        side[1] += 1 if c["per_trade_pct"] > 0 else 0
    res["rank_corr"], res["rank_corr_n"] = LAB.spearman(xs, ys), len(xs)
    res["sign_carry"] = {"plus_search": up[0], "plus_both": up[1], "minus_search": dn[0], "minus_then_plus": dn[1]}
    # --- описание: в плюсе в обеих половинах ---
    both = [v for v in V if v["search"].get("n", 0) >= BOTH_MIN_N and v["check"].get("n", 0) >= BOTH_MIN_N
            and v["search"]["per_trade_pct"] > 0 and v["check"]["per_trade_pct"] > 0]
    both.sort(key=lambda v: -min(v["search"].get("t_day") or -9, v["check"].get("t_day") or -9))
    res["both_plus"] = [(v["src"], v["key"]) for v in both]
    res["verdict"] = {"selected": k, "confirmed": len(res["confirmed"]),
                      "screen_informative": res["rank_corr"] is not None and res["rank_corr"] > RANK_CORR_MIN,
                      "found": len(res["confirmed"]) > 0}
    return res


def _p(x, nd=2):
    return "—" if x is None else f"{x:+.{nd}f} %"


def _u(x):
    return "—" if x is None else f"{x:+,.0f} $".replace(",", " ")


def _z(x):
    return "—" if x is None else f"{x:g}"


HEAD = ["| вариант | поиск: сделок | на сделку | t дни | нуль | проверка: сделок | на сделку | t дни | нуль | Σ проверки | без 3 лучших имён | не измерено |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]


def _row(v, with_src=False):
    s, c = v["search"], v["check"]
    name = (f"{v['src']} · " if with_src else "") + v["label"]
    return (f"| {name} | {s.get('n', 0)} | {_p(s.get('per_trade_pct'))} | {_z(s.get('t_day'))} | {_z(v['null_search'])} | "
            f"{c.get('n', 0)} | {_p(c.get('per_trade_pct'))} | {_z(c.get('t_day'))} | {_z(v['null_check'])} | "
            f"{_u(c.get('usd'))} | {_u(c.get('wo_top3n'))} | {_z(v['unmeasured'])} |")


SAID = {"n": f"сделок ≥ {CHECK_MIN_N}", "sum_pos": "Σ > 0", "t_day": f"t по дням ≥ {T_MIN:g}",
        "wo_top3n": "Σ без трёх лучших имён > 0", "null": "нуль с поправкой на число отобранных"}


def report(res, meta):
    V = res["variants"]
    by = {(v["src"], v["key"]): v for v in V}
    vd = res["verdict"]
    n_sel_var = sum(1 for v in V if v["kind"] == "filter")
    L = ["# Лонги книг моделей: перебор вариантов (поиск 08.08–31.10, проверка с 01.11)", "",
         f"Прогон {meta['computed_at']} UTC · источников {len(res['sources'])} · вариантов {len(V)} "
         f"(из них фильтров и сочетаний {n_sel_var}) · билет {TICKET:.0f} $ · funding со знаком лонга учтён.", ""]
    if vd["found"]:
        L += [f"**Вердикт: по порогам, объявленным до прогона, ПОДТВЕРЖДЕНО вариантов: {vd['confirmed']} "
              f"из {vd['selected']} отобранных по поиску.** Это кандидаты на замер кассой, не готовая книга.", ""]
    else:
        L += [f"**Вердикт: стабильного лонг-варианта НЕ найдено.** По поиску отобрано {vd['selected']}, "
              f"на проверке подтверждено {vd['confirmed']}.", ""]
    sc = res["sign_carry"]
    L += [f"Отличим ли перебор от шума. Ранговая связь дохода на сделку сверх своего источника между поиском и "
          f"проверкой ({res['rank_corr_n']} фильтров): {_z(res['rank_corr'])} при пороге {RANK_CORR_MIN} — перебор "
          f"{'информативен' if vd['screen_informative'] else 'НЕ отличим от шума'}. "
          f"Из {sc['plus_search']} фильтров в плюсе на поиске в плюсе на проверке {sc['plus_both']}; "
          f"из {sc['minus_search']} в минусе на поиске в плюсе на проверке {sc['minus_then_plus']}.", ""]
    L += ["## Источники лонгов", "",
          "| источник | сделок | брутто | funding | на сделку | поиск | проверка | t дни (всё окно) | имён | ход имени | все монеты, среднее | сверх всех монет | t |",
          "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
    for key, s in res["sources"].items():
        b = by[(key, "base")]
        a, e = b["all"], s["excess"]["all"]
        tail = (f"{NOT_COMPARABLE} | {NOT_COMPARABLE} | {NOT_COMPARABLE} | — |" if key in LEVEL_BOOKS else
                f"{_p(e.get('own_pct'))} | {_p(e.get('cross_mean_pct'))} | {_p(e.get('excess_mean_pct'))} | {_z(e.get('t_day'))} |")
        L.append(f"| {key} · {s['label']} | {a.get('n', 0)} | {_p(s['gross_pct'])} | {_p(a.get('fund_pct'))} | "
                 f"**{_p(a.get('per_trade_pct'))}** | {_p(b['search'].get('per_trade_pct'))} | {_p(b['check'].get('per_trade_pct'))} | "
                 f"{_z(a.get('t_day'))} | {_z(a.get('names'))} | " + tail)
    for key, why in res["skipped"].items():
        L.append(f"| {key} | — | — | — | — | — | — | — | — | — | — | — | — |")
        L.append(f"|   причина: {why} | | | | | | | | | | | | |")
    L += ["", "«Сверх всех монет» — ход купленной монеты за срок сделки минус средний ход всех крипто-монет записи за "
          "те же часы: есть ли у источника ОТБОР, если убрать движение рынка. Без издержек. У ситуационных книг "
          f"«{NOT_COMPARABLE}»: вход и выход у них по уровням внутри часа, ход между закрытиями часов сделку не описывает.", "",
          "Сверх всех монет по половинам (среднее сечения / медиана сечения):", ""]
    for key, s in res["sources"].items():
        if key in LEVEL_BOOKS:
            continue
        e1, e2 = s["excess"]["search"], s["excess"]["check"]
        L.append(f"- {key}: поиск {_p(e1.get('excess_mean_pct'))} / {_p(e1.get('excess_median_pct'))} (t {_z(e1.get('t_day'))}), "
                 f"проверка {_p(e2.get('excess_mean_pct'))} / {_p(e2.get('excess_median_pct'))} (t {_z(e2.get('t_day'))})")
    L += ["", "## Отобранные по поиску и их суд на проверке", ""]
    if not res["selected"]:
        L += ["По поиску не отобран ни один вариант: нигде нет плюса с t по дням ≥ "
              f"{T_MIN:g} при {MIN_N_SEARCH}+ сделках" + " и нулём ≤ " + f"{NULL_MAX}.", ""]
    else:
        L += HEAD
        for k in res["selected"]:
            L.append(_row(by[tuple(k)], with_src=True))
        L.append("")
        for k in res["selected"]:
            v = by[tuple(k)]
            L.append(f"- {v['src']} · {v['label']}: **{'ПОДТВЕРЖДЁН' if v['holds'] else 'не подтверждён'}** — "
                     + "; ".join(f"{SAID[c]} — {'да' if ok else 'НЕТ'}" for c, ok in v["criteria"].items()))
        L.append("")
    L += ["## В плюсе в обеих половинах (описание, НЕ результат)", "",
          f"Варианты с {BOTH_MIN_N}+ сделками в каждой половине и плюсом на сделку в обеих, по убыванию худшего из двух t. "
          f"Всего таких {len(res['both_plus'])} из {len(V)}. Показаны первые 25.", ""] + HEAD
    for k in res["both_plus"][:25]:
        L.append(_row(by[tuple(k)], with_src=True))
    L += ["", "## Зеркало шорт-книг: повтор и место по обороту", ""]
    keys = ["base", "rep_ge3", "rep_ge6", "rep_ge12", "rep_ge18", "rep_ge24", "top20", "top50", "p51_150", "p151"] \
        + [f"rep{r}_{pk}" for r in COMBO_REPEATS for pk, _l, _c in COMBO_PLACES]
    for key, s in res["sources"].items():
        L += [f"**{key} · {s['label']}**", ""] + HEAD + [_row(by[(key, k)]) for k in keys if (key, k) in by] + [""]
    cut = len(L)
    for key, s in res["sources"].items():
        L += [f"## {key} · {s['label']}: все фильтры", ""] + HEAD
        L += [_row(v) for v in V if v["src"] == key and v["kind"] in ("base", "filter") and v["group"] != "combo"]
        rest = [v for v in V if v["src"] == key and v["kind"] in ("exit", "cap", "hedge")]
        if rest:
            L += ["", f"**{key}: выходы по пути, предел на имя, хедж рынком**", ""] + HEAD + [_row(v) for v in rest]
        L.append("")
    L += ["## Чего замер НЕ говорит", "",
          "- Окно записи 4.7 месяца; проверка — с 01.11, один рыночный режим.",
          "- Вариантов сотни: одиночная строка таблицы результатом не является. Результат — только отобранное по поиску и "
          "подтверждённое на проверке, плюс мера, отличим ли перебор от шума.",
          "- Равный билет без кассы и реинвеста; исполнение живьём не мерилось. Подтверждённый вариант сперва идёт на замер кассой.",
          "- Путь часовой: тейк засчитан при проходе уровня на 0.2 % насквозь по максимуму часа, порядок цен внутри часа неизвестен.",
          "- Хедж рынком — корзина 20 ликвидных имён с кругом 11 б.п. на её долю; funding хеджа не учтён.",
          "- Источник REV строится по часовому пути, а не ядром: его числа — оценка, а не запись.", ""]
    return "\n".join(L), "\n".join(L[:cut])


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

    def series_of(sym):
        return funding.get(to_asset.get(sym, sym))

    def fund_of(sym, a, b):
        return HR.funding_bp(series_of(sym), a, b)
    crowd_of = None
    try:
        import crowd_branch as CB                             # noqa: E402
        idx = CB.index(log=None)
        crowd_of = lambda sym, a: CB.long_share(idx, sym, a)  # noqa: E731
    except Exception as e:                                    # noqa: BLE001
        log(f"толпа не загружена ({type(e).__name__}: {e}) — фильтры толпы будут «не измерено»")
    sources, missing = {}, {}
    for key, book_dir, side, reverse, label in SOURCES:
        closed, side_all = load_side(book_dir, side)
        if closed is None:
            missing[key] = str(side_all)
            log(f"{key}: источник не прочитан — {side_all}")
            continue
        log(f"{key}: закрытых сделок стороны {len(closed)}, всех ног {len(side_all)}, память {AT.mem_mb():.0f} МБ")
        sources[key] = (closed, side_all, reverse, label)
        if AT.mem_mb() > MEM_LIMIT_MB:
            print(f"память {AT.mem_mb():.0f} МБ выше предела {MEM_LIMIT_MB} после источника {key} — стоп")
            return
    if "L24" not in sources or not sources["L24"][0]:
        print("лонгов h24 нет — отчёт не пишется")
        return
    inst = AT.instruments()
    log(f"справочник площадки: {len(inst)} контрактов")
    names = {d for d in os.listdir(HR.SUMMARY_DIR) if os.path.isdir(os.path.join(HR.SUMMARY_DIR, d))}
    M = LAB.Mats(HR.SUMMARY_DIR, names, fields=FIELDS)
    log(f"имён со сводками {len(M.row)}, память {AT.mem_mb():.0f} МБ")
    if AT.mem_mb() > MEM_LIMIT_MB:
        print(f"память {AT.mem_mb():.0f} МБ выше предела {MEM_LIMIT_MB} — стоп")
        return
    X = AT.Cross(M, inst)
    res = run(sources, M, X, fund_of, series_of, crowd_of)
    res["skipped"].update(missing)
    meta = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "secs": round(time.time() - t0, 1),
            "declared": {"split": "2026-11-01", "seeds": SEEDS, "min_n_search": MIN_N_SEARCH, "check_min_n": CHECK_MIN_N,
                         "t_min": T_MIN, "null_max": NULL_MAX, "rank_corr_min": RANK_CORR_MIN}}
    res["meta"] = meta
    text, tail = report(res, meta)
    os.makedirs(OUT, exist_ok=True)
    for name, body in (("H24-long-lab.json", json.dumps(res, ensure_ascii=False, default=str)), ("H24-long-lab.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    # в лог идёт хвост в 400 строк: главное — в конце
    print(tail)
    print(f"полный отчёт: research/s8_loop/out/H24-long-lab.md; готово за {meta['secs']:.0f} с, "
          f"пик памяти {AT.mem_mb():.0f} МБ")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: перебор вариантов лонгов книг моделей (H24-long-lab)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
