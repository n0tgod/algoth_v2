#!/usr/bin/env python3
"""Хвост журнала цикла S8 и последний итог обучения (03.12), только чтение."""
import json
import os
import re
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, "research/s8_loop/out/train.log")
lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
print(f"train.log: строк {len(lines)}, изменён {time.strftime('%m-%d %H:%M', time.gmtime(os.path.getmtime(p)))} UTC")
key = re.compile(r"обуч|train|эпох|epoch|память|RSS|матриц|ждёт|ошиб|Error|Traceback|убит|kill|стоп|итог|веса|сохран|fold|шаг")
for l in [l for l in lines if key.search(l)][-45:]:
    print("  " + l[:230])
print("\nпоследние 12 строк:")
for l in lines[-12:]:
    print("  " + l[:230])
for f in ("last_run.json", "outcome.json"):
    q = os.path.join(ROOT, "research/s8_loop/out", f)
    if os.path.exists(q):
        try:
            d = json.load(open(q))
            print(f"\n{f}: " + json.dumps({k: d.get(k) for k in list(d)[:14]}, ensure_ascii=False)[:700])
        except ValueError as e:
            print(f"{f}: {e}")
