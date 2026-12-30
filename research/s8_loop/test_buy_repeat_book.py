#!/usr/bin/env python3
"""Книга по повтору покупки `h48b`: правило, проход цикла, свой разбор на 48 ч.

Ответ известен заранее. Источник — выборы книги 24 ч по часам 0…K:
  * AAA зовут покупать обе руки каждый час: счёт 2 в час, порог 12
    набирается к часу 6 — с него нога берётся ШОРТОМ;
  * BBB зовёт покупать одна рука: порог набирается к часу 12;
  * CCC позвали купить один раз — не берётся никогда;
  * DDD стоит в ШОРТАХ источника каждый час — в счёт повтора покупки не
    идёт и в книгу не попадает;
  * EEE звали покупать обе руки в часы 0…5, потом в час 40: окно 24 ч к
    тому часу пусто — нога не берётся.
Цена AAA падает на 0.1 % в час (за 48 ч −4.69 %), BBB стоит; у BBB в
одном часе выхода цены нет — исход той ноги не измерен.
"""
import json
import math
import os
import shutil
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import repeat_rule as RPT                                     # noqa: E402
import buy_repeat_rule as BRR                                 # noqa: E402
import h24_short_real as HR                                   # noqa: E402

FAILS = []
N_H = 130
K = 70                        # час заведения книги (номер в сетке)
SYMS = ["AAAUSDT", "BBBUSDT", "CCCUSDT", "DDDUSDT", "EEEUSDT"]
HOLE = 20 + 48                # час выхода ноги BBB, взятой в час 20: цены нет


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def hour(k):
    return time.strftime("%Y-%m-%d-%H", time.gmtime(HR.BASE + k * 3600))


def hts(k):
    return HR.BASE + k * 3600.0


def world():
    close = np.full((len(SYMS), N_H), 50.0)
    close[0, :] = 100.0 * np.exp(-0.001 * np.arange(N_H))
    close[1, HOLE] = np.nan
    return close, {s: i for i, s in enumerate(SYMS)}, [hour(k) for k in range(N_H)]


def leg(sym, side="long"):
    g = {"sym": sym, "fwd": 40.0 if side == "long" else -40.0, "px": 100.0, "rank": 1, "of": 300,
         "cum": {"mid": 100.0, "b": [[99.9, 5000.0]], "a": [[100.1, 5000.0]], "t": 1.0}}
    if side == "long":
        g.update(mae=-90.0, adverse_of="mae_24h", mfe=120.0, favourable_of="mfe_24h")
    else:
        g.update(mae=120.0, adverse_of="mfe_24h", mfe=-90.0, favourable_of="mae_24h")
    return g


def source(k_last):
    out = []
    for k in range(0, k_last + 1):
        for arm in ("gbm", "nn"):
            lg = [leg("AAAUSDT")]
            if arm == "gbm":
                lg.append(leg("BBBUSDT"))
            if k == 30 and arm == "gbm":
                lg.append(leg("CCCUSDT"))
            if k <= 5 or k == 40:
                lg.append(leg("EEEUSDT"))
            out.append({"arm": arm, "hour": hour(k), "at_ts": hts(k) + 3900.0, "train_seq": 7,
                        "long": lg, "short": [leg("DDDUSDT", "short")]})
    return out


def write(mdir, picks):
    os.makedirs(mdir, exist_ok=True)
    with open(os.path.join(mdir, "picks.jsonl"), "w", encoding="utf-8") as f:
        for x in picks:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")


def test_rule_counts_buy_signals_strictly_before_the_hour():
    idx = BRR.index(source(K))
    check("счёт — по обеим рукам, строго до часа: AAA к часу 6 набирает 12, к часу 5 — 10",
          BRR.count_at(idx, "AAAUSDT", hour(6)) == 12 and BRR.count_at(idx, "AAAUSDT", hour(5)) == 10, "")
    check("одна рука набирает порог вдвое дольше: BBB к часу 12",
          BRR.count_at(idx, "BBBUSDT", hour(12)) == 12 and BRR.count_at(idx, "BBBUSDT", hour(11)) == 11, "")
    check("окно 24 ч: счёт не растёт выше 48 у двух рук и 24 у одной",
          BRR.count_at(idx, "AAAUSDT", hour(60)) == 48 and BRR.count_at(idx, "BBBUSDT", hour(60)) == 24, "")
    check("сигналы старше окна не считаются: EEE к часу 40 — ноль",
          BRR.count_at(idx, "EEEUSDT", hour(40)) == 0 and BRR.count_at(idx, "EEEUSDT", hour(10)) == 12, "")
    check("шорты источника в счёт покупки не идут", BRR.count_at(idx, "DDDUSDT", hour(60)) == 0, "")
    check("тот же счёт, что у книги `h24r`, только по другой стороне",
          BRR.index(source(K)) == RPT.index(source(K), side="long")
          and RPT.count_at(RPT.index(source(K)), "DDDUSDT", hour(60)) == 48, "")
    check("порог включительно; объявленные числа правила",
          BRR.passes(12) and not BRR.passes(11) and not BRR.passes(None)
          and (BRR.MIN, BRR.WINDOW_H, BRR.HOLD_H, BRR.SOURCE_SIDE, BRR.SIDE, BRR.SOURCE_KEY)
          == (12, 24, 48, "long", "short", "h24"), "")


