"""На каких типах активов работают книги `h24` и `h24r` (владелец 29.12).

Вопрос владельца: «на каких типах активах лучше всего ведут себя эти
стратегии. Возможно, есть смысл торговать только низколиквидные активы,
либо высоколиквидные, либо с какой-то сферы определённой».

Что считается. Закрытые сделки книги `h24` на равном билете 100 $, деньги
с funding (как `h24_short_lab.py`): три набора — все шорты (S), шорты с
повтором входа ≥ 12 за 24 ч (R, правило книги `h24r`), все лонги (L).
Каждая сделка получает признаки АКТИВА, известные в час решения:
оборот, место по обороту среди всех монет, спред, открытый интерес,
оборот к интересу, размах и волатильность, связь с рынком, возраст
листинга, цена, шаг funding; и три признака имени: сектор (`sectors.py`,
размечен вслепую), метка площадки innovation, префикс «1000».

Это описание по сделкам, а не касса: у кассы свои очереди и потолки.

ВСЁ НИЖЕ ОБЪЯВЛЕНО ДО ПРОГОНА (право на итерацию одно).

Границы корзин — константы `DIMS`, не подбирались по результату.
Половины окна — те же, что у перебора 28.12: до 01.11 и с 01.11.

Нуль корзины: случайный набор ТАКОГО ЖЕ числа сделок из того же набора
и той же половины, набранный целыми «имя × сутки» (сделки одного имени
за сутки зависимы — поштучная выборка занижала бы шум), 200 зёрен.
У признаков имени — ещё перестановка меток между именами, 300 зёрен.

Вердикт корзины:
  «преимущество» — в каждой половине сделок ≥ MIN_N (R: MIN_N_R), на
     сделку выше набора в ОБЕИХ половинах, нуль ≤ 0.05 в обеих, t по дням
     ≥ 2 на всём окне, и без лучшего имени всё ещё выше набора;
  «избегать» — сделок хватает, на сделку < 0 в обеих половинах и нуль
     ≥ 0.95 в обеих;
  «мало сделок» — в какой-то половине меньше порога;
  иначе «не отличима».
Зависимость по упорядоченному признаку «подтверждена», если ранговая
связь номера корзины с доходом на сделку ≥ 0.8 по модулю и одного знака
в обеих половинах.

Корзин около 65 на набор: при пороге 0.05 в двух независимых половинах
ложных «преимуществ» ожидается ≈ 0.2 на набор — одна находка без
механизма весит мало, и это сказано в отчёте.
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
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "dca_paper"))

import h24_short_real as HR                                   # noqa: E402
import h24_short_lab as LAB                                   # noqa: E402
import sectors as SEC                                         # noqa: E402

OUT = os.path.join(HERE, "out")
INSTRUMENTS = os.path.join(os.path.dirname(HERE), "a1_universe", "out", "instruments.json")
NON_CRYPTO = ("stock", "ETF", "commodity", "forex")
TICKET = HR.TICKET
SPLIT = LAB.SPLIT
HOUR = 3600.0
REPEAT_MIN = 12
MIN_N = 200
MIN_N_R = 100
SEEDS = 200
NAME_SEEDS = 300
NULL_ADV, NULL_AVOID = 0.05, 0.95
T_MIN = 2.0
MONO_MIN = 0.8
MONO_BUCKET_N = 50
PERSIST_MIN_N = 20
MEM_LIMIT_MB = 2500
INF = float("inf")
M1 = 1e6

DIMS = [
    ("turn_24", "оборот за 24 ч", True,
     [(0, M1, "< 1 млн $"), (M1, 5 * M1, "1–5 млн $"), (5 * M1, 20 * M1, "5–20 млн $"),
      (20 * M1, 100 * M1, "20–100 млн $"), (100 * M1, INF, "≥ 100 млн $")]),
    ("liq_rank", "место по обороту среди всех монет", True,
     [(1, 21, "топ-20"), (21, 51, "21–50"), (51, 151, "51–150"), (151, 301, "151–300"),
      (301, INF, "ниже 300")]),
    ("spread", "спред", True,
     [(0, 2, "≤ 0.02 %"), (2, 5, "0.02–0.05 %"), (5, 10, "0.05–0.10 %"), (10, 20, "0.10–0.20 %"),
      (20, INF, "> 0.20 %")]),
    ("oi_usd", "открытый интерес", True,
     [(0, M1, "< 1 млн $"), (M1, 5 * M1, "1–5 млн $"), (5 * M1, 20 * M1, "5–20 млн $"),
      (20 * M1, 100 * M1, "20–100 млн $"), (100 * M1, INF, "≥ 100 млн $")]),
    ("heat", "оборот за сутки к открытому интересу", True,
     [(0, 0.5, "< 0.5"), (0.5, 2, "0.5–2"), (2, 5, "2–5"), (5, INF, "> 5")]),
    ("range_24", "размах цены за 24 ч", True,
     [(0, 0.05, "< 5 %"), (0.05, 0.10, "5–10 %"), (0.10, 0.20, "10–20 %"), (0.20, 0.40, "20–40 %"),
      (0.40, INF, "> 40 %")]),
    ("vol_7d", "дневная волатильность за 7 суток", True,
     [(0, 0.03, "< 3 %"), (0.03, 0.06, "3–6 %"), (0.06, 0.10, "6–10 %"), (0.10, 0.20, "10–20 %"),
      (0.20, INF, "> 20 %")]),
    ("corr_7d", "связь с рынком за 7 суток", True,
     [(-1.01, 0.2, "< 0.2"), (0.2, 0.4, "0.2–0.4"), (0.4, 0.6, "0.4–0.6"), (0.6, 0.8, "0.6–0.8"),
      (0.8, 1.01, "> 0.8")]),
    ("age_d", "возраст листинга на площадке", True,
     [(0, 7, "≤ 7 суток"), (7, 30, "7–30 суток"), (30, 90, "1–3 мес"), (90, 365, "3–12 мес"),
      (365, 730, "1–2 года"), (730, INF, "старше 2 лет")]),
    ("price", "цена монеты", True,
     [(0, 0.001, "< 0.001 $"), (0.001, 0.01, "0.001–0.01 $"), (0.01, 0.1, "0.01–0.1 $"),
      (0.1, 1, "0.1–1 $"), (1, 10, "1–10 $"), (10, 100, "10–100 $"), (100, INF, "≥ 100 $")]),
    ("fund_h", "шаг funding контракта", True,
     [(0.5, 1.5, "1 ч"), (1.5, 3, "2 ч"), (3, 6, "4 ч"), (6, 13, "8 ч")]),
    ("sector", "сектор (ручная разметка)", False,
     [(i, i + 1, SEC.LABEL[k]) for i, k in enumerate(SEC.ORDER)]),
    ("innov", "метка площадки innovation", False,
     [(1, 2, "innovation"), (0, 1, "обычный контракт")]),
    ("kpref", "префикс 1000 в имени", False,
     [(1, 2, "с префиксом"), (0, 1, "без префикса")]),
]
NAME_DIMS = ("sector", "innov", "kpref")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def mem_mb():
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def instruments():
    try:
        with open(INSTRUMENTS, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


class Cross:
    """Сечения по всем монетам: оборот за 24 ч, его ранг, ход рынка."""

    def __init__(self, M, inst):
        tb, ts = M.m["buy"], M.m["sell"]
        ok = (tb == tb) & (ts == ts)
        turn = np.where(ok, tb + ts, 0.0).astype(np.float64)
        cs = np.concatenate([np.zeros((turn.shape[0], 1)), np.cumsum(turn, axis=1)], axis=1)
        cn = np.concatenate([np.zeros((turn.shape[0], 1)), np.cumsum(ok, axis=1)], axis=1)
        n_h = turn.shape[1]
        lo = np.maximum(np.arange(n_h) - 23, 0)
        hi = np.arange(n_h) + 1
        s24 = cs[:, hi] - cs[:, lo]
        n24 = cn[:, hi] - cn[:, lo]
        self.turn24 = np.where(n24 >= 12, s24, np.nan)
        self.crypto = np.ones(turn.shape[0], dtype=bool)
        for sym, i in M.row.items():
            if (inst.get(sym) or {}).get("symbol_type") in NON_CRYPTO:
                self.crypto[i] = False
        c = M.m["mid_close"].astype(np.float64)
        with np.errstate(divide="ignore", invalid="ignore"):
            r = np.log(c[:, 1:] / c[:, :-1])
        self.ret = np.concatenate([np.full((c.shape[0], 1), np.nan), r], axis=1)
        rows = [M.row[p] for p in LAB.PROXY if p in M.row]
        pr = self.ret[rows] if rows else np.full((1, n_h), np.nan)
        cnt = (pr == pr).sum(axis=0)
        with np.errstate(invalid="ignore"):
            self.mkt = np.where(cnt >= 5, np.nansum(pr, axis=0) / np.maximum(cnt, 1), np.nan)

    def rank(self, i, k):
        col = self.turn24[:, k]
        own = col[i]
        if own != own:
            return None
        return float(1 + int(np.sum((col > own) & self.crypto)))


def features(trades, M, X, inst, series_of):
    by_name = {}
    for t in trades:
        by_name.setdefault(t["sym"], []).append(float(t["opened_at"]))
    for sym in by_name:
        by_name[sym] = np.array(sorted(by_name[sym]))
    out = []
    for t in trades:
        sym, T, a = t["sym"], float(t["opened_at"]), HR.t_in_of(t)
        s = HR.hour_ix(T) - 1
        i = M.row.get(sym)
        f = {}
        ts = by_name[sym]
        f["repeats"] = float(np.sum((ts >= T - 24 * HOUR) & (ts < T)))
        rec = inst.get(sym) or {}
        coin = rec.get("base_coin") or (sym[:-4] if sym.endswith("USDT") else sym)
        sec = SEC.of(coin)
        f["sector"] = float(SEC.ORDER.index(sec)) if sec else None
        f["innov"] = (1.0 if rec.get("symbol_type") == "innovation" else 0.0) if rec else None
        f["kpref"] = 1.0 if (str(coin).startswith("1000") or str(coin).endswith("1000")) else 0.0
        try:
            lt = float(rec.get("launch_time"))
            lt = lt / 1000.0 if lt > 1e11 else lt
            f["age_d"] = (T - lt) / 86400.0 if 0 < lt <= T else None
        except (TypeError, ValueError):
            f["age_d"] = None
        f["fund_h"] = LAB.fund_interval_h(series_of(sym), a)
        if i is None or not 0 <= s < M.n_h:
            out.append(f)
            continue
        f["price"] = M.v("mid_close", sym, s)
        tv = float(X.turn24[i, s])
        f["turn_24"] = tv if tv == tv else None
        f["liq_rank"] = X.rank(i, s)
        f["spread"] = M.v("spread_bp", sym, s)
        f["oi_usd"] = M.v("oi_usd", sym, s)
        f["heat"] = (f["turn_24"] / f["oi_usd"]) if (f["turn_24"] is not None and f["oi_usd"]) else None
        hi, lo = M.window("mid_high", sym, s - 23, s), M.window("mid_low", sym, s - 23, s)
        okh = (hi == hi) & (lo == lo) & (lo > 0)
        f["range_24"] = (float(hi[okh].max() / lo[okh].min() - 1.0) if okh.sum() >= 12 else None)
        k0 = max(s - 167, 0)
        r, m = X.ret[i, k0:s + 1], X.mkt[k0:s + 1]
        okr = r == r
        f["vol_7d"] = float(np.std(r[okr]) * np.sqrt(24.0)) if okr.sum() >= 72 else None
        okc = okr & (m == m)
        if okc.sum() >= 72 and np.std(r[okc]) > 0 and np.std(m[okc]) > 0:
            f["corr_7d"] = float(np.corrcoef(r[okc], m[okc])[0, 1])
        else:
            f["corr_7d"] = None
        out.append(f)
    return out


class Book:
    """Набор сделок: деньги на сделку (б.п. с funding), моменты, имена, кластеры."""

    def __init__(self, key, label, trades, feats, fund_of, long_side=False, min_n=MIN_N):
        self.key, self.label, self.min_n = key, label, min_n
        self.T = np.array([float(t["opened_at"]) for t in trades])
        self.exit = np.array([HR.t_out_of(t) for t in trades])
        self.net = np.array([float(t["net_bp"]) for t in trades])
        fund = []
        for t, e in zip(trades, self.exit):
            v = fund_of(t["sym"], HR.t_in_of(t), e)
            fund.append(np.nan if v is None else (-v if long_side else v))
        self.fund = np.array(fund)
        self.tot = self.net + np.where(self.fund == self.fund, self.fund, 0.0)
        names = sorted({t["sym"] for t in trades})
        ix = {s: j for j, s in enumerate(names)}
        self.names = names
        self.sym = np.array([ix[t["sym"]] for t in trades])
        self.half = np.where(self.T < SPLIT, 0, 1)
        self.feats = feats
        day = (self.T // 86400).astype(np.int64)
        self.cl = {}
        for h in (0, 1):
            sel = np.where(self.half == h)[0]
            if not len(sel):
                self.cl[h] = (np.array([]), np.array([]), np.array([]))
                continue
            code = self.sym[sel] * 100000 + (day[sel] - day.min())
            _u, inv = np.unique(code, return_inverse=True)
            self.cl[h] = (np.bincount(inv, weights=self.tot[sel]), np.bincount(inv).astype(float),
                          float(self.tot[sel].mean()))

    def vals(self, key):
        return np.array([np.nan if f.get(key) is None else float(f[key]) for f in self.feats])

    def null(self, h, n, obs, rng):
        """Доля случайных наборов «имя × сутки» того же размера с доходом на сделку не хуже."""
        S, N, _b = self.cl[h]
        if n < 5 or not len(S) or n >= N.sum():
            return None
        hit = 0
        for _ in range(SEEDS):
            p = rng.permutation(len(S))
            cn = np.cumsum(N[p])
            j = int(np.searchsorted(cn, n))
            hit += 1 if float(np.cumsum(S[p])[j] / cn[j]) >= obs else 0
        return round(hit / SEEDS, 3)


def tstat_days(exit_ts, usd):
    days = {}
    for e, u in zip(exit_ts, usd):
        d = int(e // 86400)
        days[d] = days.get(d, 0.0) + float(u)
    v = np.array(list(days.values()))
    t = HR.tstat(v)
    return None if t is None else round(float(t), 2)


def bucket_stats(B, m, rng, base):
    n = int(m.sum())
    row = {"n": n}
    if n < 5:
        return row
    tot = B.tot[m]
    f = B.fund[m]
    f = f[f == f]
    by = np.bincount(B.sym[m], weights=tot, minlength=len(B.names))
    best = int(np.argmax(by))
    rest = m & (B.sym != best)
    row.update({
        "names": int(len(np.unique(B.sym[m]))),
        "gross": float(B.net[m].mean()), "fund": (float(f.mean()) if len(f) else None),
        "per": float(tot.mean()), "median": float(np.median(tot)), "win": float(np.mean(tot > 0)),
        "t_day": tstat_days(B.exit[m], tot / 1e4 * TICKET),
        "usd": float(tot.sum() / 1e4 * TICKET), "worst": float(tot.min()),
        "best_name": B.names[best], "best_share": (float(by[best] / tot.sum()) if tot.sum() else None),
        "wo_best": (float(B.tot[rest].mean()) if rest.sum() >= 5 else None),
    })
    for h in (0, 1):
        mh = m & (B.half == h)
        nh = int(mh.sum())
        row[f"n{h + 1}"] = nh
        row[f"h{h + 1}"] = float(B.tot[mh].mean()) if nh >= 5 else None
        row[f"null{h + 1}"] = B.null(h, nh, row[f"h{h + 1}"], rng) if nh >= 5 else None
    row["verdict"] = verdict(row, base, B.min_n)
    return row


def verdict(r, base, min_n):
    if r.get("n1", 0) < min_n or r.get("n2", 0) < min_n:
        return "мало сделок"
    h1, h2, z1, z2 = r["h1"], r["h2"], r["null1"], r["null2"]
    if None in (h1, h2, z1, z2):
        return "мало сделок"
    if (h1 > base["h1"] and h2 > base["h2"] and z1 <= NULL_ADV and z2 <= NULL_ADV
            and (r["t_day"] or 0) >= T_MIN and r["wo_best"] is not None and r["wo_best"] > base["per"]):
        return "преимущество"
    if h1 < 0 and h2 < 0 and z1 >= NULL_AVOID and z2 >= NULL_AVOID:
        return "избегать"
    return "не отличима"


def name_null(B, vals, lo, hi, rng):
    """Перестановка меток между именами: доля перестановок с доходом на сделку не хуже."""
    cls = np.full(len(B.names), np.nan)
    for j, v in zip(B.sym, vals):
        cls[j] = v
    s = np.bincount(B.sym, weights=B.tot, minlength=len(B.names))
    n = np.bincount(B.sym, minlength=len(B.names)).astype(float)
    inb = (cls >= lo) & (cls < hi)
    if inb.sum() < 2 or n[inb].sum() < 5:
        return None
    obs = s[inb].sum() / n[inb].sum()
    hit = 0
    for _ in range(NAME_SEEDS):
        p = rng.permutation(len(cls))
        q = inb[p]
        hit += 1 if s[q].sum() / max(n[q].sum(), 1.0) >= obs else 0
    return round(hit / NAME_SEEDS, 3)


def base_of(B):
    out = {"n": len(B.tot), "per": float(B.tot.mean()), "names": len(B.names),
           "gross": float(B.net.mean()), "usd": float(B.tot.sum() / 1e4 * TICKET),
           "t_day": tstat_days(B.exit, B.tot / 1e4 * TICKET),
           "fund_cover": float(np.mean(B.fund == B.fund))}
    for h in (0, 1):
        mh = B.half == h
        out[f"n{h + 1}"] = int(mh.sum())
        out[f"h{h + 1}"] = float(B.tot[mh].mean()) if mh.sum() else None
    return out


def analyse(B):
    rng = np.random.default_rng(29)
    base = base_of(B)
    res = {"base": base, "dims": {}, "found": [], "avoid": []}
    for key, label, ordered, buckets in DIMS:
        vals = B.vals(key)
        rows = []
        for lo, hi, name in buckets:
            m = (vals >= lo) & (vals < hi)
            r = bucket_stats(B, m, rng, base)
            r["bucket"] = name
            if key in NAME_DIMS and r["n"] >= 5:
                r["name_null"] = name_null(B, vals, lo, hi, rng)
            rows.append(r)
            if r.get("verdict") == "преимущество":
                res["found"].append(f"{label}: {name}")
            if r.get("verdict") == "избегать":
                res["avoid"].append(f"{label}: {name}")
        unk = int((vals != vals).sum())
        mono = None
        if ordered:
            mono = {}
            for h in (1, 2):
                xs = [(j, r[f"h{h}"]) for j, r in enumerate(rows)
                      if r.get(f"n{h}", 0) >= MONO_BUCKET_N and r.get(f"h{h}") is not None]
                mono[f"h{h}"] = (LAB.spearman([a for a, _ in xs], [b for _, b in xs]) if len(xs) >= 4 else None)
            a, b = mono["h1"], mono["h2"]
            mono["ok"] = bool(a is not None and b is not None and abs(a) >= MONO_MIN
                              and abs(b) >= MONO_MIN and a * b > 0)
        res["dims"][key] = {"label": label, "rows": rows, "unknown": unk, "mono": mono}
    # имена: концентрация и устойчивость «хорошего имени» между половинами
    s = np.bincount(B.sym, weights=B.tot / 1e4 * TICKET, minlength=len(B.names))
    n = np.bincount(B.sym, minlength=len(B.names))
    order = np.argsort(s)
    pos = s[s > 0].sum()
    res["names"] = {
        "n": len(B.names), "positive": int((s > 0).sum()),
        "top10_share_of_gain": (float(np.sort(s)[-10:].sum() / pos) if pos > 0 else None),
        "wo_top10_usd": float(s.sum() - np.sort(s)[-10:].sum()),
        "top": [(B.names[j], int(n[j]), round(float(s[j]), 1)) for j in order[::-1][:12]],
        "bottom": [(B.names[j], int(n[j]), round(float(s[j]), 1)) for j in order[:12]],
    }
    per = []
    for j in range(len(B.names)):
        a, b = (B.sym == j) & (B.half == 0), (B.sym == j) & (B.half == 1)
        if a.sum() >= PERSIST_MIN_N and b.sum() >= PERSIST_MIN_N:
            per.append((float(B.tot[a].mean()), float(B.tot[b].mean())))
    res["names"]["persist_n"] = len(per)
    res["names"]["persist"] = (LAB.spearman([x for x, _ in per], [y for _, y in per]) if len(per) >= 10 else None)
    return res


def _p(x, nd=2):
    return "—" if x is None else f"{x / 100.0:+.{nd}f} %"


def _z(x):
    return "—" if x is None else f"{x:.2f}"


def table(d, name_dim=False):
    L = ["| корзина | сделок | имён | брутто | funding | на сделку | 1-я половина | нуль | 2-я половина | нуль | "
         "t дни | без лучшего имени | худшая |" + (" нуль по именам |" if name_dim else "") + " вердикт |",
         "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|" + ("--:|" if name_dim else "") + "---|"]
    for r in d["rows"]:
        if r["n"] < 5:
            L.append(f"| {r['bucket']} | {r['n']} |" + " — |" * (11 + (1 if name_dim else 0)) + " мало сделок |")
            continue
        L.append(f"| {r['bucket']} | {r['n']} | {r['names']} | {_p(r['gross'])} | {_p(r['fund'])} | "
                 f"**{_p(r['per'])}** | {_p(r['h1'])} ({r['n1']}) | {_z(r['null1'])} | "
                 f"{_p(r['h2'])} ({r['n2']}) | {_z(r['null2'])} | {_z(r['t_day'])} | {_p(r['wo_best'])} | "
                 f"{_p(r['worst'], 0)} |" + (f" {_z(r.get('name_null'))} |" if name_dim else "")
                 + f" {r['verdict']} |")
    L.append(f"| не измерено | {d['unknown']} |" + " — |" * (11 + (1 if name_dim else 0)) + " — |")
    return L


def report(res, meta):
    L = ["# На каких типах активов работают книги `h24` и `h24r`", "",
         f"Считано {meta['computed_at']} UTC за {meta['secs']:.0f} с. Равный билет {TICKET:.0f} $ на сделку, "
         "деньги с funding. Это описание по сделкам, не касса. Половины окна: до 01.11 и с 01.11. "
         f"Нуль — {SEEDS} случайных наборов «имя × сутки» того же размера; у признаков имени ещё "
         f"{NAME_SEEDS} перестановок меток между именами. Пороги и границы корзин объявлены до прогона.",
         "", f"Сектор размечен у {meta['sector_cover']:.0%} сделок шортов; остальное — «не измерено».", ""]
    tail = ["## Итог по порогам, объявленным до прогона", ""]
    for key in ("S", "R", "L"):
        r = res[key]
        b = r["base"]
        L += [f"## {r['label']}", "",
              f"Сделок {b['n']}, имён {b['names']}, на сделку {_p(b['per'])} (брутто {_p(b['gross'])}), "
              f"половины {_p(b['h1'])} ({b['n1']}) и {_p(b['h2'])} ({b['n2']}), t по дням {_z(b['t_day'])}, "
              f"Σ {b['usd']:+,.0f} $, funding покрыт у {b['fund_cover']:.1%}.".replace(",", " "), ""]
        nm = r["names"]
        L += [f"**Имена.** В плюсе {nm['positive']} из {nm['n']}. Десять лучших имён дают "
              f"{'—' if nm['top10_share_of_gain'] is None else format(nm['top10_share_of_gain'], '.0%')} "
              f"всей прибыли прибыльных имён; без них набор даёт {nm['wo_top10_usd']:+,.0f} $. ".replace(",", " ")
              + f"Устойчивость имени между половинами (ранговая связь дохода на сделку, имён {nm['persist_n']}): "
              f"{_z(nm['persist'])}.", "",
              "Лучшие: " + ", ".join(f"{s} {u:+.0f} $ ({n})" for s, n, u in nm["top"]) + ".", "",
              "Худшие: " + ", ".join(f"{s} {u:+.0f} $ ({n})" for s, n, u in nm["bottom"]) + ".", ""]
        for dkey, label, ordered, _b in DIMS:
            d = r["dims"][dkey]
            L += [f"### {label}", ""] + table(d, dkey in NAME_DIMS)
            if d["mono"]:
                mo = d["mono"]
                L += ["", f"Ранговая связь номера корзины с доходом: {_z(mo['h1'])} и {_z(mo['h2'])} — "
                      + ("зависимость ПОДТВЕРЖДЕНА в обеих половинах." if mo["ok"] else "зависимость не подтверждена.")]
            L.append("")
        monos = [r["dims"][k]["label"] for k, _l, o, _b in DIMS if o and r["dims"][k]["mono"]["ok"]]
        tail += [f"**{r['label']}** (на сделку {_p(b['per'])}, имён в плюсе {nm['positive']} из {nm['n']}, "
                 f"устойчивость имени {_z(nm['persist'])}):",
                 "- преимущество: " + ("; ".join(r["found"]) if r["found"] else "нет ни одной корзины"),
                 "- избегать: " + ("; ".join(r["avoid"]) if r["avoid"] else "нет ни одной корзины"),
                 "- зависимость по упорядоченному признаку: " + ("; ".join(monos) if monos else "ни одной"), ""]
    return "\n".join(L + tail) + "\n", "\n".join(tail)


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
    inst = instruments()
    log(f"справочник площадки: {len(inst)} контрактов")
    names = {d for d in os.listdir(HR.SUMMARY_DIR) if os.path.isdir(os.path.join(HR.SUMMARY_DIR, d))}
    M = LAB.Mats(HR.SUMMARY_DIR, names)
    log(f"имён со сводками {len(M.row)}, память {mem_mb():.0f} МБ")
    if mem_mb() > MEM_LIMIT_MB:
        print(f"память {mem_mb():.0f} МБ выше предела {MEM_LIMIT_MB} — стоп")
        return
    X = Cross(M, inst)
    fs = features(shorts, M, X, inst, series_of)
    fl = features(longs, M, X, inst, series_of) if longs else []
    cov = {k: round(sum(1 for f in fs if f.get(k) is not None) / len(fs), 3) for k, _l, _o, _b in DIMS}
    log(f"покрытие признаков у шортов: {cov}")
    rep = [j for j, f in enumerate(fs) if f["repeats"] >= REPEAT_MIN]
    books = [Book("S", "Все шорты `h24`", shorts, fs, fund_of),
             Book("R", f"Шорты с повтором ≥ {REPEAT_MIN} за 24 ч (правило `h24r`)",
                  [shorts[j] for j in rep], [fs[j] for j in rep], fund_of, min_n=MIN_N_R)]
    if longs:
        books.append(Book("L", "Все лонги `h24`", longs, fl, fund_of, long_side=True))
    res = {}
    for B in books:
        r = analyse(B)
        r["label"] = B.label
        res[B.key] = r
        log(f"{B.key}: сделок {r['base']['n']}, на сделку {_p(r['base']['per'])}, "
            f"преимуществ {len(r['found'])}, избегать {len(r['avoid'])}, {time.time() - t0:.0f} с")
    if "L" not in res:
        print("лонгов нет — отчёт без них не пишется")
        return
    meta = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "secs": time.time() - t0,
            "cover": cov, "sector_cover": cov.get("sector", 0.0)}
    res["meta"] = meta
    text, tail = report(res, meta)
    os.makedirs(OUT, exist_ok=True)
    for name, body in (("ASSET-types.json", json.dumps(res, ensure_ascii=False, default=str)),
                       ("ASSET-types.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    # в лог идёт хвост в 400 строк: главное — в конце
    print(tail)
    print(f"полный отчёт: research/s8_loop/out/ASSET-types.md; готово за {meta['secs']:.0f} с, "
          f"пик памяти {mem_mb():.0f} МБ")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"),
                    "S8: на каких типах активов работают h24 и h24r (ASSET-types)"], cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
