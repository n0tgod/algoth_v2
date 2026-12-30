#!/usr/bin/env python3
"""Стенд связок лонгов `long_shot_lab.py`: ядро пути, признаки, отбор и калибровочная пара.

Калибровочная пара: на шуме стенд обязан молчать (ни одной подтверждённой
связки), на мире с подсаженным эффектом (низколиквидное имя после часа
+6 % растёт ещё сутки) — найти именно его и именно в нижней корзине.
"""
import copy
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import long_shot_lab as L                                     # noqa: E402
import h24_long_lab as LL                                     # noqa: E402
import h24_short_real as HR                                   # noqa: E402
import turn_rule as TRN                                       # noqa: E402

FAILS = []
BASE, HOUR = L.BASE, L.HOUR


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


class FakeM:
    def __init__(self, fields, first=None):
        self.m = {k: np.asarray(v, dtype=np.float32) for k, v in fields.items()}
        n, self.n_h = self.m["mid_close"].shape
        self.syms = [f"N{i:03d}USDT" for i in range(n)]
        self.row = {s: i for i, s in enumerate(self.syms)}
        self.first = {s: (first[i] if first is not None else 0) for i, s in enumerate(self.syms)}


def flat(n, n_h, px=100.0, turn=1e5):
    c = np.full((n, n_h), px)
    return {"mid_close": c.copy(), "mid_high": c.copy(), "mid_low": c.copy(), "buy": np.full((n, n_h), turn / 2),
            "sell": np.full((n, n_h), turn / 2), "spread_bp": np.full((n, n_h), 4.0),
            "oi_usd": np.full((n, n_h), 1e6), "liq_short": np.zeros((n, n_h))}


def zero_fund(n_h, rate=0.0, k0=-8, step=8):
    kk = np.arange(k0, n_h + 16, step)
    return ((BASE + kk * HOUR) * 1000.0, np.full(len(kk), rate))


def test_walk_equals_the_recorded_kernel():
    rng = np.random.default_rng(7)
    n, n_h = 12, 400
    close = 100.0 * np.exp(np.cumsum(rng.normal(0, 0.03, (n, n_h)), axis=1))
    high = close * (1.0 + np.abs(rng.normal(0, 0.02, (n, n_h))))
    close[rng.random((n, n_h)) < 0.03] = np.nan
    high[rng.random((n, n_h)) < 0.03] = np.nan
    M = FakeM(dict(flat(n, n_h), mid_close=close, mid_high=high))
    rules = [dict(term=24), dict(term=5), dict(term=72, stop=0.10), dict(term=72, stop=0.10, take=0.20),
             dict(term=48, take=0.05), dict(term=24, stop=0.02, take=0.02)]
    total = {1: 0, 2: 0, 3: 0, 4: 0, 0: 0}
    for rule in rules:
        gross, off, kind = L.walk(M.m["mid_close"], M.m["mid_high"], rule["term"], rule.get("stop"), None, rule.get("take"))
        bad, seen = [], {1: 0, 2: 0, 3: 0, 4: 0, 0: 0}
        for _ in range(500):
            i, k = int(rng.integers(0, n)), int(rng.integers(0, n_h))
            p0 = float(M.m["mid_close"][i, k])
            if p0 != p0:
                continue
            t = {"sym": M.syms[i], "opened_at": BASE + (k + 1) * HOUR, "entry_px": p0, "fee_bp": 11.0, "slip_out_bp": 7.0}
            ref = LL.long_exit(t, M, horizon=rule["term"], take=rule.get("take"), stop_close=rule.get("stop"))
            kd = int(kind[i, k])
            seen[kd] += 1
            if ref is None or ref[0] != ref[0]:
                if kd != 0:
                    bad.append((i, k, "ядро: не измерено", kd))
                continue
            if kd == 0:
                bad.append((i, k, "стенд: не измерено", ref))
                continue
            g = float(gross[i, k]) * 1e4
            mine = {L.K_TERM: g - 18.0, L.K_TAKE_CLOSE: g - 18.0, L.K_STOP: g - 18.0 - L.STRESS_BP, L.K_TAKE: g - 11.0}[kd]
            end = BASE + (k + int(off[i, k]) + 1) * HOUR
            if abs(mine - ref[0]) > 0.02 or end != ref[1]:
                bad.append((i, k, mine, ref, kd))
        check(f"путь бит в бит с ядром: {rule}", not bad, str(bad[:3]))
        for x in seen:
            total[x] += seen[x]
    check("в сверке были все исходы: срок, стоп, тейк проходом, тейк закрытием первого часа, не измерено",
          all(total[x] > 20 for x in (0, L.K_TERM, L.K_STOP, L.K_TAKE, L.K_TAKE_CLOSE)), str(total))


