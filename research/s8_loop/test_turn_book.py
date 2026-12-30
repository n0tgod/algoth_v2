#!/usr/bin/env python3
"""Книга по обороту `h24rt`: правило места и проход цикла.

Ответ известен заранее. Монет 25: T01 самая оборотная, T25 — наименее;
оборот постоянный, кроме подсаженных случаев:
  * T21 в ЧАС СИГНАЛА торгуется больше всех — место считается строго до
    часа сигнала, и нога остаётся 21-й, то есть не проходит;
  * S01 — не-крипто с оборотом выше всех: в счёт мест не идёт;
  * NEW записана только 5 часов — оборот не измерен, нога не проходит.
"""
import calendar
import json
import os
import shutil
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import repeat_rule as RPT                                     # noqa: E402
import turn_rule as TRN                                       # noqa: E402
import h24_short_real as HR                                   # noqa: E402

FAILS = []
N_H = 80
SIG = 60                      # номер часа сигнала в сетке


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def hour(k):
    """Сетка начинается в начале отсчёта замера: колонка сетки = `HR.hour_ix`."""
    return time.strftime("%Y-%m-%d-%H", time.gmtime(HR.BASE + k * 3600))


def world():
    """(mats, syms, grid, не-крипто): 25 монет по убыванию оборота, акция и новичок."""
    syms = [f"T{j:02d}USDT" for j in range(1, 26)] + ["S01USDT", "NEWUSDT"]
    buy = np.full((len(syms), N_H), np.nan)
    sell = np.full((len(syms), N_H), np.nan)
    for i in range(25):
        buy[i, :] = 1000.0 * (26 - i)
        sell[i, :] = 500.0 * (26 - i)
    buy[20, SIG] = 9e9                       # T21: всплеск в самом часе сигнала
    sell[20, SIG] = 9e9
    buy[25, :], sell[25, :] = 5e7, 5e7       # акция: оборот выше всех
    buy[26, SIG - 5:], sell[26, SIG - 5:] = 7e7, 7e7      # новичок: 5 часов записи
    grid = [hour(k) for k in range(N_H)]
    return {"buy": buy, "sell": sell}, syms, grid, {"S01USDT"}


def leg(sym):
    return {"sym": sym, "fwd": -40.0, "px": 100.0}


def test_rule_ranks_by_turnover_strictly_before_the_signal_hour():
    mats, syms, grid, nc = world()
    t24 = TRN.turn24(mats["buy"], mats["sell"])
    crypto = TRN.crypto_mask(syms, nc)
    check("оборот за 24 ч — сумма покупок и продаж окна", t24[0, 40] == 24 * 1500.0 * 26, str(t24[0, 40]))
    check("меньше 12 записанных часов — не измерено",
          np.isnan(t24[0, 10]) and not np.isnan(t24[0, 11]) and np.isnan(t24[26, SIG - 1]), str(t24[0, 9:13]))
    check("место по убыванию оборота: T01 первая, T20 двадцатая",
          TRN.rank_before(t24, crypto, 0, SIG) == 1 and TRN.rank_before(t24, crypto, 19, SIG) == 20, "")
    check("всплеск в самом часе сигнала места не меняет: T21 — 21-я",
          TRN.rank_before(t24, crypto, 20, SIG) == 21 and TRN.rank_col(t24, crypto, 20, SIG) == 1,
          f"{TRN.rank_before(t24, crypto, 20, SIG)} {TRN.rank_col(t24, crypto, 20, SIG)}")
    check("час ПОСЛЕ всплеска его уже видит", TRN.rank_before(t24, crypto, 20, SIG + 1) == 1, "")
    check("не-крипто в счёт мест не идёт: с акцией T01 была бы второй",
          TRN.rank_before(t24, TRN.crypto_mask(syms, set()), 0, SIG) == 2, "")
    check("оборот не измерен — места нет, нога не проходит",
          TRN.rank_before(t24, crypto, 26, SIG) is None and TRN.passes(None) is False, "")
    check("имени нет в записи или час вне сетки — места нет",
          TRN.rank_before(t24, crypto, None, SIG) is None and TRN.rank_before(t24, crypto, 0, 0) is None
          and TRN.rank_before(t24, crypto, 0, N_H + 5) is None, "")
    check("порог — включительно", TRN.passes(TRN.TOP) and not TRN.passes(TRN.TOP + 1) and TRN.TOP == 20, "")


