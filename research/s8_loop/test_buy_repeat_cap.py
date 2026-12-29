#!/usr/bin/env python3
"""Проверки замера предела убытка `buy_repeat_cap.py`: путь, предел, открытые, вердикт."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import buy_repeat_cap as CAP                                  # noqa: E402
import h24_short_lab as LAB                                   # noqa: E402
import h24_short_real as HR                                   # noqa: E402

FAILS = []
BASE, HOUR = HR.BASE, HR.HOUR
N_H = 400
NOW = BASE + 300 * HOUR           # «сейчас»: идёт час 300, последний закрытый — 299


def check(name, ok, detail=""):
    print(("ok " if ok else "FAIL ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


class M:
    """Подставные матрицы: одно имя на строку, цены задаёт тест."""

    def __init__(self, paths):
        self.n_h = N_H
        self.row = {s: i for i, s in enumerate(paths)}
        self.m = {f: np.full((len(paths), N_H), np.nan, dtype=np.float32) for f in ("mid_close", "mid_high", "mid_low")}
        for s, (close, high) in paths.items():
            i = self.row[s]
            for k, c in close.items():
                self.m["mid_close"][i, k] = c
                self.m["mid_high"][i, k] = high.get(k, c)
                self.m["mid_low"][i, k] = c


def trade(sym, k, px=1.0):
    """Шорт, решённый на 17-й минуте часа k; сделка «открыта» с начала часа k + 1."""
    return {"sym": sym, "opened_at": BASE + (k + 1) * HOUR, "decided_at": BASE + k * HOUR + 1020.0,
            "fill_in": px, "px_live": px, "side": "short"}


def flat(k0, k1, px, bumps=None, highs=None):
    close = {k: px for k in range(k0, k1 + 1)}
    close.update(bumps or {})
    return close, dict(highs or {})


def test_plain_walk_matches_the_lab_path():
    paths = {"AAA": flat(0, 299, 1.0, {58: 0.9}), "BBB": flat(0, 299, 1.0, {58: 1.7, 30: 1.4}),
             "HOLE": ({k: 1.0 for k in range(0, 299) if k != 58}, {})}
    m = M(paths)
    for sym in paths:
        t = trade(sym, 10)
        a = LAB.path_exit(t, m, horizon=48, short=True)
        b = CAP.walk(t, m, horizon=48, now=NOW)
        check(f"без предела и стопа путь {sym} равен пути лаборатории бит в бит",
              (a is None and b is None) or (a is not None and b is not None and a[0] == b[0] and a[1] == b[1]
                                            and b[2] == CAP.WHY_TERM), f"{a} против {b}")
        a = LAB.path_exit(t, m, horizon=48, stop_close=0.3, short=True)
        b = CAP.walk(t, m, horizon=48, stop_close=0.3, now=NOW)
        check(f"стоп по закрытию часа у {sym} равен стопу лаборатории",
              (a is None and b is None) or (a is not None and b is not None and a[0] == b[0] and a[1] == b[1]),
              f"{a} против {b}")
    b = CAP.walk(trade("BBB", 10), m, horizon=48, stop_close=0.3, now=NOW)
    check("стоп сработал на часе 30 и назван стопом", b[2] == CAP.WHY_STOP and b[1] == BASE + 31 * HOUR, str(b))


def test_cap_takes_the_whole_margin_and_no_more():
    paths = {"UP": flat(0, 299, 1.0, {k: 7.5 for k in range(40, 300)}, {35: 1.96}),       # фитиль до 1.96 на часе 35
             "NEAR": flat(0, 299, 1.0, highs={35: 1.94}),                                   # не дошла до порога
             "WICK0": flat(0, 299, 1.0, highs={10: 5.0}),                                   # фитиль в час ВХОДА
             "CLOSE0": flat(0, 299, 1.0, {10: 2.2, 11: 1.0}),                               # закрытие часа входа выше порога
             "BACK": flat(0, 299, 1.0, {58: 0.5}, {35: 2.5})}                               # фитиль, потом падение вдвое
    m = M(paths)
    r = CAP.walk(trade("UP", 10), m, liq=CAP.LIQ_UP, now=NOW)
    check("предел: убыток ровно вся маржа, выход в час фитиля, а не в час роста в 7.5 раза",
          r == (-1e4, BASE + 36 * HOUR, CAP.WHY_LIQ), str(r))
    r0 = CAP.walk(trade("UP", 10), m, now=NOW)
    check("без предела та же сделка стоит шесть с половиной марж", r0[0] < -6.4e4 and r0[2] == CAP.WHY_TERM, str(r0))
    r = CAP.walk(trade("NEAR", 10), m, liq=CAP.LIQ_UP, now=NOW)
    check("максимум ниже порога предел не трогает", r[2] == CAP.WHY_TERM and abs(r[0]) < 100, str(r))
    r = CAP.walk(trade("WICK0", 10), m, liq=CAP.LIQ_UP, now=NOW)
    check("максимум часа входа не судится: он включает время до входа", r[2] == CAP.WHY_TERM, str(r))
    r = CAP.walk(trade("CLOSE0", 10), m, liq=CAP.LIQ_UP, now=NOW)
    check("закрытие часа входа выше порога — предел", r[2] == CAP.WHY_LIQ and r[1] == BASE + 11 * HOUR, str(r))
    r, r0 = CAP.walk(trade("BACK", 10), m, liq=CAP.LIQ_UP, now=NOW), CAP.walk(trade("BACK", 10), m, now=NOW)
    check("предел во вред виден: фитиль закрыл сделку, которая кончилась бы в плюс 50 %",
          r[0] == -1e4 and r0[0] > 4900, f"{r} против {r0}")


def test_open_trade_is_marked_only_when_asked():
    paths = {"LIVE": flat(0, 299, 1.0, {k: 3.0 for k in range(290, 300)})}
    m = M(paths)
    t = trade("LIVE", 280)                                    # срок выходит на часе 328 > 299
    check("сделка, чей срок не вышел, без спроса не измерена", CAP.walk(t, m, now=NOW) is None)
    r = CAP.walk(t, m, open_ok=True, now=NOW)
    check("по спросу она отмечена по последнему закрытию часа и названа открытой",
          r is not None and r[2] == CAP.WHY_OPEN and r[1] == BASE + 300 * HOUR and abs(r[0] - (-2e4 - 18.0)) < 1e-3, str(r))
    r = CAP.walk(t, m, open_ok=True, liq=CAP.LIQ_UP, now=NOW)
    check("предел на открытой сделке срабатывает в свой час", r == (-1e4, BASE + 291 * HOUR, CAP.WHY_LIQ), str(r))
    old = trade("LIVE", 100)
    check("закрытая по сроку сделка открытой не названа и при спросе",
          CAP.walk(old, m, open_ok=True, now=NOW)[2] == CAP.WHY_TERM)


def test_table_and_effect():
    paths = {"UP": flat(0, 299, 1.0, {k: 7.5 for k in range(40, 300)}, {35: 1.96}),
             "BACK": flat(0, 299, 1.0, {58: 0.5}, {35: 2.5}), "CALM": flat(0, 299, 1.0, {58: 0.9})}
    m = M(paths)
    trades = [trade(s, 10) for s in ("UP", "BACK", "CALM")] * 2
    fund = lambda s, a, b: 5.0                                # noqa: E731
    base, bw = CAP.table(trades, m, fund, now=NOW, open_ok=True)
    liq, lw = CAP.table(trades, m, fund, now=NOW, open_ok=True, liq=CAP.LIQ_UP)
    check("у сработавшего предела funding внутри −100 %: итог ровно вся маржа",
          liq.tot[0] == -1e4 and liq.fund[0] == 0.0 and base.fund[0] == 5.0, f"{liq.tot[0]} {liq.fund[0]}")
    sel = np.ones(len(trades), dtype=bool)
    e = CAP.effect(base, liq, lw, sel)
    check("срабатываний четыре, во вред два, монета события — UP",
          e["n"] == 4 and e["hurt_n"] == 2 and e["top"] == "UP" and e["hurt_usd"] < -290 and e["gain"] > 0, str(e))
    c = CAP.cell(base, sel)
    check("ячейка: худшая сделка и худший блок — та же UP без предела",
          c["n"] == 6 and c["worst_trade_pct"] < -640 and c["worst_block"] < 0, str(c))


def test_verdict_comes_from_numbers():
    bo, lo = {"usd": 100.0, "worst_block": -900.0}, {"usd": 500.0, "worst_block": -300.0}
    check("оба критерия: предел оставил 96 % и 100 % дохода, хвост лучше",
          CAP.verdict([(1000.0, 960.0), (500.0, 500.0)], bo, lo) == {"criteria": {"K1_cost": True, "K2_tail": True}, "holds": True})
    check("К1 падает, когда в одной половине осталось 94 %",
          CAP.verdict([(1000.0, 940.0), (500.0, 500.0)], bo, lo)["criteria"]["K1_cost"] is False)
    check("К1 при убыточной половине: с пределом не хуже — да, хуже — нет",
          CAP.verdict([(-100.0, -100.0), (500.0, 500.0)], bo, lo)["criteria"]["K1_cost"] is True
          and CAP.verdict([(-100.0, -120.0), (500.0, 500.0)], bo, lo)["criteria"]["K1_cost"] is False)
    check("К1 без числа не засчитан", CAP.verdict([(None, None), (500.0, 500.0)], bo, lo)["criteria"]["K1_cost"] is False)
    check("К2 падает, когда худший блок не стал лучше",
          CAP.verdict([(1.0, 1.0)], bo, {"usd": 500.0, "worst_block": -900.0})["criteria"]["K2_tail"] is False)
    check("К2 падает, когда Σ с пределом не выше",
          CAP.verdict([(1.0, 1.0)], bo, {"usd": 100.0, "worst_block": -300.0})["holds"] is False)


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            print(name)
            fn()
    print("все проверки прошли" if not FAILS else f"провалов: {len(FAILS)} {FAILS}")
    sys.exit(1 if FAILS else 0)