def test_flipped_leg_swaps_path_ends_and_keeps_the_rest():
    g = leg("AAAUSDT")
    f = BRR.flip_leg(g)
    check("ход против шорта — бывший ход в пользу лонга, и наоборот; имена целей едут с числами",
          (f["mae"], f["adverse_of"], f["mfe"], f["favourable_of"]) == (120.0, "mfe_24h", -90.0, "mae_24h"), str(f))
    check("перевёрнутая нога совпадает с ногой шорта того же имени у источника",
          f == dict(leg("AAAUSDT", "short"), fwd=40.0, cap_up=BRR.LOSS_CAP_UP), str(f))
    import buy_repeat_cap as CAP
    import trades as TR
    check("предел книги — то же число, что в замере, по которому он принят; убыток — вся маржа",
          BRR.LOSS_CAP_UP == CAP.LIQ_UP == 0.95 and TR.LIQ_LOSS_BP == 10000.0, f"{BRR.LOSS_CAP_UP} {CAP.LIQ_UP}")
    check("нога несёт предел убытка числом: рост на 95 % от входа",
          f.get("cap_up") == 0.95 and "cap_up" not in g, str(f.get("cap_up")))
    check("прогноз цены, цена и лесенка входа — дословно; исходная нога не тронута",
          f["fwd"] == 40.0 and f["px"] == 100.0 and f["cum"] == g["cum"] and g["mae"] == -90.0, "")
    bare = BRR.flip_leg({"sym": "X", "fwd": 1.0, "mae": -5.0, "mae_m": -3.0})
    check("нога без хода в пользу: против — не измерено, а не прежнее число",
          "mae" not in bare and bare["mfe"] == -5.0 and "mae_m" not in bare, str(bare))


def run_cycle(T, dst, src, k, close, si, grid, logs, book_root=None):
    return T.buy_repeat_cycle(dst, src, hour(k), logs.append, close=close, si=si, grid=grid,
                              j_last=k, book_root=book_root)


