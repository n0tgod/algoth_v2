#!/usr/bin/env python3
"""Суд книги по повтору `h24r` и сверка её правила числом — только чтение.

Критерии объявлены в журнале 28.12 ДО заведения книги и повторены
константами. Окно суда — запись ВПЕРЁД, с `since_ts` манифеста книги.
Деньги — нетто ядра плюс funding Bybit, равный билет (та же мера, что у
замера `h24_short_repeat.py`); деньги кассы книги печатаются рядом.

Запуск на VPS: run research/s8_loop/h24r_judge.py
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "dca_paper"))
import books as BK                                            # noqa: E402
import repeat_rule as RPT                                     # noqa: E402
import short_guard_rule as SGR                                # noqa: E402
import h24_short_real as HR                                   # noqa: E402
import h24_short_repeat as REP                                # noqa: E402
import trades as TR                                           # noqa: E402

OUT = os.path.join(HERE, "out")

# --- объявлено до заведения книги -------------------------------------------
COURT_DAYS = 30           # суд не раньше
EXTEND_DAYS = 30          # одно продление, второго нет
MIN_TRADES = 300          # С1
T_MIN = 2.0               # С3


def log(msg):
    print(f"[{time.strftime('%H:%M:%S', time.gmtime())}] {msg}", flush=True)


def read_jsonl(path):
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        pass
    return out


def rule_check(src_picks, own_picks, since_ts):
    """Правило числом: взятые ноги проходят порог; прошедшие ноги источника не потеряны."""
    idx = RPT.index(src_picks)
    own = {}
    bad, longs = [], 0
    for p in own_picks:
        arm = p.get("arm") or "gbm"
        longs += len(p.get("long") or [])
        for g in p.get(RPT.SIDE) or []:
            n = RPT.count_at(idx, g.get("sym"), p.get("hour"))
            own[(arm, p.get("hour"), g.get("sym"))] = n
            if n < RPT.MIN:
                bad.append((arm, p.get("hour"), g.get("sym"), n))
    first = min((RPT.hour_ts(p.get("hour")) for p in own_picks if RPT.hour_ts(p.get("hour"))), default=None)
    start = max(x for x in (since_ts, first) if x is not None) if (since_ts or first) else None
    missed = should = 0
    for p in src_picks:
        h0 = RPT.hour_ts(p.get("hour"))
        # час решается после своего закрытия: книга могла взять только часы, закрытые после заведения
        if h0 is None or start is None or h0 + 3600 < start:
            continue
        arm = p.get("arm") or "gbm"
        for g in p.get(RPT.SIDE) or []:
            if RPT.count_at(idx, g.get("sym"), h0) >= RPT.MIN:
                should += 1
                if (arm, p.get("hour"), g.get("sym")) not in own:
                    missed += 1
    return {"own_legs": len(own), "below_min": len(bad), "below_examples": bad[:5], "longs": longs,
            "source_passing": should, "missed": missed}


def guard_check(own_picks, own_trades):
    """Дальний жёсткий уровень числом: каждая нога его несёт, ни одна сделка не хуже −300 %."""
    no_cap = sum(1 for p in own_picks for g in p.get(SGR.SIDE) or []
                 if g.get("cap_up") != SGR.CAP_UP or g.get("cap_loss_bp") != SGR.LOSS_BP)
    shut = [t for t in own_trades if t.get("state") == "закрыта" and t.get("net_bp") is not None]
    liq = [t for t in shut if t.get("exit_reason") == TR.LIQ_REASON]
    return {"no_cap": no_cap, "liq": len(liq),
            "liq_bad": sum(1 for t in liq if float(t["net_bp"]) != -SGR.LOSS_BP),
            "over_cap": sum(1 for t in shut if float(t["net_bp"]) < -SGR.LOSS_BP - 1e-6)}


def guard_bad(g):
    return bool(g["no_cap"] or g["liq_bad"] or g["over_cap"])


def guard_line(g):
    return (f"- Жёсткий уровень (вход × {1 + SGR.CAP_UP:.2f}, потеря {SGR.LOSS_BP / 100:.0f} %): ног без уровня **{g['no_cap']}**; "
            f"закрыто уровнем {g['liq']}, из них не ровно на потере **{g['liq_bad']}**; сделок хуже предела **{g['over_cap']}**.")


def history_agreement(src_picks, src_trades):
    """Совпадает ли правило по выборам с признаком замера (счёт по сделкам листа) на истории источника."""
    idx = RPT.index(src_picks)
    shorts = [t for t in src_trades if t.get("side") == "short" and t.get("opened_at")]
    feats = REP.enrich(shorts, shorts)
    same = both = only_rule = only_meas = 0
    for t, f in zip(shorts, feats):
        a = RPT.count_at(idx, t["sym"], t.get("hour")) >= RPT.MIN
        b = f["rep_all"] >= REP.REP_MIN
        same += a == b
        both += a and b
        only_rule += a and not b
        only_meas += b and not a
    n = len(shorts)
    return {"n": n, "same_share": round(same / n, 4) if n else None, "both": both,
            "only_rule": only_rule, "only_measure": only_meas}


BACKFILL_MARK = "backfill.json"   # = train.REPEAT_BACKFILL; цикл сюда не импортируется (тяжёлый), равенство держит тест


def backfill_words(own_dir, man, n_back):
    """Строка отчёта о переносе истории — по отметке переноса, а не по манифесту.

    Манифест пишется ДО переноса: в первый час книги поля `backfill` в нём
    ещё нет, и отчёт 29.12 сказал «истории в книге нет» рядом с 2834
    сделками пересчёта. Отметку (`backfill.json`) кладёт сам перенос.
    Одна функция на три суда (30.12): суды `h24r` и `h24rt` читали манифест
    и после перезапуска книг повторили ту же фразу рядом с 4038 сделками.
    """
    bf = None
    try:
        with open(os.path.join(own_dir, BACKFILL_MARK), encoding="utf-8") as f:
            bf = json.load(f)
    except (OSError, ValueError):
        bf = man.get("backfill")
    if isinstance(bf, dict):
        return f"выборов {bf.get('picks')}, ног {bf.get('legs')}, до часа {bf.get('before_hour')}"
    if n_back:
        return f"отметки переноса нет, а сделок до заведения {n_back} — отметка не прочитана"
    return "не делался — истории в книге нет"


def rows_of(trades, fund_of, since_ts, before_ts=None):
    """Закрытые шорты со входом в [since_ts, before_ts): запись вперёд либо пересчёт до заведения."""
    out = []
    for t in trades:
        if t.get("side") != "short" or t.get("state") != "закрыта" or t.get("net_bp") is None:
            continue
        if not t.get("opened_at") or (since_ts and float(t["opened_at"]) < since_ts):
            continue
        if before_ts and float(t["opened_at"]) >= before_ts:
            continue
        a, e = HR.t_in_of(t), HR.t_out_of(t)
        # Нога, закрытая пределом убытка, теряет ровно маржу: funding уже внутри.
        fb = 0.0 if t.get("exit_reason") == TR.LIQ_REASON else fund_of(t["sym"], a, e)
        out.append((t["sym"], t["sym"], float(t["opened_at"]), a, e, float(t["net_bp"]) + (fb or 0.0)))
    return out


def judge(own, base, days, min_trades=MIN_TRADES, base_name="шортов 24 ч",
          base_words="обычных шортов", t_key="t_day", t_name="С3 t дней"):
    """→ (вердикт словами, критерии). Вердикт выводится из чисел.

    Умолчания — суд `h24r`. Суд книги по обороту (`h24rt_judge.py`) зовёт
    ту же функцию со своим порогом сделок и своей базой сравнения: второй
    копии правила вердикта быть не должно. Суд книги со сроком 48 ч
    (`h48b_judge.py`) называет ещё и меру значимости — по блокам срока:
    её сделки перекрываются, и t по дням был бы завышен.
    """
    c4 = f"С4 выше {base_name}"
    c = {"С1 сделок": own.get("n", 0) >= min_trades,
         "С2 Σ > 0": (own.get("usd") or 0) > 0,
         t_name: (own.get(t_key) or 0) >= T_MIN,
         c4: (own.get("per_trade_pct") is not None and base.get("per_trade_pct") is not None
              and own["per_trade_pct"] > base["per_trade_pct"]),
         "С5 без 3 лучших имён": (own.get("wo_top3_names") or 0) > 0}
    if days < COURT_DAYS:
        return f"рано: записи вперёд {days:.1f} сут из {COURT_DAYS}", c
    if all(c.values()):
        return "гипотеза ПОДТВЕРЖДЕНА записью вперёд", c
    if not c["С2 Σ > 0"] or not c[c4]:
        return f"гипотеза ЗАКРЫТА: плюса нет или он не выше {base_words}", c
    if days < COURT_DAYS + EXTEND_DAYS:
        return f"плюс есть, значимости нет: единственное продление до {COURT_DAYS + EXTEND_DAYS} сут", c
    return "гипотеза ЗАКРЫТА: продление не дало значимости", c


def _u(x):
    return "—" if x is None else f"{x:+,.0f} $".replace(",", " ")


def _line(label, s):
    if s.get("n", 0) < 5:
        return f"| {label} | {s.get('n', 0)} | — | — | — | — | — | — | — |"
    return (f"| {label} | {s['n']} | {s['per_trade_pct']:+.2f} % | {_u(s['usd'])} | {s['t_day']} | {s['names']} | "
            f"{_u(s['wo_top3_names'])} | {_u(s['worst_day'])} | {s['worst_trade_pct']:+.0f} % |")


def report(res):
    v, c = res["verdict"], res["criteria"]
    rc, ha = res["rule_check"], res["history"]
    L = ["# Книга по повтору `h24r`: суд записи вперёд", "",
         f"Прогон {res['computed_at']} UTC · книга заведена {res['since']} UTC · записи вперёд {res['days']:.1f} сут · билет {HR.TICKET:.0f} $ · funding учтён.", "",
         f"**Вердикт: {v}.** " + "; ".join(f"{k} — {'да' if ok else 'НЕТ'}" for k, ok in c.items()) + ".", "",
         "| выборка, запись вперёд | сделок | на сделку | Σ $ | t дни | имён | без 3 лучших имён | худший день | худшая сделка |",
         "|---|--:|--:|--:|--:|--:|--:|--:|--:|",
         _line("**книга по повтору**", res["own"]), _line("все шорты книги 24 ч", res["base"]), "",
         "| выборка, ПЕРЕСЧЁТ до заведения (в суд не входит) | сделок | на сделку | Σ $ | t дни | имён | без 3 лучших имён | худший день | худшая сделка |",
         "|---|--:|--:|--:|--:|--:|--:|--:|--:|",
         _line("книга по повтору", res["own_back"]), _line("все шорты книги 24 ч", res["base_back"]), "",
         f"Перенос истории: {res['backfill']}.", "",
         f"Касса книги (её собственные билеты, без funding): {res['book_money']}.", "",
         "## Сверка правила числом", "",
         f"- Ног в книге {rc['own_legs']}; из них ниже порога {RPT.MIN}: **{rc['below_min']}**; лонгов в книге: **{rc['longs']}**.",
         f"- Ног источника, прошедших порог с часа заведения: {rc['source_passing']}; не попало в книгу: **{rc['missed']}**.",
         f"- Правило по выборам против признака замера на истории книги 24 ч: совпадает у {ha['same_share']:.1%} из {ha['n']} шортов "
         f"(оба «да» {ha['both']}, только правило {ha['only_rule']}, только замер {ha['only_measure']}).",
         guard_line(res["guard"]), ""]
    if rc["below_min"] or rc["longs"] or rc["missed"] or guard_bad(res["guard"]):
        L += ["**ВНИМАНИЕ: правило в записи нарушено — числа выше не судятся, пока причина не названа.**", ""]
    return "\n".join(L)


def main():
    import side_split as SS                                   # noqa: E402
    own_dir = os.path.join(OUT, BK.dirs()["h24r"])
    src_dir = os.path.join(OUT, BK.dirs()[RPT.SOURCE_KEY])
    try:
        with open(os.path.join(own_dir, "manifest.json"), encoding="utf-8") as f:
            man = json.load(f) or {}
    except (OSError, ValueError):
        print(f"манифеста книги нет ({own_dir}) — книга ещё не заведена циклом; суда нет")
        return
    since = man.get("since_ts")
    if not since:
        print("в манифесте нет since_ts — начало записи вперёд неизвестно; суда нет")
        return
    wrong = {k: (man.get(k), w) for k, w in (("repeat_min", RPT.MIN), ("repeat_window_h", RPT.WINDOW_H),
                                             ("repeat_side", RPT.SIDE), *SGR.RULES.items()) if man.get(k) != w}
    if wrong:
        print(f"манифест книги писан другим правилом: {wrong} — суда нет")
        return
    import costs as C                                         # noqa: E402
    ctx = C.context(log=log)
    if ctx.get("error") or not ctx.get("funding"):
        print(f"funding не загружен: {ctx.get('error')} — суда нет")
        return
    funding, to_asset = ctx["funding"], ctx["to_asset"]
    fund_of = lambda s, a, b: HR.funding_bp(funding.get(to_asset.get(s, s)), a, b)   # noqa: E731
    own_tr, _ = SS.load_trades(own_dir, log=lambda *a: None)
    src_tr, _ = SS.load_trades(src_dir, log=lambda *a: None)
    own_tr, src_tr = own_tr or [], src_tr or []
    src_picks = read_jsonl(os.path.join(src_dir, "picks.jsonl"))
    own_picks = read_jsonl(os.path.join(own_dir, "picks.jsonl"))
    log(f"выборов источника {len(src_picks)}, книги {len(own_picks)}; сделок источника {len(src_tr)}, книги {len(own_tr)}")
    days = (time.time() - float(since)) / 86400.0
    own = REP.stats(rows_of(own_tr, fund_of, since))
    base = REP.stats(rows_of(src_tr, fund_of, since))
    own_back = REP.stats(rows_of(own_tr, fund_of, None, before_ts=since))
    base_back = REP.stats(rows_of(src_tr, fund_of, None, before_ts=since))
    backfill = backfill_words(own_dir, man, own_back.get("n"))
    verdict, crit = judge(own, base, days)
    money = []
    for arm in ("gbm", "nn"):
        try:
            with open(os.path.join(own_dir, f"account_{arm}.json"), encoding="utf-8") as f:
                acc = json.load(f)
            money.append(f"{arm} {acc.get('balance'):.0f} $ при старте {acc.get('start'):.0f} $")
        except (OSError, ValueError, TypeError):
            money.append(f"{arm} — счёта нет")
    res = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()),
           "since": time.strftime("%Y-%m-%d %H:%M", time.gmtime(float(since))), "days": round(days, 2),
           "own": own, "base": base, "own_back": own_back, "base_back": base_back, "backfill": backfill,
           "verdict": verdict, "criteria": crit, "book_money": "; ".join(money),
           "rule_check": rule_check(src_picks, own_picks, float(since)),
           "guard": guard_check(own_picks, own_tr),
           "history": history_agreement(src_picks, src_tr)}
    text = report(res)
    for name, body in (("H24R-judge.json", json.dumps(res, ensure_ascii=False, default=str)), ("H24R-judge.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: суд книги по повтору h24r (H24R-judge)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
