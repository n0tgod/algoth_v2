#!/usr/bin/env python3
"""Перебор вариантов использования шортов `h24` (владелец 28.12) — только чтение.

Сетка, деление окна и вердикт объявлены в журнале ДО прогона
(`docs/journal/2026-12.md`, 28.12) и повторены здесь константами. Окно
делится на ПОИСК (входы до `SPLIT`) и ПРОВЕРКУ (после): варианты
отбираются только по поиску, вердикт — одно число на проверке.

Деньги — нетто ядра (`trades.py`) плюс funding Bybit (`costs.context`),
равный билет без реинвеста. Признаки входа берутся из часовых сводок
записи за час сигнала (последний закрытый час до решения), путь для
выходов — закрытие/минимум часа.

Запуск на VPS: run research/s8_loop/h24_short_lab.py
"""
import calendar
import json
import math
import os
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "dca_paper"))
import h24_short_real as HR                                   # noqa: E402

OUT = os.path.join(HERE, "out")
BASE, HOUR = HR.BASE, HR.HOUR
TICKET = HR.TICKET

# --- объявлено до прогона ---------------------------------------------------
SPLIT = calendar.timegm((2026, 11, 1, 0, 0, 0))               # поиск < SPLIT ≤ проверка
SEEDS = 200
MIN_N_SEARCH = 500
NULL_MAX = 0.05
MAX_GROUPS = 3
CHECK_MIN_N = 200
T_MIN = 2.0
RANK_CORR_MIN = 0.3
THRU = 0.002                      # лимит тейка засчитан при проходе насквозь на 0.2 %
STRESS_BP = HR.STRESS_EXIT_BP
SLIP_OUT_DEFAULT = 7.0
HEDGE_COST_BP = 11.0
HORIZONS = (4, 8, 12, 24, 48)
TAKES = (0.05, 0.10, 0.20)
STOPS_CLOSE = (0.30, 0.50)
CAPS = (1, 2, 3, 6, 12)
PROXY = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT", "DOGEUSDT",
         "ADAUSDT", "AVAXUSDT", "LINKUSDT", "DOTUSDT", "TRXUSDT", "TONUSDT",
         "SUIUSDT", "LTCUSDT", "BCHUSDT", "NEARUSDT", "APTUSDT", "UNIUSDT",
         "ARBUSDT", "OPUSDT")
FIELDS = ("mid_close", "mid_high", "mid_low", "fr", "oi_usd", "buy", "sell", "spread_bp", "liq_short")

