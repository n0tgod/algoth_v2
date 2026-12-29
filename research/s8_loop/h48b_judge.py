#!/usr/bin/env python3
"""Суд книги по повтору покупки `h48b` и сверка её правила числом — только чтение.

Критерии объявлены в журнале 29.12 ДО заведения книги и повторены
константами. Окно суда — запись ВПЕРЁД, с `since_ts` манифеста книги.
Деньги — нетто ядра плюс funding Bybit со знаком шорта, равный билет
(мера судов `h24r` и `h24rt`). Вердикт выводит та же функция
(`h24r_judge.judge`), с двумя своими мерами:

  * значимость — t по блокам в двое суток (срок книги), а не по дням:
    сделки на 48 ч перекрываются, и t по дням завышен;
  * база сравнения — шорт СРЕДНЕЙ крипто-монеты записи за те же часы,
    без издержек: вопрос суда — отбор это или просто падающий рынок.
    Книга сравнивается с ней СВОИМ нетто, то есть в невыгодную для себя
    сторону.

Запуск на VPS: run research/s8_loop/h48b_judge.py
"""
import json
import os
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "dca_paper"))
import books as BK                                            # noqa: E402
import buy_repeat_rule as BRR                                 # noqa: E402
import h24_short_real as HR                                   # noqa: E402
import h24_short_repeat as REP                                # noqa: E402
import h24r_judge as J                                        # noqa: E402
import trades as TR                                           # noqa: E402

OUT = os.path.join(HERE, "out")
BOOK = "h48b"

# --- объявлено до заведения книги (журнал 29.12) ----------------------------
COURT_DAYS = J.COURT_DAYS     # 30: суд не раньше
EXTEND_DAYS = J.EXTEND_DAYS   # 30: одно продление, второго нет
MIN_TRADES = 300              # С1
T_MIN = J.T_MIN               # С3: 2.0, по блокам срока
BLOCK_DAYS = BRR.HOLD_H // 24
BASE_NAME = "шорта средней монеты"
MEM_LIMIT_MB = 2500
BACKFILL_MARK = "backfill.json"   # = train.REPEAT_BACKFILL; цикл сюда не импортируется (тяжёлый), равенство держит тест

log = J.log


