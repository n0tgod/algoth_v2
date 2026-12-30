#!/usr/bin/env python3
"""
Тесты S8.1. Главные — заглядывание (один тест на ВСЕ признаки, правило
M1) и правильность пути (MFE/MAE): на них стоит вся геометрия сделок,
и ошибка в них была бы невидима в результате.

    python3 research/s8_loop/test_s8.py
"""

import json
import os
import shutil
import sys
import tempfile
import time

import numpy as np

from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

import bookfeat as FB                                      # noqa: E402
import books as _BK                                        # noqa: E402
import train as _TR                                        # noqa: E402

# Архив 2026-12-28 снял с цикла большинство книг (`books.removed`):
# входов у них больше нет. Проверки ниже судят МЕХАНИКУ цикла — выбор,
# разбор, счёт, эхо — на всех книгах, поэтому идут на реестре без
# пометок снятия. Само снятие судит `test_archived_books_take_no_entries`
# на боевом реестре (`_LIVE_REGISTRY`), рядом с контрольным проходом.
_LIVE_REGISTRY = _BK.REGISTRY
_LIVE_CANDS_REMOVED = _BK.CANDIDATES_REMOVED
_BK.REGISTRY = tuple({k: v for k, v in b.items() if k != "removed"}
                     for b in _BK.REGISTRY)
_BK.CANDIDATES_REMOVED = None

# Пол входа главной книги на СИНТЕТИКЕ снимается: её прогнозы мельче
# живых, и пол оставил бы без выборов тесты, чей предмет — дедуп,
# касса и разбор, а не пол. Тест самого пола ставит его явно.
_TR.H4_FLOOR_BP = 0.0
import summary as SM                                       # noqa: E402
from book import BANDS                                     # noqa: E402
from research.common import fees as FEES                   # noqa: E402

FAILED = []
rng = np.random.default_rng(20260801)


def check(name, cond, detail=""):
    if cond:
        print(f"  ok   {name}")
    else:
        print(f"  ПАДЕНИЕ {name}: {detail}")
        FAILED.append(name)


# ---------- сводка часа ----------

def _snap(mid, reach_bp, t, big=1000.0):
    r = {"t": t, "bid": mid - 0.5, "ask": mid + 0.5,
         "bid_sz": 10.0, "ask_sz": 12.0, "upd": 7,
         "reach_b": reach_bp, "reach_a": reach_bp,
         "b": [[mid - 0.5, big / mid]], "a": [[mid + 0.5, 8.0]]}
    for w in BANDS:
        r[f"bq{w}"] = 100.0 * (1 + w * 1000)
        r[f"aq{w}"] = 90.0 * (1 + w * 1000)
    return r


def test_summary_censors_bands_by_reach():
    # Охват ±4 б.п. — как у BTC: самая узкая полоса требует пяти.
    rows = [_snap(1000.0, 4.0, i) for i in range(10)]
    out = SM.summarize_hour(rows, [])
    check("узкая полоса цензурирована охватом",
          out["bq_b0.0005"] is None and out["cov_b0.0005"] == 0.0,
          str(out["bq_b0.0005"]))
    rows = [_snap(1000.0, 60.0, i) for i in range(10)]
    out = SM.summarize_hour(rows, [])
    check("при охвате 60 б.п. измеримы полосы до ±0.5 %",
          out["bq_b0.005"] is not None and out["cov_b0.005"] == 1.0,
          str(out))
    check("охват и спред посчитаны",
          abs(out["reach_bp"] - 60.0) < 1e-9 and out["spread_bp"] > 0)


def test_summary_tape():
    rows = [_snap(1000.0, 60.0, i) for i in range(5)]
    trades = [
        {"ts": 1_000_000, "side": 1, "p": 1000.0, "v": 2.0},
        {"ts": 1_001_400, "side": 1, "p": 1001.0, "v": 1.0},
        {"ts": 1_001_600, "side": -1, "p": 999.0, "v": 3.0},
    ]
    out = SM.summarize_hour(rows, trades)
    check("дельта ленты по сторонам",
          abs(out["buy"] - 3001.0) < 1e-6 and abs(out["sell"] - 2997.0)
          < 1e-6, f"{out['buy']} {out['sell']}")
    check("всплеск — максимум секунды, а не среднее",
          abs(out["vol_max_1s"] - (1001.0 + 2997.0)) < 1e-6,
          str(out["vol_max_1s"]))
    check("торгуемых секунд две", out["traded_secs"] == 2,
          str(out["traded_secs"]))
    check("максимум цены пришёл из ленты",
          abs(out["mid_high"] - 1001.0) < 1e-9, str(out["mid_high"]))


def test_summary_roundtrip_through_store():
    """Синтетическая запись через настоящий Writer и read_hour."""
    from store import Writer
    d = tempfile.mkdtemp()
    w = Writer(d, log=lambda m: None)
    # Ровно внутрь часа: иначе двадцать секундных записей от «двух часов
    # назад» переползают через границу часа, попадают в соседний файл, и
    # тест падает в зависимости от времени суток.
    t0 = (time.time() - 7200) // 3600 * 3600 + 60
    hour = Writer.hour(t0)
    for i in range(20):
        s = _snap(500.0, 30.0, t0 + i)
        w.write("book", "TST", s, ts=t0 + i)
        w.write("trades", "TST",
                {"ts": int((t0 + i) * 1000), "side": 1 if i % 2 else -1,
                 "p": 500.0, "v": 1.0}, ts=t0 + i)
    w.close()
    from store import read_hour
    out = SM.summarize_hour(
        read_hour(os.path.join(d, "book", "TST"), hour),
        read_hour(os.path.join(d, "trades", "TST"), hour))
    check("сквозной прогон через хранилище",
          out is not None and out["n_snap"] == 20 and out["n_trades"] == 20,
          str(out))


def test_run_resumes_by_content():
    """Возобновление — по содержимому дневного файла (урок L2)."""
    from store import Writer
    d = tempfile.mkdtemp()
    w = Writer(d, log=lambda m: None)
    t0 = (time.time() - 7200) // 3600 * 3600 + 60
    for i in range(5):
        w.write("book", "AAA", _snap(10.0, 30.0, t0 + i), ts=t0 + i)
    w.close()
    outd = os.path.join(d, "summary")
    n1 = SM.run(d, outd, None, lambda m: None)
    n2 = SM.run(d, outd, None, lambda m: None)
    check("час посчитан один раз", n1 == 1 and n2 == 0, f"{n1} {n2}")
    day = Writer.hour(t0)[:10]
    with open(os.path.join(outd, "AAA", day + ".jsonl")) as f:
        rows = [json.loads(x) for x in f]
    check("строка сводки одна и с часом", len(rows) == 1
          and rows[0]["hour"] == Writer.hour(t0), str(rows))


# ---------- признаки и цели ----------

def synth_summary(S=40, D=600, seed=3):
    r = np.random.default_rng(seed)
    f = r.normal(0, 0.004, D)
    rets = f[None, :] + r.normal(0, 0.006, (S, D))
    close = 100 * np.cumprod(1 + rets, axis=1)
    high = close * (1 + np.abs(r.normal(0, 0.002, (S, D))))
    low = close * (1 - np.abs(r.normal(0, 0.002, (S, D))))
    s = {"mid_close": close, "mid_high": high, "mid_low": low,
         "n_snap": np.full((S, D), 3600.0),
         "spread_bp": np.abs(r.normal(5, 1, (S, D))),
         "upd": np.abs(r.normal(100, 10, (S, D))),
         "best_b": np.abs(r.normal(1e4, 1e3, (S, D))),
         "best_a": np.abs(r.normal(1e4, 1e3, (S, D))),
         "big_med": np.abs(r.normal(1e5, 1e4, (S, D))),
         "big_max": np.abs(r.normal(2e5, 2e4, (S, D))),
         "buy": np.abs(r.normal(1e6, 1e5, (S, D))),
         "sell": np.abs(r.normal(1e6, 1e5, (S, D))),
         "vol_max_1s": np.abs(r.normal(1e4, 1e3, (S, D))),
         "traded_secs": np.full((S, D), 1800.0),
         "depth_eat_b": np.abs(r.normal(2e5, 1e4, (S, D))),
         "depth_eat_a": np.abs(r.normal(2e5, 1e4, (S, D)))}
    for w in BANDS:
        s[f"bq_b{w}"] = np.abs(r.normal(1e5, 1e4, (S, D)))
        s[f"bq_a{w}"] = np.abs(r.normal(1e5, 1e4, (S, D)))
    # metrics/liq и контекст — чтобы общий тест заглядывания кусался
    # и на новых признаках, а не проходил их по пустым NaN
    s["fr"] = r.normal(0.0001, 0.0002, (S, D))
    s["mins_fund"] = np.abs(r.normal(120, 60, (S, D)))
    s["oi_usd"] = np.abs(r.normal(5e6, 5e5, (S, D)))
    s["basis_bp"] = r.normal(0, 3, (S, D))
    s["liq_long"] = np.abs(r.normal(1e4, 5e3, (S, D)))
    s["liq_short"] = np.abs(r.normal(1e4, 5e3, (S, D)))
    ts0 = 1785600000 - (1785600000 % 3600)
    ts = ts0 + np.arange(D) * 3600.0
    s["hour_ts"] = np.tile(ts, (S, 1))
    s["sector"] = np.array([[float(i % 5)] for i in range(S)])
    s["is_btc"] = np.array([[1.0 if i == 0 else 0.0] for i in range(S)])
    return s


def _mutate_after(s, t0, seed=9):
    r = np.random.default_rng(seed)
    out = {}
    for k, v in s.items():
        v2 = v.copy()
        v2[:, t0 + 1:] = np.abs(r.normal(50, 10, v2[:, t0 + 1:].shape))
        out[k] = v2
    return out


def test_no_lookahead_any_feature():
    s = synth_summary()
    t0 = 400
    a, _, _ = FB.feature_pack(s)
    b, _, _ = FB.feature_pack(_mutate_after(s, t0))
    for name in sorted(a):
        same = np.allclose(a[name][:, :t0 + 1], b[name][:, :t0 + 1],
                           equal_nan=True)
        check(f"будущее не трогает прошлое: {name}", same, name)
    s2 = {k: v.copy() for k, v in s.items()}
    s2["mid_close"][:, t0 - 5] *= 1.3
    c, _, _ = FB.feature_pack(s2)
    check("тест кусается",
          not np.allclose(a["ret_4h"][:, :t0 + 1], c["ret_4h"][:, :t0 + 1],
                          equal_nan=True))


def test_forward_path_exact():
    close = np.full((1, 10), 100.0)
    high = np.full((1, 10), 100.0)
    low = np.full((1, 10), 100.0)
    high[0, 4] = 103.0        # +300 б.п. в час 4
    low[0, 5] = 96.0          # −400 б.п. в час 5
    mfe, mae = FB.forward_path(close, high, low, h=4)
    # от часа 2 форвард накрывает часы 3..6: максимум 103, минимум 96
    check("MFE точен", abs(mfe[0, 2] - 300.0) < 1e-9, str(mfe[0, 2]))
    check("MAE точен от часа 2", abs(mae[0, 2] + 400.0) < 1e-9,
          str(mae[0, 2]))
    check("конец ряда — NaN, а не обрывок пути",
          np.isnan(mfe[0, -4:]).all(), str(mfe[0, -4:]))
    hole = high.copy()
    hole[0, 4] = np.nan
    mfe2, _ = FB.forward_path(close, hole, low, h=4)
    check("дыра внутри горизонта не рождает цели",
          np.isnan(mfe2[0, 2]), str(mfe2[0, 2]))


def test_formations_semantics():
    """Формации обязаны показывать то, что означают по-трейдерски.

    Не только «не заглядывают» (это делает общий тест), а именно смысл:
    сжатие диапазона даёт зажим меньше единицы, плоский ряд — полную
    проторговку, рост — положительный наклон и место у верха диапазона.
    """
    S, D = 2, 400
    close = np.full((S, D), 100.0)
    # символ 1 монотонно растёт — для наклонки и места в диапазоне
    close[1] = 100.0 + np.arange(D) * 0.1
    high = close * 1.01
    low = close * 0.99
    # у символа 0 последние 8 часов ход впятеро уже обычного — зажим
    high[0, -8:] = close[0, -8:] * 1.001
    low[0, -8:] = close[0, -8:] * 0.999
    # у растущего символа фитили узкие, иначе они забивают дрейф
    # и наклон измеряет шум свечи, а не ход
    high[1] = close[1] * 1.0001
    low[1] = close[1] * 0.9999
    f = FB.formations({"mid_close": close, "mid_high": high,
                       "mid_low": low})
    check("зажим < 1 на сжатии", f["squeeze_4h"][0, -1] < 0.5,
          str(f["squeeze_4h"][0, -1]))
    check("без сжатия зажим ~ 1",
          abs(f["squeeze_4h"][0, 200] - 1.0) < 0.2,
          str(f["squeeze_4h"][0, 200]))
    check("мало истории — NaN, а не число",
          np.isnan(f["squeeze_4h"][0, 10]), str(f["squeeze_4h"][0, 10]))
    check("плоский ряд — проторговка полная",
          f["dwell_24h"][0, 200] > 0.99, str(f["dwell_24h"][0, 200]))
    check("на плоском ряде наклона нет",
          abs(f["tilt_4h"][0, 200]) < 1e-9, str(f["tilt_4h"][0, 200]))
    check("на росте наклон положителен",
          f["tilt_4h"][1, 200] > 0.5, str(f["tilt_4h"][1, 200]))
    check("рост стоит у верха суточного диапазона",
          f["range_pos"][1, 200] > 0.9, str(f["range_pos"][1, 200]))


def test_metrics_liq_in_summary():
    """Сводка часа: funding/интерес/базис — последняя точка часа,
    ликвидации — суммы по сторонам с соглашением Bybit."""
    book = [_snap(100.0, 50.0, t) for t in range(10)]
    h_end = 1785600000.0
    met = [
        {"ts": (h_end - 3000) * 1000, "fr": 0.0009, "nft": 1, "oi": 1,
         "oiv": 1.0e6, "mark": 100.0, "idx": 100.0},
        {"ts": (h_end - 120) * 1000, "fr": 0.0001,
         "nft": (h_end + 7200) * 1000, "oi": 2, "oiv": 2.5e6,
         "mark": 100.1, "idx": 100.0},
    ]
    liq = [{"ts": 1, "side": "Buy", "p": 100.0, "v": 3.0},
           {"ts": 2, "side": "Sell", "p": 100.0, "v": 5.0},
           {"ts": 3, "side": "Sell", "p": 100.0, "v": 2.0}]
    row = SM.summarize_hour(book, [], met, liq, hour_end=h_end)
    check("ставка — последняя точка часа", row["fr"] == 0.0001,
          str(row.get("fr")))
    check("интерес в долларах — последняя точка",
          row["oi_usd"] == 2.5e6, str(row.get("oi_usd")))
    check("базис в б.п.", abs(row["basis_bp"] - 10.0) < 0.05,
          str(row.get("basis_bp")))
    check("минуты до начисления — от конца часа",
          abs(row["mins_fund"] - 120.0) < 0.2, str(row.get("mins_fund")))
    check("Buy — ликвидации ШОРТОВ", row["liq_short"] == 300.0,
          str(row.get("liq_short")))
    check("Sell — ликвидации ЛОНГОВ", row["liq_long"] == 700.0,
          str(row.get("liq_long")))
    bare = SM.summarize_hour(book, [])
    check("час без опроса метрик не выдумывает ни ставку, ни ноль "
          "ликвидаций", "fr" not in bare and "liq_long" not in bare)


def test_context_features():
    """Время, лидер, сектор, круглые числа — смыслом, не только
    отсутствием заглядывания."""
    # 2026-08-03 05:00 UTC — понедельник
    from datetime import datetime as DT, timezone as TZ
    ts0 = DT(2026, 8, 3, 5, tzinfo=TZ.utc).timestamp()
    S, D = 6, 30
    ts = np.tile(ts0 + np.arange(D) * 3600.0, (S, 1))
    ck = FB.clock_features({"hour_ts": ts}, ts)
    check("понедельник распознан", ck["dow"][0, 0] == 0.0,
          str(ck["dow"][0, 0]))
    check("час суток по кругу", abs(
        ck["hod_sin"][0, 0] - np.sin(2 * np.pi * 5 / 24)) < 1e-12)
    check("вторник наступает через 19 часов",
          ck["dow"][0, 19] == 1.0, str(ck["dow"][0, 19]))

    close = np.full((S, D), 100.0)
    close[0] = 100.0 * (1.01 ** np.arange(D))      # BTC растёт
    close[4] = 100.0 * (1.02 ** np.arange(D))      # одиночка без сектора
    s = {"is_btc": np.array([[1.], [0.], [0.], [0.], [0.], [0.]]),
         "sector": np.array([[0.], [0.], [0.], [0.], [np.nan], [0.]])}
    lf = FB.leader_features(s, close)
    r4 = close[0, 10] / close[0, 6] - 1.0
    check("ход BTC разослан всем", abs(lf["btc_ret_4h"][3, 10] - r4) < 1e-12)
    # сектор кода 0 — пять имён (0,1,2,3,5): BTC растёт, остальные
    # плоские; растущая одиночка (ряд 4) исключена NaN-сектором.
    # Среднее для плоского ряда 1 без себя — (ход BTC + 0 + 0 + 0) / 4
    want = r4 / 4.0
    check("сектор считается без себя",
          abs(lf["sec_ret_4h"][1, 10] - want) < 1e-12,
          str(lf["sec_ret_4h"][1, 10]))
    check("отставание от сектора — своё минус чужое",
          abs(lf["rel_sec_4h"][1, 10] - (0.0 - want)) < 1e-12)
    check("без сектора — пропуск, а не ноль",
          np.isnan(lf["sec_ret_4h"][4, 10]))

    d = FB.dist_round(np.array([[90000.0, 90500.0, 0.05]]))
    check("на круглом — ноль", d[0, 0] == 0.0, str(d[0, 0]))
    check("между круглыми — половина", abs(d[0, 1] - 0.5) < 1e-9,
          str(d[0, 1]))
    check("мелкая цена — своя сетка", d[0, 2] == 0.0, str(d[0, 2]))

    x = np.full((1, 10), 100.0)
    x[0, 3] = np.nan
    ch = FB.lagged_change(x, 4)
    check("изменение через дыру — пропуск", np.isnan(ch[0, 7]))
    check("изменение без дыры — число", np.isfinite(ch[0, 8]))


def test_eligibility_floor():
    s = synth_summary(S=35, D=300)
    s["n_snap"][3, :] = 100.0          # книга писалась три минуты в час
    _, r, elig = FB.feature_pack(s)
    check("недописанный час — не сечение (правило по числу)",
          not elig[3].any())
    check("остальные в сечении", elig[0].sum() > 250)


def test_eligibility_by_coverage():
    """Пригодность часа — покрытие во времени, а не число снимков.

    Дефект живого сервера: на 540 символах проход снимков дольше
    секунды, полностью записанный час даёт ~1200 снимков вместо 3600,
    и правило по числу давало РОВНО НОЛЬ сечений — модель не обучилась
    бы никогда при исправной записи.
    """
    S, D = 4, 10
    close = np.full((S, D), 100.0)
    n_snap = np.full((S, D), 1200.0)      # редкая сетка, час записан
    span = np.full((S, D), 3550.0)
    gap = np.full((S, D), 3.0)
    span[1] = 400.0                        # обрывок после перезапуска
    gap[2] = 900.0                         # дыра в четверть часа
    ok = FB.eligibility(close, n_snap, span, gap)
    check("редкая сетка при полном покрытии — сечение", ok[0].all())
    check("обрывок часа — не сечение", not ok[1].any())
    check("дыра длиннее пяти минут — не сечение", not ok[2].any())

    # Сводка старого образца охвата не несёт: правило по числу остаётся,
    # и пропуск полей не открывает ворота молча.
    old = FB.eligibility(close, n_snap, np.full((S, D), np.nan),
                         np.full((S, D), np.nan))
    check("без охвата судим по числу, 1200 < 1800 — не сечение",
          not old.any())


def test_targets_shapes_and_direction():
    s = synth_summary(S=35, D=400)
    f, r, elig = FB.feature_pack(s)
    t = FB.target_pack(s, r, elig, f["beta"])
    want = [f"{k}_{h}h" for k in ("fwd", "mfe", "mae")
            for h in FB.HORIZONS]
    # Единицы собственной σ — на КАЖДОМ горизонте: решением владельца
    # на этот порядок переводятся книги 1 ч и 4 ч, а у 24 ч заводится
    # второй вариант рядом с прежним. Порядок сечения нельзя задать
    # целью, которой не существует.
    want += [f"{k}_{h}h_z" for k in ("fwd", "mfe", "mae")
             for h in FB.HORIZONS]
    check("цели всех горизонтов на месте",
          sorted(t) == sorted(want), str(sorted(t)))
    # Цель в σ обязана СНИМАТЬ масштаб волатильности, а не повторять
    # сырую в других единицах. Общая синтетика для этого не годится:
    # у неё все монеты одной волатильности, снимать нечего, и проверка
    # прошла бы вхолостую. Здесь своя пара — тихая и бешеная.
    g = np.random.default_rng(11)
    D2 = 400
    quiet = 100 * np.exp(np.cumsum(g.normal(0, 0.001, D2)))
    wild = 100 * np.exp(np.cumsum(g.normal(0, 0.010, D2)))
    c2 = np.vstack([quiet, wild])
    s2 = {"mid_close": c2, "mid_high": c2 * 1.001, "mid_low": c2 * 0.999,
          "n_snap": np.full((2, D2), 3600.0)}
    r2 = np.full_like(c2, np.nan)
    r2[:, 1:] = np.diff(np.log(c2), axis=1)
    t2 = FB.target_pack(s2, r2, np.isfinite(c2), np.ones((2, D2)))
    raw = [np.nanmedian(np.abs(t2["mfe_4h"][i])) for i in (0, 1)]
    z = [np.nanmedian(np.abs(t2["mfe_4h_z"][i])) for i in (0, 1)]
    check("цель в σ снимает масштаб волатильности",
          raw[1] / raw[0] > 3.0 and z[1] / z[0] < 1.5,
          f"сырая {raw[1]/raw[0]:.2f}, в сигмах {z[1]/z[0]:.2f}")
    ok = np.isfinite(t["mfe_4h"]) & np.isfinite(t["mae_4h"])
    # MFE бывает отрицательным (цена ни разу не поднялась выше входа),
    # MAE — положительным; настоящий инвариант пути: максимум не ниже
    # минимума.
    check("MFE ≥ MAE там, где оба есть",
          (t["mfe_4h"][ok] >= t["mae_4h"][ok] - 1e-9).all())


def test_one_name_one_position():
    """Одно имя — одна позиция: долив своей стороны, схлопывание чужой.

    Требование ПЛОЩАДКИ, а не удобство: на одном аккаунте нельзя
    держать два отдельных лонга по одной паре. Четырёхчасовые книги
    входили каждый час и держали до четырёх лотов на имени.

    Проверяются ЧИСЛА: долив не трогает позиции своей стороны, а
    встречный сигнал закрывает САМЫЙ СТАРЫЙ лот по своей цене входа,
    сам позиции не открывает и из записи не исчезает.
    """
    import trades as TR

    def leg(px, fwd=40.0):
        return {"sym": "AUSDT", "px": px, "fwd": fwd, "mae": -20.0}

    h = ["2026-08-05-10", "2026-08-05-11", "2026-08-05-12"]
    picks = [
        {"arm": "gbm", "hour": h[0], "long": [leg(100.0)], "short": []},
        {"arm": "gbm", "hour": h[1], "long": [leg(110.0)], "short": []},
        {"arm": "gbm", "hour": h[2], "long": [],
         "short": [leg(121.0, -40.0)]},
    ]
    now = (TR._ts(h[2]) or 0) + 9 * 3600
    tr = {t["hour"]: t for t in TR.build(picks, [], hold_h=4, now=now)}
    check("долив своей стороны позиции не отменяет",
          tr[h[0]].get("opened_at") and tr[h[1]].get("opened_at"),
          str([tr[h[0]].get("state"), tr[h[1]].get("state")]))
    check("встречный сигнал позиции не открыл",
          tr[h[2]]["state"] == "схлопнула позицию"
          and tr[h[2]].get("opened_at") is None,
          str(tr[h[2]])[:140])
    check("схлопнувший выбор остался в записи, а не исчез",
          tr[h[2]].get("netted_with") == h[0],
          str(tr[h[2]].get("netted_with")))
    # Закрыт САМЫЙ СТАРЫЙ лот по цене входа встречного: 100 → 121 есть
    # +2100 б.п. хода.
    v = tr[h[0]]
    check("закрыт старший лот по цене встречного входа",
          v["state"] == "закрыта" and v.get("got_bp") == 2100.0,
          f"{v.get('state')} / {v.get('got_bp')}")
    check("причина выхода названа",
          v.get("exit_reason") == "встречный сигнал закрыл позицию",
          str(v.get("exit_reason")))
    # Второй лот схлопывание НЕ трогает: закрывается только старший.
    # Его состояние тут «ждёт разбора» — горизонт кончился, разбора в
    # синтетике нет; важно, что позиция при нём осталась своя.
    check("второй лот схлопыванием не тронут",
          tr[h[1]].get("exit_reason") is None
          and tr[h[1]].get("opened_at"),
          f"{tr[h[1]]['state']} / {tr[h[1]].get('exit_reason')}")
    # Долив сам по себе ничего не меняет: без встречного сигнала обе
    # позиции живут как прежде.
    tr2 = TR.build(picks[:2], [], hold_h=4, now=now)
    check("без встречного сигнала оба входа живут как прежде",
          len(tr2) == 2 and all(t.get("opened_at") for t in tr2),
          str([t.get("state") for t in tr2]))


def test_merge_adds_shows_one_position():
    """Долив — точка на одной позиции, а не отдельная сделка.

    Просьба владельца: лоты одного имени накладываются друг на друга и
    на графике не читаются. Проверяются ЧИСЛА: средняя цена входа
    взвешена размером, доливы перечислены с размерами, выходы идут
    разгрузкой по времени, а закрывшаяся позиция НЕ склеивается со
    следующей — иначе разгрузка описывала бы то, чего не было.
    """
    import trades as TR

    def lot(px, size, opened, closes, state="закрыта", net=10.0):
        return {"arm": "gbm", "sym": "AUSDT", "side": "long",
                "hour": f"H{opened}", "entry_px": px, "size": size,
                "opened_at": opened, "closes_at": closes,
                "state": state, "net_bp": net if state == "закрыта" else None,
                "pnl": (size * net / 1e4) if state == "закрыта" else None}

    # Три лота одной позиции: 100 @ 100$, 110 @ 50$, 120 @ 50$.
    tr = [lot(100.0, 100.0, 0, 3600), lot(110.0, 50.0, 600, 7200),
          lot(120.0, 50.0, 1200, 10800)]
    rows = TR.merge_adds(tr)
    check("три лота стали одной позицией", len(rows) == 1,
          str(len(rows)))
    h = rows[0]
    # (100·100 + 110·50 + 120·50) / 200 = 107.5
    check("средняя цена входа взвешена РАЗМЕРОМ",
          abs(h["avg_px"] - 107.5) < 1e-9, str(h["avg_px"]))
    check("суммарный размер и число лотов на месте",
          h["size_total"] == 200.0 and h["lots"] == 3,
          f"{h['size_total']} / {h['lots']}")
    check("доливы перечислены с размерами",
          [a["size"] for a in h["adds"]] == [50.0, 50.0],
          str(h["adds"]))
    check("разгрузка идёт по времени, тремя выходами",
          [e["at"] for e in h["exits"]] == [3600, 7200, 10800],
          str([e["at"] for e in h["exits"]]))

    # Деньги головной строки описывают ВСЮ позицию. Головная сделка —
    # копия первого лота, и без этого показ печатал бы размер позиции
    # рядом с прибылью одного лота.
    def lot2(px, size, opened, closes, net, state="закрыта", ex=None,
             live=None):
        q = lot(px, size, opened, closes, state, net)
        q["got_bp"] = net
        if state == "закрыта":
            q["exit_px"] = ex
            q["exit_ts"] = closes
            q["exit_reason"] = f"выход {opened}"
        else:
            q["unreal_net_bp"] = live
        return q

    # 100 $ дали +20 б.п., 100 $ дали −40; обе разгрузки закрыты.
    full = TR.merge_adds([lot2(100.0, 100.0, 0, 3600, 20.0, ex=100.2),
                          lot2(100.0, 100.0, 600, 7200, -40.0, ex=99.6)])
    fh = full[0]
    check("прибыль позиции — сумма лотов, а не первого",
          abs(fh["pnl"] - (0.2 - 0.4)) < 1e-9, str(fh["pnl"]))
    check("ход позиции взвешен размером",
          fh["net_bp"] == -10.0 and fh["got_bp"] == -10.0,
          f"{fh['net_bp']} / {fh['got_bp']}")
    check("конец позиции — ПОСЛЕДНЯЯ разгрузка, а не первый выход",
          fh["state"] == "закрыта" and fh["exit_px"] == 99.6
          and fh["exit_ts"] == 7200,
          f"{fh['state']} / {fh['exit_px']} / {fh['exit_ts']}")
    # Первый лот закрыт, второй жив: позиция НЕ закрыта, и открытая
    # часть идёт отдельной отметкой, а не складывается с закрытой.
    part = TR.merge_adds(
        [lot2(100.0, 100.0, 0, 3600, 20.0, ex=100.2),
         lot2(100.0, 100.0, 600, 7200, 0.0, state="открыта", live=55.0)])
    ph = part[0]
    check("позиция с живым лотом закрытой не называется",
          ph["state"] == "открыта" and ph["lots_closed"] == 1,
          f"{ph['state']} / {ph['lots_closed']}")
    check("у незакрытой позиции цены выхода нет вовсе",
          ph.get("exit_px") is None, str(ph.get("exit_px")))
    check("закрытая часть и открытая идут РАЗНЫМИ числами",
          ph["pnl"] == 0.2 and ph["net_bp"] == 20.0
          and ph["unreal_net_bp"] == 55.0,
          f"{ph['pnl']} / {ph['net_bp']} / {ph['unreal_net_bp']}")

    # Закрывшаяся позиция и новая позже — ДВЕ позиции, не одна.
    tr2 = [lot(100.0, 100.0, 0, 3600), lot(90.0, 100.0, 7200, 10800)]
    check("новая позиция после закрытия не склеивается с прежней",
          len(TR.merge_adds(tr2)) == 2,
          str(len(TR.merge_adds(tr2))))
    # Схлопнувший сигнал позиции не имеет и в показ не идёт.
    tr3 = [lot(100.0, 100.0, 0, 3600),
           {"arm": "gbm", "sym": "AUSDT", "side": "short",
            "opened_at": None, "state": "схлопнула позицию"}]
    check("схлопнувший сигнал в склейку не попадает",
          len(TR.merge_adds(tr3)) == 1, str(len(TR.merge_adds(tr3))))


def test_name_cap_and_inv_risk_sizing():
    """Забор 10 % на имя и рука 1/σ² — числами, с отрицательным смыслом.

    Потолок: сумма позиций одного имени не превышает долю капитала,
    срез помечен полем, чужие имена не задеты. Рука: внутри часа веса
    обратны квадрату предсказанного хода против, пол из сечения ловит
    ловушку замороженных рядов (крошечный |mae| не забирает корзину).
    """
    import trades as TR

    def leg(sym, mae=-20.0):
        return {"sym": sym, "px": 100.0, "fwd": 40.0, "mae": mae}

    hrs = ["2026-08-05-10", "2026-08-05-11", "2026-08-05-12"]
    now = (TR._ts(hrs[-1]) or 0) + 9 * 3600
    # Одно имя три часа подряд, hold 4: лоты живут одновременно, и
    # потолок обязан срезать третий в ноль, а второй — до остатка.
    picks = [{"arm": "gbm", "hour": h, "long": [leg("AUSDT")],
              "short": []} for h in hrs]
    tr = TR.build(picks, [], hold_h=4, now=now)
    TR.account(tr, "gbm", hold_h=4)
    by = {t["hour"]: t for t in tr}
    s0, s1, s2 = (by[h].get("size") or 0.0 for h in hrs)
    check("потолок держит сумму по имени на 10 % капитала",
          abs(s0 + s1 + s2 - 0.10 * TR.START_BALANCE) < 1.0,
          f"{s0:.2f}+{s1:.2f}+{s2:.2f}")
    check("срез потолком помечен полем, а не молчит",
          by[hrs[-1]].get("name_capped") is True,
          str(by[hrs[-1]].get("name_capped")))
    # Чужое имя потолком не задето: обычная доля слота.
    picks2 = picks + [{"arm": "gbm", "hour": hrs[0],
                       "long": [leg("BUSDT")], "short": []}]
    tr2 = TR.build(picks2, [], hold_h=4, now=now)
    TR.account(tr2, "gbm", hold_h=4)
    other = next(t for t in tr2 if t["sym"] == "BUSDT")
    # Потолок AUSDT не съедает бюджет BUSDT: у каждого имени СВОЙ
    # потолок. Сам BUSDT здесь тоже упирается в свои 10 % (двум ногам
    # часа при hold 4 касса предлагает по 12.5 %) — важно, что он
    # получил ПОЛНЫЕ свои 10 % капитала, а не остаток от чужого.
    check("чужое имя живёт своим потолком, а не остатком чужого",
          abs((other.get("size") or 0)
              - 0.10 * TR.START_BALANCE) < 1.0,
          str(other.get("size")))
    # Рука 1/σ²: спокойной ноге больше, бешеной меньше; нога с
    # крошечным |mae| упирается в пол сечения, а не забирает корзину.
    picks3 = [{"arm": "gbm", "hour": hrs[0],
               "long": [leg("QUIET", -10.0), leg("WILD", -40.0),
                        leg("FROZEN", -0.001), leg("MIDA", -15.0),
                        leg("MIDB", -20.0)], "short": []}]
    tr3 = TR.build(picks3, [], hold_h=1, now=now)
    TR.account(tr3, "gbm", hold_h=1, sizing="inv_risk2")
    sz = {t["sym"]: t.get("size") or 0.0 for t in tr3}
    check("спокойной ноге больше, чем бешеной",
          sz["QUIET"] > sz["WILD"] * 3,
          str(sz))
    total = sum(sz.values()) or 1.0
    check("замороженная нога не забирает корзину (пол из сечения)",
          sz["FROZEN"] / total < 0.6, f"{sz['FROZEN']/total:.2f}")


def test_zero_length_trade_returns_its_money():
    """Сделка, закрытая в секунду своего же входа, не течёт кассой.

    Живой случай: CATIUSDT открыта и закрыта в 18:08:35. Правило
    «внутри секунды выход раньше входа» верно для ЧУЖИХ сделок, а свою
    оно ставило перед её же входом: размер на момент выхода не
    проставлен, pnl считался от нуля, а занятые деньги не возвращались
    уже никому. Касса беднела, и следующим входам доставался размер 0 —
    сверка с ядром показала это тремя строками разом.

    Проверяются ДЕНЬГИ: у нулевой сделки настоящий размер и настоящий
    pnl, а следующий вход получает размер, а не ноль.
    """
    import trades as TR

    t0 = 1_786_000_000
    def leg(sym, opened, closed, net):
        return {"arm": "gbm", "hour": "2026-08-08-17", "sym": sym,
                "side": "long", "state": "закрыта", "opened_at": opened,
                "closes_at": closed, "exit_ts": closed, "net_bp": net}
    # Первая живёт одну секунду, вторая заходит следом.
    tr = [leg("AUSDT", t0, t0, -50.0), leg("BUSDT", t0 + 1, t0 + 60, 20.0)]
    hist, bal = TR.account(tr, "gbm", slots=2)
    a, b = tr
    check("нулевая сделка получила настоящий размер",
          a["size"] > 0, str(a.get("size")))
    check("её деньги посчитаны от размера, а не от нуля",
          a["pnl"] < 0 and abs(a["pnl"] - a["size"] * -50.0 / 1e4) < 1e-9,
          str(a.get("pnl")))
    check("следующему входу досталась касса, а не ноль",
          b["size"] > 0, str(b.get("size")))
    # Деньги обязаны сойтись: старт плюс сумма результатов.
    check("баланс сходится с суммой сделок",
          abs(bal - TR.START_BALANCE - a["pnl"] - b["pnl"]) < 0.01,
          f"{bal} против {TR.START_BALANCE + a['pnl'] + b['pnl']}")


def test_rank_key_reorders_the_section():
    """Книга в σ обязана ранжировать ДРУГОЙ величиной.

    Без этой проверки `rank_key` можно было бы обойти, и книга молча
    стала бы копией главной: на диске два каталога, в отчёте две
    книги, а сравнивать нечего — ответ, неотличимый от вопроса.
    Отрицательный контроль (ранжирование всегда по сырому прогнозу)
    обязан ронять именно её.

    Заодно закрепляется, что ожидание в записи остаётся СЫРЫМ: две
    книги меряются «обещание / факт» в одних единицах, иначе сравнить
    их нечем.
    """
    import train as T

    class Fake:
        def __init__(self, v):
            self.v = np.asarray(v, dtype=float)

        def predict(self, x):
            return self.v[:len(x)]

    n = 6
    syms = [f"S{i}USDT" for i in range(n)]
    # Сырой прогноз растёт с номером, прогноз в σ — убывает: у двух
    # ранжирований крайние имена ровно противоположны.
    raw = Fake([10.0, 20.0, 30.0, 40.0, 50.0, 60.0])
    zed = Fake([60.0, 50.0, 40.0, 30.0, 20.0, 10.0])
    models = {("gbm", "fwd_4h"): raw,
              ("gbm", "mae_4h"): Fake([-20.0] * n),
              ("gbm", "mfe_4h"): Fake([40.0] * n),
              ("gbm", T.RANK_Z): zed}
    x = np.zeros((n, 1, 3))
    mats = {"mid_close": np.full((n, 1), 100.0)}
    rows_m, grid = list(range(n)), ["2026-08-09-10"]
    kw = dict(models=models, x=x, mats=mats, syms=syms, rows_m=rows_m,
              j_last=0, grid=grid,
              nov_lo=np.full(3, -9.0), nov_hi=np.full(3, 9.0),
              book_root=None, log_=lambda m: None)
    # Векторы сечения пишутся в каталог модели; на время проверки он
    # временный — писать в боевой из теста нельзя, живой IC считается
    # по этому же файлу.
    d = tempfile.mkdtemp()
    was = T.MODEL_DIR
    try:
        T.MODEL_DIR = d
        a = T.make_pick("gbm", 4, **kw)
        b = T.make_pick("gbm", 4, rank_key=T.RANK_Z, **kw)
    finally:
        T.MODEL_DIR = was
        shutil.rmtree(d, ignore_errors=True)
    check("обе книги выбрали по три ноги",
          len(a["long"]) == 3 and len(b["long"]) == 3,
          str([len(a["long"]), len(b["long"])]))
    la = [q["sym"] for q in a["long"]]
    lb = [q["sym"] for q in b["long"]]
    check("книга в σ выбрала ДРУГИЕ имена", set(la) != set(lb),
          f"сырая {la}, в сигмах {lb}")
    check("порядок задан своей величиной: крайние противоположны",
          la[0] == "S5USDT" and lb[0] == "S0USDT", f"{la[0]} / {lb[0]}")
    # Ожидание — сырое у обеих: `fwd` у S0 равен 10 в любой книге.
    z0 = next(q for q in b["long"] if q["sym"] == "S0USDT")
    check("ожидание в записи осталось сырым", z0["fwd"] == 10.0,
          str(z0["fwd"]))