# фильтры: (ключ, группа, подпись, признак, условие)
FILTERS = [
    ("fr_ge0", "funding", "funding за час ≥ 0", "fr_h", lambda v: v >= 0),
    ("fr_ge_m0025", "funding", "funding за час ≥ −0.0025 %", "fr_h", lambda v: v >= -0.000025),
    ("fr_ge_m0125", "funding", "funding за час ≥ −0.0125 %", "fr_h", lambda v: v >= -0.000125),
    ("fr_ge_m0625", "funding", "funding за час ≥ −0.0625 %", "fr_h", lambda v: v >= -0.000625),
    ("fr_lt_m0625", "funding", "funding за час < −0.0625 %", "fr_h", lambda v: v < -0.000625),
    ("pump_ge20", "pump", "рост за 24 ч ≥ 20 %", "ret_24", lambda v: v >= 0.20),
    ("pump_ge50", "pump", "рост за 24 ч ≥ 50 %", "ret_24", lambda v: v >= 0.50),
    ("pump_lt20", "pump", "рост за 24 ч < 20 %", "ret_24", lambda v: v < 0.20),
    ("pump_le0", "pump", "рост за 24 ч ≤ 0", "ret_24", lambda v: v <= 0),
    ("h1_le0", "turn", "последний час ≤ 0", "ret_1", lambda v: v <= 0),
    ("h1_ge5", "turn", "последний час ≥ +5 %", "ret_1", lambda v: v >= 0.05),
    ("off_le10", "turn", "от максимума суток ≤ −10 %", "off_high", lambda v: v <= -0.10),
    ("off_le20", "turn", "от максимума суток ≤ −20 %", "off_high", lambda v: v <= -0.20),
    ("off_gt5", "turn", "от максимума суток > −5 %", "off_high", lambda v: v > -0.05),
    ("rep_0", "repeat", "первый вход за 24 ч", "repeats", lambda v: v == 0),
    ("rep_ge1", "repeat", "повтор ≥ 1", "repeats", lambda v: v >= 1),
    ("rep_ge3", "repeat", "повтор ≥ 3", "repeats", lambda v: v >= 3),
    ("rep_ge6", "repeat", "повтор ≥ 6", "repeats", lambda v: v >= 6),
    ("rep_ge12", "repeat", "повтор ≥ 12", "repeats", lambda v: v >= 12),
    ("agree", "strength", "обе руки согласны", "agree", lambda v: v >= 1),
    ("rank_le3", "strength", "ранг ≤ 3", "rank", lambda v: v <= 3),
    ("rank_le10", "strength", "ранг ≤ 10", "rank", lambda v: v <= 10),
    ("rank_gt10", "strength", "ранг > 10", "rank", lambda v: v > 10),
    ("mkt24_le0", "market", "рынок за 24 ч ≤ 0", "mkt_24", lambda v: v <= 0),
    ("mkt24_gt0", "market", "рынок за 24 ч > 0", "mkt_24", lambda v: v > 0),
    ("mkt4_le2", "market", "рынок за 4 ч ≤ +2 %", "mkt_4", lambda v: v <= 0.02),
    ("turn_ge5m", "liquidity", "оборот суток ≥ 5 млн $", "turn_24", lambda v: v >= 5e6),
    ("turn_lt1m", "liquidity", "оборот суток < 1 млн $", "turn_24", lambda v: v < 1e6),
    ("spr_le10", "liquidity", "спред ≤ 0.10 %", "spread", lambda v: v <= 10.0),
    ("spr_gt20", "liquidity", "спред > 0.20 %", "spread", lambda v: v > 20.0),
    ("oi_ge20", "oi", "открытый интерес за 24 ч ≥ +20 %", "oi_24", lambda v: v >= 0.20),
    ("oi_le0", "oi", "открытый интерес за 24 ч ≤ 0", "oi_24", lambda v: v <= 0),
    ("liq_yes", "liq", "ликвидации шортов за 4 ч есть", "liq_4", lambda v: v > 0),
    ("liq_no", "liq", "ликвидаций шортов за 4 ч нет", "liq_4", lambda v: v == 0),
    ("buy_ge55", "flow", "доля покупок часа ≥ 0.55", "buy_share", lambda v: v >= 0.55),
    ("buy_le45", "flow", "доля покупок часа ≤ 0.45", "buy_share", lambda v: v <= 0.45),
    ("crowd_gt474", "crowd", "доля длинных Bybit > 0.474", "crowd", lambda v: v > 0.474),
    ("crowd_ge60", "crowd", "доля длинных Bybit ≥ 0.6", "crowd", lambda v: v >= 0.6),
    ("crowd_le474", "crowd", "доля длинных Bybit ≤ 0.474", "crowd", lambda v: v <= 0.474),
    ("new_le7", "age", "листинг ≤ 7 суток", "is_new", lambda v: v >= 1),
    ("not_new", "age", "листинг старше 7 суток", "is_new", lambda v: v < 1),
]
PORTRAIT = [
    ("fr_h", "funding за час", [(-9, -0.000625, "< −0.0625 %"), (-0.000625, -0.000125, "−0.0625…−0.0125 %"),
                                (-0.000125, -0.000025, "−0.0125…−0.0025 %"), (-0.000025, 0, "−0.0025…0 %"),
                                (0, 9, "≥ 0")]),
    ("ret_24", "рост имени за 24 ч", [(-9, 0, "≤ 0"), (0, 0.2, "0…20 %"), (0.2, 0.5, "20…50 %"),
                                     (0.5, 1.0, "50…100 %"), (1.0, 99, "> 100 %")]),
    ("off_high", "от максимума суток", [(-0.05, 9, "> −5 %"), (-0.10, -0.05, "−5…−10 %"),
                                       (-0.20, -0.10, "−10…−20 %"), (-9, -0.20, "< −20 %")]),
    ("repeats", "номер повтора за 24 ч", [(0, 1, "первый"), (1, 3, "1–2"), (3, 6, "3–5"), (6, 12, "6–11"),
                                         (12, 999, "≥ 12")]),
]


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


hour_ix, day_of = HR.hour_ix, HR.day_of