def block_t(exit_ts, usd, days=BLOCK_DAYS):
    """t по суммам блоков длиной в срок сделки → (t | None, число блоков)."""
    b = {}
    for e, u in zip(exit_ts, usd):
        k = int(float(e) // 86400) // days
        b[k] = b.get(k, 0.0) + float(u)
    t = HR.tstat(np.array(list(b.values())))
    return (None if t is None else round(float(t), 2)), len(b)


def stats(rows):
    """Сводка суда: `h24_short_repeat.stats` плюс t по блокам срока."""
    s = REP.stats(rows)
    if s.get("n", 0) >= 5:
        s["t_block"], s["blocks"] = block_t([r[4] for r in rows], [r[5] / 1e4 * HR.TICKET for r in rows])
    return s


def verdict(own, base, days):
    """→ (вердикт словами, критерии): общая функция судов со своей мерой значимости и базой."""
    return J.judge(own, base, days, min_trades=MIN_TRADES, base_name=BASE_NAME, base_words=BASE_NAME,
                   t_key="t_block", t_name="С3 t блоков")


def rule_check(src_picks, own_picks, since_ts, trades):
    """Правило числом: ноги — шорты имён с повтором покупки ≥ порога, срок 48 ч, прошедшие ноги не потеряны."""
    idx = BRR.index(src_picks)
    src = {((p.get("arm") or "gbm"), p.get("hour"), g.get("sym"))
           for p in src_picks for g in p.get(BRR.SOURCE_SIDE) or []}
    own = {}
    bad, longs, alien = [], 0, 0
    for p in own_picks:
        arm = p.get("arm") or "gbm"
        longs += len(p.get("long") or [])
        for g in p.get(BRR.SIDE) or []:
            k = (arm, p.get("hour"), g.get("sym"))
            n = BRR.count_at(idx, g.get("sym"), p.get("hour"))
            own[k] = n
            if k not in src:
                alien += 1
            if not BRR.passes(n):
                bad.append((arm, p.get("hour"), g.get("sym"), n))
    first = min((BRR.hour_ts(p.get("hour")) for p in own_picks if BRR.hour_ts(p.get("hour"))), default=None)
    start = max(x for x in (since_ts, first) if x is not None) if (since_ts or first) else None
    missed = should = 0
    for p in src_picks:
        h0 = BRR.hour_ts(p.get("hour"))
        # час решается после своего закрытия: книга могла взять только часы, закрытые после заведения
        if h0 is None or start is None or h0 + 3600 < start:
            continue
        arm = p.get("arm") or "gbm"
        for g in p.get(BRR.SOURCE_SIDE) or []:
            if BRR.passes(BRR.count_at(idx, g.get("sym"), h0)):
                should += 1
                if (arm, p.get("hour"), g.get("sym")) not in own:
                    missed += 1
    hold = BRR.HOLD_H * 3600.0
    wrong = sum(1 for t in trades or []
                if t.get("side") != BRR.SIDE
                or (t.get("opened_at") and t.get("closes_at") and not t.get("exit_ts")
                    and abs(float(t["closes_at"]) - float(t["opened_at"]) - hold) > 1.0))
    # Предел убытка: каждая нога несёт его числом; закрытая сделка не теряет больше маржи;
    # ликвидация стоит ровно маржу и случается не позже срока.
    no_cap = sum(1 for p in own_picks for g in p.get(BRR.SIDE) or [] if g.get("cap_up") != BRR.LOSS_CAP_UP)
    shut = [t for t in trades or [] if t.get("state") == "закрыта" and t.get("net_bp") is not None]
    liq = [t for t in shut if t.get("exit_reason") == TR.LIQ_REASON]
    over = sum(1 for t in shut if float(t["net_bp"]) < -TR.LIQ_LOSS_BP - 1e-6)
    liq_bad = sum(1 for t in liq
                  if float(t["net_bp"]) != -TR.LIQ_LOSS_BP
                  or (t.get("opened_at") and t.get("closes_at")
                      and float(t["closes_at"]) - float(t["opened_at"]) > hold + 1.0))
    return {"own_legs": len(own), "below_min": len(bad), "below_examples": bad[:5], "longs": longs,
            "not_in_source": alien, "source_passing": should, "missed": missed, "wrong_hold": wrong,
            "no_cap": no_cap, "liq": len(liq), "over_cap": over, "liq_bad": liq_bad}


def market_base(trades, since_ts, fund_of, say=log):
    """Шорт средней крипто-монеты записи за часы жизни сделок записи вперёд → {n, per_trade_pct}.

    Мера та же, что у замера `long_repeat_h48.py` (К1): ход по часовым
    сводкам от часа входа до часа выхода, среднее по сечению. Сводки не
    читаются или сделок нет — «не измерено», критерий С4 не выполнен.
    """
    import asset_types as AT
    import h24_long_lab as G
    import h24_short_lab as LAB
    import long_repeat_short as RL
    fwd = [RL.as_short(t) for t in trades
           if t.get("side") == BRR.SIDE and t.get("state") == "закрыта" and t.get("opened_at")
           and float(t["opened_at"]) >= since_ts and (t.get("px_live") or t.get("entry_px"))]
    if len(fwd) < 5:
        return {"n": len(fwd), "per_trade_pct": None, "why": "сделок записи вперёд меньше пяти"}
    names = {d for d in os.listdir(HR.SUMMARY_DIR) if os.path.isdir(os.path.join(HR.SUMMARY_DIR, d))}
    M = LAB.Mats(HR.SUMMARY_DIR, names, fields=G.FIELDS, say=lambda *a: None)
    say(f"имён со сводками {len(M.row)}, память {AT.mem_mb():.0f} МБ")
    if AT.mem_mb() > MEM_LIMIT_MB:
        return {"n": len(fwd), "per_trade_pct": None, "why": f"память выше предела {MEM_LIMIT_MB} МБ"}
    tab = RL.table(fwd, M, fund_of, horizon=BRR.HOLD_H)
    own, mean, _med = G.cross_excess(tab, M, AT.Cross(M, AT.instruments()))
    ok = tab.mask & (own == own) & (mean == mean)
    if ok.sum() < 5:
        return {"n": int(ok.sum()), "per_trade_pct": None, "why": "сечение не измерено"}
    return {"n": int(ok.sum()), "per_trade_pct": round(float(-mean[ok].mean()) * 100, 3),
            "own_path_pct": round(float(-own[ok].mean()) * 100, 3),
            "excess_pct": round(float((mean[ok] - own[ok]).mean()) * 100, 3)}


def _u(x):
    return "—" if x is None else f"{x:+,.0f} $".replace(",", " ")


def _line(label, s):
    if s.get("n", 0) < 5:
        return f"| {label} | {s.get('n', 0)} | — | — | — | — | — | — | — | — |"
    return (f"| {label} | {s['n']} | {s['per_trade_pct']:+.2f} % | {_u(s['usd'])} | {s.get('t_block')} ({s.get('blocks')}) | "
            f"{s['t_day']} | {s['names']} | {_u(s['wo_top3_names'])} | {_u(s['worst_day'])} | {s['worst_trade_pct']:+.0f} % |")


def backfill_words(own_dir, man, n_back):
    """Строка отчёта о переносе истории — по отметке переноса, а не по манифесту.

    Манифест пишется ДО переноса: в первый час книги поля `backfill` в нём
    ещё нет, и отчёт 29.12 сказал «истории в книге нет» рядом с 2834
    сделками пересчёта. Отметку (`backfill.json`) кладёт сам перенос.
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


def report(res):
    v, c = res["verdict"], res["criteria"]
    rc, mb = res["rule_check"], res["market"]
    base = ("не измерен — " + str(mb.get("why")) if mb.get("per_trade_pct") is None else
            f"{mb['per_trade_pct']:+.2f} % на сделку по {mb['n']} сделкам; та же монета по тому же пути "
            f"{mb['own_path_pct']:+.2f} %, сверх рынка {mb['excess_pct']:+.2f} %")
    L = ["# Книга по повтору покупки `h48b`: суд записи вперёд", "",
         f"Прогон {res['computed_at']} UTC · книга заведена {res['since']} UTC · записи вперёд {res['days']:.1f} сут · "
         f"билет {HR.TICKET:.0f} $ · funding учтён · срок {BRR.HOLD_H} ч.", "",
         f"**Вердикт: {v}.** " + "; ".join(f"{k} — {'да' if ok else 'НЕТ'}" for k, ok in c.items()) + ".", "",
         f"Шорт средней крипто-монеты за те же часы, без издержек: {base}.", "",
         "| выборка | сделок | на сделку | Σ $ | t блоки (блоков) | t дни | имён | без 3 лучших имён | худший день | худшая сделка |",
         "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|",
         _line("**запись вперёд**", res["own"]), _line("ПЕРЕСЧЁТ до заведения (в суд не входит)", res["own_back"]), "",
         f"Перенос истории: {res['backfill']}.", "",
         f"Касса книги (её собственные билеты, без funding): {res['book_money']}.", "",
         "## Сверка правила числом", "",
         f"- Ног в книге {rc['own_legs']}; с повтором покупки ниже {BRR.MIN}: **{rc['below_min']}**; лонгов в книге: "
         f"**{rc['longs']}**; ног, которых нет среди сигналов источника на покупку: **{rc['not_in_source']}**.",
         f"- Ног источника, прошедших порог с часа заведения: {rc['source_passing']}; не попало в книгу: **{rc['missed']}**.",
         f"- Сделок не шортом или со сроком не {BRR.HOLD_H} ч: **{rc['wrong_hold']}**.",
         f"- Предел убытка (вход × {1 + BRR.LOSS_CAP_UP:.2f}): ног без предела в записи **{rc['no_cap']}**; закрыто "
         f"пределом {rc['liq']}; из них не ровно −100 % маржи или позже срока: **{rc['liq_bad']}**; закрытых с убытком "
         f"больше маржи: **{rc['over_cap']}**.", ""]
    if (rc["below_min"] or rc["longs"] or rc["missed"] or rc["not_in_source"] or rc["wrong_hold"]
            or rc["no_cap"] or rc["liq_bad"] or rc["over_cap"]):
        L += ["**ВНИМАНИЕ: правило в записи нарушено — числа выше не судятся, пока причина не названа.**", ""]
    return "\n".join(L)


def main():
    import side_split as SS                                   # noqa: E402
    own_dir = os.path.join(OUT, BK.dirs()[BOOK])
    src_dir = os.path.join(OUT, BK.dirs()[BRR.SOURCE_KEY])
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
    wrong = {k: (man.get(k), w) for k, w in (("buy_repeat_min", BRR.MIN), ("buy_repeat_window_h", BRR.WINDOW_H),
                                             ("buy_repeat_source_side", BRR.SOURCE_SIDE),
                                             ("buy_repeat_side", BRR.SIDE), ("buy_repeat_hold_h", BRR.HOLD_H),
                                             ("horizon_h", BRR.HOLD_H)) if man.get(k) != w}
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
    own_tr = own_tr or []
    src_picks = J.read_jsonl(os.path.join(src_dir, "picks.jsonl"))
    own_picks = J.read_jsonl(os.path.join(own_dir, "picks.jsonl"))
    log(f"выборов источника {len(src_picks)}, книги {len(own_picks)}; сделок книги {len(own_tr)}")
    since = float(since)
    days = (time.time() - since) / 86400.0
    own = stats(J.rows_of(own_tr, fund_of, since))
    own_back = stats(J.rows_of(own_tr, fund_of, None, before_ts=since))
    try:
        market = market_base(own_tr, since, fund_of)
    except Exception as e:                                    # noqa: BLE001
        market = {"n": 0, "per_trade_pct": None, "why": f"{type(e).__name__}: {e}"}
    backfill = backfill_words(own_dir, man, own_back.get("n"))
    v, crit = verdict(own, market, days)
    money = []
    for arm in ("gbm", "nn"):
        try:
            with open(os.path.join(own_dir, f"account_{arm}.json"), encoding="utf-8") as f:
                acc = json.load(f)
            money.append(f"{arm} {acc.get('balance'):.0f} $ при старте {acc.get('start'):.0f} $")
        except (OSError, ValueError, TypeError):
            money.append(f"{arm} — счёта нет")
    res = {"computed_at": time.strftime("%Y-%m-%d %H:%M", time.gmtime()),
           "since": time.strftime("%Y-%m-%d %H:%M", time.gmtime(since)), "days": round(days, 2),
           "own": own, "own_back": own_back, "market": market, "backfill": backfill,
           "verdict": v, "criteria": crit, "book_money": "; ".join(money),
           "rule_check": rule_check(src_picks, own_picks, since, own_tr)}
    text = report(res)
    for name, body in (("H48B-judge.json", json.dumps(res, ensure_ascii=False, default=str)), ("H48B-judge.md", text)):
        p = os.path.join(OUT, name)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(p + ".tmp", p)
    print(text)
    subprocess.run([os.path.join(ROOT, "tools", "publish.sh"), "S8: суд книги по повтору покупки h48b (H48B-judge)"],
                   cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
