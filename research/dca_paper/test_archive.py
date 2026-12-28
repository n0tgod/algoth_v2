#!/usr/bin/env python3
"""
Архив 2026-12-28 в правилах Ladder — на БОЕВОМ составе (без `arch_off`).

Что обязано быть верно:
  * действующие списки семейств несут ровно оставленные книги, полные —
    всю историю; длинные и общий счёт сняты целиком;
  * дерево каталога не называет снятых книг и пустых режимов;
  * отставленная книга модели не считается, живая — считается;
  * прогон снятого семейства выходит сразу и НЕ трогает артефакт;
  * касса коротких книг идёт по живым, а подпись кэша — по полному
    составу (снятие книги не пересчитывает запись).

Контроль: `arch_off` в отдельном процессе возвращает прежний состав —
иначе «книг нет» неотличимо от сломанного реестра.

    .venv/bin/python research/dca_paper/test_archive.py
"""
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "dca_ladder"))
import rules as R                                             # noqa: E402

FAILS = []
KEPT = ("optimal_h", "aggr_h_c10", "optimal_h_cr47")


def check(name, ok, detail=""):
    print(("ok  " if ok else "FAIL") + " " + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def test_live_lists_hold_exactly_the_kept_books():
    check("длинные книги сняты целиком", R.RULER_ORDER == [] and R.order_of("sit") == [], str(R.RULER_ORDER))
    check("общий счёт снят целиком", R.PAIR_ORDER == [] and R.order_of("pair") == [], str(R.PAIR_ORDER))
    plain = [k for k in R.H24_ORDER if not R.is_model(k)]
    check("из коротких книг остались три названные", tuple(plain) == KEPT, str(plain))
    check("действующий список и функция порядка — одно", R.order_of("h24") == R.H24_ORDER, "")
    live = set(R.RULER_ORDER) | set(R.H24_ORDER) | set(R.PAIR_ORDER)
    check("ни одна книга списка архива не осталась в действующих",
          not (set(R.ARCHIVE_1228_KEYS) & live), str(set(R.ARCHIVE_1228_KEYS) & live))
    check("список архива назван без опечаток: каждая книга существует",
          all(k in R.RULERS for k in R.ARCHIVE_1228_KEYS),
          str([k for k in R.ARCHIVE_1228_KEYS if k not in R.RULERS]))
    full = set(R.RULER_ORDER_ALL) | set(R.H24_ORDER_ALL) | set(R.PAIR_ORDER_ALL)
    check("полные списки несут всю историю — снятые читаются",
          set(R.ARCHIVE_1228_KEYS) <= full and set(R.order_of("h24", with_retired=True)) == set(R.H24_ORDER_ALL)
          and len(R.PAIR_ORDER_ALL) == 13, f"{len(full)}")
    check("день архива у каждой снятой", all(R.RETIRED_AT.get(k) == "2026-12-28" for k in R.ARCHIVE_1228_KEYS), "")
    check("семейства: длинные и общий в архиве, короткие живы",
          (R.family_archived("sit"), R.family_archived("pair"), R.family_archived("h24"))
          == ("2026-12-28", "2026-12-28", None),
          str((R.family_archived("sit"), R.family_archived("pair"), R.family_archived("h24"))))
    check("живая модельная книга — только из реестра и не отставленная",
          all(R.MODEL_BOOKS[k].get("status") != "retired" for k in R.H24_ORDER if R.is_model(k)), "")


def test_tree_names_only_live_books():
    t = R.tree()
    keys = [b["key"] for m in t for sd in m["sides"] for b in sd["branches"]]
    check("дерево называет ровно действующие книги", sorted(keys) == sorted(R.H24_ORDER), str(keys))
    check("пустых режимов в дереве нет",
          all(any(sd["branches"] for sd in m["sides"]) for m in t) and "safe" not in [m["mode"] for m in t]
          and R.AI_ROOT not in [m["mode"] for m in t], str([m["mode"] for m in t]))
    check("умолчание стороны — живая книга",
          all(sd["default"] in keys for m in t for sd in m["sides"] if sd["branches"]), "")
    only = {"optimal_h"}
    t1 = R.tree(only=only)
    check("дерево по отданным ключам: только они, прочие режимы выпали",
          [b["key"] for m in t1 for sd in m["sides"] for b in sd["branches"]] == ["optimal_h"]
          and [m["mode"] for m in t1] == ["optimal"], str(t1)[:200])


def test_retired_model_book_is_not_live():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "model_books.json")
        now = time.time()
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"books": [
                {"id": "m91", "key": "optimal_h_m91", "kind": "skip", "status": "live", "born_at": now - 86400,
                 "rule": {"when": []}},
                {"id": "m92", "key": "optimal_h_m92", "kind": "skip", "status": "retired", "born_at": now - 86400,
                 "retired_at": now - 3600, "retired_why": "архив", "rule": {"when": []}}]}, f)
        R._register_model_books(p)
        try:
            check("живая книга модели — в действующем и полном списках",
                  "optimal_h_m91" in R.H24_ORDER and "optimal_h_m91" in R.H24_ORDER_ALL, "")
            check("отставленная книга модели — только в полном, помечена снятой",
                  "optimal_h_m92" not in R.H24_ORDER and "optimal_h_m92" in R.H24_ORDER_ALL
                  and R.retired("optimal_h_m92"), str(R.RETIRED_AT.get("optimal_h_m92")))
            check("отставленная остаётся читаемой: правила и заголовок на месте",
                  "optimal_h_m92" in R.RULERS and R.is_model("optimal_h_m92"), "")
        finally:
            for k in ("optimal_h_m91", "optimal_h_m92"):
                for lst in (R.H24_ORDER, R.H24_ORDER_ALL):
                    while k in lst:
                        lst.remove(k)
                for m in (R.RULERS, R.MODEL_BOOKS, R.BRANCHES, R.START_TS, R.RETIRED_AT, R.MODEL_RETIRED,
                          R.RULER_SINCE):
                    m.pop(k, None)