def test_retry_when_not_trained():
    """Цикл ежечасный ВСЕГДА — удался он или нет.

    Два дефекта одного места. Сначала пауза была общей — час накопления
    48-го сечения стоил суток ожидания. Потом суточной осталась пауза
    ПОСЛЕ успеха — и боевой контур, обучившись, засыпал на сутки: сделки
    висели «ждёт разбора» до случайного деплоя, а часовая книга ждала бы
    разбора двадцать три лишних часа. Темп задают книги, а не период
    переобучения.
    """
    import train as T
    slept, calls = [], []

    def fake_cycle(sum_dir, log_, **kw):
        calls.append(1)
        if len(calls) >= 3:
            raise SystemExit               # выход из вечного цикла
        return len(calls) == 2             # первый — нет, второй — да

    def fake_sleep(s):
        slept.append(s)

    orig_c, orig_s, orig_argv = T.cycle, T.time.sleep, sys.argv
    T.cycle, T.time.sleep, sys.argv = fake_cycle, fake_sleep, ["t"]
    try:
        try:
            T.main()
        except SystemExit:
            pass
    finally:
        T.cycle, T.time.sleep, sys.argv = orig_c, orig_s, orig_argv
    # Обе паузы садятся на ГРАНИЦУ часа (см. отдельный тест), а не
    # равны ровно часу: иначе смещение, заданное моментом запуска,
    # жило бы вечно и определяло запаздывание входа.
    check("и после «рано», и после обучения ждём до границы часа",
          len(slept) == 2
          and all(0 < s <= T.RETRY_SEC + T.MARGIN_SEC for s in slept),
          str(slept))


def test_readiness_is_written_before_training():
    """Готовность обязана быть файлом ДО того, как модель появится.

    Три раза подряд «модели нет» означало и «копим запись», и «копим
    вхолостую, ни один час не годен», и различить их можно было только
    зайдя на сервер. Файл пишется на КАЖДОМ цикле, включая тот, где
    обучения не было, — иначе он показывал бы только успех.
    """
    import json as _json
    import tempfile
    import train as T

    root = tempfile.mkdtemp()
    orig = T.MODEL_DIR
    T.MODEL_DIR = os.path.join(root, "model")
    try:
        grid = [f"2026-08-0{d}-{h:02d}" for d in (1, 2) for h in range(4)]
        per = np.array([40, 40, 12, 0, 40, 40, 40, 31])
        T.write_readiness(["A", "B"], grid, per, 6, 17, 8.0,
                          lambda m: None)
        with open(os.path.join(T.MODEL_DIR, "readiness.json"),
                  encoding="utf-8") as f:
            r = _json.load(f)
    finally:
        T.MODEL_DIR = orig
        shutil.rmtree(root, ignore_errors=True)

    check("сечения и порог названы числом",
          r["sections"] == 6 and r["need"] == T.MIN_TRAIN_SECTIONS,
          f"{r['sections']}/{r['need']}")
    check("разложение по часам есть", len(r["by_hour"]) == len(grid),
          str(len(r["by_hour"])))
    # Ноль сечений при живой записи и ноль при мёртвой выглядят
    # одинаково в итоге и по-разному в разложении.
    thin = [h for h in r["by_hour"] if h["n"] < r["min_section"]]
    check("тонкие часы видны поимённо", len(thin) == 2,
          str([h["h"] for h in thin]))
    check("порог сечения записан", r["min_section"] == FB.MIN_SECTION)
    # Второй счётчик ожидания: бете нужны часы истории на монету,
    # и без него «обучение началось, а выборов нет» выглядит
    # поломкой, а не нехваткой данных.
    check("часы на бету названы рядом с сечениями",
          r["beta_min_hours"] == FB.BETA_MIN
          and r["hours_per_symbol"] == 8,
          f"{r.get('hours_per_symbol')} из {r.get('beta_min_hours')}")


def test_canary_not_computed_is_not_a_pass():
    """Непосчитанная проверка на течь не является пройденной.

    Найдено пробным прогоном на восьми сечениях: канарейка считается по
    `fwd_4h`, а это остаток к волне — ему нужна бета, бете нужно
    BETA_MIN часов истории на монету. Пока их нет, цель пуста, канарейка
    возвращает NaN, и прежнее условие `isfinite(med) and |med| > порог`
    читало NaN как «крика не было» — веса писались, а потом повели бы
    бумажные счета БЕЗ проверки на течь.

    Существенно не для пробы, а для боевого прогона: 48 сечений меньше,
    чем BETA_MIN = 96 часов, то есть первое настоящее обучение
    случилось бы ровно в этом состоянии.
    """
    import train as T
    check("бете нужно больше часов, чем сечений ждёт обучение",
          FB.BETA_MIN > T.MIN_TRAIN_SECTIONS,
          f"{FB.BETA_MIN} против {T.MIN_TRAIN_SECTIONS}")

    check("NaN — отдельное состояние, а не «прошла»",
          T.canary_verdict(float("nan")) == "не считалась")
    check("тихая канарейка молчит",
          T.canary_verdict(0.0) == "молчит"
          and T.canary_verdict(T.CANARY_STOP) == "молчит")
    check("громкая кричит в обе стороны",
          T.canary_verdict(T.CANARY_STOP * 1.01) == "кричит"
          and T.canary_verdict(-T.CANARY_STOP * 1.01) == "кричит")
    # Прежнее слитное условие давало NaN тот же исход, что и тишине.
    src = open(os.path.join(HERE, "train.py"), encoding="utf-8").read()
    check("прежнее слитное условие не воспроизводится",
          "np.isfinite(med) and abs(med) > CANARY_STOP" not in src)

    # Порог и полный список целей обязаны ехать в артефакте, иначе
    # отчёт снова прочитает их из своих констант и разойдётся.
    check("порог канарейки пишется в манифест", '"canary_stop"' in src)
    check("полный список целей пишется в манифест",
          '"targets_all"' in src)


def test_report_flags_manifest_from_a_previous_run():
    """Манифест прошлого прогона не смеет выдавать себя за нынешний.

    Готовность пишется в НАЧАЛЕ цикла, манифест — в конце. Значит
    прогон, остановленный канарейкой, оставляет манифест прошлого
    нетронутым, и отчёт по нему рассказал бы об обучении, которого
    сейчас не было. Ровно этот класс дефекта проект ловит чаще всех
    прочих.
    """
    import probe_report as PR

    root = tempfile.mkdtemp()
    md = os.path.join(root, "model_probe")
    os.makedirs(md)
    try:
        json.dump({"probe": True, "canary_ic": None, "canary_stop": 0.05,
                   "trained_at": "2026-08-03T17:20:00+00:00",
                   "targets_all": ["fwd_4h"], "importance": {}},
                  open(os.path.join(md, "manifest.json"), "w"))
        json.dump({"at": "2026-08-03T17:44:00+00:00", "sections": 8,
                   "need": 48, "symbols": 543, "hours": 97,
                   "features": 50, "min_section": 30,
                   "beta_min_hours": 96, "hours_per_symbol": 8,
                   "by_hour": []},
                  open(os.path.join(md, "readiness.json"), "w"))
        _, lines = PR.write(md, os.path.join(root, "r.md"))
        txt = "\n".join(lines)
        check("устаревший манифест назван прямо",
              "Манифест старше этого прогона" in txt)
        # Без файла исхода судить о канарейке НЕ ПО ЧЕМУ: `canary_ic` в
        # манифесте описывает тот прогон, который манифест положил.
        # Молчание тут честнее, чем «прошла».
        check("без исхода канарейка не объявляется пройденной",
              "| канарейка" in txt
              and "| канарейка (обучение на перемешанных целях) | прошёл"
              not in txt, txt[txt.find("| канарейка"):][:120])

        # Тот же манифест, но свежее готовности — предупреждения быть
        # не должно, иначе оно перестанет читаться.
        json.dump({"probe": True, "canary_ic": 0.001, "canary_stop": 0.05,
                   "trained_at": "2026-08-03T17:45:00+00:00",
                   "targets_all": ["fwd_4h"], "importance": {}},
                  open(os.path.join(md, "manifest.json"), "w"))
        _, lines = PR.write(md, os.path.join(root, "r.md"))
        check("на свежем манифесте предупреждения нет",
              "Манифест старше" not in "\n".join(lines))

        # Исход прогона важнее предупреждения: по манифесту нельзя
        # судить о шагах, если положил его другой запуск. Веса на диске
        # есть, но записать их себе в заслугу нынешний прогон не вправе.
        json.dump({"probe": True, "canary_ic": None, "canary_stop": 0.05,
                   "trained_at": "2026-08-03T17:30:00+00:00",
                   "targets_all": ["mae_4h"], "importance": {}},
                  open(os.path.join(md, "manifest.json"), "w"))
        json.dump({"at": "2026-08-03T18:03:00+00:00", "probe": True,
                   "reason": "канарейка не считалась", "sections": 9},
                  open(os.path.join(md, "last_run.json"), "w"))
        for arm in ("gbm", "nn"):
            open(os.path.join(md, f"weights_{arm}_mae_4h.pkl"),
                 "wb").write(b"x")
        _, lines = PR.write(md, os.path.join(root, "r.md"))
        txt = "\n".join(lines)
        check("исход прогона назван первой строкой",
              "Чем кончился этот прогон: канарейка не считалась" in txt)
        check("чужое обучение не записано себе в заслугу",
              "| обучение: деревья (ML) | прошёл" not in txt
              and "до обучения не дошёл" in txt)
    finally:
        shutil.rmtree(root, ignore_errors=True)

    # Отчёт зовут из цикла обучения: он не вправе уронить прогон.
    try:
        PR.write(os.path.join(root, "нет-такого"), "/tmp/x.md")
        ok = False
    except FileNotFoundError:
        ok = True
    except SystemExit:
        ok = False
    check("нет каталога — обычная ошибка, а не SystemExit", ok)


def test_capital_returns_before_it_is_redeployed():
    """В один момент закрытие идёт раньше открытия.

    Найдено на живых данных сразу после заливки: у всей свежей руки
    стоял `size = 0`. При горизонте в четыре часа выход часа `H`
    совпадает по времени со входом часа `H+4`, и открытие пыталось
    занять деньги, которые ещё не вернулись в кассу. Отказ тихий —
    счёт не падал, он просто переставал торговать.
    """
    import trades as TR

    tr = []
    for h in range(10):
        for i in range(6):
            st = "закрыта" if h < 6 else "открыта"
            t = {"arm": "gbm", "hour": f"H{h:02d}", "sym": f"S{i}",
                 "side": "long", "state": st,
                 "opened_at": h * 3600, "closes_at": (h + 4) * 3600}
            if st == "закрыта":
                t["net_bp"] = 20.0
            tr.append(t)
    TR.account(tr, "gbm")
    # Шесть имён повторяются каждый час — с введением потолка на имя
    # (v4) это ровно тот случай, который забор и держит: третий лот
    # имени срезается до остатка, четвёртый до нуля. Нуль законен,
    # только когда помечен потолком; немаркированный нуль — прежний
    # дефект голодания кассы, и его тут по-прежнему быть не должно.
    zero = [t for t in tr if not t.get("size")
            and not t.get("name_capped")]
    check("нулевой размер бывает только от потолка имени", not zero,
          f"{len(zero)} немаркированных нулей")
    check("размер не выше капитала на слот",
          all(t["size"] <= TR.START_BALANCE / 24 + 1.0 for t in tr),
          str(sorted({round(t.get("size") or 0, 2) for t in tr})[-4:]))

    # Метка времени, равная нулю, — это метка, а не её отсутствие.
    z = [{"arm": "gbm", "hour": "H0", "sym": "A", "side": "long",
          "state": "открыта", "opened_at": 0, "closes_at": 4 * 3600}]
    TR.account(z, "gbm")
    check("нулевая метка времени не выбрасывает сделку из счёта",
          z[0].get("size"), str(z[0].get("size")))


def test_cash_returns_when_the_review_is_written():
    """Касса узнаёт исход не раньше записи разбора.

    Ребро, названное до первой сработки и сработавшее 7 августа: разбор
    часа опоздал, Rust-тень в реальном времени отвергла вход за
    пустотой кассы, а счёт закрывал позицию задним числом по плановому
    времени и ретроактивно финансировал тот же вход. Сверка кричала
    «есть у Python, нет у бота». Знание из будущего в кассе — тот же
    класс дефекта, что отбор универсума по сегодняшнему списку.
    """
    import trades as TR

    def entry_size(review_at):
        a = {"arm": "gbm", "hour": "H00", "sym": "A", "side": "long",
             "state": "закрыта", "opened_at": 0, "closes_at": 3600,
             "net_bp": 0.0}
        if review_at is not None:
            a["review_at"] = review_at
        b = {"arm": "gbm", "hour": "H01", "sym": "B", "side": "long",
             "state": "открыта", "opened_at": 3600,
             "closes_at": 2 * 3600}
        TR.account([a, b], "gbm", name_cap=1.0, hold_h=1)
        return b["size"]

    check("своевременный разбор: вход следующего часа профинансирован",
          entry_size(None) > 0, str(entry_size(None)))
    check("опоздавший разбор держит кассу занятой — вход нулевой",
          entry_size(2 * 3600) == 0.0, str(entry_size(2 * 3600)))

    # Симметрия правила: вход занимает деньги В МОМЕНТ РЕШЕНИЯ, а не
    # на границе часа. Разбор пишется циклом раньше выбора, и вход того
    # же цикла обязан быть профинансирован. Асимметрия морила голодом
    # каждую книгу на полном обороте: владелец увидел это на часовой
    # книге как pnl 0.00 при живом нетто.
    def entry_size2(decided_at):
        a = {"arm": "gbm", "hour": "H00", "sym": "A", "side": "long",
             "state": "закрыта", "opened_at": 0, "closes_at": 3600,
             "net_bp": 0.0, "review_at": 3600 + 900}
        b = {"arm": "gbm", "hour": "H01", "sym": "B", "side": "long",
             "state": "открыта", "opened_at": 3600,
             "closes_at": 2 * 3600}
        if decided_at is not None:
            b["decided_at"] = decided_at
        TR.account([a, b], "gbm", name_cap=1.0, hold_h=1)
        return b["size"]

    check("вход момента решения профинансирован из разбора того же цикла",
          entry_size2(3600 + 960) > 0, str(entry_size2(3600 + 960)))
    check("старая запись без момента решения — по границе часа, ноль",
          entry_size2(None) == 0.0, str(entry_size2(None)))

    # Живой отказ, переживший симметрию: разбор штампуется
    # миллисекундами (`round(t, 3)`), выбор — целой секундой, и метка
    # выбора, поставленная ПОЗЖЕ, выходила численно МЕНЬШЕ. Вход
    # вставал перед выходом, деньги ещё не вернулись, и рука получала
    # ноль через час на третий (владелец видел чередование: час с
    # деньгами, час с pnl 0.00). Порядок кассы решает секунда, а не
    # то, как какой писатель округлил.
    def entry_size3(review_at, decided_at):
        a = {"arm": "gbm", "hour": "H00", "sym": "A", "side": "long",
             "state": "закрыта", "opened_at": 0, "closes_at": 3600,
             "net_bp": 0.0, "review_at": review_at}
        b = {"arm": "gbm", "hour": "H01", "sym": "B", "side": "long",
             "state": "открыта", "opened_at": 3600,
             "decided_at": decided_at, "closes_at": 2 * 3600}
        TR.account([a, b], "gbm", name_cap=1.0, hold_h=1)
        return b["size"]

    check("вход в ту же секунду, что разбор, профинансирован",
          entry_size3(4500.339, 4500) > 0, str(entry_size3(4500.339, 4500)))
    check("вход секундой РАНЬШЕ разбора денег не получает",
          entry_size3(4500.9, 4499) == 0.0,
          str(entry_size3(4500.9, 4499)))

    # Живой выход ситуационной книги: сторож записал факт секундой
    # пересечения, цикл переписал его часом позже. Деньги обязаны
    # вернуться в секунду события — иначе книга на шести слотах весь
    # вечер держит капитал в позициях, которых уже нет: на живом
    # сервере входы 18:31 и 18:46 получили нулевой размер, а тень
    # бота их профинансировала, и сверка стала красной.
    def entry_size5(exit_ts):
        a = {"arm": "gbm", "hour": "H00", "sym": "A", "side": "long",
             "state": "закрыта", "opened_at": 0, "net_bp": 0.0,
             "closes_at": exit_ts or 7200, "review_at": 7200}
        if exit_ts is not None:
            a["exit_ts"] = exit_ts
        b = {"arm": "gbm", "hour": "H01", "sym": "B", "side": "long",
             "state": "открыта", "opened_at": 3600, "closes_at": None}
        TR.account([a, b], "gbm", name_cap=1.0, hold_h=None, slots=1)
        return b["size"]

    check("живой выход вернул деньги — вход между событием и разбором сыт",
          entry_size5(1800) > 0, str(entry_size5(1800)))
    check("часовой выход держит деньги до разбора — вход пустой",
          entry_size5(None) == 0.0, str(entry_size5(None)))


def test_rr_filter_is_one_definition_and_recounts_money():
    """Фильтр по обещанному отношению: одна формула и честный счёт.

    Настройка владельца отбирает сделки по `|mfe| / |mae|` — ровно по
    той величине, которой гейт входа пускает сделку. Две формулы с
    одним именем однажды разошлись бы, и таблица отбирала бы не то,
    чем книга торгует. Сделка без обещания против не проходит НИ
    ОДИН порог: неизмеримое не есть удовлетворяющее.
    """
    import trades as TR

    mk = lambda sym, mae, mfe: {                      # noqa: E731
        "arm": "gbm", "hour": "H01", "sym": sym, "side": "long",
        "state": "закрыта", "opened_at": 3600, "closes_at": 7200,
        "net_bp": 100.0, "mae_bp": mae, "mfe_bp": mfe}
    # Исходы РАЗНЫЕ намеренно: при одинаковых счёт подмножества совпал
    # бы с полным (капитал делится между ногами часа и вкладывается
    # весь), и проверка «деньги пересчитаны» прошла бы вхолостую.
    a2 = mk("A", -20.0, 40.0)      # RR 2.0, убыточная
    a2["net_bp"] = -300.0
    a3 = mk("B", -20.0, 60.0)      # RR 3.0, прибыльная
    a0 = mk("C", 0.0, 60.0)        # обещания против нет
    check("отношение считается по обещаниям пути",
          TR.rr_of(a3) == 3.0 and TR.rr_of(a0) is None,
          f"{TR.rr_of(a3)} {TR.rr_of(a0)}")
    keep, cut, unk = TR.by_rr([a2, a3, a0], 3.0)
    check("порог 1:3 оставляет только своё",
          [t["sym"] for t in keep] == ["B"] and cut == 2 and unk == 1,
          f"{[t['sym'] for t in keep]} {cut} {unk}")
    keep, cut, unk = TR.by_rr([a2, a3, a0], 2.0)
    check("ровно на пороге сделка остаётся",
          [t["sym"] for t in keep] == ["A", "B"], str(cut))
    keep, cut, unk = TR.by_rr([a2, a3, a0], 0)
    check("без порога не выбрасывается ничего",
          len(keep) == 3 and cut == 0)
    # Деньги пересчитываются по подмножеству тем же ядром: иначе
    # таблица показывала бы отбор, а счёт — всю книгу.
    all_bal = TR.account([a2, a3, a0], "gbm", hold_h=1)[1]
    sub_bal = TR.account(TR.by_rr([a2, a3, a0], 3.0)[0], "gbm",
                         hold_h=1)[1]
    check("счёт подмножества отличается от счёта книги",
          all_bal != sub_bal, f"{all_bal} против {sub_bal}")


def test_sverka_pairs_cash_reject_with_zero_size():
    """Сверка: отказ ядра по пустой кассе — пара нулевому размеру.

    Деньги в обеих книгах — ноль, различается только запись: у бота
    отказ, у Python сделка нулевого размера. Кричать здесь о
    расхождении значило бы приучить читать красное как ложную тревогу.
    Но отказ при НЕнулевом размере Python остаётся расхождением:
    расписание кассы двух счетов разошлось.
    """
    import subprocess

    d = tempfile.mkdtemp()
    try:
        s8 = os.path.join(d, "s8")
        jd = os.path.join(d, "j")
        os.makedirs(s8)
        os.makedirs(jd)
        with open(os.path.join(s8, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps({
                "arm": "gbm", "hour": "2026-08-05-10", "at_ts": 0,
                "long": [{"sym": "AAAUSDT", "px": 50.0, "fwd": 10.0,
                          "mae": -5.0}], "short": []},
                ensure_ascii=False) + "\n")
        open(os.path.join(s8, "review.jsonl"), "w").close()
        key = "gbm:2026-08-05-10:AAAUSDT:long"
        with open(os.path.join(jd, "journal-2026-08-05.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps({
                "seq": 1, "ev": "reject", "sym": "AAAUSDT",
                "side": "long",
                "reason": "касса пуста, вход не размещён|" + key,
                "at_ms": 0}, ensure_ascii=False) + "\n")
        repo = os.path.dirname(os.path.dirname(HERE))
        cmd = [sys.executable, os.path.join(repo, "bot", "sverka.py"),
               "--s8", s8, "--journal", jd,
               "--fees", os.path.join(repo, "bot", "tests", "fixtures",
                                      "parity", "fees.json")]
        r0 = subprocess.run(cmd + ["--capital", "0"],
                            capture_output=True, text=True)
        check("касса 0: отказ спарен с нулевым размером, вердикт чист",
              r0.returncode == 0,
              (r0.stdout + r0.stderr)[-300:])
        check("пара названа в отчёте, а не проглочена",
              "Неисполнимые входы" in r0.stdout, r0.stdout[:300])
        r1 = subprocess.run(cmd + ["--capital", "1000"],
                            capture_output=True, text=True)
        check("касса была: отказ против профинансированного — красное",
              r1.returncode == 1, (r1.stdout + r1.stderr)[-300:])
        check("причина расхождения названа кассой",
              "касса разошлась" in r1.stdout, r1.stdout[:300])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_picks_never_take_non_crypto():
    """Выбор монет не берёт не-крипто — ни по списку, ни по суффиксу.

    Сеть выбирала UBER, SHOP и NET в первый же час боевой торговли:
    токенизированные акции залистились после снимка справочника
    универсума, и фильтр записи их не знал. Отсечение стоит на выборе;
    обучение не трогается — ряды уходят сами с прекращением записи.
    """
    import numpy as np
    import train as T
    from research.common import universe_filter as UF

    rows = np.array([0, 1, 2, 3])
    syms = ["BTCUSDT", "UBERUSDT", "XYZSTOCKUSDT", "ARBUSDT"]
    got = T.tradable_rows(rows, syms, ref=UF.non_crypto_set())
    check("акции отсечены из выбора, крипта осталась",
          list(got) == [0, 3], str(list(got)))
    # Негативный контроль: с пустым справочником режет только суффикс.
    got2 = T.tradable_rows(rows, syms, ref=set())
    check("контроль: без списка режет только суффикс",
          list(got2) == [0, 1, 3], str(list(got2)))


