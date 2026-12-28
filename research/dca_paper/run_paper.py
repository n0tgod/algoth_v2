#!/usr/bin/env python3
"""Бумажные DCA-книги: одни правила, три депозита ($1k / $10k / $100k).

Что это и чем НЕ является. Книга ведёт запись ВПЕРЁД: суточный прогон
дописывает в журнал решения, чьи исходы уже закрылись, и помечает каждое
моментом записи. Решение, попавшее в журнал позже `rules.AHEAD_H` часов
после самого себя, есть ПЕРЕСЧЁТ по прошлому, а не наблюдение, и в одну
сумму с наблюдением не идёт никогда (`rules.split_rows`). Первый прогон
восстанавливает всю накопленную историю — она вся помечена пересчётом.

Живого исполнения здесь нет: сделки считаются реплеем по барам записи, а
не сканером на живой цене. Что для настоящего живого контура пришлось бы
достроить, названо в отчёте, а не подразумевается.

Книг девять: три режима × три депозита. По депозиту книги отличаются
РОВНО им — но билет НЕ один и тот же: он есть максимум из пола режима и
доли депозита, которой хватает на все ЕГО места (`rules.ticket`).
Формула одна на все режимы, различаются их собственные пол (из худшего
плеча режима) и пик (измеренный по журналу): у режимов без гейта пол $25
и пик 457, у режима с гейтом $6.25 и 237. По режиму отличается то, из чего выводится
плечо (`rules.RULERS`): «безопасная» считает запас от собственной σ
имени, «оптимальная» — от глубины лестницы, «агрессивная» берёт ту же
глубину и добавляет ГЕЙТ ВХОДА по плечу (`min_lev`). Все три ведутся
параллельно: какая лучше, решает форвард.

Биржевое правило соблюдается с первого дня: у имени позиция ОДНА, второй
выбор по той же монете пропускается (`rules.ONE_PER_NAME`).

Прогон: `run research/dca_paper/run_paper.py`. Смоук: `--limit 400`.
Публикует отчёт сам; `--no-publish` выключает.
"""

import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))      # корень репозитория
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "dca_ladder"))
sys.path.insert(0, os.path.join(ROOT, "research", "s8_loop"))
sys.path.insert(0, os.path.join(ROOT, "research", "a1_universe"))
import rules as R                                             # noqa: E402
import wave as WV                                             # noqa: E402
import instruments_refresh as IR                              # noqa: E402
import run_d6 as D6                                           # noqa: E402
import account_watch as AW                                    # noqa: E402
import tail as TL                                             # noqa: E402

# Линейки плеча объявлены В ПРАВИЛАХ, а не здесь: их читает и страница
# наблюдения, и вторая запись однажды разошлась бы с той, по которой
# книга торгует.
# Пара реплея несёт СТОРОНУ третьим полем: длинная и короткая книги
# одной линейки считают разные позиции по разным ногам, и общий ключ
# кэша склеил бы их в одну.
RULERS = {k: (v["rule"], v["param"], R.side_of(k)) for k, v in R.RULERS.items()}


def cache_path():
    """Путь кэша разрешается В МОМЕНТ ВЫЗОВА, а не на импорте.

    Замороженный на импорте путь уже подводил проект (реестр складов
    Z2/Z3): прогон с подменённым каталогом молча писал бы мимо него.
    """
    return os.path.join(R.OUT, "recs.jsonl")     # кэш реплея, в git не идёт


def cache_sig():
    """Подпись настроек, ОТ КОТОРЫХ ЗАВИСИТ РЕПЛЕЙ.

    Кэш законен ровно потому, что прошлое не меняется: закрытая позиция
    при тех же правилах даст тот же исход. Смени правило геометрии — и
    кэш описывает другую книгу, поэтому подпись сверяется, а расхождение
    гонит полный пересчёт вслух, а не молча.
    """
    import run_d2 as D2
    return {"edge": D2.MIN_EDGE_BP, "rr": D2.MIN_RR, "hold_h": D2.HOLD_H,
            "back_h": D2.BACK_H, "rungs": D2.N_RUNGS,
            "weights": list(D2.WEIGHTS), "gap": D2.MIN_ADD_GAP,
            "floor": D2.FLOOR_FRAC, "survive": R.SURVIVE_MULT,
            "sigma_mult": R.SIGMA_MULT,
            # Линейки, которые ЭТОТ реплей считает. Семейство общего
            # счёта сюда не входит: оно ничего не считает по барам, а
            # берёт готовые исходы обеих книг. Попав в подпись, оно
            # объявило бы весь кэш негодным — и первый же прогон после
            # его заведения ушёл в полный пересчёт истории молча.
            # Ветви (спека 18) по барам ничего не считают — охрана идёт
            # поверх записи; в подпись они не входят по той же причине,
            # что и общий счёт: иначе первый прогон после их заведения
            # ушёл бы в полный пересчёт истории молча.
            "rulers": sorted(v for k, v in RULERS.items()
                             if R.family_of(k) != "pair" and not R.is_branch(k)),
            # Тейк — правило ИСХОДА, а не ускорение: кэш, посчитанный на
            # прежней цели, описывает другую книгу и обязан быть отвергнут
            # вслух (правка 2026-09-05, замер D8).
            "take": [R.TAKE_ANCHOR, R.TAKE_MULT],
            # Хвост ленты, продолженный серединой стакана (`tail.py`), —
            # это ПРАВИЛО исхода, а не ускорение: кэш, посчитанный без
            # него, описывает другую книгу и обязан быть отвергнут вслух.
            "tail": 1,
            # Предел плеча ТИРА площадки: забор без него выдавал
            # плечо, которого биржа не даёт, — это не консервативная
            # оценка, а сделка, которой не было. Кэш, посчитанный без
            # предела, описывает другую книгу.
            "lev_cap": 1,
            # Долив по повтору (спека 14 §18): меняет ИСХОД позиции —
            # запись прежнего правила описывает другую книгу.
            "repeat_add": [R.REPEAT_ADD_W, R.REPEAT_ADD_COND, "reserve-always"]}


def read_cache(path=None, sig=None):
    """Кэш реплея: (пара, символ, момент) → запись позиции.

    Возвращает (кэш, причина непригодности). Непригодный кэш не чинится
    молча — прогон говорит словами и считает всё заново.
    """
    path = path or cache_path()
    if not os.path.exists(path):
        return {}, "кэша нет"
    want = json.dumps(sig if sig is not None else cache_sig(),
                      sort_keys=True, ensure_ascii=False)
    out, sig = {}, None
    try:
        with open(path, encoding="utf-8") as f:
            for i, ln in enumerate(f):
                ln = ln.strip()
                if not ln:
                    continue
                r = json.loads(ln)
                if i == 0 and r.get("sig") is not None:
                    sig = json.dumps(r["sig"], sort_keys=True,
                                     ensure_ascii=False)
                    if sig != want:
                        return {}, "правила реплея изменились"
                    continue
                # общие имена полей и короткие строки (03.12): запись кэша
                # в памяти вдвое легче, словарь тот же (`rules.compact_row`)
                r = R.compact_row(r)
                out[(tuple(r["pair"]), r["sym"], round(float(r["at"]), 3))] = r
    except (OSError, ValueError) as e:
        return {}, f"кэш не читается: {e}"
    if sig is None:
        return {}, "кэш без подписи правил"
    return out, None


def write_cache(cache, path=None, sig=None):
    """Кэш пишется ЦЕЛИКОМ и атомарно: дозапись оставила бы в файле
    записи двух подписей разом, а различить их потом нечем."""
    path = path or cache_path()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps({"sig": sig if sig is not None else cache_sig()},
                           ensure_ascii=False) + "\n")
        for (pair, sym, at), r in cache.items():
            r = dict(r, pair=list(pair), sym=sym, at=at)
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def needs_replay(cache, legs, pairs):
    """Какие решения обязан пересчитать этот прогон.

    Правило одно и оно про ВРЕМЯ, а не про экономию: закрытая позиция
    окончательна — прошлые бары не меняются, значит её исход при тех же
    правилах будет тот же. Всё остальное считается заново КАЖДЫЙ прогон:
    у открытой отметка меняется с ценой, и вчерашняя была бы ложью, а
    оборванная («cut») ждёт продолжения записи.

    Решение нужно целиком, если хоть одной линейке его недостаёт: пары
    считаются одним проходом по барам, и делить его по линейкам значило
    бы читать те же бары дважды.
    """
    need = []
    for g in legs:
        sym, at = str(g["sym"]), round(float(g["at"]), 3)
        side = g.get("side") or "long"
        for pr in pairs:
            # Пара ЧУЖОЙ стороны этой ноге не положена вовсе, и требовать
            # её в кэше значило бы объявлять каждую ногу непосчитанной
            # навсегда — полный пересчёт каждый прогон, молча.
            if (pr[2] if len(pr) > 2 else "long") != side:
                continue
            r = cache.get((tuple(pr), sym, at))
            if r is None or r.get("state") != "closed":
                need.append(g)
                break
    return need


def _key(r):
    """Ключ решения: имя плюс секунда входа. Ими и дедуплицируется."""
    return f"{int(r['at'])}:{r['sym']}"


def _cell(ruler, dep, sizing=R.DEFAULT_SIZING):
    """Ключ книги: линейка, депозит и формат размера (`rules.cell_key`).
    Одно решение живёт во всех книгах, и склеив их одним ключом, мы
    потеряли бы остальные целиком."""
    return R.cell_key(ruler, dep, sizing)


def age_shorts(shorts, pk, launch=None, log=print, now=None):
    """Короткие решения под фильтром возраста имени — правило СЧЁТА.

    Счётом может быть общий счёт (`pair_*`) или сама короткая книга
    (`*_h`): правило у них одно, объявлено одной картой, и применяет его
    одна эта функция — вторая копия однажды разошлась бы с первой.

    Вход разрешён, только если имя торгуется на площадке дольше порога
    (`rules.MIN_AGE_DAYS`) НА МОМЕНТ РЕШЕНИЯ. Возраст неизвестен —
    входа нет, и это считается ОТДЕЛЬНЫМ числом: «не измерено» и «не
    подходит» лечатся разным, и именно смешение этих двух причин
    подделало результат гейта по ставке.

    Справочника нет вовсе — судить нечем, и книга входит БЕЗ фильтра с
    названной причиной: остановить книгу молча из-за отсутствия файла
    хуже, чем не применить правило вслух.
    """
    need = R.min_age_days(pk)
    if not need:
        return list(shorts), {"age": False, "kept": len(shorts),
                              "offered": len(shorts)}
    launch = IR.launches() if launch is None else launch
    if not launch:
        log("фильтр возраста не применён: справочник инструментов пуст")
        return list(shorts), {"age": True, "applied": False, "days": need,
                              "why": "справочник инструментов пуст",
                              "kept": len(shorts), "offered": len(shorts)}
    keep, young, unknown = [], 0, 0
    for r in shorts:
        a = IR.age_days(launch, r.get("sym"), r.get("at"))
        if a is None:
            unknown += 1
            continue
        if a < need:
            young += 1
            continue
        keep.append(r)
    # Свежесть самого справочника — число, а не вера: устаревший файл
    # делает «возраст неизвестен» у каждого нового имени, и тогда
    # правило тихо превращается в другое.
    fresh_h = None
    try:
        fresh_h = round((float(now if now is not None else time.time())
                         - os.path.getmtime(IR.PATH)) / 3600.0, 1)
    except OSError:
        pass
    got = {"age": True, "applied": True, "days": need,
           "offered": len(shorts), "kept": len(keep),
           "моложе порога": young, "возраст неизвестен": unknown,
           "справочнику часов": fresh_h}
    log(f"{pk}: фильтр возраста ≥{need:g} сут оставил {len(keep)} из "
        f"{len(shorts)} (моложе порога {young}, возраст неизвестен "
        f"{unknown})")
    return keep, got


_MARKET = None


def market(root=None):
    """Цены и волна рынка из часовых сводок — один разбор на прогон.

    Сводки читаются лениво и кэшируются по дням; замеры с сотнями зёрен
    иначе перечитывали бы одни и те же файлы на каждое зерно.
    """
    global _MARKET
    if _MARKET is None or (root is not None and _MARKET.h.root != root):
        _MARKET = WV.Market(WV.Hours(root=root or WV.SUMMARY_DIR))
    return _MARKET


