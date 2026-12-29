"""Замер правила минимального ордера 5 $ на малом депозите (владелец 29.12).

Вопрос владельца: «Давай посмотрим, затестим, что лучше. Разрешить один
минимальный ордер на имя сверх лимита 10 %. Или же просто пропускать
именно на бюджете $100 сделки такие».

Три варианта правила, каждый — ПРОГОН КАССЫ (`trades.account`) на тех же
сделках книги, а не пересчёт чисел:

  skip — нога мельче 5 $ не открывается вовсе (без подъёма);
  bump — действовало до решения 29.12: нога мельче 5 $ поднята до 5 $; не влезла в
         свободные деньги или в потолок имени (10 % счёта) — не открыта;
  over — как bump, но потолок имени не ниже одного минимального ордера:
         один ордер 5 $ на имя разрешён и там, где 10 % счёта меньше 5 $.

Чем варианты могут отличаться, известно ДО прогона из арифметики: на
депозите 100 $ рука = 50 $, потолок имени = 5 $ ровно. У билета (fixed)
база постоянна, потолок всегда 5 $ — over и bump обязаны совпасть (это
проверка прогона, а не результат). У сложного процента потолок падает
ниже 5 $, как только счёт руки ниже 50 $, — тогда bump не открывает
ничего, over продолжает.

Нуль порядка. На 100 $ рука держит не больше 10 ног по 5 $, а выборов в
час десятки: деньги достаются первым по порядку листа. Чтобы не судить
правило по одной удаче порядка, каждый вариант считается ещё на SEEDS
случайных порядках ног внутри часа; печатается медиана и полоса 5–95 %.

ПОРОГИ ОБЪЯВЛЕНЫ ДО ПРОГОНА (право на итерацию одно):

  П1 «ячейка живая»: последний вход с деньгами не старше 3 суток от
     конца окна И в среднем открыто не меньше 5 ног.
  П2 «деньги»: over лучше bump, если медиана итога по порядкам выше в
     ОБЕИХ половинах окна и полосы 5–95 % на всём окне не пересекаются
     (и наоборот). Иначе — «в деньгах неразличимы».
  П3 «риск»: просадка over не глубже просадки bump больше чем на 5 п.п.
     депозита. Рядом печатается худшая доля одного имени в счёте руки.

Вердикт ячейки выводится из П1–П3 кодом (`verdict`), а не стоит рядом.
Funding в деньгах этих книг не учтён — как и в ячейках приложения.
"""
import json
import os
import random
import resource
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "out")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "b1_book"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "dca_paper"))

import books as BK                                            # noqa: E402
import trades as TR                                           # noqa: E402
import s8_app as SA                                           # noqa: E402
import side_split as SS                                       # noqa: E402

BOOKS = ("h24", "h24r")
DEPOSIT = 100.0                 # предмет вопроса
REFERENCE = 1000.0              # для сравнения: порядок листа, без нуля порядка
SIZINGS = ("compound", "fixed")
SEEDS = 30
VARIANTS = (
    ("skip", "мельче 5 $ не открывается", {"min_bump": False}),
    # ручка названа явно: с решения владельца 29.12 ячейки считаются `over`
    ("bump", "поднять до 5 $ в пределах потолка имени (действовало до решения 29.12)",
     {"min_over_cap": False}),
    ("over", "поднять до 5 $, один ордер на имя сверх потолка", {"min_over_cap": True}),
)
ALIVE_LAST_DAYS = 3.0           # П1
ALIVE_MIN_OPEN = 5.0            # П1
DD_SLACK = 0.05                 # П3: доля депозита
MEM_LIMIT_MB = 1500             # самоостанов: рядом идёт цикл


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def mem_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    lo = int(k)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def light(trades, balances, deposit, t0, t1):
    """Итог одного прогона кассы: деньги, половины окна, жизнь ячейки."""
    mid = (t0 + t1) / 2.0
    closed = SA.split(trades)["closed"]
    usd = h1 = h2 = size_sum = held = 0.0
    for t in closed:
        m = SA.money_of(t)
        ts = TR.money_ts(t) or 0.0
        usd += m
        if ts < mid:
            h1 += m
        else:
            h2 += m
        size_sum += float(t.get("size") or 0.0)
        held += max(0.0, ts - float(t.get("opened_at") or ts))
    funded = [t for t in trades if SA.sized(t)]
    last = max((float(t.get("opened_at") or 0.0) for t in funded), default=None)
    # худший счёт руки по моментам денег: от него доля одного ордера в счёте
    low = {}
    for a in SA.ARMS:
        bal = worst = deposit / len(SA.ARMS)
        for t in sorted((t for t in closed if (t.get("arm") or "gbm") == a),
                        key=lambda t: TR.money_ts(t) or 0.0):
            bal += SA.money_of(t)
            worst = min(worst, bal)
        low[a] = worst
    final = (sum(balances.values()) - deposit) / deposit
    return {
        "final": final, "usd": usd, "h1": h1 / deposit, "h2": h2 / deposit,
        "n": len(closed), "funded": len(funded),
        "edge_bp": (1e4 * usd / size_sum if size_sum else None),
        "avg_open": (held / (t1 - t0) if t1 > t0 else None),
        "last_age_d": ((t1 - last) / 86400.0 if last else None),
        "arm_low": min(low.values()),
        "name_share": (SA.MIN_SIZE / min(low.values()) if min(low.values()) > 0 else None),
    }


