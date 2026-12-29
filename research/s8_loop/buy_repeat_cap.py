#!/usr/bin/env python3
"""Предел убытка у шорта по повтору покупки: ликвидация изолированной маржи 1× (владелец 29.12).

Повод. Через час после заведения книги `h48b` владелец увидел открытый
убыток −738 $ при заработке +552 $ на депозите 1000 $: восемь шортов по
MAGMA, монета выросла в 7.5 раза за двое суток. У книги нет стопа, и
бумага списывает рост монеты целиком: −420…−660 % маржи на ногу. На
бирже шорт 1× с изолированной маржой закрыли бы около удвоения цены с
потерей маржи, не больше.

Вопрос замера: что стоит и что даёт такой предел на всей истории.

Модель предела (объявлена в журнале 29.12 ДО прогона): позиция закрыта
с убытком ровно −100 % маржи (комиссии и funding внутри), когда часовой
максимум средней цены дошёл до входа × (1 + 0.95). 0.95, а не 1.00 —
запас на поддерживающую маржу. В час входа судится закрытие часа:
максимум этого часа включает время до входа.

Критерии (выборка — повтор покупки ≥ 12, срок 48 ч, равный билет):
  К1 цена страховки: на сделках БЕЗ монеты, на которой предел дал больше
     всего, Σ с пределом ≥ 95 % Σ без предела в каждой половине окна
     (при Σ без предела ≤ 0 — не меньше её);
  К2 польза на хвосте: на всех сделках, считая открытые по последней
     цене, Σ с пределом > Σ без предела и худший блок в двое суток лучше.
Оба «да» — предел убытка: кандидат в правило книги, решает владелец.
К2 проверяется на том самом событии, что вызвало замер: независимая
проверка здесь только К1. Стопы по закрытию часа (+30 %, +50 %) — для
справки, выбирать из них по этому прогону нельзя.

Запуск на VPS: run research/s8_loop/buy_repeat_cap.py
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
import long_repeat_h48 as H48                                 # noqa: E402
import long_repeat_short as RL                                # noqa: E402

OUT = os.path.join(HERE, "out")
TICKET = HR.TICKET
BASE, HOUR = HR.BASE, HR.HOUR
# --- объявлено до прогона ---
MAIN_REP, MAIN_H = 12, 48
LIQ_UP = 0.95                     # рост цены от входа, на котором шорт 1× теряет всю маржу
STOPS = (0.30, 0.50)              # стопы по закрытию часа: справка, не выбор
COST_SHARE = 0.95                 # К1: предел оставляет не меньше этой доли дохода
BLOCK_DAYS = 2
MEM_LIMIT_MB = 2500
WHY_TERM, WHY_LIQ, WHY_STOP, WHY_OPEN = "срок", "предел", "стоп", "открыта"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def walk(t, M, horizon=MAIN_H, liq=None, stop_close=None, open_ok=False, now=None, liq_loss_bp=1e4):
    """→ (нетто б.п. без funding, момент выхода, причина) по часовому пути шорта; None — не измерено.

    Без предела, стопа и открытых — те же числа, что `LAB.path_exit` (держит тест).
    `open_ok`: сделка, чей срок ещё не вышел, отмечается по последнему закрытию часа.
    `liq_loss_bp`: потеря на жёстком уровне `liq`; умолчание — вся маржа 1× (стенд форматов задаёт m билетов).
    """
    i = M.row.get(t["sym"])
    p0 = HR.entry_px(t)
    if i is None or not p0:
        return None
    fee = float(t["fee_bp"]) if t.get("fee_bp") is not None else HR.FLAT_ROUND_BP
    slip = float(t["slip_out_bp"]) if t.get("slip_out_bp") is not None else LAB.SLIP_OUT_DEFAULT
    T = float(t["opened_at"])
    h0, last = LAB.hour_ix(HR.t_in_of(t)), LAB.hour_ix(T) + horizon - 1
    now = time.time() if now is None else now
    is_open = last >= M.n_h or BASE + (last + 1) * HOUR > now
    if is_open and not open_ok:
        return None
    close, high = M.m["mid_close"][i], M.m["mid_high"][i]
    seen = None
    for k in range(max(h0, 0), min(last, M.n_h - 1) + 1):
        c = float(close[k])
        if c != c:
            continue
        seen = k
        end = BASE + (k + 1) * HOUR
        if liq is not None:
            top = c
            if k != h0:
                hi = float(high[k])
                if hi == hi and hi > top:
                    top = hi
            if top >= p0 * (1.0 + liq):
                return -float(liq_loss_bp), end, WHY_LIQ
        if stop_close is not None and c >= p0 * (1.0 + stop_close):
            return -(c / p0 - 1.0) * 1e4 - fee - slip - LAB.STRESS_BP, end, WHY_STOP
    if is_open:
        if seen is None:
            return None
        c = float(close[seen])
        return -(c / p0 - 1.0) * 1e4 - fee - slip, BASE + (seen + 1) * HOUR, WHY_OPEN
    c = float(close[last])
    if c != c:
        return None
    return -(c / p0 - 1.0) * 1e4 - fee - slip, BASE + (last + 1) * HOUR, WHY_TERM


def table(trades, M, fund_of, now=None, **kw):
    """→ (таблица варианта, причины выхода). У сработавшего предела funding внутри −100 %."""
    nets, exits, whys = [], [], []
    for t in trades:
        r = walk(t, M, now=now, **kw) if t.get("fill_in") else None
        nets.append(np.nan if r is None else r[0])
        exits.append(np.nan if r is None else r[1])
        whys.append(None if r is None else r[2])
    fund = []
    for t, e, w in zip(trades, exits, whys):
        if w == WHY_LIQ:
            fund.append(0.0)
            continue
        v = None if e != e else fund_of(t["sym"], HR.t_in_of(t), e)
        if v is None and w == WHY_OPEN:
            v = 0.0               # ряд funding до последнего часа не дотягивает: открытая отмечена без него
        fund.append(np.nan if v is None else v)
    return LAB.Table(trades, nets, fund, exits), np.array(whys, dtype=object)


def blocks(exit_ts, usd, block_days=BLOCK_DAYS):
    b = {}
    for e, u in zip(exit_ts, usd):
        k = int(e // 86400) // block_days
        b[k] = b.get(k, 0.0) + float(u)
    return b


def cell(tab, sel, block_days=BLOCK_DAYS):
    """Деньги выборки на равном билете: Σ, на сделку, блоки, худшее."""
    n = int(sel.sum())
    if n < 5:
        return {"n": n}
    usd = tab.tot[sel] / 1e4 * TICKET
    b = blocks(tab.exit[sel], usd, block_days)
    by = {}
    for s, u in zip(np.array(tab.sym, dtype=object)[sel], usd):
        by[s] = by.get(s, 0.0) + float(u)
    v = sorted(by.values())
    t, nb = H48.block_t(tab.exit[sel], usd, block_days)
    return {"n": n, "usd": round(float(usd.sum()), 1), "per_trade_pct": round(float(usd.mean()), 3),
            "t_block": t, "blocks": nb, "worst_block": round(min(b.values()), 1),
            "worst_trade_pct": round(float(tab.tot[sel].min()) / 100, 1),
            "win": round(float(np.mean(usd > 0)), 3), "names": len(v),
            "wo_top3n": round(sum(v[:-3]), 1) if len(v) > 3 else None}


def effect(base, var, whys, sel):
    """Что предел сделал со сработавшими сделками: по именам, в пользу и во вред."""
    hit = sel & np.array([w in (WHY_LIQ, WHY_STOP) for w in whys])
    d = (var.tot - base.tot) / 1e4 * TICKET
    by = {}
    for j in np.where(hit)[0]:
        r = by.setdefault(base.sym[j], {"n": 0, "base": 0.0, "var": 0.0})
        r["n"] += 1
        r["base"] += float(base.tot[j]) / 1e4 * TICKET
        r["var"] += float(var.tot[j]) / 1e4 * TICKET
    rows = sorted(({"sym": s, "n": r["n"], "base": round(r["base"], 1), "var": round(r["var"], 1),
                    "gain": round(r["var"] - r["base"], 1)} for s, r in by.items()), key=lambda r: -r["gain"])
    hurt = hit & (d < 0)
    return {"n": int(hit.sum()), "gain": round(float(d[hit].sum()), 1) if hit.any() else 0.0,
            "hurt_n": int(hurt.sum()), "hurt_usd": round(float(d[hurt].sum()), 1) if hurt.any() else 0.0,
            "names": rows, "top": rows[0]["sym"] if rows and rows[0]["gain"] > 0 else None}


def verdict(k1_rows, base_open, liq_open):
    """К1 по половинам вне события, К2 на всём окне с открытыми — из чисел."""
    k1 = True
    for b, v in k1_rows:
        if b is None or v is None:
            k1 = False
        elif b > 0:
            k1 = k1 and v >= COST_SHARE * b
        else:
            k1 = k1 and v >= b
    k2 = (base_open.get("usd") is not None and liq_open.get("usd") is not None
          and liq_open["usd"] > base_open["usd"] and liq_open["worst_block"] > base_open["worst_block"])
    return {"criteria": {"K1_cost": bool(k1), "K2_tail": bool(k2)}, "holds": bool(k1 and k2)}


def run(closed, side_all, M, X, fund_of, series_of, say=log, now=None):
    now = time.time() if now is None else now
    trades = [RL.as_short(t) for t in closed if (t.get("px_live") or t.get("entry_px"))]
    feats = G.features(trades, side_all, M, X, series_of)
    rep = np.array([f["repeats"] for f in feats]) >= MAIN_REP
    variants = [("base", "без предела, как книга сейчас", {}),
                ("liq", f"предел: потеря маржи при росте на {LIQ_UP * 100:.0f} %", {"liq": LIQ_UP})]
    variants += [(f"stop{int(s * 100)}", f"справка: стоп по закрытию часа +{s * 100:.0f} %", {"stop_close": s}) for s in STOPS]
    tabs = {}
    for key, _lab, kw in variants:
        tabs[key] = table(trades, M, fund_of, now=now, open_ok=True, **kw)
    base, bw = tabs["base"]
    # сделка открыта, если БЕЗ предела её срок ещё не вышел: состав «закрытых» один у всех вариантов
    opened = np.array([w == WHY_OPEN for w in bw])
    ok = rep & base.mask
    for key in tabs:
        ok &= tabs[key][0].mask
    half = {"all": np.ones(len(rep), dtype=bool), "search": base.T < LAB.SPLIT, "check": base.T >= LAB.SPLIT}
    res = {"labels": {k: lab for k, lab, _ in variants}, "n_open": int((ok & opened).sum()),
           "open_names": sorted({base.sym[j] for j in np.where(ok & opened)[0]}), "rows": {}, "effect": {}}
    for key, _lab, _kw in variants:
        tab, whys = tabs[key]
        res["rows"][key] = {"closed": {p: cell(tab, ok & ~opened & m) for p, m in half.items()},
                            "with_open": cell(tab, ok)}
        if key != "base":
            res["effect"][key] = {"closed": effect(base, tab, whys, ok & ~opened),
                                  "with_open": effect(base, tab, whys, ok)}
    top = res["effect"]["liq"]["with_open"]["top"]
    res["top_name"] = top
    not_top = np.array([s != top for s in base.sym])
    liq = tabs["liq"][0]
    res["wo_top"] = {k: {p: cell(t, ok & ~opened & not_top & m) for p, m in half.items()}
                     for k, t in (("base", base), ("liq", liq))}
    res["wo_top_open"] = {k: cell(t, ok & not_top) for k, t in (("base", base), ("liq", liq))}
    k1_rows = [(res["wo_top"]["base"][p].get("usd"), res["wo_top"]["liq"][p].get("usd")) for p in ("search", "check")]
    res["verdict"] = verdict(k1_rows, res["rows"]["base"]["with_open"], res["rows"]["liq"]["with_open"])
    say(f"сделок выборки {int(ok.sum())}, из них открытых {res['n_open']}; "
        f"предел сработал {res['effect']['liq']['with_open']['n']} раз")
    return res


def _p(x, nd=2):
    return "—" if x is None else f"{x:+.{nd}f} %"


def _u(x):
    return "—" if x is None else f"{x:+,.0f} $".replace(",", " ")


def _z(x):
    return "—" if x is None else f"{x:g}"


SAID = {"K1_cost": f"К1 вне события предел оставляет ≥ {COST_SHARE * 100:.0f} % дохода в каждой половине",
        "K2_tail": "К2 с открытыми сделками Σ с пределом выше и худший блок лучше"}
HEAD = ["| вариант | сделок | на сделку | Σ | t блоки | худший блок 2 сут | худшая сделка | в плюсе | без 3 лучших имён |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|"]


def _row(lab, c):
    if c.get("n", 0) < 5:
        return f"| {lab} | {c.get('n', 0)} | — | — | — | — | — | — | — |"
    return (f"| {lab} | {c['n']} | **{_p(c['per_trade_pct'])}** | {_u(c['usd'])} | {_z(c['t_block'])} | {_u(c['worst_block'])} | "
            f"{_p(c['worst_trade_pct'], 0)} | {c['win'] * 100:.0f} % | {_u(c['wo_top3n'])} |")


def report(res, meta):
    v = res["verdict"]
    L = ["# Предел убытка у шорта по повтору покупки (книга `h48b`)", "",
         f"Прогон {meta['computed_at']} UTC · повтор покупки ≥ {MAIN_REP}, срок {MAIN_H} ч · билет {TICKET:.0f} $ · "
         f"путь часовой · funding шорта учтён · половины делит 01.11.", "",
         "**Вердикт по порогам, объявленным до прогона: "
         + ("оба выполнены — предел убытка: кандидат в правило книги, решает владелец.**" if v["holds"]
            else "НЕ выполнены.**"),
         "", "; ".join(f"{SAID[k]} — {'да' if ok else 'НЕТ'}" for k, ok in v["criteria"].items()) + ".", "",
         f"Предел — модель изолированной маржи 1×: шорт закрыт с потерей всей маржи, когда часовой максимум дошёл до "
         f"входа × {1 + LIQ_UP:.2f}. «С открытыми» — сделки, чей срок ещё не вышел, по последней цене "
         f"({res['n_open']} шт.: {', '.join(res['open_names']) or 'нет'}).", "",
         "## Все сделки, считая открытые по последней цене", ""] + HEAD
    L += [_row(res["labels"][k], res["rows"][k]["with_open"]) for k in res["rows"]]
    L += ["", "## Только закрытые по сроку", ""] + HEAD
    for k in res["rows"]:
        L.append(_row(res["labels"][k], res["rows"][k]["closed"]["all"]))
    L += ["", "## Цена страховки: сделки БЕЗ монеты события"
          + (f" (`{res['top_name']}`)" if res["top_name"] else " (монеты события нет: предел нигде не помог)"), "",
          "| окно | сделок | Σ без предела | Σ с пределом | доля дохода с пределом |", "|---|--:|--:|--:|--:|"]
    for p, name in (("search", "1-я половина, до 01.11"), ("check", "2-я половина, с 01.11"), ("all", "всё окно, закрытые")):
        b, q = res["wo_top"]["base"][p], res["wo_top"]["liq"][p]
        share = (f"{q['usd'] / b['usd'] * 100:.1f} %" if b.get("usd") and b["usd"] > 0 and q.get("usd") is not None else "—")
        L.append(f"| {name} | {b.get('n', 0)} | {_u(b.get('usd'))} | {_u(q.get('usd'))} | {share} |")
    for key in res["effect"]:
        e = res["effect"][key]["with_open"]
        L += ["", f"## Срабатывания: {res['labels'][key]}", "",
              f"Сработал {e['n']} раз, итог {_u(e['gain'])}; из них во вред (без него сделка кончилась бы лучше) "
              f"{e['hurt_n']} раз на {_u(e['hurt_usd'])}.", ""]
        if e["names"]:
            L += ["| монета | сделок | без него | с ним | разница |", "|---|--:|--:|--:|--:|"]
            L += [f"| {r['sym']} | {r['n']} | {_u(r['base'])} | {_u(r['var'])} | {_u(r['gain'])} |" for r in e["names"][:12]]
    L += ["", "## Чего замер НЕ говорит", "",
          "- К2 проверен на том самом событии, которое вызвало замер. Независимая проверка здесь только К1 и запись вперёд.",
          "- Равный билет без кассы. В кассе книги предел ещё и освобождает деньги раньше срока: это не посчитано.",
          "- Путь часовой и по средней цене: биржа ликвидирует по цене маркировки внутри часа. Порог 0.95 вместо 1.00 — запас.",
          "- Открытые сделки отмечены по последнему закрытию часа: их итог изменится к сроку.",
          "- Стопы +30 % и +50 % — справка: выбирать лучший из них по этому прогону нельзя.", ""]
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
    for name, body in (("BUY-repeat-cap.json", json.dumps(res, ensure_ascii=False, default=str)), ("BUY-repeat-cap.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)
    print(f"готово за {meta['secs']:.0f} с, пик памяти {AT.mem_mb():.0f} МБ")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: предел убытка у шорта по повтору покупки (BUY-repeat-cap)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