def test_flat_names_are_measured_not_listed():
    """Плоское имя мерится по записи, а не ведётся списком.

    Владелец увидел USDEUSDT на графике DCA-книги: свечи стоят на
    0.9994, суточный размах ~6 б.п. при круге издержек 11 — торговать
    нечем ни при каком сигнале. Поимённый список отставал от каждой
    волны листингов трижды, поэтому правило снимается с наших же
    почасовых сводок: имя, которое начало ходить, перестаёт быть
    плоским само.

    Три инварианта: плоское отсекается ОТ ОБЕИХ книг (со сроком и
    ситуационной — стейбл не ходит ни для кого); ходячее остаётся;
    имя с числом суток меньше `MIN_DAYS` НЕ считается плоским —
    неизмеримое не есть плоское, иначе правило запретило бы каждый
    свежий листинг на первые дни его жизни.
    """
    import json
    import shutil
    import tempfile
    import numpy as np
    import train as T
    from research.common import flat_filter as FF
    from research.common import universe_filter as UF

    d = tempfile.mkdtemp()
    try:
        def put(sym, days, hi, lo):
            os.makedirs(os.path.join(d, sym), exist_ok=True)
            for i in range(days):
                with open(os.path.join(d, sym, "2026-08-%02d.jsonl" % (i + 1)),
                          "w", encoding="utf-8") as f:
                    f.write(json.dumps({"mid_high": hi, "mid_low": lo,
                                        "mid_close": 1.0}) + "\n")
        # стейбл: размах 2 б.п. за сутки, суток хватает
        put("USDEUSDT", 10, 1.0001, 0.9999)
        # живое имя: 300 б.п.
        put("ARBUSDT", 10, 1.015, 0.985)
        # свежий листинг: размах стейбла, но суток МЕНЬШЕ порога
        put("NEWUSDT", FF.MIN_DAYS - 1, 1.0001, 0.9999)
        now = time.mktime(time.strptime("2026-08-11", "%Y-%m-%d"))
        flat = FF.flat_names(summary=d, now=now)
        check("плоским назван стейбл, и только он",
              flat == {"USDEUSDT"}, str(sorted(flat)))
        # правило доезжает до ВЫБОРА обеих книг
        syms = ["USDEUSDT", "ARBUSDT", "NEWUSDT"]
        got = T.tradable_rows(np.array([0, 1, 2]), syms,
                              ref=UF.non_crypto_set(), flat=flat)
        check("плоское имя не попадает в выбор книги со сроком",
              list(got) == [1, 2], str(list(got)))
        check("без множества правило не связывает никого",
              list(T.tradable_rows(np.array([0, 1, 2]), syms,
                                   ref=UF.non_crypto_set())) == [0, 1, 2],
              "правило сработало там, где меры не давали")
        # порог объявлен ДО замера и выведен из круга издержек
        check("порог плоского выведен из круга издержек",
              abs(FF.FLAT_MAX_BP - 50.0) < 1e-9
              and FF.FLAT_MAX_BP > 2 * 11.0, str(FF.FLAT_MAX_BP))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_horizon_books_review_with_their_own_target():
    """Книга каждого горизонта разбирается СВОЕЙ целью и в СВОЙ каталог.

    Турнир темпов: одни веса ведут книги 1/4/24 ч. Смешение целей —
    тихий отказ худшего рода: разбор часовой книги четырёхчасовой целью
    выглядел бы осмысленно и врал бы в каждом числе. Проверяется
    числами: у целей в тесте разные значения, и каждая книга обязана
    увидеть своё.
    """
    import json as _json
    import tempfile
    import shutil
    import numpy as np
    import train as T

    d = tempfile.mkdtemp()
    grid = ["2026-08-07-10", "2026-08-07-11"]
    syms = ["AAAUSDT", "BBBUSDT"]
    si = {s: i for i, s in enumerate(syms)}
    targets = {"fwd_1h": np.array([[10.0, np.nan], [20.0, np.nan]]),
               "fwd_4h": np.array([[40.0, np.nan], [80.0, np.nan]])}
    pick = {"arm": "gbm", "hour": "2026-08-07-10",
            "long": [{"sym": "AAAUSDT", "fwd": 5.0}],
            "short": [{"sym": "BBBUSDT", "fwd": -5.0}]}
    try:
        for name in ("b1", "b4"):
            os.makedirs(os.path.join(d, name))
            with open(os.path.join(d, name, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(pick) + "\n")
        T.review_arm(os.path.join(d, "b1"), "gbm", 1, targets, si,
                     grid, None, lambda m: None)
        T.review_arm(os.path.join(d, "b4"), "gbm", 4, targets, si,
                     grid, None, lambda m: None)
        got = {}
        for name in ("b1", "b4"):
            rv = T._read_jsonl(os.path.join(d, name, "review.jsonl"))
            got[name] = {r["sym"]: r["got"] for r in rv[0]["rows"]}
        check("часовая книга разобрана целью fwd_1h",
              got["b1"] == {"AAAUSDT": 10.0, "BBBUSDT": 20.0},
              str(got["b1"]))
        check("четырёхчасовая — целью fwd_4h",
              got["b4"] == {"AAAUSDT": 40.0, "BBBUSDT": 80.0},
              str(got["b4"]))
        # Повторный проход не плодит разборов: неразобранных не осталось.
        T.review_arm(os.path.join(d, "b1"), "gbm", 1, targets, si,
                     grid, None, lambda m: None)
        check("повторный разбор не дублирует",
              len(T._read_jsonl(os.path.join(d, "b1",
                                             "review.jsonl"))) == 1)
        # Дубль выбора не пишется — счётчик сделок не врёт.
        first = T.write_pick(os.path.join(d, "b1"),
                             dict(pick, hour="2026-08-07-11"))
        second = T.write_pick(os.path.join(d, "b1"),
                              dict(pick, hour="2026-08-07-11"))
        check("выбор пишется один раз на (руку, час)",
              first is True and second is False, f"{first} {second}")
        # Цели пути называют СВОЙ горизонт: стоп часовой книги от
        # mae_4h был бы уровнем с чужого расстояния.
        pf = T.path_fields("long", -30.0, 50.0, h=1)
        check("имена целей пути несут горизонт книги",
              pf["adverse_of"] == "mae_1h"
              and pf["favourable_of"] == "mfe_1h", str(pf))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_situational_book_enters_and_exits_by_situation():
    """Ситуационная книга: вход только от сканера, выход по причинам.

    Проверяется числами: сам цикл входов НЕ делает (часовой вход
    «страховкой» заполнил живую книгу сделками по таймеру и снят —
    v3), лист сечения для сканера пишется, живые входы превращаются в
    строки выбора с секундой момента, выходы по трём причинам с сырым
    ходом цены, разбор живого выхода несёт цену и час пересечения.
    """
    import json as _json
    import tempfile
    import shutil
    import numpy as np
    import train as T

    class Stub:
        def __init__(self, by_row):
            self.by_row = np.asarray(by_row, dtype=float)

        def predict(self, xs):
            # Строки различаются первым признаком — по нему и ответ.
            idx = np.asarray(xs)[:, 0].astype(int)
            return self.by_row[idx]

    syms = ["AUSDT", "BUSDT", "CUSDT", "DUSDT"]
    grid = ["2026-08-07-10", "2026-08-07-11"]
    n, feat = len(syms), 2
    x = np.zeros((n, len(grid), feat))
    for i in range(n):
        x[i, :, 0] = i
    mats = {"mid_close": np.array([[100.0, 100.0],
                                   [100.0, 100.0],
                                   [100.0, 100.0],
                                   [100.0, 100.0]])}
    rows_m = np.arange(n)
    lo, hi = np.full(feat, -1e9), np.full(feat, 1e9)
    # A: лонг, край и RR проходят. B: край мал (10 < 22). C: ШОРТ,
    # проходит (fav = mae < 0, adv = mfe > 0, RR 2.5). D: RR мал.
    models = {("gbm", "fwd_4h"): Stub([30.0, 10.0, -40.0, 25.0]),
              ("gbm", "mae_4h"): Stub([-10.0, -5.0, -50.0, -20.0]),
              ("gbm", "mfe_4h"): Stub([25.0, 30.0, 20.0, 30.0])}
    import json as _json
    d = tempfile.mkdtemp()
    try:
        sheet = T.situational_arm(d, "gbm", models, x, mats, syms,
                                  rows_m, 1, grid, lo, hi, None,
                                  lambda m: None)
        check("цикл сам входов не делает — дверь только у сканера",
              not os.path.exists(os.path.join(d, "picks.jsonl")))
        check("лист сечения для сканера построен",
              sheet and {r["sym"] for r in sheet}
              == set(syms), str(sheet)[:80])
        # Квантильных моделей у этого набора нет — лист обязан выйти
        # БЕЗ уровней стопа, а не с нулями: ноль читался бы сканером
        # как «стоп на входе», то есть закрывал бы сделку сразу.
        check("нет квантильной модели — в листе нет и уровня",
              all("mae_q" not in r for r in sheet), str(sheet)[:120])
        with_q = dict(models)
        with_q[("gbm", "maeq_4h")] = Stub([-25.0, -5.0, -60.0, -20.0])
        with_q[("gbm", "mfeq_4h")] = Stub([30.0, 30.0, 30.0, 30.0])
        sheet_q = T.situational_arm(d, "gbm", with_q, x, mats, syms,
                                    rows_m, 1, grid, lo, hi, None,
                                    lambda m: None)
        a = next(r for r in sheet_q if r["sym"] == "AUSDT")
        check("уровни стопа доехали до листа сканера",
              a.get("mae_q") == -25.0 and a.get("mfe_q") == 30.0,
              str(a))

        # Позиции для проверки выходов сеются файлом — как их писал бы
        # цикл из событий сканера. Поля path-размечены: mae — ход
        # ПРОТИВ этой позиции, mfe — в пользу.
        with open(os.path.join(d, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(_json.dumps(
                {"arm": "gbm", "hour": "2026-08-07-10",
                 "long": [{"sym": "AUSDT", "fwd": 30.0, "px": 100.0,
                           "mae": -10.0, "mfe": 25.0}],
                 "short": [{"sym": "CUSDT", "fwd": -40.0, "px": 100.0,
                            "mae": 20.0, "mfe": -50.0}]}) + "\n")

        # Выходы. Час 11: у A прогноз развернулся; у C цена прошла
        # обещанный ход против (вверх на 25 б.п. при обещании 20).
        mats2 = {"mid_close": np.array([[100.0, 100.0],
                                        [100.0, 100.0],
                                        [100.0, 100.25],
                                        [100.0, 100.0]])}
        models2 = dict(models)
        models2[("gbm", "fwd_4h")] = Stub([-5.0, 10.0, -40.0, 25.0])
        T.situational_arm(d, "gbm", models2, x, mats2, syms, rows_m, 1,
                          grid, lo, hi, None, lambda m: None)
        rv = T._read_jsonl(os.path.join(d, "review.jsonl"))
        rows = {r["sym"]: r for rec in rv for r in rec["rows"]}
        check("A закрыта разворотом прогноза",
              rows.get("AUSDT", {}).get("reason") == "прогноз развернулся",
              str(rows.get("AUSDT")))
        check("C закрыта пробоем обещанного хода против",
              rows.get("CUSDT", {}).get("reason")
              == "цена прошла обещанный ход против",
              str(rows.get("CUSDT")))
        check("исход — сырой ход цены (C: +25 б.п. против шорта)",
              rows.get("CUSDT", {}).get("got") == 25.0
              and rows["CUSDT"]["net"] == round(-25.0 - T.ROUND_COST_BP, 1),
              str(rows.get("CUSDT")))
        # Сделки собираются ядром: у закрытой срок из разбора, у
        # открытой срока нет вовсе.
        import trades as TR
        tr = TR.build(T._read_jsonl(os.path.join(d, "picks.jsonl")),
                      rv, hold_h=None)
        byst = {t["sym"]: t for t in tr}
        check("закрытая несёт час выхода и причину",
              byst["AUSDT"]["close_hour"] == "2026-08-07-11"
              and byst["AUSDT"]["exit_reason"] == "прогноз развернулся",
              str({k: byst["AUSDT"].get(k)
                   for k in ("close_hour", "exit_reason")}))

        # Возраст: позиция старше суток закрывается пределом возраста.
        d2 = tempfile.mkdtemp()
        try:
            old = {"arm": "gbm", "hour": "2026-08-05-10",
                   "long": [{"sym": "AUSDT", "fwd": 30.0, "px": 100.0,
                             "mae": -10.0, "mfe": 25.0}], "short": []}
            with open(os.path.join(d2, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(old) + "\n")
            T.situational_arm(d2, "gbm", models, x, mats, syms, rows_m,
                              1, grid, lo, hi, None, lambda m: None)
            rv2 = T._read_jsonl(os.path.join(d2, "review.jsonl"))
            got = [r for rec in rv2 for r in rec["rows"]
                   if r["sym"] == "AUSDT"]
            check("предел возраста закрывает позицию",
                  got and got[0]["reason"] == "предел возраста",
                  str(got))
        finally:
            shutil.rmtree(d2, ignore_errors=True)

        # Седьмой дефект кассы: цена суда — закрытие разбираемого
        # часа, и позиция, ОТКРЫТАЯ ПОЗЖЕ этого закрытия (вход
        # сканера в окно запаздывания цикла), судилась бы ценой из
        # прошлого — выход раньше входа (ENSUSDT: +363 б.п., которых
        # у сделки не было ни секунды). Проверка двусторонняя: вход
        # до закрытия часа судится, вход после — не судится вовсе.
        d3 = tempfile.mkdtemp()
        try:
            cut = TR.hour_end("2026-08-07-11")
            with open(os.path.join(d3, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(
                    {"arm": "gbm", "hour": "2026-08-07-10",
                     "long": [
                         {"sym": "AUSDT", "fwd": 30.0, "px": 100.0,
                          "mae": -10.0, "mfe": 25.0,
                          "at_ts": cut - 600},
                         {"sym": "CUSDT", "fwd": 40.0, "px": 100.0,
                          "mae": -10.0, "mfe": 25.0,
                          "at_ts": cut + 300}],
                     "short": []}) + "\n")
            T.situational_arm(d3, "gbm", models2, x, mats, syms,
                              rows_m, 1, grid, lo, hi, None,
                              lambda m: None)
            rv3 = T._read_jsonl(os.path.join(d3, "review.jsonl"))
            rows3 = {r["sym"]: r for rec in rv3 for r in rec["rows"]}
            check("вход до закрытия часа — цикл судит как прежде",
                  rows3.get("AUSDT", {}).get("reason")
                  == "прогноз развернулся", str(rows3.get("AUSDT")))
            check("вход после закрытия часа — цикл НЕ судит: цена "
                  "суда старше входа",
                  "CUSDT" not in rows3, str(rows3.get("CUSDT")))
        finally:
            shutil.rmtree(d3, ignore_errors=True)

        # Книга «только уровни» (решение владельца: у равного риска
        # сделка закрывается либо стопом, либо тейком). Разворот
        # прогноза и предел возраста позиций НЕ трогают, уровень —
        # трогает как прежде. Политика читается из МАНИФЕСТА книги:
        # правило, зашитое в имя каталога, уже подводило график.
        d3 = tempfile.mkdtemp()
        try:
            with open(os.path.join(d3, "manifest.json"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(
                    {"exit_policy": T.SIT_R_EXIT_POLICY}))
            old3 = {"arm": "gbm", "hour": "2026-08-05-10",
                    "long": [{"sym": "AUSDT", "fwd": 30.0,
                              "px": 100.0, "mae": -10.0,
                              "mfe": 25.0}], "short": []}
            with open(os.path.join(d3, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(old3) + "\n")
            # Обе часовые причины разом: прогноз развернулся (fresh
            # −5 у models2) И возраст за сутки. Позиция обязана жить.
            T.situational_arm(d3, "gbm", models2, x, mats, syms,
                              rows_m, 1, grid, lo, hi, None,
                              lambda m: None)
            rv3 = T._read_jsonl(os.path.join(d3, "review.jsonl"))
            check("«только уровни»: ни разворот, ни возраст не "
                  "закрывают",
                  not [r for rec in rv3 for r in rec["rows"]],
                  str(rv3))
            # А стоп закрывает: −15 б.п. при обещанных −10.
            mats3 = {"mid_close": np.array([[100.0, 99.85],
                                            [100.0, 100.0],
                                            [100.0, 100.0],
                                            [100.0, 100.0]])}
            T.situational_arm(d3, "gbm", models2, x, mats3, syms,
                              rows_m, 1, grid, lo, hi, None,
                              lambda m: None)
            rv3 = T._read_jsonl(os.path.join(d3, "review.jsonl"))
            got3 = [r for rec in rv3 for r in rec["rows"]
                    if r["sym"] == "AUSDT"]
            check("«только уровни»: стоп закрывает как прежде",
                  got3 and got3[0]["reason"]
                  == "цена прошла обещанный ход против", str(got3))
        finally:
            shutil.rmtree(d3, ignore_errors=True)

        # Книга «выход по времени» (ось `geom: timer` фабрики): ни
        # стопа, ни цели, ни разворота — закрывает ТОЛЬКО предел
        # возраста. Проверяется обеими сторонами на одной цене: тот
        # же стоп, что закрыл книгу «только уровни» выше, здесь
        # закрыть НЕ вправе, а старая позиция обязана выйти по
        # возрасту.
        d4 = tempfile.mkdtemp()
        try:
            with open(os.path.join(d4, "manifest.json"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps({"exit_policy": T.SIT_AGE_ONLY,
                                     "max_age_h": 24}))
            fresh4 = {"arm": "gbm", "hour": "2026-08-07-10",
                      "long": [{"sym": "AUSDT", "fwd": 30.0,
                                "px": 100.0, "mae": -10.0,
                                "mfe": 25.0}], "short": []}
            with open(os.path.join(d4, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(fresh4) + "\n")
            mats4 = {"mid_close": np.array([[100.0, 99.85],
                                            [100.0, 100.0],
                                            [100.0, 100.0],
                                            [100.0, 100.0]])}
            T.situational_arm(d4, "gbm", models2, x, mats4, syms,
                              rows_m, 1, grid, lo, hi, None,
                              lambda m: None)
            rv4 = T._read_jsonl(os.path.join(d4, "review.jsonl"))
            check("«выход по времени»: стоп НЕ закрывает",
                  not [r for rec in rv4 for r in rec["rows"]],
                  str(rv4))
            # Та же книга, но позиция старше суток: возраст закрывает.
            with open(os.path.join(d4, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(dict(fresh4,
                                         hour="2026-08-05-10")) + "\n")
            T.situational_arm(d4, "gbm", models2, x, mats4, syms,
                              rows_m, 1, grid, lo, hi, None,
                              lambda m: None)
            rv4 = T._read_jsonl(os.path.join(d4, "review.jsonl"))
            got4 = [r for rec in rv4 for r in rec["rows"]
                    if r["sym"] == "AUSDT"]
            check("«выход по времени»: возраст закрывает",
                  got4 and got4[0]["reason"] == "предел возраста",
                  str(got4))
        finally:
            shutil.rmtree(d4, ignore_errors=True)

        # Смена правил книги отставляет старые сделки в архив: часовую
        # логику v1 (с дефектом сторон у шортов) нельзя сводить в один
        # счёт с живым сканером. Той же версии каталог не трогается.
        d7 = tempfile.mkdtemp()
        try:
            old_dir = os.path.join(d7, "model_sit")
            os.makedirs(old_dir)
            with open(os.path.join(old_dir, "manifest.json"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps({"situational": True}))  # v1: поля нет
            with open(os.path.join(old_dir, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps({"arm": "gbm",
                                     "hour": "2026-08-07-09",
                                     "long": [], "short": []}) + "\n")
            # Живые события — файлы книги: не уехав с ней, они
            # пересоздали бы всю старую книгу первым же циклом.
            with open(os.path.join(old_dir, "entries_live.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps({"arm": "gbm", "sym": "AUSDT"})
                        + "\n")
            got7 = T.fresh_sit_on_rules_change(old_dir, lambda m: None)
            # Переезжают ФАЙЛЫ КНИГИ, а не каталог: у главной книги
            # каталог общий с моделью, и переименование уносило веса.
            # Правило одно на все книги — два способа отставить книгу
            # однажды разошлись бы, как разошлись здесь.
            check("книга прежних правил отставлена в архив",
                  got7 and os.path.isdir(got7)
                  and os.path.exists(os.path.join(got7, "picks.jsonl"))
                  and not os.path.exists(
                      os.path.join(old_dir, "picks.jsonl")),
                  str(got7))
            check("живые события уехали вместе с книгой",
                  got7 and os.path.exists(
                      os.path.join(got7, "entries_live.jsonl"))
                  and not os.path.exists(
                      os.path.join(old_dir, "entries_live.jsonl")),
                  "события остались — книга возродится")
            os.makedirs(old_dir, exist_ok=True)
            with open(os.path.join(old_dir, "manifest.json"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(
                    {"rules_version": T.SIT_RULES_VERSION}))
            check("книга тех же правил не трогается",
                  T.fresh_sit_on_rules_change(old_dir, lambda m: None)
                  is None and os.path.isdir(old_dir))
            # Правила самой книги (политика выходов, множитель
            # шума) — то же правило, что и версия: смена любого
            # отставляет книгу и при неизменной версии правил.
            got7p = T.fresh_sit_on_rules_change(
                old_dir, lambda m: None,
                rules={"exit_policy": T.SIT_R_EXIT_POLICY})
            check("смена политики выходов отставляет книгу",
                  got7p is not None and os.path.isdir(got7p),
                  str(got7p))
            os.makedirs(old_dir, exist_ok=True)
            with open(os.path.join(old_dir, "manifest.json"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(
                    {"rules_version": T.SIT_RULES_VERSION,
                     "exit_policy": T.SIT_R_EXIT_POLICY}))
            check("та же политика книгу не трогает",
                  T.fresh_sit_on_rules_change(
                      old_dir, lambda m: None,
                      rules={"exit_policy": T.SIT_R_EXIT_POLICY})
                  is None and os.path.isdir(old_dir))
            # Появление множителя шума — книга, писанная до правила,
            # не писалась по нему: манифест без поля отставляется.
            got7n = T.fresh_sit_on_rules_change(
                old_dir, lambda m: None,
                rules={"exit_policy": T.SIT_R_EXIT_POLICY,
                       "noise_mult": T.SIT_R_NOISE_MULT})
            check("появление множителя шума отставляет книгу",
                  got7n is not None and os.path.isdir(got7n),
                  str(got7n))
            os.makedirs(old_dir, exist_ok=True)
            with open(os.path.join(old_dir, "manifest.json"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(
                    {"rules_version": T.SIT_RULES_VERSION,
                     "exit_policy": T.SIT_R_EXIT_POLICY,
                     "noise_mult": T.SIT_R_NOISE_MULT}))
            check("те же правила целиком книгу не трогают",
                  T.fresh_sit_on_rules_change(
                      old_dir, lambda m: None,
                      rules={"exit_policy": T.SIT_R_EXIT_POLICY,
                             "noise_mult": T.SIT_R_NOISE_MULT})
                  is None and os.path.isdir(old_dir))
            # Порог минимального стопа — тождество забора, не число:
            # R/потолок. Разъедься константа с кассой, правило
            # перестало бы гарантировать ровно R под потолком.
            import trades as _TR
            check("порог стопа выведен из забора, а не назначен",
                  abs(T.SIT_R_MIN_STOP_BP
                      - _TR.FIXED_RISK_SHARE / _TR.NAME_CAP_SHARE
                      * 1e4) < 1e-9
                  and abs(T.SIT_R_MIN_STOP_BP - 100.0) < 1e-9,
                  str(T.SIT_R_MIN_STOP_BP))
        finally:
            shutil.rmtree(d7, ignore_errors=True)

        # Контроль двойной перестановки сторон: шорт с ходом против
        # МЕЛЬЧЕ обещания обязан остаться открытым. Дефект был найден
        # ровно здесь: правило сторон применялось к уже размеченным
        # полям повторно, у шорта adv становился ходом В ПОЛЬЗУ, и
        # любой ход закрывал позицию.
        d5 = tempfile.mkdtemp()
        try:
            pk5 = {"arm": "gbm", "hour": "2026-08-07-10", "long": [],
                   "short": [{"sym": "CUSDT", "fwd": -40.0, "px": 100.0,
                              "mae": 20.0, "mfe": -50.0}]}
            with open(os.path.join(d5, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(pk5) + "\n")
            mats5 = {"mid_close": np.array([[100.0, 100.0],
                                            [100.0, 100.0],
                                            [100.0, 100.05],
                                            [100.0, 100.0]])}
            T.situational_arm(d5, "gbm", models, x, mats5, syms, rows_m,
                              1, grid, lo, hi, None, lambda m: None)
            rv5 = T._read_jsonl(os.path.join(d5, "review.jsonl"))
            closed5 = [r for rec in rv5 for r in rec["rows"]
                       if r["sym"] == "CUSDT"]
            check("шорт с ходом мельче обещания остаётся открытым",
                  not closed5, str(closed5))
        finally:
            shutil.rmtree(d5, ignore_errors=True)

        # ЦЕЛЬ часовой страховкой. До версии 6 её не было вовсе: стоп
        # стоял, тейка не существовало, и сделка, дошедшая до
        # обещанного уровня, висела до разворота прогноза или суток
        # (владелец увидел это на XNYUSDT — цена прошла обещание почти
        # сразу, позиция осталась открытой).
        d8 = tempfile.mkdtemp()
        try:
            pk8 = {"arm": "gbm", "hour": "2026-08-07-10",
                   "long": [{"sym": "AUSDT", "fwd": 30.0, "px": 100.0,
                             "mae": -20.0, "mfe": 25.0}], "short": []}
            with open(os.path.join(d8, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(pk8) + "\n")
            # Цена конца часа выше обещания в пользу (+25 б.п.).
            # AUSDT — нулевая строка: цена конца часа выше обещания
            # в пользу (+25 б.п. от 100.0).
            mats8 = {"mid_close": np.array([[100.0, 100.30],
                                            [100.0, 100.0],
                                            [100.0, 100.0],
                                            [100.0, 100.0]])}
            T.situational_arm(d8, "gbm", models, x, mats8, syms, rows_m,
                              1, grid, lo, hi, None, lambda m: None)
            rv8 = T._read_jsonl(os.path.join(d8, "review.jsonl"))
            row8 = [r for rec in rv8 for r in rec["rows"]
                    if r["sym"] == "AUSDT"]
            check("цель достигнута — сделка закрыта своей причиной",
                  row8 and row8[0]["reason"] == "цена дошла до обещанной цели",
                  str(row8))
        finally:
            shutil.rmtree(d8, ignore_errors=True)

        # Живой вход сканера превращается в строку выбора с временем и
        # ценой МОМЕНТА, и сделка открывается этим моментом.
        d6 = tempfile.mkdtemp()
        try:
            ent_ts = 1786446000.0
            with open(os.path.join(d6, "entries_live.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(
                    {"arm": "gbm", "hour": "2026-08-07-11",
                     "sym": "AUSDT", "side": "long", "px": 99.7,
                     "at_ts": ent_ts, "fwd": 32.0, "mae": -8.0,
                     "mfe": 30.0, "rr": 3.75,
                     "reason": "вход по ситуации"}) + "\n")
            T.situational_arm(d6, "gbm", models, x, mats, syms, rows_m,
                              1, grid, lo, hi, None, lambda m: None)
            pk6 = T._read_jsonl(os.path.join(d6, "picks.jsonl"))
            row6 = [p for pk in pk6 for p in pk.get("long") or []
                    if p.get("scan")]
            check("живой вход стал строкой выбора с ценой момента",
                  row6 and row6[0]["px"] == 99.7
                  and row6[0]["at_ts"] == ent_ts, str(row6))
            import trades as TR
            tr6 = TR.build(pk6, [], hold_h=None)
            a6 = [t for t in tr6 if t["sym"] == "AUSDT"][0]
            check("сделка открыта моментом события, не часом",
                  a6["opened_at"] == ent_ts and a6["state"] == "открыта"
                  and a6["closes_at"] is None,
                  str({k: a6.get(k) for k in ("opened_at", "closes_at")}))
            # Повторный проход не плодит превращений.
            T.situational_arm(d6, "gbm", models, x, mats, syms, rows_m,
                              1, grid, lo, hi, None, lambda m: None)
            pk6b = T._read_jsonl(os.path.join(d6, "picks.jsonl"))
            n_scan = sum(1 for pk in pk6b for p in pk.get("long") or []
                         if p.get("scan"))
            check("превращение не дублируется", n_scan == 1, str(n_scan))
        finally:
            shutil.rmtree(d6, ignore_errors=True)

        # Событие живого сторожа: цена и час выхода — из МОМЕНТА
        # пересечения, а не из закрытия часа; разбор помечен live.
        d4 = tempfile.mkdtemp()
        try:
            pk4 = {"arm": "gbm", "hour": "2026-08-07-10",
                   "long": [{"sym": "AUSDT", "fwd": 30.0, "px": 100.0,
                             "mae": -10.0, "mfe": 25.0}], "short": []}
            with open(os.path.join(d4, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(pk4) + "\n")
            ev_ts = 1786445100.0            # 2026-08-07 10:45 UTC
            with open(os.path.join(d4, "exits_live.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(_json.dumps(
                    {"arm": "gbm", "hour": "2026-08-07-10",
                     "sym": "AUSDT", "side": "long", "px": 99.87,
                     "move_bp": -13.0, "at_ts": ev_ts,
                     "reason": "цена прошла обещанный ход против"})
                    + "\n")
            T.situational_arm(d4, "gbm", models, x, mats, syms, rows_m,
                              1, grid, lo, hi, None, lambda m: None)
            rv4 = T._read_jsonl(os.path.join(d4, "review.jsonl"))
            row = [r for rec in rv4 for r in rec["rows"]][0]
            check("живой выход: исход из события, а не из часа",
                  row["got"] == -13.0 and row.get("live") is True
                  and row.get("exit_px") == 99.87,
                  str(row))
            from datetime import datetime as _dt, timezone as _tz
            want_hour = _dt.fromtimestamp(ev_ts, _tz.utc).strftime(
                "%Y-%m-%d-%H")
            check("живой выход: час выхода — час пересечения",
                  row["exit_hour"] == want_hour,
                  f"{row['exit_hour']} vs {want_hour}")
            # Сборка обязана закрыть сделку СЕКУНДОЙ пересечения, а не
            # концом часа: до конца часа позиции уже нет, и её деньги
            # не вправе стоять в кассе.
            tr4 = TR.build(T._read_jsonl(os.path.join(d4,
                                                      "picks.jsonl")),
                           rv4, now=ev_ts + 7200, hold_h=None)
            check("живой выход: сделка закрыта секундой пересечения",
                  tr4[0]["closes_at"] == ev_ts
                  and tr4[0]["exit_ts"] == ev_ts,
                  str(tr4[0].get("closes_at")))
        finally:
            shutil.rmtree(d4, ignore_errors=True)

    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_pretest_comes_after_the_summary_is_written():
    """Предпросмотр приходит ПОСЛЕ боевого цикла, а не вместе с ним.

    Сводку часов пишет боевой цикл, предпросмотр её только читает.
    Придя раньше, он видит сетку без только что закрывшегося часа и
    отстаёт ровно на час — а вместе с ним на час зависают все сделки,
    которым срок вышел.

    Замер на сервере, по которому это и нашлось: предпросмотр отработал
    в 23:00:01, сведение часа 22 закончилось в 23:03, и сделки со
    сроком 23:00 провисели «ждёт разбора» до следующего часа.
    """
    import tempfile
    import train as T

    check("запас предпросмотра больше боевого",
          T.PRETEST_MARGIN_SEC > T.MARGIN_SEC,
          f"{T.PRETEST_MARGIN_SEC} против {T.MARGIN_SEC}")
    # Запас не должен съедать час: иначе разбор уедет к следующему.
    check("но не настолько, чтобы съесть час",
          T.PRETEST_MARGIN_SEC < 1800, str(T.PRETEST_MARGIN_SEC))

    d = tempfile.mkdtemp()
    keep = T.MODEL_DIR
    T.MODEL_DIR = os.path.join(d, "m")
    os.makedirs(T.MODEL_DIR)
    try:
        now = time.time()
        closed = datetime.fromtimestamp(now - 3600, timezone.utc)\
            .strftime("%Y-%m-%d-%H")
        earlier = datetime.fromtimestamp(now - 7200, timezone.utc)\
            .strftime("%Y-%m-%d-%H")
        path = os.path.join(T.MODEL_DIR, "last_run.json")

        with open(path, "w", encoding="utf-8") as f:
            json.dump({"last_hour": closed}, f)
        check("видел последний закрывшийся час — не отстал",
              not T.stale_summary())

        with open(path, "w", encoding="utf-8") as f:
            json.dump({"last_hour": earlier}, f)
        check("видел час постарше — отстал, повторять скоро",
              T.stale_summary())
        check("повтор скорый, а не через час",
              0 < T.STALE_RETRY_SEC < T.RETRY_SEC, str(T.STALE_RETRY_SEC))

        # Нет исхода — не повод объявлять отставание: на первом же
        # проходе цикла файла ещё нет.
        os.remove(path)
        check("без исхода отставание не выдумывается",
              not T.stale_summary())
    finally:
        T.MODEL_DIR = keep
        shutil.rmtree(d, ignore_errors=True)


def test_hourly_cycle_wakes_on_the_hour():
    """Часовой цикл ждёт до ГРАНИЦЫ часа, а не час от прошлого раза.

    Запаздывание входа (`lag`) равно тому, насколько поздно цикл
    проснулся после закрытия часа. При отсчёте «час от прошлого раза»
    смещение задаётся моментом запуска и живёт вечно: на сервере оно
    закрепилось на пятнадцати минутах просто потому, что в 15 минут был
    перезапуск.
    """
    import train as T

    for mm in (0, 5, 15, 30, 58, 59.9):
        now = 1_000_000 - (1_000_000 % 3600) + mm * 60
        wait = max(T.MARGIN_SEC, 3600 - (now % 3600) + T.MARGIN_SEC)
        nxt = (now + wait) % 3600 / 60
        check(f"проснувшись на {mm} мин, следующий заход на границе",
              abs(nxt - T.MARGIN_SEC / 60) < 1e-6, f"{nxt:.2f} мин")
    check("запас после закрытия часа положителен и невелик",
          0 < T.MARGIN_SEC <= 600, str(T.MARGIN_SEC))


def test_account_is_one_capital_at_leverage_one():
    """Счёт ведётся на ОДИН капитал, экспозиция его не превышает.

    Прежняя модель считала каждый час независимо: весь баланс делился
    на шесть позиций часа. При горизонте в четыре часа таких наборов
    одновременно открыто четыре, то есть реальная экспозиция была
    ЧЕТЫРЁХКРАТНОЙ, а счёт показывал её как торговлю на тысячу. Плечо
    брать можно, но не молча и не задним числом.

    Просьба владельца — «сделать так, чтобы было при реальном счёте в
    1000 $».
    """
    import trades as TR

    # Шесть имён в час, горизонт четыре часа — двадцать четыре слота.
    tr = []
    for h in range(4):
        for i in range(6):
            # Имена РАЗНЫЕ в каждом часе: полный гросс достижим только
            # так — повторение имён с v4 держится потолком на имя.
            tr.append({"arm": "gbm", "hour": f"H{h}", "sym": f"S{h}{i}",
                       "side": "long", "state": "открыта",
                       "opened_at": 1000 + h * 3600,
                       "closes_at": 1000 + (h + 4) * 3600})
    TR.account(tr, "gbm")
    gross = sum(t["size"] for t in tr)
    check("гросс равен капиталу — плечо ровно единица",
          abs(gross - TR.START_BALANCE) < 1e-6, f"{gross:.6f}")
    # А те же шесть имён каждый час — 60 % гросса: по 10 % на имя.
    tr_rep = []
    for h in range(4):
        for i in range(6):
            tr_rep.append({"arm": "gbm", "hour": f"H{h}", "sym": f"S{i}",
                           "side": "long", "state": "открыта",
                           "opened_at": 1000 + h * 3600,
                           "closes_at": 1000 + (h + 4) * 3600})
    TR.account(tr_rep, "gbm")
    g2 = sum(t["size"] for t in tr_rep)
    check("повторение имён держится потолком: гросс 60 %",
          abs(g2 - 0.6 * TR.START_BALANCE) < 1.0, f"{g2:.2f}")
    check("двадцать четыре слота, а не шесть",
          abs(tr[0]["size"] - TR.START_BALANCE / 24) < 1e-6,
          str(tr[0]["size"]))

    # Капитал возвращается при закрытии и работает снова.
    tr2 = []
    for h in range(6):
        for i in range(6):
            tr2.append({"arm": "gbm", "hour": f"H{h:02d}", "sym": f"S{i}",
                        "side": "long", "state": "закрыта",
                        "opened_at": 1000 + h * 3600,
                        "closes_at": 1000 + (h + 4) * 3600,
                        "net_bp": 50.0 if i % 2 else -30.0})
    hist, bal = TR.account(tr2, "gbm")
    check("история ведётся по сделкам, а не по часам",
          len(hist) == len(tr2), f"{len(hist)} против {len(tr2)}")
    check("баланс есть старт плюс сумма результатов",
          abs(bal - TR.START_BALANCE
              - sum(h["pnl"] for h in hist)) < 0.5, str(bal))

    # Функция ЧИСТАЯ: второй вызов на том же списке даёт то же самое,
    # то есть повторный проход цикла не проведёт сделки дважды.
    hist2, bal2 = TR.account(tr2, "gbm")
    check("пересчёт идемпотентен", bal2 == bal and len(hist2) == len(hist),
          f"{bal} -> {bal2}")

    # Денег больше, чем есть, в позицию не кладём.
    tr3 = [{"arm": "gbm", "hour": "H0", "sym": f"S{i}", "side": "long",
            "state": "открыта", "opened_at": 1000,
            "closes_at": 1000 + 4 * 3600} for i in range(200)]
    TR.account(tr3, "gbm")
    check("экспозиция не превышает капитал и на широкой книге",
          sum(t["size"] for t in tr3) <= TR.START_BALANCE + 1e-6,
          str(sum(t["size"] for t in tr3)))


def test_unrealised_never_mixes_with_realised():
    """Нереализованное считается отдельно и тем же размером позиции.

    Закрытая сделка — результат, открытая — текущая отметка, которая до
    срока может стать любой. Сложить их в одну цифру значило бы выдать
    незавершённое за результат, поэтому поля разные и на странице они
    разными рядами.

    Размер позиции берётся так же, как его берёт разбор: баланс на
    число позиций ТОГО ЖЕ часа. Иначе завелось бы второе определение
    размера, и деньги на странице разошлись бы с деньгами в счёте.
    """
    import trades as TR

    rows = [
        {"state": "открыта", "arm": "gbm", "hour": "H1", "side": "long",
         "sym": "A", "unreal_net_bp": 89.0},
        {"state": "открыта", "arm": "gbm", "hour": "H1", "side": "short",
         "sym": "B", "unreal_net_bp": -31.0},
        {"state": "открыта", "arm": "gbm", "hour": "H2", "side": "long",
         "sym": "C", "unreal_net_bp": 11.0},
        {"state": "открыта", "arm": "gbm", "hour": "H2", "side": "long",
         "sym": "D"},                       # без отметки — не считается
        {"state": "закрыта", "arm": "gbm", "hour": "H0", "side": "long",
         "sym": "A", "got_bp": 40.0, "net_bp": 29.0, "pnl": 0.5,
         "expected_bp": 100.0, "hit": True},
    ]
    # Размеры проставляет счёт — он и есть единственный источник
    # размера позиции. Своей арифметики у сводки нет.
    s0 = TR.summary(rows, "gbm")
    check("без счёта деньги не выдумываются",
          "unreal_pnl" not in s0 and s0["unreal_net_avg_bp"] == 23.0,
          str(s0))

    for i, t in enumerate(rows):
        t.setdefault("opened_at", 1000 + i)
        t.setdefault("closes_at", 1000 + i + 4 * 3600)
    TR.account(rows, "gbm")
    s = TR.summary(rows, "gbm")
    check("переоценённых столько, сколько с отметкой", s["marked"] == 3,
          str(s.get("marked")))
    check("реализованное и нереализованное — разные поля",
          "pnl" in s and "unreal_pnl" in s and s["unreal_pnl"] != s["pnl"],
          f"{s.get('pnl')} / {s.get('unreal_pnl')}")
    check("средняя отметка и доля в плюсе названы",
          s["unreal_net_avg_bp"] == 23.0 and s["unreal_win"] == 0.667,
          f"{s.get('unreal_net_avg_bp')} / {s.get('unreal_win')}")
    # Экспозиция открытых не превышает капитала — это и есть плечо 1×.
    check("экспозиция не больше капитала",
          s["exposure"] <= TR.START_BALANCE + 1e-6,
          f"{s.get('exposure')} при капитале {TR.START_BALANCE}")


def test_both_ends_of_the_path_are_recorded_and_mirrored():
    """Ход против и ход в пользу — зеркальны по стороне и оба в записи.

    `mae_4h` есть минимум цены за горизонт, `mfe_4h` — максимум; обе
    считаются по ЦЕНЕ, а не по позиции. Значит лонгу против идёт mae, в
    пользу mfe, шорту наоборот. Перепутать их — ошибка, уже случавшаяся
    в проекте, и она не выдаёт себя ничем: колонка заполнена, число
    правдоподобно, знак осмысленный.

    Второй конец нужен не для полноты: уровень тейка иначе приходится
    брать из `fwd`, а тот захеджирован волной — величина в другой
    единице, чем цена, по которой стоит заявка.
    """
    import train as T
    import trades as TR

    adv, fav, a_of, f_of = T.position_path("long", -419.0, 273.0)
    check("у лонга против идёт минимум цены, в пользу максимум",
          (adv, fav, a_of, f_of) == (-419.0, 273.0, "mae_4h", "mfe_4h"),
          str((adv, fav, a_of, f_of)))
    adv, fav, a_of, f_of = T.position_path("short", -419.0, 273.0)
    check("у шорта ровно наоборот",
          (adv, fav, a_of, f_of) == (273.0, -419.0, "mfe_4h", "mae_4h"),
          str((adv, fav, a_of, f_of)))
    check("две стороны никогда не берутся из одной цели",
          all(T.position_path(s, 1.0, 2.0)[2]
              != T.position_path(s, 1.0, 2.0)[3]
              for s in ("long", "short")))
    # Модели хода в пользу может не быть вовсе (у ранних прогонов её и
    # не было). Тогда сторона пустая, а не нулевая: ноль читался бы как
    # «модель не ждёт движения».
    check("неоценённая сторона остаётся пустой, а не нулём",
          T.position_path("long", -419.0, None)[1] is None
          and T.position_path("short", -419.0, None)[0] is None)
    # Поля записи собирает та же функция — у вызывающего не остаётся
    # возможности переставить их местами при раскладке.
    check("поля записи собраны по сторонам верно",
          T.path_fields("long", -419.0, 273.0)
          == {"mae": -419.0, "adverse_of": "mae_4h",
              "mfe": 273.0, "favourable_of": "mfe_4h"}
          and T.path_fields("short", -419.0, 273.0)
          == {"mae": 273.0, "adverse_of": "mfe_4h",
              "mfe": -419.0, "favourable_of": "mae_4h"},
          str(T.path_fields("short", -419.0, 273.0)))

    # Стоп из квантильных концов: он обязан быть ДАЛЬШЕ средней линии,
    # а сама средняя — остаться в записи, иначе величину сдвига потом
    # нечем измерить.
    pf = T.path_fields("long", -400.0, 300.0, mae_q=-600.0, mfe_q=350.0)
    check("стоп лонга — нижний квантиль минимума цены",
          pf == {"mae": -600.0, "mae_m": -400.0,
                 "adverse_of": "maeq_4h",
                 "mfe": 300.0, "favourable_of": "mfe_4h"}, str(pf))
    pf = T.path_fields("short", -400.0, 300.0, mae_q=-600.0, mfe_q=350.0)
    check("стоп шорта — верхний квантиль максимума цены",
          pf == {"mae": 350.0, "mae_m": 300.0,
                 "adverse_of": "mfeq_4h",
                 "mfe": -400.0, "favourable_of": "mae_4h"}, str(pf))
    check("цель остаётся средней: её ждут, а не заходят за неё редко",
          pf["mfe"] == -400.0)
    # Инвариант правки: новый стоп НЕ бывает теснее прежнего. Ни
    # пересечение квантилей, ни перевёрнутый знак не вправе придвинуть
    # заявку — это артефакты подгонки, а не сведения о рынке.
    check("квантиль ближе среднего — остаётся прежний стоп",
          T.path_fields("long", -400.0, 300.0, mae_q=-100.0,
                        mfe_q=350.0)["mae"] == -400.0)
    check("перевёрнутый знак квантиля — остаётся прежний стоп",
          T.path_fields("long", -400.0, 300.0, mae_q=+50.0,
                        mfe_q=350.0)["mae"] == -400.0)
    check("никакой набор квантилей не придвигает стоп",
          all(abs(T.path_fields(s, -400.0, 300.0, mae_q=a,
                                mfe_q=b)["mae"])
              >= abs(T.path_fields(s, -400.0, 300.0)["mae"]) - 1e-9
              for s in ("long", "short")
              for a in (-900.0, -400.0, -100.0, 0.0, 120.0)
              for b in (900.0, 300.0, 90.0, 0.0, -120.0)))
    check("квантилей нет — прежние поля бит в бит",
          T.path_fields("long", -419.0, 273.0, mae_q=None, mfe_q=None)
          == T.path_fields("long", -419.0, 273.0))

    # И величина обязана дойти до самой сделки: записанное, но не
    # доехавшее до показа поле неотличимо от незаписанного.
    h = "2026-08-03-10"
    picks = [{"arm": "gbm", "hour": h, "at_ts": TR._ts(h) + 3900,
              "long": [{"sym": "AUSDT", "fwd": 273.0, "px": 100.0,
                        "mae": -419.0, "adverse_of": "mae_4h",
                        "mfe": 651.0, "favourable_of": "mfe_4h"}],
              "short": []}]
    tr = TR.build(picks, [], now=TR._ts(h) + 100 * 3600)
    check(f"ход в пользу доехал до сделки: {tr[0].get('mfe_bp')}",
          tr[0]["mfe_bp"] == 651.0 and tr[0]["mae_bp"] == -419.0,
          f"{tr[0].get('mfe_bp')} / {tr[0].get('mae_bp')}")
    # Старые записи поля не несут — и тогда оно пустое, а не нулевое.
    old = [{"arm": "gbm", "hour": h,
            "long": [{"sym": "AUSDT", "fwd": 273.0, "px": 100.0,
                      "mae": -419.0}], "short": []}]
    check("у старой записи ход в пользу пуст, а не ноль",
          TR.build(old, [], now=TR._ts(h) + 100 * 3600)[0]["mfe_bp"] is None)


def test_drawdown_is_measured_not_inferred_from_the_outcome():
    """Просадка сделки — ход ПРОТИВ по дороге, а не её итог.

    Сделка, закрывшаяся в плюс, могла по пути стоить сорока процентов, и
    по колонке `net` этого не видно вовсе. Стороны считаются раздельно:
    у лонга просадка — минимум часа, у шорта максимум. Перепутать их
    значило бы записать шорту благоприятный ход как убыток — эта ошибка
    в проекте уже случалась с колонкой `mae`.
    """
    import trades as TR

    h = "2026-08-03-10"
    # Цена: вход 100, провал до 80 во втором часу, выход в плюс.
    rows = {}
    for i, (lo, hi, c) in enumerate(
            [(99.0, 101.0, 100.0), (80.0, 101.0, 90.0),
             (89.0, 130.0, 120.0), (110.0, 125.0, 115.0)], start=1):
        key = TR._hour_of(TR._ts(h) + i * 3600)
        rows[("AUSDT", key)] = {"c": c, "hi": hi, "lo": lo}
    base = {"arm": "gbm", "hour": h, "sym": "AUSDT", "entry_px": 100.0,
            "state": "закрыта", "opened_at": TR._ts(h) + 3600,
            "closes_at": TR._ts(h) + 5 * 3600, "net_bp": 1400.0}
    lo = dict(base, side="long")
    sh = dict(base, side="short")
    # `now` далеко в будущем — все четыре часа удержания закрыты.
    later = TR._ts(h) + 100 * 3600
    TR.excursion([lo, sh], rows, now=later)
    check("у лонга просадка считается по минимуму часа",
          lo["dd_bp"] == -2000.0 and lo["dd_hours"] == 4,
          f"{lo.get('dd_bp')} за {lo.get('dd_hours')} ч")
    check("у шорта просадка считается по максимуму, а не по минимуму",
          sh["dd_bp"] == -3000.0, str(sh.get("dd_bp")))
    check("итог сделки просадку не описывает",
          lo["net_bp"] > 0 and lo["dd_bp"] < 0,
          f"net {lo['net_bp']}, dd {lo['dd_bp']}")

    # Час без сводки НЕ считается нулевой просадкой: он просто не входит
    # в замер, и это видно числом покрытых часов.
    part = dict(base, side="long")
    few = {k: v for k, v in rows.items() if not k[1].endswith("-12")}
    TR.excursion([part], few, now=later)
    check("час без сводки не считается наблюдением",
          part["dd_hours"] == 3 and part["dd_bp"] == -1100.0,
          f"{part.get('dd_bp')} за {part.get('dd_hours')} ч")

    # Позиция, ни разу не уходившая в минус, имеет просадку ноль, а не
    # положительную величину: «просадка» есть ход против позиции.
    up = dict(base, side="long")
    TR.excursion([up], {k: {"c": 120.0, "hi": 130.0, "lo": 105.0}
                        for k in rows}, now=later)
    check("вверх просадки не бывает", up["dd_bp"] == 0.0,
          str(up.get("dd_bp")))

    # У открытой сделки берутся только ЗАКРЫВШИЕСЯ часы: текущий час
    # ещё пишется, и его крайние значения через минуту будут другими.
    op = dict(base, side="long", state="открыта")
    TR.excursion([op], rows, now=TR._ts(h) + 2 * 3600 + 600)
    check("у открытой сделки текущий час в замер не входит",
          op["dd_hours"] == 1, str(op.get("dd_hours")))


def test_drawdown_is_reported_against_the_deposit():
    """Просадка сделки считается от ДЕПОЗИТА, а не от позиции.

    Решение владельца, и повод настоящий: шорт HFT показал −47.67 %, что
    читается как «потеряли половину», тогда как позиция — 1/24 счёта, и
    в деньгах это −19.90 $, то есть 2 % депозита.

    Отдельно проверяется, что худшая по цене и худшая по деньгам — РАЗНЫЕ
    сделки, когда размеры позиций различаются. Пересортировка в долях
    депозита нужна именно поэтому; взять ту же сделку, что и по цене,
    значило бы назвать худшей не ту.
    """
    import trades as TR

    # У первой ход вдвое хуже, у второй позиция вчетверо крупнее.
    rows = [
        {"state": "закрыта", "arm": "gbm", "hour": "H1", "side": "long",
         "sym": "A", "dd_bp": -4000.0, "size": 25.0},
        {"state": "открыта", "arm": "gbm", "hour": "H2", "side": "short",
         "sym": "B", "dd_bp": -2000.0, "size": 100.0},
        {"state": "закрыта", "arm": "gbm", "hour": "H3", "side": "long",
         "sym": "C", "dd_bp": -500.0},          # без размера — не в деньгах
    ]
    n = TR.dd_money(rows, deposit=1000.0)
    check("денежная просадка считается только там, где есть размер",
          n == 2 and "dd_usd" not in rows[2], f"{n}, {rows[2]}")
    check("деньги = размер × ход",
          rows[0]["dd_usd"] == -10.0 and rows[1]["dd_usd"] == -20.0,
          f"{rows[0].get('dd_usd')} / {rows[1].get('dd_usd')}")
    check("доля депозита = деньги / депозит",
          rows[0]["dd_cap_bp"] == -100.0 and rows[1]["dd_cap_bp"] == -200.0,
          f"{rows[0].get('dd_cap_bp')} / {rows[1].get('dd_cap_bp')}")

    s = TR.summary(rows, "gbm")
    check("худшая по цене — первая сделка",
          s["dd_worst_bp"] == -4000.0, str(s.get("dd_worst_bp")))
    check("худшая по деньгам — ДРУГАЯ сделка, вторая",
          s["dd_worst_cap_bp"] == -200.0 and s["dd_worst_usd"] == -20.0,
          f"{s.get('dd_worst_cap_bp')} / {s.get('dd_worst_usd')}")
    check("сделка без размера в денежную статистику не входит",
          s["dd_sized"] == 2 and s["dd_measured"] == 3,
          f"{s.get('dd_sized')} из {s.get('dd_measured')}")
    check("открытые отдельно и тоже в долях депозита",
          s["dd_open_worst_cap_bp"] == -200.0,
          str(s.get("dd_open_worst_cap_bp")))

    # Депозит — величина СТАРТОВАЯ: выросший счёт не вправе задним
    # числом уменьшать просадку прошлой сделки. Тот же депозит, что у
    # исходного расчёта, — фикстура считана на 1000 явно.
    same = [dict(rows[0])]
    TR.dd_money(same, deposit=1000.0)
    check("знаменатель — стартовый депозит, а не текущий баланс",
          same[0]["dd_cap_bp"] == rows[0]["dd_cap_bp"],
          f"{same[0]['dd_cap_bp']} против {rows[0]['dd_cap_bp']}")


def test_pretest_hedges_with_beta_one_and_keeps_books_apart():
    """Предпросмотр хеджит бетой = 1, а смена режима начинает книгу заново.

    Единица — не произвол: средняя бета по сечению равна ей ПО
    ПОСТРОЕНИЮ (каждый актив входит в волну с весом 1/n), и R1 намерил
    1.015 по 48 окнам. Ноль, стоявший здесь прежде, оставлял в цели ход
    рынка за час — величину, общую для всех имён и потому непредсказуемую
    кросс-секционными признаками, то есть чистый шум в метке.

    И вторая половина: книга с хеджем и книга без него — РАЗНЫЕ книги.
    Счёт считается чистой функцией по всем выборам каталога, поэтому при
    смене режима старые выборы обязаны уйти в архив, иначе кривая
    описывала бы книгу, которой не было.
    """
    import shutil
    import tempfile
    import numpy as np
    import train as T

    d = tempfile.mkdtemp()
    try:
        # Подстановка: там, где бета есть, она сохраняется; где нет —
        # единица, а не ноль и не выдуманное среднее.
        beta = np.array([0.4, np.nan, 1.9])
        got = np.where(np.isfinite(beta), beta, 1.0)
        check("бета подставляется единицей только там, где её нет",
              list(got) == [0.4, 1.0, 1.9], str(list(got)))
        check("режимы названы разными строками",
              T.HEDGE_PRETEST != T.HEDGE_LIVE
              and "1" in T.HEDGE_PRETEST,
              f"{T.HEDGE_PRETEST} / {T.HEDGE_LIVE}")

        was = T.MODEL_DIR
        T.MODEL_DIR = os.path.join(d, "model_pretest")
        os.makedirs(T.MODEL_DIR)
        for name in ("manifest.json", "picks.jsonl", "account_gbm.json"):
            with open(os.path.join(T.MODEL_DIR, name), "w",
                      encoding="utf-8") as f:
                f.write(json.dumps({"hedge": "выключен (бета не оценима)"})
                        if name == "manifest.json" else "{}\n")
        try:
            # Тот же режим — каталог не трогается: иначе книга
            # начиналась бы заново на каждом запуске цикла.
            same = T.fresh_on_mode_change("выключен (бета не оценима)")
            check("при том же режиме каталог остаётся на месте",
                  same is None and os.path.isdir(T.MODEL_DIR), str(same))

            moved = T.fresh_on_mode_change(T.HEDGE_PRETEST)
            check("смена режима отставляет прежнюю книгу",
                  moved and os.path.isdir(moved)
                  and not os.path.exists(T.MODEL_DIR), str(moved))
            # Прежние выборы НЕ удалены: их можно прочитать и сравнить.
            check("прежние выборы сохранены, а не стёрты",
                  os.path.exists(os.path.join(moved, "picks.jsonl")),
                  str(os.listdir(moved)))
            # Пустой каталог режима не имеет — отставлять нечего.
            os.makedirs(T.MODEL_DIR)
            check("каталог без манифеста не отставляется",
                  T.fresh_on_mode_change(T.HEDGE_PRETEST) is None)
        finally:
            T.MODEL_DIR = was
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_worst_open_book_is_not_the_worst_trade():
    """Общая просадка книги — все живые позиции разом, а не худшая из них.

    Просьба владельца. Разница настоящая и в обе стороны: худшая сделка
    может случиться в час, когда остальные в плюсе и книга спокойна, а
    книга может просесть глубже любой отдельной сделки, если все ноги
    поехали вместе.

    Позиции складываются СО ЗНАКОМ: прибыльные гасят убыточные, потому
    что на счёте в этот момент лежит сальдо. Сумма одних убыточных была
    бы валовым убытком — величиной, которой счёт не видел.
    """
    import trades as TR

    h0 = "2026-08-03-10"
    # Час 11: одна нога глубоко в минусе, вторая в плюсе — книга почти
    # цела. Час 12: обе умеренно в минусе — книга просела сильнее.
    px = {"A": [50.0, 100.0], "B": [150.0, 90.0]}
    rows, hrows = [], {}
    for i, sym in enumerate(("A", "B")):
        rows.append({"arm": "gbm", "hour": h0, "sym": sym, "side": "long",
                     "entry_px": 100.0, "state": "открыта",
                     "opened_at": TR._ts(h0) + 3600,
                     "closes_at": TR._ts(h0) + 5 * 3600})
        for j, p in enumerate(px[sym]):
            hrows[(sym, TR._hour_of(TR._ts(h0) + (j + 1) * 3600))] = {
                "c": p, "hi": p, "lo": p}
    later = TR._ts(h0) + 100 * 3600
    TR.account(rows, "gbm")
    TR.excursion(rows, hrows, now=later)
    TR.dd_money(rows)
    cur = TR.equity(rows, "gbm", hrows, now=later)
    o = TR.worst_open(cur)
    s = TR.summary(rows, "gbm")

    by_hour = {p["hour"]: p["op"] for p in cur}
    h11 = TR._hour_of(TR._ts(h0) + 3600)
    h12 = TR._hour_of(TR._ts(h0) + 2 * 3600)
    check("в первый час прибыльная нога гасит убыточную",
          abs(by_hour[h11]) < abs(by_hour[h12]),
          f"{by_hour[h11]} против {by_hour[h12]}")
    check("худший момент книги — второй час, а не первый",
          o["hour"] == h12 and o["open"] == 2,
          f"{o.get('hour')}, позиций {o.get('open')}")
    # Худшая ОДНА сделка сидит в первом часу (−50 %), а книга просела
    # глубже во втором. Совпасть эти два числа не обязаны — ровно в этом
    # и смысл просьбы.
    check("худшая сделка и худший момент книги — разные числа",
          s["dd_worst_cap_bp"] != o["cap_bp"],
          f"сделка {s.get('dd_worst_cap_bp')}, книга {o.get('cap_bp')}")
    check("доля депозита у книги считается от него же",
          abs(o["cap_bp"] - o["usd"] / TR.START_BALANCE * 1e4) < 0.11,
          f"{o.get('cap_bp')} при {o.get('usd')} $")

    # На общей вкладке рука без записи часа НЕ переносит свою прошлую
    # переоценку: часа нет ровно тогда, когда живых позиций не было.
    a = [{"hour": "H1", "eq": 900.0, "open": 1, "op": -100.0, "full": True},
         {"hour": "H2", "eq": 1000.0, "open": 0, "op": 0.0, "full": True}]
    b = [{"hour": "H1", "eq": 1000.0, "open": 1, "op": 0.0, "full": True}]
    m = TR.merge([a, b])
    check("закрытая рука не тащит призрак переоценки в следующий час",
          [p["op"] for p in m] == [-100.0, 0.0], str(m))


def test_sign_counts_only_trades_that_reached_a_level():
    """«Знак угадан» — про геометрию сделки, а не про то, где её застали.

    Замечание владельца: доля стояла выше 70 % при отрицательном счёте.
    Причина в том, что сделка, закрытая разворотом прогноза или
    пределом возраста, до нашего уровня не доходила ни разу — её исход
    есть цена момента отмены, и мелкий плюс засчитывался победой
    наравне с дошедшей до цели.

    Прежнее число не выбрасывается, а стоит рядом: разница между двумя
    долями и есть цена отменённых сигналов.
    """
    import trades as TR

    mk = (lambda sym, side, reason, got, pnl:
          {"state": "закрыта", "arm": "gbm", "side": side, "sym": sym,
           "exit_reason": reason, "got_bp": got, "net_bp": got - 11,
           "pnl": pnl, "hit": (got > 0) if side == "long" else (got < 0)})
    rows = [
        mk("A", "long", "цена дошла до обещанной цели", 120.0, 12.0),
        mk("B", "long", "цена прошла обещанный ход против", -60.0, -6.0),
        mk("C", "long", "цена прошла обещанный ход против", -55.0, -5.5),
        # Отменённые сигналы: знак «верный», денег почти нет.
        mk("D", "long", "прогноз развернулся", 3.0, 0.3),
        mk("E", "long", "прогноз развернулся", 2.0, 0.2),
        mk("F", "short", "предел возраста", -1.0, 0.1),
    ]
    s = TR.summary(rows, "gbm", start=1000.0)
    check("знаменатель — только дошедшие до уровня",
          s["hit_basis"] == "levels" and s["hit_n"] == 3,
          f"{s.get('hit_basis')} / {s.get('hit_n')}")
    check("доля считается по ним (1 из 3)",
          abs(s["hit_rate"] - 0.333) < 1e-9, str(s.get("hit_rate")))
    check("прежняя доля по всем закрытым осталась рядом (4 из 6)",
          abs(s["hit_rate_all"] - 0.667) < 1e-9,
          str(s.get("hit_rate_all")))
    check("раскладка выходов — числом",
          s["exits"].get("прогноз развернулся") == 2
          and s["exits"].get("цена дошла до обещанной цели") == 1,
          str(s.get("exits")))
    # Стороны считаются на ТОМ ЖЕ знаменателе: иначе итог был бы по
    # одной выборке, а ноги по другой.
    check("сторона считается по уровневым сделкам",
          abs(s["hit_long"] - 0.333) < 1e-9 and s["hit_short"] is None,
          f"{s.get('hit_long')} / {s.get('hit_short')}")

    # Книга со СРОКОМ уровней в выходе не имеет вовсе: там причина
    # пуста, и знаменателем обязаны остаться все закрытые — смысл меры
    # там другой, «куда ушла цена за горизонт».
    hourly = [{"state": "закрыта", "arm": "gbm", "side": "long",
               "sym": "X", "got_bp": 10.0, "net_bp": -1.0, "pnl": 1.0,
               "hit": True},
              {"state": "закрыта", "arm": "gbm", "side": "long",
               "sym": "Y", "got_bp": -10.0, "net_bp": -21.0,
               "pnl": -2.0, "hit": False}]
    h = TR.summary(hourly, "gbm", start=1000.0)
    check("у книги со сроком знаменатель прежний",
          h["hit_basis"] == "all" and h["hit_n"] == 2
          and abs(h["hit_rate"] - 0.5) < 1e-9,
          f"{h.get('hit_basis')} / {h.get('hit_rate')}")
    check("второй доли там не появляется",
          "hit_rate_all" not in h, str(h.get("hit_rate_all")))


def test_summary_splits_pnl_by_side():
    """Итог по ногам считается раздельно, доля — от СТАРТОВОГО депозита.

    Сумма молчит о главном: книга нейтральна по числу позиций и не
    нейтральна по бете. Если весь доход даёт одна сторона, перед нами
    ставка на направление рынка, а не кросс-секция. Проект читал это
    неверно уже дважды — в F1 всю книгу вытягивала короткая нога при
    убыточной длинной, и в сумме этого видно не было.

    Знаменателем служит депозит на старте, а не нынешний капитал: делить
    прибыль на капитал, в который она уже вошла, значит занижать долю
    тем сильнее, чем лучше результат.
    """
    import trades as TR

    rows = [
        {"state": "закрыта", "arm": "gbm", "side": "long", "sym": "A",
         "pnl": 30.0, "net_bp": 300.0, "hit": True},
        {"state": "закрыта", "arm": "gbm", "side": "long", "sym": "B",
         "pnl": -10.0, "net_bp": -100.0, "hit": False},
        {"state": "закрыта", "arm": "gbm", "side": "short", "sym": "C",
         "pnl": -5.0, "net_bp": -50.0, "hit": False},
        # Открытая в итог не входит: её исход ещё не наступил.
        {"state": "открыта", "arm": "gbm", "side": "short", "sym": "D",
         "pnl": 999.0, "net_bp": 9990.0},
    ]
    s = TR.summary(rows, "gbm", start=1000.0)
    check(f"лонги {s['pnl_long']} $ на {s['n_long']} сделках",
          s["pnl_long"] == 20.0 and s["n_long"] == 2,
          f"{s.get('pnl_long')} / {s.get('n_long')}")
    check(f"шорты {s['pnl_short']} $ на {s['n_short']} сделках",
          s["pnl_short"] == -5.0 and s["n_short"] == 1,
          f"{s.get('pnl_short')} / {s.get('n_short')}")
    check("доля считается от старта, а не от выросшего капитала",
          s["pnl_long_pct"] == 2.0 and s["pnl_short_pct"] == -0.5,
          f"{s.get('pnl_long_pct')} / {s.get('pnl_short_pct')}")
    check("ноги складываются в общий итог",
          round(s["pnl_long"] + s["pnl_short"], 2) == s["pnl"],
          f"{s['pnl_long']} + {s['pnl_short']} против {s['pnl']}")
    check("открытая позиция в итог ноги не входит",
          s["n_short"] == 1, str(s.get("n_short")))
    check("средний ход по ногам считается раздельно",
          s["net_bp_long"] == 100.0 and s["net_bp_short"] == -50.0,
          f"{s.get('net_bp_long')} / {s.get('net_bp_short')}")
    # Без знаменателя доля не выдумывается: «—» честнее неверного числа.
    bare = TR.summary(rows, "gbm")
    check("без стартового депозита доля не считается вовсе",
          bare["pnl_long"] == 20.0 and bare["pnl_long_pct"] is None,
          str(bare.get("pnl_long_pct")))


def test_account_drawdown_counts_open_positions():
    """Просадка счёта считается с переоценкой открытых, а не по закрытиям.

    Кривая по одним закрытиям систематически льстит: позиция, уходившая
    в минус и вернувшаяся, входит в неё мелким убытком, и пережитая
    просадка из неё не видна. Это ровно та ошибка, которой посвящено
    закрытие гипотезы 3 — там медиана льстила, а решал хвост.
    """
    import trades as TR

    h = "2026-08-03-10"
    t = {"arm": "gbm", "hour": h, "sym": "AUSDT", "side": "long",
         "entry_px": 100.0, "state": "закрыта", "net_bp": 0.0, "pnl": 0.0,
         "opened_at": TR._ts(h) + 3600,
         "closes_at": TR._ts(h) + 5 * 3600}
    rows = {}
    for i, c in enumerate([100.0, 50.0, 70.0, 100.0], start=1):
        rows[("AUSDT", TR._hour_of(TR._ts(h) + i * 3600))] = {
            "c": c, "hi": c, "lo": c}
    later = TR._ts(h) + 100 * 3600
    TR.account([t], "gbm")
    cur = TR.equity([t], "gbm", rows, now=later)
    dd = TR.max_dd(cur)
    # Число закреплено точно, потому что оно проверяет и слот-модель,
    # и забор v4: одиночной сделке в часе касса предложила бы четверть
    # капитала, потолок имени режет до 10 % — падение цены вдвое стоит
    # счёту 5 %, а не пятидесяти и не 12.5. Ослабить до неравенства
    # значило бы перестать проверять размер позиции.
    check("просадка счёта видит провал открытой позиции",
          dd["pct"] == -5.0, str(dd))
    check("а по закрытиям провала нет вовсе — итог сделки нулевой",
          t["pnl"] == 0.0 and cur[-1]["eq"] == TR.START_BALANCE,
          f"pnl {t['pnl']}, конец {cur[-1]['eq']}")

    # Час, где живую ногу переоценить нечем, помечается и считается
    # дырой: занизить просадку молча нельзя.
    gap = {k: v for k, v in rows.items() if not k[1].endswith("-12")}
    d2 = TR.max_dd(TR.equity([t], "gbm", gap, now=later))
    check("час без переоценки назван дырой", d2["gaps"] == 1, str(d2))

    # Общая кривая двух счетов складывается по часам, а рука без записи
    # в этот час берётся последним известным значением, а не нулём.
    a = [{"hour": "2026-08-03-11", "eq": 1000.0, "open": 1, "full": True},
         {"hour": "2026-08-03-12", "eq": 900.0, "open": 1, "full": True}]
    b = [{"hour": "2026-08-03-11", "eq": 1000.0, "open": 1, "full": True}]
    m = TR.merge([a, b])
    check("рука без записи часа не обнуляется",
          [p["eq"] for p in m] == [2000.0, 1900.0], str(m))

    # Вершина, от которой считается просадка, — та, что была ПЕРЕД
    # провалом, а не последняя вершина кривой. Найдено на живой руке:
    # счёт провалился в 08-04-17 и позже обновил максимум, после чего
    # сводка сообщала «от 08-05-01 до 08-04-17» — пара, читающаяся
    # задом наперёд. Глубина при этом была верна, поэтому проверка на
    # неё дефект не ловила вовсе.
    rec = [{"hour": "2026-08-03-11", "eq": 1000.0, "full": True},
           {"hour": "2026-08-03-12", "eq": 900.0, "full": True},
           {"hour": "2026-08-03-13", "eq": 1200.0, "full": True}]
    d3 = TR.max_dd(rec)
    check("просадка считается от вершины перед провалом",
          d3["from"] == "2026-08-03-11" and d3["at"] == "2026-08-03-12",
          str(d3))
    check("вершина не может стоять позже дна",
          d3["from"] < d3["at"], str(d3))
    check("глубина от восстановления не меняется",
          d3["pct"] == -10.0, str(d3))


def test_execution_is_walked_through_the_recorded_book():
    """Издержки — по записанной книге, а не константой.

    Замер на живом стакане: круг проскальзывания заявкой в $42 идёт от
    1.5 б.п. (AVAX) до 18.0 (SSPC). Плоские 11 б.п. занижают полный круг
    на 64 % и занижают его СИСТЕМАТИЧЕСКИ — дорогой тариф и тонкая книга
    стоят на одних и тех же именах.
    """
    import trades as TR
    # Лесенка: два уровня по каждой стороне, середина 100.
    cum = TR.cum_ladder([[100.5, 1.0], [101.0, 10.0]])
    check("накопленный нотионал считается в деньгах",
          cum == [[100.5, 100.5], [101.0, 1110.5]], str(cum))
    px, ok = TR.walk(cum, 100.5)
    check("заявка внутри первого уровня берёт его цену",
          px == 100.5 and ok, f"{px} {ok}")
    px, ok = TR.walk(cum, 201.0)
    check("заявка глубже первого уровня платит среднюю",
          100.5 < px < 101.0 and ok, str(px))
    px, ok = TR.walk(cum, 1e9)
    check("не влезло — сказано числом, а не досчитано",
          px is not None and not ok, f"{px} {ok}")

    book = {"mid": 100.0, "b": TR.cum_ladder([[99.5, 100.0]]),
            "a": TR.cum_ladder([[100.5, 100.0]])}
    t = {"sym": "TESTUSDT", "side": "long",
         "cum_in": book, "cum_out": dict(book, mid=101.0,
                                         b=TR.cum_ladder([[100.5, 100.0]]),
                                         a=TR.cum_ladder([[101.5, 100.0]]))}
    ec = TR.exec_cost(t, 50.0, table={"TESTUSDT": 5.5})
    # Лонг входит в аск 100.5 и выходит в бид 100.5 — цена не двинулась,
    # хотя середина выросла на 100 б.п. Ровно это и съедает спред.
    check("лонг входит в аск и выходит в бид",
          ec["fill_in"] == 100.5 and ec["fill_out"] == 100.5, str(ec))
    check("движение считается по ценам исполнения",
          ec["move_bp"] == 0.0, str(ec))
    check("комиссия — круг по посимвольной ставке",
          ec["fee_bp"] == 11.0 and ec["net_bp"] == -11.0, str(ec))
    check("проскальзывание входа = полспреда",
          abs(ec["slip_in_bp"] - 50.0) < 0.01, str(ec))

    # Шорт на той же книге: входит в бид, выходит в аск. Середина
    # выросла на 100 б.п., значит шорт обязан потерять — и потерять
    # БОЛЬШЕ середины, а не меньше.
    ts = dict(t, side="short")
    es = TR.exec_cost(ts, 50.0, table={"TESTUSDT": 5.5})
    check("шорт входит в бид и выходит в аск",
          abs(es["fill_in"] - 99.5) < 1e-6
          and abs(es["fill_out"] - 101.5) < 1e-6, str(es))
    check("шорту то же движение середины стоит больше неё",
          es["move_bp"] < -100.0, str(es))

    # Ставки нет в таблице — умолчание И признак «не знаем». Молчаливая
    # подстановка сделала бы пропуск неотличимым от измерения.
    eu = TR.exec_cost(t, 50.0, table={})
    check("без ставки берётся умолчание и это видно",
          eu["fee_known"] is False
          and eu["fee_bp"] == round(FEES.DEFAULT_TAKER_BP * 2, 2), str(eu))

    # Нет книги — нет и числа: посчитать неизвестную издержку нулём есть
    # тот же класс ошибки, что бар без сделок вместо пропуска (A2).
    check("без книги выхода издержка не выдумывается",
          TR.exec_cost({"sym": "X", "side": "long", "cum_in": book},
                       50.0, table={}) is None, "выдумала")

    # И главное: счёт обязан взять издержку ИЗ КНИГИ, а не плоскую.
    h = "2026-08-03-10"
    pk = [{"arm": "gbm", "hour": h, "at_ts": TR._ts(h) + 3660,
           "long": [{"sym": "TESTUSDT", "fwd": 100.0, "px": 100.0,
                     "cum": book}],
           "short": []}]
    rv = [{"arm": "gbm", "hour": h, "cost_bp": 11.0,
           "rows": [{"sym": "TESTUSDT", "side": "long", "expected": 100.0,
                     "got": 100.0, "net": 89.0,
                     "cum": dict(book, mid=101.0,
                                 b=TR.cum_ladder([[100.5, 100.0]]),
                                 a=TR.cum_ladder([[101.5, 100.0]]))}]}]
    tr = TR.build(pk, rv, now=TR._ts(h) + 100 * 3600)
    TR.account(tr, "gbm", table={"TESTUSDT": 5.5})
    check("счёт заменил плоский круг книжным",
          tr[0]["net_bp"] == -11.0 and tr[0]["cost_basis"] == "книга",
          str({k: tr[0].get(k) for k in
               ("net_bp", "cost_basis", "exec_bp", "fee_bp")}))
    check("разложение издержек доехало до сделки",
          tr[0]["exec_bp"] > 90.0, str(tr[0].get("exec_bp")))
    s = TR.summary(tr, "gbm")
    check("сводка называет покрытие ставок числом",
          s["exec_n"] == 1 and s["fee_known"] == 1 and s["cost_flat"] == 0,
          str({k: v for k, v in s.items()
               if k.startswith(("exec", "fee", "slip", "cost"))}))


def test_backfill_recovers_the_book_for_old_trades():
    """Старым сделкам книга дописывается из записи, а не выдумывается.

    Запись стакана идёт посекундно по всем символам, значит моменты
    входа и выхода прошлых сделок в ней лежат целиком. Пересчёт берёт
    ровно тот же снимок, какой новая сделка получает на лету, — это не
    оценка задним числом, а те же данные.
    """
    import trades as TR
    import backfill as BF
    import train as T

    check("каталоги пересчёта совпадают с каталогами цикла",
          BF.MODEL_DIRS[False] == T.MODEL_DIR
          and BF.MODEL_DIRS[True].endswith("model_pretest"),
          f"{BF.MODEL_DIRS} против {T.MODEL_DIR}")

    root = tempfile.mkdtemp()
    try:
        h = "2026-08-03-10"
        t0 = TR._ts(h) + 3600           # вход — закрытие часа сигнала
        decided = t0 + 400              # решение на 400 с позже
        exit_ts = t0 + TR.HOLD_H * 3600
        # Запись книги: по снимку на каждый нужный момент. Цена растёт,
        # спред 100 б.п. — чтобы издержка была видна невооружённым
        # глазом и не путалась с округлением.
        for sym, (b0, a0), (b1, a1) in (
                ("AUSDT", (99.5, 100.5), (109.5, 110.5)),
                ("BUSDT", (99.5, 100.5), (89.5, 90.5))):
            d = os.path.join(root, "book", sym)
            os.makedirs(d, exist_ok=True)
            for ts, (bid, ask) in ((decided, (b0, a0)),
                                   (exit_ts, (b1, a1))):
                hh = datetime.fromtimestamp(
                    ts, timezone.utc).strftime("%Y-%m-%d-%H")
                with open(os.path.join(d, f"{hh}.jsonl"), "a",
                          encoding="utf-8") as f:
                    f.write(json.dumps({
                        "t": ts - 1, "bid": bid, "ask": ask,
                        "b": [[bid, 1000.0]], "a": [[ask, 1000.0]]}) + "\n")
        picks = [{"arm": "gbm", "hour": h, "at_ts": decided,
                  "long": [{"sym": "AUSDT", "fwd": 900.0, "px": 100.0}],
                  "short": [{"sym": "BUSDT", "fwd": -900.0, "px": 100.0}]}]
        revs = [{"arm": "gbm", "hour": h, "cost_bp": 11.0, "rows": [
            {"sym": "AUSDT", "side": "long", "expected": 900.0,
             "got": 1000.0, "net": 989.0},
            {"sym": "BUSDT", "side": "short", "expected": -900.0,
             "got": -1000.0, "net": 989.0}]}]

        before = TR.build(picks, revs, now=exit_ts + 3600)
        TR.account(before, "gbm")
        check("до пересчёта круг плоский",
              all(t.get("cost_basis") == "плоский 11" for t in before),
              str([t.get("cost_basis") for t in before]))

        books = BF.Books(root)
        have = {}
        want, jobs = BF.plan(picks, revs, have, lambda m: None)
        check("план не поднимает историю, а только перечисляет моменты",
              len(jobs) == 4 and len(want) == 4, f"{len(jobs)} {len(want)}")
        got = books.collect(want)
        new, miss = BF.stamp(jobs, got, lambda m: None)
        check("дописаны обе ноги на входе и на выходе",
              miss == 0 and len(new) == 2
              and all({"in", "out"} <= set(v) for v in new.values()),
              f"{miss} {new}")
        # История не тронута: пересчёт живёт в своём файле, а сделка
        # берёт книгу оттуда. Цикл дописывает `picks.jsonl` и поднимается
        # сторожем — переписать его значит однажды потерять час молча.
        check("история осталась нетронутой",
              all("cum" not in p for s_ in ("long", "short")
                  for p in picks[0][s_]), str(picks))
        # Каждый символо-час читается ОДИН раз: первый прогон на сервере
        # убил OOM-killer именно потому, что часы копились в памяти.
        check("файл записи читается один раз на символо-час",
              books.reads == len(want), f"{books.reads} против {len(want)}")

        after = TR.build(picks, revs, now=exit_ts + 3600, books=new)
        TR.account(after, "gbm", table={"AUSDT": 5.5, "BUSDT": 5.5})
        by = {t["sym"]: t for t in after}
        check("круг стал книжным", all(
            t.get("cost_basis") == "книга" for t in after),
            str([t.get("cost_basis") for t in after]))
        # Лонг: вошёл в аск 100.5, вышел в бид 109.5 — это 895.5 б.п., а
        # не 1000 по серединам. Спред съел сотню, и это обязано быть
        # видно в самом числе, а не только в разложении.
        check("движение лонга посчитано по исполнению, а не по середине",
              abs(by["AUSDT"]["net_bp"] - (895.5 - 11.0)) < 1.0,
              str(by["AUSDT"].get("net_bp")))
        check("шорт вошёл в бид и вышел в аск",
              abs(by["BUSDT"]["fill_in"] - 99.5) < 1e-6
              and abs(by["BUSDT"]["fill_out"] - 90.5) < 1e-6,
              str(by["BUSDT"]))
        check("плоский круг был мягче книжного",
              by["AUSDT"]["net_bp"] < 989.0, str(by["AUSDT"]["net_bp"]))
        # Подарок входа у пересчитанной сделки: своего поля у выбора нет
        # (история не правится), но середина в момент решения лежит в
        # дописанной книге. Не взять её оттуда значило бы потерять
        # величину, которая в данных есть.
        check("подарок считается и у пересчитанной сделки",
              by["AUSDT"]["gift_bp"] == 0.0
              and by["AUSDT"]["px_live"] == 100.0,
              str({k: by["AUSDT"].get(k)
                   for k in ("gift_bp", "px_live", "entry_px")}))

        # Повторный проход ничего не дублирует: уже дописанное в план не
        # попадает вовсе, то есть и не читается.
        w2, j2 = BF.plan(picks, revs, new, lambda m: None)
        check("пересчёт идемпотентен", not j2 and not w2, f"{j2} {w2}")

        # Записи нет — сделка остаётся плоской, а не досчитывается.
        far = [{"arm": "gbm", "hour": "2020-01-01-00", "at_ts": 1577836800,
                "long": [{"sym": "AUSDT", "fwd": 1.0, "px": 1.0}],
                "short": []}]
        w3, j3 = BF.plan(far, [], {}, lambda m: None)
        g3 = books.collect(w3)
        n3, m3 = BF.stamp(j3, g3, lambda m: None)
        check("без записи книга не выдумывается",
              not n3 and m3 == 1, f"{n3} {m3}")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_entry_gift_is_measured_before_it_is_removed():
    """Вход по цене сигнала — подарок, и его сперва меряют.

    Признаки кончаются закрытием часа, а цикл решает через 6–15 минут
    после него (замер на живом предпросмотре: медиана 393 с). Вход по
    закрытию часа означает покупку по цене, которой в момент решения
    уже нет, — тот же класс, что `next_open` в L1 и минута задержки в
    зонде возврата.

    Подменять цену на живую прямо сейчас нельзя: исход разбор меряет ОТ
    ТОГО ЖЕ закрытия часа, и сдвинуть один конец, оставив другой, — это
    дефект хуже чинимого. Поэтому здесь проверяется ровно замер.
    """
    import trades as TR
    pk = [{"arm": "gbm", "hour": "2026-08-03-10", "at_ts": 1,
           "long": [{"sym": "AUSDT", "fwd": 100.0, "px": 100.0,
                     "px_live": 101.0}],
           "short": [{"sym": "BUSDT", "fwd": -100.0, "px": 100.0,
                      "px_live": 101.0}]}]
    tr = TR.build(pk, [], now=TR._ts("2026-08-03-10") + 60)
    g = {t["sym"]: t["gift_bp"] for t in tr}
    # Цена ушла вверх на 100 б.п. Лонгу это подарок (записались дешевле,
    # чем купили бы), шорту — наоборот: он записался ХУЖЕ доступного.
    check("подарок лонгу положителен", g["AUSDT"] == 100.0, str(g))
    check("тот же ход шорту в минус", g["BUSDT"] == -100.0, str(g))

    # Без живой цены поле не выдумывается: пропуск обязан остаться
    # пропуском, иначе «подарка нет» будет неотличимо от «не измеряли».
    pk2 = [{"arm": "gbm", "hour": "2026-08-03-10", "at_ts": 1,
            "long": [{"sym": "CUSDT", "fwd": 1.0, "px": 100.0}],
            "short": []}]
    t2 = TR.build(pk2, [], now=TR._ts("2026-08-03-10") + 60)
    check("нет живой цены — нет и числа", t2[0]["gift_bp"] is None,
          str(t2[0]))

    # В сводку подарок идёт по ВСЕМ сделкам, а не только по закрытым:
    # он известен на входе и от исхода не зависит.
    s = TR.summary(tr, "gbm")
    check("подарок в сводке считается по открытым тоже",
          s.get("gift_n") == 2 and s.get("gift_avg_bp") == 0.0,
          str({k: v for k, v in s.items() if k.startswith("gift")}))


def test_exposure_covers_all_open_and_leverage_is_named():
    """Экспозиция — по всем открытым; в долларах её читать нельзя.

    Вопрос владельца: «exposure 1504.11 $ это что?». В долларах число
    отвечает неверно, когда счетов несколько: у двух рук по тысяче, и
    полторы тысячи на вкладке «обе» — это 0.75 плеча, а вовсе не
    полтора. Поэтому рядом обязаны стоять капитал и плечо.

    И считаться экспозиция обязана по ВСЕМ открытым, а не только по
    переоценённым: позиция, у которой сейчас нет текущей цены (книга по
    инструменту молчит), экспозицию всё равно несёт. Посчитать её нулём
    значило бы занизить плечо ровно там, где с инструментом что-то не
    так.
    """
    import trades as TR

    rows = []
    for i in range(4):
        rows.append({"state": "открыта", "arm": "gbm", "hour": "H1",
                     "side": "long", "sym": f"S{i}",
                     "opened_at": 1000, "closes_at": 1000 + 4 * 3600})
    rows[0]["unreal_net_bp"] = 25.0          # переоценена только одна
    TR.account(rows, "gbm")

    s = TR.summary(rows, "gbm", capital=TR.START_BALANCE)
    whole = round(sum(t["size"] for t in rows), 2)
    check("экспозиция считается по всем открытым, а не по переоценённым",
          s["exposure"] == whole and s["marked"] == 1,
          f"{s.get('exposure')} против {whole}, переоценено "
          f"{s.get('marked')}")
    check("капитал назван рядом с экспозицией",
          s["capital"] == round(TR.START_BALANCE, 2), str(s.get("capital")))
    check("плечо есть экспозиция, делённая на капитал",
          s["leverage"] == round(s["exposure"] / TR.START_BALANCE, 2),
          f"{s.get('leverage')} при {s.get('exposure')} / "
          f"{TR.START_BALANCE}")
    check("плечо не больше единицы — книга размещает свои деньги",
          s["leverage"] <= 1.0, str(s.get("leverage")))
    # Свежая книга занимает не все часовые наборы, и плечо ниже единицы
    # у неё — норма. Без этого числа неполная экспозиция читается как
    # пропавшие деньги: владелец прочитал «500 $» как «депозит стал 500».
    check("сказано, на сколько часов книга набрана",
          s["fill_hours"] == 1 and s["fill_of"] == TR.HOLD_H,
          f"{s.get('fill_hours')} из {s.get('fill_of')}")

    # Две руки — два счёта. Общая вкладка обязана делить сумму
    # экспозиций на сумму капиталов, иначе плечо выйдет вдвое больше.
    for t in rows[2:]:
        t["arm"] = "nn"
    TR.account(rows, "gbm")
    TR.account(rows, "nn")
    both = TR.summary(rows, capital=2 * TR.START_BALANCE)
    check("на общей вкладке капитал складывается вместе с экспозицией",
          both["leverage"] <= 1.0 and both["capital"] == round(
              2 * TR.START_BALANCE, 2),
          f"{both.get('leverage')} при {both.get('exposure')} / "
          f"{both.get('capital')}")


def test_entry_price_is_recovered_from_summaries():
    """Цена входа у старых выборов не потеряна — она в сводке.

    Вопрос владельца: почему нельзя проставить цену входа уже открытым
    сделкам. Можно, и точно: цена входа есть закрытие часа сигнала, а
    это поле `mid_close` почасовой сводки — то же самое, по которому
    цикл считает цели. Записывать её в выбор было удобством, а не
    необходимостью, и «у старых записей поля нет» было ограничением,
    которое я сам себе назначил.
    """
    import tempfile
    import trades as TR

    sd = tempfile.mkdtemp()
    os.makedirs(os.path.join(sd, "AUSDT"))
    with open(os.path.join(sd, "AUSDT", "2026-08-03.jsonl"), "w",
              encoding="utf-8") as f:
        for h in (19, 20, 21):
            f.write(json.dumps({"hour": f"2026-08-03-{h}",
                                "mid_close": 100.0 + h}) + "\n")
    try:
        px = TR.entry_prices(sd, {("AUSDT", "2026-08-03-20"),
                                  ("BUSDT", "2026-08-03-20")})
        check("цена входа прочитана из сводки того же часа",
              px == {("AUSDT", "2026-08-03-20"): 120.0}, str(px))

        picks = [{"arm": "gbm", "hour": "2026-08-03-20",
                  "long": [{"sym": "AUSDT", "fwd": 100.0, "mae": -50.0}],
                  "short": []}]                       # поля `px` НЕТ
        t = TR.build(picks, [], now=TR._ts("2026-08-03-22"), px_at=px)[0]
        check("старый выбор получил цену входа", t["entry_px"] == 120.0,
              str(t.get("entry_px")))
        TR.mark([t], {"AUSDT": 121.2})
        check("и переоценивается как обычная открытая",
              t["unreal_bp"] == 100.0, str(t.get("unreal_bp")))

        # Своя цена в выборе важнее прочитанной: она записана в момент
        # решения, а сводку могли пересобрать.
        own = [{"arm": "gbm", "hour": "2026-08-03-20",
                "long": [{"sym": "AUSDT", "fwd": 1.0, "px": 999.0}],
                "short": []}]
        t2 = TR.build(own, [], now=TR._ts("2026-08-03-22"), px_at=px)[0]
        check("цена из выбора не подменяется сводкой",
              t2["entry_px"] == 999.0, str(t2.get("entry_px")))
    finally:
        shutil.rmtree(sd, ignore_errors=True)


def test_unrealised_marks_open_positions_only():
    """Нереализованный результат — по живой цене и только у открытых.

    Считается в `trades.mark`, а не на странице: формула одна на весь
    проект, и вторая её запись в JavaScript однажды разошлась бы с той,
    по которой ведётся счёт. Нетто — за вычетом круга издержек: открытая
    сделка, показанная брутто, выглядит лучше, чем закроется, а разница
    как раз в размере типичного движения за четыре часа.
    """
    import trades as TR

    check("круг издержек — одно определение на цикл и сборщик",
          TR.ROUND_COST_BP == 11.0, str(TR.ROUND_COST_BP))
    rows = [
        {"state": "открыта", "side": "long", "sym": "A", "entry_px": 100.0},
        {"state": "открыта", "side": "short", "sym": "B", "entry_px": 50.0},
        {"state": "открыта", "side": "long", "sym": "C", "entry_px": None},
        {"state": "закрыта", "side": "long", "sym": "A", "entry_px": 100.0},
    ]
    n = TR.mark(rows, {"A": 101.0, "B": 49.0, "C": 7.0})
    check("переоценены только открытые с ценой входа", n == 2, str(n))
    check("лонг: цена выросла на процент — плюс сто б.п.",
          rows[0]["unreal_bp"] == 100.0, str(rows[0].get("unreal_bp")))
    check("шорт: цена упала на два процента — плюс двести",
          rows[1]["unreal_bp"] == 200.0, str(rows[1].get("unreal_bp")))
    check("нетто беднее брутто ровно на круг издержек",
          rows[0]["unreal_net_bp"] == 100.0 - TR.ROUND_COST_BP,
          str(rows[0].get("unreal_net_bp")))
    # Цену входа не выдумываем: без неё величина не считается вовсе.
    check("без цены входа переоценки нет",
          "unreal_bp" not in rows[2], str(rows[2]))
    check("закрытую сделка не переоценивают",
          "unreal_bp" not in rows[3], str(rows[3]))
    # Нет цены в стакане — тоже не выдумываем.
    r2 = [{"state": "открыта", "side": "long", "sym": "Z",
           "entry_px": 10.0}]
    check("нет текущей цены — переоценки нет",
          TR.mark(r2, {}) == 0 and "unreal_bp" not in r2[0])


def test_awaiting_review_is_not_a_lost_outcome():
    """Ожидание разбора и потерянный исход — разные состояния.

    Прежде оба звались «без исхода», и счётчик потерь рос просто оттого,
    что цикл идёт раз в час: у сделки вышел срок, а разбор до неё не
    дошёл. Тревога, которая срабатывает по расписанию, перестаёт
    читаться — а различить эти два случая можно точно.

    Признак строгий: выборы разбираются по ВОЗРАСТАНИЮ часа, значит
    если разбор дошёл до более позднего часа этой руки, то и этот он
    рассмотрел и цель посчитать не смог. Это окончательно и это дефект
    данных — дыра записи в удержании, выпадение монеты из универсума.
    """
    import trades as TR

    def pick(h, sym):
        return {"arm": "gbm", "hour": h,
                "long": [{"sym": sym, "fwd": 100.0, "mae": -50.0}],
                "short": []}
    picks = [pick("2026-08-03-20", "AUSDT"),
             pick("2026-08-03-21", "BUSDT"),
             pick("2026-08-04-01", "CUSDT")]
    revs = [{"arm": "gbm", "hour": "2026-08-03-21", "cost_bp": 11.0,
             "rows": [{"sym": "BUSDT", "side": "long", "expected": 100.0,
                       "got": 40.0, "net": 29.0, "pnl": 0.5,
                       "pos": 166.0}]}]
    st = {t["sym"]: t["state"]
          for t in TR.build(picks, revs, now=TR._ts("2026-08-04-06"))}
    check("разбор прошёл мимо — исход потерян окончательно",
          st["AUSDT"] == "без исхода", st["AUSDT"])
    check("разбор ещё не дошёл — это ожидание, а не потеря",
          st["CUSDT"] == "ждёт разбора", st["CUSDT"])
    check("разобранная закрыта", st["BUSDT"] == "закрыта", st["BUSDT"])

    s = TR.summary(TR.build(picks, revs, now=TR._ts("2026-08-04-06")),
                   "gbm")
    check("счётчики разведены",
          s["no_outcome"] == 1 and s["awaiting"] == 1, str(s))
    # И ни один из двух не попадает в статистику закрытых: неизвестный
    # исход, посчитанный нулём, тянул бы долю угаданных к монетке, а
    # пропадают исходы ровно там, где рвётся запись, то есть не
    # случайно.
    check("незакрытые в статистику не входят", s["closed"] == 1, str(s))


def test_entry_is_the_close_of_the_signal_hour():
    """Вход — на ЗАКРЫТИИ часа решения, а не на его начале.

    Признаки считаются по всему часу: в 20:00 их ещё нет, они появляются
    в 21:00. Цель `fwd_4h` определена так же — движение от закрытия часа
    `t` до закрытия часа `t+4`. Первая версия ставила вход на начало
    часа, и обе метки уезжали на час назад: обратный отсчёт врал, метка
    на графике стояла до того, как сигнал существовал, а «без исхода»
    наступало на час раньше срока.

    Вопрос владельца («hour — это фактически вход?») этот сдвиг и
    вскрыл: ответ «да» был бы неверен ровно на час.
    """
    import trades as TR

    hour = "2026-08-03-20"
    decided = TR._ts("2026-08-03-21") + 313          # цикл проснулся в 21:05
    picks = [{"arm": "gbm", "hour": hour, "at_ts": decided,
              "long": [{"sym": "BICOUSDT", "fwd": 273.0, "mae": -419.0}],
              "short": []}]
    t = TR.build(picks, [], now=TR._ts("2026-08-03-23"))[0]
    check("вход на закрытии часа сигнала",
          t["opened_at"] == TR._ts("2026-08-03-21"),
          str(t["opened_at"] - TR._ts("2026-08-03-21")))
    check("выход через четыре часа после входа",
          t["closes_at"] == TR._ts("2026-08-04-01"),
          str(t["closes_at"] - TR._ts("2026-08-04-01")))
    check("вход НЕ на начале часа сигнала",
          t["opened_at"] != TR._ts(hour))
    # Задержка цикла — это задержка входа, и выдавать её за ноль нельзя.
    check("задержка решения названа числом", t["lag_sec"] == 313,
          str(t["lag_sec"]))
    check("обратный отсчёт считается от верного срока",
          abs(t["closes_in_sec"] - 2 * 3600) < 1, str(t["closes_in_sec"]))
    # У старых записей момента решения нет — поле пустое, а не выдумано.
    old = TR.build([{k: v for k, v in picks[0].items() if k != "at_ts"}],
                   [], now=TR._ts("2026-08-03-23"))[0]
    check("без записи момента задержка пуста, а не ноль",
          old["lag_sec"] is None and old["decided_at"] is None)


def test_one_pick_per_arm_and_hour():
    """Выбор пишется один раз на (руку, час), сколько бы ни было проходов.

    Проходов внутри одного часа бывает несколько: перезапуск цикла — а
    он случается на КАЖДОЙ заливке — сразу гонит проход, и следующий по
    расписанию приходит в тот же час. Замер на живом предпросмотре: у
    часа 20 тридцать шесть сделок вместо двенадцати, у часа 19 —
    двадцать четыре.

    Счёт дубли не портят (разбор помнит разобранные часы), но вытесняют
    из таблицы настоящую историю и делают счётчик сделок ложным.
    """
    import tempfile
    import train as T
    import synth
    import trades as TR

    sd = tempfile.mkdtemp(prefix="dup-")
    md = os.path.join(tempfile.mkdtemp(), "m")
    keep = (T.MODEL_DIR, T.PRETEST, T.ARMS, T.gbm.fit, T.nn.fit)
    T.MODEL_DIR, T.PRETEST = md, True
    T.gbm.fit = (lambda x, y, seed, **kw:
                 keep[3](x, y, seed, n_trees=12, **kw))
    T.nn.fit = (lambda x, y, seed, **kw:
                keep[4](x, y, seed, epochs=3, **kw))
    T.ARMS = (("gbm", T.gbm.fit),)
    try:
        synth.write_summaries(sd, D=80)
        # Три прохода подряд БЕЗ новых часов — ровно как при трёх
        # перезапусках внутри часа.
        for _ in range(3):
            T.cycle(sd, lambda m: None, book_root=None)
        with open(os.path.join(md, "picks.jsonl"), encoding="utf-8") as f:
            picks = [json.loads(x) for x in f]
        key = [(p["arm"], p["hour"]) for p in picks]
        check("выбор записан один раз на руку и час",
              len(key) == len(set(key)), str(key))
        tr = TR.build(picks, [])
        check("сделок ровно шесть на проход", len(tr) == 6, str(len(tr)))

        # И чтение снимает дубли, уже лежащие в файле: исправить его
        # задним числом нельзя, а показывать историю вдвое — врать.
        dbl = picks + picks
        check("дубли из файла снимаются на чтении",
              len(TR.build(dbl, [])) == len(tr),
              f"{len(TR.build(dbl, []))} против {len(tr)}")
    finally:
        (T.MODEL_DIR, T.PRETEST, T.ARMS, T.gbm.fit, T.nn.fit) = keep
        shutil.rmtree(sd, ignore_errors=True)


def test_trades_close_on_an_hourly_cycle():
    """Сделки обязаны закрываться при часовом цикле и цели в 4 часа.

    Разбор смотрел только на ПРЕДЫДУЩИЙ выбор. При цикле раз в час
    форвард предыдущего выбора ещё не закрыт, поэтому разбор выходил
    пустым; а к следующему циклу этот выбор уже не был предыдущим и не
    разбирался НИКОГДА. На живом предпросмотре это дало 48 сделок,
    закрытых ноль — при исправном на вид цикле, с растущей таблицей и
    бегущими часами.

    Геометрия здесь та же, что на сервере: между циклами прибавляется по
    одному часу.
    """
    import tempfile
    import train as T
    import synth
    import trades as TR

    sd = tempfile.mkdtemp(prefix="hourly-")
    md = os.path.join(tempfile.mkdtemp(), "m")
    keep = (T.MODEL_DIR, T.PRETEST, T.ARMS, T.gbm.fit, T.nn.fit)
    T.MODEL_DIR, T.PRETEST = md, True
    T.gbm.fit = (lambda x, y, seed, **kw:
                 keep[3](x, y, seed, n_trees=12, **kw))
    T.nn.fit = (lambda x, y, seed, **kw:
                keep[4](x, y, seed, epochs=3, **kw))
    T.ARMS = (("gbm", T.gbm.fit),)
    try:
        for k in range(6):
            synth.write_summaries(sd, D=80 + k)
            T.cycle(sd, lambda m: None, book_root=None)
        with open(os.path.join(md, "picks.jsonl"), encoding="utf-8") as f:
            picks = [json.loads(x) for x in f]
        rp = os.path.join(md, "review.jsonl")
        revs = []
        if os.path.exists(rp):
            with open(rp, encoding="utf-8") as f:
                revs = [json.loads(x) for x in f]
        tr = TR.build(picks, revs)
        st = TR.summary(tr, "gbm")
        check(f"сделки закрываются ({st['closed']} закрыто, "
              f"{st['open']} открыто)", st["closed"] > 0, str(st))
        # «Без исхода» — срок вышел, разбора нет. При исправном разборе
        # таких быть не должно вовсе.
        check("зависших без исхода нет", st["no_outcome"] == 0, str(st))
        with open(os.path.join(md, "account_gbm.json"),
                  encoding="utf-8") as f:
            acc = json.load(f)
        check("счёт двигался", len(acc["history"]) > 0
              and acc["balance"] != T.START_BALANCE,
              f"{acc['balance']} за {len(acc['history'])} шагов")
        # Разбор одного часа пишется РОВНО один раз: повторный цикл не
        # вправе снова провести те же сделки по счёту.
        hours = [r["hour"] for r in revs]
        check("час разбирается один раз", len(hours) == len(set(hours)),
              str(hours))
        T.cycle(sd, lambda m: None, book_root=None)
        with open(rp, encoding="utf-8") as f:
            again = [json.loads(x) for x in f]
        check("повтор цикла не переразбирает уже разобранное",
              len(again) == len(revs), f"{len(revs)} -> {len(again)}")
    finally:
        (T.MODEL_DIR, T.PRETEST, T.ARMS, T.gbm.fit, T.nn.fit) = keep
        shutil.rmtree(sd, ignore_errors=True)


def test_adverse_path_matches_the_side():
    """Ход ПРОТИВ позиции у лонга и шорта — разные цели.

    `mae_4h` есть минимум цены за горизонт, `mfe_4h` — максимум, и обе
    считаются по ЦЕНЕ, а не по позиции. Значит лонгу против идёт mae, а
    шорту — mfe. Первая версия таблицы подставляла шорту mae, то есть
    подписывала ход в его ПОЛЬЗУ словами «ход против» — вранье в самой
    важной колонке, и заметил бы его только тот, кто помнит определение.
    """
    import train as T

    class Fake:
        def __init__(self, v):
            self.v = v
            self.importance = np.ones(3)

        def predict(self, x):
            return np.full(len(x), self.v)

    # Цена за горизонт ходит от −300 до +400 б.п. от входа.
    models = {("gbm", "fwd_4h"): Fake(50.0),
              ("gbm", "mae_4h"): Fake(-300.0),
              ("gbm", "mfe_4h"): Fake(400.0)}
    xj = np.zeros((5, 3))
    fwd = models[("gbm", "fwd_4h")].predict(xj)
    mae = models[("gbm", "mae_4h")].predict(xj)
    mfe = models[("gbm", "mfe_4h")].predict(xj)
    # Повторяем правило подстановки из `cycle` — оно и проверяется.
    adv_long = float(mae[0])
    adv_short = float(mfe[0])
    check("лонгу против идёт минимум цены", adv_long == -300.0)
    check("шорту против идёт максимум цены", adv_short == 400.0)
    check("прежнее поведение не воспроизводится: у шорта не mae",
          adv_short != float(mae[0]))
    # И знак читается как «против» у обоих: у лонга цена падала, у
    # шорта росла — обе стороны потеряли бы.
    check("обе величины означают убыток своей стороне",
          adv_long < 0 < adv_short)

    src = open(os.path.join(HERE, "train.py"), encoding="utf-8").read()
    check("сторона доезжает до сборки выбора", "def mk(i, side):" in src)
    # Правило сторон живёт в trades — общем модуле с живым сторожем
    # сборщика; источник хода против пишется в выбор оттуда.
    src_tr = open(os.path.join(HERE, "trades.py"),
                  encoding="utf-8").read()
    check("источник хода против пишется в сам выбор",
          '"adverse_of"' in src_tr)


def test_percent_is_the_display_unit():
    """Сделки показываются в ПРОЦЕНТАХ движения цены, не в б.п.

    Решение владельца. Существенно, что меняется только показ: цели
    модели, издержки и формула счёта остаются в базисных пунктах —
    единица хранения и единица показа разные вещи, и смешать их значит
    однажды посчитать комиссию в процентах.

    Числа закреплены явно, а не свойством: округление до двух знаков
    съело бы мелкое нетто, ради которого таблицу и смотрят.
    """
    import train as T
    check("крупное движение — два знака",
          T.pct(534) == "+5.34 %" and T.pct(-725) == "-7.25 %",
          f"{T.pct(534)} / {T.pct(-725)}")
    check("на границе десяти б.п. знаков всё ещё два",
          T.pct(-11.0) == "-0.11 %", T.pct(-11.0))
    # Ниже десяти б.п. два знака дали бы «-0.00 %» — то есть скрыли бы
    # само число.
    check("мелкое нетто не схлопывается в ноль",
          T.pct(-0.5) == "-0.005 %" and T.pct(4.9) == "+0.049 %",
          f"{T.pct(-0.5)} / {T.pct(4.9)}")
    check("пусто остаётся пустым", T.pct(None) == "—")
    # Издержки в коде обязаны остаться базисными пунктами.
    check("круг издержек хранится в б.п.", T.ROUND_COST_BP == 11.0,
          str(T.ROUND_COST_BP))

    # И то же самое в мыслях модели — их читает владелец, а не разработчик.
    man = {"sections": 9, "symbols": 543, "importance": {}}
    picks = {"long": [{"sym": "HFTUSDT", "fwd": 534.0, "mae": -112.0}],
             "short": [{"sym": "BEATUSDT", "fwd": -725.0, "mae": -90.0}]}
    txt = " ".join(T.think(None, man, [], picks))
    check("мысли говорят процентами",
          "+5.34 %" in txt and "-7.25 %" in txt and "б.п." not in txt,
          txt[:160])


def test_pretest_runs_where_live_refuses_and_stays_apart():
    """Предпросмотр показывает работу там, где боевой обязан молчать.

    Владелец хочет видеть обучение на том, что уже накоплено. Боевой
    цикл в этом состоянии отказывается по делу: `fwd_*` требуют беты,
    бете нужно FB.BETA_MIN часов, и без главной цели веса вели бы
    контур, который ничего не выбирает.

    Предпросмотр отключает хедж (бета := 0 там, где её нет) и потому
    работает. Цена честно названа: книга становится НАПРАВЛЕННОЙ, и
    пометка едет в артефакт, а не в комментарий.

    Главное здесь — что он не может помешать боевому: свой каталог,
    свой порог, и сводку часов он не пишет вовсе.
    """
    import tempfile
    import train as T
    import synth

    sd = tempfile.mkdtemp(prefix="pre-")
    live = os.path.join(tempfile.mkdtemp(), "model")
    pre = os.path.join(tempfile.mkdtemp(), "model_pretest")
    keep = (T.MODEL_DIR, T.PRETEST, T.PROBE, T.MIN_TRAIN_SECTIONS)
    try:
        # 60 часов: бете нужно 96, значит fwd_* пусты по построению.
        synth.write_summaries(sd, D=60)
        T.MODEL_DIR, T.PRETEST, T.PROBE = live, False, False
        T.MIN_TRAIN_SECTIONS = 4       # чтобы дойти именно до беты
        # Канарейка боевой руки обязана считаться НЕСКОЛЬКИМИ зёрнами,
        # как и у предпросмотра. Довод записан в самой `canary_many` и
        # от руки не зависит — он про размер выборки, а первое обучение
        # боевых рук случается ровно на пороге в 48 сечений, то есть в
        # малом режиме. Одно зерно там кричит от собственного шума: на
        # сервере 5 августа оно дало −0.0719 при пороге 0.05.
        real_canary, calls = T.canary, []

        def counted(*a, **kw):
            calls.append(1)
            return real_canary(*a, **kw)

        T.canary = counted
        try:
            ok_live = T.cycle(sd, lambda m: None, book_root=None)
        finally:
            T.canary = real_canary
        check("боевая канарейка считана несколькими зёрнами",
              len(calls) == T.CANARY_SEEDS,
              f"{len(calls)} обучений вместо {T.CANARY_SEEDS}")
        with open(os.path.join(live, "last_run.json"),
                  encoding="utf-8") as f:
            lr = json.load(f)
        check("боевой отказывается без главной цели",
              not ok_live and lr["reason"] == "нет главной цели",
              lr["reason"])
        # И несёт числа канарейки — именно эта ветка сработала на
        # сервере, а зёрен в ней не было: по артефакту нельзя было
        # отличить пять замеров от одного.
        check("исход без главной цели несёт зёрна канарейки",
              lr.get("canary_seeds") == T.CANARY_SEEDS
              and len(lr.get("canary_vals") or []) == T.CANARY_SEEDS,
              str({k: lr.get(k) for k in
                   ("canary_ic", "canary_seeds", "canary_vals")}))
        check("боевой весов не пишет",
              not any(f.startswith("weights_") for f in os.listdir(live)))

        T.MODEL_DIR, T.PRETEST = pre, True
        ok_pre = T.cycle(sd, lambda m: None, book_root=None)
        check("предпросмотр на тех же данных обучается", ok_pre)
        with open(os.path.join(pre, "manifest.json"), encoding="utf-8") as f:
            man = json.load(f)
        check("режим хеджа назван в артефакте, а не только на странице",
              man["pretest"] is True and man["hedge"] == T.HEDGE_PRETEST,
              str(man.get("hedge")))
        with open(os.path.join(pre, "picks.jsonl"), encoding="utf-8") as f:
            picks = [json.loads(x) for x in f]
        check("выбор монет есть — ради него всё и делалось",
              picks and picks[0]["long"], str(len(picks)))
        # Канарейка на малой выборке кричит от собственного шума;
        # несколько зёрен это и показывают числом.
        check("канарейка считана несколькими зёрнами",
              man["canary_seeds"] > 1 and man["canary_spread"] > 0,
              f"{man['canary_seeds']} зёрен, разброс "
              f"{man['canary_spread']}")
        check("боевой каталог не тронут предпросмотром",
              not os.path.exists(os.path.join(live, "picks.jsonl"))
              and not os.path.exists(os.path.join(live, "manifest.json")))
    finally:
        T.MODEL_DIR, T.PRETEST, T.PROBE, T.MIN_TRAIN_SECTIONS = keep
        shutil.rmtree(sd, ignore_errors=True)


def test_probe_never_touches_live_model():
    """Пробный прогон пишет в свой каталог и метит себя в артефакте.

    Владелец вправе посмотреть, как работает обучение, до того как
    накопятся сорок восемь сечений. Опасность здесь ровно одна и она
    уже случалась: коммит F2 подменил артефакт настоящего прогона
    смоуковым, потому что по содержимому они неотличимы. Поэтому
    пробный прогон меняет КАТАЛОГ, а не порог, и метка `probe` лежит в
    манифесте — каталог переименуют, а манифест поедет с весами.
    """
    import train as T

    live, probe_flag = T.MODEL_DIR, T.PROBE
    orig_argv = sys.argv
    try:
        sys.argv = ["t", "--probe"]
        seen = {}

        def fake_cycle(sum_dir, log_, **kw):
            seen["dir"] = T.MODEL_DIR
            seen["probe"] = T.PROBE
            return False

        orig_c = T.cycle
        T.cycle = fake_cycle
        try:
            T.main()
        finally:
            T.cycle = orig_c
    finally:
        sys.argv = orig_argv
        T.MODEL_DIR, T.PROBE = live, probe_flag

    check("пробный прогон уводит каталог от боевого",
          seen.get("dir") and seen["dir"] != live, str(seen.get("dir")))
    check("каталог назван отдельно, а не рядом случайно",
          str(seen.get("dir")).endswith("model_probe"), str(seen.get("dir")))
    check("флаг пробы поднят", seen.get("probe") is True)
    check("боевой каталог восстановлен", T.MODEL_DIR == live)
    # Порог не трогается: пробный прогон обходит его каталогом, а не
    # понижением. Понизить порог значило бы, что боевое обучение
    # однажды случится на восьми сечениях.
    check("боевой порог сечений не изменился",
          T.MIN_TRAIN_SECTIONS == 48, str(T.MIN_TRAIN_SECTIONS))
    check("порог пробы заметно ниже боевого",
          T.PROBE_MIN_SECTIONS < T.MIN_TRAIN_SECTIONS)


def test_novelty_measure():
    """Новизна: доля признаков вне диапазона обучения, NaN не судится."""
    import train as T
    lo = np.array([0.0, 0.0, np.nan])
    hi = np.array([1.0, 1.0, np.nan])
    check("всё внутри — ноль",
          T.novelty(np.array([0.5, 0.5, 9.9]), lo, hi) == 0.0)
    check("один из двух снаружи — половина",
          T.novelty(np.array([0.5, 2.0, 9.9]), lo, hi) == 0.5)
    check("NaN-признак не судится",
          T.novelty(np.array([np.nan, 2.0, 9.9]), lo, hi) == 1.0)
    check("судить не по чему — None, а не ноль",
          T.novelty(np.array([np.nan, np.nan, 9.9]), lo, hi) is None)
    x = np.zeros((3, 20, 2))
    x[:, :, 1] = np.nan                     # признак без записи
    elig = np.ones((3, 20), dtype=bool)
    blo, bhi = T.novelty_bounds(x, elig)
    check("пустой признак — без диапазона, живой — с диапазоном",
          np.isnan(blo[1]) and blo[0] == 0.0 == bhi[0], str((blo, bhi)))


# ---------- цикл переобучения ----------

from synth import write_summaries as _write_summaries


def test_live_ic_survives_hourly_retraining():
    """Живой IC обязан считаться и при переобучении каждый час.

    Дефект, найденный на живом предпросмотре: `eval_previous` берёт часы
    СТРОГО ПОСЛЕ обучения прежней модели, а при часовом цикле такой час
    ровно один — последний, — и форвард у него не закрыт. Цель `NaN`,
    IC пуст, файл не пишется, и так каждый раз. Панель показывала
    пустоту, неотличимую от «данных ещё мало», тогда как измерение было
    невозможно по построению — за сутки работы ноль записей.

    Здесь проверяется обе половины починки: вектор сечения сохраняется
    целиком, а через горизонт по нему считается IC — по всему сечению,
    а не по шести выбранным именам.
    """
    import numpy as np
    import shutil
    import tempfile
    import train as T

    d = tempfile.mkdtemp()
    was = T.MODEL_DIR
    T.MODEL_DIR = d
    try:
        S, H = 40, 8
        grid = [f"2026-08-04-{h:02d}" for h in range(H)]
        syms = [f"S{i}USDT" for i in range(S)]
        elig = np.ones((S, H), dtype=bool)
        rng = np.random.default_rng(7)
        y = rng.normal(size=(S, H))
        y[:, -1] = np.nan          # форвард последнего часа не закрыт
        targets = {"fwd_4h": y}

        # Сечение предпоследнего часа: предсказание совпадает с фактом,
        # значит IC обязан выйти около единицы. Точное совпадение здесь
        # уместно — проверяется проводка, а не качество модели.
        T.save_preds("gbm", grid[-2], syms, np.arange(S), y[:, -2])
        # И сечение последнего часа — его оценить ещё нечем.
        T.save_preds("gbm", grid[-1], syms, np.arange(S),
                     rng.normal(size=S))
        rows = T.score_preds(targets, elig, grid, syms, lambda m: None)
        check("закрывшееся сечение оценено, незакрытое отложено",
              len(rows) == 1 and rows[0]["hour"] == grid[-2],
              str([(r["hour"], r["median_ic"]) for r in rows]))
        check("IC посчитан по ВСЕМУ сечению, а не по выбранным именам",
              rows[0]["names"] == S and rows[0]["median_ic"] > 0.99,
              f"{rows[0].get('names')} имён, IC {rows[0].get('median_ic')}")
        check("мера помечена видом — двух разных IC в одном списке быть "
              "не должно", rows[0]["kind"] == "section",
              str(rows[0].get("kind")))
        with open(os.path.join(d, "ic_history.jsonl"),
                  encoding="utf-8") as f:
            hist = [json.loads(x) for x in f if x.strip()]
        check("замер попал в историю, а не остался в памяти",
              len(hist) == 1 and hist[0]["hour"] == grid[-2], str(hist))

        # Оценённая запись из очереди уходит, неоценённая остаётся —
        # иначе один и тот же час считался бы каждый цикл заново.
        left = [json.loads(x) for x in
                open(os.path.join(d, "preds.jsonl"), encoding="utf-8")
                if x.strip()]
        check("оценённое убрано из очереди, ждущее осталось",
              len(left) == 1 and left[0]["hour"] == grid[-1], str(left))

        # Повторный вызов не обязан дублировать замер.
        again = T.score_preds(targets, elig, grid, syms, lambda m: None)
        check("повторный проход не считает тот же час дважды",
              not again, str(again))

        # Устаревшее выбрасывается, а не копится вечно: час выпал из
        # сетки, оценить нечем, и молчать об этом нельзя.
        T.save_preds("gbm", "2026-07-01-00", syms, np.arange(S),
                     rng.normal(size=S))
        said = []
        T.score_preds(targets, elig, grid, syms, said.append)
        check("устаревший вектор выброшен и об этом сказано",
              any("выброшено" in s for s in said), str(said))
        left = [json.loads(x) for x in
                open(os.path.join(d, "preds.jsonl"), encoding="utf-8")
                if x.strip()]
        check("после выброса в очереди остался только ждущий час",
              len(left) == 1 and left[0]["hour"] == grid[-1], str(left))
    finally:
        T.MODEL_DIR = was
        shutil.rmtree(d, ignore_errors=True)


def test_live_ic_shown_as_median_not_last_hour():
    """Страница показывает медиану сечений, а не последний час.

    Замер по одному сечению шумен: ранговая корреляция сотен имён за
    один час гуляет на десятые доли. Показать последнюю запись значило
    бы выдать шум за измерение, и число прыгало бы каждый час, создавая
    впечатление, что модель то «видит», то «слепнет».

    И два вида замера не складываются в один: `section` — по
    сохранённому вектору (час на запись), прочее — прежние веса на окне
    после обучения, где медиана уже посчитана.
    """
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "b1_book"))
    import collect

    rows = [
        {"arm": "gbm", "target": "fwd_4h", "kind": "section",
         "median_ic": 0.30, "hour": "h1"},
        {"arm": "gbm", "target": "fwd_4h", "kind": "section",
         "median_ic": -0.10, "hour": "h2"},
        {"arm": "gbm", "target": "fwd_4h", "kind": "section",
         "median_ic": 0.05, "hour": "h3"},
        {"arm": "nn", "target": "fwd_4h", "kind": "window",
         "median_ic": 0.02, "sections": 20},
    ]
    out = collect.Collector.ic_summary(rows)
    sec = [r for r in out if r["kind"] == "section"]
    check("живой IC сведён в медиану, а не взят последним часом",
          len(sec) == 1 and sec[0]["median_ic"] == 0.05
          and sec[0]["sections"] == 3, str(sec))
    check("замер на окне не смешан с замером на сечениях",
          any(r["kind"] == "window" and r["median_ic"] == 0.02
              for r in out), str(out))


def test_declared_candidate_gets_a_live_book():
    """Объявленный кандидат получает ЖИВУЮ книгу, а не только реплей.

    Решение владельца (2026-09-02): «именно живая книга должна
    заводиться для отобранных кандидатов, иначе смысл тогда искать
    стратегии». Проверяется вся дорога, а не отображение правила:
    реестр испытаний → состав книг → каталог, манифест, лист сечения.

    Три утверждения, ломающиеся порознь. (1) Живая книга заводится
    ТОЛЬКО прошедшим проверки и отбор (решение владельца 2026-09-02):
    случайная контрольная рука живой книги не получает, и это не
    теряет знаменателя — обе полосы по-прежнему реплеятся одним кодом
    в суточном прогоне, где сравнение полос и живёт. (2) Гейты
    кандидата доезжают до ЛИСТА, по которому живёт сканер: правило,
    не доехавшее до листа, есть книга не того кандидата. (3) Причина
    отсутствия книги называется СЛОВАМИ — «книги ещё нет» и «книга не
    заводится по правилу» разные вещи, и первое на месте второго
    читается как «вот-вот появится».
    """
    import train as T
    import books as BK
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "factory"))
    import ledger as LGF
    import space as SPF

    d = tempfile.mkdtemp()
    was = (T.MODEL_DIR, T.LIVE_MODEL_DIR, T.FACTORY_OUT, T.EXTRAS_PATH)
    try:
        fout = os.path.join(d, "factory")
        os.makedirs(fout, exist_ok=True)
        T.MODEL_DIR = T.LIVE_MODEL_DIR = os.path.join(d, "model")
        T.FACTORY_OUT = fout
        T.EXTRAS_PATH = os.path.join(d, "books_extra.json")
        base = SPF.index_to_rule(0)
        sel = dict(base, target="fwd_4h", geom="levels", rank="sigma",
                   floor_bp=30, width=5, rr_band="lo", sizing="equal",
                   basket="no", agree="no")
        # Второй ОТОБРАННЫЙ — на нём проверяются оси согласия рук и
        # полосы отношения: раньше их нёс контрольный кандидат, а он
        # живой книги больше не получает, и проверять гейты стало бы
        # не на чем.
        agr = dict(sel, rank="raw", agree="yes", rr_band="hi", width=3)
        tmr = dict(sel, geom="timer")
        ctl = dict(sel, floor_bp=44)
        now = time.time()
        for r, lane in ((sel, "selected"), (agr, "selected"),
                        (tmr, "selected"), (ctl, "control")):
            LGF.declare(SPF.key(r), r, lane, at=now, base=fout)
        lines = []
        books = T.candidate_books(lines.append)
        keys = {b["key"] for b in books}
        check("живая книга заведена отобранному",
              SPF.key(sel) in keys, str(sorted(keys)))
        check("случайной контрольной руке живая книга НЕ заводится",
              SPF.key(ctl) not in keys, str(sorted(keys)))
        check("причина названа полосой, а не молчанием",
              any("полоса control" in x for x in lines),
              " | ".join(lines))
        # Ось «выход по времени» тоже становится книгой — но БЕЗ
        # уровней: ни стопа, ни цели у неё нет вовсе, и 5-секундный
        # сторож обязан знать об этом, иначе он закроет позицию по
        # уровню, которого правилу не объявляли.
        check("«выход по времени» тоже стал книгой",
              SPF.key(tmr) in keys, str(sorted(keys)))
        # Состав книг читается ТЕМ ЖЕ реестром, что у страниц.
        all_b, why = BK.load(T.EXTRAS_PATH)
        check("реестр принял книги кандидатов", why is None
              and {b["key"] for b in all_b} >= keys, str(why))
        # Гейт правила доезжает до листа сечения.
        e = {b["key"]: T.cand_sheet_entry(b) for b in books}
        s_e = e[SPF.key(sel)]
        check("пол входа кандидата в листе",
              s_e.get("floor_bp") == 30.0, str(s_e))
        check("полоса отношения в листе",
              s_e.get("max_rr") == 1.5 and s_e.get("min_rr") == 0.0,
              str(s_e))
        check("ширина едет местами по сторонам",
              s_e.get("per_side") == 5 and s_e.get("slots") == 10,
              str(s_e))
        c_e = e[SPF.key(agr)]
        check("согласие рук едет в лист",
              c_e.get("agree") is True and s_e.get("agree") is None,
              f"{c_e} / {s_e}")
        check("пол отношения у полосы hi", c_e.get("min_rr") == 2.0,
              str(c_e))
        # Геометрия приходит ИЗ ОДНОЙ таблицы с реплеем: у «выхода по
        # времени» уровней нет и предел возраста 24 ч, у «только
        # уровни» уровни есть и предел 72 ч. Разойдись таблицы —
        # живая книга торговала бы не то правило, которое её судит.
        t_e = e[SPF.key(tmr)]
        check("у «выхода по времени» уровней нет",
              t_e.get("no_levels") is True, str(t_e))
        check("у книги с уровнями флага нет",
              s_e.get("no_levels") is None, str(s_e))
        import candidate as CDF
        check("предел возраста тот же, что у реплея",
              (CDF.geometry(tmr)[2], CDF.geometry(sel)[2]) == (24, 72),
              str((CDF.geometry(tmr), CDF.geometry(sel))))
        # Вылетевший книгу сохраняет, но входов не берёт.
        LGF.retire(SPF.key(agr), "нетто ниже нуля", at=now + 1,
                   base=fout)
        books2 = T.candidate_books(lambda *a: None)
        check("вылетевший остался книгой",
              SPF.key(agr) in {b["key"] for b in books2},
              str([b["key"] for b in books2]))
        live = [b for b in books2 if not b.get("retired_at")]
        check("вылетевший новых входов не берёт",
              SPF.key(agr) not in {b["key"] for b in live},
              str([b["key"] for b in live]))
    finally:
        (T.MODEL_DIR, T.LIVE_MODEL_DIR, T.FACTORY_OUT,
         T.EXTRAS_PATH) = was
        shutil.rmtree(d, ignore_errors=True)


def test_a_book_dropped_from_the_composition_is_retired():
    """Книга, выпавшая из состава, отставляется, а не висит открытой.

    Состав книг есть функция реестра испытаний, и он меняется (правило
    полосы, снятие оси). Каталог при этом остаётся на диске с
    открытыми позициями, которых больше никто не судит: цикл их не
    разбирает, сторож не ведёт уровни, показ печатает «открыта»
    вечно — «отказ, неотличимый от тишины» в бумажной книге.

    Вторая половина проверки важнее первой: ОПТОВЫЙ сброс запрещён.
    Пустой состав при живых каталогах есть подпись битого реестра
    (нулевой файл, оборванная строка), а не решения, и стереть по нему
    всю запись значило бы поверить утверждению вместо содержимого.
    """
    import train as T
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "factory"))
    import ledger as LGF
    import space as SPF

    d = tempfile.mkdtemp()
    was = (T.MODEL_DIR, T.LIVE_MODEL_DIR, T.FACTORY_OUT, T.EXTRAS_PATH)
    try:
        fout = os.path.join(d, "factory")
        os.makedirs(fout, exist_ok=True)
        T.MODEL_DIR = T.LIVE_MODEL_DIR = os.path.join(d, "model")
        T.FACTORY_OUT = fout
        T.EXTRAS_PATH = os.path.join(d, "books_extra.json")
        base = SPF.index_to_rule(0)
        sel = dict(base, target="fwd_4h", geom="levels", rank="sigma",
                   floor_bp=30, width=5, rr_band="lo", sizing="equal",
                   basket="no", agree="no")
        ctl = dict(sel, floor_bp=44)
        now = time.time()
        LGF.declare(SPF.key(sel), sel, "selected", at=now, base=fout)
        LGF.declare(SPF.key(ctl), ctl, "control", at=now, base=fout)
        # Каталог книги, которой в составе больше нет (её завела
        # прежняя версия правила полосы), и в нём — живая запись.
        gone = os.path.join(d, "model_c_" + SPF.key(ctl))
        os.makedirs(gone)
        with open(os.path.join(gone, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write('{"hour": "2026-09-02-10", "arm": "gbm"}\n')
        # И пустой каталог: записи в нём нет, архивировать нечего.
        empty = os.path.join(d, "model_c_" + SPF.key(sel) + "x")
        os.makedirs(empty)
        # Каталог книги, которая В СОСТАВЕ и с записью: в первой
        # половине её не вправе тронуть состав, во второй — оптовый
        # сброс. Без неё второй половине нечего защищать.
        keep = os.path.join(d, "model_c_" + SPF.key(sel))
        os.makedirs(keep)
        with open(os.path.join(keep, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write('{"hour": "2026-09-02-10", "arm": "gbm"}\n')
        lines = []
        T.candidate_books(lines.append)
        check("брошенная книга отставлена",
              not os.path.exists(os.path.join(gone, "picks.jsonl")),
              str(sorted(os.listdir(d))))
        arch = [x for x in os.listdir(d) if ".dropped-" in x]
        check("запись уехала в архив, а не пропала",
              len(arch) == 1 and os.path.exists(
                  os.path.join(d, arch[0], "picks.jsonl")), str(arch))
        check("отставленная названа в журнале",
              any("вне состава — отставлена" in x for x in lines),
              " | ".join(lines))
        check("книга состава не тронута",
              os.path.exists(os.path.join(keep, "picks.jsonl")),
              str(sorted(os.listdir(d))))
        check("пустой каталог не отставлен и посчитан",
              os.path.isdir(empty)
              and any("без записи" in x for x in lines),
              " | ".join(lines))
        # Оптовый сброс: состав пуст — каталоги остаются, причина
        # названа. Реестр «ломается» так, как ломается на самом деле:
        # файл на месте, читается, но записей в нём нет.
        with open(LGF.path(fout), "w", encoding="utf-8") as f:
            f.write("")
        lines2 = []
        T.candidate_books(lines2.append)
        check("пустой состав каталоги НЕ трогает",
              os.path.exists(os.path.join(keep, "picks.jsonl")),
              str(sorted(os.listdir(d))))
        check("оптовый сброс назван словами",
              any("оптовый сброс" in x for x in lines2), " | ".join(lines2))
    finally:
        (T.MODEL_DIR, T.LIVE_MODEL_DIR, T.FACTORY_OUT,
         T.EXTRAS_PATH) = was
        shutil.rmtree(d, ignore_errors=True)


def test_a_strategy_keeps_its_own_deposit():
    """Депозит стратегии — 1000 $ на руку, и счёт строится на нём.

    Решение владельца (2026-09-02): каждой стратегии автономной
    системы по умолчанию назначается 1000 $, и проценты с долларами
    считаются от него. Книги ядра владелец назначил на 3000 отдельным
    решением, и подтягивать одно за другим нельзя — забор менялся бы
    молча.

    Проверка двусторонняя и по ДОРОГЕ, а не по константе: манифест без
    поля обязан дать прежние числа бит в бит, манифест кандидата —
    свои. Число берётся из ЗАПИСИ книги: два места, решающих капитал,
    разошлись бы так же, как расходился каждый второй список здесь.
    """
    import train as T
    import trades as TR

    d = tempfile.mkdtemp()
    try:
        hour = "2026-09-02-10"
        ms = 1788400000.0
        got = {}
        for name, man in (("core", {"situational": True, "slots": 6}),
                          ("cand", {"situational": True, "slots": 6,
                                    "start_balance":
                                        TR.CAND_START_BALANCE})):
            mdir = os.path.join(d, name)
            os.makedirs(mdir, exist_ok=True)
            with open(os.path.join(mdir, "manifest.json"), "w",
                      encoding="utf-8") as f:
                json.dump(man, f)
            with open(os.path.join(mdir, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(json.dumps({
                    "arm": "gbm", "hour": hour, "at_ts": ms,
                    "long": [{"sym": "LUSDT", "px": 1.0, "mae": -120.0,
                              "mfe": 60.0, "at_ts": ms}],
                    "short": []}, ensure_ascii=False) + "\n")
            # Сделка обязана ЗАКРЫТЬСЯ: деньги считаются от размера,
            # а размер — от депозита, и на открытой позиции разница
            # депозитов в файл счёта не попадает вовсе.
            with open(os.path.join(mdir, "review.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(json.dumps({
                    "arm": "gbm", "hour": hour, "cost_bp": 11.0,
                    "rows": [{"sym": "LUSDT", "side": "long",
                              "expected": 100.0, "got": 100.0,
                              "net": 89.0, "exit_hour": hour,
                              "exit_ts": ms + 3600}]},
                    ensure_ascii=False) + "\n")
            T.rebuild_accounts(mdir, None, slots=6)
            with open(os.path.join(mdir, "account_gbm.json"),
                      encoding="utf-8") as f:
                got[name] = json.load(f)
        check("книга ядра осталась на своём депозите",
              got["core"]["start"] == TR.START_BALANCE,
              str(got["core"]["start"]))
        check("стратегия считается от 1000 $",
              got["cand"]["start"] == 1000.0, str(got["cand"]["start"]))
        # Деньги обязаны отмасштабироваться ВТРОЕ: размер позиции есть
        # доля капитала, и не доедь депозит до кассы — числа совпали
        # бы, а поле в файле всё равно печаталось бы новое.
        won = {k: round(v["balance"] - v["start"], 6)
               for k, v in got.items()}
        check("деньги считаны от депозита книги",
              won["core"] and won["cand"]
              and abs(won["core"] / won["cand"]
                      - TR.START_BALANCE / 1000.0) < 1e-6,
              str(won))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_candidate_books_are_not_written_by_a_sandbox_run():
    """Песочный прогон боевой состав книг НЕ переписывает.

    `MODEL_DIR` подменяют демо-прогон, песочный контур и каждый тест, а
    файл состава лежит рядом с реестром книг — один на все прогоны.
    Защита сравнением с боевым каталогом, запомненным на импорте:
    тест, который о ней не знает, тоже защищён.
    """
    import train as T

    d = tempfile.mkdtemp()
    was = (T.MODEL_DIR, T.EXTRAS_PATH)
    try:
        T.MODEL_DIR = os.path.join(d, "model_demo")
        T.EXTRAS_PATH = os.path.join(d, "books_extra.json")
        books = T.candidate_books(lambda *a: None)
        check("песочный прогон книг не завёл", books == [], str(books))
        check("файла состава он не написал",
              not os.path.exists(T.EXTRAS_PATH))
    finally:
        T.MODEL_DIR, T.EXTRAS_PATH = was
        shutil.rmtree(d, ignore_errors=True)


def test_train_cycle_end_to_end():
    import train as T

    orig_fit = T.gbm.fit
    orig_nn = T.nn.fit
    T.gbm.fit = (lambda x, y, seed, **kw:
                 orig_fit(x, y, seed, n_trees=25, **kw))
    T.nn.fit = (lambda x, y, seed, **kw:
                orig_nn(x, y, seed, epochs=4, **kw))
    T.ARMS = (("gbm", T.gbm.fit), ("nn", T.nn.fit))
    # Тест про ОБУЧЕНИЕ, поэтому каденцию он объявляет своей: два цикла
    # подряд обязаны обучиться оба, иначе оконный замер прежних весов
    # (`eval_previous`) не считается вовсе. Каденция по умолчанию —
    # предмет отдельного теста.
    was_every = T.TRAIN_EVERY_H
    was_flag = T.TRAIN_WAIT_FLAG
    T.TRAIN_EVERY_H = 0
    try:
        d = tempfile.mkdtemp()
        sd = os.path.join(d, "summary")
        _write_summaries(sd, D=260)
        T.MODEL_DIR = os.path.join(d, "model")
        # Флаг обучения — в свой каталог: первый цикл идёт БЕЗ раннего
        # шага книг, гейт памяти не зовётся, и до 30.12 такое обучение
        # флага не поднимало — деплой счёл бы его простоем.
        T.TRAIN_WAIT_FLAG = os.path.join(d, "train_wait.flag")
        ok = T.cycle(sd, lambda m: None, book_root=None)
        check("цикл прошёл", ok)
        flag_rows = (open(T.TRAIN_WAIT_FLAG).read().split()
                     if os.path.exists(T.TRAIN_WAIT_FLAG) else [])
        check("обучение без раннего шага книг поднимает флаг со своим pid",
              flag_rows[:1] == [str(os.getpid())], str(flag_rows[:1]))
        man = json.load(open(os.path.join(T.MODEL_DIR, "manifest.json")))
        check("манифест с версией и границей обучения",
              man["version"] == T.MODEL_VERSION
              and man["trained_upto"].startswith("2026-08-1"),
              str(man.get("trained_upto")))
        # Запаздывание входа обязано быть РАЗЛОЖЕНО: владелец увидел
        # шесть минут между закрытием часа и выбором, а лечится
        # каждый шаг по-своему. Общее время цикла прежде не включало
        # даже работу с книгами — то есть описывало не то, что ждут.
        st = man.get("steps_sec") or {}
        check("манифест несёт секунды по шагам цикла",
              set(st) == {"сведение часа", "матрица", "оценка",
                          "канарейка", "обучение", "книги"},
              str(sorted(st)))
        check("шаги в сумме дают время цикла",
              abs(sum(st.values()) - man["cycle_sec"]) < 1.0,
              f"{sum(st.values())} против {man['cycle_sec']}")
        check("записано, насколько поздно цикл проснулся",
              0 <= man["woke_after_hour_sec"] < 3600,
              str(man.get("woke_after_hour_sec")))
        # Те же секунды по шагам — в ЖУРНАЛ обучений: манифест хранит
        # только текущий час, и ряда «куда уходило время» задним числом
        # взять неоткуда. Без него на вопрос «чем чинить переполнение
        # цикла» отвечать нечем, кроме снимка одного часа.
        lg = [json.loads(x) for x in open(
            os.path.join(T.MODEL_DIR, "train_log.jsonl"),
            encoding="utf-8") if x.strip()]
        check("журнал обучений несёт секунды по шагам",
              lg and (lg[-1].get("steps_sec") or {}).keys() == st.keys(),
              str(lg[-1].get("steps_sec") if lg else None))
        check("шаги журнала совпадают с манифестом числом",
              lg and lg[-1]["steps_sec"] == st,
              str(lg[-1].get("steps_sec") if lg else None))
        check("веса всех целей обеих рук на месте",
              all(os.path.exists(os.path.join(
                  T.MODEL_DIR, f"weights_{a}_{t}.pkl"))
                  for a, _ in T.ARMS for t in T.TARGETS))
        check("канарейка не кричит",
              man["canary_ic"] is not None
              and abs(man["canary_ic"]) < T.CANARY_STOP,
              str(man["canary_ic"]))

        # Второй цикл: дописываем сутки и ждём живой вневыборочный IC —
        # прежняя модель обязана поймать заложенный сигнал на часах,
        # которых не видела.
        _write_summaries(sd, D=300)   # те же зерно и старт: +40 час.
        ok2 = T.cycle(sd, lambda m: None, book_root=None)
        check("второй цикл прошёл", ok2)
        # Цикл ОБЯЗАН сохранять вектор сечения — без этого живой IC при
        # часовом переобучении не считается вовсе. Проверять сами
        # функции недостаточно: отрицательный контроль показал, что
        # снятие вызова из цикла не роняло ни одного теста.
        pr = [json.loads(x) for x in
              open(os.path.join(T.MODEL_DIR, "preds.jsonl"),
                   encoding="utf-8") if x.strip()]
        check("цикл сохранил вектор сечения по каждой руке",
              {r["arm"] for r in pr} == {"gbm", "nn"}, str(len(pr)))
        check("сохранён ВЕСЬ вектор, а не шесть выбранных имён",
              all(len(r["pred"]) == len(r["syms"]) > 6 for r in pr),
              str([len(r["pred"]) for r in pr]))
        # И замер по сохранённому обязан доехать до истории: у второго
        # цикла форвард первых сечений уже закрыт.
        hist = [json.loads(x) for x in
                open(os.path.join(T.MODEL_DIR, "ic_history.jsonl"))]
        sec = [h for h in hist if h.get("kind") == "section"]
        check("живой IC по сохранённым векторам попал в историю",
              sec and {h["arm"] for h in sec} == {"gbm", "nn"},
              str(len(sec)))
        # Оконный замер, а не посекционный: с книгами турнира темпов
        # сечения пишутся и по fwd_1h, но одно сечение — шум, а сигнал
        # проверяется на 39 сечениях окна.
        f1 = [h for h in hist if h["target"] == "fwd_1h"
              and h.get("kind") != "section"]
        check("живой IC записан по обеим рукам",
              len(f1) == 2 and {h["arm"] for h in f1} == {"gbm", "nn"},
              str(f1))
        check(f"заложенный сигнал пойман вне выборки обеими "
              f"(деревья {f1[0]['median_ic']:+.2f}, "
              f"сеть {f1[1]['median_ic']:+.2f})",
              all(h["median_ic"] > 0.1 for h in f1), str(f1))
        th = [json.loads(x)["text"] for x in
              open(os.path.join(T.MODEL_DIR, "thoughts.jsonl"))]
        check("мысли записаны и говорят о сбываемости",
              any("проверил вчерашние прогнозы" in t for t in th)
              and any("если бы торговал сейчас" in t for t in th),
              str(th[-3:]))
        # Книги турнира темпов: свой каталог, свой горизонт в манифесте
        # и готовность СВОЕЙ цели числом — пустая книга без причины
        # неотличима от сломанной. Часовой книги нет: удалена решением
        # владельца, её каталог не пишется вовсе.
        check("удалённая часовая книга не ведётся",
              not os.path.exists(T.MODEL_DIR + "_h1"),
              "каталог model_h1 создан")
        for hh in (24,):
            bman = json.load(open(os.path.join(
                T.MODEL_DIR + f"_h{hh}", "manifest.json")))
            check(f"книга {hh} ч: манифест несёт горизонт и цель",
                  bman["horizon_h"] == hh
                  and bman["target"] == f"fwd_{hh}h"
                  and bman["target_need"] == T.MIN_TARGET_ROWS
                  and isinstance(bman["target_rows"], int),
                  str({k: bman.get(k) for k in
                       ("horizon_h", "target", "target_rows")}))
        picks = [json.loads(x) for x in
                 open(os.path.join(T.MODEL_DIR, "picks.jsonl"))]
        check("выборы обеих рук записаны с часом и ожиданием",
              len(picks) == 4 and {p["arm"] for p in picks} ==
              {"gbm", "nn"} and "fwd" in picks[0]["long"][0],
              str(picks[0])[:100])
        # Номер обучения — просьба владельца: каждая запись выбора несёт
        # номер ВЕСОВ, которыми посчитана. С правкой порядка цикла
        # (книги ДО обучения — по SCRTUSDT) второй цикл выбирает
        # ранними книгами на весах №1, а обучение №2 идёт после: его
        # номер понесут выборы СЛЕДУЮЩЕГО часа. Сами числа, не
        # свойство «растёт».
        man2 = json.load(open(os.path.join(T.MODEL_DIR,
                                           "manifest.json")))
        check("номер обучения второго цикла равен 2",
              man2.get("train_seq") == 2, str(man2.get("train_seq")))
        check("записи выбора несут номер весов, которыми посчитаны",
              [p.get("train_seq") for p in picks] == [1, 1, 1, 1],
              str([p.get("train_seq") for p in picks]))
        import pickle as _pk
        blob = _pk.load(open(os.path.join(
            T.MODEL_DIR, "weights_gbm_fwd_1h.pkl"), "rb"))
        check("веса несут номер обучения",
              blob.get("train_seq") == 2, str(blob.get("train_seq")))
        # Объяснение «почему эта монета»: место в сечении и вклад
        # признаков — у каждой ноги выбора. Вклад может быть пуст
        # (все мельче порога), но место обязано быть всегда.
        legs = [q for p in picks for sd_ in ("long", "short")
                for q in p[sd_]]
        check("каждая нога несёт место в сечении",
              all(q.get("rank") and q.get("of") for q in legs),
              str(legs[0])[:120])
        check("вклад признаков доехал хотя бы до части ног",
              any(q.get("why") for q in legs),
              str([q.get("why") for q in legs[:4]]))
        why0 = next(q["why"] for q in legs if q.get("why"))
        check("вклад назван именем признака и величиной",
              isinstance(why0[0][0], str)
              and isinstance(why0[0][1], float), str(why0))
        # Вид ситуации: семейство признаков с долей. Формат [[ключ,
        # доля], …], доли в (0, 1] и убывают.
        su0 = next((q["setup"] for q in legs if q.get("setup")), None)
        check("вид ситуации доехал до записи выбора",
              su0 is not None and 0 < su0[0][1] <= 1.0, str(su0))
        # КАЖДЫЙ живой признак обязан иметь семейство: «прочее» — это
        # признак, добавленный без строчки в карте, и новый признак
        # молча размывал бы вид ситуации. Список берётся из весов —
        # то есть ровно тот, на котором модель училась.
        feats = blob["features"]
        orphan = [n for n in feats if T.FB.family(n) == "other"]
        check(f"все {len(feats)} признаков расписаны по семействам",
              not orphan, str(orphan))
        rev = [json.loads(x) for x in
               open(os.path.join(T.MODEL_DIR, "review.jsonl"))]
        check("прошлые выборы обеих рук разобраны фактом",
              len(rev) == 2 and {r["arm"] for r in rev} == {"gbm", "nn"}
              and all("got" in x for r in rev for x in r["rows"]),
              str(rev)[:120])
        # Счёт — один капитал: история ведётся ПО СДЕЛКАМ, а не по
        # часам, и баланс есть старт плюс сумма их результатов. Прежняя
        # модель складывала часы, каждый на полный капитал, и давала
        # четырёхкратную экспозицию при горизонте в четыре часа.
        import trades as TR
        for arm in ("gbm", "nn"):
            acc = json.load(open(os.path.join(
                T.MODEL_DIR, f"account_{arm}.json")))
            got = sum(h["pnl"] for h in acc["history"])
            check(f"счёт {arm} исполнен: старт из ядра, издержки "
                  "учтены",
                  acc["start"] == TR.START_BALANCE
                  and acc["leverage"] == 1.0
                  and len(acc["history"]) == 6
                  and abs(acc["balance"] - TR.START_BALANCE - got) < 0.05
                  and acc["balance"] != TR.START_BALANCE,
                  str(acc)[:200])
        check("счёт попал в мысли",
              any(t.startswith("[деревья] счёт:") or
                  t.startswith("[сеть] счёт:") for t in th), str(th[:3]))
        check("разбор попал в мысли обеих рук",
              any("разбор прошлых выборов" in t and "[деревья]" in t
                  for t in th)
              and any("[сеть]" in t for t in th), str(th[:2]))
        man2 = json.load(open(os.path.join(T.MODEL_DIR,
                                           "manifest.json")))
        nb = man2.get("novelty_bounds") or {}
        check("границы новизны в манифесте по каждому признаку",
              len(nb) > 40 and man2.get("novelty_pct") == [0.5, 99.5]
              and all(len(v) == 2 for v in nb.values()),
              f"признаков с границами: {len(nb)}")
        odds = [p.get("odd") for pk in picks
                for p in pk["long"] + pk["short"]]
        check("каждый выбор помечен новизной 0…1",
              all(o is not None and 0.0 <= o <= 1.0 for o in odds),
              str(odds[:6]))
        check("новизна доехала из выбора в разбор",
              all("odd" in x for r in rev for x in r["rows"]),
              str(rev[0]["rows"][:2]))
        check("новизна названа в мыслях как замер, не правило",
              any("новизна выбора" in t for t in th), str(th[-2:]))
    finally:
        T.TRAIN_EVERY_H = was_every
        T.TRAIN_WAIT_FLAG = was_flag
        T.gbm.fit = orig_fit
        T.nn.fit = orig_nn
        T.ARMS = (("gbm", T.gbm.fit), ("nn", T.nn.fit))


def test_flat_name_never_reaches_the_scanner_sheet():
    """Плоское имя не доезжает до ЛИСТА сканера, а не только до rows_m.

    Ситуационная книга берёт сечение своим путём (`rows_sit`): решение
    владельца 2026-08-13 позволило ей торговать не-крипто, и фильтр
    книг со сроком её не касается. Стейбл — не календарь чужой биржи, а
    отсутствие хода, и отсекается он у ОБЕИХ. Дорога проверяется
    сквозным циклом: правило, доехавшее до одного списка и не доехавшее
    до другого, снаружи неотличимо от работающего.
    """
    import shutil
    import train as T
    from research.common import flat_filter as FF

    orig_fit, orig_nn = T.gbm.fit, T.nn.fit
    T.gbm.fit = (lambda x, y, seed, **kw:
                 orig_fit(x, y, seed, n_trees=25, **kw))
    T.nn.fit = (lambda x, y, seed, **kw:
                orig_nn(x, y, seed, epochs=4, **kw))
    T.ARMS = (("gbm", T.gbm.fit), ("nn", T.nn.fit))
    d = tempfile.mkdtemp()
    was_dir = T.MODEL_DIR          # каталог модели ОБЯЗАН вернуться:
    try:                           # соседний тест сверяет его с BF
        sd = os.path.join(d, "summary")
        _write_summaries(sd, D=260)
        # S00 переписывается стейблом: цена почти стоит, суточный ход
        # единицы б.п. Ряд не замораживается вовсе (нулевая дисперсия
        # ушла бы из сечения по другой причине, и проверка стала бы
        # пустой) — он ходит, но мельче круга издержек.
        flat_sym = "S00USDT"
        fd = os.path.join(sd, flat_sym)
        for fn in sorted(os.listdir(fd)):
            path = os.path.join(fd, fn)
            out = []
            for k, line in enumerate(open(path, encoding="utf-8")):
                r = json.loads(line)
                px = 1.0 + 0.000004 * ((k % 5) - 2)
                r["mid_close"] = round(px, 9)
                r["mid_high"] = round(px * 1.00002, 9)
                r["mid_low"] = round(px * 0.99998, 9)
                out.append(json.dumps(r, ensure_ascii=False))
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(out) + "\n")
        flat = FF.flat_names(summary=sd)
        check("мера назвала плоским именно переписанное имя",
              flat == {flat_sym}, str(sorted(flat)))
        T.MODEL_DIR = os.path.join(d, "model")
        check("цикл с плоским именем прошёл",
              T.cycle(sd, lambda m: None, book_root=None))
        sheet = json.load(open(os.path.join(
            T.MODEL_DIR + "_sit", "scan_sheet.json")))
        names = {r.get("sym")
                 for rows in (sheet.get("arms") or {}).values()
                 for r in rows}
        check("плоское имя не доехало до листа сканера",
              flat_sym not in names, str(sorted(names)[:8]))
        check("остальные имена в листе остались",
              len(names) > 10, str(len(names)))
    finally:
        shutil.rmtree(d, ignore_errors=True)
        T.MODEL_DIR = was_dir
        T.gbm.fit, T.nn.fit = orig_fit, orig_nn
        T.ARMS = (("gbm", T.gbm.fit), ("nn", T.nn.fit))


def test_low_rr_book_is_declared_with_a_ceiling():
    """Книга низкого RR объявлена листом и манифестом (владелец, 2026-08-22).

    Лист сечения — единственный источник состава книг для сканера:
    четвёртая книга обязана лежать в нём с потолком отношения и своими
    местами. Манифест книги несёт потолок и нулевой пол; у торгуемой
    книги потолка НЕТ — иначе правило расползлось бы на неё молча.
    """
    import train as T

    orig_fit = T.gbm.fit
    orig_nn = T.nn.fit
    T.gbm.fit = (lambda x, y, seed, **kw:
                 orig_fit(x, y, seed, n_trees=25, **kw))
    T.nn.fit = (lambda x, y, seed, **kw:
                orig_nn(x, y, seed, epochs=4, **kw))
    T.ARMS = (("gbm", T.gbm.fit), ("nn", T.nn.fit))
    try:
        d = tempfile.mkdtemp()
        sd = os.path.join(d, "summary")
        _write_summaries(sd, D=260)
        T.MODEL_DIR = os.path.join(d, "model")
        check("цикл прошёл", T.cycle(sd, lambda m: None, book_root=None))
        sheet = json.load(open(os.path.join(
            T.MODEL_DIR + "_sit", "scan_sheet.json")))
        lo = [b for b in sheet.get("books") or []
              if (b.get("dir") or "").endswith("_lo")]
        check("лист несёт книгу низкого RR с потолком и местами",
              len(lo) == 1 and lo[0].get("max_rr") == T.SIT_LO_MAX_RR
              and lo[0].get("slots") == T.SIT_LO_SLOTS
              and lo[0].get("min_rr") == 0.0, str(lo))
        others = [b for b in sheet.get("books") or []
                  if not (b.get("dir") or "").endswith("_lo")]
        check("у остальных книг листа потолка нет",
              all("max_rr" not in b for b in others), str(others))
        man = json.load(open(os.path.join(
            T.MODEL_DIR + "_sit_lo", "manifest.json")))
        check("манифест книги низкого RR: потолок, нулевой пол, места",
              man.get("max_rr") == T.SIT_LO_MAX_RR
              and man.get("min_rr") == 0.0
              and man.get("slots") == T.SIT_LO_SLOTS
              and man.get("situational") is True,
              str({k: man.get(k) for k in
                   ("max_rr", "min_rr", "slots")}))
        sman = json.load(open(os.path.join(
            T.MODEL_DIR + "_sit", "manifest.json")))
        check("у торгуемой книги потолка в манифесте нет",
              "max_rr" not in sman, str(sman.get("max_rr")))
    finally:
        T.gbm.fit = orig_fit
        T.nn.fit = orig_nn
        T.ARMS = (("gbm", T.gbm.fit), ("nn", T.nn.fit))


def test_books_run_before_training_on_prev_weights():
    """Книги идут ДО обучения, на весах прошлого часа (правка SCRTUSDT).

    Три утверждения. Выборы и разборы не заложники обучения: цикл со
    сломанным обучением всё равно записывает выборы нового часа — на
    весах прошлого цикла и с ЕГО номером. Отрицательный контроль: с
    выключенным загрузчиком прошлых весов тот же сломанный цикл не
    пишет ничего — выборы спасает именно ранний шаг, а не случайность.
    И гейт совместимости: блоб с чужим списком признаков выключает
    ранний путь, книги идут после обучения и несут свежий номер.
    """
    import pickle as _pk

    import train as T

    orig_fit = T.gbm.fit
    orig_nn = T.nn.fit
    orig_load = T.load_prev_models
    T.gbm.fit = (lambda x, y, seed, **kw:
                 orig_fit(x, y, seed, n_trees=25, **kw))
    T.nn.fit = (lambda x, y, seed, **kw:
                orig_nn(x, y, seed, epochs=4, **kw))
    T.ARMS = (("gbm", T.gbm.fit), ("nn", T.nn.fit))
    try:
        d = tempfile.mkdtemp()
        sd = os.path.join(d, "summary")
        _write_summaries(sd, D=260)
        T.MODEL_DIR = os.path.join(d, "model")
        check("подготовительный цикл прошёл",
              T.cycle(sd, lambda m: None, book_root=None))
        pf = os.path.join(T.MODEL_DIR, "picks.jsonl")
        n1 = sum(1 for _ in open(pf, encoding="utf-8"))

        def boom(*a, **kw):
            raise RuntimeError("обучение сломано нарочно")
        T.ARMS = (("gbm", boom), ("nn", boom))
        _write_summaries(sd, D=300)
        try:
            ok = T.cycle(sd, lambda m: None, book_root=None)
        except RuntimeError:
            ok = False
        check("цикл со сломанным обучением не отчитался успехом",
              not ok)
        picks = [json.loads(x) for x in open(pf, encoding="utf-8")]
        check("выборы нового часа записаны ДО обучения",
              len(picks) == n1 + 2, f"{len(picks)} при прежних {n1}")
        check("ранние выборы несут номер прошлых весов",
              all(p.get("train_seq") == 1 for p in picks[n1:]),
              str([p.get("train_seq") for p in picks[n1:]]))

        # Отрицательный контроль: без загрузчика прошлых весов тот же
        # сломанный цикл не записывает ни одного выбора.
        T.load_prev_models = lambda names: (None, 0, None)
        _write_summaries(sd, D=320)
        try:
            T.cycle(sd, lambda m: None, book_root=None)
        except RuntimeError:
            pass
        n3 = sum(1 for _ in open(pf, encoding="utf-8"))
        check("контроль: без прошлых весов сломанный цикл выборов "
              "не пишет", n3 == n1 + 2, f"{n3} против {n1 + 2}")
        T.load_prev_models = orig_load

        # Гейт совместимости: блоб с чужим списком признаков выключает
        # ранний путь целиком; обучение чинит веса, книги идут после
        # него запасным путём и несут СВЕЖИЙ номер.
        T.ARMS = (("gbm", T.gbm.fit), ("nn", T.nn.fit))
        wp = os.path.join(T.MODEL_DIR, "weights_gbm_fwd_4h.pkl")
        with open(wp, "rb") as f:
            blob = _pk.load(f)
        blob["features"] = list(blob["features"]) + ["fake_feature"]
        with open(wp, "wb") as f:
            _pk.dump(blob, f)
        check("цикл с негодным блобом прошёл запасным путём",
              T.cycle(sd, lambda m: None, book_root=None))
        picks = [json.loads(x) for x in open(pf, encoding="utf-8")]
        check("запасной путь: выборы несут номер свежего обучения",
              len(picks) == n1 + 4
              and all(p.get("train_seq") == 2 for p in picks[n1 + 2:]),
              str([p.get("train_seq") for p in picks[n1 + 2:]]))
    finally:
        T.gbm.fit = orig_fit
        T.nn.fit = orig_nn
        T.ARMS = (("gbm", T.gbm.fit), ("nn", T.nn.fit))
        T.load_prev_models = orig_load


def test_nn_zpack_bit_for_bit():
    """Вход сети без лишних копий равен прежней формуле бит в бит.

    Эталон — прежняя запись дословно: склейка разности и флагов. Данные
    с пропусками, с колонкой целиком из NaN и с нулевым разбросом —
    ветки `med`/`sd` обязаны пройти те же, что в `fit`.
    """
    import nn as N

    r = np.random.default_rng(11)
    x = r.normal(0, 3, (5000, 7))
    x[r.random(x.shape) < 0.2] = np.nan
    x[:, 3] = np.nan                       # признак без записи
    x[:, 5] = 2.5                          # нулевой разброс
    with np.errstate(all="ignore"):
        med = np.nanmedian(x, axis=0)
    med = np.where(np.isfinite(med), med, 0.0)
    miss = ~np.isfinite(x)
    xi = np.where(miss, med[None, :], x)
    mu, sd = xi.mean(axis=0), xi.std(axis=0)
    sd[sd == 0] = 1.0
    ref = np.hstack([(xi - mu) / sd, miss.astype(np.float64)])
    got = N.zpack(xi, miss, mu, sd)
    check("вход сети бит в бит с прежней формулой",
          got.shape == ref.shape and np.array_equal(got, ref),
          f"расходятся {int((got != ref).sum()) if got.shape == ref.shape else 'формой'}")
    check("исходная матрица не тронута", np.array_equal(
        np.where(miss, med[None, :], x), xi))
    # Та же сеть на тех же данных: предсказание бит в бит с обучением
    # по прежнему пути (эталон — вызов через прежнюю формулу).
    y = 1.5 * np.nan_to_num(x[:, 0]) + r.normal(0, 0.3, len(x))
    m = N.fit(x[:4000], y[:4000], seed=5, epochs=3)
    p1 = m.predict(x[4000:])
    z_ref = np.hstack([(np.where(~np.isfinite(x[4000:]), m.med[None, :],
                                 x[4000:]) - m.mu) / m.sd,
                       (~np.isfinite(x[4000:])).astype(np.float64)])
    check("подготовка предсказания бит в бит",
          np.array_equal(m._prep(x[4000:]), z_ref))
    check("предсказание детерминировано", np.array_equal(
        p1, N.fit(x[:4000], y[:4000], seed=5, epochs=3).predict(x[4000:])))


def test_nn_learns_and_sees_missing():
    """Сеть учится и видит пропуск флагом, а не затиркой."""
    import nn as N

    r = np.random.default_rng(4)
    n = 6000
    x = r.normal(0, 1, (n, 5))
    miss = r.random(n) < 0.3
    x[miss, 2] = np.nan
    y = 1.5 * x[:, 0] + np.where(miss, 2.0, -1.0) + r.normal(0, 0.3, n)
    m = N.fit(x[:4500], y[:4500], seed=1, epochs=20)
    p = m.predict(x[4500:])
    c = np.corrcoef(p, y[4500:])[0, 1]
    check(f"сеть учит сигнал вне выборки (корр. {c:.2f})", c > 0.8, str(c))
    gap = p[miss[4500:]].mean() - p[~miss[4500:]].mean()
    # Настоящий зазор 3.0; сети с четырьмя эпохами хватает поймать
    # направление и величину порядка — тест проверяет «флаг работает»,
    # а не «сеть сошлась до конца».
    check(f"пропуск различён флагом (зазор {gap:.1f})", gap > 1.0,
          str(gap))
    p2 = N.fit(x[:4500], y[:4500], seed=1, epochs=20).predict(x[4500:])
    check("одно зерно — бит в бит", np.array_equal(p, p2))
    # Квантильная потеря у сети — то же требование, что у бустинга:
    # уровень с объявленной долей захода. Умолчание обязано остаться
    # прежним бит в бит.
    yq = r.normal(0, 1, n) * np.where(x[:, 0] > 0, 4.0, 1.0)
    mq = N.fit(x, yq, seed=2, epochs=20, tau=0.2)
    share = float(np.mean(yq < mq.predict(x)))
    check(f"сеть: квантиль держит долю ({share:.3f})",
          0.13 < share < 0.28, str(share))
    a = N.fit(x[:2000], y[:2000], seed=3, epochs=4).predict(x[:200])
    b = N.fit(x[:2000], y[:2000], seed=3, epochs=4,
              tau=None).predict(x[:200])
    check("сеть: умолчание — прежняя потеря бит в бит",
          np.array_equal(a, b))
    # Вклад признаков у сети: заложенный драйвер обязан получать
    # наибольший |вклад|. Тождества здесь нет по построению (мера —
    # замена медианой, взаимодействия не раскладываются), и тест его
    # честно НЕ требует.
    # Мера у сети грубая (замена медианой), и шумовым признакам она
    # честно приписывает ненулевую чувствительность — сеть нелинейна.
    # Требовать нуля у шума значило бы требовать от меры того, чем она
    # не является; требуется другое: главный драйвер держит НАИБОЛЬШИЙ
    # вклад с запасом от любого шумового признака.
    mq2 = N.fit(x, y, seed=5, epochs=20)
    cb = mq2.contrib(x[:300])
    tot = np.abs(cb).sum(axis=0)
    noise = max(tot[1], tot[3], tot[4])
    check(f"сеть: драйвер впереди шума с запасом (×{tot[0]/noise:.1f})",
          tot[0] > 2 * noise and tot[0] == tot.max(),
          str(tot.round(1)))


def test_think_words():
    """Мысли — чистая функция от чисел; слова обязаны следовать за
    числами, а не украшать их."""
    import train as T

    man = {"importance": {"fwd_4h": {"imb_0.001": 0.3, "eat_bid": 0.2,
                                     "beta": 0.1}},
           "canary_ic": 0.004, "sections": 100, "symbols": 540}
    prev = {"importance": {"fwd_4h": {"imb_0.001": 0.1, "eat_bid": 0.25,
                                      "beta": 0.1}}}
    ic = [{"target": "fwd_4h", "median_ic": 0.032, "sections": 24}]
    picks = {"long": [{"sym": "HYPEUSDT", "fwd": 35.2, "mae": -52.1}],
             "short": [{"sym": "DOGEUSDT", "fwd": -21.0, "mae": -30.0}]}
    text = "\n".join(T.think(prev, man, ic, picks))
    check("сбываемость названа по порогу IC",
          "заметно лучше случайного" in text and "+0.032" in text, text)
    check("важности переведены в трейдерские слова",
          "перекос глубины стакана" in text, text)
    check("сдвиг доверия назван с числами",
          "больше доверять" in text and "+0.20" in text, text)
    # Единица показа — процент движения цены: 35 б.п. = +0.35 %,
    # −52 б.п. = −0.52 %.
    check("выбор назван с ожиданием и путём против",
          "HYPE (жду +0.35 %" in text and "до -0.52 %" in text, text)
    first = "\n".join(T.think(None, man, [], None))
    check("первое обучение названо первым",
          first.startswith("первое обучение"), first[:60])


def test_load_matrices_grid_is_continuous():
    import train as T

    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "AAA"))
    rows = [{"hour": "2026-08-01-00", "mid_close": 1.0, "n_snap": 3600},
            {"hour": "2026-08-01-05", "mid_close": 2.0, "n_snap": 3600}]
    with open(os.path.join(d, "AAA", "2026-08-01.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    mats, syms, grid = T.load_matrices(d)
    check("сетка часов непрерывна (дыра — колонка NaN)",
          len(grid) == 6 and np.isnan(mats["mid_close"][0, 2]),
          str(grid))
    check("края на месте", mats["mid_close"][0, 0] == 1.0
          and mats["mid_close"][0, 5] == 2.0)


def _load_matrices_reference(sum_dir):
    """Прежний `load_matrices` (до 28.09) — эталон для сверки бит в бит.

    Копия намеренно: правило «строки в памяти целиком» и есть то, от
    чего уходим, и сверять новый вариант можно только с ним.
    """
    import train as T
    rows_by_sym = {}
    hours = set()
    fields_seen = set()
    for sym in sorted(os.listdir(sum_dir)):
        rr = []
        sdir = os.path.join(sum_dir, sym)
        for fn in sorted(os.listdir(sdir)):
            if not fn.endswith(".jsonl"):
                continue
            with open(os.path.join(sdir, fn), encoding="utf-8") as f:
                for line in f:
                    try:
                        r = json.loads(line)
                        rr.append(r)
                        hours.add(r["hour"])
                        fields_seen.update(r)
                    except (ValueError, KeyError):
                        continue
        if rr:
            rows_by_sym[sym] = rr
    if not rows_by_sym:
        return None, [], []
    h0, h1 = min(hours), max(hours)
    grid = []
    t = datetime.strptime(h0, "%Y-%m-%d-%H").replace(tzinfo=timezone.utc)
    end = datetime.strptime(h1, "%Y-%m-%d-%H").replace(tzinfo=timezone.utc)
    while t <= end:
        grid.append(t.strftime("%Y-%m-%d-%H"))
        t = datetime.fromtimestamp(t.timestamp() + 3600, timezone.utc)
    idx = {h: i for i, h in enumerate(grid)}
    syms = sorted(rows_by_sym)
    fields = fields_seen
    fields.discard("hour")
    mats = {f: np.full((len(syms), len(grid)), np.nan) for f in fields}
    for si, sym in enumerate(syms):
        for r in rows_by_sym[sym]:
            j = idx.get(r["hour"])
            if j is None:
                continue
            for f in fields:
                v = r.get(f)
                if isinstance(v, (int, float)):
                    mats[f][si, j] = v
    mats.update(T.context_mats(syms, grid))
    return mats, syms, grid


def _write_summary_fixture(d, n_syms=1, hours=None, seed=7):
    """Сводки с живыми особенностями записи.

    Дозапись того же часа (побеждает поздняя), поле, появившееся не с
    первой строки, null, bool, строка вместо числа, битая строка,
    файл не-.jsonl рядом, пустой символ, дыра в часах.
    """
    import random
    rnd = random.Random(seed)
    hours = hours or ["2026-08-01-00", "2026-08-01-01", "2026-08-01-03",
                      "2026-08-02-00"]
    for i in range(n_syms):
        sym = f"S{i:03d}USDT"
        os.makedirs(os.path.join(d, sym))
        by_day = {}
        for h in hours:
            r = {"hour": h, "mid_close": round(rnd.random() * 10, 4),
                 "n_snap": rnd.randint(100, 3600),
                 "spread_bp": rnd.random() if rnd.random() > 0.2 else None,
                 "flag": rnd.random() > 0.5}
            if h >= "2026-08-01-03":
                r["late_field"] = round(rnd.random(), 3)   # поле не с первой строки
            if h == "2026-08-01-01":
                r["mid_close"] = "abc"                     # строка — не число
            by_day.setdefault(h[:10], []).append(json.dumps(r))
        by_day["2026-08-01"].append("{битая строка")
        # Пересведённый час — позже в файле и с другим значением.
        by_day["2026-08-01"].append(json.dumps(
            {"hour": "2026-08-01-00", "mid_close": 99.5, "n_snap": 1}))
        # И ещё раз тот же час — в файле ПОЗДНЕГО дня: порядок файлов по
        # имени тоже часть правила «поздняя запись побеждает».
        by_day[max(by_day)].append(json.dumps(
            {"hour": "2026-08-01-00", "mid_close": 77.7}))
        for day, lines in by_day.items():
            with open(os.path.join(d, sym, f"{day}.jsonl"), "w") as f:
                f.write("\n".join(lines) + "\n")
        with open(os.path.join(d, sym, "заметка.txt"), "w") as f:
            f.write("не сводка\n")
    os.makedirs(os.path.join(d, "EMPTYUSDT"))
    with open(os.path.join(d, "EMPTYUSDT", "2026-08-01.jsonl"), "w") as f:
        f.write("")


def test_load_matrices_streams_bit_for_bit():
    """Потоковый `load_matrices` даёт прежний результат и не держит строки.

    Повод 28.09: цикл держал все строки сводок словарями (>3 ГБ на 55
    сутках записи), и ядро убивало его при каждом подъёме сторожем.
    Сверка с копией прежнего кода на записи с живыми особенностями;
    память — tracemalloc, пик нового обязан быть заметно ниже.
    """
    import tracemalloc
    import train as T

    d = tempfile.mkdtemp()
    _write_summary_fixture(d, n_syms=3)
    ref_m, ref_s, ref_g = _load_matrices_reference(d)
    # Фикстура жива: дозапись победила, bool стал 1/0, строка — NaN,
    # позднее поле есть, пустой символ выпал.
    i0 = ref_g.index("2026-08-01-00")
    check("фикстура: пересведённый час победил, и поздний файл — позже",
          ref_m["mid_close"][0, i0] == 77.7 and ref_m["n_snap"][0, i0] == 1.0,
          f"{ref_m['mid_close'][0, i0]} {ref_m['n_snap'][0, i0]}")
    check("фикстура: bool записан числом",
          ref_m["flag"][0, i0] in (0.0, 1.0), str(ref_m["flag"][0]))
    check("фикстура: строка вместо числа — NaN",
          np.isnan(ref_m["mid_close"][0, ref_g.index("2026-08-01-01")]))
    check("фикстура: позднее поле в составе", "late_field" in ref_m
          and np.isfinite(ref_m["late_field"][0, ref_g.index("2026-08-02-00")]))
    check("фикстура: пустой символ выпал, сетка с дырой",
          ref_s == ["S000USDT", "S001USDT", "S002USDT"] and len(ref_g) == 25,
          f"{ref_s} {len(ref_g)}")

    new_m, new_s, new_g = T.load_matrices(d)
    check("символы и сетка прежние", new_s == ref_s and new_g == ref_g)
    check("состав матриц прежний", set(new_m) == set(ref_m),
          f"лишние {set(new_m) - set(ref_m)}, потеряны {set(ref_m) - set(new_m)}")
    diff = [f for f in ref_m if f in new_m and not np.array_equal(
        np.asarray(new_m[f], dtype=float), np.asarray(ref_m[f], dtype=float),
        equal_nan=True)]
    check("матрицы бит в бит", not diff, f"расходятся {diff}")
    check("пустой каталог — прежний ответ",
          T.load_matrices(tempfile.mkdtemp()) == (None, [], []))

    # Память: на записи побольше пик нового заметно ниже эталона.
    d2 = tempfile.mkdtemp()
    hours = [f"2026-08-{1 + k // 24:02d}-{k % 24:02d}" for k in range(240)]
    _write_summary_fixture(d2, n_syms=40, hours=hours)
    tracemalloc.start()
    _load_matrices_reference(d2)
    _, peak_ref = tracemalloc.get_traced_memory()
    tracemalloc.reset_peak()
    T.load_matrices(d2)
    _, peak_new = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    check("пик памяти нового вдвое ниже эталона",
          peak_new * 2 < peak_ref,
          f"новый {peak_new // 1024} КБ, эталон {peak_ref // 1024} КБ")
    shutil.rmtree(d)
    shutil.rmtree(d2)


def test_sigma_targets_exist_on_every_horizon():
    """Порядок сечения нельзя задать целью, которой не существует.

    Книг в единицах σ теперь три (1 ч, 4 ч, 24 ч), и у каждой обязана
    быть СВОЯ мера разброса: делитель несёт √h, поэтому часовую книгу
    нельзя упорядочивать сигмой четырёхчасовой. Данные те же, что у
    соседней проверки целей, — своя синтетика давала сплошной NaN и
    «проверяла» пустоту.
    """
    import numpy as np
    s = synth_summary(S=35, D=400)
    f, r, elig = FB.feature_pack(s)
    t = FB.target_pack(s, r, elig, f["beta"])
    miss = [h for h in FB.HORIZONS if f"fwd_{h}h_z" not in t]
    check("z-цель есть у каждого горизонта", not miss, f"нет у {miss}")
    if miss:
        # Дальше идти нельзя: обращение к отсутствующей цели роняет
        # ВЕСЬ прогон, и остальные полторы сотни проверок не считаются
        # вовсе. Отказ обязан оставаться одной строкой падения.
        return
    a = t[f"fwd_{FB.HORIZONS[0]}h_z"]
    b = t[f"fwd_{FB.HORIZONS[-1]}h_z"]
    both = np.isfinite(a) & np.isfinite(b)
    check("z-цели считаются, а не остаются пустыми",
          int(both.sum()) > 100, f"общих конечных {int(both.sum())}")
    check("сигмы горизонтов не совпадают",
          both.any() and not np.allclose(a[both], b[both]),
          "цели одинаковы — делитель взят чужой")


def test_book_archives_when_the_order_changes():
    """Книга, упорядоченная иначе, — ДРУГАЯ книга.

    Дописать сделки нового порядка к старым значит получить кривую,
    описывающую то одну книгу, то другую; сравнить их после этого
    нечем. Тот же приём, что у смены правил ситуационной книги.
    """
    import json as _j
    import shutil
    import tempfile
    import train as T
    td = tempfile.mkdtemp()
    d = os.path.join(td, "model")
    os.makedirs(d, exist_ok=True)
    # Прежний порядок берётся из ЗАПИСИ ВЫБОРА: у главной книги
    # манифест пишется раньше книг и содержит уже новое значение —
    # проверка по нему не срабатывала никогда.
    open(os.path.join(d, "picks.jsonl"), "w", encoding="utf-8").write(
        _j.dumps({"arm": "gbm", "rank_want": None}) + "\n")
    open(os.path.join(d, "review.jsonl"), "w", encoding="utf-8").write(
        _j.dumps({"arm": "gbm", "sym": "AAAUSDT"}) + "\n")
    open(os.path.join(d, "account_gbm.json"), "w",
         encoding="utf-8").write("{}")
    # Каталог ГЛАВНОЙ книги — это каталог МОДЕЛИ: рядом с выборами
    # лежат веса, сохранённые векторы, мысли и история IC. Отставить
    # книгу переименованием каталога значит унести с ней модель — и
    # ровно это остановило живой контур: следующий цикл падал на
    # `preds.jsonl` в несуществующем каталоге.
    for f in ("preds.jsonl", "thoughts.jsonl", "ic_history.jsonl",
              "gbm_fwd_4h.pkl"):
        open(os.path.join(d, f), "w", encoding="utf-8").write("x\n")
    got = T.fresh_book_on_rank_change(d, "fwd_4h_z")
    check("смена порядка отставляет книгу",
          got is not None and os.path.basename(got) == "model.rank-raw",
          f"{got}")
    check("сделки не потеряны, а переехали",
          got and all(os.path.exists(os.path.join(got, f))
                      for f in ("picks.jsonl", "review.jsonl",
                                "account_gbm.json")), got)
    left = sorted(os.listdir(d)) if os.path.isdir(d) else None
    check("каталог модели на месте", left is not None,
          "каталог унесён вместе с книгой — цикл упадёт на preds.jsonl")
    left = left or []
    check("книга из живого каталога ушла целиком",
          not any(f in left for f in ("picks.jsonl", "review.jsonl",
                                      "account_gbm.json")),
          str(left))
    check("модель осталась на месте",
          all(f in left for f in ("preds.jsonl", "thoughts.jsonl",
                                  "ic_history.jsonl", "gbm_fwd_4h.pkl")),
          str(left))
    open(os.path.join(d, "picks.jsonl"), "w", encoding="utf-8").write(
        _j.dumps({"arm": "gbm", "rank_want": "fwd_4h_z"}) + "\n")
    # Живой случай, на котором дефект и вылез: манифест УЖЕ несёт новый
    # порядок (модель пишет его в начале цикла), а книга торговала
    # прежним. Проверка по манифесту здесь молчала, по записи выбора —
    # срабатывает.
    d2 = os.path.join(td, "model2")
    os.makedirs(d2)
    _j.dump({"rank_target": "fwd_4h_z"},
            open(os.path.join(d2, "manifest.json"), "w", encoding="utf-8"))
    open(os.path.join(d2, "picks.jsonl"), "w", encoding="utf-8").write(
        _j.dumps({"arm": "gbm"}) + "\n")
    # Живой случай №2: цикл, заметивший смену первым, уже дописал
    # выборы НОВОГО порядка. Проверка по последней записи видела бы
    # своё же значение и молчала, оставив в книге смесь.
    d3 = os.path.join(td, "model3")
    os.makedirs(d3)
    with open(os.path.join(d3, "picks.jsonl"), "w", encoding="utf-8") as f:
        f.write(_j.dumps({"arm": "gbm"}) + "\n")                  # старый
        f.write(_j.dumps({"arm": "gbm", "rank_want": "fwd_4h_z"}) + "\n")
    check("смесь порядков в книге отставляется",
          T.fresh_book_on_rank_change(d3, "fwd_4h_z") is not None,
          "книга со смесью оставлена как есть")

    check("манифест с новым порядком проверку не обманывает",
          T.fresh_book_on_rank_change(d2, "fwd_4h_z") is not None,
          "книга не отставлена")

    check("тот же порядок книгу не трогает",
          T.fresh_book_on_rank_change(d, "fwd_4h_z") is None
          and os.path.exists(d), "книга отставлена зря")
    shutil.rmtree(td, ignore_errors=True)


def test_repair_returns_the_model_and_leaves_the_book():
    """Разбор последствий: модель возвращается, книга остаётся в архиве.

    Дефект уже случился на живом сервере, и модель уехала в архив
    книги. Скрипт починки гоняется НАСТОЯЩИЙ: чинилка, проверенная
    пересказом того, что она делает, — это не проверка.
    """
    import shutil
    import subprocess
    import tempfile
    root = os.path.dirname(os.path.dirname(HERE))
    sh = os.path.join(root, "tools", "repair_model_dir.sh")
    if not os.path.exists(sh):
        check("скрипт починки на месте", False, sh)
        return
    td = tempfile.mkdtemp()
    try:
        live = os.path.join(td, "model")
        arch = os.path.join(td, "model.rank-raw")
        os.makedirs(live)
        os.makedirs(arch)
        # Живой каталог после падения: в нём только исход цикла.
        open(os.path.join(live, "last_run.json"), "w").write('{"a":1}')
        model_files = ("preds.jsonl", "thoughts.jsonl",
                       "ic_history.jsonl", "gbm_fwd_4h.pkl")
        book_files = ("picks.jsonl", "review.jsonl", "account_gbm.json",
                      "manifest.json")
        for f in model_files + book_files + ("last_run.json",):
            open(os.path.join(arch, f), "w").write("old\n")
        r = subprocess.run([sh, td], capture_output=True, text=True,
                           timeout=60)
        check("починка отработала", r.returncode == 0,
              (r.stdout + r.stderr)[-300:])
        left = sorted(os.listdir(live))
        check("модель вернулась",
              all(f in left for f in model_files), str(left))
        check("книга осталась в архиве",
              all(os.path.exists(os.path.join(arch, f))
                  for f in book_files), str(sorted(os.listdir(arch))))
        check("книга в живой каталог не вернулась",
              not any(f in left for f in
                      ("picks.jsonl", "review.jsonl", "account_gbm.json")),
              str(left))
        # Исход упавшего цикла новее архивного — затирать его нечем.
        check("свежий файл не затёрт",
              open(os.path.join(live, "last_run.json")).read() == '{"a":1}',
              "живой файл перезаписан архивным")
        # Повтор ничего не портит: архива с моделью больше нет.
        r2 = subprocess.run([sh, td], capture_output=True, text=True,
                            timeout=60)
        check("повтор безвреден",
              r2.returncode == 0 and "чинить нечего" in r2.stdout,
              (r2.stdout + r2.stderr)[-200:])
        # Обычная отставленная книга (без модели) не трогается вовсе.
        plain = os.path.join(td, "model.rank-fwd_4h_z")
        os.makedirs(plain)
        open(os.path.join(plain, "picks.jsonl"), "w").write("x\n")
        subprocess.run([sh, td], capture_output=True, text=True,
                       timeout=60)
        check("книга без модели остаётся книгой",
              os.path.exists(os.path.join(plain, "picks.jsonl")),
              str(sorted(os.listdir(plain))))
    finally:
        shutil.rmtree(td, ignore_errors=True)


def test_adopting_the_same_book_keeps_its_history():
    """Книга, которой главная СТАЛА, уже существовала — её и продолжаем.

    Вопрос владельца: зачем 4 ч начинать с нуля, если пара в σ и была
    четырёхчасовой. Перенос законен ровно при одном условии — тот же
    порядок сечения; запись, явно упорядоченная иначе, обязана перенос
    остановить.
    """
    import json as _j
    import shutil
    import tempfile
    import adopt_book as AB
    td = tempfile.mkdtemp()
    try:
        src = os.path.join(td, "model_z")
        dst = os.path.join(td, "model")
        arch = os.path.join(td, "model.rank-raw")
        for p in (src, dst, arch):
            os.makedirs(p)
        with open(os.path.join(src, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            # Записи ДО появления поля порядка: их и надо пометить.
            f.write(_j.dumps({"arm": "gbm", "hour": "2026-08-09-10",
                              "train_seq": 100, "long": [], "short": []})
                    + "\n")
            f.write(_j.dumps({"arm": "gbm", "hour": "2026-08-11-18",
                              "rank_want": "fwd_4h_z", "train_seq": 124,
                              "long": [], "short": []}) + "\n")
        with open(os.path.join(src, "review.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(_j.dumps({"arm": "gbm", "hour": "2026-08-09-10",
                              "rows": []}) + "\n")
        # Живая книга: два часа, уже своим порядком. Один час общий —
        # дубль обязан достаться цели, иначе выйдут две позиции на час.
        with open(os.path.join(dst, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(_j.dumps({"arm": "gbm", "hour": "2026-08-11-18",
                              "rank_want": "fwd_4h_z", "train_seq": 2,
                              "long": ["живой"], "short": []}) + "\n")
            f.write(_j.dumps({"arm": "gbm", "hour": "2026-08-11-20",
                              "rank_want": "fwd_4h_z", "train_seq": 2,
                              "long": [], "short": []}) + "\n")
        _j.dump({"train_seq": 2}, open(os.path.join(dst, "manifest.json"),
                                       "w", encoding="utf-8"))
        _j.dump({"train_seq": 124}, open(os.path.join(arch, "manifest.json"),
                                         "w", encoding="utf-8"))
        rc = AB.main(["--from", src, "--into", dst, "--rank", "fwd_4h_z",
                      "--seq-from", arch])
        check("перенос отработал", rc == 0, f"код {rc}")
        rows = AB.read_jsonl(os.path.join(dst, "picks.jsonl"))
        check("история переехала, дубль не задвоился",
              len(rows) == 3, str([r.get("hour") for r in rows]))
        check("хронология восстановлена",
              [r["hour"] for r in rows] == sorted(r["hour"] for r in rows),
              str([r.get("hour") for r in rows]))
        keep = [r for r in rows if r["hour"] == "2026-08-11-18"]
        check("общий час остался за живой книгой",
              len(keep) == 1 and keep[0]["long"] == ["живой"], str(keep))
        old = [r for r in rows if r["hour"] == "2026-08-09-10"]
        check("старой записи проставлен порядок",
              old and old[0].get("rank_want") == "fwd_4h_z"
              and old[0].get("train_seq") == 100, str(old))
        check("разбор переехал тоже",
              len(AB.read_jsonl(os.path.join(dst, "review.jsonl"))) == 1,
              "разбор потерян")
        man = _j.load(open(os.path.join(dst, "manifest.json"),
                           encoding="utf-8"))
        check("нумерация обучений продолжена, а не начата заново",
              man.get("train_seq") == 124, str(man))
        check("источник помечен перенесённым",
              os.path.exists(os.path.join(src, "adopted_into.txt")), src)
        # Повтор ничего не добавляет: все записи уже на месте.
        AB.main(["--from", src, "--into", dst, "--rank", "fwd_4h_z"])
        check("повтор переноса безвреден",
              len(AB.read_jsonl(os.path.join(dst, "picks.jsonl"))) == 3,
              "записи задвоились")
        # Книга ДРУГОГО порядка переносу не подлежит — иначе в одной
        # кривой окажутся два правила, ровно то, от чего защищает архив.
        other = os.path.join(td, "model_other")
        os.makedirs(other)
        with open(os.path.join(other, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(_j.dumps({"arm": "gbm", "hour": "2026-08-01-01",
                              "rank_want": None}) + "\n")
        rc2 = AB.main(["--from", other, "--into", dst,
                       "--rank", "fwd_4h_z"])
        check("чужой порядок останавливает перенос", rc2 == 2, f"код {rc2}")
        check("цель от отказа не пострадала",
              len(AB.read_jsonl(os.path.join(dst, "picks.jsonl"))) == 3,
              "книга изменена при отказе")
    finally:
        shutil.rmtree(td, ignore_errors=True)


def test_non_crypto_split_by_book_kind():
    """Не-крипто: часовые книги не видят, ситуационная вправе.

    Найдено владельцем: CSOPSAMSUNG2L (плечевой ETF) вошёл в книгу —
    свежий листинг не был размечен. Признак — префикс эмитента фондов;
    решение владельца: книги со сроком не-крипто не торгуют, у
    ситуационной выход по уровню, и ей можно.
    """
    from research.common import universe_filter as UF
    import train as T
    check("свежий фонд размечен не-крипто префиксом",
          UF.is_non_crypto("CSOPSAMSUNG2L", set())
          and UF.is_non_crypto("CSOPSKHYNIX2LUSDT", set()),
          "CSOP* прошёл как монета")
    check("монета не задета",
          not UF.is_non_crypto("STEEMUSDT", set()), "STEEM размечен")
    # Волна августа 2026 (найдена владельцем по пропавшему unreal
    # pnl): акции торговались книгой со сроком, их форвард не
    # считался, и «без исхода» запирали кассу.
    ref = UF.non_crypto_set()
    wave = ("MEITUANUSDT", "XIAOMIUSDT", "KUAISHOUUSDT", "SMICUSDT",
            "RIOTUSDT", "OUSTUSDT", "KLACUSDT", "WDCUSDT",
            "CRCLUSDT", "SAMSUNGUSDT", "TSMUSDT", "AEHRUSDT")
    miss = [s for s in wave if not UF.is_non_crypto(s, ref)]
    check("волна биржевых имён августа размечена", not miss, str(miss))
    check("двусмысленные имена НЕ размечены вслепую",
          all(not UF.is_non_crypto(s, ref)
              for s in ("NESAUSDT", "DOSUSDT", "AEONUSDT")),
          "тождество не установлено, а имя в списке")
    import numpy as np
    rows = T.tradable_rows(np.array([0, 1]),
                           ["CSOPSAMSUNG2L", "STEEMUSDT"])
    check("книги со сроком не-крипто не видят",
          list(rows) == [1], str(list(rows)))


def test_entry_floor_gates_the_main_book():
    """Пол входа: тихий час не торгуется, смена пола отставляет книгу.

    Порог выведен из зонда крайности (верх квинтиля ≈ 3× круга): нога
    мельче пола не входит, пол едет в запись выбора, а книга, писанная
    другим полом, — другая книга.
    """
    import json as _j
    import shutil
    import tempfile
    import train as T

    td = tempfile.mkdtemp()
    d = os.path.join(td, "model")
    os.makedirs(d)
    with open(os.path.join(d, "picks.jsonl"), "w", encoding="utf-8") as f:
        f.write(_j.dumps({"arm": "gbm", "hour": "2026-08-11-18",
                          "rank_want": "fwd_4h_z",
                          "floor_bp": None}) + "\n")
    got = T.fresh_book_on_rank_change(d, "fwd_4h_z", floor=30.0)
    check("смена пола отставляет книгу",
          got is not None and "floor0" in os.path.basename(got),
          str(got))
    d2 = os.path.join(td, "model2")
    os.makedirs(d2)
    with open(os.path.join(d2, "picks.jsonl"), "w",
              encoding="utf-8") as f:
        f.write(_j.dumps({"arm": "gbm", "hour": "2026-08-11-18",
                          "rank_want": "fwd_4h_z",
                          "floor_bp": 30.0}) + "\n")
    check("тот же пол книгу не трогает",
          T.fresh_book_on_rank_change(d2, "fwd_4h_z", floor=30.0)
          is None, "книга отставлена зря")
    shutil.rmtree(td, ignore_errors=True)

    # Сам фильтр — живым циклом: запретительный пол оставляет главную
    # книгу без выборов, часовые книги без пола выбирают как выбирали.
    import synth
    sd = tempfile.mkdtemp(prefix="floor-")
    md = os.path.join(tempfile.mkdtemp(), "m")
    keep = (T.MODEL_DIR, T.PRETEST, T.ARMS, T.gbm.fit, T.nn.fit,
            T.H4_FLOOR_BP)
    T.MODEL_DIR, T.PRETEST = md, True
    T.gbm.fit = (lambda x, y, seed, **kw:
                 keep[3](x, y, seed, n_trees=12, **kw))
    T.ARMS = (("gbm", T.gbm.fit),)
    T.H4_FLOOR_BP = 1e9
    try:
        synth.write_summaries(sd, D=80)
        T.cycle(sd, lambda m: None, book_root=None)
        check("запретительный пол: главная книга не торгует",
              not os.path.exists(os.path.join(md, "picks.jsonl")),
              "выборы записаны сквозь пол")
        p24 = os.path.join(md + "_h24", "picks.jsonl")
        check("книга без пола выбирает как выбирала",
              os.path.exists(p24), "у h24 нет выборов")
    finally:
        (T.MODEL_DIR, T.PRETEST, T.ARMS, T.gbm.fit, T.nn.fit,
         T.H4_FLOOR_BP) = keep
        shutil.rmtree(sd, ignore_errors=True)


def test_books_order_by_their_own_sigma():
    """Порядок сечения — свойство книги, и он один на весь цикл.

    Решение владельца: 4 ч и 1 ч переходят в единицы σ, 24 ч остаётся
    как есть, а рядом заводится второй вариант в σ. Часовую книгу
    нельзя упорядочивать сигмой четырёхчасовой — у каждой свой ключ.
    """
    import train as T
    check("4 ч в единицах σ", T.rank_key_for(4) == "fwd_4h_z",
          f"{T.rank_key_for(4)}")
    check("1 ч в единицах σ", T.rank_key_for(1) == "fwd_1h_z",
          f"{T.rank_key_for(1)}")
    check("24 ч остаётся на сыром прогнозе",
          T.rank_key_for(24) is None, f"{T.rank_key_for(24)}")
    check("у 24 ч есть вариант в σ",
          T.rank_key_for(24, sigma=True) == "fwd_24h_z",
          f"{T.rank_key_for(24, sigma=True)}")
    check("вариант в σ живёт своим каталогом",
          T.book_dir(24, sigma=True) != T.book_dir(24),
          T.book_dir(24, sigma=True))


def test_fixed_risk_sizing_equalises_dollar_risk():
    """Рука равного риска: стоп всегда −R, тейк при RR r — +r·R.

    Наблюдение владельца: при одном RR тейк приносил то 20 $, то 5 $,
    а стоп забирал 15 — уровни у сделок разной ширины, размер один,
    и доллар риска плясал. Здесь размер обратен исполняемому стопу;
    потолок на имя (забор) старше правила и режет тесные стопы —
    у них риск меньше целевого, и это помечено, а не молчит.
    """
    import trades as TR

    def pk(hour, sym, mae):
        return {"arm": "gbm", "hour": hour, "at_ts": 1786000000.0,
                "long": [{"sym": sym, "fwd": 50.0, "px": 100.0,
                          "mae": mae, "mfe": 150.0,
                          "at_ts": 1786000000.0 + hash(sym) % 7}],
                "short": []}

    picks = [pk("2026-08-13-10", "AAAUSDT", -100.0),
             pk("2026-08-13-11", "BBBUSDT", -200.0),
             pk("2026-08-13-12", "CCCUSDT", -50.0),
             pk("2026-08-13-13", "DDDUSDT", None)]
    tr = TR.build(picks, [], hold_h=None, now=1786100000.0)
    TR.account(tr, "gbm", hold_h=TR.HOLD_H, slots=6,
               sizing="fixed_risk")
    by = {t["sym"]: t for t in tr}
    ra = by["AAAUSDT"]["size"] * 100.0 / 1e4
    rb = by["BBBUSDT"]["size"] * 200.0 / 1e4
    check("доллар риска одинаков при разной ширине стопа",
          abs(ra - rb) < 0.02
          and abs(ra - TR.START_BALANCE * TR.FIXED_RISK_SHARE) < 0.2,
          f"{ra:.2f} против {rb:.2f}")
    check("размер обратен стопу (стоп вдвое шире — размер вдвое "
          "меньше)",
          abs(by["AAAUSDT"]["size"] / by["BBBUSDT"]["size"] - 2.0)
          < 0.01,
          f'{by["AAAUSDT"]["size"]:.2f}/{by["BBBUSDT"]["size"]:.2f}')
    check("тесный стоп упирается в потолок имени и помечен",
          by["CCCUSDT"]["name_capped"] is True
          and by["CCCUSDT"]["size"] <= 0.10 * TR.START_BALANCE + 1e-6,
          str(by["CCCUSDT"].get("size")))
    check("сделка без стопа размера не получает — неизмеримый риск "
          "не есть нулевой",
          (by["DDDUSDT"].get("size") or 0.0) == 0.0,
          str(by["DDDUSDT"].get("size")))


def test_no_outcome_returns_principal():
    """Деньги сделки «без исхода» возвращаются принципалом.

    Возврат в кассе был только у «закрыта»: сделка, чей исход разбор
    не смог посчитать, запирала деньги НАВСЕГДА — на живой книге 90
    таких держали 4467 $ из 6000, все новые входы получали размер 0,
    и владелец увидел это как пропавший unreal pnl. Возврат — в
    момент штампа более позднего разбора (касса не знает будущего);
    исход не выдумывается: pnl у сделки не появляется, баланс не
    меняется — возвращается только размер.
    """
    import trades as TR

    t1 = {"arm": "gbm", "hour": "2026-08-14-01", "sym": "AUSDT",
          "side": "long", "opened_at": 1000.0,
          "state": "без исхода", "no_outcome_at": 5000.0}
    t2 = {"arm": "gbm", "hour": "2026-08-14-02", "sym": "BUSDT",
          "side": "long", "opened_at": 2000.0, "state": "открыта"}
    t3 = {"arm": "gbm", "hour": "2026-08-14-03", "sym": "CUSDT",
          "side": "long", "opened_at": 6000.0, "state": "открыта"}
    hist, bal = TR.account([t1, t2, t3], "gbm", start=100.0,
                           hold_h=1, slots=1, name_cap=1.0)
    check("вход до возврата голодает — касса ещё пуста",
          t2["size"] == 0.0, str(t2.get("size")))
    check("вход после возврата получает деньги",
          abs(t3["size"] - 100.0) < 1e-9, str(t3.get("size")))
    check("исход не выдуман: pnl у «без исхода» не появился",
          "pnl" not in t1, str(t1.get("pnl")))
    check("баланс не изменился — вернулся принципал, не прибыль",
          abs(bal - 100.0) < 1e-9, str(bal))
    check("возврат не пишет строку истории — денег счёта он не менял",
          not any(h.get("sym") == "AUSDT" for h in hist), str(hist))

    # Штамп ставит build: разбор более позднего часа записан — сделка
    # несёт момент, когда исход стал непосчитанным.
    picks = [{"arm": "gbm", "hour": "2026-08-14-01",
              "long": [{"sym": "AUSDT", "px": 100.0, "fwd": 50.0,
                        "mae": -30.0}], "short": []}]
    reviews = [{"arm": "gbm", "hour": "2026-08-14-02",
                "at_ts": 1786800000.5,
                "rows": [{"sym": "BUSDT", "side": "long",
                          "got": 10.0, "net": -1.0}]}]
    tr = TR.build(picks, reviews, now=1787000000.0, hold_h=4)
    a = [t for t in tr if t["sym"] == "AUSDT"][0]
    check("сделка «без исхода» несёт штамп прохода разбора",
          a["state"] == "без исхода"
          and a.get("no_outcome_at") == 1786800000.5,
          f"{a.get('state')} / {a.get('no_outcome_at')}")


def test_basket_echo_books():
    """Корзинные книги-эхо: копия выборов, порог суммы, закрытие разом.

    Проверяется числами весь контракт: выбор источника копируется
    дословно и один раз; на нейтральной цене корзина не закрывается;
    книга без пола НЕ закрывает общий минус (контроль ветки пола);
    непереоценённая нога блокирует решение; порог тейка закрывает ВСЕ
    открытые позиции одной секундой с причиной в каждой строке; пол
    диагностической книги фиксирует общий убыток; таймерный разбор
    источника, пришедший после закрытия корзины, не копируется.
    """
    import json as _json
    import tempfile
    import shutil
    import train as T
    import trades as TR

    d = tempfile.mkdtemp()
    logs = []
    log = logs.append
    hour = "2026-08-14-01"
    t0 = TR.hour_end(hour)             # вход — закрытие часа решения
    now1 = t0 + 2 * 3600.0             # два часа спустя, до таймера
    src = os.path.join(d, "model_h24")
    dst = os.path.join(d, "model_h24b")
    dstf = os.path.join(d, "model_h24bf")
    pick = {"arm": "gbm", "hour": hour, "at_ts": t0 + 300.0,
            "long": [{"sym": "AAAUSDT", "fwd": 40.0, "px": 100.0},
                     {"sym": "BBBUSDT", "fwd": 35.0, "px": 50.0}],
            "short": []}
    flat = {"AAAUSDT": 100.0, "BBBUSDT": 50.0}
    down = {"AAAUSDT": 70.0, "BBBUSDT": 35.0}
    up = {"AAAUSDT": 200.0, "BBBUSDT": 100.0}
    try:
        os.makedirs(src)
        with open(os.path.join(src, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(_json.dumps(pick, ensure_ascii=False) + "\n")
        # 1) нейтральная цена: копия есть, закрытия нет
        T.basket_echo_cycle(dst, src, hour, 0.05, None, None, log,
                            now=now1, prices=flat)
        got_p = T._read_jsonl(os.path.join(dst, "picks.jsonl"))
        check("выбор источника скопирован в эхо дословно",
              len(got_p) == 1 and got_p[0] == pick, str(got_p))
        check("на нейтральной цене корзина не закрывается",
              not T._read_jsonl(os.path.join(dst, "review.jsonl")))
        # 2) повторный проход не дублирует выбор
        T.basket_echo_cycle(dst, src, hour, 0.05, None, None, log,
                            now=now1 + 5, prices=flat)
        check("повторный проход не дублирует выбор",
              len(T._read_jsonl(os.path.join(dst, "picks.jsonl"))) == 1)
        # 3) контроль ветки пола: книга БЕЗ пола общий минус не режет
        T.basket_echo_cycle(dst, src, hour, 0.01, None, None, log,
                            now=now1 + 10, prices=down)
        check("книга без пола не закрывает общий минус",
              not T._read_jsonl(os.path.join(dst, "review.jsonl")))
        # 4) непереоценённая нога блокирует решение при любом плюсе
        T.basket_echo_cycle(dst, src, hour, 0.001, None, None, log,
                            now=now1 + 15, prices={"AAAUSDT": 200.0})
        check("позиция без цены блокирует решение корзины",
              not T._read_jsonl(os.path.join(dst, "review.jsonl"))
              and any("нет цены" in m for m in logs), str(logs[-3:]))
        # 5) пол диагностической книги фиксирует общий убыток
        T.basket_echo_cycle(dstf, src, hour, 0.05, 0.01, None, log,
                            now=now1 + 20, prices=down)
        rvf = T._read_jsonl(os.path.join(dstf, "review.jsonl"))
        check("пол закрыл корзину диагностической книги",
              len(rvf) == 1
              and all(r["reason"] == T.BASKET_FLOOR_REASON
                      for r in rvf[0]["rows"]), str(rvf))
        # 6) тейк: закрытие ВСЕЙ корзины одной секундой
        now2 = now1 + 25
        T.basket_echo_cycle(dst, src, hour, 0.01, None, None, log,
                            now=now2, prices=up)
        rv = T._read_jsonl(os.path.join(dst, "review.jsonl"))
        check("корзина закрыта одной записью на час выбора",
              len(rv) == 1 and len(rv[0]["rows"]) == 2, str(rv))
        rows = {r["sym"]: r for r in rv[0]["rows"]}
        ex_hour = datetime.fromtimestamp(now2, timezone.utc)\
            .strftime("%Y-%m-%d-%H")
        check("причина, секунда и час выхода — в каждой строке",
              all(r["reason"] == T.BASKET_TAKE_REASON
                  and r["exit_ts"] == round(now2, 3)
                  and r["exit_hour"] == ex_hour
                  for r in rows.values()), str(rows))
        check("got — сырой ход цены, net — минус круг",
              rows["AAAUSDT"]["got"] == 10000.0
              and rows["AAAUSDT"]["net"] == 10000.0 - TR.ROUND_COST_BP,
              str(rows["AAAUSDT"]))
        tr = TR.build(T._read_jsonl(os.path.join(dst, "picks.jsonl")),
                      rv, now=now2 + 60, hold_h=24)
        check("обе позиции закрыты корзиной, а не таймером",
              len(tr) == 2 and all(
                  t["state"] == "закрыта"
                  and t["exit_reason"] == T.BASKET_TAKE_REASON
                  and t["closes_at"] == round(now2, 3)
                  for t in tr),
              str([(t["state"], t.get("exit_reason"),
                    t.get("closes_at")) for t in tr]))
        # 7) поздний таймерный разбор источника не копируется: ключ
        # (рука, час) уже занят закрытием корзины
        src_rv = {"arm": "gbm", "hour": hour, "cost_bp": 11.0,
                  "at_ts": t0 + 25 * 3600.0,
                  "rows": [{"sym": "AAAUSDT", "side": "long",
                            "expected": 40.0, "got": 12.0,
                            "net": 1.0},
                           {"sym": "BBBUSDT", "side": "long",
                            "expected": 35.0, "got": 8.0,
                            "net": -3.0}]}
        with open(os.path.join(src, "review.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(_json.dumps(src_rv, ensure_ascii=False) + "\n")
        T.basket_echo_cycle(dst, src, hour, 0.01, None, None, log,
                            now=t0 + 25 * 3600.0 + 60, prices={})
        check("таймерный разбор после закрытия корзины не копируется",
              len(T._read_jsonl(os.path.join(dst,
                                             "review.jsonl"))) == 1)
        # 8) счета пересобраны и деньги закрытия видны кассе
        hist, bal = TR.account(tr, "gbm", hold_h=24)
        check("деньги закрытой корзины дошли до кассы",
              bal > TR.START_BALANCE and len(hist) == 2,
              f"{bal} {len(hist)}")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_basket_only_book():
    """h24c: ни одного отдельного выхода — таймерные разборы источника
    не копируются вовсе, закрывает только корзина: цель, предел либо
    ВОЗРАСТ старейшей открытой ноги (24 ч, приоритет у порогов).

    Возрастное закрытие само доказывает и сборку без срока: собери
    цикл сделки с `hold_h=24`, к 25-му часу позиции стояли бы «ждёт
    разбора», `basket_state` не нашёл бы открытых, и закрывать было
    бы нечего.
    """
    import json as _json
    import tempfile
    import shutil
    import train as T
    import trades as TR

    d = tempfile.mkdtemp()
    logs = []
    log = logs.append
    hour = "2026-08-14-01"
    t0 = TR.hour_end(hour)
    src = os.path.join(d, "model_h24")
    dst = os.path.join(d, "model_h24c")
    pick = {"arm": "gbm", "hour": hour, "at_ts": t0 + 300.0,
            "long": [{"sym": "AAAUSDT", "fwd": 40.0, "px": 100.0},
                     {"sym": "BBBUSDT", "fwd": 35.0, "px": 50.0}],
            "short": []}
    flat = {"AAAUSDT": 100.0, "BBBUSDT": 50.0}
    up = {"AAAUSDT": 200.0, "BBBUSDT": 100.0}
    down = {"AAAUSDT": 70.0, "BBBUSDT": 35.0}
    src_rv = {"arm": "gbm", "hour": hour, "cost_bp": 11.0,
              "at_ts": t0 + 2 * 3600.0,
              "rows": [{"sym": "AAAUSDT", "side": "long",
                        "expected": 40.0, "got": 12.0, "net": 1.0},
                       {"sym": "BBBUSDT", "side": "long",
                        "expected": 35.0, "got": 8.0, "net": -3.0}]}
    kw = dict(age_h=T.BASKET_AGE_H, timer_exits=False,
              slots=T.BASKET_SLOTS)
    try:
        os.makedirs(src)
        with open(os.path.join(src, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(_json.dumps(pick, ensure_ascii=False) + "\n")
        # Разбор источника лежит С САМОГО НАЧАЛА — у h24b он бы
        # скопировался, у h24c не должен ни при каком проходе.
        with open(os.path.join(src, "review.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(_json.dumps(src_rv, ensure_ascii=False) + "\n")
        # 1) до порогов и возраста: копия есть, разборов НЕТ
        T.basket_echo_cycle(dst, src, hour, 0.05, 0.05, None, log,
                            now=t0 + 3 * 3600.0, prices=flat, **kw)
        check("выбор источника скопирован в книгу без выходов",
              len(T._read_jsonl(os.path.join(dst, "picks.jsonl")))
              == 1)
        check("таймерный разбор источника НЕ скопирован",
              not T._read_jsonl(os.path.join(dst, "review.jsonl")))
        # 2) возраст: 25 часов, пороги молчат — корзина закрыта
        # целиком с причиной возраста
        now2 = t0 + 25 * 3600.0
        T.basket_echo_cycle(dst, src, hour, 0.05, 0.05, None, log,
                            now=now2, prices=flat, **kw)
        rv = T._read_jsonl(os.path.join(dst, "review.jsonl"))
        check("возраст корзины закрыл всё разом",
              len(rv) == 1 and len(rv[0]["rows"]) == 2
              and all(r.get("reason") == T.BASKET_AGE_REASON
                      and r["exit_ts"] == round(now2, 3)
                      for r in rv[0]["rows"]), str(rv))
        tr = TR.build(T._read_jsonl(os.path.join(dst, "picks.jsonl")),
                      rv, now=now2 + 60, hold_h=None)
        check("обе ноги закрыты возрастом корзины, не таймером",
              len(tr) == 2 and all(
                  t["state"] == "закрыта"
                  and t.get("exit_reason") == T.BASKET_AGE_REASON
                  for t in tr),
              str([(t["state"], t.get("exit_reason")) for t in tr]))
        # 3) повторный проход не закрывает закрытое
        T.basket_echo_cycle(dst, src, hour, 0.05, 0.05, None, log,
                            now=now2 + 3600, prices=flat, **kw)
        check("повторный проход не плодит разборов",
              len(T._read_jsonl(os.path.join(dst,
                                             "review.jsonl"))) == 1)
        # 4) приоритет порогов: задетая цель называется целью, даже
        # когда возраст тоже вышел
        dst2 = os.path.join(d, "c_take")
        T.basket_echo_cycle(dst2, src, hour, 0.01, 0.05, None, log,
                            now=now2, prices=up, **kw)
        rv2 = T._read_jsonl(os.path.join(dst2, "review.jsonl"))
        check("цель старше возраста при одновременном пороге",
              rv2 and all(r.get("reason") == T.BASKET_TAKE_REASON
                          for r in rv2[0]["rows"]), str(rv2))
        # 5) предел работает и у книги без выходов. Слоты реплея дают
        # ногу 3000/144 ≈ 20.83 $ — до порога 1 % (30 $) двум ногам
        # нужно падение глубже 72 %, не −30 % фикстуры h24bf.
        down = {"AAAUSDT": 20.0, "BBBUSDT": 10.0}
        dst3 = os.path.join(d, "c_floor")
        T.basket_echo_cycle(dst3, src, hour, 0.05, 0.01, None, log,
                            now=t0 + 3 * 3600.0, prices=down, **kw)
        rv3 = T._read_jsonl(os.path.join(dst3, "review.jsonl"))
        check("предел закрыл корзину книги без выходов",
              rv3 and all(r.get("reason") == T.BASKET_FLOOR_REASON
                          for r in rv3[0]["rows"]), str(rv3))
        # 6) счёт: сделки без срока получили размер от слотов реплея
        TR.account(tr, "gbm", hold_h=T.BASKET_H, slots=T.BASKET_SLOTS)
        check("размер ноги — капитал на слоты реплея (6 × 24)",
              tr and abs(tr[0]["size"]
                         - TR.START_BALANCE / T.BASKET_SLOTS) < 0.5,
              str([t.get("size") for t in tr]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_fresh_sit_version_for_echo_books():
    """`version=1` у эха: решает словарь правил, а не версия v13.

    Манифест корзинной книги версии ситуационных правил не несёт; со
    значением по умолчанию каждый цикл выглядел бы сменой v13 → v1 и
    отставлял бы свежую книгу в архив ежечасно. Проверены обе стороны:
    с version=1 совпадающие правила книгу не трогают, умолчание ту же
    книгу отставило бы, смена порога отставляет и при version=1.
    """
    import json as _json
    import tempfile
    import shutil
    import train as T

    d = tempfile.mkdtemp()
    try:
        b = os.path.join(d, "model_h24b")
        os.makedirs(b)
        man = {"horizon_h": 24, "echo_of": "model_h24",
               "basket_take_share": 0.05, "basket_floor_share": None}
        with open(os.path.join(b, "manifest.json"), "w",
                  encoding="utf-8") as f:
            _json.dump(man, f)
        rules = {"basket_take_share": 0.05, "basket_floor_share": None}
        same = T.fresh_sit_on_rules_change(b, lambda m: None,
                                           version=1, rules=dict(rules))
        check("совпадающие правила эха книгу не отставляют",
              same is None, str(same))
        wrong = T.fresh_sit_on_rules_change(b, lambda m: None,
                                            rules=dict(rules))
        check("умолчание версии отставило бы эхо — потому version=1",
              wrong is not None, str(wrong))
        moved = T.fresh_sit_on_rules_change(
            b, lambda m: None, version=1,
            rules={"basket_take_share": 0.04,
                   "basket_floor_share": None})
        check("смена порога корзины отставляет книгу",
              moved is not None and ".rules-v1" in moved, str(moved))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_sit_absorb_lives_in_one_module():
    """Поглощение живых событий: и сборщик, и цикл зовут один код.

    Просьба владельца — pnl сразу после закрытия. Проверяются рабочие
    свойства: событие входа становится строкой выбора, событие выхода
    — строкой разбора с временем и ценой момента; повторный вызов не
    находит ничего (превращённое отсеивается чтением самих файлов);
    разобранную позицию событие не трогает.
    """
    import shutil
    import tempfile
    import sit_absorb as SA
    import trades as TR

    d = tempfile.mkdtemp()
    lad = {"AUSDT": {"mid": 100.0, "b": [[99.9, 500.0]],
                     "a": [[100.1, 500.0]], "t": 1.0}}
    try:
        with open(os.path.join(d, "entries_live.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps({
                "arm": "gbm", "hour": "2026-08-13-14", "sym": "AUSDT",
                "side": "short", "px": 100.0, "fwd": -50.0,
                "mae": 30.0, "mfe": -90.0, "rr": 3.0, "fwd0": -44.0,
                "noise_bp": 7.0, "eaten": 0.2, "train_seq": 9,
                "at_ts": 1786700000.25}) + "\n")
        n_in, n_out = SA.absorb(d, lambda ss: lad)
        pk = SA.read_jsonl(os.path.join(d, "picks.jsonl"))
        check("вход-событие стал строкой выбора",
              n_in == 1 and n_out == 0 and len(pk) == 1
              and pk[0]["short"][0]["sym"] == "AUSDT"
              and pk[0]["short"][0]["noise_bp"] == 7.0
              and pk[0]["short"][0]["train_seq"] == 9,
              f"{n_in}/{n_out} {pk}")
        check("повторное поглощение не находит ничего",
              SA.absorb(d, lambda ss: lad) == (0, 0))
        with open(os.path.join(d, "exits_live.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps({
                "arm": "gbm", "hour": "2026-08-13-14", "sym": "AUSDT",
                "side": "short", "px": 99.2, "move_bp": -80.0,
                "at_ts": 1786700123.5, "fill": "level",
                "thru_px": 99.15,
                "reason": "цена дошла до обещанной цели"}) + "\n")
        n_in, n_out = SA.absorb(d, lambda ss: lad)
        rv = SA.read_jsonl(os.path.join(d, "review.jsonl"))
        row = rv[0]["rows"][0]
        check("выход-событие стал строкой разбора момента",
              n_out == 1 and row["live"] is True
              and row["exit_ts"] == 1786700123.5
              and row["exit_px"] == 99.2
              and row["reason"] == "цена дошла до обещанной цели",
              str(row))
        # Знак: у шорта падение цены −80 б.п. есть +80 в пользу,
        # минус круг издержек.
        check("нетто шорта — со знаком стороны и с кругом",
              row["got"] == -80.0
              and abs(row["net"] - (80.0 - TR.ROUND_COST_BP)) < 1e-9,
              str(row))
        check("лесенка выхода — из переданной книги",
              row.get("cum", {}).get("mid") == 100.0, str(row.get("cum")))
        # Числа правила тейка-лимитки (v13) обязаны доехать до строки
        # разбора: исполнение по уровню проверяется записью.
        check("исполнение по уровню видно в строке разбора",
              row.get("fill") == "level" and row.get("thru_px") == 99.15,
              str(row))
        check("разобранную позицию событие больше не трогает",
              SA.absorb(d, lambda ss: lad) == (0, 0))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_trade_ids_are_stable():
    """Id сделки: выводится из полей записи и переживает пересборку.

    Просьба владельца — называть сделку коротким именем. Счётчика нет
    намеренно: сделки пересобираются из файлов на каждый запрос, а
    живой вход сканера до часового цикла существует только событием —
    id обязан быть тем же до цикла и после.
    """
    import trades as TR

    t = {"arm": "nn", "hour": "2026-08-13-08", "sym": "TWTUSDT",
         "side": "short", "opened_at": 1786612762.346}
    a = TR.tid_of(t)
    check("id стабилен и короток", a == TR.tid_of(dict(t))
          and len(a) == 7, a)
    check("алфавит читается вслух: base32, ни нулей, ни единиц",
          all(c in "abcdefghijklmnopqrstuvwxyz234567" for c in a), a)
    check("другая секунда — другой id",
          TR.tid_of({**t, "opened_at": 1786612763.0}) != a)
    check("другая рука — другой id",
          TR.tid_of({**t, "arm": "gbm"}) != a)
    pk = [{"arm": "gbm", "hour": "2026-08-01-10",
           "at_ts": 1754042500.0,
           "long": [{"sym": "AAAUSDT", "fwd": 30.0, "px": 100.0}],
           "short": [{"sym": "BBBUSDT", "fwd": -30.0, "px": 50.0}]}]
    tr = TR.build(pk, [], now=1754050000.0)
    check("build штампует id каждой строке",
          tr and all(len(x.get("tid") or "") == 7 for x in tr),
          str([x.get("tid") for x in tr]))
    tr2 = TR.build(pk, [], now=1754060000.0)
    check("пересборка в другой момент даёт те же id",
          [x["tid"] for x in tr] == [x["tid"] for x in tr2])
    check("id разных строк различны",
          len({x["tid"] for x in tr}) == len(tr))


def test_day_brake_math_and_activation():
    """Арифметика дневного тормоза и правило «действует сейчас».

    Порог ВЫВОДИТСЯ из капитала и состава книг, а не повторяется
    числом; активность решает одно правило на файл и на память
    сборщика. Смена START_BALANCE законно сдвинет 300 — тогда это
    ожидание надо пересмотреть вместе с решением владельца, а не
    подогнать молча.
    """
    import trades as TR
    lim = TR.day_brake_limit(5)
    check("порог из капитала: 1 % × 3000 × 2 руки × 5 книг = 300",
          abs(lim - 300.0) < 1e-9
          and abs(lim - TR.DAY_BRAKE_SHARE * TR.START_BALANCE * 2 * 5)
          < 1e-9, str(lim))
    now = 1787900000.0
    day0 = (now // 86400) * 86400
    check("день суммирует только свои моменты денег",
          abs(TR.day_realized(
              [(day0 + 10, -5.0), (day0 - 10, -70.0),
               (day0 + 20, 2.5), (None, -9.0)], now) + 2.5) < 1e-9)
    st = {"at": now - 60, "on": True}
    check("свежее сработавшее — действует",
          TR.day_brake_active(st, now))
    check("устаревшее не действует (fail-open)",
          not TR.day_brake_active({"at": now - 3600, "on": True}, now))
    check("вчерашнее не действует: правило живёт внутри суток",
          not TR.day_brake_active({"at": day0 - 100, "on": True},
                                  day0 + 100))
    check("тихое не действует",
          not TR.day_brake_active({"at": now - 60, "on": False}, now))
    check("None — тормоз неизвестен и не действует",
          not TR.day_brake_active(None, now))


def test_mem_holders_are_named_when_training_is_deferred():
    """При откладывании обучения по памяти лог называет держателей.

    Пять суток строк «отложено по памяти» (30.09 → 04.10) не назвали
    виновника — рост сборщика нашёлся ручным замером.
    """
    import train as T
    ps = ["  RSS ELAPSED COMMAND",
          "2506752  90360 .venv/bin/python research/b1_book/collect.py --http 8765",
          "1153024  88200 .venv/bin/python research/s8_loop/train.py",
          " 313344 6048240 claude --continue",
          "  51200 404000 /usr/lib/systemd/systemd-journald",
          "мусор"]
    ln = T.mem_holders_line(ps, n=3)
    check("первые три по RSS, в МБ и часах, с командой",
          ln == "держат память (RSS, возраст): 2448 МБ 25.1 ч .venv/bin/python "
                "research/b1_book/collect.py --http 8765 | 1126 МБ 24.5 ч "
                ".venv/bin/python research/s8_loop/train.py | 306 МБ 1680.1 ч "
                "claude --continue", ln)
    check("пустой ps — сказано, а не пусто",
          T.mem_holders_line([]) == "держат память (RSS, возраст): ps пуст")
    check("живой ps читается", "МБ" in T.mem_holders_line() or "не измерено" in T.mem_holders_line())


def test_training_runs_on_a_cadence_not_every_hour():
    """Обучение ушло из ЧАСОВОГО пути на объявленную каденцию.

    Замер `cycle_health` (2026-08-31): цикл перевалил за час 08-23 и с
    08-25 не укладывался ни разу — медиана 6025 с при 3600, прогонов в
    сутки 10–12 вместо 24, то есть половина часов оставалась без
    свежего листа и без цикловых выходов, а исполняет их живой
    исполнитель настоящими деньгами. Из 5207 с обучение занимало 3990,
    канарейка 1142, книги — 26.

    Проверяется обе стороны: в свежий час обучения НЕТ, но книги,
    разбор и лист идут и час записан в журнал своим видом; когда веса
    старше каденции — обучение возвращается. Односторонняя проверка
    пропустила бы цикл, который перестал обучаться совсем.
    """
    import train as T

    orig_fit, orig_nn, orig_arms = T.gbm.fit, T.nn.fit, T.ARMS
    T.gbm.fit = (lambda x, y, seed, **kw:
                 orig_fit(x, y, seed, n_trees=25, **kw))
    T.nn.fit = (lambda x, y, seed, **kw:
                orig_nn(x, y, seed, epochs=4, **kw))
    T.ARMS = (("gbm", T.gbm.fit), ("nn", T.nn.fit))
    md_was = T.MODEL_DIR
    mem_was = T.mem_available_mb
    try:
        # Предикат — числом, четырьмя ветками. Час назад при каденции
        # 24 — рано, 25 часов назад — пора; будущее время обязано
        # считаться поводом обучить, иначе переставленные часы держали
        # бы веса необновлёнными вечно.
        now = time.time()
        def at(dh):
            return {"trained_at": datetime.fromtimestamp(
                now - dh * 3600, timezone.utc).isoformat(
                    timespec="seconds")}
        check("час назад при каденции 24 — не пора",
              T.train_due(at(1), now, 24)[0] is False,
              str(T.train_due(at(1), now, 24)))
        check("25 часов назад — пора",
              T.train_due(at(25), now, 24)[0] is True,
              str(T.train_due(at(25), now, 24)))
        check("весов нет — пора, и причина названа",
              T.train_due(None, now, 24) == (
                  True, "весов прошлого цикла нет"),
              str(T.train_due(None, now, 24)))
        # Гейт памяти — тем же предикатом: ниже порога обучение
        # откладывается с причиной, мера отсутствует — идём и говорим.
        check("память ниже порога — обучение отложено, причина с числами",
              T.train_mem_ok(1500, 3072) == (
                  False, "память: доступно 1500 МБ при пороге 3072 — рядом "
                         "другие прогоны, обучение отложено на час"),
              str(T.train_mem_ok(1500, 3072)))
        check("памяти хватает — идём",
              T.train_mem_ok(3072, 3072)[0] is True)
        check("меры нет — идём без гейта, и это сказано",
              T.train_mem_ok(None, 3072) == (
                  True, "память не измерена (/proc недоступен) — иду без гейта"))
        check("порог читается из модуля в момент вызова",
              T.train_mem_ok(T.TRAIN_MEM_MIN_MB - 1)[0] is False
              and T.train_mem_ok(T.TRAIN_MEM_MIN_MB)[0] is True)
        check("время обучения в будущем — пора",
              T.train_due(at(-5), now, 24)[0] is True,
              str(T.train_due(at(-5), now, 24)))

        d = tempfile.mkdtemp()
        sd = os.path.join(d, "summary")
        _write_summaries(sd, D=260)
        T.MODEL_DIR = os.path.join(d, "model")
        check("первый цикл обучается: весов ещё нет",
              T.cycle(sd, lambda m: None, book_root=None))
        mp = os.path.join(T.MODEL_DIR, "manifest.json")
        man1 = json.load(open(mp, encoding="utf-8"))
        wp = os.path.join(T.MODEL_DIR, "weights_gbm_fwd_4h.pkl")
        mt1 = os.path.getmtime(wp)
        pf = os.path.join(T.MODEL_DIR, "picks.jsonl")
        n1 = sum(1 for _ in open(pf, encoding="utf-8"))

        # Следующий час: веса свежие — обучения быть не должно.
        _write_summaries(sd, D=300)
        ok2 = T.cycle(sd, lambda m: None, book_root=None)
        check("в свежий час цикл не обучается", ok2 is False, str(ok2))
        man2 = json.load(open(mp, encoding="utf-8"))
        check("номер обучения не сдвинулся",
              man2["train_seq"] == man1["train_seq"],
              f"{man2['train_seq']} против {man1['train_seq']}")
        check("веса не переписаны", os.path.getmtime(wp) == mt1, "")
        n2 = sum(1 for _ in open(pf, encoding="utf-8"))
        check("книги при этом отработали: выборы нового часа записаны",
              n2 > n1, f"{n2} при прежних {n1}")
        lg = [json.loads(x) for x in open(
            os.path.join(T.MODEL_DIR, "train_log.jsonl"),
            encoding="utf-8") if x.strip()]
        check("часовой цикл записан в журнал СВОИМ видом",
              lg[-1].get("kind") == "books"
              and lg[0].get("kind") == "train",
              str([r.get("kind") for r in lg]))
        check("часовая строка несёт секунды по шагам",
              (lg[-1].get("steps_sec") or {}).get("книги") is not None
              and "обучение" not in (lg[-1].get("steps_sec") or {}),
              str(lg[-1].get("steps_sec")))
        lr = json.load(open(os.path.join(T.MODEL_DIR, "last_run.json"),
                            encoding="utf-8"))
        check("исход часа назвал причину пропуска словами",
              lr.get("train_due") is False and "каденции"
              in str(lr.get("train_why")), str(lr))

        # Веса состарились — обучение обязано вернуться.
        man2["trained_at"] = datetime.fromtimestamp(
            time.time() - (T.TRAIN_EVERY_H + 1) * 3600,
            timezone.utc).isoformat(timespec="seconds")
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(man2, f)
        # Пора по каденции, но памяти нет: обучение ОТКЛАДЫВАЕТСЯ, книги
        # часа при этом записаны, причина — числом в исходе. Это гейт
        # 02.10: без него попытка стоила 50 минут и смерти цикла от ядра.
        _write_summaries(sd, D=320)
        T.mem_available_mb = lambda: 100
        ok3 = T.cycle(sd, lambda m: None, book_root=None)
        check("без памяти обучение отложено, цикл жив", ok3 is False, str(ok3))
        lr = json.load(open(os.path.join(T.MODEL_DIR, "last_run.json"),
                            encoding="utf-8"))
        check("исход назвал отложенное по памяти обучение числом",
              lr.get("train_deferred_mem") is True
              and "доступно 100 МБ" in str(lr.get("train_why")), str(lr))
        check("веса при откладывании не тронуты",
              json.load(open(mp, encoding="utf-8"))["train_seq"]
              == man1["train_seq"])
        n3 = sum(1 for _ in open(pf, encoding="utf-8"))
        check("книги часа при откладывании записаны", n3 > n2, f"{n3} / {n2}")
        T.mem_available_mb = mem_was
        _write_summaries(sd, D=340)
        check("состарившиеся веса возвращают обучение",
              T.cycle(sd, lambda m: None, book_root=None))
        man3 = json.load(open(mp, encoding="utf-8"))
        check("номер обучения вырос",
              man3["train_seq"] == man1["train_seq"] + 1,
              f"{man3['train_seq']} против {man1['train_seq']}")
    finally:
        T.gbm.fit, T.nn.fit, T.ARMS = orig_fit, orig_nn, orig_arms
        T.MODEL_DIR = md_was
        T.mem_available_mb = mem_was
        shutil.rmtree(d, ignore_errors=True)


def test_day_brake_blocks_entries_not_reviews():
    """Сквозной цикл: тормоз закрывает ВХОДЫ часовых книг, не разбор.

    Дорога до вызова, а не только формула (урок Rust-проверки): цикл с
    файлом тормоза не пишет ни одного нового выбора, пишет журнал
    тормоза и остаётся успешным; устаревший файл не тормозит —
    сборщик мог стоять, и молча замереть без входов было бы отказом,
    неотличимым от тишины.
    """
    import train as T
    import trades as TR

    orig_fit, orig_nn, orig_arms = T.gbm.fit, T.nn.fit, T.ARMS
    T.gbm.fit = (lambda x, y, seed, **kw:
                 orig_fit(x, y, seed, n_trees=25, **kw))
    T.nn.fit = (lambda x, y, seed, **kw:
                orig_nn(x, y, seed, epochs=4, **kw))
    T.ARMS = (("gbm", T.gbm.fit), ("nn", T.nn.fit))
    md_was = T.MODEL_DIR
    # Тест про ТОРМОЗ, а не про каденцию: три цикла подряд обязаны
    # пройти полностью, иначе второй и третий были бы пропущены по
    # свежести весов и проверять стало бы нечего.
    was_every = T.TRAIN_EVERY_H
    T.TRAIN_EVERY_H = 0
    try:
        d = tempfile.mkdtemp()
        sd = os.path.join(d, "summary")
        _write_summaries(sd, D=260)
        T.MODEL_DIR = os.path.join(d, "model")
        check("подготовительный цикл прошёл",
              T.cycle(sd, lambda m: None, book_root=None))
        pf = os.path.join(T.MODEL_DIR, "picks.jsonl")
        n1 = sum(1 for _ in open(pf, encoding="utf-8"))

        bp = os.path.join(d, TR.DAY_BRAKE_FILE)
        with open(bp, "w", encoding="utf-8") as f:
            json.dump({"at": time.time(), "limit": 300.0,
                       "realized": -312.4, "on": True}, f)
        _write_summaries(sd, D=300)
        check("цикл под тормозом прошёл",
              T.cycle(sd, lambda m: None, book_root=None))
        n2 = sum(1 for _ in open(pf, encoding="utf-8"))
        check("новых выборов под тормозом нет", n2 == n1,
              f"{n2} при прежних {n1}")
        bl = os.path.join(T.MODEL_DIR, "brake_log.jsonl")
        check("журнал тормоза назвал заблокированный час",
              os.path.exists(bl) and any(
                  json.loads(x).get("realized") == -312.4
                  for x in open(bl, encoding="utf-8")), bl)
        # Устаревшее состояние: тормоза нет, входы идут (fail-open).
        with open(bp, "w", encoding="utf-8") as f:
            json.dump({"at": time.time() - 4000, "limit": 300.0,
                       "realized": -312.4, "on": True}, f)
        _write_summaries(sd, D=340)
        check("цикл с устаревшим тормозом прошёл",
              T.cycle(sd, lambda m: None, book_root=None))
        n3 = sum(1 for _ in open(pf, encoding="utf-8"))
        check("устаревший тормоз не запирает входы", n3 > n2,
              f"{n3} при прежних {n2}")
    finally:
        T.TRAIN_EVERY_H = was_every
        T.gbm.fit, T.nn.fit, T.ARMS = orig_fit, orig_nn, orig_arms
        T.MODEL_DIR = md_was




def test_agree_echo_book():
    """Согласное эхо: у источника остаётся ровно пересечение рук.

    Ответ известен заранее: согласны (AAA, long) и (CCC, short) —
    только они и вправе жить в книге; BBB и DDD, взятые одной рукой,
    не существуют ни в выборах, ни в разборах. Разбор источника
    фильтруется до СВОИХ ног — лишняя нога разбора описывала бы
    сделку, которой в книге нет.
    """
    import json as _json
    import tempfile
    import shutil
    import train as T
    import trades as TR

    d = tempfile.mkdtemp()
    logs = []
    log = logs.append
    hour = "2026-08-31-01"
    t0 = TR.hour_end(hour)

    def leg(sym):
        return {"sym": sym, "fwd": 40.0, "px": 100.0}

    def rvrow(sym, side):
        return {"sym": sym, "side": side, "expected": 40.0,
                "got": 12.0, "net": 1.0}

    src = os.path.join(d, "model_h24")
    dst = os.path.join(d, "model_h24a")
    try:
        os.makedirs(src)
        with open(os.path.join(src, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(_json.dumps(
                {"arm": "gbm", "hour": hour, "at_ts": t0 + 300.0,
                 "long": [leg("AAAUSDT"), leg("BBBUSDT")],
                 "short": [leg("CCCUSDT")]},
                ensure_ascii=False) + "\n")
            f.write(_json.dumps(
                {"arm": "nn", "hour": hour, "at_ts": t0 + 300.0,
                 "long": [leg("AAAUSDT")],
                 "short": [leg("CCCUSDT"), leg("DDDUSDT")]},
                ensure_ascii=False) + "\n")
        with open(os.path.join(src, "review.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(_json.dumps(
                {"arm": "gbm", "hour": hour, "cost_bp": 11.0,
                 "at_ts": t0 + 25 * 3600.0,
                 "rows": [rvrow("AAAUSDT", "long"),
                          rvrow("BBBUSDT", "long"),
                          rvrow("CCCUSDT", "short")]},
                ensure_ascii=False) + "\n")
            f.write(_json.dumps(
                {"arm": "nn", "hour": hour, "cost_bp": 11.0,
                 "at_ts": t0 + 25 * 3600.0,
                 "rows": [rvrow("AAAUSDT", "long"),
                          rvrow("CCCUSDT", "short"),
                          rvrow("DDDUSDT", "short")]},
                ensure_ascii=False) + "\n")
        T.agree_echo_cycle(dst, src, hour, 24, log)
        pks = T._read_jsonl(os.path.join(dst, "picks.jsonl"))
        check("выборов два — по одному на руку", len(pks) == 2,
              str(len(pks)))
        by = {(p["arm"]): p for p in pks}
        check("у деревьев остались ровно согласные ноги",
              [g["sym"] for g in by["gbm"]["long"]] == ["AAAUSDT"]
              and [g["sym"] for g in by["gbm"]["short"]]
              == ["CCCUSDT"], str(by.get("gbm")))
        check("одиночная нога сети (DDD) не существует",
              all(g["sym"] != "DDDUSDT"
                  for p in pks for sd in ("long", "short")
                  for g in p.get(sd) or []), "")
        check("сколько отфильтровано — числом в записи",
              by["gbm"].get("agree_kept") == [2, 3]
              and by["nn"].get("agree_kept") == [2, 3],
              str([p.get("agree_kept") for p in pks]))
        rvs = T._read_jsonl(os.path.join(dst, "review.jsonl"))
        check("разборы скопированы по одному на руку",
              len(rvs) == 2, str(len(rvs)))
        check("разбор отфильтрован до своих ног",
              all(sorted((r["sym"], r["side"]) for r in rv["rows"])
                  == [("AAAUSDT", "long"), ("CCCUSDT", "short")]
                  for rv in rvs), str(rvs))
        # Повторный проход не двоит ни выборов, ни разборов.
        T.agree_echo_cycle(dst, src, hour, 24, log)
        check("повтор не двоит",
              len(T._read_jsonl(os.path.join(dst, "picks.jsonl")))
              == 2 and
              len(T._read_jsonl(os.path.join(dst, "review.jsonl")))
              == 2, "")
        check("счёт книги пересобран",
              os.path.exists(os.path.join(dst, "account_gbm.json")),
              "")
        tr = TR.build(T._read_jsonl(os.path.join(dst, "picks.jsonl")),
                      T._read_jsonl(os.path.join(dst,
                                                 "review.jsonl")),
                      now=t0 + 26 * 3600.0, hold_h=24)
        check("сделки книги — четыре согласные ноги, все закрыты",
              len(tr) == 4 and all(t["state"] == "закрыта"
                                   for t in tr)
              and {t["sym"] for t in tr}
              == {"AAAUSDT", "CCCUSDT"},
              str([(t["sym"], t["state"]) for t in tr]))
        # Час без единого согласия: выбор не пишется вовсе — пустая
        # строка выдавала бы решение, которого не было.
        src2 = os.path.join(d, "src2")
        dst2 = os.path.join(d, "dst2")
        os.makedirs(src2)
        with open(os.path.join(src2, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(_json.dumps(
                {"arm": "gbm", "hour": hour, "at_ts": t0 + 300.0,
                 "long": [leg("AAAUSDT")], "short": []},
                ensure_ascii=False) + "\n")
            f.write(_json.dumps(
                {"arm": "nn", "hour": hour, "at_ts": t0 + 300.0,
                 "long": [leg("BBBUSDT")], "short": []},
                ensure_ascii=False) + "\n")
        T.agree_echo_cycle(dst2, src2, hour, 24, log)
        check("час без согласия не пишет выбора",
              not T._read_jsonl(os.path.join(dst2, "picks.jsonl")),
              "")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_archived_books_take_no_entries():
    """Архив 28.12: снятая книга входов не берёт, живая идёт как шла.

    Два прохода одного и того же синтетического мира: контрольный — на
    реестре без снятий, второй — на боевом. Сравнение с контролем
    обязательно: «у главной книги нет выборов» без него неотличимо от
    «цикл не дошёл до книг».
    """
    import train as T
    import synth

    def picks_of(md, sfx):
        try:
            with open(os.path.join(md + sfx, "picks.jsonl"), encoding="utf-8") as f:
                return [json.loads(x) for x in f]
        except OSError:
            return []

    def one(registry, cands_removed):
        sd = tempfile.mkdtemp(prefix="arch-")
        md = os.path.join(tempfile.mkdtemp(), "m")
        keep = (T.MODEL_DIR, T.PRETEST, T.ARMS, T.gbm.fit, T.nn.fit,
                _BK.REGISTRY, _BK.CANDIDATES_REMOVED)
        T.MODEL_DIR, T.PRETEST = md, True
        T.gbm.fit = (lambda x, y, seed, **kw: keep[3](x, y, seed, n_trees=12, **kw))
        T.nn.fit = (lambda x, y, seed, **kw: keep[4](x, y, seed, epochs=3, **kw))
        T.ARMS = (("gbm", T.gbm.fit),)
        _BK.REGISTRY, _BK.CANDIDATES_REMOVED = registry, cands_removed
        logs = []
        try:
            synth.write_summaries(sd, D=80)
            T.cycle(sd, logs.append, book_root=None)
            out = {sfx: picks_of(md, sfx) for sfx in ("", "_h24", "_h24z", "_h24b", "_h24a")}
            try:
                with open(os.path.join(md + "_sit", "scan_sheet.json"), encoding="utf-8") as f:
                    out["sheet"] = json.load(f).get("books") or []
            except (OSError, ValueError):
                out["sheet"] = None
            out["man"] = os.path.exists(os.path.join(md, "manifest.json"))
            out["bad"] = [x for x in logs if "не сведена" in x]
            return out
        finally:
            (T.MODEL_DIR, T.PRETEST, T.ARMS, T.gbm.fit, T.nn.fit,
             _BK.REGISTRY, _BK.CANDIDATES_REMOVED) = keep
            shutil.rmtree(sd, ignore_errors=True)
            shutil.rmtree(os.path.dirname(md), ignore_errors=True)

    ctl = one(_BK.REGISTRY, None)
    arc = one(_LIVE_REGISTRY, _LIVE_CANDS_REMOVED)
    check("контроль: главная книга и книга 24 ч берут входы",
          len(ctl[""]) > 0 and len(ctl["_h24"]) > 0, f"{len(ctl[''])} {len(ctl['_h24'])}")
    check("контроль: пара в σ и эхо берут входы",
          len(ctl["_h24z"]) > 0 and len(ctl["_h24b"]) > 0,
          f"{len(ctl['_h24z'])} {len(ctl['_h24b'])}")
    check("архив: главная книга входов не берёт", arc[""] == [], str(len(arc[""])))
    check("архив: пара в σ, корзинная и согласная входов не берут",
          arc["_h24z"] == [] and arc["_h24b"] == [] and arc["_h24a"] == [],
          f"{len(arc['_h24z'])} {len(arc['_h24b'])} {len(arc['_h24a'])}")
    check("архив: книга 24 ч берёт те же входы, что в контроле",
          [(p["arm"], p["hour"], [g["sym"] for g in p.get("short") or []]) for p in arc["_h24"]]
          == [(p["arm"], p["hour"], [g["sym"] for g in p.get("short") or []]) for p in ctl["_h24"]]
          and len(arc["_h24"]) > 0, f"{len(arc['_h24'])} против {len(ctl['_h24'])}")
    check("архив: цикл дошёл до конца — манифест главной книги записан, книги сведены",
          arc["man"] and not arc["bad"], str(arc["bad"])[:300])
    check("контроль: в листе сканера пометок архива нет",
          ctl["sheet"] is not None and not any(b.get("archived") for b in ctl["sheet"]), str(ctl["sheet"])[:200])
    check("архив: в листе сканера те же книги, все с пометкой архива, служебного поля нет",
          arc["sheet"] is not None and [b["dir"] for b in arc["sheet"]] == [b["dir"] for b in ctl["sheet"]]
          and len(arc["sheet"]) >= 4 and all(b.get("archived") is True for b in arc["sheet"])
          and not any("_removed" in b for b in arc["sheet"] + ctl["sheet"]), str(arc["sheet"])[:300])


def test_train_window_keeps_last_days_by_hour_label():
    """Окно обучения (03.12): по меткам часов сетки — последние `days` суток,
    виды без копий, срез одинаков у признаков, целей, годности и сетки;
    короткая сетка и 0 — без среза."""
    import numpy as np
    import train as T
    from datetime import datetime, timedelta
    t0 = datetime(2026, 9, 1)
    grid = [(t0 + timedelta(hours=h)).strftime("%Y-%m-%d-%H") for h in range(100 * 24)]
    S, H, F = 3, len(grid), 2
    x = np.arange(S * H * F, dtype=float).reshape(S, H, F)
    tg = {"fwd_4h": np.ones((S, H))}
    el = np.ones((S, H), dtype=bool)
    xw, tw, ew, gw = T.train_window(x, tg, el, grid, days=60)
    ok = (len(gw) == 60 * 24 and gw[-1] == grid[-1] and xw.shape == (S, 60 * 24, F)
          and tw["fwd_4h"].shape == (S, 60 * 24) and ew.shape == (S, 60 * 24)
          and np.shares_memory(xw, x) and xw[0, 0, 0] == x[0, H - 60 * 24, 0])
    check("окно обучения: последние 60 суток по меткам, виды без копий", ok,
          str((len(gw), xw.shape, gw[0])))
    a = T.train_window(x, tg, el, grid[:10 * 24][:], days=60)
    check("окно обучения: сетка короче окна — без среза", a[0] is x)
    b = T.train_window(x, tg, el, grid, days=0)
    check("окно обучения: 0 суток — без среза", b[0] is x and b[3] is grid)


def main():
    print("сводка часа")
    test_summary_censors_bands_by_reach()
    test_summary_tape()
    test_summary_roundtrip_through_store()
    test_run_resumes_by_content()
    print("заглядывание")
    test_no_lookahead_any_feature()
    print("путь")
    test_forward_path_exact()
    print("формации")
    test_formations_semantics()
    print("новые пакеты: metrics/liq, время, лидер, сектор")
    test_metrics_liq_in_summary()
    test_context_features()
    print("сечение и цели")
    test_eligibility_floor()
    test_eligibility_by_coverage()
    test_targets_shapes_and_direction()
    test_sigma_targets_exist_on_every_horizon()
    test_non_crypto_split_by_book_kind()
    test_fixed_risk_sizing_equalises_dollar_risk()
    test_no_outcome_returns_principal()
    test_basket_echo_books()
    test_basket_only_book()
    test_agree_echo_book()
    test_fresh_sit_version_for_echo_books()
    test_sit_absorb_lives_in_one_module()
    test_trade_ids_are_stable()
    test_entry_floor_gates_the_main_book()
    test_books_order_by_their_own_sigma()
    test_book_archives_when_the_order_changes()
    test_repair_returns_the_model_and_leaves_the_book()
    test_adopting_the_same_book_keeps_its_history()
    print("цикл переобучения")
    test_one_name_one_position()
    test_merge_adds_shows_one_position()
    test_name_cap_and_inv_risk_sizing()
    test_zero_length_trade_returns_its_money()
    test_rank_key_reorders_the_section()
    test_retry_when_not_trained()
    test_readiness_is_written_before_training()
    test_canary_not_computed_is_not_a_pass()
    test_report_flags_manifest_from_a_previous_run()
    test_capital_returns_before_it_is_redeployed()
    test_cash_returns_when_the_review_is_written()
    test_rr_filter_is_one_definition_and_recounts_money()
    test_sverka_pairs_cash_reject_with_zero_size()
    test_picks_never_take_non_crypto()
    test_flat_names_are_measured_not_listed()
    test_flat_name_never_reaches_the_scanner_sheet()
    test_horizon_books_review_with_their_own_target()
    test_situational_book_enters_and_exits_by_situation()
    test_pretest_comes_after_the_summary_is_written()
    test_hourly_cycle_wakes_on_the_hour()
    test_account_is_one_capital_at_leverage_one()
    test_unrealised_never_mixes_with_realised()
    test_exposure_covers_all_open_and_leverage_is_named()
    test_execution_is_walked_through_the_recorded_book()
    test_backfill_recovers_the_book_for_old_trades()
    test_entry_gift_is_measured_before_it_is_removed()
    test_both_ends_of_the_path_are_recorded_and_mirrored()
    test_drawdown_is_measured_not_inferred_from_the_outcome()
    test_drawdown_is_reported_against_the_deposit()
    test_pretest_hedges_with_beta_one_and_keeps_books_apart()
    test_worst_open_book_is_not_the_worst_trade()
    test_sign_counts_only_trades_that_reached_a_level()
    test_summary_splits_pnl_by_side()
    test_account_drawdown_counts_open_positions()
    test_entry_price_is_recovered_from_summaries()
    test_unrealised_marks_open_positions_only()
    test_awaiting_review_is_not_a_lost_outcome()
    test_entry_is_the_close_of_the_signal_hour()
    test_one_pick_per_arm_and_hour()
    test_archived_books_take_no_entries()
    test_trades_close_on_an_hourly_cycle()
    test_adverse_path_matches_the_side()
    test_percent_is_the_display_unit()
    test_pretest_runs_where_live_refuses_and_stays_apart()
    test_probe_never_touches_live_model()
    test_novelty_measure()
    test_nn_zpack_bit_for_bit()
    test_nn_learns_and_sees_missing()
    test_think_words()
    test_load_matrices_grid_is_continuous()
    test_load_matrices_streams_bit_for_bit()
    test_live_ic_survives_hourly_retraining()
    test_live_ic_shown_as_median_not_last_hour()
    test_declared_candidate_gets_a_live_book()
    test_a_strategy_keeps_its_own_deposit()
    test_a_book_dropped_from_the_composition_is_retired()
    test_candidate_books_are_not_written_by_a_sandbox_run()
    test_train_cycle_end_to_end()
    test_low_rr_book_is_declared_with_a_ceiling()
    test_books_run_before_training_on_prev_weights()
    print("дневной тормоз")
    test_day_brake_math_and_activation()
    test_mem_holders_are_named_when_training_is_deferred()
    test_training_runs_on_a_cadence_not_every_hour()
    test_day_brake_blocks_entries_not_reviews()
    test_train_window_keeps_last_days_by_hour_label()
    print()
    if FAILED:
        print(f"ПАДЕНИЙ: {len(FAILED)} — {', '.join(FAILED)}")
        raise SystemExit(1)
    print("все проверки прошли")


if __name__ == "__main__":
    main()