class Mats:
    """Часовые сводки по именам: матрица имён × часов на каждое поле."""

    def __init__(self, root, names, now=None, say=log, fields=None):
        FIELDS = tuple(fields) if fields else globals()["FIELDS"]   # свой набор полей — замеру другой стороны
        self.n_h = int(((now or time.time()) - BASE) // HOUR) + 2
        allnames = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)) and d in names)
        self.row = {}
        self.m = {f: np.full((len(allnames), self.n_h), np.nan, dtype=np.float32) for f in FIELDS}
        self.first = {}
        t0 = time.time()
        for i, sym in enumerate(allnames):
            sd = os.path.join(root, sym)
            kmin = None
            for fn in os.listdir(sd):
                if not fn.endswith(".jsonl"):
                    continue
                try:
                    with open(os.path.join(sd, fn), encoding="utf-8") as f:
                        for line in f:
                            try:
                                r = json.loads(line)
                            except ValueError:
                                continue
                            h = r.get("hour")
                            if not (h and r.get("mid_close")):
                                continue
                            try:
                                k = (calendar.timegm(time.strptime(h, "%Y-%m-%d-%H")) - BASE) // 3600
                            except ValueError:
                                continue
                            if not 0 <= k < self.n_h:
                                continue
                            for fld in FIELDS:
                                v = r.get(fld)
                                if v is not None:
                                    self.m[fld][i, k] = float(v)
                            kmin = k if kmin is None else min(kmin, k)
                except OSError:
                    continue
            if kmin is not None:
                self.row[sym] = i
                self.first[sym] = kmin
            if i % 100 == 0:
                say(f"сводки: {i}/{len(allnames)} имён, {time.time() - t0:.0f} с")
        self.first_all = min(self.first.values()) if self.first else 0

    def v(self, fld, sym, k):
        i = self.row.get(sym)
        if i is None or not 0 <= k < self.n_h:
            return None
        x = float(self.m[fld][i, k])
        return x if x == x else None

    def window(self, fld, sym, k0, k1):
        """Значения поля за часы [k0, k1]; пустой массив — имени нет."""
        i = self.row.get(sym)
        if i is None:
            return np.array([])
        return self.m[fld][i, max(k0, 0):min(k1, self.n_h - 1) + 1]

    def market(self, k0, k1):
        """Средний ход прокси-имён от закрытия часа k0 к закрытию k1; < 5 имён — None."""
        mv = []
        for p in PROXY:
            a, b = self.v("mid_close", p, k0), self.v("mid_close", p, k1)
            if a and b:
                mv.append(b / a - 1.0)
        return float(np.mean(mv)) if len(mv) >= 5 else None


def fund_interval_h(series, a):
    """Шаг начислений на момент входа, ч; None — ряда нет или шаг странный."""
    if series is None:
        return None
    tm = series[0]
    i = int(np.searchsorted(tm, int(a * 1000), "right")) - 1
    if i < 1:
        return None
    h = (float(tm[i]) - float(tm[i - 1])) / 3.6e6
    return h if 0.5 <= h <= 12.5 else None


def features(trades, M, series_of, crowd_of=None):
    """Признаки, известные в момент решения: час сигнала s — последний закрытый."""
    by_name = {}
    for t in trades:
        by_name.setdefault(t["sym"], []).append(float(t["opened_at"]))
    for v in by_name.values():
        v.sort()
    same = {}
    for t in trades:
        same.setdefault((t["sym"], float(t["opened_at"])), set()).add(t.get("arm"))
    out = []
    for t in trades:
        sym, T, a = t["sym"], float(t["opened_at"]), HR.t_in_of(t)
        s = hour_ix(T) - 1
        f = {}
        c = M.v("mid_close", sym, s)

        def ret(n):
            p = M.v("mid_close", sym, s - n)
            return (c / p - 1.0) if (c and p) else None
        f["ret_1"], f["ret_24"] = ret(1), ret(24)
        hi = M.window("mid_high", sym, s - 23, s)
        hi = hi[hi == hi] if len(hi) else hi
        f["off_high"] = (c / float(hi.max()) - 1.0) if (c and len(hi) >= 12) else None
        fr, ih = M.v("fr", sym, s), fund_interval_h(series_of(sym), a)
        f["fr_h"] = (fr / ih) if (fr is not None and ih) else None
        ts = np.array(by_name[sym])
        f["repeats"] = float(np.sum((ts >= T - 24 * HOUR) & (ts < T)))
        f["agree"] = 1.0 if len(same[(sym, T)]) >= 2 else 0.0
        f["rank"] = float(t["rank"]) if t.get("rank") is not None else None
        f["mkt_24"], f["mkt_4"] = M.market(s - 24, s), M.market(s - 4, s)
        tb, tsl = M.window("buy", sym, s - 23, s), M.window("sell", sym, s - 23, s)
        ok = (tb == tb) & (tsl == tsl) if len(tb) else np.array([])
        f["turn_24"] = float((tb[ok] + tsl[ok]).sum()) if (len(ok) and ok.sum() >= 12) else None
        f["spread"] = M.v("spread_bp", sym, s)
        o1, o0 = M.v("oi_usd", sym, s), M.v("oi_usd", sym, s - 24)
        f["oi_24"] = (o1 / o0 - 1.0) if (o1 and o0) else None
        lq = M.window("liq_short", sym, s - 3, s)
        lq = lq[lq == lq] if len(lq) else lq
        f["liq_4"] = float(lq.sum()) if len(lq) else None
        b1, s1 = M.v("buy", sym, s), M.v("sell", sym, s)
        f["buy_share"] = (b1 / (b1 + s1)) if (b1 is not None and s1 is not None and b1 + s1 > 0) else None
        f["crowd"] = crowd_of(sym, a) if crowd_of else None
        first = M.first.get(sym)
        if first is None:
            f["is_new"] = None
        else:
            born_in_record = first >= M.first_all + 240
            f["is_new"] = 1.0 if (born_in_record and s - first <= 7 * 24) else 0.0
        out.append(f)
    return out


