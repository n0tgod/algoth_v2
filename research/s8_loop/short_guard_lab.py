#!/usr/bin/env python3
"""Форматы ограничения убытка у шортов книг модели: сетка связок, касса, вердикт (29.12).

Вопрос владельца: как ограничить убыток и не потерять доход. Замер
`short_cap_books.py` показал: предел −100 % на ногу стоит 20–25 % дохода,
потому что книги пересиживают удвоения. Здесь — 27 связок (жёсткий уровень
ноги, стоп цикла, потолок на монету, пауза монеты, фильтр входа, нога
пополам) против книги как есть. Сетка и критерии К0–К4 объявлены в журнале
29.12 ДО прогона.

Судит касса (`trades.account`, фиксированный билет, депозит 1000 $ поровну
на руки): правило, меняющее выходы, меняет состав книги. Исход ноги —
часовой путь (`buy_repeat_cap.walk`), funding внутри.

Запуск на VPS: run research/s8_loop/short_guard_lab.py
"""
import json
import os
import subprocess
import sys
import time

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
import trades as TR                                           # noqa: E402

OUT = os.path.join(HERE, "out")
BASE, HOUR = HR.BASE, HR.HOUR
DEPOSIT = 1000.0
BOOK_CAP = TR.NAME_CAP_SHARE      # потолок на монету у книги: 10 % счёта
LVL = CAP.LIQ_UP                  # жёсткий уровень ноги: рост на LVL·m, потеря m билетов
REP_MIN = 12
TOP_PLACE = 20
KEEP_SHARE = 0.95                 # К1: доход в каждой половине не ниже этой доли
SEEDS = 200                       # К4: случайных прореживаний
NULL_Q = 0.95
MEM_LIMIT_MB = 2500
HITS = (CAP.WHY_LIQ, CAP.WHY_STOP)
SAMPLES = (("h24r", "repeat: шорт, повтор ≥ 12, 24 ч", 24, True),
           ("h24rt", "repeat top-20: то же на 20 самых оборотных монетах", 24, True),
           ("h48b", "buy repeat без предела: 48 ч, выборка с катастрофой", 48, False),
           ("h24x", "справка: шорты 24h model без повтора", 24, False))
CAT = "h48b"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def X(m=None, s=None):
    return {"m": m, "s": s}


def P(key, group, label, exits, cap=BOOK_CAP, ban_h=None, skip_up=None):
    return {"key": key, "group": group, "label": label, "exits": exits, "cap": cap, "ban_h": ban_h, "skip_up": skip_up}


def _m(m):
    return f"{m:g}"


def policies():
    """Сетка, объявленная до прогона: книга как есть и 27 связок."""
    out = [P("base", "0", "книга как есть: без предела, потолок 10 %", [X()])]
    for m in (0.5, 1, 1.5, 2, 3):
        out.append(P(f"A_m{_m(m)}", "A", f"жёсткий уровень m = {_m(m)}: выход при росте на {LVL * m * 100:.0f} %", [X(m)]))
    for s in (0.30, 0.50, 0.75):
        for m in (1, 2):
            out.append(P(f"B_s{int(s * 100)}_m{m}", "B", f"стоп цикла +{s * 100:.0f} % по закрытию часа, уровень m = {m}", [X(m, s)]))
    for cap in (0.05, 0.03):
        for m in (None, 1, 2, 3):
            out.append(P(f"C_c{int(cap * 100)}_m{'x' if m is None else m}", "C",
                         f"потолок на монету {cap * 100:.0f} %, " + ("без уровня" if m is None else f"уровень m = {m}"),
                         [X(m)], cap=cap))
    for n in (24, 72):
        out.append(P(f"D_ban{n}", "D", f"уровень m = 1 и пауза монеты {n} ч после срабатывания", [X(1)], ban_h=n))
    for x in (0.5, 1.0):
        for m in (None, 1):
            out.append(P(f"E_up{int(x * 100)}_m{'x' if m is None else m}", "E",
                         f"не шортить выросшее за сутки на ≥ {x * 100:.0f} %, " + ("без уровня" if m is None else f"уровень m = {m}"),
                         [X(m)], skip_up=x))
    out.append(P("F_s50_m2", "F", "нога пополам: половина со стопом +50 %, обе с уровнем m = 2", [X(2, 0.50), X(2)]))
    out.append(P("F_m1_m3", "F", "нога пополам: половина m = 1, половина m = 3", [X(1), X(3)]))
    return out


