#!/usr/bin/env python3
"""Рычаги деплоя в ОКРУЖЕНИИ живых процессов — только чтение (30.12).

Повод. 29.12 в 21:05 UTC обычный `restart-book` остановил идущее
обучение S8 при живой защите `restart_book.sh`. Рычаг `FORCE_CYCLE=1`
ставит `tools/deploy_force_cycle.py` — своему потомку, но потомок
поднимает СБОРЩИК, сборщик по `/jobs-poke` зовёт очередь, очередь —
следующий `restart_book.sh`: переменная окружения едет по этой цепочке
от деплоя к деплою, и снаружи её не видно ничем.

Печатает ТОЛЬКО названные имена (`NAMES`): окружение процесса целиком
сюда не попадает никогда — в нём могут лежать ключи.

    run tools/env_flags.py
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = ("FORCE_CYCLE", "TRAIN_BUSY_MB")
PROCS = (("сборщик", "b1_book/collect.py"),
         ("цикл S8", "s8_loop/train.py$"))
FLAG = os.path.join(ROOT, "research", "s8_loop", "out", "train_wait.flag")


def pick(environ_bytes, names=NAMES):
    """{имя: значение} названных переменных из сырого `/proc/<pid>/environ`."""
    out = {}
    for chunk in environ_bytes.split(b"\0"):
        k, sep, v = chunk.partition(b"=")
        name = k.decode("ascii", "replace")
        if sep and name in names:
            out[name] = v.decode("utf-8", "replace")[:32]
    return out


def words(found, names=NAMES):
    return ", ".join(f"{n}={found[n]}" if n in found else f"{n} нет" for n in names)


def pids_of(pattern):
    r = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True)
    return [int(x) for x in r.stdout.split() if x.isdigit() and int(x) != os.getpid()]


def proc_line(pid):
    try:
        with open(f"/proc/{pid}/environ", "rb") as f:
            found = words(pick(f.read()))
    except OSError as e:
        found = f"окружение не читается: {type(e).__name__}"
    try:
        with open(f"/proc/{pid}/statm") as f:
            rss = int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") // 2**20
        age = time.time() - os.stat(f"/proc/{pid}").st_mtime
        size = f"RSS {rss} МБ, возраст {age / 3600:.1f} ч"
    except (OSError, ValueError, IndexError):
        size = "память и возраст не читаются"
    return f"pid {pid}: {found}; {size}"


def flag_line(path=FLAG, alive=None):
    """Флаг обучения: «нет», «pid N жив — идёт или ждёт» или «pid N мёртв — мусор»."""
    alive = alive or (lambda p: os.path.exists(f"/proc/{p}"))
    try:
        with open(path, encoding="utf-8") as f:
            rows = f.read().split("\n")
    except OSError:
        return "флаг обучения: нет — обучение не идёт и не ждёт"
    pid = "".join(c for c in rows[0] if c.isdigit())
    since = rows[1].strip() if len(rows) > 1 else "?"
    if pid and alive(int(pid)):
        return f"флаг обучения: pid {pid} жив, поднят {since} — обучение идёт или ждёт памяти"
    return f"флаг обучения: pid {pid or '?'} не жив, поднят {since} — мусор упавшего цикла"


def main():
    print("рычаги в окружении САМОГО задания (наследство от того, кто позвал очередь):")
    print("  " + words({n: os.environ[n] for n in NAMES if n in os.environ}))
    for title, pat in PROCS:
        got = pids_of(pat)
        if not got:
            print(f"{title}: процесса нет")
        for pid in got:
            print(f"{title}: {proc_line(pid)}")
    print(flag_line())
    return 0


if __name__ == "__main__":
    sys.exit(main())
