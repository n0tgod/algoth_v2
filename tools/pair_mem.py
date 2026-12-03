#!/usr/bin/env python3
"""Где растёт память общего счёта (03.12), только чтение: строки «память»
и шаги последнего прогона `run_pair.py`."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lines = open(os.path.join(ROOT, "research/dca_paper/out/pair.log"), encoding="utf-8", errors="replace").read().splitlines()
starts = [i for i, l in enumerate(lines) if re.search(r"^== |начало|запуск|общий счёт: ", l)]
last = lines[-260:]
for l in last:
    if re.search(r"память|МБ|СТОП|кэш|журнал|строк|книги:|прочитан|разобран|фазы", l):
        print("  " + l[:200])