def test_trailing_and_window_end():
    n_h = 300
    c = np.full((3, n_h), 100.0)
    c[0, 11:14] = (110.0, 120.0, 101.0)         # максимум 120, закрытие 101 ≤ 0.85 × 120
    c[0, 14:] = 101.0
    c[1, 11:] = 110.0                           # выросла и стоит: трейлинг не срабатывает
    c[2, 11] = 84.0                             # сразу −16 % от входа
    gross, off, kind = L.walk(c, c, 168, trail=0.15)
    check("трейлинг: выход на закрытии, которое ≤ 0.85 наибольшего закрытия с входа",
          int(kind[0, 10]) == L.K_STOP and int(off[0, 10]) == 3 and abs(float(gross[0, 10]) - 0.01) < 1e-6,
          str((kind[0, 10], off[0, 10], gross[0, 10])))
    check("трейлинг не сработал — выход по сроку 168 ч",
          int(kind[1, 10]) == L.K_TERM and int(off[1, 10]) == 168 and abs(float(gross[1, 10]) - 0.10) < 1e-6, str(off[1, 10]))
    check("падение от самого входа считается от цены входа", int(kind[2, 10]) == L.K_STOP and int(off[2, 10]) == 1, str(kind[2, 10]))
    check("срок выходит за конец данных — исход не измерен, даже если стоп сработал бы",
          int(kind[2, n_h - 100]) == 0 and np.isnan(gross[:, n_h - 168:]).all() and not np.isnan(gross[1, n_h - 169]), "")
    g2, _, k2 = L.walk(c, c, 400, stop=0.1)
    check("срок длиннее данных — не измерено ничего", np.isnan(g2).all() and (k2 == 0).all(), "")


def test_costs_and_funding():
    rng = np.random.default_rng(3)
    n, n_h = 4, 240
    f = flat(n, n_h)
    M = FakeM(f)
    kk = np.arange(-8, n_h + 16, 8)
    series = {M.syms[0]: ((BASE + kk * HOUR) * 1000.0, rng.normal(0, 0.001, len(kk))),
              M.syms[1]: ((BASE + kk[:20] * HOUR) * 1000.0, rng.normal(0, 0.001, 20)),     # ряд кончается рано
              M.syms[2]: ((BASE + kk[5:] * HOUR) * 1000.0, rng.normal(0, 0.001, len(kk) - 5))}   # начинается поздно
    C, lo, hi = L.fund_mats(M, series.get)
    off = rng.integers(1, 60, (n, n_h)).astype(np.int16)
    off[:, n_h - 60:] = 1
    fund = L.long_funding_bp(C, lo, hi, off)
    bad = []
    for i in range(n):
        for k in range(0, n_h - 61):
            ref = HR.funding_bp(series.get(M.syms[i]), BASE + (k + 1) * HOUR, BASE + (k + int(off[i, k]) + 1) * HOUR)
            mine = float(fund[i, k])
            if (ref is None) != (mine != mine) or (ref is not None and abs(-ref - mine) > 1e-6):
                bad.append((i, k, ref, mine))
    check("funding лонга бит в бит с ядром, знак обратен шорту, непокрытое — не измерено", not bad, str(bad[:3]))
    check("ряда нет — не измерено, а не ноль", np.isnan(fund[3]).all(), "")
    check("в сверке были и покрытые, и непокрытые клетки", np.isfinite(fund[1]).any() and np.isnan(fund[1]).any()
          and np.isnan(fund[2, :20]).all(), "")
    gross = np.full((1, 10), 0.05, dtype=np.float32)
    o = np.full((1, 10), 2, dtype=np.int16)
    slip = np.array([[7.0, 7.0, 40.0, np.nan, 7.0, 7.0, 7.0, 7.0, 7.0, 7.0]])
    z = np.zeros((1, 10))
    for kd, want, name in ((L.K_TERM, 500.0 - 11.0 - 7.0 - 40.0, "срок: комиссия, вход и выход по своему спреду часа"),
                           (L.K_STOP, 500.0 - 11.0 - 7.0 - 40.0 - L.STRESS_BP, "стоп: сверх того стресс"),
                           (L.K_TAKE, 500.0 - 11.0 - 7.0, "тейк лимитом: проскальзывания выхода нет")):
        net = L.net_bp(gross, o, np.full((1, 10), kd, dtype=np.int8), slip, z)
        check(name, abs(float(net[0, 0]) - want) < 1e-3, str(net[0, 0]))
    net = L.net_bp(gross, o, np.full((1, 10), L.K_TERM, dtype=np.int8), slip, z)
    check("спред часа выхода не измерен — берётся спред входа", abs(float(net[0, 1]) - (500.0 - 11.0 - 14.0)) < 1e-3, str(net[0, 1]))
    check("спред входа не измерен — нетто не измерено", np.isnan(net[0, 3]), str(net[0, 3]))
    check("исхода нет — нетто не измерено", np.isnan(L.net_bp(gross, o, np.zeros((1, 10), dtype=np.int8), slip, z)).all(), "")
    net_f = L.net_bp(gross, o, np.full((1, 10), L.K_TERM, dtype=np.int8), slip, z + 25.0)
    check("funding входит в нетто со своим знаком", abs(float(net_f[0, 0] - net[0, 0]) - 25.0) < 1e-3, "")