def test_archived_family_runner_exits_and_leaves_the_record():
    import run_paper as RP
    import run_pair as PR
    with tempfile.TemporaryDirectory() as d:
        keep = (R.ARTIFACT, R.PAIR_ARTIFACT, sys.argv)
        R.ARTIFACT, R.PAIR_ARTIFACT = os.path.join(d, "paper.json"), os.path.join(d, "pair.json")
        for p in (R.ARTIFACT, R.PAIR_ARTIFACT):
            with open(p, "w", encoding="utf-8") as f:
                f.write('{"запись": "прежняя"}')
            os.utime(p, (1000.0, 1000.0))
        sys.argv = ["x", "--no-publish"]
        try:
            rc1 = RP.main()
            rc2 = PR.main(["--no-publish"])
            same = all(open(p, encoding="utf-8").read() == '{"запись": "прежняя"}' and os.path.getmtime(p) == 1000.0
                       for p in (R.ARTIFACT, R.PAIR_ARTIFACT))
            check("прогоны снятых семейств выходят сразу с кодом 0", (rc1, rc2) == (0, 0), str((rc1, rc2)))
            check("артефакты снятых семейств не тронуты", same and sorted(os.listdir(d)) == ["pair.json", "paper.json"],
                  str(os.listdir(d)))
        finally:
            R.ARTIFACT, R.PAIR_ARTIFACT, sys.argv = keep


def test_short_cash_is_live_books_and_cache_signature_is_full():
    import run_short as S
    check("в кассу коротких идут ровно действующие книги",
          list(S.live_books()) == [k for k in S.BOOKS if k in R.H24_ORDER]
          and set(S.live_books()) == set(R.H24_ORDER), str(sorted(S.live_books())))
    check("реплей и подпись кэша — по полному составу: снятые основные книги на месте",
          {"safe_h", "optimal_h", "aggr_h"} <= set(S.BASE_BOOKS) and set(R.H24_ORDER_ALL) <= set(S.BOOKS),
          str(sorted(S.BASE_BOOKS)))
    # контроль: без архива (отдельный процесс) подпись кэша та же, а живых книг — прежние сорок
    code = ("import sys, json; sys.path.insert(0, %r); sys.path.insert(0, %r); import arch_off, rules as R, run_short as S; "
            "print(json.dumps({'sig': S.cache_sig(), 'live': len(S.live_books()), 'sit': R.RULER_ORDER, "
            "'pair': len(R.PAIR_ORDER)}, sort_keys=True, default=str))") % (HERE, os.path.join(ROOT, "research", "dca_ladder"))
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)
    try:
        ctl = json.loads(out.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        ctl = {"err": out.stderr[-300:]}
    mine = json.loads(json.dumps({"sig": S.cache_sig()}, sort_keys=True, default=str))["sig"]
    check("подпись кэша не изменилась от архива", ctl.get("sig") == mine, str(ctl)[:300])
    check("контроль: без архива состав прежний — длинные и общий на месте, коротких больше",
          ctl.get("sit") == ["safe", "optimal", "aggr", "optimal_ai"] and ctl.get("pair") == 13
          and (ctl.get("live") or 0) > len(S.live_books()), str(ctl)[:300])


def main():
    for fn in (test_live_lists_hold_exactly_the_kept_books, test_tree_names_only_live_books,
               test_retired_model_book_is_not_live, test_archived_family_runner_exits_and_leaves_the_record,
               test_short_cash_is_live_books_and_cache_signature_is_full):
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
