#!/usr/bin/env python3
"""Шорт по повторяющимся сигналам `h24` на ПОКУПКУ: статистика наблюдения (владелец 29.12).

Вопрос владельца после перебора лонгов (`h24_long_lab.py`): «покажи
статистику этого повторяющегося сигнала». Наблюдение: чем чаще модель
за сутки повторяет сигнал на покупку монеты, тем хуже лонг; обратная
сделка — шорт той же монеты в тот же час.

Это ОПИСАНИЕ, а не суд: наблюдение увидено на этих же данных после
просмотра, порогов подтверждения здесь нет и вердикта нет. Проверить
его можно только записью вперёд.

Сделка: шорт по живой цене решения минус проскальзывание, выход через
24 ч по часовому пути (`h24_short_lab.path_exit`), комиссия и
проскальзывание сделки книги, funding Bybit со знаком шорта, билет
100 $. Повтор — число сигналов на покупку того же имени за 24 ч до
входа. Нуль — доля из 1000 случайных наборов «имя × сутки» того же
размера из ВСЕХ шортов по лонгам с доходом на сделку не хуже.

Запуск на VPS: run research/s8_loop/long_repeat_short.py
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
import h24_long_lab as G                                      # noqa: E402
import h24_short_lab as LAB                                   # noqa: E402
import h24_short_real as HR                                   # noqa: E402

OUT = os.path.join(HERE, "out")
TICKET = HR.TICKET
MAIN = 12                                                     # порог книги `h24r`, зеркало
THRESHOLDS = (0, 1, 3, 6, 12, 18, 24)
BUCKETS = [(0, 1, "первый сигнал"), (1, 3, "повтор 1–2"), (3, 6, "повтор 3–5"), (6, 12, "повтор 6–11"),
           (12, 18, "повтор 12–17"), (18, 24, "повтор 18–23"), (24, 10 ** 6, "повтор ≥ 24")]
PLACES = [("топ-20", lambda v: v <= 20), ("21–50", lambda v: (v > 20) & (v <= 50)),
          ("51–150", lambda v: (v > 50) & (v <= 150)), ("ниже 150", lambda v: v > 150)]
HORIZONS = (4, 8, 12, 24, 48)
MEM_LIMIT_MB = 2500


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def as_short(t):
    """Лонг книги как шорт: вход по живой цене решения минус проскальзывание против."""
    q = dict(t)
    p = t.get("px_live") or t.get("entry_px")
    q["fill_in"] = float(p) * (1.0 - G.SLIP / 1e4) if p else None
    return q


def table(trades, M, fund_of, horizon=24):
    nets, exits = [], []
    for t in trades:
        r = LAB.path_exit(t, M, horizon=horizon, short=True) if t.get("fill_in") else None
        nets.append(np.nan if r is None else r[0])
        exits.append(np.nan if r is None else r[1])
    fund = []
    for t, e in zip(trades, exits):
        v = None if e != e else fund_of(t["sym"], HR.t_in_of(t), e)
        fund.append(np.nan if v is None else v)
    return LAB.Table(trades, nets, fund, exits)


def months(tab, mask):
    out = {}
    for j in np.where(tab.mask & mask)[0]:
        m = time.strftime("%Y-%m", time.gmtime(float(tab.T[j])))
        r = out.setdefault(m, [0, 0.0])
        r[0] += 1
        r[1] += float(tab.tot[j]) / 1e4 * TICKET
    return {m: {"n": v[0], "usd": round(v[1], 1), "per_trade_pct": round(v[1] / v[0], 3)} for m, v in sorted(out.items())}


def top_names(tab, mask, k=8):
    by = {}
    for j in np.where(tab.mask & mask)[0]:
        r = by.setdefault(tab.sym[j], [0, 0.0])
        r[0] += 1
        r[1] += float(tab.tot[j]) / 1e4 * TICKET
    v = sorted(by.items(), key=lambda x: -x[1][1])
    return [(s, r[0], round(r[1], 0)) for s, r in v[:k]], [(s, r[0], round(r[1], 0)) for s, r in v[-k:][::-1]]


def run(closed, side_all, M, X, fund_of, series_of, say=log):
    rng = np.random.default_rng(31)
    trades = [as_short(t) for t in closed if (t.get("px_live") or t.get("entry_px"))]
    base = table(trades, M, fund_of)
    feats = G.features(trades, side_all, M, X, series_of)
    pools = {p: G.Pool(base, p) for p in ("search", "check")}
    rep = np.array([f["repeats"] for f in feats])
    plc = np.array([np.nan if f.get("place") is None else f["place"] for f in feats])
    arm = np.array([np.nan if f.get("arm_nn") is None else f["arm_nn"] for f in feats])

    def var(key, label, mask, tab=base, null=True):
        return G.variant("RL", "filter" if null else "exit", key, label, "x", tab.with_mask(mask),
                         pools if null else None, rng)
    res = {"n": int(base.mask.sum()), "fund_cover": round(float(np.mean(base.fund[base.mask] == base.fund[base.mask])), 4),
           "base": G.variant("RL", "base", "base", "все шорты по сигналам на покупку", "base", base)}
    res["thresholds"] = [var(f"ge{r}", f"повтор ≥ {r}" if r else "все сигналы", rep >= r) for r in THRESHOLDS if r]
    res["buckets"] = [var(f"b{lo}", name, (rep >= lo) & (rep < hi)) for lo, hi, name in BUCKETS]
    main = rep >= MAIN
    with np.errstate(invalid="ignore"):
        res["places"] = [var(f"p{i}", f"повтор ≥ {MAIN} и место {name}", main & (plc == plc) & cond(np.where(plc == plc, plc, 1e9)))
                         for i, (name, cond) in enumerate(PLACES)]
        res["places_all"] = [var(f"pa{i}", f"все сигналы, место {name}", (plc == plc) & cond(np.where(plc == plc, plc, 1e9)))
                             for i, (name, cond) in enumerate(PLACES)]
    res["arms"] = [var("gbm", f"повтор ≥ {MAIN}, рука деревья", main & (arm == 0)),
                   var("nn", f"повтор ≥ {MAIN}, рука сеть", main & (arm == 1))]
    res["caps"] = [G.variant("RL", "cap", f"cap{k}", f"повтор ≥ {MAIN}, не больше {k} открытых на имя", "cap",
                             base.with_mask(main).with_mask(LAB.cap_mask(base.with_mask(main), k))) for k in (1, 3, 6, 12)]
    res["exits"] = []
    for h in HORIZONS:
        tb = base if h == 24 else table(trades, M, fund_of, horizon=h)
        res["exits"].append(var(f"h{h}", f"повтор ≥ {MAIN}, срок {h} ч", main, tab=tb, null=False))
    res["months"] = months(base, main)
    res["months_all"] = months(base, np.ones(len(rep), dtype=bool))
    res["best"], res["worst"] = top_names(base, main)
    f = base.fund[base.mask & main]
    res["main"] = {"gross_pct": round(float(base.net[base.mask & main].mean()) / 100, 3) if (base.mask & main).any() else None,
                   "fund_pct": round(float(np.nanmean(f)) / 100, 3) if (f == f).any() else None}
    say(f"шортов по сигналам на покупку {res['n']}, из них повтор ≥ {MAIN}: {int((base.mask & main).sum())}")
    return res


def _p(x, nd=2):
    return "—" if x is None else f"{x:+.{nd}f} %"


def _u(x):
    return "—" if x is None else f"{x:+,.0f} $".replace(",", " ")


def _z(x):
    return "—" if x is None else f"{x:g}"


HEAD = ["| выборка | сделок | имён | на сделку | доля в плюсе | Σ $ | t дни | 1-я пол. | t | нуль | 2-я пол. | t | нуль | просадка | худшая сделка | без 3 лучших имён |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]


def _row(v):
    a, s, c = v["all"], v["search"], v["check"]
    if a.get("n", 0) < 5:
        return f"| {v['label']} | {a.get('n', 0)} | — | — | — | — | — | — | — | — | — | — | — | — | — | — |"
    return (f"| {v['label']} | {a['n']} | {_z(a.get('names'))} | **{_p(a['per_trade_pct'])}** | {a['win']:.0%} | {_u(a['usd'])} | "
            f"{_z(a.get('t_day'))} | {_p(s.get('per_trade_pct'))} ({s.get('n', 0)}) | {_z(s.get('t_day'))} | {_z(v['null_search'])} | "
            f"{_p(c.get('per_trade_pct'))} ({c.get('n', 0)}) | {_z(c.get('t_day'))} | {_z(v['null_check'])} | "
            f"{_u(a.get('max_dd'))} | {_p(a.get('worst_trade_pct'), 0)} | {_u(a.get('wo_top3n'))} |")


def report(res, meta):
    L = ["# Шорт по повторяющимся сигналам `h24` на покупку: статистика наблюдения", "",
         f"Прогон {meta['computed_at']} UTC · сделок {res['n']} · билет {TICKET:.0f} $ · выход через 24 ч по часовому пути · "
         f"funding со знаком шорта (покрытие {res['fund_cover']:.1%}). Половины окна делит 01.11.", "",
         "**Это описание, а не суд.** Наблюдение увидено на этих же данных после просмотра перебора лонгов; порогов "
         "подтверждения и вердикта здесь нет. Проверка возможна только записью вперёд.", "",
         f"У основного порога (повтор ≥ {MAIN}): брутто {_p(res['main']['gross_pct'])}, funding {_p(res['main']['fund_pct'])} на сделку.", "",
         "## По порогу повтора", ""] + HEAD + [_row(res["base"])] + [_row(v) for v in res["thresholds"]]
    L += ["", "## По корзинам повтора (без пересечений)", ""] + HEAD + [_row(v) for v in res["buckets"]]
    L += ["", f"## Повтор ≥ {MAIN} по месту монеты в обороте", ""] + HEAD + [_row(v) for v in res["places"]]
    L += ["", "## Все сигналы по месту монеты в обороте", ""] + HEAD + [_row(v) for v in res["places_all"]]
    L += ["", f"## Повтор ≥ {MAIN} по рукам модели", ""] + HEAD + [_row(v) for v in res["arms"]]
    L += ["", f"## Повтор ≥ {MAIN}: предел открытых позиций на имя", ""] + HEAD + [_row(v) for v in res["caps"]]
    L += ["", f"## Повтор ≥ {MAIN}: срок сделки", ""] + HEAD + [_row(v) for v in res["exits"]]
    L += ["", f"## Повтор ≥ {MAIN} по месяцам входа", "", "| месяц | сделок | на сделку | Σ $ | все сигналы: сделок | на сделку |", "|---|--:|--:|--:|--:|--:|"]
    for m, r in res["months_all"].items():
        q = res["months"].get(m)
        L.append(f"| {m} | {q['n'] if q else 0} | {_p(q['per_trade_pct']) if q else '—'} | {_u(q['usd']) if q else '—'} | {r['n']} | {_p(r['per_trade_pct'])} |")
    L += ["", f"## Повтор ≥ {MAIN}: имена", "",
          "Лучшие: " + ", ".join(f"{s} {_u(u)} ({n})" for s, n, u in res["best"]) + ".", "",
          "Худшие: " + ", ".join(f"{s} {_u(u)} ({n})" for s, n, u in res["worst"]) + ".", "",
          "## Чего эта таблица НЕ говорит", "",
          "- Порог и сама идея выбраны после просмотра этих же данных: числа завышены отбором, насколько — неизвестно.",
          "- Равный билет без кассы: при повторе сигналы одной монеты идут пачкой, касса с пределом 10 % на имя возьмёт не все.",
          "- Путь часовой, исполнение живьём не мерилось; окно 4.7 месяца, вторая половина — падающий рынок.", ""]
    return "\n".join(L)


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
    G.OUT = OUT
    closed, side_all = G.load_side(HR.BOOK_DIR, "long")
    if not closed:
        print(f"лонгов h24 нет ({side_all}) — отчёт не пишется")
        return
    log(f"закрытых лонгов {len(closed)}, всех сигналов на покупку {len(side_all)}")
    inst = AT.instruments()
    names = {d for d in os.listdir(HR.SUMMARY_DIR) if os.path.isdir(os.path.join(HR.SUMMARY_DIR, d))}
    M = LAB.Mats(HR.SUMMARY_DIR, names, fields=G.FIELDS)
    log(f"имён со сводками {len(M.row)}, память {AT.mem_mb():.0f} МБ")
    if AT.mem_mb() > MEM_LIMIT_MB:
        print(f"память {AT.mem_mb():.0f} МБ выше предела {MEM_LIMIT_MB} — стоп")
        return
    res = run(closed, side_all, M, AT.Cross(M, inst), fund_of, series_of)
    meta = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "secs": round(time.time() - t0, 1)}
    res["meta"] = meta
    text = report(res, meta)
    os.makedirs(OUT, exist_ok=True)
    for name, body in (("LONG-repeat-short.json", json.dumps(res, ensure_ascii=False, default=str)), ("LONG-repeat-short.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)
    print(f"готово за {meta['secs']:.0f} с, пик памяти {AT.mem_mb():.0f} МБ")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: шорт по повторяющимся сигналам на покупку (LONG-repeat-short)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
