#!/usr/bin/env python3
"""Шорт по повторяющимся сигналам на покупку: срок 48 ч против 24 ч (владелец 29.12).

Владелец о таблице `long_repeat_short.py`: «срок 48 часов вместо 24
вроде интересно выглядит» (+4.16 % на сделку против +1.76 %). Вопрос
замера: 48 ч лучше, или это просто вдвое более долгий шорт на падающем
рынке, где любой шорт за двое суток зарабатывает больше, чем за одни.

Что отделяет одно от другого (объявлено в журнале 29.12 ДО прогона,
выборка — повтор ≥ 12, срок 48 ч):
  К1 сверх рынка: ход шорта минус шорт средней монеты записи за те же
     часы > 0 в обеих половинах окна;
  К2 нуль: доля из 1000 случайных наборов «имя × сутки» того же размера
     из ВСЕХ шортов по сигналам на покупку с тем же сроком с доходом не
     хуже ≤ 0.05 в обеих половинах;
  К3 вторые сутки: приращение дохода с 24 до 48 ч > 0 в обеих половинах
     и t по блокам срока ≥ 2 на всём окне;
  К4 t по блокам срока (двое суток — один блок: перекрытие сделок
     раздувает t по дням) ≥ 2 на всём окне;
  К5 Σ без трёх лучших имён > 0 в обеих половинах.
Все пять — «48 ч: кандидат на запись вперёд». Иначе — выигрыш срока
приписывается рынку или шуму. Ячейка выбрана после просмотра, поэтому
и при пяти «да» это кандидат, а не результат.

Запуск на VPS: run research/s8_loop/long_repeat_h48.py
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
import asset_types as AT                                      # noqa: E402
import h24_long_lab as G                                      # noqa: E402
import h24_short_lab as LAB                                   # noqa: E402
import h24_short_real as HR                                   # noqa: E402
import long_repeat_short as RL                                # noqa: E402

OUT = os.path.join(HERE, "out")
TICKET = HR.TICKET
# --- объявлено до прогона ---
MAIN_REP, MAIN_H = 12, 48
HORIZONS = (24, 36, 48, 72, 96)
NULL_MAX = 0.05
T_MIN = 2.0
MEM_LIMIT_MB = 2500


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def block_t(exit_ts, usd, days):
    """t по блокам длиной в срок сделки: суммы блоков, а не перекрывающихся дней."""
    b = {}
    for e, u in zip(exit_ts, usd):
        k = int(e // 86400) // days
        b[k] = b.get(k, 0.0) + float(u)
    t = HR.tstat(np.array(list(b.values())))
    return None if t is None else round(float(t), 2), len(b)


def cell(tab, mask, period, pool, rng, horizon, sx, mk):
    """Статистика выборки на сроке: деньги, сверх рынка, нуль, блоки."""
    v = G.stats(tab.with_mask(mask), period)
    if v.get("n", 0) < 5:
        return v
    sel = tab.mask & mask & G.per_mask(tab, period)
    days = int(math.ceil(horizon / 24.0))
    usd = tab.tot[sel] / 1e4 * TICKET
    v["t_block"], v["blocks"] = block_t(tab.exit[sel], usd, days)
    v["per_day_pct"] = round(v["per_trade_pct"] / (horizon / 24.0), 3)
    ok = sel & (sx == sx)
    if ok.sum() >= 5:
        v["excess_pct"] = round(float(sx[ok].mean()) * 100, 3)
        v["market_short_pct"] = round(float(mk[ok].mean()) * 100, 3)
        v["t_excess_block"], _n = block_t(tab.exit[ok], sx[ok] * TICKET, days)
    if pool is not None and period in ("search", "check"):
        v["null"] = pool.share(v["n"], v["per_trade_pct"] * 100.0, rng)
    return v


def run(closed, side_all, M, X, fund_of, series_of, say=log):
    rng = np.random.default_rng(48)
    trades = [RL.as_short(t) for t in closed if (t.get("px_live") or t.get("entry_px"))]
    feats = G.features(trades, side_all, M, X, series_of)
    rep = np.array([f["repeats"] for f in feats])
    arm = np.array([np.nan if f.get("arm_nn") is None else f["arm_nn"] for f in feats])
    samples = [("all", "все сигналы на покупку", np.ones(len(rep), dtype=bool)),
               ("rep", f"повтор ≥ {MAIN_REP}", rep >= MAIN_REP),
               ("rep_nn", f"повтор ≥ {MAIN_REP}, нейросеть", (rep >= MAIN_REP) & (arm == 1)),
               ("rep_gbm", f"повтор ≥ {MAIN_REP}, деревья", (rep >= MAIN_REP) & (arm == 0))]
    res = {"horizons": {}, "labels": {k: lab for k, lab, _m in samples}}
    tabs = {}
    for h in HORIZONS:
        tab = RL.table(trades, M, fund_of, horizon=h)
        tabs[h] = tab
        own, mean, _med = G.cross_excess(tab, M, X)
        sx, mk = mean - own, -mean                            # шорт сверх рынка; шорт средней монеты
        pools = {p: G.Pool(tab, p) for p in ("search", "check")}
        res["horizons"][str(h)] = {
            k: {p: cell(tab, m, p, None if k == "all" else pools.get(p), rng, h, sx, mk)
                for p in ("all", "search", "check")} for k, _lab, m in samples}
        say(f"срок {h} ч: сделок с исходом {int(tab.mask.sum())}")
    # --- вторые сутки: приращение с 24 до 48 ч у тех же сделок ---
    a, b = tabs[24], tabs[MAIN_H]
    both = a.mask & b.mask
    inc = b.tot - a.tot
    res["second_day"] = {}
    for k, _lab, m in samples:
        row = {}
        for p in ("all", "search", "check"):
            sel = both & m & G.per_mask(b, p)
            if sel.sum() < 5:
                row[p] = {"n": int(sel.sum())}
                continue
            t, nb = block_t(b.exit[sel], inc[sel] / 1e4 * TICKET, 2)
            row[p] = {"n": int(sel.sum()), "per_trade_pct": round(float(inc[sel].mean()) / 100, 3),
                      "t_block": t, "blocks": nb}
        res["second_day"][k] = row
    main = res["horizons"][str(MAIN_H)]["rep"]
    sd = res["second_day"]["rep"]
    s, c, al = main["search"], main["check"], main["all"]
    crit = {
        "K1_excess": (s.get("excess_pct") or -1) > 0 and (c.get("excess_pct") or -1) > 0,
        "K2_null": (s.get("null") is not None and c.get("null") is not None
                    and s["null"] <= NULL_MAX and c["null"] <= NULL_MAX),
        "K3_second_day": ((sd["search"].get("per_trade_pct") or -1) > 0 and (sd["check"].get("per_trade_pct") or -1) > 0
                          and (sd["all"].get("t_block") or 0) >= T_MIN),
        "K4_t_block": (al.get("t_block") or 0) >= T_MIN,
        "K5_wo_top3": (s.get("wo_top3n") or 0) > 0 and (c.get("wo_top3n") or 0) > 0,
    }
    res["verdict"] = {"criteria": crit, "holds": all(crit.values())}
    return res


def _p(x, nd=2):
    return "—" if x is None else f"{x:+.{nd}f} %"


def _u(x):
    return "—" if x is None else f"{x:+,.0f} $".replace(",", " ")


def _z(x):
    return "—" if x is None else f"{x:g}"


SAID = {"K1_excess": "К1 сверх рынка > 0 в обеих половинах", "K2_null": f"К2 нуль ≤ {NULL_MAX} в обеих половинах",
        "K3_second_day": "К3 вторые сутки в плюсе в обеих половинах и значимы",
        "K4_t_block": f"К4 t по блокам срока ≥ {T_MIN:g}", "K5_wo_top3": "К5 без трёх лучших имён > 0 в обеих половинах"}
HEAD = ["| срок | сделок | на сделку | на сутки срока | шорт средней монеты | сверх рынка | t дни | t блоки | 1-я пол. | сверх рынка | нуль | 2-я пол. | сверх рынка | нуль | худшая | без 3 лучших имён: 1-я / 2-я |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]


def _row(h, r):
    a, s, c = r["all"], r["search"], r["check"]
    if a.get("n", 0) < 5:
        return f"| {h} ч | {a.get('n', 0)} | — | — | — | — | — | — | — | — | — | — | — | — | — | — |"
    return (f"| {h} ч | {a['n']} | **{_p(a['per_trade_pct'])}** | {_p(a.get('per_day_pct'))} | {_p(a.get('market_short_pct'))} | "
            f"{_p(a.get('excess_pct'))} | {_z(a.get('t_day'))} | {_z(a.get('t_block'))} | {_p(s.get('per_trade_pct'))} | "
            f"{_p(s.get('excess_pct'))} | {_z(s.get('null'))} | {_p(c.get('per_trade_pct'))} | {_p(c.get('excess_pct'))} | "
            f"{_z(c.get('null'))} | {_p(a.get('worst_trade_pct'), 0)} | {_u(s.get('wo_top3n'))} / {_u(c.get('wo_top3n'))} |")


def report(res, meta):
    v = res["verdict"]
    L = ["# Шорт по повторяющимся сигналам на покупку: срок 48 ч против 24 ч", "",
         f"Прогон {meta['computed_at']} UTC · билет {TICKET:.0f} $ · путь часовой · funding шорта учтён · половины делит 01.11.", "",
         f"**Вердикт по порогам, объявленным до прогона (повтор ≥ {MAIN_REP}, срок {MAIN_H} ч): "
         + ("все пять выполнены — кандидат на запись вперёд.**" if v["holds"] else "НЕ выполнены — выигрыш срока рынком и шумом не исключён.**"),
         "", "; ".join(f"{SAID[k]} — {'да' if ok else 'НЕТ'}" for k, ok in v["criteria"].items()) + ".", "",
         "«Шорт средней монеты» — что дал бы шорт всех крипто-монет записи поровну за те же часы, без издержек. "
         "«Сверх рынка» — ход нашей монеты против этого, без издержек: это и есть отбор. "
         "«t блоки» — значимость по суммам блоков длиной в срок: сделки на 48 ч перекрываются, t по дням их завышает.", ""]
    for k, lab in res["labels"].items():
        L += [f"## {lab}", ""] + HEAD + [_row(h, res["horizons"][h][k]) for h in res["horizons"]] + [""]
    L += [f"## Вторые сутки: приращение дохода с 24 до {MAIN_H} ч у тех же сделок", "",
          "| выборка | сделок | приращение на сделку | t блоки | 1-я половина | 2-я половина |", "|---|--:|--:|--:|--:|--:|"]
    for k, lab in res["labels"].items():
        r = res["second_day"][k]
        L.append(f"| {lab} | {r['all'].get('n', 0)} | {_p(r['all'].get('per_trade_pct'))} | {_z(r['all'].get('t_block'))} | "
                 f"{_p(r['search'].get('per_trade_pct'))} | {_p(r['check'].get('per_trade_pct'))} |")
    L += ["", "## Чего замер НЕ говорит", "",
          "- Срок 48 ч выбран после просмотра таблицы: и при пяти «да» это кандидат на запись вперёд, а не результат.",
          "- Равный билет без кассы: сделка на 48 ч держит деньги вдвое дольше, касса возьмёт вдвое меньше сигналов; "
          "для сравнения сроков смотреть колонку «на сутки срока».",
          "- Окно 4.7 месяца; блоков по двое суток около семидесяти.", ""]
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
    for name, body in (("LONG-repeat-h48.json", json.dumps(res, ensure_ascii=False, default=str)), ("LONG-repeat-h48.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)
    print(f"готово за {meta['secs']:.0f} с, пик памяти {AT.mem_mb():.0f} МБ")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: шорт по повтору покупки, срок 48 ч против 24 ч (LONG-repeat-h48)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