def path_exit(t, M, horizon=24, take=None, stop_close=None, short=True):
    """→ (нетто б.п. без funding, момент выхода) по часовому пути; None — не измерено."""
    i = M.row.get(t["sym"])
    p0 = HR.entry_px(t)
    if i is None or not p0:
        return None
    fee = float(t["fee_bp"]) if t.get("fee_bp") is not None else HR.FLAT_ROUND_BP
    slip = float(t["slip_out_bp"]) if t.get("slip_out_bp") is not None else SLIP_OUT_DEFAULT
    T = float(t["opened_at"])
    h0, last = hour_ix(HR.t_in_of(t)), hour_ix(T) + horizon - 1
    if last >= M.n_h:
        return None
    close, low = M.m["mid_close"][i], M.m["mid_low"][i]
    sgn = -1.0 if short else 1.0
    for k in range(max(h0, 0), last + 1):
        c = float(close[k])
        if c != c:
            continue
        end = BASE + (k + 1) * HOUR
        if stop_close is not None and c >= p0 * (1.0 + stop_close):
            return sgn * (c / p0 - 1.0) * 1e4 - fee - slip - STRESS_BP, end
        if take is not None:
            lvl = p0 * (1.0 - take)
            if k == h0:
                if c <= lvl:
                    return sgn * (c / p0 - 1.0) * 1e4 - fee - slip, end
            else:
                lo = float(low[k])
                if lo == lo and lo <= lvl * (1.0 - THRU):
                    return take * 1e4 - fee, end
    c = float(close[last])
    if c != c:
        return None
    return sgn * (c / p0 - 1.0) * 1e4 - fee - slip, BASE + (last + 1) * HOUR


class Table:
    """Строки варианта: сделка j → (нетто б.п., funding б.п., вход, выход); mask — кто в варианте."""

    def __init__(self, trades, net, fund, t_exit, mask=None):
        self.T = np.array([float(t["opened_at"]) for t in trades])
        self.a = np.array([HR.t_in_of(t) for t in trades])
        self.sym = [t["sym"] for t in trades]
        self.net = np.asarray(net, dtype=float)
        self.fund = np.asarray(fund, dtype=float)
        self.exit = np.asarray(t_exit, dtype=float)
        ok = (self.net == self.net) & (self.exit == self.exit)
        self.mask = ok if mask is None else (ok & np.asarray(mask, dtype=bool))
        self.tot = self.net + np.where(self.fund == self.fund, self.fund, 0.0)

    def with_mask(self, mask):
        o = Table.__new__(Table)
        o.__dict__.update(self.__dict__)
        o.mask = self.mask & np.asarray(mask, dtype=bool)
        return o


def cap_mask(tab, k):
    """Не больше k открытых позиций на имя: решение знает только уже открытое."""
    keep = np.zeros(len(tab.a), dtype=bool)
    open_until = {}
    for j in np.argsort(tab.a, kind="stable"):
        if not tab.mask[j]:
            continue
        lst = [e for e in open_until.get(tab.sym[j], ()) if e > tab.a[j]]
        if len(lst) < k:
            keep[j] = True
            lst.append(tab.exit[j])
        open_until[tab.sym[j]] = lst
    return keep


def period_of(T):
    return "search" if T < SPLIT else "check"


def stats(tab, period):
    sel = tab.mask & ((tab.T < SPLIT) if period == "search" else (tab.T >= SPLIT) if period == "check"
                      else np.ones(len(tab.T), dtype=bool))
    n = int(sel.sum())
    if n < 5:
        return {"n": n}
    tot = tab.tot[sel]
    usd = tot / 1e4 * TICKET
    days = {}
    for e, u in zip(tab.exit[sel], usd):
        d = day_of(e)
        days[d] = days.get(d, 0.0) + float(u)
    order = sorted(days)
    dv = np.array([days[d] for d in order])
    cum = np.cumsum(dv)
    dd = float((cum - np.maximum.accumulate(np.maximum(cum, 0.0))).min())
    f = tab.fund[sel]
    f = f[f == f]
    return {"n": n, "usd": round(float(usd.sum()), 1), "per_trade_pct": round(float(tot.mean()) / 100, 3),
            "median_pct": round(float(np.median(tot)) / 100, 3), "win": round(float(np.mean(tot > 0)), 3),
            "t_day": None if HR.tstat(dv) is None else round(HR.tstat(dv), 2), "days": len(dv),
            "worst_day": round(float(dv.min()), 1), "max_dd": round(dd, 1),
            "ret_dd": round(float(usd.sum()) / abs(dd), 2) if dd < 0 else None,
            "worst_trade_pct": round(float(tot.min()) / 100, 1),
            "fund_pct": round(float(f.mean()) / 100, 3) if len(f) else None,
            "wo_top3d": round(float(dv.sum() - np.sort(dv)[-3:].sum()), 1) if len(dv) > 3 else None}


