#!/usr/bin/env python3
"""Шорты `h24` с funding и защитой от сквиза (решение владельца 28.12).

Только чтение. Мера, сетка и критерии объявлены в журнале ДО прогона
(`docs/journal/2026-12.md`, 28.12) и здесь повторены константами — менять
их после результата нельзя.

Предмет — закрытые шорты книги S8 `h24`. Без стопа исход — нетто ядра
(`trades.py`). Funding — ставки Bybit из хранилища бумажных Ladder
(`costs.context`): шорт получает Σ ставок начислений в [вход, выход); ряд
не покрывает жизнь сделки — не измерено. Стоп — уровень = цена входа ×
(1 + X); путь — часовые сводки записи: час входа судит закрытием, дальше
максимумом часа. Цена стопа — две границы: худшая (максимум часа) и мягкая
(уровень + 1 %); вердикт по худшей. Деньги — равный билет без реинвеста.

Запуск на VPS: run research/s8_loop/h24_short_real.py
"""
import calendar
import datetime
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

OUT = os.path.join(HERE, "out")
SUMMARY_DIR = os.path.join(OUT, "summary")
BOOK_DIR = "model_h24"
BASE = 1785542400                 # 2026-08-01 00:00 UTC
HOUR = 3600.0

# --- объявлено до прогона ---------------------------------------------------
STOPS = (0.15, 0.30, 0.50)
MAIN_STOP = 0.30
SOFT_ADD = 0.01                   # мягкая граница: уровень + 1 %
STRESS_EXIT_BP = 30.0             # выход в стрессе сверх комиссии
TICKET = 100.0                    # равный билет, $
PAUSE_H = 24                      # пауза имени после стопа (вариант C)
MIN_FUND_COVER = 0.80
T_MIN = 2.0
MONTHS_POS_MIN = 4
FLAT_ROUND_BP = 11.0              # круг старых сделок без лесенки
IDENTITY_STOP = 100.0             # стоп 10 000 % обязан дать числа A


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def day_of(ts):
    return time.strftime("%Y-%m-%d", time.gmtime(float(ts)))


def hour_ix(ts):
    return int((float(ts) - BASE) // HOUR)


class Paths:
    """Закрытие и максимум часа по именам: матрицы имён × часов (float32)."""

    def __init__(self, root=SUMMARY_DIR, names=None, now=None, say=log):
        self.n_h = int(((now or time.time()) - BASE) // HOUR) + 2
        allnames = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)))
        if names is not None:
            allnames = [n for n in allnames if n in names]
        self.row = {}
        self.close = np.full((len(allnames), self.n_h), np.nan, dtype=np.float32)
        self.high = np.full((len(allnames), self.n_h), np.nan, dtype=np.float32)
        t0 = time.time()
        for i, sym in enumerate(allnames):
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
                            h, c = r.get("hour"), r.get("mid_close")
                            if not (h and c):
                                continue
                            try:
                                k = (calendar.timegm(time.strptime(h, "%Y-%m-%d-%H")) - BASE) // 3600
                            except ValueError:
                                continue
                            if 0 <= k < self.n_h:
                                self.close[i, k] = float(c)
                                self.high[i, k] = float(r.get("mid_high") or c)
                                got = True
                except OSError:
                    continue
            if got:
                self.row[sym] = i
            if i % 100 == 0:
                say(f"сводки: {i}/{len(allnames)} имён, {time.time() - t0:.0f} с")


def entry_px(t):
    for k in ("fill_in", "px_live", "entry_px"):
        v = t.get(k)
        if v:
            return float(v)
    return None


def t_in_of(t):
    return float(t.get("decided_at") or t["opened_at"])


def t_out_of(t):
    return float(t.get("exit_ts") or t.get("closes_at") or (float(t["opened_at"]) + 24 * HOUR))


