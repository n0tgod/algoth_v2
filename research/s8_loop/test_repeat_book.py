#!/usr/bin/env python3
"""Книга по повтору `h24r`: правило счёта и проход цикла.

Ответ известен заранее: CCC стоит в шортах обеих рук 6 часов подряд —
к седьмому часу это 12 прошлых выборов, и он проходит; DDD стоит только
у деревьев (6) — не проходит; EEE набрал 11 в прошлом и стоит в самом
часе решения — тот же час в счёт не идёт; FFF набрал 12, но раньше окна.
"""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import repeat_rule as RPT                                     # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def hour(k):
    import calendar
    import time
    return time.strftime("%Y-%m-%d-%H", time.gmtime(calendar.timegm((2026, 12, 20, 0, 0, 0)) + k * 3600))


def leg(sym):
    return {"sym": sym, "fwd": -40.0, "px": 100.0}


def source_picks():
    """Часы 0…6 — CCC у обеих рук, DDD у деревьев; EEE 11 раз (часы 1…5 обе руки + час 0 деревья);
    FFF 12 раз в часах −40…−35 (раньше окна); лонг AAA всюду."""
    out = []
    for k in range(-40, -34):
        for arm in ("gbm", "nn"):
            out.append({"arm": arm, "hour": hour(k), "long": [], "short": [leg("FFFUSDT")]})
    for k in range(0, 7):
        for arm in ("gbm", "nn"):
            sh = [leg("CCCUSDT")]
            if arm == "gbm":
                sh.append(leg("DDDUSDT"))
            if 1 <= k <= 5 or (k == 0 and arm == "gbm") or k == 6:
                sh.append(leg("EEEUSDT"))
            if k == 6:
                sh.append(leg("FFFUSDT"))
            out.append({"arm": arm, "hour": hour(k), "at_ts": RPT.hour_ts(hour(k)) + 3900.0,
                        "long": [leg("AAAUSDT")], "short": sh})
    return out


def test_rule_counts_only_the_past_within_the_window():
    pk = source_picks()
    idx = RPT.index(pk)
    check("CCC к часу 6: 12 прошлых выборов", RPT.count_at(idx, "CCCUSDT", hour(6)) == 12,
          str(RPT.count_at(idx, "CCCUSDT", hour(6))))
    check("CCC к часу 5: 10", RPT.count_at(idx, "CCCUSDT", hour(5)) == 10, "")
    check("тот же час в счёт не идёт (EEE = 11)", RPT.count_at(idx, "EEEUSDT", hour(6)) == 11,
          str(RPT.count_at(idx, "EEEUSDT", hour(6))))
    check("раньше окна не считается (FFF = 0)", RPT.count_at(idx, "FFFUSDT", hour(6)) == 0,
          str(RPT.count_at(idx, "FFFUSDT", hour(6))))
    check("лонги в счёт не идут", "AAAUSDT" not in idx, "")
    dup = pk + [dict(pk[-1])]                                 # перезапуск записал час дважды
    check("дубль (рука, час, имя) считается один раз",
          RPT.count_at(RPT.index(dup), "CCCUSDT", hour(7)) == RPT.count_at(idx, "CCCUSDT", hour(7)), "")
    check("проходят ровно имена с порогом", RPT.keep(pk, hour(6)) == {"CCCUSDT": 12}, str(RPT.keep(pk, hour(6))))
    check("негодный ярлык часа — пусто, а не падение", RPT.keep(pk, "мусор") == {}, "")


