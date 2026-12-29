#!/usr/bin/env python3
"""Сработавший предел убытка против цены маркировки биржи: фитиль ряда или ликвидация (29.12).

Замер `short_cap_books.py` показал: у шортов по повтору предел срабатывает
десятки раз на сделках, которые к сроку вернулись почти в ноль. Часовой
максимум сводки (`mid_high`) — максимум посекундных середин стакана И цен
принтов: одна сделка по дикой цене даёт «максимум», которого биржа не
увидит. Биржа ликвидирует по цене МАРКИРОВКИ.

Проверка (объявлена в журнале до прогона): для каждой сделки выборок
`h24r` (шорт, повтор ≥ 12, 24 ч) и `h48b` (шорт против повтора покупки ≥ 12,
48 ч), у которой сработал предел по ряду сводки, берутся часовые свечи
Bybit цены маркировки и последней цены за срок сделки. Срабатывание
ПОДТВЕРЖДЕНО, если максимум цены маркировки дошёл до входа × 1.95 (в час
входа — закрытие). Калибровка: медиана |наше закрытие / закрытие свечи − 1|
по всем взятым часам обязана быть мала — иначе часы сдвинуты. Сделка без
свечей — «не измерено».

Запуск на VPS: run research/s8_loop/cap_wick_check.py
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "dca_paper"))
import asset_types as AT                                      # noqa: E402
import buy_repeat_cap as CAP                                  # noqa: E402
import h24_long_lab as G                                      # noqa: E402
import h24_short_lab as LAB                                   # noqa: E402
import h24_short_real as HR                                   # noqa: E402
import long_repeat_short as RL                                # noqa: E402
import short_cap_books as SC                                  # noqa: E402

OUT = os.path.join(HERE, "out")
BASE, HOUR = HR.BASE, HR.HOUR
TICKET = HR.TICKET
LIQ_UP = CAP.LIQ_UP
REP_MIN = 12
ALIGN_MAX = 0.01                  # калибровка: медианное расхождение закрытий не больше 1 %
PAUSE_S = 0.12
MEM_LIMIT_MB = 2500
URLS = {"mark": "https://api.bybit.com/v5/market/mark-price-kline?category=linear&symbol={s}&interval=60&start={a}&end={b}&limit=200",
        "last": "https://api.bybit.com/v5/market/kline?category=linear&symbol={s}&interval=60&start={a}&end={b}&limit=200"}
SAMPLES = (("h24r", "repeat: шорт, повтор ≥ 12, 24 ч", 24), ("h48b", "buy repeat: шорт против повтора покупки ≥ 12, 48 ч", 48))


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def fetch(kind, sym, k0, k1):
    """{номер часа: (максимум, закрытие)} свечей Bybit за часы k0…k1; отказ или пусто — {}."""
    url = URLS[kind].format(s=sym, a=int((BASE + k0 * HOUR) * 1000), b=int((BASE + k1 * HOUR) * 1000))
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "algoth-research/1"})
        doc = json.loads(urllib.request.urlopen(req, timeout=20).read())
    except Exception:                                         # noqa: BLE001
        return None
    out = {}
    for r in (doc.get("result") or {}).get("list") or []:
        try:
            out[int((int(r[0]) / 1000.0 - BASE) // HOUR)] = (float(r[2]), float(r[4]))
        except (IndexError, TypeError, ValueError):
            continue
    return out


def hit_hour(bars, p0, h0, last, liq=LIQ_UP):
    """Первый час срока, где ряд дошёл до предела: в час входа судится закрытие. → час | None; нет свечей — "нет"."""
    lvl = p0 * (1.0 + liq)
    seen = False
    for k in range(h0, last + 1):
        b = bars.get(k)
        if b is None:
            continue
        seen = True
        top = b[1] if k == h0 else max(b[0], b[1])
        if top >= lvl:
            return k
    return None if seen else "нет"


def judge(trig, M, get=fetch, pause=PAUSE_S):
    """trig: [(сделка, срок ч, база $, час срабатывания по сводке)] → строки и расхождения закрытий."""
    rows, drift = [], []
    cache = {}
    for t, horizon, base_usd, k_own in trig:
        sym, p0 = t["sym"], HR.entry_px(t)
        h0, last = LAB.hour_ix(HR.t_in_of(t)), LAB.hour_ix(float(t["opened_at"])) + horizon - 1
        bars = {}
        for kind in ("mark", "last"):
            key = (kind, sym, h0, last)
            if key not in cache:
                cache[key] = get(kind, sym, h0, last)
                if pause:
                    time.sleep(pause)
            bars[kind] = cache[key]
        i = M.row.get(sym)
        own_hi = float(M.m["mid_high"][i, k_own]) if i is not None else None
        own_cl = float(M.m["mid_close"][i, k_own]) if i is not None else None
        row = {"sym": sym, "k": k_own, "hour": time.strftime("%Y-%m-%d %H", time.gmtime(BASE + k_own * HOUR)),
               "p0": p0, "base_usd": round(base_usd, 2), "own_up": None if own_hi is None else round(own_hi / p0 - 1.0, 3),
               "own_close_up": None if own_cl is None or own_cl != own_cl else round(own_cl / p0 - 1.0, 3)}
        for kind in ("mark", "last"):
            b = bars[kind]
            if not b:
                row[kind] = "не измерено"
                row[kind + "_up"] = None
                continue
            h = hit_hour(b, p0, h0, last)
            row[kind] = "не измерено" if h == "нет" else ("да" if h is not None else "нет")
            tops = [max(v) if k != h0 else v[1] for k, v in b.items() if h0 <= k <= last]
            row[kind + "_up"] = round(max(tops) / p0 - 1.0, 3) if tops else None
            if kind == "last" and i is not None:
                for k, v in b.items():
                    c = float(M.m["mid_close"][i, k]) if 0 <= k < M.n_h else float("nan")
                    if c == c and v[1] > 0:
                        drift.append(abs(c / v[1] - 1.0))
        rows.append(row)
    return rows, drift


def tally(rows, base_all_usd):
    """Счёт выборки: подтверждено маркировкой, не подтверждено, не измерено; деньги трёх прочтений."""
    n = len(rows)
    yes = [r for r in rows if r["mark"] == "да"]
    no = [r for r in rows if r["mark"] == "нет"]
    unk = [r for r in rows if r["mark"] == "не измерено"]
    last_yes = sum(1 for r in rows if r["last"] == "да")
    own = sum(-TICKET - r["base_usd"] for r in rows)                   # предел по ряду сводки
    mark = sum(-TICKET - r["base_usd"] for r in yes)                   # предел по цене маркировки
    return {"n": n, "mark_yes": len(yes), "mark_no": len(no), "unmeasured": len(unk), "last_yes": last_yes,
            "base_usd": round(base_all_usd, 1), "cap_own_usd": round(base_all_usd + own, 1),
            "cap_mark_usd": round(base_all_usd + mark, 1),
            # не измеренные считаются сработавшими: цена страховки не занижается
            "cap_mark_worst_usd": round(base_all_usd + mark + sum(-TICKET - r["base_usd"] for r in unk), 1),
            "share_own": round((base_all_usd + own) / base_all_usd, 4) if base_all_usd > 0 else None,
            "share_mark": round((base_all_usd + mark) / base_all_usd, 4) if base_all_usd > 0 else None}


def sample(trades, feats, M, fund_of, horizon, now):
    """→ (сработавшие [(сделка, срок, база $, час)], Σ базы выборки $, сделок выборки)."""
    rep = np.array([f["repeats"] for f in feats]) >= REP_MIN
    base, _bw = CAP.table(trades, M, fund_of, now=now, open_ok=True, horizon=horizon)
    liq, lw = CAP.table(trades, M, fund_of, now=now, open_ok=True, horizon=horizon, liq=LIQ_UP)
    ok = rep & base.mask & liq.mask
    trig = []
    for j in np.where(ok)[0]:
        if lw[j] == CAP.WHY_LIQ:
            trig.append((trades[j], horizon, float(base.tot[j]) / 1e4 * TICKET, int(round((liq.exit[j] - BASE) / HOUR)) - 1))
    return trig, float(base.tot[ok].sum()) / 1e4 * TICKET, int(ok.sum())


def _u(x):
    return "—" if x is None else f"{x:+,.0f} $".replace(",", " ")


def _pc(x):
    return "—" if x is None else f"{x * 100:+.0f} %"


def words(t, align_ok):
    """Вывод словами — из чисел."""
    if not align_ok:
        return "калибровка часов НЕ прошла: проверке верить нельзя"
    if t["n"] == 0:
        return "срабатываний нет"
    if t["unmeasured"] * 2 > t["n"]:
        return "больше половины срабатываний не измерено: вывода нет"
    part = t["mark_yes"] / max(1, t["n"] - t["unmeasured"])
    if part >= 0.8:
        return "срабатывания настоящие: цена маркировки доходила до предела"
    if part <= 0.2:
        return "срабатывания — фитили ряда: цена маркировки до предела не доходила"
    return "смешано: часть срабатываний настоящая, часть — фитили ряда"


def report(res, meta):
    a = res["align"]
    med = "—" if a["median"] is None else f"{a['median'] * 100:.2f} %"
    L = ["# Сработавший предел убытка против цены маркировки Bybit", "",
         f"Прогон {meta['computed_at']} UTC · предел: вход × {1 + LIQ_UP:.2f} · свечи часовые · билет {TICKET:.0f} $.", "",
         f"Калибровка часов: медиана расхождения нашего закрытия часа с закрытием свечи Bybit "
         f"{med} по {a['n']} часам — "
         + ("прошла." if a["ok"] else f"НЕ ПРОШЛА (порог {ALIGN_MAX * 100:.0f} %)."), "",
         "| выборка | сделок | предел по ряду сводки | подтверждено ценой маркировки | не подтверждено | не измерено | по свече последней цены | вывод |",
         "|---|--:|--:|--:|--:|--:|--:|---|"]
    for key, lab, _h in SAMPLES:
        t = res["samples"][key]["tally"]
        L.append(f"| {lab} | {res['samples'][key]['n_sample']} | {t['n']} | **{t['mark_yes']}** | {t['mark_no']} | {t['unmeasured']} | "
                 f"{t['last_yes']} | {words(t, a['ok'])} |")
    L += ["", "| выборка | Σ без предела | Σ с пределом по ряду сводки | Σ с пределом по цене маркировки | то же, не измеренные сочтены сработавшими |",
          "|---|--:|--:|--:|--:|"]
    for key, lab, _h in SAMPLES:
        t = res["samples"][key]["tally"]
        L.append(f"| {lab} | {_u(t['base_usd'])} | {_u(t['cap_own_usd'])} | **{_u(t['cap_mark_usd'])}** | {_u(t['cap_mark_worst_usd'])} |")
    for key, lab, _h in SAMPLES:
        rows = res["samples"][key]["rows"]
        L += ["", f"## {lab}: по монетам", "",
              "| монета | сработало | маркировка: да | рост по сводке в час срабатывания | рост по маркировке за срок (макс) | рост по последней цене за срок (макс) | Σ без предела |",
              "|---|--:|--:|--:|--:|--:|--:|"]
        by = {}
        for r in rows:
            d = by.setdefault(r["sym"], {"n": 0, "yes": 0, "own": [], "mark": [], "last": [], "usd": 0.0})
            d["n"] += 1
            d["yes"] += r["mark"] == "да"
            d["usd"] += r["base_usd"]
            for k in ("own", "mark", "last"):
                if r[k + "_up"] is not None:
                    d[k].append(r[k + "_up"])
        for s, d in sorted(by.items(), key=lambda kv: -kv[1]["n"])[:25]:
            L.append(f"| {s} | {d['n']} | {d['yes']} | {_pc(max(d['own']) if d['own'] else None)} | "
                     f"{_pc(max(d['mark']) if d['mark'] else None)} | {_pc(max(d['last']) if d['last'] else None)} | {_u(d['usd'])} |")
    L += ["", "## Чего проверка НЕ говорит", "",
          "- Свечи часовые: максимум цены маркировки внутри часа взят как есть, порядок событий внутри часа не виден.",
          "- Проверены только сделки, где предел сработал по ряду сводки. Считается, что цена маркировки не уходит выше "
          "максимума середины стакана и принтов: сделка, не сработавшая по сводке, по маркировке не проверялась.",
          "- Это проверка годности ряда для модели ликвидации, а не новый суд правила: вердикты замеров остаются как записаны.", ""]
    return "\n".join(L)


def main():
    t0 = time.time()
    try:
        with open("/proc/meminfo") as f:
            avail = next(int(x.split()[1]) // 1024 for x in f if x.startswith("MemAvailable"))
    except (OSError, StopIteration):
        avail = None
    if avail is not None and avail < 3000:
        print(f"свободной памяти {avail} МБ < 3000 — прогон не начат, чтобы не мешать циклу")
        return
    import costs as C                                         # noqa: E402
    ctx = C.context(log=log)
    if ctx.get("error") or not ctx.get("funding"):
        print(f"funding не загружен: {ctx.get('error')} — прогон остановлен")
        return
    funding, to_asset = ctx["funding"], ctx["to_asset"]

    def series_of(sym):
        return funding.get(to_asset.get(sym, sym))

    def fund_of(sym, a, b):
        return HR.funding_bp(series_of(sym), a, b)
    G.OUT = OUT
    _cs, shorts = G.load_side(HR.BOOK_DIR, "short")
    closed_l, longs = G.load_side(HR.BOOK_DIR, "long")
    if not shorts or not closed_l:
        print("сделок книги 24 ч нет — отчёт не пишется")
        return
    inst = AT.instruments()
    names = {d for d in os.listdir(HR.SUMMARY_DIR) if os.path.isdir(os.path.join(HR.SUMMARY_DIR, d))}
    M = LAB.Mats(HR.SUMMARY_DIR, names, fields=G.FIELDS)
    log(f"имён со сводками {len(M.row)}, память {AT.mem_mb():.0f} МБ")
    if AT.mem_mb() > MEM_LIMIT_MB:
        print(f"память {AT.mem_mb():.0f} МБ выше предела {MEM_LIMIT_MB} — стоп")
        return
    X = AT.Cross(M, inst)
    now = time.time()
    res = {"samples": {}}
    drift_all = []
    sets = {"h24r": ([SC.as_entry(t) for t in shorts if (t.get("px_live") or t.get("entry_px") or t.get("fill_in"))], shorts),
            "h48b": ([RL.as_short(t) for t in closed_l if (t.get("px_live") or t.get("entry_px"))], longs)}
    for key, lab, horizon in SAMPLES:
        trades, side_all = sets[key]
        feats = G.features(trades, side_all, M, X, series_of)
        trig, base_usd, n_sample = sample(trades, feats, M, fund_of, horizon, now)
        log(f"{key}: сделок выборки {n_sample}, сработало по сводке {len(trig)} — беру свечи Bybit")
        rows, drift = judge(trig, M, get=fetch, pause=PAUSE_S)
        drift_all += drift
        res["samples"][key] = {"n_sample": n_sample, "rows": rows, "tally": tally(rows, base_usd)}
        t = res["samples"][key]["tally"]
        log(f"{key}: подтверждено маркировкой {t['mark_yes']} из {t['n']}, не измерено {t['unmeasured']}")
    med = float(np.median(drift_all)) if drift_all else None
    res["align"] = {"median": med, "n": len(drift_all), "ok": bool(med is not None and med <= ALIGN_MAX)}
    meta = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "secs": round(time.time() - t0, 1)}
    res["meta"] = meta
    text = report(res, meta)
    os.makedirs(OUT, exist_ok=True)
    for name, body in (("CAP-wick-check.json", json.dumps(res, ensure_ascii=False, default=str)), ("CAP-wick-check.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)
    print(f"готово за {meta['secs']:.0f} с, пик памяти {AT.mem_mb():.0f} МБ")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: предел убытка против цены маркировки (CAP-wick-check)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
