#!/usr/bin/env python3
"""Дальний жёсткий уровень шортов книг 24 ч (`short_guard_rule.py`, владелец 29.12: «давай 285»).

Ответ известен заранее. Цена входа 1.0, уровень 3.85:
PUMP — максимум 3.90 в часе 21: нога закрыта в часе 21 с потерей ровно 3 размеров;
NEAR — максимум 3.84: живёт до срока; EARLY — максимум 5.0 только в час ВХОДА: позиции ещё нет;
OLD — тот же насос, но нога выбрана до правила (уровня в записи нет): не судится.
"""
import json
import os
import shutil
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import repeat_rule as RPT                                     # noqa: E402
import short_guard_rule as SGR                                # noqa: E402

FAILS = []
SYMS = ["PUMPUSDT", "NEARUSDT", "EARLYUSDT", "OLDUSDT", "CALMUSDT", "CCCUSDT", "AAAUSDT"]
N_H = 80
K = 60                            # последний закрытый час сетки


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def hour(k):
    import calendar
    import time
    return time.strftime("%Y-%m-%d-%H", time.gmtime(calendar.timegm((2026, 12, 20, 0, 0, 0)) + k * 3600))


def hts(k):
    return RPT.hour_ts(hour(k))


def world():
    close = np.full((len(SYMS), N_H), 1.0)
    high = close.copy()
    high[0, 21] = 3.90            # PUMP: дошла до уровня в часе 21
    high[1, 21] = 3.84            # NEAR: не дошла
    high[2, 11] = 5.0             # EARLY: максимум часа входа включает время до входа
    high[3, 21] = 3.90            # OLD: насос есть, уровня в записи нет
    return close, high, {s: i for i, s in enumerate(SYMS)}, [hour(k) for k in range(N_H)]


def leg(sym, guard=True, px=1.0):
    g = {"sym": sym, "fwd": -40.0, "px": px}
    return SGR.guard_leg(g) if guard else g


def pick(k, arm, shorts, longs=(), back=False):
    r = {"arm": arm, "hour": hour(k), "at_ts": hts(k) + 3900.0, "long": list(longs), "short": list(shorts)}
    if back:
        r["backfill"] = True
    return r


def write(mdir, picks, name="picks.jsonl"):
    os.makedirs(mdir, exist_ok=True)
    with open(os.path.join(mdir, name), "w", encoding="utf-8") as f:
        for p in picks:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")


def test_rule_numbers_are_the_lab_level():
    import short_guard_lab as LAB
    import trades as TR
    check("уровень правила — уровень m = 3 стенда: рост на 285 %",
          SGR.CAP_UP == round(LAB.LVL * 3, 4) == 2.85, str(SGR.CAP_UP))
    check("потеря на уровне — три размера ноги", SGR.LOSS_BP == 30000.0 == 3 * TR.LIQ_LOSS_BP, str(SGR.LOSS_BP))
    check("ключи манифеста несут оба числа",
          SGR.RULES == {"short_cap_up": 2.85, "short_cap_loss_bp": 30000.0}, str(SGR.RULES))
    g = {"sym": "X", "fwd": -1.0, "px": 2.0}
    q = SGR.guard_leg(g)
    check("нога получает уровень копией, исходная запись не тронута",
          q == {"sym": "X", "fwd": -1.0, "px": 2.0, "cap_up": 2.85, "cap_loss_bp": 30000.0} and "cap_up" not in g, str((q, g)))
    check("повторная постановка ничего не меняет", SGR.guard_leg(q) == q, "")
    pk = SGR.guard_pick({"long": [dict(g)], "short": [dict(g), dict(g)]})
    check("в выборе уровень получают только шорты",
          all(x.get("cap_up") == 2.85 for x in pk["short"]) and "cap_up" not in pk["long"][0], str(pk))
    check("пустой выбор остаётся пустым", SGR.guard_pick([]) == [] and SGR.guard_pick(None) is None, "")
    check("потеря ноги читается из записи; без числа — вся маржа 1×",
          TR.liq_loss_bp(q) == 30000.0 and TR.liq_loss_bp({"cap_up": 0.95}) == 10000.0
          and TR.liq_loss_bp({"cap_loss_bp": "мусор"}) == 10000.0 and TR.liq_loss_bp(None) == 10000.0, "")