def bound_pct(p):
    """Предел убытка на монету, % счёта: потолок × средний m; нет уровня хоть у одной части — None."""
    ms = [e["m"] for e in p["exits"]]
    if any(m is None for m in ms):
        return None
    return round(p["cap"] * float(np.mean(ms)) * 100, 2)


def companion(p):
    """Та же связка без прореживания входов: с ней сравнивается К4."""
    q = dict(p)
    q["ban_h"], q["skip_up"] = None, None
    return q


def walk_kw(e):
    kw = {}
    if e["m"] is not None:
        kw.update(liq=LVL * e["m"], liq_loss_bp=e["m"] * 1e4)
    if e["s"] is not None:
        kw["stop_close"] = e["s"]
    return kw


def path_ups(t, M, horizon):
    """→ (первый час, рост цены против шорта по часам срока, доли входа); час входа — закрытие, дальше максимум."""
    i = M.row.get(t["sym"])
    p0 = HR.entry_px(t)
    if i is None or not p0:
        return None
    h0, last = max(LAB.hour_ix(HR.t_in_of(t)), 0), min(LAB.hour_ix(float(t["opened_at"])) + horizon - 1, M.n_h - 1)
    if last < h0:
        return None
    c = np.array(M.m["mid_close"][i, h0:last + 1], dtype=float)
    h = np.array(M.m["mid_high"][i, h0:last + 1], dtype=float)
    top = np.where((h == h) & (h > c), h, c)
    top[0] = c[0]
    top[c != c] = np.nan
    if not np.any(top == top):
        return None
    return h0, top / p0 - 1.0


def prior_up(t, M):
    """Рост монеты за 24 ч до часа сигнала; None — не измерено."""
    s = LAB.hour_ix(float(t["opened_at"])) - 1
    a, b = M.v("mid_close", t["sym"], s - 24), M.v("mid_close", t["sym"], s)
    if not a or not b or a != a or b != b:
        return None
    return float(b) / float(a) - 1.0


def ban_keep(idx, tab, whys, ban_h):
    """Пауза монеты: нога не берётся, если вход попал в ban_h часов ПОСЛЕ события уже взятой ноги.

    Событие известно только с момента выхода: нога, открытая до него, не снимается (урок 28.12)."""
    keep = np.ones(len(idx), dtype=bool)
    ev = {}
    for q in sorted(range(len(idx)), key=lambda q: (tab.T[idx[q]], q)):
        j = idx[q]
        T, s = float(tab.T[j]), tab.sym[j]
        if any(e < T <= e + ban_h * HOUR for e in ev.get(s, ())):
            keep[q] = False
            continue
        if whys[j] in HITS:
            ev.setdefault(s, []).append(float(tab.exit[j]))
    return keep


class Sample:
    """Ноги выборки с путями и таблицами выходов; таблица (m, стоп) считается один раз."""

    def __init__(self, key, trades, sel, horizon, M, fund_of, now):
        self.key, self.trades, self.horizon, self.M, self.fund_of, self.now = key, trades, horizon, M, fund_of, now
        self.tabs = {}
        base, _w = self.tab(X())
        self.idx = np.where(np.asarray(sel, dtype=bool) & base.mask)[0]
        self.paths = {int(j): path_ups(trades[j], M, horizon) for j in self.idx}
        self.idx = np.array([j for j in self.idx if self.paths[int(j)] is not None], dtype=int)
        self.arms = sorted({trades[j].get("arm") or "gbm" for j in self.idx}) or ["gbm"]
        self.ups = None

    def tab(self, e):
        k = (e["m"], e["s"])
        if k not in self.tabs:
            self.tabs[k] = CAP.table(self.trades, self.M, self.fund_of, now=self.now, open_ok=True,
                                     horizon=self.horizon, **walk_kw(e))
        return self.tabs[k]

    def prior(self):
        if self.ups is None:
            self.ups = {int(j): prior_up(self.trades[j], self.M) for j in self.idx}
        return self.ups

    def legs(self, p):
        """Ноги связки для кассы: [(j, часть, m, вход, выход, итог б.п., причина)]."""
        tab0, whys0 = self.tab(p["exits"][0])
        idx = self.idx
        if p["skip_up"] is not None:
            pr = self.prior()
            idx = np.array([j for j in idx if not (pr[int(j)] is not None and pr[int(j)] >= p["skip_up"])], dtype=int)
        if p["ban_h"] is not None and len(idx):
            idx = idx[ban_keep(idx, tab0, whys0, p["ban_h"])]
        out = []
        for part, e in enumerate(p["exits"]):
            tab, whys = self.tab(e)
            for j in idx:
                if not tab.mask[j]:
                    continue
                out.append((int(j), part, e["m"], float(tab.T[j]), float(tab.exit[j]), float(tab.tot[j]), whys[j]))
        return out