def test_cycle_imports_history_shorts_buy_legs_and_reviews_at_48h():
    import train as T
    import trades as TR
    import h48b_judge as J
    close, si, grid = world()
    d = tempfile.mkdtemp()
    logs = []
    src, dst = os.path.join(d, "model_h24"), os.path.join(d, "model_h48b")
    stamp_was = T.stamp_book
    try:
        write(src, source(K))
        run_cycle(T, dst, src, K, close, si, grid, logs)
        own = T._read_jsonl(os.path.join(dst, "picks.jsonl"))
        by = {(p["hour"], p["arm"]): p for p in own}
        check("лонгов в книге нет, все ноги — шорты; до часа 6 выборов нет",
              all(p["long"] == [] and p["short"] for p in own) and min(p["hour"] for p in own) == hour(6),
              str(sorted(by)[:3]))
        names = lambda k, a: [g["sym"] for g in by[(hour(k), a)]["short"]]      # noqa: E731
        check("AAA берётся с часа 6 у обеих рук, BBB — с часа 12 у своей руки",
              names(6, "gbm") == ["AAAUSDT"] and names(6, "nn") == ["AAAUSDT"]
              and names(11, "gbm") == ["AAAUSDT"] and names(12, "gbm") == ["AAAUSDT", "BBBUSDT"]
              and names(12, "nn") == ["AAAUSDT"], str(names(12, "gbm")))
        syms = {g["sym"] for p in own for g in p["short"]}
        check("разовая покупка, шорт источника и сигнал старше окна в книгу не попали",
              syms == {"AAAUSDT", "BBBUSDT"}, str(syms))
        live = by[(hour(K), "gbm")]
        check("история — с меткой пересчёта, живой час — без неё; выборов 2 на час с 6-го по 70-й",
              not live.get("backfill") and all(p.get("backfill") for p in own if p["hour"] != hour(K))
              and len(own) == 2 * (K - 6 + 1), str(len(own)))
        check("признак «против прогноза», счёт и число отфильтрованных — в записи",
              live.get("anti") is True and live.get("buy_repeat_kept") == [2, 2]
              and live.get("buy_repeat_n") == {"AAAUSDT": 48, "BBBUSDT": 24}, str(live.get("buy_repeat_n")))
        check("нога перевёрнута: против шорта стоит ход вверх",
              live["short"][0] == BRR.flip_leg(leg("AAAUSDT")) and live["short"][0]["adverse_of"] == "mfe_24h", "")
        with open(os.path.join(dst, T.REPEAT_BACKFILL), encoding="utf-8") as f:
            info = json.load(f)
        n_legs = sum(len(p["short"]) for p in own if p.get("backfill"))
        check("отметка переноса несёт числа, перенос назван в логе своим именем",
              (info["picks"], info["legs"], info["before_hour"]) == (2 * (K - 6), n_legs, hour(K))
              and any("книга по повтору покупки" in x and f"выборов {2 * (K - 6)}" in x for x in logs), str(info))
        rvs = T._read_jsonl(os.path.join(dst, "review.jsonl"))
        hours = sorted({r["hour"] for r in rvs})
        check("разобраны только выборы, чей срок 48 ч вышел: часы 6…22",
              hours == [hour(k) for k in range(6, K - 48 + 1)] and len(rvs) == 2 * (K - 48 - 6 + 1), str(hours[-2:]))
        r6 = next(r for r in rvs if r["hour"] == hour(6) and r["arm"] == "gbm")
        want = (math.exp(-0.048) - 1.0) * 1e4
        row = r6["rows"][0]
        check("исход — сырой ход цены за 48 ч от закрытия часа решения; шорту он в плюс минус круг",
              abs(row["got"] - round(want, 1)) < 1e-9 and abs(row["net"] - round(-want - 11.0, 1)) < 1e-9
              and row["side"] == "short" and r6["got_of"] == "raw" and r6["cost_bp"] == 11.0, str(row))
        check("разбор пересчёта: метка есть, момента записи и лесенки выхода нет",
              all(r.get("backfill") and "at_ts" not in r and all("cum" not in x for x in r["rows"]) for r in rvs), "")
        r20 = next(r for r in rvs if r["hour"] == hour(20) and r["arm"] == "gbm")
        check("нога без цены в час выхода исхода не получает, соседняя нога того же выбора — получает",
              [x["sym"] for x in r20["rows"]] == ["AAAUSDT"], str(r20["rows"]))
        check("счёт книги пересобран", os.path.exists(os.path.join(dst, "account_gbm.json")), "")
        run_cycle(T, dst, src, K, close, si, grid, logs)
        check("повторный проход ничего не двоит",
              len(T._read_jsonl(os.path.join(dst, "picks.jsonl"))) == len(own)
              and len(T._read_jsonl(os.path.join(dst, "review.jsonl"))) == len(rvs), "")
        # --- дальше запись вперёд: перенос «случился» в цикле часа K ---
        info["at"] = hts(K) + 3900.0
        with open(os.path.join(dst, T.REPEAT_BACKFILL), "w", encoding="utf-8") as f:
            json.dump(info, f)
        stamped = []

        def fake_stamp(syms_, ts, root, log_=None, what=""):
            stamped.append((tuple(syms_), ts, what))
            return {s: {"mid": 95.0, "b": [[94.9, 5000.0]], "a": [[95.1, 5000.0]], "t": ts} for s in syms_}
        T.stamp_book = fake_stamp
        write(src, source(K + 1))
        t_now = hts(K + 2) + 200.0
        real_time = T.time.time
        T.time.time = lambda: t_now
        try:
            run_cycle(T, dst, src, K + 1, close, si, grid, logs)
        finally:
            T.time.time = real_time
        rvs2 = T._read_jsonl(os.path.join(dst, "review.jsonl"))
        new = [r for r in rvs2 if r["hour"] == hour(K - 48 + 1)]
        check("выбор из переноса, чей срок вышел ПОСЛЕ заведения, разобран вживую: момент записи и лесенка выхода",
              len(new) == 2 and all(r.get("at_ts") == round(t_now, 3) and "backfill" not in r
                                    and all(x.get("cum", {}).get("mid") == 95.0 for x in r["rows"]) for r in new),
              str(new[:1]))
        check("лесенка выхода снята в момент срока: конец часа решения плюс 48 ч",
              stamped and all(ts == hts(K - 48 + 1) + 3600.0 + 48 * 3600.0 and what == "выхода"
                              for _s, ts, what in stamped), str(stamped[:1]))
        own2 = T._read_jsonl(os.path.join(dst, "picks.jsonl"))
        check("новый час записан без метки пересчёта",
              sum(1 for p in own2 if p["hour"] == hour(K + 1) and not p.get("backfill")) == 2, "")
        tr = TR.build(own2, rvs2, now=hts(K + 2) + 300.0, hold_h=BRR.HOLD_H)
        closed = [t for t in tr if t["state"] == "закрыта"]
        check("сделки книги — только шорты со сроком 48 ч",
              all(t["side"] == "short" and t["closes_at"] - t["opened_at"] == 48 * 3600.0 for t in tr)
              and len(closed) == sum(len(r["rows"]) for r in rvs2), str(len(closed)))
        back = [t for t in closed if t["hour"] == hour(6)]
        fwd = [t for t in closed if t["hour"] == hour(K - 48 + 1)]
        check("касса закрывает пересчёт по плановому сроку, а запись вперёд — в момент разбора",
              all(t.get("review_at") is None for t in back) and all(t.get("review_at") == round(t_now, 3) for t in fwd),
              str((back[0].get("review_at"), fwd[0].get("review_at"))))
        hist, bal = TR.account(tr, "nn", hold_h=BRR.HOLD_H)
        check("касса руки в плюсе: все её шорты — падающая AAA", bal > TR.START_BALANCE and len(hist) > 10, str(bal))
        a6 = next(t for t in tr if t["hour"] == hour(6) and t["arm"] == "nn")
        a_new = next(t for t in tr if t["hour"] == hour(K - 48 + 1) and t["arm"] == "nn")
        ec = TR.exec_cost(a_new, 100.0)
        check("издержки пересчёта — плоский круг: лесенки выхода нет, и цена исполнения не выдумывается",
              a6.get("cost_basis") == "плоский 11" and TR.exec_cost(a6, 100.0) is None, str(a6.get("cost_basis")))
        check("издержки записи вперёд — по лесенкам: шорт входит в бид и выходит в аск",
              ec is not None and abs(ec["fill_in"] - 99.9) < 1e-9 and abs(ec["fill_out"] - 95.1) < 1e-9
              and ec["move_bp"] == round((1 - 95.1 / 99.9) * 1e4, 1), str(ec))
        funded = [t for t in tr if t["arm"] == "nn" and (t.get("size") or 0) > 0]
        capped = [t for t in tr if t["arm"] == "nn" and t.get("name_capped")]
        check("одно имя каждый час: потолок 10 % на имя берёт не все ноги, и это видно в сделках",
              funded and capped and len(funded) < len([t for t in tr if t["arm"] == "nn"]), str((len(funded), len(capped))))
        rc = J.rule_check(source(K + 1), own2, hts(K) + 3600.0, tr)
        check("сверка суда: ниже порога 0, лонгов 0, чужих 0, потерянных 0, срок у всех 48 ч",
              (rc["below_min"], rc["longs"], rc["not_in_source"], rc["missed"], rc["wrong_hold"]) == (0, 0, 0, 0, 0)
              and rc["own_legs"] == sum(len(p["short"]) for p in own2), str(rc))
        bad = own2 + [{"arm": "gbm", "hour": hour(K + 2), "long": [leg("AAAUSDT")],
                       "short": [leg("CCCUSDT"), leg("DDDUSDT")]}]
        bad_tr = [dict(t) for t in tr]
        bad_tr[0]["closes_at"] = bad_tr[0]["opened_at"] + 24 * 3600.0
        rc = J.rule_check(source(K + 1), bad[4:], hts(K - 2) + 3600.0, bad_tr)
        check("нарушения видны числом: ниже порога, лонг, чужая нога, потерянные, чужой срок",
              (rc["below_min"], rc["longs"], rc["not_in_source"], rc["wrong_hold"]) == (2, 1, 2, 1)
              and rc["missed"] == 0, str(rc))
        rc = J.rule_check(source(K + 1), own2[:-2], hts(K) + 3600.0, tr)
        check("потерянный час источника виден числом", rc["missed"] == 3, str(rc["missed"]))
        rc = J.rule_check(source(K + 1), own2, hts(K) + 3600.0, tr)
        check("сверка предела на чистой книге: у каждой ноги предел, ликвидаций и нарушений нет",
              (rc["no_cap"], rc["liq"], rc["liq_bad"], rc["over_cap"]) == (0, 0, 0, 0), str(rc))
        shut = [i for i, t in enumerate(tr) if t.get("state") == "закрыта" and t.get("net_bp") is not None]
        liq_tr = [dict(t) for t in tr]
        liq_tr[shut[0]].update(exit_reason="ликвидация", net_bp=-10000.0, exit_ts=liq_tr[shut[0]]["opened_at"] + 7200.0,
                               closes_at=liq_tr[shut[0]]["opened_at"] + 7200.0)
        liq_tr[shut[1]].update(exit_reason="ликвидация", net_bp=-9000.0)
        liq_tr[shut[2]].update(net_bp=-15000.0)
        nocap = [dict(p, short=[{k: v for k, v in g.items() if k != "cap_up"} for g in p["short"]]) for p in own2[:1]] + own2[1:]
        rc = J.rule_check(source(K + 1), nocap, hts(K) + 3600.0, liq_tr)
        check("нарушения предела видны числом: нога без предела, ликвидация не на −100 %, убыток больше маржи",
              rc["no_cap"] == len(own2[0]["short"]) and rc["liq"] == 2 and rc["liq_bad"] == 1 and rc["over_cap"] == 1
              and rc["wrong_hold"] == 0, str(rc))
        fund = lambda *a: -50.0                                # noqa: E731
        t0, t3 = liq_tr[shut[0]], liq_tr[shut[3]]
        rows = J.J.rows_of([t0, t3], fund, None)
        check("суд: ликвидация стоит ровно маржу, funding сверху не идёт; у прочих сделок он есть",
              len(rows) == 2 and rows[0][5] == -10000.0 and rows[1][5] == float(t3["net_bp"]) - 50.0,
              str([r[5] for r in rows]))
    finally:
        T.stamp_book = stamp_was
        shutil.rmtree(d, ignore_errors=True)