def null_share(base, mask, period, rng):
    """Доля случайных выборок того же размера из того же периода с доходом на сделку не хуже."""
    per = base.mask & ((base.T < SPLIT) if period == "search" else (base.T >= SPLIT))
    pool = base.tot[per]
    n = int((mask & per).sum())
    if n < 5 or n >= len(pool):
        return None
    obs = float(base.tot[mask & per].mean())
    hit = 0
    for _ in range(SEEDS):
        hit += 1 if float(pool[rng.permutation(len(pool))[:n]].mean()) >= obs else 0
    return round(hit / SEEDS, 3)


def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 5:
        return None
    rx, ry = np.argsort(np.argsort(x)).astype(float), np.argsort(np.argsort(y)).astype(float)
    if rx.std() == 0 or ry.std() == 0:
        return None
    return round(float(np.corrcoef(rx, ry)[0, 1]), 3)


def filter_mask(feats, name, cond):
    m = np.zeros(len(feats), dtype=bool)
    unk = 0
    for j, f in enumerate(feats):
        v = f.get(name)
        if v is None:
            unk += 1
        else:
            m[j] = bool(cond(v))
    return m, unk


def run(shorts, longs, M, fund_of, feats, say=log):
    rng = np.random.default_rng(28)
    net = [float(t["net_bp"]) for t in shorts]
    ex = [HR.t_out_of(t) for t in shorts]
    fund = [fund_of(t["sym"], HR.t_in_of(t), e) for t, e in zip(shorts, ex)]
    fund = [np.nan if v is None else v for v in fund]
    base = Table(shorts, net, fund, ex)
    res = {"base": {p: stats(base, p) for p in ("search", "check", "all")},
           "fund_cover": round(float(np.mean(base.fund == base.fund)), 4)}

    # --- портрет ---
    res["portrait"] = {}
    tot_usd = float(base.tot[base.mask].sum())
    for key, label, buckets in PORTRAIT:
        rows = []
        vals = np.array([np.nan if f.get(key) is None else f[key] for f in feats])
        for lo, hi, name in buckets:
            m = base.mask & (vals >= lo) & (vals < hi)
            if m.sum() < 5:
                rows.append({"bucket": name, "n": int(m.sum())})
                continue
            fz = base.fund[m]
            rows.append({"bucket": name, "n": int(m.sum()),
                         "gross_pct": round(float(base.net[m].mean()) / 100, 2),
                         "fund_pct": round(float(np.nanmean(fz)) / 100, 2) if (fz == fz).any() else None,
                         "net_pct": round(float(base.tot[m].mean()) / 100, 2),
                         "share_usd": round(float(base.tot[m].sum()) / tot_usd, 3) if tot_usd else None,
                         "worst_pct": round(float(base.tot[m].min()) / 100, 0)})
        rows.append({"bucket": "не измерено", "n": int((base.mask & ~(vals == vals)).sum())})
        res["portrait"][key] = {"label": label, "rows": rows}

    # --- фильтры ---
    res["filters"] = {}
    masks = {}
    for key, group, label, feat, cond in FILTERS:
        m, unk = filter_mask(feats, feat, cond)
        masks[key] = m
        tab = base.with_mask(m)
        res["filters"][key] = {"group": group, "label": label, "unmeasured": unk,
                               "search": stats(tab, "search"), "check": stats(tab, "check"),
                               "null_search": null_share(base, m, "search", rng),
                               "null_check": null_share(base, m, "check", rng)}
    say(f"фильтров {len(FILTERS)}")

    # --- выходы (по пути) ---
    def exit_table(trades, **kw):
        nets, exits = [], []
        for t in trades:
            r = path_exit(t, M, **kw)
            nets.append(np.nan if r is None else r[0])
            exits.append(np.nan if r is None else r[1])
        f = [np.nan if (e != e) else (fund_of(t["sym"], HR.t_in_of(t), e)) for t, e in zip(trades, exits)]
        f = [np.nan if v is None else v for v in f]
        return Table(trades, nets, f, exits)

    exits = {"h24_path": dict(horizon=24)}
    for h in HORIZONS:
        if h != 24:
            exits[f"h{h}"] = dict(horizon=h)
    for x in TAKES:
        exits[f"take{int(x * 100)}"] = dict(horizon=24, take=x)
    for x in STOPS_CLOSE:
        exits[f"stopc{int(x * 100)}"] = dict(horizon=24, stop_close=x)
    exit_tabs = {k: exit_table(shorts, **kw) for k, kw in exits.items()}
    res["exits"] = {k: {p: stats(tb, p) for p in ("search", "check")} for k, tb in exit_tabs.items()}
    say(f"выходов {len(exits)}")

    # --- предел позиций на имя ---
    res["caps"] = {}
    cap_masks = {}
    for k in CAPS:
        cap_masks[k] = cap_mask(base, k)
        tb = base.with_mask(cap_masks[k])
        res["caps"][str(k)] = {p: stats(tb, p) for p in ("search", "check")}

    # --- хедж рынком ---
    res["hedge"] = {}
    for beta in (0.4, 1.0):
        hn = []
        for t, n0, e in zip(shorts, net, ex):
            w = M.market(hour_ix(float(t["opened_at"])) - 1, hour_ix(e) - 1)
            hn.append(np.nan if w is None else n0 + beta * w * 1e4 - beta * HEDGE_COST_BP)
        tb = Table(shorts, hn, fund, ex)
        res["hedge"][str(beta)] = {p: stats(tb, p) for p in ("search", "check")}

    # --- шорт по лонгам модели ---
    res["reverse_longs"] = {}
    for arm in ("all", "gbm", "nn"):
        sub = [t for t in longs if arm == "all" or t.get("arm") == arm]
        if len(sub) < 50:
            continue
        nets, exs = [], []
        for t in sub:
            q = dict(t)
            p = t.get("px_live") or t.get("entry_px")
            q["fill_in"] = float(p) * (1.0 - SLIP_OUT_DEFAULT / 1e4) if p else None
            r = path_exit(q, M, horizon=24) if q["fill_in"] else None
            nets.append(np.nan if r is None else r[0])
            exs.append(np.nan if r is None else r[1])
        f = [np.nan if e != e else fund_of(t["sym"], HR.t_in_of(t), e) for t, e in zip(sub, exs)]
        f = [np.nan if v is None else v for v in f]
        tb = Table(sub, nets, f, exs)
        res["reverse_longs"][arm] = {p: stats(tb, p) for p in ("search", "check")}

    # --- сборка по поиску ---
    b_s = res["base"]["search"]
    elig = {}
    for key, r in res["filters"].items():
        s = r["search"]
        if (s.get("n", 0) >= MIN_N_SEARCH and s.get("t_day") is not None
                and s["per_trade_pct"] > b_s["per_trade_pct"]
                and r["null_search"] is not None and r["null_search"] <= NULL_MAX):
            g = r["group"]
            if g not in elig or s["t_day"] > res["filters"][elig[g]]["search"]["t_day"]:
                elig[g] = key
    chosen = sorted(elig.values(), key=lambda k: -res["filters"][k]["search"]["t_day"])[:MAX_GROUPS]

    def better(s, ref):
        return (s.get("t_day") is not None and ref.get("t_day") is not None and s["t_day"] > ref["t_day"]
                and s.get("ret_dd") is not None and ref.get("ret_dd") is not None and s["ret_dd"] > ref["ret_dd"])
    ref_exit = res["exits"]["h24_path"]["search"]
    best_exit = None
    for k, r in res["exits"].items():
        if k != "h24_path" and better(r["search"], ref_exit):
            if best_exit is None or r["search"]["t_day"] > res["exits"][best_exit]["search"]["t_day"]:
                best_exit = k
    best_cap = None
    for k, r in res["caps"].items():
        if better(r["search"], b_s):
            if best_cap is None or r["search"]["t_day"] > res["caps"][best_cap]["search"]["t_day"]:
                best_cap = k
    m = np.ones(len(shorts), dtype=bool)
    for k in chosen:
        m &= masks[k]
    src = exit_tabs[best_exit] if best_exit else base
    comb = src.with_mask(m)
    if best_cap:
        comb = comb.with_mask(cap_mask(comb, int(best_cap)))
    c_s, c_c = stats(comb, "search"), stats(comb, "check")
    ref_c = stats(src, "check")                              # база с тем же выходом на проверке
    null_c = null_share(src, comb.mask, "check", rng)
    res["combo"] = {"filters": chosen, "exit": best_exit, "cap": best_cap, "search": c_s, "check": c_c,
                    "base_same_exit_check": ref_c, "null_check": null_c,
                    "labels": [res["filters"][k]["label"] for k in chosen]}

    # --- связь поиска и проверки по фильтрам ---
    xs, ys = [], []
    for r in res["filters"].values():
        if r["search"].get("n", 0) >= 100 and r["check"].get("n", 0) >= 100:
            xs.append(r["search"]["per_trade_pct"])
            ys.append(r["check"]["per_trade_pct"])
    res["rank_corr"] = spearman(xs, ys)
    res["rank_corr_n"] = len(xs)

    b_c = res["base"]["check"]
    if not chosen and not best_exit and not best_cap:
        res["verdict"] = {"judged": False, "why": "по поиску не отобран ни один вариант — сборки нет"}
    else:
        c = {"n": c_c.get("n", 0) >= CHECK_MIN_N,
             "sum_pos": (c_c.get("usd") or 0) > 0,
             "t_day": (c_c.get("t_day") or 0) >= T_MIN,
             "per_trade": (c_c.get("per_trade_pct") or -1e9) > b_c["per_trade_pct"],
             "ret_dd": (c_c.get("ret_dd") is not None and b_c.get("ret_dd") is not None
                        and c_c["ret_dd"] > b_c["ret_dd"]),
             # нуль судит ОТБОР сделок; сборка без фильтров отбора не делает — нуль к ней не применим
             "null": (null_c is not None and null_c <= NULL_MAX) if chosen else True}
        res["verdict"] = {"judged": True, "criteria": c, "holds": all(c.values()),
                          "screen_informative": (res["rank_corr"] is not None and res["rank_corr"] > RANK_CORR_MIN)}
    return res