def cash(sample, legs, cap, deposit=DEPOSIT):
    """Касса ядра на ногах связки: фиксированный билет, депозит поровну на руки. → сделки с размером и pnl."""
    tr = []
    for j, part, m, T, e, tot, why in legs:
        t = sample.trades[j]
        tr.append({"arm": t.get("arm") or "gbm", "hour": int(T // HOUR), "sym": t["sym"], "side": "short",
                   "opened_at": T, "decided_at": None, "state": "закрыта", "closes_at": e, "exit_ts": e,
                   "net_bp": tot, "_j": j, "_m": m, "_why": why})
    start = deposit / len(sample.arms)
    for a in sample.arms:
        TR.account(tr, a, start=start, hold_h=sample.horizon, name_cap=cap, compound=False)
    return tr


def measure(sample, tr, deposit=DEPOSIT, split=None):
    """Числа связки из сделок кассы: доход, половины, худший день, худший момент по открытым, просадка."""
    split = LAB.SPLIT if split is None else split
    fund = [t for t in tr if (t.get("size") or 0) > 0]
    if not fund:
        return {"n": 0, "n_legs": len(tr)}
    n_h = sample.M.n_h
    unreal, real = np.zeros(n_h + 2), np.zeros(n_h + 2)
    day, h = {}, [0.0, 0.0]
    for t in fund:
        size, pnl, e = t["size"], t.get("pnl") or 0.0, t["exit_ts"]
        h[0 if e < split else 1] += pnl
        d = int(e // 86400)
        day[d] = day.get(d, 0.0) + pnl
        k_exit = min(max(int(round((e - BASE) / HOUR)) - 1, 0), n_h - 1)
        real[k_exit + 1] += pnl
        h0, ups = sample.paths[t["_j"]]
        u = ups[:max(0, k_exit - h0 + 1)]
        v = -np.where(u == u, u, 0.0)
        if t["_m"] is not None:
            v = np.maximum(v, -float(t["_m"]))
        unreal[h0:h0 + len(v)] += size * v
    before = np.cumsum(real)                               # закрытый итог к началу часа
    eq = before + unreal
    peak = np.maximum.accumulate(before)
    usd = float(sum(t.get("pnl") or 0.0 for t in fund))
    turn = float(sum(t["size"] for t in fund))
    nets = np.array([t["net_bp"] for t in fund])
    return {"n": len(fund), "n_legs": len(tr), "hits": sum(1 for t in fund if t["_why"] in HITS),
            "income_pct": round(usd / deposit * 100, 2), "h1_pct": round(h[0] / deposit * 100, 2),
            "h2_pct": round(h[1] / deposit * 100, 2), "per_turn_pct": round(usd / turn * 100, 3) if turn else None,
            "eq_ticket_pct": round(float(np.mean([t["net_bp"] for t in tr])) / 100, 3),
            "day_worst_pct": round(min(day.values()) / deposit * 100, 2),
            "open_worst_pct": round(float(unreal.min()) / deposit * 100, 2),
            "dd_pct": round(float((eq - peak).min()) / deposit * 100, 2),
            "worst_leg_pct": round(float(nets.min()) / 100, 1)}


def run_policy(sample, p):
    return measure(sample, cash(sample, sample.legs(p), p["cap"]))


def income_pct(sample, legs, cap, deposit=DEPOSIT):
    """Только доход кассы, % депозита: для нулей, где прочие числа не нужны."""
    return round(sum(t.get("pnl") or 0.0 for t in cash(sample, legs, cap, deposit)) / deposit * 100, 2)


def null_cut(sample, p, rng, seeds=SEEDS):
    """К4: доход связки с прореживанием против случайного снятия того же числа ног у связки-спутника."""
    comp_legs = sample.legs(companion(p))
    own_legs = sample.legs(p)
    all_j = sorted({leg[0] for leg in comp_legs})
    n_drop = len(all_j) - len({leg[0] for leg in own_legs})
    own = income_pct(sample, own_legs, p["cap"]) if own_legs else None
    if n_drop <= 0 or own is None:
        return {"n_drop": n_drop, "own": own, "q": None, "beats": None}
    vals = []
    for _ in range(seeds):
        drop = set(int(x) for x in rng.choice(all_j, size=n_drop, replace=False))
        vals.append(income_pct(sample, [leg for leg in comp_legs if leg[0] not in drop], p["cap"]))
    q = float(np.quantile(vals, NULL_Q)) if vals else None
    return {"n_drop": n_drop, "own": own, "q": None if q is None else round(q, 2),
            "median": round(float(np.median(vals)), 2) if vals else None, "seeds": len(vals),
            "beats": bool(q is not None and own > q)}


def verdict(p, row, base, cat_row=None, cat_base=None, null=None):
    """К0–К4 из чисел; «не измерено» — критерий не выполнен."""
    k0 = bound_pct(p) is not None
    k1 = True
    for key in ("h1_pct", "h2_pct"):
        v, b = row.get(key), base.get(key)
        if v is None or b is None:
            k1 = False
        elif b > 0:
            k1 = k1 and v >= KEEP_SHARE * b
        else:
            k1 = k1 and v >= b
    def not_worse(r, b, keys):
        return all(r.get(k) is not None and b.get(k) is not None and r[k] >= b[k] for k in keys)
    k2 = not_worse(row, base, ("day_worst_pct", "open_worst_pct"))
    k3 = bool(cat_row and cat_base) and not_worse(cat_row, cat_base, ("income_pct", "open_worst_pct"))
    crit = {"K0_bound": bool(k0), "K1_income": bool(k1), "K2_tail": bool(k2), "K3_cat": bool(k3)}
    if p["ban_h"] is not None or p["skip_up"] is not None:
        crit["K4_null"] = bool(null and null.get("beats"))
    return {"criteria": crit, "holds": all(crit.values()), "never_hit": row.get("hits") == 0 and k0}


def monotone(rows):
    """Группа A: доля дохода не убывает с ростом m."""
    v = [rows[p["key"]].get("income_pct") for p in policies() if p["group"] == "A"]
    return all(a is not None and b is not None and b >= a - 1e-9 for a, b in zip(v, v[1:]))


def pick(pols, verds, rows):
    """Первая среди прошедших: наименьший предел на монету, затем больший доход первой половины."""
    ok = [p for p in pols if verds[p["key"]]["holds"]]
    ok.sort(key=lambda p: (bound_pct(p), -(rows[p["key"]].get("h1_pct") or 0.0)))
    return [p["key"] for p in ok]


def run(sets, M, fund_of, say=log, now=None, seeds=SEEDS):
    """sets: {ключ: (ноги, маска выборки, срок)} → числа всех связок по выборкам и вердикты главных."""
    now = time.time() if now is None else now
    pols = policies()
    rng = np.random.default_rng(1229)
    res = {"policies": [{k: p[k] for k in ("key", "group", "label", "cap", "ban_h", "skip_up")}
                        | {"bound_pct": bound_pct(p)} for p in pols], "samples": {}}
    S = {}
    for key, _lab, horizon, _main in SAMPLES:
        if key not in sets:
            continue
        trades, sel, hz = sets[key]
        S[key] = Sample(key, trades, sel, hz or horizon, M, fund_of, now)
        rows = {p["key"]: run_policy(S[key], p) for p in pols}
        res["samples"][key] = {"n_legs": int(len(S[key].idx)), "arms": S[key].arms, "rows": rows}
        say(f"{key}: ног {len(S[key].idx)}, рук {len(S[key].arms)}, книга как есть {rows['base'].get('income_pct')} % депозита, "
            f"память {AT.mem_mb():.0f} МБ")
    cat = res["samples"].get(CAT, {}).get("rows")
    for key, _lab, _h, main in SAMPLES:
        if not main or key not in S:
            continue
        r = res["samples"][key]
        rows, base = r["rows"], r["rows"]["base"]
        nulls, verds = {}, {}
        for p in pols:
            if p["key"] == "base":
                continue
            if p["ban_h"] is not None or p["skip_up"] is not None:
                nulls[p["key"]] = null_cut(S[key], p, rng, seeds)
            verds[p["key"]] = verdict(p, rows[p["key"]], base, cat and cat.get(p["key"]), cat and cat.get("base"),
                                      nulls.get(p["key"]))
        r.update(nulls=nulls, verdicts=verds, monotone_A=monotone(rows), passed=pick([p for p in pols if p["key"] != "base"], verds, rows))
        say(f"{key}: прошли {len(r['passed'])} из {len(verds)}: {', '.join(r['passed']) or 'ни одна'}; "
            f"группа A монотонна: {'да' if r['monotone_A'] else 'НЕТ'}")
    return res


def _f(x, nd=1, unit=" %"):
    return "—" if x is None else f"{x:+.{nd}f}{unit}"


def _share(v, b):
    return "—" if v is None or b is None or b <= 0 else f"{v / b * 100:.0f} %"


def _yn(v):
    return "да" if v else "НЕТ"


def words(v):
    """Вывод словами — из критериев."""
    if v["holds"] and v["never_hit"]:
        return "проходит, но на этой истории ни разу не сработала"
    if v["holds"]:
        return "проходит"
    names = {"K0_bound": "нет предела", "K1_income": "теряет доход", "K2_tail": "хвост хуже",
             "K3_cat": "не спасает в катастрофе", "K4_null": "не лучше случайного прореживания"}
    return "нет: " + ", ".join(names[k] for k, ok in v["criteria"].items() if not ok)


def table_main(res, key):
    r = res["samples"][key]
    rows, base = r["rows"], r["rows"]["base"]
    L = ["| связка | предел на монету | доход | доля дохода: всё окно, 1-я и 2-я половина | худший день | худший момент по открытым | просадка | ног взято | сработало | вывод |",
         "|---|--:|--:|--:|--:|--:|--:|--:|--:|---|"]
    for p in res["policies"]:
        c = rows[p["key"]]
        if not c.get("n"):
            L.append(f"| {p['label']} | — | — | — | — | — | — | 0 | — | нет ног |")
            continue
        b = "нет" if p["bound_pct"] is None else f"{p['bound_pct']:g} % счёта"
        share = f"{_share(c['income_pct'], base['income_pct'])}, {_share(c['h1_pct'], base['h1_pct'])} и {_share(c['h2_pct'], base['h2_pct'])}"
        w = "точка отсчёта" if p["key"] == "base" else words(r["verdicts"][p["key"]])
        L.append(f"| {p['label']} | {b} | **{_f(c['income_pct'])}** | {share} | {_f(c['day_worst_pct'])} | {_f(c['open_worst_pct'])} | "
                 f"{_f(c['dd_pct'])} | {c['n']} | {c['hits']} | {w} |")
    return L


def table_side(res, key):
    rows = res["samples"][key]["rows"]
    base = rows["base"]
    L = ["| связка | доход | худший день | худший момент по открытым | просадка | худшая нога | сработало |",
         "|---|--:|--:|--:|--:|--:|--:|"]
    for p in res["policies"]:
        c = rows[p["key"]]
        if not c.get("n"):
            continue
        L.append(f"| {p['label']} | **{_f(c['income_pct'])}** | {_f(c['day_worst_pct'])} | {_f(c['open_worst_pct'])} | "
                 f"{_f(c['dd_pct'])} | {_f(c['worst_leg_pct'], 0)} | {c['hits']} |")
    _ = base
    return L


def report(res, meta):
    lab = {k: v for k, v, _h, _m in SAMPLES}
    L = ["# Форматы ограничения убытка у шортов книг модели", "",
         f"Прогон {meta['computed_at']} UTC · касса ядра, фиксированный билет, депозит {DEPOSIT:.0f} $ поровну на руки · funding учтён · "
         f"половины делит 01.11 · связок {len(res['policies']) - 1}.", "",
         "Жёсткий уровень m: нога закрывается с потерей m билетов при росте цены на 0.95·m от входа. "
         "Предел на монету = потолок на монету × средний m. Все проценты — от депозита.", ""]
    for key, _l, _h, main in SAMPLES:
        if not main or key not in res["samples"]:
            continue
        r = res["samples"][key]
        L += [f"## {lab[key]}", "",
              f"Ног {r['n_legs']}. " + (f"**Прошли К0–К4: {len(r['passed'])} из {len(r['verdicts'])}.** " if r["passed"] else
                                         f"**Ни одна из {len(r['verdicts'])} связок не прошла К0–К4.** ")
              + f"Доля дохода в группе A с ростом m не убывает: {_yn(r['monotone_A'])}.", ""]
        if r["passed"]:
            by = {p["key"]: p for p in res["policies"]}
            L += ["Прошедшие, от меньшего предела на монету: " + "; ".join(
                f"{by[k]['label']} (предел {by[k]['bound_pct']:g} % счёта)" for k in r["passed"]) + ".", ""]
        L += table_main(res, key) + [""]
        if r["nulls"]:
            L += ["К4, прореживание входов против случайного снятия того же числа ног:", "",
                  "| связка | снято ног | доход связки | 95-й процентиль случайных | медиана случайных | лучше случайного |", "|---|--:|--:|--:|--:|---|"]
            by = {p["key"]: p for p in res["policies"]}
            for k, n in r["nulls"].items():
                L.append(f"| {by[k]['label']} | {n['n_drop']} | {_f(n['own'])} | {_f(n.get('q'))} | {_f(n.get('median'))} | "
                         f"{'—' if n['beats'] is None else _yn(n['beats'])} |")
            L.append("")
    for key, _l, _h, main in SAMPLES:
        if main or key not in res["samples"]:
            continue
        L += [f"## {lab[key]}", "", f"Ног {res['samples'][key]['n_legs']}."
              + (" К3 судится по этой таблице: доход и худший момент по открытым против первой строки." if key == CAT else ""), ""]
        L += table_side(res, key) + [""]
    L += ["## Чего стенд НЕ говорит", "",
          f"- Связок {len(res['policies']) - 1}: прошедшая есть кандидат на суд вперёд, а не доказанное правило.",
          "- Уровень m > 1 исполняется маржой в m раз больше позиции либо стоп-заявкой; запас 5 % входа на исполнение хуже уровня — допущение.",
          "- Путь часовой: порядок событий внутри часа не виден; худший момент по открытым — все ноги по максимуму своего часа разом.",
          "- Час решения взят из времени входа; funding у сработавшего уровня считается внутри потери.",
          "- Доход здесь с funding, в ячейках приложения — без него: числа не совпадают по построению.", ""]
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
    names = {d for d in os.listdir(HR.SUMMARY_DIR) if os.path.isdir(os.path.join(HR.SUMMARY_DIR, d))}
    M = LAB.Mats(HR.SUMMARY_DIR, names, fields=G.FIELDS)
    log(f"имён со сводками {len(M.row)}, память {AT.mem_mb():.0f} МБ")
    if AT.mem_mb() > MEM_LIMIT_MB:
        print(f"память {AT.mem_mb():.0f} МБ выше предела {MEM_LIMIT_MB} — стоп")
        return
    X_ = AT.Cross(M, AT.instruments())
    sh = [SC.as_entry(t) for t in shorts if (t.get("px_live") or t.get("entry_px") or t.get("fill_in"))]
    fs = G.features(sh, shorts, M, X_, series_of)
    rep = np.array([f["repeats"] for f in fs]) >= REP_MIN
    place = np.array([np.nan if f["place"] is None else float(f["place"]) for f in fs])
    lo = [RL.as_short(t) for t in closed_l if (t.get("px_live") or t.get("entry_px"))]
    fl = G.features(lo, longs, M, X_, series_of)
    rep_l = np.array([f["repeats"] for f in fl]) >= REP_MIN
    sets = {"h24r": (sh, rep, 24), "h24rt": (sh, rep & (place <= TOP_PLACE), 24), "h48b": (lo, rep_l, 48), "h24x": (sh, ~rep, 24)}
    res = run(sets, M, fund_of)
    meta = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "secs": round(time.time() - t0, 1)}
    res["meta"] = meta
    text = report(res, meta)
    os.makedirs(OUT, exist_ok=True)
    for name, body in (("SHORT-guard-lab.json", json.dumps(res, ensure_ascii=False, default=str)), ("SHORT-guard-lab.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)
    print(f"готово за {meta['secs']:.0f} с, пик памяти {AT.mem_mb():.0f} МБ")
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: форматы ограничения убытка шортов (SHORT-guard-lab)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