CAP_SYMS = ["PUMPUSDT", "CALMUSDT", "WICKUSDT", "LATEUSDT", "HOLEUSDT"]


def cap_world():
    """PUMP: фитиль до 1.96 в часе 21, с часа 30 цена 7.5. WICK: фитиль до 3.95 в часе 50
    при цене 2.0. LATE: фитиль до 2.0 в часе 65. HOLE: цены выхода нет."""
    close = np.full((len(CAP_SYMS), N_H), 1.0)
    close[0, 21] = 1.5
    close[0, 30:] = 7.5
    close[2, :] = 2.0
    close[4, 15 + 48] = np.nan
    high = close.copy()
    high[0, 10] = 5.0             # максимум часа РЕШЕНИЯ: позиции ещё нет
    high[0, 11] = 5.0             # максимум часа ВХОДА включает время до входа: судится закрытие
    high[0, 21] = 1.96
    high[1, 30] = 1.94            # не дошла до порога
    high[2, 50] = 3.95
    high[3, 65] = 2.0
    return close, high, {s: i for i, s in enumerate(CAP_SYMS)}, [hour(k) for k in range(N_H)]


def cap_leg(sym, px=1.0, cap=True):
    g = {"sym": sym, "fwd": 40.0, "px": px}
    if cap:
        g["cap_up"] = BRR.LOSS_CAP_UP
    return g


def cap_picks():
    def pk(k, arm, legs, back=True, longs=()):
        r = {"arm": arm, "hour": hour(k), "at_ts": hts(k) + 3900.0, "long": list(longs), "short": legs}
        if back:
            r["backfill"] = True
        return r
    return [pk(10, "gbm", [cap_leg("PUMPUSDT"), cap_leg("CALMUSDT")]),
            # нога без предела: как раньше; лонг с числом предела — тоже (фитиль WICK в часе 50 его не касается)
            pk(10, "nn", [cap_leg("PUMPUSDT", cap=False)], longs=[cap_leg("WICKUSDT", 2.0)]),
            pk(15, "gbm", [cap_leg("HOLEUSDT")]),                           # исход не измерить
            pk(40, "gbm", [cap_leg("PUMPUSDT", 7.5), cap_leg("WICKUSDT", 2.0)]),
            pk(60, "gbm", [cap_leg("LATEUSDT"), cap_leg("CALMUSDT")], back=False)]


