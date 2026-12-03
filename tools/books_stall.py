#!/usr/bin/env python3
"""Почему не считаются бумажные книги (03.12), только чтение: строки сторожа
о книгах за 6 часов, свободная память, процессы по памяти, хвосты логов книг."""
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
ps = subprocess.run(["ps", "-eo", "pid,rss,etimes,args", "--sort=-rss"], capture_output=True, text=True).stdout.splitlines()
print("процессы по памяти:")
for l in ps[1:10]:
    p = l.split(None, 3)
    if len(p) == 4:
        print(f"  {int(p[1]) // 1024:6d} МБ  {int(p[2]) // 60:6d} мин  {p[3][:110]}")
wd = tail("research/b1_book/out/watchdog.log", 6000)
pat = re.compile(r"книг|книги|отклад|MemAvail|памят|pair|short|общий|коротк|длинн|run_paper|run_short|run_pair|обучен")
print("\nсторож о книгах и памяти (последние 30):")
for l in [l for l in wd if pat.search(l)][-30:]:
    print("  " + l[:240])
for p in ("research/dca_paper/out/short.log", "research/dca_paper/out/pair.log", "research/dca_paper/out/daily.log"):
    t = [l for l in tail(p, 3000) if re.search(r"Traceback|Error|памят|предел|остан|убит|начало|конец|фазы|пик RSS", l)]
    print(f"\n{p} (последние 6 значимых):")
    for l in t[-6:]:
        print("  " + l[:240])
    try:
        print(f"  изменён {time.strftime('%m-%d %H:%M', time.gmtime(os.path.getmtime(os.path.join(ROOT, p))))} UTC")
    except OSError:
        pass
