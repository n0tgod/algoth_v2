#!/usr/bin/env python3
"""
Книги часового цикла в приложении (`s8_app.py`, владелец 29.12): `h24` и
`h24r` отдаются ответом формы свода Ladder, а деньги остаются деньгами
кассы — модуль их только перекладывает.

Что проверяется:
  * нога без денег (размер 0) сделкой не считается, и её число названо;
  * итог ячейки равен сумме `pnl` кассы, а на настоящих файлах — итогу
    `book_days` (другая дорога к тем же деньгам);
  * статистика — `book_stats.stats`, тот же код, что у Ladder;
  * «вперёд» — с `since_ts` манифеста, как у суда `h24r_judge`;
  * отметка открытых: сумма равна `unreal_pnl` кассы (`trades.summary`);
  * отметка адресуется ногой (время и рука), а не именем;
  * фокус, хвост и «целиком»; отказ сборки не стирает прошлый ответ;
  * кеш сборщика: без смены файлов книга не пересобирается;
  * ячейки «депозит × формат» (владелец 29.12): каждая — прогон кассы на
    своём капитале, сумма ног каждой руки равна итогу кассы; фиксированный
    билет не растёт от прибыли; мелкий депозит назван — ноги мельче
    минимального ордера площадки;
  * сборка фоном: первый запрос после перезапуска отвечает словами.

Отрицательные контроли — в самом файле: фильтр размера и граница «вперёд»
подменяются, и названная проверка обязана перестать сходиться.

    .venv/bin/python research/b1_book/test_s8_app.py
"""

import calendar
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "s8_loop"))

FAILS = []


