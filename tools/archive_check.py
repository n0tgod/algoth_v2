#!/usr/bin/env python3
"""Сверка архива 28.12 на сервере, только чтение.

Признаком результата служит содержимое, а не утверждение: что снятые
книги не взяли входов нового часа, а живые взяли; что лист сканера несёт
пометки архива; что судья после выключателя модель не звал, а проход
правил шёл; что снятые прогоны и фабрика не запускались. Каждая строка —
число или имя, вердикта скрипт не выносит.

    .venv/bin/python tools/archive_check.py
"""
import glob
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S8 = os.path.join(ROOT, "research", "s8_loop")
sys.path.insert(0, S8)
import books as BK                                            # noqa: E402

OUT = os.path.join(S8, "out")
now = time.time()


def ts(t):
    return time.strftime("%m-%d %H:%M", time.gmtime(t))


def tail_lines(p, n=4000):
    try:
        with open(p, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - 600000))
            return f.read().decode("utf-8", "replace").splitlines()[-n:]
    except OSError as e:
        return [f"{p}: {e}"]


print(f"сейчас {ts(now)} UTC")
print("\n== книги часового цикла: последний выбор и сколько взято в последние 3 часа ==")
cut = time.strftime("%Y-%m-%d-%H", time.gmtime(now - 3 * 3600))
for b in BK.REGISTRY:
    p = os.path.join(OUT, b["dir"], "picks.jsonl")
    last, recent, legs = None, 0, 0
    for line in tail_lines(p, 400):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if not isinstance(r, dict) or "hour" not in r:
            continue
        last = r
        if str(r["hour"]) >= cut and not r.get("backfill"):
            recent += 1
            legs += len(r.get("long") or []) + len(r.get("short") or [])
    print(f"  {b['key']:8s} {'СНЯТА ' + str(b.get('removed')) if b.get('removed') else 'живая':17s} "
          f"последний выбор {last.get('hour') if last else '—'}; за 3 ч выборов {recent}, ног {legs}")

print("\n== лист сканера ситуационных книг ==")
for sp in sorted(glob.glob(os.path.join(OUT, "*", "scan_sheet.json"))):
    try:
        with open(sp, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError) as e:
        print(f"  {sp}: {e}")
        continue
    bs = d.get("books") or []
    print(f"  {os.path.relpath(sp, OUT)}: записан {ts(os.path.getmtime(sp))}, книг {len(bs)}, "
          f"с пометкой архива {sum(1 for x in bs if x.get('archived'))}")
    for x in bs[:6]:
        print(f"    {os.path.basename(str(x.get('dir') or x.get('book') or '?'))}: archived={x.get('archived')}, слотов {x.get('slots')}")

print("\n== ситуационные книги: входы после деплоя (по файлам сделок) ==")
for b in BK.REGISTRY:
    if not b["key"].startswith("sit"):
        continue
    d = os.path.join(OUT, b["dir"])
    newest = 0.0
    names = []
    for p in glob.glob(os.path.join(d, "*")):
        try:
            newest = max(newest, os.path.getmtime(p))
            names.append((os.path.getmtime(p), os.path.basename(p)))
        except OSError:
            pass
    names.sort()
    print(f"  {b['key']}: последняя запись в каталоге {ts(newest) if newest else '—'} ({', '.join(n for _t, n in names[-3:])})")

print("\n== судья: сводка и решения после выключателя ==")
AG = os.path.join(ROOT, "research", "ai_gate")
for nm in ("JUDGE_OFF", "LAB_OFF"):
    p = os.path.join(AG, nm)
    print(f"  {nm}: {'есть, с ' + ts(os.path.getmtime(p)) if os.path.exists(p) else 'НЕТ'}")
try:
    with open(os.path.join(AG, "out", "latest.json"), encoding="utf-8") as f:
        lt = json.load(f)
    print(f"  сводка: записана {ts(os.path.getmtime(os.path.join(AG, 'out', 'latest.json')))}, judge_off={lt.get('judge_off')!r}")
    print(f"  сегодня: {json.dumps(lt.get('today'), ensure_ascii=False)[:300]}")
except (OSError, ValueError) as e:
    print(f"  сводка не читается: {e}")
off_at = os.path.getmtime(os.path.join(AG, "JUDGE_OFF")) if os.path.exists(os.path.join(AG, "JUDGE_OFF")) else now
by, cost = {}, 0.0
for p in sorted(glob.glob(os.path.join(AG, "out", "decisions", "decisions-*.jsonl")))[-2:]:
    for line in tail_lines(p, 20000):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if not isinstance(r, dict) or float(r.get("t") or 0) < off_at:
            continue
        k = (str(r.get("branch")), str(r.get("kind")), str(r.get("by") or "model"))
        by[k] = by.get(k, 0) + 1
        cost += float(r.get("cost_usd") or 0.0)
print(f"  решений после выключателя: {sum(by.values())}, стоимость {cost:.4f} $")
for k, n in sorted(by.items()):
    print(f"    ветка {k[0]}, вид {k[1]}, решает {k[2]}: {n}")
try:
    with open(os.path.join(AG, "out", "model_books.json"), encoding="utf-8") as f:
        reg = json.load(f)
    print("  книги модели живые:", [b["id"] for b in reg.get("books", []) if b.get("status") == "live"],
          "; отставлено:", sum(1 for b in reg.get("books", []) if b.get("status") == "retired"))
except (OSError, ValueError) as e:
    print(f"  реестр книг модели не читается: {e}")

print("\n== процессы и сторож ==")
ps = subprocess.run(["ps", "-eo", "pid,etimes,rss,args"], capture_output=True, text=True).stdout.splitlines()
for pat in ("run_paper.py", "run_pair.py", "run_short.py", "gate_books.py", "path_review.py", "lessons.py",
            "entry_search.py", "close_search.py", "factory/cycle.py", "gate_run.py", "s8_loop/train.py",
            "b1_book/collect.py", "bot live", "bot ladder"):
    hit = [l for l in ps if pat in l and "archive_check" not in l]
    print(f"  {pat:20s} {'идёт: ' + '; '.join(' '.join(l.split()[:3]) for l in hit[:2]) if hit else 'не идёт'}")
wd = tail_lines(os.path.join(ROOT, "research", "b1_book", "out", "watchdog.log"), 400)
keys = ("длинн", "общий", "коротк", "суд", "gate", "урок", "lessons", "фабрик", "путей", "архив", "книг модел")
print("  сторож, последние строки по книгам и судье:")
for l in [x for x in wd if any(k in x for k in keys)][-14:]:
    print("    " + l[:230])
for nm, p in (("фабрика", os.path.join(ROOT, "research", "factory", "out", "cycle.log")),
              ("длинные", os.path.join(ROOT, "research", "dca_paper", "out", "paper.log")),
              ("общий счёт", os.path.join(ROOT, "research", "dca_paper", "out", "pair.log")),
              ("короткие", os.path.join(ROOT, "research", "dca_paper", "out", "short.log"))):
    tl = tail_lines(p, 3)
    try:
        age = f"изменён {ts(os.path.getmtime(p))}"
    except OSError:
        age = "файла нет"
    print(f"  лог «{nm}» ({age}): {(tl[-1] if tl else '')[:200]}")
for nm in ("DCA-paper.json", "DCA-pair.json", "DCA-short.json"):
    p = os.path.join(ROOT, "research", "dca_paper", "out", nm)
    try:
        print(f"  {nm}: изменён {ts(os.path.getmtime(p))}")
    except OSError:
        print(f"  {nm}: нет")