def test_level_closes_only_a_leg_that_reached_it():
    import train as T
    import trades as TR
    close, high, si, grid = world()
    high[si["CALMUSDT"], 21] = 3.90   # лонг с числом уровня в записи и тем же насосом: уровень — только шортам
    d = tempfile.mkdtemp()
    logs = []
    try:
        write(d, [pick(10, "gbm", [leg("PUMPUSDT"), leg("NEARUSDT"), leg("EARLYUSDT"), leg("OLDUSDT", guard=False)],
                       longs=[leg("CALMUSDT")]),
                  pick(10, "nn", [leg("PUMPUSDT")]),
                  pick(30, "gbm", [leg("PUMPUSDT")]),            # вход после насоса: цена уже 1.0, уровня не было
                  pick(50, "gbm", [leg("NEARUSDT")])])
        n1 = T.guard_early(d, 24, close, si, grid, K, logs.append, now=hts(K) + 4000.0, high=high)
        rv = T._read_jsonl(os.path.join(d, "review.jsonl"))
        check("закрыты ровно две ноги PUMP — по одной у каждой руки", n1 == 2 and len(rv) == 2
              and all([r["sym"] for r in x["rows"]] == ["PUMPUSDT"] for x in rv), str(rv))
        r0 = rv[0]["rows"][0]
        check("потеря ровно три размера, выход в час события, причина — ликвидация",
              r0["net"] == -30000.0 and r0["exit_hour"] == hour(21) and r0["exit_ts"] == TR.hour_end(hour(21))
              and r0["reason"] == TR.LIQ_REASON and r0["basis"] == TR.LIQ_REASON, str(r0))
        check("цена уровня для графика — вход × 3.85", abs(r0["thru_px"] - 3.85) < 1e-9 and r0["got"] == 28500.0, str(r0))
        check("запись досрочная, с моментом записи: это запись вперёд",
              all(x.get("early") and x.get("at_ts") and not x.get("backfill") for x in rv), str(rv))
        check("срабатывание названо в логе числом", any("закрыто ног 2" in x for x in logs), str(logs))
        n2 = T.guard_early(d, 24, close, si, grid, K, logs.append, now=hts(K) + 8000.0, high=high)
        check("повторный проход второй раз не закрывает", n2 == 0 and len(T._read_jsonl(os.path.join(d, "review.jsonl"))) == 2, str(n2))
        tr = TR.build(T._read_jsonl(os.path.join(d, "picks.jsonl")), T._read_jsonl(os.path.join(d, "review.jsonl")),
                      now=hts(K) + 9000.0, hold_h=24)
        by = {(t["arm"], t["hour"], t["sym"], t["side"]): t for t in tr}
        p = by[("gbm", hour(10), "PUMPUSDT", "short")]
        check("в сделке: закрыта уровнем в час 21 с −300 %",
              p["state"] == "закрыта" and p["net_bp"] == -30000.0 and p["exit_reason"] == TR.LIQ_REASON
              and p["close_hour"] == hour(21) and p["closes_at"] == TR.hour_end(hour(21)), str(p))
        check("сделка несёт уровень и потерю из записи ноги", p.get("cap_up") == SGR.CAP_UP and p.get("cap_loss_bp") == SGR.LOSS_BP,
              str((p.get("cap_up"), p.get("cap_loss_bp"))))
        for sym in ("NEARUSDT", "EARLYUSDT", "OLDUSDT"):
            t = by[("gbm", hour(10), sym, "short")]
            check(f"{sym}: уровнем не закрыта", t.get("exit_reason") != TR.LIQ_REASON and t.get("net_bp") is None, str(t.get("state")))
        lg = by[("gbm", hour(10), "CALMUSDT", "long")]
        check("лонг с числом уровня в записи уровнем не закрыт", lg.get("exit_reason") != TR.LIQ_REASON and lg.get("net_bp") is None,
              str((lg.get("state"), lg.get("net_bp"))))
        # касса: билет не меняется, потеря — три билета
        acc = TR.account(tr, "nn", start=1000.0, hold_h=24, name_cap=0.1, compound=False)
        hist = [t for t in tr if t["arm"] == "nn" and t.get("pnl") is not None]
        check("касса списывает три размера ноги",
              len(hist) == 1 and abs(hist[0]["pnl"] + 3.0 * hist[0]["size"]) < 1e-6, str([(t.get("size"), t.get("pnl")) for t in hist]) + str(acc)[:80])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_hour_outside_the_grid_is_named_not_silent():
    import train as T
    close, high, si, grid = world()
    d = tempfile.mkdtemp()
    logs = []
    try:
        write(d, [pick(-5, "gbm", [leg("PUMPUSDT")]), pick(10, "gbm", [leg("NEARUSDT")])])
        n = T.guard_early(d, 24, close, si, grid, K, logs.append, high=high)
        check("выбор вне сетки цен не судится и назван в логе числом",
              n == 0 and any("вне сетки цен 1" in x for x in logs), str(logs))
        check("сетки нет вовсе — ноль, а не падение", T.guard_early(d, 24, close, si, grid, None, logs.append, high=high) == 0, "")
        close2 = close.copy()
        close2[0, 21] = 3.90
        write(d, [pick(10, "gbm", [leg("PUMPUSDT")])])
        check("без матрицы максимумов судятся закрытия",
              T.guard_early(d, 24, close2, si, grid, K, logs.append, high=None) == 1, "")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_history_event_is_a_recomputation_forward_event_is_a_record():
    import train as T
    close, high, si, grid = world()
    high[4, 58] = 3.90            # CALM: событие после отметки переноса
    d = tempfile.mkdtemp()
    try:
        write(d, [pick(10, "gbm", [leg("PUMPUSDT")], back=True), pick(50, "gbm", [leg("CALMUSDT")], back=True)])
        moved = hts(55)
        with open(os.path.join(d, T.REPEAT_BACKFILL), "w", encoding="utf-8") as f:
            json.dump({"at": moved}, f)
        T.guard_early(d, 24, close, si, grid, K, None, now=hts(K) + 4000.0, high=high)
        rv = {x["hour"]: x for x in T._read_jsonl(os.path.join(d, "review.jsonl"))}
        check("событие до отметки переноса — пересчёт без момента записи",
              rv[hour(10)].get("backfill") is True and "at_ts" not in rv[hour(10)] and rv[hour(10)].get("early"), str(rv[hour(10)]))
        check("событие после отметки — запись вперёд с моментом записи",
              not rv[hour(50)].get("backfill") and rv[hour(50)].get("at_ts") == round(hts(K) + 4000.0, 3), str(rv[hour(50)]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_term_review_of_the_source_book_skips_the_closed_leg_only():
    """Книга 24 ч: уровень закрыл PUMP; таймерный разбор того же часа пишет остальные ноги, PUMP — нет."""
    import train as T
    import trades as TR
    close, high, si, grid = world()
    y = np.full((len(SYMS), N_H), 25.0)
    d = tempfile.mkdtemp()
    try:
        write(d, [pick(10, "gbm", [leg("PUMPUSDT"), leg("NEARUSDT")], longs=[leg("CALMUSDT")])])
        T.guard_early(d, 24, close, si, grid, K, None, now=hts(22), high=high)
        T.review_arm(d, "gbm", 24, {"fwd_24h": y}, si, grid, None, lambda *a: None)
        rv = T._read_jsonl(os.path.join(d, "review.jsonl"))
        term = [x for x in rv if not x.get("early")]
        check("досрочный разбор час не закрыл: таймерный записан",
              len(term) == 1 and term[0]["hour"] == hour(10), str(rv))
        check("в таймерном — остальные ноги, закрытой уровнем нет",
              sorted((r["sym"], r["side"]) for r in term[0]["rows"]) == [("CALMUSDT", "long"), ("NEARUSDT", "short")], str(term))
        T.review_arm(d, "gbm", 24, {"fwd_24h": y}, si, grid, None, lambda *a: None)
        check("повторный разбор ничего не дописывает", len(T._read_jsonl(os.path.join(d, "review.jsonl"))) == len(rv), "")
        tr = TR.build(T._read_jsonl(os.path.join(d, "picks.jsonl")), rv, now=hts(K), hold_h=24)
        by = {t["sym"]: t for t in tr}
        check("итог: PUMP −300 % уровнем, NEAR и CALM — по сроку",
              by["PUMPUSDT"]["net_bp"] == -30000.0 and by["NEARUSDT"]["net_bp"] == round(-25.0 - T.ROUND_COST_BP, 1)
              and by["CALMUSDT"]["state"] == "закрыта" and by["NEARUSDT"].get("exit_reason") is None, str([(t["sym"], t["net_bp"]) for t in tr]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_liquidation_row_wins_over_a_term_row_in_any_order():
    import trades as TR
    pk = [pick(10, "gbm", [leg("PUMPUSDT")])]
    liq = {"arm": "gbm", "hour": hour(10), "early": True, "at_ts": hts(22),
           "rows": [{"sym": "PUMPUSDT", "side": "short", "got": 28500.0, "net": -30000.0, "exit_hour": hour(21),
                     "exit_ts": TR.hour_end(hour(21)), "reason": TR.LIQ_REASON, "basis": TR.LIQ_REASON}]}
    term = {"arm": "gbm", "hour": hour(10), "at_ts": hts(36), "cost_bp": 11.0,
            "rows": [{"sym": "PUMPUSDT", "side": "short", "got": -50.0, "net": 39.0}]}
    for name, order in (("уровень раньше", [liq, term]), ("уровень позже", [term, liq])):
        t = TR.build(pk, order, now=hts(K), hold_h=24)[0]
        check(f"таймерная строка исход уровня не перекрывает ({name})",
              t["net_bp"] == -30000.0 and t["exit_reason"] == TR.LIQ_REASON, str((t["net_bp"], t.get("exit_reason"))))
    t = TR.build(pk, [term], now=hts(K), hold_h=24)[0]
    check("без уровня таймерная строка — исход", t["net_bp"] == 39.0, str(t["net_bp"]))


def test_open_mark_is_floored_at_the_leg_own_loss():
    import trades as TR
    mk = lambda g: {"state": "открыта", "sym": "PUMPUSDT", "side": "short", "entry_px": 1.0,      # noqa: E731
                    "cap_up": g.get("cap_up"), "cap_loss_bp": g.get("cap_loss_bp")}
    far, one, none = mk(leg("PUMPUSDT")), mk({"cap_up": 0.95}), mk({})
    TR.mark([far, one, none], {"PUMPUSDT": 8.0}, 0.0)
    check("отметка ноги с дальним уровнем не глубже −300 %", far["unreal_net_bp"] == -30000.0, str(far["unreal_net_bp"]))
    check("отметка ноги с пределом 1× — как прежде −100 %", one["unreal_net_bp"] == -10000.0, str(one["unreal_net_bp"]))
    check("нога без уровня — отметка по цене, без пола", none["unreal_net_bp"] == -70000.0, str(none["unreal_net_bp"]))
    mid = mk(leg("PUMPUSDT"))
    TR.mark([mid], {"PUMPUSDT": 3.0}, 0.0)
    check("между −100 и −300 % отметка — по цене: пол дальний", mid["unreal_net_bp"] == -20000.0, str(mid["unreal_net_bp"]))


def source_picks(k_last):
    """CCC в шортах обеих рук с часа 0: к часу 6 набрано 12 повторов. Ноги источника БЕЗ уровня (история)."""
    return [pick(k, arm, [leg("CCCUSDT", guard=False)], longs=[leg("AAAUSDT", guard=False)])
            for k in range(0, k_last + 1) for arm in ("gbm", "nn")]


def term_review(k, arm, at_k):
    return {"arm": arm, "hour": hour(k), "cost_bp": 11.0, "at_ts": hts(at_k),
            "rows": [{"sym": "CCCUSDT", "side": "short", "expected": -40.0, "got": 12.0, "net": -23.0},
                     {"sym": "AAAUSDT", "side": "long", "expected": 40.0, "got": 12.0, "net": 1.0}]}


def test_repeat_book_imports_history_with_the_level_and_judges_it():
    """Книга по повтору: история переносится с уровнем; насос CCC в часе 12 закрывает ноги часов 6…10 (вход до
    насоса), нога часа 11 входит ВНУТРИ часа 12 — её судит закрытие; разборы источника ложатся без закрытых ног."""
    import train as T
    import trades as TR
    import h24r_judge as J
    close, high, si, grid = world()
    c = si["CCCUSDT"]
    high[c, 12] = 4.0
    d = tempfile.mkdtemp()
    logs = []
    src, dst = os.path.join(d, "model_h24"), os.path.join(d, "model_h24r")
    try:
        write(src, source_picks(40))
        # источник: таймерные разборы часов 6…15 и ЕГО досрочный разбор часа 7 (уровень источника — его запись)
        revs = [term_review(k, arm, k + 25) for k in range(6, 16) for arm in ("gbm", "nn")]
        revs.insert(0, {"arm": "gbm", "hour": hour(7), "early": True, "at_ts": hts(13),
                        "rows": [{"sym": "CCCUSDT", "side": "short", "net": -30000.0, "exit_hour": hour(12),
                                  "exit_ts": TR.hour_end(hour(12)), "reason": TR.LIQ_REASON}]})
        write(src, revs, "review.jsonl")
        guard = lambda mdir: T.guard_early(mdir, 24, close, si, grid, 40, logs.append, now=hts(41), high=high)   # noqa: E731
        T.repeat_echo_cycle(dst, src, hour(40), 24, logs.append, guard=guard)
        own = T._read_jsonl(os.path.join(dst, "picks.jsonl"))
        check("история перенесена, каждая нога несёт уровень",
              len(own) == 2 * 35 and all(g.get("cap_up") == SGR.CAP_UP and g.get("cap_loss_bp") == SGR.LOSS_BP
                                         for p in own for g in p["short"]), str(len(own)))
        gc = J.guard_check(own, [])
        check("суд: ног без уровня 0", gc["no_cap"] == 0 and not J.guard_bad(gc), str(gc))
        rv = T._read_jsonl(os.path.join(dst, "review.jsonl"))
        early = [x for x in rv if x.get("early")]
        hit = sorted({x["hour"] for x in early})
        check("уровнем закрыты ноги часов 6…10 обеих рук; час 11 входит внутри часа насоса",
              hit == [hour(k) for k in range(6, 11)] and len(early) == 10, str(hit))
        check("события до отметки переноса — пересчёт", all(x.get("backfill") and "at_ts" not in x for x in early), str(early[:1]))
        term = [x for x in rv if not x.get("early")]
        check("таймерные разборы источника скопированы по всем своим часам, досрочный источника — нет",
              sorted({x["hour"] for x in term}) == [hour(k) for k in range(6, 16)] and len(term) == 20
              and not any(x.get("early") and x.get("at_ts") == hts(13) for x in rv), str(len(term)))
        by = {(x["arm"], x["hour"]): x for x in term}
        check("в копии разбора закрытой уровнем ноги нет, прочие на месте",
              by[("gbm", hour(8))]["rows"] == [] and [r["sym"] for r in by[("gbm", hour(11))]["rows"]] == ["CCCUSDT"],
              str((by[("gbm", hour(8))]["rows"], by[("gbm", hour(11))]["rows"])))
        tr = TR.build(own, rv, now=hts(41), hold_h=24)
        liq = [t for t in tr if t.get("exit_reason") == TR.LIQ_REASON]
        check("в сделках: 10 ликвидаций по −300 %, остальные закрытые — исход источника",
              len(liq) == 10 and all(t["net_bp"] == -30000.0 and t["close_hour"] == hour(12) for t in liq)
              and all(t["net_bp"] == -23.0 for t in tr if t["state"] == "закрыта" and t not in liq), str(len(liq)))
        gc = J.guard_check(own, tr)
        check("суд: закрыто уровнем 10, все ровно на потере, хуже предела 0",
              (gc["liq"], gc["liq_bad"], gc["over_cap"]) == (10, 0, 0), str(gc))
        n_rv = len(rv)
        T.repeat_echo_cycle(dst, src, hour(40), 24, logs.append, guard=guard)
        check("повторный проход ничего не дописывает", len(T._read_jsonl(os.path.join(dst, "review.jsonl"))) == n_rv, "")
        # суд видит подделку: нога без уровня и сделка хуже предела
        bad_p = own + [pick(41, "gbm", [leg("CCCUSDT", guard=False)])]
        bad_t = tr + [dict(liq[0], net_bp=-30001.0)]
        gb = J.guard_check(bad_p, bad_t)
        check("суд: нарушение видно числом", gb["no_cap"] == 1 and gb["liq_bad"] == 1 and gb["over_cap"] == 1 and J.guard_bad(gb), str(gb))
        check("строка суда называет уровень и потерю из правила", "3.85" in J.guard_line(gb) and "300 %" in J.guard_line(gb), J.guard_line(gb))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_book_written_before_the_rule_is_archived_with_its_history_mark():
    import train as T
    d = tempfile.mkdtemp()
    logs = []
    mdir = os.path.join(d, "model_h24r")
    try:
        os.makedirs(mdir)
        old = {"repeat_min": RPT.MIN, "repeat_window_h": RPT.WINDOW_H, "repeat_side": RPT.SIDE, "since_ts": 111.0}
        with open(os.path.join(mdir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(old, f)
        write(mdir, [pick(10, "gbm", [leg("CCCUSDT", guard=False)])])
        with open(os.path.join(mdir, T.REPEAT_BACKFILL), "w", encoding="utf-8") as f:
            json.dump({"at": 5.0, "picks": 1}, f)
        rules = {"repeat_min": RPT.MIN, "repeat_window_h": RPT.WINDOW_H, "repeat_side": RPT.SIDE, **SGR.RULES}
        gone = T.fresh_sit_on_rules_change(mdir, logs.append, version=1, rules=rules)
        check("книга без уровня в манифесте отставлена в архив", bool(gone) and os.path.exists(os.path.join(gone, "picks.jsonl"))
              and not os.path.exists(os.path.join(mdir, "picks.jsonl")), str(gone))
        since = T.restart_marks(mdir, gone)
        check("отметка переноса уехала в архив, час заведения — заново",
              since is None and not os.path.exists(os.path.join(mdir, T.REPEAT_BACKFILL))
              and os.path.exists(os.path.join(gone, T.REPEAT_BACKFILL)), str(since))
        with open(os.path.join(mdir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(dict(rules, since_ts=222.0), f)
        check("книга с уровнем в манифесте не отставляется, час заведения сохраняется",
              T.fresh_sit_on_rules_change(mdir, logs.append, version=1, rules=rules) is None
              and T.restart_marks(mdir, None) == 222.0, "")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_books_step_is_wired_to_the_rule():
    src = open(os.path.join(HERE, "train.py"), encoding="utf-8").read()
    i, j = src.index('rdir = MODEL_DIR + BK.suffix("h24r")'), src.index('tdir = MODEL_DIR + BK.suffix("h24rt")')
    k = src.index('bdir = MODEL_DIR + BK.suffix("h48b")')
    r_block, t_block = src[i:j], src[j:k]
    check("книга по повтору: правило в манифесте, отметки отставки, уровень в проходе",
          "**SGR.RULES" in r_block and "restart_marks(rdir, r_gone)" in r_block and "guard=guard_24" in r_block, "")
    check("книга по обороту: то же", "**SGR.RULES" in t_block and "restart_marks(tdir, t_gone)" in t_block
          and "guard=guard_24" in t_block, "")
    h = src.index("guarded = (h == BASKET_H)")
    h_block = src[h:src.index("# Контрольная пара горизонта 24 ч", h)]
    check("книга 24 ч: уровень судится до таймерного разбора, шорты выбора несут уровень, час начала в манифесте",
          h_block.index("guard_early(mdir, h,") < h_block.index("review_arm(mdir, arm, h,")
          and "SGR.guard_pick(pk) if guarded else pk" in h_block and 'sm["short_cap_since_ts"] = g_since or time.time()' in h_block, "")


def _step_ns(T, d, close, high, si, grid, j_last, logs):
    ns = dict(vars(T))
    y = np.full((len(SYMS), N_H), 25.0)
    y[:, j_last - 24 + 1:] = np.nan               # исход известен только у часов, чей срок вышел
    ns.update(log_=logs.append, man_b={"hedge": "включён", "trained_at": 1.0, "canary_ic": 0.03},
              n_sections=3, syms=SYMS, grid=grid, j_last=j_last, si=si, book_root=None,
              elig=np.ones((len(SYMS), N_H), bool), targets={"fwd_24h": y},
              mats={"mid_close": close, "mid_high": high, "buy": np.ones((len(SYMS), N_H)),
                    "sell": np.ones((len(SYMS), N_H))})
    return ns


def test_echo_books_step_block_restarts_both_books_with_the_level():
    """Кусок шага книг исполняется как есть: книги, писанные до правила, уходят в архив вместе с отметкой
    переноса, история переносится заново с уровнем, час заведения новый; второй проход ничего не отставляет."""
    import textwrap
    import train as T
    import turn_rule as TRN
    src = open(os.path.join(HERE, "train.py"), encoding="utf-8").read()
    i = src.index('    rdir = MODEL_DIR + BK.suffix("h24r")')
    j = src.index("    # Книга по повтору покупки (решение владельца 2026-12-29)", i)
    block = textwrap.dedent(src[i:j])
    check("кусок шага найден целиком: обе книги, оба отказа словами",
          "repeat_echo_cycle(" in block and "turn_echo_cycle(" in block and block.count("не сведена") == 0
          and block.count("сведена: ") == 2, str(len(block)))
    close, high, si, grid = world()
    d = tempfile.mkdtemp()
    was, was_nc = T.MODEL_DIR, T.UF.exchange_non_crypto
    logs = []
    try:
        T.MODEL_DIR = os.path.join(d, "model")
        T.UF.exchange_non_crypto = lambda: set()
        write(T.book_dir(T.BASKET_H), source_picks(40))
        write(T.book_dir(T.BASKET_H), [term_review(k, arm, k + 25) for k in range(6, 16) for arm in ("gbm", "nn")], "review.jsonl")
        old = {"h24r": {"repeat_min": RPT.MIN, "repeat_window_h": RPT.WINDOW_H, "repeat_side": RPT.SIDE},
               "h24rt": {"turn_top": TRN.TOP, "turn_window_h": TRN.WINDOW_H, "turn_min_hours": TRN.MIN_HOURS,
                         "repeat_min": RPT.MIN, "repeat_window_h": RPT.WINDOW_H, "repeat_side": RPT.SIDE}}
        for key, man in old.items():
            mdir = T.MODEL_DIR + "_" + key
            write(mdir, [pick(30, "gbm", [leg("CCCUSDT", guard=False)], back=True)])
            with open(os.path.join(mdir, "manifest.json"), "w", encoding="utf-8") as f:
                json.dump(dict(man, since_ts=111.0), f)
            with open(os.path.join(mdir, T.REPEAT_BACKFILL), "w", encoding="utf-8") as f:
                json.dump({"at": 5.0, "picks": 1, "legs": 1, "before_hour": hour(31)}, f)
        ns = _step_ns(T, d, close, high, si, grid, 40, logs)
        exec(compile(block, "echo_step_block", "exec"), ns)            # noqa: S102
        check("шаг отработал без отказа", not any("не сведена" in x for x in logs), str([x for x in logs if "не сведена" in x]))
        for key in ("h24r", "h24rt"):
            mdir = T.MODEL_DIR + "_" + key
            arch = mdir + ".rules-v1"
            with open(os.path.join(mdir, "manifest.json"), encoding="utf-8") as f:
                man = json.load(f)
            check(f"{key}: прежняя книга в архиве вместе с отметкой переноса",
                  os.path.exists(os.path.join(arch, "picks.jsonl")) and os.path.exists(os.path.join(arch, T.REPEAT_BACKFILL))
                  and len(T._read_jsonl(os.path.join(arch, "picks.jsonl"))) == 1, str(os.listdir(d)))
            check(f"{key}: манифест несёт уровень числами и НОВЫЙ час заведения",
                  man.get("short_cap_up") == SGR.CAP_UP and man.get("short_cap_loss_bp") == SGR.LOSS_BP
                  and man.get("since_ts") and man["since_ts"] > 1e9, str({k: man.get(k) for k in ("short_cap_up", "since_ts")}))
            own = T._read_jsonl(os.path.join(mdir, "picks.jsonl"))
            with open(os.path.join(mdir, T.REPEAT_BACKFILL), encoding="utf-8") as f:
                mark = json.load(f)
            check(f"{key}: история перенесена заново, каждая нога несёт уровень",
                  mark.get("picks", 0) > 10 and len(own) > 10
                  and all(g.get("cap_up") == SGR.CAP_UP for p in own for g in p["short"]), str((mark, len(own))))
            check(f"{key}: разборы источника легли на новую книгу",
                  len(T._read_jsonl(os.path.join(mdir, "review.jsonl"))) > 0, "")
        since = {}
        for key in ("h24r", "h24rt"):
            with open(os.path.join(T.MODEL_DIR + "_" + key, "manifest.json"), encoding="utf-8") as f:
                since[key] = json.load(f)["since_ts"]
        n_dirs = len(os.listdir(d))
        exec(compile(block, "echo_step_block", "exec"), _step_ns(T, d, close, high, si, grid, 40, logs))   # noqa: S102
        again = {}
        for key in ("h24r", "h24rt"):
            with open(os.path.join(T.MODEL_DIR + "_" + key, "manifest.json"), encoding="utf-8") as f:
                again[key] = json.load(f)["since_ts"]
        check("второй проход: архивов не прибавилось, час заведения прежний",
              len(os.listdir(d)) == n_dirs and again == since, str((os.listdir(d), again, since)))
    finally:
        T.MODEL_DIR, T.UF.exchange_non_crypto = was, was_nc
        shutil.rmtree(d, ignore_errors=True)


def test_source_book_step_block_guards_new_shorts_only():
    """Кусок шага книги 24 ч: шорты нового выбора несут уровень, лонги и прежние выборы — нет; уровень судится
    до таймерного разбора; час начала пишется в манифест один раз."""
    import textwrap
    import train as T
    import trades as TR
    src = open(os.path.join(HERE, "train.py"), encoding="utf-8").read()
    i = src.index("    for h in FB.HORIZONS:\n        if h == TR.HOLD_H or h in REMOVED_BOOKS:")
    j = src.index("    # Контрольная пара горизонта 24 ч", i)
    block = textwrap.dedent(src[i:j])
    close, high, si, grid = world()
    d = tempfile.mkdtemp()
    was = T.MODEL_DIR
    logs = []

    class FBX:
        HORIZONS = (T.BASKET_H,)

    def fake_pick(arm, h, *a, **kw):
        return {"arm": arm, "hour": grid[40], "at_ts": hts(40) + 3900.0, "train_seq": 1,
                "long": [leg("CALMUSDT", guard=False)], "short": [leg("NEARUSDT", guard=False)]}
    try:
        T.MODEL_DIR = os.path.join(d, "model")
        mdir = T.book_dir(T.BASKET_H)
        write(mdir, [pick(5, "gbm", [leg("OLDUSDT", guard=False)]),                  # выбран до правила
                     pick(10, "gbm", [leg("PUMPUSDT"), leg("NEARUSDT")])])           # выбран с уровнем
        ns = _step_ns(T, d, close, high, si, grid, 40, logs)
        ns.update(FB=FBX, REMOVED_BOOKS=set(), braked=False, make_pick=fake_pick, models_b=None, x=None,
                  rows_m=None, nov_lo=None, nov_hi=None, names=None, seq_b=1)
        exec(compile(block, "h24_step_block", "exec"), ns)              # noqa: S102
        check("шаг книги 24 ч отработал без отказа", not any("не сведена" in x for x in logs), str(logs[-2:]))
        own = T._read_jsonl(os.path.join(mdir, "picks.jsonl"))
        new = [p for p in own if p["hour"] == grid[40]]
        check("новый выбор обеих рук: шорты несут уровень, лонги — нет",
              len(new) == 2 and all(g.get("cap_up") == SGR.CAP_UP and g.get("cap_loss_bp") == SGR.LOSS_BP
                                    for p in new for g in p["short"])
              and all("cap_up" not in g for p in new for g in p["long"]), str(new))
        check("прежний выбор не переписан", own[0]["short"][0] == leg("OLDUSDT", guard=False), str(own[0]))
        rv = T._read_jsonl(os.path.join(mdir, "review.jsonl"))
        tr = TR.build(own, rv, now=hts(41), hold_h=24)
        by = {(t["hour"], t["sym"]): t for t in tr if t["arm"] == "gbm"}
        check("нога с уровнем закрыта им, нога без уровня при том же насосе — по сроку",
              by[(hour(10), "PUMPUSDT")]["net_bp"] == -30000.0 and by[(hour(10), "PUMPUSDT")]["exit_reason"] == TR.LIQ_REASON
              and by[(hour(5), "OLDUSDT")].get("exit_reason") is None and by[(hour(5), "OLDUSDT")]["state"] == "закрыта"
              and by[(hour(10), "NEARUSDT")]["state"] == "закрыта" and by[(hour(10), "NEARUSDT")].get("exit_reason") is None,
              str([(k, t["state"], t.get("net_bp")) for k, t in by.items()]))
        with open(os.path.join(mdir, "manifest.json"), encoding="utf-8") as f:
            man = json.load(f)
        check("манифест книги 24 ч несёт уровень и час его начала",
              man.get("short_cap_up") == SGR.CAP_UP and man.get("short_cap_loss_bp") == SGR.LOSS_BP
              and man.get("short_cap_since_ts", 0) > 1e9, str(man.get("short_cap_since_ts")))
        exec(compile(block, "h24_step_block", "exec"), ns)              # noqa: S102
        with open(os.path.join(mdir, "manifest.json"), encoding="utf-8") as f:
            man2 = json.load(f)
        check("час начала уровня пишется один раз", man2["short_cap_since_ts"] == man["short_cap_since_ts"], "")
        check("второй проход разборов и выборов не дублирует",
              len(T._read_jsonl(os.path.join(mdir, "review.jsonl"))) == len(rv)
              and len(T._read_jsonl(os.path.join(mdir, "picks.jsonl"))) == len(own), "")
    finally:
        T.MODEL_DIR = was
        shutil.rmtree(d, ignore_errors=True)


def _app_texts():
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "b1_book"))
    import s8_app as APP
    return APP


def test_app_notes_name_the_level_from_the_rule():
    APP = _app_texts()
    lvl = f"{1 + SGR.CAP_UP:.2f}"
    for key in ("h24", "h24r", "h24rt"):
        notes = " ".join(APP.META[key]["notes_en"])
        check(f"{key}: заметка называет уровень правила и потерю",
              f"entry × {lvl}" in notes and f"{SGR.CAP_UP * 100:.0f} %" in notes and "3 position sizes" in notes, notes[:120])
    check("книга 48 ч остаётся со своим пределом 1×", "1.95" in " ".join(APP.META["h48b"]["notes_en"])
          and "3.85" not in " ".join(APP.META["h48b"]["notes_en"]), "")


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            print(name)
            try:
                fn()
            except Exception as e:                           # noqa: BLE001
                import traceback
                traceback.print_exc()
                FAILS.append(f"{name}: {type(e).__name__}")
    print("провалов:", len(FAILS), FAILS)
    sys.exit(1 if FAILS else 0)
