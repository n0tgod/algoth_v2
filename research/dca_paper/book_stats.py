#!/usr/bin/env python3
"""Статистика книги по закрытым строкам — ОДНО место на все книги показа.

Вынесено из `run_paper.py` 29.12 без изменения формул: итог, просадка, дни,
концентрация. Причина — книги часового цикла (`h24`, `h24r`) в приложении:
их свод собирает сборщик, а тянуть в его процесс весь прогон Ladder ради
четырёх функций нельзя (память сборщика — урок 03.12), и вторая копия
формулы просадки однажды разошлась бы с первой. `run_paper` держит прежние
имена (`_stats`, `_dd`, `_dd_usd`, `_day_shares`) ссылками сюда; тела функций
перенесены дословно.

Строка — словарь с `usd`, `exit_ts`, `at`, `sym`, `side`; прочие поля
(`fills`, `tail`) необязательны.
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import rules as R                                             # noqa: E402


def _dd_usd(v, deposit):
    """Та же просадка, что `_dd`, — в долларах: пик минус дно в точке, где
    ДОЛЯ от пика худшая (владелец 15.10: доллары и проценты рядом, одним
    моментом)."""
    eq = float(deposit) + np.cumsum(np.asarray(v, dtype=float))
    pk = np.maximum.accumulate(np.maximum(eq, float(deposit)))
    i = int(np.argmin(eq / pk - 1.0))
    return float(eq[i] - pk[i])


def _day_shares(v, deposit):
    """Доля каждого дня от СЧЁТА НА НАЧАЛО ДНЯ (решение владельца 15.10:
    «справедливее считать от текущего депозита книги»): книга $100,
    выросшая до $531, теряет за день $212 — это −40 % счёта, а не −212 %
    стартового депозита. Счёт съеден до нуля — день −100 %."""
    v = np.asarray(v, dtype=float)
    start = float(deposit) + np.concatenate([[0.0], np.cumsum(v)[:-1]])
    return np.where(start > 0, v / np.where(start > 0, start, 1.0), -1.0)


def _dd(v, deposit):
    """Просадка по дневному ряду — ОДНОЙ формулой на ВСЕ разрезы.

    Разрезов у просадки теперь несколько (вся, без худшего дня, без трёх
    лучших), и вторая копия формулы развела бы их молча: колонки стояли
    бы рядом, посчитанные по-разному.
    """
    eq = float(deposit) + np.cumsum(np.asarray(v, dtype=float))
    return float(np.min(eq / np.maximum.accumulate(eq) - 1.0))


def stats(rows, deposit, ahead_of=None):
    """Итог, просадка и форма по дням — на ЭТОМ подмножестве строк.

    `ahead_of` — предикат «записано вперёд» для строк НЕ лестницы (книги
    часового цикла в приложении, 29.12): у них свой день начала записи, и
    правило семейств Ladder (`rules.row_ahead`) к ним неприменимо. Умолчание
    — прежнее правило, числа книг Ladder от параметра не зависят.
    """
    if not rows:
        return None
    ahead = ahead_of or R.row_ahead
    day, cnt, bt = {}, {}, {}
    # Деньги дня ПО СТОРОНАМ (требование владельца 2026-09-11: «в
    # разбивке по дням нужно отдельно писать, сколько принёс лонг и
    # шорт»). У общего счёта это главный вопрос дня — какая сторона
    # заплатила за другую; у односторонней книги одна из колонок
    # ПРОЧЕРК, и это её честное состояние, а не ноль. Сторона берётся
    # тем же правилом, что у всех читателей (`rules.row_side`): вторая
    # его копия однажды разошлась бы, и день делился бы не так, как
    # книга торгует.
    side_usd, side_n = {}, {}
    for r in rows:
        d = time.strftime("%Y-%m-%d", time.gmtime(float(r["exit_ts"])))
        day[d] = day.get(d, 0.0) + float(r["usd"])
        cnt[d] = cnt.get(d, 0) + 1
        sd = R.row_side(r)
        side_usd.setdefault(d, {})[sd] = (side_usd.get(d, {}).get(sd, 0.0)
                                          + float(r["usd"]))
        side_n.setdefault(d, {})[sd] = side_n.get(d, {}).get(sd, 0) + 1
        # Сколько строк дня — пересчёт по прошлому. Предикат ТОТ ЖЕ, что
        # делит книгу (`R.ahead`), а не его копия: разойдись они, день
        # в таблице был бы помечен не тем, чем помечен в своде.
        if ahead(r) is not True:
            bt[d] = bt.get(d, 0) + 1
    ks = sorted(day)
    v = np.array([day[k] for k in ks], dtype=float)
    dd = _dd(v, deposit)
    pos = [x for x in v if x > 0]
    # Доля прибыльных ПОЗИЦИЙ и среднее время в сделке. Ничья (ровно
    # ноль) прибыльной не считается — конвенция проекта разрешает её не
    # в свою пользу. Время идёт от первого рунга до выхода: у лестницы
    # доливы живут ВНУТРИ позиции, и считать их отдельными сделками
    # значило бы мерить не то, чем книга торгует.
    wins = sum(1 for r in rows if float(r["usd"]) > 0)
    holds = [(float(r["exit_ts"]) - float(r["at"])) / 3600.0 for r in rows
             if r.get("exit_ts") is not None and r.get("at") is not None]
    best = max(rows, key=lambda r: float(r["usd"]))
    wo = sum(float(r["usd"]) for r in rows if r["sym"] != best["sym"])
    # Концентрация по ДНЯМ — не то же, что по именам: один рыночный
    # эпизод раздаёт деньги десяткам имён сразу, и колонка «без лучшего
    # имени» его не видит. Три дня из трёх вычитать нечего, поэтому там
    # величина НЕ измерена, а не равна нулю.
    top3 = sorted(v, reverse=True)[:3]
    wo3d = (round(float(v.sum() - sum(top3)), 2) if len(ks) > 3 else None)
    # ИЗ ЧЕГО сделана просадка — тот же вопрос, что «из чего сделан
    # плюс», и без него концентрация рассказана наполовину: книга,
    # у которой вся просадка есть ОДИН день, и книга, которая сползает
    # месяц, живут по-разному, а число просадки у них одно.
    i_worst = int(np.argmin(v))
    top3i = list(np.argsort(v)[-3:]) if len(ks) > 3 else []
    sh = _day_shares(v, deposit)
    i_ws = int(np.argmin(sh))
    return {
        "n": len(rows), "days": len(ks),
        "usd": round(float(v.sum()), 2),
        "final": round(float(v.sum()) / float(deposit), 4),
        "max_dd": round(dd, 4),
        "max_dd_usd": round(_dd_usd(v, deposit), 2),
        # Дни — доля СЧЁТА на начало дня (15.10), рядом доллары: медиана
        # дня в $ и худший по доле день — его $ и дата.
        "day_median": round(float(np.median(sh)), 5),
        "day_median_usd": round(float(np.median(v)), 2),
        "day_worst": round(float(sh[i_ws]), 4),
        "day_worst_usd": round(float(v[i_ws]), 2),
        "day_worst_d": ks[i_ws],
        "day_green": round(float(np.mean(v > 0)), 3),
        # Доля прибыльных позиций и среднее время в сделке: день и
        # позиция — разные знаменатели, и «зелёных дней» на вопрос
        # «сколько сделок в плюс» не отвечает.
        "win": round(wins / len(rows), 3),
        "hold_h": (round(float(np.mean(holds)), 1) if holds else None),
        "hold_med_h": (round(float(np.median(holds)), 1) if holds else None),
        # укус: |худший день| / медиана прибыльного дня (мера устойчивости)
        "bite": (round(abs(float(np.min(v))) / float(np.median(pos)), 1)
                 if pos and float(np.median(pos)) > 0 else None),
        "top_sym": best["sym"],
        "usd_wo_top": round(wo, 2),
        "top_day": ks[int(np.argmax(v))],
        "usd_wo_top3d": wo3d,
        "worst_day": ks[i_worst],
        # «не измерено» ≠ ноль: одного дня вычитать не из чего
        "max_dd_wo_worst": (round(_dd(np.delete(v, i_worst), deposit), 4)
                            if len(ks) > 1 else None),
        "max_dd_wo_top3d": (round(_dd(np.delete(v, top3i), deposit), 4)
                            if top3i else None),
        "names": len({r["sym"] for r in rows}),
        # Входов больше, чем позиций: позиция есть лестница, и каждый её
        # долив — свой вход. Считаются числом, чтобы «позиций» и «сделок»
        # нельзя было спутать.
        "fills": sum(len(r.get("fills") or []) or 1 for r in rows),
        # Разбивка по суткам: итог по книге отвечает «сколько всего» и
        # молчит о том, КОГДА — сумма за месяц может стоять на одном дне.
        "days_rows": [{"d": k, "usd": round(float(day[k]), 2),
                       "n": int(cnt.get(k, 0)),
                       "bt": int(bt.get(k, 0)),
                       # сторона без сделок этого дня — прочерк с
                       # названным числом сделок (0), а не ноль денег
                       "long": (None if not side_n.get(k, {}).get("long")
                                else round(side_usd[k]["long"], 2)),
                       "short": (None if not side_n.get(k, {}).get("short")
                                 else round(side_usd[k]["short"], 2)),
                       "n_long": int(side_n.get(k, {}).get("long", 0)),
                       "n_short": int(side_n.get(k, {}).get("short", 0))}
                      for k in ks],
        "n_bt": int(sum(bt.values())),
        # Сколько сделок книги закрыто по КОТИРОВКЕ (хвост ленты
        # продолжен серединой стакана, `tail.py`). Считается там же, где
        # остальные числа книги: вторая реализация на странице разошлась
        # бы с этой, а величина отвечает на вопрос «чем посчитаны деньги»
        # и молчать о ней нельзя.
        "n_tail": int(sum(1 for r in rows if r.get("tail"))),
    }