def reset_market():
    global _MARKET
    _MARKET = None


def guard_shorts(shorts, pk, log=print, now=None, mkt=None):
    """Охрана рынком — правило ВЫХОДА короткой стороны (спека 14 §13).

    Как и возраст, применяется одной функцией для общего счёта и для
    отдельных коротких книг: порог берётся картой `rules.WAVE_GUARD_PCT`
    через `rules.wave_guard_of`. Исход — отметка ядра за час триггера;
    кэш реплея при этом хранит исход БЕЗ охраны (равенство отметки
    усечению доказано, `wave_guard`), поэтому подпись кэша не меняется.

    Час без волны (сводки нет, имён с ценой меньше пяти) триггером не
    бывает и считается отдельным числом: «не измерено» ≠ «рынок не рос».
    """
    pct = R.wave_guard_of(pk)
    ipct = R.inv_guard_of(pk)
    if not pct and not ipct:
        return list(shorts), {"guard": False, "offered": len(shorts)}
    mkt = mkt if mkt is not None else market()
    out, st = list(shorts), {"offered": len(shorts), "closed_by_market": 0,
                             "open_closed": 0, "no_marks": 0, "hours_no_wave": 0}
    if pct:
        out, st = WV.apply_guard(out, pct, mkt, kmax=R.H24_HOLD_H - 1,
                                 why=R.GUARD_EXIT)
        st.update({"guard": True, "pct": float(pct)})
        log(f"{pk}: охрана рынком ≥ {pct:g} % закрыла {st['closed_by_market']} из "
            f"{len(shorts)} позиций (из них открытых {st['open_closed']}); "
            f"часов без волны {st['hours_no_wave']}, записей без отметок "
            f"{st['no_marks']}")
    if ipct:
        # обратная — ПОСЛЕ прямой и над её результатом (как в замере
        # `inverse_guard.py`): позицию закрывает то, что пришло раньше
        out, si = WV.apply_guard(out, ipct, mkt, kmax=R.H24_HOLD_H - 1,
                                 why=R.INV_GUARD_EXIT, down=True)
        st.update({"guard": True, "inv_pct": float(ipct),
                   "closed_by_inv": si["closed_by_market"],
                   "open_closed_inv": si["open_closed"]})
        log(f"{pk}: обратная охрана (падение ≥ {ipct:g} %) закрыла "
            f"{si['closed_by_market']} из {len(shorts)} позиций (из них "
            f"открытых {si['open_closed']}); часов без волны {si['hours_no_wave']}")
    return out, st


def attach_fav(recs, legs, log=print):
    """Обещание модели (`fav_bp`) — в записи, у которых его нет.

    Одно ядро на обе книги. Длинная (`run_paper`) и короткая (`run_short`)
    добирали его каждая своим циклом, и обе — ПОСЛЕ записи кэша: поле
    жило в памяти одного прогона, на диск не попадало, а общий счёт
    (`run_pair`) читает именно кэш и не видел его ни у одной короткой
    записи (2026-09-22: все 6 872 короткие строки `pair` с `fav_bp:
    null`, график без цели). Источник — ТОТ ЖЕ список ног, которым
    считает реплей, а не восстановление по исходу. Ноги нет — поля нет:
    обещание не выдумывается, а число таких записей называется вслух
    (без него у позиции не будет линии цели на графике).

    Возвращает число записей, оставшихся без обещания.
    """
    fav = {}
    for g in legs or ():
        try:
            fav[(g["sym"], round(float(g["at"]), 3))] = float(g["fav"])
        except (KeyError, TypeError, ValueError):
            # нога без обещания правила цели не даёт вовсе, и падать тут
            # нельзя: добор — удобство показа, а не условие прогона
            continue
    missing = 0
    for r in recs:
        if r.get("fav_bp") is not None:
            continue
        try:
            v = fav.get((r["sym"], round(float(r["at"]), 3)))
        except (KeyError, TypeError, ValueError):
            v = None
        if v is None:
            missing += 1
        else:
            r["fav_bp"] = v
    if missing:
        log(f"обещание модели не восстановлено у {missing} позиций — "
            "у них не будет линии цели на графике")
    return missing


def _levels(rec, rk, looks):
    """Уровни позиции по записи реплея — `rules.levels_of`; ставка
    поддержки читается раз на имя за прогон (`looks`)."""
    sym = rec.get("sym")
    if sym not in looks:
        try:
            looks[sym] = R.mmr_look(sym)
        except Exception:                                 # noqa: BLE001
            looks[sym] = None
    try:
        row = dict(rec, margin=rec.get("margin"), side=rec.get("side") or R.side_of(rk))
        return R.levels_of(row, rec.get("book") or rk, look=looks[sym])
    except Exception:                                     # noqa: BLE001
        return None


