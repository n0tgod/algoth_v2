#!/usr/bin/env python3
"""Разбор «есть ли эдж» по книгам S8 (28.12, владелец) — только чтение.

Сделки каждой книги реестра — тем же ядром, что страница и лига
(`side_split.load_trades` → `trades.build` + касса). Деньги книги — нетто
круга 11 б.п. на ногу, исход — ОСТАТОК к волне рынка (цель книги), то есть
рыночно-нейтральный по построению; funding и проскальзывание сверх круга
не считаны. По книге × руке × стороне:

  n, Σ $, средний нетто б.п., t по ДНЯМ (сделки перекрываются — t по
  сделкам завышен), по месяцам, половины, без трёх лучших дней, без
  лучшего имени, «сырое» (остаток + s·волна прокси за срок сделки).

Плюс дневная волна рынка (средний ход прокси-имён за сутки UTC по часовым
сводкам) — для сверки бумажных DCA-книг с рынком. Пишет
`out/EDGE-review.json` и печатает сводку; ничего не меняет.
"""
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
import books as BK                                            # noqa: E402
import side_split as SS                                       # noqa: E402
import trades as TR                                           # noqa: E402

OUT = os.path.join(HERE, "out")
DAY = 86400.0
SEL_BOOKS = ("h24", "z", "h4", "sit", "sit_lo", "h24a")


def day_of(ts):
    return time.strftime("%Y-%m-%d", time.gmtime(float(ts)))


def exit_ts(t):
    return t.get("exit_ts") or t.get("closed_at") or t.get("closes_at") or t.get("opened_at")


def stats(tr, wave_of=None):
    tr = [t for t in tr if t.get("pnl") is not None and t.get("net_bp") is not None]
    if not tr:
        return None
    pn = np.array([float(t["pnl"]) for t in tr])
    nb = np.array([float(t["net_bp"]) for t in tr])
    days, months, names = {}, {}, {}
    for t, p in zip(tr, pn):
        d = day_of(exit_ts(t))
        days[d] = days.get(d, 0.0) + p
        months[d[:7]] = months.get(d[:7], 0.0) + p
        names[t["sym"]] = names.get(t["sym"], 0.0) + p
    dv = np.array([days[d] for d in sorted(days)])
    t_day = (float(dv.mean() / (dv.std(ddof=1) / math.sqrt(len(dv)))) if len(dv) > 5 and dv.std(ddof=1) > 0 else None)
    order = sorted(days)
    half = len(order) // 2
    top3 = sum(sorted(days.values(), reverse=True)[:3])
    top_name = max(names.items(), key=lambda kv: kv[1])
    sz = float(sum(float(t.get("size") or 0.0) for t in tr))
    out = {"n": len(tr), "usd": round(float(pn.sum()), 2), "size_sum": round(sz, 0),
           "net_bp_money": round(float(pn.sum()) / sz * 1e4, 1) if sz else None,
           "net_bp_mean": round(float(nb.mean()), 1),
           "net_bp_median": round(float(np.median(nb)), 1), "win": round(float(np.mean(nb > 0)), 3),
           "days": len(dv), "t_day": None if t_day is None else round(t_day, 2),
           "green_days": round(float(np.mean(dv > 0)), 3),
           "half_a": round(float(sum(days[d] for d in order[:half])), 2),
           "half_b": round(float(sum(days[d] for d in order[half:])), 2),
           "wo_top3d": round(float(pn.sum() - top3), 2),
           "wo_top_name": round(float(pn.sum() - top_name[1]), 2), "top_name": top_name[0],
           "months": {m: round(v, 2) for m, v in sorted(months.items())},
           "first": order[0], "last": order[-1],
           "daily": {d: round(days[d], 2) for d in order}}
    basis = {}
    for t in tr:
        k = t.get("cost_basis") or "?"
        basis[k] = basis.get(k, 0) + 1
    out["cost_basis"] = basis
    if wave_of is not None:
        # Рынок за срок сделки и своя часть результата (28.12). У сделок с
        # основой «книга» нетто — СЫРОЙ ход по ценам исполнения, не остаток:
        # регрессия нетто на волну даёт наклон (рыночную долю) и свободный
        # член — результат при нулевом ходе рынка. Хедж: нетто − b·волна.
        xs, ys, sz, dd = [], [], [], []
        for t in tr:
            w = wave_of(float(t["opened_at"]), float(exit_ts(t)))
            if w is None or not t.get("size"):
                continue
            xs.append(w * 1e4)
            ys.append(float(t["net_bp"]))
            sz.append(float(t["size"]))
            dd.append(day_of(exit_ts(t)))
        if len(xs) > 30:
            x, y, z = np.array(xs), np.array(ys), np.array(sz)
            b, a = np.polyfit(x, y, 1)
            out["wave"] = {"n": len(xs), "slope": round(float(b), 3), "alpha_bp": round(float(a), 1),
                           "wave_mean_bp": round(float(x.mean()), 1), "corr": round(float(np.corrcoef(x, y)[0, 1]), 3)}
            for name, beta in (("fit", float(b)), ("unit", -1.0 if side_of(tr) == "short" else (1.0 if side_of(tr) == "long" else 0.0))):
                h = z * (y - beta * x) / 1e4
                hd = {}
                for d_, v in zip(dd, h):
                    hd[d_] = hd.get(d_, 0.0) + float(v)
                hv = np.array([hd[k] for k in sorted(hd)])
                hm = {}
                for k, v in hd.items():
                    hm[k[:7]] = hm.get(k[:7], 0.0) + v
                out["wave"][name] = {"beta": round(beta, 3), "usd": round(float(h.sum()), 2),
                                     "t_day": (round(float(hv.mean() / (hv.std(ddof=1) / math.sqrt(len(hv)))), 2)
                                               if len(hv) > 5 and hv.std(ddof=1) > 0 else None),
                                     "months": {k: round(v, 2) for k, v in sorted(hm.items())},
                                     "daily": {k: round(hd[k], 2) for k in sorted(hd)}}
    return out