def _p(x, nd=2):
    return "—" if x is None else f"{x:+.{nd}f} %"


def _u(x):
    return "—" if x is None else f"{x:+,.0f} $".replace(",", " ")


def _row(label, s):
    if not s or s.get("n", 0) < 5:
        return f"| {label} | {s.get('n', 0) if s else 0} | — | — | — | — | — | — |"
    return (f"| {label} | {s['n']} | {_p(s['per_trade_pct'])} | {_u(s['usd'])} | {s['t_day']} | "
            f"{_u(s['max_dd'])} | {s['ret_dd'] if s['ret_dd'] is not None else '—'} | {_p(s['worst_trade_pct'], 0)} |")


HEAD = ["| вариант | сделок | на сделку | Σ $ | t дни | просадка | доход/просадка | худшая сделка |",
        "|---|--:|--:|--:|--:|--:|--:|--:|"]


def report(res, meta):
    v = res["verdict"]
    cb = res["combo"]
    L = ["# Шорты `h24`: перебор вариантов (поиск 08.08–31.10, проверка 01.11–28.12)", "",
         f"Прогон {meta['computed_at']} UTC · шортов {meta['n']} · билет {TICKET:.0f} $ · funding учтён (покрытие "
         f"{res['fund_cover']:.1%}) · фильтров {len(res['filters'])}, выходов {len(res['exits'])}, пределов {len(res['caps'])}.", ""]
    said = {"n": f"сделок ≥ {CHECK_MIN_N}", "sum_pos": "Σ > 0", "t_day": f"t по дням ≥ {T_MIN:g}",
            "per_trade": "на сделку выше базы", "ret_dd": "доход/просадка выше базы", "null": f"нуль ≤ {NULL_MAX}"}
    if not v.get("judged"):
        L += [f"**Вердикт: не судится** — {v['why']}.", ""]
    else:
        L += [f"**Вердикт на проверке: улучшение {'ПОДТВЕРЖДЕНО' if v['holds'] else 'НЕ подтверждено'}.** "
              + "; ".join(f"{said[k]} — {'да' if ok else 'НЕТ'}" for k, ok in v["criteria"].items()) + ".",
              f"Связь поиска и проверки по фильтрам (ранговая корреляция дохода на сделку, {res['rank_corr_n']} фильтров): "
              f"{res['rank_corr']} — перебор {'информативен' if v['screen_informative'] else 'НЕ отличим от шума'} (порог {RANK_CORR_MIN}).", ""]
    L += ["## Сборка, выбранная по поиску", "",
          "Фильтры: " + ("; ".join(cb["labels"]) if cb["labels"] else "ни один не прошёл отбор") +
          f". Выход: {cb['exit'] or 'как в книге (24 ч)'}. Предел на имя: {cb['cap'] or 'нет'}.", ""] + HEAD
    L += [_row("база · поиск", res["base"]["search"]), _row("сборка · поиск", cb["search"]),
          _row("база · ПРОВЕРКА", res["base"]["check"]), _row("база с выходом сборки · ПРОВЕРКА", cb["base_same_exit_check"]),
          _row("**сборка · ПРОВЕРКА**", cb["check"]), "",
          f"Нуль сборки на проверке (случайные выборки того же размера): {cb['null_check']}.", ""]
    L += ["## Портрет входа (всё окно, описание)", ""]
    for key, pr in res["portrait"].items():
        L += [f"**{pr['label']}**", "", "| корзина | сделок | брутто | funding | нетто | доля всего дохода | худшая |", "|---|--:|--:|--:|--:|--:|--:|"]
        for r in pr["rows"]:
            if r.get("net_pct") is None:
                L.append(f"| {r['bucket']} | {r['n']} | — | — | — | — | — |")
            else:
                L.append(f"| {r['bucket']} | {r['n']} | {_p(r['gross_pct'])} | {_p(r['fund_pct'])} | {_p(r['net_pct'])} | "
                         f"{r['share_usd']:.0%} | {_p(r['worst_pct'], 0)} |")
        L.append("")
    L += ["## Фильтры входа", "",
          "| фильтр | поиск: сделок | на сделку | t | нуль | проверка: сделок | на сделку | t | нуль | не измерено |",
          "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|",
          f"| **база (все шорты)** | {res['base']['search']['n']} | {_p(res['base']['search']['per_trade_pct'])} | {res['base']['search']['t_day']} | — | "
          f"{res['base']['check']['n']} | {_p(res['base']['check']['per_trade_pct'])} | {res['base']['check']['t_day']} | — | — |"]
    for key, r in res["filters"].items():
        s, c = r["search"], r["check"]
        L.append(f"| {r['label']} | {s.get('n', 0)} | {_p(s.get('per_trade_pct'))} | {s.get('t_day', '—')} | {r['null_search'] if r['null_search'] is not None else '—'} | "
                 f"{c.get('n', 0)} | {_p(c.get('per_trade_pct'))} | {c.get('t_day', '—')} | {r['null_check'] if r['null_check'] is not None else '—'} | {r['unmeasured']} |")
    names = {"h24_path": "срок 24 ч (база по пути)", "h4": "срок 4 ч", "h8": "срок 8 ч", "h12": "срок 12 ч", "h48": "срок 48 ч",
             "take5": "тейк 5 %", "take10": "тейк 10 %", "take20": "тейк 20 %",
             "stopc30": "стоп по закрытию часа 30 %", "stopc50": "стоп по закрытию часа 50 %"}
    for title, block, nm in (("Выходы", res["exits"], names),
                             ("Предел открытых позиций на имя", res["caps"], {k: f"не больше {k}" for k in res["caps"]}),
                             ("Хедж рынком", res["hedge"], {k: f"β {k}" for k in res["hedge"]}),
                             ("Шорт по ЛОНГАМ модели", res["reverse_longs"], {"all": "обе руки", "gbm": "деревья", "nn": "сеть"})):
        L += ["", f"## {title}", ""]
        for p, pl in (("search", "поиск"), ("check", "ПРОВЕРКА")):
            L += [f"**{pl}**", ""] + HEAD + [_row(nm.get(k, k), r[p]) for k, r in block.items()] + [""]
    L += ["## Чего замер НЕ говорит", "",
          "- Окно записи 4.7 месяца: проверка — 58 дней одного рыночного режима.",
          "- Путь часовой; тейк засчитан при проходе уровня на 0.2 % насквозь по минимуму часа, порядок цен внутри часа неизвестен.",
          "- Равный билет без кассы и реинвеста; исполнение живьём не мерилось.",
          "- Вариантов много: одиночная строка таблицы — не результат; результат — сборка на проверке и связь поиска с проверкой.", ""]
    return "\n".join(L)