def build_rows(by_ruler, now=None, log=print, keys=None):
    """Решения, взятые каждой книгой, с деньгами в долларах.

    Одна позиция на имя применяется ДО раздачи кассы: правило биржи не
    зависит от депозита, и применив его после, мы дали бы разным книгам
    разные составы по чужой причине. По линейкам состав РАЗЛИЧАЕТСЯ
    законно: ограда отказывает по-разному, и это свойство линейки, а не
    артефакт — числа отказов печатаются по каждой отдельно.
    """
    now = float(now if now is not None else time.time())
    out, cells, one, live = [], {}, {}, {}
    looks = {}                           # ставка поддержки по имени, раз на прогон
    # Семейство книг передаётся списком: у книг `h24` свой лист и свой
    # прогон, и молчаливый перебор ВСЕХ ключей заставил бы длинный прогон
    # считать чужие книги из своих ног.
    for rk in (keys if keys is not None else R.RULER_ORDER):
        recs = by_ruler.get(rk) or []
        # ИСТОЧНИК записи. У обычной книги он один — она сама; у ОБЩЕЙ
        # (решение владельца 2026-09-07 «один общий счёт») их два:
        # длинная книга и короткая. Гейт плеча, правило одной на имя и
        # билет — свойства ИСТОЧНИКА, а не общего счёта: применив их к
        # смеси, мы запретили бы шорт по имени, которое держит длинная
        # (это законный хедж), и выдали бы обеим сторонам чужой билет.
        parts = {}
        for r in recs:
            parts.setdefault(r.get("book") or rk, []).append(r)
        keep, gated_n, skipped, part_info = [], 0, 0, {}
        for sk in sorted(parts):
            sub = parts[sk]
            # Гейт плеча — ПЕРВЫМ, до правила одной на имя. Порядок решает
            # состав: у режима с гейтом низкоплечевой ранний вход просто не
            # случается, значит имя свободно, и позже по нему может открыться
            # рычажный. Применив гейт после, мы отдали бы слот входу, который
            # этот режим не берёт вовсе.
            ml_s = R.min_lev_of(sk)
            g = ([r for r in sub if float(r["lev"]) >= ml_s]
                 if ml_s is not None else list(sub))
            k, sk_skip = (D6.one_per_name(g) if R.ONE_PER_NAME
                          else (list(g), 0))
            # источник едет С ЗАПИСЬЮ: билет общего счёта выбирается по
            # нему же, и вывести его потом из ключа книги было бы нечем
            keep += [dict(r, book=sk) for r in k]
            gated_n += len(g)
            skipped += sk_skip
            part_info[sk] = {"positions": len(sub), "kept": len(k),
                             "gate_dropped": len(sub) - len(g),
                             "min_lev": ml_s, "skipped_repeats": sk_skip,
                             "side": R.side_of(sk),
                             "ticket": {str(int(d)): R.ticket(d, sk)
                                        for d in R.DEPOSITS}}
        ml = R.min_lev_of(rk)
        # Пик СВОЕЙ книги: из него и считается билет режима. Измеренный
        # печатается рядом с объявленным — объявленный ниже измеренного
        # означает, что билет велик и часть решений уходит по кассе.
        pk = D6.peak_open(keep) if keep else {}
        levs = sorted(float(r["lev"]) for r in keep)
        seen = pk.get("names_max")
        one[rk] = {"positions": len(recs), "kept": len(keep),
                   "skipped_repeats": skipped,
                   "parts": (part_info if len(part_info) > 1 else None),
                   "min_lev": ml, "gate_dropped": len(recs) - gated_n,
                   "peak_names": seen,
                   "peak_declared": R.peak_of(rk),
                   "floor": round(R.floor_of(rk), 4),
                   "ticket": {str(int(d)): R.ticket(d, rk)
                              for d in R.DEPOSITS},
                   # объявленный пик обязан быть НЕ НИЖЕ измеренного:
                   # ниже — билет велик, и книга теряет решения по кассе
                   "peak_over": bool(seen is not None
                                     and seen > R.peak_of(rk)),
                   "lev_median": (round(levs[len(levs) // 2], 2)
                                  if levs else None)}
        log(f"линейка {R.ruler_title(rk)} ({rk}): позиций {len(recs)}"
            + (f", гейт плеча отсеял {len(recs) - gated_n}"
               if len(recs) != gated_n else "")
            + f", после правила одной на имя {len(keep)}")
        # Живая позиция держит деньги до ПЛАНОВОГО конца срока, а не до
        # последнего бара записи: касса возвращает маржу по `exit_ts`, и
        # оставив там конец записи, мы вернули бы деньги позиции, которая
        # на бирже открыта. Исход при этом не начисляется — до планового
        # конца очередь до него не доходит, то есть отметка открытой
        # позиции в счёт книги не попадает.
        plan = [(dict(r, exit_ts=float(r.get("sched_end") or r["exit_ts"]))
                 if r.get("state") in ("open", "cut") else r)
                for r in keep]
        # Два формата размера у КАЖДОЙ ячейки (решение владельца
        # 2026-10-09): сложный процент и фиксированный билет. Решения
        # одни, раздача кассы разная — и это РАЗНЫЕ книги: своя строка
        # журнала, свой ключ ячейки, свой список открытых.
        for dep, sizing in ((d, z) for d in R.DEPOSITS for z in R.SIZINGS):
            rows = []
            # Доля счёта — ПО ИСТОЧНИКУ записи: у общего счёта стороны
            # входят каждая своим билетом, а касса одна. Билет стороны
            # может быть УМЕНЬШЕН объявленным правилом семейства
            # (`rules.share_in`) — так владелец 07.09 задал долю короткой
            # стороны 0.25 у общей оптимальной и общей агрессивной.
            # маржа позиции — билет × `capital_t` записи: у длинных книг с
            # резервом на долив по повтору 1.25 билета (спека 14 §18)
            c = D6.ration(plan, (lambda r, _d=dep, _rk=rk:
                                 R.share_in(_rk, r.get("book") or _rk, _d) * R.capital_t_of(r)),
                          deposit=dep,
                          min_notional=R.MIN_NOTIONAL, keep_rows=rows,
                          sizing=sizing)
            c["slots"] = R.slots(dep, rk)
            op, cut = [], []
            for (r, margin) in rows:
                st = r.get("state", "closed")
                if st == "closed":
                    row = {
                        "dep": int(dep), "ruler": rk, "at": float(r["at"]),
                        # сторона — ЗАПИСЬ факта из самой симуляции, а не
                        # вывод из ключа книги при чтении: до этого поля
                        # показ приписывал позициям короткой книги лонг,
                        # и владелец спросил, откуда в шорт-книге лонги
                        "side": r.get("side") or R.side_of(rk),
                        "exit_ts": float(r["exit_ts"]), "sym": r["sym"],
                        "lev": round(float(r["lev"]), 3),
                        "margin": round(float(margin), 4),
                        "pnl_frac": round(float(r["pnl"]), 6),
                        "usd": round(float(r["pnl"]) * float(margin), 4),
                        "exit": r.get("exit"),
                        # исход посчитан по КОТИРОВКЕ в хвосте, а не по
                        # принтам: пометка едет с самой сделкой, иначе
                        # деньги по котировке потом не отделить
                        "tail": r.get("tail"),
                        # цены позиции и её входы: без них позиция не
                        # разворачивается, а средняя ТВХ неоткуда взяться
                        "entry_px": r.get("entry_px"),
                        "exit_px": r.get("exit_px"), "avg": r.get("avg"),
                        "depth": r.get("depth"),
                        "fills": r.get("fills"),
                        # обещание модели: из него выводится уровень цели,
                        # и он ступенчатый — якорь у цели плавающая ТВХ
                        "fav_bp": r.get("fav_bp"),
                        "written_at": now, "rules": R.RULES}
                    # уровни для исполнителя (спека 15 Y1): цель, ликвидация,
                    # пол, срок — функциями правил, не копией
                    row["levels"] = _levels(dict(r, margin=margin), rk, looks)
                    # формат размера — ТОЛЬКО у фиксированного билета:
                    # журнал сложного процента формы не меняет, и строка
                    # без поля читается прежним форматом (`sizing_of`)
                    if sizing != R.DEFAULT_SIZING:
                        row["sizing"] = sizing
                    # книга-источник пишется только там, где она НЕ равна
                    # книге строки: у обычной книги это было бы лишним
                    # полем в каждой строке журнала
                    if r.get("book") and r["book"] != rk:
                        row["book"] = r["book"]
                    # Версия правил СЕМЕЙСТВА: у книги, чьи правила
                    # сменились, прежние строки остаются в журнале, но в
                    # счёт не идут. Семейство без своей версии поля не
                    # получает — журнал длинных книг не меняет формы.
                    fr = R.family_rules(rk)
                    if fr is not None:
                        row["book_rules"] = int(fr)
                    # резерв на долив по повтору: маржа в билетах и число
                    # доливов — только у записей, где они есть
                    if r.get("capital_t"):
                        row["capital_t"] = float(r["capital_t"])
                        row["adds"] = int(r.get("adds") or 0)
                    out.append(row)
                    continue
                item = {"sym": r["sym"], "at": float(r["at"]),
                        "side": r.get("side") or R.side_of(rk),
                        "book": (r.get("book") if r.get("book") != rk
                                 else None),
                        "lev": round(float(r["lev"]), 3),
                        "margin": round(float(margin), 4),
                        # отметка, а не исход: позиция ещё живёт
                        "mark_frac": round(float(r["pnl"]), 6),
                        "mark_usd": round(float(r["pnl"]) * float(margin), 4),
                        "entry_px": r.get("entry_px"), "avg": r.get("avg"),
                        "depth": r.get("depth"), "fills": r.get("fills"),
                        "fav_bp": r.get("fav_bp"),
                        "last_ts": float(r.get("end_ts") or 0.0),
                        "sched_end": float(r.get("sched_end") or 0.0),
                        # Почему позиция осталась ОБОРВАННОЙ, когда
                        # правило хвоста уже применено (`tail.apply`).
                        # Без причины «оборванных N» читается как «хвост
                        # не работает», а причин две разных и лечатся
                        # они разным: книги в хвосте нет вовсе (символ
                        # перестали писать) либо книга кончилась раньше
                        # планового конца.
                        "cut_why": r.get("cut_why"),
                        "book_end": r.get("book_end"),
                        "levels": _levels(dict(r, margin=margin), rk, looks),
                        "state": st}
                (op if st == "open" else cut).append(item)
            c["open_n"], c["cut_n"] = len(op), len(cut)
            cells[_cell(rk, dep, sizing)] = c
            live[_cell(rk, dep, sizing)] = {
                "positions": op, "cut": cut,
                "mark_usd": round(sum(x["mark_usd"] for x in op), 2),
                "priced": len(op), "at": now, "sizing": sizing}
            log(f"  депозит ${dep:,.0f}, {R.SIZING_TITLE[sizing]}: "
                f"мест {c['slots']}, "
                f"взято {c['taken']}, нет кассы {c['no_cash']}, "
                f"мельче ${R.MIN_NOTIONAL:g} {c['too_small']}, "
                f"открытых {len(op)}, оборванных записью {len(cut)}")
    return out, cells, one, live


def inherit_branch(path, family, old_ver, value, log=print, dry=False):
    """Перенести строки версии `old_ver` основных книг семейства в их
    ветви `_g<value>` (спека 18 §3). Копия под ключом сестры и текущей
    версией семейства, `written_at` сохранён: «вперёд» остаётся «вперёд».
    Исходные строки не трогаются; повтор ничего не добавляет (дедуп по
    ключу решения). У общего счёта метка `book` короткой стороны
    переводится на сестру — по ней читатели делят стороны."""
    bases = [k for k in R.order_of(family) if not R.is_branch(k)]
    short_bases = ({sk for pk in bases for sk in R.parts_of(pk)[1:]}
                   if family == "pair" else set())
    def _old(r):
        """Строка прежней версии основной книги — только их и читаем: весь
        журнал общего счёта в памяти стоил прогону 2186 МБ при пределе 1800
        (16.10 18:41), и он остановил сам себя до записи свода."""
        try:
            return (int(r.get("rules", 0)) == R.RULES
                    and int(r.get("book_rules") or 0) == int(old_ver))
        except (TypeError, ValueError):
            return False
    rows = []
    for p in (path, R.fixed_twin(path)):
        got, bad = R.read_journal(p, keep=_old)
        if bad:
            log(f"{os.path.basename(p)}: битых строк {bad}")
        rows.extend(got)
    want = int(R.FAMILY_RULES[family])
    picked, out = {}, []
    for r in rows:
        base = R.ruler_of(r)
        if base not in bases:
            continue
        n = dict(r, ruler=R.branch_key(base, value), book_rules=want)
        if n.get("book") in short_bases:
            n["book"] = R.branch_key(n["book"], value)
        out.append(n)
        st = picked.setdefault(base, {"rows": 0, "forward": 0, "at_min": None, "at_max": None})
        st["rows"] += 1
        if R.ahead(r.get("at"), r.get("written_at")) is True:
            st["forward"] += 1
        a = float(r.get("at") or 0)
        st["at_min"] = a if st["at_min"] is None else min(st["at_min"], a)
        st["at_max"] = a if st["at_max"] is None else max(st["at_max"], a)
    day = lambda t: time.strftime("%Y-%m-%d %H:%M", time.gmtime(float(t or 0)))  # noqa: E731
    for base, st in sorted(picked.items()):
        log(f"{family} {base} → {R.branch_key(base, value)}: строк {st['rows']}, "
            f"из них вперёд {st['forward']}, решения {day(st['at_min'])} … {day(st['at_max'])} UTC")
    if not out:
        log(f"{family}: строк версии {old_ver} у основных книг нет — переносить нечего")
        return {"picked": picked, "added": 0}
    if dry:
        log(f"{family}: сухой прогон, к переносу {len(out)} строк")
        return {"picked": picked, "added": 0, "would": len(out)}
    st = append_journal(out, path=path, log=log)
    return {"picked": picked, "added": st.get("added", 0), "had": st.get("had")}


def inherit_marker(path, value):
    """Файл-отметка «перенос в ветвь сделан» рядом с журналом; имя не
    попадает под глоб кусков журнала (`<имя>-*.jsonl`)."""
    return f"{path}.branch_g{int(round(float(value)))}.done"


def inherit_branches(path, family, log=print):
    """Перенос записи в ветви семейства по карте `rules.BRANCH_INHERIT`
    — один раз, ДО первой записи сестры (отметка рядом с журналом).
    Без карты или с отметкой — ничего не делает."""
    spec = R.BRANCH_INHERIT.get(family)
    if not spec:
        return None
    mk = inherit_marker(path, spec["to"])
    if os.path.exists(mk):
        return None
    res = inherit_branch(path, family, spec["from_version"], spec["to"], log=log)
    os.makedirs(os.path.dirname(mk) or ".", exist_ok=True)
    with open(mk, "w", encoding="utf-8") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "added": res.get("added"), "from_version": spec["from_version"],
                            "to": spec["to"]}, ensure_ascii=False))
    log(f"{family}: перенос записи в ветвь {spec['to']:g} % выполнен, "
        f"дописано {res.get('added')} строк, отметка {os.path.basename(mk)}")
    return res


def append_journal(rows, path=None, log=print):
    """Дописывает только НОВЫЕ решения. Запись write-ahead: строка,
    однажды попавшая в журнал, не переписывается — иначе момент записи
    можно было бы подвинуть, и «вперёд» перестало бы что-то значить.

    Путь разрешается В МОМЕНТ ВЫЗОВА. Прежде он стоял значением по
    умолчанию, то есть замерзал на импорте: прогон с подменённым
    `R.JOURNAL` (тест, демо) молча дописывал бы в НАСТОЯЩУЮ запись
    книги — а журнал есть единственное здесь невосстановимое. Тот же
    класс, что замороженный на импорте путь склада в Z2/Z3, и он уже
    выстрелил: первый прогон проверки кэша положил подставные строки в
    живой журнал.
    """
    path = path or R.JOURNAL
    # Формат размера — СВОЙ журнал (`rules.fixed_twin`): строки
    # фиксированного билета в общем журнале удвоили бы книгу у каждого
    # читателя, фильтрующего по линейке и депозиту.
    by = {}
    for r in rows:
        by.setdefault(R.sizing_of(r), []).append(r)
    if set(by) - {R.DEFAULT_SIZING} or not by:
        tot = {"had": 0, "added": 0, "bad": 0, "shards": 0, "by_sizing": {}}
        for z in R.SIZINGS:
            if z not in by and z != R.DEFAULT_SIZING:
                continue
            p = path if z == R.DEFAULT_SIZING else R.fixed_twin(path)
            st = _append_one(by.get(z) or [], p, log=log, what=R.SIZING_TITLE[z])
            tot["by_sizing"][z] = st
            for k in ("had", "added", "bad", "shards"):
                tot[k] += st[k]
        return tot
    return _append_one(rows, path, log=log)


def _append_one(rows, path, log=print, what=None):
    """Дописать строки ОДНОГО формата размера в ОДИН журнал."""
    # Дедуп — только против строк ТЕКУЩИХ правил, с диска (15.10): ключ
    # несёт всё, от чего зависит `is_current`, и строка текущих правил
    # совпасть с архивной не может. Строка НЕ текущих правил среди новых
    # (такого быть не должно) возвращает полное чтение — иначе она
    # дописывалась бы каждый прогон.
    old, bad = R.read_journal(path, keep=R.is_current, disk=R.JOURNAL_CACHE,
                              keep_sig=R.current_sig())
    if not all(R.is_current(r) for r in rows):
        log(f"запись: среди новых строк есть строки не текущих правил — "
            f"дедуп по всему журналу {os.path.basename(path)}")
        old, bad = R.read_journal(path)
    # Ключ дедупа несёт ЛИНЕЙКУ: одно решение живёт в обеих книгах, и без
    # неё вторая книга целиком читалась бы повтором первой и не писалась
    # бы никогда.
    # В ключ входит и ВЕРСИЯ ПРАВИЛ: строка, писанная другим билетом,
    # той же строкой не является, и без версии смена правил не дописала
    # бы ни одной записи — книга новых правил осталась бы пустой.
    seen = {R.journal_key(r) for r in old}
    fresh = [r for r in rows if R.journal_key(r) not in seen]
    # Ротация СУТОЧНАЯ, и она не про порядок: журнал одним файлом
    # вырос до 11 МБ и упёрся в защиту от опасного коммита (5 МБ),
    # заморозив ВЕСЬ канал публикации на шестнадцать часов. Файл
    # выбирается по МЕТКЕ РЕШЕНИЯ, а не по «сегодня»: пересчёт по
    # прошлому обязан лежать своей датой.
    # Часть суток тоже ограничена по РАЗМЕРУ: одно решение живёт во всех
    # книгах разом, и суточные куски 20–21 августа доросли до 4.2–4.35 МБ
    # при защите коммита в 5 МиБ. Пересчёт истории перешагнул бы порог и
    # заморозил весь канал публикации — это уже стоило шестнадцати часов
    # тишины. Раскладку по частям считает `R.shard_place`: она знает
    # размеры на диске, а прогон только пишет.
    days = {}
    for r in fresh:
        ln = json.dumps(r, ensure_ascii=False) + "\n"
        days.setdefault(R.shard_day(r.get("at")), []).append(ln)
    shards = {}
    for d in sorted(days):
        shards.update(R.shard_place(path, d, days[d]))
    if fresh:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        for sh in sorted(shards):
            with open(sh, "a", encoding="utf-8") as f:
                f.write("".join(shards[sh]))
    log(f"журнал{(' (' + what + ')') if what else ''}: было {len(old)}, "
        f"дописано {len(fresh)}"
        + (f" в {len(shards)} файлов записи" if shards else "")
        + (f", битых строк {bad}" if bad else ""))
    return {"had": len(old), "added": len(fresh), "bad": bad,
            "shards": len(shards)}


