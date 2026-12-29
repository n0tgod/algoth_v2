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
  * кеш сборщика: без смены файлов книга не пересобирается.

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
    r = st["rows"][0]
    check("строка ноги несёт поля карточки позиции",
          r["sym"] == "AUSDT" and r["lev"] == 1.0 and r["margin"] == 125.0 and r["usd"] == 12.5
          and r["pnl_frac"] == 0.1 and r["exit"] == "срок" and r["entry_px"] == 2.02
          and r["exit_px"] == 1.9 and r["exit_ts"] == r["at"] + 86400.0 and r["bt"] is True
          and r["single"] is True and r["walk"][0]["w"] == 1.0
          and abs(r["walk"][0]["qty"] - 125.0 / 2.02) < 1e-9 and "cum_in" not in r, str(r))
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
    states = {"h24": SA.state_of("h24", tr, {"horizon_h": 24}, now=now),
              "h24r": SA.state_of("h24r", tr, {"horizon_h": 24, "since_ts": ts(2026, 12, 28, 22, 47)},
                                  now=now)}
    d = SA.summary(states, age_h=0.4, now=now, focus="h24r:6000")
    check("свод той же формы, что у Ladder",
          d["present"] is True and d["deposits"] == [6000.0] and d["sizings"] == ["compound"]
          and [r["key"] for r in d["rulers"]] == ["h24", "h24r"]
          and sorted(d["books"]) == ["h24:6000", "h24r:6000"] and d["stale"] is False, str(list(d)))
    r = {x["key"]: x for x in d["rulers"]}
    check("линейка несёт сторону, имя, слова и оговорку о funding",
          r["h24"]["side"] == "both" and r["h24r"]["side"] == "short" and r["h24r"]["family"] == "s8"
          and r["h24r"]["branch"]["rule"] == "single" and r["h24r"]["branch"]["default"] is True
          and r["h24"]["title_en"] and r["h24"]["plain_en"]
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
    foc, oth = d["books"]["h24r:6000"], d["books"]["h24:6000"]
    check("сделки — только у ячейки в фокусе",
          len(foc["trades"]) == 5 and foc["trades_total"] == 5 and "trades" not in oth
          and oth["trades_omitted"] is True and oth["all"]["n"] == 5
          and len(oth["open"]["positions"]) == 5 and oth["open"]["cut"] == []
          and oth["open"]["cut_n"] == 1, str({k: type(v).__name__ for k, v in oth.items()}))
    check("издержки названы применёнными, funding — словом, не нулём",
          foc["costs"]["applied"] == 5 and foc["costs"]["funding"] == "not charged"
          and foc["live_known"] is True and foc["single"] is True
          and foc["skipped"] == {"no_size": 3, "unpriced": 0, "no_outcome": 1, "legs": len(tr)},
          str(foc["skipped"]))
    wasc = SA.CUT_TAIL
    try:
        SA.CUT_TAIL = 1
        many = dict(states["h24r"])
        many["cut"] = states["h24r"]["cut"] * 3
        cc = SA.cell(many, now)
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
            capd = SA.summary(states, now=now, focus="h24r:6000", full="h24r:6000")["books"]["h24r:6000"]
        finally:
            SA.FULL_MAX = wasm
    finally:
        SA.TAIL = was
    check("предел «целиком» назван полем и статистику не трогает",
          capd["trades_shown"] == 3 and capd["trades_cap"] == 3 and capd["trades_total"] == 5
          and capd["all"]["n"] == 5 and full["trades_cap"] == SA.FULL_MAX, str(capd["trades_shown"]))
    check("хвост — последние по времени закрытия, «целиком» — все",
          tail["trades_shown"] == 2 and tail["trades_total"] == 5 and full["trades_shown"] == 5
          and tail["trades"][-1]["sym"] == "DUSDT", f"{tail['trades_shown']} {full['trades_shown']}")
    check("тишина цикла дольше порога — тревога, неизвестный возраст — не «свежо» молча",
          SA.summary(states, age_h=3.5, now=now)["stale"] is True
          and SA.summary(states, age_h=None, now=now)["age_h"] is None, "stale")
    none = SA.summary({}, errors=["h24: манифест не читается"], now=now)
    check("книг нет — отказ словами, а не пустой свод",
          none["present"] is False and "манифест" in none["why"] and none["books"] == {}, str(none))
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
        calls = []
        real = col._book_view

        def counted(mdir_, mman, **kw):
            calls.append(os.path.basename(mdir_))
            return real(mdir_, mman, **kw)
        col._book_view = counted

        d = col.s8_app(focus="h24:6000")
        cellv = d["books"]["h24:6000"]
        days = col.book_days("h24")
        check("книга собралась настоящей кассой", d["present"] is True and d["errors"] == []
              and cellv["all"] is not None, str(d.get("errors")))
        check("итог ячейки равен итогу `book_days` (другая дорога к тем же деньгам)",
              cellv["all"]["usd"] == days["totals"]["all"]["pnl"]
              and cellv["all"]["n"] == days["totals"]["all"]["trades"] == 4,
              f"{cellv['all']['usd']} {days['totals']['all']}")
        check("доход — к капиталу двух рук", cellv["deposit"] == 2 * TR.START_BALANCE
              and cellv["all"]["final"] == round(cellv["all"]["usd"] / cellv["deposit"], 4),
              str(cellv["deposit"]))
        sd = cellv["all"]["sides"]
        check("стороны книги разнесены", sd["long"]["n"] == 1 and sd["long"]["usd"] < 0
              and sd["short"]["n"] == 3, str(sd))
        op = cellv["open"]
        check("открытая нога переоценена живой ценой сборщика",
              len(op["positions"]) == 1 and op["positions"][0]["sym"] == "DUSDT"
              and op["priced"] == 1 and op["mark_usd"] is not None and op["mark_usd"] > 0,
              str(op))
        r24 = d["books"]["h24r:6000"]
        check("у `h24r` нога до часа заведения — пересчёт, вперёд пусто",
              r24["all"]["n"] == 2 and r24["all"]["n_bt"] == 2 and r24["forward"] is None
              and r24["n_forward"] == 0 and d["rules"]["RULER_SINCE"].get("h24r"), str(r24["all"]["n_bt"]))
        check("возраст записи цикла измерен", d["age_h"] is not None and d["age_h"] < 0.1
              and d["stale"] is False, str(d["age_h"]))

        n0 = len(calls)
        d2 = col.s8_app(focus="h24:6000")
        mk = col.s8_marks("h24")
        check("без смены файлов книга не пересобирается", len(calls) == n0 and n0 == 2,
              f"{n0} {len(calls)}")
        check("ответ из кеша тот же", d2["books"]["h24:6000"]["all"] == cellv["all"], "all")
        check("отметки — той же книги и той же суммы",
              mk["known"] is True and mk["book"] == "h24:6000" and mk["n"] == 1
              and mk["mark_usd"] == d2["books"]["h24:6000"]["open"]["mark_usd"], str(mk))
        col.books["DUSDT"] = B(21.0)
        mk2 = col.s8_marks("h24")
        check("отметка живая: цена ушла против шорта — знак сменился",
              mk2["mark_usd"] < 0 < mk["mark_usd"] and len(calls) == n0, f"{mk['mark_usd']} {mk2['mark_usd']}")
        check("чужая книга отметок не получает", col.s8_marks("h4").get("known") is False
              and "error" in col.s8_marks("h4"), str(col.s8_marks("h4")))

        # новый разбор — файл сменился, книга пересобрана, нога закрылась
        time.sleep(0.01)
        with open(os.path.join(mdir, "review.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"arm": "gbm", "hour": h_new, "cost_bp": 11.0,
                                "rows": [{"sym": "DUSDT", "side": "short", "got": -61.0,
                                          "net": 50.0}]}) + "\n")
        d3 = col.s8_app(focus="h24:6000")
        c3 = d3["books"]["h24:6000"]
        check("смена файла книги — пересборка", len(calls) == n0 + 1 and c3["all"]["n"] == 5
              and c3["open"]["positions"] == [], f"{len(calls)} {c3['all']['n']}")

        # отказ сборки: прошлые числа остаются, причина названа
        with open(os.path.join(mdir, "manifest.json"), "w", encoding="utf-8") as f:
            f.write("{не json")
        d4 = col.s8_app(focus="h24:6000")
        check("отказ сборки не стирает прошлый ответ и назван словами",
              d4["books"]["h24:6000"]["all"] == c3["all"]
              and any("манифест" in e for e in d4["errors"]), str(d4["errors"]))
        check("список книг приложения — решение владельца: две", SA.BOOKS == ("h24", "h24r"),
              str(SA.BOOKS))
    finally:
        C.HERE = was
        shutil.rmtree(dtmp, ignore_errors=True)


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
    ok, why = S.pub_query("s8_marks", {"ruler": ["h24r"], "dep": ["6000"], "sizing": ["compound"]})
    check("отметки: линейка, депозит и формат приняты", why is None, str(why))
    ok, why = S.pub_query("s8", {"k": ["x"]})
    check("чужой параметр отклонён словами", ok is None and "not accepted" in (why or ""), str(why))
    with open(os.path.join(HERE, "web.py"), encoding="utf-8") as f:
        web = f.read()
    check("страница сборщика знает оба адреса",
          'u.path == "/s8"' in web and 'u.path == "/s8_marks"' in web, "web.py")


if __name__ == "__main__":
    test_adapter_numbers()
    test_cell_and_summary_shape()
    test_collector_on_real_files()
    test_routes_are_public_and_narrow()
    print()
    if FAILS:
        print(f"ПРОВАЛЕНО: {len(FAILS)}")
        for n in FAILS:
            print("  -", n)
        sys.exit(1)
    print("все проверки пройдены")
