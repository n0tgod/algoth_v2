#!/usr/bin/env python3
"""Почему сборщик перезапускается (28.11), только чтение: строки сторожа о
сборщике за 3 часа, убийства ядра по памяти (journalctl/dmesg), хвост
журнала сборщика с ошибками и строками сторожа памяти."""
import os
import re
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tail(path, n):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()[-n:]
    except OSError as e:
        return [f"{path}: {e}"]


wd = tail(os.path.join(ROOT, "research/b1_book/out/watchdog.log"), 4000)
print("== сторож о сборщике и памяти (последние 30) ==")
for l in [l for l in wd if re.search(r"СБОРЩИК|сборщик|память|RSS|MemAvail", l)][-30:]:
    print("  " + l[:260])
print("\n== убийства ядра по памяти ==")
for cmd in (["journalctl", "-k", "--since", "-36h", "--no-pager"], ["dmesg", "-T"]):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout
    except Exception as e:                                      # noqa: BLE001
        print(f"  {cmd[0]}: {e}")
        continue
    hits = [l for l in out.splitlines() if re.search(r"Out of memory|Killed process|oom-kill|invoked oom", l)]
    print(f"  {cmd[0]}: {len(hits)} строк")
    for l in hits[-12:]:
        print("   " + l[:260])
    if hits:
        break
print("\n== журнал сборщика: ошибки, сторож памяти, старт (последние 40) ==")
cl = tail(os.path.join(ROOT, "research/b1_book/out/collect.log"), 6000)
for l in [l for l in cl if re.search(r"Traceback|Error|ошиб|память|memguard|сброс|остан|HARD|старт|подъём|прогрев", l)][-40:]:
    print("  " + l[:260])
with open("/proc/meminfo") as f:
    mi = {l.split(":")[0]: int(l.split()[1]) // 1024 for l in f}
print(f"\nсейчас {time.strftime('%H:%M', time.gmtime())} UTC; доступно {mi['MemAvailable']} МБ из {mi['MemTotal']}")