def dups(rows):
    """Правило владельца числом: одно имя — одна позиция ОДНОВРЕМЕННО.

    Решение 2026-09-07: обе руки модели остаются, но сделки не должны
    дублироваться. Дублем считается ПЕРЕСЕЧЕНИЕ во времени двух позиций
    книги по одному имени; повторный вход ПОСЛЕ закрытия дублем не
    является (биржа его допускает, и книга им живёт), но и он считается
    отдельно — с паузой между выходом и новым входом.

    Считается по журналу, а не по намерению кода: правило живёт в
    `run_d6.one_per_name`, и проверять его надо по тому, что записано.
    Пересечений обязано быть НОЛЬ; ненулевое число обязано кричать в
    отчёте и на странице, а не лежать в логе.
    """
    per = {}
    for r in rows:
        try:
            per.setdefault(r["sym"], []).append((float(r["at"]),
                                                 float(r["exit_ts"])))
        except (KeyError, TypeError, ValueError):
            continue
    overlaps, repeats, pauses, worst = 0, 0, [], 0
    for sym, lst in per.items():
        lst.sort()
        worst = max(worst, len(lst))
        for i in range(1, len(lst)):
            if lst[i][0] < lst[i - 1][1]:
                overlaps += 1
            else:
                repeats += 1
                pauses.append((lst[i][0] - lst[i - 1][1]) / 3600.0)
    pauses.sort()
    return {"names": len(per), "positions": sum(len(v) for v in per.values()),
            "overlaps": overlaps, "repeats": repeats,
            "max_per_name": worst,
            "pause_median_h": (round(pauses[len(pauses) // 2], 1)
                               if pauses else None)}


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


# Колонки концентрации — ОДНИМ местом на все три семейства. У длинных
# книг они стоят с 04.09, а у коротких и общего счёта их не было вовсе:
# правила короткой стороны (возраст, доля билета, пол капитуляции)
# объявлялись по числам, которые НИ РАЗУ не были проверены на вопрос
# «не сделан ли плюс тремя днями». Вторая копия колонок разошлась бы
# хотя бы конвенцией прочерка.
# Шапка кончается СВОИМ разделителем — ровно как строка значений
# (`conc_cells`): без него соседняя колонка склеивалась с этой, и
# таблица теряла столбец молча, а не ломалась.
CONC_HEAD = ("$ без лучшего имени | $ без 3 лучших дней | "
             "просадка без худшего дня |")


def conc_cells(st):
    """Три клетки концентрации по статистике книги — в языке таблиц.

    Величина, которой НЕ измерить (книга моложе двух дней — нечего
    вычитать, моложе четырёх — нет трёх лучших), идёт прочерком, а не
    нулём: ноль здесь читался бы как «концентрации нет».
    """
    st = st or {}

    def _m(x):
        return "—" if x is None else f"{float(x):+.2f}"

    def _pc(x):
        return "—" if x is None else f"{100.0 * float(x):+.1f} %"

    return (f" {_m(st.get('usd_wo_top'))} | {_m(st.get('usd_wo_top3d'))} | "
            f"{_pc(st.get('max_dd_wo_worst'))} |")


def _stats(rows, deposit):
    """Итог, просадка и форма по дням — на ЭТОМ подмножестве строк."""
    if not rows:
        return None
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
        if R.row_ahead(r) is not True:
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


def _book_costs(rows):
    """Что вычтено у книги: суммы издержек и число неизмеренных сделок.

    Считается по ТЕМ ЖЕ строкам, из которых собраны деньги книги, и
    только по полям, которые проставил `costs.apply_to_rows`. Строк без
    полей это не превращает в нули: они считаются отдельно и называются
    причиной.
    """
    got = {"n": len(rows), "applied": 0, "not_measured": 0, "no_funding": 0,
           "fee_usd": 0.0, "slip_usd": 0.0, "fund_usd": 0.0,
           "gross_usd": 0.0, "net_usd": 0.0}
    for r in rows:
        got["gross_usd"] += float(r.get("usd_gross", r.get("usd") or 0.0))
        got["net_usd"] += float(r.get("usd") or 0.0)
        if r.get("fee_usd") is None or r.get("slip_usd") is None:
            got["not_measured"] += 1
            continue
        got["applied"] += 1
        got["fee_usd"] += float(r["fee_usd"])
        got["slip_usd"] += float(r["slip_usd"])
        if r.get("fund_usd") is None:
            got["no_funding"] += 1
        else:
            got["fund_usd"] += float(r["fund_usd"])
    for k in ("fee_usd", "slip_usd", "fund_usd", "gross_usd", "net_usd"):
        got[k] = round(got[k], 2)
    # Медианы на позицию в б.п. МАРЖИ: суммы зависят от числа сделок и
    # размера билета, и по ним нельзя сказать, дорога ли одна сделка.
    # Единица та же, что в отчёте издержек, — числа сравнимы напрямую.
    for k, name in (("fee_usd", "fee"), ("slip_usd", "slip"),
                    ("fund_usd", "fund")):
        v = [float(r[k]) / float(r["margin"]) * 1e4 for r in rows
             if r.get(k) is not None and float(r.get("margin") or 0) > 0]
        # Медиана И среднее — оба: расхождение знака или порядка есть
        # подпись ХВОСТА, и по одной медиане издержка с редкими
        # огромными значениями (funding на дорогой ставке) читалась бы
        # как «почти ноль». Урок проекта, стоивший не одного замера.
        got[name + "_bp"] = (round(float(np.median(v)), 1) if v else None)
        got[name + "_mean_bp"] = (round(float(np.mean(v)), 1) if v else None)
        got[name + "_worst_bp"] = (round(float(np.min(v)), 1) if v else None)
    got["cost_usd"] = round(got["fee_usd"] + got["slip_usd"]
                            - got["fund_usd"], 2)
    return got


def attach_open_dd(s):
    """Просадка ОДНОВРЕМЕННО ОТКРЫТЫХ — в группы «всего» и «вперёд».

    Величина живёт в ячейках кассы (`run_d6.ration`): она считается по
    почасовым отметкам, которых в журнале нет, а страница читает свод.
    Группе «всего» идёт число кассы как есть. Группе «вперёд» — та же
    просадка, но по ОКНУ времени: часы с первого решения, записанного
    вперёд (`forward_since` свода), по почасовому ряду `open_hours` той
    же раздачи. Это не «часть позиций», а «часть часов»: касса одна, и
    позиция, стоявшая под водой в эти часы, в счёт идёт независимо от
    того, как помечена её строка. Нет группы «вперёд» или нет ряда —
    поля нет, страница ставит прочерк (не измерено ≠ ноль). Одно ядро
    на три прогона: бумажные книги, короткие, общий счёт.
    """
    for k, c in (s.get("cells") or {}).items():
        b = (s.get("books") or {}).get(k)
        if not isinstance(b, dict) or c.get("open_dd") is None:
            continue
        dep = float(b.get("deposit") or 0.0)

        def share_of(row):
            # ряд нового образца несёт долю счёта третьим полем (15.10);
            # прежний — нет, и доля берётся от депозита, как считалась
            if len(row) > 2 and row[2] is not None:
                return float(row[2])
            return float(row[1]) / dep if dep else 0.0
        hours = c.get("open_hours")
        if isinstance(b.get("all"), dict):
            b["all"]["open_dd"] = c["open_dd"]
            b["all"]["open_dd_share"] = c.get("open_dd_share")
            # КОГДА была просадка открытых (владелец 15.10: «углубление на
            # графике»): по дням UTC — худшие доллары (уровень второй линии
            # графика) и худшая доля счёта; момент худшей доли всей записи.
            # Дня без часов под водой в ряду нет — «не были в минусе», не 0.
            days, worst = {}, None
            for row in (hours or []):
                h, v = int(row[0]), float(row[1])
                sh = share_of(row)
                d = time.strftime("%Y-%m-%d", time.gmtime(h))
                u, q = days.get(d, (0.0, 0.0))
                days[d] = (min(u, v), min(q, sh))
                if worst is None or sh < worst[1]:
                    worst = (h, sh)
            b["all"]["open_days"] = [[d, round(days[d][0], 2), round(days[d][1], 5)]
                                     for d in sorted(days)]
            b["all"]["open_dd_at"] = c.get("open_dd_at") or (worst[0] if worst else None)
        since = b.get("forward_since")
        fw = b.get("forward")
        if since is None or not isinstance(fw, dict) or hours is None:
            continue
        h0 = int(since) - int(since) % D6.HOUR
        win = [r for r in hours if int(r[0]) >= h0]
        if win:
            r = min(win, key=share_of)
            dd, sh = float(r[1]), share_of(r)
        else:
            dd, sh = 0.0, 0.0
        fw["open_dd"] = round(dd, 2)
        fw["open_dd_share"] = round(sh, 4) if dep else None
        fw["open_dd_since"] = float(since)


def summarize(path=None, live=None, keys=None, ctx=None):
    """Свод по книгам: ОДНА кривая, и в ней помечено, что бэктест.

    Решение владельца 2026-09-04: бэктест и live не разделять, а вести
    одним счётом — у сделки бэктеста метка. Кривая книги оттого и
    непрерывна: пересчёт по прошлому есть предыстория живой записи, а не
    вторая книга. Числа обеих групп при этом стоят рядом отдельно, и это
    не половинчатость: веса модели видели те часы, и без объёма бэктеста
    общая кривая читалась бы как трек.

    Книга есть пара «режим × депозит», и ключ свода несёт обе: склеив их
    по депозиту, мы сложили бы две книги в одну кривую.

    `live` — открытые позиции счётного прогона по ключу книги. В журнал
    они не идут НИКОГДА: журнал есть запись случившегося и дописывается,
    а отметка открытой позиции меняется каждый час. Их нет вовсе —
    значит числа даёт пересборка, и «открытых нет» отличается от «мы не
    считали» полем `live_known`.
    """
    path = path or R.JOURNAL
    # Читаются только строки ТЕКУЩИХ правил (15.10): ячейки ниже всё
    # равно отбирают `is_current`, а издержки у прежних версий никуда не
    # шли — свод по ним считал 101 тысячу закрытых строк вместо 23. Числа
    # ячеек от этого не меняются (сверено бит в бит); меняется только
    # общий счётчик издержек `costs` — он теперь о книге, а не об
    # архиве. Разобранные куски берутся с диска (`R.JOURNAL_CACHE`).
    keep, ksig = R.is_current, R.current_sig()
    rows, bad = R.read_journal(path, keep=keep, disk=R.JOURNAL_CACHE,
                               keep_sig=ksig)
    # Книги фиксированного билета — из СВОЕГО журнала; строки несут
    # поле `sizing`, и по нему же делятся ниже. Журнала нет — книг нет,
    # и свод говорит это числом строк, а не подставляет сложный процент.
    frows, fbad = R.read_journal(R.fixed_twin(path), keep=keep,
                                 disk=R.JOURNAL_CACHE, keep_sig=ksig)
    frows = [r for r in frows if R.sizing_of(r) == R.SIZING_FIXED]
    rows = rows + frows
    live = live or {}
    keys = list(keys if keys is not None else R.RULER_ORDER)
    out = {"bad_lines": bad, "fixed_bad_lines": fbad, "books": {},
           "rulers": keys, "deposits": list(R.DEPOSITS),
           "sizings": list(R.SIZINGS), "sizing_title": dict(R.SIZING_TITLE),
           "sizing_plain": dict(R.SIZING_PLAIN)}
    # ИЗДЕРЖКИ УЧТЕНЫ В КАЖДОЙ СДЕЛКЕ (требование владельца 2026-09-07).
    # Деньги книги отсюда и до конца — нетто: комиссия тейкером на
    # каждом рунге и выходе, проскальзывание X3 на базовый вход и
    # рыночный выход, funding по рядам площадки. Второй колонки «нетто»
    # больше нет: две величины с одним именем «заработала» читатель
    # складывал глазами. Ядро одно — `costs.py`; импорт ленивый, потому
    # что costs читает этот модуль ради `_stats`, и импорт на уровне
    # модуля был бы кольцом. Отказ контекста — словами, не нулями: тогда
    # деньги остаются брутто, и это сказано в своде и на странице.
    try:
        import costs as CO
        # Контекст можно передать снаружи: общий счёт считает рядом ещё
        # два журнала теми же издержками, и второй разбор справочника и
        # рядов площадки был бы лишней памятью на машине без свопа.
        ctx = CO.context() if ctx is None else ctx
    except Exception as e:                                # noqa: BLE001
        CO, ctx = None, {"error": f"модуль издержек не читается: {e}"[:200]}
    if CO is None:
        cost_sum = {"error": ctx["error"], "n": len(rows), "applied": 0}
    else:
        try:
            rows, cost_sum = CO.apply_to_rows(rows, ctx)
        except Exception as e:                            # noqa: BLE001
            cost_sum = {"error": f"издержки не посчитаны: {e}"[:200],
                        "n": len(rows), "applied": 0}
    cost_sum["n_funding"] = ctx.get("n_funding")
    out["costs"] = cost_sum
    # Строки раскладываются по ячейкам ОДНИМ проходом: 24 фильтра по
    # всем строкам стоили 1.9 с на тёплом прогоне. Порядок строк в
    # ячейке — порядок журнала, как и у фильтра.
    by_cell = {}
    for r in rows:
        if not R.is_current(r):
            continue
        by_cell.setdefault((R.ruler_of(r), int(r.get("dep", 0)),
                            R.sizing_of(r)), []).append(r)
    for rk, dep, sizing in ((k, d, z) for k in keys for d in R.DEPOSITS
                            for z in R.SIZINGS):
            key = _cell(rk, dep, sizing)
            mine = by_cell.get((rk, int(dep), sizing), [])
            fwd, back = R.split_rows(mine)
            op = live.get(key)
            # Общий счёт собран из ДВУХ книг, и одного билета у него не
            # существует: у сторон он свой. Ставить сюда билет одной
            # стороны значило бы объявить её билет общим — прочерк с
            # расшифровкой по сторонам честнее.
            parts = R.parts_of(rk)
            b = {"deposit": dep, "ruler": rk, "ruler_title": R.ruler_title(rk),
                 # формат размера — у КАЖДОЙ книги, и у прежней тоже:
                 # читатель не вправе угадывать его по отсутствию поля
                 "sizing": sizing, "sizing_title": R.SIZING_TITLE[sizing],
                 "slots": (None if parts else R.slots(dep, rk)),
                 # Билет книги — ТОТ, которым она торгует: с долей, если
                 # доля объявлена (`rules.SHORT_SHARE`). Показав здесь
                 # билет без доли, страница называла бы число, которого
                 # в кассе не было.
                 "ticket": (None if parts else R.ticket_in(rk, rk, dep)),
                 "parts": ({p: {"title": R.ruler_title(p),
                                "side": R.side_of(p),
                                # билет, которым сторона ВХОДИТ в этот
                                # счёт, и рядом её собственный: правило
                                # доли видно числом, а не подразумевается
                                "ticket": R.ticket_in(rk, p, dep),
                                "ticket_own": R.ticket(dep, p),
                                "share_mult": R.pair_share_mult(rk, p),
                                "slots": R.slots(dep, p),
                                "stats": _stats([r for r in mine
                                                 if (r.get("book") or rk) == p],
                                                dep)}
                            for p in parts} if parts else None),
                 "all": _stats(mine, dep),
                 "forward": _stats(fwd, dep), "restored": _stats(back, dep),
                 # С какого момента у ЭТОЙ книги идёт запись вперёд: первое
                 # решение группы. По нему касса режет окно для просадки
                 # открытых «вперёд» (`attach_open_dd`); нет группы — None.
                 "forward_since": (min(float(r["at"]) for r in fwd)
                                   if fwd else None),
                 # что именно вычтено у ЭТОЙ книги: сумма комиссии,
                 # проскальзывания и funding и число сделок, у которых
                 # издержки измерить не удалось
                 "costs": _book_costs(mine),
                 "n_forward": len(fwd), "n_restored": len(back),
                 # правило «одно имя — одна позиция» проверяется ПО ЗАПИСИ
                 # каждый прогон: требование владельца, а не намерение кода
                 "dups": dups(mine),
                 "live_known": op is not None}
            if op is not None:
                b["open"] = op
            out["books"][key] = b
            # Закрытые позиции ячейки ключом «имя:вход» → итог — для
            # слежения за счётом (`account_watch`), которое сверяет
            # приращение итога с суммой новых закрытых. Поле служебное:
            # слежение забирает его из свода до записи артефакта.
            out.setdefault("_closed", {})[key] = {
                AW.pos_key(r): r.get("usd") for r in mine}
    # лучшие сделки семейства — из тех же строк НЕТТО, что и книги
    out["best"] = R.best_trades(rows, keys=keys)
    return out


def _pct(x, d=2):
    return "—" if x is None else f"{x * 100:+.{d}f} %"


def _tail_words(s):
    """Числа хвоста словами. Нет чисел — так и сказано, а не ноль.

    `--restat` ничего не считает; если в артефакте чисел нет вовсе (он
    прежнего образца), фраза обязана назвать причину — ноль здесь читался
    бы как «хвост не сработал ни разу».
    """
    t = s.get("tail")
    if not isinstance(t, dict) or not t:
        return ("Чисел этого прогона нет: их даёт только счётный прогон, "
                "а этот отчёт пересобран из журнала.")
    out = (f"На этом прогоне хвост дописан {t.get('minutes', 0)} минут "
           f"{t.get('syms', 0)} именам; исходов, посчитанных по котировке, "
           f"{t.get('closed_tail', 0)} из {t.get('closed_all', 0)} закрытых "
           f"позиций книг; вход из котировки отклонён у "
           f"{t.get('entry_dropped', 0)} решений; имён, у которых хвоста "
           f"нет и в книге, {t.get('dry', 0)} — такая позиция остаётся "
           f"оборванной, потому что отсутствие свидетельства не есть "
           f"свидетельство отсутствия.")
    w = t.get("cut_why")
    if isinstance(w, dict) and w:
        # Причины считаются по ЗАПИСЯМ (одно решение живёт в обеих
        # линейках), как и «исходов по котировке» рядом, — иначе два
        # числа одного прогона мерились бы в разных единицах.
        out += (" Оборванными остались записи по причинам: "
                + "; ".join(f"{k} — {v}" for k, v in
                            sorted(w.items(), key=lambda kv: -kv[1]))
                + ".")
    if t.get("zero_vol_tape"):
        out += (f" ВНИМАНИЕ: баров ЛЕНТЫ с нулевым объёмом "
                f"{t['zero_vol_tape']} — признак «принт был» перестал "
                f"различать, и правило лимитки надо перепроверить.")
    return out


def costs_block(s):
    """Раздел «издержки» — ОДИН на весь отчёт: деньги ниже уже нетто.

    Владелец 2026-09-07: «издержки не нужно считать отдельно, они должны
    быть учтены в каждой сделке». Поэтому здесь не вторая колонка денег,
    а расшифровка того, что уже вычтено, и число сделок, у которых
    вычесть не удалось.
    """
    c = s.get("costs") or {}
    L = ["## Издержки: учтены в каждой сделке", ""]
    if c.get("error") and not c.get("applied"):
        return L + [f"НЕ учтены: {c['error']}. Деньги ниже — БРУТТО, и это "
                    "не то же самое, что «издержек нет».", ""]
    L += [f"Комиссия тейкером на каждом рунге и выходе, проскальзывание "
          f"{c.get('slip_bp')} б.п. ({c.get('slip_source')}) на базовый вход "
          f"и рыночный выход ({', '.join(c.get('market_exits') or [])}), "
          "funding по рядам площадки исполнения. Лимитные рунги и тейк "
          "проскальзывания не платят по построению.", "",
          "| книга | депозит | сделок | из них с издержками | комиссия $ | "
          "проскальзывание $ | funding $ | издержки всего $ | брутто $ | "
          "нетто $ | медиана на сделку, б.п. маржи (комиссия / проскальз. / "
          "funding) | среднее, б.п. (там же) | худшая сделка по funding, "
          "б.п. |", "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
    for dep in R.DEPOSITS:
        for rk in (s.get("rulers") or R.RULER_ORDER):
            b = (s.get("books") or {}).get(_cell(rk, dep)) or {}
            bc = b.get("costs") or {}
            if not bc.get("n"):
                continue
            L.append(
                f"| {R.ruler_title(rk)} | ${dep:,.0f} | {bc['n']} | "
                f"{bc['applied']} | {-bc['fee_usd']:+.2f} | "
                f"{-bc['slip_usd']:+.2f} | {bc['fund_usd']:+.2f} | "
                f"{-bc['cost_usd']:+.2f} | {bc['gross_usd']:+.2f} | "
                f"{bc['net_usd']:+.2f} | "
                + " / ".join("—" if bc.get(x) is None else f"{bc[x]:+.1f}"
                             for x in ("fee_bp", "slip_bp", "fund_bp"))
                + " | "
                + " / ".join("—" if bc.get(x) is None else f"{bc[x]:+.1f}"
                             for x in ("fee_mean_bp", "slip_mean_bp",
                                       "fund_mean_bp"))
                + " | "
                + ("—" if bc.get("fund_worst_bp") is None
                   else f"{bc['fund_worst_bp']:+.0f}")
                + " |")
    notes = []
    if c.get("no_funding"):
        notes.append(f"у {c['no_funding']} сделок ряд funding не покрывает "
                     "жизнь позиции — funding им НЕ начислен (это прочерк, "
                     "а не ноль: он мал и разного знака, но не измерен)")
    if c.get("no_fills"):
        notes.append(f"у {c['no_fills']} сделок нет записи рунгов — издержки "
                     "не вычтены вовсе, их деньги брутто")
    if c.get("taker_fallback"):
        notes.append(f"у {c['taker_fallback']} сделок ставки тейкера в "
                     "справочнике нет — взята модальная")
    tails = []
    for dep in R.DEPOSITS:
        for rk in (s.get("rulers") or R.RULER_ORDER):
            bc = ((s.get("books") or {}).get(_cell(rk, dep)) or {}).get("costs") or {}
            m, a = bc.get("fund_bp"), bc.get("fund_mean_bp")
            if m is None or a is None:
                continue
            if abs(a) > 3 * max(abs(m), 0.5):
                tails.append(f"{R.ruler_title(rk)} ${int(dep)}: медиана "
                             f"{m:+.1f}, среднее {a:+.1f}, худшая "
                             f"{bc.get('fund_worst_bp'):+.0f} б.п.")
    if tails:
        L += ["", "**Funding — издержка ХВОСТА, а не средняя**: у "
              f"{len(tails)} книг среднее на сделку в разы дальше от нуля, "
              "чем медиана, то есть платят немногие позиции и платят "
              "много (долгое удержание на дорогой ставке). "
              + "; ".join(tails[:3]) + ".", ""]
    if notes:
        L += ["", "Чего не удалось измерить: " + "; ".join(notes) + ".", ""]
    else:
        L += ["", "Неизмеренных издержек нет: у всех сделок вычтены все три.",
              ""]
    L += ["Проскальзывание снято на 300 $ за имя (живой замер X3): у "
          "крупных билетов оно больше, поэтому нетто крупных депозитов — "
          "НИЖНЯЯ граница издержек. Отметка открытой позиции остаётся "
          "брутто: выхода ещё не было, и комиссию выхода вычитать не из "
          "чего.", ""]
    return L


def sizing_block(s):
    """Два формата размера рядом, ячейка к ячейке (решение владельца
    2026-10-09). Книги фиксированного билета нет — прочерк с причиной,
    а не ноль: журнала-близнеца ещё не было."""
    books = s.get("books") or {}
    titles = s.get("sizing_title") or dict(R.SIZING_TITLE)
    plain = s.get("sizing_plain") or dict(R.SIZING_PLAIN)
    rows = []
    for k, b in sorted(books.items()):
        if (b.get("sizing") or R.DEFAULT_SIZING) != R.DEFAULT_SIZING:
            continue
        f = books.get(R.cell_key(b.get("ruler") or "", b.get("deposit") or 0,
                                 R.SIZING_FIXED)) or {}
        rows.append((k, b.get("all") or None, f.get("all") or None,
                     f.get("n_journal", None)))
    if not rows:
        return []

    def cell(st, key, fmt):
        return "—" if not st or st.get(key) is None else fmt(st[key])

    L = ["## Формат размера: сложный процент против фиксированного билета", "",
         "Решение владельца 2026-10-09: у КАЖДОЙ ячейки два формата "
         "размера, и сравниваются они ячейка к ячейке. "
         + "; ".join(f"**{titles[z]}** — {plain[z]}" for z in R.SIZINGS)
         + ". Решения (имя, момент, плечо, уровни, выход) у форматов одни; "
         "различается раздача кассы, поэтому и состав взятых позиций "
         "может расходиться там, где свободных денег не хватило. "
         "Книга фиксированного билета живёт в своём журнале; пока его нет "
         "— прочерк, не ноль.", "",
         "| книга | сделок (сл. % / фикс) | Σ $ (сл. % / фикс) | итог (сл. % / фикс) | "
         "просадка (сл. % / фикс) |", "|---|--:|--:|--:|--:|"]
    for k, c, f, _nj in rows:
        L.append(f"| {k} | {cell(c, 'n', str)} / {cell(f, 'n', str)} | "
                 f"{cell(c, 'usd', lambda v: f'{float(v):+.2f}')} / "
                 f"{cell(f, 'usd', lambda v: f'{float(v):+.2f}')} | "
                 f"{cell(c, 'final', _pct)} / {cell(f, 'final', _pct)} | "
                 f"{cell(c, 'max_dd', _pct)} / {cell(f, 'max_dd', _pct)} |")
    missing = [k for k, _c, f, _n in rows if f is None]
    if missing:
        L += ["", f"Книги фиксированного билета без записи: {len(missing)} из "
              f"{len(rows)} — журнала-близнеца у них ещё нет (первый прогон "
              "после 2026-10-09 его создаёт)."]
    return L + [""]


def report(s):
    def tks(rk):
        return " / ".join(f"${R.ticket(d, rk):g}" for d in R.DEPOSITS)

    def sls(rk):
        return " / ".join(str(R.slots(d, rk)) for d in R.DEPOSITS)

    L = ["# DCA — бумажные книги на трёх депозитах", "",
         "Книг девять: три РЕЖИМА × три депозита. Внутри режима книги "
         "отличаются РОВНО депозитом: правила, гейты, ограда и "
         "выходы у них одни. Билет при этом НЕ один и тот же, и это не "
         "третья ось: он считается ОДНОЙ формулой — "
         "`максимум(пол режима, депозит / (пик режима × запас))`, — "
         "просто пол и пик у каждого режима свои.", "",
         "| режим | пол | пик | билет | мест |",
         "|---|--:|--:|--:|--:|"]
    for rk in R.RULER_ORDER:
        L.append(f"| {R.ruler_title(rk)} | ${R.floor_of(rk):g} | "
                 f"{R.peak_of(rk)} | {tks(rk)} | {sls(rk)} |")
    L += ["",
          "**Пол задаёт биржа, и он у режимов разный.** Минимальный "
          f"ордер площадки ровно ${R.MIN_NOTIONAL:g}, самый мелкий рунг "
          f"лестницы — {R.RUNG_SHARE:g} нотионала, значит маржа не бывает "
          "меньше `$5 / 0.25 / плечо`. Худшее плечо режима без гейта есть "
          "1× (забор выдаёт от единицы) — отсюда $20 и, с четвертью "
          f"запаса на просадку, пол ${R.TICKET_MIN:g}. У режима с гейтом "
          f"худший случай есть сам гейт ({R.AGGR_MIN_LEV:g}×), и пол "
          f"выходит вчетверо ниже — ${R.floor_of('aggr'):g}.", "",
          "**Потолок задаёт книга (решение владельца 2026-09-04): билет "
          "поднят так, чтобы хватало на ВСЕ места.** Пики ИЗМЕРЕНЫ по "
          "журналу: у двух режимов без гейта он один и тот же "
          f"({R.PEAKS['safe']} — они берут одни решения и различаются "
          f"лишь плечом), у режима с гейтом {R.PEAKS['aggr']}. Запас "
          f"{R.PEAK_MARGIN:g}× нужен потому, что пик есть максимум "
          "выборки, а сечение растёт с записью. Правило само говорит "
          "главное: **мелкий депозит наполнить нельзя** — у него "
          "связывает пол биржи.", "",
          "**Что здесь изменено 2026-09-04 и почему** (просьба владельца "
          "«оптимизировать книги под их названия»). Прежде на все три "
          "режима шёл пик ПУЛА, и «агрессивная» от этого стояла "
          "недогруженной: позиций у неё вдвое меньше, то есть её "
          "собственный пик ниже, и при полном по её меркам портфеле часть "
          "денег простаивала. Замер `name_check.py` назвал это числом — "
          "загрузка 4.0 % против 19.5 у «оптимальной», пик 59 % против "
          "100, — то есть имя было честным по позиции и нечестным по "
          "книге. **Билет при этом не стал особым:** формула одна на все "
          "режимы, различаются лишь их собственные пол и пик, поэтому "
          "режимы по-прежнему отличаются РОВНО одним объявленным "
          "правилом (гейтом плеча), и контрольная рука со старым билетом "
          "не нужна. Числа безопасной и оптимальной не сдвинулись ни на "
          "цент — их пол и пик прежние.", "",
          "**Чего правка НЕ чинит, и это надо знать до чтения таблицы.** "
          "Билет лечит простой денег при полном портфеле; он не лечит "
          "того, что режим с гейтом торгует вспышками — на нашей записи "
          "13 календарных дней из 26. Средняя загрузка у него останется "
          "заметно ниже: полный по своим меркам портфель он держит редко. "
          "Это свойство ГЕЙТА, а не недогруз по нашему выбору, и лечить "
          "его билетом нельзя — билет, поднятый до средней загрузки "
          "соседей, в пик потребовал бы больше денег, чем есть, и состав "
          "книги начал бы решаться очередью за кассой, а не правилом.", "",
          "**Биржевое правило соблюдается с первого дня:** у имени позиция "
          "одна, второй выбор по той же монете пропущен. Реплей D-серии "
          "этого не делал, и его «пик 3206» описывал ЛОТЫ, а не позиции.",
          "",
          "**Кривая одна: бэктест и live в общем счёте** (решение "
          "владельца 2026-09-04). Пересчёт по прошлому есть ПРЕДЫСТОРИЯ "
          "живой записи, а не вторая книга, и рвать её надвое незачем — "
          "у сделки бэктеста стоит метка. Решение считается записанным "
          f"вперёд, если попало в журнал не позже {R.AHEAD_H} ч после "
          f"самого себя (предел жизни позиции {R.HOLD_H} ч плюс двое "
          "суток на прогон). Числа обеих групп стоят рядом отдельной "
          "таблицей — и это не половинчатость: веса модели видели те "
          "часы, и без объёма бэктеста общая кривая читалась бы треком.",
          "",
          "**Считаются ПОЗИЦИИ, а не сделки.** У имени позиция одна, а "
          "входов у неё несколько: база плюс доливы лестницы. Поэтому в "
          "таблице стоит число закрытых позиций, рядом число входов, а "
          "открытые позиции идут ОТДЕЛЬНОЙ строкой с отметкой — до "
          "выхода их результат станет любым, и складывать его с "
          "закрытым нельзя.", "",
          f"**Версия правил книг — {R.RULES}, и запись начата с неё.** "
          "Смена версии отставляет прежние строки не из аккуратности: "
          "правило, по которому они писаны, было другим, и сшивать две "
          "кривые в одну значит показывать книгу, которой не было. "
          "Версия поднята трижды: билетом (пол режима и его же пик), "
          "исходом позиции, чей срок ещё шёл (ниже), и ТЕЙКОМ.", "",
          f"**Тейк (правка 2026-09-05, замер D8): цель от плавающей ТВХ, "
          f"расстояние {R.TAKE_MULT:g} обещания `mfe`.** Было — "
          "неподвижная цена `вход · (1 + mfe)`, тогда как ТВХ едет вниз "
          "с каждым доливом. Оба множителя выведены сеткой из 17 "
          "объявленных до прогона ячеек (`dca_ladder/out/D8-take-1m.md`): "
          "якорь берётся за согласованность (тейк по ТВХ платит "
          "тождественно «заполненный нотионал × доля»), расстояние — за "
          "деньги и форму (обещание стояло на 2.56 % при суточной σ "
          "имени 5.55 %). Вся прежняя история пересчитана этим правилом "
          "и лежит В ТОМ ЖЕ блоке с пометкой бэктеста — решение "
          "владельца: одна кривая, у сделки пересчёта метка.", "",
          f"**Решение, принятое до {time.strftime('%Y-%m-%d %H:%M', time.gmtime(R.RULES_SINCE))} "
          "UTC, помечено бэктестом по построению** — правило выбрано "
          "ПОСЛЕ того, как эти часы стали видны, и задержка записи тут "
          "ничего не меняет. Без этой границы каждая смена правил молча "
          "перекрашивала бы последние "
          f"{R.AHEAD_H} ч пересчёта в «вперёд».", "",
          "**Позиция, чей срок ещё идёт, больше не закрывается «по "
          "сроку».** Это дефект, найденный при этой правке: реплей "
          "кончал позицию последним баром записи и выдавал это за исход "
          "правила — тот же класс, что D7 нашла у обрыва ряда. Теперь "
          "«срок» засчитывается, только если окно дошло до планового "
          "конца; иначе позиция либо ЖИВА (её символ пишется до сих "
          "пор), либо оборвана записью (ряд символа кончился раньше "
          "остальных), и вторая в счёт не идёт вовсе.", "",
          "**Хвост ленты продолжается серединой стакана (решение "
          "владельца 2026-09-05), и это ПРАВИЛО книги, а не поправка.** "
          "Бары исходов читаются из ленты, а минута без единой сделки "
          "бара не даёт вовсе: у тонкого имени хвост окна пуст не "
          "потому, что цены не было, а потому, что по ней не торговали — "
          "стакан в те же минуты снимается раз в секунду. Позиция, чьё "
          "окно не дошло до конца только из-за отсутствия принтов, "
          "теперь получает исход по НАБЛЮДЁННЫМ ценам вместо вечного "
          "«оборвано записью». Правило держит три границы: дописывается "
          "только хвост (внутренние дыры не заполняются — по тем же "
          "барам считаются вход и цены рунгов); вход из котировки "
          "позицию не открывает (хвост продолжает начатое, а не заводит "
          "новых сделок); лимитка на минуте без принтов не заполняется "
          "вовсе — рунг и тейк исполняет чужой принт, а пол капитуляции, "
          "ликвидация и срок суть рыночные выходы против котировки и "
          "считаются. " + _tail_words(s) + " **Архива записи это не "
          "потребовало:** в журнал попадают только закрытые позиции, а "
          "закрытой позиция становится, когда её окно дошло до конца "
          "ЛЕНТОЙ, то есть хвост лежит вне её окна; оборванные же не "
          "писались вовсе. Значит правило не меняет ни одной записанной "
          "строки, а только добавляет исходы, которых не было. **Деньги "
          "от него ХУДЕЮТ, и это ожидалось**: замер `DCA-cut-check.md` "
          "дал −8.9…−121.2 $ по книгам (−0.05…−1.26 п.п. к депозиту) — "
          "оборванные позиции были в среднем хуже средней, и прежние "
          "числа книг слегка льстили.", "",
          "**Две колонки концентрации отвечают на РАЗНЫЕ вопросы.** «Без "
          "лучшего имени» ловит одну разогнанную монету; «без 3 лучших "
          "дней» ловит один рыночный эпизод, который раздаёт деньги "
          "десяткам имён разом, и первой колонке он невидим. Если вторая "
          "уводит итог в минус, книга описывает не правило, а тот эпизод. "
          "У книги моложе четырёх дней вычитать нечего, и там стоит "
          "прочерк — величина не измерена, а не равна нулю.", "",
          "**Режимов три, и книг поэтому девять.** Плечо не настройка "
          "агрессивности: оно выводится из неравенства безопасности, и "
          "режим задаёт, ИЗ ЧЕГО. "
          + " ".join(f"**{v['title'].capitalize()}** — {v['plain']}"
                     for k, v in ((k, R.RULERS[k]) for k in R.RULER_ORDER))
          + " Имена — ярлыки, а не вердикт: какой режим лучше, покажет "
          "форвард, и все три ведутся параллельно ровно затем, чтобы "
          "вопрос решали числа, а не выбор задним числом.", ""]
    L += costs_block(s)
    for name, key in (("Общий счёт: бэктест и live вместе", "all"),
                      ("Из него записано вперёд (live)", "forward"),
                      ("Из него пересчёт по прошлому (бэктест)", "restored")):
        L += [f"## {name}", "",
              "| режим | депозит | билет | мест | позиций | входов | "
              "имён | дней | "
              "$ | к депозиту | просадка | медиана дня | худший день | "
              "зелёных | укус | $ без лучшего имени | $ без 3 лучших дней |",
              "|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"
              "--:|--:|--:|"]
        # порядок «депозит, внутри линейки» ставит пару рядом: сравнивают
        # линейки при ОДНОМ депозите, а не депозиты при одной линейке
        for dep in R.DEPOSITS:
            for rk in R.RULER_ORDER:
                b = (s.get("books") or {}).get(_cell(rk, dep)) or {}
                nm, st = R.ruler_title(rk), b.get(key)
                if not st:
                    L.append(f"| {nm} | ${dep:,.0f} | "
                             f"${R.ticket(dep, rk):g} | "
                             f"{b.get('slots', '—')} | 0 | — | — | — | "
                             "— | — | — | — | — | — | — | — | — |")
                    continue
                L.append(
                    f"| {nm} | ${dep:,.0f} | "
                    f"${b.get('ticket', R.ticket(dep, rk)):g} | "
                    f"{b['slots']} | {st['n']} | "
                    f"{st.get('fills', st['n'])} | "
                    f"{st['names']} | {st['days']} | {st['usd']:,.2f} | "
                    f"{_pct(st['final'])} | {_pct(st['max_dd'])} | "
                    f"{_pct(st['day_median'], 3)} | "
                    f"{_pct(st['day_worst'])} | {st['day_green']:.2f} | "
                    f"{'—' if st['bite'] is None else st['bite']} | "
                    f"{st['usd_wo_top']:,.2f} | "
                    + ("—" if st.get("usd_wo_top3d") is None
                       else f"{st['usd_wo_top3d']:,.2f}") + " |")
        L.append("")
        if key == "forward" and all(
                not ((s.get("books") or {}).get(_cell(rk, d)) or {}).get(key)
                for d in R.DEPOSITS for rk in R.RULER_ORDER):
            L += ["Наблюдения ещё нет ни у одной книги, и это не пустота "
                  "показа: журнал начат сегодня, а решение попадает сюда "
                  "только после того, как его позиция закрылась. Первые "
                  "строки появятся следующим суточным прогоном.", ""]
    # --- открытые позиции: отметка, а не исход ---------------------------
    books = s.get("books") or {}
    known = [k for k in books if books[k].get("live_known")]
    L += ["## Открытые позиции", ""]
    if not known:
        L += ["Их числа даёт только счётный прогон: отметка живой позиции "
              "меняется каждый час, поэтому в журнал она не идёт никогда, "
              "а этот прогон был пересборкой свода. Прочерка тут нет — "
              "величина не потеряна, её просто не считали сегодня.", ""]
    else:
        L += ["Отметка по последнему бару записи, а не исход: до выхода "
              "результат станет любым. С закрытым счётом она не "
              "складывается нигде. «Оборвана записью» — позиция, чей ряд "
              "кончился раньше остальных (снятие с торгов либо дыра "
              "записи): исхода у неё нет, и в счёт она не идёт.", "",
              "| режим | депозит | открытых | отметка $ | к депозиту | "
              "оборвано записью |", "|---|---|--:|--:|--:|--:|"]
        for dep in R.DEPOSITS:
            for rk in R.RULER_ORDER:
                b = books.get(_cell(rk, dep)) or {}
                op = b.get("open")
                if not op:
                    continue
                n = len(op.get("positions") or [])
                mk = float(op.get("mark_usd") or 0.0)
                L.append(f"| {R.ruler_title(rk)} | ${dep:,.0f} | {n} | "
                         f"{mk:,.2f} | {_pct(mk / float(dep))} | "
                         f"{len(op.get('cut') or [])} |")
        L.append("")
    # --- разбивка по суткам: средний депозит, три режима рядом ----------
    mid = R.DEP_MAIN
    rows_by = {}
    for rk in R.RULER_ORDER:
        st = ((books.get(_cell(rk, mid)) or {}).get("all") or {})
        for d in (st.get("days_rows") or []):
            rows_by.setdefault(d["d"], {})[rk] = d
    if rows_by:
        L += [f"## По суткам, депозит ${mid:,.0f}", "",
              "Итог книги отвечает «сколько всего» и молчит о том, КОГДА: "
              "сумма за месяц может стоять на одном дне. Здесь общий счёт "
              "(бэктест и live вместе).", "",
              "| сутки | " + " | ".join(R.ruler_title(rk)
                                        for rk in R.RULER_ORDER) + " |",
              "|---|" + "--:|" * len(R.RULER_ORDER)]
        for d in sorted(rows_by):
            cells_ = []
            for rk in R.RULER_ORDER:
                x = rows_by[d].get(rk)
                cells_.append("—" if not x
                              else f"{x['usd']:,.2f} ({x['n']})")
            L.append(f"| {d} | " + " | ".join(cells_) + " |")
        L += ["", "В скобках — число закрытых позиций этого дня.", ""]
    # Требование владельца 2026-09-07 («обе руки остаются, но сделки не
    L += sizing_block(s)
    # дублируются») проверяется ЧИСЛОМ по записи, и вердикт выводится из
    # числа, а не стоит рядом с ним.
    dd = {k: (b.get("dups") or {}) for k, b in (s.get("books") or {}).items()
          if b.get("dups")}
    if dd:
        bad = {k: d for k, d in dd.items() if d.get("overlaps")}
        L += ["## Одно имя — одна позиция", "",
              "Решение владельца 2026-09-07: обе руки модели остаются "
              "(лист пишут и деревья, и сеть), но сделки не должны "
              "дублироваться. Дубль — это ПЕРЕСЕЧЕНИЕ во времени двух "
              "позиций книги по одному имени; повторный вход после "
              "закрытия дублем не считается — биржа его допускает, — но "
              "печатается рядом со своей паузой, потому что «книга вошла "
              "в ту же монету через час» и «книга держит её дважды» суть "
              "разные вещи.", ""]
        L += [("**Дублей нет ни в одной книге.**" if not bad else
               "**ДУБЛИ ЕСТЬ, и это дефект правила `one_per_name`: "
               + ", ".join(f"{k} — {d['overlaps']}" for k, d in sorted(bad.items()))
               + ".**"), "",
              "| книга | позиций | имён | дублей | повторов после закрытия | "
              "медиана паузы, ч | больше всего входов в одно имя |",
              "|---|--:|--:|--:|--:|--:|--:|"]
        for k in sorted(dd):
            d = dd[k]
            L.append(f"| {k} | {d['positions']} | {d['names']} | "
                     f"{d['overlaps']} | {d['repeats']} | "
                     f"{'—' if d['pause_median_h'] is None else d['pause_median_h']} | "
                     f"{d['max_per_name']} |")
        L += ["", "Проверка идёт по ЖУРНАЛУ, а не по намерению кода: "
              "правило живёт в `run_d6.one_per_name`, и убедиться в нём "
              "можно только по тому, что записано.", ""]
    one = s.get("one_name") or {}
    if one:
        L += ["## Гейт плеча и собственный пик режима", "",
              "Гейт стоит ПЕРВЫМ, до правила одной на имя: у режима с "
              "гейтом низкоплечевой ранний вход не случается вовсе, и имя "
              "остаётся свободным для рычажного. Пик считается по тому, "
              "что режим ВЗЯЛ, и стоит рядом с объявленным — тем, из "
              "которого посчитан билет. **Объявленный обязан быть не ниже "
              "измеренного:** ниже означает, что билет велик и книга "
              "теряет решения по кассе, и такая строка кричит, а не "
              "молчит.", "",
              "| режим | решений | отсеял гейт | после одной на имя | "
              "медиана плеча | свой пик позиций | объявлен |",
              "|---|--:|--:|--:|--:|--:|--:|"]
        for rk in R.RULER_ORDER:
            o = one.get(rk)
            if not o:
                continue
            ml = o.get("min_lev")
            L.append(
                f"| {R.ruler_title(rk)} | {o.get('positions', '—')} | "
                + ("нет гейта" if ml is None
                   else f"{o.get('gate_dropped', '—')} (плечо < {ml:g}×)")
                + f" | {o.get('kept', '—')} | "
                + ("—" if o.get("lev_median") is None
                   else f"{o['lev_median']:g}×") + " | "
                + ("—" if o.get("peak_names") is None
                   else str(o["peak_names"])) + " | "
                + ("—" if o.get("peak_declared") is None
                   else str(o["peak_declared"]))
                + (" ⚠ ниже измеренного" if o.get("peak_over") else "")
                + " |")
        over = [rk for rk in R.RULER_ORDER
                if (one.get(rk) or {}).get("peak_over")]
        L.append("")
        if over:
            L += ["**Объявленный пик ниже измеренного у режимов: "
                  + ", ".join(R.ruler_title(rk) for rk in over)
                  + ".** Значит билет посчитан от заниженного пика и "
                  "велик: книга берёт не все свои решения, а первые по "
                  "очереди за кассой, то есть отказ меняет и состав. "
                  "Число в `rules.PEAKS` объявлено до прогона и здесь не "
                  "правится — правка есть решение владельца.", ""]
    cells = s.get("cells") or {}
    L += ["## Что связывает депозит", ""]
    if not cells:
        L += ["Числа отказов даёт только счётный прогон, а этот был "
              "пересборкой свода из журнала. Прочерка тут нет: величины "
              "не потеряны, их просто не считали сегодня.", ""]
    else:
        L += [f"Числа счётного прогона {s.get('computed_at') or ''}. "
              "Касса раздаёт деньги по очереди решений, поэтому книга, "
              "которой не хватает мест, берёт не лучшие сигналы, а "
              "первые: отказ по кассе меняет не только объём, но и "
              "СОСТАВ.", "",
              "| режим | депозит | мест | взято | нет кассы | "
              "мельче пола |", "|---|---|--:|--:|--:|--:|"]
        for dep in R.DEPOSITS:
            for rk in R.RULER_ORDER:
                c = cells.get(_cell(rk, dep))
                if not c:
                    continue
                L.append(f"| {R.ruler_title(rk)} | ${dep:,.0f} | "
                         f"{c.get('slots', '—')} | {c.get('taken', '—')} | "
                         f"{c.get('no_cash', '—')} | "
                         f"{c.get('too_small', '—')} |")
        L.append("")
    L += ["## Чего эти числа НЕ описывают", "",
          "Живого исполнения здесь нет: сделки считаются реплеем по барам "
          "записи, а не сканером на живой цене. Значит не моделируются "
          "проскальзывание, очередь в стакане и задержка входа; долив "
          "лотов в одно имя запрещён правилом, а не сведён в позицию, то "
          "есть маржа и цена ликвидации по-прежнему считаются по каждой "
          "позиции отдельно — на бирже они считаются по слитой. Веса "
          "модели видели эти часы, поэтому пересчёт читается как оценка "
          "СВЕРХУ. Период один и режим рынка один.", ""]
    return "\n".join(L)


def rules_snapshot(keys=None):
    """Правила прогона в свод: страница описывает ИМИ то, что видит.

    Список книг здесь — ДЕЙСТВУЮЩИЙ (`R.RULER_ORDER`): снятая книга не
    попадает ни в порядок, ни в описания, и страница перестаёт рисовать
    её вкладку. Проверка этого места отдельная: подставной свод в тестах
    страницы однажды уже был собран новым правилом, пока живой писатель
    писал старым, и проверка молчала.
    """
    keys = list(keys if keys is not None else R.RULER_ORDER)
    return {"RULES": R.RULES, "TICKET": R.TICKET_MIN,
            "TICKET_MIN": R.TICKET_MIN, "PEAK_SEEN": R.PEAK_SEEN,
            "PEAK_MARGIN": R.PEAK_MARGIN,
            "TICKETS": {rk: {str(int(d)): R.ticket(d, rk)
                             for d in R.DEPOSITS} for rk in keys},
            "FLOORS": {rk: R.floor_of(rk) for rk in keys},
            "PEAKS": {rk: R.peak_of(rk) for rk in keys},
            "DEPOSITS": R.DEPOSITS, "AHEAD_H": R.AHEAD_H,
            "TAKE_ANCHOR": R.TAKE_ANCHOR, "TAKE_MULT": R.TAKE_MULT,
            "RULES_SINCE": R.RULES_SINCE,
            "HOLD_H": R.HOLD_H, "ONE_PER_NAME": R.ONE_PER_NAME,
            "MIN_EDGE_BP": R.MIN_EDGE_BP, "MIN_RR": R.MIN_RR,
            "SURVIVE_MULT": R.SURVIVE_MULT,
            "AGGR_MIN_LEV": R.AGGR_MIN_LEV,
            "FLOOR_FRAC": R.FLOOR_FRAC,
            "REPEAT_ADD": {"w": R.REPEAT_ADD_W, "cond": R.REPEAT_ADD_COND},
            "RULERS": {k: dict(R.RULERS[k]) for k in keys},
            # Версия правил семейства и ДЕНЬ её смены: страница обязана
            # сказать, почему «записанное вперёд» начинается не с начала
            # книги, иначе смена правил читается как остановка.
            "FAMILY_RULES": dict(R.FAMILY_RULES),
            "FAMILY_SINCE": dict(R.FAMILY_SINCE),
            # ветви правил (спека 18): свой день у сестры, оси и дерево
            "RULER_SINCE": dict(R.RULER_SINCE),
            "BRANCH_AXES": R.BRANCH_AXES, "TREE": R.tree(),
            "RULER_ORDER": keys}


def publish(name):
    sh = os.path.join(ROOT, "tools", "publish.sh")
    if os.path.exists(sh):
        subprocess.run(["bash", sh, name], check=False)


# Предел памяти длинного прогона, МБ. Короткий прогон держит 1200
# (`arm_book.MEM_LIMIT_MB`), общий счёт 1800; длинный — выше: кэш реплея
# 8 тысяч позиций и бары 31 открытой. Пик печатается в строке фаз —
# предел подтягивается к мере, а не наоборот.
RUN_MEM_LIMIT_MB = 2400


class Phases:
    """Секунды по фазам прогона — печатаются строкой и кладутся в артефакт
    (`timing`): куда уходят 47–100 с тёплого прогона, решается замером, а
    не догадкой (спека 17 §0, быстрая дорожка открытых позиций)."""

    def __init__(self):
        self.t = time.time()
        self.out = {}

    def mark(self, name):
        now = time.time()
        self.out[name] = round(self.out.get(name, 0.0) + now - self.t, 2)
        self.t = now

    def line(self):
        return ("фазы: " + ", ".join(f"{k} {v:g} с" for k, v in self.out.items())
                + f"; пик RSS {self.peak_rss_mb()} МБ")

    @staticmethod
    def peak_rss_mb():
        """Пик памяти прогона (ru_maxrss), МБ: ядро 06:36 15.10 убило прогон
        книг с 2.86 ГБ, а сколько прогон занимает обычно, никто не мерил."""
        try:
            import resource
            return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
        except Exception:                                 # noqa: BLE001
            return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--no-publish", action="store_true")
    ap.add_argument("--full", action="store_true",
                    help="не брать кэш реплея, пересчитать всё заново")
    ap.add_argument("--restat", action="store_true",
                    help="пересобрать свод и отчёт из журнала, не считая")
    a = ap.parse_args()
    # Семейство снято целиком (архив 28.12): считать нечего. Артефакт,
    # журнал и кэш реплея НЕ трогаются — это запись (пустой состав книг
    # переписал бы кэш пустым); читатель печатает «в архиве».
    arch = R.family_archived("sit")
    if arch:
        print(f"длинные книги: семейство в архиве с {arch} — живых книг нет, прогон не нужен")
        return 0
    os.makedirs(R.OUT, exist_ok=True)
    t0 = time.time()
    ph = Phases()
    extra, live = {}, None
    if a.restat:
        # Пересборка ничего не считает, но и не вправе ТЕРЯТЬ числа
        # счётного прогона: отказы кассы, окно решений и число позиций
        # описывают тот же журнал. Переносятся с меткой ТОГО прогона —
        # иначе они читались бы сегодняшними.
        try:
            with open(R.ARTIFACT, encoding="utf-8") as f:
                was = json.load(f)
            extra = {k: was[k] for k in
                     ("positions", "skipped", "window", "cells", "one_name",
                      "states", "data_end", "tail")
                     if k in was}
            # Открытые позиции переносятся ВМЕСТЕ с их меткой времени:
            # отметка живой позиции стареет, и выдать вчерашнюю за
            # сегодняшнюю значило бы соврать о деньгах, которых сейчас
            # столько нет. Возраст печатает страница.
            # `None` означает «не считали», пустой словарь — «считали, и
            # открытых нет». Смешав их, страница показала бы «открытых 0»
            # там, где просто не смотрели.
            live = (was["live"] if isinstance(was.get("live"), dict)
                    else None)
            if extra:
                extra["computed_at"] = was.get("computed_at") or time.strftime(
                    "%Y-%m-%d %H:%M",
                    time.gmtime(os.path.getmtime(R.ARTIFACT)))
        except (OSError, ValueError):
            extra = {}
    if not a.restat:
        # Список книг семейства БЕЗ снятых: снятая книга новых позиций не
        # открывает (решение владельца 2026-09-07 по зеркалам `*_s`), а
        # её журнал остаётся — запись не удаляется.
        keys = R.order_of("sit")
        # Пары (правило, параметр) у режимов повторяются: «агрессивная»
        # считает ту же глубину, что «оптимальная», и отличается ГЕЙТОМ.
        # Дубль в списке заставил бы дорогой проход дописать исходы в тот
        # же список дважды — то есть удвоил бы записи молча.
        pairs = []
        for k in keys:
            if RULERS[k] not in pairs:
                pairs.append(RULERS[k])
        # --- инкрементальный проход -------------------------------------
        # Дорого здесь чтение баров, а прошлое не меняется: закрытая
        # позиция при тех же правилах даст тот же исход, и считать её
        # заново каждый час незачем. Заново считаются НОВЫЕ решения и все
        # незакрытые — у них отметка меняется, и вчерашняя была бы ложью.
        cache, why = ((({}, "полный прогон по требованию") if a.full
                       else read_cache()))
        if why:
            print(f"кэш реплея не используется: {why}")
        ph.mark("кэш")
        # Обе стороны разом: бары читаются по символу, и второй проход
        # ради коротких книг стоил бы столько же, сколько первый.
        # Стороны берутся из ЖИВЫХ книг семейства: сняв короткие зеркала,
        # прогон перестаёт и читать их ноги — иначе дорогой проход считал
        # бы исходы, которые никуда не идут.
        sides = {R.side_of(k) for k in keys}
        legs = D6.gated_legs(limit=a.limit,
                             side=(None if len(sides) > 1 else
                                   next(iter(sides), "long")))
        ph.mark("решения")
        need = needs_replay(cache, legs, pairs)
        print(f"решений под гейтом {len(legs)}, в кэше "
              f"{len(cache) // max(1, len(pairs))}, считаю заново {len(need)}")
        # Источник баров — лента, ПРОДОЛЖЕННАЯ серединой стакана после
        # последнего принта (`tail.py`). Второй копии решения нет: исход
        # считает то же ядро, меняется только то, чем оно накормлено в
        # хвосте. Обе границы правила (вход не из котировки, лимитка не
        # заполняется без принта) держат `tail.apply` и `simulate_dca`.
        # журнал чтения не глушится: `read_hour` говорит им о спасении
        # испорченного архива, а такое молчание уже теряло сигнал
        # Предел памяти — В САМОМ прогоне (урок D10 и 06:36 15.10: ядро
        # выбирает жертву само, и у длинных книг предела не было — короткие
        # и общий счёт его давно несут). Сторож читает «СТОП: память» в
        # хвосте лога и не повторяет прогон час.
        import arm_book as AB
        glog = AB.guarded(print, limit=RUN_MEM_LIMIT_MB)
        src = TL.TailBars(log=glog, cache=TL.BARS_CACHE)
        got = D6.collect_recs(rulers=pairs, legs=legs, src=src, log=glog,
                              only=[(g["sym"], g["at"]) for g in need])
        ph.mark("реплей")
        tail = dict(src.stats(),
                    **TL.apply(got["recs"], src.last_tape,
                               src.last_book))
        print(f"хвост: имён с дописанным {tail['syms']}, минут "
              f"{tail['minutes']}, исходов по котировке {tail['marked']}, "
              f"вход из котировки отклонён у {tail['entry_dropped']} решений"
              + (f"; баров ЛЕНТЫ с нулевым объёмом {tail['zero_vol_tape']}"
                 if tail["zero_vol_tape"] else ""))
        for pr, lst in got["recs"].items():
            for r in lst:
                cache[(tuple(pr), r["sym"], round(float(r["at"]), 3))] = r
        # Обещание модели у записей ПРЕЖНЕГО образца (кэш их считал, когда
        # поля ещё не было) добирается ДО записи кэша: в памяти оно жило
        # бы один прогон, а общий счёт читает кэш с диска и не видел бы
        # его никогда (дефект 2026-09-22 у коротких записей). Ядро одно
        # на обе книги — `attach_fav`.
        attach_fav(cache.values(), legs, log=print)
        ph.mark("хвост и fav")
        write_cache(cache)
        ph.mark("запись кэша")
        by_pair = {tuple(pr): [] for pr in pairs}
        # не-крипто в кассу не идёт (15.10): кэш хранит и прежние исходы
        # по акциям — их держит не гейт ног, а это место; правило одно
        for (pr, sym, _at), r in cache.items():
            if pr in by_pair and D6.tradable(sym):
                by_pair[pr].append(r)
        # ветвь судьи спеки 19 — записи основной книги под решениями судьи
        import ai_branch as AIB
        packed, gates = {}, {}
        for k in keys:
            packed[k] = by_pair[tuple(RULERS[k])]
            if R.is_ai(k):
                packed[k], gates[k] = AIB.apply(packed[k], k)
        rows, cells, one, live = build_rows(packed)
        ph.mark("касса")
        append_journal(rows)
        ph.mark("журнал")
        extra = {"positions": sum(len(v) for v in by_pair.values())
                 // max(1, len(pairs)),
                 "replayed": got["positions"], "skipped": got["skipped"],
                 # окно считается по ВСЕМ решениям, а не по пересчитанным:
                 # инкрементальный прогон иначе объявлял бы окном
                 # последний час записи
                 "window": D6.window(legs), "cells": cells, "one_name": one,
                 "states": got.get("states"), "data_end": got.get("data_end"),
                 "live": live, "ai_gate": gates,
                 # Сколько денег книги посчитано по котировке, видно
                 # числом, а не пересказом: закрытые строки с пометкой
                 # считаются здесь же, из тех же строк, что легли в журнал.
                 "tail": dict(tail,
                              closed_tail=sum(1 for r in rows if r.get("tail")),
                              closed_all=len(rows)),
                 "computed_at": time.strftime("%Y-%m-%d %H:%M",
                                              time.gmtime())}
    s = summarize(live=live, keys=R.order_of("sit"))
    s.update(extra)
    attach_open_dd(s)
    s["watch"] = AW.safe_check(s, "sit")
    ph.mark("свод")
    s["secs"] = round(time.time() - t0, 1)
    s["timing"] = dict(ph.out)
    s["peak_rss_mb"] = ph.peak_rss_mb()
    s["rules"] = rules_snapshot()
    with open(R.ARTIFACT, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    ph.mark("артефакт")
    txt = report(s)
    with open(os.path.join(R.OUT, "DCA-paper.md"), "w",
              encoding="utf-8") as f:
        f.write(txt)
    print(txt)
    ph.mark("отчёт")
    print(ph.line())
    if not a.no_publish:
        publish("DCA: бумажные книги, три режима × три депозита")


if __name__ == "__main__":
    main()
