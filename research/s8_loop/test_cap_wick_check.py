#!/usr/bin/env python3
"""Проверки `cap_wick_check.py`: час срабатывания по свечам, счёт выборки, вывод словами."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cap_wick_check as W                                    # noqa: E402
import h24_short_real as HR                                   # noqa: E402
from test_buy_repeat_cap import M, flat, trade                # noqa: E402

FAILS = []
BASE, HOUR = HR.BASE, HR.HOUR


def check(name, ok, detail=""):
    print(("ok " if ok else "FAIL ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def test_hit_hour():
    bars = {k: (1.0, 1.0) for k in range(10, 40)}
    check("ряд не дошёл до предела — None", W.hit_hour(bars, 1.0, 10, 33) is None, "")
    b = dict(bars); b[20] = (1.96, 1.0)
    check("максимум часа дошёл — этот час", W.hit_hour(b, 1.0, 10, 33) == 20, str(W.hit_hour(b, 1.0, 10, 33)))
    b = dict(bars); b[10] = (5.0, 1.0)
    check("максимум часа входа не судится", W.hit_hour(b, 1.0, 10, 33) is None, "")
    b = dict(bars); b[10] = (5.0, 2.0)
    check("закрытие часа входа выше предела — срабатывание", W.hit_hour(b, 1.0, 10, 33) == 10, "")
    b = dict(bars); b[34] = (9.0, 9.0)
    check("час после срока не судится", W.hit_hour(b, 1.0, 10, 33) is None, "")
    check("свечей в сроке нет — «нет», а не «не дошёл»", W.hit_hour({50: (9.0, 9.0)}, 1.0, 10, 33) == "нет", "")
    b = dict(bars); b[20] = (1.94, 1.0)
    check("порог — вход × 1.95, не ниже", W.hit_hour(b, 1.0, 10, 33) is None and W.LIQ_UP == 0.95, "")


def test_judge_and_tally():
    paths = {"WICK": flat(0, 299, 1.0, highs={20: 2.5}), "REAL": flat(0, 299, 1.0, {k: 3.0 for k in range(20, 300)}),
             "GONE": flat(0, 299, 1.0, highs={20: 2.5})}
    m = M(paths)
    calls = []

    def get(kind, sym, k0, k1):
        calls.append((kind, sym, k0, k1))
        if sym == "GONE":
            return {}
        if sym == "FAIL":
            return None
        px = {k: ((3.0, 3.0) if (sym == "REAL" and k >= 20) else (1.0, 1.0)) for k in range(k0, k1 + 1)}
        if sym == "WICK" and kind == "last":
            px[20] = (2.5, 1.0)                               # принт был, маркировка не двигалась
        return px
    trig = [(trade("WICK", 10), 24, -5.0, 20), (trade("WICK", 12), 24, -5.0, 20), (trade("REAL", 10), 24, -200.0, 20),
            (trade("GONE", 10), 24, 10.0, 20)]
    rows, drift = W.judge(trig, m, get=get, pause=0)
    by = [(r["sym"], r["mark"], r["last"]) for r in rows]
    check("фитиль: последняя цена дошла, маркировка нет; настоящий рост подтверждён обеими; без свечей — не измерено",
          by == [("WICK", "нет", "да"), ("WICK", "нет", "да"), ("REAL", "да", "да"), ("GONE", "не измерено", "не измерено")], str(by))
    check("рост по рядам назван числом: сводка +150 %, маркировка 0 %",
          rows[0]["own_up"] == 1.5 and rows[0]["mark_up"] == 0.0 and rows[0]["last_up"] == 1.5 and rows[2]["mark_up"] == 2.0, str(rows[0]))
    check("час срабатывания назван датой", rows[0]["hour"].endswith(" 20") and rows[0]["k"] == 20, rows[0]["hour"])
    check("расхождение закрытий собрано и равно нулю на согласованных рядах", len(drift) > 40 and max(drift) == 0.0, str(len(drift)))
    t = W.tally(rows, 1000.0)
    check("счёт: одно подтверждено, два нет, одно не измерено; по последней цене три",
          (t["n"], t["mark_yes"], t["mark_no"], t["unmeasured"], t["last_yes"]) == (4, 1, 2, 1, 3), str(t))
    check("деньги: по сводке списаны все четыре, по маркировке — одна; не измеренная отдельно",
          t["cap_own_usd"] == 1000.0 + (-95.0 - 95.0 + 100.0 - 110.0) and t["cap_mark_usd"] == 1100.0
          and t["cap_mark_worst_usd"] == 990.0 and t["share_mark"] == 1.1, str(t))
    check("вывод словами: смешано", W.words(t, True).startswith("смешано"), W.words(t, True))
    check("калибровка не прошла — проверке верить нельзя, что бы ни показал счёт", "верить нельзя" in W.words(t, False), "")
    wick = W.tally(rows[:2], 1000.0)
    real = W.tally(rows[2:3], 1000.0)
    unk = W.tally(rows[3:], 1000.0)
    check("только фитили — «фитили ряда»; только настоящие — «настоящие»; не измерено — вывода нет; пусто — срабатываний нет",
          "фитили ряда" in W.words(wick, True) and "настоящие" in W.words(real, True)
          and "вывода нет" in W.words(unk, True) and W.words(W.tally([], 1000.0), True) == "срабатываний нет", "")
    rows2, _ = W.judge([(trade("FAIL", 10), 24, 0.0, 20)], M({"FAIL": flat(0, 299, 1.0)}), get=get, pause=0)
    check("отказ сети — не измерено, а не «не подтверждено»", rows2[0]["mark"] == "не измерено", str(rows2[0]))
    n = len(calls)
    W.judge(trig[:2], m, get=get, pause=0)
    check("свечи берутся на срок сделки: 2 ряда на сделку", len(calls) - n == 4 and calls[0][2:] == (10, 34), str(calls[0]))
    res = {"align": {"median": 0.001, "n": 100, "ok": True},
           "samples": {k: {"n_sample": 500, "rows": rows, "tally": t} for k, _l, _h in W.SAMPLES}}
    text = W.report(res, {"computed_at": "2026-12-29 23:30"})
    check("отчёт: калибровка, счёт и деньги трёх прочтений по каждой выборке",
          "прошла." in text and "| 500 | 4 | **1** | 2 | 1 | 3 |" in text and "**+1 100 $**" in text and "| WICK | 2 | 0 |" in text, text[:300])
    res["align"] = {"median": 0.2, "n": 100, "ok": False}
    check("отчёт кричит о сдвиге часов", "НЕ ПРОШЛА" in W.report(res, {"computed_at": "x"}), "")


def main():
    for f in (test_hit_hour, test_judge_and_tally):
        print(f.__name__)
        f()
    print(f"\nпровалов: {len(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
