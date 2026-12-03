#!/usr/bin/env python3
"""Компактная строка журнала (03.12): то же содержимое, общие объекты имён
полей и коротких строк у разных строк, вложенные словари тоже; длинные
строки не трогаются; память на строку меньше вдвое на настоящем образце."""
import json
import os
import sys
import tracemalloc

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules as R                                             # noqa: E402


def main():
    a = json.loads('{"sym": "AUSDT", "exit": "пол", "levels": {"side": "short", "avg": 1.5}, "note": "' + "x" * 40 + '"}')
    b = json.loads('{"sym": "AUSDT", "exit": "пол", "levels": {"side": "short", "avg": 1.5}, "note": "' + "x" * 40 + '"}')
    assert next(iter(a)) is not next(iter(b)), "контроль: без сжатия имена полей — разные объекты"
    ca, cb = R.compact_row(a), R.compact_row(b)
    assert ca == a and cb == b, "содержимое то же"
    ka, kb = list(ca), list(cb)
    assert all(x is y for x, y in zip(ka, kb)), "имена полей — общие объекты"
    assert ca["exit"] is cb["exit"] and ca["levels"]["side"] is cb["levels"]["side"], "короткие строки и вложенные — общие"
    assert ca["note"] is not cb["note"], "длинные строки не интернируются"
    line = json.dumps({"at": 1.0, "exit_ts": 2.0, "sym": "BUSDT", "side": "short", "ruler": "optimal_h", "exit": "срок",
                       "levels": {"avg": 1.0, "take_px": 0.9, "liq_px": 1.2, "floor_px": 1.1, "term_ts": 3.0,
                                  "depth": 1, "side": "short", "floor_frac": 0.5}, "usd": 1.0, "margin": 2.0})
    for fn, name in ((lambda: [json.loads(line) for _ in range(3000)], "plain"),
                     (lambda: [R.compact_row(json.loads(line)) for _ in range(3000)], "compact")):
        tracemalloc.start()
        rows = fn()
        cur = tracemalloc.get_traced_memory()[0]
        tracemalloc.stop()
        if name == "plain":
            plain = cur
        else:
            assert cur < 0.7 * plain, (cur, plain)
        del rows
    print("ok  компактная строка: то же содержимое, общие имена и короткие строки, память меньше")
    print("\nвсе 1 проверки прошли")


if __name__ == "__main__":
    main()