def run_cell(key, trades, man, hold, deposit, sizing, core, t0, t1, full=False):
    bal = SA.recash(trades, man, deposit, sizing, hold, **core)
    out = light(trades, bal, deposit, t0, t1)
    if full:
        st = SA.state_of(key, trades, man, now=t1, deposit=deposit, sizing=sizing, balances=bal)
        a = st["all"] or {}
        out.update({"max_dd": a.get("max_dd"), "picks": st["legs"], "no_size": st["skipped"],
                    "bumped": st["bumped"],
                    # сверка «сумма ног = итог кассы»; проверка «мельче пола» к skip
                    # и к прогону без правила неприменима и здесь не судится
                    "errors": [e for e in st["errors"] if "сумма ног" in e]})
    return out


def alive(r):
    return (r["last_age_d"] is not None and r["last_age_d"] <= ALIVE_LAST_DAYS
            and (r["avg_open"] or 0.0) >= ALIVE_MIN_OPEN)


def band(runs, field="final"):
    v = [r[field] for r in runs]
    return {"med": pct(v, 0.5), "lo": pct(v, 0.05), "hi": pct(v, 0.95), "n": len(v)}


def verdict(nat, seeds):
    """Вердикт ячейки из П1–П3: (слова, критерии)."""
    b, o = nat["bump"], nat["over"]
    bb, ob = band(seeds["bump"]), band(seeds["over"])
    halves = {h: (pct([r[h] for r in seeds["over"]], 0.5), pct([r[h] for r in seeds["bump"]], 0.5))
              for h in ("h1", "h2")}
    over_up = all(x > y for x, y in halves.values()) and ob["lo"] > bb["hi"]
    bump_up = all(x < y for x, y in halves.values()) and bb["lo"] > ob["hi"]
    risk_ok = (o["max_dd"] is not None and b["max_dd"] is not None
               and abs(o["max_dd"]) <= abs(b["max_dd"]) + DD_SLACK)
    crit = {"alive_bump": alive(b), "alive_over": alive(o), "over_up": over_up,
            "bump_up": bump_up, "risk_ok": risk_ok, "halves": halves, "band_bump": bb,
            "band_over": ob}
    if over_up and risk_ok:
        words = "over лучше: деньги выше в обеих половинах, полосы не пересекаются, риск в пределе"
    elif bump_up:
        words = "bump лучше: деньги выше в обеих половинах, полосы не пересекаются"
    elif alive(o) and not alive(b):
        words = ("в деньгах неразличимы; over держит ячейку живой, bump — нет"
                 + ("" if risk_ok else "; просадка over глубже предела"))
    elif alive(o) == alive(b):
        words = "неразличимы: ни деньгами, ни жизнью ячейки"
    else:
        words = "в деньгах неразличимы; bump держит ячейку живой, over — нет"
    return words, crit