class Universe:
    """Закрытия часа по ВСЕМ именам со сводками — контроль отбора (28.12).

    Ход имени и средний ход всех имён считаются ОДНОЙ мерой (закрытие часа
    входа → закрытие часа выхода), поэтому разность — чистый отбор: дрейф
    рынка альтов и издержки в ней сокращаются."""

    BASE = 1785542400            # 2026-08-01 00:00 UTC — раньше записи стакана нет

    def __init__(self, root, log=print):
        # Матрица имён × часов (float32, NaN — нет сводки): ~10 МБ вместо
        # сотен МБ словарей; рядом живут цикл S8 и сборщик.
        import calendar
        self.n_h = int((time.time() - self.BASE) // 3600) + 2
        names = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)))
        self.row = {}
        self.m = np.full((len(names), self.n_h), np.nan, dtype=np.float32)
        t0 = time.time()
        for i, sym in enumerate(names):
            sd = os.path.join(root, sym)
            got = False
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
                            v, h = r.get("mid_close"), r.get("hour")
                            if not (h and v):
                                continue
                            try:
                                k = (calendar.timegm(time.strptime(h, "%Y-%m-%d-%H")) - self.BASE) // 3600
                            except ValueError:
                                continue
                            if 0 <= k < self.n_h:
                                self.m[i, k] = float(v)
                                got = True
                except OSError:
                    continue
            if got:
                self.row[sym] = i
            if i % 100 == 0:
                log(f"сводки: {i}/{len(names)} имён, {time.time() - t0:.0f} с")
        self.px = self.row
        self._mean = {}

    def hour(self, ts):
        return int((float(ts) - self.BASE) // 3600)

    def move(self, sym, h0, h1):
        i = self.row.get(sym)
        if i is None or not (0 <= h0 < self.n_h and 0 <= h1 < self.n_h):
            return None
        a, b = self.m[i, h0], self.m[i, h1]
        return float(b / a - 1.0) if (a == a and b == b and a > 0) else None

    def all_moves(self, h0, h1):
        key = (h0, h1)
        if key not in self._mean:
            if not (0 <= h0 < self.n_h and 0 <= h1 < self.n_h):
                self._mean[key] = None
            else:
                a, b = self.m[:, h0], self.m[:, h1]
                ok = (a == a) & (b == b) & (a > 0)
                self._mean[key] = (b[ok] / a[ok] - 1.0).astype(float) if int(ok.sum()) >= 50 else None
            if len(self._mean) > 20000:
                self._mean.clear()
        return self._mean[key]


def selection(tr, uni, seeds=200):
    """Отбор стороны: Σ (свой ход − средний ход всех имён) со знаком стороны,
    б.п. на сделку, t по дням; жребий — случайное имя того же часа."""
    rows = []
    for t in tr:
        if t.get("net_bp") is None:
            continue
        h0, h1 = uni.hour(float(t["opened_at"])), uni.hour(float(exit_ts(t)))
        if h0 == h1:
            continue
        own = uni.move(t["sym"], h0, h1)
        allm = uni.all_moves(h0, h1)
        if own is None or allm is None:
            continue
        s = -1.0 if t.get("side") == "short" else 1.0
        rows.append((day_of(exit_ts(t)), s * own * 1e4, s * float(allm.mean()) * 1e4,
                     s * float(np.median(allm)) * 1e4, allm, s, float(t["net_bp"])))
    if len(rows) < 50:
        return None
    own = np.array([r[1] for r in rows])
    uni_m = np.array([r[2] for r in rows])
    ex = own - uni_m
    dd, dn = {}, {}
    for r, e in zip(rows, ex):
        dd[r[0]] = dd.get(r[0], 0.0) + float(e)
        dn[r[0]] = dn.get(r[0], 0) + 1
    order = sorted(dd)
    dv = np.array([dd[d] / dn[d] for d in order])            # средний отбор дня, б.п.
    t_day = float(dv.mean() / (dv.std(ddof=1) / math.sqrt(len(dv)))) if len(dv) > 5 and dv.std(ddof=1) > 0 else None
    months = {}
    for d in order:
        a = months.setdefault(d[:7], [0.0, 0])
        a[0] += dd[d]
        a[1] += dn[d]
    half = len(order) // 2
    rng = np.random.default_rng(7)
    null = np.zeros(seeds)
    for r in rows:
        null += r[5] * rng.choice(r[4], size=seeds) * 1e4
    null /= len(rows)
    return {"n": len(rows), "own_bp": round(float(own.mean()), 1), "own_median_bp": round(float(np.median(own)), 1),
            "universe_bp": round(float(uni_m.mean()), 1), "universe_median_bp": round(float(np.mean([r[3] for r in rows])), 1),
            "excess_bp": round(float(ex.mean()), 1), "excess_median_bp": round(float(np.median(ex)), 1),
            "excess_win": round(float(np.mean(ex > 0)), 3), "t_day": None if t_day is None else round(t_day, 2),
            "days": len(dv), "days_pos": round(float(np.mean(dv > 0)), 3),
            "net_bp_same_rows": round(float(np.mean([r[6] for r in rows])), 1),
            "half_a_bp": round(float(sum(dd[d] for d in order[:half]) / max(1, sum(dn[d] for d in order[:half]))), 1),
            "half_b_bp": round(float(sum(dd[d] for d in order[half:]) / max(1, sum(dn[d] for d in order[half:]))), 1),
            "months_bp": {m: round(v[0] / v[1], 1) for m, v in sorted(months.items())},
            "null_seeds": seeds, "null_mean_bp": round(float(null.mean()), 1),
            "null_p95_bp": round(float(np.percentile(null, 95)), 1), "null_max_bp": round(float(null.max()), 1),
            "null_not_worse": round(float(np.mean(null >= own.mean())), 4)}


def no_outcome(tr, uni):
    """«Без исхода» по стороне: сколько, у скольких ход виден по часовым
    закрытиям, и какой он — пропуск обязан быть измерен, а не выброшен."""
    out = {}
    for side in ("short", "long"):
        s = -1.0 if side == "short" else 1.0
        sub = [t for t in tr if t.get("state") == "без исхода" and t.get("side") == side]
        mv = []
        for t in sub:
            end = t.get("closes_at") or (float(t["opened_at"]) + 86400.0)
            m = uni.move(t["sym"], uni.hour(float(t["opened_at"])), uni.hour(float(end)))
            if m is not None:
                mv.append(s * m * 1e4)
        mv = np.array(mv)
        days = {}
        for t in sub:
            d = day_of(t["opened_at"])
            days[d] = days.get(d, 0) + 1
        out[side] = {"n": len(sub), "seen": len(mv),
                     "own_bp": round(float(mv.mean()), 1) if len(mv) else None,
                     "own_median_bp": round(float(np.median(mv)), 1) if len(mv) else None,
                     "worst_bp": round(float(mv.min()), 1) if len(mv) else None,
                     "days": len(days), "top_days": sorted(days.items(), key=lambda kv: -kv[1])[:5]}
    return out


def capacity(tr, sizes=(25.0, 250.0, 1000.0, 3000.0, 10000.0)):
    """Нетто той же сделки при другом размере — по ЗАПИСАННЫМ лесенкам
    входа и выхода (`trades.exec_cost`); «не влезло» считается отдельно."""
    table = TR.fee_table()
    out = {}
    base = [t for t in tr if t.get("cost_basis") == "книга" and t.get("cum_in") and t.get("cum_out")]
    for sz in sizes:
        nets, full = [], 0
        for t in base:
            ec = TR.exec_cost(t, sz, table)
            if not ec:
                continue
            nets.append(ec["net_bp"])
            full += 1 if ec["filled"] else 0
        if nets:
            v = np.array(nets)
            out[str(int(sz))] = {"n": len(v), "net_bp_mean": round(float(v.mean()), 1),
                                 "net_bp_median": round(float(np.median(v)), 1),
                                 "filled_share": round(full / len(v), 3)}
    return out


def tails(tr):
    v = np.array([float(t["net_bp"]) for t in tr if t.get("net_bp") is not None])
    if len(v) < 50:
        return None
    worst = sorted(((float(t["net_bp"]), t["sym"], day_of(exit_ts(t))) for t in tr if t.get("net_bp") is not None))[:8]
    return {"p01": round(float(np.percentile(v, 1)), 0), "p05": round(float(np.percentile(v, 5)), 0),
            "p50": round(float(np.percentile(v, 50)), 0), "p95": round(float(np.percentile(v, 95)), 0),
            "min": round(float(v.min()), 0), "worse_-3000": int((v < -3000).sum()),
            "worst": [(round(a), b, c) for a, b, c in worst]}


def side_of(tr):
    s = {t.get("side") for t in tr}
    return next(iter(s)) if len(s) == 1 else "both"


def main():
    t0 = time.time()
    import wave as WV                                          # noqa: E402
    mkt = WV.Market(hours=WV.Hours())
    wave_of = lambda a, b: mkt.wave(a, b)                      # noqa: E731
    try:
        with open("/proc/meminfo") as f:
            avail = next(int(x.split()[1]) // 1024 for x in f if x.startswith("MemAvailable"))
    except (OSError, StopIteration):
        avail = None
    if avail is not None and avail < 3000:
        print(f"свободной памяти {avail} МБ < 3000 — прогон не начат, чтобы не мешать циклу")
        return
    uni = Universe(WV.SUMMARY_DIR)
    print(f"имён со сводками {len(uni.px)}", flush=True)
    books, why = BK.load()
    if why:
        print(f"реестр: {why}")
    res = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "round_cost_bp": TR.ROUND_COST_BP, "books": {}}
    shown = False
    for b in books:
        if b.get("removed"):
            continue
        mdir = os.path.join(OUT, b["dir"])
        if not os.path.isdir(mdir):
            continue
        tr, mman = SS.load_trades(mdir, log=lambda *a: None)
        if not tr:
            continue
        closed = [t for t in tr if t.get("state") == "закрыта"]
        states = {}
        for t in tr:
            k = f"{t.get('state')}|{t.get('side')}"
            states[k] = states.get(k, 0) + 1
        nopnl = sum(1 for t in closed if t.get("pnl") is None or t.get("net_bp") is None)
        zero = sum(1 for t in closed if not t.get("size"))
        if not shown and closed:
            print("поля сделки:", sorted(closed[0].keys()))
            shown = True
        bk = {"label": b.get("label") or b["key"], "family": b.get("family"), "echo": bool(b.get("echo")),
              "traded": bool(b.get("traded", True)), "horizon_h": (mman or {}).get("horizon_h"),
              "start": TR.start_of(mman or {}), "cells": {}, "states": states,
              "closed_no_pnl": nopnl, "closed_zero_size": zero, "selection": {}}
        if b["key"] in SEL_BOOKS:
            for arm in ("gbm", "nn", "all"):
                for side in ("short", "long"):
                    sub = [t for t in closed if (arm == "all" or t.get("arm") == arm) and t.get("side") == side]
                    sel = selection(sub, uni)
                    if sel:
                        bk["selection"][f"{arm}:{side}"] = sel
        for arm in ("gbm", "nn", "all"):
            for side in ("short", "long", "both"):
                sub = [t for t in closed if (arm == "all" or t.get("arm") == arm) and (side == "both" or t.get("side") == side)]
                st = stats(sub, wave_of if b["key"] in ("h24", "h4", "z", "sit", "sit_lo") else None)
                if st:
                    bk["cells"][f"{arm}:{side}"] = st
        if b["key"] in ("h24", "z", "h24a"):
            bk["no_outcome"] = no_outcome(tr, uni)
            sh = [t for t in closed if t.get("side") == "short"]
            bk["capacity_short"] = capacity(sh)
            bk["tails_short"] = tails(sh)
            print(f"      без исхода: {bk['no_outcome']}")
            print(f"      ёмкость шортов (нетто б.п. при размере): {bk['capacity_short']}")
            print(f"      хвост шортов: {bk['tails_short']}")
        res["books"][b["key"]] = bk
        c = bk["cells"]
        line = f"{b['key']:10s}"
        for cell in ("all:both", "all:short", "all:long"):
            x = c.get(cell)
            line += (f" | {cell.split(':')[1]:5s} n {x['n']:6d} Σ {x['usd']:9.0f} $ t_дн {x['t_day']} пол {x['half_a']:.0f}/{x['half_b']:.0f} без3дн {x['wo_top3d']:.0f}"
                     if x else f" | {cell.split(':')[1]:5s} —")
        print(line)
        print(f"      состояния {states}; закрытых без денег {nopnl}, с нулевым размером {zero}")
        for cell, x in bk["selection"].items():
            print(f"      отбор {cell}: n {x['n']}, свой ход {x['own_bp']:+.1f} (мед {x['own_median_bp']:+.1f}), все имена {x['universe_bp']:+.1f}, "
                  f"отбор {x['excess_bp']:+.1f} б.п. (мед {x['excess_median_bp']:+.1f}, доля > 0 {x['excess_win']}), t_дн {x['t_day']}, "
                  f"половины {x['half_a_bp']:+.1f}/{x['half_b_bp']:+.1f}, месяцы {x['months_bp']}, жребий ср {x['null_mean_bp']:+.1f} макс {x['null_max_bp']:+.1f} не хуже {x['null_not_worse']}; нетто тех же {x['net_bp_same_rows']:+.1f}")
        for cell in ("all:short", "all:long"):
            w = (c.get(cell) or {}).get("wave")
            if w:
                print(f"      {cell}: основа {c[cell]['cost_basis']}; нетто ~ {w['alpha_bp']:+.1f} б.п. {w['slope']:+.3f}·волна (корр {w['corr']}, ср. волна {w['wave_mean_bp']:+.1f} б.п.); "
                      f"хедж по наклону Σ {w['fit']['usd']:.0f} $ t_дн {w['fit']['t_day']}; хедж β=1 Σ {w['unit']['usd']:.0f} $ t_дн {w['unit']['t_day']}")
    # дневная волна рынка — по часовым сводкам, сутки UTC
    wv = {}
    end = int(time.time() // DAY) * DAY
    d = end - 150 * DAY
    while d < end:
        w = mkt.wave(d, d + DAY - 1)
        if w is not None:
            wv[day_of(d)] = round(float(w), 6)
        d += DAY
    res["market_daily"] = wv
    res["secs"] = round(time.time() - t0, 1)
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "EDGE-review.json")
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False)
    os.replace(p + ".tmp", p)
    print(f"дней волны рынка {len(wv)}; записано {p}; {res['secs']} с")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: разбор «есть ли эдж» по книгам (EDGE-review)"], cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