def test_rank_matrix_is_the_book_rule():
    rng = np.random.default_rng(5)
    n, n_h = 15, 100
    buy, sell = rng.random((n, n_h)) * 1e5, rng.random((n, n_h)) * 1e5
    buy[rng.random((n, n_h)) < 0.2] = np.nan
    buy[3] = buy[4]
    sell[3] = sell[4]                              # равный оборот — равное место
    crypto = rng.random(n) < 0.7
    t24 = TRN.turn24(buy, sell)
    R = L.rank_matrix(t24, crypto)
    bad = []
    for i in range(n):
        for k in range(n_h):
            ref = TRN.rank_before(t24, crypto, i, k)
            mine = float(R[i, k])
            if (ref is None) != (mine != mine) or (ref is not None and ref != mine):
                bad.append((i, k, ref, mine))
    check("место по обороту — правило книги h24rt на всех клетках", not bad, str(bad[:3]))
    check("в сверке были измеренные и неизмеренные места", np.isfinite(R).any() and np.isnan(R).any(), "")


def test_fresh_and_rolls():
    raw = np.zeros((1, 100), dtype=bool)
    raw[0, [10, 15, 34, 40, 80]] = True
    fr = L.fresh(raw)
    check("свежий триггер: 24 ч тишины самого триггера, а не пауза после входа — цепочка 10, 15, 34, 40 даёт один вход",
          list(np.nonzero(fr[0])[0]) == [10, 80], str(np.nonzero(fr[0])[0]))
    raw2 = np.zeros((1, 100), dtype=bool)
    raw2[0, [10, 34]] = True
    raw3 = np.zeros((1, 100), dtype=bool)
    raw3[0, [10, 35, 36]] = True
    check("свежий триггер: прошлые 24 часа — это k−24…k−1: через 24 ч ещё нет, через 25 — да, час за ним — нет",
          list(np.nonzero(L.fresh(raw2)[0])[0]) == [10] and list(np.nonzero(L.fresh(raw3)[0])[0]) == [10, 35],
          str((np.nonzero(L.fresh(raw2)[0])[0], np.nonzero(L.fresh(raw3)[0])[0])))
    a = np.arange(50, dtype=float)[None, :]
    a[0, 20] = np.nan
    r = L.roll_prev(a, (5,), np.fmax)[5]
    check("экстремум прошлых часов не включает текущий час и терпит дыру",
          r[0, 10] == 9.0 and r[0, 21] == 19.0 and np.isnan(r[0, 2]), str((r[0, 10], r[0, 21], r[0, 2])))
    nx = L.roll_next_max(a, 4)
    check("максимум следующих часов не включает текущий", nx[0, 10] == 14.0 and np.isnan(nx[0, 48]), str((nx[0, 10], nx[0, 48])))
    check("сдвиг назад", L.lag(a, 3)[0, 10] == 7.0 and np.isnan(L.lag(a, 3)[0, 2]), "")


def trig_world():
    n, n_h = 4, 320
    f = flat(n, n_h)
    c, h = f["mid_close"], f["mid_high"]
    c[0, 200:], h[0, 200:] = 106.0, 106.0                       # час +6 % из тишины, с оборотом
    f["buy"][0, 200] = f["sell"][0, 200] = 3e5
    c[1, 150], h[1, 150] = 130.0, 130.0                         # сутки +30 %, затем провал и первый зелёный час
    c[1, 151:160], h[1, 151:160] = 100.0, 100.0
    c[1, 160:], h[1, 160:] = 101.0, 101.0
    f["liq_short"][2, 100] = 2e3                                 # выкуп шортов 2 % оборота часа
    f["oi_usd"][2, 120:] = 1.4e6
    c[2, 120:], h[2, 120:] = 101.0, 101.0
    c[2, 230:], h[2, 230:] = 102.5, 102.5
    f["buy"][3, 250] = f["sell"][3, 250] = 3e5                  # оборот без движения
    f["mid_low"] = np.minimum(f["mid_low"], c)
    M = FakeM(f)
    kk = np.arange(-8, n_h + 16, 8)
    rates = np.where(kk >= 200, -0.0011, 0.0)
    series = {s: ((BASE + kk * HOUR) * 1000.0, rates if i == 2 else np.zeros(len(kk))) for i, s in enumerate(M.syms)}
    return M, series


def test_triggers_fire_where_planted():
    M, series = trig_world()
    C, lo, hi = L.fund_mats(M, series.get)
    F = L.Feat(M, np.ones(4, dtype=bool), C)
    T = L.triggers(F)
    at = lambda key, i: list(np.nonzero(T[key][i])[0])            # noqa: E731
    check("все объявленные триггеры посчитаны", set(T) == {k for k, _ in L.TRIGGERS}, str(set(T) ^ {k for k, _ in L.TRIGGERS}))
    for key in ("BRK24", "BRK72", "BRK168", "IGN5", "VOLUP", "QBRK"):
        check(f"{key}: час +6 % из тишины с оборотом, один раз", at(key, 0) == [200], str(at(key, 0)))
    check("IGN10 на +6 % молчит", at("IGN10", 0) == [], str(at("IGN10", 0)))
    check("UP20: рост за сутки 30 %; UP50 молчит", at("UP20", 1) == [150] and at("UP50", 1) == [], str(at("UP20", 1)))
    check("DIP: первый зелёный час ниже 0.8 максимума суток", at("DIP", 1) == [160], str(at("DIP", 1)))
    check("LIQS: выкуп шортов ≥ 1 % оборота", at("LIQS", 2) == [100], str(at("LIQS", 2)))
    check("OIUP: интерес +40 % за сутки при цене выше", at("OIUP", 2) == [120], str(at("OIUP", 2)))
    check("SQZ: шорты платят ≥ 0.3 % в сутки и цена выше", at("SQZ", 2) == [230], str(at("SQZ", 2)))
    check("VOLQ: оборот без движения; VOLUP молчит", at("VOLQ", 3) == [250] and at("VOLUP", 3) == [], str(at("VOLQ", 3)))
    check("тихое имя не даёт ни одного триггера, кроме ANY",
          all(not T[k][3].any() for k in T if k not in ("ANY", "VOLQ")), str([k for k in T if T[k][3].any()]))
    check("ANY — каждый час", bool(T["ANY"].all()), "")


