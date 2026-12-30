#!/usr/bin/env python3
"""Суд книги по обороту `h24rt` и сверка её правила числом — только чтение.

Критерии объявлены в журнале 29.12 ДО заведения книги и повторены
константами. Окно суда — запись ВПЕРЁД, с `since_ts` манифеста книги.
Мера та же, что у суда `h24r`: нетто ядра плюс funding Bybit, равный
билет; база сравнения — книга по повтору `h24r` за то же окно. Вердикт
выводит та же функция (`h24r_judge.judge`), со своим порогом сделок.

Сверка правила: место каждой взятой ноги пересчитывается по сводкам
заново (тем же `turn_rule.py`, дорогой замера, а не цикла) и сверяется
с порогом и с местом, записанным циклом в выбор.

Запуск на VPS: run research/s8_loop/h24rt_judge.py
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
import turn_rule as TRN                                       # noqa: E402
import h24r_judge as J                                        # noqa: E402

OUT = os.path.join(HERE, "out")
BOOK = "h24rt"

# --- объявлено до заведения книги (журнал 29.12) ----------------------------
MIN_TRADES = 150          # С1: у книги вдвое меньше ног, чем у `h24r` (там 300)
BASE_NAME = "книги по повтору"

log = J.log


def rule_check(src_picks, own_picks, since_ts, rank_of):
    """Правило числом: взятые ноги стоят в топе и есть в источнике; прошедшие ноги источника не потеряны.

    `rank_of(имя, час)` — место по обороту, пересчитанное заново. Место,
    записанное циклом в выбор (`turn_rank`), сверяется с ним отдельным
    числом: расхождение — не нарушение правила само по себе (сводку часа
    могли пересвести, разметку площадки — обновить), но обязано быть видно.
    """
    src = {}
    for p in src_picks:
        arm = p.get("arm") or "gbm"
        for g in p.get(RPT.SIDE) or []:
            src[(arm, p.get("hour"), g.get("sym"))] = True
    own = {}
    over, alien, differ, longs = [], 0, 0, 0
    for p in own_picks:
        arm = p.get("arm") or "gbm"
        longs += len(p.get("long") or [])
        rec = p.get("turn_rank") or {}
        for g in p.get(RPT.SIDE) or []:
            k = (arm, p.get("hour"), g.get("sym"))
            r = rank_of(g.get("sym"), p.get("hour"))
            own[k] = r
            if not TRN.passes(r):
                over.append((arm, p.get("hour"), g.get("sym"), r))
            if k not in src:
                alien += 1
            if rec.get(g.get("sym")) != r:
                differ += 1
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
            if TRN.passes(rank_of(g.get("sym"), p.get("hour"))):
                should += 1
                if (arm, p.get("hour"), g.get("sym")) not in own:
                    missed += 1
    return {"own_legs": len(own), "over_top": len(over), "over_examples": over[:5], "longs": longs,
            "not_in_source": alien, "rank_differs": differ, "source_passing": should, "missed": missed}


def report(res):
    v, c = res["verdict"], res["criteria"]
    rc = res["rule_check"]
    L = ["# Книга по обороту `h24rt`: суд записи вперёд", "",
         f"Прогон {res['computed_at']} UTC · книга заведена {res['since']} UTC · записи вперёд {res['days']:.1f} сут · "
         f"билет {J.HR.TICKET:.0f} $ · funding учтён.", "",
         f"**Вердикт: {v}.** " + "; ".join(f"{k} — {'да' if ok else 'НЕТ'}" for k, ok in c.items()) + ".", "",
         "| выборка, запись вперёд | сделок | на сделку | Σ $ | t дни | имён | без 3 лучших имён | худший день | худшая сделка |",
         "|---|--:|--:|--:|--:|--:|--:|--:|--:|",
         J._line("**книга по обороту, топ-20**", res["own"]), J._line("книга по повтору", res["base"]), "",
         "| выборка, ПЕРЕСЧЁТ до заведения (в суд не входит) | сделок | на сделку | Σ $ | t дни | имён | без 3 лучших имён | худший день | худшая сделка |",
         "|---|--:|--:|--:|--:|--:|--:|--:|--:|",
         J._line("книга по обороту, топ-20", res["own_back"]), J._line("книга по повтору", res["base_back"]), "",
         f"Перенос истории: {res['backfill']}.", "",
         f"Касса книги (её собственные билеты, без funding): {res['book_money']}. "
         f"Касса книги по повтору: {res['base_money']}.", "",
         "## Сверка правила числом", "",
         f"- Ног в книге {rc['own_legs']}; из них вне топ-{TRN.TOP} при пересчёте: **{rc['over_top']}**; "
         f"нет в источнике: **{rc['not_in_source']}**; лонгов: **{rc['longs']}**.",
         f"- Ног источника в топ-{TRN.TOP} с часа заведения: {rc['source_passing']}; не попало в книгу: **{rc['missed']}**.",
         f"- Место, записанное циклом, расходится с пересчётом у {rc['rank_differs']} ног.",
         J.guard_line(res["guard"]), ""]
    if rc["over_top"] or rc["longs"] or rc["missed"] or rc["not_in_source"] or J.guard_bad(res["guard"]):
        L += ["**ВНИМАНИЕ: правило в записи нарушено — числа выше не судятся, пока причина не названа.**", ""]
    return "\n".join(L)


def money_of(mdir):
    out = []
    for arm in ("gbm", "nn"):
        try:
            with open(os.path.join(mdir, f"account_{arm}.json"), encoding="utf-8") as f:
                acc = json.load(f)
            out.append(f"{arm} {acc.get('balance'):.0f} $ при старте {acc.get('start'):.0f} $")
        except (OSError, ValueError, TypeError):
            out.append(f"{arm} — счёта нет")
    return "; ".join(out)


def main():
    import side_split as SS                                   # noqa: E402
    own_dir = os.path.join(OUT, BK.dirs()[BOOK])
    src_dir = os.path.join(OUT, BK.dirs()[TRN.SOURCE_KEY])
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
    wrong = {k: (man.get(k), w) for k, w in (("turn_top", TRN.TOP), ("turn_window_h", TRN.WINDOW_H),
                                             ("turn_min_hours", TRN.MIN_HOURS), ("repeat_min", RPT.MIN),
                                             *J.SGR.RULES.items())
             if man.get(k) != w}
    if wrong:
        print(f"манифест книги писан другим правилом: {wrong} — суда нет")
        return
    import costs as C                                         # noqa: E402
    ctx = C.context(log=log)
    if ctx.get("error") or not ctx.get("funding"):
        print(f"funding не загружен: {ctx.get('error')} — суда нет")
        return
    funding, to_asset = ctx["funding"], ctx["to_asset"]
    fund_of = lambda s, a, b: J.HR.funding_bp(funding.get(to_asset.get(s, s)), a, b)   # noqa: E731
    own_tr, _ = SS.load_trades(own_dir, log=lambda *a: None)
    src_tr, _ = SS.load_trades(src_dir, log=lambda *a: None)
    own_tr, src_tr = own_tr or [], src_tr or []
    src_picks = J.read_jsonl(os.path.join(src_dir, "picks.jsonl"))
    own_picks = J.read_jsonl(os.path.join(own_dir, "picks.jsonl"))
    log(f"выборов источника {len(src_picks)}, книги {len(own_picks)}; сделок источника {len(src_tr)}, книги {len(own_tr)}")
    # место по обороту — дорогой замера: сводки с диска, а не матрицы цикла
    import asset_types as AT                                  # noqa: E402
    import turn_rank_test as TRT                              # noqa: E402
    names = {d for d in os.listdir(J.HR.SUMMARY_DIR) if os.path.isdir(os.path.join(J.HR.SUMMARY_DIR, d))}
    M = AT.LAB.Mats(J.HR.SUMMARY_DIR, names)
    X = AT.Cross(M, AT.instruments())
    rank_of = lambda sym, hour: TRT.rank_before(X, M, sym, hour)                       # noqa: E731
    days = (time.time() - float(since)) / 86400.0
    own = J.REP.stats(J.rows_of(own_tr, fund_of, since))
    base = J.REP.stats(J.rows_of(src_tr, fund_of, since))
    own_back = J.REP.stats(J.rows_of(own_tr, fund_of, None, before_ts=since))
    base_back = J.REP.stats(J.rows_of(src_tr, fund_of, None, before_ts=since))
    bf = man.get("backfill")
    backfill = (f"выборов {bf.get('picks')}, ног {bf.get('legs')}, до часа {bf.get('before_hour')}"
                if isinstance(bf, dict) else "не делался — истории в книге нет")
    verdict, crit = J.judge(own, base, days, min_trades=MIN_TRADES, base_name=BASE_NAME,
                            base_words=BASE_NAME)
    res = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()),
           "since": time.strftime("%Y-%m-%d %H:%M", time.gmtime(float(since))), "days": round(days, 2),
           "own": own, "base": base, "own_back": own_back, "base_back": base_back, "backfill": backfill,
           "verdict": verdict, "criteria": crit, "book_money": money_of(own_dir), "base_money": money_of(src_dir),
           "rule_check": rule_check(src_picks, own_picks, float(since), rank_of),
           "guard": J.guard_check(own_picks, own_tr)}
    text = report(res)
    for name, body in (("H24RT-judge.json", json.dumps(res, ensure_ascii=False, default=str)),
                       ("H24RT-judge.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: суд книги по обороту h24rt (H24RT-judge)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