def test_cycle_and_measurement_agree_on_the_hour():
    """Цикл считает место по своей сетке, замер — по часам от начала отсчёта: час обязан совпасть."""
    import train as T
    import turn_rank_test as TRT
    mats, syms, grid, nc = world()
    rank_of = T.turn_rank_of(mats, syms, grid, non_crypto=nc)

    class M:
        row = {s: i for i, s in enumerate(syms)}

    class X:
        turn24 = TRN.turn24(mats["buy"], mats["sell"])
        crypto = TRN.crypto_mask(syms, nc)
    same = all(rank_of(s, hour(k)) == TRT.rank_before(X, M, s, hour(k))
               for s in syms for k in (11, 12, 30, SIG, SIG + 1, N_H - 1))
    check("место у цикла и у замера одно и то же на всех именах и часах", same, "")
    check("в цикле T21 в час сигнала — 21-я, часом позже — первая",
          rank_of("T21USDT", hour(SIG)) == 21 and rank_of("T21USDT", hour(SIG + 1)) == 1,
          f"{rank_of('T21USDT', hour(SIG))} {rank_of('T21USDT', hour(SIG + 1))}")
    check("час вне сетки и чужое имя — места нет",
          rank_of("T01USDT", "2031-01-01-00") is None and rank_of("ZZZUSDT", hour(SIG)) is None, "")
    try:
        T.turn_rank_of({"sell": mats["sell"]}, syms, grid, non_crypto=nc)
        raised = False
    except KeyError:
        raised = True
    check("сводка без поля оборота — отказ, а не пустая книга", raised, "")


def source(k_live):
    """Выборы книги по повтору: часы SIG-2…k_live у обеих рук; история источника несёт метку пересчёта."""
    out = []
    for k in range(SIG - 2, k_live + 1):
        for arm in ("gbm", "nn"):
            sh = [leg("T03USDT"), leg("T20USDT"), leg("T21USDT"), leg("NEWUSDT")]
            if arm == "nn":
                sh = [leg("T21USDT"), leg("T25USDT")] if k == SIG - 1 else [leg("T03USDT"), leg("T22USDT")]
            p = {"arm": arm, "hour": hour(k), "at_ts": RPT.hour_ts(hour(k)) + 3900.0, "long": [], "short": sh,
                 "repeat_kept": [len(sh), 9], "repeat_n": {g["sym"]: 14 for g in sh}}
            if k < k_live:
                p["backfill"] = True
            out.append(p)
    return out


def write(mdir, picks, revs):
    os.makedirs(mdir, exist_ok=True)
    for fn, rows in (("picks.jsonl", picks), ("review.jsonl", revs)):
        with open(os.path.join(mdir, fn), "w", encoding="utf-8") as f:
            for x in rows:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")