def test_eligibility_names_every_exclusion():
    n, n_h = 6, 400
    f = flat(n, n_h, turn=2e4)                                   # 480 тыс. $ в сутки
    f["buy"][1] = f["sell"][1] = 2e3                             # 96 тыс. $: ниже порога
    f["spread_bp"][2, 300:] = np.nan
    f["spread_bp"][5] = 200.0                                    # широкий спред: издержка, а не отказ
    for k in f:
        f[k][3, :250] = np.nan                                   # записан с часа 250
    M = FakeM(f, first=[0, 0, 0, 250, 0, 0])
    crypto = np.array([True, True, True, True, False, True])
    C, lo, hi = L.fund_mats(M, lambda s: zero_fund(n_h))
    F = L.Feat(M, crypto, C)
    e = F.elig
    check("допущен с часа, где есть 168 ч записи и оборот за сутки", bool(e[0, 200]) and not e[0, 10], str(e[0, :30].sum()))
    check("оборот ниже порога — не допущен, причина названа числом", not e[1].any() and F.why["оборот ниже порога"][1].sum() > 300, "")
    check("спред не измерен — не допущен с этого часа", bool(e[2, 299]) and not e[2, 300:].any()
          and F.why["спред не измерен"][2].sum() == 100, str(F.why["спред не измерен"][2].sum()))
    check("записан меньше 168 ч — не допущен", not e[3, :418].any() and bool(e[3, 250 + 168:].all() if n_h > 418 else True), str(e[3].sum()))
    check("не крипто — не допущен", not e[4].any() and F.why["не крипто"][4].all(), "")
    check("в таблице посылки стоит измеренный спред, а не издержка", float(F.spread[5, 200]) == 200.0 and float(F.spread[0, 200]) == 4.0, "")
    check("проскальзывание на сторону: не меньше 0.07 % и не меньше половины спреда",
          float(F.slip[0, 200]) == 7.0 and float(F.slip[5, 200]) == 100.0, str((F.slip[0, 200], F.slip[5, 200])))


def cal_world(plant, seed=11, n=320, days=140, first=255):
    """Имя j торгуется тем меньше, чем больше j: места 1…n. Подсадка: у имён j ≥ `first` случайный час +6 %,
    затем сутки по +0.4 % в час."""
    rng = np.random.default_rng(seed)
    n_h = days * 24
    r = rng.normal(0, 0.004, (n, n_h))
    if plant:
        ev = (rng.random((n, n_h)) < 0.004)
        ev[:first] = False
        for i, k in zip(*np.nonzero(ev)):
            r[i, k] = np.log(1.06)
            r[i, k + 1:k + 25] += 0.004
    close = 100.0 * np.exp(np.cumsum(r, axis=1))
    turn = 1e6 * np.exp(-np.arange(n) / 80.0)[:, None] * (1.0 + 0.05 * rng.random((n, n_h)))
    f = {"mid_close": close, "mid_high": close * 1.001, "mid_low": close * 0.999, "buy": turn / 2, "sell": turn / 2,
         "spread_bp": np.full((n, n_h), 4.0), "oi_usd": np.full((n, n_h), 1e6), "liq_short": np.zeros((n, n_h))}
    M = FakeM(f)
    fund = zero_fund(n_h)
    return M, (lambda s: None if s in M.syms[:5] else fund)


RES = {}


def cal(plant):
    if plant not in RES:
        M, series_of = cal_world(plant)
        RES[plant] = L.run(M, np.ones(len(M.syms), dtype=bool), series_of, say=lambda *a: None)
    return RES[plant]