def stop_walk(paths, t, stop):
    """→ (час срабатывания | None, худшая цена, мягкая цена, дыр в пути).

    Час входа судит закрытием; следующие — максимумом. Час без сводки стоп
    не видит (считается дырой)."""
    px = entry_px(t)
    i = paths.row.get(t["sym"])
    if px is None or i is None:
        return None, None, None, None
    level = px * (1.0 + stop)
    h0, h1 = hour_ix(t_in_of(t)), hour_ix(t_out_of(t))
    gaps = 0
    for k in range(max(h0, 0), min(h1, paths.n_h)):
        c, hi = float(paths.close[i, k]), float(paths.high[i, k])
        if c != c:
            gaps += 1
            continue
        if k == h0:
            if c >= level:
                return k, c, c, gaps
            continue
        if hi >= level:
            return k, max(hi, level), max(level * (1.0 + SOFT_ADD), level), gaps
    return None, None, None, gaps


def stopped_net_bp(t, stop_px):
    px = entry_px(t)
    fee = t.get("fee_bp")
    fee = float(fee) if fee is not None else FLAT_ROUND_BP
    return -(stop_px / px - 1.0) * 1e4 - fee - STRESS_EXIT_BP


def funding_bp(series, a, b):
    """Вклад funding в шорт за [a, b), б.п. размера; None — ряд не покрывает."""
    if series is None:
        return None
    tm, r = series
    if len(tm) == 0 or tm[-1] < b * 1000 or tm[0] > a * 1000:
        return None
    i0 = int(np.searchsorted(tm, int(a * 1000), "left"))
    i1 = int(np.searchsorted(tm, int(b * 1000), "left"))
    return float(np.sum(r[i0:i1])) * 1e4


def variant(trades, paths, fund_of, stop=None, bound="worst", pause=False, one_per_name=False):
    """Строки варианта: (день выхода, нетто б.п. без funding, funding б.п. | None,
    вход, выход, сработал ли стоп, имя)."""
    rows = []
    open_until, stops_at = {}, {}
    n_skip = n_gap = n_nopath = 0
    for t in sorted(trades, key=t_in_of):
        a, b = t_in_of(t), t_out_of(t)
        sym = t["sym"]
        # Пауза знает только УЖЕ случившиеся стопы: момент стопа ≤ вход.
        # Первая версия (nc100) ставила паузу «до конца стопа + 24 ч» и
        # выбрасывала входы, сделанные ДО стопа соседней сделки, — знание
        # будущего; её число варианта C недействительно.
        if pause and any(s <= a < s + PAUSE_H * HOUR for s in stops_at.get(sym, ())):
            n_skip += 1
            continue
        if one_per_name and open_until.get(sym, 0.0) > a:
            n_skip += 1
            continue
        net, hit = float(t["net_bp"]), False
        if stop is not None:
            k, worst, soft, gaps = stop_walk(paths, t, stop)
            if gaps is None:
                n_nopath += 1
            elif gaps:
                n_gap += 1
            if k is not None:
                net = stopped_net_bp(t, worst if bound == "worst" else soft)
                b = min(b, BASE + (k + 1) * HOUR)
                hit = True
        if hit and pause:
            stops_at.setdefault(sym, []).append(b)
        if one_per_name:
            open_until[sym] = b
        rows.append((day_of(b), net, fund_of(sym, a, b), a, b, hit, sym))
    return {"rows": rows, "skipped": n_skip, "gaps": n_gap, "no_path": n_nopath}


def tstat(v):
    v = np.asarray(v, dtype=float)
    return (float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v))))
            if len(v) > 5 and v.std(ddof=1) > 0 else None)