def main():
    try:
        with open("/proc/meminfo") as f:
            avail = next(int(x.split()[1]) // 1024 for x in f if x.startswith("MemAvailable"))
    except (OSError, StopIteration):
        avail = None
    if avail is not None and avail < 3000:
        print(f"свободной памяти {avail} МБ < 3000 — прогон не начат, чтобы не мешать циклу")
        return
    t0 = time.time()
    import side_split as SS                                   # noqa: E402
    tr, _m = SS.load_trades(os.path.join(OUT, HR.BOOK_DIR), log=lambda *a: None)
    closed = [t for t in (tr or []) if t.get("state") == "закрыта" and t.get("net_bp") is not None]
    shorts = [t for t in closed if t.get("side") == "short" and HR.entry_px(t)]
    longs = [t for t in closed if t.get("side") == "long"]
    log(f"закрытых шортов {len(shorts)}, лонгов {len(longs)}")
    if not shorts:
        print("сделок нет — отчёт не пишется")
        return
    import costs as C                                         # noqa: E402
    ctx = C.context(log=log)
    if ctx.get("error") or not ctx.get("funding"):
        print(f"funding не загружен: {ctx.get('error')} — прогон остановлен")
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
    names = {t["sym"] for t in shorts} | {t["sym"] for t in longs} | set(PROXY)
    M = Mats(HR.SUMMARY_DIR, names)
    log(f"имён с путём {len(M.row)} из {len(names)}")
    feats = features(shorts, M, series_of, crowd_of)
    cov = {k: round(sum(1 for f in feats if f.get(k) is not None) / len(feats), 3) for k in feats[0]}
    log(f"покрытие признаков: {cov}")
    res = run(shorts, longs, M, fund_of, feats)
    meta = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "n": len(shorts),
            "feature_cover": cov, "secs": round(time.time() - t0, 1)}
    res["meta"] = meta
    os.makedirs(OUT, exist_ok=True)
    text = report(res, meta)
    for name, body in (("H24-short-lab.json", json.dumps(res, ensure_ascii=False)), ("H24-short-lab.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    # в лог идёт хвост в 400 строк: главное — в конце
    cut = text.split("## Фильтры входа")[0]
    print(cut)
    print(f"полный отчёт: research/s8_loop/out/H24-short-lab.md; готово за {meta['secs']} с")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: перебор вариантов шортов h24 (H24-short-lab)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