def test_calibration_noise_is_silent():
    res = cal(False)
    check("шум: подтверждённых связок нет", res["confirmed"] == [], str(res["confirmed"]))
    check("шум: ячеек ровно объявленная сетка 15 × 5 × 5", len(res["cells"]) == len(L.TRIGGERS) * len(L.BUCKETS) * len(L.EXITS) == 375,
          str(len(res["cells"])))
    pr = res["premise"]
    check("шум: никто не стреляет — П1 нет: ноль против нуля не «чаще»",
          not pr["P1_shoot_more"] and pr["rows"]["B4"]["shots"]["0.3"] == 0.0 and pr["rows"]["B4"]["shot_check"] == 0.0,
          str(pr["rows"]["B4"]["shots"]))
    check("П1 судится по обеим половинам: числа половин лежат в ответе", "shot_search" in pr["rows"]["B1"] and "shot_check" in pr["rows"]["B1"], "")
    check("шум: лонг корзины сам по себе после издержек не зарабатывает (П3 — нет)",
          pr["measured"] and not pr["P3_low_positive"] and pr["rows"]["B4"]["search"]["mean_pct"] < 0, str(pr["rows"]["B4"]["search"]))
    w = " ".join(L.words(res))
    check("шум: слова выведены из чисел — посылка «зарабатывает» НЕТ, подтверждённых нет",
          "зарабатывает сам по себе» (срок 72 ч, после издержек): НЕТ" in w and "стреляют чаще» (не меньше чем в 1.5 раза в обеих половинах): НЕТ" in w and "ПОДТВЕРЖД" not in w.upper().replace("ПОДТВЕРЖДЕНО: 0", ""), w[:300])
    check("funding не покрывает пять имён — названо числом, а не посчитано нулём",
          all(v > 0 for v in res["no_funding"].values()), str(res["no_funding"]))
    any_b1 = next(c for c in res["cells"] if c["key"] == "ANY/B1/X24")
    check("клетки без funding в счёт не идут и посчитаны", any_b1["unmeasured"] > 0, str(any_b1["unmeasured"]))
    check("корзины не пересекаются и в сумме дают все допущенные клетки",
          sum(next(c for c in res["cells"] if c["key"] == f"ANY/{b}/X24")["all"]["n"] for b in ("B1", "B2", "B3", "B4"))
          == next(c for c in res["cells"] if c["key"] == "ANY/ALL/X24")["all"]["n"], "")


def test_calibration_planted_effect_is_found_in_the_low_bucket():
    res = cal(True)
    by = {c["key"]: c for c in res["cells"]}
    c = by["IGN5/B4/X24"]
    check("подсадка: связка «час +5 % · низколиквидные · 24 ч» отобрана по поиску и подтверждена",
          c["selected"] and c.get("confirmed") and "IGN5/B4/X24" in res["confirmed"], str((c["search"], c.get("crit"))))
    check("подсадка: на сделку около +9 % (сутки по 0.4 % в час минус издержки)",
          7.0 < c["check"]["mean_pct"] < 11.0, str(c["check"]["mean_pct"]))
    check("подсадка: вход часом позже тоже в плюсе, но меньше", 0 < c["check"]["late_mean_pct"] < c["check"]["mean_pct"],
          str(c["check"]["late_mean_pct"]))
    check("подсадка: случайные наборы той же корзины и дней не дотягиваются", c["null"] is not None and c["null"] <= res["null_floor"],
          str(c["null"]))
    check("подсадка: в самых оборотных ничего не отобрано",
          not any(x["selected"] for x in res["cells"] if x["bucket"] in ("B1", "B2")), str([x["key"] for x in res["cells"] if x["selected"]][:6]))
    check("ANY в отбор не идёт, сколько бы ни заработал", not any(x["selected"] for x in res["cells"] if x["trigger"] == "ANY"), "")
    pr = res["premise"]
    check("подсадка: посылки П2 и П3 — да (низколиквидные лучше оборотных и в плюсе в обеих половинах)",
          pr["P2_low_beats_top"] and pr["P3_low_positive"], str({k: pr[k] for k in ("P2_low_beats_top", "P3_low_positive")}))
    check("подсадка: П1 — да в обеих половинах: подсаженные имена стреляют, оборотные — нет",
          pr["P1_shoot_more"] and pr["rows"]["B4"]["shot_search"] > 0.01 and pr["rows"]["B4"]["shot_check"] > 0.01
          and pr["rows"]["B1"]["shots"]["0.3"] == 0.0,
          str((pr["rows"]["B4"]["shots"], pr["rows"]["B1"]["shots"])))
    nz = res["noise"]
    check("подсадка: мера шума видит связь поиска с проверкой", nz["corr"] is not None and nz["corr"] > 0.5, str(nz))
    text, tail = L.report(res, {"computed_at": "2026-12-30 01:00", "secs": 1.0})
    check("отчёт: подтверждённая связка названа словами владельца, вывод в хвосте",
          "час дал ≥ +5 % · ниже 250 · срок 24 ч" in text and "**ПОДТВЕРЖДЕНА**" in text and tail.startswith("ВЫВОД"), text[:200])
    check("отчёт: карта сетки на каждый выход", all(f"### {e['label']}" in text for e in L.EXITS), "")
    res2 = copy.deepcopy(res)
    res2["selected"], res2["confirmed"] = 0, []
    w = " ".join(L.words(res))
    check("вывод называет подтверждённые словами и числом, длинный список обрезан с остатком",
          f"подтверждено: {len(res['confirmed'])}" in w and "на сделку в проверке" in w
          and (len(res["confirmed"]) <= L.WORDS_TOP or f"и ещё {len(res['confirmed']) - L.WORDS_TOP}" in w), w[-300:])
    check("слова следуют за числом: без отобранных текст говорит «не отобрано»",
          "не отобрано ни одной связки" in " ".join(L.words(res2)) and "не отобрано ни одной" not in " ".join(L.words(res)), "")


