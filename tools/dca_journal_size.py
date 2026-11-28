#!/usr/bin/env python3
"""Сколько весят журналы бумажных DCA-книг (28.11), только чтение: куски
каждого журнала, МБ на диске, прирост по дням за 14 суток, строки текущих
правил в последних кусках; свободная память машины."""
import glob
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research", "dca_paper"))
import rules as R                                             # noqa: E402

with open("/proc/meminfo") as f:
    mi = {l.split(":")[0]: int(l.split()[1]) // 1024 for l in f}
print(f"память машины: всего {mi['MemTotal']} МБ, доступно {mi['MemAvailable']} МБ")
tot_all = 0
for attr in ("JOURNAL", "H24_JOURNAL", "PAIR_JOURNAL"):
    base = getattr(R, attr)
    for p in (base, R.fixed_twin(base) if hasattr(R, "fixed_twin") else None):
        if not p:
            continue
        parts = R.journal_parts(p)
        sz = [(q, os.path.getsize(q)) for q in parts]
        tot = sum(s for _, s in sz) / 1e6
        tot_all += tot
        by_day = {}
        for q, s in sz:
            d = os.path.basename(q)[-16:-6]
            by_day[d] = by_day.get(d, 0) + s / 1e6
        last = sorted(by_day.items())[-14:]
        print(f"\n{os.path.relpath(p, ROOT)}: кусков {len(parts)}, {tot:.0f} МБ")
        print("  по дням (МБ): " + ", ".join(f"{d[5:]} {m:.0f}" for d, m in last))
        if parts:
            n = cur = 0
            with open(parts[-1], encoding="utf-8") as f:
                for line in f:
                    n += 1
                    try:
                        cur += R.is_current(json.loads(line))
                    except ValueError:
                        pass
            print(f"  последний кусок {os.path.basename(parts[-1])}: строк {n}, текущих правил {cur}")
print(f"\nвсего журналов на диске {tot_all:.0f} МБ; сейчас {time.strftime('%m-%d %H:%M', time.gmtime())} UTC")