def summarize(v, with_funding=True):
    rows = v["rows"]
    if not rows:
        return None
    net = np.array([r[1] for r in rows])
    fund = np.array([np.nan if r[2] is None else r[2] for r in rows])
    cover = float(np.mean(fund == fund))
    tot = net + (np.where(fund == fund, fund, 0.0) if with_funding else 0.0)
    usd = tot / 1e4 * TICKET
    days, months = {}, {}
    for r, u in zip(rows, usd):
        days[r[0]] = days.get(r[0], 0.0) + float(u)
        months[r[0][:7]] = months.get(r[0][:7], 0.0) + float(u)
    order = sorted(days)
    dv = np.array([days[d] for d in order])
    cum = np.cumsum(dv)
    half = len(order) // 2
    weeks = {}
    for d in order:
        y, w, _ = datetime.date.fromisoformat(d).isocalendar()
        weeks[(y, w)] = weeks.get((y, w), 0.0) + days[d]
    # занятый капитал: открытых позиций по часам
    ev = []
    for r in rows:
        ev.append((r[3], 1))
        ev.append((r[4], -1))
    ev.sort()
    cur = peak = 0
    area, last = 0.0, ev[0][0]
    for ts, d in ev:
        area += cur * (ts - last)
        last = ts
        cur += d
        peak = max(peak, cur)
    span = max(1.0, ev[-1][0] - ev[0][0])
    mean_open = area / span
    f_ok = fund[fund == fund]
    return {
        "n": len(rows), "stopped": int(sum(1 for r in rows if r[5])), "skipped": v["skipped"],
        "path_gaps": v["gaps"], "no_path": v["no_path"],
        "usd": round(float(usd.sum()), 2), "per_trade_pct": round(float(tot.mean()) / 100.0, 3),
        "median_pct": round(float(np.median(tot)) / 100.0, 3), "win": round(float(np.mean(tot > 0)), 3),
        "days": len(dv), "t_day": None if tstat(dv) is None else round(tstat(dv), 2),
        "t_week": None if tstat(list(weeks.values())) is None else round(tstat(list(weeks.values())), 2),
        "green_days": round(float(np.mean(dv > 0)), 3),
        "half_a": round(float(dv[:half].sum()), 2), "half_b": round(float(dv[half:].sum()), 2),
        "wo_top3d": round(float(dv.sum() - np.sort(dv)[-3:].sum()), 2),
        "months": {m: round(x, 2) for m, x in sorted(months.items())},
        "months_pos": int(sum(1 for x in months.values() if x > 0)), "months_n": len(months),
        "worst_day": round(float(dv.min()), 2), "worst_day_date": order[int(np.argmin(dv))],
        "max_dd": round(float((cum - np.maximum.accumulate(cum)).min()), 2),
        "worst_trade_pct": round(float(tot.min()) / 100.0, 1),
        "p01_pct": round(float(np.percentile(tot, 1)) / 100.0, 1),
        "p05_pct": round(float(np.percentile(tot, 5)) / 100.0, 1),
        "worse_30pct": int((tot < -3000).sum()),
        "fund_cover": round(cover, 4),
        "fund_mean_bp": round(float(f_ok.mean()), 2) if len(f_ok) else None,
        "fund_median_bp": round(float(np.median(f_ok)), 2) if len(f_ok) else None,
        "fund_p05_bp": round(float(np.percentile(f_ok, 5)), 1) if len(f_ok) else None,
        "fund_worst_bp": round(float(f_ok.min()), 1) if len(f_ok) else None,
        "fund_usd": round(float(f_ok.sum()) / 1e4 * TICKET, 2) if len(f_ok) else None,
        "peak_open": int(peak), "mean_open": round(mean_open, 1),
        "capital_peak": round(peak * TICKET, 0), "capital_mean": round(mean_open * TICKET, 0),
        "ret_on_peak_pct": round(float(usd.sum()) / (peak * TICKET) * 100.0, 1) if peak else None,
    }


def judge(main, base):
    """Вердикт из чисел по объявленным критериям."""
    if main is None or base is None:
        return {"judged": False, "why": "нет строк"}
    if main["fund_cover"] < MIN_FUND_COVER:
        return {"judged": False,
                "why": f"funding покрыт у {main['fund_cover']:.0%} сделок, меньше {MIN_FUND_COVER:.0%}"}
    c = {"sum_pos": main["usd"] > 0,
         "t_day": (main["t_day"] or 0.0) >= T_MIN,
         "halves": main["half_a"] > 0 and main["half_b"] > 0,
         "wo_top3d": main["wo_top3d"] > 0,
         "months": main["months_pos"] >= min(MONTHS_POS_MIN, main["months_n"])}
    useful = (main["worst_day"] > base["worst_day"] and main["max_dd"] > base["max_dd"]
              and main["usd"] >= 0.5 * base["usd"])
    return {"judged": True, "criteria": c, "holds": all(c.values()), "stop_useful": bool(useful)}


