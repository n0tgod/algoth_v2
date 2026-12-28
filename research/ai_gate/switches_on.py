"""
Тестам МЕХАНИКИ судьи и AI lab: выключатели сняты.

Файлы `JUDGE_OFF` и `LAB_OFF` лежат в каталоге модуля (архив 28.12), и
тест суда входов, сторожа, уроков или рождения книг увидел бы их и
проверял бы пустоту. Импорт этого модуля уводит оба пути на
несуществующий файл. Сами выключатели судит `test_switches.py`.
"""

import os

import switches as SW

SW.JUDGE_OFF = os.path.join(SW.HERE, "out", "нет-такого-JUDGE_OFF")
SW.LAB_OFF = os.path.join(SW.HERE, "out", "нет-такого-LAB_OFF")
