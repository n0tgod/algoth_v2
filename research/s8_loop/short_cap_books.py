#!/usr/bin/env python3
"""Цена предела убытка у шортов книг модели `h24`, `h24r`, `h24rt` (владелец 29.12).

Повод. После MAGMA в книге `h48b` владелец спросил: остальные книги
модели тоже не застрахованы, и пара сделок может снять полдепозита? Да:
у их шортов нет ни стопа, ни предела, держат их потолок 10 % счёта на
имя и срок 24 ч. Случая вроде MAGMA на их истории не было, поэтому
ПОЛЬЗУ предела здесь показать нечем — она следует из устройства (нога
теряет не больше маржи). Замер отвечает на вопрос, сколько страховка
стоит.

Модель предела — та же, что у `h48b` (`buy_repeat_cap.py`, одна функция
пути): −100 % маржи, когда часовой максимум средней цены дошёл до входа
× 1.95; в час входа судится закрытие часа.

Выборки (шорты книги 24 ч, равный билет, срок 24 ч):
  h24   — все шорты;
  h24r  — повтор шорта имени ≥ 12 за 24 ч;
  h24rt — повтор ≥ 12 и место по обороту ≤ 20.

Критерии, объявлены в журнале 29.12 ДО прогона, по каждой книге отдельно:
  К1 цена страховки: на закрытых сделках БЕЗ монеты, на которой предел
     дал больше всего (если такая есть), Σ с пределом ≥ 95 % Σ без
     предела в каждой половине окна (при Σ без предела ≤ 0 — не меньше её);
  К2 хвост не хуже: на всех сделках, считая открытые, Σ с пределом ≥ Σ
     без предела и худший суточный блок не хуже.
Оба «да» — предел: кандидат в правило книги, решает владелец. Предел не
сработал ни разу — критерии выполнены тождественно, и отчёт говорит это
словами, а не словом «подтверждён».

Запуск на VPS: run research/s8_loop/short_cap_books.py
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
import buy_repeat_cap as CAP                                  # noqa: E402
import h24_long_lab as G                                      # noqa: E402
import h24_short_lab as LAB                                   # noqa: E402
import h24_short_real as HR                                   # noqa: E402

OUT = os.path.join(HERE, "out")
TICKET = HR.TICKET
BASE, HOUR = HR.BASE, HR.HOUR
# --- объявлено до прогона ---
HOLD_H = 24
REP_MIN = 12
TOP_PLACE = 20
LIQ_UP = CAP.LIQ_UP               # тот же предел, что у книги `h48b`
COST_SHARE = 0.95                 # К1
BLOCK_DAYS = 1                    # блок — срок сделки
PEAKS = (0.30, 0.50, 0.95, 2.00)  # справка: сколько сделок видели такой рост против себя
MEM_LIMIT_MB = 2500
BOOKS = (("h24", "24h model, шорты"), ("h24r", "repeat"), ("h24rt", "repeat top-20"))


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def as_entry(t):
    """Шорт книги с ценой входа: записанное исполнение, иначе живая цена минус проскальзывание против."""
    q = dict(t)
    if not q.get("fill_in"):
        p = t.get("px_live") or t.get("entry_px")
        q["fill_in"] = float(p) * (1.0 - G.SLIP / 1e4) if p else None
    return q


def peak_up(t, M, horizon=HOLD_H):
    """Наибольший рост цены против шорта за срок, доля от входа; None — пути нет.

    Те же часы, что судит предел: в час входа — закрытие, дальше — максимум часа."""
    i = M.row.get(t["sym"])
    p0 = HR.entry_px(t)
    if i is None or not p0:
        return None
    h0, last = LAB.hour_ix(HR.t_in_of(t)), LAB.hour_ix(float(t["opened_at"])) + horizon - 1
    close, high = M.m["mid_close"][i], M.m["mid_high"][i]
    top = None
    for k in range(max(h0, 0), min(last, M.n_h - 1) + 1):
        c = float(close[k])
        if c != c:
            continue
        v = c
        if k != h0:
            hi = float(high[k])
            if hi == hi and hi > v:
                v = hi
        top = v if top is None or v > top else top
    return None if top is None else top / p0 - 1.0


def verdict(k1_rows, base_open, liq_open, hits):
    """К1 по половинам вне монеты события, К2 на всём окне с открытыми — из чисел."""
    k1 = True
    for b, v in k1_rows:
        if b is None or v is None:
            k1 = False
        elif b > 0:
            k1 = k1 and v >= COST_SHARE * b
        else:
            k1 = k1 and v >= b
    k2 = (base_open.get("usd") is not None and liq_open.get("usd") is not None
          and liq_open["usd"] >= base_open["usd"] and liq_open["worst_block"] >= base_open["worst_block"])
    return {"criteria": {"K1_cost": bool(k1), "K2_tail": bool(k2)}, "holds": bool(k1 and k2),
            "never_hit": hits == 0}


def one_book(sel, base, bw, liq, lw, opened):
    """Таблицы одной выборки: закрытые по половинам, с открытыми, срабатывания, цена страховки."""
    ok = sel & base.mask & liq.mask
    half = {"all": np.ones(len(sel), dtype=bool), "search": base.T < LAB.SPLIT, "check": base.T >= LAB.SPLIT}
    res = {"n": int(ok.sum()), "n_open": int((ok & opened).sum()),
           "open_names": sorted({base.sym[j] for j in np.where(ok & opened)[0]}), "rows": {}}
    for key, tab in (("base", base), ("liq", liq)):
        res["rows"][key] = {"closed": {p: CAP.cell(tab, ok & ~opened & m, BLOCK_DAYS) for p, m in half.items()},
                            "with_open": CAP.cell(tab, ok, BLOCK_DAYS)}
    res["effect"] = {"closed": CAP.effect(base, liq, lw, ok & ~opened), "with_open": CAP.effect(base, liq, lw, ok)}
    top = res["effect"]["with_open"]["top"]
    res["top_name"] = top
    not_top = np.array([s != top for s in base.sym])
    res["wo_top"] = {k: {p: CAP.cell(t, ok & ~opened & not_top & m, BLOCK_DAYS) for p, m in half.items()}
                     for k, t in (("base", base), ("liq", liq))}
    k1_rows = [(res["wo_top"]["base"][p].get("usd"), res["wo_top"]["liq"][p].get("usd")) for p in ("search", "check")]
    res["verdict"] = verdict(k1_rows, res["rows"]["base"]["with_open"], res["rows"]["liq"]["with_open"],
                             res["effect"]["with_open"]["n"])
    return res, ok


def run(side_all, M, X, fund_of, series_of, say=log, now=None):
    now = time.time() if now is None else now
    trades = [as_entry(t) for t in side_all if (t.get("px_live") or t.get("entry_px") or t.get("fill_in"))]
    feats = G.features(trades, side_all, M, X, series_of)
    rep = np.array([f["repeats"] for f in feats]) >= REP_MIN
    place = np.array([np.nan if f["place"] is None else float(f["place"]) for f in feats])
    top = place <= TOP_PLACE                                   # место не измерено — NaN — не проходит
    sels = {"h24": np.ones(len(trades), dtype=bool), "h24r": rep, "h24rt": rep & top}
    base, bw = CAP.table(trades, M, fund_of, now=now, open_ok=True, horizon=HOLD_H)
    liq, lw = CAP.table(trades, M, fund_of, now=now, open_ok=True, horizon=HOLD_H, liq=LIQ_UP)
    opened = np.array([w == CAP.WHY_OPEN for w in bw])
    peaks = np.array([np.nan if (v := peak_up(t, M)) is None else v for t in trades])
    res = {"books": {}, "labels": dict(BOOKS), "n_legs": len(trades),
           "place_unmeasured_in_repeat": int((rep & ~(place == place)).sum())}
    for key, _lab in BOOKS:
        r, ok = one_book(sels[key], base, bw, liq, lw, opened)
        pk = peaks[ok]
        r["peaks"] = {f"{p:g}": int(np.sum(pk >= p)) for p in PEAKS}
        r["peak_max_pct"] = round(float(np.nanmax(pk)) * 100, 1) if len(pk) and np.any(pk == pk) else None
        res["books"][key] = r
        say(f"{key}: сделок {r['n']}, открытых {r['n_open']}, предел сработал {r['effect']['with_open']['n']} раз, "
            f"К1 {'да' if r['verdict']['criteria']['K1_cost'] else 'НЕТ'}, К2 {'да' if r['verdict']['criteria']['K2_tail'] else 'НЕТ'}")
    return res


_p, _u, _z = CAP._p, CAP._u, CAP._z
SAID = {"K1_cost": f"К1 вне монеты события предел оставляет ≥ {COST_SHARE * 100:.0f} % дохода в каждой половине",
        "K2_tail": "К2 с открытыми сделками Σ с пределом не ниже и худший суточный блок не хуже"}
HEAD = ["| вариант | сделок | на сделку | Σ | t блоки | худший день | худшая сделка | в плюсе |",
        "|---|--:|--:|--:|--:|--:|--:|--:|"]


def _row(lab, c):
    if c.get("n", 0) < 5:
        return f"| {lab} | {c.get('n', 0)} | — | — | — | — | — | — |"
    return (f"| {lab} | {c['n']} | **{_p(c['per_trade_pct'])}** | {_u(c['usd'])} | {_z(c['t_block'])} | {_u(c['worst_block'])} | "
            f"{_p(c['worst_trade_pct'], 0)} | {c['win'] * 100:.0f} % |")


def words(v):
    """Вердикт книги словами — из чисел."""
    if v["never_hit"]:
        return "предел не сработал ни разу: страховка на истории бесплатна и ни разу не понадобилась"
    if v["holds"]:
        return "оба критерия выполнены — предел: кандидат в правило книги, решает владелец"
    return "критерии НЕ выполнены"


def report(res, meta):
    L = ["# Цена предела убытка у шортов книг модели: `h24`, `h24r`, `h24rt`", "",
         f"Прогон {meta['computed_at']} UTC · шортов книги 24 ч {res['n_legs']} · срок {HOLD_H} ч · билет {TICKET:.0f} $ · "
         f"путь часовой · funding учтён · половины делит 01.11 · блок — сутки.", "",
         f"Предел — модель изолированной маржи 1×: шорт закрыт с потерей всей маржи, когда часовой максимум дошёл до "
         f"входа × {1 + LIQ_UP:.2f}. Та же функция пути, что у замера для `h48b`.", "",
         "| книга | сделок | предел сработал | Σ без предела | Σ с пределом | худшая сделка без / с | вердикт |",
         "|---|--:|--:|--:|--:|--:|---|"]
    for key, lab in BOOKS:
        r = res["books"][key]
        b, q = r["rows"]["base"]["with_open"], r["rows"]["liq"]["with_open"]
        L.append(f"| {lab} | {r['n']} | {r['effect']['with_open']['n']} | {_u(b.get('usd'))} | {_u(q.get('usd'))} | "
                 f"{_p(b.get('worst_trade_pct'), 0)} / {_p(q.get('worst_trade_pct'), 0)} | {words(r['verdict'])} |")
    for key, lab in BOOKS:
        r = res["books"][key]
        v = r["verdict"]
        L += ["", f"## {lab}", "", f"**{words(v)[0].upper() + words(v)[1:]}.** "
              + "; ".join(f"{SAID[k]} — {'да' if ok else 'НЕТ'}" for k, ok in v["criteria"].items()) + ".", "",
              f"Открытых сделок в выборке {r['n_open']}"
              + (f" ({', '.join(r['open_names'][:8])}{'…' if len(r['open_names']) > 8 else ''})" if r["n_open"] else "")
              + "; они отмечены по последнему закрытию часа.", "", "Все сделки, считая открытые:", ""] + HEAD
        L += [_row("без предела, как книга сейчас", r["rows"]["base"]["with_open"]),
              _row("с пределом", r["rows"]["liq"]["with_open"])]
        L += ["", "Цена страховки, закрытые сделки без монеты события"
              + (f" (`{r['top_name']}`)" if r["top_name"] else " (монеты события нет)") + ":", "",
              "| окно | сделок | Σ без предела | Σ с пределом | доля дохода с пределом |", "|---|--:|--:|--:|--:|"]
        for p, name in (("search", "1-я половина, до 01.11"), ("check", "2-я половина, с 01.11"), ("all", "всё окно")):
            b, q = r["wo_top"]["base"][p], r["wo_top"]["liq"][p]
            share = (f"{q['usd'] / b['usd'] * 100:.1f} %" if b.get("usd") and b["usd"] > 0 and q.get("usd") is not None else "—")
            L.append(f"| {name} | {b.get('n', 0)} | {_u(b.get('usd'))} | {_u(q.get('usd'))} | {share} |")
        e = r["effect"]["with_open"]
        L += ["", f"Предел сработал {e['n']} раз, итог {_u(e['gain'])}; из них во вред {e['hurt_n']} раз на {_u(e['hurt_usd'])}."]
        if e["names"]:
            L += ["", "| монета | сделок | без него | с ним | разница |", "|---|--:|--:|--:|--:|"]
            L += [f"| {x['sym']} | {x['n']} | {_u(x['base'])} | {_u(x['var'])} | {_u(x['gain'])} |" for x in e["names"][:10]]
        L += ["", "Сколько сделок видели рост цены против себя за срок: "
              + ", ".join(f"≥ +{float(p) * 100:.0f} % — {n}" for p, n in r["peaks"].items())
              + f"; наибольший рост {_p(r['peak_max_pct'], 0)}."]
    L += ["", "## Чего замер НЕ говорит", "",
          "- Пользу предела на этих книгах он показать не может: события вроде MAGMA в их истории не было. "
          "Польза следует из устройства: нога теряет не больше маржи.",
          "- Равный билет без кассы: потолок 10 % на имя и освобождение денег раньше срока не посчитаны.",
          "- Путь часовой и по средней цене: биржа ликвидирует по цене маркировки внутри часа. Порог 0.95 вместо 1.00 — запас на это.",
          f"- Место по обороту не измерено у {res['place_unmeasured_in_repeat']} сделок с повтором: в `repeat top-20` они не вошли.",
          "- Открытые сделки отмечены по последнему закрытию часа: их итог изменится к сроку.", ""]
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
    closed, side_all = G.load_side(HR.BOOK_DIR, "short")
    if closed is None or not side_all:
        print(f"шортов h24 нет ({side_all}) — отчёт не пишется")
        return
    log(f"шортов книги 24 ч {len(side_all)}, из них закрытых {len(closed)}")
    inst = AT.instruments()
    names = {d for d in os.listdir(HR.SUMMARY_DIR) if os.path.isdir(os.path.join(HR.SUMMARY_DIR, d))}
    M = LAB.Mats(HR.SUMMARY_DIR, names, fields=G.FIELDS)
    log(f"имён со сводками {len(M.row)}, память {AT.mem_mb():.0f} МБ")
    if AT.mem_mb() > MEM_LIMIT_MB:
        print(f"память {AT.mem_mb():.0f} МБ выше предела {MEM_LIMIT_MB} — стоп")
        return
    res = run(side_all, M, AT.Cross(M, inst), fund_of, series_of)
    meta = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "secs": round(time.time() - t0, 1)}
    res["meta"] = meta
    text = report(res, meta)
    os.makedirs(OUT, exist_ok=True)
    for name, body in (("SHORT-cap-books.json", json.dumps(res, ensure_ascii=False, default=str)), ("SHORT-cap-books.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)
    print(f"готово за {meta['secs']:.0f} с, пик памяти {AT.mem_mb():.0f} МБ")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: цена предела убытка у шортов книг модели (SHORT-cap-books)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