def run(trades, paths, funding, to_asset, say=log):
    def fund_of(sym, a, b):
        return funding_bp(funding.get(to_asset.get(sym, sym)), a, b)

    grid = {"A": dict(stop=None)}
    for s in STOPS:
        grid[f"B{int(s * 100)}"] = dict(stop=s)
        grid[f"B{int(s * 100)}_soft"] = dict(stop=s, bound="soft")
    grid["C30"] = dict(stop=MAIN_STOP, pause=True)
    grid["D30"] = dict(stop=MAIN_STOP, one_per_name=True)
    grid["D0"] = dict(stop=None, one_per_name=True)          # тот же состав без стопа — к D30
    grid["ident"] = dict(stop=IDENTITY_STOP)
    res = {}
    for arm in ("all", "gbm", "nn"):
        sub = [t for t in trades if arm == "all" or t.get("arm") == arm]
        res[arm] = {}
        for name, kw in grid.items():
            if arm != "all" and name not in ("A", f"B{int(MAIN_STOP * 100)}"):
                continue
            v = variant(sub, paths, fund_of, **kw)
            res[arm][name] = summarize(v)
            if name == "A":
                res[arm]["A_nofund"] = summarize(v, with_funding=False)
        say(f"рука {arm}: вариантов {len(res[arm])}")
    a, ident = res["all"]["A"], res["all"]["ident"]
    same = all(a[k] == ident[k] for k in ("n", "usd", "worst_day", "max_dd", "t_day", "wo_top3d"))
    res["identity_ok"] = bool(same)
    main_key = f"B{int(MAIN_STOP * 100)}"
    res["verdict"] = judge(res["all"][main_key], res["all"]["A"])
    res["verdict"]["main"] = main_key
    return res


def _u(x):
    return "—" if x is None else f"{x:+,.0f} $".replace(",", " ")


