"""Книга `h24r` только на самых оборотных монетах: замер кассой (владелец 29.12).

Вопрос владельца после разбора по типам активов: «мы можем взять тогда
топ-20 по обороту и завести зеркальную книгу? Я так понимаю, на ней
статистика получается намного выше, чем сейчас, правильно?»

Разбор (`asset_types.py`) считал доход НА СДЕЛКУ на равном билете. Книга
живёт кассой: меньше ног в часе — крупнее каждая, потолок на имя, очередь
денег. Поэтому ответ «выше ли статистика» даёт только прогон кассы.

ПРАВИЛО, как его сможет исполнять живая книга (объявлено до прогона):
  оборот монеты = сумма покупок и продаж за 24 часа СТРОГО ДО часа
  сигнала (часы h−24 … h−1): час сигнала в момент решения ещё пишется по
  именам, и ранг по нему судил бы по успевшим (урок 16.10). Меньше 12
  записанных часов из 24 — оборот не измерен, нога не проходит. Место —
  среди крипто-контрактов записи (не-крипто по разметке площадки вне
  счёта). Нога `h24r` берётся, если место ≤ K.

Варианты ровно два, оба объявлены до прогона: K = 20 (слова владельца) и
K = 50 (гипотеза из разбора). Рядом — книга как есть.

Что печатается по каждому: итог кассы на 6000 $ (2 руки × 3000 $, сложный
процент, как записанная книга), он же с funding, половины окна (до 01.11
и с 01.11), просадка, число сделок, доход на вложенный доллар, худшая
сделка, итог без лучшего имени.

НУЛЬ: случайный отбор ТОГО ЖЕ числа ног из `h24r` (в каждой половине окна
своё число), прогон кассы, SEEDS зёрен. Фильтр, режущий сделки, обязан
побить случайный отбор того же размера, а не саму книгу.

ПОРОГИ (объявлены до прогона, право на итерацию одно). Вариант «лучше
случайного отбора», если итог с funding выше 95-го процентиля нуля на
всём окне И выше медианы нуля в КАЖДОЙ половине. «Лучше книги», если к
тому же итог с funding выше книги в каждой половине и просадка не глубже
просадки книги больше чем на 5 п.п. депозита.
"""
import json
import os
import random
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "b1_book"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "dca_paper"))

import books as BK                                            # noqa: E402
import trades as TR                                           # noqa: E402
import s8_app as SA                                           # noqa: E402
import side_split as SS                                       # noqa: E402
import h24_short_real as HR                                   # noqa: E402
import h24_short_lab as LAB                                   # noqa: E402
import asset_types as AT                                      # noqa: E402
import repeat_rule as RPT                                     # noqa: E402
import turn_rule as TRN                                       # noqa: E402

OUT = os.path.join(HERE, "out")
BOOK = "h24r"
TOPS = (TRN.TOP, 50)
DEPOSIT = 6000.0
SEEDS = 100
SPLIT = LAB.SPLIT
DD_SLACK = 0.05
MEM_LIMIT_MB = 2500


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def rank_before(X, M, sym, hour_label):
    """Место имени по обороту за 24 ч СТРОГО до часа сигнала; None — не измерено.

    Правилом книги `h24rt` (`turn_rule.py`) — тем же, что зовёт цикл.
    """
    h0 = RPT.hour_ts(hour_label)
    if h0 is None:
        return None
    return TRN.rank_before(X.turn24, X.crypto, M.row.get(sym), HR.hour_ix(h0))


