#!/usr/bin/env python3
"""Проверки перебора лонг-вариантов: путь выхода лонга, знак funding, нуль связками, суд, калибровочная пара."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import asset_types as AT                                      # noqa: E402
import h24_long_lab as G                                      # noqa: E402
import h24_short_lab as L                                     # noqa: E402
import h24_short_real as HR                                   # noqa: E402

N_H = 24 * 150
FAILS = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def fake_mats(rng, n=60, planted=False):
    M = L.Mats.__new__(L.Mats)
    names = [f"A{i:02d}USDT" for i in range(n)] + list(L.PROXY)
    M.n_h = N_H
    M.row = {s: i for i, s in enumerate(names)}
    M.m = {f: np.full((len(names), N_H), np.nan, dtype=np.float32) for f in G.FIELDS}
    for i in range(len(names)):
        # оборот растёт с номером имени: последние 20 из A.. — топ-20 среди A (прокси оборотом ниже всех)
        turn = 1e5 * (i + 1) if i < n else 1e3
        drift = 0.0012 if (planted and n - 20 <= i < n) else 0.0
        c = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, N_H) + drift))
        M.m["mid_close"][i] = c
        M.m["mid_high"][i] = c * 1.004
        M.m["mid_low"][i] = c * 0.996
        M.m["buy"][i] = turn / 2
        M.m["sell"][i] = turn / 2
        M.m["spread_bp"][i] = 5.0
        M.m["oi_usd"][i] = 1e6
        M.m["liq_short"][i] = 0.0
        M.m["liq_long"][i] = 0.0
        M.m["fr"][i] = 0.0001
    M.first = {s: 0 for s in names}
    M.first_all = 0
    return M


def make_longs(M, rng, n=60):
    tr = []
    for k in range(30, N_H - 60):
        for _ in range(2):
            sym = f"A{rng.integers(n):02d}USDT"
            T = HR.BASE + k * 3600
            t = {"sym": sym, "arm": "gbm" if k % 2 else "nn", "side": "long", "state": "закрыта",
                 "opened_at": T, "decided_at": T + 700, "exit_ts": T + 24 * 3600, "closes_at": T + 24 * 3600,
                 "fill_in": float(M.m["mid_close"][M.row[sym], k]), "fee_bp": 11.0, "slip_out_bp": 5.0,
                 "rank": float(rng.integers(1, 30))}
            t["net_bp"] = G.long_exit(t, M, horizon=24)[0]    # книга и путь — одна цена
            tr.append(t)
    return tr


def series_factory(rate=0.0):
    tm = np.arange(HR.BASE - 16 * 3600, HR.BASE + (N_H + 48) * 3600, 8 * 3600, dtype=np.int64) * 1000
    ser = (tm, np.full(len(tm), rate))
    return lambda sym: ser


def lab(planted, seed=7):
    rng = np.random.default_rng(seed)
    M = fake_mats(rng, planted=planted)
    tr = make_longs(M, rng)
    so = series_factory()
    X = AT.Cross(M, {})
    old, G.SEEDS = G.SEEDS, 200
    try:
        res = G.run({"L24": (tr, tr, False, "лонги")}, M, X, lambda s, a, b: HR.funding_bp(so(s), a, b), so,
                    say=lambda *a: None)
    finally:
        G.SEEDS = old
    return res


def flat_mats(path):
    """Одно имя с заданным путём закрытий; максимум часа на 0.5 % выше закрытия."""
    M = L.Mats.__new__(L.Mats)
    M.n_h = len(path) + 2
    M.row = {"XUSDT": 0}
    M.m = {f: np.full((1, M.n_h), np.nan, dtype=np.float32) for f in G.FIELDS}
    c = np.array(list(path) + [path[-1], path[-1]], dtype=np.float32)
    M.m["mid_close"][0] = c
    M.m["mid_high"][0] = c * 1.005
    M.m["mid_low"][0] = c * 0.995
    return M


def main():
    # --- путь выхода лонга ---
    T = HR.BASE + 2 * 3600
    t = {"sym": "XUSDT", "opened_at": T, "decided_at": T, "fill_in": 100.0, "fee_bp": 11.0, "slip_out_bp": 5.0}
    M = flat_mats([100, 100, 103, 106, 109, 112, 115, 118, 121, 124, 127, 130] + [130] * 30)
    r = G.long_exit(t, M, horizon=24)
    check("срок: лонг получает ход цены минус комиссия и проскальзывание",
          r is not None and abs(r[0] - (3000.0 - 16.0)) < 1.0, str(r))
    r = G.long_exit(t, M, horizon=24, take=0.05)
    check("тейк лонга: в час входа известно только закрытие, уровень взят следующим часом ровно по уровню",
          r is not None and abs(r[0] - (500.0 - 11.0)) < 1e-6 and r[1] == HR.BASE + 4 * 3600, str(r))
    Mh = flat_mats([100, 100, 100, 104.6] + [100] * 40)       # максимум часа 105.12: уровень задет, но не пройден на 0.2 %
    r = G.long_exit(t, Mh, horizon=24, take=0.05)
    check("касание уровня без прохода насквозь тейком не засчитано",
          r is not None and abs(r[0] - (0.0 - 16.0)) < 1.0, str(r))
    Md = flat_mats([100, 100, 95, 88] + [70] * 40)
    r = G.long_exit(t, Md, horizon=24, stop_close=0.10)
    check("стоп лонга по закрытию часа: цена закрытия, а не уровень, и надбавка стресса",
          r is not None and abs(r[0] - (-1200.0 - 16.0 - G.STRESS_BP)) < 1.0 and r[1] == HR.BASE + 4 * 3600, str(r))
    r0 = L.path_exit(t, Md, horizon=24, short=True)
    r1 = G.long_exit(t, Md, horizon=24)
    check("без уровней лонг — зеркало шорта: ходы противоположны, издержки те же",
          r0 and r1 and abs((r0[0] + 16.0) + (r1[0] + 16.0)) < 1e-6, f"{r0} {r1}")
    t2 = dict(t, sym="NOPE")
    check("имени нет в сводках — не измерено, а не ноль", G.long_exit(t2, M) is None)
    # --- funding и обратная сторона ---
    so = series_factory(rate=0.0001)
    f_short = HR.funding_bp(so("X"), T, T + 24 * 3600)
    f_long = G.long_fund(lambda s, a, b: HR.funding_bp(so(s), a, b), t, T + 24 * 3600)
    check("funding лонга — со знаком, обратным шорту", f_short > 0 and abs(f_long + f_short) < 1e-9, f"{f_short} {f_long}")
    check("funding не покрыт — прочерк, а не ноль",
          G.long_fund(lambda s, a, b: None, t, T + 3600) != G.long_fund(lambda s, a, b: None, t, T + 3600))
    q = G.as_long({"sym": "X", "px_live": 200.0, "fill_in": 199.0, "opened_at": T})
    check("лонг по шорту входит по живой цене ПЛЮС проскальзывание, а не по цене шорта",
          abs(q["fill_in"] - 200.0 * (1 + G.SLIP / 1e4)) < 1e-9, str(q["fill_in"]))
    # --- нуль связками «имя × сутки» ---
    rng = np.random.default_rng(1)
    # 10 имён × 40 суток, по 10 сделок на пару: связок 400, сделок 4000
    tr = [{"sym": f"N{j % 10}", "opened_at": HR.BASE + (j // 100) * 86400 + (j % 7) * 3600} for j in range(4000)]
    net = rng.normal(0, 100, 4000)
    tab = L.Table(tr, net, np.zeros(4000), [x["opened_at"] + 3600 for x in tr])
    P = G.Pool(tab, "all")
    check("связка — имя за сутки: связок столько, сколько пар «имя × сутки», а не сделок",
          len(P.S) == 400 and P.total == 4000 and float(P.N.min()) == 10.0, f"{len(P.S)} {P.total}")
    old, G.SEEDS = G.SEEDS, 300
    lo, hi = P.share(400, float(net.mean()) - 30.0, rng), P.share(400, float(net.mean()) + 30.0, rng)
    G.SEEDS = old
    check("нуль различает: набор хуже среднего обгоняют почти все случайные, лучше среднего — почти никто",
          lo is not None and hi is not None and lo > 0.95 and hi < 0.05, f"{lo} {hi}")
    check("набор размером с весь источник нулём не судится", P.share(4000, 0.0, rng) is None)
    # --- отбор и суд ---
    good = {"n": 400, "per_trade_pct": 0.5, "t_day": 2.5, "usd": 200.0, "wo_top3n": 50.0}
    v = {"kind": "filter", "search": good, "check": good, "null_search": 0.03, "null_check": 0.02}
    check("отбор по поиску: плюс, t и нуль", G.is_selected(v))
    check("отбор не проходит без нуля у фильтра", not G.is_selected(dict(v, null_search=None)))
    check("отбор не проходит при малом числе сделок", not G.is_selected(dict(v, search=dict(good, n=G.MIN_N_SEARCH - 1))))
    check("суд: нуль 0.02 проходит при одном отобранном", all(G.check_of(v, 1).values()))
    check("суд: тот же нуль НЕ проходит при пяти отобранных — поправка на число",
          not G.check_of(v, 5)["null"] and G.check_of(v, 5)["t_day"])
    check("суд: Σ без трёх лучших имён в минусе — не подтверждён",
          not all(G.check_of(dict(v, check=dict(good, wo_top3n=-1.0)), 1).values()))
    check("выходу и базе нуль отбора не назначается", "null" not in G.check_of(dict(v, kind="exit"), 3))
    # --- калибровочная пара ---
    res = lab(planted=True)
    by = {(x["src"], x["key"]): x for x in res["variants"]}
    check("подсаженный рост у 20 самых оборотных имён найден и подтверждён фильтром места",
          ("L24", "top20") in [tuple(k) for k in res["confirmed"]], str(res["confirmed"]))
    check("фильтр «ниже 150» и «ниже 50» при этом не подтверждены",
          not any(tuple(k)[1] in ("p151", "rep3_p51", "rep3_p151") for k in res["confirmed"]), str(res["confirmed"]))
    b = by[("L24", "base")]
    p = by[("L24", "h24_path")]
    check("сверка: срок 24 ч по пути даёт те же деньги, что запись",
          b["all"]["n"] == p["all"]["n"] and abs(b["all"]["usd"] - p["all"]["usd"]) < 1.0, f"{b['all']} {p['all']}")
    e = res["sources"]["L24"]["excess"]["all"]
    check("отбор сверх всех монет измерен и около нуля у случайных лонгов", e.get("n", 0) > 1000 and abs(e["excess_mean_pct"]) < 0.5, str(e))
    res0 = lab(planted=False)
    check("на шуме не подтверждено ничего", not res0["verdict"]["found"], str(res0["confirmed"]))
    text, tail = G.report(res, {"computed_at": "2026-12-29 00:00"})
    check("отчёт называет вердикт и хвост для лога короче полного", "ПОДТВЕРЖДЕНО" in tail and len(tail) < len(text))
    res2 = dict(res, sources=dict(res["sources"], LSIT=dict(res["sources"]["L24"], label="ситуационная")),
                variants=res["variants"] + [dict(by[("L24", "base")], src="LSIT")])
    line = [x for x in G.report(res2, {"computed_at": "2026-12-29 00:00"})[0].split("\n") if x.startswith("| LSIT · ")]
    check("у ситуационной книги «сверх всех монет» не печатается числом",
          len(line) == 1 and line[0].count(G.NOT_COMPARABLE) == 3 and "- LSIT:" not in G.report(res2, {"computed_at": "x"})[0],
          str(line))
    line = [x for x in text.split("\n") if x.startswith("| L24 · лонги |")]
    check("у книги со сроком оно напечатано числом", len(line) == 1 and G.NOT_COMPARABLE not in line[0], str(line))
    text0, _ = G.report(res0, {"computed_at": "2026-12-29 00:00"})
    check("отчёт на шуме говорит «НЕ найдено»", "стабильного лонг-варианта НЕ найдено" in text0)
    if FAILS:
        print(f"\nне прошло: {len(FAILS)}")
        sys.exit(1)
    print("\nвсе проверки прошли")


if __name__ == "__main__":
    main()
