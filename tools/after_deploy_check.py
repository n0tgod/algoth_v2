#!/usr/bin/env python3
"""После деплоя 03.12 (только чтение): память процессов, окно обучения и
пик цикла по журналу, прогоны книг сторожем, общий счёт против предела."""
import os
import re
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tail(p, n):
    try:
        with open(os.path.join(ROOT, p), encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()[-n:]
    except OSError as e:
        return [f"{p}: {e}"]


with open("/proc/meminfo") as f:
    mi = {l.split(":")[0]: int(l.split()[1]) // 1024 for l in f}
print(f"сейчас {time.strftime('%m-%d %H:%M', time.gmtime())} UTC; доступно {mi['MemAvailable']} МБ из {mi['MemTotal']}")
for l in subprocess.run(["ps", "-eo", "rss,etimes,args", "--sort=-rss"], capture_output=True, text=True).stdout.splitlines()[1:7]:
    p = l.split(None, 2)
    print(f"  {int(p[0]) // 1024:6d} МБ  {int(p[1]) // 60:5d} мин  {p[2][:100]}")
print("\nцикл S8:")
for l in [l for l in tail("research/s8_loop/out/train.log", 400) if re.search(r"окно обучения|память|переобуч|обучена|матрица:|ошиб|Traceback", l)][-12:]:
    print("  " + l[:220])
print("\nсторож о книгах (последние 12):")
for l in [l for l in tail("research/b1_book/out/watchdog.log", 1500) if re.search(r"книг|общий|коротк|длинн|обучен", l)][-12:]:
    print("  " + l[:220])
for p in ("research/dca_paper/out/pair.log", "research/dca_paper/out/short.log", "research/dca_paper/out/daily.log"):
    t = [l for l in tail(p, 2000) if re.search(r"СТОП|пик RSS|фазы|Traceback|память:", l)]
    m = time.strftime('%m-%d %H:%M', time.gmtime(os.path.getmtime(os.path.join(ROOT, p))))
    print(f"\n{p} (изменён {m}):")
    for l in t[-3:]:
        print("  " + l[:220])
