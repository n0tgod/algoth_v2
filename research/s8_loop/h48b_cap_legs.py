"""Сверка книги `h48b` с пределом убытка против её же записи БЕЗ предела.

Вопрос (30.12): после выкладки предела пересчёт истории книги дал
+9 133 $ на билете 100 $ вместо +11 434 $, а замер `buy_repeat_cap.py`
обещал закрытым сделкам потерю около 380 $ на 2461 сигнале. Журнал
29.12 называл расхождение больше объяснимого кассой поводом искать
дефект. Здесь разница раскладывается по ногам: та же нога (рука, имя,
час входа) в архиве `model_h48b.rules-v1` и в новой книге.

Ожидание, названное до прогона:
- ног с изменившимся исходом, которые НЕ закрыты пределом и были закрыты
  раньше, — 0 (иначе правка тронула не только предел);
- цена предела на ногах, закрытых и раньше, — порядка 380 $ × 2843 / 2461
  ≈ 440 $; больше 880 $ — назвать ноги, которые её дали;
- остальная разница — ноги, открытые на 29.12 (MAGMA), закрытые теперь
  по −100 %.

Только чтение: ни книга, ни архив не трогаются. Деньги — как в суде
(`h24r_judge.rows_of`): net_bp книги плюс funding, у ликвидации funding
внутри.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "dca_paper"))
import books as BK                                            # noqa: E402
import buy_repeat_rule as BRR                                 # noqa: E402
import h24_short_real as HR                                   # noqa: E402
import trades as TR                                           # noqa: E402

OUT = os.path.join(HERE, "out")
BOOK = "h48b"
OLD_SUFFIX = ".rules-v1"
EXPECT_COST = 440.0     # $ на билете 100 $, см. заголовок
TOP = 12


def key_of(t):
    return (t.get("arm") or "gbm", t.get("sym"), int(round(float(t.get("opened_at") or 0))))


def usd_of(t, fund_of):
    """Деньги закрытой ноги мерой суда; None — нога не закрыта."""
    if t.get("state") != "закрыта" or t.get("net_bp") is None:
        return None
    liq = t.get("exit_reason") == TR.LIQ_REASON
    fb = 0.0 if liq else (fund_of(t["sym"], HR.t_in_of(t), HR.t_out_of(t)) or 0.0)
    return (float(t["net_bp"]) + fb) / 1e4 * HR.TICKET


def split(new, old, fund_of):
    """→ разбор разницы по ногам; чистая функция, проверяется тестом."""
    o = {key_of(t): t for t in old if t.get("side") == "short"}
    n = {key_of(t): t for t in new if t.get("side") == "short"}
    res = {"legs_new": len(n), "legs_old": len(o), "only_new": len(set(n) - set(o)),
           "only_old": len(set(o) - set(n)),
           "cap_was_closed": [], "cap_was_open": [], "cap_no_pair": [],
           "term_now_closed": [], "changed_other": [], "sum_new": 0.0, "sum_old": 0.0}
    for k, t in o.items():
        u = usd_of(t, fund_of)
        if u is not None:
            res["sum_old"] += u
    for k, t in n.items():
        u = usd_of(t, fund_of)
        if u is None:
            continue
        res["sum_new"] += u
        liq = t.get("exit_reason") == TR.LIQ_REASON
        p = o.get(k)
        uo = usd_of(p, fund_of) if p is not None else None
        row = (k[0], k[1], k[2], uo, u)
        if p is None:
            (res["cap_no_pair"] if liq else res["term_now_closed"]).append(row)
        elif liq:
            (res["cap_was_open"] if uo is None else res["cap_was_closed"]).append(row)
        elif uo is None:
            res["term_now_closed"].append(row)
        elif abs(uo - u) > 0.005:
            res["changed_other"].append(row)
    return res


def in_measure(new, src):
    """Ноги, закрытые пределом: была ли та же нога в выборке замера `buy_repeat_cap.py`.

    Замер брал ЗАКРЫТЫЕ лонги книги-источника с ценой входа (`HR.entry_px`);
    книга берёт каждый выбор источника. → {имя: [ног с пределом, из них в
    источнике нет, не закрыта в источнике, без цены входа, годных замеру,
    медиана отношения цены входа книги к цене входа источника]}.
    """
    s = {(t.get("arm") or "gbm", t.get("sym"), t.get("hour")): t for t in src if t.get("side") == "long"}
    out = {}
    for t in new:
        if t.get("side") != "short" or t.get("exit_reason") != TR.LIQ_REASON:
            continue
        x = out.setdefault(t["sym"], [0, 0, 0, 0, 0, []])
        x[0] += 1
        q = s.get((t.get("arm") or "gbm", t.get("sym"), t.get("hour")))
        if q is None:
            x[1] += 1
            continue
        if q.get("state") != "закрыта" or q.get("net_bp") is None:
            x[2] += 1
            continue
        pq, pn = HR.entry_px(q), HR.entry_px(t)
        if not pq:
            x[3] += 1
            continue
        x[4] += 1
        if pn:
            x[5].append(pn / pq)
    for x in out.values():
        r = sorted(x[5])
        x[5] = round(r[len(r) // 2], 4) if r else None
    return out


def top_rise(close, high, h1, hold, px):
    """Наибольший рост от входа за срок: в часе входа `h1` — закрытие, дальше максимум часа. None — пути нет."""
    best = None
    for k in range(max(h1, 0), min(h1 + hold, len(close))):
        c = float(close[k])
        top = c if c == c else None
        if k > h1:
            hi = float(high[k])
            if hi == hi and (top is None or hi > top):
                top = hi
        if top is not None and (best is None or top > best):
            best = top
    return None if best is None else best / px - 1.0


def by_sym(rows):
    d = {}
    for _a, s, _h, uo, u in rows:
        x = d.setdefault(s, [0, 0.0, 0.0])
        x[0] += 1
        x[1] += (uo or 0.0)
        x[2] += u
    return sorted(d.items(), key=lambda kv: kv[1][2] - kv[1][1])


def main():
    import side_split as SS                                   # noqa: E402
    import costs as C                                         # noqa: E402
    new_dir = os.path.join(OUT, BK.dirs()[BOOK])
    old_dir = new_dir + OLD_SUFFIX
    if not os.path.isdir(old_dir):
        print(f"архива {old_dir} нет — сверять не с чем")
        return
    ctx = C.context(log=lambda *a: None)
    if ctx.get("error") or not ctx.get("funding"):
        print(f"funding не загружен: {ctx.get('error')} — сверки нет, нулём не подменяется")
        return
    funding, to_asset = ctx["funding"], ctx["to_asset"]
    fund_of = lambda s, a, b: HR.funding_bp(funding.get(to_asset.get(s, s)), a, b)   # noqa: E731
    new, _ = SS.load_trades(new_dir, log=print)
    old, _ = SS.load_trades(old_dir, log=print)
    if not new or not old:
        print(f"сделки не прочитаны: новая {len(new or [])}, архив {len(old or [])}")
        return
    r = split(new, old, fund_of)
    print(f"прогон {time.strftime('%Y-%m-%d %H:%M', time.gmtime())} UTC · билет {HR.TICKET:.0f} $ · funding учтён")
    print(f"ног: новая книга {r['legs_new']}, архив {r['legs_old']}; только в новой {r['only_new']}, только в архиве {r['only_old']}")
    print(f"Σ закрытых: архив {r['sum_old']:+.0f} $, новая {r['sum_new']:+.0f} $, разница {r['sum_new'] - r['sum_old']:+.0f} $")
    parts = (("предел на ногах, закрытых и раньше", "cap_was_closed"),
             ("предел на ногах, открытых в архиве", "cap_was_open"),
             ("предел на ногах без пары в архиве", "cap_no_pair"),
             ("закрыты сроком теперь, в архиве открыты или нет", "term_now_closed"),
             ("исход сменился БЕЗ предела (ожидание 0)", "changed_other"))
    total = 0.0
    for label, k in parts:
        rows = r[k]
        was = sum((x[3] or 0.0) for x in rows)
        now = sum(x[4] for x in rows)
        total += now - was
        print(f"- {label}: ног {len(rows)}, было {was:+.0f} $, стало {now:+.0f} $, вклад {now - was:+.0f} $")
    print(f"сумма вкладов {total:+.0f} $ против разницы {r['sum_new'] - r['sum_old']:+.0f} $")
    cost = -sum(x[4] - (x[3] or 0.0) for x in r["cap_was_closed"])
    word = "в ожидании" if cost <= 2 * EXPECT_COST else "ВЫШЕ ожидания вдвое и более"
    print(f"цена предела на прежде закрытых ногах: {cost:.0f} $ при ожидании около {EXPECT_COST:.0f} $ — {word}")
    for label, k in parts[:3]:
        if not r[k]:
            continue
        print(f"\n{label}, по именам (хуже сверху):")
        for s, (c, was, now) in by_sym(r[k])[:TOP]:
            print(f"  {s}: ног {c}, было {was:+.0f} $, стало {now:+.0f} $")
    if r["changed_other"]:
        print("\nноги со сменой исхода без предела:")
        for a, s, h, uo, u in r["changed_other"][:TOP]:
            print(f"  {a} {s} {time.strftime('%m-%d %H', time.gmtime(h))}: {uo:+.1f} → {u:+.1f} $")
    src, _ = SS.load_trades(os.path.join(OUT, BK.dirs()[BRR.SOURCE_KEY]), log=lambda *a: None)
    if not src:
        print("\nкнига-источник не прочитана — сверки с выборкой замера нет")
    else:
        im = in_measure(new, src)
        tot = [sum(x[i] for x in im.values()) for i in range(5)]
        print("\nноги с пределом против выборки замера (замер брал закрытые лонги источника с ценой входа):")
        print(f"  всего {tot[0]}: в источнике нет {tot[1]}, в источнике не закрыта {tot[2]}, "
              f"без цены входа {tot[3]}, годных замеру {tot[4]}")
        for sym, x in sorted(im.items(), key=lambda kv: -kv[1][0]):
            print(f"  {sym}: с пределом {x[0]}, нет в источнике {x[1]}, не закрыта {x[2]}, без цены {x[3]}, "
                  f"годных замеру {x[4]}, вход книги к входу источника {x[5] if x[5] is not None else '—'}")
        print("\nноги с пределом по одной: рука, час решения, вход книги, час предела; у источника — состояние, "
              "задержка решения после закрытия часа, вход:")
        sx = {(t.get("arm") or "gbm", t.get("sym"), t.get("hour")): t for t in src if t.get("side") == "long"}
        caps = sorted((t for t in new if t.get("side") == "short" and t.get("exit_reason") == TR.LIQ_REASON),
                      key=lambda t: (t["sym"], str(t.get("hour")), t.get("arm") or "gbm"))
        for t in caps:
            q = sx.get((t.get("arm") or "gbm", t.get("sym"), t.get("hour"))) or {}
            he = TR.hour_end(t["hour"]) if t.get("hour") else None
            lag = (f"{(float(q['decided_at']) - he) / 60.0:.0f} мин"
                   if q.get("decided_at") and he else "—")
            print(f"  {t['sym']} {t.get('arm') or 'gbm'} {t.get('hour')}: вход {HR.entry_px(t)}, предел в {t.get('exit_hour')}; "
                  f"источник: {q.get('state') or 'нет'}, задержка {lag}, вход {HR.entry_px(q) if q else None}, "
                  f"итог {q.get('net_bp')}")
        # Независимая проверка срабатывания: путь из сводок загрузчиком замера (не матрицей цикла)
        # и вердикт самого замера `buy_repeat_cap.walk` по той же ноге источника.
        import buy_repeat_cap as CAP                          # noqa: E402
        import h24_short_lab as LAB                           # noqa: E402
        M = LAB.Mats(HR.SUMMARY_DIR, {t["sym"] for t in caps}, say=lambda *a: None)
        low, miss, same, differ = [], 0, 0, []
        for t in caps:
            q = sx.get((t.get("arm") or "gbm", t.get("sym"), t.get("hour"))) or {}
            i, px, he = M.row.get(t["sym"]), HR.entry_px(t), TR.hour_end(t["hour"])
            if i is None or not px or he is None:
                miss += 1
                continue
            h1 = LAB.hour_ix(he + 1.0)                        # час входа: в нём судится закрытие
            top = top_rise(M.m["mid_close"][i], M.m["mid_high"][i], h1, BRR.HOLD_H, px)
            if top is None:
                miss += 1
            elif top < BRR.LOSS_CAP_UP:
                low.append((t["sym"], t.get("arm"), t.get("hour"), round(top * 100, 1)))
            if q.get("state") == "закрыта" and HR.entry_px(q):
                w = CAP.walk(q, M, horizon=BRR.HOLD_H, liq=BRR.LOSS_CAP_UP, open_ok=True)
                if w is not None and w[2] == CAP.WHY_LIQ:
                    same += 1
                else:
                    differ.append((t["sym"], t.get("arm"), t.get("hour"), None if w is None else w[2],
                                   None if top is None else round(top * 100, 1)))
        print(f"\nпроверка срабатывания по сводкам загрузчиком замера: ног {len(caps)}, не измерено {miss}, "
              f"рост за срок ниже {BRR.LOSS_CAP_UP * 100:.0f} % у {len(low)} (ожидание 0)")
        for x in low[:TOP]:
            print(f"  НЕ ДОШЛА: {x}")
        print(f"вердикт замера по той же ноге источника: предел у {same}, иначе у {len(differ)}")
        for x in differ[:TOP]:
            print(f"  замер: {x[0]} {x[1]} {x[2]} — {x[3]}, рост за срок {x[4]} %")
    print("конец сверки")


if __name__ == "__main__":
    main()
