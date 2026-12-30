#!/usr/bin/env python3
"""Деплой с перезапуском цикла обучения S8 даже во время обучения (03.12).

Обычный `restart-book` идущее обучение не трогает (починка 10.10), и код
цикл подхватывает при следующем подъёме. Здесь — сознательное исключение
с документированным рычагом `--force-cycle`: решение владельца 03.12
(окно истории обучения) должно встать сразу, а идущий 8-часовой проход на
старом коде с пиком 8.1 ГБ ядро убивало четыре раза за сутки. Только
запускает `tools/restart_book.sh` с этим флагом и печатает его вывод.

Рычаг — аргумент, а не переменная окружения (30.12): `FORCE_CYCLE=1`,
поставленная здесь потомку 28.12, уехала в окружение сборщика, которого
потомок поднял, и оттуда — во все следующие `restart-book` очереди:
двенадцать обычных деплоев прошли принудительными, один остановил
обучение. Переменная из окружения потомка вычищается.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = {k: v for k, v in os.environ.items() if k != "FORCE_CYCLE"}
r = subprocess.run(["bash", os.path.join(ROOT, "tools", "restart_book.sh"), "--force-cycle"],
                   cwd=ROOT, env=ENV, capture_output=True, text=True, timeout=1800)
sys.stdout.write(r.stdout[-6000:])
sys.stderr.write(r.stderr[-3000:])
print(f"restart_book.sh код {r.returncode}")
sys.exit(r.returncode)