def test_selection_and_confirmation_thresholds():
    s = {"n": 300, "mean_pct": 0.1, "t_day": 2.0, "t_ex": 2.0}
    c = {"trigger": "IGN5", "search": dict(s)}
    check("отбор: ровно на порогах — да", L.is_selected(c), "")
    for k, v in (("n", 299), ("mean_pct", 0.0), ("t_day", 1.99), ("t_ex", 1.99), ("t_ex", None)):
        check(f"отбор: {k} = {v} — нет", not L.is_selected({"trigger": "IGN5", "search": dict(s, **{k: v})}), "")
    check("отбор: ANY — нет", not L.is_selected({"trigger": "ANY", "search": dict(s)}), "")
    v = {"n": 150, "sum_usd": 1.0, "t_day": 2.0, "t_ex": 2.0, "no_top3_usd": 1.0, "late_sum_usd": 1.0}
    ok = L.check_of({"check": dict(v), "null": 0.01}, 5)
    check("проверка: ровно на порогах — все семь критериев да (нуль 0.01 при K = 5)", all(ok.values()) and len(ok) == 7, str(ok))
    for k, val, crit in (("n", 149, "n"), ("sum_usd", 0.0, "sum_pos"), ("t_day", 1.9, "t_day"), ("t_ex", None, "t_ex"),
                         ("no_top3_usd", -1.0, "no_top3"), ("late_sum_usd", None, "late")):
        got = L.check_of({"check": dict(v, **{k: val}), "null": 0.01}, 5)
        check(f"проверка: {k} = {val} роняет именно «{crit}»", [x for x, y in got.items() if not y] == [crit], str(got))
    check("проверка: нуль делится на число отобранных", not L.check_of({"check": dict(v), "null": 0.011}, 5)["null"]
          and L.check_of({"check": dict(v), "null": 0.011}, 4)["null"], "")
    check("проверка: нуль не посчитан — нет", not L.check_of({"check": dict(v), "null": None}, 1)["null"], "")
    check("проверка: сделок нет — все критерии нет", not any(L.check_of({"check": {"n": 0}}, 1).values()), "")


def test_noise_meter_ignores_market_drift():
    rng = np.random.default_rng(9)
    cells = []
    for x in range(60):
        drift = (x % 5) * 2.0                                    # пять выходов: ход рынка за срок одинаков в обеих половинах
        cells.append({"trigger": "IGN5", "search": {"n": 500, "mean_pct": drift + rng.normal(0, 0.1), "ex_mean_pct": rng.normal(0, 0.3)},
                      "check": {"n": 200, "mean_pct": drift + rng.normal(0, 0.1), "ex_mean_pct": rng.normal(0, 0.3)}})
    nz = L.noise_of(cells)
    check("мера шума: общий ход рынка по выходам связью не считается", nz["corr"] is not None and abs(nz["corr"]) < 0.3, str(nz))
    for c in cells:
        c["check"]["ex_mean_pct"] = c["search"]["ex_mean_pct"] + rng.normal(0, 0.05)
    check("мера шума: настоящая связь превышений видна", L.noise_of(cells)["corr"] > 0.8, str(L.noise_of(cells)))
    cells[0]["search"]["ex_mean_pct"] = None
    check("мера шума: ячейка без измеренного превышения в счёт не идёт", L.noise_of(cells)["cells"] == 59, "")
    check("мера шума: ANY и малые ячейки в счёт не идут",
          L.noise_of([dict(c, trigger="ANY") for c in cells])["cells"] == 0
          and L.noise_of([dict(c, search=dict(c["search"], n=99)) for c in cells])["cells"] == 0, "")
    check("мера шума: меньше пяти ячеек — не измерена", L.noise_of(cells[1:4])["corr"] is None, "")


def test_first_premise_needs_both_halves():
    lo, hi = {"shot_search": 0.05, "shot_check": 0.04}, {"shot_search": 0.01, "shot_check": 0.02}
    check("П1: больше в обеих половинах — да", L.shoots_more(lo, hi), "")
    check("П1: больше только в поиске — нет", not L.shoots_more(dict(lo, shot_check=0.02), hi), "")
    check("П1: больше только в проверке — нет", not L.shoots_more(dict(lo, shot_search=0.01), hi), "")
    check("П1: чуть больше — нет, ровно в полтора раза — да",
          not L.shoots_more({"shot_search": 0.1087, "shot_check": 0.1069}, {"shot_search": 0.1050, "shot_check": 0.1053})
          and L.shoots_more({"shot_search": 0.03, "shot_check": 0.03}, {"shot_search": 0.02, "shot_check": 0.02}), "")
    check("П1: ноль против нуля — нет", not L.shoots_more({"shot_search": 0.0, "shot_check": 0.0}, {"shot_search": 0.0, "shot_check": 0.0}), "")
    check("П1: половина не измерена — нет", not L.shoots_more(dict(lo, shot_check=None), hi) and not L.shoots_more(lo, {}), "")


