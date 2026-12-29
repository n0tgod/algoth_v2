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
          f == dict(leg("AAAUSDT", "short"), fwd=40.0), str(f))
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
    finally:
        T.stamp_book = stamp_was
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
          "buy_repeat_cycle(" in block and "сведена: " in block and block.count("try:") == 3, str(len(block)))
    close, si, grid = world()
    d = tempfile.mkdtemp()
    was = T.MODEL_DIR
    logs = []
    try:
        T.MODEL_DIR = os.path.join(d, "model")
        write(T.book_dir(T.BASKET_H), source(K))
        ns = dict(vars(T))
        ns.update(log_=logs.append, man_b={"hedge": "включён", "trained_at": 1.0, "canary_ic": 0.03},
                  n_sections=3, syms=SYMS, grid=grid, j_last=K, mats={"mid_close": close}, si=si, book_root=None)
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
    finally:
        T.MODEL_DIR = was
        shutil.rmtree(d, ignore_errors=True)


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