def test_loss_cap_closes_a_leg_at_its_margin():
    import train as T
    import trades as TR
    close, high, si, grid = cap_world()
    d = tempfile.mkdtemp()
    try:
        write(d, cap_picks())
        moved = hts(K) + 4000.0
        with open(os.path.join(d, T.REPEAT_BACKFILL), "w", encoding="utf-8") as f:
            json.dump({"at": moved}, f)
        n1 = T.raw_review(d, 48, close, si, grid, K, None, lambda *a: None, now=moved + 60.0, high=high)
        rv = T._read_jsonl(os.path.join(d, "review.jsonl"))
        by = {(r["arm"], r["hour"], bool(r.get("early"))): r for r in rv}
        full = by.get(("gbm", hour(10), False)) or {}
        rows = {(q["sym"], q["side"]): q for q in full.get("rows") or []}
        liq = rows.get(("PUMPUSDT", "short")) or {}
        check("история: нога закрыта пределом в час фитиля, убыток ровно вся маржа, причина — ликвидация",
              liq.get("net") == -TR.LIQ_LOSS_BP == -10000.0 and liq.get("exit_hour") == hour(21)
              and liq.get("exit_ts") == hts(22) and liq.get("reason") == "ликвидация" == TR.LIQ_REASON
              and liq.get("basis") == "ликвидация" and "cum" not in liq and liq.get("got") == 9500.0, str(liq))
        check("максимумы часа решения и часа входа не судятся: позиции в них ещё не было",
              liq.get("exit_hour") != hour(10) and liq.get("exit_hour") != hour(11), str(liq.get("exit_hour")))
        check("разбор истории целиком — пересчёт без момента записи; спокойная нога разобрана сырым ходом",
              full.get("backfill") is True and "at_ts" not in full and "early" not in full
              and rows[("CALMUSDT", "short")]["net"] == -11.0 and "exit_hour" not in rows[("CALMUSDT", "short")], str(full))
        nn = {(q["sym"], q["side"]): q for q in (by.get(("nn", hour(10), False)) or {}).get("rows") or []}
        check("предел — правило шорта: лонг с тем же числом разобран по сроку",
              nn.get(("WICKUSDT", "long"), {}).get("net") == -11.0 and "reason" not in nn.get(("WICKUSDT", "long"), {}), str(nn))
        raw = nn.get(("PUMPUSDT", "short")) or {}
        check("нога без предела в записи теряет как раньше: шесть с половиной марж",
              raw.get("net") == round(-(7.5 - 1.0) * 1e4 - 11.0, 1) and "reason" not in raw, str(raw))
        e40 = by.get(("gbm", hour(40), True)) or {}
        check("срок не вышел, а предел сработал в истории: досрочный разбор одной ноги, пересчётом",
              [q["sym"] for q in e40.get("rows") or []] == ["WICKUSDT"] and e40.get("backfill") is True
              and "at_ts" not in e40 and e40["rows"][0]["exit_hour"] == hour(50) and e40["rows"][0]["net"] == -10000.0
              and ("gbm", hour(40), False) not in by, str(e40))
        e60 = by.get(("gbm", hour(60), True)) or {}
        check("предел у живой ноги: досрочный разбор с моментом записи, не пересчёт",
              [q["sym"] for q in e60.get("rows") or []] == ["LATEUSDT"] and e60.get("at_ts") == moved + 60.0
              and "backfill" not in e60 and e60["rows"][0]["exit_hour"] == hour(65), str(e60))
        check("нога, не дошедшая до порога (максимум 1.94), пределом не закрыта",
              all(q.get("sym") != "CALMUSDT" or "reason" not in q for r in rv for q in r["rows"]), "")
        check("записей пять: два разбора часа 10, два досрочных, дыра не разобрана", n1 == 4 and len(rv) == 4
              and ("gbm", hour(15), False) not in by, f"{n1} {sorted(by)}")
        n2 = T.raw_review(d, 48, close, si, grid, K, None, lambda *a: None, now=moved + 120.0, high=high)
        check("повторный проход ничего не дописывает", n2 == 0 and len(T._read_jsonl(os.path.join(d, "review.jsonl"))) == 4, str(n2))
        picks = T._read_jsonl(os.path.join(d, "picks.jsonl"))
        tr = TR.build(picks, rv, now=hts(K + 1) + 300.0, hold_h=48)
        t_of = {(t["arm"], t["hour"], t["sym"], t["side"]): t for t in tr}
        p = t_of[("gbm", hour(10), "PUMPUSDT", "short")]
        check("сделка: закрыта в час события ликвидацией, предел едет в сделку",
              p["state"] == "закрыта" and p["net_bp"] == -10000.0 and p["exit_reason"] == "ликвидация"
              and p["closes_at"] == hts(22) and p["exit_ts"] == hts(22) and p["cap_up"] == 0.95
              and p.get("cost_basis") == "ликвидация", str({k: p.get(k) for k in ("state", "net_bp", "exit_reason", "closes_at", "cost_basis")}))
        h = t_of[("gbm", hour(15), "HOLEUSDT", "short")]
        check("досрочные разборы поздних часов не делают ждущую сделку «без исхода»",
              h["state"] == "ждёт разбора", h["state"])
        w, late = t_of[("gbm", hour(40), "WICKUSDT", "short")], t_of[("gbm", hour(60), "LATEUSDT", "short")]
        check("досрочно закрытые ноги закрыты, их соседи по выбору открыты",
              w["state"] == late["state"] == "закрыта" and late["review_at"] == moved + 60.0 and w.get("review_at") is None
              and t_of[("gbm", hour(40), "PUMPUSDT", "short")]["state"] == "открыта"
              and t_of[("gbm", hour(60), "CALMUSDT", "short")]["state"] == "открыта", f"{w['state']} {late['state']}")
        hist, bal = TR.account(tr, "gbm", hold_h=48)
        a = next(t for t in tr if t is p)
        check("касса: ликвидация стоит ровно размера ноги, не больше",
              a.get("size") and abs(a["pnl"] + a["size"]) < 0.01 and a.get("cost_basis") == "ликвидация", f"{a.get('size')} {a.get('pnl')}")
        op = [t for t in tr if t["state"] == "открыта"]
        TR.mark(op, {"CALMUSDT": 5.0, "PUMPUSDT": 7.5 * 5})
        m = {(t["sym"], t["hour"]): t["unreal_net_bp"] for t in op}
        check("отметка открытой ноги с пределом не уходит ниже всей маржи, сырой ход цены остаётся фактом",
              m[("CALMUSDT", hour(60))] == -10000.0 and m[("PUMPUSDT", hour(40))] == -10000.0
              and next(t for t in op if t["sym"] == "CALMUSDT")["unreal_bp"] == -40000.0, str(m))
        free = [{"state": "открыта", "side": "short", "sym": "CALMUSDT", "entry_px": 1.0}]
        TR.mark(free, {"CALMUSDT": 5.0})
        check("отметка ноги без предела — как раньше", free[0]["unreal_net_bp"] == -40011.0, str(free[0]))
        # --- час 90: срок выбора часа 40 вышел (88), пишется остаток его ног ---
        n3 = T.raw_review(d, 48, close, si, grid, 90, None, lambda *a: None, now=hts(91) + 1200.0, high=high)
        rv3 = T._read_jsonl(os.path.join(d, "review.jsonl"))
        due = [r for r in rv3 if r["hour"] == hour(40) and not r.get("early")]
        check("в срок разобран остаток выбора: закрытая пределом нога второй раз не пишется",
              n3 == 1 and len(due) == 1 and [q["sym"] for q in due[0]["rows"]] == ["PUMPUSDT"]
              and due[0]["rows"][0]["net"] == -11.0 and due[0].get("at_ts") == hts(91) + 1200.0, str(due))
        tr3 = TR.build(picks, rv3, now=hts(91) + 1300.0, hold_h=48)
        w3 = next(t for t in tr3 if (t["hour"], t["sym"]) == (hour(40), "WICKUSDT"))
        check("после разбора в срок ликвидация остаётся ликвидацией", w3["net_bp"] == -10000.0 and w3["closes_at"] == hts(51), str(w3["net_bp"]))
        h3 = next(t for t in tr3 if (t["hour"], t["sym"]) == (hour(15), "HOLEUSDT"))
        check("нога без исхода: известно это стало при разборе в срок более позднего часа, а не при досрочном",
              h3["state"] == "без исхода" and h3.get("no_outcome_at") == hts(91) + 1200.0,
              f"{h3['state']} {h3.get('no_outcome_at')} {hts(41)} {moved + 60.0}")
        # --- без часовых максимумов судится закрытие часа ---
        d2 = tempfile.mkdtemp()
        try:
            write(d2, cap_picks()[:1])
            T.raw_review(d2, 48, close, si, grid, K, None, lambda *a: None, now=moved, high=None)
            r0 = T._read_jsonl(os.path.join(d2, "review.jsonl"))[0]["rows"]
            q = next(x for x in r0 if (x["sym"], x["side"]) == ("PUMPUSDT", "short"))
            check("нет максимумов — предел судится по закрытию часа: час 30, а не 21", q["exit_hour"] == hour(30), str(q))
        finally:
            shutil.rmtree(d2, ignore_errors=True)
        d2 = tempfile.mkdtemp()
        try:
            # цена входа ноги 0.5 при закрытиях 1.0: уровень 0.975 пройден закрытием первого же часа
            write(d2, [{"arm": "gbm", "hour": hour(10), "backfill": True, "long": [], "short": [cap_leg("PUMPUSDT", 0.5)]}])
            T.raw_review(d2, 48, close, si, grid, K, None, lambda *a: None, now=moved, high=high)
            q = T._read_jsonl(os.path.join(d2, "review.jsonl"))[0]["rows"][0]
            check("уровень считается от цены входа ноги, а в часе входа судится его закрытие",
                  q.get("exit_hour") == hour(11) and q.get("thru_px") == 0.975 and q.get("net") == -10000.0, str(q))
        finally:
            shutil.rmtree(d2, ignore_errors=True)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_court_verdict_is_derived_from_numbers():
    import h48b_judge as J
    own = {"n": 400, "usd": 900.0, "t_block": 2.6, "t_day": 3.1, "per_trade_pct": 3.0, "wo_top3_names": 300.0}
    base = {"per_trade_pct": 0.8}
    v, c = J.verdict(own, base, 31.0)
    check("все пять — подтверждена; значимость берётся по блокам срока, не по дням",
          "ПОДТВЕРЖДЕНА" in v and all(c.values()) and "С3 t блоков" in c, v)
    v, c = J.verdict(dict(own, t_block=1.4), base, 31.0)
    check("t по дням 3.1 при t по блокам 1.4 — значимости нет, одно продление",
          "продление" in v and c["С3 t блоков"] is False, v)
    v, _ = J.verdict(dict(own, t_block=1.4), base, 61.0)
    check("после продления без значимости — закрыта", "ЗАКРЫТА" in v, v)
    v, c = J.verdict(dict(own, per_trade_pct=0.5), base, 31.0)
    check("не выше шорта средней монеты — закрыта, и сказано чем",
          "ЗАКРЫТА" in v and "шорта средней монеты" in v and c["С4 выше шорта средней монеты"] is False, v)
    v, c = J.verdict(own, {"per_trade_pct": None}, 31.0)
    check("рынок не измерен — четвёртый критерий не выполнен, а не засчитан", c["С4 выше шорта средней монеты"] is False, v)
    check("до срока — «рано»", J.verdict(own, base, 3.0)[0].startswith("рано"), "")
    check("пороги суда объявлены", (J.MIN_TRADES, J.T_MIN, J.COURT_DAYS, J.EXTEND_DAYS) == (300, 2.0, 30, 30), "")
    bt, nb = J.block_t([10.0, 11.0, 86400.0 * 2 + 5, 86400.0 * 4 + 5, 86400.0 * 6 + 1, 86400.0 * 8 + 1,
                        86400.0 * 10 + 1, 86400.0 * 12 + 1], [1.0, 2.0, 3.0, 3.0, 2.0, 4.0, 3.0, 2.0])
    check("блок — двое суток по выходу: две сделки одного блока складываются", nb == 7 and bt is not None, str((bt, nb)))