def test_size_is_habitual_turnover_strictly_before():
    n_h = 1400
    t24 = np.full((3, n_h), 100.0)
    t24[0, 500:] = 900.0                                      # оборот вырос с часа 500 навсегда
    t24[1, 700] = 1e9                                         # один безумный отсчёт
    t24[2, :n_h - 10] = np.nan                                # почти нет записи
    sz = L.size_of(t24)
    check("размер: первые новые отсчёты из тридцати медиану не двигают", sz[0, 500] == 100.0 and sz[0, 501] == 100.0, str(sz[0, 498:503]))
    check("размер — медиана 30 суточных отсчётов: переваливает, когда новых отсчётов больше половины",
          sz[0, 500 + 24 * 14] == 100.0 and sz[0, 501 + 24 * 15] == 900.0 and sz[0, 501 + 24 * 30] == 900.0,
          str((sz[0, 500 + 24 * 14], sz[0, 501 + 24 * 15])))
    check("размер: один безумный отсчёт медиану не сдвигает", bool((sz[1, 31 * 24:] == 100.0).all()), "")
    check("размер: отсчёты идут с шагом сутки от часа k−1, час сигнала в них не входит", sz[1, 701] == 100.0 and np.isfinite(sz[1, 24 * 6 + 1]) and np.isnan(sz[1, 24 * 6]),
          str((sz[1, 24 * 6], sz[1, 24 * 6 + 1])))
    check("размер: меньше 7 измеренных отсчётов — не измерен", np.isnan(sz[2]).all(), str(np.isfinite(sz[2]).sum()))
    t24b = t24.copy()
    t24b[:, 600:] = 5.0
    szb = L.size_of(t24b)
    check("размер в час k не зависит от оборота часа k и позже", bool(np.array_equal(szb[:, :601], sz[:, :601], equal_nan=True))
          and szb[1, 601 + 24 * 15] == 5.0, str(szb[1, 601 + 24 * 15]))


def test_size_scheme_keeps_a_pumped_small_coin_small():
    n, n_h = 30, 1200
    f = flat(n, n_h, turn=1.0)
    scale = 1e6 * np.exp(-np.arange(n) / 6.0)[:, None]         # имя 29 — самое малое: ≈ 8 тыс. $ в час, 190 тыс. $ в сутки
    f["buy"], f["sell"] = f["buy"] * scale, f["sell"] * scale
    f["buy"][29, 1000:1030] *= 5000.0                          # памп: оборот малой монеты выше всех
    f["sell"][29, 1000:1030] *= 5000.0
    M = FakeM(f)
    C, lo, hi = L.fund_mats(M, lambda s: zero_fund(n_h))
    crypto = np.ones(n, dtype=bool)
    Ft, Fs = L.Feat(M, crypto, C, "turn"), L.Feat(M, crypto, C, "size")
    check("корзины по обороту суток: малая монета в пампе встаёт на первое место", float(Ft.rank[29, 1020]) == 1.0 and float(Ft.rank[29, 990]) == 30.0,
          str((Ft.rank[29, 990], Ft.rank[29, 1020])))
    check("корзины по размеру: она же остаётся последней", float(Fs.rank[29, 1020]) == 30.0 and float(Fs.rank[29, 990]) == 30.0,
          str((Fs.rank[29, 990], Fs.rank[29, 1020])))
    check("пол 250 тыс. $ убирал её из счёта до пампа, пол 25 тыс. $ — нет", not Ft.elig[29, 990] and bool(Fs.elig[29, 990]),
          str((Ft.elig[29, 990], Fs.elig[29, 990])))
    check("размер не измерен в первые дни — клетка вне счёта с названной причиной",
          not Fs.elig[0, 100] and bool(Fs.why["размер не измерен"][0, 100]) and not Fs.why["размер не измерен"][0, 990], "")
    check("схемы объявлены обе, нижняя и верхняя корзины названы",
          L.SCHEMES["size"]["low"] == "S5" and L.SCHEMES["size"]["top"] == "S1" and L.SCHEMES["size"]["min_turn"] == 25000.0
          and L.SCHEMES["turn"]["min_turn"] == 250000.0 and [b[0] for b in L.SIZE_BUCKETS] == ["ALL", "S1", "S2", "S3", "S4", "S5"]
          and [(a, b) for _, _, a, b in L.SIZE_BUCKETS[1:]] == [(1, 20), (21, 100), (101, 250), (251, 400), (401, L.BIG)], "")


def test_calibration_size_scheme_finds_the_small_coins():
    M, series_of = cal_world(True, n=460, days=140, first=405)
    res = L.run(M, np.ones(len(M.syms), dtype=bool), series_of, say=lambda *a: None, scheme="size")
    by = {c["key"]: c for c in res["cells"]}
    check("схема размера: ячеек 15 × 6 × 5", len(res["cells"]) == 450 and res["scheme"] == "size", str(len(res["cells"])))
    c = by["IGN5/S5/X24"]
    check("схема размера: подсадка в малых монетах отобрана и подтверждена в S5", c["selected"] and c.get("confirmed"), str((c["search"], c.get("crit"))))
    check("схема размера: в крупных ничего не отобрано",
          not any(x["selected"] for x in res["cells"] if x["bucket"] in ("S1", "S2", "S3")), str([x["key"] for x in res["cells"] if x["selected"]][:5]))
    pr = res["premise"]
    check("схема размера: посылки судятся по S5 против S1", pr["low"] == "S5" and pr["top"] == "S1" and pr["P1_shoot_more"]
          and pr["P2_low_beats_top"] and pr["P3_low_positive"], str({k: v for k, v in pr.items() if k != "rows"}))
    check("схема размера: малые монеты ниже пола 250 тыс. $ в счёте есть", by["ANY/S5/X24"]["all"]["n"] > 10000
          and pr["rows"]["S5"]["turn_usd"] < 250000.0, str(pr["rows"]["S5"]["turn_usd"]))
    check("схема размера: корзины не пересекаются и дают все допущенные",
          sum(by[f"ANY/{b}/X24"]["all"]["n"] for b in ("S1", "S2", "S3", "S4", "S5")) == by["ANY/ALL/X24"]["all"]["n"], "")
    text, tail = L.report(res, {"computed_at": "x", "secs": 1.0})
    check("схема размера: отчёт назван своей схемой, корзины — своими словами, сравнение — с крупными",
          "привычному размеру монеты" in text.splitlines()[0] and "размер: ниже 400" in text and "у крупных" in tail and "самых оборотных" not in tail,
          text.splitlines()[0])
    check("схема оборота: отчёт назван своей", "обороту последних суток" in L.report(cal(False), {"computed_at": "x", "secs": 1.0})[0].splitlines()[0], "")


