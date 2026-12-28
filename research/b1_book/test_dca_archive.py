#!/usr/bin/env python3
"""
Показ Ladder после архива 2026-12-28: снятые книги не отдаются, снятое
семейство не кричит тревогой свежести, витрина судит свежесть по живому
семейству.

Отрицательный контроль встроен парой: тот же замороженный артефакт у
ЖИВОГО семейства обязан быть «устарел».

    .venv/bin/python research/b1_book/test_dca_archive.py
"""
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "dca_paper"))
sys.path.insert(0, os.path.join(ROOT, "tools", "app_api"))

FAILS = []


def check(name, ok, detail=""):
    print(("ok  " if ok else "FAIL") + " " + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def art(path, keys, age_h, now):
    import rules as R
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"rules": {"RULERS": {k: dict(R.RULERS[k]) for k in keys}, "RULER_ORDER": list(keys),
                             "DEPOSITS": [10000.0]},
                   "books": {f"{k}:10000": {"all": {"n": 5, "final": 0.1}} for k in keys},
                   "computed_at": "2026-12-28 20:00"}, f)
    os.utime(path, (now - age_h * 3600, now - age_h * 3600))


def test_family_block_hides_retired_and_does_not_alarm():
    import collect as C
    import rules as R
    col = C.Collector.__new__(C.Collector)
    now = time.time()
    with tempfile.TemporaryDirectory() as d:
        keep = (R.H24_ARTIFACT, R.PAIR_ARTIFACT, R.ARTIFACT)
        R.H24_ARTIFACT, R.PAIR_ARTIFACT = os.path.join(d, "short.json"), os.path.join(d, "pair.json")
        R.ARTIFACT = os.path.join(d, "paper.json")
        try:
            # артефакт коротких несёт и живые, и снятые книги — как замороженный до архива
            art(R.H24_ARTIFACT, ["safe_h", "optimal_h", "aggr_h", "aggr_h_c10", "optimal_h_g2"], 30.0, now)
            art(R.PAIR_ARTIFACT, ["pair_safe", "pair_optimal"], 30.0, now)
            art(R.ARTIFACT, ["safe", "optimal"], 90.0, now)
            sh = col._dca_family(R, now, "H24_ARTIFACT", "H24_JOURNAL", "h24", "коротких книг")
            pr = col._dca_family(R, now, "PAIR_ARTIFACT", "PAIR_JOURNAL", "pair", "общего счёта")
            check("короткие: отданы только живые книги",
                  [x["key"] for x in sh["rulers"]] == ["optimal_h", "aggr_h_c10"], str([x["key"] for x in sh["rulers"]]))
            check("короткие живы: старый артефакт — тревога свежести (контроль)",
                  sh["archived"] is None and sh["stale"] is True, f"{sh['archived']} {sh['stale']}")
            check("общий счёт: книг не отдано, семейство названо архивом, тревоги нет",
                  pr["rulers"] == [] and pr["archived"] == "2026-12-28" and pr["stale"] is False,
                  f"{pr['rulers']} {pr['archived']} {pr['stale']}")
            out = {"present": True, "short": dict(sh), "pair": dict(pr)}
            C.Collector._dca_freshen(out, R, now)
            check("свежесть на каждом ответе: длинные в архиве — не тревога при 90 ч",
                  out["archived"] == "2026-12-28" and out["stale"] is False and out["age_h"] > 80,
                  f"{out.get('archived')} {out.get('stale')} {out.get('age_h')}")
            check("свежесть на каждом ответе: короткие — тревога, общий — архив",
                  out["short"]["stale"] is True and out["pair"]["stale"] is False
                  and out["pair"]["archived"] == "2026-12-28", str((out["short"]["stale"], out["pair"])) [:200])
            # витрина приложения судит по живому семейству
            import server as SV
            age, stale = SV.fresh_of(out)
            check("витрина: свежесть берётся у коротких, не у снятых длинных",
                  abs(age - out["short"]["age_h"]) < 1e-9 and stale is True, f"{age} {stale}")
            fresh = dict(out, short=dict(out["short"], age_h=0.4, stale=False))
            check("витрина: живые свежи — тревоги нет, метка времени от них",
                  SV.fresh_of(fresh) == (0.4, False) and SV.computed_at_of(fresh) is not None
                  and SV.computed_at_of(fresh) > "2026-12-28 20:00", str(SV.computed_at_of(fresh)))
            none = {"present": True, "archived": "2026-12-28", "short": {"present": True, "archived": "x"},
                    "pair": {"present": False}}
            check("витрина: сняты все — возраста нет и тревоги нет", SV.fresh_of(none) == (None, False),
                  str(SV.fresh_of(none)))
            old = {"present": True, "age_h": 50.0, "stale": True}
            check("свод прежнего образца (поля архива нет) — как раньше, по корню",
                  SV.fresh_of(old) == (50.0, True), str(SV.fresh_of(old)))
        finally:
            R.H24_ARTIFACT, R.PAIR_ARTIFACT, R.ARTIFACT = keep


def main():
    for fn in (test_family_block_hides_retired_and_does_not_alarm,):
        print(fn.__name__)
        try:
            fn()
        except Exception as e:                                # noqa: BLE001
            import traceback
            traceback.print_exc()
            FAILS.append(f"{fn.__name__}: {type(e).__name__}")
    print(f"провалов: {len(FAILS)} {FAILS}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