def test_books_step_block_runs_and_writes_the_manifest():
    """Кусок шага книг исполняется как есть: шаг целиком тестом не идёт, и опечатка в имени жила бы до сервера."""
    import textwrap
    import train as T
    src = open(os.path.join(HERE, "train.py"), encoding="utf-8").read()
    i = src.index('    bdir = MODEL_DIR + BK.suffix("h48b")')
    j = src.index("    # Ситуационная книга: вход когда модель видит ситуацию", i)
    block = textwrap.dedent(src[i:j])
    check("кусок шага книг найден целиком: от каталога до отказа словами",
          "buy_repeat_cycle(" in block and "сведена: " in block and block.count("try:") == 4, str(len(block)))
    close, si, grid = world()
    d = tempfile.mkdtemp()
    was = T.MODEL_DIR
    logs = []
    try:
        T.MODEL_DIR = os.path.join(d, "model")
        write(T.book_dir(T.BASKET_H), source(K))
        ns = dict(vars(T))
        ns.update(log_=logs.append, man_b={"hedge": "включён", "trained_at": 1.0, "canary_ic": 0.03},
                  n_sections=3, syms=SYMS, grid=grid, j_last=K, si=si, book_root=None)
        # Цена входа ног в записи 100: часовой максимум BBB в часе 30 вдвое выше неё — шорты BBB
        # часов 12…28 теряют маржу; нога часа 29 входит ВНУТРИ часа 30, её судит закрытие часа.
        high = close.copy()
        high[1, 30] = 200.0
        ns["mats"] = {"mid_close": close, "mid_high": high}
        exec(compile(block, "books_step_block", "exec"), ns)          # noqa: S102
        bdir = T.MODEL_DIR + "_h48b"
        check("шаг книг отработал без отказа", not any("не сведена" in x for x in logs), str(logs[-2:]))
        with open(os.path.join(bdir, "manifest.json"), encoding="utf-8") as f:
            man = json.load(f)
        check("манифест несёт срок 48 ч, правило числами, час заведения и отметку «исход — сырой ход»",
              man["horizon_h"] == 48 and man["buy_repeat_min"] == 12 and man["buy_repeat_window_h"] == 24
              and man["buy_repeat_source_side"] == "long" and man["buy_repeat_side"] == "short"
              and man["buy_repeat_hold_h"] == 48 and man["since_ts"] > 0 and man["outcome"] == "raw"
              and man["echo_of"] == "model_h24" and man["anti"] is True, str(man))
        own = T._read_jsonl(os.path.join(bdir, "picks.jsonl"))
        check("предел убытка — в манифесте и в каждой ноге записи",
              man.get("buy_repeat_cap_up") == 0.95 == BRR.LOSS_CAP_UP
              and all(g.get("cap_up") == 0.95 for p in own for g in p["short"]), str(man.get("buy_repeat_cap_up")))
        liq = [(r["hour"], q) for r in T._read_jsonl(os.path.join(bdir, "review.jsonl")) for q in r["rows"]
               if q.get("reason") == "ликвидация"]
        check("шаг книг отдаёт разбору часовые максимумы: шорты BBB часов 12…28 закрыты пределом в часе 30",
              len(liq) == 17 and {q["sym"] for _, q in liq} == {"BBBUSDT"} and {q["exit_hour"] for _, q in liq} == {hour(30)}
              and {h for h, _ in liq} == {hour(k) for k in range(12, 29)} and all(q["net"] == -10000.0 for _, q in liq),
              f"{len(liq)} {sorted({h for h, _ in liq})[:3]}")
        check("книга записана: история, живой час, счета",
              len(own) == 2 * (K - 6 + 1) and os.path.exists(os.path.join(bdir, "account_nn.json")), str(len(own)))
        first = man["since_ts"]
        exec(compile(block, "books_step_block", "exec"), ns)          # noqa: S102
        with open(os.path.join(bdir, "manifest.json"), encoding="utf-8") as f:
            man2 = json.load(f)
        check("час заведения пишется один раз, перенос назван в манифесте, второй проход книгу не отставил",
              man2["since_ts"] == first and isinstance(man2["backfill"], dict)
              and man2["backfill"]["picks"] == 2 * (K - 6)
              and len(T._read_jsonl(os.path.join(bdir, "picks.jsonl"))) == len(own)
              and not any("отстав" in x or "архив" in x for x in logs), str(logs[-3:]))
        import side_split as SS
        check("срок из манифеста читается тем же правилом, что у страниц: 48 ч",
              SS.book_hold(man2) == 48, str(SS.book_hold(man2)))
        # --- книга, писанная ДО предела (манифест без него), отставляется и начинается заново ---
        old = {k: v for k, v in man2.items() if k != "buy_repeat_cap_up"}
        old["since_ts"] = 12345.0
        with open(os.path.join(bdir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(old, f)
        with open(os.path.join(bdir, "picks.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"arm": "gbm", "hour": hour(1), "short": [{"sym": "OLDUSDT", "px": 1.0}]}) + "\n")
        exec(compile(block, "books_step_block", "exec"), ns)          # noqa: S102
        with open(os.path.join(bdir, "manifest.json"), encoding="utf-8") as f:
            man3 = json.load(f)
        arch = [x for x in os.listdir(os.path.dirname(bdir)) if x.startswith(os.path.basename(bdir) + ".rules-v")]
        new = T._read_jsonl(os.path.join(bdir, "picks.jsonl"))
        check("книга без предела в манифесте отставлена в архив, а не стёрта",
              len(arch) == 1 and any("отставлены" in x for x in logs)
              and any(g.get("sym") == "OLDUSDT" for p in T._read_jsonl(os.path.join(os.path.dirname(bdir), arch[0], "picks.jsonl"))
                      for g in p.get("short") or []), str(arch))
        check("новая книга начата заново: свой час заведения, история перенесена с пределом, старой ноги нет",
              man3["since_ts"] > first and man3["since_ts"] != 12345.0 and man3["buy_repeat_cap_up"] == 0.95
              and len(new) == len(own) and all(g.get("cap_up") == 0.95 for p in new for g in p["short"])
              and not any(g.get("sym") == "OLDUSDT" for p in new for g in p["short"])
              and os.path.exists(os.path.join(bdir, T.REPEAT_BACKFILL))
              and os.path.exists(os.path.join(os.path.dirname(bdir), arch[0], T.REPEAT_BACKFILL)),
              f"{len(new)} {man3.get('since_ts')}")
        n_logs = len(logs)
        exec(compile(block, "books_step_block", "exec"), ns)          # noqa: S102
        check("следующий проход новую книгу не трогает",
              len([x for x in os.listdir(os.path.dirname(bdir)) if ".rules-v" in x]) == 1
              and not any("отстав" in x for x in logs[n_logs:])
              and len(T._read_jsonl(os.path.join(bdir, "picks.jsonl"))) == len(new), str(logs[n_logs:]))
    finally:
        T.MODEL_DIR = was
        shutil.rmtree(d, ignore_errors=True)


def _broken_mark_words(RJ, d):
    import train as T
    with open(os.path.join(d, T.REPEAT_BACKFILL), "w", encoding="utf-8") as f:
        f.write("{не json")
    return RJ.backfill_words(d, {"backfill": {"picks": 3, "legs": 4, "before_hour": "h"}}, 10)


def test_court_reads_history_import_from_its_own_mark():
    """Манифест пишется до переноса: строка отчёта берётся из отметки переноса."""
    import h48b_judge as HJ
    import train as T
    check("имя отметки переноса у суда то же, что у цикла", HJ.BACKFILL_MARK == T.REPEAT_BACKFILL,
          HJ.BACKFILL_MARK)
    d = tempfile.mkdtemp()
    try:
        check("отметки нет и сделок до заведения нет: перенос не делался",
              "не делался" in HJ.backfill_words(d, {}, 0), HJ.backfill_words(d, {}, 0))
        w = HJ.backfill_words(d, {}, 2834)
        check("отметки нет, а сделки до заведения есть: отчёт не говорит «истории нет»",
              "не делался" not in w and "2834" in w, w)
        with open(os.path.join(d, T.REPEAT_BACKFILL), "w", encoding="utf-8") as f:
            json.dump({"picks": 7, "legs": 9, "before_hour": "2026-12-29-21"}, f)
        w = HJ.backfill_words(d, {}, 2834)
        check("отметка есть, манифест ещё без неё: числа переноса из отметки",
              "выборов 7" in w and "ног 9" in w and "2026-12-29-21" in w, w)
        import h24r_judge as RJ
        import h24rt_judge as TJ
        import inspect
        check("суды repeat и top-20 берут строку переноса той же функцией, не из манифеста",
              HJ.backfill_words is RJ.backfill_words
              and "backfill_words(own_dir" in inspect.getsource(RJ.main)
              and "J.backfill_words(own_dir" in inspect.getsource(TJ.main)
              and 'man.get("backfill")' not in inspect.getsource(RJ.main) + inspect.getsource(TJ.main))
        check("отметка битая — строка берётся из манифеста",
              "выборов 3" in _broken_mark_words(RJ, d))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_book_is_registered_and_wired():
    import books as BK
    import train as T
    rec = BK.by_key("h48b")
    check("книга в реестре: эхо, торгуемая, в меню, не снята, срок 48 ч",
          rec["dir"] == "model_h48b" and rec["echo"] and rec["traded"] and rec["in_menu"]
          and rec["horizon_h"] == BRR.HOLD_H and BK.removed("h48b") is None, str(rec))
    src = open(os.path.join(HERE, "train.py"), encoding="utf-8").read()
    i, j = src.index('BK.suffix("h24r")'), src.index('BK.suffix("h48b")')
    blk = src[j:j + 3200]
    check("в шаге книг она идёт после книги 24 ч, читает её каталог и пишет срок в манифест",
          i < j and "buy_repeat_cycle(bdir, book_dir(BASKET_H)," in blk and '"horizon_h": BRR.HOLD_H' in blk
          and "entry_hour(bdir, grid, j_last)" in blk, "")
    check("снятая книга входов не берёт: час входа — из реестра",
          T.entry_hour(os.path.basename(T.MODEL_DIR) + "_h48b", ["a", "b"], 1) == "b", "")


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