def check(name, ok, detail=""):
    print(("ok  " if ok else "FAIL") + " " + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def ts(y, mo, d, h, mi=0):
    return float(calendar.timegm((y, mo, d, h, mi, 0, 0, 0, 0)))


def leg(sym, side, arm, opened, state="закрыта", size=100.0, net_bp=None, pnl=None, **kw):
    """Сделка в том виде, в каком её отдаёт `_book_view` после кассы."""
    t = {"arm": arm, "hour": time.strftime("%Y-%m-%d-%H", time.gmtime(opened)),
         "sym": sym, "side": side, "opened_at": opened, "closes_at": opened + 86400.0,
         "entry_px": 2.0, "px_live": 2.01, "state": state, "size": size,
         "tid": f"{sym}{int(opened)}{arm}", "cum_in": {"mid": 2.01, "b": [[2.0, 5.0]] * 40}}
    if state == "закрыта":
        t.update({"net_bp": net_bp, "pnl": pnl, "fill_in": 2.02, "fill_out": 1.9,
                  "cum_out": {"mid": 1.91, "b": [[1.9, 5.0]] * 40}})
    t.update(kw)
    return t


def book():
    """Книга: закрытые обеих сторон и рук, ноги без денег, без исхода, открытые."""
    d1, d2, d3 = ts(2026, 12, 26, 10), ts(2026, 12, 27, 10), ts(2026, 12, 28, 23)
    return [
        leg("AUSDT", "short", "gbm", d1, size=125.0, net_bp=1000.0, pnl=12.5),
        leg("BUSDT", "short", "nn", d1, size=200.0, net_bp=-500.0, pnl=-10.0),
        leg("CUSDT", "long", "gbm", d2, size=100.0, net_bp=-300.0, pnl=-3.0),
        leg("AUSDT", "short", "nn", d2, size=150.0, net_bp=400.0, pnl=6.0),
        leg("DUSDT", "short", "gbm", d3, size=100.0, net_bp=250.0, pnl=2.5),
        # предел доли имени: размер 0, деньги 0 — не сделка
        leg("AUSDT", "short", "gbm", d2, size=0.0, net_bp=900.0, pnl=0.0, name_capped=True),
        leg("EUSDT", "short", "gbm", d2, state="без исхода", size=80.0),
        leg("EUSDT", "short", "nn", d2, state="без исхода", size=0.0),
        leg("FUSDT", "short", "gbm", d3 + 3600, state="открыта", size=300.0,
            unreal_bp=111.0, unreal_net_bp=100.0, cur_px=1.98),
        # то же имя и тот же час у второй руки — другой размер, та же цена
        leg("FUSDT", "short", "nn", d3 + 3600, state="открыта", size=100.0,
            unreal_bp=111.0, unreal_net_bp=100.0, cur_px=1.98),
        leg("GUSDT", "short", "nn", d3 + 7200, state="открыта", size=200.0,
            unreal_bp=-239.0, unreal_net_bp=-250.0, cur_px=2.05),
        leg("HUSDT", "short", "nn", d3 + 7200, state="открыта", size=0.0,
            unreal_bp=50.0, unreal_net_bp=39.0, name_capped=True),
        leg("IUSDT", "short", "gbm", d1 + 7200, state="ждёт разбора", size=90.0),
        leg("JUSDT", "short", "gbm", d3 + 7200, state="открыта", size=50.0),    # цены нет
    ]


def test_adapter_numbers():
    import s8_app as SA
    import trades as TR
    import book_stats as BS
    tr = book()
    since = ts(2026, 12, 28, 22, 47)
    man = {"horizon_h": 24, "since_ts": since}
    st = SA.state_of("h24r", tr, man, now=ts(2026, 12, 29, 4))
    closed = [t for t in tr if t["state"] == "закрыта" and t["size"] > 0]
    money = round(sum(t["pnl"] for t in closed), 2)
    a = st["all"]
    check("капитал книги — две руки по стартовому счёту кассы",
          st["deposit"] == 2 * TR.START_BALANCE, str(st["deposit"]))
    check("нога без денег сделкой не считается", a["n"] == len(closed) == 5, str(a["n"]))
    check("число ног без денег названо", st["skipped"] == 3, str(st["skipped"]))
    check("итог ячейки равен сумме денег кассы", a["usd"] == money == 8.0, f"{a['usd']} {money}")
    check("доход — итог к капиталу", a["final"] == round(money / st["deposit"], 4), str(a["final"]))
    ref = BS.stats(st["rows"], st["deposit"], ahead_of=lambda r: not r["bt"])
    check("статистика — код Ladder (`book_stats.stats`), а не свой",
          all(a[k] == ref[k] for k in ref), str([k for k in ref if a[k] != ref[k]]))
    check("деньги по сторонам сходятся с итогом",
          round(a["sides"]["short"]["usd"] + a["sides"]["long"]["usd"], 2) == money
          and a["sides"]["long"] == {"n": 1, "usd": -3.0, "win": 0.0}
          and a["sides"]["short"]["n"] == 4 and a["sides"]["short"]["usd"] == 11.0, str(a["sides"]))
    check("день несёт деньги сторон отдельно",
          any(x["long"] == -3.0 and x["short"] == 6.0 for x in a["days_rows"]), str(a["days_rows"]))
    # «вперёд» — только нога, открытая после часа заведения
    f = st["forward"]
    check("вперёд — с `since_ts` манифеста", f["n"] == 1 and f["usd"] == 2.5 and st["n_forward"] == 1
          and st["n_restored"] == 4 and a["n_bt"] == 4 and f["n_bt"] == 0, f"{f['n']} {a['n_bt']}")
    check("в состоянии — счёт всех ног и меры размера",
          st["n_rows"] == 5 and st["cut_n"] == 1 and st["below_min"] == 0
          and st["size_med"] == 125.0 and st["thin"] == 0 and st["errors"] == []
          and st["sizing"] == "compound" and st["cell"] == "h24r:6000", str(st["size_med"]))
    r = st["rows"][0]
    check("строка ноги несёт поля карточки позиции",
          r["sym"] == "AUSDT" and r["lev"] == 1.0 and r["margin"] == 125.0 and r["usd"] == 12.5
          and r["pnl_frac"] == 0.1 and r["exit"] == "срок" and r["entry_px"] == 2.02
          and r["exit_px"] == 1.9 and r["exit_ts"] == r["at"] + 86400.0 and r["bt"] is True
          and r["single"] is True and r["walk"][0]["w"] == 1.0
          and abs(r["walk"][0]["qty"] - 125.0 / 2.02) < 1e-9 and "cum_in" not in r, str(r))
    # нога, закрытая пределом убытка: причина, −100 % своего размера, точка выхода — цена уровня
    lq = SA.closed_row({"sym": "ZUSDT", "side": "short", "arm": "gbm", "opened_at": 1000.0, "closes_at": 8200.0,
                        "exit_ts": 8200.0, "size": 40.0, "net_bp": -10000.0, "px": 2.0, "exit_reason": "ликвидация",
                        "thru_px": 3.9, "state": "закрыта"})
    check("ликвидация в строке ноги: причина словом, убыток ровно маржа, выход по цене уровня",
          lq["exit"] == "ликвидация" and lq["pnl_frac"] == -1.0 and lq["usd"] == -40.0 and lq["exit_px"] == 3.9
          and lq["exit_ts"] == 8200.0, str({k: lq.get(k) for k in ("exit", "pnl_frac", "usd", "exit_px", "exit_ts")}))
    capped = {"sym": "ZUSDT", "side": "short", "state": "открыта", "entry_px": 1.0, "size": 50.0, "cap_up": 0.95}
    SA.TR.mark([capped], {"ZUSDT": 7.5})
    check("открытая нога с пределом в отметке теряет не больше маржи",
          SA.mark_of(capped) == (-1.0, -50.0), str(SA.mark_of(capped)))
    # книга без `since_ts` (h24): пересчёта нет вовсе
    st24 = SA.state_of("h24", tr, {"horizon_h": 24}, now=ts(2026, 12, 29, 4))
    check("книга без границы записи — вся вперёд",
          st24["all"]["n_bt"] == 0 and st24["n_restored"] == 0 and st24["forward"]["n"] == 5,
          str(st24["all"]["n_bt"]))

    # --- открытые и отметка
    now = ts(2026, 12, 29, 4)
    ob = SA.open_block(st, now)
    names = [(p["sym"], p["arm"]) for p in ob["positions"]]
    check("открытые — только ноги с деньгами, ждущая разбора среди них",
          sorted(names) == [("FUSDT", "gbm"), ("FUSDT", "nn"), ("GUSDT", "nn"), ("IUSDT", "gbm"),
                            ("JUSDT", "gbm")], str(names))
    core = sum(TR.summary(tr, arm=arm).get("unreal_pnl") or 0.0 for arm in ("gbm", "nn"))
    check("сумма отметок равна `unreal_pnl` кассы", ob["mark_usd"] == round(core, 2) == -1.0,
          f"{ob['mark_usd']} {core}")
    check("число переоценённых рядом с суммой", ob["priced"] == 3 and len(ob["positions"]) == 5,
          str(ob["priced"]))
    check("худшая открытая названа", ob["worst_sym"] == "GUSDT" and ob["worst_frac"] == -0.025
          and ob["worst_usd"] == -5.0, str(ob))
    wait = [p for p in ob["positions"] if p["sym"] == "IUSDT"][0]
    check("ждущая разбора — без отметки и со словами", wait["mark_usd"] is None and wait.get("wait"),
          str(wait))
    check("без исхода — «оборвана записью» с причиной, только с деньгами",
          [c["sym"] for c in ob["cut"]] == ["EUSDT"] and ob["cut"][0]["cut_why"], str(ob["cut"]))
    check("в кеше открытых нет лесенок стакана",
          all("cum_in" not in t for t in st["open_trades"]), "cum_in")
    mk = SA.marks(st, now)
    f_rows = [x for x in mk["rows"] if x["sym"] == "FUSDT"]
    check("отметка адресуется ногой: одно имя у двух рук — две разные суммы",
          len(f_rows) == 2 and {x["arm"] for x in f_rows} == {"gbm", "nn"}
          and sorted(x["mark_usd"] for x in f_rows) == [1.0, 3.0]
          and all(x["at"] == f_rows[0]["at"] for x in f_rows), str(f_rows))
    check("ответ отметок — формы `/dca_marks`",
          mk["known"] is True and mk["book"] == "h24r:6000" and mk["n"] == 5 and mk["priced"] == 3
          and mk["mark_usd"] == -1.0, str({k: v for k, v in mk.items() if k != "rows"}))
    # деньги ноги — выражение кассы до округления: копейки мелкого депозита не теряются
    tiny = leg("AUSDT", "short", "gbm", ts(2026, 12, 26, 10), size=0.2083, net_bp=137.0, pnl=0.0)
    check("деньги мелкой ноги не округляются в ноль",
          abs(SA.closed_row(tiny)["usd"] - 0.2083 * 137.0 / 1e4) < 1e-6
          and SA.closed_row(tiny)["usd"] != 0.0, str(SA.closed_row(tiny)["usd"]))

    # --- отрицательные контроли: подмена обязана ломать названную проверку
    was = SA.sized
    try:
        SA.sized = lambda t: True
        bad = SA.state_of("h24r", tr, man, now=now)
    finally:
        SA.sized = was
    check("контроль: без фильтра размера ноги без денег становятся сделками",
          bad["all"]["n"] == 6 and bad["skipped"] == 0 and bad["all"]["n"] != a["n"], str(bad["all"]["n"]))
    nob = SA.state_of("h24r", tr, {"horizon_h": 24}, now=now)
    check("контроль: без границы записи пересчёт неотличим от «вперёд»",
          nob["all"]["n_bt"] == 0 and nob["forward"]["n"] == 5 and nob["forward"]["n"] != f["n"],
          str(nob["all"]["n_bt"]))


def test_cell_and_summary_shape():
    import s8_app as SA
    tr = book()
    now = ts(2026, 12, 29, 4)
    one = {"h24": SA.state_of("h24", tr, {"horizon_h": 24}, now=now),
           "h24r": SA.state_of("h24r", tr, {"horizon_h": 24, "since_ts": ts(2026, 12, 28, 22, 47)},
                               now=now)}
    states = {k: {v["cell"]: v} for k, v in one.items()}
    d = SA.summary(states, age_h=0.4, now=now, focus="h24r:6000")
    check("свод той же формы, что у Ladder",
          d["present"] is True and d["deposits"] == [6000.0] and d["sizings"] == ["compound"]
          and [r["key"] for r in d["rulers"]] == ["h24", "h24r"]
          and sorted(d["books"]) == ["h24:6000", "h24r:6000"] and d["stale"] is False, str(list(d)))
    r = {x["key"]: x for x in d["rulers"]}
    check("линейка несёт сторону, имя, слова и оговорку о funding",
          r["h24"]["side"] == "both" and r["h24r"]["side"] == "short" and r["h24r"]["family"] == "s8"
          and r["h24r"]["branch"]["rule"] == "single" and r["h24r"]["branch"]["default"] is True
          and r["h24"]["title_en"] and r["h24"]["plain_en"] and r["h24"]["arms"] == 2
          and any("Funding is NOT charged" in n for n in r["h24r"]["notes_en"]), str(r["h24r"]))
    check("начало истории и начало пересчёта названы днём первого входа",
          d["rules"]["BACKTEST_SINCE"] == {"h24r": "2026-12-26"}
          and d["rules"]["HISTORY_SINCE"] == {"h24": "2026-12-26", "h24r": "2026-12-26"}
          and d["books"]["h24r:6000"]["backtest_since"] == "2026-12-26"
          and d["books"]["h24:6000"]["backtest_since"] is None
          and d["books"]["h24:6000"]["history_since"] == "2026-12-26", str(d["rules"]))
    check("день начала записи вперёд — в правилах свода",
          d["rules"]["RULER_SINCE"] == {"h24r": "2026-12-28"} and d["rules"]["HOLD_H"] == 24,
          str(d["rules"]))
    check("срок у книг один — он общий и стоит у каждой книги",
          d["rules"]["RULER_HOLD_H"] == {"h24": 24, "h24r": 24}, str(d["rules"].get("RULER_HOLD_H")))
    two = dict(states)
    st48 = SA.state_of("h48b", tr, {"horizon_h": 48, "since_ts": ts(2026, 12, 29, 21)}, now=now)
    two["h48b"] = {st48["cell"]: st48}
    d48 = SA.summary(two, age_h=0.4, now=now, focus="h48b:6000")
    check("сроки разные — общего числа нет, срок едет по книгам: одно число на всех врало бы",
          d48["rules"]["HOLD_H"] is None
          and d48["rules"]["RULER_HOLD_H"] == {"h24": 24, "h24r": 24, "h48b": 48}
          and [x["key"] for x in d48["rulers"]] == ["h24", "h24r", "h48b"], str(d48["rules"]))
    r48 = {x["key"]: x for x in d48["rulers"]}["h48b"]
    check("книга по повтору покупки названа шортом на 48 ч со своей оговоркой о funding и пределе убытка",
          r48["side"] == "short" and "48" in r48["title_en"] and "48-hour" in r48["plain_en"]
          and any("Funding is NOT charged" in n for n in r48["notes_en"])
          and any("entry × 1.95" in n and "exactly its margin" in n for n in r48["notes_en"])
          and "cannot lose more than its own margin" in r48["plain_en"]
          and not any("no stop" in n for n in r48["notes_en"]), str(r48["notes_en"]))
    foc, oth = d["books"]["h24r:6000"], d["books"]["h24:6000"]
    check("сделки — только у ячейки в фокусе",
          len(foc["trades"]) == 5 and foc["trades_total"] == 5 and "trades" not in oth
          and oth["trades_omitted"] is True and oth["all"]["n"] == 5
          and oth["open"]["positions"] == [] and oth["open"]["n"] == 5
          and oth["open"]["mark_usd"] == foc["open"]["mark_usd"] and oth["open"]["cut"] == []
          and oth["open"]["cut_n"] == 1 and len(foc["open"]["positions"]) == 5
          and foc["open"]["n"] == 5, str({k: type(v).__name__ for k, v in oth.items()}))
    check("ячейка несёт капитал руки и меры размера ноги",
          foc["arms"] == 2 and foc["arm_start"] == 3000.0 and foc["sizing"] == "compound"
          and foc["legs"] == {"size_med": 125.0, "below_min": 0, "min_notional": 5.0,
                              "thin_book": 0, "n": 5, "bumped": 0, "unplaced": None,
                              "picks": foc["skipped"]["legs"]}
          and foc["warn_en"] is None and foc["warn_short_en"] is None
          and foc["note_en"] is None and foc["note_short_en"] is None
          and "raised to $5" in foc["min_rule_en"]
          and d["rules"]["MIN_RULE_EN"] == foc["min_rule_en"], str(foc["legs"]))
    check("издержки названы применёнными, funding — словом, не нулём",
          foc["costs"]["applied"] == 5 and foc["costs"]["funding"] == "not charged"
          and foc["live_known"] is True and foc["single"] is True
          and foc["skipped"] == {"no_size": 3, "unpriced": 0, "no_outcome": 1, "legs": len(tr)},
          str(foc["skipped"]))
    wasc = SA.CUT_TAIL
    try:
        SA.CUT_TAIL = 1
        cutty = book() + [leg("EUSDT", "short", "gbm", ts(2026, 12, 27, 10) + 3600 * i,
                              state="без исхода", size=80.0) for i in (1, 2)]
        cc = SA.cell(SA.state_of("h24r", cutty, {"horizon_h": 24}, now=now), now)
    finally:
        SA.CUT_TAIL = wasc
    check("ноги без исхода: строками хвост, числом все",
          len(cc["open"]["cut"]) == 1 and cc["open"]["cut_n"] == 3
          and cc["skipped"]["no_outcome"] == 3, str(cc["open"]["cut_n"]))
    # хвост и «целиком»
    was = SA.TAIL
    try:
        SA.TAIL = 2
        tail = SA.summary(states, now=now, focus="h24r:6000")["books"]["h24r:6000"]
        full = SA.summary(states, now=now, focus="h24r:6000", full="h24r:6000")["books"]["h24r:6000"]
        wasm = SA.FULL_MAX
        try:
            SA.FULL_MAX = 3
            # предел действует при СБОРКЕ состояния: держать все ноги незачем
            st3 = SA.state_of("h24r", tr, {"horizon_h": 24, "since_ts": ts(2026, 12, 28, 22, 47)},
                              now=now)
            capd = SA.summary({"h24r": {st3["cell"]: st3}}, now=now, focus="h24r:6000",
                              full="h24r:6000")["books"]["h24r:6000"]
        finally:
            SA.FULL_MAX = wasm
    finally:
        SA.TAIL = was
    check("предел «целиком» назван полем и статистику не трогает",
          capd["trades_shown"] == 3 and capd["trades_cap"] == 3 and capd["trades_total"] == 5
          and capd["all"]["n"] == 5 and capd["n_journal"] == 5
          and capd["trades"][-1]["sym"] == "DUSDT" and full["trades_cap"] == SA.FULL_MAX,
          str(capd["trades_shown"]))
    check("хвост — последние по времени закрытия, «целиком» — все",
          tail["trades_shown"] == 2 and tail["trades_total"] == 5 and full["trades_shown"] == 5
          and tail["trades"][-1]["sym"] == "DUSDT", f"{tail['trades_shown']} {full['trades_shown']}")
    check("тишина цикла дольше порога — тревога, неизвестный возраст — не «свежо» молча",
          SA.summary(states, age_h=3.5, now=now)["stale"] is True
          and SA.summary(states, age_h=None, now=now)["age_h"] is None, "stale")
    none = SA.summary({}, errors=["h24: манифест не читается"], now=now)
    check("книг нет — отказ словами, а не пустой свод",
          none["present"] is False and "манифест" in none["why"] and none["books"] == {}, str(none))
    wait = SA.summary({}, now=now, building=["h24", "h24r"])
    check("книги строятся — сказано словами, а не «книг нет»",
          wait["present"] is False and wait["why"] == SA.BUILDING_EN
          and wait["building"] == ["h24", "h24r"], str(wait.get("why")))
    check("ответ сериализуется", bool(json.dumps(d, ensure_ascii=False)), "json")


class B:
    def __init__(self, px):
        self.px = px

    def best(self):
        return self.px * 0.9999, self.px * 1.0001


def test_collector_on_real_files():
    """Настоящая касса на файлах книги: итог ячейки обязан совпасть с `book_days`."""
    import collect as C
    import s8_app as SA
    import trades as TR
    dtmp = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(dtmp, "b1_book")
        s8 = os.path.join(dtmp, "s8_loop", "out")
        now = time.time()

        def hour(back_h):
            return time.strftime("%Y-%m-%d-%H", time.gmtime(now - 3600.0 * back_h))

        def put(name, man, picks, revs):
            mdir = os.path.join(s8, name)
            os.makedirs(mdir, exist_ok=True)
            with open(os.path.join(mdir, "manifest.json"), "w", encoding="utf-8") as f:
                json.dump(man, f)
            for fn, rows in (("picks.jsonl", picks), ("review.jsonl", revs)):
                with open(os.path.join(mdir, fn), "w", encoding="utf-8") as f:
                    for x in rows:
                        f.write(json.dumps(x) + "\n")
            return mdir

        h_old, h_mid, h_new = hour(80), hour(50), hour(3)
        picks = [{"arm": "gbm", "hour": h_old,
                  "long": [{"sym": "AUSDT", "px": 100.0, "fwd": 20.0, "mae": -30.0}],
                  "short": [{"sym": "BUSDT", "px": 50.0, "fwd": -20.0, "mae": 30.0}]},
                 {"arm": "nn", "hour": h_mid, "long": [],
                  "short": [{"sym": "BUSDT", "px": 50.0, "fwd": -20.0, "mae": 30.0},
                            {"sym": "CUSDT", "px": 10.0, "fwd": -25.0, "mae": 30.0}]},
                 {"arm": "gbm", "hour": h_new, "long": [],
                  "short": [{"sym": "DUSDT", "px": 20.0, "fwd": -20.0, "mae": 30.0}]}]
        revs = [{"arm": "gbm", "hour": h_old, "cost_bp": 11.0,
                 "rows": [{"sym": "AUSDT", "side": "long", "got": -40.0, "net": -51.0},
                          {"sym": "BUSDT", "side": "short", "got": -211.0, "net": 200.0}]},
                {"arm": "nn", "hour": h_mid, "cost_bp": 11.0,
                 "rows": [{"sym": "BUSDT", "side": "short", "got": 89.0, "net": -100.0},
                          {"sym": "CUSDT", "side": "short", "got": -311.0, "net": 300.0}]}]
        mdir = put("model_h24", {"horizon_h": 24}, picks, revs)
        # `h24r`: одна нога, запись вперёд начата ПОСЛЕ её часа — она пересчёт
        put("model_h24r", {"horizon_h": 24, "since_ts": now - 3600.0 * 10},
            picks[1:2], revs[1:2])
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col._px_cache = {}
        col._jsonl_cache = {}
        col.books = {"DUSDT": B(19.0)}
        col.S8APP_SYNC = True                 # сборка в потоке запроса: тест читает итог сразу
        calls = []
        real = col._book_view

        def counted(mdir_, mman, **kw):
            calls.append(os.path.basename(mdir_))
            return real(mdir_, mman, **kw)
        col._book_view = counted

        K = "h24:10000"
        d = col.s8_app(focus=K)
        cellv = d["books"][K]
        days = col.book_days("h24")
        check("книга собралась настоящей кассой", d["present"] is True and d["errors"] == []
              and cellv["all"] is not None and d["building"] == [], str(d.get("errors")))
        check("ячейки — депозиты и форматы Ladder, у обеих книг",
              d["deposits"] == [100.0, 1000.0, 10000.0, 100000.0]
              and d["sizings"] == ["compound", "fixed"] and len(d["books"]) == 16
              and all(f"{b}:{n}{z}" in d["books"] for b in ("h24", "h24r")
                      for n in (100, 1000, 10000, 100000) for z in ("", ":fixed")),
              str(sorted(d["books"])))
        # `h24rt` есть в реестре, а каталога нет: цикл её ещё не писал
        check("книга из реестра, которую цикл ещё не писал, — ожидание, а не ошибка",
              d["not_started"] == ["h24rt", "h48b"] and [r["key"] for r in d["rulers"]] == ["h24", "h24r"],
              str(d.get("not_started")))
        wm0 = col.s8_marks("h24rt", dep="10000", sizing="compound")
        check("отметки незаведённой книги — «не известно» и словами почему",
              wm0["known"] is False and wm0["error"] == SA.NOT_STARTED_EN and wm0["building"] is False,
              str(wm0))
        col.started = time.time() - 2 * 3600.0
        try:
            late = col.s8_app(focus=K)
        finally:
            del col.started
        check("ожидание не бессрочно: сборщик два часа как поднят — отказ словами",
              late["not_started"] == [] and any("h24rt" in e and "не завёл" in e for e in late["errors"])
              and late["books"][K]["all"] == cellv["all"], str(late.get("errors")))
        check("записанная книга (капитал манифеста) равна `book_days` — другая дорога к тем же деньгам",
              d["canon"]["h24"]["usd"] == days["totals"]["all"]["pnl"]
              and d["canon"]["h24"]["n"] == days["totals"]["all"]["trades"] == 4
              and d["canon"]["h24"]["deposit"] == 2 * TR.START_BALANCE
              # баланс копит неокруглённые деньги, `usd` — сумма центовых копий
              and abs(d["canon"]["h24"]["balance"] - 6000.0 - d["canon"]["h24"]["usd"]) < 0.021,
              f"{d['canon']} {days['totals']['all']}")
        # Фикстура без лесенок стакана: издержки плоские, и касса сложного
        # процента обязана быть ПРОПОРЦИОНАЛЬНА депозиту — так ячейка
        # привязана к записанной книге числом (6000 → 10 000 есть ×5/3).
        want = d["canon"]["h24"]["usd"] * 10000.0 / 6000.0
        check("ячейка 10 000 $ — та же касса на другом капитале",
              abs(cellv["all"]["usd"] - want) < 0.02 and cellv["all"]["n"] == 4
              and cellv["deposit"] == 10000.0 and cellv["arm_start"] == 5000.0
              and cellv["all"]["final"] == round(cellv["all"]["usd"] / 10000.0, 4),
              f"{cellv['all']['usd']} {want}")
        small, mid, big = d["books"]["h24:100"], d["books"]["h24:1000"], d["books"]["h24:100000"]
        check("доход в долях одинаков на депозитах, где пол площадки не вмешался",
              mid["all"]["final"] == cellv["all"]["final"] == big["all"]["final"]
              and abs(big["all"]["usd"] - 10 * cellv["all"]["usd"]) < 0.06
              and mid["legs"]["bumped"] == 0 == cellv["legs"]["bumped"],
              f"{mid['all']['final']} {cellv['all']['final']} {big['all']['final']}")
        # Правило владельца 29.12: нога мельче 5 $ поднимается до 5 $. На 100 $
        # рука 50 $, 48 слотов — касса отводит 1.04 $; все четыре ноги подняты.
        # Деньги: 5 $ × (−51 + 200 − 100 + 300) б.п. = 0.1745 $.
        check("на мелком депозите нога поднята до минимального ордера, а не мельче него",
              # поднятых пять: четыре закрытые и открытая нога gbm
              small["legs"]["bumped"] == 5 and small["legs"]["below_min"] == 0
              and small["legs"]["size_med"] == 5.0 and small["skipped"]["no_size"] == 0
              and small["legs"]["n"] == 4 and abs(small["all"]["usd"] - 0.17) < 0.006
              and small["all"]["final"] > cellv["all"]["final"]
              # все ноги подняты: оговорка горит и называет обе доли
              and "100 % of legs raised to $5 minimum · 0 % of picks not funded" == small["note_short_en"]
              and "5 of 5 legs" in small["note_en"] and cellv["note_en"] is None
              and small["warn_en"] is None
              and d["rules"]["MIN_NOTIONAL"] == 5.0, f"{small['legs']} {small['all']['usd']}")
        check("деньги мелкого депозита не округлены в ноль",
              [round(r["usd"], 4) for r in col.s8_app(focus="h24:100")["books"]["h24:100"]["trades"]]
              == [-0.0255, 0.1, -0.05, 0.15], str(small["all"]["usd"]))
        sd = cellv["all"]["sides"]
        check("стороны книги разнесены", sd["long"]["n"] == 1 and sd["long"]["usd"] < 0
              and sd["short"]["n"] == 3, str(sd))
        op = cellv["open"]
        check("открытая нога переоценена живой ценой сборщика",
              len(op["positions"]) == 1 and op["positions"][0]["sym"] == "DUSDT"
              and op["priced"] == 1 and op["mark_usd"] is not None and op["mark_usd"] > 0,
              str(op))
        r24 = d["books"]["h24r:10000"]
        check("у `h24r` нога до часа заведения — пересчёт, вперёд пусто",
              r24["all"]["n"] == 2 and r24["all"]["n_bt"] == 2 and r24["forward"] is None
              and r24["n_forward"] == 0 and d["rules"]["RULER_SINCE"].get("h24r"), str(r24["all"]["n_bt"]))
        check("возраст записи цикла измерен", d["age_h"] is not None and d["age_h"] < 0.1
              and d["stale"] is False, str(d["age_h"]))

        # Фиксированный билет: размер и потолок — от СТАРТОВОГО капитала.
        # Открытая нога gbm вошла ПОСЛЕ прибыли руки: у сложного процента
        # она крупнее ровно на заработанное, у фиксированного — билет.
        fx = col.s8_app(focus=K + ":fixed")["books"][K + ":fixed"]
        gain = sum(r["usd"] for r in cellv["trades"] if r["arm"] == "gbm")
        mc, mf = op["positions"][0]["margin"], fx["open"]["positions"][0]["margin"]
        check("фиксированный билет не растёт от прибыли, сложный процент растёт",
              gain > 0 and abs(mf - 5000.0 / 24) < 1e-3 and abs(mc - (5000.0 + gain) / 24) < 1e-3
              and fx["sizing"] == "fixed" and fx["open"]["sizing"] == "fixed",
              f"{mf} {mc} {gain}")
        check("первые ноги руки у форматов равны — различие только после результата",
              [r["margin"] for r in fx["trades"] if r["arm"] == "gbm"]
              == [r["margin"] for r in cellv["trades"] if r["arm"] == "gbm"], "margins")
        # прогон кассы на капитале манифеста воспроизводит записанную книгу
        v6 = real(mdir, {"horizon_h": 24}, lite=True)
        bal6 = SA.recash(v6["trades"], {"horizon_h": 24}, 6000.0, "compound", v6.get("hold"))
        check("прогон кассы на 6000 $ даёт итог записанной книги",
              round(sum(bal6.values()), 2) == d["canon"]["h24"]["balance"] == round(sum(v6["cap"].values()), 2),
              f"{bal6} {d['canon']['h24']}")
        # Потолок имени ниже пола (рука 30 $ — 10 % это 3 $): один минимальный
        # ордер на имя разрешён всё равно (владелец 29.12, после замера).
        v60 = real(mdir, {"horizon_h": 24}, lite=True)
        b60 = SA.recash(v60["trades"], {"horizon_h": 24}, 60.0, "compound", v60.get("hold"))
        s60 = SA.state_of("h24", v60["trades"], {"horizon_h": 24}, deposit=60.0, balances=b60)
        c60 = SA.cell(s60)
        check("потолок имени ниже пола — один минимальный ордер на имя открыт",
              s60["n_rows"] == 4 and s60["unplaced"] == 0 and s60["bumped"] == 5
              and s60["errors"] == [] and c60["skipped"]["no_size"] == 0
              and c60["legs"]["size_med"] == 5.0
              and "100 % of legs raised to $5 minimum" in c60["note_short_en"]
              and "always allowed" in c60["min_rule_en"], f"{s60['n_rows']} {s60['unplaced']} {b60}")
        # прежнее правило (ручка замера) на том же депозите не открывает ничего
        b60o = SA.recash(v60["trades"], {"horizon_h": 24}, 60.0, "compound", v60.get("hold"),
                         min_over_cap=False)
        check("без «ордера сверх потолка» тот же депозит не открывает ничего",
              b60o == {"gbm": 30.0, "nn": 30.0}
              and all(not SA.sized(t) for t in v60["trades"]), str(b60o))
        # Пол не помещается в свободные деньги (рука 4 $): выборы не открыты
        # вовсе, и это сказано числом и словами, а не крошками.
        b8 = SA.recash(v60["trades"], {"horizon_h": 24}, 8.0, "compound", v60.get("hold"))
        s8_ = SA.state_of("h24", v60["trades"], {"horizon_h": 24}, deposit=8.0, balances=b8)
        c8 = SA.cell(s8_)
        check("пол не помещается в свободные деньги — выбор не открыт, и это названо",
              s8_["n_rows"] == 0 and s8_["unplaced"] == s8_["legs"] == 5 and b8 == {"gbm": 4.0, "nn": 4.0}
              and s8_["errors"] == [] and "no pick could be opened" in c8["note_short_en"]
              and "none of the 5 picks" in c8["note_en"] and "name cap" not in c8["note_en"]
              and c8["skipped"]["no_size"] == 5 and c8["skipped"]["legs"] == 5
              and c8["all"] is None, f"{s8_['unplaced']} {s8_['legs']} {b8}")
        # сверка «сумма ног = итог кассы» обязана уметь краснеть
        st_bad = SA.state_of("h24", v6["trades"], {"horizon_h": 24}, deposit=6000.0,
                             balances={"gbm": bal6["gbm"] + 1.0, "nn": bal6["nn"]})
        st_ok = SA.state_of("h24", v6["trades"], {"horizon_h": 24}, deposit=6000.0, balances=bal6)
        check("расхождение суммы ног с итогом кассы названо ошибкой, совпадение — нет",
              st_ok["errors"] == [] and len(st_bad["errors"]) == 1 and "gbm" in st_bad["errors"][0],
              str(st_bad["errors"]))

        n0 = len(calls)
        d2 = col.s8_app(focus=K)
        mk = col.s8_marks("h24", dep="10000", sizing="compound")
        check("без смены файлов книга не пересобирается", len(calls) == n0 and n0 == 2,
              f"{n0} {len(calls)}")
        check("ответ из кеша тот же", d2["books"][K]["all"] == cellv["all"], "all")
        check("отметки — той же ячейки и той же суммы",
              mk["known"] is True and mk["book"] == K and mk["n"] == 1
              and mk["mark_usd"] == d2["books"][K]["open"]["mark_usd"], str(mk))
        mkf = col.s8_marks("h24", dep="100", sizing="fixed")
        check("отметки другой ячейки — своего размера (нога поднята до 5 $)",
              mkf["book"] == "h24:100:fixed" and mkf["n"] == 1
              and abs(mkf["mark_usd"] - mk["mark_usd"] * 5.0 / mc) < 0.006
              and 0 < mkf["mark_usd"] < mk["mark_usd"], f"{mkf} {mk['mark_usd']} {mc}")
        col.books["DUSDT"] = B(21.0)
        mk2 = col.s8_marks("h24", dep="10000", sizing="compound")
        check("отметка живая: цена ушла против шорта — знак сменился",
              mk2["mark_usd"] < 0 < mk["mark_usd"] and len(calls) == n0, f"{mk['mark_usd']} {mk2['mark_usd']}")
        check("чужая книга отметок не получает", col.s8_marks("h4").get("known") is False
              and "error" in col.s8_marks("h4"), str(col.s8_marks("h4")))
        bad = col.s8_marks("h24", dep="6000", sizing="compound")
        none = col.s8_marks("h24")
        check("ячейки, которой нет, отметки не получают — словами, не чужой ячейкой",
              bad.get("known") is False and "6000" in bad["error"]
              and none.get("known") is False, f"{bad} {none}")

        # новый разбор — файл сменился, книга пересобрана, нога закрылась
        time.sleep(0.01)
        with open(os.path.join(mdir, "review.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"arm": "gbm", "hour": h_new, "cost_bp": 11.0,
                                "rows": [{"sym": "DUSDT", "side": "short", "got": -61.0,
                                          "net": 50.0}]}) + "\n")
        d3 = col.s8_app(focus=K)
        c3 = d3["books"][K]
        check("смена файла книги — пересборка", len(calls) == n0 + 1 and c3["all"]["n"] == 5
              and c3["open"]["positions"] == [], f"{len(calls)} {c3['all']['n']}")
        f3 = d3["books"][K + ":fixed"]
        uc = next(r["usd"] for r in c3["trades"] if r["sym"] == "DUSDT")
        f3t = col.s8_app(focus=K + ":fixed")["books"][K + ":fixed"]["trades"]
        uf = next(r["usd"] for r in f3t if r["sym"] == "DUSDT")
        check("после закрытой ноги форматы расходятся деньгами, и в нужную сторону",
              d3["errors"] == [] and f3["all"]["n"] == 5
              and abs(uf - 5000.0 / 24 * 0.005) < 1e-5 and 0 < uc - uf < 0.01
              and abs(uc - (5000.0 + gain) / 24 * 0.005) < 1e-5, f"{uc} {uf}")

        # отказ сборки: прошлые числа остаются, причина названа
        with open(os.path.join(mdir, "manifest.json"), "w", encoding="utf-8") as f:
            f.write("{не json")
        d4 = col.s8_app(focus=K)
        check("отказ сборки не стирает прошлый ответ и назван словами",
              d4["books"][K]["all"] == c3["all"]
              and any("манифест" in e for e in d4["errors"]), str(d4["errors"]))
        n4 = len(calls)
        col.s8_app(focus=K)
        check("та же сломанная подпись не пересобирается на каждом запросе", len(calls) == n4,
              f"{n4} {len(calls)}")

        # Сборка ФОНОМ (боевой режим): первый запрос после перезапуска не
        # ждёт — отвечает словами, что книги строятся; после сборки — числа.
        import threading
        with open(os.path.join(mdir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump({"horizon_h": 24}, f)
        col2 = C.Collector.__new__(C.Collector)
        col2.log = lambda m: None
        col2._px_cache = {}
        col2._jsonl_cache = {}
        col2.books = {}
        gate = threading.Event()
        real2 = col2._book_view

        def slow(mdir_, mman, **kw):
            gate.wait(20.0)
            return real2(mdir_, mman, **kw)
        col2._book_view = slow
        t0 = time.time()
        w = col2.s8_app()
        check("первый запрос не ждёт сборку и говорит словами, что книги строятся",
              time.time() - t0 < 2.0 and w["present"] is False and w["why"] == SA.BUILDING_EN
              and w["building"] == ["h24", "h24r"] and w["books"] == {}, str(w.get("why")))
        wm = col2.s8_marks("h24", dep="10000", sizing="compound")
        check("отметки во время сборки — «не известно», не ноль",
              wm.get("known") is False and wm.get("building") is True and wm["rows"] == [], str(wm))
        gate.set()
        for th in list(threading.enumerate()):
            if th.name.startswith("s8app-"):
                th.join(30.0)
        w2 = col2.s8_app(focus=K)
        check("после фоновой сборки — те же числа, что у сборки в запросе",
              w2["present"] is True and w2["building"] == [] and w2["errors"] == []
              and w2["books"][K]["all"] == c3["all"], str(w2.get("errors")))
        check("список книг приложения — решения владельца 29.12: четыре",
              SA.BOOKS == ("h24", "h24r", "h24rt", "h48b"), str(SA.BOOKS))
    finally:
        C.HERE = was
        shutil.rmtree(dtmp, ignore_errors=True)


def test_fixed_ticket_in_cash_core():
    """`compound=False` в ядре кассы: размер и потолок — от стартового капитала."""
    import copy
    import trades as TR

    def t(sym, opened, closed, net_bp, hour):
        return {"arm": "gbm", "sym": sym, "side": "long", "hour": hour, "state": "закрыта",
                "opened_at": float(opened), "closes_at": float(closed),
                "review_at": float(closed), "net_bp": float(net_bp)}

    def run(rows, **kw):
        rows = copy.deepcopy(rows)
        _h, bal = TR.account(rows, "gbm", start=1000.0, slots=2, **kw)
        return [r["size"] for r in rows], bal

    win = [t("A", 0, 100, 1000.0, "h0"), t("B", 200, 300, 1000.0, "h1")]
    sc, bc = run(win, name_cap=1.0)
    sf, bf = run(win, name_cap=1.0, compound=False)
    check("после прибыли: сложный процент растит размер, билет стоит на месте",
          sc == [500.0, 525.0] and bc == 1102.5 and sf == [500.0, 500.0] and bf == 1100.0,
          f"{sc} {bc} {sf} {bf}")
    lose = [t("A", 0, 100, -5000.0, "h0"), t("B", 200, 300, 0.0, "h1"), t("C", 210, 300, 0.0, "h1")]
    sc, bc = run(lose, name_cap=1.0)
    sf, bf = run(lose, name_cap=1.0, compound=False)
    check("после убытка: билет не сжимается, но больше свободных денег не кладёт",
          sc == [500.0, 375.0, 375.0] and sf == [500.0, 500.0, 250.0] and bc == bf == 750.0,
          f"{sc} {sf} {bc} {bf}")
    sc, _ = run(win)
    sf, _ = run(win, compound=False)
    check("потолок на имя у билета — от стартового капитала",
          sc == [100.0, 0.1 * 1010.0] and sf == [100.0, 100.0], f"{sc} {sf}")
    # Минимальный ордер (владелец 29.12): мельче пола — поднять до пола;
    # не помещается в свободные деньги или потолок имени — не открывать.
    def run3(rows, **kw):
        rows = copy.deepcopy(rows)
        _h, bal = TR.account(rows, "gbm", start=1000.0, slots=400, **kw)
        return ([r["size"] for r in rows], [bool(r.get("min_bumped")) for r in rows],
                [bool(r.get("below_min")) for r in rows], bal)
    sz, bm, lo, bal = run3(win, min_size=5.0)
    check("нога мельче пола поднята ровно до пола, деньги — от поднятого размера",
          sz == [5.0, 5.0] and bm == [True, True] and lo == [False, False] and bal == 1001.0,
          f"{sz} {bm} {bal}")
    sz0, bm0, lo0, _ = run3(win)
    check("без аргумента правила пола нет — размер прежний",
          sz0 == [2.5, 1000.25 / 400] and not any(bm0) and not any(lo0), str(sz0))
    two = [t("A", 0, 100, 0.0, "h0"), t("A", 10, 100, 0.0, "h1"), t("B", 20, 100, 0.0, "h2")]
    sz, bm, lo, _ = run3(two, min_size=5.0, name_cap=0.008)        # потолок имени 8 $
    check("пол не помещается в остаток потолка имени — нога не открыта, забор цел",
          sz == [5.0, 0.0, 5.0] and lo == [False, True, False], f"{sz} {lo}")

    def run4(rows, **kw):
        rows = copy.deepcopy(rows)
        TR.account(rows, "gbm", start=12.0, slots=400, name_cap=1.0, **kw)
        return [r["size"] for r in rows], [bool(r.get("below_min")) for r in rows]
    sz, lo = run4(two, min_size=5.0)
    check("пол не помещается в свободные деньги — нога не открыта, плеча нет",
          sz == [5.0, 5.0, 0.0] and lo == [False, False, True], f"{sz} {lo}")
    big_ = [t("A", 0, 100, 0.0, "h0")]
    rows = copy.deepcopy(big_)
    TR.account(rows, "gbm", start=1000.0, slots=2, name_cap=1.0, min_size=5.0)
    check("нога крупнее пола правилом не тронута", rows[0]["size"] == 500.0
          and not rows[0].get("min_bumped"), str(rows[0]["size"]))
    # Две ручки замера (владелец 29.12: «затестим, что лучше»).
    sz, bm, lo, _ = run3(two, min_size=5.0, name_cap=0.004)        # потолок имени 4 $ < пола
    check("потолок имени ниже пола: действующим правилом не открыто ничего",
          sz == [0.0, 0.0, 0.0] and lo == [True, True, True], f"{sz} {lo}")
    sz, bm, lo, _ = run3(two, min_size=5.0, name_cap=0.004, min_over_cap=True)
    check("«ордер сверх потолка»: ровно один минимальный ордер на имя, второй отказан",
          sz == [5.0, 0.0, 5.0] and bm == [True, False, True] and lo == [False, True, False],
          f"{sz} {bm} {lo}")
    sz, bm, lo, _ = run3(two, min_size=5.0, name_cap=0.008, min_over_cap=True)
    check("«ордер сверх потолка» не трогает потолок, который выше пола",
          sz == [5.0, 0.0, 5.0] and lo == [False, True, False], f"{sz} {lo}")
    sz, bm, lo, bal = run3(win, min_size=5.0, min_bump=False)
    check("«пропуск»: нога мельче пола не поднята и не открыта, денег нет",
          sz == [0.0, 0.0] and not any(bm) and lo == [True, True] and bal == 1000.0,
          f"{sz} {bm} {lo} {bal}")
    rows = copy.deepcopy(big_)
    TR.account(rows, "gbm", start=1000.0, slots=2, name_cap=1.0, min_size=5.0, min_bump=False)
    check("«пропуск» ногу крупнее пола не трогает", rows[0]["size"] == 500.0, str(rows[0]["size"]))
    same = run(win, name_cap=1.0, compound=True)
    check("умолчание — сложный процент, числа прежние", run(win, name_cap=1.0) == same
          and TR.account.__defaults__[-4:] == (True, None, False, True), str(same))


def test_routes_are_public_and_narrow():
    """Публичный адрес принимает только свои параметры (`tools/app_api`)."""
    sys.path.insert(0, os.path.join(ROOT, "tools", "app_api"))
    try:
        import server as S
    except Exception as e:                                # noqa: BLE001
        check("сервер API импортируется", False, f"{type(e).__name__}: {e}")
        return
    ok, why = S.pub_query("s8", {"focus": ["h24r:6000"], "full": ["h24r:6000"]})
    check("свод: фокус и «целиком» приняты", why is None and ok == {"focus": "h24r:6000",
                                                                  "full": "h24r:6000"}, str(why))
    ok, why = S.pub_query("s8_marks", {"ruler": ["h24r"], "dep": ["10000"], "sizing": ["fixed"]})
    check("отметки: линейка, депозит и формат приняты", why is None, str(why))
    ok, why = S.pub_query("s8", {"k": ["x"]})
    check("чужой параметр отклонён словами", ok is None and "not accepted" in (why or ""), str(why))
    with open(os.path.join(HERE, "web.py"), encoding="utf-8") as f:
        web = f.read()
    check("страница сборщика знает оба адреса и передаёт ячейку отметкам",
          'u.path == "/s8"' in web and 'u.path == "/s8_marks"' in web
          and 'dep=q.get("dep"' in web and 'sizing=q.get("sizing"' in web, "web.py")


if __name__ == "__main__":
    test_adapter_numbers()
    test_cell_and_summary_shape()
    test_collector_on_real_files()
    test_fixed_ticket_in_cash_core()
    test_routes_are_public_and_narrow()
    print()
    if FAILS:
        print(f"ПРОВАЛЕНО: {len(FAILS)}")
        for n in FAILS:
            print("  -", n)
        sys.exit(1)
    print("все проверки пройдены")
