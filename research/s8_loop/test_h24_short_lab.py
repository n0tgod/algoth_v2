#!/usr/bin/env python3
"""Проверки перебора вариантов шортов h24: путь выхода, предел на имя, калибровочная пара."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h24_short_lab as L                                     # noqa: E402
import h24_short_real as HR                                   # noqa: E402

N_H = 24 * 150
H_SPLIT = HR.hour_ix(L.SPLIT)


def fake_mats(rng, n_alts=30, planted=False):
    M = L.Mats.__new__(L.Mats)
    names = [f"A{i}USDT" for i in range(n_alts)] + list(L.PROXY)
    M.n_h = N_H
    M.row = {n: i for i, n in enumerate(names)}
    M.m = {f: np.full((len(names), N_H), np.nan, dtype=np.float32) for f in L.FIELDS}
    for i in range(len(names)):
        # ставка живёт блоками по 72 ч; у подсаженного эффекта плохая ставка = рост цены дальше
        bad = np.repeat(rng.random(N_H // 72 + 1) < 0.3, 72)[:N_H]
        drift = np.where(bad, 0.0015, -0.0015) if (planted and i < n_alts) else 0.0
        c = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, N_H) + drift))
        M.m["mid_close"][i] = c
        M.m["mid_high"][i] = c * 1.01
        M.m["mid_low"][i] = c * 0.99
        M.m["buy"][i] = 1e5
        M.m["sell"][i] = 1e5
        M.m["spread_bp"][i] = 5.0
        M.m["oi_usd"][i] = 1e6
        M.m["liq_short"][i] = 0.0
        M.m["fr"][i] = np.where(bad, -0.01, 0.0001)
    M.first = {n: 0 for n in names}
    M.first_all = 0
    return M


def make_trades(M, rng):
    tr = []
    for k in range(30, N_H - 60, 2):
        sym = f"A{rng.integers(30)}USDT"
        T = HR.BASE + k * 3600
        i = M.row[sym]
        t = {"sym": sym, "arm": "gbm" if k % 4 else "nn", "side": "short", "state": "закрыта",
             "opened_at": T, "decided_at": T + 700, "exit_ts": T + 24 * 3600, "closes_at": T + 24 * 3600,
             "fill_in": float(M.m["mid_close"][i, k]), "fee_bp": 11.0, "slip_out_bp": 5.0,
             "rank": float(rng.integers(1, 30))}
        t["net_bp"] = L.path_exit(t, M, horizon=24)[0]       # книга и путь — одна цена
        tr.append(t)
    return tr


def series_factory():
    tm = np.arange(HR.BASE - 16 * 3600, HR.BASE + (N_H + 48) * 3600, 8 * 3600, dtype=np.int64) * 1000
    ser = (tm, np.zeros(len(tm)))
    return lambda sym: ser


def lab(planted, seed=5):
    rng = np.random.default_rng(seed)
    M = fake_mats(rng, planted=planted)
    tr = make_trades(M, rng)
    so = series_factory()
    feats = L.features(tr, M, so)
    return L.run(tr, [], M, lambda s, a, b: HR.funding_bp(so(s), a, b), feats, say=lambda *a: None), tr, M


def test_planted_funding_effect_is_found_and_confirmed_on_check():
    res, tr, _M = lab(True)
    assert res["combo"]["filters"], "подсаженный эффект не отобран"
    assert res["filters"][res["combo"]["filters"][0]]["group"] == "funding", res["combo"]
    v = res["verdict"]
    assert v["judged"] and v["holds"], (v, res["combo"])
    assert res["filters"]["fr_lt_m0625"]["check"]["per_trade_pct"] < 0 < res["filters"]["fr_ge0"]["check"]["per_trade_pct"]
    text = L.report(res, {"computed_at": "x", "n": len(tr)})
    assert "ПОДТВЕРЖДЕНО" in text and "Портрет входа" in text


def test_noise_is_not_confirmed():
    res, _tr, _M = lab(False)
    v = res["verdict"]
    assert not (v.get("judged") and v.get("holds")), (res["combo"], v)


def test_path_exit_horizon_take_and_close_stop():
    rng = np.random.default_rng(1)
    M = fake_mats(rng, n_alts=2)
    i = M.row["A0USDT"]
    c = np.full(N_H, 100.0, dtype=np.float32)
    M.m["mid_close"][i], M.m["mid_low"][i], M.m["mid_high"][i] = c.copy(), c.copy(), c.copy()
    T = HR.BASE + 100 * 3600
    t = {"sym": "A0USDT", "opened_at": T, "decided_at": T + 600, "fill_in": 100.0, "fee_bp": 11.0, "slip_out_bp": 5.0}
    M.m["mid_close"][i, 103] = 90.0                           # закрытие часа 103 = выход срока 4 ч
    net, end = L.path_exit(t, M, horizon=4)
    assert abs(net - (1000.0 - 16.0)) < 1e-3 and end == HR.BASE + 104 * 3600
    # тейк 5 %: касание уровня без прохода насквозь НЕ исполняет лимит
    M.m["mid_low"][i, 101] = 95.0
    assert L.path_exit(t, M, horizon=4, take=0.05)[1] == HR.BASE + 104 * 3600
    M.m["mid_low"][i, 101] = 95.0 * (1 - L.THRU) - 0.01
    net, end = L.path_exit(t, M, horizon=4, take=0.05)
    assert abs(net - (500.0 - 11.0)) < 1e-3 and end == HR.BASE + 102 * 3600
    # стоп по закрытию: максимум часа не роняет, закрытие роняет
    M.m["mid_high"][i, 101] = 200.0
    assert L.path_exit(t, M, horizon=4, stop_close=0.30)[1] == HR.BASE + 104 * 3600
    M.m["mid_close"][i, 102] = 140.0
    net, end = L.path_exit(t, M, horizon=4, stop_close=0.30)
    assert abs(net - (-4000.0 - 16.0 - L.STRESS_BP)) < 1e-3 and end == HR.BASE + 103 * 3600


def test_cap_knows_only_open_positions():
    T = HR.BASE + 100 * 3600
    tr = [{"sym": "X", "opened_at": T + k * 3600} for k in (0, 1, 30)]
    tab = L.Table(tr, [1.0, 1.0, 1.0], [0.0, 0.0, 0.0], [T + 24 * 3600, T + 25 * 3600, T + 54 * 3600])
    assert list(L.cap_mask(tab, 1)) == [True, False, True]
    assert list(L.cap_mask(tab, 2)) == [True, True, True]


def test_features_use_the_last_closed_hour_only():
    rng = np.random.default_rng(2)
    M = fake_mats(rng, n_alts=2)
    T = HR.BASE + 200 * 3600
    i = M.row["A0USDT"]
    t = {"sym": "A0USDT", "arm": "gbm", "opened_at": T, "decided_at": T + 600, "rank": 1}
    so = series_factory()
    f0 = L.features([t], M, so)[0]
    for fld in L.FIELDS:                                      # всё, что в час входа и позже, признаков не меняет
        M.m[fld][i, 200:] = 12345.0
    f1 = L.features([t], M, so)[0]
    assert f0 == f1, {k: (f0[k], f1[k]) for k in f0 if f0[k] != f1[k]}
    assert abs(f0["fr_h"] - float(M.m["fr"][i, 199]) / 8.0) < 1e-12


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except Exception as e:                           # noqa: BLE001
                fails += 1
                print("FAIL", name, type(e).__name__, str(e)[:400])
    sys.exit(1 if fails else 0)