def test_cycle_imports_history_once_and_writes_only_top_names():
    import train as T
    import trades as TR
    import h24rt_judge as J
    mats, syms, grid, nc = world()
    rank_of = T.turn_rank_of(mats, syms, grid, non_crypto=nc)
    d = tempfile.mkdtemp()
    logs = []
    src, dst = os.path.join(d, "model_h24r"), os.path.join(d, "model_h24rt")
    try:
        pk = source(SIG)
        revs = [{"arm": arm, "hour": hour(k), "cost_bp": 11.0, "at_ts": RPT.hour_ts(hour(k)) + 25 * 3600.0,
                 "rows": [{"sym": g["sym"], "side": "short", "expected": 40.0, "got": 12.0, "net": 1.0}
                          for g in p["short"]]}
                for p in pk for arm, k in [(p["arm"], int((RPT.hour_ts(p["hour"]) - HR.BASE) // 3600))]]
        write(src, pk, revs)
        T.turn_echo_cycle(dst, src, hour(SIG), 24, logs.append, rank_of)
        own = T._read_jsonl(os.path.join(dst, "picks.jsonl"))
        got = [(p["hour"], p["arm"], bool(p.get("backfill")), [g["sym"] for g in p["short"]]) for p in own]
        want = [(hour(SIG - 2), "gbm", True, ["T03USDT", "T20USDT"]), (hour(SIG - 2), "nn", True, ["T03USDT"]),
                (hour(SIG - 1), "gbm", True, ["T03USDT", "T20USDT"]),
                (hour(SIG), "gbm", False, ["T03USDT", "T20USDT"]), (hour(SIG), "nn", False, ["T03USDT"])]
        check("история перенесена с меткой, живой час — без неё; час без прошедших ног не записан",
              got == want, str(got))
        by = {(p["hour"], p["arm"]): p for p in own}
        live = by[(hour(SIG), "gbm")]
        check("место и число отфильтрованных — в записи",
              live.get("turn_kept") == [2, 4] and live.get("turn_rank") == {"T03USDT": 3, "T20USDT": 20},
              str((live.get("turn_kept"), live.get("turn_rank"))))
        import short_guard_rule as SGR
        check("нога скопирована дословно с жёстким уровнем, счёт повтора источника сохранён, лонгов нет",
              live["short"][0] == dict(leg("T03USDT"), cap_up=SGR.CAP_UP, cap_loss_bp=SGR.LOSS_BP)
              and live["repeat_n"]["T03USDT"] == 14
              and all(p["long"] == [] for p in own), str(live))
        marked = dict(pk[-2], backfill=True)                  # выбор источника с меткой его пересчёта
        cp = T._turn_pick(marked, rank_of)
        check("метку пересчёта источника выбор книги не наследует: её ставит только свой перенос",
              cp is not None and "backfill" not in cp and marked.get("backfill") is True, str(cp))
        check("всплеск в часе сигнала, не-измеренный оборот и 21-е место в книгу не попали",
              not any(g["sym"] in ("T21USDT", "NEWUSDT", "T22USDT", "T25USDT") for p in own for g in p["short"]), "")
        with open(os.path.join(dst, T.REPEAT_BACKFILL), encoding="utf-8") as f:
            info = json.load(f)
        check("отметка переноса несёт числа", (info["picks"], info["legs"], info["before_hour"]) == (3, 5, hour(SIG)),
              str(info))
        check("перенос назван в логе числом и своим именем",
              any("книга по обороту" in x and "выборов 3" in x for x in logs), str(logs))
        rvs = T._read_jsonl(os.path.join(dst, "review.jsonl"))
        check("разборы — только своих часов и только своих ног",
              len(rvs) == 5 and all({r["sym"] for r in rv["rows"]} <= {"T03USDT", "T20USDT"} for rv in rvs), str(rvs))
        T.turn_echo_cycle(dst, src, hour(SIG), 24, logs.append, rank_of)
        check("повторный проход ничего не двоит",
              len(T._read_jsonl(os.path.join(dst, "picks.jsonl"))) == 5
              and len(T._read_jsonl(os.path.join(dst, "review.jsonl"))) == 5, "")
        check("счёт книги пересобран", os.path.exists(os.path.join(dst, "account_gbm.json")), "")
        # следующий час: T21 после всплеска — первая и теперь проходит
        pk2 = source(SIG + 1)
        write(src, pk2, revs)
        T.turn_echo_cycle(dst, src, hour(SIG + 1), 24, logs.append, rank_of)
        own2 = T._read_jsonl(os.path.join(dst, "picks.jsonl"))
        nxt = [p for p in own2 if p["hour"] == hour(SIG + 1) and p["arm"] == "gbm"]
        check("часом позже всплеск уже в окне: T21 взята, T20 вытеснена на 21-е место",
              len(nxt) == 1 and [g["sym"] for g in nxt[0]["short"]] == ["T03USDT", "T21USDT"]
              and not nxt[0].get("backfill"), str(nxt))
        tr = TR.build(own2, T._read_jsonl(os.path.join(dst, "review.jsonl")),
                      now=RPT.hour_ts(hour(SIG)) + 40 * 3600.0, hold_h=24)
        check("сделки книги — только шорты", len(tr) == 11 and all(t["side"] == "short" for t in tr),
              str(len(tr)))
        rc = J.rule_check(pk2, own2, RPT.hour_ts(hour(SIG)) + 3600.0, rank_of)
        check("сверка суда: вне топа 0, чужих 0, лонгов 0, потерянных 0, место совпадает",
              (rc["own_legs"], rc["over_top"], rc["not_in_source"], rc["longs"], rc["missed"], rc["rank_differs"])
              == (11, 0, 0, 0, 0, 0), str(rc))
        bad = own2 + [{"arm": "gbm", "hour": hour(SIG + 2), "long": [leg("T01USDT")],
                       "short": [leg("T22USDT"), leg("T01USDT")], "turn_rank": {"T22USDT": 5, "T01USDT": 2}}]
        rc = J.rule_check(pk2, bad[2:], RPT.hour_ts(hour(SIG - 2)) + 3600.0, rank_of)
        check("нарушения видны числом: нога вне топа, две чужие, лонг, потерянные ноги, место не то",
              (rc["over_top"], rc["not_in_source"], rc["longs"], rc["rank_differs"]) == (1, 2, 1, 1)
              and rc["missed"] == 3, str(rc))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_court_uses_the_same_verdict_with_its_own_floor():
    import h24r_judge as JR
    import h24rt_judge as J
    own = {"n": 200, "usd": 900.0, "t_day": 2.6, "per_trade_pct": 5.0, "wo_top3_names": 300.0}
    base = {"n": 500, "usd": 800.0, "t_day": 2.1, "per_trade_pct": 2.5}
    v, c = JR.judge(own, base, 31.0, min_trades=J.MIN_TRADES, base_name=J.BASE_NAME, base_words=J.BASE_NAME)
    check("200 сделок хватает суду книги по обороту и не хватает суду `h24r`",
          "ПОДТВЕРЖДЕНА" in v and c["С1 сделок"] is True and JR.judge(own, base, 31.0)[1]["С1 сделок"] is False, v)
    check("четвёртый критерий назван своей базой", "С4 выше книги по повтору" in c, str(list(c)))
    v2, _ = JR.judge(dict(own, per_trade_pct=2.0), base, 31.0, min_trades=J.MIN_TRADES, base_name=J.BASE_NAME,
                     base_words=J.BASE_NAME)
    check("не выше книги по повтору — закрыта, и сказано чем", "ЗАКРЫТА" in v2 and "книги по повтору" in v2, v2)
    check("до срока — «рано»", JR.judge(own, base, 3.0, min_trades=J.MIN_TRADES)[0].startswith("рано"), "")
    check("порог сделок объявлен: 150", J.MIN_TRADES == 150, str(J.MIN_TRADES))


def test_book_is_registered_and_wired():
    import books as BK
    import train as T
    rec = BK.by_key("h24rt")
    check("книга в реестре: эхо, торгуемая, в меню, не снята",
          rec["dir"] == "model_h24rt" and rec["echo"] and rec["traded"] and rec["in_menu"]
          and BK.removed("h24rt") is None, str(rec))
    src = open(os.path.join(HERE, "train.py"), encoding="utf-8").read()
    i, j = src.index('BK.suffix("h24r")'), src.index('BK.suffix("h24rt")')
    check("в шаге книг она идёт ПОСЛЕ книги по повтору и читает её каталог",
          i < j and "turn_echo_cycle(tdir, rdir," in src[j:j + 3000], "")
    check("источник правила — книга по повтору", TRN.SOURCE_KEY == "h24r" and callable(T.turn_echo_cycle), "")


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
