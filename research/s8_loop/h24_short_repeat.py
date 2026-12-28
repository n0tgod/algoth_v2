#!/usr/bin/env python3
"""Убивающая проверка признака «повтор входа ≥ 12 за 24 ч» у шортов `h24` — только чтение.

Признак найден перебором (`h24_short_lab.py`) ПОСЛЕ просмотра, поэтому эта
мера может его только убить: новых данных нет. Критерии К1–К5 объявлены в
журнале 28.12 до прогона и повторены константами.

Запуск на VPS: run research/s8_loop/h24_short_repeat.py
"""
import bisect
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
import h24_short_real as HR                                   # noqa: E402
import h24_short_lab as LAB                                   # noqa: E402

OUT = os.path.join(HERE, "out")
HOUR, TICKET, SPLIT = HR.HOUR, HR.TICKET, LAB.SPLIT

# --- объявлено до прогона ---------------------------------------------------
REP_MIN = 12
OWN_MIN = 6
WINDOW_H = 24
EPISODE_GAP_H = 24
MIN_NAMES = 20            # К1
T_EPISODE_MIN = 2.0       # К3
THRESHOLDS = (6, 12, 18, 24, 36)


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def count_before(times, T):
    """Сколько входов в [T − 24 ч, T): строго РАНЬШЕ момента."""
    return bisect.bisect_left(times, T) - bisect.bisect_left(times, T - WINDOW_H * HOUR)


def enrich(closed, all_shorts):
    """Каждой закрытой сделке: rep (по закрытым), rep_all (по всем шортам листа), rep_own (своя рука), эпизод."""
    def index(rows, key):
        d = {}
        for t in rows:
            d.setdefault(key(t), []).append(float(t["opened_at"]))
        for v in d.values():
            v.sort()
        return d
    by_c = index(closed, lambda t: t["sym"])
    by_a = index(all_shorts, lambda t: t["sym"])
    by_o = index(closed, lambda t: (t["sym"], t.get("arm")))
    starts = {}
    for sym, ts in by_a.items():
        s = [ts[0]]
        for a, b in zip(ts, ts[1:]):
            if b - a > EPISODE_GAP_H * HOUR:
                s.append(b)
        starts[sym] = s
    out = []
    for t in closed:
        sym, T = t["sym"], float(t["opened_at"])
        ep = bisect.bisect_right(starts[sym], T) - 1 if sym in starts else 0
        out.append({"rep": count_before(by_c[sym], T), "rep_all": count_before(by_a.get(sym, []), T),
                    "rep_own": count_before(by_o[(sym, t.get("arm"))], T), "episode": (sym, ep)})
    return out


def tstat(v):
    v = np.asarray(v, dtype=float)
    if len(v) < 3 or v.std(ddof=1) == 0:
        return None
    return round(float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v)))), 2)