def report(res, meta):
    names = {"A_nofund": "без стопа, без funding (как в книге)", "A": "A · без стопа, funding учтён",
             "B15": "B · стоп 15 %", "B30": "**B · стоп 30 % (основной)**", "B50": "B · стоп 50 %",
             "C30": "C · стоп 30 % + пауза имени 24 ч", "D30": "D · стоп 30 % + одна позиция на имя",
             "D0": "одна позиция на имя, без стопа (к D)",
             "B15_soft": "стоп 15 %, мягкая цена", "B30_soft": "стоп 30 %, мягкая цена",
             "B50_soft": "стоп 50 %, мягкая цена"}
    L = ["# Шорты `h24` с funding и защитой от сквиза", "",
         f"Прогон {meta['computed_at']} UTC · закрытых шортов {meta['n']} · окно {meta['first']} … {meta['last']} · "
         f"билет {TICKET:.0f} $ на сделку без реинвеста · цена стопа в таблицах — ХУДШАЯ (максимум часа срабатывания), "
         "кроме строк «мягкая цена».", ""]
    v = res["verdict"]
    if not v.get("judged"):
        L += [f"**Вердикт: не судится** — {v.get('why')}.", ""]
    else:
        c = v["criteria"]
        said = {"sum_pos": "Σ > 0", "t_day": f"t по дням ≥ {T_MIN:g}", "halves": "обе половины > 0",
                "wo_top3d": "без трёх лучших дней > 0", "months": f"месяцев в плюсе ≥ {MONTHS_POS_MIN}"}
        L += [f"**Вердикт по объявленным критериям: плюс {'УСТОЯЛ' if v['holds'] else 'НЕ устоял'}** "
              f"(основной вариант — стоп {MAIN_STOP:.0%}, худшая цена, funding учтён). "
              + "; ".join(f"{said[k]} — {'да' if ok else 'НЕТ'}" for k, ok in c.items()) + ".",
              f"**Защита по объявленному правилу: {'полезна' if v['stop_useful'] else 'НЕ полезна'}** "
              "(худший день и просадка меньше, чем без стопа, при доходе не ниже половины).", ""]
    L += [f"Самопроверка «стоп 10 000 % = без стопа»: {'сошлась' if res['identity_ok'] else 'НЕ СОШЛАСЬ — числам стопа не верить'}.", "",
          "## Обе руки", "",
          "| вариант | сделок | стопов | Σ $ | на сделку | t дни | t недели | половины $ | без 3 лучших дней | худший день | просадка | худшая сделка | хуже −30 % |",
          "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
    for k in ("A_nofund", "A", "B15", "B30", "B50", "C30", "D30", "D0", "B15_soft", "B30_soft", "B50_soft"):
        x = res["all"].get(k)
        if not x:
            continue
        L.append(f"| {names[k]} | {x['n']} | {x['stopped']} | {_u(x['usd'])} | {x['per_trade_pct']:+.2f} % | {x['t_day']} | {x['t_week']} | "
                 f"{x['half_a']:+.0f} / {x['half_b']:+.0f} | {_u(x['wo_top3d'])} | {_u(x['worst_day'])} ({x['worst_day_date']}) | "
                 f"{_u(x['max_dd'])} | {x['worst_trade_pct']:+.0f} % | {x['worse_30pct']} |")
    a = res["all"]["A"]
    L += ["", "## Funding", "",
          f"Покрытие: {a['fund_cover']:.1%} сделок. На сделку: среднее {a['fund_mean_bp'] / 100:+.3f} % размера, "
          f"медиана {a['fund_median_bp'] / 100:+.3f} %, худшие 5 % сделок {a['fund_p05_bp'] / 100:+.2f} %, "
          f"худшая {a['fund_worst_bp'] / 100:+.1f} %. Всего {_u(a['fund_usd'])} при билете {TICKET:.0f} $ "
          "(плюс — шорт получает, минус — платит).", "",
          "## По месяцам, $", "", "| вариант | " + " | ".join(sorted(a["months"])) + " |",
          "|---|" + "--:|" * len(a["months"])]
    for k in ("A_nofund", "A", "B15", "B30", "B50", "C30", "D30"):
        x = res["all"].get(k)
        if x:
            L.append(f"| {names[k]} | " + " | ".join(f"{x['months'].get(m, 0):+.0f}" for m in sorted(a["months"])) + " |")
    L += ["", "## Капитал", "", "| вариант | открыто в среднем | пик | капитал на пике | доход к капиталу на пике |", "|---|--:|--:|--:|--:|"]
    for k in ("A", "B30", "D30"):
        x = res["all"].get(k)
        if x:
            L.append(f"| {names[k]} | {x['mean_open']} | {x['peak_open']} | {x['capital_peak']:.0f} $ | {x['ret_on_peak_pct']:+.1f} % |")
    L += ["", "## По рукам (основной вариант)", "", "| рука | вариант | сделок | Σ $ | t дни | половины $ | худший день | просадка |", "|---|---|--:|--:|--:|--:|--:|--:|"]
    for arm in ("gbm", "nn"):
        for k in ("A", "B30"):
            x = res[arm].get(k)
            if x:
                L.append(f"| {arm} | {names[k]} | {x['n']} | {_u(x['usd'])} | {x['t_day']} | {x['half_a']:+.0f} / {x['half_b']:+.0f} | {_u(x['worst_day'])} | {_u(x['max_dd'])} |")
    b = res["all"]["B30"]
    L += ["", "## Чего замер НЕ говорит", "",
          f"- Путь часовой: внутри часа порядок цен неизвестен; худшая граница берёт максимум часа, мягкая — уровень + {SOFT_ADD:.0%}. Правда между ними.",
          f"- Часов без сводки на пути: у {b['path_gaps']} сделок (стоп их не видит); без пути вовсе: {b['no_path']}.",
          "- Деньги — равный билет без кассы: очереди за капиталом и реинвеста нет; «одна на имя» здесь просто убирает сделки.",
          (f"- У основного стопа максимум часа выше уровня в среднем на {meta['path_check']['overshoot_mean_pct']} % "
           f"(медиана {meta['path_check']['overshoot_median_pct']} %); пробой держится до закрытия часа у "
           f"{meta['path_check']['close_beyond_level']} из {meta['path_check']['stops']} стопов."
           if meta.get("path_check") else "- Диагностика пути стопа: стопов нет."),
          "- Исполнение стопа живьём (стоп-маркет на тонком имени в сквиз) не мерилось; 0.30 % на выход — допущение.",
          "- «Без исхода» (10 % шортов) в счёт не входят; их ход измерен отдельно (28.12: в среднем +0.4 % в пользу).", ""]
    return "\n".join(L)


def load_trades():
    import side_split as SS                                   # noqa: E402
    tr, _m = SS.load_trades(os.path.join(OUT, BOOK_DIR), log=lambda *a: None)
    return [t for t in (tr or []) if t.get("state") == "закрыта" and t.get("side") == "short"
            and t.get("net_bp") is not None and entry_px(t)]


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
    trades = load_trades()
    log(f"закрытых шортов h24: {len(trades)}")
    if not trades:
        print("сделок нет — отчёт не пишется")
        return
    import costs as C                                         # noqa: E402
    need_syms = {t["sym"] for t in trades}
    ctx = C.context(log=log)
    if ctx.get("error") or not ctx.get("funding"):
        print(f"funding не загружен: {ctx.get('error')} — прогон остановлен, нулём не подменяется")
        return
    funding, to_asset = ctx["funding"], ctx["to_asset"]
    have = sum(1 for s in need_syms if funding.get(to_asset.get(s, s)) is not None)
    log(f"рядов funding {len(funding)}; имён сделок {len(need_syms)}, с рядом {have}")
    last_ms = max((int(v[0][-1]) for v in funding.values() if len(v[0])), default=0)
    log(f"последнее начисление в хранилище: {time.strftime('%Y-%m-%d %H:%M', time.gmtime(last_ms / 1000))} UTC")
    paths = Paths(names=need_syms)
    log(f"имён с путём {len(paths.row)} из {len(need_syms)}")
    res = run(trades, paths, funding, to_asset)
    meta = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "n": len(trades),
            "first": day_of(min(t_in_of(t) for t in trades)), "last": day_of(max(t_out_of(t) for t in trades)),
            "secs": round(time.time() - t0, 1),
            "declared": {"stops": STOPS, "main_stop": MAIN_STOP, "soft_add": SOFT_ADD, "stress_exit_bp": STRESS_EXIT_BP,
                         "ticket": TICKET, "pause_h": PAUSE_H, "min_fund_cover": MIN_FUND_COVER, "t_min": T_MIN}}
    # Диагностика пути у основного стопа: насколько максимум часа выше уровня
    # и держится ли пробой до закрытия часа (шип середины стакана против хода).
    over, held, first = [], 0, 0
    for t in trades:
        k, worst, _soft, _g = stop_walk(paths, t, MAIN_STOP)
        if k is None:
            continue
        level = entry_px(t) * (1.0 + MAIN_STOP)
        over.append(worst / level - 1.0)
        c = float(paths.close[paths.row[t["sym"]], k])
        held += 1 if c >= level else 0
        first += 1 if k == hour_ix(t_in_of(t)) else 0
    if over:
        ov = np.array(over)
        meta["path_check"] = {"stops": len(ov), "close_beyond_level": held, "in_entry_hour": first,
                              "overshoot_median_pct": round(float(np.median(ov)) * 100, 1),
                              "overshoot_mean_pct": round(float(ov.mean()) * 100, 1),
                              "overshoot_p90_pct": round(float(np.percentile(ov, 90)) * 100, 1)}
        log(f"путь основного стопа: {meta['path_check']}")
    res["meta"] = meta
    os.makedirs(OUT, exist_ok=True)
    for name, body in (("H24-short-real.json", json.dumps(res, ensure_ascii=False)),
                       ("H24-short-real.md", report(res, meta))):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(report(res, meta))
    print(f"готово за {meta['secs']} с")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: шорты h24 с funding и стопом (H24-short-real)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