def test_stats_arithmetic():
    n_h = 2000
    net = np.full((3, n_h), np.nan, dtype=np.float32)
    off = np.full((3, n_h), 24, dtype=np.int16)
    k_s = np.arange(200, 400, 10)                                # поиск: 20 сделок по +100 б.п. у имени 0
    net[0, k_s] = 100.0
    net[0, k_s + 1] = 50.0                                       # вход часом позже
    net[1, 300] = 5000.0                                         # один выстрел у имени 1
    net[2, 310] = -300.0
    mu = np.full(n_h, 20.0)
    I = np.concatenate([np.zeros(20, dtype=int), [1, 2, 2]])
    K = np.concatenate([k_s, [300, 310, 320]])                   # последняя клетка не измерена
    st = L.cell_stats(I, K, net, off, mu, n_h)
    a = st["all"]
    check("сделок 22, одна клетка не измерена и названа", a["n"] == 22 and st["unmeasured"] == 1, str((a["n"], st["unmeasured"])))
    check("Σ при билете 100 $: 20 × 1 $ + 50 $ − 3 $", abs(a["sum_usd"] - 67.0) < 1e-6, str(a["sum_usd"]))
    check("на сделку — среднее, медиана рядом и меньше", abs(a["mean_pct"] - 67.0 / 22) < 1e-6 and a["median_pct"] == 1.0, str(a["mean_pct"]))
    check("без трёх лучших имён — ноль имён остаётся: Σ минус всё положительное и отрицательное", abs(a["no_top3_usd"]) < 1e-6, str(a["no_top3_usd"]))
    check("доля выстрелов ≥ +30 % и худшая сделка", abs(a["shots"] - 1 / 22) < 1e-9 and a["worst_pct"] == -3.0, str((a["shots"], a["worst_pct"])))
    check("превышение над корзиной: минус среднее корзины того же часа", abs(a["ex_mean_pct"] - (67.0 / 22 - 0.2)) < 1e-6, str(a["ex_mean_pct"]))
    check("вход часом позже: считаются только измеренные", a["late_n"] == 20 and abs(a["late_sum_usd"] - 10.0) < 1e-6, str((a["late_n"], a["late_sum_usd"])))
    check("август — поиск, период проверки пуст", st["search"]["n"] == 22 and st["check"]["n"] == 0, "")
    cm = L.cross_mean(np.where(np.arange(30)[:, None] < 25, 10.0, np.nan) * np.ones((30, 5)), np.ones((30, 5), dtype=bool))
    check("среднее корзины: при 25 именах есть", bool((cm == 10.0).all()), str(cm))
    few = np.zeros((30, 5), dtype=bool)
    few[:19] = True
    check(f"среднее корзины: меньше {L.CROSS_MIN} имён — не измерено", np.isnan(L.cross_mean(np.full((30, 5), 10.0), few)).all(), "")


def test_null_share_is_uniform_for_random_entries():
    rng = np.random.default_rng(1)
    n, n_h = 60, 3400
    net = rng.normal(0, 300, (n, n_h)).astype(np.float32)
    bm = np.ones((n, n_h), dtype=bool)
    k0 = int((L.SPLIT - BASE) // HOUR)
    shares = []
    for s in range(20):
        K = rng.integers(k0, n_h - 10, 300)
        I = rng.integers(0, n, 300)
        shares.append(L.null_share(I, K, net, bm, 200, np.random.default_rng(100 + s)))
    check("нуль на случайных входах не кричит: доля размазана, а не прижата к нулю",
          0.3 < float(np.mean(shares)) < 0.7 and min(shares) >= 0.0, str(np.round(shares, 2)))
    net2 = net.copy()
    K = rng.integers(k0, n_h - 10, 300)
    I = rng.integers(0, n, 300)
    net2[I, K] += 200.0
    check("нуль на подсаженном превышении прижат к нулю", L.null_share(I, K, net2, bm, 200, np.random.default_rng(5)) <= 0.01, "")
    check("в поиске сделок нет на проверке — нуль не измерен", L.null_share(I, np.full(300, 300), net, bm, 50, rng) is None, "")


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            print(name)
            try:
                fn()
            except Exception as e:                           # noqa: BLE001
                import traceback
                traceback.print_exc()
                FAILS.append(f"{name}: {type(e).__name__}")
    print("провалов:", len(FAILS), FAILS)
    sys.exit(1 if FAILS else 0)
