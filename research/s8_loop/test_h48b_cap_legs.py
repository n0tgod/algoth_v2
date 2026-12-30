"""Проверки разбора `h48b_cap_legs.split`: вклады сходятся с разницей, каждая нога в своей корзине."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h48b_cap_legs as M                                     # noqa: E402
import trades as TR                                           # noqa: E402

OK = FAIL = 0


def check(name, cond):
    global OK, FAIL
    if cond:
        OK += 1
        print("ok  ", name)
    else:
        FAIL += 1
        print("FAIL", name)


def leg(arm, sym, h, net=None, liq=False, side="short"):
    t = {"arm": arm, "sym": sym, "opened_at": 1_700_000_000 + h * 3600, "side": side,
         "state": "закрыта" if net is not None else "открыта", "net_bp": net,
         "closes_at": 1_700_000_000 + (h + 48) * 3600}
    if liq:
        t["exit_reason"] = TR.LIQ_REASON
    return t


FUND = lambda s, a, b: 10.0                                    # noqa: E731  +10 б.п. каждой ноге

old = [leg("gbm", "AAA", 0, 500.0), leg("gbm", "BBB", 1, -22800.0), leg("nn", "MAG", 2),
       leg("gbm", "CCC", 3, 300.0), leg("gbm", "DDD", 4), leg("gbm", "EEE", 5, 100.0),
       leg("gbm", "LNG", 6, 900.0, side="long")]
new = [leg("gbm", "AAA", 0, 500.0), leg("gbm", "BBB", 1, -10000.0, liq=True),
       leg("nn", "MAG", 2, -10000.0, liq=True), leg("gbm", "CCC", 3, -10000.0, liq=True),
       leg("gbm", "DDD", 4, 250.0), leg("gbm", "EEE", 5, 140.0), leg("nn", "NEW", 7, -10000.0, liq=True),
       leg("gbm", "LNG", 6, 900.0, side="long")]
r = M.split(new, old, FUND)
check("лонги в разбор не входят", r["legs_new"] == 7 and r["legs_old"] == 6)
check("нога без пары посчитана", r["only_new"] == 1 and r["only_old"] == 0)
check("предел на прежде закрытых: две ноги", sorted(x[1] for x in r["cap_was_closed"]) == ["BBB", "CCC"])
check("предел на прежде открытой: одна нога", [x[1] for x in r["cap_was_open"]] == ["MAG"])
check("предел без пары: одна нога", [x[1] for x in r["cap_no_pair"]] == ["NEW"])
check("закрыта сроком теперь: одна нога", [x[1] for x in r["term_now_closed"]] == ["DDD"])
check("смена исхода без предела поймана", [x[1] for x in r["changed_other"]] == ["EEE"])
check("у ликвидации funding внутри: ровно −100 $", all(abs(x[4] + 100.0) < 1e-9 for x in r["cap_was_closed"]))
check("у срочной ноги funding прибавлен", abs(r["term_now_closed"][0][4] - 2.6) < 1e-9)
parts = sum(x[4] - (x[3] or 0.0) for k in ("cap_was_closed", "cap_was_open", "cap_no_pair", "term_now_closed",
                                            "changed_other") for x in r[k])
check("вклады сходятся с разницей сумм", abs(parts - (r["sum_new"] - r["sum_old"])) < 1e-9)
check("Σ архива считает только закрытые", abs(r["sum_old"] - (5.1 - 227.9 + 3.1 + 1.1)) < 1e-9)
same = M.split(old, old, FUND)
check("книга против самой себя: разницы нет",
      not any(same[k] for k in ("cap_was_closed", "cap_was_open", "cap_no_pair", "term_now_closed", "changed_other"))
      and abs(same["sum_new"] - same["sum_old"]) < 1e-9)
bs = M.by_sym(r["cap_was_closed"])
check("по именам: хуже сверху", bs[0][0] == "CCC" and bs[-1][0] == "BBB")

# --- была ли нога с пределом в выборке замера ---
def src_leg(arm, sym, hour, net=10.0, px=1.0, closed=True):
    return {"arm": arm, "sym": sym, "hour": hour, "side": "long", "state": "закрыта" if closed else "открыта",
            "net_bp": net if closed else None, "px_live": px}


def cap_leg(arm, sym, hour, px, liq=True):
    t = leg(arm, sym, 0, -10000.0, liq=liq)
    t.update(hour=hour, entry_px=px)
    return t


nb = [cap_leg("gbm", "QQQ", "h1", 2.0), cap_leg("gbm", "QQQ", "h2", 2.2), cap_leg("nn", "QQQ", "h3", 2.0),
      cap_leg("gbm", "QQQ", "h4", 2.0), cap_leg("gbm", "TTT", "h1", 5.0), cap_leg("gbm", "ZZZ", "h1", 1.0, liq=False)]
sb = [src_leg("gbm", "QQQ", "h1", px=2.0), src_leg("gbm", "QQQ", "h2", px=None), src_leg("nn", "QQQ", "h3", closed=False),
      src_leg("gbm", "TTT", "h1", px=4.0), src_leg("gbm", "ZZZ", "h1"),
      {"arm": "gbm", "sym": "QQQ", "hour": "h4", "side": "short", "state": "закрыта", "net_bp": 1.0, "px_live": 2.0}]
im = M.in_measure(nb, sb)
check("нога без предела в сверку с замером не входит", "ZZZ" not in im)
check("QQQ: четыре ноги с пределом", im["QQQ"][0] == 4)
check("шорт источника парой не считается: ноги в источнике нет", im["QQQ"][1] == 1)
check("незакрытая в источнике названа", im["QQQ"][2] == 1)
check("нога без цены входа названа", im["QQQ"][3] == 1)
check("годная замеру одна", im["QQQ"][4] == 1 and im["QQQ"][5] == 1.0)
check("отношение цен входа считается", im["TTT"][4] == 1 and im["TTT"][5] == 1.25)

# --- наибольший рост за срок ---
nan = float("nan")
cl = [1.0, 1.0, 1.1, nan, 1.2, 1.0, 5.0]
hi = [9.0, 3.0, 1.5, 1.9, 1.3, 1.0, 9.0]
check("в часе входа максимум не судится, только закрытие", abs(M.top_rise(cl, hi, 1, 4, 1.0) - 0.9) < 1e-9)
check("час без закрытия судится максимумом", abs(M.top_rise(cl, hi, 2, 2, 1.0) - 0.9) < 1e-9)
check("срок кончился — дальше не смотрит", abs(M.top_rise(cl, hi, 4, 2, 1.0) - 0.2) < 1e-9)
check("рост считается от цены входа", abs(M.top_rise(cl, hi, 4, 2, 2.0) + 0.4) < 1e-9)
check("пути нет — не измерено, а не ноль", M.top_rise([nan, nan], [nan, nan], 0, 2, 1.0) is None)
check("окно за концом данных обрезается", abs(M.top_rise(cl, hi, 5, 48, 1.0) - 8.0) < 1e-9)

print(f"\nитог: {OK} ok, {FAIL} fail")
sys.exit(1 if FAIL else 0)
