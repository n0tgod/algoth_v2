#!/usr/bin/env python3
"""Проверка `tools/env_flags.py`: из окружения процесса наружу идут ТОЛЬКО
названные имена; флаг обучения читается тремя исходами.

    .venv/bin/python tools/test_env_flags.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env_flags as E                                          # noqa: E402

FAILS = []


def check(name, cond, got=""):
    print(("  ok   " if cond else "  ПАДЕНИЕ ") + name + (f" — {got}" if got and not cond else ""))
    if not cond:
        FAILS.append(name)


def main():
    raw = b"PATH=/usr/bin\0BYBIT_SECRET=abc123\0FORCE_CYCLE=1\0HOME=/root\0FORCE_CYCLE_X=9\0"
    got = E.pick(raw)
    check("из окружения взято только названное имя", got == {"FORCE_CYCLE": "1"}, str(got))
    line = E.words(got)
    check("строка называет рычаг и отсутствие второго", line == "FORCE_CYCLE=1, TRAIN_BUSY_MB нет", line)
    check("чужая переменная в строку не попадает", "abc123" not in line and "BYBIT" not in line)
    check("пустое окружение — оба «нет»", E.words(E.pick(b"")) == "FORCE_CYCLE нет, TRAIN_BUSY_MB нет")
    check("значение обрезано до 32 знаков", len(E.pick(b"FORCE_CYCLE=" + b"x" * 500)["FORCE_CYCLE"]) == 32)
    check("имя без знака равенства не засчитано", E.pick(b"FORCE_CYCLE\0") == {})

    d = tempfile.mkdtemp()
    flag = os.path.join(d, "train_wait.flag")
    check("флага нет — обучение не идёт", "нет — обучение не идёт" in E.flag_line(flag))
    with open(flag, "w", encoding="utf-8") as f:
        f.write("4242\n2026-12-29T20:19:32+00:00\n")
    live = E.flag_line(flag, alive=lambda p: p == 4242)
    check("флаг с живым pid — идёт или ждёт, момент назван",
          "pid 4242 жив" in live and "2026-12-29T20:19:32" in live, live)
    dead = E.flag_line(flag, alive=lambda p: False)
    check("флаг с мёртвым pid — мусор", "pid 4242 не жив" in dead and "мусор" in dead, dead)
    with open(flag, "w", encoding="utf-8") as f:
        f.write("")
    check("пустой флаг живым не считается", "не жив" in E.flag_line(flag, alive=lambda p: True))

    print(f"провалов: {len(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