def stats(rows):
    """rows: [(sym, episode, T, a, exit, tot_bp)] → сводка в долларах на билет."""
    n = len(rows)
    if n < 5:
        return {"n": n}
    usd = np.array([r[5] for r in rows]) / 1e4 * TICKET
    by_day, by_week, by_name, by_ep, by_month = {}, {}, {}, {}, {}
    for r, u in zip(rows, usd):
        d = HR.day_of(r[4])
        by_day[d] = by_day.get(d, 0.0) + u
        w = int(r[4] // (7 * 86400))
        by_week[w] = by_week.get(w, 0.0) + u
        by_name[r[0]] = by_name.get(r[0], 0.0) + u
        by_ep[r[1]] = by_ep.get(r[1], 0.0) + u
        by_month[d[:7]] = by_month.get(d[:7], 0.0) + u
    dv = np.array([by_day[d] for d in sorted(by_day)])
    cum = np.cumsum(dv)
    dd = float((cum - np.maximum.accumulate(np.maximum(cum, 0.0))).min())
    names = sorted(by_name.values(), reverse=True)
    ev = sorted([(r[3], 1) for r in rows] + [(r[4], -1) for r in rows])
    cur = peak = 0
    for _, s in ev:
        cur += s
        peak = max(peak, cur)
    tot = float(usd.sum())
    return {"n": n, "usd": round(tot, 1), "per_trade_pct": round(float(usd.mean()) / TICKET * 100, 3),
            "win": round(float(np.mean(usd > 0)), 3), "t_day": tstat(dv), "t_week": tstat(list(by_week.values())),
            "t_episode": tstat(list(by_ep.values())), "names": len(by_name), "episodes": len(by_ep),
            "top_name_usd": round(names[0], 1), "wo_top1_name": round(tot - names[0], 1),
            "wo_top3_names": round(tot - sum(names[:3]), 1),
            "wo_top3_days": round(float(dv.sum() - np.sort(dv)[-3:].sum()), 1) if len(dv) > 3 else None,
            "worst_day": round(float(dv.min()), 1), "max_dd": round(dd, 1),
            "worst_trade_pct": round(float(usd.min()) / TICKET * 100, 1), "peak_open": peak,
            "ret_on_peak_pct": round(tot / (peak * TICKET) * 100, 1) if peak else None,
            "months": {m: round(v, 1) for m, v in sorted(by_month.items())}}


def split(rows, period):
    if period == "search":
        return [r for r in rows if r[2] < SPLIT]
    if period == "check":
        return [r for r in rows if r[2] >= SPLIT]
    return rows


def run(closed, all_shorts, fund_of):
    feats = enrich(closed, all_shorts)
    rows = []
    for t, f in zip(closed, feats):
        a, e = HR.t_in_of(t), HR.t_out_of(t)
        fb = fund_of(t["sym"], a, e)
        rows.append((t["sym"], f["episode"], float(t["opened_at"]), a, e, float(t["net_bp"]) + (fb or 0.0),
                     f, t.get("arm")))
    P = ("search", "check", "all")
    res = {"base": {p: stats(split(rows, p)) for p in P}, "thresholds": {}}
    for k in THRESHOLDS:
        sub = [r for r in rows if r[6]["rep"] >= k]
        res["thresholds"][str(k)] = {p: stats(split(sub, p)) for p in P}
    main = [r for r in rows if r[6]["rep"] >= REP_MIN]
    rest = [r for r in rows if r[6]["rep"] < REP_MIN]
    res["main"] = {p: stats(split(main, p)) for p in P}
    res["rest"] = {p: stats(split(rest, p)) for p in P}
    res["all_states"] = {p: stats(split([r for r in rows if r[6]["rep_all"] >= REP_MIN], p)) for p in P}
    res["own_arm"] = {p: stats(split([r for r in rows if r[6]["rep_own"] >= OWN_MIN], p)) for p in P}
    res["arms"] = {arm: {p: stats(split([r for r in main if r[7] == arm], p)) for p in P}
                   for arm in sorted({r[7] for r in main if r[7]})}
    m, b = res["main"], res["base"]

    def above(block, p):
        return (block[p].get("per_trade_pct") is not None
                and block[p]["per_trade_pct"] > b[p]["per_trade_pct"])
    kill = {
        "K1_names": any(m[p].get("names", 0) < MIN_NAMES for p in ("search", "check")),
        "K2_wo_top3_names": any((m[p].get("wo_top3_names") or 0) <= 0 for p in ("search", "check")),
        "K3_t_episode": (m["all"].get("t_episode") is None or m["all"]["t_episode"] < T_EPISODE_MIN),
        "K4_all_states": any(not above(res["all_states"], p) for p in ("search", "check")),
        "K5_own_arm": any(not above(res["own_arm"], p) for p in ("search", "check")),
    }
    res["kill"] = kill
    res["alive"] = not any(kill.values())
    return res


def _u(x):
    return "—" if x is None else f"{x:+,.0f} $".replace(",", " ")


def _line(label, s):
    if s.get("n", 0) < 5:
        return f"| {label} | {s.get('n', 0)} | — | — | — | — | — | — | — | — | — | — |"
    return (f"| {label} | {s['n']} | {s['per_trade_pct']:+.2f} % | {_u(s['usd'])} | {s['t_day']} | {s['t_episode']} | "
            f"{s['names']} / {s['episodes']} | {_u(s['wo_top3_names'])} | {_u(s['worst_day'])} | {_u(s['max_dd'])} | "
            f"{s['worst_trade_pct']:+.0f} % | {s['peak_open']} |")


HEAD = ["| выборка | сделок | на сделку | Σ $ | t дни | t эпизоды | имён / эпизодов | без 3 лучших имён | худший день | просадка | худшая сделка | пик открытых |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
KILL_SAID = {"K1_names": f"К1: имён в половине < {MIN_NAMES}", "K2_wo_top3_names": "К2: без трёх лучших имён Σ ≤ 0 в половине",
             "K3_t_episode": f"К3: t по эпизодам < {T_EPISODE_MIN:g}", "K4_all_states": "К4: счёт по всем шортам листа — не выше базы",
             "K5_own_arm": "К5: счёт своей руки — не выше базы"}


def report(res, meta):
    L = [f"# Шорты `h24`: убивающая проверка признака «повтор входа ≥ {REP_MIN} за 24 ч»", "",
         f"Прогон {meta['computed_at']} UTC · закрытых шортов {meta['n']}, всех шортов листа {meta['n_all']} · билет {TICKET:.0f} $ · funding учтён.", "",
         f"**Итог: признак {'ВЫЖИЛ (остаётся гипотезой до записи вперёд)' if res['alive'] else 'УБИТ'}.** "
         + "; ".join(f"{KILL_SAID[k]} — {'ДА, убит' if v else 'нет'}" for k, v in res["kill"].items()) + ".", ""]
    for p, pl in (("search", "поиск (08.08–31.10)"), ("check", "проверка (01.11–28.12)"), ("all", "всё окно")):
        L += [f"## {pl}", ""] + HEAD
        L += [_line("все шорты", res["base"][p]), _line(f"**повтор ≥ {REP_MIN}**", res["main"][p]),
              _line(f"повтор < {REP_MIN}", res["rest"][p]),
              _line(f"счёт по всем шортам листа ≥ {REP_MIN}", res["all_states"][p]),
              _line(f"счёт своей руки ≥ {OWN_MIN}", res["own_arm"][p])]
        L += [_line(f"порог ≥ {k}", v[p]) for k, v in res["thresholds"].items()]
        L += [_line(f"рука {arm}, повтор ≥ {REP_MIN}", v[p]) for arm, v in res["arms"].items()] + [""]
    m = res["main"]["all"]
    if m.get("months"):
        L += ["## Месяцы, повтор ≥ 12", "", "| месяц | Σ $ |", "|---|--:|"] + [f"| {k} | {_u(v)} |" for k, v in m["months"].items()]
        L += ["", f"Капитал: пик открытых {m['peak_open']} позиций = {m['peak_open'] * TICKET:,.0f} $; доход на пиковый капитал {m['ret_on_peak_pct']} %; "
              f"t по неделям {m['t_week']}; без трёх лучших дней {_u(m['wo_top3_days'])}; лучшее имя дало {_u(m['top_name_usd'])}.".replace(",", " "), ""]
    L += ["## Чего проверка НЕ говорит", "",
          "- Признак найден после просмотра 41 фильтра: эта мера может его убить, но не доказать. Доказывает только запись вперёд.",
          "- Счёт повторов по закрытым сделкам знает, что прошлая сделка дошла до исхода; строка «по всем шортам листа» этого знания лишена.", ""]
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
    import side_split as SS                                   # noqa: E402
    tr, _m = SS.load_trades(os.path.join(OUT, HR.BOOK_DIR), log=lambda *a: None)
    all_shorts = [t for t in (tr or []) if t.get("side") == "short" and t.get("opened_at")]
    closed = [t for t in all_shorts if t.get("state") == "закрыта" and t.get("net_bp") is not None and HR.entry_px(t)]
    log(f"шортов листа {len(all_shorts)}, закрытых {len(closed)}")
    if not closed:
        print("сделок нет — отчёт не пишется")
        return
    import costs as C                                         # noqa: E402
    ctx = C.context(log=log)
    if ctx.get("error") or not ctx.get("funding"):
        print(f"funding не загружен: {ctx.get('error')} — прогон остановлен")
        return
    funding, to_asset = ctx["funding"], ctx["to_asset"]
    res = run(closed, all_shorts, lambda s, a, b: HR.funding_bp(funding.get(to_asset.get(s, s)), a, b))
    meta = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "n": len(closed), "n_all": len(all_shorts)}
    res["meta"] = meta
    text = report(res, meta)
    for name, body in (("H24-short-repeat.json", json.dumps(res, ensure_ascii=False, default=str)), ("H24-short-repeat.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: убивающая проверка повтора входа у шортов h24 (H24-short-repeat)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
