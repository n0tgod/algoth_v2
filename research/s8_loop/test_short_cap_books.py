#!/usr/bin/env python3
"""Проверки замера `short_cap_books.py`: выборки трёх книг, рост против шорта, вердикт словами."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import buy_repeat_cap as CAP                                  # noqa: E402
import buy_repeat_rule as BRR                                 # noqa: E402
import h24_short_real as HR                                   # noqa: E402
import short_cap_books as SC                                  # noqa: E402
from test_buy_repeat_cap import M, flat, trade                # noqa: E402

FAILS = []
BASE, HOUR = HR.BASE, HR.HOUR
NOW = BASE + 300 * HOUR


def check(name, ok, detail=""):
    print(("ok " if ok else "FAIL ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def test_declared_numbers():
    check("предел замера — то же число, что у книги `h48b` и её замера; срок 24 ч, повтор 12, топ-20, блок — сутки",
          SC.LIQ_UP == CAP.LIQ_UP == BRR.LOSS_CAP_UP == 0.95
          and (SC.HOLD_H, SC.REP_MIN, SC.TOP_PLACE, SC.BLOCK_DAYS, SC.COST_SHARE) == (24, 12, 20, 1, 0.95), "")


def test_entry_price():
    a = SC.as_entry({"sym": "A", "fill_in": 2.0, "px_live": 3.0})
    b = SC.as_entry({"sym": "A", "px_live": 3.0})
    c = SC.as_entry({"sym": "A", "entry_px": 4.0})
    check("записанное исполнение не трогается; без него — живая цена минус проскальзывание ПРОТИВ шорта",
          a["fill_in"] == 2.0 and b["fill_in"] == 3.0 * (1 - SC.G.SLIP / 1e4) < 3.0
          and c["fill_in"] == 4.0 * (1 - SC.G.SLIP / 1e4), f"{a['fill_in']} {b['fill_in']}")
    check("цены нет — входа нет, а не ноль", SC.as_entry({"sym": "A"})["fill_in"] is None, "")


def test_peak_up_reads_the_same_hours_as_the_cap():
    m = M({"UP": flat(0, 299, 1.0, {20: 1.2}, {10: 5.0, 15: 1.6, 40: 9.0}), "NONE": ({}, {})})
    t = trade("UP", 10)
    check("рост против шорта — максимум часов срока; час входа судится закрытием, часы после срока не идут",
          abs(SC.peak_up(t, m) - 0.6) < 1e-6, str(SC.peak_up(t, m)))
    check("на сроке 48 ч виден и час 40", abs(SC.peak_up(t, m, horizon=48) - 8.0) < 1e-6, str(SC.peak_up(t, m, horizon=48)))
    check("пути нет — рост не измерен", SC.peak_up(trade("NONE", 10), m) is None and SC.peak_up(trade("ZZZ", 10), m) is None, "")


def test_verdict_and_words():
    ok = {"usd": 100.0, "worst_block": -50.0}
    v = SC.verdict([(100.0, 96.0), (200.0, 200.0)], ok, {"usd": 120.0, "worst_block": -40.0}, 3)
    check("оба критерия — кандидат в правило, решает владелец",
          v["holds"] and not v["never_hit"] and "кандидат в правило книги, решает владелец" in SC.words(v), str(v))
    v = SC.verdict([(100.0, 94.0), (200.0, 200.0)], ok, {"usd": 120.0, "worst_block": -40.0}, 3)
    check("в одной половине осталось 94 % — К1 нет, вердикт «не выполнены»",
          not v["criteria"]["K1_cost"] and not v["holds"] and SC.words(v) == "критерии НЕ выполнены", str(v))
    v = SC.verdict([(-100.0, -101.0), (200.0, 200.0)], ok, ok, 2)
    check("убыточная половина: с пределом хуже — К1 нет", not v["criteria"]["K1_cost"], str(v))
    v = SC.verdict([(100.0, 100.0), (200.0, 200.0)], ok, {"usd": 99.0, "worst_block": -50.0}, 2)
    check("Σ с пределом ниже — К2 нет", not v["criteria"]["K2_tail"] and not v["holds"], str(v))
    v = SC.verdict([(100.0, 100.0), (200.0, 200.0)], ok, {"usd": 100.0, "worst_block": -51.0}, 2)
    check("худший день хуже — К2 нет", not v["criteria"]["K2_tail"], str(v))
    v = SC.verdict([(100.0, 100.0), (200.0, 200.0)], ok, dict(ok), 0)
    check("предел не сработал: критерии тождественны, и вердикт говорит это словами, а не «кандидат»",
          v["holds"] and v["never_hit"] and "ни разу не понадобилась" in SC.words(v) and "кандидат" not in SC.words(v), SC.words(v))
    v = SC.verdict([(None, 1.0), (1.0, 1.0)], ok, ok, 1)
    check("половина не измерена — К1 нет, а не «да» по умолчанию", not v["criteria"]["K1_cost"], str(v))


def test_three_books_on_one_path():
    """PUMP растёт в 4 раза на часах 30…60; шорты PUMP: два с повтором (один в топ-20), один без повтора."""
    paths = {"PUMP": flat(0, 299, 1.0, {k: 4.0 for k in range(30, 61)}), "CALM": flat(0, 299, 1.0),
             "DROP": flat(0, 299, 1.0, {k: 0.8 for k in range(100, 300)})}
    m = M(paths)
    tr, feats = [], []

    def add(sym, k, rep, place):
        tr.append(trade(sym, k))
        feats.append({"repeats": float(rep), "place": place})
    add("PUMP", 20, 14, 5)          # повтор, топ-20: предел
    add("PUMP", 22, 14, 80)         # повтор, не топ: предел
    add("PUMP", 24, 3, 5)           # без повтора: только в h24
    add("PUMP", 26, 14, None)       # повтор, место не измерено: в h24rt не идёт
    for k in range(70, 130, 3):
        add("CALM", k, 14, 5)
        add("DROP", k, 14, 30)
        add("CALM", k + 150, 2, 200)
    add("CALM", 290, 14, 5)         # срок не вышел: открыта
    was, split = SC.G.features, SC.LAB.SPLIT
    SC.G.features = lambda *a, **k: feats
    SC.LAB.SPLIT = BASE + 100 * HOUR          # половины окна делит час 100: сделки есть в обеих
    said = []
    try:
        res = SC.run(tr, m, None, lambda *a: 0.0, None, say=said.append, now=NOW)
        SC.LAB.SPLIT = BASE + 1000 * HOUR     # вторая половина пуста
        res1 = SC.run(tr, m, None, lambda *a: 0.0, None, say=lambda x: None, now=NOW)
    finally:
        SC.G.features, SC.LAB.SPLIT = was, split
    check("половина окна без сделок — К1 нет: не измерено не значит «да»",
          not res1["books"]["h24r"]["verdict"]["criteria"]["K1_cost"], str(res1["books"]["h24r"]["verdict"]))
    b = res["books"]
    check("три выборки: все шорты, повтор ≥ 12, повтор и топ-20",
          (b["h24"]["n"], b["h24r"]["n"], b["h24rt"]["n"]) == (65, 44, 22), str([b[k]["n"] for k in b]))
    check("предел сработал у четырёх, трёх и одной сделки PUMP",
          [b[k]["effect"]["with_open"]["n"] for k in ("h24", "h24r", "h24rt")] == [4, 3, 1],
          str([b[k]["effect"]["with_open"]["n"] for k in b]))
    check("место не измерено — в топ-20 не проходит и названо числом", res["place_unmeasured_in_repeat"] == 1, str(res["place_unmeasured_in_repeat"]))
    r = b["h24r"]
    check("худшая сделка без предела −300 %, с пределом ровно −100 %",
          r["rows"]["base"]["with_open"]["worst_trade_pct"] < -299 and r["rows"]["liq"]["with_open"]["worst_trade_pct"] == -100.0,
          f"{r['rows']['base']['with_open']['worst_trade_pct']} {r['rows']['liq']['with_open']['worst_trade_pct']}")
    check("монета события названа, цена страховки считается без неё и равна 100 %",
          r["top_name"] == "PUMP" and r["wo_top"]["base"]["all"]["usd"] == r["wo_top"]["liq"]["all"]["usd"]
          and r["wo_top"]["base"]["all"]["n"] == 40, str(r["top_name"]))
    check("открытая сделка в выборке сосчитана и названа", r["n_open"] == 1 and r["open_names"] == ["CALM"], str(r["n_open"]))
    check("рост против шорта: три сделки видели ≥ +200 %", r["peaks"]["2"] == 3 and r["peaks"]["0.95"] == 3 and r["peak_max_pct"] == 300.0,
          str(r["peaks"]))
    check("вердикт книги с событием — кандидат; ход прогона напечатан по книгам",
          r["verdict"]["holds"] and not r["verdict"]["never_hit"] and len(said) == 3 and "h24rt" in said[2], str(said))
    text = SC.report(res, {"computed_at": "2026-12-29 23:00"})
    check("отчёт: сводная строка по каждой книге и раздел «чего замер не говорит»",
          all(f"| {lab} | {b[k]['n']} |" in text for k, lab in SC.BOOKS) and "Чего замер НЕ говорит" in text
          and "`PUMP`" in text, text[:200])


def main():
    for f in (test_declared_numbers, test_entry_price, test_peak_up_reads_the_same_hours_as_the_cap,
              test_verdict_and_words, test_three_books_on_one_path):
        print(f.__name__)
        f()
    print(f"\nпровалов: {len(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
