#!/usr/bin/env python3
"""Проверки бумажных DCA-книг. Прогон: .venv/bin/python …/test_paper.py"""

import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import arch_off                                                # noqa: E402,F401 — состав книг без архива 28.12
sys.path.insert(0, os.path.join(ROOT, "research", "dca_ladder"))
import rules as R                                             # noqa: E402
import run_paper as P                                         # noqa: E402
import run_d6 as D6                                           # noqa: E402
import split_journal as SPL                                    # noqa: E402
import tail as TL                                             # noqa: E402

H = 3600
LAST_RUN = {}          # что видел последний прогон `_cache_run`


# Момент фикстур стоит ПОСЛЕ границы версии правил (`R.RULES_SINCE`):
# решение старше неё есть бэктест по построению — правило выбрано после
# того, как эти часы стали видны, — и на фикстуре из прошлого «записано
# вперёд» не бывало бы вовсе. Такая фикстура перестала бы выглядеть
# живой, а это правило проекта уже трижды прятало дефект. Час ровный:
# отметки книги считаются по календарному часу.
T0 = (int(R.RULES_SINCE) // H + 1) * H


def _rec(at, hold_h=1.0, pnl=0.10, lev=4.0, fwd=100.0, sym="AAAUSDT",
         state="closed", exit_="тейк"):
    """Запись позиции, КАК ЕЁ ПИШЕТ живой реплей.

    Поля состояния и входов обязательны: подставная запись без них
    исполняла бы другую дорогу, а такая фикстура в этом проекте уже
    трижды прятала дефект.
    """
    ex = at + hold_h * H
    return {"at": float(at), "exit_ts": float(ex), "pnl": float(pnl),
            "lev": float(lev), "fwd": float(fwd), "sym": sym,
            "exit": exit_, "marks": [(int(at) - int(at) % H, float(pnl))],
            "state": state, "end_ts": float(ex),
            "sched_end": float(at) + 72 * H,
            "entry_px": 100.0, "exit_px": 110.0, "avg": 100.0, "depth": 1,
            "fills": [[float(at), 100.0, 0.25]]}


def test_ticket_clears_the_exchange_floor():
    """Билет обязан пережить ХУДШЕЕ плечо, иначе часть сигналов неисполнима.

    Минимальный ордер $5, мельчайший рунг 25 % нотионала, забор выдаёт от
    1× — значит маржи нужно не меньше $20. Проверяем тождеством, а не
    числом в комментарии.
    """
    need = R.MIN_NOTIONAL / R.RUNG_SHARE / 1.0
    assert abs(need - 20.0) < 1e-9, need
    assert R.TICKET >= need, (R.TICKET, need)
    # при билете и плече 1 позиция проходит пол, при вдвое меньшем — нет
    recs = [_rec(T0 + i, hold_h=2.0, lev=1.0, sym=f"C{i}USDT")
            for i in range(5)]
    ok = D6.ration(recs, R.TICKET / 1000.0, deposit=1000.0,
                   min_notional=R.MIN_NOTIONAL)
    thin = D6.ration(recs, (R.TICKET / 2) / 1000.0, deposit=1000.0,
                     min_notional=R.MIN_NOTIONAL)
    assert ok["too_small"] == 0 and ok["taken"] == 5, ok
    assert thin["too_small"] == 5, thin
    print(f"ok  билет: ${R.TICKET:g} переживает 1× (нужно ${need:g}), "
          f"половина билета не проходит")


def test_ticket_is_squeezed_between_the_floor_and_the_peak():
    """Билет зажат полом РЕЖИМА снизу и его же пиком сверху.

    Числа закреплены ЛИТЕРАЛОМ, а не формулой от констант: формула
    повторила бы ошибку правила, а литерал ловит её. Главное свойство —
    мелкий депозит наполнить НЕЛЬЗЯ: у него связывает пол биржи.
    """
    got = {rk: [R.ticket(d, rk) for d in R.DEPOSITS] for rk in R.RULER_ORDER}
    assert got["safe"] == [25.0, 25.0, 25.0, 145.0], got
    assert got["optimal"] == [25.0, 25.0, 25.0, 145.0], got
    assert got["aggr"] == [6.25, 6.25, 28.0, 281.0], got
    assert [R.slots(d, "optimal") for d in R.DEPOSITS] == [4, 40, 400, 689]
    assert [R.slots(d, "aggr") for d in R.DEPOSITS] == [16, 160, 357, 355]
    # у книги без гейта на первых двух депозитах связал ПОЛ
    for d in (1000.0, 10000.0):
        assert d / (R.peak_of("optimal") * R.PEAK_MARGIN) < R.TICKET_MIN, d
        assert R.ticket(d, "optimal") == R.TICKET_MIN, d
    # у третьего связал ПИК, и мест хватает на него с объявленным запасом
    assert R.slots(100000.0, "optimal") >= R.peak_of("optimal") * R.PEAK_MARGIN - 1
    assert R.ticket(100000.0, "optimal") > R.TICKET_MIN
    # доля на позицию — ровно билет этой книги
    for rk in R.RULER_ORDER:
        for d in R.DEPOSITS:
            assert abs(R.share(d, rk) * d - R.ticket(d, rk)) < 1e-9, (rk, d)
    print(f"ok  билет: без гейта {got['optimal']}, с гейтом {got['aggr']} — "
          "пол режима и его же пик")


def test_ticket_rule_is_one_formula_for_every_mode():
    """Билет не является отдельной осью: формула одна, числа свои.

    Это и есть довод, по которому контрольная рука со старым билетом не
    нужна: режимы по-прежнему различаются РОВНО одним объявленным
    правилом (гейтом плеча), а билет у каждого выводится тем же
    выражением из его собственных пола и пика.
    """
    for rk in R.RULER_ORDER:
        for d in R.DEPOSITS:
            want = max(R.floor_of(rk),
                       float(int(d / (R.peak_of(rk) * R.PEAK_MARGIN))))
            assert R.ticket(d, rk) == want, (rk, d)
    # пол ВЫВОДИТСЯ из худшего плеча режима, а не назначен числом
    assert R.floor_of("optimal") == R.MIN_NOTIONAL / R.RUNG_SHARE * R.HEADROOM
    assert (R.floor_of("aggr")
            == R.MIN_NOTIONAL / R.RUNG_SHARE / R.AGGR_MIN_LEV * R.HEADROOM)
    assert R.floor_of("aggr") * R.AGGR_MIN_LEV == R.floor_of("optimal")
    print(f"ok  одна формула: пол ${R.floor_of('optimal'):g} без гейта и "
          f"${R.floor_of('aggr'):g} при гейте {R.AGGR_MIN_LEV:g}×")


def test_gated_mode_is_deployed_at_its_own_peak():
    """Режим с гейтом вложен на СВОЁМ пике, а не на чужом.

    Ради этого правка и делалась: прежде билет считался от пика ПУЛА, и
    режим с гейтом стоял недогруженным — при полном по его меркам
    портфеле часть денег простаивала. Проверяется прямо: на депозитах,
    где связывает пик, мест хватает на собственный пик, а сам он занимает
    заметную долю депозита.
    """
    peak = R.peak_of("aggr")
    assert peak < R.peak_of("optimal"), (peak, R.peak_of("optimal"))
    for d in (10000.0, 100000.0):
        assert R.slots(d, "aggr") >= peak, (d, R.slots(d, "aggr"))
        used = peak * R.ticket(d, "aggr") / d       # доля депозита в пике
        assert 0.6 <= used <= 1.0, (d, used)
        # прежнее правило (пик пула) дало бы вдвое меньше
        was = max(R.TICKET_MIN,
                  float(int(d / (R.peak_of("optimal") * R.PEAK_MARGIN))))
        assert R.ticket(d, "aggr") > was, (d, was)
    # на мелком депозите связывает ПОЛ, и это честная граница: денег
    # хватает не на все места режима
    assert R.ticket(1000.0, "aggr") == R.floor_of("aggr")
    assert R.slots(1000.0, "aggr") < peak
    print(f"ok  свой пик {peak}: в пике занято "
          f"{peak * R.ticket(10000.0, 'aggr') / 10000.0:.0%} депозита $10k "
          f"против {peak * 25.0 / 10000.0:.0%} прежде")


def test_one_per_name_applied_before_cash():
    """Правило биржи не зависит от депозита и применяется ДО раздачи."""
    t0 = T0
    recs = [_rec(t0, hold_h=5.0, sym="AAAUSDT"),
            _rec(t0 + 60, hold_h=5.0, sym="AAAUSDT"),
            _rec(t0 + 120, hold_h=5.0, sym="BBBUSDT")]
    rk = R.DEFAULT_RULER
    rows, cells, one, _live = P.build_rows({rk: recs}, now=t0 + 10 * H,
                                    log=lambda *_: None)
    assert one[rk]["skipped_repeats"] == 1 and one[rk]["kept"] == 2, one
    # у ВСЕХ книг состав один и тот же — повтор снят до кассы
    for dep in R.DEPOSITS:
        got = {r["sym"] for r in rows if r["dep"] == int(dep)}
        assert got == {"AAAUSDT", "BBBUSDT"}, (dep, got)
    print("ok  одна на имя: повтор снят до кассы, состав книг одинаков")


def test_backtest_and_live_share_one_curve_and_stay_labelled():
    """Кривая одна (решение владельца), но группы остаются числами.

    Прежнее правило книги запрещало складывать наблюдение с пересчётом.
    Владелец 2026-09-04 решил иначе: бэктест есть предыстория живой
    записи, счёт общий, у сделки бэктеста метка. Проверяется ровно это —
    общий счёт равен сумме групп ПО ПОСТРОЕНИЮ, и обе группы при этом
    видны отдельно: без их объёма общая кривая читалась бы треком.
    """
    t0 = T0
    fresh = {"dep": 1000, "at": t0, "exit_ts": t0 + H, "sym": "A",
             "usd": 10.0, "written_at": t0 + 3600, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"]}
    old = {"dep": 1000, "at": t0, "exit_ts": t0 + H, "sym": "B",
           "usd": 5.0, "written_at": t0 + (R.AHEAD_H + 10) * 3600,
           "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"]}
    assert R.ahead(fresh["at"], fresh["written_at"]) is True
    assert R.ahead(old["at"], old["written_at"]) is False
    fwd, back = R.split_rows([fresh, old])
    assert len(fwd) == 1 and len(back) == 1, (fwd, back)
    with tempfile.TemporaryDirectory() as td:
        jp = os.path.join(td, "j.jsonl")
        with open(jp, "w", encoding="utf-8") as f:
            for r in (fresh, old):
                f.write(json.dumps(r) + "\n")
        s = P.summarize(jp)
        b = s["books"][P._cell(R.DEFAULT_RULER, 1000)]
        assert b["forward"]["usd"] == 10.0, b["forward"]
        assert b["restored"]["usd"] == 5.0, b["restored"]
        assert b["all"]["usd"] == 15.0, b["all"]
        assert b["all"]["n"] == 2, b["all"]
        # начало записи вперёд у книги — первое решение группы «вперёд»
        assert b["forward_since"] == float(t0), b["forward_since"]
        txt = P.report(s)
        assert "бэктест и live" in txt.lower(), txt[:900]
        assert "15.00" in txt, txt          # общий счёт напечатан
        assert "10.00" in txt and "5.00" in txt, txt   # и группы тоже
    print("ok  кривая одна: общий счёт +15.00 при группах +10.00 и +5.00")


def test_net_rides_the_summary_with_reasons_not_zeros():
    """Издержки учтены В КАЖДОЙ СДЕЛКЕ: деньги книги — нетто.

    Требование владельца 2026-09-07 («издержки не нужно считать отдельно,
    они должны быть учтены в каждой сделке»). Кусается трижды: с полным
    контекстом деньги книги МЕНЬШЕ брутто ровно на издержки и совпадают
    с суммой по строкам; без рядов funding сделки остаются в книге, но
    их число стоит в `no_funding` — funding не подменяется нулём молча;
    без контекста вовсе деньги остаются брутто и причина названа
    словами, а не тишиной.
    """
    import numpy as np
    import costs as CO
    t0 = T0
    fills = [[t0 + 60, 100.0, 0.25], [t0 + 7200, 98.0, 0.25]]
    rows = []
    for i, sym in enumerate(("AUSDT", "BUSDT")):
        rows.append({"dep": 1000, "ruler": R.DEFAULT_RULER, "at": t0 + i * 3600,
                     "exit_ts": t0 + i * 3600 + 30 * 3600, "sym": sym,
                     "side": "long", "lev": 2.0, "margin": 50.0,
                     "pnl_frac": 0.1, "usd": 5.0, "exit": "тейк",
                     "entry_px": 100.0, "exit_px": 110.0, "avg": 99.0,
                     "depth": 2, "fills": fills, "fav_bp": 500.0,
                     "written_at": t0 + i * 3600 + 3600, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"]})
    t = np.array([int((t0 - 3600 * 24 + 3600 * k) * 1000) for k in range(200)],
                 dtype=np.int64)
    rates = np.full(200, 0.0001)
    ctx_ok = {"assets": {}, "to_asset": {"AUSDT": "A", "BUSDT": "B"},
              "taker": {"AUSDT": 5.5, "BUSDT": 5.5},
              "funding": {"A": (t, rates), "B": (t, rates)}, "n_funding": 2}
    ctx_none = {"assets": {}, "to_asset": {"AUSDT": "A", "BUSDT": "B"},
                "taker": {"AUSDT": 5.5, "BUSDT": 5.5}, "funding": None,
                "error": "каталога funding нет: /nowhere"}
    real = CO.context
    with tempfile.TemporaryDirectory() as td:
        jp = os.path.join(td, "j.jsonl")
        with open(jp, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        try:
            CO.context = lambda **kw: ctx_ok
            s = P.summarize(jp)
            b = s["books"][P._cell(R.DEFAULT_RULER, 1000)]
            c = b["costs"]
            assert c["n"] == 2 and c["applied"] == 2 and c["not_measured"] == 0, c
            assert c["fee_usd"] > 0 and c["slip_usd"] > 0, c
            assert c["fund_usd"] < 0, c          # лонг платит при ставке > 0
            assert c["gross_usd"] == 10.0, c
            # деньги книги — это нетто, и они выведены из тех же чисел
            assert b["all"]["usd"] == c["net_usd"] < 10.0, (b["all"], c)
            assert abs(b["all"]["usd"] - (10.0 - c["fee_usd"] - c["slip_usd"]
                                          + c["fund_usd"])) < 0.011, (b, c)
            assert s["costs"]["applied"] == 2 and s["costs"]["error"] is None
            assert s["costs"]["slip_bp"] == CO.SLIP_BP
            net_with_funding = b["all"]["usd"]
            # без рядов funding: сделки остаются, funding НЕ учтён, и это
            # число, а не тишина
            CO.context = lambda **kw: ctx_none
            s0 = P.summarize(jp)
            b0 = s0["books"][P._cell(R.DEFAULT_RULER, 1000)]
            c0 = b0["costs"]
            assert c0["applied"] == 2 and c0["no_funding"] == 2, c0
            assert c0["fund_usd"] == 0.0 and b0["all"]["n"] == 2, (c0, b0["all"])
            assert b0["all"]["usd"] > net_with_funding, (b0["all"],
                                                         net_with_funding)
            assert "funding" in (s0["costs"]["error"] or ""), s0["costs"]
            # контекста нет вовсе: деньги брутто, причина словами
            CO.context = lambda **kw: {"error": "справочника нет"}
            s1 = P.summarize(jp)
            b1 = s1["books"][P._cell(R.DEFAULT_RULER, 1000)]
            assert b1["all"]["usd"] == 10.0, b1["all"]
            assert b1["costs"]["applied"] == 0, b1["costs"]
            assert b1["costs"]["not_measured"] == 2, b1["costs"]
            assert "справочника нет" in (s1["costs"]["error"] or ""), s1["costs"]
            # отчёт обязан говорить то же самое, что свод: без контекста
            # он называет деньги БРУТТО, с контекстом — печатает, что
            # вычтено. Фраза выводится из числа, а не стоит рядом.
            t1 = "\n".join(P.costs_block(s1))
            assert "БРУТТО" in t1 and "справочника нет" in t1, t1
            CO.context = lambda **kw: ctx_ok
            t2 = "\n".join(P.costs_block(P.summarize(jp)))
            assert "БРУТТО" not in t2 and "комиссия" in t2.lower(), t2
            assert f"{c['gross_usd']:+.2f}" in t2, t2
            # медиана И среднее — оба: по одной медиане издержка с
            # редкими огромными значениями читалась бы как «почти ноль»
            for k in ("fee_bp", "fee_mean_bp", "fund_bp", "fund_mean_bp",
                      "fund_worst_bp"):
                assert c.get(k) is not None, (k, c)
            # контроль: подсаженный хвост обязан быть НАЗВАН, а не
            # растворяться в медиане
            rows2 = [dict(r) for r in rows] + [dict(rows[0], sym="CUSDT",
                                                    at=rows[0]["at"] + 7200,
                                                    exit_ts=rows[0]["exit_ts"])]
            jp2 = os.path.join(td, "j2.jsonl")
            with open(jp2, "w", encoding="utf-8") as f:
                for r in rows2:
                    f.write(json.dumps(r) + "\n")
            s2 = P.summarize(jp2)
            b2 = s2["books"][P._cell(R.DEFAULT_RULER, 1000)]["costs"]
            assert b2["n"] == 3 and b2["fund_worst_bp"] <= b2["fund_bp"], b2
        finally:
            CO.context = real
    print(f"ok  издержки в каждой сделке: книга {b['all']['usd']:+.2f} $ при "
          f"брутто +10.00 (комиссия {c['fee_usd']:.2f}, проскальз. "
          f"{c['slip_usd']:.2f}, funding {c['fund_usd']:+.2f}); без рядов — "
          "сделки на месте, funding назван неучтённым; без контекста — брутто")


def test_one_name_one_position_is_checked_on_the_journal_and_screams():
    """Требование владельца («обе руки остаются, сделки не дублируются»)
    проверяется по ЗАПИСИ и выводится в вердикт из числа.

    Кусается: журнал с пересечением двух позиций по имени обязан дать
    ненулевое число дублей и крик в отчёте; журнал без пересечения —
    ноль и спокойную строку; касание встык (вход ровно в секунду выхода)
    дублем не считается, это повторный вход.
    """
    t0 = T0
    def _row(sym, at, hold_h, dep=1000, usd=1.0):
        return {"dep": dep, "ruler": R.DEFAULT_RULER, "at": float(at),
                "exit_ts": float(at + hold_h * H), "sym": sym, "side": "long",
                "lev": 2.0, "margin": 50.0, "pnl_frac": 0.02, "usd": usd,
                "exit": "тейк", "entry_px": 100.0, "exit_px": 102.0,
                "avg": 100.0, "depth": 1, "fills": [[float(at), 100.0, 0.5]],
                "written_at": at + 3600, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"]}
    clean = [_row("AUSDT", t0, 2), _row("AUSDT", t0 + 2 * H, 2),   # встык
             _row("BUSDT", t0, 1)]
    dirty = clean + [_row("BUSDT", t0 + 1800, 1)]                  # внахлёст
    key = P._cell(R.DEFAULT_RULER, 1000)
    with tempfile.TemporaryDirectory() as td:
        jp = os.path.join(td, "j.jsonl")
        with open(jp, "w", encoding="utf-8") as f:
            for r in clean:
                f.write(json.dumps(r) + "\n")
        s1 = P.summarize(jp)
        d1 = s1["books"][key]["dups"]
        assert d1["overlaps"] == 0 and d1["repeats"] == 1, d1
        assert d1["pause_median_h"] == 0.0 and d1["max_per_name"] == 2, d1
        t1 = P.report(s1)
        assert "**Дублей нет ни в одной книге.**" in t1
        with open(jp, "a", encoding="utf-8") as f:
            f.write(json.dumps(dirty[-1]) + "\n")
        s2 = P.summarize(jp)
        d2 = s2["books"][key]["dups"]
        assert d2["overlaps"] == 1, d2
        t2 = P.report(s2)
        assert "ДУБЛИ ЕСТЬ" in t2 and key in t2 and "one_per_name" in t2
        assert "**Дублей нет ни в одной книге.**" not in t2
    print("ok  правило одной позиции на имя судится по журналу: чистый "
          "журнал — 0 дублей и 1 повтор встык, подделка с нахлёстом "
          "поднимает крик в отчёте")


def test_take_steps_follow_the_floating_average():
    """Цель ступенчата: якорь — плавающая ТВХ, и долив опускает обе.

    Величина считается ТАМ ЖЕ, где ступени ТВХ (`rules.avg_walk`), ровно
    затем, чтобы две линии на графике не могли разойтись: вторая
    арифметика однажды нарисовала бы цель от другой средней.
    """
    fills = [[1.0, 100.0, 0.25], [2.0, 90.0, 0.25]]
    f = R.take_rule(500.0)["frac"]          # 2 × обещание 5 %
    w = R.avg_walk(fills, notional=100.0, take_frac=f)
    assert len(w) == 2, w
    for st in w:
        assert abs(st["take"] - st["avg"] * (1 + f)) < 1e-12, st
    assert w[1]["take"] < w[0]["take"], w   # долив опустил цель
    assert w[1]["avg"] < w[0]["avg"], w     # вместе со средней
    # Без правила поля нет ВОВСЕ: уровень, которого мы не знаем, рисовать
    # нельзя — это утверждение чужого числа, а не пропуск.
    bare = R.avg_walk(fills, notional=100.0)
    assert all("take" not in st for st in bare), bare
    assert R.avg_walk(fills, notional=100.0, take_frac=0.0)[0].get(
        "take") is None
    # У ШОРТА цель стоит НИЖЕ средней и едет ВВЕРХ вместе с ней: доливы
    # идут вверх. Доля та же (правило отдаёт её модулем, знак даёт
    # сторона — соглашение ядра лестницы); до появления стороны цель
    # короткой книги считалась длинной геометрией — над средней, куда
    # шорт не выходит никогда.
    fs = [[1.0, 100.0, 0.25], [2.0, 110.0, 0.25]]
    f2 = R.take_rule(-500.0, "short")["frac"]
    assert abs(f2 - f) < 1e-12, (f2, f)
    ws = R.avg_walk(fs, notional=100.0, take_frac=f2, side="short")
    for st in ws:
        assert abs(st["take"] - st["avg"] * (1 - f2)) < 1e-12, st
    assert ws[1]["avg"] > ws[0]["avg"] and ws[1]["take"] > ws[0]["take"], ws
    # умолчание — лонг: записи до 2026-09-05 стороны не несут, и их
    # числа не сдвигаются ни на бит
    assert R.avg_walk(fills, notional=100.0, take_frac=f) == w
    print(f"ok  цель ступенчата: {w[0]['take']:.3f} → {w[1]['take']:.3f} "
          f"вслед за ТВХ {w[0]['avg']:.3f} → {w[1]['avg']:.3f} "
          f"(доля {f*100:.1f} %); у шорта ниже средней "
          f"{ws[0]['take']:.3f} → {ws[1]['take']:.3f}; без правила поля нет")


def test_row_side_is_the_record_then_the_book():
    """Сторона записи: поле строки, а без него — линейка книги.

    Одно правило на всех читателей (график, список, живая отметка).
    Записи артефакта ключа книги не несут, поэтому линейка приходит
    параметром: без него запись короткой книги читалась бы длинной по
    умолчанию `ruler_of` — ровно тот дефект, по которому владелец увидел
    лонги в шорт-книге.
    """
    assert R.row_side({"side": "short", "ruler": "safe"}) == "short"
    assert R.row_side({"ruler": "safe_s"}) == "short"
    assert R.row_side({"ruler": "safe"}) == "long"
    assert R.row_side({}) == "long"                     # прежний образец
    # запись артефакта: ключа в строке нет, сторона — у книги
    assert R.row_side({"sym": "X"}, "optimal_s") == "short"
    assert R.row_side({"sym": "X"}, "optimal") == "long"
    # мусор в поле не есть сторона — решает линейка
    assert R.row_side({"side": "up", "ruler": "aggr_s"}) == "short"
    print("ok  сторона записи: поле строки, иначе линейка книги; "
          "у артефакта — по ключу книги")


def test_take_frac_comes_from_the_rule_not_from_the_record():
    """Доля цели ВЫВОДИТСЯ из обещания правилом, а не хранится числом.

    Сменится множитель — уровень пересчитается сам; записанная доля
    осталась бы от прежнего правила, и график утверждал бы уровень,
    которым книга давно не торгует.
    """
    was = R.TAKE_MULT
    try:
        a = R.take_rule(500.0)["frac"]
        R.TAKE_MULT = was * 2
        b = R.take_rule(500.0)["frac"]
    finally:
        R.TAKE_MULT = was
    assert abs(b - 2 * a) < 1e-12, (a, b)
    print(f"ok  доля цели следует правилу: {a*100:.1f} % → {b*100:.1f} % "
          "при удвоении множителя")


def test_fav_backfill_adds_a_field_and_nothing_else():
    """Добор обещания дописывает ОДНО поле и не трогает ничего больше.

    Правило write-ahead запрещает переписывать запись: иначе момент
    записи можно было бы подвинуть. Здесь не меняется ни `written_at`,
    ни деньги, ни исход — дописывается производное поле из того же
    источника, которым считает реплей, и каждая тронутая строка это
    говорит (`fav_from`). Проверка сторожит именно границу: строка
    прежнего образца, строка с чужой версией правил и строка, для
    которой ноги нет, обязаны остаться как были. Индекс несёт СТОРОНУ
    (2026-09-22, журнал общего счёта): строка с `fav_bp: null` от
    записи общего счёта добирается, а обещание чужой стороны не берётся.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "bf", os.path.join(HERE, "backfill_fav.py"))
    bf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bf)
    rows = [
        {"dep": 1000, "at": 100.0, "sym": "AAA", "usd": 1.0,
         "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"]},
        {"dep": 1000, "at": 200.0, "sym": "BBB", "usd": 2.0,
         "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"]},
        {"dep": 1000, "at": 300.0, "sym": "CCC", "usd": 3.0,
         "rules": R.RULES - 1},
        {"dep": 1000, "at": 400.0, "sym": "DDD", "usd": 4.0,
         "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"], "fav_bp": 111.0},
        # строка общего счёта: поле ЕСТЬ и пусто, сторона в записи
        {"dep": 1000, "at": 500.0, "sym": "EEE", "usd": 5.0,
         "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"], "side": "short", "fav_bp": None},
        # короткая строка, у которой в индексе есть только ДЛИННАЯ нога
        {"dep": 1000, "at": 600.0, "sym": "FFF", "usd": 6.0,
         "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"], "side": "short", "fav_bp": None},
    ]
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "j.jsonl")
        with open(p, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        idx = {("long", "AAA", 100.0): 500.0,
               ("short", "EEE", 500.0): -700.0,
               ("long", "FFF", 600.0): 900.0}
        n, t, m = bf.patch_file(p, idx, write=True)
        assert (n, t, m) == (6, 2, 2), (n, t, m)
        got = [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]
        assert got[0]["fav_bp"] == 500.0, got[0]
        assert got[0]["fav_from"] == "legs", got[0]
        assert got[0]["usd"] == 1.0 and got[0]["at"] == 100.0, got[0]
        assert "fav_bp" not in got[1], got[1]      # ноги нет — поля нет
        assert "fav_bp" not in got[2], got[2]      # чужая версия правил
        assert got[3]["fav_bp"] == 111.0, got[3]   # своё не переписано
        assert "fav_from" not in got[3], got[3]
        assert got[4]["fav_bp"] == -700.0 and got[4]["fav_from"] == "legs", \
            got[4]                                   # null общего счёта добран
        assert got[4]["side"] == "short" and got[4]["usd"] == 5.0, got[4]
        assert got[5]["fav_bp"] is None and "fav_from" not in got[5], \
            got[5]                                   # чужая сторона не берётся
        # повтор ничего не меняет: добор идемпотентен
        n2, t2, m2 = bf.patch_file(p, idx, write=True)
        assert (t2, m2) == (0, 2), (t2, m2)
        # Кусок, в который в тот же час дописывает прогон книги, не
        # переписывается: строка, легшая между чтением и записью, иначе
        # терялась бы. Подделка: сторож видит кусок изменившимся.
        with open(p, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        assert "fav_from" not in json.loads(
            open(p, encoding="utf-8").readline()), "подделка не легла"
        real_unchanged = bf._unchanged
        bf._unchanged = lambda path, sig: False
        try:
            n3, t3, m3 = bf.patch_file(p, idx, write=True)
        finally:
            bf._unchanged = real_unchanged
        assert (n3, t3, m3) == (6, 0, 2), (n3, t3, m3)
        assert all("fav_from" not in json.loads(x)
                   for x in open(p, encoding="utf-8") if x.strip()), \
            "кусок переписан, хотя менялся во время добора"
        # Контроль сверки: подмена ДРУГОГО поля под видом добора роняет
        # прогон, а не проходит молча.
        bad = [json.dumps(dict(r, usd=99.0)) for r in rows[:1]]
        with open(p, "w", encoding="utf-8") as f:
            f.write("\n".join(bad) + "\n")
        assert json.loads(open(p, encoding="utf-8").readline())["usd"] == 99.0
        real_dumps = bf.json.dumps
        bf.json.dumps = lambda r, **kw: real_dumps(dict(r, usd=1.0), **kw)
        try:
            bf.patch_file(p, idx, write=True)
            raise AssertionError("сверка пропустила подмену поля usd")
        except SystemExit as e:
            assert "не только полем" in str(e), e
        finally:
            bf.json.dumps = real_dumps
    print("ok  добор обещания: дописано 2 (в том числе null общего счёта), "
          "ноги нет у 2 (одна — чужой стороны), чужая версия и своё поле "
          "не тронуты, повтор ничего не меняет, подмена поля роняет прогон, "
          "изменившийся кусок не пишется")


def test_open_position_is_not_a_closed_one():
    """Позиция, чей срок ещё идёт, — открытая, а не «закрыта по сроку».

    Дефект, который этим чинится: реплей кончал позицию последним баром
    записи и выдавал это за исход правила. Теперь такая позиция в журнал
    НЕ идёт вовсе (журнал есть запись случившегося), её деньги остаются
    занятыми до планового конца срока, а отметка стоит отдельно и с
    закрытым счётом не складывается.
    """
    t0 = T0
    done = _rec(t0, hold_h=2.0, pnl=0.10, sym="AAAUSDT")
    live = _rec(t0 + H, hold_h=1.0, pnl=-0.05, sym="BBBUSDT",
                state="open", exit_="срок")
    cut = _rec(t0 + 2 * H, hold_h=1.0, pnl=-0.20, sym="CCCUSDT",
               state="cut", exit_="срок")
    rows, cells, _one, lv = P.build_rows({"optimal": [done, live, cut]},
                                         now=t0 + 10 * H, log=lambda *_: None)
    # строки обоих форматов размера — у каждого ровно одна закрытая
    for z in R.SIZINGS:
        got = [r for r in rows if int(r["dep"]) == 1000 and R.sizing_of(r) == z]
        assert [r["sym"] for r in got] == ["AAAUSDT"], (z, got)
    cell = lv[P._cell("optimal", 1000)]
    assert [x["sym"] for x in cell["positions"]] == ["BBBUSDT"], cell
    assert [x["sym"] for x in cell["cut"]] == ["CCCUSDT"], cell
    assert cell["mark_usd"] < 0, cell          # отметка, а не исход
    c = cells[P._cell("optimal", 1000)]
    assert c["open_n"] == 1 and c["cut_n"] == 1, c
    # деньги живой позиции ЗАНЯТЫ до планового конца: касса не вернула их
    # на последнем баре записи — иначе новый вход получил бы чужую маржу
    assert c["taken"] == 3, c
    txt = P.report({"books": {P._cell("optimal", 1000): {
        "deposit": 1000.0, "ruler": "optimal", "slots": 40, "ticket": 25.0,
        "live_known": True, "open": cell}}, "one_name": {}})
    assert "Открытые позиции" in txt and "оборвана записью" in txt, txt[-900:]
    print("ok  открытая позиция: в журнал не идёт, деньги заняты, "
          "отметка отдельно")


def test_fixed_ticket_is_a_sister_book_in_its_own_journal():
    """Два формата размера у каждой ячейки (решение владельца 2026-10-09).

    Сложный процент: маржа — доля ТЕКУЩЕГО счёта, после прибыли позиция
    крупнее. Фиксированный билет: маржа — билет в долларах от стартового
    депозита, одна на всю запись. Решения те же, книги разные: своя
    строка (с полем `sizing`), свой журнал (`rules.fixed_twin`), свой
    ключ ячейки; книга сложного процента ни строкой, ни ключом, ни
    журналом не меняется — иначе появление сестры переписало бы
    опубликованную книгу.
    """
    t0 = T0
    # первая позиция закрывается плюсом ДО входа второй: у сложного
    # процента вторая маржа вырастет, у фиксированного — останется билетом
    recs = [_rec(t0, hold_h=1.0, pnl=0.40, sym="AAAUSDT"),
            _rec(t0 + 2 * H, hold_h=1.0, pnl=0.10, sym="BBBUSDT")]
    rows, cells, _one, live = P.build_rows({"optimal": recs}, now=t0 + 10 * H,
                                           log=lambda *_: None)
    dep = 1000
    tk = R.ticket(dep, "optimal")
    comp = [r for r in rows if r["dep"] == dep and R.sizing_of(r) == R.SIZING_COMPOUND]
    fix = [r for r in rows if r["dep"] == dep and R.sizing_of(r) == R.SIZING_FIXED]
    assert [r["sym"] for r in comp] == [r["sym"] for r in fix] == ["AAAUSDT", "BBBUSDT"]
    assert all("sizing" not in r for r in comp), "строка сложного процента сменила форму"
    assert all(r["sizing"] == "fixed" for r in fix), fix
    assert comp[0]["margin"] == fix[0]["margin"] == tk, (comp[0], fix[0])
    assert fix[1]["margin"] == tk, fix[1]                 # билет не плывёт
    assert comp[1]["margin"] > tk, comp[1]                # доля выросшего счёта
    assert abs(comp[1]["margin"] - (dep + 0.40 * tk) * tk / dep) < 1e-6, comp[1]
    # ключи ячеек: прежний — у сложного процента, с форматом — у билета
    assert P._cell("optimal", dep) == f"optimal:{dep}"
    assert P._cell("optimal", dep, R.SIZING_FIXED) == f"optimal:{dep}:fixed"
    assert cells[f"optimal:{dep}"]["sizing"] == "compound"
    assert cells[f"optimal:{dep}:fixed"]["sizing"] == "fixed"
    assert live[f"optimal:{dep}:fixed"]["sizing"] == "fixed"
    with tempfile.TemporaryDirectory() as td:
        jp = os.path.join(td, "j.jsonl")
        a = P.append_journal(rows, jp, log=lambda *_: None)
        assert a["added"] == len(rows), a
        assert a["by_sizing"]["compound"]["added"] == len(rows) // 2, a
        # свой журнал у каждого формата; в общем — ТОЛЬКО сложный процент
        jc, _ = R.read_journal(jp)
        jf, _ = R.read_journal(R.fixed_twin(jp))
        assert all(R.sizing_of(r) == "compound" for r in jc) and len(jc) == len(rows) // 2
        assert all(R.sizing_of(r) == "fixed" for r in jf) and len(jf) == len(rows) // 2
        assert os.path.basename(R.fixed_twin(jp)) == "fixed_j.jsonl"
        # повтор не дописывает ничего ни туда, ни туда
        assert P.append_journal(rows, jp, log=lambda *_: None)["added"] == 0
        s = P.summarize(jp)
        bc = s["books"][f"optimal:{dep}"]
        bf = s["books"][f"optimal:{dep}:fixed"]
        assert bc["sizing"] == "compound" and bf["sizing"] == "fixed"
        assert bc["all"]["n"] == bf["all"]["n"] == 2, (bc["all"], bf["all"])
        # деньги различаются ровно второй позицией
        assert bc["all"]["usd"] > bf["all"]["usd"], (bc["all"]["usd"], bf["all"]["usd"])
        # книга сложного процента бит в бит та же, что без сестры: свод
        # по журналу, где журнала-близнеца нет
        jp2 = os.path.join(td, "k.jsonl")
        P.append_journal(comp, jp2, log=lambda *_: None)
        assert not os.path.exists(R.fixed_twin(jp2))
        s2 = P.summarize(jp2)
        assert s2["books"][f"optimal:{dep}"]["all"] == bc["all"], "сестра сдвинула книгу"
        assert s2["books"][f"optimal:{dep}:fixed"]["all"] is None, "нет журнала — нет книги, а не ноль"
        txt = P.report(s)
        assert "фиксированный билет" in txt, txt[-1500:]
    print("ok  формат размера: фиксированный билет — сестра-книга в своём "
          "журнале; сложный процент не сдвинулся")


def test_rows_carry_executor_levels_from_the_rules():
    """Строка журнала и открытая позиция несут уровни исполнителя (спека
    15 Y1): цель от плавающей средней, ликвидацию, пол капитуляции между
    ликвидацией и средней, срок — теми же функциями правил, что рисует
    страница. Без обещания модели цели нет — поле None, не ноль."""
    t0 = T0
    rec = dict(_rec(t0, hold_h=5.0, pnl=0.10, sym="AAAUSDT", lev=4.0), fav_bp=500.0,
               fills=[[float(t0), 100.0, 0.25], [float(t0) + 600, 90.0, 0.25]], avg=94.7368, depth=2)
    rows, _c, _o, live = P.build_rows({"optimal": [rec]}, now=t0 + 10 * H, log=lambda *_: None)
    r = next(x for x in rows if x["dep"] == 1000 and R.sizing_of(x) == R.DEFAULT_SIZING)
    lv = r["levels"]
    assert lv and lv["depth"] == 2 and lv["term_ts"] == rec["sched_end"], lv
    assert abs(lv["avg"] - 50 / (25 / 100.0 + 25 / 90.0)) < 1e-6, lv
    # лонг: цель выше средней на долю правила (обещание × TAKE_MULT)
    assert abs(lv["take_px"] - lv["avg"] * (1 + 0.05 * R.TAKE_MULT)) < 1e-6, lv
    assert lv["liq_px"] is not None and lv["liq_px"] < lv["avg"], lv
    assert lv["liq_px"] < lv["floor_px"] < lv["avg"] and lv["floor_frac"] == R.FLOOR_FRAC, lv
    # без обещания — цели нет, но пол и ликвидация есть
    rec2 = dict(rec, fav_bp=None, sym="BBBUSDT")
    rows2, _c, _o, live2 = P.build_rows({"optimal": [rec2]}, now=t0 + 10 * H, log=lambda *_: None)
    lv2 = next(x for x in rows2 if x["dep"] == 1000 and R.sizing_of(x) == R.DEFAULT_SIZING)["levels"]
    assert lv2["take_px"] is None and lv2["floor_px"] is not None, lv2
    # открытая позиция — те же уровни в артефакте
    op = _rec(t0 + H, hold_h=1.0, pnl=-0.05, sym="CCCUSDT", state="open", exit_="срок")
    op["fav_bp"] = 300.0
    _r, _c, _o, live3 = P.build_rows({"optimal": [op]}, now=t0 + 10 * H, log=lambda *_: None)
    pos = live3[P._cell("optimal", 1000)]["positions"][0]
    assert pos["levels"] and pos["levels"]["take_px"] > pos["levels"]["avg"], pos["levels"]
    print("ok  уровни исполнителя: цель, ликвидация, пол, срок — в строке и у открытой")


def test_deploy_does_not_kill_a_running_training():
    """Деплой (`restart_book.sh`) не трогает цикл, пока тот обучается
    (10.10: три деплоя подряд убили почти законченные обучения). Признак —
    флаг цикла `train_wait.flag` с pid живого цикла, а не память (30.12:
    цикл держит 4.2 ГБ и на матрице каждого часа); принудить — аргумент
    `--force-cycle`, переменная окружения FORCE_CYCLE не читается: 29.12
    она, унаследованная через сборщик, остановила идущее обучение."""
    wd = os.path.abspath(os.path.join(HERE, os.pardir, os.pardir, "tools", "restart_book.sh"))
    src = open(wd, encoding="utf-8").read()
    a = src.index("# --- идущее обучение не убивается деплоем")
    b = src.index("# --- конец защиты обучения")
    tail = 'echo "ДАЛЬШЕ: перезапускаю циклы"\n'
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "stubs"))
    os.makedirs(os.path.join(d, "research", "s8_loop", "out"))
    flag = os.path.join(d, "research", "s8_loop", "out", "train_wait.flag")

    def stub(name, body):
        p = os.path.join(d, "stubs", name)
        with open(p, "w") as f:
            f.write(body)
        os.chmod(p, 0o755)

    def run(rss_mb, pids="4242", flag_pid="4242", force=0, env_extra=None):
        stub("pgrep", f'#!/bin/sh\n[ -n "{pids}" ] && echo "{pids}" && exit 0; exit 1\n')
        stub("ps", f"#!/bin/sh\necho {rss_mb * 1024}\n")
        if flag_pid is None:
            if os.path.exists(flag):
                os.unlink(flag)
        else:
            with open(flag, "w") as f:
                f.write(f"{flag_pid}\n2026-12-29T20:19:32+00:00\n")
        env = dict(os.environ, PATH=os.path.join(d, "stubs") + os.pathsep + os.environ["PATH"])
        env.pop("FORCE_CYCLE", None)
        env.update(env_extra or {})
        r = subprocess.run(["bash", "-c", f"FORCE={force}\n" + src[a:b] + tail],
                           cwd=d, env=env, capture_output=True, text=True)
        return r.returncode, r.stdout
    rc, out = run(4300)
    assert rc == 0 and "НЕ трогаю" in out and "pid 4242" in out and "4300 МБ" in out \
        and "ДАЛЬШЕ" not in out, out
    # случай 29.12: наследство FORCE_CYCLE=1 в окружении обучение больше не снимает
    rc, out = run(4300, env_extra={"FORCE_CYCLE": "1"})
    assert "НЕ трогаю" in out and "ДАЛЬШЕ" not in out, out
    rc, out = run(4300, force=1)
    assert "ДАЛЬШЕ" in out and "ПРИНУДИТЕЛЬНО" in out and "НЕ трогаю" not in out, out
    # случай 28.12: матрица часа, 4.2 ГБ, флага нет — это не обучение
    rc, out = run(4200, flag_pid=None)
    assert "ДАЛЬШЕ" in out and "обучения нет: флага" in out and "НЕ трогаю" not in out, out
    rc, out = run(900, flag_pid=None)
    assert "ДАЛЬШЕ" in out and "НЕ трогаю" not in out, out
    # флаг упавшего цикла: pid не тот; часть чужого pid совпадением не считается
    rc, out = run(4300, flag_pid="777")
    assert "ДАЛЬШЕ" in out and "мусор" in out, out
    rc, out = run(4300, flag_pid="42")
    assert "ДАЛЬШЕ" in out and "НЕ трогаю" not in out, out
    rc, out = run(4300, pids="", flag_pid="4242")
    assert "ДАЛЬШЕ" in out, out                        # цикла нет — защищать нечего
    rc, out = run(4300, pids="4100 4242", flag_pid="4242")
    assert "НЕ трогаю" in out and "ДАЛЬШЕ" not in out, out
    print("ok  деплой не убивает идущее обучение: флаг цикла, рычаг — аргумент, не окружение")


def test_journal_appends_only_new():
    """Строка write-ahead не переписывается: момент записи подвинуть нельзя."""
    t0 = T0
    row = {"dep": 1000, "at": t0, "exit_ts": t0 + H, "sym": "A",
           "usd": 1.0, "written_at": t0 + 60, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"]}
    with tempfile.TemporaryDirectory() as td:
        jp = os.path.join(td, "j.jsonl")
        a = P.append_journal([row], jp, log=lambda *_: None)
        later = dict(row, written_at=t0 + 10 ** 6)
        b = P.append_journal([later], jp, log=lambda *_: None)
        assert a["added"] == 1 and b["added"] == 0, (a, b)
        rows, _ = R.read_journal(jp)
        assert len(rows) == 1 and rows[0]["written_at"] == t0 + 60, rows
        # битая строка не роняет чтение и считается числом
        with open(jp, "a", encoding="utf-8") as f:
            f.write("{оборвана\n")
        rows, bad = R.read_journal(jp)
        assert len(rows) == 1 and bad == 1, (rows, bad)
    print("ok  журнал: повтор не дописан, момент записи не подвинут")


def test_report_names_what_is_not_modelled():
    """Отчёт обязан сказать, чего в числах нет, а не подразумевать."""
    txt = P.report({"books": {}})
    for need in ("Живого исполнения здесь нет", "по слитой", "СВЕРХУ"):
        assert need in txt, need
    assert "Наблюдения ещё нет" in txt, txt[-1500:]
    print("ok  отчёт: названы живое исполнение, слитая позиция и оценка сверху")



def table_shape(txt, needle):
    """Форма markdown-таблицы, в шапке которой стоит `needle`.

    Возвращает (клеток в шапке, клеток в разделителе, клетки строк).
    Таблица с разъехавшимся числом колонок НЕ ломается: markdown молча
    склеивает соседние столбцы, и на странице пропадает колонка — ровно
    тот класс отказа, что неотличим от исправности.
    """
    lines = txt.splitlines()
    i = next(k for k, l in enumerate(lines) if needle in l and l.startswith("|"))
    cells = lambda l: len([c for c in l.strip().strip("|").split("|")])
    rows = []
    for l in lines[i + 2:]:
        if not l.startswith("|"):
            break
        rows.append(cells(l))
    return cells(lines[i]), cells(lines[i + 1]), rows


def test_day_concentration_is_measured_and_not_faked():
    """Один эпизод раздаёт деньги многим именам — колонка по именам слепа.

    Строим запись, где три дня несут всё, а остальные тают: «без лучшего
    имени» остаётся плюсовым, «без 3 лучших дней» обязано уйти в минус.
    Числа закреплены литералом, а не формулой от констант модуля.
    """
    D = 86400
    t0 = 1_767_225_600            # 2026-01-01 00:00 UTC, ровный день
    rows = []
    # десять тощих дней по -1 $, каждый своим именем
    for i in range(10):
        rows.append({"dep": 1000, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"], "sym": f"T{i}USDT",
                     "at": t0 + i * D, "exit_ts": t0 + i * D + 60,
                     "usd": -1.0, "written_at": t0 + i * D + 120,
                     "lev": 1.0, "margin": 25.0, "pnl_frac": -0.04,
                     "exit": "стоп"})
    # три жирных дня, деньги размазаны по РАЗНЫМ именам — по 20 $ на день
    for j in range(3):
        for k in range(4):
            rows.append({"dep": 1000, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"],
                         "sym": f"F{j}{k}USDT",
                         "at": t0 + (20 + j) * D, "exit_ts": t0 + (20 + j) * D + 60,
                         "usd": 5.0, "written_at": t0 + (20 + j) * D + 120,
                         "lev": 1.0, "margin": 25.0, "pnl_frac": 0.2,
                         "exit": "тейк"})
    st = P._stats(rows, 1000.0)
    assert st["days"] == 13, st["days"]
    assert abs(st["usd"] - 50.0) < 1e-6, st["usd"]          # -10 + 60
    # ни одно имя не даёт больше 5 $ — по именам концентрации «не видно»
    assert st["usd_wo_top"] > 40.0, st["usd_wo_top"]
    # а по дням от итога не остаётся ничего: 50 - 60 = -10
    assert abs(st["usd_wo_top3d"] + 10.0) < 1e-6, st["usd_wo_top3d"]
    # колонка обязана доехать до отчёта строкой, а не остаться в json
    s = {"books": {P._cell(R.DEFAULT_RULER, 1000): {
        "deposit": 1000, "ruler": R.DEFAULT_RULER, "slots": R.slots(1000, R.DEFAULT_RULER),
        "ticket": R.TICKET, "forward": None, "restored": st,
        "n_forward": 0, "n_restored": len(rows)}}}
    txt = P.report(s)
    assert "$ без 3 лучших дней" in txt
    assert "-10.00" in txt, txt
    print("ok  дни: по именам +%.2f, без 3 лучших дней %.2f при итоге %.2f"
          % (st["usd_wo_top"], st["usd_wo_top3d"], st["usd"]))


def test_day_says_what_each_side_brought():
    """День делится по СТОРОНАМ, и сторона без сделок — прочерк.

    Требование владельца 2026-09-11: «в разбивке по дням нужно отдельно
    писать, сколько принёс лонг и шорт». У общего счёта это главный
    вопрос дня — какая сторона заплатила за другую, и итог дня о нём
    молчит: +10 $ бывает и «обе по +5», и «лонг +60, шорт −50».

    Кусается на дне, где стороны тянут в РАЗНЫЕ стороны: сумма дня одна
    и та же, а разбивка обязана их различить. Отдельно проверяется день
    одной стороны: там у второй прочерк с числом сделок 0, а не ноль
    денег — «сделок не было» и «были, вышли в ноль» разные состояния.
    """
    D = 86400
    t0 = 1_767_225_600

    def _row(sym, at, usd, side):
        return {"dep": 1000, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"], "sym": sym, "at": at,
                "exit_ts": at + 60, "usd": float(usd), "side": side,
                "written_at": at + 120, "lev": 2.0, "margin": 25.0,
                "pnl_frac": usd / 25.0, "exit": "срок"}

    rows = [_row("AAAUSDT", t0, 60.0, "long"),
            _row("BBBUSDT", t0 + 30, -50.0, "short"),
            # второй день — только лонги
            _row("CCCUSDT", t0 + D, 4.0, "long")]
    st = P._stats(rows, 1000.0)
    d0, d1 = st["days_rows"][0], st["days_rows"][1]
    assert abs(d0["usd"] - 10.0) < 1e-6, d0
    assert abs(d0["long"] - 60.0) < 1e-6 and abs(d0["short"] + 50.0) < 1e-6, d0
    assert d0["n_long"] == 1 and d0["n_short"] == 1, d0
    # день без шортов: прочерк и ноль СДЕЛОК, а не ноль денег
    assert d1["short"] is None and d1["n_short"] == 0, d1
    assert abs(d1["long"] - 4.0) < 1e-6 and d1["n_long"] == 1, d1
    # сумма сторон обязана сходиться с деньгами дня — иначе таблица
    # спорит сама с собой
    for d in st["days_rows"]:
        got = (d["long"] or 0.0) + (d["short"] or 0.0)
        assert abs(got - d["usd"]) < 0.01, d
    # строка прежнего образца (без поля стороны) читается линейкой, а не
    # назначается лонгом на глаз
    old = dict(_row("DDDUSDT", t0 + 2 * D, -3.0, "long"), ruler="safe_h")
    old.pop("side")
    st2 = P._stats([old], 1000.0)
    d2 = st2["days_rows"][0]
    assert d2["short"] is not None and d2["long"] is None, d2
    print("ok  день по сторонам: лонг %+.0f при шорте %+.0f и итоге %+.0f; "
          "день одной стороны — прочерк, строка прежнего образца читается "
          "линейкой" % (d0["long"], d0["short"], d0["usd"]))


def test_drawdown_says_whether_one_day_made_it():
    """Просадка одним днём и просадка месяцем сползания — разные книги.

    Кусается на том, ради чего колонка заведена: две записи с ОДИНАКОВОЙ
    просадкой, у одной она вся в единственном дне, у другой размазана.
    Число просадки у них совпадает, «без худшего дня» — обязано
    разойтись. Считается той же формулой, что и сама просадка
    (`run_paper._dd`), иначе колонки стояли бы рядом посчитанные
    по-разному.
    """
    D = 86400
    t0 = 1_767_225_600

    def _rows(daily):
        out = []
        for i, usd in enumerate(daily):
            out.append({"dep": 1000, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"], "sym": f"X{i}USDT",
                        "at": t0 + i * D, "exit_ts": t0 + i * D + 60,
                        "usd": float(usd), "written_at": t0 + i * D + 120,
                        "lev": 1.0, "margin": 25.0, "pnl_frac": 0.0,
                        "exit": "срок"})
        return out

    # обвал одним днём: −60 $ на депозите 1000 и ровный фон
    one = P._stats(_rows([2, 2, 2, -60, 2, 2, 2, 2]), 1000.0)
    # то же суммарно, но сползанием: шесть дней по −10
    slow = P._stats(_rows([2, -10, -10, -10, -10, -10, -10, 2]), 1000.0)
    assert abs(one["max_dd"] - slow["max_dd"]) < 0.002, (one["max_dd"],
                                                         slow["max_dd"])
    # у обвала без худшего дня просадки практически не остаётся
    assert one["max_dd_wo_worst"] > -0.005, one["max_dd_wo_worst"]
    # у сползания — остаётся почти вся
    assert slow["max_dd_wo_worst"] < -0.045, slow["max_dd_wo_worst"]
    assert one["worst_day"] == time.strftime("%Y-%m-%d",
                                             time.gmtime(t0 + 3 * D))
    # день у книги один — вычитать нечего, и это прочерк, а не ноль
    solo = P._stats(_rows([-5.0]), 1000.0)
    assert solo["max_dd_wo_worst"] is None, solo["max_dd_wo_worst"]
    assert solo["max_dd_wo_top3d"] is None, solo["max_dd_wo_top3d"]
    print("ok  просадка: обвал %.2f %% → без худшего дня %.2f %%, "
          "сползание %.2f %% → %.2f %%"
          % (100 * one["max_dd"], 100 * one["max_dd_wo_worst"],
             100 * slow["max_dd"], 100 * slow["max_dd_wo_worst"]))


def test_short_record_says_not_measured_not_zero():
    """Три дня из трёх вычитать нечем: прочерк, а не ноль."""
    D = 86400
    t0 = 1_767_225_600
    rows = [{"dep": 1000, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"], "sym": f"S{i}USDT",
             "at": t0 + i * D, "exit_ts": t0 + i * D + 60, "usd": 3.0,
             "written_at": t0 + i * D + 120, "lev": 1.0, "margin": 25.0,
             "pnl_frac": 0.12, "exit": "тейк"} for i in range(3)]
    st = P._stats(rows, 1000.0)
    assert st["days"] == 3, st["days"]
    assert st["usd_wo_top3d"] is None, st["usd_wo_top3d"]
    txt = P.report({"books": {P._cell(R.DEFAULT_RULER, 1000): {
        "deposit": 1000, "ruler": R.DEFAULT_RULER, "slots": R.slots(1000, R.DEFAULT_RULER),
        "ticket": R.TICKET, "forward": None, "restored": st,
        "n_forward": 0, "n_restored": len(rows)}}})
    # прочерк стоит В СВОЕЙ ячейке, последней в строке, а не «где-то»
    assert "| 6.00 | — |" in txt, [l for l in txt.split("\n") if "9.00" in l]
    print("ok  короткая запись: три дня из трёх — прочерк, а не ноль")


def test_two_rulers_are_two_books_and_optimal_is_untouched():
    """Одно решение живёт в ОБЕИХ книгах, и вторая не читается повтором.

    Плюс инвариант правки: числа «оптимальной» после появления второй
    линейки обязаны совпасть с числами прогона, где линейка была одна, —
    иначе мы молча переписали бы опубликованную книгу.
    """
    t0 = T0
    recs = [_rec(t0, hold_h=5.0, sym="AAAUSDT", pnl=0.10),
            _rec(t0 + 120, hold_h=5.0, sym="BBBUSDT", pnl=-0.04)]
    # у «безопасной» те же решения, но плечо (а с ним и ход) своё
    safe = [dict(r, lev=1.4, pnl=r["pnl"] * 0.35) for r in recs]
    one_only, _, _, _ = P.build_rows({"optimal": recs}, now=t0 + 10 * H,
                                  log=lambda *_: None)
    both, cells, one, _live = P.build_rows({"optimal": recs, "safe": safe},
                                    now=t0 + 10 * H, log=lambda *_: None)
    assert {"optimal", "safe"} <= set(one), one
    # режим, которому записей не досталось, не исчезает, а стоит нулём:
    # молча пропавшая книга неотличима от книги, которой нечего показать
    for k in set(one) - {"optimal", "safe"}:
        assert one[k]["kept"] == 0 and one[k]["positions"] == 0, (k, one[k])
    # каждая строка несёт свой режим, и книг стало по числу режимов
    assert {r["ruler"] for r in both} == {"optimal", "safe"}, "нет метки"
    assert len(cells) == len(R.RULER_ORDER) * len(R.DEPOSITS) * len(R.SIZINGS), sorted(cells)
    opt = [r for r in both if r["ruler"] == "optimal"]
    assert opt == [dict(r, ruler="optimal") for r in one_only], "оптимальная сдвинулась"
    with tempfile.TemporaryDirectory() as td:
        jp = os.path.join(td, "j.jsonl")
        a = P.append_journal(both, jp, log=lambda *_: None)
        assert a["added"] == len(both), a
        # повтор того же прогона не дописывает ничего
        b = P.append_journal(both, jp, log=lambda *_: None)
        assert b["added"] == 0, b
        s = P.summarize(jp)
        ks = [P._cell(rk, d) for rk in R.RULER_ORDER for d in R.DEPOSITS]
        assert all(k in s["books"] for k in ks), sorted(s["books"])
        so = s["books"][P._cell("optimal", 1000)]
        ss = s["books"][P._cell("safe", 1000)]
        assert so["forward"] and ss["forward"], (so, ss)
        assert so["forward"]["usd"] != ss["forward"]["usd"], "книги совпали"
        txt = P.report(s)
        for rk in R.RULER_ORDER:
            assert R.ruler_title(rk) in txt, (rk, txt[:400])
    print("ok  линейки: две книги на решение, «оптимальная» бит в бит прежняя")


def test_aggressive_gate_takes_only_levered_entries():
    """Третий режим = та же линейка глубины плюс ГЕЙТ по плечу.

    Проверяется три вещи, и вторая важнее первой. (1) Гейт режет ровно по
    объявленному порогу, и порог ВЫВЕДЕН из пола биржи при билете $5, а
    не выбран. (2) Гейт стоит ПЕРЕД правилом одной на имя: у режима с
    гейтом низкоплечевой ранний вход не случается, значит имя свободно и
    позже по нему открывается рычажный — состав, а не только объём.
    (3) Режим без поля `min_lev` гейта не несёт вовсе: отсутствие и ноль
    здесь разные значения.
    """
    # порог — тождество, а не число в комментарии
    assert abs(R.AGGR_MIN_LEV
               - R.MIN_NOTIONAL / R.RUNG_SHARE / 5.0) < 1e-9, R.AGGR_MIN_LEV
    assert R.min_lev_of("aggr") == R.AGGR_MIN_LEV
    assert R.min_lev_of("optimal") is None and R.min_lev_of("safe") is None
    t0 = T0
    recs = [_rec(t0, hold_h=5.0, sym="LOWUSDT", lev=1.5),
            _rec(t0 + 60, hold_h=5.0, sym="MIDUSDT", lev=3.9),
            _rec(t0 + 120, hold_h=5.0, sym="HIUSDT", lev=4.0),
            _rec(t0 + 180, hold_h=5.0, sym="TOPUSDT", lev=8.0)]
    rows, cells, one, _live = P.build_rows({"optimal": recs, "aggr": recs},
                                    now=t0 + 10 * H, log=lambda *_: None)
    assert one["optimal"]["gate_dropped"] == 0, one["optimal"]
    assert one["aggr"]["gate_dropped"] == 2, one["aggr"]
    assert one["aggr"]["kept"] == 2, one["aggr"]
    syms = {k: {r["sym"] for r in rows if r["ruler"] == k and r["dep"] == 1000}
            for k in ("optimal", "aggr")}
    assert syms["aggr"] == {"HIUSDT", "TOPUSDT"}, syms
    assert syms["aggr"] < syms["optimal"], syms
    # (2) порядок: гейт до правила одной на имя
    pair = [_rec(t0, hold_h=5.0, sym="AAAUSDT", lev=1.0),
            _rec(t0 + 60, hold_h=5.0, sym="AAAUSDT", lev=8.0)]
    rows2, _c2, one2, _l2 = P.build_rows({"optimal": pair, "aggr": pair},
                                    now=t0 + 10 * H, log=lambda *_: None)
    # формат размера — сложный процент: у сестры тот же состав, строки свои
    cz = R.DEFAULT_SIZING
    opt = [r for r in rows2 if r["ruler"] == "optimal" and r["dep"] == 1000
           and R.sizing_of(r) == cz]
    agg = [r for r in rows2 if r["ruler"] == "aggr" and r["dep"] == 1000
           and R.sizing_of(r) == cz]
    assert len(opt) == 1 and opt[0]["lev"] == 1.0, opt
    assert len(agg) == 1 and agg[0]["lev"] == 8.0, agg
    assert one2["optimal"]["skipped_repeats"] == 1, one2
    assert one2["aggr"]["skipped_repeats"] == 0, one2
    print(f"ok  гейт: плечо ≥ {R.AGGR_MIN_LEV:g}× (пол биржи при билете "
          "$5), стоит до правила одной на имя")


def test_declared_peak_is_checked_against_the_measured_one():
    """Объявленный пик обязан быть не ниже измеренного, иначе крик.

    Из объявленного пика считается билет. Окажись он ниже настоящего —
    билет велик, и книга берёт не все свои решения, а первые по очереди
    за кассой: отказ меняет и СОСТАВ. Молчать об этом нельзя.
    """
    t0 = T0
    recs = [_rec(t0 + i * 60, hold_h=5.0, sym=f"S{i}USDT", lev=4.0 + i)
            for i in range(6)]
    _rows, _cells, one, _live = P.build_rows({"aggr": recs}, now=t0 + 10 * H,
                                      log=lambda *_: None)
    assert one["aggr"]["peak_names"] == 6, one["aggr"]
    assert one["aggr"]["peak_declared"] == R.peak_of("aggr")
    assert one["aggr"]["peak_over"] is False, one["aggr"]
    assert one["aggr"]["floor"] == R.floor_of("aggr")
    assert one["aggr"]["lev_median"] is not None
    # тот же расклад, но объявленный пик занижен — обязан кричать
    loud = {"aggr": dict(one["aggr"], peak_names=999, peak_over=True)}
    txt = P.report({"books": {}, "one_name": loud})
    # маркер ячейки, а не слова заголовка: заголовок про «не ниже
    # измеренного» стоит в отчёте всегда и проверял бы сам себя
    assert "⚠ ниже измеренного" in txt, txt[-1500:]
    txt = P.report({"books": {}, "one_name": one})
    assert "⚠ ниже измеренного" not in txt, txt[-1500:]
    assert "свой пик позиций" in txt and "| 6 | " in txt, txt[-1200:]
    print(f"ok  пик: измеренный 6 против объявленного "
          f"{R.peak_of('aggr')}, занижение кричит")


def test_legacy_row_reads_as_the_ruler_it_was_written_with():
    """Строка без поля `ruler` писана глубиной — и обязана попасть к ней.

    Не «в безопасную» и не в никуда: журнал write-ahead, переписать
    прошлое нечем, поэтому умолчание доказуемо и закреплено числом.
    """
    t0 = T0
    legacy = {"dep": 1000, "at": t0, "exit_ts": t0 + H, "sym": "A",
              "usd": 7.0, "written_at": t0 + 3600, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"]}
    assert R.ruler_of(legacy) == "optimal", R.ruler_of(legacy)
    with tempfile.TemporaryDirectory() as td:
        jp = os.path.join(td, "j.jsonl")
        with open(jp, "w", encoding="utf-8") as f:
            f.write(json.dumps(legacy) + "\n")
        s = P.summarize(jp)
        assert s["books"][P._cell("optimal", 1000)]["forward"]["usd"] == 7.0
        assert s["books"][P._cell("safe", 1000)]["forward"] is None
    print("ok  прежняя строка: читается оптимальной, в безопасную не течёт")


def test_cash_refusals_reach_the_report_and_survive_restat():
    """Отказы кассы — прямой ответ «что покупает депозит», и их нельзя
    терять пересборкой свода: `--restat` ничего не считает, но и не
    вправе выбрасывать числа счётного прогона. Тот же класс, что «урезать
    можно то, что отдаёшь, но не то, на чём считаешь».
    """
    st = {"n": 5, "names": 5, "days": 5, "usd": 3.0, "final": 0.003,
          "max_dd": -0.01, "day_median": 0.0, "day_worst": -0.002,
          "day_green": 0.6, "bite": 2.0, "top_sym": "AAAUSDT",
          "usd_wo_top": 2.0, "usd_wo_top3d": -1.0}
    base = {"books": {P._cell(rk, 1000): {
        "deposit": 1000, "ruler": rk, "slots": 40, "ticket": R.TICKET,
        "forward": None, "restored": st, "n_forward": 0, "n_restored": 5}
        for rk in R.RULER_ORDER}}
    # без счётного прогона таблицы нет, и сказано ПОЧЕМУ
    txt0 = P.report(dict(base))
    assert "Что связывает депозит" in txt0
    assert "пересборкой свода" in txt0, txt0[-700:]
    assert "нет кассы" not in txt0
    # со счётным прогоном — числа по каждой книге
    s = dict(base, computed_at="2026-09-04 12:00", cells={
        P._cell(rk, 1000): {"slots": 40, "taken": 594, "no_cash": 1689,
                            "too_small": 0} for rk in R.RULER_ORDER})
    txt = P.report(s)
    assert "| 594 | 1689 |" in txt, [l for l in txt.split("\n")
                                     if "594" in l]
    assert "2026-09-04 12:00" in txt

    # И ГЛАВНОЕ — дорога, а не только формула: `--restat` гоняется
    # настоящим `main`. Первая версия этой проверки звала один `report`
    # и потому прошла, когда переноса в `main` не было вовсе, — тест,
    # чьё имя обещает больше, чем он исполняет, хуже отсутствующего.
    import runpy
    jp, ap = R.JOURNAL, R.ARTIFACT
    with tempfile.TemporaryDirectory() as td:
        try:
            R.JOURNAL = os.path.join(td, "j.jsonl")
            R.ARTIFACT = os.path.join(td, "a.json")
            P.R.OUT = td
            t0 = T0
            with open(R.JOURNAL, "w", encoding="utf-8") as f:
                f.write(json.dumps({
                    "dep": 1000, "ruler": R.DEFAULT_RULER, "at": t0,
                    "exit_ts": t0 + 3600, "sym": "AAAUSDT", "usd": 2.0,
                    "written_at": t0 + 600, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"]}) + "\n")
            with open(R.ARTIFACT, "w", encoding="utf-8") as f:
                json.dump({"cells": {P._cell(R.DEFAULT_RULER, 1000): {
                    "slots": 40, "taken": 594, "no_cash": 1689,
                    "too_small": 0}}, "positions": 8677,
                    "computed_at": "2026-09-04 12:00"}, f)
            sys.argv = ["run_paper.py", "--restat", "--no-publish"]
            P.main()
            with open(R.ARTIFACT, encoding="utf-8") as f:
                got = json.load(f)
            assert (got.get("cells") or {}), "пересборка потеряла отказы"
            assert got.get("positions") == 8677, got.get("positions")
            assert got.get("computed_at") == "2026-09-04 12:00", got
            with open(os.path.join(td, "DCA-paper.md"), encoding="utf-8") as f:
                md = f.read()
            assert "| 594 | 1689 |" in md, md[-900:]
        finally:
            R.JOURNAL, R.ARTIFACT, P.R.OUT = jp, ap, os.path.dirname(ap)
    print("ok  отказы кассы: пересборка их не теряет (проверено main)")


def _cache_run(cache_seed, legs, td):
    """Настоящий `main` с подставным дорогим проходом.

    Возвращает список решений, которые прогон отправил считать заново.
    Ровно эта дорога и есть предмет: правило можно проверить прямым
    вызовом, а вот доехало ли оно до прогона — только прогоном (урок
    «дорогу до показа проверять отдельно от величины»).
    """
    seen = {}

    def fake_legs(limit=None, log=print, side=None):
        return [g for g in legs
                if side is None or (g.get("side") or "long") == side]

    def fake_collect(rulers=None, legs=None, only=None, **kw):
        # источник баров запоминается: правило хвоста можно проверить
        # прямым вызовом, а доехало ли оно до ядра — только прогоном
        seen["src"] = kw.get("src")
        seen["only"] = [(str(x[0]), round(float(x[1]), 3))
                        for x in (only or [])]
        recs = {tuple(pr): [] for pr in (rulers or [])}
        want = set(seen["only"])
        for g in (legs or []):
            k = (str(g["sym"]), round(float(g["at"]), 3))
            if only is not None and k not in want:
                continue
            for pr in recs:
                recs[pr].append(_rec(g["at"], sym=g["sym"],
                                     state=g.get("state", "closed")))
        return {"recs": recs, "positions": len(want), "skipped": 0,
                "window": D6.window(legs or []), "data_end": 0.0,
                "states": {}}

    gl, cr = D6.gated_legs, D6.collect_recs
    jp, ap, ot = R.JOURNAL, R.ARTIFACT, R.OUT
    try:
        D6.gated_legs, D6.collect_recs = fake_legs, fake_collect
        R.JOURNAL = os.path.join(td, "j.jsonl")
        R.ARTIFACT = os.path.join(td, "a.json")
        R.OUT = P.R.OUT = td
        if cache_seed is not None:
            P.write_cache(cache_seed)
        sys.argv = ["run_paper.py", "--no-publish"]
        P.main()
    finally:
        D6.gated_legs, D6.collect_recs = gl, cr
        R.JOURNAL, R.ARTIFACT, R.OUT = jp, ap, ot
        P.R.OUT = ot
    # То, чем прогон кормил ядро, остаётся видимым отдельно: список
    # пересчитанных решений — ответ на свой вопрос, а источник баров —
    # на другой, и мешать их в одном значении незачем.
    global LAST_RUN
    LAST_RUN = seen
    return seen.get("only", [])


def test_journal_path_is_resolved_at_call_time():
    """Прогон с подменённым журналом не смеет писать в НАСТОЯЩИЙ.

    Журнал книги — единственное здесь невосстановимое: счёт есть чистая
    функция от него, и подставная строка в нём навсегда становится
    частью записи. Путь, замёрзший значением по умолчанию на импорте,
    ровно это и делал — первый прогон проверки кэша положил в живую
    запись девять выдуманных решений.
    """
    real = R.JOURNAL
    with tempfile.TemporaryDirectory() as td:
        mine = os.path.join(td, "j.jsonl")
        t0 = T0
        rows = [{"dep": 1000, "ruler": R.DEFAULT_RULER, "at": t0,
                 "exit_ts": t0 + 3600, "sym": "AAAUSDT", "usd": 1.0,
                 "written_at": t0 + 60, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"]}]
        before = (os.path.getsize(real) if os.path.exists(real) else None)
        try:
            R.JOURNAL = mine
            P.append_journal(rows, log=lambda *a: None)
        finally:
            R.JOURNAL = real
        shard = R.shard_of(mine, t0)
        assert os.path.exists(shard), "запись ушла мимо подменённого журнала"
        got, _bad = R.read_journal(mine)
        assert [r["sym"] for r in got] == ["AAAUSDT"], got
        after = (os.path.getsize(real) if os.path.exists(real) else None)
        assert after == before, "настоящий журнал книги тронут прогоном"
    print("ok  журнал: путь берётся в момент вызова, живая запись цела")


def test_cache_replays_new_and_open_but_not_closed():
    """Кэш реплея законен ровно для ЗАКРЫТЫХ позиций.

    Прошлые бары не меняются, значит исход закрытой окончателен и считать
    его каждый час незачем. Открытая — наоборот: её отметка меняется
    вместе с ценой, и переиспользовать вчерашнюю значило бы показать
    деньги, которых сейчас нет.
    """
    t0 = T0
    pairs = []
    for k in R.RULER_ORDER:
        if P.RULERS[k] not in pairs:
            pairs.append(P.RULERS[k])
    legs = [{"sym": "AAAUSDT", "at": float(t0)},
            {"sym": "BBBUSDT", "at": float(t0 + 3600), "state": "open"}]
    with tempfile.TemporaryDirectory() as td:
        # первый прогон: кэша нет — считается всё
        first = _cache_run(None, legs, td)
        assert sorted(first) == [("AAAUSDT", float(t0)),
                                 ("BBBUSDT", float(t0 + 3600))], first
        # кэш после него уже на диске; добавилось новое решение
        legs2 = legs + [{"sym": "CCCUSDT", "at": float(t0 + 7200)}]
        second = _cache_run(None, legs2, td)
        got = sorted(second)
        assert ("AAAUSDT", float(t0)) not in got, \
            f"закрытая позиция пересчитана заново: {got}"
        assert got == [("BBBUSDT", float(t0 + 3600)),
                       ("CCCUSDT", float(t0 + 7200))], got
        # и прямой вызов правила — на кэше, оставшемся ПОСЛЕ второго
        # прогона: там CCC уже закрыта (её только что посчитали), значит
        # заново нужна одна открытая BBB. Читается тот самый файл, что
        # написал прогон, — роундтрип кэша проверяется вместе с правилом.
        cache, why = P.read_cache(os.path.join(td, "recs.jsonl"))
        assert why is None, why
        assert cache[(tuple(pairs[0]), "CCCUSDT",
                      float(t0 + 7200))]["state"] == "closed"
        need = P.needs_replay(cache, legs2, pairs)
        assert {g["sym"] for g in need} == {"BBBUSDT"}, need
    print("ok  кэш: закрытые не пересчитываются, открытые и новые — да")


def test_cache_of_other_rules_is_refused_out_loud():
    """Кэш чужих правил не чинится молча.

    Смени геометрию — и записи кэша описывают ДРУГУЮ книгу. Подпись
    сверяется, расхождение называется словами и гонит полный пересчёт;
    молчаливое переиспользование выдало бы старую книгу за новую.
    """
    t0 = T0
    legs = [{"sym": "AAAUSDT", "at": float(t0)},
            {"sym": "BBBUSDT", "at": float(t0 + 3600)}]
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "recs.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps({"sig": {"edge": -1}}) + "\n")
            for g in legs:
                for pr in {P.RULERS[k] for k in R.RULER_ORDER}:
                    r = dict(_rec(g["at"], sym=g["sym"]),
                             pair=list(pr), sym=g["sym"], at=g["at"])
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
        cache, why = P.read_cache(path)
        assert cache == {} and why == "правила реплея изменились", (cache, why)
        # без подписи вовсе — тоже отказ, а не «пустой кэш»
        with open(path + ".nosig", "w", encoding="utf-8") as f:
            f.write("\n")
        _c2, why2 = P.read_cache(path + ".nosig")
        assert why2 == "кэш без подписи правил", why2
        # и дорога: прогон считает ВСЁ заново
        only = _cache_run(None, legs, td)
        assert sorted(only) == [("AAAUSDT", float(t0)),
                                ("BBBUSDT", float(t0 + 3600))], only
    print("ok  кэш чужих правил: отказ назван словами, пересчёт полный")


def test_rules_change_starts_a_fresh_record():
    """Смена правил (билета) начинает запись заново, а не дописывает.

    Решение, писанное ДРУГИМ билетом, той же строкой не является: без
    версии в ключе дедупа книга новых правил осталась бы пустой навсегда
    — прогон считал бы её записанной и не дописывал ни строки.
    """
    t0 = T0
    was = {"dep": 1000, "ruler": R.DEFAULT_RULER, "at": t0,
           "exit_ts": t0 + 3600, "sym": "AAAUSDT", "usd": 5.0,
           "margin": 25.0, "written_at": t0 + 600, "rules": R.RULES - 1,
           "book_rules": R.FAMILY_RULES["sit"]}
    now = dict(was)
    now["rules"] = R.RULES
    now["margin"] = 145.0
    now["usd"] = 29.0
    with tempfile.TemporaryDirectory() as td:
        jp = os.path.join(td, "j.jsonl")
        with open(jp, "w", encoding="utf-8") as f:
            f.write(json.dumps(was) + "\n")
        a = P.append_journal([now], jp, log=lambda *_: None)
        assert a["added"] == 1, a
        s = P.summarize(jp)
        b = s["books"][P._cell(R.DEFAULT_RULER, 1000)]
        # видна ТОЛЬКО запись действующих правил, и это её числа
        assert b["forward"]["n"] == 1, b["forward"]
        assert b["forward"]["usd"] == 29.0, b["forward"]
    print("ok  смена правил: запись начата заново, прежняя не считается")


def test_open_dd_forward_is_the_window_not_the_whole_book():
    """Просадка открытых у среза «вперёд» — по часам с начала записи.

    Вопрос владельца 2026-10-01: у «без бэктеста» стоял прочерк. Число
    группы — минимум почасового ряда кассы по часам с первого решения,
    записанного вперёд; худший час книги ДО этой границы в срез не
    идёт. Книга без группы «вперёд» поля не получает — прочерк, не ноль.
    """
    t0 = T0 - T0 % H
    key = P._cell(R.DEFAULT_RULER, 1000)
    key2 = P._cell(R.DEFAULT_RULER, 10000)
    s = {"cells": {key: {"open_dd": -50.0, "open_dd_share": -0.05,
                         "open_hours": [[t0, -50.0], [t0 + H, -10.0],
                                        [t0 + 2 * H, -30.0]]},
                   key2: {"open_dd": -7.0, "open_dd_share": -0.0007,
                          "open_hours": [[t0, -7.0]]}},
         "books": {key: {"deposit": 1000, "all": {}, "forward": {},
                         # первое решение вперёд — внутри часа t0+H
                         "forward_since": float(t0 + H + 600)},
                   key2: {"deposit": 10000, "all": {}, "forward": {},
                          "forward_since": None}}}
    P.attach_open_dd(s)
    a, f = s["books"][key]["all"], s["books"][key]["forward"]
    assert a["open_dd"] == -50.0 and a["open_dd_share"] == -0.05, a
    # окно вперёд: часы t0+H и t0+2H → худший −30, а не −50 всей книги
    assert f["open_dd"] == -30.0, f
    assert abs(f["open_dd_share"] + 0.03) < 1e-12, f
    assert f["open_dd_since"] == float(t0 + H + 600), f
    b2 = s["books"][key2]
    assert b2["all"]["open_dd"] == -7.0, b2
    assert "open_dd" not in b2["forward"], b2["forward"]
    # ряд без минусов после границы — ноль: «под воду не уходили»
    s3 = {"cells": {key: {"open_dd": -50.0, "open_dd_share": -0.05,
                          "open_hours": [[t0, -50.0]]}},
          "books": {key: {"deposit": 1000, "all": {}, "forward": {},
                          "forward_since": float(t0 + H)}}}
    P.attach_open_dd(s3)
    assert s3["books"][key]["forward"]["open_dd"] == 0.0, s3["books"][key]
    print("ok  просадка открытых «вперёд» считается по окну часов")


def _control_open_dd_forward_copies_the_whole_book():
    """Свод, отдающий срезу число всей книги, — то, от чего защищаемся."""
    orig = P.attach_open_dd

    def fake(s):
        orig(s)
        for k, c in s["cells"].items():
            fw = s["books"][k].get("forward")
            if isinstance(fw, dict) and "open_dd" in fw:
                fw["open_dd"] = c["open_dd"]
    P.attach_open_dd = fake
    try:
        try:
            test_open_dd_forward_is_the_window_not_the_whole_book()
        except AssertionError:
            return True
        return False
    finally:
        P.attach_open_dd = orig


def _control_no_split():
    """Свод, складывающий наблюдение с пересчётом, — то, ради чего split."""
    orig = R.split_rows
    R.split_rows = lambda rows, hours=R.AHEAD_H: (list(rows), [])
    try:
        try:
            test_backtest_and_live_share_one_curve_and_stay_labelled()
        except AssertionError:
            return True
        return False
    finally:
        R.split_rows = orig


def _control_ticket_below_floor():
    """Билет ниже пола биржи — часть сигналов физически неисполнима."""
    orig = R.TICKET
    R.TICKET = 10.0
    try:
        try:
            test_ticket_clears_the_exchange_floor()
        except AssertionError:
            return True
        return False
    finally:
        R.TICKET = orig


def _control_one_per_name_off():
    """Без правила биржи повтор по имени попадает в книгу."""
    orig = R.ONE_PER_NAME
    R.ONE_PER_NAME = False
    try:
        try:
            test_one_per_name_applied_before_cash()
        except AssertionError:
            return True
        return False
    finally:
        R.ONE_PER_NAME = orig


def _control_journal_overwrites():
    """Журнал, переписывающий строку, позволяет подвинуть момент записи."""
    orig = P.append_journal

    def rewrite(rows, path=R.JOURNAL, log=print):
        with open(path, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        return {"had": 0, "added": len(rows), "bad": 0}
    P.append_journal = rewrite
    try:
        try:
            test_journal_appends_only_new()
        except AssertionError:
            return True
        return False
    finally:
        P.append_journal = orig



def _control_day_concentration_by_one_day():
    """Контроль: вычесть ОДИН лучший день вместо трёх — проверка обязана пасть."""
    src = P._stats

    def broken(rows, deposit):
        st = src(rows, deposit)
        if st and st.get("usd_wo_top3d") is not None:
            day = {}
            for r in rows:
                d = time.strftime("%Y-%m-%d", time.gmtime(float(r["exit_ts"])))
                day[d] = day.get(d, 0.0) + float(r["usd"])
            st["usd_wo_top3d"] = round(sum(day.values()) - max(day.values()), 2)
        return st

    P._stats = broken
    try:
        try:
            test_day_concentration_is_measured_and_not_faked()
        except AssertionError:
            return True
        return False
    finally:
        P._stats = src


def _control_dedup_without_ruler():
    """Контроль: дедуп без линейки — вторая книга не пишется вовсе."""
    orig = R.ruler_of
    R.ruler_of = lambda row: "optimal"          # линейку «не видим»
    try:
        try:
            test_two_rulers_are_two_books_and_optimal_is_untouched()
        except AssertionError:
            return True
        return False
    finally:
        R.ruler_of = orig


def _control_legacy_reads_as_safe():
    """Контроль: прежняя строка объявлена безопасной — книга подменена."""
    orig = R.DEFAULT_RULER
    R.DEFAULT_RULER = "safe"
    try:
        try:
            test_legacy_row_reads_as_the_ruler_it_was_written_with()
        except AssertionError:
            return True
        return False
    finally:
        R.DEFAULT_RULER = orig


def _control_restat_drops_the_counts():
    """Контроль: пересборка молча выбрасывает числа счётного прогона."""
    orig = P.report

    def blind(s):
        return orig({k: v for k, v in s.items() if k != "cells"})

    P.report = blind
    try:
        try:
            test_cash_refusals_reach_the_report_and_survive_restat()
        except AssertionError:
            return True
        return False
    finally:
        P.report = orig


def _control_dedup_without_rules_version():
    """Контроль: дедуп БЕЗ версии правил — прежнее поведение дословно.

    Здесь пять строк повторяют код до правки намеренно: контроль обязан
    воспроизводить именно ту дорогу, которую правка закрыла.
    """
    orig = P.append_journal

    def blind(rows, path=R.JOURNAL, log=print):
        was, _ = R.read_journal(path)
        seen = {(R.ruler_of(r), r.get("dep"), P._key(r)) for r in was}
        fresh = [r for r in rows
                 if (R.ruler_of(r), r["dep"], P._key(r)) not in seen]
        if fresh:
            with open(path, "a", encoding="utf-8") as f:
                for r in fresh:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return {"had": len(was), "added": len(fresh), "bad": 0}

    P.append_journal = blind
    try:
        try:
            test_rules_change_starts_a_fresh_record()
        except AssertionError:
            return True
        return False
    finally:
        P.append_journal = orig


def _control_contracts_are_money_not_coins():
    """Контроль: контракты посчитаны ДЕНЬГАМИ рунга, а не монетами.

    Ровно та ошибка единиц, которую эта правка и чинит на графике
    («0.25 $» вместо «6.25 $» в подсказке долива): доля нотионала без
    деления на цену выглядит числом и им не является. Тождество с
    симуляцией обязано упасть.
    """
    orig = R.avg_walk

    def money(fills, entry=None, notional=None):
        out = orig(fills, entry)
        if notional:
            q = 0.0
            for x in out:
                x["dq"] = x["w"] * float(notional)      # деньги, не монеты
                q += x["dq"]
                x["qty"] = q
        return out

    R.avg_walk = money
    try:
        try:
            test_contracts_walk_matches_the_simulation()
        except AssertionError:
            return True
        return False
    finally:
        R.avg_walk = orig


def _control_walk_ignores_side():
    """Контроль: ступени цели считаются без стороны (длинная геометрия).

    Ровно прежнее поведение `avg_walk`: у шорта цель вставала бы НАД
    средней. Проверка ступеней обязана упасть.
    """
    orig = R.avg_walk

    def longonly(fills, entry=None, notional=None, take_frac=None,
                 side="long"):
        return orig(fills, entry, notional, take_frac)   # сторона потеряна

    R.avg_walk = longonly
    try:
        try:
            test_take_steps_follow_the_floating_average()
        except AssertionError:
            return True
        return False
    finally:
        R.avg_walk = orig


def _control_row_side_ignores_book():
    """Контроль: сторона артефактной записи берётся умолчанием `ruler_of`,
    а не переданной книгой — короткая книга читалась бы длинной."""
    orig = R.row_side

    def noruler(row, ruler=None):
        return orig(row)

    R.row_side = noruler
    try:
        try:
            test_row_side_is_the_record_then_the_book()
        except AssertionError:
            return True
        return False
    finally:
        R.row_side = orig


def _control_gate_is_gone():
    """Гейта нет вовсе: третий режим молча становится копией второй книги.

    Порядок «гейт до правила одной на имя» этим контролем не проверяется —
    он живёт в самом `build_rows`, и подделать его изнутри процесса
    нечем; он проверяется порчей исходника (копия в scratchpad, возврат
    копией), как остальные правки такого рода.
    """
    orig = R.min_lev_of
    R.min_lev_of = lambda k: None
    try:
        try:
            test_aggressive_gate_takes_only_levered_entries()
        except AssertionError:
            return True
        return False
    finally:
        R.min_lev_of = orig


def _control_gate_on_every_ruler():
    """Порог назначен всем режимам: книга без поля теряет свои входы."""
    orig = R.min_lev_of
    R.min_lev_of = lambda k: R.AGGR_MIN_LEV
    try:
        try:
            test_aggressive_gate_takes_only_levered_entries()
        except AssertionError:
            return True
        return False
    finally:
        R.min_lev_of = orig


def test_shape_counts_positions_not_days():
    """Доля прибыльных СДЕЛОК и среднее время в сделке — свои меры.

    Доля зелёных ДНЕЙ на вопрос «сколько сделок в плюс» не отвечает:
    знаменатели разные, и один день может нести и прибыль, и убыток.
    Числа закреплены ЛИТЕРАЛОМ: посчитанные формулой от тех же строк,
    они прошли бы и на сломанной реализации.
    """
    D = 86400
    t0 = 1_767_225_600
    # три сделки одного дня: две в плюс, одна в минус — день зелёный,
    # а доля прибыльных сделок 2/3
    rows = [{"dep": 1000, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"], "sym": "AUSDT",
             "at": t0, "exit_ts": t0 + 3600 * 2, "usd": 5.0,
             "written_at": t0 + 3600 * 3, "lev": 1.0, "margin": 25.0,
             "pnl_frac": 0.2, "exit": "тейк"},
            {"dep": 1000, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"], "sym": "BUSDT",
             "at": t0, "exit_ts": t0 + 3600 * 4, "usd": 3.0,
             "written_at": t0 + 3600 * 5, "lev": 1.0, "margin": 25.0,
             "pnl_frac": 0.12, "exit": "тейк"},
            {"dep": 1000, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"], "sym": "CUSDT",
             "at": t0, "exit_ts": t0 + 3600 * 6, "usd": -2.0,
             "written_at": t0 + 3600 * 7, "lev": 1.0, "margin": 25.0,
             "pnl_frac": -0.08, "exit": "стоп"},
            # второй день, ДВЕ убыточные сделки по 12 часов: доли
            # нарочно РАЗНЫЕ (0.4 против 0.5) — совпади они, подмена
            # одной меры другой прошла бы мимо проверки
            {"dep": 1000, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"], "sym": "DUSDT",
             "at": t0 + D, "exit_ts": t0 + D + 3600 * 12, "usd": -1.0,
             "written_at": t0 + D + 3600 * 13, "lev": 1.0, "margin": 25.0,
             "pnl_frac": -0.04, "exit": "стоп"},
            {"dep": 1000, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"], "sym": "EUSDT",
             "at": t0 + D, "exit_ts": t0 + D + 3600 * 12, "usd": -1.0,
             "written_at": t0 + D + 3600 * 13, "lev": 1.0, "margin": 25.0,
             "pnl_frac": -0.04, "exit": "стоп"}]
    st = P._stats(rows, 1000.0)
    assert st["win"] == 0.4, st["win"]                 # 2 из 5
    assert st["day_green"] == 0.5, st["day_green"]     # 1 день из 2
    # (2 + 4 + 6 + 12 + 12) / 5 = 7.2 ч от первого рунга до выхода
    assert st["hold_h"] == 7.2, st["hold_h"]
    assert st["hold_med_h"] == 6.0, st["hold_med_h"]
    print("ok  форма: прибыльных сделок %.2f при зелёных днях %.2f, "
          "в сделке %.1f ч" % (st["win"], st["day_green"], st["hold_h"]))


def test_worst_open_is_measured_and_missing_is_not_zero():
    """Худшая ОТКРЫТАЯ позиция считается сервером, а пустое — прочерк.

    Отметка открытой позиции не есть исход, поэтому «худшая» здесь
    значит «просевшая глубже всех сейчас». Позиция без отметки в
    сравнение не идёт вовсе: неизмеренное не есть ноль, и вернуть ей
    ноль значило бы объявить её ровной.
    """
    ps = [{"sym": "AUSDT", "mark_frac": -0.02, "mark_usd": -0.5},
          {"sym": "BUSDT", "mark_frac": -0.31, "mark_usd": -7.75},
          {"sym": "CUSDT", "mark_frac": 0.04, "mark_usd": 1.0}]
    st = R.open_stats(ps)
    assert st["worst_sym"] == "BUSDT", st
    assert abs(st["worst_frac"] + 0.31) < 1e-9, st
    assert abs(st["worst_usd"] + 7.75) < 1e-9, st
    # ни числа открытых, ни их отметки здесь НЕ пересчитывается: их
    # считает сам прогон и кладёт в артефакт, а второй счёт разошёлся бы
    assert "mark_usd" not in st and "n" not in st, sorted(st)
    empty = R.open_stats([{"sym": "DUSDT"}])
    assert empty["worst_frac"] is None and empty["worst_sym"] is None, empty
    assert R.open_stats([])["worst_frac"] is None
    print("ok  открытые: глубже всех %s (%.2f %%), без отметки — прочерк"
          % (st["worst_sym"], st["worst_frac"] * 100))


def test_journal_rotates_by_day_and_reader_takes_every_part():
    """Ротация: запись идёт в СУТОЧНЫЙ файл по метке решения, а чтение
    берёт все куски и снимает перекрытие.

    Ротация заведена не ради порядка. Журнал одним файлом вырос до
    11 МБ, упёрся в защиту от опасного коммита (5 МБ) и заморозил ВЕСЬ
    канал публикации на шестнадцать часов: ни логов заданий, ни ночного
    отчёта турнира не доехало. Значит проверять надо три вещи — куда
    легла строка, читается ли старый цельный файл наравне с кусками, и
    не удваивается ли решение, лежащее в обоих.
    """
    td = tempfile.mkdtemp()
    jp = os.path.join(td, "journal.jsonl")
    d1 = 1_788_000_000          # 2026-08-29 UTC
    d2 = d1 + 86400 * 2

    def row(at, sym):
        return {"dep": 1000, "at": at, "exit_ts": at + 3600, "sym": sym,
                "usd": 1.0, "written_at": at + 600, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"],
                "ruler": "safe", "lev": 2.0, "margin": 25.0,
                "pnl_frac": 0.04, "exit": "тейк", "entry_px": 2.0,
                "exit_px": 2.1, "avg": 2.0, "depth": 1,
                "fills": [[at, 2.0, 0.25]]}

    a1, a2 = row(d1, "AAAUSDT"), row(d2, "BBBUSDT")
    P.append_journal([a1, a2], jp, log=lambda *_: None)
    # Строка легла в файл СВОИХ суток, а не сегодняшних: пересчёт по
    # прошлому обязан лежать своей датой, иначе запись датируется
    # моментом счёта.
    s1, s2 = R.shard_of(jp, d1), R.shard_of(jp, d2)
    assert s1.endswith("journal-2026-08-29.jsonl"), s1
    assert s1 != s2 and os.path.exists(s1) and os.path.exists(s2), (s1, s2)
    assert not os.path.exists(jp), "цельный файл снова растёт записью"

    # Старый цельный файл — ЗАПИСЬ, и читается наравне с кусками.
    old = row(d1 - 86400, "OLDUSDT")
    with open(jp, "w", encoding="utf-8") as f:
        f.write(json.dumps(old, ensure_ascii=False) + "\n")
    st = {}
    rows, bad = R.read_journal(jp, stats=st)
    assert sorted(r["sym"] for r in rows) == ["AAAUSDT", "BBBUSDT",
                                              "OLDUSDT"], rows
    assert not bad and st.get("parts") == 3, (bad, st)

    # Перекрытие: то же решение лежит и в старом файле, и в куске —
    # считать его дважды значило бы удвоить сделку в счёте.
    with open(jp, "a", encoding="utf-8") as f:
        f.write(json.dumps(a1, ensure_ascii=False) + "\n")
    st2 = {}
    rows2, _ = R.read_journal(jp, stats=st2)
    assert len(rows2) == 3, rows2
    assert st2.get("dups") == 1, st2

    # Разрезка цельного файла: числа книги от неё не меняются, а
    # оригинал остаётся на месте — удаление записи есть отдельное
    # решение владельца, а не побочный эффект правки.
    res = SPL.split(jp, log=lambda *_: None)
    rows3, _ = R.read_journal(jp)
    assert len(rows3) == 3, rows3
    assert os.path.exists(jp), "разрезка удалила оригинал"
    assert res["read"] == 2, res
    print("ok  журнал: суточные куски, старый файл читается, "
          f"перекрытие снято ({st2['dups']})")


def _wd_block(src, marker):
    """Блок сторожа от своего заголовка до СЛЕДУЮЩЕГО заголовка «# --- »,
    в каком бы порядке блоки ни стояли (15.10: короткие книги переехали
    выше длинных, и срез «от длинных до коротких» стал пустым)."""
    a = src.index(marker)
    b = src.find("\n# --- ", a + len(marker))
    return src[a:] if b < 0 else src[a:b + 1]


def test_watchdog_runs_the_book_hourly_and_asks_when_it_last_counted():
    """Сторож ведёт книгу САМ, и вопрос он задаёт правильный.

    Владелец 2026-09-04 велел запустить книги «в live». Показ это делал
    с того же дня, а прогон оставался ручным заданием очереди — то есть
    книга шла только когда её толкали, и открытые позиции не считались
    сутками.

    Проверяется НАСТОЯЩИЙ блок `tools/watchdog_book.sh` с заглушками,
    а не пересказ его логики. Главный случай — последний: `--restat`
    переписывает артефакт, СОХРАНЯЯ `computed_at`, поэтому свежий файл
    со старой меткой обязан читаться как «давно не считали». Возьми
    сторож mtime — и одна диагностическая пересборка глушила бы книгу
    на час, а цепочка их — навсегда.
    """
    wd = os.path.join(HERE, os.pardir, os.pardir, "tools",
                      "watchdog_book.sh")
    src = open(os.path.abspath(wd), encoding="utf-8").read()
    # Граница — начало СЛЕДУЮЩЕГО блока сторожа: срез до очереди заданий
    # тащил бы чужие прогоны в проверку длинных (первый прогон так и упал).
    block = _wd_block(src, "# --- бумажные DCA-книги")
    # каденция длинных — 5 минут (14.10): 2 минуты назад — свежо
    return _run_watchdog_cases(block, fresh_age=120)


def test_retired_books_stop_trading_but_keep_their_record():
    """Снятая книга не торгует и не показывается, но её ЗАПИСЬ цела.

    Кусается: свод живых книг снятую не содержит, свод со снятыми —
    содержит вместе с деньгами; удаление записи вместо снятия убило бы
    доказательство отрицательного результата (D9, D10 по зеркалам).
    """
    assert R.retired("optimal_s") and not R.retired("optimal")
    assert not R.retired("optimal_h"), "новое семейство снятым не бывает"
    live = R.order_of("sit")
    assert "optimal_s" not in live and "optimal" in live, live
    assert "optimal_s" in R.order_of("sit", with_retired=True)
    t0 = T0
    rows = [{"dep": 1000, "ruler": rk, "at": t0 + i * H,
             "exit_ts": t0 + i * H + 3600.0, "sym": f"S{i}USDT",
             "side": R.side_of(rk), "lev": 2.0, "margin": 25.0,
             "pnl_frac": 0.04, "usd": 1.0, "exit": "тейк",
             "written_at": t0 + i * H + 600, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"]}
            for i, rk in enumerate(("optimal", "optimal_s"))]
    with tempfile.TemporaryDirectory() as td:
        jp = os.path.join(td, "j.jsonl")
        with open(jp, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        s_live = P.summarize(jp, keys=R.order_of("sit"))
        s_all = P.summarize(jp, keys=R.order_of("sit", with_retired=True))
        assert "optimal_s:1000" not in s_live["books"], list(s_live["books"])
        b = s_all["books"]["optimal_s:1000"]
        assert (b["all"] or {}).get("usd") == 1.0, b["all"]
    print("ok  снятая книга ушла из живого свода, а её запись читается "
          "полностью: деньги на месте")


def test_replay_signature_ignores_books_that_do_not_replay():
    """Подпись кэша реплея описывает то, что реплей СЧИТАЕТ.

    Кусается в обе стороны: книга общего счёта (она ничего не считает по
    барам — берёт готовые исходы обеих книг) подпись менять НЕ должна, а
    книга, которая реплеится, — обязана. Первый заход этого не различал,
    и заведение общего счёта объявило весь кэш негодным: прогон ушёл бы
    в полный пересчёт истории молча, рядом с часовым циклом, на машине
    без свопа.
    """
    was = P.cache_sig()
    P.RULERS["pair_zzz"] = ("fence", "zzz", "both")
    R.RULERS["pair_zzz"] = {"rule": "fence", "param": "zzz", "side": "both",
                            "family": "pair", "title": "общая (проверка)"}
    try:
        assert P.cache_sig() == was, (P.cache_sig()["rulers"], was["rulers"])
    finally:
        del P.RULERS["pair_zzz"], R.RULERS["pair_zzz"]
    # контроль: книга СВОЕГО реплея подпись обязана менять — иначе
    # проверка выше меряла бы не правило, а безразличие
    P.RULERS["zzz"] = ("fence", "zzz", "long")
    R.RULERS["zzz"] = {"rule": "fence", "param": "zzz", "side": "long"}
    try:
        assert P.cache_sig() != was, "подпись не заметила новой линейки реплея"
    finally:
        del P.RULERS["zzz"], R.RULERS["zzz"]
    assert P.cache_sig() == was
    print(f"ok  подпись кэша: {len(was['rulers'])} линеек реплея; книга "
          "общего счёта её не трогает, книга своего реплея — меняет")


def test_rules_snapshot_carries_only_living_books():
    """Свод несёт ДЕЙСТВУЮЩИЙ список книг — тем же кодом, что и прогон.

    Кусается дважды. Первое: страница строит вкладки из `RULER_ORDER`
    свода, и снятая книга там означала бы вкладку без сделок. Второе:
    писатель проверяется САМ, а не через подставной свод тестов
    страницы — тот однажды уже собирался новым правилом, пока живой
    писатель писал старым, и проверка молчала (так снятые зеркала и
    доехали до страницы после деплоя).
    """
    snap = P.rules_snapshot()
    assert snap["RULER_ORDER"] == R.order_of("sit"), snap["RULER_ORDER"]
    assert not any(R.retired(k) for k in snap["RULER_ORDER"]), snap
    for field in ("RULERS", "TICKETS", "FLOORS", "PEAKS"):
        assert set(snap[field]) == set(snap["RULER_ORDER"]), (field,
                                                             snap[field])
    # отрицательный контроль: попроси свод со снятыми — он их отдаст,
    # значит проверка выше меряет правило, а не пустоту
    full = P.rules_snapshot(keys=R.order_of("sit", with_retired=True))
    assert "optimal_s" in full["RULER_ORDER"] and "optimal_s" in full["RULERS"]
    print(f"ok  свод несёт только живые книги {snap['RULER_ORDER']}, "
          "а по требованию отдаёт и снятые")


def test_watchdog_runs_short_books_by_the_same_rule():
    """Короткие книги семейства h24 поднимаются тем же правилом: по метке
    «когда считали», раз в час, кроме часов обучения, и не вторым
    процессом поверх идущего."""
    wd = os.path.join(HERE, os.pardir, os.pardir, "tools",
                      "watchdog_book.sh")
    src = open(os.path.abspath(wd), encoding="utf-8").read()
    # каденция коротких — 15 минут (14.10): 10 минут назад — свежо
    ok = _run_watchdog_cases(_wd_block(src, "# --- короткие книги семейства h24"),
                             art_name="DCA-short.json", fresh_age=600)
    # Общий счёт поднимается НЕ своим таймером, а после книг-источников
    # (2026-09-24): свой час давал ему читать кэш прошлого часа, и
    # страница показывала ноль шортов при двух у коротких книг. Без этой
    # проверки блок мог бы стоять в стороже строкой, которая никогда не
    # срабатывает, и страница молча показывала бы вчерашние числа.
    c = src.index("# --- догон рядов funding")
    fns = src[src.index("computed_ts() {"):src.index("# --- сборщик")]
    ok = _run_pair_cases(fns + _wd_block(src, "# --- общий счёт")) and ok
    # Догон рядов funding: без него ставка стареет, а для гейта старая
    # ставка есть «неизвестна» — то есть устаревший ряд закрывал бы
    # книгу молча. Проверяется, что строка сторожа существует и зовёт
    # именно тот прогон, суточной каденцией и в тихий час.
    d = src.index("# --- очередь заданий")
    blk = src[c:d]
    for need in ("a1_universe/funding_refresh.py", "funding-refresh.json",
                 "pgrep", "72000", 'f_hh" = "04"'):
        if need not in blk:
            print(f"  ПАДЕНИЕ сторож/funding: нет «{need}»")
            ok = False
    print("ok  сторож поднимает короткие книги и общий счёт тем же "
          "правилом, а ряды funding догоняет суточно в тихий час: "
          "свежий счёт молчит, идущий прогон не дублируется")
    return ok


def _run_watchdog_cases(block, art_name="DCA-paper.json", fresh_age=600):
    d = tempfile.mkdtemp()
    out = os.path.join(d, "research", "dca_paper", "out")
    os.makedirs(out)
    os.makedirs(os.path.join(d, "stubs"))
    art = os.path.join(out, art_name)

    def stub(name, body):
        p = os.path.join(d, "stubs", name)
        with open(p, "w") as f:
            f.write(body)
        os.chmod(p, 0o755)

    stub("pgrep", "#!/bin/sh\nexit ${PGREP_RC:-1}\n")
    stub("setsid", '#!/bin/sh\nshift 2\necho "$@" >> ran.log\n')
    # память — подставным /proc/meminfo: по умолчанию её много
    meminfo = os.path.join(d, "meminfo")

    def set_mem(mb):
        with open(meminfo, "w") as f:
            f.write(f"MemTotal: 7931000 kB\nMemAvailable: {mb * 1024} kB\n")
    set_mem(5000)
    env = dict(os.environ, MEMINFO=meminfo,
               PATH=os.path.join(d, "stubs") + os.pathsep + os.environ["PATH"])
    wd_src = open(os.path.join(HERE, os.pardir, os.pardir, "tools",
                               "watchdog_book.sh"), encoding="utf-8").read()
    fns = wd_src[wd_src.index("computed_ts() {"):wd_src.index("need_restart=\"\"")]
    wrap = "now() { echo T; }\n" + fns + block

    def run(hour, counted_age, busy=False, stamp=True, touch=True):
        """`counted_age` — возраст ПОСЛЕДНЕГО СЧЁТА; None — артефакта нет."""
        try:
            os.remove(os.path.join(d, "ran.log"))
        except OSError:
            pass
        if counted_age is None:
            if os.path.exists(art):
                os.remove(art)
        else:
            at = time.strftime("%Y-%m-%d %H:%M",
                               time.gmtime(time.time() - counted_age))
            body = {"books": {}}
            if stamp:
                body["computed_at"] = at
            with open(art, "w") as f:
                json.dump(body, f)
            if not touch:            # артефакт стар и по файлу тоже
                t = time.time() - counted_age
                os.utime(art, (t, t))
        e = dict(env, PGREP_RC=("0" if busy else "1"))
        stub("date", f'#!/bin/sh\nif [ "$1" = "-u" ] && '
                     f'[ "$2" = "+%H" ]; then echo {hour}; else '
                     f'exec /bin/date "$@"; fi\n')
        subprocess.run(["bash", "-c", wrap], cwd=d, env=e,
                       capture_output=True)
        return os.path.exists(os.path.join(d, "ran.log"))

    cases = [
        ("свежий счёт молчит", ("12", fresh_age), False),
        ("час прошёл — считает", ("12", 7200), True),
        ("час 02 отдан турниру", ("02", 7200), False),
        ("час 06 отдан месячной книге", ("06", 7200), False),
        ("артефакта нет — считает", ("12", None), True),
    ]
    for name, args, want in cases:
        got = run(*args)
        assert got == want, f"{name}: запуск {got}, ожидалось {want}"
    assert run("12", 7200, busy=True) is False, "прогон уже идёт — не второй"
    assert run("12", fresh_age, stamp=False) is True, \
        "метки нет — это НЕ «только что считали»"
    # Тот самый случай: `--restat` минуту назад, а счёт был два часа назад.
    assert run("12", 7200, touch=True) is True, \
        "свежий файл со старой меткой обязан читаться как «давно не считали»"
    # Гейт памяти (10.10): рядом обучение — прогон откладывается на такт,
    # не измерено — идёт без гейта; подделка «порог 0» кусается.
    set_mem(1900)
    assert run("12", 7200) is False, "при 1900 МБ доступных прогон обязан ждать"
    set_mem(2500)
    assert run("12", 7200) is True, "ровно порог — прогон идёт"
    os.remove(meminfo)
    assert run("12", 7200) is True, "нет меры — без гейта, не стоять"
    set_mem(1900)
    e0 = env.copy()
    env["MEMINFO"] = meminfo
    wrap_was = wrap
    wrap = wrap.replace("BOOK_MEM_MIN_MB=2500", "BOOK_MEM_MIN_MB=0")
    assert "BOOK_MEM_MIN_MB=0" in wrap
    got = run("12", 7200)
    wrap = wrap_was
    env.update(e0)
    assert got is True, "контроль: порог 0 обязан пропустить прогон при 1900 МБ"
    set_mem(5000)
    # Гейт по ЦИКЛУ (14:56 10.10): цикл тяжелее порога — учится, книги
    # ждут при любой свободной памяти; лёгкий цикл — идут; контроль —
    # порог 9000 снимает защиту. pgrep отдаёт pid, ps — RSS в КБ.
    # Порог 5000 с 15.10 (16 ГБ): часовой цикл 2.2 ГБ без обучения книги
    # не держит, разнос 5.3 ГБ — держит.
    stub("pgrep", '#!/bin/sh\ncase "$*" in *train.py*) [ -n "$TRAIN_PID" ] && echo "$TRAIN_PID" && exit 0; exit 1;; esac\nexit ${PGREP_RC:-1}\n')
    stub("ps", '#!/bin/sh\necho "${TRAIN_RSS_KB:-0}"\n')
    env.update(TRAIN_PID="4242", TRAIN_RSS_KB=str(5300 * 1024))
    assert run("12", 7200) is False, "цикл 5300 МБ — разнос, книги ждут при 7000 МБ свободных"
    env["TRAIN_RSS_KB"] = str(2200 * 1024)
    assert run("12", 7200) is True, "цикл 2200 МБ — часовой без обучения, книги идут (16 ГБ)"
    env["TRAIN_RSS_KB"] = str(5300 * 1024)
    env["TRAIN_BUSY_MB"] = "9000"
    assert run("12", 7200) is True, "контроль: порог 9000 обязан пропустить прогон при цикле 5300"
    env.pop("TRAIN_BUSY_MB"); env.pop("TRAIN_PID"); env.pop("TRAIN_RSS_KB")
    stub("pgrep", "#!/bin/sh\nexit ${PGREP_RC:-1}\n")
    print("ok  сторож: книга идёт каждый час, вопрос — когда СЧИТАЛИ, "
          "а не когда трогали файл; гейты памяти и обучения откладывают прогон")
    return True

def _run_pair_cases(block):
    """Блок общего счёта: считает, когда ОБА источника свежее его самого."""
    d = tempfile.mkdtemp()
    out = os.path.join(d, "research", "dca_paper", "out")
    os.makedirs(out)
    os.makedirs(os.path.join(d, "stubs"))

    def stub(name, body):
        p = os.path.join(d, "stubs", name)
        with open(p, "w") as f:
            f.write(body)
        os.chmod(p, 0o755)

    stub("pgrep", "#!/bin/sh\nexit ${PGREP_RC:-1}\n")
    stub("setsid", '#!/bin/sh\nshift 2\necho "$@" >> ran.log\n')
    meminfo = os.path.join(d, "meminfo")
    with open(meminfo, "w") as f:
        f.write("MemAvailable: 5120000 kB\n")
    env = dict(os.environ, MEMINFO=meminfo,
               PATH=os.path.join(d, "stubs") + os.pathsep + os.environ["PATH"])
    wrap = "now() { echo T; }\n" + block

    def art(name, age):
        p = os.path.join(out, name)
        if age is None:
            if os.path.exists(p):
                os.remove(p)
            return
        at = time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() - age))
        with open(p, "w") as f:
            json.dump({"computed_at": at, "books": {}}, f)

    def run(pair_age, short_age, paper_age, busy=False):
        try:
            os.remove(os.path.join(d, "ran.log"))
        except OSError:
            pass
        art("DCA-pair.json", pair_age)
        art("DCA-short.json", short_age)
        art("DCA-paper.json", paper_age)
        e = dict(env, PGREP_RC=("0" if busy else "1"))
        r = subprocess.run(["bash", "-c", wrap], cwd=d, env=e,
                           capture_output=True, text=True)
        ran = os.path.exists(os.path.join(d, "ran.log"))
        if ran:
            body = open(os.path.join(d, "ran.log")).read()
            assert "run_pair.py" in body, body
        return ran, r.stdout

    cases = [
        ("оба источника свежее — считает", (3600, 600, 600), True),
        ("короткие старее общего — ждёт (случай 23.09)", (600, 3600, 300), False),
        ("длинные старее общего — ждёт", (600, 300, 3600), False),
        ("свой час прошёл, источники старые — ждёт", (7200, 9000, 9000), False),
        ("общего счёта нет, источники есть — считает", (None, 600, 600), True),
        ("источника нет — ждёт", (3600, None, 600), False),
    ]
    for name, args, want in cases:
        got, _ = run(*args)
        assert got == want, f"{name}: запуск {got}, ожидалось {want}"
    assert run(3600, 600, 600, busy=True)[0] is False, \
        "идёт прогон книги или свой — не второй процесс"
    # Ожидание дольше двух часов — вслух, а не молча: тишина источника
    # неотличима от порядка.
    _, said = run(9000, 12000, 12000)
    assert "ждёт книг-источников" in said, said
    _, quiet = run(3600, 5400, 5400)
    assert "ждёт книг-источников" not in quiet, quiet
    print("ok  сторож: общий счёт идёт после обоих источников, ждёт старых, "
          "не дублирует идущий, о долгом ожидании говорит вслух")
    return True


def test_tail_marks_outcomes_and_refuses_an_entry_from_a_quote():
    """Правило хвоста держит ОБЕ границы, и они про разное.

    Исход, случившийся позже последнего бара ленты, посчитан по
    котировке — он помечается, иначе деньги по котировке потом не
    отделить от денег по принтам. А решение, чей ВХОД пришёлся бы на
    минуту без единого принта, выбрасывается целиком и по ВСЕМ линейкам
    разом: хвост продолжает начатое, а не заводит сделок, которых у книги
    на ленте не было. Выброшенные считаются числом — молча потерять
    решение модели нельзя.
    """
    t0 = T0
    last = float(t0 + 2 * H)            # докуда доходит ЛЕНТА у AAAUSDT
    pairs = [("sigma", 6.0), ("depth", 2.0)]
    recs = {}
    for pr in pairs:
        recs[pr] = [
            # закрылась внутри ленты — по принтам, пометки нет
            _rec(t0, hold_h=1.0, sym="AAAUSDT"),
            # выход позже последнего бара ленты — исход по котировке
            _rec(t0 + H, hold_h=3.0, sym="AAAUSDT"),
            # вход позже последнего бара ленты — такого решения книга
            # не берёт вовсе
            _rec(t0 + 3 * H, hold_h=1.0, sym="AAAUSDT"),
            # имя, у которого ленты не читали: границы нет, и правило
            # молчит — не выдумывать же её
            _rec(t0, hold_h=1.0, sym="BBBUSDT")]
    got = TL.apply(recs, {"AAAUSDT": last})
    assert got["entry_dropped"] == 1, got
    assert got["marked"] == len(pairs), got          # по одной на линейку
    for pr in pairs:
        ats = sorted(float(r["at"]) for r in recs[pr])
        assert float(t0 + 3 * H) not in ats, ats     # выброшено у ОБЕИХ
        assert len(recs[pr]) == 3, recs[pr]
        mk = {(r["sym"], float(r["at"])): r.get("tail") for r in recs[pr]}
        assert mk[("AAAUSDT", float(t0))] is None, mk
        assert mk[("AAAUSDT", float(t0 + H))] == 1, mk
        assert mk[("BBBUSDT", float(t0))] is None, mk
    print(f"ok  хвост: помечено исходов {got['marked']}, вход из котировки "
          f"отклонён у {got['entry_dropped']} решений, у имени без границы "
          f"правило молчит")


def test_tail_reaches_the_core_and_the_replay_signature():
    """Дорога правила до ядра и до кэша — отдельный предмет.

    Само правило проверяется прямым вызовом, а вот подаётся ли хвост в
    дорогой проход и знает ли о нём подпись кэша — только прогоном:
    кэш, посчитанный БЕЗ хвоста, описывает другую книгу и обязан быть
    отвергнут вслух, иначе прежние числа молча выдали бы себя за новые.
    """
    t0 = T0
    legs = [{"sym": "AAAUSDT", "at": float(t0)}]
    with tempfile.TemporaryDirectory() as td:
        _cache_run(None, legs, td)
        src = LAST_RUN.get("src")
        assert isinstance(src, TL.TailBars), \
            f"прогон подал в ядро не хвост, а {src!r}"
        # подпись реплея несёт хвост, и кэш без него не берётся
        assert "tail" in P.cache_sig(), P.cache_sig()
        path = os.path.join(td, "recs.jsonl")
        sig = dict(P.cache_sig())
        sig.pop("tail")
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps({"sig": sig}, ensure_ascii=False) + "\n")
        cache, why = P.read_cache(path)
        assert cache == {} and why == "правила реплея изменились", (cache, why)
        # пометка исхода доезжает до СТРОКИ ЖУРНАЛА, а не живёт в кэше
        rows, _c, _o, _l = P.build_rows(
            {k: [dict(_rec(t0, sym="AAAUSDT"), tail=1)]
             for k in R.RULER_ORDER}, now=t0 + 10 * H, log=lambda m: None)
        assert rows and all(r.get("tail") == 1 for r in rows), rows[:1]
    print(f"ok  хвост доезжает до ядра ({type(src).__name__}), до подписи "
          f"кэша и до строки журнала")


def test_cut_position_gets_a_named_reason():
    """Оборванная позиция получает ПРИЧИНУ, и причин три разных.

    Правило хвоста снимает не всякий обрыв: если запись книги кончается
    там же, где лента (имя перестали писать вовсе), дописывать нечем.
    Тогда «оборванных N» без причины читается как «правило не работает»,
    и лечатся эти случаи разным. Символа, чьих баров прогон не читал
    вовсе (запись пришла из кэша), причина НЕ ИЗМЕРЕНА — выдумывать её
    хуже, чем назвать пропуском.
    """
    t0 = T0
    last = float(t0 + 2 * H)
    pr = ("sigma", 6.0)
    # книга кончилась ровно там, где кончились бары позиции
    a = _rec(t0, hold_h=1.0, sym="AAAUSDT")
    a["end_ts"] = last + 600.0
    b = _rec(t0, hold_h=1.0, sym="BBBUSDT")          # книги нет вовсе
    c = _rec(t0, hold_h=1.0, sym="CCCUSDT")          # баров не читали
    # книга у имени есть и ПОЗЖЕ, а в окне этой позиции её не было:
    # `last_book` держит самую позднюю минуту символа по всему прогону,
    # и приняв её за ответ, мы назвали бы причину, которой не было
    e = _rec(t0, hold_h=1.0, sym="AAAUSDT")
    e["end_ts"] = last - 600.0
    for r in (a, b, c, e):
        r["state"] = "cut"
    recs = {pr: [a, b, c, e]}
    got = TL.apply(recs, {"AAAUSDT": last, "BBBUSDT": last},
                   {"AAAUSDT": last + 600.0})
    assert a["cut_why"] == TL.CUT_BOOK_SHORT, a
    assert a["book_end"] == last + 600.0, a
    assert b["cut_why"] == TL.CUT_NO_BOOK, b
    assert "book_end" not in b, b
    assert c["cut_why"] == TL.CUT_UNKNOWN, c
    assert e["cut_why"] == TL.CUT_BOOK_HOLE, e
    assert got["cut_why"] == {TL.CUT_BOOK_SHORT: 1, TL.CUT_NO_BOOK: 1,
                              TL.CUT_UNKNOWN: 1, TL.CUT_BOOK_HOLE: 1}, got
    # закрытой позиции причина не приписывается: её обрыва не было
    d = _rec(t0, hold_h=1.0, sym="AAAUSDT")
    d["state"] = "closed"
    TL.apply({pr: [d]}, {"AAAUSDT": last}, {"AAAUSDT": last})
    assert "cut_why" not in d, d
    print("ok  причина обрыва названа ПО ПОЗИЦИИ: книга кончилась раньше / "
          "книги нет вовсе / книга не в окне / не измерена; закрытой "
          "причина не приписана")


def test_contracts_walk_matches_the_simulation():
    """Контракты позиции = то, что купила симуляция, а не второй счёт.

    Просьба владельца 2026-09-05: у сделки видеть размер в КОНТРАКТАХ и
    общее количество в позиции. Считать их страница не вправе — деньги
    рунга и его цена уже лежат в записи, и второе такое умножение
    разошлось бы с симуляцией. Проверяется тождество: сумма `dq` по
    рунгам равна `qty` симуляции (деньги / средняя цена), и последний
    шаг `qty` равен ей же.

    Рядом — два инварианта показа: без нотионала полей нет вовсе
    (неизмеримое не есть ноль), и с нотионалом прежние поля не
    шелохнулись (правка не вправе двигать ТВХ).
    """
    import ladder as L
    # путь: вход 100, низ до 90 (долив), дальше вверх
    bars = [(0.0, 100.0, 101.0, 100.0, 100.5, 5.0),
            (60.0, 100.5, 101.0, 89.0, 95.0, 5.0),
            (120.0, 95.0, 96.0, 94.0, 95.5, 5.0)]
    cap, lev = 25.0, 4.0
    r = L.simulate_dca(bars, [100.0, 90.0], [0.5, 0.5], cap, lev, 0.02)
    nt = cap * lev
    w = R.avg_walk(r["fills"], r.get("entry_px"), nt)
    qty_sim = r["filled_notional"] / r["avg"]          # деньги / средняя
    assert len(w) == 2, w
    assert abs(sum(x["dq"] for x in w) - qty_sim) < 1e-9, (w, qty_sim)
    assert abs(w[-1]["qty"] - qty_sim) < 1e-9, (w[-1], qty_sim)
    # без нотионала — полей нет, и прежние числа бит в бит
    w0 = R.avg_walk(r["fills"], r.get("entry_px"))
    assert all("dq" not in x and "qty" not in x for x in w0), w0
    assert [x["avg"] for x in w0] == [x["avg"] for x in w], (w0, w)
    # нотионал берётся из записи одной функцией, и запись без плеча
    # (или без маржи) контрактов не получает
    assert abs(R.notional_of({"margin": 25.0, "lev": 4.0}) - 100.0) < 1e-12
    assert R.notional_of({"margin": 25.0}) is None
    assert R.notional_of({"lev": 4.0}) is None
    assert R.notional_of({"margin": 0.0, "lev": 4.0}) is None


# ------------------------------------------------- зеркальные короткие книги


def test_short_books_are_declared_as_a_mirror():
    """Реестр несёт шесть книг, и у коротких сторона объявлена полем.

    Зеркала сняты 2026-09-07, поэтому реестр читается ПОЛНЫМ списком
    (`RULER_ORDER_ALL`): снятие убирает книгу из торговли и с показа, а
    не из записи — иначе проверка правила зеркала исчезла бы вместе с
    самим зеркалом.
    """
    # Три длинные, три зеркала и ветви (судья `_ai`, 18.10): ветвь — не
    # зеркало, её у этой проверки нет.
    base = [k for k in R.RULER_ORDER_ALL if not R.is_ai(k)]
    assert len(base) == 6, R.RULER_ORDER_ALL
    longs = [k for k in base if R.side_of(k) == "long"]
    shorts = [k for k in base if R.side_of(k) == "short"]
    # живой список — только длинные: зеркала сняты
    assert [k for k in R.RULER_ORDER if not R.is_ai(k)] == longs, (R.RULER_ORDER, longs)
    assert len(longs) == 3 and len(shorts) == 3, (longs, shorts)
    for k in longs:
        # Зеркало отличается СТОРОНОЙ и ничем больше: правило и параметр
        # обязаны совпасть, иначе книги различались бы двумя правилами и
        # разницу нельзя было бы приписать стороне.
        a, b = R.RULERS[k], R.RULERS[k + "_s"]
        assert (a["rule"], a["param"]) == (b["rule"], b["param"]), (k, a, b)
        assert R.min_lev_of(k) == R.min_lev_of(k + "_s"), k
    # Ключ без записи в реестре — длинный: до 2026-09-05 других не было.
    assert R.side_of("нет такой книги") == "long"
    print(f"ok  реестр: длинных {len(longs)}, коротких {len(shorts)}; "
          f"зеркало отличается только стороной")


def test_take_rule_mirrors_the_promise_side():
    """Цель шорта берётся у обещания ВНИЗ; лонг считается прежним числом."""
    was = R.take_rule(120.0)                       # лонг: обещание вверх
    assert was and abs(was["frac"] - 0.012 * R.TAKE_MULT) < 1e-12, was
    assert R.take_rule(120.0, "long") == was       # сторона по умолчанию
    # у шорта обещание в пользу — ход цены ВНИЗ, то есть отрицательное
    sh = R.take_rule(-120.0, "short")
    assert sh and abs(sh["frac"] - was["frac"]) < 1e-12, (sh, was)
    # обещание не той стороны цели не даёт вовсе — это отсутствие меры
    assert R.take_rule(120.0, "short") is None
    assert R.take_rule(-120.0) is None
    print(f"ok  цель: лонг {was['frac']:.4f} вверх, шорт "
          f"{sh['frac']:.4f} вниз; обещание не той стороны — не цель")


def test_short_legs_go_only_into_short_books():
    """Нога идёт в книгу СВОЕЙ стороны, и обе стороны считаются одним проходом.

    Проверяется дорога целиком (`collect_recs`), а не правило отдельно:
    сторона живёт в ключе линейки и в самой ноге, и разъехаться они
    могут только на этом стыке.
    """
    import run_d6 as D6m
    seen = []

    def fake_one(g, bars, ts, look, rule, param, hold_h=None,
                 ckpt_h=None, lev_look=None, **_adds):
        seen.append(((g.get("side") or "long"), rule, param))
        return dict(_rec(g["at"], sym=g["sym"]), side=g.get("side") or "long")

    class Src:
        def bars(self, sym, a, b):
            return [(float(a), 100.0, 100.0, 100.0, 100.0, 1.0)]

    legs = [{"sym": "AAAUSDT", "at": T0, "side": "long", "fwd": 100.0,
             "rr": 3.0, "fav": 100.0, "adv_q": -50.0},
            {"sym": "BBBUSDT", "at": T0, "side": "short", "fwd": -100.0,
             "rr": 3.0, "fav": -100.0, "adv_q": 50.0}]
    op, ti = D6m.one_position, D6m.D2.instruments_tiers
    try:
        D6m.one_position = fake_one
        D6m.D2.instruments_tiers = lambda: {}
        got = D6m.collect_recs(rulers=[("depth", 2.0, "long"),
                                       ("depth", 2.0, "short")],
                               legs=legs, src=Src(), log=lambda *a: None)
    finally:
        D6m.one_position, D6m.D2.instruments_tiers = op, ti
    assert seen == [("long", "depth", 2.0), ("short", "depth", 2.0)], seen
    assert len(got["recs"][("depth", 2.0, "long")]) == 1
    assert len(got["recs"][("depth", 2.0, "short")]) == 1
    assert got["recs"][("depth", 2.0, "long")][0]["sym"] == "AAAUSDT"
    assert got["recs"][("depth", 2.0, "short")][0]["sym"] == "BBBUSDT"
    print("ok  нога идёт только в книгу своей стороны; проход один на обе")


def test_record_end_comes_from_the_source_not_from_the_replayed_subset():
    """Позиция, чьи бары кончились давно, не «открыта» из-за тихой книги.

    Дефект 2026-09-24: MTLUSDT (вход 15.09, срок 72 ч) стояла «открытой»
    на шестые сутки в длинных книгах и в общем счёте. Конец записи
    выводился из ПЕРЕСЧИТАННОГО подмножества (инкрементальный прогон
    считает заново только незакрытые), ситуационная книга с 19.09 решений
    не давала, и «запись доходит до» равнялось концу самой старой
    оборванной записи — 18.09 06:21, на 126 часов позади сборщика.
    Класс: «мера, выведенная из того, что ею меряют». Источник баров
    знает, докуда доходит запись (`record_end`); без этого знания —
    прежний вывод, и контроль это показывает.
    """
    import run_d6 as D6m
    far = T0 + 10 * 86400.0                     # сборщик пишет и сейчас

    def fake_one(g, bars, ts, look, rule, param, hold_h=None,
                 ckpt_h=None, lev_look=None, **_adds):
        r = dict(_rec(g["at"], sym=g["sym"]), side="long", exit="срок")
        # бары кончились через час после входа, срок 72 ч
        r["end_ts"] = float(g["at"]) + 3600.0
        r["sched_end"] = float(g["at"]) + 72 * 3600.0
        if g["sym"] == "LIVEUSDT":
            r["end_ts"] = far - 600.0            # пишется до сих пор
        return r

    class Src:
        def bars(self, sym, a, b):
            return [(float(a), 100.0, 100.0, 100.0, 100.0, 1.0)]

        def record_end(self):
            return far

    class Blind(Src):
        record_end = None                        # источник без знания

    legs = [{"sym": "DEADUSDT", "at": T0, "side": "long", "fwd": 100.0,
             "rr": 3.0, "fav": 100.0, "adv_q": -50.0},
            {"sym": "LIVEUSDT", "at": far - 7200.0, "side": "long",
             "fwd": 100.0, "rr": 3.0, "fav": 100.0, "adv_q": -50.0}]
    op, ti = D6m.one_position, D6m.D2.instruments_tiers
    try:
        D6m.one_position = fake_one
        D6m.D2.instruments_tiers = lambda: {}
        got = D6m.collect_recs(rulers=[("depth", 2.0, "long")], legs=legs,
                               src=Src(), log=lambda *a: None)
        st = {r["sym"]: r["state"] for r in got["recs"][("depth", 2.0, "long")]}
        assert got["data_end"] == far, got["data_end"]
        assert st == {"DEADUSDT": "cut", "LIVEUSDT": "open"}, st
        # Контроль: источник без знания о конце записи — прежний вывод из
        # подмножества, и мёртвая позиция снова «открыта». Проверка
        # различает дороги, а не проходит на любой.
        blind = D6m.collect_recs(rulers=[("depth", 2.0, "long")],
                                 legs=legs[:1], src=Blind(),
                                 log=lambda *a: None)
        assert blind["recs"][("depth", 2.0, "long")][0]["state"] == "open"
        assert blind["data_end"] == T0 + 3600.0, blind["data_end"]
    finally:
        D6m.one_position, D6m.D2.instruments_tiers = op, ti
    print("ok  конец записи — у источника: оборванная 10 суток назад — "
          "«оборвана», живая — «открыта»; источник без знания — прежний вывод")


def test_venue_cap_is_in_the_replay_signature():
    """Предел плеча площадки входит в ПОДПИСЬ реплея.

    Без этого правка забора не пересчитала бы ничего: кэш прежних правил
    прошёл бы сверку и вернул позиции с прежним плечом — отказ, который
    ничем себя не выдаёт, потому что код забора при этом исправен.
    """
    sig = P.cache_sig()
    assert "lev_cap" in sig, sig
    print("ok  предел плеча площадки входит в подпись реплея")


def test_venue_leverage_cap_reaches_the_fence():
    """Предел плеча ПЛОЩАДКИ доезжает до забора, а не остаётся правилом.

    Проверяется ДОРОГА, а не сама функция: `L.lev_cap_for_notional`
    проверена в ядре, а здесь спрашивается ровно то, что было дефектом —
    доходит ли она до `one_position`. Забор без предела выдавал плечо,
    которого биржа не даёт: 148 коротких решений из 1021 и 262 длинных из
    55 958, и 62 из 80 коротких ликвидаций были ровно этими.

    Тиров у имени нет (справочник снят раньше листинга) — предела не
    знаем, и лямбда обязана честно отдать None: выдуманный чужой потолок
    хуже отсутствующего.
    """
    import run_d6 as D6m
    seen = {}

    def fake_one(g, bars, ts, look, rule, param, hold_h=None,
                 ckpt_h=None, lev_look=None, **_adds):
        seen[g["sym"]] = lev_look
        return dict(_rec(g["at"], sym=g["sym"]), side="long")

    class Src:
        def bars(self, sym, a, b):
            return [(float(a), 100.0, 100.0, 100.0, 100.0, 1.0)]

    legs = [{"sym": "AAAUSDT", "at": T0, "side": "long", "fwd": 100.0,
             "rr": 3.0, "fav": 100.0, "adv_q": -50.0},
            {"sym": "ZZZUSDT", "at": T0, "side": "long", "fwd": 100.0,
             "rr": 3.0, "fav": 100.0, "adv_q": -50.0}]
    tiers = {"AAAUSDT": [{"cap": 1000.0, "mmr": 0.1, "max_leverage": 5.0},
                         {"cap": 1e9, "mmr": 0.2, "max_leverage": 2.0}]}
    op, ti = D6m.one_position, D6m.D2.instruments_tiers
    try:
        D6m.one_position = fake_one
        D6m.D2.instruments_tiers = lambda: tiers
        D6m.collect_recs(rulers=[("depth", 2.0, "long")], legs=legs,
                         src=Src(), log=lambda *a: None)
    finally:
        D6m.one_position, D6m.D2.instruments_tiers = op, ti
    a = seen.get("AAAUSDT")
    assert a is not None, "предел площадки до забора не доехал"
    assert abs(a(500.0) - 5.0) < 1e-12, a(500.0)      # первый тир
    assert abs(a(5000.0) - 2.0) < 1e-12, a(5000.0)    # нотионал глубже тира
    z = seen.get("ZZZUSDT")
    assert z is not None and z(500.0) is None, "тиров нет — предела не знаем"
    print("ok  предел плеча площадки доезжает до забора: 5× у первого тира, "
          "2× глубже, без тиров — None")


def test_replay_cache_asks_only_for_its_own_side():
    """Кэш спрашивают парой СВОЕЙ стороны — иначе пересчёт вечен.

    Дефект был бы молчаливым: у длинной ноги короткой пары в кэше нет
    никогда, и прогон объявлял бы её непосчитанной каждый час — полный
    пересчёт всей записи под видом инкрементального.
    """
    pairs = [("depth", 2.0, "long"), ("depth", 2.0, "short")]
    legs = [{"sym": "AAAUSDT", "at": T0, "side": "long"},
            {"sym": "BBBUSDT", "at": T0, "side": "short"}]
    cache = {(pairs[0], "AAAUSDT", round(float(T0), 3)):
             {"state": "closed"},
             (pairs[1], "BBBUSDT", round(float(T0), 3)):
             {"state": "closed"}}
    assert P.needs_replay(cache, legs, pairs) == [], "закрытые не пересчитываются"
    cache.pop((pairs[1], "BBBUSDT", round(float(T0), 3)))
    need = P.needs_replay(cache, legs, pairs)
    assert [g["sym"] for g in need] == ["BBBUSDT"], need
    print("ok  кэш спрашивают своей стороной: пересчёт только у шорта")


def _smooth_rows(pairs, mode="optimal", dep=10000.0):
    """Журнал из пар «(деньги лонга, деньги шорта)» по суткам."""
    rows = []
    for i, (a, b) in enumerate(pairs):
        t = T0 + i * 24 * H
        for rk, usd in ((mode, a), (mode + "_s", b)):
            rows.append({"dep": int(dep), "ruler": rk, "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"],
                         "at": float(t), "exit_ts": float(t + H),
                         "sym": f"S{i}USDT", "usd": float(usd),
                         "written_at": float(t + H) + 1.0,
                         "fills": [[float(t), 100.0, 1.0]]})
    return rows


def test_smoothing_finds_it_and_stays_silent_without_it():
    """Калибровка меры: находит сглаживание и молчит на его отсутствии.

    Пара обязательна. Без первой половины «сглаживания нет» неотличимо
    от сломанной загрузки — этот класс отказа в проекте уже дважды
    печатал нулевой отчёт как результат. Без второй мера объявляла бы
    сглаживанием любую вторую книгу.
    """
    import smoothing as SM
    # ВРОЗЬ: короткая зарабатывает ровно в те сутки, когда длинная теряет
    anti = [(+100.0, -20.0), (-80.0, +90.0), (+60.0, -10.0),
            (-70.0, +85.0), (+90.0, -15.0), (-60.0, +75.0)]
    c = SM.cell(_smooth_rows(anti), "optimal", 10000.0)
    assert c["corr"] is not None and c["corr"] < -0.5, c["corr"]
    assert c["smoother"] is True, c
    # ВМЕСТЕ: обе книги теряют и зарабатывают в одни сутки
    co = [(a, a / 4.0) for a, _b in anti]
    c2 = SM.cell(_smooth_rows(co), "optimal", 10000.0)
    assert c2["corr"] is not None and c2["corr"] > 0.9, c2["corr"]
    assert c2["smoother"] is False, c2
    # Одной стороны нет вовсе — это «мерить нечем», а не «не сглаживает»
    only = [r for r in _smooth_rows(anti) if not r["ruler"].endswith("_s")]
    c3 = SM.cell(only, "optimal", 10000.0)
    assert c3.get("why") and "smoother" not in c3, c3
    print(f"ok  сглаживание: врозь {c['corr']:+.2f} → да, вместе "
          f"{c2['corr']:+.2f} → нет, одной стороны нет → мерить нечем")


def test_journal_shard_rolls_over_by_size():
    """Часть суточного файла ограничена по РАЗМЕРУ, и читатель видит все.

    Сутки единицей ротации оказалось мало: одно решение живёт во всех
    книгах разом, и куски 20–21 августа доросли до 4.2–4.35 МБ при
    защите коммита в 5 МиБ — следующий пересчёт истории заморозил бы
    весь канал публикации, как это уже было 4 сентября.

    Проверяется ДОРОГА целиком: запись раскладывается по частям, чтение
    (`journal_parts` → `read_journal`) собирает их обратно без потерь, и
    ни одна часть порога не переступает.
    """
    d = tempfile.mkdtemp(prefix="shard-")
    path = os.path.join(d, "journal.jsonl")
    rows = [{"dep": 10000, "ruler": "optimal", "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"],
             "at": float(T0), "exit_ts": float(T0 + H), "sym": f"S{i}USDT",
             "usd": 1.0, "written_at": float(T0 + H) + 1.0,
             "pad": "x" * 200} for i in range(50)]
    cap = 2000                                  # порог мелкий намеренно
    lines = [json.dumps(r, ensure_ascii=False) + "\n" for r in rows]
    place = R.shard_place(path, R.shard_day(T0), lines, cap=cap)
    assert len(place) > 1, "порог не связал — раскладка в один файл"
    for f, ls in place.items():
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "a", encoding="utf-8") as fh:
            fh.write("".join(ls))
    big = [f for f in place if os.path.getsize(f) > cap
           and len(place[f]) > 1]
    assert not big, big
    got, bad = R.read_journal(path)
    assert bad == 0 and len(got) == len(rows), (len(got), bad)
    assert {r["sym"] for r in got} == {r["sym"] for r in rows}
    print(f"ok  части суток по размеру: {len(rows)} решений в "
          f"{len(place)} файлов, читатель видит все")


def test_journal_reader_parses_only_changed_parts():
    """Читатель журнала разбирает кусок ОДИН раз, пока кусок не менялся.

    Дефект (владелец, 2026-09-22: «страница DCA грузится 5–10 секунд»):
    каждый промах двухминутного кеша страницы заново разбирал все три
    журнала — 200 653 строки, 70 МБ, 3.9 с из 5.9 у холодного ответа, —
    хотя журнал write-ahead и старые куски не меняются никогда. Кеш
    кусков живёт у вызывающего (сборщик держит, прогон читает раз и
    уходит), правило чтения и дедупа — здесь, одно.

    Проверяется в обе стороны: неизменный кусок не разбирается, а
    дописанный, переписанный и исчезнувший — замечаются. И отбор при
    разборе (`keep=is_current`) обязан давать ровно то же, что отбор
    ПОСЛЕ дедупа, — иначе кеш держал бы не ту книгу.
    """
    td = tempfile.mkdtemp()
    jp = os.path.join(td, "journal.jsonl")
    d1 = 1_788_000_000          # 2026-08-29 UTC
    d2 = d1 + 86400 * 2

    def row(at, sym, rules=None):
        return {"dep": 1000, "at": at, "exit_ts": at + 3600, "sym": sym,
                "usd": 1.0, "written_at": at + 600,
                "rules": R.RULES if rules is None else rules,
                "book_rules": R.FAMILY_RULES["sit"],
                "ruler": "safe", "lev": 2.0, "margin": 25.0,
                "pnl_frac": 0.04, "exit": "тейк", "entry_px": 2.0,
                "exit_px": 2.1, "avg": 2.0, "depth": 1,
                "fills": [[at, 2.0, 0.25]]}

    a1, a2 = row(d1, "AAAUSDT"), row(d2, "BBBUSDT")
    P.append_journal([a1, a2], jp, log=lambda *_: None)
    # Старый цельный файл: строка ПРЕЖНИХ правил и повтор строки куска —
    # ровно то перекрытие, которое дедуп обязан снять и с кешем тоже.
    with open(jp, "w", encoding="utf-8") as f:
        f.write(json.dumps(row(d1 - 86400, "OLDUSDT", rules=R.RULES - 1),
                           ensure_ascii=False) + "\n")
        f.write(json.dumps(a1, ensure_ascii=False) + "\n")

    cache, st = {}, {}
    rows1, bad = R.read_journal(jp, stats=st, cache=cache)
    plain, _ = R.read_journal(jp)
    syms = lambda rs: [r["sym"] for r in rs]
    assert syms(rows1) == syms(plain) == ["OLDUSDT", "AAAUSDT", "BBBUSDT"], \
        (syms(rows1), syms(plain))
    assert not bad and st["parsed"] == 4 and st["cached"] == 0 \
        and st["dups"] == 1 and st["parts"] == 3, st

    # Второе чтение: ни одной разобранной строки — и тот же ответ.
    st2 = {}
    rows2, _ = R.read_journal(jp, stats=st2, cache=cache)
    assert st2["parsed"] == 0 and st2["cached"] == 3, st2
    assert rows2 == rows1 and st2["dups"] == 1, st2

    # Дописали свежие сутки: разбирается ТОЛЬКО их кусок.
    P.append_journal([row(d2 + 3600, "CCCUSDT")], jp, log=lambda *_: None)
    st3 = {}
    rows3, _ = R.read_journal(jp, stats=st3, cache=cache)
    assert syms(rows3) == ["OLDUSDT", "AAAUSDT", "BBBUSDT", "CCCUSDT"], \
        syms(rows3)
    assert st3["parsed"] == 2 and st3["cached"] == 2, st3

    # Переписанный кусок (так делает переразрезка: меняется размер) —
    # разбирается заново, ответ прежний.
    part = R.shard_of(jp, d1)
    with open(part, encoding="utf-8") as f:
        txt = f.read()
    with open(part, "w", encoding="utf-8") as f:
        f.write(txt + "\n")
    st4 = {}
    rows4, _ = R.read_journal(jp, stats=st4, cache=cache)
    assert st4["parsed"] == 1 and st4["cached"] == 2, st4
    assert rows4 == rows3

    # Отбор ПРИ разборе тождествен отбору ПОСЛЕ дедупа, и в кеше лежат
    # только отобранные строки — это и есть память сборщика.
    kc, stk = {}, {}
    cur, _ = R.read_journal(jp, stats=stk, keep=R.is_current, cache=kc)
    assert syms(cur) == syms([r for r in rows4 if R.is_current(r)]) \
        == ["AAAUSDT", "BBBUSDT", "CCCUSDT"], syms(cur)
    assert stk["dups"] == 1 and stk["parsed"] == 5, stk
    # Кеш хранит кусок КАК ЕСТЬ — повтор AAA лежит в двух кусках (4
    # строки на 3 решения), снимает его чтение; а строки прежних правил
    # в кеше нет вовсе — это и есть память сборщика.
    held = [r for v in kc.values() for r in v[1]]
    assert len(held) == 4 and all(R.is_current(r) for r in held), \
        {k: [r["sym"] for r in v[1]] for k, v in kc.items()}

    # Исчезнувший кусок уходит и из ответа, и из кеша.
    os.remove(R.shard_of(jp, d2))
    st5 = {}
    rows5, _ = R.read_journal(jp, stats=st5, cache=cache)
    assert syms(rows5) == ["OLDUSDT", "AAAUSDT"], syms(rows5)
    assert R.shard_of(jp, d2) not in cache and st5["parsed"] == 0, \
        (list(cache), st5)


def test_repack_splits_an_oversized_day():
    """Перепаковка режет переросшие сутки и не теряет ни одного решения.

    Нужна потому, что суточная ротация писалась под ~320 решений в день,
    а одно решение живёт во ВСЕХ книгах разом: куски 20–21 августа
    доросли до 4.2–4.35 МБ при защите коммита в 5 МиБ. Инвариант один и
    он же сверяется прогоном: число решений у читателя не меняется.
    """
    import split_journal as SJ
    d = tempfile.mkdtemp(prefix="repack-")
    path = os.path.join(d, "journal.jsonl")
    day = R.shard_day(T0)
    rows = [{"dep": 10000, "ruler": "optimal", "rules": R.RULES, "book_rules": R.FAMILY_RULES["sit"],
             "at": float(T0), "exit_ts": float(T0 + H), "sym": f"S{i}USDT",
             "usd": 1.0, "written_at": float(T0 + H) + 1.0,
             "pad": "x" * 200} for i in range(60)]
    part = os.path.join(d, f"journal-{day}.jsonl")
    with open(part, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    было, _b = R.read_journal(path)
    cap = 2000
    st = SJ.repack(path, cap=cap, log=lambda *a: None)
    assert st["days"] == 1 and st["moved"] == len(rows), st
    assert st["over_cap"] == 0, st
    parts = [f for f in R.journal_parts(path) if os.path.exists(f)]
    assert len(parts) > 1, parts
    for f in parts:
        assert os.path.getsize(f) <= cap, (f, os.path.getsize(f))
    стало, bad = R.read_journal(path)
    assert bad == 0 and len(стало) == len(было) == len(rows), (
        len(было), len(стало))
    # Сутки, влезающие в одну часть, не трогаются вовсе.
    st2 = SJ.repack(path, cap=10 ** 9, log=lambda *a: None)
    assert st2["days"] == 0 and st2["moved"] == 0, st2
    print(f"ok  перепаковка: {len(rows)} решений в {len(parts)} частей, "
          f"читатель видит все; влезающие сутки не тронуты")


def test_smoothing_reads_the_journal_pair():
    """Дорога замера до журнала, а не только его формула.

    `read_journal` отдаёт ПАРУ (строки, битых), и замер брал её целиком:
    в список строк попадали список и число, а первая же `r.get` роняла
    прогон. Формулу (`cell`) проверки звали готовыми словарями, то есть
    эту дорогу не исполнял никто — ровно тот класс, на котором у нас уже
    была молчаливая подмена книги.
    """
    import smoothing as SM
    was = SM.R.read_journal
    rows = _smooth_rows([(10.0, -10.0), (12.0, -8.0), (9.0, -11.0)])
    try:
        SM.R.read_journal = lambda *a, **k: (rows, 3)
        cells, bad = SM.collect()
    finally:
        SM.R.read_journal = was
    assert bad == 3, bad                       # число битых не теряется
    assert cells and all(isinstance(c, dict) for c in cells), cells
    one = [c for c in cells if c["mode"] == "optimal"
           and c["dep"] == 10000.0]
    assert one and one[0]["n_long"] == 3 and one[0]["n_short"] == 3, one
    print(f"ok  замер сглаживания читает журнал парой: ячеек {len(cells)}, "
          f"битых {bad}")


def test_smoothing_splits_the_capital_of_two_books():
    """У пары книг капитал ВДВОЕ: их проценты не складываются в один.

    Иначе паре приписывалась бы доходность, которой у неё нет: две книги
    по $10 тыс. рядом — это $20 тыс. занятых, а не десять.
    """
    import smoothing as SM
    rows = _smooth_rows([(+100.0, +100.0)] * 4)
    c = SM.cell(rows, "optimal", 10000.0)
    assert abs(c["long"]["usd"] - 400.0) < 1e-6, c["long"]["usd"]
    assert abs(c["both"]["usd"] - 800.0) < 1e-6, c["both"]["usd"]
    # доля обеих = 800 / 20000, а НЕ 800 / 10000
    assert abs(c["both"]["final"] - 0.04) < 1e-9, c["both"]["final"]
    assert abs(c["long"]["final"] - 0.04) < 1e-9, c["long"]["final"]
    print(f"ok  капитал пары вдвое: обе +{c['both']['usd']:.0f} $ = "
          f"{c['both']['final']*100:.1f} % от $20 тыс.")


TESTS = [test_net_rides_the_summary_with_reasons_not_zeros,
         test_smoothing_finds_it_and_stays_silent_without_it,
         test_journal_shard_rolls_over_by_size,
         test_repack_splits_an_oversized_day,
         test_smoothing_reads_the_journal_pair,
         test_smoothing_splits_the_capital_of_two_books,
         test_short_books_are_declared_as_a_mirror,
         test_take_rule_mirrors_the_promise_side,
         test_row_side_is_the_record_then_the_book,
         test_short_legs_go_only_into_short_books,
         test_venue_cap_is_in_the_replay_signature,
         test_venue_leverage_cap_reaches_the_fence,
         test_replay_cache_asks_only_for_its_own_side,
         test_shape_counts_positions_not_days,
    test_contracts_walk_matches_the_simulation,
         test_journal_rotates_by_day_and_reader_takes_every_part,
         test_journal_reader_parses_only_changed_parts,
         test_record_end_comes_from_the_source_not_from_the_replayed_subset,
         test_worst_open_is_measured_and_missing_is_not_zero,
         test_ticket_clears_the_exchange_floor,
         test_ticket_is_squeezed_between_the_floor_and_the_peak,
    test_ticket_rule_is_one_formula_for_every_mode,
    test_gated_mode_is_deployed_at_its_own_peak,
         test_cut_position_gets_a_named_reason,
         test_one_per_name_applied_before_cash,
         test_backtest_and_live_share_one_curve_and_stay_labelled,
    test_one_name_one_position_is_checked_on_the_journal_and_screams,
    test_take_steps_follow_the_floating_average,
    test_take_frac_comes_from_the_rule_not_from_the_record,
    test_fav_backfill_adds_a_field_and_nothing_else,
    test_open_position_is_not_a_closed_one,
    test_fixed_ticket_is_a_sister_book_in_its_own_journal,
    test_rows_carry_executor_levels_from_the_rules,
    test_deploy_does_not_kill_a_running_training,
    test_journal_appends_only_new,
    test_open_dd_forward_is_the_window_not_the_whole_book,
         test_report_names_what_is_not_modelled,
         test_day_concentration_is_measured_and_not_faked,
         test_drawdown_says_whether_one_day_made_it,
         test_day_says_what_each_side_brought,
         test_short_record_says_not_measured_not_zero,
         test_two_rulers_are_two_books_and_optimal_is_untouched,
         test_aggressive_gate_takes_only_levered_entries,
         test_declared_peak_is_checked_against_the_measured_one,
         test_legacy_row_reads_as_the_ruler_it_was_written_with,
         test_cash_refusals_reach_the_report_and_survive_restat,
         test_rules_change_starts_a_fresh_record,
         test_journal_path_is_resolved_at_call_time,
         test_cache_replays_new_and_open_but_not_closed,
         test_cache_of_other_rules_is_refused_out_loud,
         test_watchdog_runs_the_book_hourly_and_asks_when_it_last_counted,
    test_retired_books_stop_trading_but_keep_their_record,
    test_rules_snapshot_carries_only_living_books,
    test_replay_signature_ignores_books_that_do_not_replay,
    test_watchdog_runs_short_books_by_the_same_rule,
         test_tail_marks_outcomes_and_refuses_an_entry_from_a_quote,
         test_tail_reaches_the_core_and_the_replay_signature]

def _control_journal_path_frozen():
    """Путь журнала снова берётся значением по умолчанию: прогон с
    подменённым журналом пишет в настоящую запись книги."""
    orig = P.append_journal
    # Замерзает на ЧУЖОМ пути, а не на настоящем журнале: контроль
    # воспроизводит дефект, а не совершает его — записи книги он
    # трогать не вправе ни при какой подделке.
    stuck = os.path.join(tempfile.mkdtemp(), "frozen.jsonl")

    def frozen(rows, path=stuck, log=print):
        return orig(rows, path=path, log=log)

    P.append_journal = frozen
    try:
        try:
            test_journal_path_is_resolved_at_call_time()
        except AssertionError:
            return True
        return False
    finally:
        P.append_journal = orig


def _control_cache_reuses_open():
    """Состояние в кэше не читается: открытая позиция берётся вчерашней.

    Ровно тот дефект, которого правило и не допускает — отметка живой
    позиции меняется с ценой, и переиспользовать её значит показать
    деньги, которых сейчас нет.
    """
    orig = P.needs_replay

    def loose(cache, legs, pairs):
        need = []
        for g in legs:
            sym, at = str(g["sym"]), round(float(g["at"]), 3)
            if any(cache.get((tuple(pr), sym, at)) is None for pr in pairs):
                need.append(g)
        return need

    P.needs_replay = loose
    try:
        try:
            test_cache_replays_new_and_open_but_not_closed()
        except AssertionError:
            return True
        return False
    finally:
        P.needs_replay = orig


def _control_cache_sig_ignored():
    """Подпись правил не сверяется: кэш чужой геометрии молча идёт в дело,
    и книга новых правил считалась бы наполовину по старым."""
    orig = P.read_cache

    def blind(path=None):
        path = path or P.cache_path()
        out = {}
        try:
            with open(path, encoding="utf-8") as f:
                for i, ln in enumerate(f):
                    ln = ln.strip()
                    if not ln or i == 0:
                        continue
                    r = json.loads(ln)
                    out[(tuple(r["pair"]), r["sym"],
                         round(float(r["at"]), 3))] = r
        except (OSError, ValueError):
            return {}, "кэш не читается"
        return out, None

    P.read_cache = blind
    try:
        try:
            test_cache_of_other_rules_is_refused_out_loud()
        except AssertionError:
            return True
        return False
    finally:
        P.read_cache = orig


def _control_floor_one_for_everyone():
    """Пол назначен один на всех: режим с гейтом не может взять мелкий
    билет, и на $1k у него остаётся вчетверо меньше мест, чем позволяет
    его собственная арифметика."""
    orig = R.floor_of
    R.floor_of = lambda k: R.TICKET_MIN
    try:
        try:
            test_ticket_is_squeezed_between_the_floor_and_the_peak()
        except AssertionError:
            return True
        return False
    finally:
        R.floor_of = orig


def _control_peak_from_the_pool():
    """Пик берётся общий (прежнее поведение): режим с гейтом снова стоит
    недогруженным — ровно тот дефект, ради которого правка и делалась."""
    orig = R.peak_of
    R.peak_of = lambda k: R.PEAK_SEEN
    try:
        try:
            test_gated_mode_is_deployed_at_its_own_peak()
        except AssertionError:
            return True
        return False
    finally:
        R.peak_of = orig


def _control_state_ignored():
    """Состояние позиции не читается: живая попадает в журнал закрытой —
    ровно тот дефект, ради которого состояние и заведено."""
    orig = D6.position_state
    D6.position_state = lambda r, data_end: "closed"
    # состояние приходит в записи, поэтому подделываем сам разбор строк
    import run_paper as PP
    was = PP.build_rows

    def patched(by_ruler, now=None, log=print):
        clean = {k: [dict(r, state="closed") for r in v]
                 for k, v in by_ruler.items()}
        return was(clean, now=now, log=log)
    PP.build_rows = patched
    try:
        try:
            test_open_position_is_not_a_closed_one()
        except AssertionError:
            return True
        return False
    finally:
        PP.build_rows = was
        D6.position_state = orig


def _control_win_counts_days():
    """Доля прибыльных считается по ДНЯМ, а не по сделкам: день с двумя
    плюсами и одним минусом объявляется целиком выигранным."""
    src = P._stats

    def broken(rows, deposit):
        st = src(rows, deposit)
        if st:
            st["win"] = st["day_green"]
        return st
    P._stats = broken
    try:
        try:
            test_shape_counts_positions_not_days()
        except AssertionError:
            return True
        return False
    finally:
        P._stats = src


def _control_missing_mark_reads_as_zero():
    """Позиция без отметки читается ровной: «не измерено» подменяется
    нулём — ровно тот класс, от которого защищает прочерк."""
    src = R.open_stats

    def broken(positions):
        ps = [dict(p, mark_frac=(p.get("mark_frac") or 0.0),
                   mark_usd=(p.get("mark_usd") or 0.0))
              for p in (positions or [])]
        return src(ps)
    R.open_stats = broken
    try:
        try:
            test_worst_open_is_measured_and_missing_is_not_zero()
        except AssertionError:
            return True
        return False
    finally:
        R.open_stats = src


def _control_watchdog_asks_mtime():
    """Сторож снова смотрит на mtime файла вместо метки счёта.

    Ровно дефект, ради которого триггер и переписан: `--restat` трогает
    файл, не считая, и по mtime книга выглядела бы посчитанной.
    """
    wd = os.path.join(HERE, os.pardir, os.pardir, "tools",
                      "watchdog_book.sh")
    src = open(os.path.abspath(wd), encoding="utf-8").read()
    block = _wd_block(src, "# --- бумажные DCA-книги")
    lit = 'dca_at=$(grep -o'
    assert lit in block, "подделка НЕ легла: литерала нет"
    broken = block.replace(
        lit,
        'dca_at=$(date -u -d "@$(stat -c %Y \"$DCAP\")" '
        '+"%Y-%m-%d %H:%M"); : $(grep -o', 1)
    try:
        _run_watchdog_cases(broken)
    except AssertionError:
        return True
    return False


def _poison_run_paper(lit, repl, probe):
    """Прогнать `probe` на ИСПОРЧЕННОМ `run_paper.py` и вернуть файл.

    Правило живёт строкой внутри прогона, подменить функцию нечем.
    Копия кладётся рядом во временный каталог и возвращается
    копированием: `git checkout` для этого не инструмент — он однажды
    снёс всю несохранённую работу файла. Кэш байткода снимается руками:
    питон считает `.pyc` свежим по паре «mtime в целых секундах,
    размер», и подделка успевала исполниться прежним кодом.
    """
    import importlib
    import shutil
    path = os.path.join(HERE, "run_paper.py")
    src = open(path, encoding="utf-8").read()
    assert lit in src, f"подделка НЕ легла: литерала нет ({lit!r})"
    keep = os.path.join(tempfile.mkdtemp(prefix="run-paper-"), "run_paper.py")
    shutil.copy(path, keep)
    try:
        open(path, "w", encoding="utf-8").write(src.replace(lit, repl, 1))
        pyc = os.path.join(HERE, "__pycache__")
        if os.path.isdir(pyc):
            for f in os.listdir(pyc):
                if f.startswith("run_paper."):
                    os.remove(os.path.join(pyc, f))
        importlib.reload(P)
        try:
            probe()
        except AssertionError:
            return True
        return False
    finally:
        shutil.copy(keep, path)
        importlib.reload(P)


def _control_shard_ignores_size():
    """Ротация только суточная — часть перерастает порог."""
    was = R.shard_place

    def by_day(path, day, lines, cap=None):
        base, ext = os.path.splitext(path)
        return {f"{base}-{day}{ext}": list(lines)}
    R.shard_place = by_day
    try:
        try:
            test_journal_shard_rolls_over_by_size()
        except AssertionError:
            return True
        return False
    finally:
        R.shard_place = was


def _control_repack_drops_the_tail():
    """Перепаковка пишет только первую часть — решения теряются."""
    import split_journal as SJ
    was = SJ.repack

    def lossy(path=None, cap=None, log=print, apply=True):
        st = was(path, cap=cap, log=log, apply=apply)
        parts = [f for f in R.journal_parts(path or R.JOURNAL)
                 if os.path.exists(f)]
        for f in parts[2:]:
            open(f, "w", encoding="utf-8").close()
        return st
    SJ.repack = lossy
    try:
        try:
            test_repack_splits_an_oversized_day()
        except AssertionError:
            return True
        return False
    finally:
        SJ.repack = was


def _control_smoothing_takes_the_pair_as_rows():
    """Пара взята целиком за строки — дорога обязана упасть."""
    import smoothing as SM
    was = SM.R.read_journal
    src_ok = SM.collect

    def broken():
        rows = was()
        out = []
        for mode in [k for k in SM.R.RULER_ORDER
                     if SM.R.side_of(k) == "long"]:
            for dep in SM.R.DEPOSITS:
                out.append(SM.cell(rows, mode, dep))
        return out, 0
    SM.collect = broken
    try:
        try:
            test_smoothing_reads_the_journal_pair()
        except (AssertionError, AttributeError, TypeError):
            return True
        return False
    finally:
        SM.collect = src_ok


def _control_tail_never_reaches_the_core():
    """Хвост построен, но в дорогой проход не подан.

    Ровно тот класс, что уже дважды ловился: правило есть, дороги до
    него нет, и снаружи книга выглядит считающей по хвосту.
    """
    return _poison_run_paper(
        "rulers=pairs, legs=legs, src=src,",
        "rulers=pairs, legs=legs,",
        test_tail_reaches_the_core_and_the_replay_signature)


def _control_tail_out_of_the_replay_signature():
    """Подпись реплея не знает хвоста: кэш прежних правил взялся бы молча."""
    return _poison_run_paper(
        '            "tail": 1,\n', "",
        test_tail_reaches_the_core_and_the_replay_signature)


def _control_venue_cap_out_of_the_replay_signature():
    """Подпись реплея не знает предела площадки: кэш, посчитанный забором
    без предела, взялся бы молча — и книга осталась бы с плечом, которого
    биржа не даёт, при исправном коде забора."""
    return _poison_run_paper(
        '            "lev_cap": 1,\n', "",
        test_venue_cap_is_in_the_replay_signature)


def _control_tail_entry_from_a_quote_allowed():
    """Граница входа снята: хвост заводит сделки, которых у книги не было."""
    orig = TL.apply

    def loose(recs, last_tape):
        marked = 0
        for lst in recs.values():
            for r in lst:
                lt = last_tape.get(r["sym"])
                if lt is not None and float(r.get("exit_ts") or 0.0) > lt:
                    r["tail"] = 1
                    marked += 1
        return {"entry_dropped": 0, "marked": marked}

    TL.apply = loose
    try:
        try:
            test_tail_marks_outcomes_and_refuses_an_entry_from_a_quote()
        except AssertionError:
            return True
        return False
    finally:
        TL.apply = orig

def _control_cut_reason_is_one_for_all():
    """Причина обрыва одна на всех: «книги нет вовсе» приписывается и
    тому имени, у которого книга дотянулась дальше ленты. Различить два
    случая тогда нечем, а лечатся они разным."""
    was = TL.cut_reason
    TL.cut_reason = lambda r, last_tape, last_book: TL.CUT_NO_BOOK
    try:
        try:
            test_cut_position_gets_a_named_reason()
        except AssertionError:
            return True
        return False
    finally:
        TL.cut_reason = was


def _control_cut_reason_by_symbol_not_position():
    """Причина берётся ПО ИМЕНИ: книга, дотянувшаяся у соседнего окна,
    объявляется дотянувшейся и здесь. Тогда «книга кончилась раньше
    планового конца» стоит там, где её в окне не было вовсе."""
    was = TL.cut_reason

    def broken(r, last_tape, last_book):
        sym = r["sym"]
        if sym not in last_tape:
            return TL.CUT_UNKNOWN
        return (TL.CUT_BOOK_SHORT if sym in last_book else TL.CUT_NO_BOOK)
    TL.cut_reason = broken
    try:
        try:
            test_cut_position_gets_a_named_reason()
        except AssertionError:
            return True
        return False
    finally:
        TL.cut_reason = was


def _control_venue_cap_not_passed():
    """Забор зовут без предела площадки — дорога обязана упасть.

    Подделка идёт по ИСХОДНИКУ: сам тест подменяет `one_position`, и
    обёрткой вокруг него правило не отменить — отменяется оно ровно там,
    где `collect_recs` решает, что передать.
    """
    import importlib
    import shutil
    import tempfile
    import run_d6 as D6m
    path = D6m.__file__
    src = open(path, encoding="utf-8").read()
    # Литерал ровно тот, которым `collect_recs` передаёт предел книге:
    # в файле есть и второй такой вызов (внутри `one_position`), а его
    # тест подменяет спионом — подделка там ничего бы не значила.
    lit = ("hold_h=hold_h, ckpt_h=ckpt_h,\n"
           "                                 lev_look=lev_look,\n")
    assert lit in src, "подделка НЕ легла: литерала нет"
    keep = os.path.join(tempfile.mkdtemp(prefix="run_d6-"), "run_d6.py")
    shutil.copy(path, keep)
    cache = os.path.join(os.path.dirname(path), "__pycache__")
    try:
        open(path, "w", encoding="utf-8").write(
            src.replace(lit, "hold_h=hold_h, ckpt_h=ckpt_h,\n", 1))
        if os.path.isdir(cache):
            for f in os.listdir(cache):
                if f.startswith("run_d6."):
                    os.remove(os.path.join(cache, f))
        importlib.reload(D6m)
        try:
            test_venue_leverage_cap_reaches_the_fence()
        except AssertionError:
            return True
        return False
    finally:
        shutil.copy(keep, path)
        if os.path.isdir(cache):
            for f in os.listdir(cache):
                if f.startswith("run_d6."):
                    os.remove(os.path.join(cache, f))
        importlib.reload(D6m)


CONTROLS = [("хвост не доезжает до ядра", _control_tail_never_reaches_the_core),
            ("просадка открытых «вперёд» равна всей книге",
             _control_open_dd_forward_copies_the_whole_book),
            ("предел плеча площадки не доезжает",
             _control_venue_cap_not_passed),
            ("подпись реплея не знает предела площадки",
             _control_venue_cap_out_of_the_replay_signature),
            ("замер сглаживания берёт пару за строки",
             _control_smoothing_takes_the_pair_as_rows),
            ("часть суток не смотрит на размер",
             _control_shard_ignores_size),
            ("перепаковка теряет хвост",
             _control_repack_drops_the_tail),
            ("подпись реплея не знает хвоста",
             _control_tail_out_of_the_replay_signature),
            ("вход из котировки разрешён",
             _control_tail_entry_from_a_quote_allowed),
            ("сторож смотрит mtime вместо метки счёта",
             _control_watchdog_asks_mtime),
            ("доля прибыльных считается по дням", _control_win_counts_days),
            ("отметки нет — читается нулём",
             _control_missing_mark_reads_as_zero),
            ("путь журнала замёрз на импорте", _control_journal_path_frozen),
            ("кэш переиспользует открытую", _control_cache_reuses_open),
            ("подпись правил кэша не сверяется", _control_cache_sig_ignored),
            ("свод складывает вперёд и пересчёт", _control_no_split),
            ("билет ниже пола биржи", _control_ticket_below_floor),
            ("правило одной позиции снято", _control_one_per_name_off),
            ("журнал переписывает строку", _control_journal_overwrites),
            ("концентрация по одному дню вместо трёх",
             _control_day_concentration_by_one_day),
            ("дедуп не видит линейки", _control_dedup_without_ruler),
            ("прежняя строка объявлена безопасной",
             _control_legacy_reads_as_safe),
            ("пересборка теряет числа счётного прогона",
             _control_restat_drops_the_counts),
            ("дедуп не видит версии правил",
             _control_dedup_without_rules_version),
            ("контракты посчитаны деньгами, а не монетами",
             _control_contracts_are_money_not_coins),
            ("ступени цели без стороны", _control_walk_ignores_side),
            ("сторона артефакта без книги", _control_row_side_ignores_book),
            ("гейта плеча нет вовсе", _control_gate_is_gone),
            ("гейт назначен всем режимам", _control_gate_on_every_ruler),
            ("пол билета один на все режимы", _control_floor_one_for_everyone),
            ("пик билета взят у пула", _control_peak_from_the_pool),
            ("состояние позиции не читается", _control_state_ignored),
            ("причина обрыва одна на всех",
             _control_cut_reason_is_one_for_all),
            ("причина обрыва берётся по имени, а не по позиции",
             _control_cut_reason_by_symbol_not_position)]


def main():
    for t in TESTS:
        t()
    bad = [nm for nm, fn in CONTROLS if not fn()]
    assert not bad, f"контроли не кусаются: {bad}"
    print(f"\nвсе {len(TESTS)} проверки прошли; "
          f"{len(CONTROLS)} отрицательных контролей кусаются")


if __name__ == "__main__":
    main()
