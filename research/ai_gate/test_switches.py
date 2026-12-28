#!/usr/bin/env python3
"""
Выключатели судьи и AI lab (архив 2026-12-28) и разовая отставка книг модели.

Что обязано быть верно:
  * файлы выключателей лежат в репозитории и читаются (боевое состояние);
  * судья выключен — модель не зовётся ни судом входов, ни сторожем, а
    проход правил книг-фильтров идёт и пишет решения;
  * AI lab выключен — книги не рождаются, кандидаты названы с причиной;
  * отставка «всех, кроме названных» не трогает названные и уже
    отставленные, а опечатка в имени — отказ, а не отставка.

Контроль: каждый выключатель проверяется ПАРОЙ — без файла поведение
прежнее (иначе «вызовов нет» неотличимо от сломанной подделки).

    .venv/bin/python research/ai_gate/test_switches.py
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "dca_paper"))
import switches as SW                                        # noqa: E402

LIVE_JUDGE, LIVE_LAB = SW.JUDGE_OFF, SW.LAB_OFF
import gate_run as G                                         # noqa: E402
import model_books as MB                                     # noqa: E402
import test_gate_run as TG                                   # noqa: E402

H = 3600
NOW = TG.NOW
FAILS = []


def check(name, ok, detail=""):
    print(("ok  " if ok else "FAIL") + " " + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def flag(d, name):
    p = os.path.join(d, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write("2026-12-28: проверка\n")
    return p


def test_live_switch_files_are_in_place():
    check("боевые выключатели лежат в репозитории и читаются",
          bool(SW._why(LIVE_JUDGE)) and bool(SW._why(LIVE_LAB)),
          f"{SW._why(LIVE_JUDGE)!r} {SW._why(LIVE_LAB)!r}")
    check("первая строка называет день решения",
          str(SW._why(LIVE_JUDGE)).startswith("2026-12-28") and str(SW._why(LIVE_LAB)).startswith("2026-12-28"), "")
    with tempfile.TemporaryDirectory() as d:
        SW.JUDGE_OFF = os.path.join(d, "нет")
        check("файла нет — выключателя нет", SW.judge_off() is None, str(SW.judge_off()))


def one_pass(d, off):
    """Проход судьи на подделке: вход длинной книги, вход короткой, книга-фильтр в реестре."""
    longs = [{"sym": f"L{i}USDT", "at": NOW - 2 * H, "state": "open"} for i in range(3)]
    shorts = [{"sym": f"S{i}USDT", "at": NOW - 2 * H, "state": "closed"} for i in range(4)]
    TG.setup(d, {"optimal": longs, "optimal_h": shorts},
             news=[{"t": NOW - 60, "tags": {"L0USDT": 1}, "title": "x", "ts": (NOW - 60) * 1000}])
    with open(G.MODEL_REGISTRY, "w", encoding="utf-8") as f:
        json.dump({"books": [{"id": "m77", "key": "optimal_h_m77", "kind": "skip", "status": "live",
                              "born_at": NOW - 5 * H,
                              "rule": {"when": [{"field": "book_rules.lev", "op": ">=", "value": 10.0}]}}]}, f)
    SW.JUDGE_OFF = flag(d, "JUDGE_OFF") if off else os.path.join(d, "нет")
    c = TG.Client(lambda k, dd: "open")
    logs = []
    s = G.run(log=logs.append, client=c, now=NOW)
    rs = G.read_decisions()
    return c.n, rs, s, logs


def test_judge_off_calls_nobody_and_rules_pass_goes_on():
    with tempfile.TemporaryDirectory() as d:
        n, rs, s, _ = one_pass(d, off=False)
        judge_rows = [r for r in rs if str(r.get("branch", "")).startswith("ai_")]
        rule_rows = [r for r in rs if r.get("branch") == "m77"]
        check("контроль: без выключателя судья зовёт модель и пишет решения",
              n > 0 and len(judge_rows) > 0 and not s.get("judge_off"), f"{n} {len(judge_rows)}")
        check("контроль: проход правил пишет решение на каждый вход короткой книги",
              len(rule_rows) == 4 and all(r.get("by") == "rule" for r in rule_rows), str(len(rule_rows)))
        n_ctl_rules = len(rule_rows)
    with tempfile.TemporaryDirectory() as d:
        n, rs, s, logs = one_pass(d, off=True)
        judge_rows = [r for r in rs if str(r.get("branch", "")).startswith("ai_")]
        rule_rows = [r for r in rs if r.get("branch") == "m77"]
        check("судья выключен: модель не зовётся ни разу", n == 0, str(n))
        check("судья выключен: строк суда и сторожа нет вовсе", judge_rows == [],
              str([(r["branch"], r["kind"]) for r in judge_rows][:5]))
        check("судья выключен: проход правил идёт как шёл",
              len(rule_rows) == n_ctl_rules and all(r.get("cost_usd") == 0.0 for r in rule_rows), str(len(rule_rows)))
        check("сводка и лог называют выключатель", bool(s.get("judge_off")) and any("судья выключен" in x for x in logs),
              f"{s.get('judge_off')!r}")


def test_lab_off_births_nothing_and_names_the_reason():
    import test_model_books as TM
    st = {"proposed": [TM.lesson(1, 17, -0.17, 0.04, 0.003), TM.lesson(3, 14, -0.35, 0.05, 0.005)]}
    cs = [c for c in MB.skip_candidates(st) if c["fail"] is None]
    with tempfile.TemporaryDirectory() as d:
        SW.LAB_OFF = os.path.join(d, "нет")
        reg = {"books": []}
        born, _w = MB.births_gated(reg, cs, TM.NOW, log=lambda *a: None)
        check("контроль: без выключателя кандидаты рождаются", len(born) == 2 and len(reg["books"]) == 2,
              f"{len(born)} {len(reg['books'])}")
        SW.LAB_OFF = flag(d, "LAB_OFF")
        reg = {"books": []}
        logs = []
        born, wait = MB.births_gated(reg, cs, TM.NOW, log=logs.append)
        check("AI lab выключен: никто не родился, реестр не тронут", born == [] and reg["books"] == [], str(born))
        check("AI lab выключен: кандидаты названы с причиной",
              len(wait) == 2 and all("рождение выключено" in w["why"] for w in wait)
              and any("рождение книг выключено" in x for x in logs), str(wait))


def test_archive_except_keeps_named_and_refuses_typos():
    def reg0():
        return {"books": [
            {"id": "m01", "key": "optimal_h_m01", "kind": "entry", "status": "retired", "retired_at": 5.0,
             "retired_why": "за 10 суток в минусе", "born_at": 1.0},
            {"id": "m12", "key": "optimal_h_m12", "kind": "skip", "status": "live", "born_at": 2.0},
            {"id": "m13", "key": "optimal_h_m13", "kind": "skip", "status": "live", "born_at": 3.0},
            {"id": "m14", "key": "optimal_h_m14", "kind": "skip", "status": "live", "born_at": 3.0},
            {"id": "m15", "key": "optimal_h_m15", "kind": "entry", "status": "live", "born_at": 4.0}]}
    reg = reg0()
    r = MB.archive_except(["m12", "m14"], reg=reg, now=1000.0, log=lambda *a: None, dry=True)
    by = {b["id"]: b for b in reg["books"]}
    check("отставлены все живые, кроме названных",
          r.get("retired") == ["m13", "m15"] and r.get("live") == ["m12", "m14"], str(r))
    check("названные не тронуты", by["m12"]["status"] == "live" and "retired_at" not in by["m12"]
          and by["m14"]["status"] == "live", str(by["m12"]))
    check("запись отставки — та же, что у правила",
          by["m13"]["status"] == "retired" and by["m13"]["retired_at"] == 1000.0
          and by["m13"]["retired_why"].startswith(MB.ARCHIVE_WHY), str(by["m13"]))
    check("уже отставленная не переписана",
          by["m01"]["retired_at"] == 5.0 and by["m01"]["retired_why"] == "за 10 суток в минусе", str(by["m01"]))
    reg = reg0()
    r = MB.archive_except(["m12", "m41"], reg=reg, now=1000.0, log=lambda *a: None, dry=True)
    check("опечатка в имени — отказ, никто не отставлен",
          "m41" in str(r.get("error")) and all(b["status"] == "live" for b in reg["books"] if b["id"] != "m01"),
          str(r))
    r = MB.archive_except(["m01"], reg=reg0(), now=1000.0, log=lambda *a: None, dry=True)
    check("оставить отставленную нельзя — её нет среди живых", bool(r.get("error")), str(r))


def main():
    for fn in (test_live_switch_files_are_in_place, test_judge_off_calls_nobody_and_rules_pass_goes_on,
               test_lab_off_births_nothing_and_names_the_reason, test_archive_except_keeps_named_and_refuses_typos):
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