def measure(trades, man, hold, fund_of):
    """Прогон кассы на наборе ног и его итоги; сделки правятся на месте.

    Просадка — по дневному ряду денег С funding, той же формулой, что у
    страниц (`book_stats._dd`). Сверка: сумма денег ног руки обязана дать
    её итог кассы — расхождение идёт в ошибки отчёта.
    """
    bal = SA.recash(trades, man, DEPOSIT, "compound", hold, min_size=None)
    closed = SA.split(trades)["closed"]
    usd = fnd = size_sum = 0.0
    half = [0.0, 0.0]
    by_name, by_day, by_arm = {}, {}, {}
    worst = None
    sizes = []
    for t in closed:
        m = SA.money_of(t)
        size = float(t.get("size") or 0.0)
        fb = fund_of(t["sym"], HR.t_in_of(t), HR.t_out_of(t))
        f = size * fb / 1e4 if fb is not None else 0.0
        usd += m
        fnd += f
        size_sum += size
        sizes.append(size)
        half[0 if float(t["opened_at"]) < SPLIT else 1] += m + f
        by_name[t["sym"]] = by_name.get(t["sym"], 0.0) + m + f
        day = int(float(HR.t_out_of(t)) // 86400)
        by_day[day] = by_day.get(day, 0.0) + m + f
        arm = t.get("arm") or "gbm"
        by_arm[arm] = by_arm.get(arm, 0.0) + m
        if size:
            r = (m + f) / size
            worst = r if worst is None else min(worst, r)
    errors = []
    for a in SA.ARMS:
        want = float(bal.get(a, DEPOSIT / len(SA.ARMS))) - DEPOSIT / len(SA.ARMS)
        if abs(by_arm.get(a, 0.0) - want) > 0.02:
            errors.append(f"рука {a}: сумма ног {by_arm.get(a, 0.0):.2f} $ не равна итогу кассы {want:.2f} $")
    best = max(by_name.values()) if by_name else 0.0
    sizes.sort()
    return {"n": len(closed), "names": len(by_name), "final": usd / DEPOSIT,
            "final_f": (usd + fnd) / DEPOSIT, "fund": fnd / DEPOSIT,
            "h1": half[0] / DEPOSIT, "h2": half[1] / DEPOSIT,
            "max_dd": (SA.BS._dd([by_day[d] for d in sorted(by_day)], DEPOSIT) if by_day else None),
            "per_usd": ((usd + fnd) / size_sum if size_sum else None), "worst": worst,
            "wo_best": (usd + fnd - best) / DEPOSIT,
            "size_med": (sizes[len(sizes) // 2] if sizes else None), "errors": errors}


def pct(xs, q):
    xs = sorted(xs)
    k = (len(xs) - 1) * q
    lo = int(k)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def _p(x, nd=1):
    return "—" if x is None else f"{100.0 * x:+.{nd}f} %"


def report(res):
    b = res["book"]
    L = ["# Книга `h24r` только на самых оборотных монетах: замер кассой", "",
         f"Считано {res['computed_at']} UTC. Касса {DEPOSIT:.0f} $ (2 руки × 3000 $), сложный процент, как у "
         "записанной книги. Оборот — за 24 часа строго до часа сигнала. Половины окна: до 01.11 и с 01.11. "
         f"Нуль — {SEEDS} случайных отборов того же числа ног из `h24r`, каждый прогоном кассы.", "",
         f"Сверка: прогон книги как есть дал {_p(b['final'], 2)} без funding по закрытым сделкам; записанная книга "
         f"на диске {res['disk']} (с открытыми позициями). Ног книги {res['legs']}, место по обороту не измерено у {res['unranked']}.", ""]
    for e in res["errors"]:
        L.append(f"**ОШИБКА**: {e}")
    L += ["| вариант | сделок | имён | итог без funding | funding | **итог с funding** | 1-я половина | "
          "2-я половина | просадка с funding | на вложенный $ | худшая сделка | без лучшего имени | медианная нога |",
          "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
    rows = [("книга как есть", b)] + [(f"топ-{k} по обороту", res["tops"][str(k)]["own"]) for k in TOPS]
    for name, r in rows:
        L.append(f"| {name} | {r['n']} | {r['names']} | {_p(r['final'])} | {_p(r['fund'])} | "
                 f"**{_p(r['final_f'])}** | {_p(r['h1'])} | {_p(r['h2'])} | {_p(r['max_dd'])} | "
                 f"{_p(r['per_usd'], 2)} | {_p(r['worst'], 0)} | {_p(r['wo_best'])} | "
                 f"{'—' if r['size_med'] is None else format(r['size_med'], '.0f') + ' $'} |")
    L += ["", "## Против случайного отбора того же размера", "",
          "| вариант | итог с funding | нуль: медиана | нуль: 5–95 % | доля нулей не хуже | "
          "1-я половина против медианы нуля | 2-я половина против медианы нуля | просадка: нуль, медиана |",
          "|---|--:|--:|--:|--:|--:|--:|--:|"]
    for k in TOPS:
        t = res["tops"][str(k)]
        z = t["null"]
        L.append(f"| топ-{k} | {_p(t['own']['final_f'])} | {_p(z['med'])} | {_p(z['lo'])} … {_p(z['hi'])} | "
                 f"{z['share']:.2f} | {_p(t['own']['h1'])} / {_p(z['h1_med'])} | "
                 f"{_p(t['own']['h2'])} / {_p(z['h2_med'])} | {_p(z['dd_med'])} |")
    L += ["", "## Вердикт по порогам, объявленным до прогона", ""]
    for k in TOPS:
        L.append(f"- топ-{k}: {res['tops'][str(k)]['verdict']}")
    return "\n".join(L) + "\n"


def verdict(own, z, book):
    beat_null = own["final_f"] > z["hi"] and own["h1"] > z["h1_med"] and own["h2"] > z["h2_med"]
    beat_book = (own["h1"] > book["h1"] and own["h2"] > book["h2"]
                 and own["max_dd"] is not None and book["max_dd"] is not None
                 and abs(own["max_dd"]) <= abs(book["max_dd"]) + DD_SLACK)
    if beat_null and beat_book:
        return "лучше случайного отбора того же размера и лучше книги в обеих половинах"
    if beat_null:
        why = []
        if not (own["h1"] > book["h1"] and own["h2"] > book["h2"]):
            why.append("итог не выше книги в обеих половинах")
        if not (own["max_dd"] is not None and book["max_dd"] is not None
                and abs(own["max_dd"]) <= abs(book["max_dd"]) + DD_SLACK):
            why.append("просадка глубже предела")
        return "лучше случайного отбора того же размера, но не лучше книги: " + "; ".join(why)
    return "НЕ отличим от случайного отбора того же размера"


def main():
    t_start = time.time()
    try:
        with open("/proc/meminfo") as f:
            avail = next(int(x.split()[1]) // 1024 for x in f if x.startswith("MemAvailable"))
    except (OSError, StopIteration):
        avail = None
    if avail is not None and avail < 3000:
        print(f"свободной памяти {avail} МБ < 3000 — прогон не начат, чтобы не мешать циклу")
        return
    mdir = os.path.join(OUT, BK.dirs()[BOOK])
    trades, man = SS.load_trades(mdir, log=log)
    if not trades:
        print(f"{BOOK}: сделок нет ({mdir}) — замера нет")
        return
    hold = SS.book_hold(man)
    disk = []
    for a in SA.ARMS:
        try:
            with open(os.path.join(mdir, f"account_{a}.json"), encoding="utf-8") as f:
                disk.append(float(json.load(f).get("balance")))
        except (OSError, ValueError, TypeError):
            disk.append(None)
    disk_txt = ("счёта нет" if None in disk
                else f"{100.0 * (sum(disk) - DEPOSIT) / DEPOSIT:+.2f} % ({sum(disk):.2f} $)")
    import costs as C                                         # noqa: E402
    ctx = C.context(log=log)
    if ctx.get("error") or not ctx.get("funding"):
        print(f"funding не загружен: {ctx.get('error')} — прогон остановлен")
        return
    funding, to_asset = ctx["funding"], ctx["to_asset"]

    def fund_of(sym, a, b):
        return HR.funding_bp(funding.get(to_asset.get(sym, sym)), a, b)
    inst = AT.instruments()
    names = {d for d in os.listdir(HR.SUMMARY_DIR) if os.path.isdir(os.path.join(HR.SUMMARY_DIR, d))}
    M = LAB.Mats(HR.SUMMARY_DIR, names)
    if AT.mem_mb() > MEM_LIMIT_MB:
        print(f"память {AT.mem_mb():.0f} МБ выше предела {MEM_LIMIT_MB} — стоп")
        return
    X = AT.Cross(M, inst)
    legs = [t for t in trades if t.get("opened_at") is not None]
    rk = [rank_before(X, M, t["sym"], t.get("hour")) for t in legs]
    unranked = sum(1 for r in rk if r is None)
    log(f"ног {len(legs)}, место не измерено у {unranked}, память {AT.mem_mb():.0f} МБ")
    res = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "legs": len(legs),
           "unranked": unranked, "disk": disk_txt, "tops": {}, "errors": []}
    res["book"] = measure(legs, man, hold, fund_of)
    res["errors"] += res["book"].pop("errors")
    log(f"книга как есть: {_p(res['book']['final'], 2)}, с funding {_p(res['book']['final_f'], 2)}")
    half = [0 if float(t["opened_at"]) < SPLIT else 1 for t in legs]
    for k in TOPS:
        keep = [j for j, r in enumerate(rk) if r is not None and r <= k]
        own = measure([legs[j] for j in keep], man, hold, fund_of)
        res["errors"] += own.pop("errors")
        need = [sum(1 for j in keep if half[j] == h) for h in (0, 1)]
        pool = [[j for j in range(len(legs)) if half[j] == h] for h in (0, 1)]
        runs = []
        for seed in range(SEEDS):
            rng = random.Random(2000 + seed)
            pick = sorted(rng.sample(pool[0], need[0]) + rng.sample(pool[1], need[1]))
            r = measure([legs[j] for j in pick], man, hold, fund_of)
            r.pop("errors")
            runs.append(r)
        fin = [r["final_f"] for r in runs]
        z = {"med": pct(fin, 0.5), "lo": pct(fin, 0.05), "hi": pct(fin, 0.95),
             "share": sum(1 for v in fin if v >= own["final_f"]) / len(fin),
             "h1_med": pct([r["h1"] for r in runs], 0.5), "h2_med": pct([r["h2"] for r in runs], 0.5),
             "dd_med": pct([r["max_dd"] for r in runs if r["max_dd"] is not None], 0.5)}
        res["tops"][str(k)] = {"own": own, "null": z, "n_keep": len(keep),
                               "verdict": verdict(own, z, res["book"])}
        log(f"топ-{k}: ног {len(keep)}, итог с funding {_p(own['final_f'])}, нуль {_p(z['med'])} "
            f"({_p(z['lo'])} … {_p(z['hi'])}), {time.time() - t_start:.0f} с")
    text = report(res)
    os.makedirs(OUT, exist_ok=True)
    for name, body in (("TURN-rank-test.json", json.dumps(res, ensure_ascii=False, default=str)),
                       ("TURN-rank-test.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)
    print(f"готово за {time.time() - t_start:.0f} с, пик памяти {AT.mem_mb():.0f} МБ")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"),
                    "S8: h24r на самых оборотных монетах, замер кассой (TURN-rank-test)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
