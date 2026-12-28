#!/usr/bin/env python3
"""Проверки убивающей меры повтора: счёт не видит будущего, эпизоды, вердикт из чисел."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h24_short_repeat as R                                  # noqa: E402
import h24_short_real as HR                                   # noqa: E402

T0 = HR.BASE + 50 * 86400


def tr(sym, h, arm="gbm", net=100.0, state="закрыта"):
    T = T0 + h * 3600
    return {"sym": sym, "arm": arm, "side": "short", "state": state, "opened_at": T, "decided_at": T + 600,
            "exit_ts": T + 86400, "closes_at": T + 86400, "fill_in": 1.0, "net_bp": net}


def test_count_is_strictly_before_and_windowed():
    closed = [tr("X", 0), tr("X", 1, arm="nn"), tr("X", 1), tr("X", 30), tr("Y", 1)]
    allr = closed + [tr("X", 0.5, state="без исхода")]
    f = R.enrich(closed, allr)
    assert [x["rep"] for x in f] == [0, 1, 1, 0, 0], [x["rep"] for x in f]      # тот же час и будущее не считаются; 30 ч — окно ушло
    assert [x["rep_all"] for x in f] == [0, 2, 2, 0, 0], [x["rep_all"] for x in f]
    assert [x["rep_own"] for x in f] == [0, 0, 1, 0, 0], [x["rep_own"] for x in f]
    assert f[0]["episode"] == f[2]["episode"] != f[3]["episode"]                 # разрыв > 24 ч — новый эпизод


def book(rng, n_names, effect, concentrated=False):
    closed = []
    for i in range(n_names):
        for part in (0, 70):                                  # эпизод в каждой половине окна
            for h in range(30):
                late = h >= 12
                net = (effect if late else -effect) + float(rng.normal(0, 300))
                if concentrated and i > 2:
                    net = float(rng.normal(-50, 300))
                closed.append(tr(f"N{i}", part * 24 + i * 3 + h, arm="gbm" if h % 2 else "nn", net=net))
    return closed


def test_planted_repeat_effect_survives_and_noise_or_concentration_is_killed():
    rng = np.random.default_rng(3)
    nofund = lambda s, a, b: 0.0                               # noqa: E731
    closed = book(rng, 40, 400.0)
    res = R.run(closed, closed, nofund)
    assert res["alive"], res["kill"]
    assert "ВЫЖИЛ" in R.report(res, {"computed_at": "x", "n": len(closed), "n_all": len(closed)})
    closed = book(rng, 40, 0.0)
    res = R.run(closed, closed, nofund)
    assert not res["alive"], (res["kill"], res["main"]["all"])
    closed = book(rng, 40, 400.0, concentrated=True)           # плюс живёт в трёх именах
    res = R.run(closed, closed, nofund)
    assert res["kill"]["K2_wo_top3_names"] and not res["alive"], res["kill"]
    closed = book(rng, 8, 400.0)                               # имён мало
    res = R.run(closed, closed, nofund)
    assert res["kill"]["K1_names"] and "УБИТ" in R.report(res, {"computed_at": "x", "n": 1, "n_all": 1})


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except Exception as e:                           # noqa: BLE001
                fails += 1
                print("FAIL", name, type(e).__name__, str(e)[:500])
    sys.exit(1 if fails else 0)