def _p(x, nd=1):
    return "—" if x is None else f"{100.0 * x:+.{nd}f} %"


def _s(x, nd=0):
    """Доля без знака (порог, а не движение)."""
    return "—" if x is None else f"{100.0 * x:.{nd}f} %"


def _f(x, nd=1):
    return "—" if x is None else f"{x:.{nd}f}"


def report(res):
    L = ["# Минимальный ордер 5 $ на депозите 100 $: что лучше",
         "",
         f"Считано {res['computed_at']} UTC. Funding в деньгах не учтён. "
         f"Нуль порядка: {SEEDS} случайных порядков ног внутри часа.",
         "",
         "Варианты: **skip** — мельче 5 $ не открывается; **bump** — поднять до 5 $ в пределах "
         "потолка имени 10 % (действовало до решения 29.12); **over** — то же, но один ордер 5 $ на имя "
         "разрешён и сверх потолка.",
         "",
         "## Сверка прогона",
         ""]
    for k, c in res["check"].items():
        L.append(f"- `{k}`: сделок {c['legs']}, записанная книга {c['canon_usd']:+.2f} $ "
                 f"на {c['canon_deposit']:.0f} $; счёт на диске {c['disk']}; "
                 f"окно {c['from']} … {c['to']}")
    for e in res["errors"]:
        L.append(f"- **ОШИБКА**: {e}")
    if not res["errors"]:
        L.append("- сумма ног равна итогу кассы во всех прогонах")
    L.append("- fixed на 100 $: over и bump обязаны совпасть (потолок имени = 5 $ ровно) — "
             + ("совпали на порядке листа и на всех случайных порядках" if res["fixed_equal"]
                else "**НЕ совпали — прогон под вопросом, см. числа**"))
    for dep_key, title in (("cells", f"Депозит {DEPOSIT:.0f} $"),
                           ("reference", f"Для сравнения: депозит {REFERENCE:.0f} $ (порядок листа)")):
        L += ["", f"## {title}", "",
              "| книга | формат | вариант | итог | 1-я половина | 2-я половина | просадка | "
              "сделок | выборов без денег | в среднем открыто | последний вход, сут. назад | "
              "б.п. на вложенный $ | худший счёт руки | доля ордера в нём |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for cell in res[dep_key]:
            for v, _w, _c in VARIANTS:
                r = cell["nat"][v]
                L.append(
                    f"| {cell['book']} | {cell['sizing']} | {v} | {_p(r['final'])} | {_p(r['h1'])} | "
                    f"{_p(r['h2'])} | {_p(r.get('max_dd'))} | {r['n']} | "
                    f"{_s(r['no_size'] / r['picks']) if r.get('picks') else '—'} | "
                    f"{_f(r['avg_open'])} | {_f(r['last_age_d'])} | {_f(r['edge_bp'])} | "
                    f"{_f(r['arm_low'], 2)} $ | {_s(r['name_share'], 1)} |")
    L += ["", f"## Нуль порядка на {DEPOSIT:.0f} $: {SEEDS} случайных порядков", "",
          "| книга | формат | вариант | медиана итога | полоса 5–95 % | порядок листа | "
          "медиана 1-й половины | медиана 2-й половины | доля порядков с живой ячейкой |",
          "|---|---|---|---|---|---|---|---|---|"]
    for cell in res["cells"]:
        for v in ("bump", "over"):
            runs = cell["seeds"][v]
            b = band(runs)
            L.append(f"| {cell['book']} | {cell['sizing']} | {v} | {_p(b['med'])} | "
                     f"{_p(b['lo'])} … {_p(b['hi'])} | {_p(cell['nat'][v]['final'])} | "
                     f"{_p(pct([r['h1'] for r in runs], 0.5))} | {_p(pct([r['h2'] for r in runs], 0.5))} | "
                     f"{_s(sum(1 for r in runs if alive(r)) / len(runs))} |")
    L += ["", "## Вердикт по порогам, объявленным до прогона", ""]
    for cell in res["cells"]:
        L.append(f"- `{cell['book']}` {cell['sizing']}: {cell['verdict']}")
    return "\n".join(L) + "\n"


def main():
    t_start = time.time()
    res = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "check": {},
           "errors": [], "cells": [], "reference": [], "fixed_equal": True}
    for key in BOOKS:
        mdir = os.path.join(OUT, BK.dirs()[key])
        trades, man = SS.load_trades(mdir, log=log)
        if not trades:
            print(f"{key}: сделок нет ({mdir}) — замера нет")
            return
        hold = SS.book_hold(man)
        ts = [float(t["opened_at"]) for t in trades if t.get("opened_at") is not None]
        t0, t1 = min(ts), time.time()
        canon = SA.canon_of(key, trades, man)
        disk = []
        for a in SA.ARMS:
            try:
                with open(os.path.join(mdir, f"account_{a}.json"), encoding="utf-8") as f:
                    disk.append(f"{a} {json.load(f).get('balance'):.2f} $")
            except (OSError, ValueError, TypeError):
                disk.append(f"{a} — счёта нет")
        res["check"][key] = {"legs": len(trades), "canon_usd": canon["usd"],
                             "canon_deposit": canon["deposit"], "disk": "; ".join(disk),
                             "from": time.strftime("%Y-%m-%d", time.gmtime(t0)),
                             "to": time.strftime("%Y-%m-%d", time.gmtime(t1))}
        log(f"{key}: сделок {len(trades)}, записанная книга {canon['usd']:+.2f} $, диск {disk}")
        for dep, bucket in ((DEPOSIT, "cells"), (REFERENCE, "reference")):
            for sizing in SIZINGS:
                cell = {"book": key, "sizing": sizing, "deposit": dep, "nat": {}, "seeds": {}}
                for v, _w, core in VARIANTS:
                    r = run_cell(key, trades, man, hold, dep, sizing, core, t0, t1, full=True)
                    res["errors"] += r.pop("errors")
                    cell["nat"][v] = r
                    log(f"{key} {dep:.0f} {sizing} {v}: итог {_p(r['final'])}, сделок {r['n']}, "
                        f"открыто в среднем {_f(r['avg_open'])}, память {mem_mb():.0f} МБ")
                if sizing == "fixed" and dep == DEPOSIT:
                    same = abs(cell["nat"]["bump"]["usd"] - cell["nat"]["over"]["usd"]) < 1e-9
                    res["fixed_equal"] = res["fixed_equal"] and same
                if bucket == "cells":
                    for v, _w, core in VARIANTS:
                        if v == "skip":
                            continue
                        runs = []
                        for seed in range(SEEDS):
                            # порядок — от листа и от зерна, один и тот же у обоих
                            # вариантов: сравнение парное, шум порядка общий
                            order = list(trades)
                            random.Random(1000 + seed).shuffle(order)
                            runs.append(run_cell(key, order, man, hold, dep, sizing, core, t0, t1))
                            if mem_mb() > MEM_LIMIT_MB:
                                print(f"память {mem_mb():.0f} МБ выше предела {MEM_LIMIT_MB} — стоп")
                                return
                        cell["seeds"][v] = runs
                        b = band(runs)
                        log(f"{key} {dep:.0f} {sizing} {v}: {SEEDS} порядков, медиана {_p(b['med'])}, "
                            f"полоса {_p(b['lo'])} … {_p(b['hi'])}, {time.time() - t_start:.0f} с")
                    if sizing == "fixed":
                        res["fixed_equal"] = res["fixed_equal"] and all(
                            abs(x["usd"] - y["usd"]) < 1e-9
                            for x, y in zip(cell["seeds"]["bump"], cell["seeds"]["over"]))
                    cell["verdict"], cell["criteria"] = verdict(cell["nat"], cell["seeds"])
                res[bucket].append(cell)
        del trades
    text = report(res)
    os.makedirs(OUT, exist_ok=True)
    for name, body in (("MIN-order-test.json", json.dumps(res, ensure_ascii=False, default=str)),
                       ("MIN-order-test.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)
    print(f"готово за {time.time() - t_start:.0f} с, пик памяти {mem_mb():.0f} МБ")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"),
                    "S8: замер правила минимального ордера на 100 $ (MIN-order-test)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
