#!/usr/bin/env python3
"""Проверки стенда `short_guard_lab.py`: сетка, уровни, пауза без будущего, касса ядра, вердикт."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import buy_repeat_cap as CAP                                  # noqa: E402
import h24_short_real as HR                                   # noqa: E402
import short_guard_lab as L                                   # noqa: E402
import trades as TR                                           # noqa: E402
import test_buy_repeat_cap as F                               # noqa: E402

FAILS = []
BASE, HOUR = HR.BASE, HR.HOUR
NOW = BASE + 290 * HOUR


def check(name, ok, detail=""):
    print(("ok " if ok else "FAIL ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


class M(F.M):
    def v(self, fld, sym, k):
        i = self.row.get(sym)
        if i is None or k < 0 or k >= self.n_h:
            return None
        x = float(self.m[fld][i, k])
        return None if x != x else x


def trade(sym, k, arm="gbm"):
    t = F.trade(sym, k)
    t["arm"] = arm
    return t


def fund0(*_a):
    return 0.0


def test_grid():
    ps = L.policies()
    by = {p["key"]: p for p in ps}
    groups = {}
    for p in ps:
        groups[p["group"]] = groups.get(p["group"], 0) + 1
    check("сетка — та, что объявлена: книга как есть и 27 связок, A5 B6 C8 D2 E4 F2",
          len(ps) == 28 and len(by) == 28 and groups == {"0": 1, "A": 5, "B": 6, "C": 8, "D": 2, "E": 4, "F": 2}, str(groups))
    check("предел на монету = потолок × средний m; нет уровня — предела нет",
          L.bound_pct(by["base"]) is None and L.bound_pct(by["A_m1"]) == 10.0 and L.bound_pct(by["A_m0.5"]) == 5.0
          and L.bound_pct(by["C_c5_m2"]) == 10.0 and L.bound_pct(by["C_c3_mx"]) is None and L.bound_pct(by["C_c3_m3"]) == 9.0
          and L.bound_pct(by["F_m1_m3"]) == 20.0 and L.bound_pct(by["F_s50_m2"]) == 20.0 and L.bound_pct(by["E_up50_mx"]) is None, "")
    check("уровень — то же число, что у книги `h48b`; потолок книги — число ядра; пороги объявленные",
          L.LVL == CAP.LIQ_UP == 0.95 and L.BOOK_CAP == TR.NAME_CAP_SHARE == 0.1 and L.KEEP_SHARE == 0.95
          and L.SEEDS == 200 and L.NULL_Q == 0.95 and L.DEPOSIT == 1000.0, "")
    check("спутник связки — она же без паузы и фильтра", L.companion(by["D_ban24"])["ban_h"] is None
          and L.companion(by["E_up50_m1"])["skip_up"] is None and L.companion(by["E_up50_m1"])["exits"] == by["A_m1"]["exits"], "")
    check("связка переводится в аргументы пути: уровень 0.95·m и потеря m билетов",
          L.walk_kw(L.X(2, 0.5)) == {"liq": 1.9, "liq_loss_bp": 2e4, "stop_close": 0.5} and L.walk_kw(L.X()) == {}, str(L.walk_kw(L.X(2, 0.5))))


def test_level_m():
    m = M({"UP": F.flat(0, 299, 1.0, highs={20: 3.0})})
    t = trade("UP", 10)
    a = CAP.walk(t, m, horizon=24, liq=0.95, now=NOW)
    b = CAP.walk(t, m, horizon=24, liq=1.9, liq_loss_bp=2e4, now=NOW)
    c = CAP.walk(t, m, horizon=24, liq=2.85, liq_loss_bp=3e4, now=NOW)
    check("умолчание пути прежнее: уровень 0.95 — потеря 100 %", a[0] == -1e4 and a[2] == CAP.WHY_LIQ, str(a))
    check("уровень m = 2: рост до +200 % закрывает с потерей 200 %", b[0] == -2e4 and b[2] == CAP.WHY_LIQ, str(b))
    check("уровень m = 3 при росте +200 % не срабатывает: нога доживает до срока", c[2] == CAP.WHY_TERM and abs(c[0]) < 100, str(c))


def test_path_and_prior():
    m = M({"UP": F.flat(0, 299, 1.0, {5: 0.5, 20: 1.2}, {10: 5.0, 15: 1.6}), "NO": ({}, {})})
    h0, ups = L.path_ups(trade("UP", 10), m, 24)
    check("рост по часам срока: час входа — закрытие, дальше максимум часа",
          h0 == 10 and len(ups) == 25 and abs(ups[0]) < 1e-6 and abs(ups[5] - 0.6) < 1e-6 and abs(ups[10] - 0.2) < 1e-6
          and float(np.nanmax(ups)) < 0.61, str(ups[:11]))
    check("пути нет — None", L.path_ups(trade("NO", 10), m, 24) is None and L.path_ups(trade("ZZ", 10), m, 24) is None, "")
    check("рост за сутки до сигнала: закрытие часа решения к закрытию за 24 ч до него",
          abs(L.prior_up(trade("UP", 29), m) - 1.0) < 1e-6 and abs(L.prior_up(trade("UP", 60), m)) < 1e-6
          and L.prior_up(trade("UP", 10), m) is None and L.prior_up(trade("NO", 60), m) is None, str(L.prior_up(trade("UP", 29), m)))


def test_ban_has_no_future():
    class Tab:
        pass
    tab = Tab()
    tab.sym = ["A", "A", "A", "A", "B", "A"]
    tab.T = np.array([0.0, 5.0, 12.0, 40.0, 12.0, 13.0]) * HOUR
    tab.exit = np.array([10.0, 29.0, 36.0, 64.0, 36.0, 20.0]) * HOUR
    whys = np.array([CAP.WHY_LIQ, CAP.WHY_TERM, CAP.WHY_TERM, CAP.WHY_TERM, CAP.WHY_TERM, CAP.WHY_LIQ], dtype=object)
    keep = L.ban_keep(np.arange(6), tab, whys, 24)
    check("нога, открытая ДО события, остаётся; после события в паузу — снята; другая монета не тронута; после паузы — берётся",
          list(keep) == [True, True, False, True, True, False], str(list(keep)))
    keep = L.ban_keep(np.arange(6), tab, whys, 2)
    check("пауза 2 ч: событие в 10 ч снимает только входы до 12 ч включительно; событие ноги в 13 ч живёт",
          list(keep) == [True, True, False, True, True, True], str(list(keep)))
    whys2 = whys.copy()
    whys2[0] = CAP.WHY_TERM
    keep = L.ban_keep(np.arange(6), tab, whys2, 24)
    check("первого события нет — его паузы нет; событие ноги в 13 ч (выход в 20 ч) снимает вход в 40 ч",
          list(keep) == [True, True, True, False, True, True], str(list(keep)))
    whys3 = np.array([CAP.WHY_LIQ, CAP.WHY_TERM, CAP.WHY_LIQ, CAP.WHY_TERM, CAP.WHY_TERM, CAP.WHY_TERM], dtype=object)
    keep = L.ban_keep(np.arange(6), tab, whys3, 24)
    check("снятая нога события не порождает: её «срабатывание» паузу не продлевает",
          list(keep) == [True, True, False, True, True, False], str(list(keep)))


def world():
    """PUMP: +150 % на часах 30…40 и возврат; CALM падает на 10 % — шорт в плюсе."""
    paths = {"PUMP": F.flat(0, 299, 1.0, {k: 2.5 for k in range(30, 41)}),
             "CALM": F.flat(0, 299, 1.0, {k: 0.9 for k in range(25, 300)})}
    m = M(paths)
    tr = [trade("PUMP", 20, "gbm"), trade("CALM", 20, "gbm"), trade("PUMP", 20, "nn"), trade("CALM", 120, "nn"),
          dict(F.trade("PUMP", 31, px=2.5), arm="gbm")]
    return m, tr


def test_cash_is_the_core():
    m, tr = world()
    s = L.Sample("x", tr, np.ones(len(tr), dtype=bool), 24, m, fund0, NOW)
    check("ноги выборки и руки", len(s.idx) == 5 and s.arms == ["gbm", "nn"], f"{len(s.idx)} {s.arms}")
    base = L.policies()[0]
    legs = s.legs(base)
    c = L.cash(s, legs, base["cap"])
    g = [t for t in c if t["arm"] == "gbm" and t["hour"] == c[0]["hour"]]
    check("размер — ядро: депозит поровну на руки, билет = 500 / (ног в часе × срок), фиксированный",
          len(g) == 2 and all(abs(t["size"] - 500.0 / (2 * 24)) < 1e-9 for t in g), str([t["size"] for t in g]))
    check("деньги считает ядро: pnl = размер × итог ноги", all(abs(t["pnl"] - round(t["size"] * t["net_bp"] / 1e4, 2)) < 1e-9 for t in c), "")
    r = L.measure(s, c, split=BASE + 100 * HOUR)
    usd = sum(t["pnl"] for t in c)
    check("доход и половины по дате выхода сходятся с суммой кассы",
          abs(r["income_pct"] - round(usd / 10, 2)) < 0.011 and abs(r["h1_pct"] + r["h2_pct"] - r["income_pct"]) < 0.011
          and r["h2_pct"] > 0 and r["n"] == 5 and r["hits"] == 0, str(r))
    late = [t for t in c if t["arm"] == "nn" and t["sym"] == "CALM"][0]
    check("билет фиксированный: после закрытых сделок размер считается от стартового капитала, не от счёта",
          abs(late["size"] - 500.0 / 24) < 1e-9 and abs(sum(t["pnl"] for t in c if t["arm"] == "nn" and t["sym"] == "PUMP")) > 0.001,
          str(late["size"]))
    r_mid = L.measure(s, c, split=BASE + 130 * HOUR)
    check("половины делятся по дате ВЫХОДА: нога, открытая до раздела и закрытая после, идёт во вторую",
          abs(r_mid["h2_pct"] - late["pnl"] / 10) < 0.011 and late["opened_at"] < BASE + 130 * HOUR < late["exit_ts"], str(r_mid))
    # худший момент: часы 30…40, две ноги PUMP по −150 % своего размера, CALM gbm в плюсе закрыта не раньше 44
    want = (-(500.0 / 48 + 500.0 / 24) * 1.5 + 500.0 / 48 * 0.1) / 10     # две ноги PUMP по −150 %, CALM gbm +10 %
    check("худший момент по открытым — сумма открытых ног по максимуму часа, в % депозита",
          abs(r["open_worst_pct"] - want) < 0.011, f"{r['open_worst_pct']} против {want:.3f}")
    check("книга как есть пересидела памп: худшая нога около нуля, просадка с открытыми глубже закрытой",
          r["worst_leg_pct"] > -1.0 and r["dd_pct"] <= r["open_worst_pct"] + 0.011 and r["day_worst_pct"] > -0.1, str(r))
    a1 = [p for p in L.policies() if p["key"] == "A_m1"][0]
    r1 = L.run_policy(s, a1)
    check("уровень m = 1: ноги PUMP закрыты ровно на −100 %, худший момент ограничен размером ног, доход ниже книги",
          r1["worst_leg_pct"] == -100.0 and r1["hits"] == 2 and abs(r1["open_worst_pct"] - (-(500.0 / 48 + 500.0 / 24) + 500.0 / 48 * 0.1) / 10) < 0.011
          and r1["open_worst_pct"] > r["open_worst_pct"] and r1["income_pct"] < r["income_pct"] - 3.0, str(r1))
    check("нога, вошедшая на вершине, взята и уровнем не тронута", r1["n"] == 5, str(r1))
    c3 = L.cash(s, legs, 0.01)
    check("потолок на монету режет размер в самой кассе ядра", max(t["size"] for t in c3) <= 5.0 + 1e-9 and any(t.get("name_capped") for t in c3),
          str([t["size"] for t in c3]))
    half = [p for p in L.policies() if p["key"] == "F_m1_m3"][0]
    lh = s.legs(half)
    ch = L.cash(s, lh, half["cap"])
    check("нога пополам: две части на каждую ногу, размер части вдвое меньше, уровни разные",
          len(lh) == 10 and sorted(round(t["size"], 4) for t in ch if t["arm"] == "gbm" and t["hour"] == c[0]["hour"]) == [round(500.0 / 96, 4)] * 4
          and {t["_m"] for t in ch} == {1, 3}, str(sorted(t["size"] for t in ch)))
    e = [p for p in L.policies() if p["key"] == "E_up100_mx"][0]
    check("фильтр входа снимает ногу в монету, выросшую за сутки на ≥ 100 %, и только её",
          len(s.legs(e)) == 4 and all(not (leg[0] == 4) for leg in s.legs(e)), str(len(s.legs(e))))
    d = [p for p in L.policies() if p["key"] == "D_ban24"][0]
    check("пауза: вход в монету в сутки после срабатывания снят", len(s.legs(d)) == 4 and all(leg[0] != 4 for leg in s.legs(d)), str(len(s.legs(d))))
    check("доход для нулей — та же касса", L.income_pct(s, legs, base["cap"]) == r["income_pct"], "")


def test_verdict_and_words():
    by = {p["key"]: p for p in L.policies()}
    base = {"h1_pct": 100.0, "h2_pct": 50.0, "day_worst_pct": -5.0, "open_worst_pct": -8.0, "income_pct": 150.0}
    good = dict(base, hits=3)
    cb, cg = {"income_pct": 10.0, "open_worst_pct": -60.0}, {"income_pct": 30.0, "open_worst_pct": -10.0}
    v = L.verdict(by["A_m2"], good, base, cg, cb)
    check("все критерии — проходит", v["holds"] and not v["never_hit"] and L.words(v) == "проходит", str(v))
    v = L.verdict(by["A_m2"], dict(good, hits=0), base, cg, cb)
    check("ни разу не сработала — сказано словами", v["holds"] and v["never_hit"] and "ни разу не сработала" in L.words(v), L.words(v))
    v = L.verdict(by["C_c3_mx"], good, base, cg, cb)
    check("нет жёсткого уровня — К0 нет", not v["criteria"]["K0_bound"] and not v["holds"] and "нет предела" in L.words(v), L.words(v))
    v = L.verdict(by["A_m2"], dict(good, h2_pct=47.4), base, cg, cb)
    check("вторая половина 94.8 % — К1 нет", not v["criteria"]["K1_income"] and "теряет доход" in L.words(v), L.words(v))
    v = L.verdict(by["A_m2"], dict(good, h2_pct=47.5), base, cg, cb)
    check("ровно 95 % — К1 да", v["criteria"]["K1_income"], "")
    v = L.verdict(by["A_m2"], dict(good, day_worst_pct=-5.1), base, cg, cb)
    check("худший день хуже — К2 нет", not v["criteria"]["K2_tail"] and "хвост хуже" in L.words(v), L.words(v))
    v = L.verdict(by["A_m2"], dict(good, open_worst_pct=-8.1), base, cg, cb)
    check("худший момент хуже — К2 нет", not v["criteria"]["K2_tail"], "")
    v = L.verdict(by["A_m2"], good, base, dict(cg, income_pct=9.0), cb)
    check("в катастрофе доход ниже — К3 нет", not v["criteria"]["K3_cat"] and "не спасает в катастрофе" in L.words(v), L.words(v))
    v = L.verdict(by["A_m2"], good, base, None, None)
    check("выборки с катастрофой нет — К3 не выполнен, а не «да»", not v["criteria"]["K3_cat"], "")
    v = L.verdict(by["A_m2"], dict(good, h1_pct=None), base, cg, cb)
    check("половина не измерена — К1 нет", not v["criteria"]["K1_income"], "")
    v = L.verdict(by["D_ban24"], good, base, cg, cb, {"beats": False})
    check("пауза не лучше случайного прореживания — К4 нет", "K4_null" in v["criteria"] and not v["holds"]
          and "случайного прореживания" in L.words(v), L.words(v))
    v = L.verdict(by["D_ban24"], good, base, cg, cb, {"beats": True})
    check("пауза лучше случайного — проходит; у связки без прореживания К4 нет вовсе",
          v["holds"] and "K4_null" not in L.verdict(by["A_m2"], good, base, cg, cb)["criteria"], "")
    v = L.verdict(by["D_ban24"], good, base, cg, cb, None)
    check("нуль не посчитан — К4 не выполнен", not v["holds"], "")
    rows = {p["key"]: {"income_pct": 10.0 * i} for i, p in enumerate(L.policies())}
    check("монотонность группы A", L.monotone(rows), "")
    rows["A_m2"]["income_pct"] = 1.0
    check("немонотонность группы A поймана", not L.monotone(rows), "")
    verds = {p["key"]: {"holds": p["key"] in ("A_m3", "C_c5_m2", "A_m1", "C_c3_m1")} for p in L.policies()}
    rows = {p["key"]: {"h1_pct": 1.0} for p in L.policies()}
    rows["A_m1"]["h1_pct"] = 5.0
    check("первой называется связка с наименьшим пределом, при равенстве — с большим доходом первой половины",
          L.pick(L.policies(), verds, rows) == ["C_c3_m1", "A_m1", "C_c5_m2", "A_m3"], str(L.pick(L.policies(), verds, rows)))


def test_run_and_report():
    m, tr = world()
    for k in range(50, 250, 4):
        tr.append(trade("CALM", k, "gbm" if k % 8 else "nn"))
    tr.append(trade("PUMP", 100, "gbm"))
    said = []
    was = L.LAB.SPLIT
    L.LAB.SPLIT = BASE + 130 * HOUR
    try:
        sets = {"h24r": (tr, np.ones(len(tr), dtype=bool), 24), "h48b": (tr, np.ones(len(tr), dtype=bool), 48)}
        res = L.run(sets, m, fund0, say=said.append, now=NOW, seeds=5)
    finally:
        L.LAB.SPLIT = was
    r = res["samples"]["h24r"]
    check("прогон: строки всех 28 связок, вердикты 27, нули у шести связок с прореживанием",
          len(r["rows"]) == 28 and len(r["verdicts"]) == 27 and len(r["nulls"]) == 6 and "verdicts" not in res["samples"]["h48b"],
          f"{len(r['rows'])} {len(r['verdicts'])} {len(r['nulls'])}")
    check("книга как есть пересидела памп, у m = 1 ноги закрыты на −100 % и доход ниже, у m = 2 уровень не достигнут",
          r["rows"]["base"]["worst_leg_pct"] > -1.0 and r["rows"]["A_m1"]["worst_leg_pct"] == -100.0
          and r["rows"]["A_m1"]["income_pct"] < r["rows"]["base"]["income_pct"] and not r["verdicts"]["A_m1"]["holds"]
          and r["rows"]["A_m2"]["hits"] == 0 and r["rows"]["A_m2"]["income_pct"] == r["rows"]["base"]["income_pct"], str(r["rows"]["A_m1"]))
    check("уровень, которого цена не достигла, проходит со словами «ни разу не сработала»",
          r["verdicts"]["A_m2"]["never_hit"] == (r["verdicts"]["A_m2"]["holds"]) and r["verdicts"]["A_m2"]["criteria"]["K1_income"], str(r["verdicts"]["A_m2"]))
    check("ход напечатан по выборкам и по вердиктам", len(said) == 3 and "прошли" in said[2], str(said))
    text = L.report(res, {"computed_at": "2026-12-29 23:40"})
    check("отчёт: таблица главной выборки, К4, выборка с катастрофой и раздел оговорок",
          "| книга как есть: без предела, потолок 10 % | нет |" in text and "точка отсчёта" in text and "К4, прореживание" in text
          and "К3 судится по этой таблице" in text and "Чего стенд НЕ говорит" in text and text.count("| жёсткий уровень m = 1:") == 2, text[:200])


def main():
    for f in (test_grid, test_level_m, test_path_and_prior, test_ban_has_no_future, test_cash_is_the_core,
              test_verdict_and_words, test_run_and_report):
        print(f.__name__)
        f()
    print(f"\nпровалов: {len(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
