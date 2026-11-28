#!/usr/bin/env python3
"""Сжатие недожатых часов (28.11): обход в фоне не трогает текущий час и
последние `recent_s` секунд, старые — ставит в очередь; без `recent_s` —
прежнее поведение (всё, кроме текущего часа)."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import store as ST                                            # noqa: E402

NOW = 1795874400.0                                            # 2026-11-28 14:00 UTC


def main():
    with tempfile.TemporaryDirectory() as d:
        w = ST.Writer(d)
        got = []
        w._pack = got.append
        sd = os.path.join(d, "book", "AUSDT")
        os.makedirs(sd)
        names = []
        for h in (0, 1, 2, 3, 30):
            nm = ST.Writer.hour(NOW - h * 3600) + ".jsonl"
            open(os.path.join(sd, nm), "w").close()
            names.append(nm)
        open(os.path.join(sd, ST.Writer.hour(NOW - 5 * 3600) + ".jsonl.gz"), "w").close()
        n = w.pack_stale(recent_s=2 * 3600, now=lambda: NOW)
        packed = sorted(os.path.basename(p) for p in got)
        assert packed == sorted(names[3:]), packed               # 3 и 30 ч назад; 0, 1, 2 — не трогаются
        assert n == 2
        got.clear()
        n2 = w.pack_stale(now=lambda: NOW)
        assert sorted(os.path.basename(p) for p in got) == sorted(names[1:]) and n2 == 4, "без recent_s — всё, кроме текущего часа"
    print("ok  сжатие прошлых часов: фоном не трогает последние 2 часа, сжатые не берёт")
    print("\nвсе 1 проверки прошли")


if __name__ == "__main__":
    main()
