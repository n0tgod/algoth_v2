#!/usr/bin/env python3
"""Проверки меры «шорты h24 с funding и стопом» на подставных путях."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h24_short_real as H                                    # noqa: E402


class FakePaths:
    def __init__(self, n_h):
        self.n_h = n_h
        self.row = {}
        self.close = np.full((4, n_h), np.nan, dtype=np.float32)
        self.high = np.full((4, n_h), np.nan, dtype=np.float32)

    def put(self, sym, i, closes, highs=None):
        self.row[sym] = i
        self.close[i, :len(closes)] = closes
        self.high[i, :len(closes)] = closes if highs is None else highs


T0 = H.BASE + 100 * 3600          # начало часа 100


def trade(sym, k_in, px=100.0, net=300.0, arm="gbm", lag=720):
    a = H.BASE + k_in * 3600
    return {"sym": sym, "arm": arm, "side": "short", "state": "закрыта", "opened_at": a,
            "decided_at": a + lag, "exit_ts": a + 24 * 3600, "closes_at": a + 24 * 3600,
            "fill_in": px, "net_bp": net, "fee_bp": 11.0}


def build():
    P = FakePaths(400)
    quiet = np.full(400, 100.0)
    P.put("QUIET", 0, quiet, quiet * 1.02)
    sq_c, sq_h = np.full(400, 100.0), np.full(400, 101.0)
    sq_c[110:] = 400.0                                      # сквиз +300 % в часе 110
    sq_h[110] = 420.0
    sq_h[111:] = 405.0
    P.put("SQZ", 1, sq_c, sq_h)
    pre_c, pre_h = np.full(400, 100.0), np.full(400, 100.0)
    pre_h[100] = 180.0                                      # всплеск В ЧАС ВХОДА до решения: не наш
    P.put("PRE", 2, pre_c, pre_h)
    return P


def fund_none(sym, a, b):
    return None


def test_squeeze_is_cut_and_quiet_is_untouched():
    P = build()
    tq, ts = trade("QUIET", 100), trade("SQZ", 100, net=-30000.0)
    v = H.variant([tq, ts], P, fund_none, stop=0.30)
    by = {r[6]: r for r in v["rows"]}
    assert by["QUIET"][1] == 300.0 and by["QUIET"][5] is False
    assert by["SQZ"][5] is True
    # худшая цена — максимум часа 420: −320 % − комиссия 0.11 % − стресс 0.30 %
    assert abs(by["SQZ"][1] - (-(420.0 / 100.0 - 1) * 1e4 - 11.0 - H.STRESS_EXIT_BP)) < 1e-6
    assert by["SQZ"][4] == H.BASE + 111 * 3600            # выход — конец часа срабатывания
    soft = {r[6]: r for r in H.variant([ts], P, fund_none, stop=0.30, bound="soft")["rows"]}
    assert abs(soft["SQZ"][1] - (-(130.0 * 1.01 / 100.0 - 1) * 1e4 - 11.0 - H.STRESS_EXIT_BP)) < 1e-6
    assert soft["SQZ"][1] > by["SQZ"][1]


def test_entry_hour_is_judged_by_close_only():
    P = build()
    v = H.variant([trade("PRE", 100)], P, fund_none, stop=0.30)
    assert v["rows"][0][5] is False, "максимум часа входа до решения не должен ронять стоп"


def test_identity_stop_gives_no_stop_numbers():
    P = build()
    tr = [trade("QUIET", 100 + k) for k in range(30)] + [trade("SQZ", 100, net=-30000.0)]
    a = H.summarize(H.variant(tr, P, fund_none, stop=None))
    b = H.summarize(H.variant(tr, P, fund_none, stop=H.IDENTITY_STOP))
    assert all(a[k] == b[k] for k in ("n", "usd", "worst_day", "max_dd", "wo_top3d"))


def test_funding_short_receives_positive_rate_and_gap_is_not_zero():
    a, b = T0, T0 + 24 * 3600
    tm = np.array([(T0 - 3600) * 1000, (T0 + 8 * 3600) * 1000, (T0 + 16 * 3600) * 1000,
                   (T0 + 24 * 3600) * 1000], dtype=np.int64)
    r = np.array([0.5, 0.0001, -0.0003, 0.9])
    got = H.funding_bp((tm, r), a, b)
    assert abs(got - (0.0001 - 0.0003) * 1e4) < 1e-9      # начисления в [вход, выход): два средних
    assert H.funding_bp((tm[:3], r[:3]), a, b) is None    # ряд кончился до выхода — не измерено
    assert H.funding_bp(None, a, b) is None


def test_pause_and_one_per_name_skip_trades():
    P = build()
    tr = [trade("SQZ", 100, net=-30000.0), trade("SQZ", 112, px=400.0), trade("QUIET", 100), trade("QUIET", 105)]
    c = H.variant(tr, P, fund_none, stop=0.30, pause=True)
    assert c["skipped"] == 1 and sum(1 for r in c["rows"] if r[6] == "SQZ") == 1
    # вход ДО стопа соседней сделки паузой не убирается: будущего пауза не знает
    early = [trade("SQZ", 100, net=-30000.0), trade("SQZ", 105, net=-30000.0), trade("SQZ", 112, px=400.0)]
    ce = H.variant(early, P, fund_none, stop=0.30, pause=True)
    assert ce["skipped"] == 1 and sum(1 for r in ce["rows"] if r[5]) == 2, ce["skipped"]
    d = H.variant(tr, P, fund_none, stop=0.30, one_per_name=True)
    assert d["skipped"] == 1 and sum(1 for r in d["rows"] if r[6] == "QUIET") == 1
    assert sum(1 for r in d["rows"] if r[6] == "SQZ") == 2  # после стопа имя свободно


def test_verdict_comes_from_numbers():
    P = build()
    rng = np.random.default_rng(3)
    good = [trade("QUIET", 100 + k, net=float(rng.normal(250, 400))) for k in range(0, 280, 1)]
    fund = lambda s, a, b: 0.0                              # noqa: E731
    res = H.run(good, P, {"QUIET": (np.array([0, 10**15], dtype=np.int64), np.array([0.0, 0.0]))}, {})
    assert res["identity_ok"] is True
    assert res["verdict"]["judged"] is True and res["verdict"]["criteria"]["sum_pos"] is True
    bad = H.run(good, P, {}, {})
    assert bad["verdict"]["judged"] is False and "funding" in bad["verdict"]["why"]
    text = H.report(res, {"computed_at": "x", "n": len(good), "first": "a", "last": "b"})
    assert "Вердикт по объявленным критериям" in text and "сошлась" in text


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except Exception as e:                           # noqa: BLE001
                fails += 1
                print("FAIL", name, type(e).__name__, e)
    sys.exit(1 if fails else 0)
