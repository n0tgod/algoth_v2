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
    out = {"n": len(tr), "usd": round(float(pn.sum()), 2), "net_bp_mean": round(float(nb.mean()), 1),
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


def side_of(tr):
    s = {t.get("side") for t in tr}
    return next(iter(s)) if len(s) == 1 else "both"


def main():
    t0 = time.time()
    import wave as WV                                          # noqa: E402
    mkt = WV.Market(hours=WV.Hours())
    wave_of = lambda a, b: mkt.wave(a, b)                      # noqa: E731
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
        if not shown and closed:
            print("поля сделки:", sorted(closed[0].keys()))
            shown = True
        bk = {"label": b.get("label") or b["key"], "family": b.get("family"), "echo": bool(b.get("echo")),
              "traded": bool(b.get("traded", True)), "horizon_h": (mman or {}).get("horizon_h"),
              "start": TR.start_of(mman or {}), "cells": {}}
        for arm in ("gbm", "nn", "all"):
            for side in ("short", "long", "both"):
                sub = [t for t in closed if (arm == "all" or t.get("arm") == arm) and (side == "both" or t.get("side") == side)]
                st = stats(sub, wave_of if b["key"] in ("h24", "h4", "z", "sit", "sit_lo") else None)
                if st:
                    bk["cells"][f"{arm}:{side}"] = st
        res["books"][b["key"]] = bk
        c = bk["cells"]
        line = f"{b['key']:10s}"
        for cell in ("all:both", "all:short", "all:long"):
            x = c.get(cell)
            line += (f" | {cell.split(':')[1]:5s} n {x['n']:6d} Σ {x['usd']:9.0f} $ t_дн {x['t_day']} пол {x['half_a']:.0f}/{x['half_b']:.0f} без3дн {x['wo_top3d']:.0f}"
                     if x else f" | {cell.split(':')[1]:5s} —")
        print(line)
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