def test_cycle_writes_only_passing_shorts_forward():
    import train as T
    import trades as TR
    d = tempfile.mkdtemp()
    log = [].append
    src, dst = os.path.join(d, "model_h24"), os.path.join(d, "model_h24r")
    try:
        os.makedirs(src)
        with open(os.path.join(src, "picks.jsonl"), "w", encoding="utf-8") as f:
            for p in source_picks():
                f.write(json.dumps(p, ensure_ascii=False) + "\n")
        t6 = TR.hour_end(hour(6))
        with open(os.path.join(src, "review.jsonl"), "w", encoding="utf-8") as f:
            for arm in ("gbm", "nn"):
                rows = [{"sym": s, "side": sd, "expected": 40.0, "got": 12.0, "net": 1.0}
                        for s, sd in (("AAAUSDT", "long"), ("CCCUSDT", "short"), ("EEEUSDT", "short"))]
                f.write(json.dumps({"arm": arm, "hour": hour(6), "cost_bp": 11.0, "at_ts": t6 + 25 * 3600.0,
                                    "rows": rows}, ensure_ascii=False) + "\n")
                f.write(json.dumps({"arm": arm, "hour": hour(5), "cost_bp": 11.0, "at_ts": t6 + 24 * 3600.0,
                                    "rows": rows}, ensure_ascii=False) + "\n")
        T.repeat_echo_cycle(dst, src, hour(5), 24, log)
        check("час, где никто не прошёл, выбора не пишет",
              T._read_jsonl(os.path.join(dst, "picks.jsonl")) == [], "")
        T.repeat_echo_cycle(dst, src, hour(6), 24, log)
        pks = T._read_jsonl(os.path.join(dst, "picks.jsonl"))
        check("выборов два — по одному на руку; в прошлом порог не проходил никто",
              len(pks) == 2 and {p["hour"] for p in pks} == {hour(6)}, str([(p["arm"], p["hour"]) for p in pks]))
        check("в книге только CCC в шортах и ни одного лонга",
              all([g["sym"] for g in p["short"]] == ["CCCUSDT"] and p["long"] == [] for p in pks), str(pks))
        by = {p["arm"]: p for p in pks}
        check("счёт и число отфильтрованных — в записи",
              by["gbm"].get("repeat_kept") == [1, 4] and by["nn"].get("repeat_kept") == [1, 3]
              and all(p.get("repeat_n") == {"CCCUSDT": 12} for p in pks),
              str([(p.get("repeat_kept"), p.get("repeat_n")) for p in pks]))
        import short_guard_rule as SGR
        check("нога скопирована дословно и несёт жёсткий уровень",
              by["gbm"]["short"][0] == dict(leg("CCCUSDT"), cap_up=SGR.CAP_UP, cap_loss_bp=SGR.LOSS_BP),
              str(by["gbm"]["short"]))
        rvs = T._read_jsonl(os.path.join(dst, "review.jsonl"))
        check("разборы — только своего часа и только своих ног",
              len(rvs) == 2 and all(rv["hour"] == hour(6) and
                                    [(r["sym"], r["side"]) for r in rv["rows"]] == [("CCCUSDT", "short")]
                                    for rv in rvs), str(rvs))
        T.repeat_echo_cycle(dst, src, hour(6), 24, log)
        check("повтор не двоит", len(T._read_jsonl(os.path.join(dst, "picks.jsonl"))) == 2
              and len(T._read_jsonl(os.path.join(dst, "review.jsonl"))) == 2, "")
        check("счёт книги пересобран", os.path.exists(os.path.join(dst, "account_gbm.json")), "")
        tr = TR.build(T._read_jsonl(os.path.join(dst, "picks.jsonl")),
                      T._read_jsonl(os.path.join(dst, "review.jsonl")), now=t6 + 26 * 3600.0, hold_h=24)
        check("сделки книги — два шорта CCC, оба закрыты",
              len(tr) == 2 and all(t["state"] == "закрыта" and t["side"] == "short" and t["sym"] == "CCCUSDT"
                                   for t in tr), str([(t["sym"], t["side"], t["state"]) for t in tr]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_history_is_imported_once_by_the_same_rule_and_marked():
    """CCC проходит порог с часа 6; книгу заводят на часе 9 — часы 6…8 переносятся пересчётом."""
    import train as T
    import h24r_judge as J
    d = tempfile.mkdtemp()
    logs = []
    src, dst = os.path.join(d, "model_h24"), os.path.join(d, "model_h24r")
    try:
        os.makedirs(src)
        pk = source_picks()
        for k in range(7, 10):
            for arm in ("gbm", "nn"):
                pk.append({"arm": arm, "hour": hour(k), "at_ts": RPT.hour_ts(hour(k)) + 3900.0,
                           "long": [leg("AAAUSDT")], "short": [leg("CCCUSDT"), leg("GGGUSDT")]})
        with open(os.path.join(src, "picks.jsonl"), "w", encoding="utf-8") as f:
            for p in pk:
                f.write(json.dumps(p, ensure_ascii=False) + "\n")
        with open(os.path.join(src, "review.jsonl"), "w", encoding="utf-8") as f:
            for k in (6, 7):
                for arm in ("gbm", "nn"):
                    f.write(json.dumps({"arm": arm, "hour": hour(k), "cost_bp": 11.0,
                                        "at_ts": RPT.hour_ts(hour(k)) + 25 * 3600.0,
                                        "rows": [{"sym": "CCCUSDT", "side": "short", "expected": 40.0, "got": 12.0, "net": 1.0},
                                                 {"sym": "AAAUSDT", "side": "long", "expected": 40.0, "got": 12.0, "net": 1.0}]},
                                       ensure_ascii=False) + "\n")
        T.repeat_echo_cycle(dst, src, hour(9), 24, logs.append)
        own = T._read_jsonl(os.path.join(dst, "picks.jsonl"))
        got = [(p["hour"], p["arm"], bool(p.get("backfill"))) for p in own]
        want = [(hour(k), arm, k < 9) for k in (6, 7, 8, 9) for arm in ("gbm", "nn")]
        check("перенесены часы 6…8, час 9 записан живым, порядок по часам", got == want, str(got))
        check("в перенесённом — только прошедшие ноги и счёт",
              all([g["sym"] for g in p["short"]] == ["CCCUSDT"] and p["long"] == [] and p["repeat_n"]["CCCUSDT"] >= 12
                  for p in own), str([(p["hour"], p.get("repeat_n")) for p in own]))
        with open(os.path.join(dst, T.REPEAT_BACKFILL), encoding="utf-8") as f:
            info = json.load(f)
        check("отметка переноса несёт числа", (info["picks"], info["legs"], info["before_hour"]) == (6, 6, hour(9)), str(info))
        check("перенос назван в логе числом", any("выборов 6" in x for x in logs), str(logs))
        rvs = T._read_jsonl(os.path.join(dst, "review.jsonl"))
        check("разборы перенесённых часов скопированы по своим ногам",
              len(rvs) == 4 and all([(r["sym"], r["side"]) for r in rv["rows"]] == [("CCCUSDT", "short")] for rv in rvs), str(rvs))
        rc = J.rule_check(pk, own, RPT.hour_ts(hour(9)) + 3600.0)
        check("сверка: перенос не нарушил правило и не потерял живых ног",
              (rc["own_legs"], rc["below_min"], rc["longs"], rc["missed"]) == (8, 0, 0, 0), str(rc))
        T.repeat_echo_cycle(dst, src, hour(9), 24, logs.append)
        check("повторный проход историю не переносит дважды",
              len(T._read_jsonl(os.path.join(dst, "picks.jsonl"))) == 8
              and len(T._read_jsonl(os.path.join(dst, "review.jsonl"))) == 4, "")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_judge_verdict_comes_from_numbers_and_rule_check_counts():
    import h24r_judge as J
    good = {"n": 400, "usd": 900.0, "t_day": 2.6, "per_trade_pct": 2.2, "wo_top3_names": 300.0}
    base = {"n": 2000, "usd": 500.0, "t_day": 0.8, "per_trade_pct": 0.3}
    check("до срока суда вердикт — «рано»", J.judge(good, base, 12.0)[0].startswith("рано"), J.judge(good, base, 12.0)[0])
    check("все пять — подтверждена", "ПОДТВЕРЖДЕНА" in J.judge(good, base, 31.0)[0], J.judge(good, base, 31.0)[0])
    check("минус — закрыта", "ЗАКРЫТА" in J.judge(dict(good, usd=-5.0), base, 31.0)[0], "")
    check("не выше обычных шортов — закрыта", "ЗАКРЫТА" in J.judge(dict(good, per_trade_pct=0.2), base, 31.0)[0], "")
    weak = dict(good, t_day=1.2)
    check("плюс без значимости — одно продление", "продление до 60" in J.judge(weak, base, 31.0)[0], J.judge(weak, base, 31.0)[0])
    check("после продления — закрыта", "ЗАКРЫТА" in J.judge(weak, base, 61.0)[0], J.judge(weak, base, 61.0)[0])
    pk = source_picks()
    own_ok = [{"arm": a, "hour": hour(6), "long": [], "short": [leg("CCCUSDT")]} for a in ("gbm", "nn")]
    rc = J.rule_check(pk, own_ok, RPT.hour_ts(hour(6)) + 3600.0)
    check("чистая запись: ни нарушений, ни потерь",
          (rc["own_legs"], rc["below_min"], rc["longs"], rc["source_passing"], rc["missed"]) == (2, 0, 0, 2, 0), str(rc))
    own_bad = [{"arm": "gbm", "hour": hour(6), "long": [leg("AAAUSDT")], "short": [leg("EEEUSDT")]}]
    rc = J.rule_check(pk, own_bad, RPT.hour_ts(hour(6)) + 3600.0)
    check("нарушения видны числом: нога ниже порога, лонг, две потерянные",
          (rc["below_min"], rc["longs"], rc["missed"]) == (1, 1, 2), str(rc))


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
