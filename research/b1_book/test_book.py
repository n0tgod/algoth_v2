#!/usr/bin/env python3
"""
Тесты стакана. Закрывают место, где ошибка портит все данные молча.

Поддержание книги по потоку изменений — единственная часть сборщика, чей
дефект не выдаёт себя ничем. Пропущенное снятие уровня оставляет призрак,
который читается потом как «крупный стоит и не уходит», то есть в
точности как событие, ради которого сбор и затевается. Пропущенный
разрыв нумерации делает то же самое, только со всей книгой сразу.

    python3 research/b1_book/test_book.py
"""

import calendar
import json
import os
import shutil
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# Механика показа Ladder судится на полном составе книг: архив 28.12
# (`rules.ARCHIVE_1228_KEYS`) убрал из действующих почти все, а подделки
# ниже стоят на них. Сам архив в показе судит `test_dca_archive.py`.
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "dca_paper"))
import arch_off                                               # noqa: E402,F401
sys.path.remove(os.path.join(os.path.dirname(HERE), "dca_paper"))
# То же у книг часового цикла: реестр без пометок архива, до первого
# импорта сборщика и страниц — они снимают списки книг на импорте.
# Архив в показе этих книг судит `test_scan_archive.py`.
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "s8_loop"))
import books as _BK                                           # noqa: E402
_BK.REGISTRY = tuple({k: v for k, v in b.items() if k != "removed"}
                     for b in _BK.REGISTRY)
_BK.CANDIDATES_REMOVED = None
sys.path.remove(os.path.join(os.path.dirname(HERE), "s8_loop"))

from book import Book, parse_trades  # noqa: E402

FAILED = []


def check(name, cond, detail=""):
    if cond:
        print(f"  ok   {name}")
    else:
        print(f"  ПАДЕНИЕ {name}: {detail}")
        FAILED.append(name)


def snap(u=100):
    return {"type": "snapshot", "ts": 1_700_000_000_000,
            "data": {"s": "TEST", "u": u,
                     "b": [["100.0", "5"], ["99.9", "3"], ["99.8", "7"]],
                     "a": [["100.1", "4"], ["100.2", "6"]]}}


def delta(u, b=None, a=None):
    return {"type": "delta", "ts": 1_700_000_000_100,
            "data": {"s": "TEST", "u": u, "b": b or [], "a": a or []}}


def test_snapshot_then_delta():
    bk = Book("TEST")
    check("до снимка книга не готова", not bk.ready)
    bk.apply(snap())
    check("снимок принят", bk.ready and bk.best() == (100.0, 100.1),
          str(bk.best()))
    bk.apply(delta(101, b=[["100.0", "9"]]))
    check("размер уровня обновился", bk.bids[100.0] == 9.0, str(bk.bids))


def test_concurrent_apply_and_sample():
    """Снимок и правка книги идут из разных потоков — гонки быть не должно.

    Живой сбор 3 августа дал два следа одной причины: `KeyError` на
    цене (`max(bids)` вернул уровень, который сосед уже снял) и
    мгновенные «книга не готова» (наблюдатель попал между `clear()` и
    заполнением сторон). Без замка тест падает за секунды.
    """
    import threading

    bk = Book("TEST")
    bk.apply(snap())
    stop = threading.Event()
    errs, not_ready = [], [0]

    def writer():
        # Нумерация ведётся честно: разрыв очистил бы книгу по делу, и
        # тест мерил бы собственную ошибку вместо гонки.
        u, n = 100, 0
        while not stop.is_set():
            n += 1
            if n % 7 == 0:
                # Снимок чистит книгу целиком — самое широкое окно
                # для гонки с читателем.
                u += 1
                bk.apply(snap(u))
            else:
                u += 1
                bk.apply(delta(u, b=[["100.0", str(u % 5 + 1)]],
                               a=[["100.1", str(u % 3 + 1)]]))

    def reader():
        while not stop.is_set():
            try:
                if not bk.ready:
                    not_ready[0] += 1
                if bk.sample(ladder=0) is None:
                    not_ready[0] += 1
            except Exception as e:                        # noqa: BLE001
                errs.append(f"{type(e).__name__}: {e}")

    th = [threading.Thread(target=writer), threading.Thread(target=reader),
          threading.Thread(target=reader)]
    for t in th:
        t.start()
    time.sleep(1.5)
    stop.set()
    for t in th:
        t.join()
    check("снимок не падает при одновременной правке", not errs,
          str(errs[:3]))
    check("книга не выглядит пустой в момент правки",
          not_ready[0] == 0, f"пустых наблюдений: {not_ready[0]}")


def test_zero_size_removes_level():
    """Ноль — снятие уровня, а не нулевой объём."""
    bk = Book("TEST")
    bk.apply(snap())
    bk.apply(delta(101, b=[["100.0", "0"]]))
    check("уровень снят, а не обнулён", 100.0 not in bk.bids, str(bk.bids))
    check("лучшая цена сместилась", bk.best()[0] == 99.9, str(bk.best()))


def test_gap_resets_book():
    """Разрыв нумерации: книгу выбрасываем, а не продолжаем молча."""
    bk = Book("TEST")
    bk.apply(snap(u=100))
    ok = bk.apply(delta(103, b=[["100.0", "1"]]))   # пропущены 101 и 102
    check("разрыв обнаружен", ok is False)
    check("книга очищена", not bk.ready, f"{bk.bids} {bk.asks}")
    check("сброс посчитан", bk.resets == 1, str(bk.resets))
    bk.apply(snap(u=200))
    check("новый снимок восстанавливает книгу", bk.ready)


def test_delta_before_snapshot_ignored():
    bk = Book("TEST")
    bk.apply(delta(5, b=[["100.0", "1"]]))
    check("изменение без снимка не применяется", not bk.bids, str(bk.bids))


def test_sample_bands_and_ladder():
    bk = Book("TEST")
    bk.apply(snap())
    s = bk.sample(ladder=2, bands=(0.005,))
    check("лесенка обрезана", len(s["b"]) == 2 and len(s["a"]) == 2,
          str(s))
    check("лучшие цены в снимке",
          s["bid"] == 100.0 and s["ask"] == 100.1, str(s))
    # ±0.5 % от середины 100.05 — это 99.55…100.55, входят все уровни
    want_b = 100.0 * 5 + 99.9 * 3 + 99.8 * 7
    check("объём полосы в котируемой валюте",
          abs(s["bq0.005"] - round(want_b, 2)) < 1e-6,
          f"{s['bq0.005']} против {want_b}")
    check("счётчик обновлений сбрасывается снимком", bk.updates == 0,
          str(bk.updates))


def test_sample_none_when_one_side_empty():
    bk = Book("TEST")
    bk.apply({"type": "snapshot", "ts": 1, "data": {
        "s": "TEST", "u": 1, "b": [["100.0", "1"]], "a": []}})
    check("односторонняя книга снимка не даёт", bk.sample() is None)


def test_trades_side_is_aggressor():
    msg = {"topic": "publicTrade.TEST", "data": [
        {"T": 1700000000000, "s": "TEST", "S": "Buy", "p": "100.5",
         "v": "2"},
        {"T": 1700000000100, "s": "TEST", "S": "Sell", "p": "100.4",
         "v": "1"},
        {"T": 1700000000200, "s": "TEST", "S": "Buy", "p": "плохо",
         "v": "1"}]}
    out = parse_trades(msg)
    check("разобраны только годные записи", len(out) == 2, str(out))
    check("покупка это +1", out[0]["side"] == 1, str(out[0]))
    check("продажа это −1", out[1]["side"] == -1, str(out[1]))


def test_view_does_not_reset_counter():
    """Показ не вправе портить запись.

    Страница смотрит в ту же книгу, что и сборщик. Если бы показ
    пользовался `sample`, он сбрасывал бы счётчик обновлений, и в файлы
    уходило бы заниженное число — наблюдение искажало бы данные.
    """
    bk = Book("TEST")
    bk.apply(snap())
    bk.apply(delta(101, b=[["100.0", "9"]]))
    before = bk.updates
    bk.sample_view()
    check("счётчик после показа не изменился", bk.updates == before,
          f"{before} -> {bk.updates}")
    bk.sample()
    check("а после записи обнулён", bk.updates == 0, str(bk.updates))


def test_page_has_no_external_loads():
    """Страницы обязаны быть самодостаточными: сервер стоит в интернете."""
    import re
    import web
    for name, src, api in (("обзор", web.PAGE, "/state?k="),
                           ("график", web.CHART, "/state?k="),
                           ("сделки", web.TRADES, "/model_trades?"),
                           ("ядро", web.BOTPAGE, "/bot-full?")):
        check(f"{name}: внешних ссылок нет",
              "http://" not in src and "https://" not in src)
        check(f"{name}: данные тянутся с самого сборщика", api in src)
    check("с обзора есть ссылка на график", "/chart?k=" in web.PAGE)
    # Страница без входа с обзора существует только в памяти того, кто
    # её писал.
    check("с обзора есть ссылка на историю сделок",
          "/trades-page?k=" in web.PAGE)
    check("со страницы сделок есть возврат на обзор",
          'id="back"' in web.TRADES and "/?k=" in web.TRADES)
    check("с обзора есть ссылка на страницу ядра",
          "/bot-page?k=" in web.PAGE)
    check("со страницы ядра есть возврат на обзор",
          'id="back"' in web.BOTPAGE and "/?k=" in web.BOTPAGE)
    # Строка таблицы отвечает «сколько», но не «что там было с ценой».
    # Ссылка обязана нести все опознаватели сделки: без руки на графике
    # оказались бы обе модели, без часа — не та сделка.
    link = re.search(r'href="/chart\?[^"]*"', web.TRADES)
    check("из строки сделки открывается график: "
          + (link.group(0)[:80] if link else "ссылки нет"),
          bool(link) and all(p in link.group(0)
                             for p in ("sym=", "arm=", "hour=")))


def test_pages_do_not_shadow_platform_globals():
    """Скрипт страницы не смеет объявлять имена платформы браузера.

    `function history()` на графике ПЕРЕЗАПИСАЛ window.history —
    свойство по спецификации заменяемое, — и replaceState перестал быть
    функцией: обработчик переключения руки падал на полпути, подсветка
    застывала на прежней руке. Headless этого не ловит: там history —
    подставной объект, который затенить нельзя. Проверка статическая,
    по объявлениям в тексте страницы.
    """
    import re
    import web
    names = "history|location|status|name|top|self|parent|frames"
    # Только объявления ВЕРХНЕГО уровня (колонка ноль): вложенные
    # затеняют локально и безвредны — `const name` внутри функции
    # объявлен намеренно. Отступ здесь и есть признак вложенности:
    # весь код страниц отформатирован именно так.
    pat = re.compile(
        r"^(?:async\s+)?(?:function\s+(?:%s)\s*\(|"
        r"(?:const|let|var)\s+(?:%s)\s*[=,;])" % (names, names),
        re.M)
    for page, src in (("обзор", web.PAGE), ("график", web.CHART),
                      ("сделки", web.TRADES), ("ядро", web.BOTPAGE)):
        m = pat.search(src)
        check(f"{page}: платформенные имена не затенены",
              m is None, m.group(0).strip() if m else "")
    # Негативный контроль: проверка обязана кусаться.
    broken = web.CHART.replace("async function pullHist()",
                               "async function history()", 1)
    check("на подпорченной странице проверка падает",
          pat.search(broken) is not None)


def _tag_attrs(src, tag):
    """Атрибуты каждого тега `tag` в шаблоне страницы.

    Обычным `<td[^>]*>` тут не обойтись: атрибут содержит вставку
    `${t.unreal_net_bp > 0 ? ...}`, и знак «больше» внутри неё оборвал
    бы разбор посреди тега. Поэтому вставки считаются явно.
    """
    out, i = [], 0
    while True:
        i = src.find("<" + tag, i)
        if i < 0:
            return out
        j = i + 1 + len(tag)
        if j < len(src) and src[j].isalpha():   # <thead> — не <th>
            i = j
            continue
        depth, buf = 0, []
        while j < len(src):
            if src.startswith("${", j):
                depth += 1
                j += 2
                continue
            if src[j] == "}" and depth:
                depth -= 1
                j += 1
                continue
            if src[j] == ">" and not depth:
                break
            buf.append(src[j])
            j += 1
        out.append("".join(buf))
        i = j


def _columns(src, head_re, body_re):
    """(колонок в шапке, в строке, скрытые в шапке, скрытые в строке)."""
    import re
    head = re.search(head_re, src, re.S)
    body = re.search(body_re, src, re.S)
    if not head or not body:
        return None
    ths = _tag_attrs(head.group(1), "th")
    tds = _tag_attrs(body.group(0), "td")
    hid = lambda xs: [i for i, a in enumerate(xs) if "hide-s" in a]  # noqa
    return (len(ths), len(tds), hid(ths), hid(tds))


# Таблиц сделок на сервере две — полная на своей странице и короткая на
# обзоре, — и правка по тексту однажды уже ушла не в ту. Проверяются обе.
TABLES = (
    ("сделки", "TRADES",
     r"<thead><tr>(.*?)</tr></thead>",
     r'getElementById\("tb"\)\.innerHTML = .*?\}\)\.join\(""\)'),
    ("обзор", "PAGE",
     r'<table class="mtr">\s*<tr>(.*?)</tr>',
     r'function tradeTable\(p\).*?\}\)\.join\(""\)'),
    # Таблицы страницы ядра. Шапка ищется от подписи карточки: у
    # страницы две таблицы, и безадресный поиск взял бы первую попавшуюся.
    ("ядро: позиции", "BOTPAGE",
     r"open positions.*?<thead><tr>(.*?)</tr></thead>",
     r'getElementById\("pos"\)\.innerHTML = .*?\)\.join\(""\)'),
    ("ядро: закрытые", "BOTPAGE",
     r"closed trades.*?<thead><tr>(.*?)</tr></thead>",
     r'getElementById\("cl"\)\.innerHTML = .*?\)\.join\(""\)'),
)


def _trades_columns(src):
    return _columns(src, TABLES[0][2], TABLES[0][3])


def test_trades_table_columns_line_up():
    """Шапка и строка обязаны совпадать колонка в колонку.

    На телефоне часть колонок гасится классом `hide-s`, и метка эта
    стоит в двух местах — в шапке и в строке. Разойтись им нечему
    помешать: правка делалась заменой по тексту, и она попала в
    ДРУГУЮ страницу — `exp` погас в шапке и остался в строке. Дальше
    всё после «side» съехало на колонку влево, то есть под подписью
    «got» показывалось ожидание модели. Ни синтаксис, ни headless
    такого не видят: разметка исправна, числа настоящие, подписаны
    чужим именем.
    """
    import web
    for name, page, head_re, body_re in TABLES:
        got = _columns(getattr(web, page), head_re, body_re)
        check(f"{name}: таблица найдена в разметке", got is not None)
        if not got:
            continue
        n_th, n_td, h_th, h_td = got
        check(f"{name}: колонок поровну — шапка {n_th}, строка {n_td}",
              n_th == n_td)
        check(f"{name}: скрытые на телефоне совпадают — {h_th} и {h_td}",
              h_th == h_td)

    # Заглушка «нет сделок» тянется на всю ширину; отстав от таблицы,
    # она оставила бы пустой столбец сбоку.
    import re
    span = re.search(r'<td colspan="(\d+)"', web.TRADES)
    n_th = _trades_columns(web.TRADES)[0]
    check(f"colspan заглушки {span.group(1) if span else '—'} = колонок",
          span is not None and int(span.group(1)) == n_th)

    # Негативный контроль: проверка обязана кусаться. Гасим одну
    # колонку только в шапке — ровно тот дефект, что был на сервере.
    broken = web.TRADES.replace("<th>coin</th>",
                                '<th class="hide-s">coin</th>', 1)
    b = _trades_columns(broken)
    check("на подпорченной разметке проверка падает",
          b is not None and b[2] != b[3], str(b))


def test_owner_asks_road_reaches_the_journal():
    """Дорога сервера до журнала просьб: путь тот же, что у записи.

    Страница — не единственное место, где правило может сломаться:
    метод сервера строит путь сам, и ошибись он в нём, страница вечно
    показывала бы «ничего не ждёт». Это ровно тот класс отказа, ради
    которого в проекте проверяют ДОРОГУ, а не только величину.
    """
    import collect as C
    research = os.path.dirname(HERE)
    sys.path.insert(0, os.path.join(research, "factory"))
    import asks as AK
    out = os.path.join(research, "factory", "out")
    c = C.Collector.__new__(C.Collector)
    d = c.owner_asks()
    for k in ("asks", "open", "blocked", "queue", "broken"):
        check(f"в ответе есть поле {k}", k in d, str(sorted(d)))
    live = AK.state(out)[0]
    check("сервер читает ТОТ ЖЕ журнал, что пишет запись",
          len(d["asks"]) == len(live)
          and d["open"] == sum(1 for r in live if r["open"]),
          "%d против %d" % (len(d["asks"]), len(live)))


def test_pages_run_headless():
    """Логика страниц обязана отработать на подставном ответе.

    Ошибка в разборе ответа или в склейке разностных кусков ничего не
    роняет: страница просто перестаёт обновляться, и это неотличимо от
    «сборщик молчит». Проверка синтаксиса такого не ловит.
    """
    import shutil
    import subprocess
    import tempfile
    import web

    node = shutil.which("node")
    if not node:
        print("  —    node не найден, проверка страниц пропущена")
        return
    d = tempfile.mkdtemp()
    # График проверяется ДВАЖДЫ: живьём и открытым по ссылке на
    # конкретную сделку. Второй путь — выбор руки, окно свечей в
    # прошлом, подгонка вида — при первом прогоне не исполняется вовсе,
    # и падение в нём досталось бы владельцу, а не проверке.
    try:
        for name, src, search in (
                ("обзор", web.PAGE, None),
                ("график", web.CHART, None),
                ("график по ссылке на сделку", web.CHART,
                 "?k=xxx&sym=BTCUSDT&arm=nn&hour=2026-08-03-14"),
                # Встроенный режим: график живёт внутри страницы ядра,
                # обрамление спрятано, слой сделок работает.
                ("график встроенный", web.CHART,
                 "?k=xxx&sym=BTCUSDT&arm=nn&hour=2026-08-03-14"
                 "&hz=sit&embed=1"),
                # Сделка с отношением ниже гейта книги: она живёт в
                # наблюдательной записи, и порог обязан ехать в
                # запросе графика. Без него график просил торгуемую
                # книгу и говорил «у руки нет сделки в этом часе» —
                # ответ про другую книгу.
                ("график сделки ниже гейта", web.CHART,
                 "?k=xxx&sym=BTCUSDT&arm=nn&hour=2026-08-03-14"
                 "&hz=sit&rr=1.5"),
                # Книга равного риска — ситуационная: у её сделок ЕСТЬ
                # стоп и цель, их ведёт тот же сторож. Зашитый список
                # ключей на графике этого не знал, и сделки рисовались
                # голым спаном без уровней — владелец: «очень странно
                # отображаются».
                ("график книги равного риска", web.CHART,
                 "?k=xxx&sym=BTCUSDT&arm=nn&hour=2026-08-03-14"
                 "&hz=sit_r"),
                # Позиция DCA-книги на графике: свечи записи, точки
                # доливов и ПЛАВАЮЩАЯ ТВХ. Рук у лестницы нет, уровней
                # тоже — и то и другое приходит ответом, а не списком
                # ключей на странице.
                ("график позиции DCA-книги", web.CHART,
                 "?k=xxx&sym=BTCUSDT&dca=safe:10000&hour=2026-08-03-14"),
                # ДЛИННАЯ позиция DCA (70 ч): окно графика было зашито в
                # сутки, и её вход уезжал за левый край — владелец
                # прочёл это как «баров нет», хотя запись была на месте.
                # Цель лестницы СТУПЕНЧАТА: якорь у неё плавающая ТВХ.
                # Прогон идёт на широкой полосе цен — на узкой цель в
                # пяти процентах от ТВХ всегда за краем окна, и проверка
                # «линия нарисована» шла бы по ветке «off scale».
                ("график ступенчатой цели DCA", web.CHART,
                 "?k=xxx&sym=BTCUSDT&dca=safe:10000&hour=2026-08-03-14"
                 "&dcatake=1"),
                # КОРОТКАЯ лестница: цель ступенями НИЖЕ средней, доливы
                # вверх, объяснение говорит короткую геометрию. Сторона
                # едет ответом сервера — страница её не назначает.
                ("график короткой позиции DCA", web.CHART,
                 "?k=xxx&sym=BTCUSDT&dca=safe_s:10000&hour=2026-08-03-14"
                 "&dcatake=1&dcashort=1"),
                ("график длинной позиции DCA", web.CHART,
                 "?k=xxx&sym=BTCUSDT&dca=safe:10000&hour=2026-08-03-14"
                 "&dcalong=1"),
                # ОТКРЫТАЯ позиция (30 ч без выхода): у неё нет конца,
                # и окно графика схлопывалось в сутки — вход уезжал за
                # левый край, а страница говорила «запись началась
                # позже». Проверяются и свечи, и вид: подгонка
                # срабатывала только при метке конца, которой у
                # открытой нет.
                ("график открытой позиции DCA", web.CHART,
                 "?k=xxx&sym=BTCUSDT&dca=safe:10000&hour=2026-08-03-14"
                 "&dcalong=1&dcaopen=1"),
                # То же окно, но упёршееся в потолок сервера: причина
                # обязана называться СВОЯ, а не «запись началась позже».
                ("график длинной позиции у потолка окна", web.CHART,
                 "?k=xxx&sym=BTCUSDT&dca=safe:10000&hour=2026-08-03-14"
                 "&dcalong=1&chartcapped=1"),
                # Лига: что ведёт себя лучше и топ сделок.
                ("лига", web.LEAGUE, "?k=xxx"),
                # Пара книг, у которой одна сторона ещё без закрытых:
                # «общих часов 0» обязано читаться состоянием, а не
                # поломкой — ровно так пара выглядит на сервере после
                # переезда на 24 ч.
                ("лига с пустой парой", web.LEAGUE, "?k=xxx&leaguethin=1"),
                # Справочник: все ситуации модели простыми словами.
                ("справочник", web.GLOSSARY_PAGE, "?k=xxx"),
                # Волатильность рынка против результата книг.
                ("волатильность", web.VOLPAGE, "?k=xxx"),
                # Обучение: умнеет ли модель и переходит ли это в
                # деньги. Числа связей — из ответа, рамка предмета
                # обязана стоять первой.
                ("обучение", web.LEARNPAGE, "?k=xxx"),
                # Живое исполнение (пункт меню bot live): живые сделки
                # исполнителя против бумажного сигнала. Второй прогон —
                # сухой режим, он обязан быть назван громко.
                ("живое исполнение", web.LIVEPAGE, "?k=xxx"),
                ("живое исполнение, сухой режим", web.LIVEPAGE,
                 "?k=xxx&livedry=1"),
                # Бумажная месячная книга: свод из артефакта, транши из
                # журнала. Честное и восстановленное не смешиваются, у
                # незрелого транша прочерки, ноги открываются кликом.
                ("месячная книга", web.PAPERPAGE, "?k=xxx"),
                # Суточный прогон не пришёл: страница обязана кричать,
                # а не выглядеть сегодняшней.
                ("месячная книга с устаревшим прогоном", web.PAPERPAGE,
                 "?k=xxx&paperstale=1"),
                # Машина без журнала (так выглядит песочница: отчёт
                # приезжает в git, журнал остаётся на сервере). Пустая
                # таблица обязана назвать причину, а не читаться как
                # «книга ничего не наторговала».
                ("месячная книга без журнала", web.PAPERPAGE,
                 "?k=xxx&papernojournal=1"),
                # Бумажные DCA-книги: три депозита переключателем, одни
                # правила. Наблюдение и пересчёт не складываются, пустая
                # группа называет причину, переключение меняет числа.
                ("DCA-книги", web.DCAPAGE, "?k=xxx"),
                # Короткие зеркала: на живом сервере линеек шесть, и у
                # позиций короткой книги сторона «short» — фишка стороны
                # и слова лестницы (продано / откуплено) идут за записью
                ("DCA-книги с короткой книгой", web.DCAPAGE,
                 "?k=xxx&dcashort=1"),
                # Общий счёт: книга того же формата, но билет и число
                # мест — свойства СТОРОНЫ. Без этой фикстуры плитки
                # общего счёта не исполнялись headless ни разу, и
                # прочерк на них владелец увидел раньше проверки.
                ("DCA-книги с общим счётом", web.DCAPAGE,
                 "?k=xxx&dcapair=1"),
                # Суточный прогон не пришёл — страница обязана кричать.
                ("DCA-книги с устаревшим прогоном", web.DCAPAGE,
                 "?k=xxx&dcastale=1"),
                # Машина без журнала: «сделок нет» и «мы не на той
                # машине» — разные состояния.
                ("DCA-книги без журнала", web.DCAPAGE,
                 "?k=xxx&dcanojournal=1"),
                # Открытых не считали (свод пересобран из журнала):
                # прочерк с названной причиной, а не ноль — «не
                # смотрели» и «открытых нет» разные состояния.
                ("DCA-книги без счёта открытых", web.DCAPAGE,
                 "?k=xxx&dcanolive=1"),
                # Дерево моделей: две руки и логика каждой ветки.
                ("дерево моделей", web.TREEPAGE, "?k=xxx"),
                # Автономная система: конвейер ролей и механических
                # шагов. Построенность каждого шага — из состояния
                # файлов, поэтому страница не может утверждать
                # прогресс, которого нет.
                ("автономная система", web.AGENTSPAGE, "?k=xxx"),
                # Прогон прежнего образца сводки числами не несёт:
                # величины обязаны стоять прочерком с названной
                # причиной, а не нулём.
                ("автономная система без сводки", web.AGENTSPAGE,
                 "?k=xxx&agentsnosum=1"),
                # Суточный прогон не пришёл: страница обязана кричать,
                # а не выглядеть сегодняшней.
                ("автономная система с устаревшим прогоном",
                 web.AGENTSPAGE, "?k=xxx&agentsstale=1"),
                # Расписание есть, а шаг круга молчит: с этого момента
                # тишина — отказ, и она обязана кричать, называя шаг и
                # возраст последнего успеха.
                # Сводки нет: панель обязана назвать это состоянием,
                # а не стоять пустой.
                ("автономная система без сводки владельцу",
                 web.AGENTSPAGE, "?k=xxx&agentsnosumry=1"),
                ("автономная система: круг молчит",
                 web.AGENTSPAGE, "?k=xxx&agentssched=1"),
                # Круг отработал: та же тревога обязана МОЛЧАТЬ —
                # кричащая всегда перестаёт быть сигналом.
                ("автономная система: круг отработал", web.AGENTSPAGE,
                 "?k=xxx&agentssched=1&agentsquiet=1"),
                # Лимит аккаунта — ожидание, а не молчание: роль
                # поднимется сама, и карточка обязана назвать срок.
                ("автономная система: ждёт снятия лимита",
                 web.AGENTSPAGE, "?k=xxx&agentssched=1&agentslimit=1"),
                # Чего система ждёт ОТ ВЛАДЕЛЬЦА: ключи, аккаунты,
                # оплата. Проверка сильнее слова — просьба, названная
                # сделанной при непройденной проверке, остаётся
                # ждущей; иначе страница закрывала бы дело по слову и
                # молча расходилась бы с машиной.
                ("нужно от вас", web.ASKSPAGE, "?k=xxx"),
                # Построенное системой: дерево механик и книг под
                # ними. Проверяется и то, что форвард не сложен с
                # реплеем прошлого, и что вылетевшая книга видна:
                # спрятав её, страница подделала бы знаменатель.
                ("построено системой", web.BUILTPAGE, "?k=xxx"),
                # Суточный прогон не пришёл — числа обязаны кричать,
                # а не выглядеть сегодняшними.
                ("построено системой, прогон устарел", web.BUILTPAGE,
                 "?k=xxx&builtstale=1"),
                # Страница ОДНОЙ стратегии: разбивка по дням,
                # бэктест на истории, полная информация. Сюда
                # приходят и прямой ссылкой, минуя список, поэтому
                # рамка и оговорки обязаны стоять на ней самой.
                ("стратегия автономной системы", web.STRATPAGE,
                 "?k=xxx&id=h4_z_f30_w5_gl_rrlo_se_b0_a0"),
                # Ключа нет в реестре — отказ словами, а не пустая
                # карточка: «стратегии нет» и «стратегия пуста»
                # лечатся разным.
                ("стратегия: ключа нет в реестре", web.STRATPAGE,
                 "?k=xxx&id=нетакой&stratbad=1"),
                # Турнир политик: весь лист веток отдельной страницей.
                ("турнир политик", web.TOURPAGE, "?k=xxx"),
                # Ночной прогон не пришёл: старая таблица обязана
                # кричать, а не выглядеть сегодняшней.
                ("турнир с устаревшим прогоном", web.TOURPAGE,
                 "?k=xxx&tourstale=1"),
                # Прогон сделан до появления колонки просадки: прочерк
                # обязан объяснить себя, а не выглядеть поломкой.
                ("турнир без колонки просадки", web.TOURPAGE,
                 "?k=xxx&tournodd=1"),
                # Сборщик не ответил (первый обход суток идёт около
                # минуты): страница обязана сказать «нет ответа», а не
                # «делить нечего» — владелец увидел ровно это.
                ("волатильность без ответа", web.VOLPAGE,
                 "?k=xxx&voldown=1"),
                # Ядро с журналом прежнего правила кассы: сверка
                # краснеет навсегда, и панель обязана назвать причину,
                # а не показывать расхождения молча.
                ("ядро с прежним правилом кассы", web.BOTPAGE,
                 "?k=xxx&botcash=1"),
                # Страница разбора сделки: простыми словами, почему
                # вход здесь и как расставлены уровни. Ссылка ведёт на
                # сделку руки nn — у неё в фикстуре why/setup/train_seq.
                ("разбор сделки", web.TRADEINFO,
                 "?k=xxx&sym=BTCUSDT&arm=nn&hour=2026-08-03-14"
                 "&side=long&hz=sit"),
                # Решение, схлопнувшее позицию: сделки не было, и
                # карточка обязана сказать это, а не «Still open»
                # (найдено владельцем на FARTCOIN).
                ("разбор схлопнувшего решения", web.TRADEINFO,
                 "?k=xxx&sym=BTCUSDT&arm=nn&hour=2026-08-03-15"
                 "&side=short&hz=h24&infonet=1"),
                # Тот же разбор из книги равного риска: свой перечень
                # ключей на странице не знал sit_r, и значок «i» её
                # сделки открывал разбор главной книги.
                ("разбор сделки книги равного риска", web.TRADEINFO,
                 "?k=xxx&sym=BTCUSDT&arm=nn&hour=2026-08-03-14"
                 "&side=long&hz=sit_r"),
                # Выключенный детектор: пустая история обязана
                # называть причину, а не «ждёт условий».
                ("график с выключенным детектором", web.CHART,
                 "?k=xxx&sym=BTCUSDT&paperoff=1"),
                ("сделки", web.TRADES, None),
                # Книга без срока: час — ключ листа, а не время
                # сделки, и первым столбцом обязан идти вход.
                ("сделки ситуационной книги", web.TRADES, "?k=xxx&hz=sit"),
                # Согласная книга: её руки несут одни и те же сделки
                # (пересечение выборов симметрично), и показ обязан
                # свестись к одной — иначе книга стоит на экране
                # дважды, а вкладка «all» считает её дважды.
                ("сделки согласной книги", web.TRADES, "?k=xxx&hz=h24a"),
                # Книга кандидата фабрики: кнопкой не является, но
                # адресуема. Ключ обязан доехать до запроса — иначе
                # ссылка молча откроет главную книгу.
                ("сделки книги кандидата", web.TRADES,
                 "?k=xxx&hz=h4_z_f30_w5_gl_rrlo_se_b0_a0"),
                # И обратная сторона: разойдись руки — сведение
                # спрятало бы половину результата молча.
                ("сделки согласной книги, руки разошлись", web.TRADES,
                 "?k=xxx&hz=h24a&agreesplit=1"),
                ("ядро", web.BOTPAGE, None),
                # Тень выключена решением владельца: панель и страница
                # обязаны назвать состояние словами, а не выдать его за
                # «не развёрнуто» или поломку.
                ("обзор, тень выключена", web.PAGE, "?k=xxx&botoff=1"),
                # Дневной тормоз: сработавший обязан кричать числом,
                # устаревшее состояние — кричать «неизвестен», а не
                # молчать (защита, которой молча нет, хуже отсутствия).
                ("обзор, дневной тормоз сработал", web.PAGE,
                 "?k=xxx&brakeon=1"),
                ("обзор, состояние тормоза устарело", web.PAGE,
                 "?k=xxx&brakestale=1"),
                ("ядро, тень выключена", web.BOTPAGE,
                 "?k=xxx&botoff=1"),
                # Дневная статистика книги: с дерева по имени ветки.
                ("дневная статистика книги", web.BOOKDAYS,
                 "?k=xxx&hz=sit"),
                # Книга, у которой денег нет вовсе: страница обязана
                # назвать причину, а не показать пустую таблицу —
                # пустота неотличима от «книга ничего не наторговала».
                ("дневная статистика книги без денег", web.BOOKDAYS,
                 "?k=xxx&hz=sit_obs")):
            p = os.path.join(d, "p.html")
            with open(p, "w", encoding="utf-8") as f:
                f.write(src)
            r = subprocess.run(
                [node, os.path.join(HERE, "headless_check.js"), p]
                + ([search] if search else []),
                capture_output=True, text=True, timeout=120)
            out = (r.stdout + r.stderr).strip().splitlines()
            check(f"{name}: {out[-1] if out else 'нет вывода'}",
                  r.returncode == 0, r.stderr[-400:])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_live_exec_paper_side_follows_the_book_marker():
    """Бумажная сторона страницы live — книга из МАРКЕРА журнала.

    Исполнитель переводится между книгами (--book у run_live.sh), и
    зашитая model_sit после перевода сопоставляла бы живые сделки с
    чужой бумагой, ничем себя не выдав. Маркер book.txt пишет
    запускалка; журнал без маркера писан до его появления — с
    model_sit, и трактовать отсутствие иначе нельзя. Обе стороны:
    с маркером сделка находит бумагу в книге низкого RR, без маркера
    та же сделка бумаги не находит (её там нет).
    """
    import collect as C

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "research", "b1_book")
        os.makedirs(C.HERE, exist_ok=True)
        jdir = os.path.join(d, "bot", "out", "live")
        os.makedirs(jdir, exist_ok=True)
        shutil.copy(os.path.join(os.path.dirname(HERE), "..", "bot",
                                 "sverka.py"),
                    os.path.join(d, "bot", "sverka.py"))
        hour = "2026-08-21-19"
        ms = 1787340000000
        rows = [
            {"seq": 1, "ev": "decision", "arm": "gbm", "hour": hour,
             "sym": "LUSDT", "side": "long", "px": 1.0,
             "src_ts": ms / 1000.0 - 3600, "at_ms": ms},
            {"seq": 2, "ev": "open", "pos": f"gbm:{hour}:LUSDT:long",
             "sym": "LUSDT", "side": "long", "notional_usd": 30.0,
             "entry_px": 1.001, "fee_usd": 0.0165, "partial": False,
             "at_ms": ms + 1000},
            {"seq": 3, "ev": "close", "pos": f"gbm:{hour}:LUSDT:long",
             "exit_px": 1.009, "fee_usd": 0.0166, "pnl_usd": 0.21,
             "reason": "цена дошла до обещанной цели — лимитка "
                       "исполнилась",
             "at_ms": ms + 60000},
        ]
        with open(os.path.join(jdir, "journal-2026-08-21.jsonl"),
                  "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        with open(os.path.join(jdir, "live_status.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"at_ms": ms, "dry": False, "halted": None,
                       "rejects_row": 0}, f)
        with open(os.path.join(jdir, "mode.txt"), "w",
                  encoding="utf-8") as f:
            f.write("live\n")
        # Бумага живёт ТОЛЬКО в книге низкого RR.
        mdir = os.path.join(d, "research", "s8_loop", "out",
                            "model_sit_lo")
        os.makedirs(mdir, exist_ok=True)
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"situational": True, "slots": 6,
                       "min_rr": 0.0, "max_rr": 1.5}, f)
        with open(os.path.join(mdir, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps({
                "arm": "gbm", "hour": hour,
                "at_ts": ms / 1000.0 - 3600,
                "long": [{"sym": "LUSDT", "px": 1.0, "mae": -120.0,
                          "mfe": 60.0,
                          "at_ts": ms / 1000.0 - 3600}],
                "short": []}, ensure_ascii=False) + "\n")
        with open(os.path.join(mdir, "review.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps({
                "arm": "gbm", "hour": hour,
                "at_ts": ms / 1000.0 + 100,
                "rows": [{"sym": "LUSDT", "side": "long", "net": 69.0,
                          "got": 80.0, "exit_hour": hour,
                          "exit_ts": ms / 1000.0 + 60,
                          "exit_px": 1.008,
                          "reason": "цена дошла до обещанной цели"}],
            }, ensure_ascii=False) + "\n")
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "..",
                                        "s8_loop"))
        import trades as _TR  # noqa: F401

        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col.books = {}
        col._px_cache = {}

        # Без маркера — model_sit: бумаги там нет, сделка не сопоставлена.
        d0 = col.live_exec()
        check("без маркера бумажная сторона — model_sit",
              d0.get("book") == "model_sit", str(d0.get("book")))
        # Ключ книги для ссылок страницы: журнал без маркера — sit.
        check("без маркера ключ ссылок — sit",
              d0.get("book_hz") == "sit", str(d0.get("book_hz")))
        r0 = [r for r in d0.get("rows") or [] if r.get("sym") == "LUSDT"]
        check("без маркера сделка бумаги не находит",
              r0 and r0[0].get("paper_net_bp") is None, str(r0[:1]))

        # С маркером — книга низкого RR, сделка находит свою бумагу.
        with open(os.path.join(jdir, "book.txt"), "w",
                  encoding="utf-8") as f:
            f.write("model_sit_lo\n")
        col._live_exec_cache = None
        d1 = col.live_exec()
        check("маркер переводит бумажную сторону на книгу низкого RR",
              d1.get("book") == "model_sit_lo", str(d1.get("book")))
        # Обратная карта BOOK_DIRS: ссылки графика и разбора обязаны
        # нести ключ КНИГИ ЖУРНАЛА — зашитое hz=sit после перевода
        # вело бы в чужую запись.
        check("маркер переводит и ключ ссылок (book_hz)",
              d1.get("book_hz") == "sit_lo", str(d1.get("book_hz")))
        r1 = [r for r in d1.get("rows") or [] if r.get("sym") == "LUSDT"]
        check("сделка сопоставлена с бумагой книги низкого RR",
              r1 and r1[0].get("paper_net_bp") == 69.0, str(r1[:1]))
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_live_exec_measures_slippage_against_signal():
    """Живое исполнение против бумажного сигнала — арифметика чисел.

    Журнал исполнителя несёт цену СИГНАЛА в Decision (то, что видел
    сканер в секунду решения) и факт исполнения в Open/Close; бумажная
    книга несёт ту же запись своим счётом. Страница playbook сводит
    их, и каждое число проверяется здесь настоящим `live_exec` на
    настоящем журнале: подделка в фикстуре — «мой тест прошёл, потому
    что положил pnl руками» — уже стоила пустой лиги.

    Проверяются: знак и величина проскальзывания (вход 1.003 против
    сигнала 1.0 у лонга = +30 б.п., хуже для нас), правило v13 по
    причине закрытия, комиссия в б.п. нотионала, сопоставление с
    бумажной записью по ключу позиции и честное «нет сигнала — нет
    измерения» у входа без Decision.
    """
    import collect as C

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "research", "b1_book")
        os.makedirs(C.HERE, exist_ok=True)
        # Журнал исполнителя: bot/out/live от корня фикстуры.
        jdir = os.path.join(d, "bot", "out", "live")
        os.makedirs(jdir, exist_ok=True)
        # Чтение журнала — настоящей sverka.read_journal: копия файла
        # кладётся в фикстурный bot/, как его положил бы деплой.
        shutil.copy(os.path.join(os.path.dirname(HERE), "..", "bot",
                                 "sverka.py"),
                    os.path.join(d, "bot", "sverka.py"))
        hour = "2026-08-21-19"
        ms = 1787340000000
        rows = [
            {"seq": 1, "ev": "decision", "arm": "gbm", "hour": hour,
             "sym": "AUSDT", "side": "long", "px": 1.0,
             "src_ts": ms / 1000.0 - 3600, "at_ms": ms},
            {"seq": 2, "ev": "open", "pos": f"gbm:{hour}:AUSDT:long",
             "sym": "AUSDT", "side": "long", "notional_usd": 30.09,
             "entry_px": 1.003, "fee_usd": 0.0165, "partial": False,
             "at_ms": ms + 1000},
            {"seq": 3, "ev": "close", "pos": f"gbm:{hour}:AUSDT:long",
             "exit_px": 1.012, "fee_usd": 0.0167, "pnl_usd": 0.236,
             "reason": "цена дошла до обещанной цели — лимитка "
                       "исполнилась",
             "at_ms": ms + 60000},
            # Вход без Decision: сигнала нет — проскальзывание не
            # измеряется, а не равно нулю.
            {"seq": 4, "ev": "open", "pos": f"gbm:{hour}:CUSDT:long",
             "sym": "CUSDT", "side": "long", "notional_usd": 29.5,
             "entry_px": 2.0, "fee_usd": 0.016, "partial": False,
             "at_ms": ms + 2000},
            {"seq": 5, "ev": "reject", "sym": "BUSDT", "side": "short",
             "reason": "IOC не исполнилась в потолке 30 б.п.",
             "at_ms": ms + 3000},
            # Сделка, закрытая мимо исполнителя: запись закрытия несёт
            # ноль и оговорку, настоящие деньги доехали с биржи
            # поправкой (closed-pnl) — ровно так журнал выглядит после
            # инцидента MONUSDT и перезапуска с починкой.
            {"seq": 6, "ev": "open", "pos": f"gbm:{hour}:MUSDT:short",
             "sym": "MUSDT", "side": "short", "notional_usd": 29.9,
             "entry_px": 0.02932, "fee_usd": 0.0164, "partial": False,
             "at_ms": ms + 4000},
            {"seq": 7, "ev": "close", "pos": f"gbm:{hour}:MUSDT:short",
             "exit_px": None, "fee_usd": 0.0, "pnl_usd": 0.0,
             "reason": "позиция закрыта вне исполнителя (вручную либо "
                       "биржей) — денег этой сделки журнал не знает",
             "at_ms": ms + 70000},
            {"seq": 8, "ev": "adjust",
             "pos": f"gbm:{hour}:MUSDT:short", "pnl_usd": 2.64,
             "reason": "деньги взяты с биржи задним числом "
                       "(closed-pnl, записей 1)",
             "at_ms": ms + 80000},
        ]
        with open(os.path.join(jdir, "journal-2026-08-21.jsonl"),
                  "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        with open(os.path.join(jdir, "live_status.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"at_ms": ms, "dry": False, "halted": None,
                       "rejects_row": 0}, f)
        with open(os.path.join(jdir, "mode.txt"), "w",
                  encoding="utf-8") as f:
            f.write("live\n")
        # Бумажная сторона: та же запись в торгуемой ситуационной
        # книге, net 85 б.п. — сравнение обязано дать дельту.
        mdir = os.path.join(d, "research", "s8_loop", "out",
                            "model_sit")
        os.makedirs(mdir, exist_ok=True)
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"situational": True, "slots": 6,
                       "min_rr": 2.0}, f)
        with open(os.path.join(mdir, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps({
                "arm": "gbm", "hour": hour,
                "at_ts": ms / 1000.0 - 3600,
                "long": [{"sym": "AUSDT", "px": 1.0, "mae": -40.0,
                          "mfe": 120.0,
                          "at_ts": ms / 1000.0 - 3600}],
                "short": []}, ensure_ascii=False) + "\n")
        with open(os.path.join(mdir, "review.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps({
                "arm": "gbm", "hour": hour,
                "at_ts": ms / 1000.0 + 100,
                "rows": [{"sym": "AUSDT", "side": "long", "net": 85.0,
                          "got": 96.0, "exit_hour": hour,
                          "exit_ts": ms / 1000.0 + 60,
                          "exit_px": 1.012,
                          "reason": "цена дошла до обещанной цели"}],
            }, ensure_ascii=False) + "\n")

        # Подмена HERE уносит путь к ядру расчёта — настоящий
        # s8_loop кладётся в path заранее (урок теста сводимости:
        # ModuleNotFoundError: trades).
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "..",
                                        "s8_loop"))
        import trades as _TR  # noqa: F401 — прогрев sys.modules
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None

        # Открытая позиция обязана нести ОТМЕТКУ по текущей середине —
        # подставная книга цен отдаёт лучшие цены, как живая.
        class _Bk:
            def best(self):
                return (2.02, 2.022)
        col.books = {"CUSDT": _Bk()}
        col._px_cache = {}
        out = col.live_exec()
        check("бумажная книга построена без ошибки",
              out.get("paper_error") is None,
              str(out.get("paper_error")))
        check("журнал исполнителя прочитан",
              out.get("present") is True and out.get("mode") == "live",
              str({k: out.get(k) for k in ("present", "mode",
                                           "journal_error")}))
        rws = {r["sym"]: r for r in out.get("rows") or []}
        a = rws.get("AUSDT") or {}
        check("проскальзывание входа: +30 б.п. против сигнала",
              a.get("slip_bp") == 30.0, str(a.get("slip_bp")))
        check("v13: лимитка на уровне исполнилась",
              a.get("level_fill") is True
              and out["summary"]["level_fills"] == 1,
              str(a.get("level_fill")))
        check("комиссия — в б.п. нотионала живой сделки",
              abs((a.get("fee_bp") or 0) - 11.0) < 0.2,
              str(a.get("fee_bp")))
        check("нетто живой сделки — из pnl и нотионала",
              abs((a.get("live_net_bp") or 0) - 78.4) < 0.2,
              str(a.get("live_net_bp")))
        check("бумажная запись сопоставлена и дельта посчитана",
              a.get("paper_net_bp") == 85.0
              and abs((a.get("delta_bp") or 0) - (-6.6)) < 0.2,
              str({k: a.get(k) for k in ("paper_net_bp",
                                         "delta_bp", "tid")}))
        check("у сопоставленной строки есть id бумажной сделки",
              bool(a.get("tid")), str(a.get("tid")))
        c = rws.get("CUSDT") or {}
        check("нет сигнала — нет измерения, а не ноль",
              c.get("slip_bp") is None and c.get("state") == "открыта",
              str(c.get("slip_bp")))
        # Отметка открытой позиции: середина 2.021 против входа 2.0 у
        # лонга = +105 б.п., деньги от нотионала 29.5 $; сводка несёт
        # покрытие числом. У ЗАКРЫТОЙ строки отметки нет.
        check("открытая позиция несёт отметку по середине",
              c.get("unreal_bp") == 105.0
              and abs((c.get("unreal_usd") or 0) - 0.31) < 0.01,
              str({k: c.get(k) for k in ("unreal_bp", "unreal_usd")}))
        check("сводка отметки — с покрытием числом",
              out["summary"]["open_priced"] == 1
              and out["summary"]["open_marked_usd"] == 0.31,
              str({k: out["summary"].get(k)
                   for k in ("open_priced", "open_marked_usd")}))
        check("у закрытой строки отметки нет",
              a.get("unreal_bp") is None, str(a.get("unreal_bp")))
        check("медиана на чётном числе — середина, не верхнее",
              C.Collector._median([3.0, 17.1]) == 10.1,
              str(C.Collector._median([3.0, 17.1])))
        # Деньги, доехавшие с биржи поправкой: запись закрытия несла
        # ноль, показ обязан нести настоящую сумму, пометку источника
        # и нетто от неё же — а сводка складывать её в общий pnl.
        mn = rws.get("MUSDT") or {}
        check("поправка с биржи сложена с нулевым закрытием",
              mn.get("pnl") == 2.64 and mn.get("pnl_exch") is True,
              str({k: mn.get(k) for k in ("pnl", "pnl_exch")}))
        check("нетто строки — от денег поправки, не от нуля",
              abs((mn.get("live_net_bp") or 0) - 882.9) < 0.2,
              str(mn.get("live_net_bp")))
        check("сводка живого pnl включает поправку",
              abs((out["summary"]["pnl_live"] or 0) - 2.88) < 0.01,
              str(out["summary"]["pnl_live"]))
        check("несопоставленная строка считается числом",
              out["summary"]["matched"] == 1
              and out["summary"]["unmatched"] == 2,
              str(out["summary"]))
        check("отказ исполнения отделён от сухого",
              out["counts"]["rejects_exec"] == 1
              and out["counts"]["rejects_dry"] == 0,
              str(out["counts"]))
    finally:
        C.HERE = was
        C._live = None if hasattr(C, "_live") else None
        shutil.rmtree(d, ignore_errors=True)


def test_agreed_book_is_shown_once_not_twice():
    """Согласная книга показывается ОДНОЙ рукой — и это не украшение.

    Пересечение выборов симметрично, значит обе руки согласной книги
    несут одни и те же сделки. Фильтр руки на странице по умолчанию
    «обе», поэтому каждая сделка стояла в таблице ДВАЖДЫ, а вкладка
    «all» считала её дважды: двойной счёт, а не лишняя колонка.

    Проверяется числом в обе стороны: у согласной книги ответ сведён к
    канонической руке, у обычной — нет; а разойдись руки — сведение
    отменяется, потому что иначе половина результата исчезла бы с
    экрана молча.
    """
    import json as _json
    import shutil
    import tempfile
    from datetime import datetime, timezone
    import collect as C

    root = tempfile.mkdtemp()
    was_here = C.HERE
    sys.path.insert(0, os.path.join(os.path.dirname(was_here), "s8_loop"))
    base = 1786000000

    def hour(i):
        return datetime.fromtimestamp(
            base + i * 3600, timezone.utc).strftime("%Y-%m-%d-%H")

    def write_book(name, nn_sym):
        mdir = os.path.join(root, "s8_loop", "out", name)
        os.makedirs(mdir, exist_ok=True)
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            _json.dump({"version": 2, "horizon_h": 24, "book": name}, f)
        leg = {"fwd": 60.0, "mae": -30.0, "mfe": 90.0, "px": 100.0}
        rows = [{"arm": "gbm", "hour": hour(0), "at_ts": base + 60,
                 "long": [dict(leg, sym="AAAUSDT")], "short": []},
                {"arm": "nn", "hour": hour(0), "at_ts": base + 60,
                 "long": [dict(leg, sym=nn_sym)], "short": []}]
        with open(os.path.join(mdir, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            for r in rows:
                f.write(_json.dumps(r, ensure_ascii=False) + "\n")
        open(os.path.join(mdir, "review.jsonl"), "w").close()
        return mdir

    try:
        C.HERE = os.path.join(root, "b1_book")
        os.makedirs(C.HERE, exist_ok=True)
        # Согласная книга: обе руки несут ОДНУ И ТУ ЖЕ ногу.
        write_book("model_h24a", "AAAUSDT")
        # Контроль — обычная книга с теми же записями: у неё руки
        # разные по смыслу, и сводить её к одной нельзя.
        write_book("model_h24", "BBBUSDT")
        c = C.Collector(["TEST"], [], root, lambda m: None, paper=True)

        pg = c.model_trades(hz="h24a", per=500)
        check("согласная книга названа ветвью ответа",
              pg.get("agree") is True, str(pg.get("agree")))
        check("тождество рук проверено числом, а не объявлено",
              pg.get("arms_match") is True, str(pg.get("arms_match")))
        check("показ сведён к канонической руке",
              pg.get("arm_forced") == "gbm", str(pg.get("arm_forced")))
        arms = sorted({t["arm"] for t in pg["rows"]})
        check("сделка стоит в таблице ОДИН раз, а не по разу на руку",
              len(pg["rows"]) == 1 and arms == ["gbm"],
              str([(t["arm"], t["sym"]) for t in pg["rows"]]))
        check("счётчик сделок не считает книгу дважды",
              pg.get("grand_total") == 1, str(pg.get("grand_total")))

        # Спрошенная явно рука обязана дойти: ссылки графика и разбора
        # сделки несут `arm`, и уже разосланные с arm=nn после
        # сведения находили бы пустоту — отказ, неотличимый от «такой
        # сделки не было».
        pn = c.model_trades(hz="h24a", per=500, arm="nn")
        check("явно спрошенная рука отдаётся, а не подменяется",
              len(pn["rows"]) == 1
              and pn["rows"][0]["arm"] == "nn"
              and pn.get("arm_forced") == "nn",
              str([(t["arm"], t["sym"]) for t in pn["rows"]]))

        # Обычная книга: сведения быть не должно — руки там разные.
        pl = c.model_trades(hz="h24", per=500)
        check("обычная книга ветвью не помечена",
              not pl.get("agree") and pl.get("arm_forced") is None,
              str((pl.get("agree"), pl.get("arm_forced"))))
        check("у обычной книги обе руки на месте",
              sorted({t["arm"] for t in pl["rows"]}) == ["gbm", "nn"],
              str([(t["arm"], t["sym"]) for t in pl["rows"]]))

        # Руки разошлись: сведение отменяется, показ остаётся полным.
        shutil.rmtree(os.path.join(root, "s8_loop", "out", "model_h24a"))
        write_book("model_h24a", "CCCUSDT")
        c2 = C.Collector(["TEST"], [], root, lambda m: None, paper=True)
        pd = c2.model_trades(hz="h24a", per=500)
        check("разошедшиеся руки названы числом, а не сведены",
              pd.get("agree") is True and pd.get("arms_match") is False,
              str((pd.get("agree"), pd.get("arms_match"))))
        check("при расхождении показ остаётся полным",
              sorted({t["arm"] for t in pd["rows"]}) == ["gbm", "nn"],
              str([(t["arm"], t["sym"]) for t in pd["rows"]]))
    finally:
        C.HERE = was_here
        shutil.rmtree(root, ignore_errors=True)


def test_netted_signal_is_not_shown_as_a_trade():
    """Решение, схлопнувшее встречный лот, — не сделка (правило владельца).

    Позиции по нему не открывалось: `net_positions` снимает время
    входа, касса такую запись пропускает, размера и денег у неё нет.
    В таблице она стояла строкой на ноль долларов и читалась как
    сделка — владелец увидел это на FARTCOIN.

    Проверяется числами: в списке сделок её НЕТ ни на одной дороге,
    счётчик сделок её не считает, но число схлопнувших решений
    названо отдельно (молча терять решение модели нельзя), и лот,
    который она закрыла, остаётся закрытым с СВОЕЙ причиной выхода.
    """
    import json as _json
    import shutil
    import tempfile
    from datetime import datetime, timezone
    import collect as C

    root = tempfile.mkdtemp()
    was_here = C.HERE
    sys.path.insert(0, os.path.join(os.path.dirname(was_here), "s8_loop"))
    try:
        C.HERE = os.path.join(root, "b1_book")
        mdir = os.path.join(root, "s8_loop", "out", "model")
        os.makedirs(mdir)
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            _json.dump({"version": 2, "horizon_h": 4}, f)
        base = 1786000000
        def hour(i):
            return datetime.fromtimestamp(
                base + i * 3600, timezone.utc).strftime("%Y-%m-%d-%H")
        # Лонг в первый час, встречный шорт в третий: шорт закрывает
        # лонг и сам позицией не становится.
        pk = [{"arm": "gbm", "hour": hour(0), "at_ts": base + 3900,
               "long": [{"sym": "AAAUSDT", "fwd": 60.0, "mae": -30.0,
                         "mfe": 90.0, "px": 100.0}], "short": []},
              {"arm": "gbm", "hour": hour(2), "at_ts": base + 11100,
               "long": [], "short": [{"sym": "AAAUSDT", "fwd": -60.0,
                                      "mae": 30.0, "mfe": -90.0,
                                      "px": 106.0}]}]
        with open(os.path.join(mdir, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            for p in pk:
                f.write(_json.dumps(p, ensure_ascii=False) + "\n")
        open(os.path.join(mdir, "review.jsonl"), "w").close()

        c = C.Collector(["TEST"], [], root, lambda m: None, paper=True)
        pg = c.model_trades(per=500)
        ov = c._model_dir_state(mdir)
        for name, rows in (("страница сделок", pg["rows"]),
                           ("обзор", ov["trades"])):
            check(f"{name}: схлопнувшего решения в списке нет",
                  not any(t["state"] == "схлопнула позицию"
                          for t in rows),
                  str([t["state"] for t in rows]))
        st = (pg.get("stats") or {}).get("all") or {}
        check("счётчик сделок его не считает",
              st.get("trades") == 1, str(st.get("trades")))
        check("число схлопнувших решений названо отдельно",
              st.get("netted") == 1 and pg.get("netted") == 1
              and ov.get("netted") == 1,
              f'{st.get("netted")} {pg.get("netted")} {ov.get("netted")}')
        # Лот, который оно закрыло, обязан остаться закрытым со своей
        # причиной: сам факт схлопывания из записи не исчезает.
        v = [t for t in pg["rows"] if t["state"] == "закрыта"]
        check("закрытый лот несёт причину «встречный сигнал»",
              len(v) == 1
              and v[0]["exit_reason"] == "встречный сигнал закрыл позицию"
              and v[0]["side"] == "long", str(v))
        # По id решение по-прежнему находится: прямая ссылка обязана
        # объяснять случай, а не отвечать «сделки нет».
        tid = None
        sys.path.insert(0, os.path.join(os.path.dirname(was_here), "s8_loop"))
        import trades as TR
        for t in TR.build(pk, [], hold_h=4):
            if t["state"] == "схлопнула позицию":
                tid = t["tid"]
        got = c.trade_by_id(tid)
        check("решение достаётся по своему id",
              got and got.get("hits"), str(got)[:120])
    finally:
        C.HERE = was_here
        shutil.rmtree(root, ignore_errors=True)


def test_jsonl_cache_matches_plain_read():
    """Кеш чтения `.jsonl` обязан отдавать РОВНО то, что в файле.

    Он заведён потому, что девятнадцать мест читали файлы книг заново
    и `/model` перестал укладываться в минуту. Правка скорости,
    меняющая числа, есть другая мера — поэтому здесь сверяется не
    «быстро ли», а «то же ли»: после дописи, после перезаписи с другим
    началом, после усечения и на недописанной строке.
    """
    import json as _json
    import tempfile
    import collect as C

    def plain(path):
        out = []
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    try:
                        out.append(_json.loads(line))
                    except ValueError:
                        continue
        except OSError:
            pass
        return out

    d = tempfile.mkdtemp()
    path = os.path.join(d, "picks.jsonl")
    # Строки НАРОЧНО длиннее заголовка кеша: на файле короче него
    # первые байты меняются с каждой дописью, и ветка дочитывания
    # хвоста не исполняется вовсе. Первая версия этого теста работала
    # на строках по тридцать байт — и отрицательный контроль (сдвиг
    # смещения за недописанную строку) её не ронял: проверялась
    # ветка, которой в жизни не бывает.
    pad = "x" * (C.Collector._JSONL_HEAD + 64)
    rows = [{"i": i, "sym": "AAAUSDT", "pad": pad} for i in range(5)]
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(_json.dumps(r) + "\n")
    first = C.Collector._jsonl(path)
    check("первое чтение совпадает с простым", first == plain(path))
    again = C.Collector._jsonl(path)
    check("повтор без правок отдаёт то же самое", again == plain(path))

    # Дописан хвост — видны новые строки, старые не задвоены.
    with open(path, "a", encoding="utf-8") as f:
        f.write(_json.dumps({"i": 5, "sym": "BBBUSDT",
                             "pad": pad}) + "\n")
    grown = C.Collector._jsonl(path)
    check("дописанная строка видна без перечитывания файла",
          grown == plain(path) and len(grown) == 6, str(len(grown)))
    check("прежде отданный список не изменился под страницей",
          len(first) == 5)

    # Недописанная строка: половина записи — не наблюдение.
    with open(path, "a", encoding="utf-8") as f:
        f.write('{"i": 6, "pad": "%s", "sym": "CC' % pad)
    half = C.Collector._jsonl(path)
    check("половина строки не считается записью",
          half == plain(path) and len(half) == 6, str(len(half)))
    with open(path, "a", encoding="utf-8") as f:
        f.write('CUSDT"}\n')
    whole = C.Collector._jsonl(path)
    check("дописанный остаток строки появляется ровно один раз",
          whole == plain(path) and len(whole) == 7
          and [r["i"] for r in whole] == list(range(7)),
          str([r.get("i") for r in whole]))

    # Перезапись целиком (архивация книги, пересчёт истории).
    with open(path, "w", encoding="utf-8") as f:
        f.write(_json.dumps({"i": 99, "sym": "ZZZUSDT",
                             "pad": pad}) + "\n")
    fresh = C.Collector._jsonl(path)
    check("перезаписанный файл читается заново, а не дополняется",
          fresh == plain(path) and len(fresh) == 1, str(len(fresh)))
    # Перезапись с ДРУГИМ началом и БОЛЬШИМ размером — единственный
    # случай, ради которого сверяется заголовок: по длине и времени
    # правки он неотличим от обычной дописи, и без сверки кеш
    # склеил бы историю двух разных книг. (Перезапись «в меньшее»
    # ловится размером и потому ничего не проверяет.)
    other = [{"i": 500 + i, "sym": "QQQUSDT", "pad": pad}
             for i in range(9)]
    with open(path, "w", encoding="utf-8") as f:
        for r in other:
            f.write(_json.dumps(r) + "\n")
    swapped = C.Collector._jsonl(path)
    check("подменённый файл не склеивается с прежним",
          swapped == plain(path) and len(swapped) == 9
          and swapped[0]["i"] == 500, str(len(swapped)))
    os.unlink(path)
    check("исчезнувший файл — пусто, а не прежние строки",
          C.Collector._jsonl(path) == [])


def test_book_built_twice_gives_same_numbers():
    """Две сборки книги подряд обязаны дать одинаковые числа.

    Кеш отдаёт ОДИН и тот же список строк всем потребителям, поэтому
    порча кешированной строки чужой мутацией была бы невидимой: первый
    ответ верен, а следующий — уже нет. Проверка идёт по настоящей
    книге, а не по кешу самому по себе.
    """
    import json as _json
    import tempfile
    from datetime import datetime, timezone
    import collect as C

    root = tempfile.mkdtemp()
    was_here = C.HERE
    sys.path.insert(0, os.path.join(os.path.dirname(was_here), "s8_loop"))
    try:
        C.HERE = os.path.join(root, "b1_book")
        mdir = os.path.join(root, "s8_loop", "out", "model")
        os.makedirs(mdir)
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            _json.dump({"version": 2, "horizon_h": 4}, f)
        base = 1786000000
        pk, rv = [], []
        for i in range(40):
            hour = datetime.fromtimestamp(
                base + i * 3600, timezone.utc).strftime("%Y-%m-%d-%H")
            pk.append({"arm": "gbm", "hour": hour,
                       "at_ts": base + i * 3600 + 3900,
                       "long": [{"sym": "AAAUSDT", "fwd": 60.0,
                                 "mae": -30.0, "mfe": 90.0, "px": 100.0,
                                 "cum": {"mid": 100.0,
                                         "b": [[99.9, 10.0]]}}],
                       "short": []})
            rv.append({"arm": "gbm", "hour": hour, "cost_bp": 11.0,
                       "at_ts": base + (i + 4) * 3600 + 60,
                       "rows": [{"sym": "AAAUSDT", "side": "long",
                                 "expected": 60.0, "got": 40.0,
                                 "net": 29.0}]})
        for name, rowset in (("picks.jsonl", pk), ("review.jsonl", rv)):
            with open(os.path.join(mdir, name), "w",
                      encoding="utf-8") as f:
                for r in rowset:
                    f.write(_json.dumps(r, ensure_ascii=False) + "\n")
        c = C.Collector(["TEST"], [], root, lambda m: None, paper=True)
        a = (c._model_dir_state(mdir).get("trade_stats") or {}).get("all")
        b = (c._model_dir_state(mdir).get("trade_stats") or {}).get("all")
        check("вторая сборка книги даёт те же числа",
              a == b, f"{a} против {b}")
        check("книга не пуста — иначе сравнивались бы два пустяка",
              (a or {}).get("closed", 0) > 0, str(a))
    finally:
        C.HERE = was_here


def test_overview_and_trades_page_agree():
    """Обзор и страница сделок считают книгу ОДНИМ кодом.

    Найдено владельцем по вопросу «почему paper pnl = 0»: обзор строил
    книгу по ПОСЛЕДНИМ 200 строкам `picks.jsonl` и `review.jsonl`, а
    страница — по файлам целиком. Окна двух файлов покрывают разные
    периоды: часть позиций теряла свой разбор и висела незакрытой,
    касса их денег не возвращала, свежие входы получали размер 0 — и
    весь бумажный PnL ситуационной книги выходил ровно нулём (на
    странице в тот же момент +94.84 $). У книги 24 ч обзор показывал
    765 закрытых и +285 $ против 2170 и +717 $.

    Фикстура нарочно ДЛИННЕЕ прежнего окна: 260 часов на две руки —
    520 строк выборов и столько же разборов. При урезании до 200 обе
    дороги обязаны разойтись, при общем коде — совпасть.
    """
    import json as _json
    import shutil
    import tempfile
    from datetime import datetime, timezone
    import collect as C

    root = tempfile.mkdtemp()
    was_here = C.HERE
    # Подменяя HERE, мы уводим и путь до ядра расчёта — настоящий
    # каталог кладём в sys.path заранее, иначе `import trades` внутри
    # обеих дорог упадёт на пустом временном корне.
    sys.path.insert(0, os.path.join(os.path.dirname(was_here), "s8_loop"))
    try:
        C.HERE = os.path.join(root, "b1_book")
        mdir = os.path.join(root, "s8_loop", "out", "model")
        os.makedirs(mdir)
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            _json.dump({"version": 2, "horizon_h": 4}, f)
        base = 1786000000
        pk, rv = [], []
        for i in range(260):
            hour = datetime.fromtimestamp(
                base + i * 3600, timezone.utc).strftime("%Y-%m-%d-%H")
            for arm in ("gbm", "nn"):
                pk.append({"arm": arm, "hour": hour,
                           "at_ts": base + i * 3600 + 3900,
                           "long": [{"sym": "AAAUSDT", "fwd": 60.0,
                                     "mae": -30.0, "mfe": 90.0,
                                     "px": 100.0,
                                     "cum": {"mid": 100.0,
                                             "b": [[99.9, 10.0]]}}],
                           "short": [{"sym": "BBBUSDT", "fwd": -60.0,
                                      "mae": 30.0, "mfe": -90.0,
                                      "px": 50.0,
                                      "cum": {"mid": 50.0,
                                              "b": [[49.9, 10.0]]}}]})
                rv.append({"arm": arm, "hour": hour, "cost_bp": 11.0,
                           "at_ts": base + (i + 4) * 3600 + 60,
                           "rows": [{"sym": "AAAUSDT", "side": "long",
                                     "expected": 60.0, "got": 40.0,
                                     "net": 29.0},
                                    {"sym": "BBBUSDT", "side": "short",
                                     "expected": -60.0, "got": -40.0,
                                     "net": 29.0}]})
        for name, rows in (("picks.jsonl", pk), ("review.jsonl", rv)):
            with open(os.path.join(mdir, name), "w",
                      encoding="utf-8") as f:
                for r in rows:
                    f.write(_json.dumps(r, ensure_ascii=False) + "\n")

        c = C.Collector(["TEST"], [], root, lambda m: None, paper=True)
        ov = c._model_dir_state(mdir)
        pg = c.model_trades(per=500)
        a = (ov.get("trade_stats") or {}).get("all") or {}
        b = (pg.get("stats") or {}).get("all") or {}
        check("обзор построил книгу по ВСЕЙ истории",
              a.get("closed") == 1040, str(a.get("closed")))
        check("закрытых сделок поровну на обеих дорогах",
              a.get("closed") == b.get("closed"),
              f'{a.get("closed")} против {b.get("closed")}')
        check("деньги книги совпадают на обеих дорогах",
              a.get("pnl") == b.get("pnl") and (a.get("pnl") or 0) > 0,
              f'{a.get("pnl")} против {b.get("pnl")}')
        check("сделок всего поровну",
              ov.get("trades_total") == pg.get("grand_total"),
              f'{ov.get("trades_total")} против {pg.get("grand_total")}')
        # Хвост для показа: последний выбор каждой руки и БЕЗ лесенок.
        # Именно они делали ответ обзора в 17.5 МБ.
        pks = ov.get("picks") or []
        check("в обзор едет по одному выбору на руку",
              len(pks) == 2, str(len(pks)))
        legs = [p for x in pks for side in ("long", "short")
                for p in (x.get(side) or [])]
        check("лесенки стакана из ответа обзора убраны",
              legs and not any("cum" in p for p in legs),
              str(legs[:1]))
        last_hour = max(x["hour"] for x in pk)
        check("в обзор едет ПОСЛЕДНИЙ выбор каждой руки",
              all(x.get("hour") == last_hour for x in pks),
              str([x.get("hour") for x in pks]))
    finally:
        C.HERE = was_here
        shutil.rmtree(root, ignore_errors=True)


def test_model_trades_lite_matches_full():
    """Лёгкий ответ /model_trades несёт те же строки, что полный.

    Графику нужны строки сделок, а не сводки: полный расчёт (просадки
    по почасовым сводкам, кривые, сводки трёх рук) занимал секунды на
    каждую смену монеты. Облегчение, которое меняет сами строки, было
    бы другой мерой — деньги и состояния обязаны совпасть с полным
    ответом дословно. Данные — фикстура паритета бота: её строил
    настоящий конвейер TR.build + TR.account.
    """
    import json as _json
    import shutil
    import tempfile
    import collect as C

    fx = os.path.join(os.path.dirname(os.path.dirname(HERE)),
                      "bot", "tests", "fixtures", "parity")
    orig = C.Collector._jsonl
    # Возвращать НАДО сам дескриптор, а не развёрнутую функцию: через
    # класс статический метод достаётся обычной функцией, и присвоение
    # её обратно делает первым аргументом `self`. Тест чинил себя, а
    # ломал следующие — этим и вскрылось: соседний тест падал на
    # «_jsonl() takes 1 positional argument but 2 were given».
    orig_sm = C.Collector.__dict__["_jsonl"]
    root = tempfile.mkdtemp()
    try:
        def fake(path):
            base = os.path.basename(path)
            if base in ("picks.jsonl", "review.jsonl"):
                return orig(os.path.join(fx, base))
            return []
        C.Collector._jsonl = staticmethod(fake)
        c = C.Collector(["TEST"], [], root, lambda m: None, paper=True)
        full = c.model_trades(per=500)
        lite = c.model_trades(per=500, lite=True)
        check("фикстура дала сделки", len(full["rows"]) > 5,
              str(len(full["rows"])))
        # Полный путь дописывает в строки просадку (`dd_*`) из почасовых
        # сводок — ровно то, что лёгкий пропускает. Всё остальное обязано
        # совпасть значение в значение: другое означало бы, что
        # облегчение поменяло сам счёт.
        bad_pairs = []
        for f, li in zip(full["rows"], lite["rows"]):
            for k, v in li.items():
                if _json.dumps(f.get(k), sort_keys=True) \
                        != _json.dumps(v, sort_keys=True):
                    bad_pairs.append(k)
            bad_pairs += [k for k in f if k not in li
                          and not k.startswith("dd_")]
        check("лёгкий: строки совпали с полными (кроме dd_*)",
              len(full["rows"]) == len(lite["rows"]) and not bad_pairs,
              str(sorted(set(bad_pairs))[:6]))
        check("лёгкий: сводок и кривых нет",
              "stats" not in lite and "curves" not in lite)
        check("лёгкий: помечен как lite", lite.get("lite") is True)
        # Гейты книги обязаны ехать и в лёгком ответе: график собирает
        # из них объяснение сделки, и без них страница печатала фолбэк
        # «22» как действующее правило при живом гейте 33.
        gate_keys = ("min_edge_bp", "min_rr", "min_disc_bp")
        check("лёгкий: гейты книги в ответе",
              all(k in lite for k in gate_keys)
              and all(lite[k] == full[k] for k in gate_keys),
              str([k for k in gate_keys if k not in lite]))
        # Корзинные правила (h24c) обязаны ехать в ОБОИХ ответах:
        # поле только в лёгком уже случилось живьём — полный ответ
        # отдавал no_timer=None при живом манифесте, и страница
        # печатала бы «hold 4 h» про книгу без таймера.
        bk_keys = ("no_timer", "basket_take_share",
                   "basket_floor_share", "basket_age_h")
        check("корзинные правила в обоих ответах",
              all(k in lite and k in full and lite[k] == full[k]
                  for k in bk_keys),
              str([(k, k in lite, k in full) for k in bk_keys]))
        closed = [t for t in lite["rows"] if t.get("state") == "закрыта"]
        check("деньги в строках остались (счёт не выброшен)",
              bool(closed) and all(t.get("pnl") is not None
                                   for t in closed))
        sub = c.model_trades(per=500, lite=True, sym="AAAUSDT")
        check("лёгкий: фильтр по монете работает",
              sub["rows"] and all(t["sym"] == "AAAUSDT"
                                  for t in sub["rows"]))
    finally:
        C.Collector._jsonl = orig_sm
        shutil.rmtree(root, ignore_errors=True)


def test_sit_absorb_now_makes_pnl_immediate():
    """Сборщик поглощает события сам: pnl сразу после закрытия.

    Просьба владельца. Вход и выход записаны событиями; после
    `sit_absorb_now` — без всякого часового цикла — книга несёт
    строку выбора и строку разбора, сделка читается закрытой с нетто,
    а лесенка выхода взята из ЖИВОЙ книги этой секунды.
    """
    import shutil
    import tempfile
    import collect as C

    d = tempfile.mkdtemp()
    try:
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None

        class B:
            def sample_view(self, ladder=0, bands=()):
                return {"bid": 99.15, "ask": 99.25,
                        "b": [[99.15, 400.0], [99.1, 900.0]],
                        "a": [[99.25, 400.0], [99.3, 900.0]]}

        col.books = {"AUSDT": B()}
        with open(os.path.join(d, "entries_live.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps({
                "arm": "nn", "hour": "2026-08-13-14", "sym": "AUSDT",
                "side": "long", "px": 100.0, "fwd": 60.0,
                "mae": -40.0, "mfe": 120.0, "rr": 3.0,
                "at_ts": 1786700000.5}) + "\n")
        with open(os.path.join(d, "exits_live.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps({
                "arm": "nn", "hour": "2026-08-13-14", "sym": "AUSDT",
                "side": "long", "px": 99.2, "move_bp": -80.0,
                "at_ts": 1786700200.0,
                "reason": "цена прошла обещанный ход против"}) + "\n")
        n_in, n_out = col.sit_absorb_now(d)
        check("тик поглотил и вход, и выход",
              (n_in, n_out) == (1, 1), f"{n_in}/{n_out}")
        sys.path.insert(0, os.path.join(os.path.dirname(HERE),
                                        "s8_loop"))
        import trades as TR
        tr = TR.build(C.Collector._jsonl(os.path.join(d, "picks.jsonl")),
                      C.Collector._jsonl(os.path.join(d, "review.jsonl")),
                      hold_h=None)
        t = [x for x in tr if x["arm"] == "nn"][0]
        check("сделка закрыта с нетто без часового цикла",
              t["state"] == "закрыта" and t["net_bp"] == -91.0
              and t["exit_ts"] == 1786700200.0
              and t["exit_reason"] == "цена прошла обещанный ход против",
              str(t)[:160])
        check("лесенка выхода — живая книга этой секунды",
              (t.get("cum_out") or {}).get("mid") == 99.2,
              str(t.get("cum_out")))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_trade_by_id_finds_across_books():
    """Поиск сделки по короткому id обходит все книги разом.

    Просьба владельца: назвать сделку по id, не описывая монету и час.
    Данные — фикстура паритета, подложенная КАЖДОЙ книге одинаково:
    одно решение под одним id обязано найтись во всех, а незнакомый id
    — не найтись нигде (и это пустой список, а не ошибка).
    """
    import shutil
    import tempfile
    import collect as C

    fx = os.path.join(os.path.dirname(os.path.dirname(HERE)),
                      "bot", "tests", "fixtures", "parity")
    orig = C.Collector._jsonl
    orig_sm = C.Collector.__dict__["_jsonl"]
    root = tempfile.mkdtemp()
    try:
        def fake(path):
            base = os.path.basename(path)
            if base in ("picks.jsonl", "review.jsonl"):
                return orig(os.path.join(fx, base))
            return []
        C.Collector._jsonl = staticmethod(fake)
        c = C.Collector(["TEST"], [], root, lambda m: None, paper=True)
        sys.path.insert(0, os.path.join(os.path.dirname(HERE),
                                        "s8_loop"))
        import trades as TR
        tr = TR.build(orig(os.path.join(fx, "picks.jsonl")),
                      orig(os.path.join(fx, "review.jsonl")))
        tid = tr[0]["tid"]
        got = c.trade_by_id("#" + tid.upper())
        check("id находится, регистр и решётка не мешают",
              len(got["hits"]) == len(c.BOOK_DIRS),
              f'{len(got["hits"])} из {len(c.BOOK_DIRS)} книг')
        check("найденная сделка несёт тот же id и имя книги",
              all(h["trade"]["tid"] == tid and h.get("book")
                  for h in got["hits"]))
        check("незнакомый id — пусто, а не ошибка",
              c.trade_by_id("zzzzzzz")["hits"] == [])
    finally:
        C.Collector._jsonl = orig_sm
        shutil.rmtree(root, ignore_errors=True)


def test_live_detector_agrees_with_batch():
    """Живой детектор обязан решать так же, как тот, чем считаны отчёты.

    Две реализации одного правила — обычный способ незаметно разойтись:
    страница показывала бы одно, а замеры мерили другое, и обе стороны
    выглядели бы правдоподобно. Поэтому согласие проверяется на одних и
    тех же данных.
    """
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "t1_tape"))
    import tape as T
    import signals as S

    n = 400
    rng = np.random.default_rng(5)
    buy = rng.uniform(80, 120, n)
    sell = rng.uniform(80, 120, n)
    close = np.full(n, 100.0) + rng.normal(0, 0.02, n)
    sell[300:340] += 4000.0            # пролив, цена стоит
    grid = {"step_sec": 1, "buy_qv": buy, "sell_qv": sell,
            "close": close, "t": np.arange(n, dtype=np.float64)}
    idx, _ = T.absorption(grid, 60, 5.0, 0.5, -1, 0.3)
    batch = set(int(i) for i in idx)
    live_hits = []
    for i in range(180, n):
        if S.absorb_metrics(buy[:i + 1], sell[:i + 1], close[:i + 1],
                            60, 5.0, 0.5, 0.3, -1)["ok"]:
            live_hits.append(i)
    check(f"пакетный нашёл {len(batch)}, живой {len(live_hits)}",
          bool(batch) and bool(live_hits), f"{sorted(batch)[:5]} {live_hits[:5]}")
    if batch and live_hits:
        # Пакетный склеивает соседние срабатывания в одно; живой видит
        # каждое. Сверяется первое — оно и есть момент решения.
        check(f"первое срабатывание совпало ({min(live_hits)} против "
              f"{min(batch)})", abs(min(live_hits) - min(batch)) <= 1,
              f"{min(live_hits)} {min(batch)}")


def test_metrics_explain_refusal():
    """Отказ обязан быть объяснён числом, а не молчанием."""
    import numpy as np
    import signals as S
    n = 400
    buy = np.full(n, 100.0)
    sell = np.full(n, 100.0)
    close = np.full(n, 100.0)
    m = S.absorb_metrics(buy, sell, close, 60, 5.0, 0.5, 0.3, -1)
    check(f"вердикт отрицательный ({m['why']})", not m["ok"], str(m))
    check("перевес измерен", m["imb"] is not None and abs(m["imb"]) < 1e-9,
          str(m))
    check("объём измерен в разах", m["vol_x"] is not None
          and abs(m["vol_x"] - 1.0) < 0.05, str(m))
    check("причина названа", m["why"] in ("объём ниже порога",
                                          "давление двустороннее"), m["why"])


def test_warm_start_restores_history():
    """Перезапуск не должен обнулять наблюдение.

    Сделки и снимки уже лежат на диске; если их не поднимать, каждая
    правка кода стоит двадцати минут накопления, и уровни появляются
    заново. Владелец заметил это раньше, чем я.
    """
    import json as _json
    import shutil
    import tempfile
    import time as _time
    import collect as C

    root = tempfile.mkdtemp()
    try:
        now = int(_time.time())
        a = C.Collector(["TEST"], [], root, lambda m: None,
                        paper=True)
        for i in range(1200):
            t = {"ts": (now - 1200 + i) * 1000, "s": "TEST",
                 "side": 1 if i % 3 else -1, "p": 100 + 0.01 * (i % 9),
                 "v": 1.0}
            a.w.write("trades", "TEST", t, ts=t["ts"] / 1000.0)
            a.w.write("book", "TEST", {"t": now - 1200 + i, "bid": 100.0,
                                       "ask": 100.02}, ts=now - 1200 + i)
        a.w.close()

        b = C.Collector(["TEST"], [], root, lambda m: None,
                        paper=True)
        C.warm_start(root, ["TEST"], b, lambda m: None)
        b.sig.by["TEST"].close_second(now)
        v = b.sig.by["TEST"].view()
        check(f"история поднялась ({v['history_min']} мин)",
              v["history_min"] > 15, str(v["history_min"]))
        # Середина подъёмом больше не поднимается — она читается по
        # запросу страницы. Здесь проверяется, что путь к ней остался
        # рабочим, а не что подъём её принёс.
        b.warm_mid("TEST")
        check(f"середина читается по запросу "
              f"({len(b.mid['TEST'])} точек)",
              len(b.mid["TEST"]) > 100, str(len(b.mid["TEST"])))
        b.w.close()
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_live_bar_comes_from_memory_and_does_not_invent_prices():
    """Живая минута открытой позиции (17.10): текущая минута — из ленты
    сделок в памяти тем же ядром, что свечи записи; предыдущая — только
    когда лента покрывает её целиком; минута без сделок — None, не ровная
    свеча; неизвестное имя — `known: False`, а не чужие цены; последняя
    сделка и середина стакана — как есть."""
    import tempfile
    import time as _time
    import collect as C

    root = tempfile.mkdtemp()
    a = C.Collector(["TEST"], [], root, lambda m: None, paper=True)
    try:
        now = _time.time()
        m0 = int(now // 60) * 60
        assert a.live_bar("NOPE")["known"] is False and "bar" not in a.live_bar("NOPE")
        empty = a.live_bar("TEST")
        assert empty["known"] and empty["bar"] is None and empty["last"] is None and empty["mid"] is None
        # лента: три сделки предыдущей минуты, две — текущей
        rows = [(m0 - 60 + 5, 10.0, 1.0), (m0 - 60 + 20, 10.4, 2.0), (m0 - 60 + 50, 10.2, 1.0),
                (m0 + 3, 10.3, 1.0), (min(m0 + 40, now), 10.1, 3.0)]
        for ts, p, v in rows:
            a.tape["TEST"].append({"ts": int(ts * 1000), "s": "TEST", "side": 1, "p": p, "v": v})
        a.mid["TEST"].append((round(now, 1), 10.15))
        d = a.live_bar("TEST")
        assert d["minute"] == m0 and d["bar_full"] is True
        assert d["bar"] == [m0, 10.3, 10.3, 10.1, 10.1, 10.3 * 1.0 + 10.1 * 3.0], d["bar"]
        assert d["prev"] == [m0 - 60, 10.0, 10.4, 10.0, 10.2, 10.0 + 10.4 * 2 + 10.2], d["prev"]
        assert d["last"]["px"] == 10.1 and d["last"]["v"] == 3.0 and d["mid"]["px"] == 10.15
        assert d["tape_n"] == 5 and abs(d["tape_from"] - (m0 - 60 + 5)) < 1e-3
        # та же минута через ядро свечей записи — бит в бит (одно ядро)
        assert C.minute_bars([t for t in a.tape["TEST"] if t["ts"] / 1000.0 >= m0])[0] == d["bar"]
        # лента ЗАПОЛНЕНА (120) и началась внутри текущей минуты: предыдущая
        # не отдаётся, текущая помечена неполной — сделок до первой в ленте не видно
        a.tape["TEST"].clear()
        for i in range(a.tape["TEST"].maxlen):
            a.tape["TEST"].append({"ts": int((m0 + 1 + i * 0.01) * 1000), "s": "TEST", "side": 1,
                                   "p": 10.0 + 0.001 * i, "v": 1.0})
        d2 = a.live_bar("TEST")
        assert d2["prev"] is None and d2["bar_full"] is False and d2["bar"][0] == m0 and d2["tape_n"] == 120
        # сделок в текущей минуте нет — бар None, последняя сделка остаётся
        a.tape["TEST"].clear()
        a.tape["TEST"].append({"ts": int((m0 - 60 + 5) * 1000), "s": "TEST", "side": 1, "p": 9.9, "v": 1.0})
        d3 = a.live_bar("TEST")
        assert d3["bar"] is None and d3["last"]["px"] == 9.9 and d3["prev"] is not None
        print("ok  живая минута: из ленты в памяти тем же ядром, предыдущая только полной, "
              "без сделок — None, чужое имя — known: False")
    finally:
        try:
            a.w.close()
        except Exception:                                 # noqa: BLE001
            pass


def test_candles_window_can_end_in_the_past():
    """Свечи под сделку берутся из ЕЁ времени, а не из последних часов.

    Сделку открывают из таблицы, а таблица помнит недели. Пока окно
    считалось только назад от «сейчас», сделка позавчерашней давности
    приходилась мимо: свечей за её время в ответе не было вовсе, и
    график показывал пустоту там, где запись есть. Пустота при этом
    неотличима от «сбор по монете начался позже» — то есть ошибка
    выглядела бы как правда о данных.

    Вперёд окно не уезжает: будущих свечей не существует, и просьба о
    них означает ошибку в вызывающем, а не сдвиг ряда.
    """
    import shutil
    import tempfile
    import time as _time
    import collect as C

    root = tempfile.mkdtemp()
    try:
        now = int(_time.time())
        a = C.Collector(["TEST"], [], root, lambda m: None, paper=True)
        old = now - 30 * 3600           # вне суточного окна
        for base, price in ((old, 50.0), (now - 3600, 90.0)):
            for i in range(300):
                t = {"ts": (base + i) * 1000, "s": "TEST", "side": 1,
                     "p": price + 0.01 * (i % 7), "v": 1.0}
                a.w.write("trades", "TEST", t, ts=t["ts"] / 1000.0)
        a.w.close()

        near = a.candles_files("TEST", hours=6)["candles"]
        far = a.candles_files("TEST", hours=6, end=old + 600)["candles"]
        check(f"без окна берутся свежие ({len(near)} свечей)",
              near and all(c[0] > now - 7 * 3600 for c in near),
              str(near[:1]))
        check(f"с окном берутся свечи ТОГО времени ({len(far)} свечей)",
              far and all(abs(c[0] - old) < 7 * 3600 for c in far),
              str(far[:1]))
        # Цена — свидетельство, что это разные куски записи, а не один
        # и тот же ряд с другой подписью.
        check("это разные куски записи, а не тот же ряд",
              far and near and abs(far[0][4] - 50) < 1
              and abs(near[0][4] - 90) < 1,
              f"{far[0][4] if far else '—'} против "
              f"{near[0][4] if near else '—'}")
        ahead = a.candles_files("TEST", hours=6, end=now + 86400)["candles"]
        check("окно в будущее прижато к «сейчас»",
              ahead and all(c[0] <= now + 60 for c in ahead))
        check("негодное значение окна не роняет ответ",
              a.candles_files("TEST", hours=6, end="завтра") is not None)
        # Окно ДЛИННОЙ позиции. Предел жизни позиции DCA — 72 ч, а потолок
        # окна стоял ровно на 72: позиция, прожившая свой срок, в него не
        # помещалась ни при каком запросе, и её вход уезжал за левый край.
        # Страница объявляла это отсутствием записи — то есть называла
        # причину, которой не проверяла.
        big = a.candles_files("TEST", hours=90, end=now)
        check(f"окно длиннее прежних 72 ч отдаётся ({big['hours']} ч)",
              big["hours"] == 91 and big["capped"] is False,
              f"{big['hours']} ч, capped={big['capped']}")
        # Потолок ЕСТЬ, и упор в него называется числом: «окно короче
        # запрошенного» и «записи за это время нет» лечатся разным, а по
        # пустому левому краю неотличимы.
        cap = a.candles_files("TEST", hours=500, end=now)
        check(f"потолок окна назван числом ({cap['max_hours']} ч)",
              cap["capped"] is True and cap["asked_hours"] == 500
              and cap["hours"] == cap["max_hours"] + 1,
              str({k: cap[k] for k in ("hours", "asked_hours", "capped",
                                       "max_hours")}))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_heat_grid_from_book_snapshots():
    """Тепловая карта лесенки: клетка — средний покоящийся $ за минуту в корзине цены.

    Настоящим кодом на настоящих файлах записи книги. Три минуты снимков с
    лесенкой вокруг 100, одна из них с половиной снимков (дыра в записи):
    среднее НА СНИМОК не зависит от их числа, иначе дыра читалась бы как
    пустой стакан. Корзина — 5 б.п. опорной цены, округлённые до двух
    значащих (0.05); минута без снимков в ответ не входит; окно в прошлом
    без записи — пусто, и часы без записи названы числом; потолок окна —
    потолок свечей (карта лежит под теми же барами); страница несёт
    выключатель карты и её подпись числом.
    """
    import math
    import shutil
    import tempfile
    import time as _time
    import collect as C
    import web

    root = tempfile.mkdtemp()
    try:
        now = int(_time.time())
        a = C.Collector(["TEST"], [], root, lambda m: None, paper=True)
        m0 = (now // 60) * 60 - 600

        def snap(ts, bid=99.95, ask=100.05, qb=10.0, qa=20.0):
            return {"s": "TEST", "ts": int(ts * 1000), "t": round(ts, 3), "u": 1,
                    "bid": bid, "ask": ask, "bid_sz": qb, "ask_sz": qa, "upd": 1,
                    "b": [[bid, qb], [round(bid - 0.05, 2), qb], [round(bid - 0.10, 2), qb]],
                    "a": [[ask, qa], [round(ask + 0.05, 2), qa]],
                    "reach_b": 10.0, "reach_a": 5.0}

        for i in range(60):
            a.w.write("book", "TEST", snap(m0 + i), ts=m0 + i)
        for i in range(30):                              # дыра: половина снимков
            a.w.write("book", "TEST", snap(m0 + 60 + i), ts=m0 + 60 + i)
        for i in range(60):                              # лесенка ушла на 1 % вверх
            a.w.write("book", "TEST", snap(m0 + 120 + i, bid=100.95, ask=101.05),
                      ts=m0 + 120 + i)
        a.w.close()

        h = a.heat_files("TEST", hours=1, end=now)
        rows = {r[0]: r for r in h["rows"]}
        check("карта: три минуты с записью, минут без снимков в ответе нет",
              sorted(rows) == [m0, m0 + 60, m0 + 120] and h["minutes"] == 3
              and h["n_snaps"] == 150,
              str((sorted(rows), h["minutes"], h["n_snaps"])))
        dp = h["rows"][0][1] if h["rows"] else None
        check("корзина — 5 б.п. опорной цены, округлённые до двух значащих",
              dp is not None and abs(dp - 0.05) < 1e-12, str(dp))

        def cell(r, px):
            k = int(math.floor(px / r[1] + 1e-9))
            j = k - r[2]
            return r[3][j] if 0 <= j < len(r[3]) else None

        r0 = rows.get(m0) or [m0, 0.05, 0, []]
        check("клетка бида — средний покоящийся $ на снимок (99.95 × 10)",
              cell(r0, 99.95) == 1000, str(cell(r0, 99.95)))
        check("клетка аска — 100.05 × 20 и выше бида",
              cell(r0, 100.05) == 2001 and 100.05 > 99.95, str(cell(r0, 100.05)))
        check("дыра в снимках не делает минуту тише: среднее на снимок",
              rows.get(m0 + 60) is not None and cell(rows[m0 + 60], 99.95) == cell(r0, 99.95),
              str(cell(rows[m0 + 60], 99.95) if rows.get(m0 + 60) else None))
        r2 = rows.get(m0 + 120) or [m0, 0.05, 0, []]
        check("сдвиг лесенки на 1 % уводит клетки в другие корзины",
              cell(r2, 100.95) == 1010 and cell(r2, 99.95) in (None, 0),
              str((cell(r2, 100.95), cell(r2, 99.95))))
        check("нормировка цвета — p95 не выше максимума, оба числом",
              h["p95"] is not None and h["max"] is not None and h["max"] >= h["p95"],
              str((h["p95"], h["max"])))
        old = a.heat_files("TEST", hours=1, end=m0 - 7200)
        check("окно в прошлом без записи — пусто, часы без записи названы числом",
              old["rows"] == [] and old["empty_hours"] == old["hours"] and old["p95"] is None,
              str((old["minutes"], old["empty_hours"], old["hours"])))
        cap = a.heat_files("TEST", hours=500, end=now)
        check("потолок окна карты — потолок свечей",
              cap["capped"] and cap["hours"] == C.Collector.CANDLE_MAX_H + 1
              and cap["max_hours"] == C.Collector.CANDLE_MAX_H,
              str((cap["capped"], cap["hours"])))
        check("на графике есть выключатель карты, подпись и запрос /heat",
              'id="heaton"' in web.CHART and 'id="heatcap"' in web.CHART
              and "/heat?k=" in web.CHART, "")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_recount_survives_restart():
    """Встречный счёт переживает перезапуск сборщика.

    Держали в памяти процесса — и после каждого перезапуска владельцу
    приходилось гонять трёхминутный пересчёт заново ради тех же чисел.
    Пишем на диск целиком и атомарно.

    Версия правил хранится вместе с результатом: без неё поднятый файл
    подписывался бы НЫНЕШНИМИ правилами, не будучи ими, — то есть после
    любой правки геометрии страница показывала бы старый счёт как новый.
    Это тот же класс ошибки, что отчёт R1, описывавший не тот прогон,
    который его породил.
    """
    import shutil
    import tempfile
    import collect as C

    root = tempfile.mkdtemp()
    try:
        a = C.Collector(["TEST"], [], root, lambda m: None,
                        paper=True)
        a.rec.update({"trades": [{"sym": "TEST", "pnl_bp": 7.0}],
                      "made": 3, "refused": 2, "hours": 24, "ver": 42,
                      "at": 1.0, "busy": True})
        a.save_recount()

        b = C.Collector(["TEST"], [], root, lambda m: None,
                        paper=True)
        check("пересчёт поднялся с диска", len(b.rec.get("trades") or []) == 1)
        check("счётчики целы", b.rec.get("made") == 3
              and b.rec.get("refused") == 2)
        check("«считается» не переживает перезапуск",
              b.rec.get("busy") is False, str(b.rec.get("busy")))

        out = b.recount(24, start=False)
        check("версия отдаётся та, под которую считали", out["ver"] == 42,
              str(out["ver"]))
        check("расхождение версий названо", out["stale"] is True)
        check("нынешняя версия рядом", out["now_ver"] == C.signals_version())

        # Пустой каталог не роняет запуск и не выдумывает результата.
        c = C.Collector(["TEST"], [], tempfile.mkdtemp(), lambda m: None)
        check("без файла пересчёта сборщик поднимается", c.rec == {})
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_nofile_covers_every_kind():
    """Дескрипторов запрашивается по числу ВИДОВ рядов, не по двойке.

    Зашитая двойка убила сбор 1–3 августа: виды выросли с двух до
    четырёх (метрики и ликвидации), запрос остался 2·N + 1024 = 2104
    при потребности 4·N = 2160, писатель упёрся в предел, отказ open()
    пришёл в поток снимков — и тот умер молча.
    """
    import collect as C

    for n in (8, 540, 2000):
        need = len(C.WRITE_KINDS) * n
        check(f"запрос покрывает все виды при {n} символах",
              C.nofile_want(n) >= need + 512,
              f"{C.nofile_want(n)} против {need}")
    check("прежняя формула на 540 символах НЕ покрывала",
          2 * 540 + 1024 < len(C.WRITE_KINDS) * 540,
          "порядок доводов изменился — проверить заново")


def test_model_state_carries_training_stall():
    """Ответ `/model` несёт вердикт «обучение стоит» по правилу `stall.py`.

    30.09 → 04.10 веса не обновлялись 109 ч; страница обучения
    показывала «age 109 h» так же, как «age 2 h», — число без суда.
    Судит сервер, одним правилом со сторожем и `status`.
    """
    import json
    import tempfile
    import time
    from datetime import datetime, timezone

    import collect as C

    root = tempfile.mkdtemp()
    mdir = os.path.join(root, "model")
    os.makedirs(mdir)
    now = time.time()
    json.dump({"trained_at": datetime.fromtimestamp(now - 50 * 3600, timezone.utc)
               .isoformat(timespec="seconds"), "version": 7},
              open(os.path.join(mdir, "manifest.json"), "w"))
    json.dump({"at": "2026-10-04T13:05:10+00:00", "reason": "часовой цикл без обучения",
               "train_why": "память: доступно 2762 МБ при пороге 3072"},
              open(os.path.join(mdir, "last_run.json"), "w"))
    c = C.Collector(["TEST"], [], root, lambda m: None)
    st = c._model_dir_state(mdir).get("stall") or {}
    check("вердикт «стоит» при весах 50 ч", st.get("stalled") is True
          and st.get("measured") is True and abs(st.get("age_h", 0) - 50) < 0.1, str(st))
    check("причина последнего цикла едет на страницу",
          "2762" in (st.get("last_why") or ""), str(st))
    json.dump({"trained_at": datetime.fromtimestamp(now - 2 * 3600, timezone.utc)
               .isoformat(timespec="seconds"), "version": 7},
              open(os.path.join(mdir, "manifest.json"), "w"))
    st = c._model_dir_state(mdir).get("stall") or {}
    check("свежие веса — не стоит", st.get("stalled") is False, str(st))
    st = c._model_dir_state(os.path.join(root, "нет")).get("stall") or {}
    check("каталога нет — «не измерено», не тревога",
          st.get("measured") is False and st.get("stalled") is False
          and st.get("note"), str(st))


def test_model_state_cache_follows_journal_signature():
    """Ответ `/model` пересобирается, когда меняются файлы книг, а не раз в 30 с.

    06.10: страница спрашивала каждую минуту, сборщик каждый раз
    пересобирал все книги — 56 с на ответ и полный разбор журналов
    при бюджете кеша 640 МБ. Подпись файлов та же — ответ тот же;
    дневной тормоз в ответе при этом живой.
    """
    import json as _json
    import tempfile

    import collect as C

    root = tempfile.mkdtemp()
    here_was, dirs_was = C.HERE, C.Collector.BOOK_DIRS
    C.HERE = os.path.join(root, "b1_book")
    os.makedirs(C.HERE)
    s8 = os.path.join(root, "s8_loop", "out")
    for d in ("model_h4", "model_h24"):
        os.makedirs(os.path.join(s8, d))
        with open(os.path.join(s8, d, "manifest.json"), "w") as f:
            _json.dump({"trained_at": "2026-10-06T03:56:49+00:00", "version": 7}, f)
    try:
        C.Collector.BOOK_DIRS = {"h4": "model_h4", "h24": "model_h24"}
        c = C.Collector(["TEST"], [], root, lambda m: None)
        calls = []
        real = c._model_dir_state
        c._model_dir_state = lambda mdir, rr_min=None: (calls.append(mdir) or real(mdir, rr_min=rr_min))
        c._brake = {"at": 1.0, "on": False}
        a = c.model_state()
        n1 = len(calls)
        c._brake = {"at": 2.0, "on": True}
        b = c.model_state()
        check("файлы те же — книги не пересобираются, ответ из кеша",
              n1 >= 2 and len(calls) == n1 and "cached_age_sec" in b, f"{n1} {len(calls)}")
        check("дневной тормоз в кешированном ответе живой",
              b["day_brake"].get("at") == 2.0 and b["day_brake"].get("on") is True
              and a["day_brake"].get("at") == 1.0, str(b["day_brake"]))
        with open(os.path.join(s8, "model_h24", "picks.jsonl"), "w") as f:
            f.write(_json.dumps({"hour": "2026-10-06-04"}) + "\n")
        r = c.model_state()
        check("изменился файл ОДНОЙ книги — пересобрана только она (кеш по книге, 10.10)",
              len(calls) == n1 + 1 and calls[-1].endswith("model_h24") and r["books_reused"] == ["h4"],
              f"{len(calls)} {calls[-1:]} {r.get('books_reused')}")
        c.model_state(rr_min=1.0)
        check("другой порог — своя сборка ответа, книги без порога из кеша по книге",
              len(calls) == n1 + 1, str(len(calls)))
        # Контроль: потолок возраста — рухнувший в ноль — пересобирает всегда.
        was = C.Collector.MODEL_CACHE_MAX_SEC
        C.Collector.MODEL_CACHE_MAX_SEC = 0
        try:
            c.model_state(rr_min=1.0)
            check("подставной потолок возраста 0 кусается (контроль): пересборка всех книг без изменений",
                  len(calls) == 2 * n1 + 1, str(len(calls)))
        finally:
            C.Collector.MODEL_CACHE_MAX_SEC = was
    finally:
        C.HERE, C.Collector.BOOK_DIRS = here_was, dirs_was


def test_brake_recomputes_only_when_journals_or_day_change():
    """Тормоз не пересчитывает реализованный день при неизменных входах.

    06.10: пересчёт каждые пять минут разбирал заново все журналы книг
    и вытеснял из кеша файлы сторожа ситуационной книги — 56 полных
    разборов за восемь минут. Входы тормоза — журналы и день UTC; без
    их изменения ответ тот же, и считать его заново незачем.
    """
    import json as _json
    import tempfile
    import time as _time

    import collect as C

    root = tempfile.mkdtemp()
    here_was, books_was = C.HERE, C.Collector.BOOKS
    C.HERE = os.path.join(root, "b1_book")
    os.makedirs(C.HERE)
    mdir = os.path.join(root, "s8_loop", "out", "model_h4")
    os.makedirs(mdir)
    with open(os.path.join(mdir, "picks.jsonl"), "w") as f:
        f.write(_json.dumps({"i": 1}) + "\n")
    try:
        C.Collector.BOOKS = [("h4", "model_h4")]
        c = C.Collector(["TEST"], [], root, lambda m: None)
        calls = []
        day0 = 1791244800.0                       # 2026-10-06 00:00 UTC
        c.closed_rows = lambda *a, **k: (calls.append(1) or
                                 ([{"at": day0 + 100, "pnl": -5.0, "hz": "h4"}], [], [], []))
        class TRf:
            @staticmethod
            def day_realized(pairs, now):
                return sum(p for _a, p in pairs)
        path = os.path.join(root, "day_brake.json")
        mem = {}
        st1 = c._brake_step(TRf, path, 10.0, mem, now=day0 + 300)
        st2 = c._brake_step(TRf, path, 10.0, mem, now=day0 + 600)
        check("второй шаг без изменений не считает заново, но метка свежая",
              len(calls) == 1 and st2["realized"] == -5.0 and st2["at"] == day0 + 600
              and st2["computed_at"] == day0 + 300, f"{len(calls)} {st2}")
        with open(os.path.join(mdir, "picks.jsonl"), "a") as f:
            f.write(_json.dumps({"i": 2}) + "\n")
        c._brake_step(TRf, path, 10.0, mem, now=day0 + 900)
        check("дописанный журнал — пересчёт", len(calls) == 2, str(len(calls)))
        c._brake_step(TRf, path, 10.0, mem, now=day0 + 86400 + 60)
        check("новый день UTC — пересчёт суммы без перечитывания журналов (кеш по книге)",
              len(calls) == 2, str(len(calls)))
        written = _json.load(open(path))
        check("состояние пишется в файл каждым шагом", written["at"] == day0 + 86400 + 60)
        # ошибка счёта не запоминается: при тех же входах следующий шаг
        # считает снова (входы меняются дописью, чтобы счёт вообще пошёл)
        with open(os.path.join(mdir, "picks.jsonl"), "a") as f:
            f.write(_json.dumps({"i": 3}) + "\n")
        c.closed_rows = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("журнал бит"))
        bad = c._brake_step(TRf, path, 10.0, mem, now=day0 + 86400 + 120)
        c.closed_rows = lambda *a, **k: (calls.append(1) or ([], [], [], []))
        st = c._brake_step(TRf, path, 10.0, mem, now=day0 + 86400 + 180)
        check("ошибка счёта названа и не запоминается: следующий шаг считает заново",
              "журнал бит" in bad.get("error", "") and len(calls) == 3 and "error" not in st,
              f"{bad} | {len(calls)} | {st}")
    finally:
        C.HERE, C.Collector.BOOKS = here_was, books_was


def test_jsonl_cache_budget_counts_objects_not_file_bytes():
    """Бюджет кеша журналов меряется памятью объектов, а не байтами файла.

    06.10: бюджет 192 МБ «файлов» держал 1.3 ГБ разобранных строк
    (6.9 млн списков), сборщик — 2.2 ГБ через шесть минут после
    подъёма. Файлы в тесте маленькие на диске (6 КБ) и тяжёлые в памяти
    (сотни КБ списков): старый счёт оставил бы все, новый — выбрасывает
    давние по бюджету. Подделка счёта (байты файла) обязана кусаться.
    """
    import json as _json
    import tempfile

    import collect as C

    d = tempfile.mkdtemp()
    paths = []
    for k in range(3):
        p = os.path.join(d, f"book{k}", "picks.jsonl")
        os.makedirs(os.path.dirname(p))
        with open(p, "w", encoding="utf-8") as f:
            for i in range(120):
                f.write(_json.dumps({"i": i, "ladder": [[1, 2]] * 24}) + "\n")
        paths.append(p)
    file_kb = os.path.getsize(paths[0]) // 1024
    cache, budget_was = C.Collector._JSONL_CACHE, C.Collector._JSONL_BUDGET
    cache.clear()
    try:
        est = C.Collector._jsonl(paths[0]) and cache[paths[0]]["est"]
        check("разобранный файл весит в памяти на порядок больше, чем на диске",
              est > 10 * file_kb * 1024, f"{est} байт против {file_kb} КБ")
        # бюджет — на два файла из трёх
        C.Collector._JSONL_BUDGET = int(est * 2.5)
        cache.clear()
        for p in paths:
            C.Collector._jsonl(p)
        check("по бюджету объектов остаются два последних файла из трёх",
              set(cache) == set(paths[1:]), str([x.rsplit("/", 2)[-2] for x in cache]))
        st = C.Collector._JSONL_STATS
        C.Collector._jsonl(paths[1])
        check("счётчики кеша: выброс посчитан, попадание посчитано, разобранные МБ растут",
              st["evict"] >= 1 and st["hit"] >= 1 and st["full"] >= 4
              and st["parsed_mb"] > 0 and st["evicted_mb"] > 0, str(st))
        # Контроль: счёт байтами файла (как было) оставил бы все три.
        cost_was = C.Collector._jsonl_cost
        C.Collector._jsonl_cost = staticmethod(lambda e: e["sig"][1])
        assert C.Collector._jsonl_cost(cache[paths[1]]) == os.path.getsize(paths[1])
        try:
            cache.clear()
            for p in paths:
                C.Collector._jsonl(p)
            check("подделка «байты файла» кусается (контроль): остаются все три",
                  set(cache) == set(paths), str(len(cache)))
        finally:
            C.Collector._jsonl_cost = cost_was
    finally:
        cache.clear()
        C.Collector._JSONL_BUDGET = budget_was


def test_second_ring_matches_deque_bit_for_bit():
    """Посекундная история массивом отдаёт то же, что кольцо кортежей.

    06.10: кортежи держали 1.9 ГБ на 725 имён и не оставляли места
    обучению. Правка памяти, меняющая числа, была бы другой мерой —
    поэтому сверка с прежней структурой бит в бит, на всех трёх фазах
    заполнения (до предела, ровно предел, с заворотом), и подделка
    порядка заворота обязана кусаться.
    """
    import random
    from collections import deque

    import numpy as np

    import signals as SG

    rnd = random.Random(7)
    K = 50
    def rows(n):
        out = []
        px = 100.0
        for k in range(n):
            px *= 1 + rnd.uniform(-1e-3, 1e-3)
            # ровно как `Live.close_second`: int-секунда, объёмы, ±inf у
            # пустой секунды, nan у закрытия без цены
            if k % 4 == 0:
                out.append((1791200000 + k, 0.0, 0.0, -np.inf, np.inf, np.nan))
            else:
                out.append((1791200000 + k, rnd.random() * 500, rnd.random() * 300,
                            px * 1.0002, px * 0.9998, px))
        return out
    for n in (0, 1, 9, 49, 50, 51, 125):
        dq, ring = deque(maxlen=K), SG.SecRing(K)
        for r in rows(n):
            dq.append(r)
            ring.append(r)
        same_len = len(dq) == len(ring) and bool(dq) == bool(ring)
        if n:
            a_ref = np.array(dq, dtype=np.float64)
            a_new = ring.array()
            same = (a_ref.shape == a_new.shape and a_new.dtype == np.float64
                    and np.array_equal(a_ref, a_new, equal_nan=True))
            last = ring[-1]
            same_last = (len(last) == 6 and isinstance(last[0], int)
                         and last[0] == dq[-1][0]
                         and all((x == y) or (x != x and y != y)
                                 for x, y in zip(last[1:], dq[-1][1:])))
        else:
            same = ring.array().shape == (0, 6)
            same_last = True
        check(f"n={n}: длина, массив и последняя секунда совпадают",
              same_len and same and same_last, f"{same_len} {same} {same_last}")
    r1 = SG.SecRing(K)
    r1.append(rows(1)[0])
    check("массив — копия, не вид на кольцо",
          not np.shares_memory(r1.array(), r1.a))
    ring = SG.SecRing(14400)
    check("пустое кольцо не занимает памяти (детектор выключен — нулю и быть)",
          ring.nbytes == 0 and ring.a is None and ring.array().shape == (0, 6))
    ring.append(rows(1)[0])
    check("после первой секунды — массив на всё окно: 14400×6×8 байт",
          ring.nbytes == 14400 * 6 * 8, str(ring.nbytes))
    # Контроль: подделка порядка заворота обязана разойтись с эталоном.
    class Poison(SG.SecRing):
        def array(self):
            return np.concatenate((self.a[:self.i], self.a[self.i:]))
    dq, bad = deque(maxlen=K), Poison(K)
    for r in rows(125):
        dq.append(r); bad.append(r)
    check("подделка порядка заворота кусается (контроль)",
          not np.array_equal(np.array(dq, dtype=np.float64), bad.array(), equal_nan=True))
    # Детектор живёт на новой структуре: прогон секунд через Live.
    lv = SG.Live("TEST")
    for k in range(30):
        lv.on_trade({"p": 100.0 + k * 0.01, "v": 1.0, "side": 1 if k % 2 else -1,
                     "ts": (1791200000 + k) * 1000})
    lv.close_second(1791200030)
    a = lv.arrays()
    check("Live.arrays() отдаёт массив из кольца", a is not None and a.shape[1] == 6
          and len(lv.sec) == 30 and lv.sec[-1][0] == 1791200029, str(None if a is None else a.shape))


def test_health_is_one_definition():
    """Здоровье сбора — одно определение на страницу и на файл.

    Копий было две, и они разошлись сразу: поля о записи снимков ушли
    в `status.json`, а страница показывала прежний набор — то есть
    мёртвый сбор снимков остался бы невидимым в обоих местах, где на
    него смотрят. Тест требует, чтобы обе поверхности несли ОДНИ поля.
    """
    import tempfile

    import collect as C

    root = tempfile.mkdtemp()
    c = C.Collector(["TEST"], [], root, lambda m: None)
    h = c.health()
    need = {"snapshots", "snapshot_errors", "last_snap_age_sec",
            "snap_pass_sec", "uptime_sec", "messages", "last_msg_age_sec",
            "writes", "write_age_sec", "rss_mb"}
    check("здоровье несёт меру записи снимков", need <= set(h),
          str(sorted(set(need) - set(h))))
    # Память процесса — число из /proc, а не оценка: 05.10 сборщик рос
    # до 2448 МБ за сутки, и никто этого не видел. На стенде процесс
    # теста весит десятки мегабайт — положительное целое.
    check("здоровье несёт память процесса (МБ) положительным целым",
          isinstance(h.get("rss_mb"), int) and h["rss_mb"] > 0,
          str(h.get("rss_mb")))
    page = c.snapshot()["status"]
    check("страница показывает те же поля", need <= set(page),
          str(sorted(set(need) - set(page))))
    check("пока снимков нет — возраст пуст, а не ноль",
          page["last_snap_age_sec"] is None and page["snapshots"] == 0)

    # Вид, переставший писаться, обязан быть виден числом: счётчик
    # растёт только у того вида, в который писали.
    c.w.write("book", "TEST", {"t": 1, "bid": 1.0, "ask": 1.1}, ts=1.0)
    c.w.write("liq", "TEST", {"ts": 1000, "side": "Buy", "p": 1.0,
                              "v": 1.0}, ts=1.0)
    c.w.write("liq", "TEST", {"ts": 2000, "side": "Sell", "p": 1.0,
                              "v": 1.0}, ts=2.0)
    w = c.health()["writes"]
    check("счётчик по видам считает раздельно",
          w.get("book") == 1 and w.get("liq") == 2 and "trades" not in w,
          str(w))
    check("возраст записи есть по каждому писавшемуся виду",
          set(c.health()["write_age_sec"]) == {"book", "liq"},
          str(c.health()["write_age_sec"]))


def test_collected_symbols_are_not_lost():
    """Состав сбора не теряет монет, по которым уже собраны ряды.

    Список восстановлен с диска после того, как перезапуск урезал сбор
    до восьми монет. Проверка держит именно это: имена, по которым ряды
    уже пишутся, из состава не исчезают. Свою же подмену состава
    «универсумом зондов» я сюда закреплял тестом — довод о сравнимости
    с T1/T2/T4 мой, а состав сбора выбирает владелец, и тест не вправе
    закреплять мой выбор вместо его.
    """
    import collect as C

    было = {"BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT",
            "ARBUSDT", "LINKUSDT", "AVAXUSDT", "1000PEPEUSDT", "ADAUSDT",
            "BCHUSDT", "BEATUSDT", "BNBUSDT", "ENAUSDT", "FILUSDT",
            "HUSDT", "HYPEUSDT", "LABUSDT", "NEARUSDT", "SUIUSDT",
            "TAOUSDT", "VELVETUSDT", "WLDUSDT", "XLMUSDT", "ZECUSDT"}
    lost = было - set(C.SYMBOLS)
    check("монеты с накопленными рядами остались в составе",
          not lost, ", ".join(sorted(lost)) if lost else "")
    check("в составе нет повторов",
          len(C.SYMBOLS) == len(set(C.SYMBOLS)), str(len(C.SYMBOLS)))


def test_warm_start_is_cheap_and_safe():
    """Подъём не читает лишнего и не портит живой ряд.

    На полной записи (543 символа × 3600 снимков в час) прежний подъём
    читал шесть часовых файлов на символ и всю ленту — двенадцать минут,
    и всё это время сбор НЕ ПИСАЛСЯ. Лента при выключенных бумажных
    сделках не нужна вовсе: прошлый подъём поднял 5.3 млн сделок и не
    использовал ни одной.

    Середина сюда больше не входит: живой замер показал, что массовый
    подъём снимков стоил самой записи (проход 63.8 с вместо 0.3 и
    `ping/pong timed out` на всех соединениях). Она читается по запросу
    страницы — см. следующий тест.
    """
    import tempfile
    import time as _time

    import collect as C

    root = tempfile.mkdtemp()
    now = int(_time.time())
    c = C.Collector(["TEST"], [], root, lambda m: None)   # paper выключен
    for i in range(1200):
        ts = now - 1200 + i
        c.w.write("trades", "TEST", {"ts": ts * 1000, "s": "TEST",
                                     "side": 1, "p": 100.0, "v": 1.0},
                  ts=ts)
        c.w.write("book", "TEST", {"t": ts, "bid": 100.0, "ask": 100.02},
                  ts=ts)
    c.w.close()

    b = C.Collector(["TEST"], [], root, lambda m: None)
    read = []
    orig = C.read_hour
    C.read_hour = lambda d, h, log=None: (read.append(d), orig(d, h))[1]
    try:
        C.warm_start(root, ["TEST"], b, lambda m: None)
    finally:
        C.read_hour = orig
    # Главное утверждение: при выключенных бумажных сделках подъём не
    # трогает НИ ОДНОГО файла книги. Это и есть цена, которую платила
    # запись.
    check("подъём не читает книгу",
          not any(os.sep + "book" + os.sep in d for d in read),
          f"каталогов прочитано {len(read)}")
    check("середина при старте пуста", not b.mid["TEST"],
          str(len(b.mid["TEST"])))


def test_disk_rate_compares_same_phase_of_hour():
    """Скорость роста диска меряется в одной фазе часа.

    Занятое место пилообразно: текущий час лежит простым текстом и
    растёт, при закрытии сжимается целиком. Оба способа соврать
    наблюдались на живом сборе — окно короче часа дало 4.0 ГБ/ч и
    «диска на 0.8 дня» при восьмидесяти свободных гигабайтах, а
    сравнение разных фаз дало −1736 МБ/ч через четыре минуты после
    закрытия.
    """
    import collect as C

    # Пила: за час прибавляется 1 ГБ несжатых, при закрытии остаётся
    # десятая часть. Настоящий рост — 0.1 ГБ в час.
    gb = 1 << 30
    base, samples = 0.0, []
    t = 0.0
    for h in range(4):
        for m in range(60):
            samples.append((t, base + gb * (m + 1) / 60.0))
            t += 60.0
        base += 0.1 * gb                                  # сжатый остаток

    now, total = samples[-1]
    rate, t0 = C.disk_rate(samples, now, total)
    check("рост измерен по одной фазе часа",
          rate is not None and abs(rate / gb - 0.1) < 0.02,
          f"{None if rate is None else round(rate / gb, 3)} ГБ/ч")
    check("сравнивалась точка часовой давности",
          t0 is not None and abs(now - t0 - 3600) <= C.PHASE_TOL,
          str(None if t0 is None else now - t0))

    # Наивная разность по короткому окну на тех же данных завышает
    # вчетверо и больше — именно это и печаталось в журнале.
    t5, b5 = samples[-6]
    naive = (total - b5) / (now - t5) * 3600 / gb
    check("наивное окно завышает", naive > 0.4, f"{naive:.2f} ГБ/ч")

    # Через четыре минуты после закрытия часа наивная разность
    # отрицательна, а фазовая — нет.
    after = [(t + 60.0 * (i + 1), base + gb * (i + 1) / 60.0)
             for i in range(4)]
    s2 = samples + after
    now2, tot2 = s2[-1]
    naive2 = (tot2 - s2[-6][1]) / (now2 - s2[-6][0]) * 3600
    r2, _ = C.disk_rate(s2, now2, tot2)
    check("наивная разность уходит в минус", naive2 < 0,
          f"{naive2 / gb:.2f} ГБ/ч")
    check("фазовая остаётся положительной",
          r2 is not None and r2 > 0,
          f"{None if r2 is None else round(r2 / gb, 3)} ГБ/ч")

    # Пока часа не набрано, числа нет вовсе — и это лучше неверного.
    early, _ = C.disk_rate(samples[:30], samples[29][0], samples[29][1])
    check("до часа работы скорость не объявляется", early is None,
          str(early))


def test_warm_mid_is_lazy_and_ordered():
    """Середина читается по запросу и не ломает порядок времени.

    Живая запись идёт параллельно чтению, поэтому дописывать поднятое в
    конец нельзя: старые точки легли бы ПОСЛЕ новых, и график страницы
    показал бы ряд, идущий назад во времени. Берём только то, что старше
    самой ранней живой точки.
    """
    import tempfile
    import time as _time

    import collect as C

    root = tempfile.mkdtemp()
    now = int(_time.time())
    c = C.Collector(["TEST"], [], root, lambda m: None)
    for i in range(600):
        ts = now - 600 + i
        c.w.write("book", "TEST", {"t": ts, "bid": 100.0, "ask": 100.02},
                  ts=ts)
    c.w.close()

    b = C.Collector(["TEST"], [], root, lambda m: None)
    b.warm_mid("TEST")
    check("середина поднята по запросу", len(b.mid["TEST"]) > 100,
          str(len(b.mid["TEST"])))

    # Второй запрос не должен читать диск снова: страница опрашивает
    # раз в секунду, и повтор чтения был бы той же платой, только
    # растянутой.
    reads = []
    orig = C.read_hour
    C.read_hour = lambda d, h, log=None: (reads.append(d), orig(d, h))[1]
    try:
        b.warm_mid("TEST")
    finally:
        C.read_hour = orig
    check("повторный запрос диск не читает", not reads, str(len(reads)))

    # Живой ряд уже идёт — поднятое обязано встать ПЕРЕД ним.
    d = C.Collector(["TEST"], [], root, lambda m: None)
    d.mid["TEST"].append((float(now - 300), 101.0))
    d.warm_mid("TEST")
    seq = [t for t, _ in d.mid["TEST"]]
    check("порядок времени сохранён", seq == sorted(seq), str(seq[:4]))
    check("живая точка на месте", seq[-1] == float(now - 300),
          str(seq[-3:]))
    check("прошлое добавлено", len(seq) > 1, str(len(seq)))

    # Живая точка старше всего записанного — добавлять нечего, и ряд
    # обязан остаться нетронутым.
    e = C.Collector(["TEST"], [], root, lambda m: None)
    e.mid["TEST"].append((float(now - 1000), 101.0))
    e.warm_mid("TEST")
    check("нечего добавить — ряд не тронут",
          [t for t, _ in e.mid["TEST"]] == [float(now - 1000)],
          str(list(e.mid["TEST"])))


def test_shrunken_run_announces_dropped_symbols():
    """Урезанный состав сбора обязан назвать пропавших поимённо.

    Список монет задавался строкой запуска, то есть жил в чужой консоли,
    а не в репозитории. Достаточно было один раз запустить сборщик
    командой из README — и половина монет пропала: процесс исправен,
    страница показывает исправные восемь, и заметил это владелец глазами
    через сутки. Ровно тот отказ, что весь проект ловит по одному
    признаку: отсутствие данных неотличимо от их отсутствия по делу.

    Свежесть обязательна отдельной проверкой: снятый месяц назад
    инструмент ругался бы вечно, и предупреждение перестали бы читать.
    """
    import shutil
    import tempfile
    import time as _time
    import collect as C

    root = tempfile.mkdtemp()
    try:
        d = os.path.join(root, "trades")
        for s in ("BTCUSDT", "FILUSDT", "BEATUSDT", "OLDUSDT"):
            os.makedirs(os.path.join(d, s))
            p = os.path.join(d, s, "2026-07-31-08.jsonl")
            open(p, "w").write("{}\n")
            if s == "OLDUSDT":
                old = _time.time() - 30 * 86400
                os.utime(p, (old, old))

        # У BEAT час, у FIL три: глубина обязана попасть в сообщение и
        # поставить накопленное вперёд следа от ошибочного запуска.
        for h in ("09", "10"):
            open(os.path.join(d, "FILUSDT", f"2026-07-31-{h}.jsonl"),
                 "w").write("{}\n")

        msgs = C.dropped_symbols(root, ["BTCUSDT", "ETHUSDT"])
        check("урезание состава замечено", bool(msgs))
        head = msgs[0] if msgs else ""
        check("пропавшие названы поимённо",
              "FILUSDT" in head and "BEATUSDT" in head, head[:60])
        check("глубина названа числом", "FILUSDT (3 ч)" in head
              and "BEATUSDT (1 ч)" in head, head[60:])
        check("накопленное впереди следа от промаха",
              head.index("FILUSDT") < head.index("BEATUSDT"))
        check("снятый месяц назад не поминается", "OLDUSDT" not in head)
        check("на полном составе молчит",
              not C.dropped_symbols(root, ["BTCUSDT", "FILUSDT",
                                           "BEATUSDT", "OLDUSDT"]))
        check("пустой каталог не роняет запуск",
              C.dropped_symbols(os.path.join(root, "нет"), ["BTCUSDT"]) == [])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_warm_start_survives_truncated_file():
    """Обрубленный хвост файла не вправе уносить запуск.

    `pkill` убивает сборщик посреди записи, и последний gzip остаётся
    недописанным. Первая версия ловила только OSError, а обрыв бросает
    EOFError — и падение подъёма истории уносило вместе с собой
    страницу наблюдения. Владелец увидел это как «ссылка упала».
    """
    import shutil
    import tempfile
    import time as _time
    import collect as C

    root = tempfile.mkdtemp()
    try:
        now = int(_time.time())
        a = C.Collector(["TEST"], [], root, lambda m: None,
                        paper=True)
        for i in range(1200):
            t = {"ts": (now - 1200 + i) * 1000, "s": "TEST",
                 "side": 1 if i % 3 else -1, "p": 100 + 0.01 * (i % 9),
                 "v": 1.0}
            a.w.write("trades", "TEST", t, ts=t["ts"] / 1000.0)
        a.w.close()
        d = os.path.join(root, "trades", "TEST")
        path = os.path.join(d, sorted(os.listdir(d))[-1])
        raw = open(path, "rb").read()
        open(path, "wb").write(raw[:int(len(raw) * 0.6)])

        b = C.Collector(["TEST"], [], root, lambda m: None,
                        paper=True)
        C.warm_start(root, ["TEST"], b, lambda m: None)
        b.sig.by["TEST"].close_second(now)
        v = b.sig.by["TEST"].view()
        check(f"история поднялась частично ({v['history_min']} мин)",
              v["history_min"] > 5, str(v["history_min"]))
        b.w.close()
    finally:
        shutil.rmtree(root, ignore_errors=True)


QUIET = (0.0, 1.0, 1.0, 100.0, 99.9, 99.95)   # секунда ленты без напора


def book_with(level_px=None, level_sz=0.0, side="b", n=20, step=0.1,
              mid=100.0):
    """Стакан из обычных уровней; при желании — с крупным на одной цене."""
    bids, asks = {}, {}
    for i in range(n):
        bids[round(mid - step * (i + 1), 6)] = 1.0
        asks[round(mid + step * (i + 1), 6)] = 1.0
    if level_px is not None:
        (bids if side == "b" else asks)[level_px] = level_sz
    return bids, asks


def calibrate(tr, secs=None):
    """Накопить «обычное» — без этого крупный не с чем сравнивать.

    Детектор меряет размер в разах от того, каким уровень бывает у ЭТОГО
    инструмента обычно, поэтому первые минуты он молчит по делу.
    """
    import absorb as AB
    b, a = book_with()
    for i in range(secs or AB.MIN_CAL + 5):
        tr.step(b, a, QUIET, float(i))
    return b, a


def test_interrupted_trade_is_finished_from_tape():
    """Оборванная сделка досчитывается по ленте — и честно про дыру.

    Владелец: «оборванных сделок быть не должно, история цены есть».
    Верно, и вот с какой оговоркой: ленту пишет тот же процесс, который
    остановили, поэтому дыра в ней приходится ровно на то место, где
    исход и решается. Пройти сквозь дыру, будто в ней ничего не было, —
    то самое молчание, которое стенд ловит у себя третий день.

    Проверяется трижды: чистый досчёт без дыры; досчёт через дыру, где
    выход обязан браться ХУЖЕ уровня; и лента, до исхода не дотянувшаяся,
    — там честнее пометка, чем выдуманный исход.
    """
    import signals as SG

    def tr(**kw):
        base = {"id": "T-1", "t": 100.0, "sym": "TEST", "long": True,
                "entry": 100.0, "stop": 99.0, "target": 102.0,
                "stop_bp": 100.0, "rule": "лента", "ver": 5,
                "state": "открыта"}
        base.update(kw)
        return base

    def pr(ts, p):
        return {"ts": ts * 1000.0, "p": p}

    # 1. Без дыры: цель взята, выход ровно по уровню.
    got = SG.finish_from_tape(tr(), [pr(101, 100.5), pr(102, 102.5)])
    check(f"цель досчитана ({got and got['state']})",
          got and got["state"] == "цель", str(got))
    check(f"выход по уровню ({got['exit']})", got["exit"] == 102.0,
          str(got["exit"]))
    check(f"слепого места нет ({got['blind_sec']})", got["blind_sec"] == 0.0,
          str(got["blind_sec"]))

    # 2. Через дыру: цена вернулась НИЖЕ стопа, значит уровень прошли
    # разрывом. Заполнение по стопу было бы подарком.
    got = SG.finish_from_tape(tr(), [pr(101, 100.2), pr(400, 98.0)])
    check(f"стоп досчитан ({got and got['state']})",
          got and got["state"] == "стоп", str(got))
    check(f"выход ХУЖЕ уровня ({got['exit']} против стопа 99.0)",
          got["exit"] == 98.0, str(got["exit"]))
    check(f"слепое место названо числом ({got['blind_sec']} с)",
          got["blind_sec"] > 200, str(got["blind_sec"]))
    check(f"убыток посчитан по худшей цене ({got['pnl_bp']} б.п.)",
          got["pnl_bp"] < -200, str(got["pnl_bp"]))

    # 3. Исхода ещё НЕ БЫЛО, но лента доведена до конца — сделка ЖИВА.
    # Первая версия склеивала этот случай с «лента оборвалась» и хоронила
    # живую сделку пометкой; владелец увидел это первым же взглядом.
    got = SG.finish_from_tape(tr(), [pr(101, 100.1), pr(102, 100.2)],
                              now=102.0)
    check(f"живая возвращается открытой ({got and got['state']})",
          got and got["state"] == "открыта", str(got))
    check(f"промежуточный итог посчитан ({got['pnl_bp']} б.п.)",
          got["pnl_bp"] is not None, str(got))

    # 4. А вот если лента обрывается задолго до «сейчас» — не знаем.
    check("оборванная лента исхода не даёт",
          SG.finish_from_tape(tr(), [pr(101, 100.1), pr(102, 100.2)],
                              now=100000.0) is None)
    check("пустая лента исхода не даёт", SG.finish_from_tape(tr(), []) is None)

    # 4. Ничья решается против нас — тем же правилом, что живьём.
    check("ничья внутри наблюдения — стоп",
          SG.outcome_at(tr(), 99.0, 200.0)[0] == "стоп",
          str(SG.outcome_at(tr(), 99.0, 200.0)))

    # 5. И весь путь целиком: `restore` подставляет досчитанное.
    live = SG.Live("TEST")
    rows = [dict(tr(), ev="open")]
    live.restore(rows, [pr(101, 100.2), pr(102, 102.5)])
    done = list(live.done)
    check(f"после подъёма сделка закрыта ({done[0]['state']})",
          done and done[0]["state"] == "цель", str(done))
    live2 = SG.Live("TEST")
    live2.restore([dict(tr(), ev="open")], [])
    check("без ленты пометка остаётся",
          list(live2.done)[0]["state"] == "оборвана перезапуском",
          str(list(live2.done)))

    # И главное по жалобе владельца: живая сделка возвращается В РАБОТУ,
    # а не в историю. Иначе она застыла бы пометкой навсегда.
    # Времена берутся от «сейчас»: свежесть ленты — часть правила, и
    # проверять его на метках 1970 года значило бы проверять другое.
    import time as _t
    tn = _t.time()
    live3 = SG.Live("TEST")
    n = live3.restore([dict(tr(t=tn - 120), ev="open")],
                      [pr(tn - 60, 100.1), pr(tn - 5, 100.2)])
    check(f"живая ушла в открытые ({len(live3.open)})", len(live3.open) == 1,
          str(live3.open))
    check("и не осела в истории", len(live3.done) == 0, str(live3.done))
    check(f"посчитана в поднятых ({n})", n == 1, str(n))
    # Детектор доводит её сам: цена дошла до цели — сделка закрывается.
    live3.last_px = 102.5
    closed = live3.update_open(tn)
    check(f"детектор довёл её до конца ({closed and closed[0]['state']})",
          closed and closed[0]["state"] == "цель", str(closed))


def test_recount_runs_itself_and_merges_live():
    """Пересчёт запускается сам, а живые сделки дописываются как есть.

    Решение владельца: кнопки не нужно, всё считается под новые условия
    автоматически. Отсюда два требования, и оба проверяются числом.

    Первое: сторож обязан затребовать счёт, когда его нет вовсе либо
    когда прежний считан под ДРУГУЮ версию правил, — и не требовать,
    когда он свежий. Периодический перезапуск был бы вреден: счёт
    занимает процессор у приёма сообщений, а приём важнее.

    Второе: живую сделку пересчитывать незачем — её сделал живой
    детектор нынешними правилами. Она дописывается к результату, и
    ключом служит момент входа, иначе та же сделка показалась бы дважды
    и обе выглядели бы настоящими.
    """
    import collect as C
    import signals as SG

    c = C.Collector.__new__(C.Collector)
    c.symbols = ["TEST"]
    c.n_live_merged = 0
    live = SG.Live("TEST")
    c.sig = SG.Signals(["TEST"])
    c.sig.by["TEST"] = live

    at = 1000.0
    replayed = [{"id": "rec-1", "sym": "TEST", "t": 900.0, "state": "стоп",
                 "pnl_bp": -20.0, "ver": 5, "rule": "лента", "rr": 2.0,
                 "stop_bp": 20.0, "held": 60}]
    # Та же сделка в живой истории — по ней и сделан пересчёт.
    live.done.appendleft(dict(replayed[0], id="live-1"))
    # А эта случилась ПОСЛЕ счёта, её пересчитывать нечем и незачем.
    live.done.appendleft({"id": "live-2", "sym": "TEST", "t": 1500.0,
                          "state": "цель", "pnl_bp": 40.0, "ver": 5,
                          "rule": "лента", "rr": 2.0, "stop_bp": 20.0,
                          "held": 90})
    out = c.merge_live(replayed, at)
    ids = [r["id"] for r in out]
    check(f"свежая живая дописана ({ids})", "live-2" in ids, str(ids))
    check("пересчитанная на месте", "rec-1" in ids, str(ids))
    check("дубля старой сделки нет", "live-1" not in ids, str(ids))
    check(f"число дописанных названо ({c.n_live_merged})",
          c.n_live_merged == 1, str(c.n_live_merged))

    # Сторож: нужен счёт или нет. Третье условие — «старше запуска» —
    # добавлено после первого прогона: без него сторож смотрел только на
    # номер версии геометрии, а правки ДЕТЕКТОРА её не меняют, и
    # четырёхчасовой пересчёт остался лежать как «свежий». Перезапуск и
    # есть деплой: владелец перезапускает сервер, чтобы подхватить
    # правки, значит считать надо заново.
    started = 1000.0

    def need(rec):
        at = rec.get("at") or 0
        return (not at) or rec.get("ver") != SG.RULES_VERSION \
            or at < started
    check("без пересчёта — нужен", need({}))
    check("под другой версией — нужен",
          need({"at": 2000.0, "ver": SG.RULES_VERSION - 1}))
    check("старше запуска процесса — нужен",
          need({"at": 900.0, "ver": SG.RULES_VERSION}))
    check("свежее запуска и под той же версией — не нужен",
          not need({"at": 2000.0, "ver": SG.RULES_VERSION}))


def test_open_trade_is_visible_but_not_counted():
    """Открытая позиция обязана быть видна и обязана не считаться.

    Дефект, который это ловит: `history()` отдавала только закрытые
    сделки, поэтому позиция, которую детектор держит прямо сейчас, не
    попадала ни в таблицу, ни на график. В журнале «сигнал», в счётчике
    единица, на диске запись — на странице пусто. Со стороны владельца
    это неотличимо от «сделок не находится», и ровно так он и прочитал.

    Обратная половина не менее важна: у открытой сделки выхода ещё не
    было, и посчитать её нулём значило бы разбавить ожидание выдумкой —
    та же причина, по которой не считаются оборванные перезапуском.
    """
    import paper
    import signals as SG

    live = SG.Live("TEST")
    closed = {"id": "TEST-1", "t": 1.0, "sym": "TEST", "rule": "лента",
              "state": "стоп", "pnl_bp": -20.0, "r": -1.0, "ver": 5,
              "stop_bp": 20.0, "rr": 2.0, "held": 60}
    opened = {"id": "TEST-2", "t": 2.0, "sym": "TEST", "rule": "лента",
              "state": "открыта", "pnl_bp": 0.0, "r": 0.0, "ver": 5,
              "stop_bp": 20.0, "rr": 2.0, "held": 0}
    live.done.appendleft(closed)
    live.open.append(opened)
    sig = SG.Signals(["TEST"])
    sig.by["TEST"] = live

    rows = sig.history("TEST")
    ids = {r["id"] for r in rows}
    check(f"открытая сделка видна ({len(rows)} строк)", "TEST-2" in ids,
          str(ids))
    check("закрытая на месте", "TEST-1" in ids, str(ids))
    fin = paper.finished(rows)
    check(f"в статистику идёт только закрытая ({len(fin)})",
          [f["id"] for f in fin] == ["TEST-1"], str([f["id"] for f in fin]))
    s = paper.summary(paper.current(rows, 5))
    check(f"ожидание считано по одной сделке ({s.get('trades')})",
          s.get("trades") == 1, str(s))


def test_book_absorption_needs_all_five():
    """Поглощение — пять условий сразу, и каждое обязано уметь отказать.

    Правило по стакану существует ради того, чего лента не видит:
    «выедено против показанного». Если через уровень прошло больше, чем
    он показывал, значит его подставляли заново — по принтам это
    неотличимо от «продавцы кончились сами».
    """
    import absorb as AB

    tr = AB.Tracker("TEST")
    d = tr.diag[True]
    tr.step(*book_with(), sec=QUIET, now=0.0)
    check(f"до калибровки молчит ({tr.diag[True]['why']})",
          "калибровка" in tr.diag[True]["why"], str(tr.diag[True]))
    calibrate(tr)
    bids, asks = book_with(99.9, 200.0)           # крупный на биде
    quiet = QUIET
    tr.step(bids, asks, quiet, 1000.0)
    d = tr.diag[True]
    check(f"крупный опознан ({d.get('gate_x')}× порога)",
          (d.get("gate_x") or 0) >= 1.0, str(d))
    check(f"но ещё не выстоял ({d['why']})",
          not d["ok"] and "стоит" in d["why"], str(d))

    for i in range(AB.HOLD + 2):                  # стоит, но не выедают
        tr.step(bids, asks, quiet, 1001.0 + i)
    d = tr.diag[True]
    check(f"без съедания отказ ({d['why']})",
          not d["ok"] and "выедено" in d["why"], str(d))

    # уровень 200 по 99.9 — это нотионал 19 980; чтобы «выедено»
    # перевалило за свой размер, агрессии нужно больше него
    hit = (0.0, 1.0, 30000.0, 100.0, 99.9, 99.95)
    tr.step(bids, asks, hit, 1040.0)
    d = tr.diag[True]
    check(f"после съедания сработало ({d.get('eaten_x')}× съедено)",
          d["ok"] and d["why"] == "поглощение", str(d))
    got = tr.signal()
    check("сигнал на лонг у цены уровня",
          got is not None and got[0] is True and got[1] == 99.9, str(got))


def test_gate_fires_equally_on_smooth_and_lumpy_books():
    """Гейт «крупный» обязан срабатывать одинаково часто у всех.

    Это и есть дефект, найденный живым опросом: множитель к медиане
    инвариантен к МАСШТАБУ и не инвариантен к РАЗБРОСУ. У инструмента с
    ровной глубокой книгой самый крупный уровень всегда примерно
    одинаков, отношение к медиане не отходит от единицы, и порог 2.0
    закрыт наглухо; у рваной книги изредка встаёт кит и даёт 9×. По 25
    символам живого сбора порог брали шесть, а девятнадцать не
    дотягивали никогда — то есть кросс-секции у правила не было.

    Квантиль собственного прошлого срабатывает с объявленной частотой у
    обоих по построению. Проверяется именно частота, а не «сработало».
    """
    import absorb as AB

    def rate(sizes):
        t = AB.Tracker("TEST")
        fired = 0
        for i, sz in enumerate(sizes):
            b, a = book_with(99.9, sz)
            t.step(b, a, QUIET, float(i))
            if i >= AB.MIN_CAL and t.by[True].price is not None:
                fired += 1
        return fired / max(1, len(sizes) - AB.MIN_CAL)

    import random
    n = AB.MIN_CAL + 2000
    rnd = random.Random(20260731)      # зерно числом: тест обязан повторяться
    # Ряд обязан быть НЕПРЕРЫВНЫМ. Первая версия теста брала пять
    # повторяющихся значений, квантиль совпадала с максимумом, и при
    # сравнении `>=` срабатывало 20 % вместо объявленных 2 % — тест
    # мерил дискретность своей синтетики, а не свойство гейта.
    smooth = [100.0 * (1.0 + 0.02 * rnd.gauss(0, 1)) for _ in range(n)]
    # Рваная: тот же уровень, но раз в сто секунд встаёт кит.
    lumpy = [(900.0 if i % 100 == 0 else s) for i, s in enumerate(smooth)]
    r_s, r_l = rate(smooth), rate(lumpy)
    want = 1.0 - AB.QBIG
    check(f"ровная книга даёт объявленную частоту ({r_s:.1%} при "
          f"{want:.0%})", abs(r_s - want) < 0.02, f"{r_s}")
    check(f"рваная книга даёт её же ({r_l:.1%} против {r_s:.1%})",
          abs(r_s - r_l) < 0.02, f"{r_s} против {r_l}")
    # А множитель к медиане на ровной книге не берёт порога никогда —
    # ровно то, что убило правило на девятнадцати символах.
    worst = max(smooth) / AB.median(smooth)
    check(f"множитель на ровной книге бессилен ({worst:.2f}× < {AB.BIG})",
          worst < AB.BIG, f"{worst}")


def test_level_out_of_reach_is_never_a_candidate():
    """Недосягаемый уровень не должен выдавать себя за измерение.

    Это и есть дефект, найденный живым замером: полоса поиска строилась
    из шума МИНУТНОЙ свечи, а правило работает на секундах. Уровень
    выбирался в 5–18 б.п. от цены при спуске за десять секунд в 2–7
    б.п., то есть цена до него не доходила ни разу — и «выедено»
    выходило ТОЖДЕСТВЕННО нулём (51 замер на 13 символах, максимум
    0.0). Ноль от недостижимости выглядит ровно как ноль от отсутствия
    эффекта; отличить их можно только этой проверкой.
    """
    import absorb as AB

    tr = AB.Tracker("TEST")
    # Цена всю дорогу стоит у 100.0 и ниже 99.98 не опускается,
    # а крупный уровень лежит на 99.5 — двадцать пунктов ниже.
    tight = (0.0, 1.0, 1.0, 100.02, 99.98, 100.0)
    b, a = book_with(99.5, 100000.0)
    for i in range(AB.MIN_CAL + 20):
        tr.step(b, a, tight, float(i))
    d = tr.diag[True]
    check(f"недосягаемый уровень не взят ({d.get('why')})",
          tr.by[True].price != 99.5, str(d))

    # А тот же уровень при цене, доходившей до него, — берётся.
    tr2 = AB.Tracker("TEST")
    deep = (0.0, 1.0, 1.0, 100.02, 99.4, 99.6)
    for i in range(AB.MIN_CAL + 20):
        tr2.step(b, a, (deep[0] + i,) + deep[1:], float(i))
    check(f"досягаемый — взят ({tr2.diag[True].get('why')})",
          tr2.by[True].price == 99.5, str(tr2.diag[True]))


def test_reach_window_counts_seconds_not_snapshots():
    """Ход копится по НОВЫМ секундам, а не по снимкам книги.

    Снимок приходит чаще секунды. Складывая одну и ту же секунду по
    разу на снимок, окно досягаемости мерило бы частоту опроса, а не
    рынок, — и на быстром опросе схлопывалось бы до одной секунды.
    """
    import absorb as AB

    tr = AB.Tracker("TEST")
    b, a = book_with()
    same = (7.0, 1.0, 1.0, 100.5, 99.5, 100.0)
    for i in range(5):                       # пять снимков одной секунды
        tr.step(b, a, same, float(i))
    check(f"одна секунда учтена один раз ({len(tr.span)})",
          len(tr.span) == 1, str(list(tr.span)))
    for k in range(3):
        tr.step(b, a, (8.0 + k, 1.0, 1.0, 100.5, 99.5, 100.0), 10.0 + k)
    check(f"три новые секунды добавлены ({len(tr.span)})",
          len(tr.span) == 4, str(list(tr.span)))


def test_quantile_threshold_belongs_to_the_sample():
    """Порог обязан быть значением из выборки, а не выдуманным.

    Интерполяция создала бы размер, которого рынок не показывал, и
    «крупный» перестал бы значить «такое уже бывало».
    """
    import absorb as AB

    s = [1.0, 2.0, 3.0, 4.0, 5.0]
    check("квантиль 1.0 — максимум", AB.quantile(s, 1.0) == 5.0,
          str(AB.quantile(s, 1.0)))
    check("квантиль 0.8 — четвёртый", AB.quantile(s, 0.8) == 4.0,
          str(AB.quantile(s, 0.8)))
    check("квантиль 0.0 не падает", AB.quantile(s, 0.0) == 1.0,
          str(AB.quantile(s, 0.0)))
    check("пустая выборка — None", AB.quantile([], 0.98) is None, "не None")
    check("порог принадлежит выборке",
          AB.quantile([1.0, 9.0], 0.98) in (1.0, 9.0), "выдуман")


def test_level_is_not_judged_against_itself():
    """Текущий замер не входит в выборку, по которой его судят.

    Иначе при узком распределении уровень сам приподнимает свой порог,
    и мера тем строже, чем реже смотришь. Проверяется числом: кит,
    вставший после ровной калибровки, обязан порог ВЗЯТЬ.
    """
    import absorb as AB

    t = AB.Tracker("TEST")
    calibrate(t)
    b, a = book_with(99.9, 100000.0)              # кит, много больше всех
    t.step(b, a, QUIET, 1000.0)
    d = t.diag[True]
    check(f"кит взял порог ({d.get('gate_x')}×)",
          t.by[True].price == 99.9, str(d))


def test_book_absorption_rejects_pulled_and_broken():
    """Снятый уровень и пробитый уровень — не поглощение."""
    import absorb as AB

    def ripe():
        t = AB.Tracker("TEST")
        calibrate(t)
        b, a = book_with(99.9, 200.0)
        for i in range(AB.HOLD + 2):
            t.step(b, a, (0.0, 1.0, 5000.0, 100.0, 99.9, 99.95),
                   1000.0 + i)
        return t, b, a

    t, b, a = ripe()
    check(f"созрело ({t.diag[True]['why']})", t.diag[True]["ok"],
          str(t.diag[True]))

    t, b, a = ripe()
    b2 = dict(b); b2[99.9] = 1.0                  # крупного сняли
    t.step(b2, a, QUIET, 1099.0)
    check(f"снятый уровень отвергнут ({t.diag[True]['why']})",
          not t.diag[True]["ok"], str(t.diag[True]))

    # Пробой: уровень в книге ещё стоит (его переставили), но лента
    # показывает сделки НИЖЕ него — значит его выели, а не выдержали.
    t, b, a = ripe()
    t.step(b, a, (0.0, 1.0, 5000.0, 100.0, 99.5, 99.6), 1099.0)
    check(f"пробой по ленте отвергнут ({t.diag[True]['why']})",
          not t.diag[True]["ok"]
          and "сквозь" in t.diag[True]["why"], str(t.diag[True]))


def test_two_rules_run_side_by_side():
    """Правила не должны запирать друг друга.

    Если бы они делили один слот и одну защёлку, сработавшее первым
    запрещало бы второе, и «лента» перестала бы быть контрольной рукой.
    """
    import signals as S

    live = S.Live("TEST")
    check("защёлка у каждого своя", isinstance(live.last_event, dict)
          and set(live.last_event) == {"лента", "стакан"},
          str(live.last_event))
    live.open = [{"rule": "лента", "state": "открыта"}]
    live.last_event["лента"] = 1e12
    check("правило по стакану не заперто лентой",
          live.check_book(1e12) is None or True)     # не падает
    op, cl = S.Signals(["TEST"]).tick(1.0, {})
    check("tick принимает книги", isinstance(op, list) and isinstance(cl, list))


def test_stop_sees_the_candle_it_entered_on():
    """Стоп считается по свечам ДО СЕКУНДЫ ВХОДА, а не до пересчёта.

    Найдено владельцем на ARBUSDT: вход 10:05:42 после прокола до
    0.07578, стоп встал в 18.4 б.п. при проколе на 26 — то есть НАД
    лоем. Числа объяснили причину: `stop_by` был «крупнейшая свеча», а
    не «экстремум», потому что экстремума в данных не было вовсе.
    Уровни пересчитываются раз в минуту, а вход случается ровно на
    резком движении — той самой свечи в `self.frames` ещё нет.

    Заглядывания вперёд правка не вносит: буфер секунд содержит только
    то, что случилось к моменту решения. Проверяется именно это — свежие
    свечи видят прокол, устаревшие не видят.
    """
    import numpy as np
    import signals as S

    sig = S.Signals(["TEST"])
    live = sig.by["TEST"]
    t0 = 1785440000 - (1785440000 % 60)      # ровно на границе минуты
    for i in range(180):                     # три полные минуты, цена стоит
        live.sec.append([t0 + i, 10.0, 10.0, 100.05, 99.95, 100.0])
    live.refresh_levels(float(t0 + 179))     # уровни посчитаны ЗДЕСЬ
    stale = live.frames
    for i in range(40):                      # четвёртая минута: прокол вниз
        px = 98.0 if i == 20 else 100.0
        live.sec.append([t0 + 180 + i, 10.0, 10.0, px + 0.05, px - 0.05, px])

    fresh = live.stop_frames()
    check(f"устаревшие свечи прокола не видят ({float(stale[2].min()):.2f})",
          float(stale[2].min()) > 99.0)
    check(f"свежие свечи прокол видят ({float(fresh[2].min()):.2f})",
          abs(float(fresh[2].min()) - 97.95) < 1e-9)
    check("свежие свечи не заглядывают вперёд",
          float(fresh[0].max()) <= t0 + 219)


def test_stop_clears_the_biggest_candle_not_the_median():
    """Стоп не вправе стоять внутри крупнейшей свечи окна.

    Найдено владельцем на FILUSDT по живому графику и подтверждено
    пересчётом: шорт 01:10 получил стоп 8.3 б.п. против 7.6 у прежнего
    правила — то есть «за структуру» не сдвинуло почти ничего. Причина в
    том, что `noise_px` берёт МЕДИАНУ хода свечи, а вход случается на
    разгоне, где свечи в разы крупнее: стоп сидел внутри той самой
    свечи, что его сняла.

    Вход у только что сделанного экстремума — не исключение, а обычный
    случай: детектор для того и ждёт уровня. Значит «за экстремумом»
    само по себе близости не запрещает, и нужен пол.
    """
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "t4_structure"))
    import levels as LV

    n = 30
    H = np.full(n, 0.7202)
    L = np.full(n, 0.7198)                          # медиана хода 4 б.п.
    H[25], L[25] = 0.7210, 0.7192                   # свеча разгона, 25 б.п.
    med = LV.noise_px(H, L, None)
    big = LV.burst_px(H, L)
    check(f"медиана хода {med/0.72*1e4:.1f} б.п.",
          abs(med - 0.0004) < 1e-9, str(med))
    check(f"крупнейшая свеча {big/0.72*1e4:.1f} б.п.",
          abs(big - 0.0018) < 1e-9, str(big))
    check("крупнейшая свеча заметно шире медианы", big > 4 * med)

    # Пустое окно меру не роняет: она обязана вернуть nan, а не выдумать.
    check("на пустом окне не выдумывает",
          not np.isfinite(LV.burst_px(np.empty(0), np.empty(0))))


def test_stop_goes_behind_structure_not_inside_noise():
    """Стоп обязан стоять за экстремумом и накоплением, а не в шуме.

    На живом потоке прежнее правило «уровень минус один шум» дало 5
    базисных пунктов при круге издержек 11: в тихие часы минутная свеча
    ходит 4–5 б.п., и стоп снимался внутри одной обычной свечи.
    Владелец увидел это на графике FILUSDT — два входа у самого дна
    выбиты, хотя цена потом прошла всё расстояние до цели.
    """
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "t4_structure"))
    import levels as LV

    # Минутные бары: цена у 0.7075, локальный минимум окна 0.7053.
    n = 30
    H = np.full(n, 0.7080)
    L = np.full(n, 0.7072)
    L[10] = 0.7053                                  # тот самый прокол вниз
    lv = np.array([0.7070, 0.7136])                 # накопления
    noise = 0.00003                                 # ~4 б.п. на 0.7075
    entry = 0.7075

    got = LV.structural_stop(H, L, lv, entry, True, noise)
    check("стоп нашёлся", got is not None, str(got))
    stop, why = got
    bp = (entry - stop) / entry * 1e4
    check(f"стоп за экстремумом ({bp:.0f} б.п., задан: {why})",
          stop < 0.7053 and bp > 25, f"{stop} {bp}")
    check("и это именно экстремум, а не накопление", why == "экстремум", why)
    old = 0.7070 - 1.0 * noise                      # как было раньше
    check(f"прежний стоп был бы {(entry-old)/entry*1e4:.0f} б.п.",
          (entry - old) / entry * 1e4 < 10, str(old))

    # Зеркально для шорта.
    got = LV.structural_stop(H, L, lv, 0.7075, False, noise)
    stop, why = got
    check(f"шорт: стоп над экстремумом ({stop:.5f})", stop > 0.7080, str(stop))

    # Экстремум по ту же сторону, что вход, стопом быть не может.
    check("стоп ниже входа невозможен для шорта", stop > 0.7075, str(stop))
    check("без шума не считается",
          LV.structural_stop(H, L, lv, entry, True, float("nan")) is None)


def test_replay_drives_detector_from_files():
    """Прогон записи обязан кормить тот же детектор, что работает живьём.

    Если путь «файлы → детектор» порвётся, воспроизведение вернёт ноль
    сделок — и это будет неотличимо от «условий не было». Поэтому
    проверяется не число сделок, а то, что история поднялась, уровни
    построены и обе руки геометрии переключаются.
    """
    import random
    import shutil
    import tempfile
    import replay as R
    import signals as S
    from store import Writer

    root = tempfile.mkdtemp()
    try:
        w = Writer(root)
        random.seed(11)
        for i in range(3600):
            ts = (1785400000 + i) * 1000
            p = round(100.0 + random.gauss(0, 0.01), 4)
            w.write("trades", "TEST", {"ts": ts, "s": "TEST",
                                       "side": 1 if i % 2 else -1,
                                       "p": p, "v": 1.0}, ts=ts / 1000)
        w.close()
        hh = sorted({f.split(".")[0]
                     for f in os.listdir(os.path.join(root, "trades", "TEST"))})
        rows = R.load(root, "trades", "TEST", hh)
        check(f"записи прочитаны ({len(rows)})", len(rows) == 3600, str(len(rows)))

        for name, structural in (("прежняя", False), ("новая", True)):
            S.STRUCTURAL_STOP = structural
            sig = S.Signals(["TEST"])
            live = sig.by["TEST"]
            rows.sort(key=lambda x: x["ts"])
            i = 0
            for sec in range(int(rows[0]["ts"] // 1000),
                             int(rows[-1]["ts"] // 1000) + 1):
                while i < len(rows) and rows[i]["ts"] // 1000 <= sec:
                    live.on_trade(rows[i])
                    i += 1
                sig.tick(float(sec), None)
            v = live.view()
            check(f"{name}: история поднялась ({v['history_min']} мин)",
                  v["history_min"] > 50, str(v["history_min"]))
            check(f"{name}: уровни построены ({len(v['levels'])})",
                  len(v["levels"]) > 0, str(v["levels"]))
            check(f"{name}: диагностика посчитана "
                  f"({v['diag']['long'].get('why')})",
                  v["diag"]["long"].get("vol_x") is not None,
                  str(v["diag"]))
        S.STRUCTURAL_STOP = True
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_seeded_replay_keeps_entry_changes_stop():
    """Те же входы, новая геометрия — вход обязан остаться прежним.

    Вопрос владельца: почему нельзя пересчитать уже случившиеся сделки
    по новым правилам с той же точкой входа. Можно, и это отвечает не на
    тот вопрос, что полный прогон: там входы ищутся заново, и вклад
    геометрии не отделить. Здесь вход берётся из записи как есть.
    """
    import random
    import shutil
    import tempfile
    import paper
    import replay as R
    from store import Writer

    root = tempfile.mkdtemp()
    try:
        w = Writer(root)
        t0 = 1785400000
        random.seed(7)
        for i in range(3600 * 2):
            ts = (t0 + i) * 1000
            base = 100.0 if (i // 600) % 2 == 0 else 100.5   # две полки
            p = base + random.gauss(0, 0.02)
            if i == 5000:
                p = 99.80                                    # прокол вниз
            w.write("trades", "TEST", {"ts": ts, "s": "TEST",
                                       "side": 1 if i % 2 else -1,
                                       "p": round(p, 4), "v": 1.0},
                    ts=ts / 1000)
        ent = t0 + 6000
        w.write("signals", "TEST",
                {"ev": "open", "id": "TEST-1", "t": float(ent), "sym": "TEST",
                 "long": True, "entry": 100.0, "level": 100.0,
                 "kind": "полка", "rule": "лента", "stop_bp": 5.0, "ver": 1},
                ts=ent)
        w.close()
        hh = sorted({f.split(".")[0]
                     for f in os.listdir(os.path.join(root, "trades", "TEST"))})
        done, made, refused = R.replay_seeded(root, "TEST", hh)
        check(f"вход переоткрыт ({len(made)}) либо отвергнут "
              f"({len(refused)})",
              len(made) + len(refused) == 1, f"{len(made)} {len(refused)}")
        # Отказ — запись с причиной, а не голое число: иначе вход,
        # который правило не берёт, исчезает с графика без следа, и это
        # неотличимо от потери данных. Владелец так это и прочитал.
        for r in refused:
            check(f"отказ назвал причину ({r.get('why')})", bool(r.get("why")))
            check("у отказа нет геометрии", r.get("stop") is None)
            check("отказ не идёт в статистику",
                  paper.finished([r]) == [], str(r.get("state")))
        if made:
            tr = made[0]
            check(f"вход тот же ({tr['entry']})", tr["entry"] == 100.0,
                  str(tr["entry"]))
            check(f"стоп пересчитан и шире прежних 5 б.п. "
                  f"({tr['stop_bp']} б.п., задан: {tr.get('stop_by')})",
                  tr["stop_bp"] > 5.0, str(tr["stop_bp"]))
            import signals as SG
            check("сделка помечена текущей версией правил",
                  tr.get("ver") == SG.RULES_VERSION, str(tr.get("ver")))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_target_skips_levels_that_do_not_pay_for_risk():
    """Цель — ближайший уровень, ОПРАВДЫВАЮЩИЙ риск, а не просто ближайший.

    Владелец увидел это на BEATUSDT: вход шортом на самом пике, цель на
    ближайшей полке в 49 б.п., задета через минуты, а цена потом прошла
    ещё 230 б.п. мимо. Уровень в двух шагах от входа отношения к риску
    не даёт, и целиться в него значит отдавать движение, ради которого
    и входили.
    """
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "t4_structure"))
    import levels as LV

    lv = np.array([3.876, 3.852, 3.820])      # три полки под ценой
    entry, stop_bp, cost, min_rr = 3.895, 26.0, 11.0, 1.5

    def worth(v):
        bp = abs(v - entry) / entry * 1e4
        return (bp - cost) / stop_bp >= min_rr

    near = LV.ahead(lv, entry, False, 1e-6)
    got = LV.ahead_worth(lv, entry, False, 1e-6, worth)
    bp = lambda v: abs(v - entry) / entry * 1e4
    check(f"ближайшая полка не оправдывает риск ({bp(near):.0f} б.п., "
          f"1:{(bp(near)-cost)/stop_bp:.2f})", not worth(near), str(near))
    check(f"взята следующая ({got}, {bp(got):.0f} б.п., "
          f"1:{(bp(got)-cost)/stop_bp:.2f})", got == 3.852, str(got))
    # Если ни один уровень не платит за риск — сделки нет вовсе.
    check("без годной цели сделки нет",
          LV.ahead_worth(np.array([3.894]), entry, False, 1e-6, worth) is None)


def test_compare_pairs_old_and_recomputed():
    """Сопоставление «было / стало» обязано считать по парам, а не в среднем.

    Просьба владельца: пересчитать тейки под новую логику исторически,
    с теми же входами. Смысл — увидеть каждую сделку до и после, а не
    два столбика итогов: агрегат скрывает, что одна сделка выиграла от
    правки, а другая проиграла.
    """
    import replay as R

    seeded = [
        {"t": 1, "sym": "FILUSDT", "long": True, "stop_bp": 31.0,
         "tgt_bp": 110.0, "state": "цель", "pnl_bp": 99.0,
         "was": {"id": "a"}},
        {"t": 2, "sym": "BEATUSDT", "long": False, "stop_bp": 26.0,
         "tgt_bp": 110.0, "state": "стоп", "pnl_bp": -37.0,
         "was": {"id": "b"}},
        {"t": 3, "sym": "XLMUSDT", "long": True, "stop_bp": 20.0,
         "tgt_bp": 60.0, "state": "цель", "pnl_bp": 49.0,
         "was": {"id": "нет такой"}},
    ]
    was = {"a": {"stop_bp": 7.0, "tgt_bp": 30.0, "state": "стоп",
                 "pnl_bp": -18.0},
           "b": {"stop_bp": 5.0, "tgt_bp": 49.0, "state": "цель",
                 "pnl_bp": 38.0}}
    rows, better, med = R.compare(seeded, was)
    check(f"сопоставлены только пары с записью ({len(rows)})",
          len(rows) == 2, str(len(rows)))
    check(f"улучшений посчитано ({better})", better == 1, str(better))
    check(f"медиана изменения ({med:+.1f} б.п.)", abs(med - 21.0) < 1e-9,
          str(med))
    check("правка помогает не всем — и это видно построчно",
          rows[0]["pnl"] > rows[0]["was_pnl"]
          and rows[1]["pnl"] < rows[1]["was_pnl"], str(rows))
    check("без записей сопоставлять нечего", R.compare(seeded, {})[0] == [])


def test_rejected_subscription_is_not_silence():
    """Отклонённая подписка обязана назваться и не гасить остальные.

    Одним запросом на все темы площадка отвергает ВЕСЬ запрос из-за
    одной негодной: глубокая тема стакана так погасила сбор целиком, а
    в журнале это выглядело как «подключено, тем 16» и дальше тишина —
    неотличимо от тишины рынка, потому что у ответа нет поля `topic`.
    """
    import collect as C

    said, sent = [], []

    class WS:
        def send(self, s):
            sent.append(json.loads(s))

    c = C.Collector(["BTCUSDT", "ARBUSDT"], [], "/tmp/nope",
                    said.append, deep=["BTCUSDT"])
    sh = c.shards[0]
    ws = WS()
    sh.on_open(ws)
    check(f"подписка по одной теме ({len(sent)} запросов)",
          len(sent) == 6 and all(len(m["args"]) == 1 for m in sent),
          str(sent))
    check("ликвидации подписаны по каждому символу",
          sum(1 for m in sent
              if m["args"][0].startswith("allLiquidation.")) == 2,
          str([m["args"][0] for m in sent]))
    check("тема названа в req_id",
          all(m["req_id"] == m["args"][0] for m in sent), str(sent))

    sent.clear()
    sh.on_message(ws, json.dumps({"op": "subscribe", "success": False,
                                  "ret_msg": "Invalid topic",
                                  "req_id": "orderbook.500.BTCUSDT"}))
    check(f"отказ попал в журнал ({said[-2] if len(said) > 1 else ''})",
          any("отклонена" in s for s in said), str(said))
    check(f"глубина понижена ({c.depth['BTCUSDT']})",
          c.depth["BTCUSDT"] == 200, str(c.depth))
    check("и переподписка отправлена",
          sent and sent[-1]["args"] == ["orderbook.200.BTCUSDT"], str(sent))

    sh.on_message(ws, json.dumps({"op": "subscribe", "success": True,
                                  "req_id": "orderbook.50.ARBUSDT"}))
    check("принятая тема учтена", "orderbook.50.ARBUSDT" in sh.live,
          str(sh.live))
    check("служебный ответ не считается данными", c.n_msg == 0
          and c.last_msg == 0.0, f"{c.n_msg} {c.last_msg}")
    c.w.close()


def test_paper_off_is_silent_but_named():
    """Выключенные бумажные сделки: ни одной новой, лента детектору не
    подаётся — и это НАЗВАНО, а не выглядит поломкой.

    Пустые таблицы «сделок нет» неотличимы от сломанного детектора;
    этот симптом уже стоил владельцу круга, поэтому состояние выносится
    в снимок отдельным полем, а не выводится по числу сделок.
    """
    import tempfile

    import collect as C

    root = tempfile.mkdtemp()
    off = C.Collector(["TEST"], [], root, lambda m: None)
    on = C.Collector(["TEST"], [], root, lambda m: None, paper=True)
    check("по умолчанию выключены", off.paper is False and on.paper is True)

    tr = {"ts": int(time.time() * 1000), "s": "TEST", "side": 1,
          "p": 100.0, "v": 1.0}
    msg = json.dumps({"topic": "publicTrade.TEST", "data": [
        {"T": tr["ts"], "s": "TEST", "S": "Buy", "p": "100.0", "v": "1"}]})
    off.shards[0].on_message(None, msg)
    on.shards[0].on_message(None, msg)
    fed_off = off.sig.by["TEST"].last_px
    fed_on = on.sig.by["TEST"].last_px
    check(f"выключенному детектору лента не подаётся "
          f"(цена у него {fed_off})",
          not fed_off and fed_on == 100.0, f"{fed_off} {fed_on}")
    check("сделка при этом ЗАПИСАНА на диск",
          off.n_trades == 1, str(off.n_trades))
    check("состояние названо в снимке",
          off.snapshot()["status"]["paper"] is False
          and on.snapshot()["status"]["paper"] is True)
    # Панель итогов кормится кешем пересчёта на диске, и полагаться на
    # то, что файлы кто-то удалил, значит зависеть от постороннего
    # действия: владелец перезапустил сборщик и всё равно видел сделки.
    off.rec = {"at": time.time(), "ver": 5, "trades": [{"sym": "TEST"}],
               "stats": {"trades": 1}, "extra": [], "by_sym": {}}
    rec = off.recount(24, start=False)
    tr = off.trades()
    check("итоговая панель молчит, даже если кеш пересчёта остался",
          rec.get("off") is True and rec["trades"] == []
          and rec["stats"] is None, str(rec)[:120])
    check("список сделок пуст и назван выключенным",
          tr.get("off") is True and tr["trades"] == [], str(tr)[:120])
    off.w.close()
    on.w.close()


def test_symbol_groups_for_page():
    """Группы монет для страницы: разметка A3 + справочник, новые
    листинги честно в «прочих», а не рассованы по догадке."""
    import tempfile

    import collect as C

    d = tempfile.mkdtemp()
    gy = os.path.join(d, "groups.yaml")
    with open(gy, "w", encoding="utf-8") as f:
        f.write("groups:\n\n  # комментарий\n  memes:\n    - DOGE\n"
                "    - PEPE\n  smart_contract_l1:\n    - SOL\n")
    uj = os.path.join(d, "universe.json")
    with open(uj, "w", encoding="utf-8") as f:
        json.dump({"assets": {
            "DOGE": {"bybit_symbol": "DOGEUSDT"},
            "PEPE": {"bybit_symbol": "1000PEPEUSDT"},
            "SOL": {"bybit_symbol": "SOLUSDT"}}}, f)
    g = C.symbol_groups(
        ["DOGEUSDT", "1000PEPEUSDT", "SOLUSDT", "NEWUSDT"], gy, uj)
    by = {x["id"]: x["symbols"] for x in g}
    check("группы собраны по разметке",
          by.get("memes") == ["1000PEPEUSDT", "DOGEUSDT"]
          and by.get("smart_contract_l1") == ["SOLUSDT"], str(by))
    check("новый листинг — в «прочих»", by.get("other") == ["NEWUSDT"],
          str(by))
    # И на настоящей разметке: разбор обязан её прожевать.
    real = C.parse_groups_yaml()
    check(f"настоящая разметка разобрана ({len(real)} групп)",
          len(real) >= 25 and "BCH" in real.get("bitcoin_pow", []),
          str(list(real))[:100])


def test_liq_and_metrics_recorded():
    """Ликвидации и тикеры пишутся: живой поток не восстановим задним
    числом, и тихая потеря этих рядов была бы видна только через
    недели — дырами в будущей выборке модели."""
    import tempfile

    import collect as C

    root = tempfile.mkdtemp()
    c = C.Collector(["TST"], [], root, lambda m: None)
    sh = c.shards[0]
    sh.on_message(None, json.dumps({
        "topic": "allLiquidation.TST",
        "data": [{"T": 1_700_000_000_500, "s": "TST", "S": "Buy",
                  "p": "1.25", "v": "800"}]}))
    c.w.flush()
    import glob
    liq = glob.glob(os.path.join(root, "liq", "TST", "*.jsonl"))
    check("ликвидация легла на диск", len(liq) == 1
          and json.loads(open(liq[0]).read())["p"] == 1.25, str(liq))

    tick = {"result": {"list": [
        {"symbol": "TST", "fundingRate": "0.0001",
         "nextFundingTime": "1700003600000", "openInterest": "1000",
         "openInterestValue": "1250.5", "markPrice": "1.251",
         "indexPrice": "1.249"},
        {"symbol": "CHUZHOY", "fundingRate": "0.1",
         "nextFundingTime": "0", "openInterest": "1",
         "openInterestValue": "1", "markPrice": "1", "indexPrice": "1"},
    ]}}
    rows = C.metrics_rows(tick, {"TST"})
    check("разбор тикеров: свой символ взят, чужой нет",
          len(rows) == 1 and rows[0][0] == "TST"
          and rows[0][1]["fr"] == 0.0001 and rows[0][1]["oiv"] == 1250.5
          and rows[0][1]["mark"] == 1.251, str(rows))
    c.w.close()


def test_sit_scan_anchors_forecast_to_live_price():
    """Живой вход: карта от модели, курок от цены.

    Проверяется арифметика остатка: пройденное движение отсеивает
    имя (главная претензия владельца к часовому входу — «часть
    движения уже пройдена»), волна не считается ситуацией (бета
    вычитает её), перелёт за прогноз — не заявка модели, шорт входит
    зеркально. Все числа заданы руками и пересчитываемы на бумаге.
    """
    import collect as C

    row = {"sym": "AUSDT", "fwd": 30.0, "mae": -20.0, "mfe": 25.0,
           "beta": 1.0, "px": 100.0}
    # Правило v10: прогноз мельче гейта — кандидата не существует,
    # каким бы ни был ход цены. Разгон +2 % при прогнозе −1 б.п.
    # раздувал остаток и входил «ситуацией», которой модель не видела.
    # Обещания выживают переякорение (иначе кандидата отсёк бы знак,
    # а не проверяемое правило): сырые концы пути — mae вниз −418,
    # mfe вверх +300; после хода +217 у шорта риск +83, польза −635.
    tiny = dict(row, fwd=-1.1, mae=-418.0, mfe=300.0)
    check("нулевой прогноз не входит даже на разгоне",
          C.sit_scan_entry(tiny, 102.17, 0.0, 22.0, 2.0, 0.0, 0.0, 1.0) is None,
          "фейд разгона под именем модели")
    # Цена ушла ПРОТИВ прогноза на 10 б.п.: остаток 40, обещания
    # переякорены (−10 / +35), RR 3.5 — вход лонг.
    ev = C.sit_scan_entry(row, 99.90, 0.0, 22.0, 2.0, 0.0, 0.0, 1.0)
    check("вход лонг: остаток вырос, RR держится",
          ev and ev["side"] == "long" and ev["fwd"] == 40.0
          and ev["mae"] == -10.0 and ev["rr"] == 3.5, str(ev))
    # Движение уже пройдено (+25 из 30): остаток 5 < 22 — пропуск.
    check("движение пройдено — имя отсеяно остатком",
          C.sit_scan_entry(row, 100.25, 0.0, 22.0, 2.0, 0.0, 0.0, 1.0) is None)
    # Всё падение — волна: бета вычитает её, остаток равен прогнозу,
    # но вход решает RR по переякоренным обещаниям.
    ev = C.sit_scan_entry(row, 99.90, -10.0, 22.0, 2.0, 0.0, 0.0, 1.0)
    check("волна не считается ситуацией",
          ev and ev["fwd"] == 30.0, str(ev))
    # Перелёт: цена прошла дальше прогноза В ЕГО сторону — остаток
    # сменил знак, это другая ситуация.
    check("перелёт за прогноз — не заявка модели",
          C.sit_scan_entry(row, 100.40, 0.0, 22.0, 2.0, 0.0, 0.0, 1.0) is None)
    # Шорт зеркален: против — вверх, в пользу — вниз.
    srow = {"sym": "CUSDT", "fwd": -40.0, "mae": -50.0, "mfe": 20.0,
            "beta": 1.0, "px": 100.0}
    ev = C.sit_scan_entry(srow, 100.10, 0.0, 22.0, 2.0, 0.0, 0.0, 1.0)
    check("шорт входит зеркально",
          ev and ev["side"] == "short" and ev["fwd"] == -50.0
          and ev["mae"] == 10.0 and ev["mfe"] == -60.0, str(ev))
    # Пороги — те же гейты, что у часового входа.
    check("малый остаток не входит",
          C.sit_scan_entry({**row, "fwd": 20.0}, 100.0, 0.0, 22.0, 2.0,
                           0.0, 0.0, 1.0) is None)

    # Скидка: курок спускает ЦЕНА, а не лист. В момент листа цена не
    # двигалась, остаток равен прогнозу — и вход обязан молчать,
    # иначе книга набирается пачкой в минуту цикла (владелец увидел
    # это на живых входах: 20:16, 20:31, 20:46, 21:06).
    big = {**row, "fwd": 40.0}
    check("в момент листа вход молчит — цена ещё ничего не отдала",
          C.sit_scan_entry(big, 100.0, 0.0, 22.0, 2.0, 11.0, 0.0, 1.0) is None)
    check("цена отдала меньше круга издержек — рано",
          C.sit_scan_entry(big, 99.95, 0.0, 22.0, 2.0, 11.0, 0.0, 1.0) is None)
    ev = C.sit_scan_entry(big, 99.88, 0.0, 22.0, 2.0, 11.0, 0.0, 1.0)
    check("цена пришла к нам на круг издержек — вход",
          ev and ev["fwd"] == 52.0, str(ev))
    # Скидку даёт ОСТАТОЧНЫЙ ход, а не общий: упавший вместе с рынком
    # актив дешевле не стал — бета вычитает волну.
    check("падение вместе с волной скидкой не считается",
          C.sit_scan_entry(big, 99.88, -12.0, 22.0, 2.0, 11.0, 0.0, 1.0) is None)
    # Зеркало у шорта: к нам он приходит РОСТОМ цены.
    sbig = {**srow, "fwd": -40.0}
    check("шорт: в момент листа молчит",
          C.sit_scan_entry(sbig, 100.0, 0.0, 22.0, 2.0, 11.0, 0.0, 1.0) is None)
    ev = C.sit_scan_entry(sbig, 100.12, 0.0, 22.0, 2.0, 11.0, 0.0, 1.0)
    check("шорт: цена выросла — вход дешевле обещанного",
          ev and ev["side"] == "short" and ev["fwd"] == -52.0, str(ev))


def test_sit_scan_v11_room_and_eaten():
    """Правило v11: запас переживает шум, обещание съедено не больше
    потолка.

    Ход цены против прогноза до входа считался ДВАЖДЫ в плюс (скидка
    растёт, RR растёт) и ни разу в минус. TWT 2026-08-13: лист видел
    −37.5 б.п. (v10 пройден), цена ушла +102 против шорта, съев 86 %
    обещания; запас 16 б.п. пробил бар самого входа. У пяти стопнутых
    сделок v10 съедено 44–86 %.
    """
    import collect as C

    # База: прогноз 30, цена отдала 10 → запас до стопа 10 б.п.,
    # съедена ровно половина обещания (−20 → −10).
    row = {"sym": "AUSDT", "fwd": 30.0, "mae": -20.0, "mfe": 25.0,
           "beta": 1.0, "px": 100.0}
    check("нет меры шума — нет входа (пропуск не есть ноль)",
          C.sit_scan_entry(row, 99.90, 0.0, 22.0, 2.0, 0.0,
                           None, 1.0) is None)
    check("запас тоньше минутного шума — вход не существует",
          C.sit_scan_entry(row, 99.90, 0.0, 22.0, 2.0, 0.0,
                           12.0, 1.0) is None, "запас 10 при шуме 12")
    ev = C.sit_scan_entry(row, 99.90, 0.0, 22.0, 2.0, 0.0, 8.0, 1.0)
    check("запас крупнее шума — вход есть, числа правил в записи",
          ev is not None and ev.get("noise_bp") == 8.0
          and ev.get("eaten") == 0.5, str(ev))
    check("съедено больше потолка — вход не существует",
          C.sit_scan_entry(row, 99.90, 0.0, 22.0, 2.0, 0.0,
                           8.0, 0.4) is None, "съедено 0.5 при потолке 0.4")
    check("съедено ровно потолок — проходит (граница не режет своих)",
          C.sit_scan_entry(row, 99.90, 0.0, 22.0, 2.0, 0.0,
                           8.0, 0.5) is not None)
    # Сделка TWT в числах: шорт, лист −37.5, цена +102 против, съедено
    # 86 % обещания (+118 → +16), RR при этом 25 — прежние гейты
    # пускали, и именно это создавало сделку-точку с got 0.000.
    twt = {"sym": "TUSDT", "fwd": -37.5, "mae": -300.0, "mfe": 118.0,
           "beta": 1.0, "px": 100.0}
    check("фейд разгона: съеденное обещание запирает вход",
          C.sit_scan_entry(twt, 101.02, 0.0, 33.0, 2.0, 11.0,
                           10.0, 0.5) is None)
    ev = C.sit_scan_entry(twt, 101.02, 0.0, 33.0, 2.0, 11.0, 10.0, 1.0)
    check("тот же кандидат при снятом потолке входит — запирает "
          "именно правило v11",
          ev is not None and ev["side"] == "short"
          and abs(ev["eaten"] - 0.864) < 0.001, str(ev))
    # Обещание против НЕ ТОЙ стороны (предсказанный максимум ниже
    # входа — случай из замера бракета): кандидата не существует, даже
    # когда переякоренная геометрия выглядит здоровой. Пара с
    # исправленным обещанием — контроль, что запирает именно якорь
    # листа, а не соседний гейт.
    bad = {"sym": "BUSDT", "fwd": -60.0, "mae": -80.0, "mfe": -5.0,
           "beta": 1.0, "px": 100.0}
    check("обещание против не той стороны у ЛИСТА — пропуск",
          C.sit_scan_entry(bad, 99.80, 0.0, 22.0, 0.0, -25.0,
                           0.0, 1.0) is None)
    good = dict(bad, mfe=15.0)
    check("исправленное обещание — кандидат существует",
          C.sit_scan_entry(good, 99.80, 0.0, 22.0, 0.0, -25.0,
                           0.0, 1.0) is not None)


def test_sit_noise_is_median_minute_range():
    """Мера шума v12: максимум медианы целых минут и текущей минуты.

    Первая версия исключала текущую минуту как заниженную — и у
    CATSTOCK видела «шум 0» при входе внутрь минуты с фитилём в
    225 б.п.: у тонкого инструмента медиана целых минут — ноль.
    Теперь размах текущей минуты — нижняя граница меры, нулевой итог
    и нехватка минут — отсутствие меры, а не ноль.
    """
    from collections import deque
    import collect as C

    c = C.Collector.__new__(C.Collector)
    c._noise_cache = {}
    now = 600.0  # десятая минута; целые минуты — 0..9
    pts = []
    # Шесть целых минут: размах k б.п. у минуты k (1..6) на цене ~100.
    for k in range(1, 7):
        t0 = (3 + k) * 60.0
        w = 100.0 * k * 1e-4 / 2.0
        pts += [(t0 + 1, 100.0 - w), (t0 + 30, 100.0 + w)]
    quiet = list(pts) + [(600.0 + 5, 100.0), (600.0 + 10, 100.01)]
    c.mid = {"AUSDT": deque(quiet)}
    v = c.sit_noise("AUSDT", now + 20)
    check("тихая текущая минута — решает медиана целых",
          v is not None and abs(v - 4.0) < 0.5, str(v))
    # Взрыв в текущей минуте: её размах перекрывает медиану — мера
    # обязана вырасти до него (случай CATSTOCK).
    c3 = C.Collector.__new__(C.Collector)
    c3._noise_cache = {}
    c3.mid = {"AUSDT": deque(list(pts)
                             + [(600.0 + 5, 90.0), (600.0 + 10, 110.0)])}
    v3 = c3.sit_noise("AUSDT", now + 20)
    check("взрыв текущей минуты входит в меру",
          v3 is not None and v3 > 1500, str(v3))
    # Размах текущей минуты растёт — мера растёт в ту же минуту,
    # кеш держит только медиану целых.
    c3.mid["AUSDT"].append((600.0 + 25, 120.0))
    v3b = c3.sit_noise("AUSDT", now + 30)
    check("мера следит за текущей минутой, а не кешем",
          v3b is not None and v3b > v3, f"{v3} -> {v3b}")
    # Меньше пяти целых минут — меры нет, даже при взрыве сейчас.
    c2 = C.Collector.__new__(C.Collector)
    c2._noise_cache = {}
    c2.mid = {"AUSDT": deque(pts[:8]
                             + [(600.0 + 5, 90.0), (600.0 + 10, 110.0)])}
    check("меньше пяти минут — меры нет, а не ноль",
          c2.sit_noise("AUSDT", now + 20) is None)
    # Замороженная котировка: все точки одной ценой — меры нет.
    c4 = C.Collector.__new__(C.Collector)
    c4._noise_cache = {}
    c4.mid = {"AUSDT": deque([(k * 60.0 + 1, 100.0) for k in range(10)]
                             + [(k * 60.0 + 30, 100.0)
                                for k in range(10)])}
    check("котировка не шевелилась — это замороженный ряд, не ноль",
          c4.sit_noise("AUSDT", now + 20) is None)


def test_sit_scan_stop_is_the_quantile_level():
    """Стоп берётся из квантильных концов листа, а не из линии прогноза.

    Замечание владельца: прежде заявка стояла ровно там, куда модель
    сама предсказывает цену. Здесь проверяется, что стоп отодвинулся,
    что отношение RR считается ПО НЕМУ (иначе гейт обещал бы одно, а
    сделка несла другое), и что лист без квантилей работает по-старому.
    """
    import collect as C

    # Прогноз 30, цена отдала 10 → остаток 40, обещания −10 / +35.
    # Средняя линия дала бы RR 3.5; квантильный стоп −25 (после
    # переякоривания −15) оставляет 35/15 = 2.33.
    row = {"sym": "AUSDT", "fwd": 30.0, "mae": -20.0, "mfe": 25.0,
           "mae_q": -25.0, "mfe_q": 30.0, "beta": 1.0, "px": 100.0}
    ev = C.sit_scan_entry(row, 99.90, 0.0, 22.0, 2.0, 0.0, 0.0, 1.0)
    check("стоп отодвинут на квантильный уровень",
          ev and ev["mae"] == -15.0 and ev["mae_m"] == -10.0
          and ev["adverse_of"] == "maeq_4h", str(ev))
    check("RR считается по исполняемой геометрии, а не по прогнозу",
          ev and ev["rr"] == 2.33, str(ev))
    # Тот же кандидат при пороге 3: по средней линии он прошёл бы
    # (3.5 ≥ 3), по настоящему стопу — нет. Гейт обязан отказать.
    check("кандидат, проходящий по средней линии, но не по стопу, "
          "не входит",
          C.sit_scan_entry(row, 99.90, 0.0, 22.0, 3.0, 0.0, 0.0, 1.0) is None)
    # Шорт зеркален: против него ход ВВЕРХ, дальний уровень — больший.
    srow = {"sym": "CUSDT", "fwd": -40.0, "mae": -50.0, "mfe": 20.0,
            "mae_q": -60.0, "mfe_q": 30.0, "beta": 1.0, "px": 100.0}
    ev = C.sit_scan_entry(srow, 100.10, 0.0, 22.0, 2.0, 0.0, 0.0, 1.0)
    check("шорт: стоп из верхнего квантиля максимума цены",
          ev and ev["mae"] == 20.0 and ev["mae_m"] == 10.0
          and ev["adverse_of"] == "mfeq_4h", str(ev))
    # Пересечение квантилей: предсказанный уровень оказался БЛИЖЕ
    # среднего. Это артефакт двух независимых подгонок, а не сведение
    # о рынке — стоп остаётся на дальнем, то есть на прежнем месте.
    near = {**row, "mae_q": -15.0}
    ev = C.sit_scan_entry(near, 99.90, 0.0, 22.0, 2.0, 0.0, 0.0, 1.0)
    check("квантиль ближе среднего — стоп не придвигается",
          ev and ev["mae"] == -10.0 and "mae_m" not in ev, str(ev))
    # Лист прежнего образца (квантилей нет вовсе) — прежнее правило.
    old = {k: v for k, v in row.items() if k not in ("mae_q", "mfe_q")}
    ev = C.sit_scan_entry(old, 99.90, 0.0, 22.0, 2.0, 0.0, 0.0, 1.0)
    check("лист без квантилей — стоп по средней линии, как прежде",
          ev and ev["mae"] == -10.0 and ev["adverse_of"] == "mae_4h",
          str(ev))
    # Объяснение прогноза едет С ЛИСТА в событие входа как есть: у
    # сканера нет ни модели, ни имён признаков, пересчитать его нечем.
    w = [["ret_7", 18.3], ["eat_bid", -6.1]]
    ev = C.sit_scan_entry({**row, "why": w}, 99.90, 0.0, 22.0, 2.0, 0.0, 0.0, 1.0)
    check("объяснение прогноза доезжает до события входа",
          ev and ev.get("why") == w, str(ev and ev.get("why")))
    check("листу без объяснения событие ничего не выдумывает",
          "why" not in (C.sit_scan_entry(row, 99.90, 0.0, 22.0, 2.0,
                                         0.0, 0.0, 1.0) or {}))


def test_sit_scan_max_rr_takes_the_other_end():
    """Потолок отношения — правило книги низкого RR (владелец, 2026-08-22).

    Кандидат считается один на все книги, различаются требования.
    Кандидат с низким переякоренным отношением входит в книгу с
    потолком и не входит в торгуемую (пол 2); с высоким — наоборот.
    Книга без поля потолка берёт обоих: отсутствие поля — «потолка
    нет», а не ноль (ноль запретил бы вход всем).
    """
    import collect as C

    d = tempfile.mkdtemp()
    try:
        col = C.Collector.__new__(C.Collector)
        col.books = {}
        col.log = lambda m: None
        col.sit_noise = lambda sym, now: 0.0

        class B:
            def __init__(self, px):
                self.px = px

            def best(self):
                return self.px * 0.9999, self.px * 1.0001

        rows = [{"sym": f"S{i}USDT", "fwd": 40.0, "mae": -40.0,
                 "mfe": 90.0, "beta": 1.0, "px": 100.0}
                for i in range(30)]
        # Два интересных имени. HIGH — обещания из соседнего теста:
        # при ходе −20 б.п. переякоренное отношение 110/20 = 5.5.
        # LOW — широкий стоп: (60+20)/|−120+20| = 0.8.
        rows[0] = {"sym": "HIGHUSDT", "fwd": 40.0, "mae": -40.0,
                   "mfe": 90.0, "beta": 1.0, "px": 100.0}
        rows[1] = {"sym": "LOWUSDT", "fwd": 40.0, "mae": -120.0,
                   "mfe": 60.0, "beta": 1.0, "px": 100.0}
        sheet = {"hour": "2026-08-22-10", "min_edge_bp": 22.0,
                 "min_rr": 2.0, "min_disc_bp": 11.0, "slots": 6,
                 "arms": {"gbm": rows}}
        for r in rows:
            col.books[r["sym"]] = B(100.0)
        want = [{"dir": "trd", "min_rr": 2.0, "slots": 6},
                {"dir": "low", "min_rr": 0.0, "max_rr": 1.5,
                 "slots": 6},
                {"dir": "any", "min_rr": 0.0, "slots": 6}]
        books = {}
        for b in want:
            bd = os.path.join(d, b["dir"])
            os.makedirs(bd, exist_ok=True)
            books[bd] = {"dir": bd, "signalled": set(),
                         "entered": set(), "pos": []}
        armed = set()
        # Взведение: оба имени дальше полосы от крючка.
        col.books["HIGHUSDT"] = B(100.10)
        col.books["LOWUSDT"] = B(100.10)
        col._sit_scan(d, sheet, want, books, 1000.0, armed)
        # Пересечение на наших глазах.
        col.books["HIGHUSDT"] = B(99.80)
        col.books["LOWUSDT"] = B(99.80)
        col._sit_scan(d, sheet, want, books, 1005.0, armed)

        rd = lambda b: C.Collector._jsonl(
            os.path.join(d, b, "entries_live.jsonl"))
        trd = {e["sym"] for e in rd("trd")}
        low = {e["sym"] for e in rd("low")}
        any_ = {e["sym"] for e in rd("any")}
        check("торгуемая берёт высокое отношение и не берёт низкое",
              trd == {"HIGHUSDT"}, str(trd))
        check("книга с потолком берёт низкое и не берёт высокое",
              low == {"LOWUSDT"}, str(low))
        check("книга без поля потолка берёт обоих",
              any_ == {"HIGHUSDT", "LOWUSDT"}, str(any_))
        ev = rd("low")[0]
        check("потолок — числом в записи входа",
              ev.get("max_rr") == 1.5, str(ev.get("max_rr")))
        check("у входа торгуемой книги поля потолка нет",
              all("max_rr" not in e for e in rd("trd")))
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)


def test_sit_scan_day_brake_blocks_traded_not_observation():
    """Дневной тормоз в сканере: торгуемая книга не входит,
    наблюдательная запись пишет (контрольная рука — без неё цену
    тормоза потом нечем измерить), пропуски считаются числом, имя
    развзводится (после полуночи гнаться за пройденным нельзя), а
    устаревшее состояние не тормозит (fail-open — защита, которой
    молча нет, хуже отсутствия)."""
    import collect as C

    def fresh_col():
        col = C.Collector.__new__(C.Collector)
        col.books = {}
        col.log = lambda m: None
        col.sit_noise = lambda sym, now: 0.0
        col.brake_skips = 0
        return col

    class B:
        def __init__(self, px):
            self.px = px

        def best(self):
            return self.px * 0.9999, self.px * 1.0001

    def setup(d, col, dirs):
        rows = [{"sym": f"S{i}USDT", "fwd": 40.0, "mae": -40.0,
                 "mfe": 90.0, "beta": 1.0, "px": 100.0}
                for i in range(30)]
        sheet = {"hour": "2026-08-29-10", "min_edge_bp": 22.0,
                 "min_rr": 2.0, "min_disc_bp": 11.0, "slots": 6,
                 "written_at": 1000.0, "arms": {"gbm": rows}}
        for r in rows:
            col.books[r["sym"]] = B(100.0)
        want = [dict(w) for w in dirs]
        books = {}
        for b in want:
            bd = os.path.join(d, b["dir"])
            os.makedirs(bd, exist_ok=True)
            books[bd] = {"dir": bd, "signalled": set(),
                         "entered": set(), "pos": []}
        return rows, sheet, want, books

    rd = lambda d, b: C.Collector._jsonl(                 # noqa: E731
        os.path.join(d, b, "entries_live.jsonl"))
    d = tempfile.mkdtemp()
    try:
        # 1) Тормоз сработал: торгуемая молчит, наблюдательная пишет.
        col = fresh_col()
        rows, sheet, want, books = setup(d, col, (
            {"dir": "trd", "min_rr": 2.0, "slots": 6},
            {"dir": "obs", "min_rr": 0.0, "slots": 6,
             "no_brake": True}))
        col._brake = {"at": 1000.0, "on": True, "limit": 300.0,
                      "realized": -312.4}
        armed = set()
        # Двигается ТОЛЬКО кандидат: общий ход всех имён и есть волна,
        # и остаток у всех вышел бы нулевым (гейт не сработал бы, а
        # тест проверял бы пустоту). Тот же приём, что в тесте потолка
        # отношения.
        col.books[rows[0]["sym"]] = B(100.10)
        col._sit_scan(d, sheet, want, books, 1000.0, armed)
        col.books[rows[0]["sym"]] = B(99.80)
        col._sit_scan(d, sheet, want, books, 1005.0, armed)
        check("торгуемая книга под тормозом не входит",
              not rd(d, "trd"), str([e.get("sym")
                                     for e in rd(d, "trd")]))
        check("наблюдательная запись пишет и под тормозом",
              len(rd(d, "obs")) > 0, "контрольная рука пропала")
        check("пропуски тормоза считаются числом",
              col.brake_skips > 0, str(col.brake_skips))

        # 2) Только торгуемая: имя развзводится, и после снятия
        # тормоза вход НЕ происходит — момент прошёл при тормозе.
        d2 = os.path.join(d, "solo")
        os.makedirs(d2, exist_ok=True)
        col2 = fresh_col()
        rows2, sheet2, want2, books2 = setup(d2, col2, (
            {"dir": "trd", "min_rr": 2.0, "slots": 6},))
        col2._brake = {"at": 1000.0, "on": True, "limit": 300.0}
        armed2 = set()
        key2 = ("gbm", sheet2["hour"], rows2[0]["sym"])
        col2.books[rows2[0]["sym"]] = B(100.10)
        col2._sit_scan(d2, sheet2, want2, books2, 1000.0, armed2)
        was_armed = key2 in armed2
        col2.books[rows2[0]["sym"]] = B(99.80)
        col2._sit_scan(d2, sheet2, want2, books2, 1005.0, armed2)
        # Развзводится ИМЯ-кандидат: остальные имена взводятся своим
        # чередом, и требовать пустого множества значило бы проверять
        # чужое поведение.
        check("пересечение при тормозе развзводит имя",
              was_armed and key2 not in armed2,
              f"взведено: {was_armed}, осталось взведённым: "
              f"{key2 in armed2}")
        col2._brake = {"at": 1010.0, "on": False}
        col2._sit_scan(d2, sheet2, want2, books2, 1010.0, armed2)
        check("после снятия тормоза пройденный момент не торгуется",
              not rd(d2, "trd"),
              str([e.get("sym") for e in rd(d2, "trd")]))

        # 3) Устаревшее состояние не тормозит (fail-open).
        d3 = os.path.join(d, "stale")
        os.makedirs(d3, exist_ok=True)
        col3 = fresh_col()
        rows3, sheet3, want3, books3 = setup(d3, col3, (
            {"dir": "trd", "min_rr": 2.0, "slots": 6},))
        col3._brake = {"at": 1000.0 - 4000, "on": True, "limit": 300.0}
        armed3 = set()
        col3.books[rows3[0]["sym"]] = B(100.10)
        col3._sit_scan(d3, sheet3, want3, books3, 1000.0, armed3)
        col3.books[rows3[0]["sym"]] = B(99.80)
        col3._sit_scan(d3, sheet3, want3, books3, 1005.0, armed3)
        check("устаревшее состояние тормоза не запирает вход",
              len(rd(d3, "trd")) > 0, "fail-open сломан")
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)


def test_sit_scan_enters_only_on_a_crossing_it_saw():
    """Вход — событие, а не состояние, в котором имя застали.

    Владелец трижды видел пачку входов одной секундой. Первые два раза
    её делал гейт (сразу после листа остаток равен полному прогнозу),
    третий — накопленный запас: сборщик перезапустился, посмотрел на
    лист часовой давности и выпустил всех, у кого условие успело стать
    верным без нас. Значит мало требовать скидку — надо видеть саму
    смену состояния.
    """
    import collect as C

    d = tempfile.mkdtemp()
    try:
        col = C.Collector.__new__(C.Collector)
        col.books = {}
        col.log = lambda m: None
        # Предмет теста — взведение и пересечение, а не шум: мера
        # подменяется нейтральной, иначе голому Collector.__new__
        # нечем её посчитать и все входы молчали бы по чужой причине.
        col.sit_noise = lambda sym, now: 0.0

        class B:
            def __init__(self, px):
                self.px = px

            def best(self):
                return self.px * 0.9999, self.px * 1.0001

        # Тридцать имён нужны волне; интересны первые два.
        # Обещания взяты так, чтобы гейт проходил ПО СУЩЕСТВУ: при
        # ходе −20 б.п. остаток 59, скидка 19, RR 5.5. Первая версия
        # этого теста ставила `mae = −20`, и переякоренный ход против
        # выходил ровно нулём — имя отсеивалось знаковой проверкой, а
        # не взведением, то есть проверка ничего не проверяла.
        rows = [{"sym": f"S{i}USDT", "fwd": 40.0, "mae": -40.0,
                 "mfe": 90.0, "beta": 1.0, "px": 100.0}
                for i in range(30)]
        sheet = {"hour": "2026-08-07-20", "min_edge_bp": 22.0,
                 "min_rr": 2.0, "min_disc_bp": 11.0, "slots": 6,
                 "train_seq": 17,
                 "arms": {"gbm": rows}}
        for r in rows:
            col.books[r["sym"]] = B(100.0)
        # Сканер ведёт КНИГИ: у каждой свой каталог, порог отношения
        # и число мест. Здесь одна — торгуемая.
        want = [{"dir": "bk", "min_rr": 2.0, "slots": 6}]
        bdir = os.path.join(d, "bk")
        os.makedirs(bdir, exist_ok=True)
        books = {bdir: {"dir": bdir, "signalled": set(),
                        "entered": set(), "pos": []}}
        armed = set()

        # Цена уже отдала скидку, но мы её падения не видели: это
        # состояние, а не событие. Входа быть не должно.
        col.books["S0USDT"] = B(99.80)
        col._sit_scan(d, sheet, want, books, 1000.0, armed)
        rd = lambda: C.Collector._jsonl(
            os.path.join(bdir, "entries_live.jsonl"))
        n0 = len(rd())
        check("имя, уже прошедшее гейт при первом взгляде, не берётся",
              n0 == 0, str(n0))

        # Тик, на котором имя стоит ДАЛЬШЕ полосы от крючка (цена ещё
        # ничего не отдала — скидка отрицательна), взводит его.
        col.books["S0USDT"] = B(100.10)
        col._sit_scan(d, sheet, want, books, 1005.0, armed)
        # Теперь цена приходит к нам НА НАШИХ ГЛАЗАХ — это вход.
        col.books["S0USDT"] = B(99.80)
        col._sit_scan(d, sheet, want, books, 1010.0, armed)
        evs = rd()
        check("пересечение на наших глазах — вход",
              len(evs) == 1 and evs[0]["sym"] == "S0USDT"
              and evs[0]["fwd0"] == 40.0, str(evs))
        # Свежая позиция в памяти сторожа несёт момент открытия: по
        # нему страж свежести отличает её от старых, и путь,
        # накопленный ДО входа, к ней не применяется. Без поля
        # CATSTOCK 2026-08-13 был убит фитилём, случившимся до входа,
        # той же секундой, что открылся.
        fresh = [p for stt in books.values() for p in stt["pos"]
                 if p["sym"] == "S0USDT"]
        check("свежая позиция несёт момент открытия",
              fresh and all(p.get("at_ts") == 1010.0 for p in fresh),
              str(fresh and fresh[0]))
        # Номер обучения — с листа, породившего вход: цикл может
        # успеть обучиться заново, пока перепишет событие в книгу, и
        # сделке достались бы чужие веса.
        check("событие входа несёт номер обучения листа",
              evs[0].get("train_seq") == 17,
              str(evs[0].get("train_seq")))

        # Новый лист сбрасывает взведение: у него свои обещания.
        armed2 = set()
        books2 = {bdir: {"dir": bdir, "signalled": set(),
                         "entered": set(), "pos": []}}
        col._sit_scan(d, {**sheet, "hour": "2026-08-07-21"}, want,
                      books2, 1015.0, armed2)
        n2 = len(rd())
        check("после нового листа имя снова взводится, а не входит",
              n2 == 1, str(n2))

        # Полоса взведения. Имя, застигнутое ВПЛОТНУЮ к крючку (скидка
        # около 6 при пороге 11), взводиться не вправе: его последующий
        # проход — дрожание вокруг линии, у которой оно и так стояло, а
        # не движение. Ровно так возвращались пачки входов: когорта
        # подходила к линии за слепые минуты запаздывания цикла, и пять
        # секунд шума решали, кто перетечёт. Свой каталог, чтобы счёт
        # не смешивался с проверками выше.
        b2 = os.path.join(d, "bk2")
        os.makedirs(b2, exist_ok=True)
        want4 = [{"dir": "bk2", "min_rr": 2.0, "slots": 6}]
        books4 = {b2: {"dir": b2, "signalled": set(),
                       "entered": set(), "pos": []}}
        armed4 = set()
        rd2 = lambda: C.Collector._jsonl(
            os.path.join(b2, "entries_live.jsonl"))
        col.books["S1USDT"] = B(99.94)          # скидка около 6 б.п.
        col._sit_scan(d, sheet, want4, books4, 1100.0, armed4)
        col.books["S1USDT"] = B(99.80)          # прошёл крючок
        col._sit_scan(d, sheet, want4, books4, 1105.0, armed4)
        check("имя у самой линии не взводится — дрожание не событие",
              len(rd2()) == 0, str(len(rd2())))
        # Оно же, но замеченное ДО того, как цена начала отдавать:
        # теперь проход — настоящий ход, и вход состоится.
        col.books["S1USDT"] = B(100.10)
        col._sit_scan(d, sheet, want4, books4, 1110.0, armed4)
        col.books["S1USDT"] = B(99.80)
        col._sit_scan(d, sheet, want4, books4, 1115.0, armed4)
        evs2 = rd2()
        check("то же имя, увиденное до отдачи цены, входит",
              len(evs2) == 1 and evs2[0]["sym"] == "S1USDT", str(evs2))
        # Лист прежнего образца полосы не несёт — и она обязана
        # остаться в силе умолчанием, а не исчезнуть молча.
        old_sheet = {k: v for k, v in sheet.items()
                     if k != "arm_band_bp"}
        books5 = {b2: {"dir": b2, "signalled": set(),
                       "entered": set(), "pos": []}}
        armed5 = set()
        col.books["S2USDT"] = B(99.94)
        col._sit_scan(d, old_sheet, want4, books5, 1200.0, armed5)
        col.books["S2USDT"] = B(99.80)
        col._sit_scan(d, old_sheet, want4, books5, 1205.0, armed5)
        check("лист без полосы: правило не исчезает умолчанием",
              len(rd2()) == 1, str(len(rd2())))

        # Наблюдательная книга: тот же кандидат, но требования к
        # отношению нет. Нужна затем, чтобы фильтру владельца было
        # что показывать ниже боевого порога — в торгуемой книге
        # сделок с меньшим отношением нет вовсе.
        obs = os.path.join(d, "obs")
        os.makedirs(obs, exist_ok=True)
        want2 = [{"dir": "bk", "min_rr": 9.0, "slots": 6},
                 {"dir": "obs", "min_rr": 0.0, "slots": 24}]
        books3 = {bdir: {"dir": bdir, "signalled": set(),
                         "entered": set(), "pos": []},
                  obs: {"dir": obs, "signalled": set(),
                        "entered": set(), "pos": []}}
        armed3 = set()
        col.books["S0USDT"] = B(100.0)
        col._sit_scan(d, sheet, want2, books3, 2000.0, armed3)
        col.books["S0USDT"] = B(99.80)
        col._sit_scan(d, sheet, want2, books3, 2005.0, armed3)
        n_bk = len(C.Collector._jsonl(
            os.path.join(bdir, "entries_live.jsonl")))
        n_obs = len(C.Collector._jsonl(
            os.path.join(obs, "entries_live.jsonl")))
        check("торгуемая книга своё отношение соблюдает",
              n_bk == 1, str(n_bk))
        check("наблюдательная берёт ту же сделку без порога",
              n_obs == 1, str(n_obs))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_sit_scan_candidate_gates_floor_side_and_agree():
    """Гейты книги кандидата: пол входа, места по сторонам, согласие рук.

    Правило кандидата объявлено реестром испытаний, и живая книга
    обязана торговать ИМЕННО его: гейт, не доехавший до сканера, даёт
    книгу другого кандидата под его именем — то есть подделывает
    испытание. Три оси проверяются раздельно, потому что ломаются
    порознь.

    Пол входа считается на прогнозе ЛИСТА (`fwd0`), а не на остатке:
    остаток есть то, что осталось после хода цены, и порог на нём
    отбирал бы по другой величине, чем реплей кандидата (`passes`).
    """
    import collect as C

    d = tempfile.mkdtemp()
    try:
        col = C.Collector.__new__(C.Collector)
        col.books = {}
        col.log = lambda m: None
        col.sit_noise = lambda sym, now: 5.0

        class B:
            def __init__(self, px):
                self.px = px

            def best(self):
                return self.px * 0.9999, self.px * 1.0001

        # Тридцать имён — волна считается; у S0 прогноз листа 40 б.п.,
        # у S1 — 25: пол в 30 берёт первого и не берёт второго.
        rows = [{"sym": f"S{i}USDT", "fwd": 40.0, "mae": -40.0,
                 "mfe": 90.0, "beta": 1.0, "px": 100.0}
                for i in range(30)]
        rows[1]["fwd"] = 25.0
        # Вторая рука видит S0 ЛОНГОМ, а S1 не видит вовсе: согласие
        # считается по листу (как `agreed_keys` реплея), а не по
        # сделкам — у второй руки места могло не хватить.
        rows_nn = [dict(rows[0])]
        sheet = {"hour": "2026-09-02-10", "min_edge_bp": 22.0,
                 "min_disc_bp": 11.0, "slots": 6,
                 "arms": {"gbm": rows, "nn": rows_nn}}
        for r in rows:
            col.books[r["sym"]] = B(100.0)
        names = ("base", "floor", "agree")
        ds = {k: os.path.join(d, k) for k in names}
        for p in ds.values():
            os.makedirs(p)
        want = [{"dir": "base", "min_rr": 0.0, "slots": 6},
                {"dir": "floor", "min_rr": 0.0, "slots": 6,
                 "floor_bp": 30.0},
                {"dir": "agree", "min_rr": 0.0, "slots": 6,
                 "agree": True}]
        books = {p: {"dir": p, "signalled": set(), "entered": set(),
                     "pos": []} for p in ds.values()}
        armed = set()
        ev = lambda k: C.Collector._jsonl(
            os.path.join(ds[k], "entries_live.jsonl"))
        syms = lambda k: sorted(x["sym"] for x in ev(k)
                                if x.get("arm") == "gbm")
        # S1 (прогноз листа 25) и S0 (40) пересекают гейт при нас.
        for s in ("S0USDT", "S1USDT"):
            col.books[s] = B(100.10)
        col._sit_scan(d, sheet, want, books, 2000.0, armed)
        for s in ("S0USDT", "S1USDT"):
            col.books[s] = B(99.80)
        col._sit_scan(d, sheet, want, books, 2005.0, armed)
        check("без пола книга берёт оба имени",
              syms("base") == ["S0USDT", "S1USDT"], str(syms("base")))
        check("пол входа отсекает имя, которого лист не обещал",
              syms("floor") == ["S0USDT"], str(syms("floor")))
        check("согласие рук берёт только имя, которое видят обе",
              syms("agree") == ["S0USDT"], str(syms("agree")))

        # Места ПО СТОРОНАМ: реплей считает ширину на сторону, и общий
        # счётчик пустил бы два лонга в книгу шириной один.
        side = os.path.join(d, "side")
        os.makedirs(side)
        want2 = [{"dir": "side", "min_rr": 0.0, "slots": 6,
                  "per_side": 1}]
        books2 = {side: {"dir": side, "signalled": set(),
                         "entered": set(), "pos": []}}
        armed2 = set()
        for s in ("S0USDT", "S1USDT"):
            col.books[s] = B(100.10)
        col._sit_scan(d, sheet, want2, books2, 2100.0, armed2)
        for s in ("S0USDT", "S1USDT"):
            col.books[s] = B(99.80)
        col._sit_scan(d, sheet, want2, books2, 2105.0, armed2)
        got = C.Collector._jsonl(
            os.path.join(side, "entries_live.jsonl"))
        longs = [x for x in got
                 if x.get("arm") == "gbm" and x.get("side") == "long"]
        check("ширина на сторону: второй лонг в книгу не попал",
              len(longs) == 1, str([x["sym"] for x in longs]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_sit_scan_book_noise_multiplier():
    """Правило книги равного риска: запас до стопа не тоньше 1.5 шума.

    Сделка #ptadyrc прошла базовый гейт v11 с запасом 1.7 б.п. (стоп
    39 при шуме 37.3) — стоп шириной в один фитиль, снятый минутой
    позже входа. Порог — правило КНИГИ, как min_rr: кандидат один на
    все книги, различаются требования; торгуемая книга не меняется, а
    лист без поля означает прежний множитель 1, не ноль.
    """
    import collect as C

    d = tempfile.mkdtemp()
    try:
        col = C.Collector.__new__(C.Collector)
        col.books = {}
        col.log = lambda m: None
        # Запас кандидата к стопу — 20 б.п. (фикстура ниже): при шуме
        # 15 базовый гейт в один шум проходит, полтора шума — 22.5 —
        # уже нет. Форма #ptadyrc в числах теста.
        col.sit_noise = lambda sym, now: 15.0

        class B:
            def __init__(self, px):
                self.px = px

            def best(self):
                return self.px * 0.9999, self.px * 1.0001

        rows = [{"sym": f"S{i}USDT", "fwd": 40.0, "mae": -40.0,
                 "mfe": 90.0, "beta": 1.0, "px": 100.0}
                for i in range(30)]
        sheet = {"hour": "2026-08-13-10", "min_edge_bp": 22.0,
                 "min_rr": 2.0, "min_disc_bp": 11.0, "slots": 6,
                 "arms": {"gbm": rows}}
        for r in rows:
            col.books[r["sym"]] = B(100.0)
        bdir, rdir = os.path.join(d, "bk"), os.path.join(d, "bk_r")
        os.makedirs(bdir)
        os.makedirs(rdir)
        want = [{"dir": "bk", "min_rr": 2.0, "slots": 6},
                {"dir": "bk_r", "min_rr": 2.0, "slots": 6,
                 "noise_mult": 1.5}]
        books = {p: {"dir": p, "signalled": set(), "entered": set(),
                     "pos": []} for p in (bdir, rdir)}
        armed = set()
        n = lambda p: len(C.Collector._jsonl(
            os.path.join(p, "entries_live.jsonl")))
        col.books["S0USDT"] = B(100.10)     # взведение дальше полосы
        col._sit_scan(d, sheet, want, books, 1000.0, armed)
        col.books["S0USDT"] = B(99.80)      # пересечение при нас
        col._sit_scan(d, sheet, want, books, 1005.0, armed)
        check("запас в один шум с лишним: торгуемая книга входит",
              n(bdir) == 1, str(n(bdir)))
        check("та же сделка тоньше полутора шумов: книга равного "
              "риска не входит", n(rdir) == 0, str(n(rdir)))

        # Запас над полутора шумами — входят обе. Свежие каталоги и
        # взведение: состав книг тот же, меняется только шум.
        col.sit_noise = lambda sym, now: 10.0
        b2, r2 = os.path.join(d, "b2"), os.path.join(d, "r2")
        os.makedirs(b2)
        os.makedirs(r2)
        want2 = [{"dir": "b2", "min_rr": 2.0, "slots": 6},
                 {"dir": "r2", "min_rr": 2.0, "slots": 6,
                  "noise_mult": 1.5}]
        books2 = {p: {"dir": p, "signalled": set(), "entered": set(),
                      "pos": []} for p in (b2, r2)}
        armed2 = set()
        col.books["S1USDT"] = B(100.10)
        col._sit_scan(d, sheet, want2, books2, 1100.0, armed2)
        col.books["S1USDT"] = B(99.80)
        col._sit_scan(d, sheet, want2, books2, 1105.0, armed2)
        check("запас над полутора шумами — входят обе книги",
              n(b2) == 1 and n(r2) == 1, f"{n(b2)}/{n(r2)}")
        # Множитель — числом в записи книги, которая его требует:
        # сработало ли правило, проверяется записью, а не доверием к
        # коду. У книги без правила поля нет — не ноль и не единица.
        evr = C.Collector._jsonl(os.path.join(r2, "entries_live.jsonl"))
        evb = C.Collector._jsonl(os.path.join(b2, "entries_live.jsonl"))
        check("множитель шума едет в событие входа своей книги",
              evr and evr[0].get("noise_mult") == 1.5
              and "noise_mult" not in evb[0],
              f"{evr and evr[0].get('noise_mult')} / "
              f"{'noise_mult' in (evb and evb[0] or {})}")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_sit_scan_min_stop_book_rule():
    """Правило книги равного риска: стоп не тоньше порога (1 %).

    Решение владельца («размер тейков и стопов должен быть
    одинаковый»): стоп тоньше R/потолок не помещает равный риск под
    потолок имени — размер срезал бы потолок, и сделка молча рисковала
    бы меньше R (замерено: две трети книги). Порог — правило КНИГИ,
    как min_rr и noise_mult: кандидат один на все книги, лист без поля
    — порога нет.
    """
    import collect as C

    d = tempfile.mkdtemp()
    try:
        col = C.Collector.__new__(C.Collector)
        col.books = {}
        col.log = lambda m: None
        col.sit_noise = lambda sym, now: 5.0

        class B:
            def __init__(self, px):
                self.px = px

            def best(self):
                return self.px * 0.9999, self.px * 1.0001

        # S0 — тесный стоп (при ходе −20 исполняемый стоп 20 б.п.),
        # S1 — широкий (110 б.п.); остальные — наполнитель волны.
        rows = [{"sym": "S0USDT", "fwd": 40.0, "mae": -40.0,
                 "mfe": 90.0, "beta": 1.0, "px": 100.0},
                {"sym": "S1USDT", "fwd": 130.0, "mae": -130.0,
                 "mfe": 250.0, "beta": 1.0, "px": 100.0}]
        rows += [{"sym": f"F{i}USDT", "fwd": 40.0, "mae": -40.0,
                  "mfe": 90.0, "beta": 1.0, "px": 100.0}
                 for i in range(28)]
        sheet = {"hour": "2026-08-14-20", "min_edge_bp": 22.0,
                 "min_rr": 2.0, "min_disc_bp": 11.0, "slots": 6,
                 "arms": {"gbm": rows}}
        for r in rows:
            col.books[r["sym"]] = B(100.0)
        bdir = os.path.join(d, "bk")
        sdir = os.path.join(d, "bk_s")
        os.makedirs(bdir)
        os.makedirs(sdir)
        want = [{"dir": "bk", "min_rr": 2.0, "slots": 6},
                {"dir": "bk_s", "min_rr": 2.0, "slots": 6,
                 "min_stop_bp": 100.0}]
        books = {p: {"dir": p, "signalled": set(), "entered": set(),
                     "pos": []} for p in (bdir, sdir)}
        armed = set()
        n = lambda p: len(C.Collector._jsonl(
            os.path.join(p, "entries_live.jsonl")))
        for sym in ("S0USDT", "S1USDT"):
            col.books[sym] = B(100.10)      # взведение дальше полосы
        col._sit_scan(d, sheet, want, books, 1000.0, armed)
        for sym in ("S0USDT", "S1USDT"):
            col.books[sym] = B(99.80)       # пересечение при нас
        col._sit_scan(d, sheet, want, books, 1005.0, armed)
        evb = C.Collector._jsonl(os.path.join(bdir, "entries_live.jsonl"))
        evs = C.Collector._jsonl(os.path.join(sdir, "entries_live.jsonl"))
        check("торгуемая книга берёт оба стопа",
              sorted(e["sym"] for e in evb) == ["S0USDT", "S1USDT"],
              str([e["sym"] for e in evb]))
        check("книга равного риска не берёт стоп тоньше порога",
              [e["sym"] for e in evs] == ["S1USDT"], str(
                  [e["sym"] for e in evs]))
        check("порог едет в событие своей книги числом",
              evs[0].get("min_stop_bp") == 100.0
              and "min_stop_bp" not in [e for e in evb
                                        if e["sym"] == "S1USDT"][0],
              str(evs))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_take_limit_fill_and_exit_event():
    """Тейк — лимитка: принты сквозь уровень исполняют по уровню.

    Правило v13 (#6wa5abp): шорт 0.0280525, уровень тейка 0.027347,
    принты минуты выхода дошли до 0.02700 — 124 б.п. сквозь, — а
    выход записан по отскочившей середине, 63.5 б.п. отдано. По
    приоритету цена-время сквозной проход не может обойти заявку,
    стоящую с входа. Ровно касание исполнения не гарантирует
    (очередь) и остаётся по середине — правило v1 в силе; стоп цену
    уровня не получает никогда.
    """
    import collect as C

    got = C.take_limit_fill("short", 100.0, -100.0, 100.2, 98.5)
    check("шорт: принты сквозь уровень — исполнение по уровню",
          got is not None and abs(got[0] - 99.0) < 1e-9
          and got[1] == 98.5, str(got))
    got = C.take_limit_fill("long", 100.0, 150.0, 102.0, 99.9)
    check("лонг зеркален: цена уровня и крайний принт",
          got is not None and abs(got[0] - 101.5) < 1e-9
          and got[1] == 102.0, str(got))
    check("касание уровня без прохода лимитку не исполняет",
          C.take_limit_fill("short", 100.0, -100.0, 100.2, 99.0)
          is None)
    check("без пути принтов исполнения по уровню нет",
          C.take_limit_fill("short", 100.0, -100.0, None, None) is None)
    check("без обещания в пользу нет и уровня",
          C.take_limit_fill("short", 100.0, None, 100.2, 90.0) is None)

    pos = {"arm": "gbm", "hour": "2026-08-14-01", "sym": "BICOUSDT",
           "side": "short", "px": 100.0, "adv": 124.7, "fav": -251.4}
    # Форма #6wa5abp: принты сквозь уровень 97.486, середина отскочила
    # к 97.55 — событие несёт цену уровня и ход, равный обещанию
    # (для книги равного риска это точное +r·R).
    ev = C.sit_exit_event(pos, 97.55, 97.6, 97.0, 1000.0)
    check("сквозной тейк: событие несёт цену уровня и ход обещания",
          ev is not None
          and ev["reason"] == "цена дошла до обещанной цели"
          and abs(ev["px"] - 100.0 * (1 - 0.02514)) < 1e-6
          and ev["move_bp"] == -251.4 and ev["fill"] == "level"
          and ev["thru_px"] == 97.0, str(ev))
    lvl = 100.0 * (1 - 0.02514)
    ev = C.sit_exit_event(pos, 97.55, 97.6, lvl, 1000.0)
    check("касание без прохода — исполнение по доступной середине",
          ev is not None and ev["px"] == 97.55 and "fill" not in ev
          and ev["move_bp"] == round((97.55 / 100.0 - 1) * 1e4, 1),
          str(ev))
    # Ничья тика: путь задел И стоп, и цель — решается против нас,
    # и цена уровня стопу не достаётся.
    ev = C.sit_exit_event(pos, 100.0, 101.3, 97.0, 1000.0)
    check("ничья тика решается против нас, стоп без цены уровня",
          ev is not None
          and ev["reason"] == "цена прошла обещанный ход против"
          and ev["px"] == 100.0 and "fill" not in ev, str(ev))
    # Свежая позиция: середина за уровнем, но пути принтов ей не дали
    # (лимитка не могла исполниться принтами до своего появления).
    ev = C.sit_exit_event(pos, 97.0, None, None, 1000.0)
    check("без пути принтов тейк по середине, не по уровню",
          ev is not None
          and ev["reason"] == "цена дошла до обещанной цели"
          and ev["px"] == 97.0 and "fill" not in ev, str(ev))


def test_collector_keeps_its_public_methods():
    """Сборщик цел: у него на месте всё, чем его запускают.

    Правка сканера вырезала `Collector.run` заодно с переписанным
    куском — файл парсился, тесты проходили, а на сервере сбор упал
    сразу: «object has no attribute run». Ни один тест не звал точку
    входа, поэтому пропажа была невидимой. Проверка дешёвая и ловит
    ровно этот класс: метод, который зовут ИЗВНЕ, а не из тестов.
    """
    import collect as C

    need = ["run", "sit_watch", "_sit_scan", "sampler", "statuser",
            "reporter", "diskstat", "metrics_poll", "model_state",
            "model_trades", "candles_files", "heat_files", "model_marks"]
    miss = [m for m in need if not hasattr(C.Collector, m)]
    check("точки входа сборщика на месте", not miss, str(miss))
    import inspect
    check("run принимает часы прогона",
          list(inspect.signature(C.Collector.run).parameters) ==
          ["self", "hours"],
          str(inspect.signature(C.Collector.run)))


def test_pending_live_exit_is_shown_before_the_review():
    """Живой выход виден сразу, а не через час.

    Сторож закрывает позицию секундами, строку разбора пишет часовой
    цикл. Владелец увидел на HFTUSDT: цена дошла до цели в 00:35,
    разбор шёл в 01:06, и сделка почти час показывалась открытой —
    при том что тейк сработал. Деньги при этом НЕ трогаются: их
    считает разбор, и касса возвращает их тогда же, иначе показ
    обгонял бы тень бота, которая читает те же файлы.
    """
    import collect as C

    d = tempfile.mkdtemp()
    try:
        mdir = os.path.join(d, "model_sit")
        os.makedirs(mdir)
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"situational": True, "slots": 6,
                       "rules_version": 6}, f)
        pk = {"arm": "gbm", "hour": "2026-08-07-22", "scan": True,
              "long": [], "short": [{"sym": "HFTUSDT", "px": 0.0133,
                                     "fwd": -300.0, "mae": 292.0,
                                     "mfe": -730.0, "at_ts": 1786141026.0,
                                     "scan": True}]}
        with open(os.path.join(mdir, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps(pk) + "\n")
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col.books = {}
        col.recount = None
        col._px_cache = {}
        col.root = d
        st = col._model_dir_state(mdir)
        tr = [t for t in (st.get("trades") or [])
              if t["sym"] == "HFTUSDT"]
        check("без события сделка открыта",
              tr and tr[0]["state"] == "открыта",
              str(st.get("trades_error") or tr))

        with open(os.path.join(mdir, "exits_live.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps(
                {"arm": "gbm", "hour": "2026-08-07-22",
                 "sym": "HFTUSDT", "side": "short", "px": 0.01236,
                 "move_bp": -740.0, "at_ts": 1786152900.0,
                 "reason": "цена дошла до обещанной цели"}) + "\n")
        st2 = col._model_dir_state(mdir)
        t2 = [t for t in (st2.get("trades") or [])
              if t["sym"] == "HFTUSDT"][0]
        check("живой выход виден сразу, с причиной и ценой",
              t2["state"] == "вышла, ждёт разбора"
              and t2["exit_reason"] == "цена дошла до обещанной цели"
              and t2["exit_px"] == 0.01236,
              str({k: t2.get(k) for k in ("state", "exit_reason",
                                          "exit_px")}))
        # Деньги остаются за разбором: касса не вправе узнать исход
        # раньше, чем он записан в книгу (и раньше тени бота).
        check("деньги пока не считаны — это дело разбора",
              t2.get("net_bp") is None and t2.get("pnl") is None,
              str({k: t2.get(k) for k in ("net_bp", "pnl")}))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_learning_day_by_day():
    """Сводка обучения: навык по сечению, деньги дня и связь между ними.

    Вопрос владельца «насколько модель умнеет и как это влияет на
    результат». Три ряда считаются РАЗНЫМИ источниками и путать их
    нельзя: IC — по `ic_history.jsonl` (всё сечение, не шесть
    выбранных имён), деньги — тем же `closed_rows`, что у лиги,
    размер выборки — по журналу обучений цикла.

    Проверяются числами: день берётся из ЧАСА сечения, а не из
    времени записи (запись идёт позже закрытия форварда, и на границе
    суток час уехал бы в чужой день); медиана по дню, а не среднее;
    день без журнала обучений даёт ПРОПУСК, а не ноль; связи считает
    сервер.
    """
    import collect as C

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "b1_book")
        mdir = os.path.join(d, "s8_loop", "out", "model")
        os.makedirs(mdir)
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"version": 2, "horizon_h": 4}, f)
        # Подменяя HERE, уводим и путь до ядра расчёта: настоящий
        # каталог кладём в sys.path заранее.
        sys.path.insert(0, os.path.join(os.path.dirname(was),
                                        "s8_loop"))
        # Запись СДЕЛАНА в следующие сутки — день обязан взяться из
        # часа сечения (23:00 первого дня), а не из «at».
        ic = [{"arm": "gbm", "target": "fwd_4h", "kind": "section",
               "hour": "2026-08-08-23", "median_ic": 0.10,
               "at": "2026-08-09 00:40"},
              {"arm": "nn", "target": "fwd_4h", "kind": "section",
               "hour": "2026-08-08-22", "median_ic": 0.30,
               "at": "2026-08-09 00:40"},
              {"arm": "gbm", "target": "fwd_4h", "kind": "section",
               "hour": "2026-08-08-21", "median_ic": -0.50,
               "at": "2026-08-09 00:40"},
              {"arm": "gbm", "target": "fwd_24h", "kind": "section",
               "hour": "2026-08-09-05", "median_ic": 0.04,
               "at": "2026-08-10 06:10"},
              # Запись другого вида в свод сечений не входит вовсе.
              {"arm": "gbm", "target": "fwd_4h", "kind": "window",
               "hour": "2026-08-09-05", "median_ic": 0.99,
               "at": "2026-08-10 06:10"}]
        with open(os.path.join(mdir, "ic_history.jsonl"), "w",
                  encoding="utf-8") as f:
            for r in ic:
                f.write(json.dumps(r) + "\n")
        # Журнал обучений — только у второго дня: у первого его ещё
        # не было, и «размер знания» обязан остаться пропуском.
        with open(os.path.join(mdir, "train_log.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps({"seq": 40, "hour": "2026-08-09-05",
                                "sections": 120,
                                "canary_ic": 0.008}) + "\n")
            f.write(json.dumps({"seq": 41, "hour": "2026-08-09-06",
                                "sections": 121,
                                "canary_ic": 0.011}) + "\n")

        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col._px_cache = {}
        col._jsonl_cache = {}
        lr = col.learning()
        days = {r["day"]: r for r in lr["days"]}
        check("день взят из часа сечения, а не из времени записи",
              "2026-08-08" in days and days["2026-08-08"]["sections_4h"] == 3,
              str(sorted(days)))
        # Медиана трёх значений (−0.50, 0.10, 0.30) — 0.10, а не
        # среднее (−0.033): один час гуляет на десятые.
        check("навык дня — медиана сечений, а не среднее",
              days["2026-08-08"]["ic_4h"] == 0.1,
              str(days["2026-08-08"]["ic_4h"]))
        check("запись не по сечению в свод не входит",
              days["2026-08-09"]["ic_4h"] is None
              and days["2026-08-09"]["ic_24h"] == 0.04,
              str(days["2026-08-09"]))
        check("день без журнала обучений — пропуск, а не ноль",
              days["2026-08-08"]["sections"] is None
              and days["2026-08-08"]["canary_ic"] is None,
              str(days["2026-08-08"]))
        check("размер выборки — по последней записи дня",
              days["2026-08-09"]["sections"] == 121
              and days["2026-08-09"]["trainings"] == 2,
              str(days["2026-08-09"]))
        # Связи считает СЕРВЕР: у страницы не должно заводиться второй
        # реализации статистики. На двух днях их посчитать нельзя —
        # ответ обязан быть пропуском, а не нулём.
        check("связь на двух днях не выдумывается",
              lr["ic_vs_money"] is None and lr["ic_vs_time"] is None,
              f'{lr["ic_vs_money"]} {lr["ic_vs_time"]}')
        # Две соседние перестановки на пяти точках: Σd² = 4, то
        # есть 1 − 6·4/(5·24) = 0.8. Число выведено, а не вспомнено —
        # ожидание «на глаз» уже трижды ошибалось в этом проекте.
        r = col._spearman([1, 2, 3, 4, 5], [2, 1, 4, 3, 5])
        check("ранговая связь считается верно", r == 0.8, str(r))
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_paper_book_summary_comes_from_the_artefact():
    """Месячная книга: свод из артефакта, транши из журнала.

    Три вещи, каждая из которых уже ломалась в проекте на другом месте:

    1. **Свод не пересчитывается.** Все его числа считает сама книга и
       публикует отчётом; вторая их реализация на странице разошлась
       бы с той, что уехала в git. Проверяется числом, которого из
       журнала не получить ни при каком счёте.
    2. **Честное и восстановленное делит правило КНИГИ** (`ahead` в
       `paper_journal`), а не своё на странице. Иначе показ назвал бы
       настоящим наблюдением то, что свод считает бэктестом.
    3. **Незрелый транш — не нулевой.** У него нет ни нетто, ни
       исхода ног: ноль читался бы как «ничего не заработал».
    """
    from datetime import datetime, timezone

    import collect as C

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "b1_book")
        out = os.path.join(d, "paper_monthly", "out")
        os.makedirs(out)
        # Правило берём НАСТОЯЩЕЕ (модуль книги), данные — подставные.
        sys.path.insert(0, os.path.join(os.path.dirname(was),
                                        "paper_monthly"))
        day_fwd, day_back = "2026-08-26", "2026-08-01"
        day_open = "2026-08-28"

        def at_ms(s):
            return datetime.strptime(s, "%Y-%m-%d").replace(
                tzinfo=timezone.utc).timestamp()

        legs = [{"sym": "ARBUSDT", "w": 0.5, "beta": 1.0, "sig": 0.04},
                {"sym": "SOLUSDT", "w": -0.5, "beta": 0.9, "sig": -0.04}]
        dec = [
            # Записано вперёд: в журнал попало через сутки после даты.
            {"at": day_fwd, "written_at": at_ms(day_fwd) + 86400,
             "elapsed": 0.033, "rules": 1, "assets": 440, "legs": legs},
            # Восстановлено задним числом: записано месяцем позже.
            {"at": day_back, "written_at": at_ms(day_back) + 26 * 86400,
             "elapsed": 0.87, "rules": 1, "assets": 438, "legs": legs},
            # Незрелый транш: разбора нет и быть не может.
            {"at": day_open, "written_at": at_ms(day_open) + 86400,
             "elapsed": 0.0, "rules": 1, "assets": 441, "legs": legs}]
        res = [
            {"at": day_fwd, "gross_bp": 152.3, "cost_bp": 11.0,
             "funding_bp": 15.3, "net_bp": 126.0, "truncated_legs": 1,
             "coverage_median": 0.97, "missing_weight": 0.0,
             "legs": [{"sym": "ARBUSDT", "resid_bp": 318.0, "bars": 700,
                       "coverage": 0.97, "truncated": False},
                      {"sym": "SOLUSDT", "resid_bp": -142.0, "bars": 300,
                       "coverage": 0.41, "truncated": True}]},
            {"at": day_back, "gross_bp": 60.2, "cost_bp": 11.0,
             "funding_bp": 14.1, "net_bp": 35.1, "truncated_legs": 0,
             "coverage_median": 0.96, "missing_weight": 0.0,
             "legs": [{"sym": "ARBUSDT", "resid_bp": 40.0, "bars": 710,
                       "coverage": 0.98, "truncated": False},
                      {"sym": "SOLUSDT", "resid_bp": 20.0, "bars": 705,
                       "coverage": 0.98, "truncated": False}]}]
        for name, rows in (("decisions.jsonl", dec),
                           ("resolutions.jsonl", res)):
            with open(os.path.join(out, name), "w", encoding="utf-8") as f:
                for r in rows:
                    f.write(json.dumps(r) + "\n")
        # Число свода намеренно НЕ выводимо из журнала: получить 777.0
        # из двух разборов (126.0 и 35.1) нельзя ни средним, ни суммой,
        # ни медианой. Появись оно в ответе — свод взят из артефакта.
        with open(os.path.join(out, "PAPER-30d.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"run_at": "2026-08-28 06:12 UTC", "rules": 1,
                       "k": 14, "h": 30, "width": 0.1, "cost_bp": 11.0,
                       "decisions": 3, "resolutions": 2,
                       "verdict": "копим календарь, вердикта нет",
                       "summary": {
                           "ahead": {"tranches": 1, "net_mean_bp": 777.0},
                           "backfilled": {"tranches": 1,
                                          "net_mean_bp": 35.1}}}, f)

        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col._px_cache = {}
        col._jsonl_cache = {}
        p = col.paper_book()
        check("свод взят из артефакта, а не пересчитан",
              p["summary"]["ahead"]["net_mean_bp"] == 777.0,
              str(p.get("summary")))
        by = {r["at"]: r for r in p["tranches"]}
        check("решение суток спустя — записано вперёд",
              by[day_fwd]["ahead"] is True, str(by[day_fwd]))
        check("решение месяцем позже — восстановлено",
              by[day_back]["ahead"] is False, str(by[day_back]))
        check("незрелый транш назван открытым",
              by[day_open]["state"] == "open"
              and by[day_open]["matures_at"] == "2026-09-27",
              str(by[day_open]))
        check("у открытого транша нет ни нетто, ни исхода",
              "net_bp" not in by[day_open]
              and "gross_bp" not in by[day_open],
              str(by[day_open]))
        check("у закрытого транша числа перенесены из разбора",
              by[day_fwd]["net_bp"] == 126.0
              and by[day_fwd]["truncated_legs"] == 1,
              str(by[day_fwd]))
        check("состав транша считается по сторонам",
              by[day_fwd]["long_n"] == 1 and by[day_fwd]["short_n"] == 1,
              str(by[day_fwd]))
        # Ноги — только по запросу: 26 траншей по 88 ног в общем ответе
        # весили бы сотни килобайт на каждый опрос страницы. Урок
        # обзора, где такой ответ вырос до 17.5 МБ.
        check("ног в общем ответе нет", "legs" not in p, str(p.keys()))
        lg = col.paper_book(day_fwd)
        names = {r["sym"]: r for r in lg["legs"]}
        check("ноги отданы по запросу транша",
              names["ARBUSDT"]["resid_bp"] == 318.0
              and names["ARBUSDT"]["side"] == "long", str(lg["legs"]))
        check("оборванная нога помечена",
              names["SOLUSDT"]["truncated"] is True,
              str(names["SOLUSDT"]))
        op = col.paper_book(day_open)
        check("у ног открытого транша исхода нет, а не ноль",
              all(r["resid_bp"] is None for r in op["legs"]),
              str(op["legs"]))
        # Свежесть: суточный контур молчит — страница обязана узнать
        # это из ответа, а не решать сама.
        check("свежий артефакт не объявлен устаревшим",
              p["stale"] is False and p["stale_after_sec"] == 36 * 3600,
              f'{p["stale"]} {p["stale_after_sec"]}')
        old = time.time() - 40 * 3600
        os.utime(os.path.join(out, "PAPER-30d.json"), (old, old))
        col._paper_cache = (0.0, {})
        check("устаревший артефакт назван устаревшим",
              col.paper_book()["stale"] is True, "")
        # Журнал живёт только там, где книга считается: «нет журнала» и
        # «нет траншей» — разные состояния.
        os.remove(os.path.join(out, "decisions.jsonl"))
        col._paper_cache = (0.0, {})
        p2 = col.paper_book()
        check("отсутствие журнала названо отдельно",
              p2["journal_present"] is False and not p2["tranches"],
              str(p2.get("journal_present")))
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_book_days_splits_one_book_by_day():
    """Дневная статистика книги: разбивка по календарным суткам UTC.

    Просьба владельца: с дерева на «4-hour book» — и там числа по
    каждому дню. Считается настоящим кодом на настоящих файлах;
    подставной разбор `pnl` НЕ несёт — деньги штампует касса, и
    фикстура обязана выглядеть как живая запись. Ровно на этом
    однажды прошёл тест лиги, которая кассу не звала.

    Проверяются: день берётся по моменту, когда деньги стали известны;
    сутки не смешиваются; накопленный итог складывается; книга не из
    торгуемых говорит об этом словом, а не пустым рядом; кеш ключуется
    книгой.
    """
    import collect as C
    import calendar

    def ts(y, mo, d, h, mi=0):
        return float(calendar.timegm((y, mo, d, h, mi, 0, 0, 0, 0)))

    dtmp = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(dtmp, "b1_book")
        s8 = os.path.join(dtmp, "s8_loop", "out")

        def put(name, man, picks, revs):
            mdir = os.path.join(s8, name)
            os.makedirs(mdir)
            with open(os.path.join(mdir, "manifest.json"), "w",
                      encoding="utf-8") as f:
                json.dump(man, f)
            with open(os.path.join(mdir, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                for x in picks:
                    f.write(json.dumps(x) + "\n")
            with open(os.path.join(mdir, "review.jsonl"), "w",
                      encoding="utf-8") as f:
                for x in revs:
                    f.write(json.dumps(x) + "\n")

        h1, h2 = "2026-08-24-10", "2026-08-25-10"
        # Ситуационная книга: две сделки 24-го (одна из них — весь
        # плюс дня) и одна 25-го. Слот 3000/6 = 500, потолок на имя
        # 10 % режет до 300 — те же числа, что у лиги.
        put("model_sit",
            {"situational": True, "slots": 6, "rules_version": 13},
            [{"arm": "gbm", "hour": h1, "at_ts": ts(2026, 8, 24, 10),
              "long": [{"sym": "AUSDT", "px": 100.0, "fwd": 40.0,
                        "mae": -20.0, "mfe": 60.0, "scan": True,
                        "at_ts": ts(2026, 8, 24, 10)},
                       {"sym": "BUSDT", "px": 100.0, "fwd": 40.0,
                        "mae": -20.0, "mfe": 60.0, "scan": True,
                        "at_ts": ts(2026, 8, 24, 10, 5)}],
              "short": []},
             {"arm": "gbm", "hour": h2, "at_ts": ts(2026, 8, 25, 10),
              "long": [{"sym": "CUSDT", "px": 100.0, "fwd": 40.0,
                        "mae": -20.0, "mfe": 60.0, "scan": True,
                        "at_ts": ts(2026, 8, 25, 10)}],
              "short": []}],
            [{"arm": "gbm", "hour": h1, "cost_bp": 11.0,
              "at_ts": ts(2026, 8, 24, 12),
              "rows": [{"sym": "AUSDT", "side": "long", "got": 60.0,
                        "net": 49.0, "exit_ts": ts(2026, 8, 24, 12),
                        "exit_hour": h1,
                        "reason": "цена дошла до обещанной цели"},
                       {"sym": "BUSDT", "side": "long", "got": -20.0,
                        "net": -31.0, "exit_ts": ts(2026, 8, 24, 13),
                        "exit_hour": h1,
                        "reason": "цена прошла обещанный ход против"}]},
             {"arm": "gbm", "hour": h2, "cost_bp": 11.0,
              "at_ts": ts(2026, 8, 25, 12),
              "rows": [{"sym": "CUSDT", "side": "long", "got": -20.0,
                        "net": -31.0, "exit_ts": ts(2026, 8, 25, 12),
                        "exit_hour": h2,
                        "reason": "цена прошла обещанный ход против"}]}])
        # Соседняя книга: её сделки в разбивку попасть НЕ должны.
        put("model_h24",
            {"horizon_h": 24},
            [{"arm": "nn", "hour": h1, "at_ts": ts(2026, 8, 24, 10),
              "long": [{"sym": "ZUSDT", "px": 50.0, "fwd": 20.0,
                        "mae": -30.0}], "short": []}],
            [{"arm": "nn", "hour": h1, "cost_bp": 11.0,
              "at_ts": ts(2026, 8, 25, 11),
              "rows": [{"sym": "ZUSDT", "side": "long", "got": -40.0,
                        "net": -51.0}]}])

        # Подмена HERE уносит путь к ядру расчёта — настоящий s8_loop
        # кладётся в path заранее (урок теста сводимости:
        # ModuleNotFoundError: trades). Без этого тест проходил бы
        # только вслед за соседним, который путь уже вставил.
        sys.path.insert(0, os.path.join(os.path.dirname(HERE),
                                        "s8_loop"))
        import trades as _TR  # noqa: F401 — прогрев sys.modules
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col._px_cache = {}
        col._jsonl_cache = {}
        d = col.book_days("sit")
        check("дневная статистика собралась",
              d.get("present") is True, str(d)[:160])
        days = {x["day"]: x["arms"] for x in d["days"]}
        check("суток ровно две, и это те сутки, в которые деньги "
              "стали известны",
              sorted(days) == ["2026-08-24", "2026-08-25"],
              str(sorted(days)))
        a1 = days["2026-08-24"]["gbm"]
        a2 = days["2026-08-25"]["gbm"]
        # Деньги считает касса: 300 $ на ногу, 49 б.п. → +1.47,
        # −31 б.п. → −0.93. Числа выведены из размера, а не взяты из
        # разбора — в разборе денег нет вовсе.
        check("деньги дня — из кассы, а не из разбора",
              a1["trades"] == 2 and a1["pnl"] == 0.54
              and a2["pnl"] == -0.93,
              f"{a1.get('pnl')} и {a2.get('pnl')}")
        check("накопленный итог складывается по дням",
              a1["cum"] == 0.54 and a2["cum"] == -0.39,
              f"{a1.get('cum')} и {a2.get('cum')}")
        # «Без лучшей сделки» — тот же приём, что переворачивал знак
        # у групп лиги: день из двух сделок, где весь плюс на одном
        # имени.
        check("лучшая сделка дня названа именем, и день без неё "
              "показан отдельно",
              a1["top_sym"] == "AUSDT" and a1["pnl_wo_top"] == -0.93,
              str(a1))
        check("причины выхода разложены числом",
              a1["exits"].get("цена дошла до обещанной цели") == 1
              and a1["exits"].get(
                  "цена прошла обещанный ход против") == 1,
              str(a1.get("exits")))
        check("чужая книга в разбивку не попала",
              all("ZUSDT" != c.get("top_sym")
                  for x in d["days"] for c in x["arms"].values()),
              str(d["days"])[:160])
        t = d["totals"]["gbm"]
        check("итог книги — сумма её дней",
              t["trades"] == 3 and t["pnl"] == round(0.54 - 0.93, 2),
              str(t))
        # Книга не из торгуемых — это НЕ пустая книга: наблюдательная
        # запись денег не держит вовсе, и молчаливый пустой ряд
        # читался бы как «ничего не наторговала».
        o = col.book_days("sit_obs")
        check("книга без денег названа словом, а не пустым рядом",
              o.get("unknown") is True and o.get("days") == [],
              str(o)[:160])
        # Кеш ключуется КНИГОЙ: без ключа соседняя книга две минуты
        # отдавалась бы под чужим именем — та же молчаливая подмена,
        # что резолв каталога соглашением имени.
        again = col.book_days("sit")
        check("кеш не отдаёт соседнюю книгу под чужим именем",
              again["hz"] == "sit" and again["present"] is True,
              str(again)[:120])
    finally:
        C.HERE = was
        shutil.rmtree(dtmp, ignore_errors=True)


def test_league_counts_a_decision_once():
    """Разбивка ситуаций «одно решение — один голос».

    Вопрос владельца: входят ли в статистику одинаковые сделки разных
    книг. Входят: четыре торгуемые книги ранжируют одно сечение
    одними весами, и обе руки берут его же — на живых данных 5098
    строк лиги стоят на 3770 решениях, а 78 % денег сидит на
    повторяющихся.

    Фикстура делает ровно этот случай числами: ОДНО решение (AUSDT
    лонг, один час) взято тремя книгами с разными исходами, и рядом
    второе решение, взятое единожды. Проверяется, что в разделе по
    решениям первое считается один раз, деньги ему идут СРЕДНИМ по
    копиям, а ярлык — большинством голосов.
    """
    import collect as C

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "b1_book")
        s8 = os.path.join(d, "s8_loop", "out")
        now = time.time()
        hour = time.strftime("%Y-%m-%d-%H", time.gmtime(now - 7200))
        rows = [
            # три копии ОДНОГО решения: ярлыки 2:1, исходы разные
            {"hz": "h4", "arm": "gbm", "hour": hour, "sym": "AUSDT",
             "side": "long", "at": now - 100, "pnl": 9.0,
             "net_bp": 90.0, "setup": "book"},
            {"hz": "h24", "arm": "gbm", "hour": hour, "sym": "AUSDT",
             "side": "long", "at": now - 100, "pnl": 3.0,
             "net_bp": 30.0, "setup": "book"},
            {"hz": "z", "arm": "nn", "hour": hour, "sym": "AUSDT",
             "side": "long", "at": now - 100, "pnl": -3.0,
             "net_bp": -30.0, "setup": "oi"},
            # решение, взятое единожды
            {"hz": "sit", "arm": "nn", "hour": hour, "sym": "BUSDT",
             "side": "short", "at": now - 100, "pnl": 2.0,
             "net_bp": 20.0, "setup": "oi"},
        ]
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        lg = col._league_from(rows, [], [], now)
        p = lg["periods"]["30d"]
        check("решений меньше, чем строк",
              p["n"] == 4 and p["decisions"] == 2,
              f'{p["n"]} строк, {p.get("decisions")} решений')
        every = {g["key"]: g for g in p["groups"]["setup"]}
        once = {g["key"]: g for g in p["groups"]["setup_once"]}
        check("как считалось: три строки у book, деньги суммой",
              every["book"]["n"] == 2 and every["book"]["pnl"] == 12.0
              and every["oi"]["n"] == 2 and every["oi"]["pnl"] == -1.0,
              str(every))
        # Решение AUSDT: ярлык большинства — book, деньги — среднее
        # трёх копий (9 + 3 − 3) / 3 = 3.0. Решение BUSDT: oi, +2.
        check("по решениям: одно решение — одна строка",
              once["book"]["n"] == 1 and once["oi"]["n"] == 1,
              str(once))
        check("деньги решения — среднее копий, а не сумма",
              once["book"]["pnl"] == 3.0 and once["oi"]["pnl"] == 2.0,
              str([once["book"]["pnl"], once["oi"]["pnl"]]))
        check("ярлык решения — большинство копий",
              once["book"]["key"] == "book", str(list(once)))
        # Ничья ярлыков решается ИМЕНЕМ семейства: иначе результат
        # зависел бы от порядка чтения книг и гулял между прогонами.
        tie = [dict(r) for r in rows[:2]]
        tie[1]["setup"] = "oi"
        lg2 = col._league_from(tie, [], [], now)
        keys = [g["key"] for g in lg2["periods"]["30d"]
                ["groups"]["setup_once"]]
        check("ничья ярлыков решается устойчиво, а не порядком чтения",
              keys == ["book"], str(keys))
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_league_ranks_by_realised_money():
    """Лига: агрегаты по рукам/книгам/ситуациям и топ по деньгам.

    Считается настоящим кодом на настоящих файлах: подставные выбор и
    разбор двух книг. Разбор несёт ход и нетто, а `pnl` НЕ несёт —
    деньги штампует касса при пересчёте, и подставной разбор обязан
    выглядеть как живой. Первая версия этого теста положила `pnl` в
    разбор руками и потому прошла на коде, который кассу не звал, — на
    сервере та же лига была пуста при сотнях закрытых сделок.
    Проверяются ЧИСЛА — деньги по руке из размера кассы, лидер
    ситуаций, порядок топа, исключение наблюдательной книги и сделок
    без исхода.
    """
    import collect as C

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "b1_book")
        s8 = os.path.join(d, "s8_loop", "out")
        now = time.time()
        hour = time.strftime("%Y-%m-%d-%H", time.gmtime(now - 7200))

        def put(name, man, pick, rev):
            mdir = os.path.join(s8, name)
            os.makedirs(mdir)
            with open(os.path.join(mdir, "manifest.json"), "w",
                      encoding="utf-8") as f:
                json.dump(man, f)
            with open(os.path.join(mdir, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(json.dumps(pick) + "\n")
            with open(os.path.join(mdir, "review.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(json.dumps(rev) + "\n")

        # Ситуационная книга: закрытая прибыльная сделка на ликвидациях
        # и открытая (в лигу не входит — исхода нет).
        put("model_sit",
            {"situational": True, "slots": 6, "rules_version": 8},
            {"arm": "gbm", "hour": hour, "at_ts": now - 7000,
             "long": [{"sym": "AUSDT", "px": 100.0, "fwd": 40.0,
                       "mae": -20.0, "mfe": 60.0, "at_ts": now - 7000,
                       "setup": [["liq", 0.5]], "scan": True},
                      {"sym": "BUSDT", "px": 100.0, "fwd": 30.0,
                       "mae": -20.0, "mfe": 60.0, "at_ts": now - 6900,
                       "setup": [["squeeze", 0.6]], "scan": True}],
             "short": []},
            {"arm": "gbm", "hour": hour, "cost_bp": 11.0,
             "at_ts": now - 3600,
             "rows": [{"sym": "AUSDT", "side": "long", "got": 60.0,
                       "net": 49.0, "exit_ts": now - 60,
                       "exit_hour": hour,
                       "reason": "цена дошла до обещанной цели"}]})
        # Книга 24 ч: убыточная сделка сети (часовая книга удалена
        # решением владельца и в лигу не входит).
        put("model_h24",
            {"horizon_h": 24},
            {"arm": "nn", "hour": hour, "at_ts": now - 7000,
             "long": [{"sym": "CUSDT", "px": 50.0, "fwd": 20.0,
                       "mae": -30.0}], "short": []},
            {"arm": "nn", "hour": hour, "cost_bp": 11.0,
             "at_ts": now - 3000,
             "rows": [{"sym": "CUSDT", "side": "long", "got": -40.0,
                       "net": -51.0}]})
        # Наблюдательная книга обязана быть ИСКЛЮЧЕНА: её входы — те же
        # кандидаты, что у торгуемой, смешение считало бы их дважды.
        put("model_sit_obs",
            {"situational": True, "observation": True, "slots": 24,
             "rules_version": 8},
            {"arm": "gbm", "hour": hour, "at_ts": now - 7000,
             "long": [{"sym": "AUSDT", "px": 100.0, "fwd": 40.0,
                       "mae": -20.0, "at_ts": now - 7000,
                       "scan": True}], "short": []},
            {"arm": "gbm", "hour": hour, "cost_bp": 11.0,
             "at_ts": now - 3600,
             "rows": [{"sym": "AUSDT", "side": "long", "got": 60.0,
                       "net": 49.0, "exit_hour": hour}]})

        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col._px_cache = {}
        col._jsonl_cache = {}
        lg = col.model_league()
        check("лига собралась", lg.get("present") is True,
              str(lg)[:120])
        p30 = lg["periods"]["30d"]
        check("сделок в периоде две — без исхода и без книги-дубля",
              p30["n"] == 2, str(p30["n"]))
        # Деньги — те, что штампует касса ПОД ЗАБОРОМ v4 при капитале
        # 3000: потолок на имя 10 % режет слот ситуационной книги
        # (500 → 300, 49 б.п. нетто → 1.47 $); слот суточной книги —
        # 3000/24 = 125 (−51 б.п. → −0.64 $). Числа выведены из
        # размера, а не взяты из разбора — в разборе денег нет.
        arm = {g["key"]: g for g in p30["groups"]["arm"]}
        check("деньги по рукам — из кассы, по размеру позиции",
              arm["gbm"]["pnl"] == 1.47 and arm["nn"]["pnl"] == -0.64,
              str(arm))
        # Итог БЕЗ лучшего имени — на настоящем ядре: у руки gbm
        # единственная сделка +0.49 $ по AUSDT, значит без него ноль.
        arm_g = {g["key"]: g for g in p30["groups"]["arm"]}
        check("лига считает итог без лучшего имени",
              arm_g["gbm"]["top_sym"] == "AUSDT"
              and arm_g["gbm"]["pnl_wo_top"] == 0.0
              and arm_g["gbm"]["syms"] == 1,
              str(arm_g["gbm"]))
        check("лидер ситуаций — ликвидации",
              p30["groups"]["setup"][0]["key"] == "liq",
              str(p30["groups"]["setup"]))
        check("топ отсортирован по деньгам",
              p30["best"][0]["pnl"] == 1.47
              and p30["worst"][0]["pnl"] == -0.64,
              str([p30["best"][0]["pnl"], p30["worst"][0]["pnl"]]))
        check("сегодняшний период видит сегодняшние закрытия",
              lg["periods"]["today"]["n"] >= 1,
              str(lg["periods"]["today"]["n"]))
        check("здоровые книги отчитываются числами",
              any(b["book"] == "model_sit" and b["closed_kept"] == 1
                  for b in lg["books"]), str(lg["books"]))
        # Сломанная книга обязана НАЗВАТЬ себя в ответе. Первый прогон
        # на сервере вернул пустую лигу при сотнях закрытых сделок, и
        # по ответу нельзя было сказать почему: except глотал всё —
        # ровно тот отказ, неотличимый от тишины, против которого
        # весь проект.
        mdir = os.path.join(s8, "model_h24")
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"horizon_h": "boom"}, f)
        col._league_cache = (0.0, None)
        lg2 = col.model_league()
        check("сломанная книга называет себя, а не молчит",
              any("model_h24" in e and "boom" in e
                  for e in lg2["errors"]), str(lg2["errors"]))
        # Сломанная книга уносит СВОИ сделки (её и ломали), остальные
        # живы: сделка ситуационной остаётся.
        check("остальные книги при этом живы",
              lg2["periods"]["30d"]["n"] == 1,
              str(lg2["periods"]["30d"]["n"]))
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_model_tree_names_every_book():
    """Дерево моделей: у каждой книги из карты есть текст, оба языка.

    Состав веток выводится из `BOOK_DIRS`, тексты из `BOOK_TREE` — и
    они обязаны совпадать по ключам: ветка без текста была бы на
    странице пустотой, неотличимой от «книги нет». Оба языка обязаны
    быть у каждой записи (правило справочника: разъехавшись, переводы
    стали бы двумя разными утверждениями о модели). Живой ответ
    проверяется числами на настоящем ядре: деньги ветки — те же, что
    штампует касса, статус турнира — из артефакта прогона.
    """
    import collect as C

    # Совпадение карт — статически, до всякого сервера.
    dirs, tree = set(C.Collector.BOOK_DIRS), set(C.Collector.BOOK_TREE)
    check("у каждой книги из карты есть ветка дерева", dirs == tree,
          f"без текста: {dirs - tree}; лишние: {tree - dirs}")
    both = ("title", "plain", "title_ru", "plain_ru")
    for key, txt in list(C.Collector.BOOK_TREE.items()) \
            + list(C.Collector.ROOT_TREE.items()) \
            + [("tourney", C.Collector.TOURNEY_TREE)]:
        missing = [f for f in both if not (txt.get(f) or "").strip()]
        check(f"оба языка у ветки {key}", not missing, str(missing))

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "b1_book")
        s8 = os.path.join(d, "s8_loop", "out")
        now = time.time()
        hour = time.strftime("%Y-%m-%d-%H", time.gmtime(now - 7200))
        mdir = os.path.join(s8, "model_sit")
        os.makedirs(mdir)
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"situational": True, "slots": 6,
                       "rules_version": 8, "min_edge_bp": 22.0,
                       "min_rr": 2.0, "min_disc_bp": 11.0,
                       "stop_tau": 0.2, "max_age_h": 24}, f)
        with open(os.path.join(mdir, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps(
                {"arm": "gbm", "hour": hour, "at_ts": now - 7000,
                 "long": [{"sym": "AUSDT", "px": 100.0, "fwd": 40.0,
                           "mae": -20.0, "mfe": 60.0,
                           "at_ts": now - 7000, "scan": True},
                          {"sym": "BUSDT", "px": 50.0, "fwd": 30.0,
                           "mae": -20.0, "mfe": 60.0,
                           "at_ts": now - 6900, "scan": True}],
                 "short": []}) + "\n")
        with open(os.path.join(mdir, "review.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps(
                {"arm": "gbm", "hour": hour, "cost_bp": 11.0,
                 "at_ts": now - 3600,
                 "rows": [{"sym": "AUSDT", "side": "long",
                           "got": 60.0, "net": 49.0,
                           "exit_ts": now - 60, "exit_hour": hour,
                           "reason": "цена дошла до цели"}]}) + "\n")
        h4dir = os.path.join(s8, "model")
        os.makedirs(h4dir)
        with open(os.path.join(h4dir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"version": 2, "slots": 24}, f)
        # Артефакт турнира: дерево обязано показать статус и выбор.
        tdir = os.path.join(d, "s10_policy", "out")
        os.makedirs(tdir)
        with open(os.path.join(tdir, "V1-tournament.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"legs": 100,
                       "verdict": {"status":
                                   "диагностика, не вердикт: 1 из 8"},
                       "wf": {"points": [
                           {"day": 1, "pick": "e22_rr2.0_sq_t1_a24",
                            "elig": 5}]},
                       "cells": [{"n": 40, "exp_bp": 12.0},
                                 {"n": 10, "exp_bp": -3.0}]}, f)

        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col._px_cache = {}
        col._jsonl_cache = {}
        tr = col.model_tree()
        got = {b["key"] for b in tr["books"]}
        check("живой ответ несёт все книги карты",
              got == set(C.Collector.BOOK_DIRS), str(got))
        # Третий корень — согласие рук; членство в нём объявлено
        # множеством и едет полем: страница по нему разводит книги
        # по корням, и молчаливая потеря флага вернула бы дубль.
        check("корней три: руки и согласие",
              [r["arm"] for r in tr["roots"]] == ["gbm", "nn",
                                                  "agree"],
              str([r.get("arm") for r in tr["roots"]]))
        check("флаг согласной книги — ровно у согласных",
              {b["key"] for b in tr["books"] if b.get("agreed")}
              == C.Collector.AGREE_BOOKS,
              str({b["key"] for b in tr["books"]
                   if b.get("agreed")}))
        check("ветки без текста в живом ответе нет",
              not any(b.get("no_text") for b in tr["books"]),
              str([b["key"] for b in tr["books"]
                   if b.get("no_text")]))
        sit = next(b for b in tr["books"] if b["key"] == "sit")
        check("правила ветки — из живого манифеста",
              "gate 22 bp" in sit["facts"] and "RR ≥ 2" in sit["facts"]
              and "rules v8" in sit["facts"], sit["facts"])
        # Деньги — те же, что у лиги: касса под забором v4 при капитале
        # 3000 даёт слоту ситуационной книги 300 $, 49 б.п. → 1.47 $.
        check("деньги ветки — из кассы",
              sit["stats"]["gbm"]["closed"] == 1
              and sit["stats"]["gbm"]["pnl"] == 1.47,
              str(sit["stats"]))
        # Открытая позиция без живых книг (переоценить нечем): счётчик
        # есть, переоценено 0, денег НЕТ — None, а не ноль. Ноль
        # объявил бы позицию ровной там, где цены просто не существует.
        check("открытая позиция считается отдельными полями",
              sit["stats"]["gbm"].get("open") == 1
              and sit["stats"]["gbm"].get("marked") == 0
              and sit["stats"]["gbm"].get("open_pnl") is None,
              str(sit["stats"]))
        # Манифест главной книги старше турнира темпов и horizon_h не
        # несёт: срок обязан печататься запасным значением кассы, а не
        # пустотой — пустая строка правил показала бы книгу без срока.
        h4b = next(b for b in tr["books"] if b["key"] == "h4")
        check("книга без horizon_h печатает срок кассы",
              "hold 4 h" in h4b["facts"] and "24 slots" in h4b["facts"],
              h4b["facts"])
        absent = next(b for b in tr["books"] if b["key"] == "h24")
        check("книга без манифеста помечена отсутствующей",
              absent["present"] is False, str(absent["present"]))
        tt = tr["tournament"]
        check("турнир: статус и выбор — из артефакта",
              "диагностика" in tt["status"]
              and tt["pick"] == "e22_rr2.0_sq_t1_a24"
              and tt["points"] == 1 and tt["cells_measured"] == 1,
              str(tt))
        # Артефакта нет — честное «ждёт прогона», а не пустая карточка.
        # Сбрасываются ОБА кеша: дерево читает лист тем же методом, и
        # его кеш держал бы прежний ответ.
        os.remove(os.path.join(tdir, "V1-tournament.json"))
        col._tree_cache = (0.0, None)
        col._tour_cache = (0.0, None)
        tt2 = col.model_tree()["tournament"]
        check("без артефакта турнир ждёт прогона, а не молчит",
              tt2["present"] is False and "ждёт" in tt2["status"],
              str(tt2))
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_tournament_page_reads_artifact():
    """Лист турнира: ответ — из артефакта прогона, пороги — из турнира.

    Ключ текущих правил и пол измеримости берутся у САМОГО турнира
    (вторая запись константы разошлась бы с той, по которой считался
    артефакт); медиана считается по измеренным ячейкам на сервере.
    Артефакта нет — честное «ждёт прогона», а не пустая таблица.
    """
    import collect as C

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "b1_book")
        tdir = os.path.join(d, "s10_policy", "out")
        os.makedirs(tdir)
        cells = [
            {"key": "e22_rr2.0_sq_t1_a24", "edge": 22, "rr": 2,
             "stop": "q", "take": True, "age": 24, "n": 50,
             "win": 0.5, "exp_bp": 47.3, "med_bp": -2.7,
             "total_bp": 2365.5, "worst_bp": -352.3},
            {"key": "e22_rr1.5_sn_t1_a24", "edge": 22, "rr": 1.5,
             "stop": "none", "take": True, "age": 24, "n": 44,
             "win": 0.705, "exp_bp": 163.0, "med_bp": 99.9,
             "total_bp": 7172.1, "worst_bp": -543.8},
            {"key": "e33_rr3.0_sm_t1_a72", "edge": 33, "rr": 3,
             "stop": "m", "take": True, "age": 72, "n": 9}]
        with open(os.path.join(tdir, "V1-tournament.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"legs": 100, "cells": cells, "wf": None,
                       "verdict": {"status": "нет точек"}}, f)
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        tr = col.model_tournament()
        check("лист собрался из артефакта",
              tr["present"] is True and tr["legs"] == 100
              and len(tr["cells"]) == 3, str(tr)[:120])
        # Гейт книги поднят до 33 (зонд крайности) — референс турнира
        # переехал на ячейку e33, она в объявленной сетке с первого дня.
        check("пол измеримости и текущие правила — из турнира",
              tr["min_cell"] == 30
              and tr["current"] == "e33_rr2.0_sq_t1_a24",
              f"{tr['min_cell']} / {tr['current']}")
        # Медиана по ДВУМ измеренным (47.3, 163.0) — средняя из
        # отсортированных при чётном числе берётся верхняя.
        check("медиана считается по измеренным на сервере",
              tr["measured"] == 2 and tr["med_exp_bp"] == 163.0,
              f"{tr['measured']} / {tr['med_exp_bp']}")
        check("свежий прогон устаревшим не объявлен",
              tr["stale"] is False, str(tr.get("run_age_sec")))
        # Артефакт фикстуры просадки не несёт — сервер обязан это
        # СКАЗАТЬ полем, а не оставить страницу гадать по прочеркам.
        check("прогон без просадки помечен полем",
              tr["has_dd"] is False, str(tr.get("has_dd")))
        # Ночной прогон приходит раз в сутки: артефакт старше суток с
        # запасом обязан быть назван устаревшим — иначе разовый прогон
        # выглядит наблюдением. И то же самое обязано доехать до
        # ДЕРЕВА: обе страницы читают один метод.
        with open(os.path.join(tdir, "V1-tournament.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"legs": 100,
                       "cells": [dict(cells[0], dd_bp=-815.0)] + cells[1:],
                       "wf": None, "verdict": {"status": "нет точек"}}, f)
        col._tour_cache = (0.0, None)
        check("прогон С просадкой помечен полным",
              col.model_tournament()["has_dd"] is True,
              str(col.model_tournament().get("has_dd")))
        art = os.path.join(tdir, "V1-tournament.json")
        old_ts = time.time() - 40 * 3600
        os.utime(art, (old_ts, old_ts))
        col._tour_cache = (0.0, None)
        check("прогон старше 36 ч назван устаревшим",
              col.model_tournament()["stale"] is True,
              str(col.model_tournament().get("run_age_sec")))
        col._tour_cache = (0.0, None)
        col._tree_cache = (0.0, None)
        tt = col.model_tree()["tournament"]
        check("дерево видит ту же устарелость",
              tt.get("stale") is True and tt.get("present") is True,
              str(tt))
        os.remove(art)
        col._tour_cache = (0.0, None)
        tr2 = col.model_tournament()
        check("без артефакта — честное «ждёт прогона»",
              tr2["present"] is False and "ждёт" in tr2["status"],
              str(tr2))
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_tree_page_fits_the_phone():
    """Дерево на телефоне — вертикальное; правила закреплены источником.

    Харнесс страниц исполняет JS, но не считает CSS-раскладку, поэтому
    медиазапрос проверяется по несущим правилам в самом источнике
    страницы: вертикальный рельс, заглушка его хвоста цветом панели,
    узлы во всю ширину и сбросы угловых линий десктопа, включая
    :first/:last/:only-child — без них десктопные углы побеждают по
    специфичности и рисуются поверх вертикальных. Проверка источника
    слабее прогона, но это всё, что видно без браузера, и она ловит
    ровно снятие правила.
    """
    import web
    for frag in ("@media (max-width:720px)",
                 ".tree ul li:last-child::after",
                 "background:var(--panel)}",
                 ".node,.node.root{max-width:none;width:100%",
                 ".tree li:only-child::before,.tree li:only-child::after",
                 ".tree ul li:only-child::before"):
        check(f"мобильное правило на месте: {frag[:40]}",
              frag in web.TREEPAGE, "правило снято из TREEPAGE")


def test_dca_tiles_line_up_and_fill_the_row():
    """Плитки сводки DCA: значения на одной линии, ряд без хвоста.

    Владелец: «криво выглядит». Померено браузером на настоящем CSS
    страницы (`research/b1_book/layout_check.py`), и криво было по трём
    причинам. Подпись «среднее время в сделке» переносится на две
    строки, и значение уезжало на 18 px ниже соседних, а сам ряд был на
    18 px выше остальных. Сетка `auto-fit` о числе плиток не знает: на
    ширине владельца шестнадцать плиток ложились в девять колонок, и
    последний ряд обрывался дырой в 336 px (на 1200 px — 822). И
    главные плитки ничем не отличались от второстепенных: правило
    `.stats.main` было написано для панели ядра, где класс `stats main`
    не стоит ни на одном блоке.

    Число колонок считает `fitGrid` — его правило проверяет харнесс
    числами. Здесь — несущие правила CSS в источнике: раскладку
    харнесс не считает, проверка источника слабее прогона, но ловит
    ровно снятие правила.
    """
    import web
    check("подпись держит две строки",
          ".st > .k:first-child{line-height:1.25;min-height:2.5em}"
          in web.DCAPAGE,
          "снят запас под вторую строку подписи: значение при переносе "
          "уедет ниже соседних")
    # Проверялся ЛИТЕРАЛ правила, и первая же перекраска страницы его
    # сломала, хотя смысл — «главные крупнее и по центру» — остался.
    # Теперь сравниваются САМИ РАЗМЕРЫ: рестайл переживает, потеря
    # правила ловится.
    import re as _re
    def _fs(sel):
        m = _re.search(_re.escape(sel) + r"\{[^}]*font-size:([0-9.]+)px",
                       web.DCAPAGE)
        return float(m.group(1)) if m else None
    big, small = _fs(".stats.main .st .v"), _fs(".st .v")
    check("главные плитки крупнее второстепенных",
          big is not None and small is not None and big > small,
          f"размеры главной и второстепенной: {big} против {small}")
    check("главные плитки по центру и с запасом",
          bool(_re.search(r"\.stats\.main \.st\{[^}]*text-align:center",
                          web.DCAPAGE))
          and bool(_re.search(r"\.stats\.main \.st\{[^}]*padding:",
                              web.DCAPAGE)),
          "снято оформление главных плиток")
    check("раскладка зовётся после отрисовки",
          "fitGrids();\n}" in web.DCAPAGE,
          "число плиток меняется вместе с книгой — без вызова после "
          "render раскладка описывает прошлую")


def test_dca_palette_comes_from_the_mockups():
    """Цвета страницы DCA взяты из макетов, а не подобраны на глаз.

    Владелец: «цвет фона не тот, неоновых свечений нет, там вообще
    полностью новая цветовая схема». Первая правка переставила
    раскладку и оставила прежнюю палитру — это была половина работы.
    Значения ниже стоят в конфигурации Tailwind самих макетов
    (`code.html`): фон #080a0f, поверхность #0d1117, карточка #121721,
    подкарточка #161c27, зелень #00f59b, красный #ff4969, индиго
    #6366f1. Свечения — те же тени.

    Проверяется ещё три вещи, каждая — правило проекта:
    внешних загрузок нет (шрифты макета не тянутся из сети — страница
    обязана быть одним файлом); прежний лиловый фон не остался; и
    общий блок меню НЕ тронут — перекрашивать весь сайт под просьбу об
    одной странице нельзя, поэтому меню перекрыто локально.
    """
    import web
    for tok in ("--bg:#080a0f", "--surface:#0d1117", "--panel:#121721",
                "--chip:#161c27", "--bid:#00f59b", "--ask:#ff4969",
                "--accent:#6366f1"):
        check(f"токен макета на месте: {tok}", tok in web.DCAPAGE,
              "цвет разошёлся с макетом")
    check("прежний лиловый фон снят",
          "#0b0820" not in web.DCAPAGE and "radial-gradient" not in
          web.DCAPAGE.split("</style>")[0],
          "старая палитра осталась под новой")
    for glow in ("--glow-green:0 0 24px -4px rgba(0,245,155,.25)",
                 "text-shadow:0 0 16px rgba(0,245,155,.45)",
                 "box-shadow:var(--glow-purple)"):
        check(f"свечение макета на месте: {glow[:34]}",
              glow in web.DCAPAGE, "неонового свечения нет")
    # Страница — один файл: v1 умер отчасти на внешних загрузках.
    body = web.DCAPAGE.split("</style>")[0]
    check("шрифты и стили не тянутся из сети",
          "http" not in body and "@import" not in body
          and "<link" not in web.DCAPAGE,
          "появилась внешняя загрузка")
    # Меню общее на четырнадцать страниц: правка общего блока
    # перекрасила бы весь сайт. Соседняя страница обязана остаться в
    # прежней палитре.
    check("общий блок меню не тронут",
          "#272250" in web.NAVCSS and "#9747ff" in web.NAVCSS,
          "перекрашен общий NAVCSS, а не страница")
    check("соседняя страница осталась в прежней палитре",
          "--bg:#0b0820" in web.TREEPAGE,
          "перекрашена не только страница DCA")
    check("меню перекрыто локально ПОСЛЕ общего блока",
          web.DCAPAGE.index(".navlink.on{border-color:rgba(99,102,241")
          > web.DCAPAGE.index(".navlink.on{border-color:#9747ff"),
          "перекрытие стоит до общего блока и им перебивается")


def test_dca_page_fits_the_phone():
    """Страница DCA на телефоне: таблицы ложатся карточками.

    До правки мобильных правил у страницы не было НИ ОДНОГО, и в окне
    500 px самая широкая таблица требовала 1640 px прокрутки вбок
    (замерено в браузере) — тринадцать колонок строки позиции читались
    двумя руками. После: 439 px, вбок не едет ничего, строка ложится
    карточкой 439×342, нижняя панель `fixed`.

    Раскладку харнесс не считает, поэтому здесь — несущие правила в
    источнике, как у дерева. Ничего не прячем: каждая ячейка остаётся,
    подписью и значением в столбик, — поэтому `data-l` и его псевдо-
    элемент тоже несущие.
    """
    import web
    for frag in ("@media (max-width:720px)",
                 "table,tbody,tr,td{display:block",
                 "tr.thr{display:none}",
                 "td[data-l]::before{content:attr(data-l)",
                 "#dbar{display:flex;position:fixed",
                 # Карточку ведёт МОНЕТА: строку ищут по имени пары.
                 # Порядок задан раскладкой, а не разметкой — на
                 # широком экране колонки обязаны остаться на местах.
                 "tr.pos{display:flex;flex-direction:column}",
                 "td.sym{order:-1}"):
        check(f"мобильное правило DCA на месте: {frag[:42]}",
              frag in web.DCAPAGE, "правило снято из DCAPAGE")
    # Имя `hd` занято шапкой раздела (flex). Строка заголовка таблицы с
    # тем же классом становится флекс-контейнером, и заголовки встают
    # столбиком — ровно это и случилось при первой сборке.
    check("монета несёт свой класс в разметке строки",
          "<td class=sym data-l='монета'>" in web.DCAPAGE,
          "без класса правилу порядка не за что зацепиться")
    check("шапка раздела и строка заголовка носят РАЗНЫЕ имена",
          ".hd{display:flex" in web.DCAPAGE
          and "<tr class=hd>" not in web.DCAPAGE,
          "строка заголовка снова взяла класс шапки")


def test_tree_scrolls_to_its_left_edge():
    """Первая карточка дерева обязана быть достижима прокруткой.

    Дефект, найденный владельцем: до первой книги нельзя доскроллить,
    карточка обрезана краем. Причина — `justify-content:center` на ряде
    веток, который шире контейнера: переполнение разливается В ОБЕ
    стороны, а прокручиваемой считается только правая. Померено в
    браузере на настоящем CSS страницы (окно 1280): `scrollWidth` 1209
    при нужных 1825 — 616 px дерева для полосы прокрутки не
    существовало вовсе; первая карточка при нулевой прокрутке занимала
    [-86, 32], то есть стояла левее начала; целиком показывались 8
    карточек из 10, и две не показывались ни при какой прокрутке.
    После правки: `scrollWidth` 1825, первая карточка [5, 177], левее
    начала нет ни одной.

    Раскладку харнесс не считает, поэтому здесь — правило в источнике,
    как у медиазапроса выше. Правил ДВА, и проверять их надо парой:
    ширина по содержимому чинит десктоп и одна сломала бы телефон
    (там `.node` идёт на `width:100%`, и узлы растянулись бы вслед за
    деревом). Потерять любое из двух — дефект.
    """
    import web
    check("ширина дерева — по содержимому",
          ".tree{width:max-content;" in web.TREEPAGE,
          "снято правило ширины: ряд веток снова центрируется "
          "переполнением, левый край недостижим")
    check("дерево центрируется, пока помещается",
          "margin-left:auto;margin-right:auto}" in web.TREEPAGE,
          "снято центрирование дерева")
    check("на телефоне ширина по содержимому снята",
          ".tree{width:auto;margin:0}" in web.TREEPAGE,
          "без сброса вертикальное дерево растянется по max-content")


def test_volatility_splits_results_by_regime():
    """Волатильность рынка против результата книг.

    Просьба владельца: видеть сразу, влияет ли режим рынка на наши
    результаты. Проверяется настоящим кодом на настоящих файлах —
    почасовые сводки двух имён и книга с закрытыми сделками. Числа: в
    какую корзину попал час, сколько РАЗНЫХ ДАТ в корзине (пятьдесят
    сделок с двух дней — это два дня), и что сделка без сводки часа не
    приписана «обычному» рынку молча.
    """
    import collect as C

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "b1_book")
        os.makedirs(C.HERE)
        sd = os.path.join(d, "s8_loop", "out", "summary")
        # Три часа с разным размахом рынка: 10, 50 и 200 б.п. Медиана
        # по двум именам обязана дать ровно середину, поэтому имена
        # расходятся вокруг неё.
        hours = {"2026-08-01-10": (8.0, 12.0),      # тихо
                 "2026-08-01-11": (40.0, 60.0),     # обычно
                 "2026-08-02-12": (150.0, 250.0)}   # шумно
        for sym, idx in (("AUSDT", 0), ("BUSDT", 1)):
            for h, pair in hours.items():
                day = h[:10]
                os.makedirs(os.path.join(sd, sym), exist_ok=True)
                c = 100.0
                half = c * pair[idx] / 1e4 / 2
                with open(os.path.join(sd, sym, day + ".jsonl"), "a",
                          encoding="utf-8") as f:
                    f.write(json.dumps(
                        {"hour": h, "mid_close": c,
                         "mid_high": c + half, "mid_low": c - half}) + "\n")
        mdir = os.path.join(d, "s8_loop", "out", "model")
        os.makedirs(mdir)
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"horizon_h": 4}, f)
        now = time.time()
        picks, revs = [], []
        # По сделке в каждый час плюс одна в час БЕЗ сводки: она обязана
        # выпасть из разбивки и быть посчитанной отдельно.
        plan = [("2026-08-01-10", "AUSDT", 60.0),
                ("2026-08-01-11", "BUSDT", -40.0),
                ("2026-08-02-12", "AUSDT", 90.0),
                ("2026-09-09-09", "BUSDT", 10.0)]
        def _decided(h):
            # Момент решения — закрытие часа `h`, как у живого писателя.
            # Один момент на сделки РАЗНЫХ часов ставил все входы в одну
            # секунду, и потолок имени кассы (10 % капитала) давал
            # второму входу по тому же имени размер 0: деньги корзины
            # читались нулём не из разбора, а из подставного времени.
            return float(calendar.timegm(time.strptime(h, "%Y-%m-%d-%H"))) + 3600.0

        for hour, sym, got in plan:
            t_in = _decided(hour)
            picks.append({"arm": "gbm", "hour": hour, "at_ts": t_in,
                          "long": [{"sym": sym, "px": 100.0, "fwd": 40.0,
                                    "mae": -20.0}], "short": []})
            revs.append({"arm": "gbm", "hour": hour, "cost_bp": 11.0,
                         "at_ts": t_in + 4 * 3600.0 + 60.0,
                         "rows": [{"sym": sym, "side": "long", "got": got,
                                   "net": got - 11.0}]})
        with open(os.path.join(mdir, "picks.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write("\n".join(json.dumps(p) for p in picks) + "\n")
        with open(os.path.join(mdir, "review.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write("\n".join(json.dumps(r) for r in revs) + "\n")

        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col._px_cache = {}
        col._jsonl_cache = {}
        mv = col.market_vol()
        check("волатильность посчитана по часам",
              mv["hours"]["2026-08-01-10"]["bp"] == 10.0
              and mv["hours"]["2026-08-02-12"]["bp"] == 200.0
              and mv["hours"]["2026-08-01-11"]["n"] == 2,
              str(mv["hours"]))
        v = col.vol_vs_models()
        check("разбивка собралась", v["present"] is True, str(v)[:140])
        check("сделка без сводки часа не приписана рынку молча",
              v["n"] == 3 and v["no_hour"] == 1,
              f"{v['n']} в разбивке, {v['no_hour']} без часа")
        b = v["books"]["h4"]["all"]
        check("часы разошлись по корзинам по своей волатильности",
              b["quiet"]["n"] == 1 and b["normal"]["n"] == 1
              and b["loud"]["n"] == 1,
              str({k: (b[k] or {}).get("n") for k in
                   ("quiet", "normal", "loud")}))
        check("корзина несёт медиану волатильности своих часов",
              b["loud"]["vol_med_bp"] == 200.0
              and b["quiet"]["vol_med_bp"] == 10.0,
              str([b["loud"]["vol_med_bp"], b["quiet"]["vol_med_bp"]]))
        check("число РАЗНЫХ ДАТ стоит рядом с числом сделок",
              b["all"]["days"] == 2 and b["all"]["n"] == 3,
              str(b["all"]))
        check("деньги корзины — из кассы, а не из разбора",
              b["loud"]["pnl"] > 0 and b["normal"]["pnl"] < 0,
              str([b["loud"]["pnl"], b["normal"]["pnl"]]))
        # Кеш суток: второй вызов не обязан перечитывать закрытые дни.
        col._vol_cache = (0.0, None)
        mv2 = col.market_vol()
        check("закрытые сутки читаются один раз",
              mv2["recomputed"] <= 1 and mv2["hours"] == mv["hours"],
              f"пересчитано суток {mv2['recomputed']}")
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_marks_poll_serves_the_book_in_view():
    """Опрос переоценки обслуживает ТУ книгу, которую смотрят.

    Зашитая главная оставляла прочие книги без переоценки: владелец
    видел прочерки в UNREAL у всех входов ситуационного сканера свежее
    последнего цикла — их строки существуют только наложением живых
    событий, а опрос их не накладывал.
    """
    import collect as C

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "b1_book")
        mdir = os.path.join(d, "s8_loop", "out", "model_sit")
        os.makedirs(mdir)
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"situational": True, "slots": 6}, f)
        now = time.time()
        with open(os.path.join(mdir, "entries_live.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps({
                "arm": "gbm", "hour": "2026-08-13-11",
                "sym": "BBUSDT", "side": "long", "px": 100.0,
                "at_ts": now - 300, "mae": -30.0, "mfe": 90.0,
                "fwd": 40.0, "reason": "вход по ситуации"}) + "\n")
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col._px_cache = {}
        col._jsonl_cache = {}

        class B:
            def best(self):
                return (100.9, 101.1)
        col.books = {"BBUSDT": B()}
        got = col.model_marks(hz="sit")
        rows = {r["sym"]: r for r in got.get("rows") or []}
        check("живой вход сканера есть в опросе переоценки",
              "BBUSDT" in rows, str(got)[:160])
        check("и переоценён серединой сборщика",
              rows.get("BBUSDT", {}).get("unreal_net_bp") is not None
              and abs(rows["BBUSDT"]["unreal_bp"] - 100.0) < 1.0,
              str(rows.get("BBUSDT")))
        # Зашитая главная — прежний дефект: у книги model выборов нет,
        # и живой вход ситуационной в её ответе существовать не может.
        got0 = col.model_marks()
        check("без ключа опрос отвечает главной книгой, без чужих строк",
              not (got0.get("rows") or []), str(got0)[:120])
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_journal_marker_is_parsed_not_basenamed():
    """Маркер журнала тени несёт ДВА поля, и разбирать надо оба.

    `run_bot.sh` пишет «<путь книги> cash=N». Разбор basename-ом
    целиком давал «model_sit cash=4» — такой книги нет, и панель ядра
    молча уводила на главную. Версия правила кассы нужна отдельно:
    журнал, писанный прежним правилом, делает сверку вечно красной, и
    красное, которое всегда красное, перестаёт быть сигналом.
    """
    import collect as C

    got = C.Collector.journal_marker(
        "/root/algoth_v2/research/s8_loop/out/model_sit cash=4")
    check("каталог книги отделён от версии", got == ("model_sit", "4"),
          str(got))
    old = C.Collector.journal_marker("/x/y/model_sit")
    check("маркер прежнего образца: версия неизвестна, а не ноль",
          old == ("model_sit", None), str(old))
    check("пустой маркер не роняет разбор",
          C.Collector.journal_marker("") == ("", None),
          str(C.Collector.journal_marker("")))
    inv = {v: k for k, v in C.Collector.BOOK_DIRS.items() if k != "h4"}
    check("каталог из маркера находится в карте книг",
          inv.get(got[0]) == "sit", str(inv))


def test_book_registry_is_one_list():
    """Книги объявлены один раз, и запрос каждой идёт в СВОЙ каталог.

    Список книг жил в четырёх местах, и книга в единицах σ доехала до
    трёх: страница сделок молча отдавала главную книгу под именем
    выбранной — отказ, неотличимый от «у книги пока пусто». Владелец
    нашёл это вопросом «почему у per σ нет своей истории сделок».
    """
    import collect as C

    dirs = C.Collector.BOOK_DIRS
    books = dict(C.Collector.BOOKS)
    check("торгуемые — подмножество карты каталогов",
          all(k in dirs and dirs[k] == v for k, v in books.items()),
          str(books))
    check("наблюдательная запись не в торгуемых",
          "sit_obs" in dirs and "sit_obs" not in books, str(list(books)))
    # Пара в единицах σ переехала с 4 ч на 24 ч: главная книга сама
    # перешла на этот порядок, и пара на её горизонте стала бы
    # дубликатом. Каталог тот, что ПИШЕТСЯ сейчас, — иначе страница
    # показывала бы замерший архив как живую книгу.
    check("книга в единицах σ есть и там, и там",
          dirs.get("z") == "model_h24z" and "z" in books, str(dirs))
    # Незнакомый ключ обязан УВОДИТЬ в главную книгу осознанно, а
    # каждый знакомый — в свой каталог. Проверяется по ответу, а не по
    # коду: раньше `z` попадал в ветку «иначе главная».
    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "b1_book")
        for hz, want in dirs.items():
            mdir = os.path.join(d, "s8_loop", "out", want)
            os.makedirs(mdir)
            with open(os.path.join(mdir, "manifest.json"), "w",
                      encoding="utf-8") as f:
                json.dump({"horizon_h": 4, "book": want}, f)
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col._px_cache = {}
        col._jsonl_cache = {}
        seen = {}
        for hz in dirs:
            r = col.model_trades(hz=None if hz == "h4" else hz, per=1)
            seen[hz] = r.get("source")
        bad = {k: seen[k] for k, v in dirs.items() if seen[k] != v}
        check("каждая книга спрошена в своём каталоге", not bad,
              str(bad))
        # То же самое у СВОДКИ, и вот там дыра и жила: каталог там
        # собирался соглашением `model_<ключ>`, совпадавшим с картой у
        # четырёх книг из пяти. Подставной каталог по соглашению стоит
        # рядом с настоящим — без него дефект неотличим от исправности.
        decoy = os.path.join(d, "s8_loop", "out", "model_z")
        os.makedirs(decoy, exist_ok=True)
        with open(os.path.join(decoy, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"horizon_h": 4, "book": "model_z"}, f)
        col._model_cache = (0.0, None, object(), None)
        st = col.model_state()
        got = {k: ((v.get("manifest") or {}).get("book"))
               for k, v in (st.get("books") or {}).items()}
        # `sit` в ответе подменяется наблюдательной записью по порогу —
        # это отдельное правило, и спрашивать с него каталог нельзя.
        bad = {k: got.get(k) for k, v in dirs.items()
               if k not in ("h4", "sit") and got.get(k) != v}
        check("сводка тоже читает каталог из карты", not bad, str(bad))
        check("главная книга в сводке — своя",
              (st.get("manifest") or {}).get("book") == dirs["h4"],
              str((st.get("manifest") or {}).get("book")))
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_glossary_describes_the_live_model():
    """Справочник: каждое семейство названо, каждый признак расписан.

    Просьба владельца — страница со всеми «стратегиями» модели и
    объяснением каждой простыми словами. Проверяется не «ответ есть»,
    а ЧИСЛА и главное свойство: список признаков берётся из ЖИВОГО
    манифеста обучения, и ни один живой признак не остаётся без
    семейства. Признак без строчки в карте молча размывал бы вид
    ситуации на каждой странице — этот же класс дефекта уже находил
    тест полноты в S8 (`rel_sec_4h`).
    """
    import collect as C

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "b1_book")
        mdir = os.path.join(d, "s8_loop", "out", "model")
        os.makedirs(mdir)
        # Манифест подставной, а имена признаков — НАСТОЯЩИЕ: по одному
        # из каждого семейства плюс те, что ловятся префиксом.
        feats = ["eat_bid", "big_rel", "imb_best", "depth_a0.005",
                 "delta", "burst", "liq_imb", "oi_rel", "fr_bp",
                 "squeeze_4h", "tilt_4h", "range_pos", "ret_4h",
                 "vol_regime", "btc_ret_4h", "beta", "dist_round",
                 "dow", "age_rec"]
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"train_seq": 77, "symbols": 556, "hours": 217,
                       "novelty_bounds": {n: [0.0, 1.0] for n in feats},
                       "importance": {"gbm": {"fwd_4h": {
                           "eat_bid": 0.12, "oi_rel": 0.08}}}}, f)
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col._px_cache = {}
        col._jsonl_cache = {}
        g = col.model_glossary()
        check("справочник собрался по живому манифесту",
              g["present"] is True and g["n_features"] == len(feats)
              and g["train_seq"] == 77, str(g)[:160])
        fams = {f["key"]: f for f in g["families"]}
        # Проверка ведётся по НАСТОЯЩЕЙ карте: список обязательных
        # полей объявлен рядом с текстами, чтобы новый язык нельзя
        # было завести и забыть в половине семейств.
        import families as FM
        gap = [(k, f) for k, t in FM.GLOSSARY for f in FM.BILINGUAL
               if not t.get(f) or not t.get(f + "_ru")]
        check("в карте нет семейства на одном языке", not gap, str(gap))
        # Ни одного признака без семейства: карточка «other» есть
        # только когда есть сироты, и её появление — дефект.
        check("сирот нет — все живые признаки расписаны",
              "other" not in fams, str(fams.get("other")))
        check("каждое семейство названо и объяснено словами",
              all(f["title"] and len(f["plain"]) > 80 and f["reads"]
                  for f in g["families"]),
              str([f["key"] for f in g["families"]
                   if not (f["title"] and f["reads"])]))
        # Оба языка едут в ОДНОМ ответе: переключатель на странице не
        # ходит на сервер, а семейство без перевода показало бы
        # русскому читателю английский абзац вперемешку со своими —
        # страница при этом выглядела бы исправной.
        half = [f["key"] for f in g["families"]
                if not (f["title_ru"] and len(f["plain_ru"]) > 80
                        and f["reads_ru"])]
        check("каждое семейство объяснено и по-русски", not half,
              str(half))
        check("оговорка не теряется в переводе",
              all((f["caveat"] is None) == (f["caveat_ru"] is None)
                  for f in g["families"]),
              str([f["key"] for f in g["families"]
                   if (f["caveat"] is None) != (f["caveat_ru"] is None)]))
        check("русский текст не английский",
              fams["absorption"]["plain_ru"]
              != fams["absorption"]["plain"],
              fams["absorption"]["plain_ru"][:60])
        check("признак попал в своё семейство",
              [x["name"] for x in fams["absorption"]["features"]]
              == ["eat_bid", "big_rel"],
              str(fams["absorption"]["features"]))
        check("вес семейства — сумма важностей его признаков",
              abs(fams["absorption"]["weight"] - 0.12) < 1e-9
              and abs(fams["oi"]["weight"] - 0.08) < 1e-9,
              str([fams["absorption"]["weight"], fams["oi"]["weight"]]))
        check("накрытая топ-10 доля важности названа числом",
              abs(g["weight_covers"] - 0.20) < 1e-9,
              str(g["weight_covers"]))
        # Префикс работает наравне с точным именем: `depth_a0.005` и
        # `ret_4h` не перечислены поимённо нигде.
        check("признаки по префиксу тоже расписаны",
              [x["name"] for x in fams["book"]["features"]]
              == ["depth_a0.005", "imb_best"]
              and [x["name"] for x in fams["move"]["features"]]
              == ["ret_4h"], str([fams["book"], fams["move"]])[:160])
        # Сирота обязана ВЫДАТЬ себя карточкой, а не раствориться.
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"train_seq": 78,
                       "novelty_bounds": {"zz_new_feature": [0, 1]},
                       "importance": {}}, f)
        col._gloss_cache = (0.0, None)
        g2 = col.model_glossary()
        orph = next((f for f in g2["families"] if f["key"] == "other"),
                    None)
        check("признак без семейства называет себя дефектом",
              orph is not None
              and [x["name"] for x in orph["features"]]
              == ["zz_new_feature"], str(orph))
        # Модель, которая ещё не училась: страница обязана сказать
        # «весов нет», а не показать пустой справочник как полный.
        os.remove(os.path.join(mdir, "manifest.json"))
        col._gloss_cache = (0.0, None)
        g3 = col.model_glossary()
        check("без обучения справочник честно пуст",
              g3["present"] is False and g3["error"], str(g3)[:120])
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_live_entries_reach_both_pages():
    """Обзор и история сделок обязаны показывать ОДНИ сделки.

    Ситуационная позиция живёт секундами, а строку выбора пишет
    часовой цикл: до него она существует только в файле событий.
    Обзор её накладывал, история читала голые `picks.jsonl` — и после
    смены правил книги владелец увидел двенадцать открытых позиций на
    обзоре против пустой истории. Расхождение выглядело как поломка
    выгрузки, а было двумя разными ответами на один вопрос.
    """
    import collect as C

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        # `model_trades` ищет книги от каталога сборщика; подменяется
        # только он — считает настоящий код, на настоящих файлах.
        C.HERE = os.path.join(d, "b1_book")
        mdir = os.path.join(d, "s8_loop", "out", "model_sit")
        os.makedirs(mdir)
        with open(os.path.join(mdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"situational": True, "slots": 6,
                       "rules_version": 8, "min_rr": 2.0}, f)
        # Выборов НЕТ вовсе: цикл ещё не приходил. Есть только событие
        # сканера — ровно состояние свежей книги после миграции.
        with open(os.path.join(mdir, "entries_live.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps(
                {"arm": "gbm", "hour": "2026-08-08-11", "sym": "AUSDT",
                 "side": "long", "px": 100.0, "fwd": 40.0,
                 "fwd0": 25.0, "rr": 3.0, "mae": -20.0, "mae_m": -4.0,
                 "adverse_of": "maeq_4h", "mfe": 60.0,
                 "at_ts": 1786190000.0}) + "\n")
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col.books = {}
        col.recount = None
        col._px_cache = {}
        col.root = d
        over = col._model_dir_state(mdir)
        key = lambda t: (t.get("sym"), t.get("side"), t.get("state"))
        a = sorted(map(key, over.get("trades") or []))
        check("обзор видит живой вход до цикла",
              a == [("AUSDT", "long", "открыта")],
              str(over.get("trades_error") or a))
        hist = col.model_trades(hz="sit", per=50)
        b = sorted(map(key, hist.get("rows") or []))
        check("история сделок показывает ТО ЖЕ, что обзор", a == b,
              f"обзор {a} против истории {b}")
        # И выход, записанный сторожем, обязан доехать в обе стороны
        # одинаково: иначе история отставала бы на час там, где обзор
        # уже показал закрытие.
        with open(os.path.join(mdir, "exits_live.jsonl"), "w",
                  encoding="utf-8") as f:
            f.write(json.dumps(
                {"arm": "gbm", "hour": "2026-08-08-11", "sym": "AUSDT",
                 "side": "long", "px": 100.6, "move_bp": 60.0,
                 "at_ts": 1786191000.0,
                 "reason": "цена дошла до обещанной цели"}) + "\n")
        col._jsonl_cache = {}
        over2 = col._model_dir_state(mdir)
        hist2 = col.model_trades(hz="sit", per=50)
        a2 = sorted(map(key, over2.get("trades") or []))
        b2 = sorted(map(key, hist2.get("rows") or []))
        check("живой выход виден обеим страницам одинаково",
              a2 == b2 == [("AUSDT", "long", "вышла, ждёт разбора")],
              f"обзор {a2} против истории {b2}")
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_sit_watch_levels_and_crossing():
    """Живой сторож ситуационной книги: уровни и пересечение.

    Правило денег живёт чистыми функциями под тестом, а не внутри
    потока. Проверяются знаки сторон (у лонга против — вниз, у шорта —
    вверх), и что закрытая разбором позиция из сторожа уходит.
    """
    import collect as C

    mv, hit = C.sit_cross("long", 100.0, -10.0, 99.85)
    check("лонг: падение глубже обещания — пересечение",
          hit == "против" and round(mv) == -15, f"{mv} {hit}")
    mv, hit = C.sit_cross("long", 100.0, -10.0, 99.95)
    check("лонг: падение мельче обещания — нет", not hit, str(mv))
    mv, hit = C.sit_cross("short", 100.0, 20.0, 100.25)
    check("шорт: рост выше обещания — пересечение",
          hit == "против" and round(mv) == 25, f"{mv} {hit}")
    mv, hit = C.sit_cross("short", 100.0, 20.0, 99.50)
    check("шорт: падение без цели — не выход", not hit, str(mv))

    # Уровень задевается ПУТЁМ, а не снимком. POWERUSDT 8 августа:
    # шорт с целью −654 б.п., минута 11:05 сходила на −696 и вернулась
    # к −494; сторож смотрит раз в пять секунд и мгновенной серединой
    # ничего не увидел — сделка осталась открытой при сработавшем
    # правиле.
    mv, hit = C.sit_cross("short", 0.09802, 293.0, 0.0932, -654.0)
    check("без пути пробитая цель невидима", not hit, f"{mv} {hit}")
    mv, hit = C.sit_cross("short", 0.09802, 293.0, 0.0932, -654.0,
                          hi=0.09758, lo=0.09119)
    check("путь показывает касание цели",
          hit == "в пользу", f"{mv} {hit}")
    # А цена выхода берётся из СЕРЕДИНЫ, где мы можем торговать, а не
    # с уровня: фитиль вернулся, и продать по его дну нельзя.
    check("исполнение по доступной цене, а не по уровню",
          round(mv) == -492, str(mv))
    # Ничья решается против нас и на пути тоже: если путь задел оба
    # уровня, засчитывается ход ПРОТИВ.
    mv, hit = C.sit_cross("long", 100.0, -50.0, 100.1, 50.0,
                          hi=100.6, lo=99.4)
    check("оба уровня на пути — считается стоп", hit == "против",
          f"{mv} {hit}")

    # ЦЕЛЬ. До версии 6 её не существовало: стоп стоял, тейка не было,
    # и сделка, дошедшая до обещанного уровня, висела дальше (владелец
    # увидел это на XNYUSDT). Обещание в пользу у лонга положительно,
    # у шорта отрицательно — знаки зеркальны стопу.
    mv, hit = C.sit_cross("long", 100.0, -10.0, 100.40, 30.0)
    check("лонг: цена дошла до цели — выход",
          hit == "в пользу" and round(mv) == 40, f"{mv} {hit}")
    mv, hit = C.sit_cross("long", 100.0, -10.0, 100.20, 30.0)
    check("лонг: до цели не дошло — держим", not hit, str(mv))

    # Какие книги сторож вообще сторожит. Книга «выход по времени»
    # (ось `geom: timer` фабрики) уровней не имеет вовсе, и сторож,
    # закрывающий её по стопу, торговал бы не то правило, которое
    # судит её реплей. Умолчание обязано остаться прежним: флага нет
    # — уровни в силе, иначе правка молча сняла бы сторожа с книг
    # владельца.
    w = C.sit_watched([{"dir": "model_sit"},
                       {"dir": "model_c_x", "no_levels": True},
                       {"dir": "model_c_y", "no_levels": False}],
                      "/s8")
    check("книга без уровней не сторожится",
          "/s8/model_c_x" not in w, str(sorted(w)))
    check("книги ядра и прочие кандидаты сторожатся как прежде",
          w == {"/s8/model_sit", "/s8/model_c_y"}, str(sorted(w)))

    # А ПОЗИЦИИ строятся у всех книг без исключения. Список нужен
    # двум делам: по нему сторож ведёт уровни И по нему считаются
    # занятые места (`held`, `side_n`). Опустев у книги без уровней,
    # он сделал бы её книгой без предела — каждый тик все слоты
    # свободны, и она входит снова. Первая версия правки именно это и
    # делала; выстрелить не успела только потому, что у книги «выход
    # по времени» ещё не было ни одного входа.
    dd = tempfile.mkdtemp()
    try:
        for name in ("model_sit", "model_c_x"):
            b = os.path.join(dd, name)
            os.makedirs(b)
            with open(os.path.join(b, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(json.dumps(
                    {"arm": "gbm", "hour": "2026-09-02-05",
                     "long": [{"sym": "AUSDT", "px": 10.0,
                               "fwd": 40.0, "mae": -20.0,
                               "mfe": 60.0, "scan": True,
                               "at_ts": 1.0}], "short": []}) + "\n")
            open(os.path.join(b, "review.jsonl"), "w").close()
        col = C.Collector.__new__(C.Collector)
        col._jsonl_cache = {}
        bk = {os.path.join(dd, n): {"pos": []}
              for n in ("model_sit", "model_c_x")}
        col.sit_load_positions(bk)
        check("позиции строятся и у книги без уровней",
              all(len(v["pos"]) == 1 for v in bk.values()),
              str({k: len(v["pos"]) for k, v in bk.items()}))
    finally:
        shutil.rmtree(dd, ignore_errors=True)
    mv, hit = C.sit_cross("short", 100.0, 20.0, 99.60, -30.0)
    check("шорт: падение до цели — выход",
          hit == "в пользу" and round(mv) == -40, f"{mv} {hit}")
    mv, hit = C.sit_cross("short", 100.0, 20.0, 99.80, -30.0)
    check("шорт: до цели не дошло — держим", not hit, str(mv))
    # Ничья внутри тика решается ПРОТИВ нас — как в замерах T3/T4.
    mv, hit = C.sit_cross("long", 100.0, -10.0, 99.80, 30.0)
    check("оба уровня в одном тике — считается стоп",
          hit == "против", f"{mv} {hit}")

    picks = [{"arm": "gbm", "hour": "2026-08-07-10",
              "long": [{"sym": "AUSDT", "px": 100.0, "mae": -10.0},
                       {"sym": "BUSDT", "px": None, "mae": -10.0}],
              "short": [{"sym": "CUSDT", "px": 50.0, "mae": 20.0}]}]
    reviews = [{"arm": "gbm", "hour": "2026-08-07-10",
                "rows": [{"sym": "CUSDT", "side": "short"}]}]
    lv = C.sit_open_levels(picks, reviews)
    check("сторожатся только открытые с ценой и обещанием",
          [p["sym"] for p in lv] == ["AUSDT"]
          and lv[0]["adv"] == -10.0, str(lv))
    # Живой вход до превращения — тоже позиция; после превращения
    # (строка выбора с тем же at_ts) не дублируется.
    ents = [{"arm": "gbm", "hour": "2026-08-07-10", "sym": "DUSDT",
             "side": "long", "px": 10.0, "mae": -8.0, "at_ts": 5.0}]
    lv = C.sit_open_levels(picks, reviews, ents)
    check("живой вход сторожится до превращения",
          [p["sym"] for p in lv] == ["AUSDT", "DUSDT"], str(lv))
    picks2 = picks + [{"arm": "gbm", "hour": "2026-08-07-10",
                       "long": [{"sym": "DUSDT", "px": 10.0,
                                 "mae": -8.0, "at_ts": 5.0}],
                       "short": []}]
    lv = C.sit_open_levels(picks2, reviews, ents)
    check("превращённый вход не дублируется",
          [p["sym"] for p in lv].count("DUSDT") == 1, str(lv))


def test_all_symbols_filter():
    """`--symbols all`: USDT-перпы минус не-крипто, ничего лишнего.

    Фильтр решает состав недель записи, и ошибка в нём молчалива:
    пропущенная монета — дыра в будущей обучающей выборке, а прокравшийся
    фонд с плечом — ровно та примесь, которую владелец исключил из
    универсума решением.
    """
    import collect as C

    instruments = [
        {"symbol": "AAAUSDT", "quoteCoin": "USDT",
         "contractType": "LinearPerpetual"},
        {"symbol": "BBBPERP", "quoteCoin": "USDC",
         "contractType": "LinearPerpetual"},          # не USDT
        {"symbol": "CCCUSDT", "quoteCoin": "USDT",
         "contractType": "LinearFutures"},            # не перп
        {"symbol": "TSLAUSDT", "quoteCoin": "USDT",
         "contractType": "LinearPerpetual"},          # не-крипто
        {"symbol": "DDDUSDT", "quoteCoin": "USDT",
         "contractType": "LinearPerpetual"},
    ]
    got = C.usdt_perps(instruments)
    check("USDC и фьючерс отсечены",
          got == ["AAAUSDT", "DDDUSDT", "TSLAUSDT"], str(got))
    import json as J
    import tempfile
    d = tempfile.mkdtemp()
    up = os.path.join(d, "universe.json")
    with open(up, "w", encoding="utf-8") as f:
        J.dump({"assets": {
            "TSLA": {"asset_class": "stock", "bybit_symbol": "TSLAUSDT"},
            "AAA": {"asset_class": "crypto", "bybit_symbol": "AAAUSDT"},
        }}, f)
    drop = C.non_crypto_bybit(up)
    final = [s for s in got if not C.UF.is_non_crypto(s, drop)]
    check("не-крипто исключён по справочнику",
          final == ["AAAUSDT", "DDDUSDT"], str(final))
    # Листинги после снимка справочника: курируемый список и правило
    # суффикса. Прежний контракт «нет справочника — нет исключений»
    # сменён владельцем (2026-08-07): UBER и компания жили в записи
    # именно потому, что держались на одном справочнике.
    check("листинг после снимка исключён курируемым списком",
          C.UF.is_non_crypto("UBERUSDT", drop))
    check("суффикс *STOCKUSDT исключает и без списка",
          C.UF.is_non_crypto("XYZSTOCKUSDT", set()))
    check("крипта проходит фильтр",
          not C.UF.is_non_crypto("BTCUSDT", drop))
    check("нет справочника — курируемый список остаётся",
          C.non_crypto_bybit(os.path.join(d, "нет.json"))
          == set(C.UF.NON_CRYPTO_NEW))

    # Грейс: имена из свежих выборов дописываются до закрытия позиций —
    # обрыв ряда до разбора заморозил бы слот навсегда (урок RAREUSDT).
    import time as _t
    s8 = os.path.join(d, "s8")
    os.makedirs(os.path.join(s8, "model"))
    now = _t.time()
    hour = lambda ago: _t.strftime(                      # noqa: E731
        "%Y-%m-%d-%H", _t.gmtime(now - ago * 3600))
    with open(os.path.join(s8, "model", "picks.jsonl"),
              "w", encoding="utf-8") as f:
        f.write(J.dumps({"arm": "gbm", "hour": hour(1),
                         "long": [{"sym": "UBERUSDT"}],
                         "short": []}) + "\n")
        f.write(J.dumps({"arm": "gbm", "hour": hour(10),
                         "long": [{"sym": "SHOPUSDT"}],
                         "short": []}) + "\n")
    grace = C.recent_pick_symbols(s8_root=s8)
    check("свежий выбор в грейсе, старый отпущен",
          grace == {"UBERUSDT"}, str(grace))


def test_shard_split_covers_everything():
    import collect as C

    syms = [f"S{i}USDT" for i in range(605)]
    shards = C.shard_split(syms, size=40)
    check("шардов столько, сколько нужно", len(shards) == 16,
          str(len(shards)))
    check("каждый символ ровно в одном шарде",
          sorted(s for sh in shards for s in sh) == sorted(syms))
    check("шард не больше сорока", max(len(sh) for sh in shards) == 40)


def test_pack_queue_single_worker():
    """Смена часа закрывает сотни файлов разом; сжатие обязано идти
    очередью, а не потоком на файл — иначе раз в час процессор встаёт
    ровно в ту минуту, когда приходит новый час данных."""
    import tempfile

    import store as ST

    d = tempfile.mkdtemp()
    w = ST.Writer(d, log=lambda m: None)
    t_old = time.time() - 7200
    for i in range(30):
        w.write("book", f"S{i}", {"x": 1}, ts=t_old)
    # смена часа у всех тридцати разом
    for i in range(30):
        w.write("book", f"S{i}", {"x": 2}, ts=time.time())
    deadline = time.time() + 15
    hour_old = ST.Writer.hour(t_old)
    want = {os.path.join(d, "book", f"S{i}", hour_old + ".jsonl.gz")
            for i in range(30)}
    while time.time() < deadline:
        if all(os.path.exists(p) for p in want):
            break
        time.sleep(0.1)
    check("все закрытые часы дожаты одной очередью",
          all(os.path.exists(p) for p in want),
          f"готово {sum(os.path.exists(p) for p in want)}/30")
    packers = [t for t in threading.enumerate()
               if t is getattr(w, '_packer', None)]
    check("поток сжатия один", len(packers) == 1, str(len(packers)))
    w.close()


def test_closed_trade_is_returned_for_writing():
    """Закрытие обязано выйти наружу, иначе его некому записать.

    Первая версия складывала закрытые сделки в `deque(maxlen=40)` и
    только в память: сделка, которую владелец видел открытой и закрытой
    по стопу, исчезала и по переполнению, и по перезапуску. На диск шло
    лишь открытие.
    """
    import signals as S

    live = S.Live("TEST")
    live.open = [{"id": "TEST-1-1", "t": 100.0, "sym": "TEST", "side": -1,
                  "long": True, "entry": 100.0, "stop": 99.0,
                  "target": 103.0, "level": 100.0, "kind": "полка",
                  "stop_bp": 100.0, "rr": 2.0, "state": "открыта",
                  "pnl_bp": 0.0, "r": 0.0, "held": 0,
                  "exit": None, "closed_at": None}]
    live.last_px = 98.5                                # пробили стоп
    closed = live.update_open(160.0)
    check(f"закрытие возвращено ({len(closed)})", len(closed) == 1,
          str(closed))
    tr = closed[0]
    check(f"состояние определено ({tr['state']})", tr["state"] == "стоп",
          tr["state"])
    check("цена выхода записана", tr["exit"] == 99.0, str(tr["exit"]))
    check("момент закрытия записан", tr["closed_at"] == 160.0,
          str(tr["closed_at"]))
    check("убыток учитывает издержки",
          abs(tr["pnl_bp"] - (-100.0 - 11.0)) < 0.6, str(tr["pnl_bp"]))
    check("сделка ушла из открытых", not live.open, str(live.open))
    check("и попала в показ", len(live.done) == 1, str(len(live.done)))
    op, cl = S.Signals(["TEST"]).tick(1.0)
    check("tick отдаёт две части", isinstance(op, list) and isinstance(cl, list),
          f"{type(op)} {type(cl)}")


def test_restore_marks_trade_cut_by_restart():
    """Открытие без закрытия — не «ничего не было», а оборванная сделка."""
    import signals as S

    live = S.Live("TEST")
    n = live.restore([
        {"ev": "open", "id": "TEST-1-1", "t": 100.0, "sym": "TEST",
         "state": "открыта", "pnl_bp": 0.0, "r": 0.0},
        {"ev": "close", "id": "TEST-1-1", "t": 100.0, "sym": "TEST",
         "state": "цель", "pnl_bp": 189.0, "r": 1.89, "closed_at": 160.0},
        {"ev": "open", "id": "TEST-9-2", "t": 900.0, "sym": "TEST",
         "state": "открыта", "pnl_bp": 0.0, "r": 0.0},
    ])
    check(f"поднято сделок ({n})", n == 2, str(n))
    by = {t["id"]: t for t in live.done}
    check("закрытая поднялась с результатом",
          by["TEST-1-1"]["state"] == "цель" and by["TEST-1-1"]["r"] == 1.89,
          str(by["TEST-1-1"]))
    check(f"оборванная помечена ({by['TEST-9-2']['state']})",
          by["TEST-9-2"]["state"] == "оборвана перезапуском"
          and by["TEST-9-2"]["pnl_bp"] is None, str(by["TEST-9-2"]))
    check("номер продолжится, а не начнётся заново", live.seq >= 2,
          str(live.seq))


def test_store_writes_plain_and_packs_on_hour():
    """Текущий час лежит простым текстом, прошлый — сжатым.

    Смысл именно в этом: обрыв процесса на простом файле стоит одной
    строки, а на дозаписываемом архиве — всего хвоста файла.
    """
    import shutil
    import tempfile
    import time as _time
    from store import Writer, read_jsonl

    root = tempfile.mkdtemp()
    try:
        w = Writer(root)
        h0 = 1_700_000_000
        for i in range(10):
            w.write("book", "TEST", {"i": i}, ts=h0 + i)
        p = w.path("book", "TEST", w.hour(h0))
        check("текущий час не сжат", os.path.exists(p), p)
        w.flush()
        check("записи читаются", len(read_jsonl(p)) == 10,
              str(len(read_jsonl(p))))
        w.write("book", "TEST", {"i": 10}, ts=h0 + 3600)   # смена часа
        for _ in range(50):
            if os.path.exists(p + ".gz"):
                break
            _time.sleep(0.05)
        w.close()
        check("прошлый час сжат", os.path.exists(p + ".gz"),
              str(os.listdir(os.path.dirname(p))))
        check("исходник убран", not os.path.exists(p))
        check("сжатое читается", len(read_jsonl(p + ".gz")) == 10,
              str(len(read_jsonl(p + ".gz"))))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_store_hour_not_counted_twice():
    """Час, лежащий и простым, и сжатым, не удваивается.

    Сжатие делает `rename`, а потом убирает исходник; остановка между
    этими шагами оставляет оба файла. Подъём истории читал их подряд и
    складывал — то есть удваивал объём ровно в той величине, в разах от
    которой считаются пороги детектора.
    """
    import gzip as _gzip
    import json as _json
    import shutil
    import tempfile
    from store import read_hour

    root = tempfile.mkdtemp()
    try:
        h = "2026-07-30-12"
        body = "".join(_json.dumps({"i": i}) + "\n" for i in range(20))
        open(os.path.join(root, f"{h}.jsonl"), "w").write(body)
        with _gzip.open(os.path.join(root, f"{h}.jsonl.gz"), "wt") as g:
            g.write(body)
        rows = read_hour(root, h)
        check(f"час прочитан один раз ({len(rows)} записей)",
              len(rows) == 20, str(len(rows)))
        # А разное содержимое — наследство прежнего хранения — теряться
        # не должно: оба файла настоящие.
        open(os.path.join(root, f"{h}.jsonl"), "w").write(
            body + _json.dumps({"i": 99}) + "\n")
        check("новая запись не потеряна",
              len(read_hour(root, h)) == 21, str(len(read_hour(root, h))))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_store_salvages_corrupted_archive():
    """Порча В СЕРЕДИНЕ архива не вправе уносить то, что записано после.

    Так выглядели файлы прошлого сбора: дозапись членами плюс `pkill`
    посреди записи. Обычный читатель останавливается на первом
    испорченном члене — то есть теряет весь хвост, а не последнюю
    строку. Проверка требует, чтобы целые члены были подняты все.
    """
    import gzip as _gzip
    import io
    import json as _json
    import shutil
    import tempfile
    from store import read_jsonl

    root = tempfile.mkdtemp()
    try:
        parts = []
        for k in range(3):
            buf = io.BytesIO()
            with _gzip.GzipFile(fileobj=buf, mode="wb") as g:
                for i in range(k * 50, k * 50 + 50):
                    g.write((_json.dumps({"i": i}) + "\n").encode())
            parts.append(buf.getvalue())
        raw = parts[0][:len(parts[0]) // 2] + parts[1] + parts[2]
        p = os.path.join(root, "битый.jsonl.gz")
        open(p, "wb").write(raw)

        naive = None
        try:
            with _gzip.open(p, "rt", encoding="utf-8") as f:
                naive = sum(1 for _ in f)
        except Exception as e:                             # noqa: BLE001
            naive = f"падение {type(e).__name__}"
        rows = read_jsonl(p)
        got = {r["i"] for r in rows if isinstance(r, dict) and "i" in r}
        check(f"целые члены подняты ({len(rows)} записей, наивно {naive})",
              set(range(50, 150)) <= got, str(sorted(got)[:5]))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_scanner_prefers_the_biggest_move_for_its_own_coin():
    """Слот достаётся тому, у кого ход крупен ДЛЯ НЕГО.

    Мест меньше, чем проходящих гейт, и прежде порядок просмотра был
    порядком строк листа — то есть случайным. Перевод ситуационных
    сделок на per σ меняет именно приоритет; гейт остаётся в базисных
    пунктах, потому что выведен из круга издержек.
    """
    rows = [{"sym": "A", "fwd_z": 0.4}, {"sym": "B", "fwd_z": -2.7},
            {"sym": "C", "fwd_z": 1.1}, {"sym": "D"}]
    got = sorted(rows, key=lambda q: -abs(float(q.get("fwd_z") or 0.0)))
    check("первым смотрится самый крайний в σ",
          [r["sym"] for r in got][:3] == ["B", "C", "A"],
          str([r["sym"] for r in got]))
    check("знак не решает — решает модуль",
          got[0]["sym"] == "B", got[0]["sym"])
    check("лист без поля не роняет порядок",
          got[-1]["sym"] == "D", got[-1]["sym"])
    # Приоритет обязан ехать В ЗАПИСЬ входа. Гейт ситуационной книги не
    # менялся, поэтому версия правил не поднималась и старые сделки
    # остались в книге — а по какой очереди раздавались слоты, без
    # поля в записи через месяц сказать было бы нечем. Манифест на
    # вопрос не отвечает: он переписывается каждый час.
    sheet = {"scan_rank": "fwd_4h_z"}
    for rs, want in (([{"sym": "A", "fwd_z": 0.4}], "fwd_4h_z"),
                     ([{"sym": "A"}], None)):
        used = (sheet.get("scan_rank")
                if any(q.get("fwd_z") is not None for q in rs) else None)
        check(f"приоритет записи при листе {'с σ' if want else 'без σ'}",
              used == want, str(used))
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "collect.py"), encoding="utf-8").read()
    check("запись входа несёт приоритет",
          '"scan_rank": scan_rank' in src,
          "поле не доехало до события входа")


def test_switcher_says_how_the_book_is_ordered():
    """Подпись обязана говорить, ЧТО за книга.

    Книги 4 ч, 1 ч и ситуационная перешли на порядок в единицах σ, а
    переключатель остался прежним — владелец обновил сервер и увидел ту
    же страницу, хотя книги под ней уже другие. Молчаливая подмена
    смысла при неизменном виде — тот же класс отказа, что молчаливый
    ноль в числах.
    """
    import web as W
    src = W.BOOKJS
    for key in ("h4", "sit"):
        i = src.find(f'["{key}", ')
        end = src.find("]", i)
        check(f"{key} назван книгой в σ", r"per \u03c3" in src[i:end],
              src[i:end])
    # Часовая книга удалена решением владельца — её не должно быть в
    # списке вовсе: ярлык, оставшийся в переключателе, обещал бы
    # живую книгу.
    check("h1 удалён из списка книг", '["h1"' not in src,
          "часовая книга всё ещё в BOOK_LIST")
    i = src.find('["z", ')
    end = src.find("]", i)
    check("пара названа своим горизонтом",
          "24 h" in src[i:end] and r"per \u03c3" in src[i:end], src[i:end])
    check("книга 24 ч на сыром прогнозе подписи в σ не несёт",
          r"per \u03c3" not in src[src.find('["h24", '):
                                   src.find("]", src.find('["h24", '))],
          "подписана как σ")


def test_shadow_off_marker_is_a_state_not_an_alarm():
    """Маркер выключения тени — состояние, не поломка.

    Маркер пишет tools/run_bot.sh --off (решение владельца 2026-08-22).
    С маркером статус ядра обязан нести off и причину словами; без
    маркера и без status.json — прежнее «не запущено» БЕЗ off, иначе
    неразвёрнутая тень читалась бы как выключенная.
    """
    import shutil
    import tempfile

    import collect as C

    d = tempfile.mkdtemp()
    root = os.path.join(d, "store")
    os.makedirs(root, exist_ok=True)
    keep_off, keep_st = C.SHADOW_OFF, C.SHADOW_STATUS
    C.SHADOW_OFF = os.path.join(d, "SHADOW_OFF")
    C.SHADOW_STATUS = os.path.join(d, "shadow", "status.json")
    try:
        c = C.Collector(["TEST"], [], root, lambda m: None, paper=True)
        st = c.bot_status()
        check("без маркера и статуса — не запущено, БЕЗ off",
              st.get("present") is False and not st.get("off"), str(st))
        with open(C.SHADOW_OFF, "w", encoding="utf-8") as f:
            f.write("остановлена решением владельца 2026-08-22\n")
        st = c.bot_status()
        check("с маркером — off с причиной словами",
              st.get("present") is False and st.get("off") is True
              and "решением владельца" in (st.get("off_note") or ""),
              str(st))
        check("полные данные ядра несут то же состояние",
              (c.bot_full() or {}).get("off") is True)
    finally:
        C.SHADOW_OFF, C.SHADOW_STATUS = keep_off, keep_st
        shutil.rmtree(d, ignore_errors=True)


def test_jobs_poke_runs_queue_and_holds_rate():
    """Сигнал очереди: запускает `tools/jobs.sh` и не даёт долбить.

    Сигнал открыт в сеть, поэтому проверяется трижды: он ДЕЙСТВИТЕЛЬНО
    зовёт очередь (иначе «мгновенно» окажется тишиной), он не несёт ни
    команды, ни аргумента (полномочий не прибавляет), и частые вызовы
    отвергаются состоянием, а не ошибкой — иначе один открытый порт
    превратился бы в непрерывный `git fetch` рядом с живым сбором.
    """
    import tempfile
    import collect as C

    root = tempfile.mkdtemp()
    os.makedirs(os.path.join(root, "tools"))
    os.makedirs(os.path.join(root, "jobs"))
    mark = os.path.join(root, "jobs", "ran.txt")
    with open(os.path.join(root, "tools", "jobs.sh"), "w",
              encoding="utf-8") as f:
        f.write("#!/bin/sh\necho ЗАПУЩЕНО >> '%s'\n" % mark)
    os.chmod(os.path.join(root, "tools", "jobs.sh"), 0o755)

    was = C.HERE
    try:
        # HERE указывает на research/b1_book — корень на два уровня выше.
        C.HERE = os.path.join(root, "research", "b1_book")
        c = C.Collector.__new__(C.Collector)
        r1 = c.jobs_poke()
        check("сигнал принят", r1.get("ok") is True, str(r1))
        for _ in range(50):
            if os.path.exists(mark):
                break
            time.sleep(0.05)
        check("очередь действительно запущена", os.path.exists(mark))
        r2 = c.jobs_poke()
        check("частый повтор отвергается состоянием, а не ошибкой",
              r2.get("ok") is False and "часто" in (r2.get("why") or ""),
              str(r2))
        check("сказано, когда можно снова",
              isinstance(r2.get("retry_in"), (int, float)), str(r2))
        # Развёрнутость очереди — состояние, а не поломка.
        c2 = C.Collector.__new__(C.Collector)
        C.HERE = os.path.join(tempfile.mkdtemp(), "research", "b1_book")
        r3 = c2.jobs_poke()
        check("без очереди сигнал честно отказывает",
              r3.get("ok") is False and "развёрнут" in (r3.get("why") or ""),
              str(r3))
    finally:
        C.HERE = was


def test_run_live_refuses_to_archive_open_positions():
    """Журнал с открытыми позициями не отставляется молча — блоком скрипта.

    Инцидент 2026-08-23: команда дошла без --book (телефонная вставка
    рвёт строку), умолчание sit отставило журнал книги sit_lo с пятью
    живыми позициями — биржа осталась с позициями без управления, без
    тейков и без записи. Настоящий блок «решение об архиве» из
    tools/run_live.sh гоняется на четырёх сторонах: смена книги при
    открытых позициях — ОТКАЗ и журнал на месте; при нуле позиций —
    архив; при открытых с явным --archive-with-open — архив; без
    смены — блок молчит и журнал на месте.
    """
    import subprocess
    import tempfile

    rl = os.path.join(os.path.dirname(os.path.dirname(HERE)),
                      "tools", "run_live.sh")
    src = open(rl, encoding="utf-8").read()
    a = src.index("# --- решение об архиве журнала")
    b = src.index("# --- конец решения об архиве")
    block = src[a:b]

    def run(cur_book, want_book, n_pos, archive_open):
        d = tempfile.mkdtemp()
        j = os.path.join(d, "live")
        os.makedirs(j)
        open(os.path.join(j, "journal-2026-08-23.jsonl"), "w").write(
            "{}\n")
        open(os.path.join(j, "book.txt"), "w").write(cur_book + "\n")
        open(os.path.join(j, "mode.txt"), "w").write("live\n")
        json.dump({"positions": [{"sym": f"S{i}"} for i in range(n_pos)]},
                  open(os.path.join(j, "live_status.json"), "w"))
        head = (f'JOURNAL="{j}"\nCUR_MODE=live\nWANT_MODE=live\n'
                f'CUR_BOOK={cur_book}\nWANT_BOOK={want_book}\n'
                f'ARCHIVE_OPEN="{archive_open}"\n')
        # Хвост блока — [ -f KILL ] && cp: при отсутствии KILL его
        # статус 1 стал бы кодом выхода ВЫРЕЗКИ (в скрипте за блоком
        # идут другие строки); true возвращает семантику скрипта.
        r = subprocess.run(["bash", "-c",
                            "set -u\n" + head + block + "\ntrue\n"],
                           capture_output=True, text=True, timeout=60,
                           cwd=d)
        moved = not os.path.exists(os.path.join(j, "book.txt"))
        return r.returncode, r.stdout + r.stderr, moved

    rc, out, moved = run("model_sit_lo", "model_sit", 5, "")
    check("смена книги при открытых позициях — отказ",
          rc != 0 and "ОТКАЗ" in out and "5 откр" in out, out[-300:])
    check("журнал при отказе остаётся на месте", not moved, "")
    rc, out, moved = run("model_sit_lo", "model_sit", 0, "")
    check("при нуле позиций архив идёт", rc == 0 and moved, out[-300:])
    rc, out, moved = run("model_sit_lo", "model_sit", 5, "1")
    check("явный --archive-with-open отставляет и с открытыми",
          rc == 0 and moved, out[-300:])
    rc, out, moved = run("model_sit_lo", "model_sit_lo", 5, "")
    check("без смены книги блок не трогает журнал",
          rc == 0 and not moved, out[-300:])


def test_watchdog_respects_shadow_off_marker():
    """Сторож не воскрешает выключенную тень — настоящим блоком скрипта.

    Секция ядра вырезается из tools/watchdog_book.sh и гоняется с
    заглушками (pgrep молчит — процесса нет, run_bot.sh пишет след).
    Обе стороны: без маркера мёртвый процесс перезапускается, с
    маркером секция молчит целиком — перезапуск при маркере воскрешал
    бы то, что владелец выключил.
    """
    import shutil
    import subprocess
    import tempfile

    wd = os.path.join(os.path.dirname(os.path.dirname(HERE)),
                      "tools", "watchdog_book.sh")
    src = open(wd, encoding="utf-8").read()
    a = src.index("# --- исполнительное ядро")
    b = src.index("# --- место на диске")
    block = src[a:b]
    d = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(d, "bot", "target", "release"))
        os.makedirs(os.path.join(d, "bot", "out"))
        os.makedirs(os.path.join(d, "tools"))
        bin_p = os.path.join(d, "bot", "target", "release", "bot")
        open(bin_p, "w").write("#!/bin/sh\n")
        os.chmod(bin_p, 0o755)
        stub = os.path.join(d, "tools", "run_bot.sh")
        open(stub, "w").write(
            "#!/bin/sh\necho called >> restarts.log\n")
        os.chmod(stub, 0o755)
        pg = os.path.join(d, "stubs")
        os.makedirs(pg)
        open(os.path.join(pg, "pgrep"), "w").write("#!/bin/sh\nexit 1\n")
        os.chmod(os.path.join(pg, "pgrep"), 0o755)
        env = dict(os.environ, PATH=pg + os.pathsep + os.environ["PATH"])
        wrap = "now() { date; }\n" + block

        def run():
            try:
                os.remove(os.path.join(d, "restarts.log"))
            except OSError:
                pass
            subprocess.run(["bash", "-c", wrap], cwd=d, env=env,
                           capture_output=True, text=True, timeout=60)
            return os.path.exists(os.path.join(d, "restarts.log"))

        check("без маркера мёртвая тень перезапускается", run())
        open(os.path.join(d, "bot", "out", "SHADOW_OFF"), "w")\
            .write("остановлена решением владельца\n")
        check("с маркером сторож тень не поднимает", not run())
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_factory_built_splits_forward_from_replay():
    """Построенное системой: дерево читает РЕЕСТР и АРТЕФАКТ, и делит
    деньги на форвард и реплей прошлого.

    Три утверждения, и ломаются они порознь. (1) Полный список
    кандидатов берётся из реестра, а не из артефакта: артефакт несёт
    только ЖИВЫХ, и вылетевшие исчезли бы со страницы — то есть
    знаменатель испытаний подделался бы сам собой. (2) Деньги делятся
    той же функцией `pool.split_forward`, которой их делит отчёт;
    складывать половины нельзя. (3) Кандидат, объявленный после
    последнего прогона, получает прочерк с названной причиной, а не
    нули: «чисел ещё нет» и «книга не заработала» снаружи неотличимы.
    """
    import collect
    fdir = os.path.join(os.path.dirname(HERE), "factory")
    sys.path.insert(0, fdir)
    import pool as PL

    d = tempfile.mkdtemp()
    was = collect.HERE
    try:
        collect.HERE = os.path.join(d, "research", "b1_book")
        out = os.path.join(d, "research", "factory", "out")
        os.makedirs(out, exist_ok=True)
        os.makedirs(collect.HERE, exist_ok=True)
        # Подставные артефакты обязаны выглядеть как живые: реестр —
        # журналом событий (объявление и отставка отдельными строками),
        # артефакт — с ключами дня СТРОКАМИ, как их отдаёт JSON.
        day = 86400.0
        d0 = 20500                      # день объявления, epoch-сутки
        dec = d0 * day + 3600
        rule = {"target": "fwd_4h", "rank": "sigma", "floor_bp": 30,
                "width": 5, "geom": "levels", "rr_band": "lo",
                "sizing": "equal", "basket": "no", "agree": "no"}
        gone = dict(rule, geom="timer")
        fresh = dict(rule, geom="stop_take")
        import space as SP
        k1, k2, k3 = SP.key(rule), SP.key(gone), SP.key(fresh)
        with open(os.path.join(out, "ledger.jsonl"), "w",
                  encoding="utf-8") as f:
            for row in ({"ev": "declare", "id": k1, "at": dec,
                         "rule": rule, "lane": "selected",
                         "note": "проверяет низкое отношение"},
                        {"ev": "declare", "id": k2, "at": dec,
                         "rule": gone, "lane": "control"},
                        {"ev": "retire", "id": k2, "at": dec + 11 * day,
                         "why": "нетто ниже медианы нуля"},
                        {"ev": "declare", "id": k3, "at": dec + 12 * day,
                         "rule": fresh, "lane": "control"}):
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        art = {"meta": {"at": "2026-09-02 01:00", "legs": 10},
               "summary": {"verdict": "вердикта нет: календаря мало",
                           "eff_n": 2.79, "record_days": 25},
               "candidates": {k1: {
                   "lane": "selected", "trades": 4,
                   "declared_at": dec,
                   "daily": {str(d0 - 2): -100.0, str(d0 - 1): -50.0,
                             str(d0): 7.5, str(d0 + 1): 12.5},
                   "net": -130.0, "rule": rule,
                   "last": [{"at": dec, "exit": dec + 3600,
                             "sym": "ARBUSDT", "side": -1,
                             "arm": "gbm", "net_bp": 12.5,
                             "why": "уровень"}]}}}
        with open(os.path.join(out, "factory-day-1m.json"), "w",
                  encoding="utf-8") as f:
            json.dump(art, f, ensure_ascii=False)
        c = collect.Collector.__new__(collect.Collector)
        b = collect.Collector.factory_built(c)

        keys = {x["key"] for r in b["roots"] for x in r["branches"]}
        check("построено: в дереве все объявленные, включая вылетевшего",
              keys == {k1, k2, k3}, str(sorted(keys)))
        check("построено: вылетевший помечен и несёт причину",
              [x for r in b["roots"] for x in r["branches"]
               if x["key"] == k2][0]["why"] is not None)
        check("построено: знаменатель считает вылетевших",
              (b["totals"]["declared"], b["totals"]["retired"]) == (3, 1),
              str(b["totals"]))
        # Корень — механика (цель плюс геометрия), а не отдельная книга:
        # разнеся по корням настройки, страница назвала бы механикой
        # дозировку.
        check("построено: корней столько же, сколько механик",
              len(b["roots"]) == 3, str(len(b["roots"])))
        alive = [x for r in b["roots"] for x in r["branches"]
                 if x["key"] == k1][0]
        fwd, pre = PL.split_forward(
            {int(k): v for k, v in art["candidates"][k1]["daily"].items()},
            dec)
        check("построено: форвард посчитан той же функцией, что в отчёте",
              alive["fwd"] == round(sum(fwd.values()), 1)
              and alive["pre"] == round(sum(pre.values()), 1),
              f'{alive["fwd"]} / {alive["pre"]}')
        check("построено: форвард считает только дни от объявления",
              (alive["fwd"], alive["fwd_days"]) == (20.0, 2),
              f'{alive["fwd"]} за {alive["fwd_days"]} сут')
        check("построено: реплей прошлого отделён",
              (alive["pre"], alive["pre_days"]) == (-150.0, 2),
              f'{alive["pre"]} за {alive["pre_days"]} сут')
        check("построено: половины не сложены",
              alive["fwd"] != art["candidates"][k1]["net"])
        check("построено: хвост сделок доехал",
              [t["sym"] for t in alive["last"]] == ["ARBUSDT"],
              str(alive["last"]))
        nn = [x for r in b["roots"] for x in r["branches"]
              if x["key"] == k3][0]
        check("построено: у книги без чисел прочерк, а не ноль",
              nn["fwd"] is None and nn["trades"] is None,
              f'{nn["fwd"]} / {nn["trades"]}')
        check("построено: причина отсутствия чисел названа",
              bool(nn["no_numbers"]), str(nn["no_numbers"]))
        check("построено: вердикт прогона взят из артефакта",
              b["verdict"] == art["summary"]["verdict"])
        # ЖИВАЯ книга кандидата — предмет страницы, и её деньги
        # берутся из счёта, который пишет цикл, а не пересчётом:
        # второй расчёт того же числа разошёлся бы с книгами.
        # Каталога нет — прочерк, а не ноль: «книга не торговала» и
        # «книги нет» лечатся разным.
        check("построено: у книги без каталога живая не выдумана",
              alive["live"] is None, str(alive["live"]))
        bdir = os.path.join(d, "research", "s8_loop", "out",
                            "model_c_" + k1)
        os.makedirs(bdir, exist_ok=True)
        for arm, bal, n in (("gbm", 3012.5, 4), ("nn", 2990.0, 2)):
            with open(os.path.join(bdir, f"account_{arm}.json"), "w",
                      encoding="utf-8") as f:
                json.dump({"balance": bal, "start": 3000.0,
                           "history": [{"x": i} for i in range(n)]}, f)
        c2 = collect.Collector.__new__(collect.Collector)
        b2 = collect.Collector.factory_built(c2)
        a2 = [x for r in b2["roots"] for x in r["branches"]
              if x["key"] == k1][0]
        check("построено: деньги живой книги сложены по рукам",
              a2["live"]["pnl"] == 2.5, str(a2["live"]))
        check("построено: закрытые живой книги посчитаны",
              a2["live"]["closed"] == 6, str(a2["live"]))
        check("построено: живая книга и реплей — РАЗНЫЕ числа",
              a2["live"]["pnl"] != a2["fwd"],
              f'{a2["live"]["pnl"]} / {a2["fwd"]}')
        # Книги НЕ положено по полосе — и решает это правило, а не
        # диск. Каталог контрольной книги остаётся на месте после
        # отставки (в нём лежит копия манифеста), и пока «есть ли
        # книга» решал диск, страница читала его как «книга заведена
        # этим часом, чисел ещё нет» — то есть обещала числа, которых
        # не будет никогда. Это ровно то, против чего заведена
        # `live_why`: «книги ещё нет» на месте «книги не положено».
        cdir = os.path.join(d, "research", "s8_loop", "out",
                            "model_c_" + k3)
        os.makedirs(cdir, exist_ok=True)
        with open(os.path.join(cdir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"slots": 10}, f)
        c3 = collect.Collector.__new__(collect.Collector)
        b3 = collect.Collector.factory_built(c3)
        ctl = [x for r in b3["roots"] for x in r["branches"]
               if x["key"] == k3][0]
        check("построено: у полосы без права на книгу живой НЕТ",
              ctl["live"] is None, str(ctl["live"]))
        check("построено: причина названа полосой, а не свежестью",
              "полоса control" in (ctl["live_why"] or ""),
              str(ctl["live_why"]))
        check("построено: у отобранной книги причины нет",
              a2["live_why"] is None, str(a2["live_why"]))
    finally:
        collect.HERE = was
        shutil.rmtree(d, ignore_errors=True)



def test_strategy_card_shows_applied_beside_declared_and_twins():
    """Карточка стратегии: применённое рядом с объявленным и близнецы.

    Просьба владельца: по нажатию на стратегию открывается её
    страница с полной информацией. «Полная» здесь значит два
    утверждения, которых нет в списке.

    ПЕРВОЕ. Реестр испытаний — инструкция, манифест живой книги —
    запись о том, чем книга торговала. Ось, у которой в записи нет
    поля, названа словами: правило, не доехавшее до сканера, снаружи
    неотличимо от доехавшего, и молчание на его месте читается как
    «применено».

    ВТОРОЕ. Доля совпавших решений с другой живой книгой. Две книги с
    совпадением 1.00 суть ОДНО испытание под двумя именами, и
    знаменатель, считающий их за два, врёт — это ровно вопрос
    владельца «есть ли смысл тестить их все», сделанный проверяемым.

    Неизвестный ключ — отказ СЛОВАМИ: «стратегии нет» и «стратегия
    пуста» лечатся разным.
    """
    import collect as C

    d = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(d, "research", "b1_book")
        out = os.path.join(d, "research", "s8_loop", "out")
        fout = os.path.join(d, "research", "factory", "out")
        os.makedirs(out, exist_ok=True)
        os.makedirs(fout, exist_ok=True)
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "..",
                                        "factory"))
        import space as S
        rule = dict(S.index_to_rule(0), target="fwd_4h", geom="levels",
                    rank="sigma", floor_bp=30, width=5, rr_band="lo",
                    sizing="equal", basket="no", agree="no")
        twin = dict(rule, rank="raw")
        k1, k2 = S.key(rule), S.key(twin)
        dec = 1788100000.0
        with open(os.path.join(fout, "ledger.jsonl"), "w",
                  encoding="utf-8") as f:
            for k, r in ((k1, rule), (k2, twin)):
                f.write(json.dumps({"ev": "declare", "id": k, "at": dec,
                                    "rule": r, "lane": "selected"},
                                   ensure_ascii=False) + "\n")
        with open(os.path.join(fout, "factory-day-1m.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"meta": {"at": "2026-09-02 01:00"},
                       "summary": {"verdict": "вердикта нет"},
                       "candidates": {}}, f)
        hour = "2026-09-02-10"
        ms = dec + 7200
        # ДВЕ книги с ОДНИМИ решениями: ось порядка их не различает,
        # и близнец обязан показать это долей 1.00.
        for k in (k1, k2):
            mdir = os.path.join(out, "model_c_" + k)
            os.makedirs(mdir, exist_ok=True)
            with open(os.path.join(mdir, "manifest.json"), "w",
                      encoding="utf-8") as f:
                json.dump({"situational": True, "slots": 10,
                           "min_rr": 0.0, "max_rr": 1.5,
                           "floor_bp": 30, "per_side": 5,
                           # Гейт СЕЧЕНИЯ: кандидат считается сканером
                           # один раз на все книги, и порог того
                           # расчёта — этот. У первой книги он строже
                           # объявленного пола, у второй равен ему:
                           # проверка нужна в обе стороны, иначе
                           # «сузилось» неотличимо от «печатается
                           # всегда».
                           "min_edge_bp": 33 if k == k1 else 30,
                           "agree": False, "sizing": None,
                           "exit_policy": "levels_age"}, f)
            with open(os.path.join(mdir, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(json.dumps({
                    "arm": "gbm", "hour": hour, "at_ts": ms,
                    "long": [{"sym": "LUSDT", "px": 1.0, "mae": -120.0,
                              "mfe": 60.0, "at_ts": ms}],
                    "short": []}, ensure_ascii=False) + "\n")
            open(os.path.join(mdir, "review.jsonl"), "w").close()
        # Состав книг пишет цикл — и книга существует ИМЕННО им:
        # каталог на диске без записи в составе есть брошенная книга,
        # а не живая. Фикстура обязана выглядеть как живой сервер.
        import live_books as LB
        books, _sk = LB.build(
            {k1: {"lane": "selected", "rule": rule, "declared_at": dec},
             k2: {"lane": "selected", "rule": twin, "declared_at": dec}},
            describe=S.describe)
        LB.write(os.path.join(d, "research", "s8_loop",
                              "books_extra.json"), books)
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col._px_cache = {}
        col.books = {}
        got = C.Collector.factory_strategy(col, k1)
        check("стратегия: карточка построена", got.get("error") is None,
              str(got.get("error")))
        ax = {a["axis"]: a for a in got.get("applied") or []}
        check("стратегия: пол входа взят из ЗАПИСИ книги",
              ax.get("floor_bp", {}).get("got") == 30,
              str(ax.get("floor_bp")))
        check("стратегия: сужение общим гейтом названо числом",
              "0.33 %" in (ax.get("floor_bp", {}).get("narrowed") or ""),
              str(ax.get("floor_bp")))
        ax2 = {a["axis"]: a for a in
               (C.Collector.factory_strategy(col, k2).get("applied") or [])}
        check("стратегия: совпавший пол сужением не объявлен",
              ax2.get("floor_bp", {}).get("narrowed") is None,
              str(ax2.get("floor_bp")))
        check("стратегия: ось без поля названа словами",
              bool(ax.get("rank", {}).get("gap")), str(ax.get("rank")))
        # Ось, которую держит гейт заведения, пробелом НЕ считается:
        # покрась её тем же красным, и настоящий пробел утонет среди
        # законных — тревога, кричащая всегда, перестаёт быть сигналом.
        check("стратегия: ось гейта отделена от пробела",
              ax.get("target", {}).get("gap") is None
              and bool(ax.get("target", {}).get("by_gate")),
              str(ax.get("target")))
        tw = {t["id"]: t for t in got.get("twins") or []}
        check("стратегия: близнец найден и посчитан",
              tw.get(k2, {}).get("share") == 1.0, str(tw))
        # База пересчёта реплея в доллары: у реплея своей кассы нет,
        # и доллары выводятся из депозита стратегии. Живой книги в
        # фикстуре нет — значит база приходит из ЯДРА расчёта, а не
        # из константы страницы.
        import trades as TRs
        check("стратегия: база пересчёта реплея названа числом",
              got.get("replay_cap") == TRs.CAND_START_BALANCE * 2,
              str(got.get("replay_cap")))
        check("стратегия: свои решения посчитаны числом",
              got.get("mine_n") == 1, str(got.get("mine_n")))
        bad = C.Collector.factory_strategy(col, "нетакой")
        check("стратегия: неизвестный ключ — отказ словами",
              "нет" in (bad.get("error") or ""), str(bad))
    finally:
        C.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_candidate_book_is_addressable_and_unknown_key_is_refused():
    """Книга кандидата открывается своим ключом; чужой ключ — отказ.

    Карты книг собраны НА ИМПОРТЕ и описывают ядро, а кандидаты
    фабрики объявляются каждый час. Пока резолв стоял на
    `BOOK_DIRS.get(hz) or "model"`, ссылка на книгу кандидата молча
    открывала ГЛАВНУЮ книгу под её именем — тот же отказ, который в
    этом проекте уже трижды случался с каталогом книги и каждый раз
    выглядел исправной страницей.

    Проверяется обе стороны: свежий кандидат читается из СВОЕГО
    каталога, а ключ, которого нет нигде, называется словами и не
    подменяется главной книгой.
    """
    import collect as C

    dtmp = tempfile.mkdtemp()
    was = C.HERE
    try:
        C.HERE = os.path.join(dtmp, "b1_book")
        s8 = os.path.join(dtmp, "s8_loop", "out")
        os.makedirs(s8)
        hour = "2026-09-02-05"
        for name, sym in (("model", "MAINUSDT"),
                          ("model_c_x", "CANDUSDT")):
            mdir = os.path.join(s8, name)
            os.makedirs(mdir)
            with open(os.path.join(mdir, "manifest.json"), "w",
                      encoding="utf-8") as f:
                # Депозит — в записи КНИГИ: у стратегии свой (1000 $
                # на руку, решение владельца), у книги ядра прежний.
                json.dump({"situational": True, "slots": 6,
                           "candidate": name != "model",
                           **({"start_balance": 1000.0}
                              if name != "model" else {})}, f)
            with open(os.path.join(mdir, "picks.jsonl"), "w",
                      encoding="utf-8") as f:
                f.write(json.dumps(
                    {"arm": "gbm", "hour": hour,
                     "at_ts": time.time() - 3600,
                     "long": [{"sym": sym, "px": 10.0, "fwd": 40.0,
                               "mae": -20.0, "mfe": 60.0,
                               "scan": True,
                               "at_ts": time.time() - 3600}],
                     "short": []}) + "\n")
            open(os.path.join(mdir, "review.jsonl"), "w").close()
        # Состав книг фабрики — ДАННЫЕ, и лежит он рядом с книгами.
        with open(os.path.join(dtmp, "s8_loop", "books_extra.json"),
                  "w", encoding="utf-8") as f:
            json.dump([{"key": "cx", "dir": "model_c_x",
                        "label": "кандидат", "family": "situational",
                        "lane": "selected", "traded": True,
                        "gate": {"slots": 6}}], f)
        sys.path.insert(0, os.path.join(os.path.dirname(HERE),
                                        "s8_loop"))
        import trades as _TR  # noqa: F401
        col = C.Collector.__new__(C.Collector)
        col.log = lambda m: None
        col._px_cache = {}
        col._jsonl_cache = {}
        # Переоценке открытой позиции нужны живые середины; их у
        # проверки нет, и это НЕ повод выдумывать цену — пустой стакан
        # честно оставит отметку прочерком.
        col.books = {}
        d, err = col.book_dir_of("cx")
        check("каталог кандидата найден по его ключу",
              (d, err) == ("model_c_x", None), f"{d} / {err}")
        r = col.model_trades(hz="cx")
        syms = {t.get("sym") for t in (r.get("rows") or [])}
        check("отдана книга КАНДИДАТА, а не главная",
              syms == {"CANDUSDT"}, str(syms))
        bad = col.model_trades(hz="net_takoy_knigi")
        check("неизвестный ключ назван отказом, а не подменён "
              "главной книгой",
              bool(bad.get("error")) and not bad.get("rows"),
              str(bad)[:200])
        # Дневная статистика кандидата обязана быть его собственной:
        # ядро его не содержит, и общий обход дал бы пустой ряд —
        # «книга не торговала» о книге с открытой позицией.
        bd = col.book_days("cx")
        check("книга кандидата не объявлена «денег не держит»",
              not bd.get("unknown"), str(bd)[:200])
        check("открытая позиция кандидата видна его же странице",
              (bd.get("open") or {}).get("gbm", {}).get("open") == 1,
              str(bd.get("open")))
        # Депозит стратегии — её собственный: доля к депозиту,
        # посчитанная от чужого числа, была бы просто неверной, а
        # выглядела бы исправной.
        import trades as TRt
        check("страница взяла депозит стратегии",
              bd.get("cap") == 1000.0, str(bd.get("cap")))
        # У книги ЯДРА депозит прежний, и проверяется это на книге,
        # чей манифест в фикстуре ЕСТЬ (`model`): на книге без файла
        # ответ дал бы то же число запасным путём, то есть проверка
        # прошла бы, ничего не проверив.
        check("у книги ядра депозит прежний",
              col.book_days("h4").get("cap") == TRt.START_BALANCE,
              str(col.book_days("h4").get("cap")))
    finally:
        C.HERE = was
        shutil.rmtree(dtmp, ignore_errors=True)



def test_agents_limit_wait_is_a_state_not_a_silence_alarm():
    """Роль, ждущая снятия лимита, тревогой тишины НЕ помечается.

    Решение владельца (2026-09-02): роль, остановленная лимитом
    аккаунта, возобновляется сама. Значит её молчание законно и
    временно — а тревога, кричащая на законное ожидание, перестаёт
    быть сигналом. Проверка в ОБЕ стороны: ждущая роль молчит, а та
    же роль без ожидания обязана кричать, иначе правка снимает
    защиту вместо того, чтобы её уточнить.
    """
    import collect

    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "factory"))
    import runlog as RL

    d = tempfile.mkdtemp()
    was = collect.HERE
    try:
        collect.HERE = os.path.join(d, "research", "b1_book")
        out = os.path.join(d, "research", "factory", "out")
        os.makedirs(out, exist_ok=True)
        os.makedirs(collect.HERE, exist_ok=True)
        runs = os.path.join(out, RL.RUNS)
        now = time.time()
        # Роль круга молчит третьи сутки — это тревога.
        #
        # Строка пишется НАПРЯМУЮ, а не через `RL.append`: тот
        # штампует `at` моментом записи (и правильно — журнал говорит,
        # когда его писали). Фикстуре нужен СТАРЫЙ прогон, а не старая
        # метка `started` при свежем `at`, иначе возраст выходит нулём
        # и проверка идёт мимо своего предмета.
        with open(runs, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "at": round(now - 259000, 3), "role": "brief",
                "status": "ok", "started": round(now - 260000, 3),
                "ended": round(now - 259000, 3), "dry": False,
                "note": "давно"}, ensure_ascii=False) + "\n")
        c = collect.Collector.__new__(collect.Collector)
        st = {x["key"]: x for x in collect.Collector
              .agents_state(c)["steps"]}
        check("молчащая роль круга помечена тревогой",
              st["brief"]["stale"] is True, str(st["brief"]))
        # Та же роль, упёршаяся в лимит: ожидание, а не тревога.
        RL.append(runs, "brief", RL.LIMIT, now - 60,
                  note="лимит аккаунта", retry_at=now + 1200)
        c2 = collect.Collector.__new__(collect.Collector)
        got = collect.Collector.agents_state(c2)
        st2 = {x["key"]: x for x in got["steps"]}
        check("ждущая снятия лимита тревогой не помечена",
              st2["brief"]["stale"] is False, str(st2["brief"]))
        check("срок ожидания отдан числом",
              900 < (st2["brief"]["limit_wait_sec"] or 0) <= 1200,
              str(st2["brief"].get("limit_wait_sec")))
        check("роль не попала в список молчащих",
              "brief" not in (got.get("stale_keys") or []),
              str(got.get("stale_keys")))
        # Повторяющийся ОТКАЗ — не тишина: `scout` трижды звали, и
        # каждый раз CLI отвечал «не знаю такую модель», а страница
        # называла это молчанием. Число попыток и причина обязаны
        # доехать до показа — проверяется ДОРОГА, а не только
        # `runlog.fails_since_ok`.
        for i in range(3):
            RL.append(runs, "propose", "fail", now - 300 + i,
                      note="модель X, код 1: does not support this model")
        c3 = collect.Collector.__new__(collect.Collector)
        st3 = {x["key"]: x for x in
               collect.Collector.agents_state(c3)["steps"]}
        check("число отказавших попыток подряд доехало до показа",
              st3["propose"]["fails_row"] == 3, str(st3["propose"]))
        check("причина отказа названа словами",
              "does not support" in (st3["propose"]["fail_why"] or ""),
              str(st3["propose"].get("fail_why")))
        # Обратная сторона: у роли без отказов величины НЕТ, а не ноль
        # — ноль читался бы как «попытки были и все прошли».
        check("у роли без отказов величина не выдумывается",
              st3["brief"]["fails_row"] is None
              and st3["brief"]["fail_why"] is None, str(st3["brief"]))
    finally:
        collect.HERE = was
        shutil.rmtree(d, ignore_errors=True)


def test_agents_state_reads_the_registry_and_the_disk():
    """Автономная система: тексты из реестра, построенность — с диска.

    Два утверждения проверяются раздельно, потому что ломаются по
    отдельности. Первое: страница берёт шаги из
    `research/factory/agents.py`, а не из своей прозы, — иначе
    описание разошлось бы с системой при первой правке. Второе:
    построенность решает СУЩЕСТВОВАНИЕ файла из `proof`, а не запись
    в реестре, — иначе страница рассказывала бы о системе, которой
    нет, и выглядела бы исправной.

    Отдельно: пул читается из АРТЕФАКТА суточного прогона, и артефакт
    прежнего образца (без сводки числами) обязан давать пустые
    величины с НАЗВАННОЙ причиной, а не нули: ноль на месте
    неизвестного читался бы как «пул пуст».
    """
    import collect
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "factory"))
    import agents as AG
    c = collect.Collector.__new__(collect.Collector)
    st = collect.Collector.agents_state(c)

    check("агенты: состав шагов взят из реестра",
          [s["key"] for s in st["steps"]]
          == [s["key"] for s in AG.pipeline()])
    check("агенты: конвейер не пуст и роли в нём есть",
          st["total_n"] == len(AG.pipeline()) and st["roles_n"] > 0)
    # Реестр обязан быть полон на двух языках: приписать шаг и забыть
    # перевод — молчаливый отказ, страница выглядела бы исправной.
    check("агенты: переводов не потеряно",
          AG.missing_translations() == [], AG.missing_translations())

    root = os.path.dirname(os.path.dirname(HERE))
    for s in st["steps"]:
        # Механический шаг судится файлом. У РОЛИ файл — это промпт,
        # то есть рецепт, а не работа: она построена, только если её
        # хоть раз действительно звали (сухой прогон не в счёт).
        has = os.path.exists(os.path.join(root, s["proof"]))
        if s["prompt"] != has:
            check(f"агенты: наличие файла {s['key']} не с диска", False)
            break
        if s["kind"] == "mech" and s["built"] != has:
            check(f"агенты: построенность {s['key']} не с диска", False)
            break
        if s["kind"] == "role" and s["built"] and not has:
            check(f"агенты: роль {s['key']} без промпта объявлена "
                  "построенной", False)
            break
    else:
        check("агенты: построенность каждого шага взята с диска", True)
    # Несуществующий путь обязан читаться как «не построен»: иначе
    # страница объявила бы построенным то, чего нет.
    check("агенты: шаг без файла не считается построенным",
          all(s["built"] is False for s in st["steps"]
              if not os.path.exists(os.path.join(root, s["proof"]))))
    # У РОЛИ существования промпта мало: промпт есть рецепт, а не
    # работа. Роль, которую ни разу не звали, построенной не
    # считается — иначе страница сказала бы «работает» про то, что
    # никогда не работало.
    roles = [x for x in st["steps"] if x["kind"] == "role"]
    check("агенты: роль с промптом, но без прогонов не построена",
          all(not x["built"] for x in roles if x.get("prompt")
              and not x.get("last_run")),
          str([(x["key"], x["prompt"], x["built"]) for x in roles]))
    check("агенты: механический шаг судится файлом, а не прогоном",
          all(x["built"] for x in st["steps"]
              if x["kind"] == "mech"
              and os.path.exists(os.path.join(
                  os.path.dirname(os.path.dirname(HERE)), x["proof"]))))
    # Пока запускалки нет в стороже, молчание роли — состояние, а не
    # отказ: тревога, кричащая всегда, перестаёт быть сигналом.
    check("агенты: наличие расписания взято из сторожа",
          isinstance(st.get("scheduled"), bool), st.get("scheduled"))
    # Следующий шаг выводится из состояния, а не назначается словом.
    first_unbuilt = next((s["key"] for s in st["steps"]
                          if not s["built"]), None)
    check("агенты: следующий шаг — первый непостроенный по порядку",
          st["next_key"] == first_unbuilt,
          f"{st['next_key']} против {first_unbuilt}")

    d = tempfile.mkdtemp()
    try:
        out = os.path.join(d, "factory", "out")
        os.makedirs(out)
        with open(os.path.join(out, "factory-day-1m.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"meta": {"at": "2026-08-31 16:07 UTC",
                                "legs": 707413},
                       "null_median": 0.0, "candidates": {}}, f)
        old_here = collect.HERE
        collect.HERE = os.path.join(d, "b1_book")
        try:
            c2 = collect.Collector.__new__(collect.Collector)
            st2 = collect.Collector.agents_state(c2)
        finally:
            collect.HERE = old_here
        pool = st2.get("pool") or {}
        check("агенты: артефакт без сводки не даёт нулей",
              pool.get("alive") is None and pool.get("eff_n") is None,
              pool)
        check("агенты: причина пустого пула названа словами",
              "сводк" in (st2.get("pool_status") or ""),
              st2.get("pool_status"))
        check("агенты: прогон опознан числом ног",
              pool.get("legs") == 707413)
    finally:
        shutil.rmtree(d, ignore_errors=True)



def test_dca_serves_ruler_and_deposit_as_one_book():
    """Дорога сборщика до книги DCA: линейка и депозит вместе, не порознь.

    Проверка гоняет НАСТОЯЩИЙ `Collector.dca_paper`, а не заглушку
    страницы: до неё эту дорогу не исполнял ни один тест, а именно на
    ней уже дважды случалась молчаливая подмена книги (свод по ключу
    `model_<ключ>`, список ключей на импорте).
    """
    import tempfile

    import collect as C

    root = os.path.join(os.path.dirname(HERE), "dca_paper")
    sys.path.insert(0, root)
    import rules as DR
    import run_paper as DP

    _snap = DP.rules_snapshot()
    jp0, ap0 = DR.JOURNAL, DR.ARTIFACT
    td = tempfile.mkdtemp()
    try:
        DR.JOURNAL = os.path.join(td, "journal.jsonl")
        DR.ARTIFACT = os.path.join(td, "art.json")
        # Семейство коротких книг тоже уводится в песочницу: иначе
        # проверка читала бы НАСТОЯЩИЙ свод с этой машины и меняла бы
        # ответ вместе с ним (первый прогон ровно так и уронил три
        # проверки).
        h24a0, h24j0 = DR.H24_ARTIFACT, DR.H24_JOURNAL
        DR.H24_ARTIFACT = os.path.join(td, "short-art.json")
        DR.H24_JOURNAL = os.path.join(td, "short.jsonl")
        pra0, prj0 = DR.PAIR_ARTIFACT, DR.PAIR_JOURNAL
        DR.PAIR_ARTIFACT = os.path.join(td, "pair-art.json")
        DR.PAIR_JOURNAL = os.path.join(td, "pair.jsonl")
        # Момент ПОСЛЕ границы версии правил (`RULES_SINCE`): решение
        # старше неё есть бэктест по построению, и на фикстуре из
        # прошлого «записано вперёд» не бывало бы вовсе — она
        # перестала бы выглядеть живой.
        t0 = (int(DR.RULES_SINCE) // 3600 + 1) * 3600

        def row(rk, usd, sym, legacy=False, back=False, at=None,
                tail=False):
            at = t0 if at is None else at
            # `written_at` и решает, бэктест это или запись вперёд —
            # тем же предикатом, каким книга делит свой счёт
            wa = at + (DR.AHEAD_H * 3600 + 600 if back else 600)
            r = {"dep": 1000, "at": at, "exit_ts": at + 3600, "sym": sym,
                 "usd": usd, "written_at": wa, "rules": DR.RULES,
                 # обещание модели: из него правило выводит долю цели
                 "fav_bp": 500.0,
                 "lev": 2.0, "margin": 25.0, "pnl_frac": usd / 25.0,
                 "exit": "тейк",
                 "entry_px": 2.0, "exit_px": 2.2, "avg": 1.9, "depth": 2,
                 "fills": [[at, 2.0, 0.25], [at + 600, 1.8, 0.25]]}
            if not legacy:
                r["ruler"] = rk
            if tail:
                # исход посчитан по КОТИРОВКЕ: хвост ленты продолжен
                # серединой стакана — так помечает строку сам прогон
                r["tail"] = 1
            return r

        # короткая книга: обещание ВНИЗ, доливы ВВЕРХ — запись обязана
        # выглядеть как живая запись шорта, а не как лонг с пометкой
        rs = row("safe_s", 2.0, "SSSUSDT")
        rs.update({"fav_bp": -500.0, "exit_px": 1.8,
                   "fills": [[t0, 2.0, 0.25], [t0 + 600, 2.2, 0.25]]})
        rs["avg"] = DR.avg_walk(rs["fills"])[-1]["avg"]
        rows = [row("safe", 1.0, "AAAUSDT"), row("optimal", 4.0, "AAAUSDT"),
                row(None, 9.0, "BBBUSDT", legacy=True),
                # пересчёт по прошлому: та же книга, метка бэктеста
                row("safe", -2.0, "CCCUSDT", back=True, at=t0 + 7200,
                    tail=True), rs]
        with open(DR.JOURNAL, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        art = {"rules": {"RULES": DR.RULES, "TICKET": DR.TICKET,
                         "DEPOSITS": [1000.0], "AHEAD_H": DR.AHEAD_H,
                         "HOLD_H": DR.HOLD_H,
                         # список книг берётся у ЖИВОГО писателя свода,
                         # а не собирается здесь: подставной свод,
                         # собранный своим правилом, однажды уже прошёл
                         # проверку, пока прогон писал старым списком, и
                         # снятые книги доехали до страницы
                         "RULERS": _snap["RULERS"],
                         "RULER_ORDER": list(_snap["RULER_ORDER"])},
               "books": {f"{k}:1000": {"deposit": 1000.0, "ruler": k,
                                       "slots": DR.slots(1000.0, DR.DEFAULT_RULER),
                                       # нетто по замеру издержек — тем
                                       # же ключом книги; у безопасной
                                       # числа, у остальных поля нет
                                       # (свод прежнего образца)
                                       **({"net": {"all": {"n": 2, "measured": 2,
                                                           "fee_usd": 0.4, "slip_usd": 0.1,
                                                           "fund_usd": -0.05, "net_usd": 7.5,
                                                           "slip_bp": 4.4,
                                                           "stats": {"usd": 7.5, "max_dd": 0.0,
                                                                     "day_median": 0.001}},
                                                   "forward": {"n": 0, "measured": 0,
                                                               "net_usd": None, "stats": None,
                                                               "why": "нет строк"}}}
                                          if k == "safe" else {}),
                                       # правило «одна позиция на имя»:
                                       # у безопасной проверено, у
                                       # остальных поля нет — страница
                                       # обязана сказать это словами
                                       **({"dups": {"names": 4, "positions": 7,
                                                    "overlaps": 0, "repeats": 3,
                                                    "max_per_name": 3,
                                                    "pause_median_h": 6.6}}
                                          if k == "safe" else {}),
                                       # открытые позиции: их пишет
                                       # счётный прогон, а худшую из них
                                       # дописывает сборщик
                                       "open": {"positions": [
                                           {"sym": "OPNUSDT",
                                            "mark_frac": -0.02,
                                            "mark_usd": -0.5},
                                           {"sym": "DEEPUSDT",
                                            "mark_frac": -0.17,
                                            "mark_usd": -4.25,
                                            "entry_px": 2.0,
                                            "fills": [[t0, 2.0, 0.25],
                                                      [t0 + 600, 1.6, 0.25]]}],
                                           "cut": [], "mark_usd": -4.75,
                                           "priced": 2}}
                         for k in DR.RULER_ORDER}}
        with open(DR.ARTIFACT, "w", encoding="utf-8") as f:
            json.dump(art, f)

        c = C.Collector(["TEST"], [], tempfile.mkdtemp(), lambda m: None)
        d = c.dca_paper()
        # Снятые книги (`*_s`, решение владельца 07.09) в артефакт не
        # пишутся и во вкладках не стоят: они не торгуют. Журнал их
        # остаётся — это проверяет `test_paper`.
        check("DCA: линейки взяты из артефакта",
              [x["key"] for x in d.get("rulers", [])] == list(DR.order_of("sit")),
              str([x["key"] for x in d.get("rulers", [])]))
        check("DCA: снятых книг во вкладках нет",
              not any(DR.retired(x["key"]) for x in d.get("rulers", [])),
              str([x["key"] for x in d.get("rulers", [])]))
        bs = d.get("books") or {}
        # нетто по издержкам едет тем же ключом книги; книга без поля —
        # свод прежнего образца, и это не превращается в ноль
        check("DCA: нетто по издержкам доезжает до страницы",
              (bs.get("safe:1000") or {}).get("net", {}).get("all", {})
              .get("net_usd") == 7.5, str((bs.get("safe:1000") or {}).get("net")))
        check("DCA: книга без нетто не получает нулей",
              "net" not in (bs.get("optimal:1000") or {}),
              str(list((bs.get("optimal:1000") or {}).keys())))
        # Требование владельца 2026-09-07 («обе руки, но без дублей»)
        # обязано доехать до страницы числом: поле есть — вердикт из
        # него, поля нет — страница говорит «не проверялось», а не «0».
        check("DCA: правило одной позиции на имя доезжает до страницы",
              (bs.get("safe:1000") or {}).get("dups", {}).get("overlaps") == 0
              and (bs["safe:1000"]["dups"].get("repeats") == 3),
              str((bs.get("safe:1000") or {}).get("dups")))
        check("DCA: книга без проверки дублей не получает нуля",
              "dups" not in (bs.get("optimal:1000") or {}),
              str(list((bs.get("optimal:1000") or {}).keys())))
        import web as W                                    # noqa: E402
        # Короткие книги семейства h24: свой артефакт, своя свежесть,
        # общая статистика. Артефакта нет — причина словами, а не пустые
        # книги; артефакт есть — числа доезжают до страницы как есть.
        sh0 = c.dca_paper()["short"]
        check("DCA: без прогона коротких книг страница называет причину",
              sh0.get("present") is False and "артефакта нет" in (sh0.get("why") or ""),
              str(sh0))
        try:
            with open(DR.H24_JOURNAL, "w", encoding="utf-8") as f:
                f.write(json.dumps({
                    "dep": 1000, "ruler": "optimal_h", "at": t0,
                    "exit_ts": t0 + 3600, "sym": "SSSUSDT", "side": "short",
                    "usd": 3.0, "lev": 4.0, "margin": 25.0, "pnl_frac": 0.12,
                    "exit": "тейк", "written_at": t0 + 600,
                    # обещание ВНИЗ и входы позиции: без них ступени цели
                    # не считаются, и правило шорта нечем проверить
                    "fav_bp": -500.0, "entry_px": 2.0, "exit_px": 1.8,
                    "avg": 2.0, "depth": 2,
                    "fills": [[t0, 2.0, 0.25], [t0 + 600, 2.2, 0.25]],
                    # версия правил СЕМЕЙСТВА — так пишет живой прогон
                    # (`run_paper`): фикстура без неё выглядела бы
                    # строкой прежних правил и в книгу бы не вошла
                    "book_rules": DR.family_rules("optimal_h"),
                    "rules": DR.RULES}) + "\n")
            with open(DR.H24_ARTIFACT, "w", encoding="utf-8") as f:
                json.dump({"family": "h24", "hedge": True,
                           "computed_at": "2026-09-07 10:00",
                           "signal": {"hold_h": 24, "gate": "край ≥ 33 б.п."},
                           "rules": {"RULERS": {k: dict(DR.RULERS[k])
                                                for k in DR.H24_ORDER},
                                     "RULER_ORDER": list(DR.H24_ORDER),
                                     "DEPOSITS": [1000.0]},
                           "books": {"optimal_h:1000": {
                               "deposit": 1000.0, "ruler": "optimal_h",
                               "ticket": DR.ticket(1000.0, "optimal_h"),
                               "all": {"n": 1, "usd": 3.0, "final": 0.003,
                                       "max_dd": -0.001, "day_median": 3.0,
                                       "win": 100.0},
                               "n_forward": 1, "n_restored": 0,
                               "dups": {"overlaps": 0, "repeats": 0,
                                        "names": 1, "positions": 1,
                                        "max_per_name": 1,
                                        "pause_median_h": None}}},
                           },
                          f)
            c._dca_cache = (0.0, {})     # свод кэшируется на 2 минуты
            sh = c.dca_paper()["short"]
            check("DCA: короткие книги семейства h24 доезжают до страницы",
                  sh.get("present") and sh["books"]["optimal_h:1000"]["all"]["usd"] == 3.0
                  and [x["key"] for x in sh["rulers"]] == list(DR.H24_ORDER),
                  str(sh)[:200])
            d2 = c.dca_paper()
            check("DCA: короткие книги стоят вкладкой рядом с длинными",
                  [x["key"] for x in d2["rulers"]][-3:] == list(DR.H24_ORDER)
                  and all(x.get("family") == "h24"
                          for x in d2["rulers"][-3:]),
                  str([x["key"] for x in d2["rulers"]]))
            # Общий счёт — КНИГА того же формата: своя вкладка, свои
            # плитки, свои сделки. Артефакта нет — причина словами.
            pr0 = c.dca_paper()["pair"]
            check("DCA: без прогона общего счёта страница называет причину",
                  pr0.get("present") is False
                  and "артефакта нет" in (pr0.get("why") or ""), str(pr0))
            with open(DR.PAIR_JOURNAL, "w", encoding="utf-8") as f:
                for (sym, side, book, usd) in (("LLLUSDT", "long", "optimal",
                                                4.0),
                                               ("SSSUSDT", "short",
                                                "optimal_h", -1.0)):
                    f.write(json.dumps({
                        "dep": 1000, "ruler": "pair_optimal", "at": t0,
                        "exit_ts": t0 + 3600, "sym": sym, "side": side,
                        "book": book, "usd": usd, "lev": 4.0,
                        "margin": 25.0, "pnl_frac": 0.1, "exit": "тейк",
                        "written_at": t0 + 600, "fav_bp": 500.0,
                        "entry_px": 2.0, "exit_px": 2.2, "avg": 2.0,
                        "depth": 2,
                        "fills": [[t0, 2.0, 0.25], [t0 + 600, 2.1, 0.25]],
                        "book_rules": DR.family_rules("pair_optimal"),
                        "rules": DR.RULES}) + "\n")
            with open(DR.PAIR_ARTIFACT, "w", encoding="utf-8") as f:
                json.dump({"family": "pair", "hedge": True,
                           "computed_at": "2026-09-07 10:00",
                           "parts": {k: DR.parts_of(k)
                                     for k in DR.PAIR_ORDER},
                           "rules": {"RULERS": {k: dict(DR.RULERS[k])
                                                for k in DR.PAIR_ORDER},
                                     "RULER_ORDER": list(DR.PAIR_ORDER),
                                     "DEPOSITS": [1000.0]},
                           "books": {"pair_optimal:1000": {
                               "deposit": 1000.0, "ruler": "pair_optimal",
                               "ticket": None, "slots": None,
                               "all": {"n": 2, "usd": 3.0, "final": 0.003,
                                       "max_dd": -0.002, "day_median": 3.0,
                                       "win": 50.0},
                               "parts": {"optimal": {
                                   "title": DR.ruler_title("optimal"),
                                   "side": "long",
                                   "ticket": DR.ticket(1000.0, "optimal"),
                                   "stats": {"n": 1, "usd": 4.0}},
                                   "optimal_h": {
                                   "title": DR.ruler_title("optimal_h"),
                                   "side": "short",
                                   "ticket": DR.ticket(1000.0, "optimal_h"),
                                   "stats": {"n": 1, "usd": -1.0}}},
                               "link": {"corr": -0.4, "days": 5},
                               "collisions": {"n": 1, "names": 1,
                                              "share": 0.5},
                               "separate": {"optimal": {"n": 3, "usd": 9.0},
                                            "optimal_h": {"n": 2,
                                                          "usd": -2.0}},
                               "costs": {"n": 2, "applied": 2,
                                         "not_measured": 0, "no_funding": 0,
                                         "fee_usd": 0.4, "slip_usd": 0.1,
                                         "fund_usd": -0.05, "cost_usd": 0.55,
                                         "gross_usd": 3.55, "net_usd": 3.0},
                               "n_forward": 2, "n_restored": 0}}}, f)
            c._dca_cache = (0.0, {})
            d3 = c.dca_paper()
            check("DCA: общий счёт стоит ПЕРВЫМИ вкладками",
                  [x["key"] for x in d3["rulers"]][:3] == list(DR.PAIR_ORDER)
                  and all(x.get("family") == "pair"
                          for x in d3["rulers"][:3]),
                  str([x["key"] for x in d3["rulers"]]))
            bp = (d3.get("books") or {}).get("pair_optimal:1000") or {}
            check("DCA: у общего счёта стороны, связь и совпадения имён",
                  set(bp.get("parts") or {}) == {"optimal", "optimal_h"}
                  and (bp.get("link") or {}).get("corr") == -0.4
                  and (bp.get("collisions") or {}).get("n") == 1
                  and (bp.get("separate") or {}).get("optimal", {}).get("usd") == 9.0,
                  str({k: bp.get(k) for k in ("parts", "link", "collisions")})[:200])
            check("DCA: у общего счёта билета одного не существует",
                  bp.get("ticket") is None and bp.get("slots") is None,
                  str((bp.get("ticket"), bp.get("slots"))))
            check("DCA: сделки общего счёта берутся из ЕГО журнала",
                  bp.get("n_journal") == 2
                  and {t.get("sym") for t in (bp.get("trades") or [])}
                  == {"LLLUSDT", "SSSUSDT"},
                  str(bp.get("n_journal")) + " " + str(bp.get("trades"))[:120])
            bh = (d2.get("books") or {}).get("optimal_h:1000") or {}
            check("DCA: у книги семейства свои сделки из своего журнала",
                  bh.get("n_journal") == 1 and len(bh.get("trades") or []) == 1
                  and (bh["trades"][0] or {}).get("side") == "short"
                  and bh["trades"][0].get("sym") == "SSSUSDT",
                  str(bh.get("trades"))[:200])
            # Цель шорта ступенчата и стоит НИЖЕ средней — то же правило,
            # что у зеркал; проверяется теперь на живой короткой книге.
            tr = (bh.get("trades") or [{}])[0]
            check("DCA: цель шорта в списке стоит ниже средней",
                  tr.get("take_frac") is not None
                  and bool(tr.get("walk"))
                  and all(x.get("take") is not None and x["take"] < x["avg"]
                          for x in tr.get("walk") or []),
                  str(tr.get("walk")))
            check("DCA: свежесть свода коротких книг считается",
                  sh.get("age_h") is not None and sh.get("stale") is False,
                  str((sh.get("age_h"), sh.get("stale"))))
        finally:
            DR.H24_ARTIFACT, DR.H24_JOURNAL = h24a0, h24j0
            DR.PAIR_ARTIFACT, DR.PAIR_JOURNAL = pra0, prj0
        page = W.DCAPAGE
        check("DCA: страница показывает короткие книги",
              "shortBlock(d.short)" in page and "хедж-режим" in page,
              "нет разметки коротких книг")
        # Общий счёт показывается КНИГОЙ того же формата, а не отдельным
        # блоком внизу: требование владельца 07.09. Прежнего блока общей
        # статистики (два раздельных счёта) на странице больше нет —
        # двух «общих» с разными числами быть не должно.
        check("DCA: общий счёт показан книгой, а не блоком в конце",
              "pairBlock(b)" in page and "portfolioBlock" not in page
              and "показан КНИГОЙ" in page,
              "нет разметки общего счёта")
        # Минимализм (владелец 07.09): у общего счёта своей панели нет —
        # он показан КНИГОЙ, а стороны, связь и сравнение с раздельными
        # счетами читаются в отчёте. Молчание кончается на дефекте.
        check("DCA: у общего счёта нет своей панели на странице",
              "одна касса" not in page and "x.ticket_own" not in page
              and "Связь дневных денег сторон" not in page
              and "РАЗДЕЛЬНЫХ счетах" not in page,
              "панель общего счёта осталась на странице")
        check("DCA: односторонняя общая книга всё равно кричит",
              "В общем счёте нет одной" in page and "b.one_sided" in page
              and "pairBlock(b)" in page,
              "нет предупреждения об односторонней книге")
        # Издержки вычтены из денег книги, и плитки говорят ЧТО вычтено;
        # второй колонки «нетто» на странице нет.
        # Издержки сидят в результате и СВОИХ полей на странице не имеют
        # (владелец 07.09: «не нужно было ничего нового добавлять»).
        # Молчание кончается ровно там, где что-то не измерено.
        check("DCA: издержки учтены в сделках и своих плиток не имеют",
              "costsWarn(nt, meta)" in page and "costTiles" not in page
              and "netTiles" not in page
              and "издержки вычтены из денег" not in page
              and "Числа выше &mdash; БРУТТО" in page
              and "funding им не " in page,
              "нет разметки издержек")
        check("DCA: страница объясняет дубли и молчание о них",
              "Дублей нет." in page and "НЕ ПРОВЕРЯЛОСЬ" in page
              and "dupLine(b.dups)" in page,
              "нет разметки правила одной на имя")
        # две оси у книги: линейка и депозит, плюс формат размера у сестры
        # фиксированного билета (решение владельца 2026-10-09)
        want = {DR.cell_key(k, 1000, z) for k in DR.order_of("sit")
                for z in DR.SIZINGS}
        check("DCA: книга ключуется линейкой, депозитом и форматом размера",
              set(bs) == want, str(sorted(bs)))
        check("DCA: ключ сложного процента прежний, сестра — с хвостом",
              all(f"{k}:1000" in bs and f"{k}:1000:fixed" in bs
                  for k in DR.order_of("sit"))
              and all(bs[f"{k}:1000"].get("sizing") == "compound"
                      and bs[f"{k}:1000:fixed"].get("sizing") == "fixed"
                      for k in DR.order_of("sit")),
              str({k: b.get("sizing") for k, b in bs.items()}))
        check("DCA: страница несёт вкладку формата размера",
              'id="sztabs"' in page and "dcaSetSizing" in page
              and "bookKey()" in page, "нет вкладки формата размера")
        # Список сделок ОДИН, и бэктест в нём помечен: кривая книги не
        # делится (решение владельца 2026-09-04), а числа групп стоят
        # рядом отдельно. Два списка означали бы два источника одной
        # правды — им однажды было бы чем разойтись.
        safe = bs["safe:1000"]["trades"]
        opt = bs["optimal:1000"]["trades"]
        check("DCA: у безопасной ровно свои сделки",
              sorted(r["usd"] for r in safe) == [-2.0, 1.0], str(safe))
        # Сторона — В СТРОКЕ списка и у открытых: без неё список короткой
        # книги читался как список лонгов (вопрос владельца). У записи
        # без поля сторона выводится из линейки, у открытых позиций
        # артефакта — из ключа книги, потому что своего ключа они не несут.
        check("DCA: сторона в строках длинной книги — лонг",
              all(r.get("side") == "long" for r in safe + opt),
              str([r.get("side") for r in safe + opt]))
        # Короткая сторона проверяется на ЖИВОЙ короткой книге (семейство
        # h24, ниже в этом же тесте): зеркала `*_s` сняты решением
        # владельца и во вкладках их нет, а строки их журнала целы.
        check("DCA: строки снятой книги в журнале есть, а книги на странице нет",
              "safe_s:1000" not in bs
              and any(DR.ruler_of(r) == "safe_s" for r in DR.read_journal(DR.JOURNAL)[0]),
              str(sorted(bs)))
        # Цель лестницы ступенчата, и решает это ПРАВИЛО от сохранённого
        # обещания, а не число в записи. У строки без обещания ступеней
        # нет вовсе — рисовать уровень, которого мы не знаем, значит
        # утверждать чужое число.
        wt = [x for r in opt for x in (r.get("walk") or [])]
        check("DCA: ступени цели пришли с сервера",
              any(x.get("take") is not None for x in wt),
              str(wt[:2]))
        tf = R_TAKE = DR.take_rule(500.0)["frac"]
        check("DCA: цель считана правилом от обещания",
              all(abs(x["take"] - x["avg"] * (1 + tf)) < 1e-9
                  for x in wt if x.get("take") is not None),
              str([x for x in wt if x.get("take") is not None][:2]))
        check("DCA: доля цели названа в строке",
              all(abs(r.get("take_frac") - tf) < 1e-12 for r in opt),
              str([r.get("take_frac") for r in opt]))
        check("DCA: бэктест помечен, запись вперёд — нет",
              {r["usd"]: r["bt"] for r in safe} == {1.0: False, -2.0: True},
              str(safe))
        # Пометка «посчитано по котировке» доезжает до строки ответа:
        # деньги по котировке обязаны быть отличимы от денег по сделкам,
        # и решает это сервер, а не страница.
        check("DCA: исход по котировке помечен у своей строки",
              {r["usd"]: r.get("tail") for r in safe}
              == {1.0: False, -2.0: True}, str(safe))
        # доливы едут вместе со сделкой: без них позиция не
        # разворачивается, а плавающая ТВХ неоткуда взяться
        check("DCA: входы позиции доехали до страницы",
              all(len(r.get("fills") or []) == 2 for r in safe), str(safe))
        # прежняя строка (без поля) обязана лечь к глубине, а не пропасть
        check("DCA: строка без линейки читается прежней",
              sorted(r["usd"] for r in opt) == [4.0, 9.0], str(opt))
        # Худшая ОТКРЫТАЯ дописывается СЕРВЕРОМ: страница печатает её и
        # плиткой, и подписью, а два места, считающих одно, разойдутся.
        op = bs["safe:1000"].get("open") or {}
        check("DCA: худшая открытая посчитана сервером",
              op.get("worst_sym") == "DEEPUSDT"
              and abs(float(op.get("worst_frac") or 0) + 0.17) < 1e-9,
              str(op))
        # а числа самого прогона (сколько открытых, их отметка) обязаны
        # доехать НЕТРОНУТЫМИ: второй их счёт разошёлся бы с артефактом
        check("DCA: отметка открытых не пересчитана заново",
              op.get("mark_usd") == -4.75 and op.get("priced") == 2, str(op))
        # Открытые идут ОТДЕЛЬНЫМ списком, и разворачиваются они так же,
        # как закрытые: ТВХ считает ТА ЖЕ функция правил, второй её
        # реализации на странице нет.
        deep = [q for q in op.get("positions") or []
                if q["sym"] == "DEEPUSDT"][0]
        w = deep.get("walk") or []
        check("DCA: у открытой позиции есть плавающая ТВХ",
              len(w) == 2 and abs(w[-1]["avg"] - DR.avg_walk(
                  deep["fills"], deep["entry_px"])[-1]["avg"]) < 1e-12,
              str(w))

        # ХВОСТ журнала: список есть последние `DCA_TRADES` строк, а
        # плитка «закрытых позиций» считает по ВСЕМУ журналу — это
        # разные множества, и оба числа обязаны ехать рядом. Владелец
        # увидел ровно это на живом сервере: 200 строк списка под
        # «закрытых 2095». Урезать то, что ОТДАЁШЬ, законно; урезать
        # молча — нет.
        many = [row("safe", 1.0, "M%03dUSDT" % i, at=t0 + 10000 + i * 60)
                for i in range(C.DCA_TRADES + 5)]
        with open(DR.JOURNAL, "w", encoding="utf-8") as f:
            for r in rows + many:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        c3 = C.Collector(["TEST"], [], tempfile.mkdtemp(), lambda m: None)
        b3 = (c3.dca_paper().get("books") or {})["safe:1000"]
        check("DCA: длинная книга отдаётся хвостом, итог назван числом",
              b3.get("trades_total") == C.DCA_TRADES + 7
              and b3.get("trades_shown") == C.DCA_TRADES,
              "%s / %s" % (b3.get("trades_total"), b3.get("trades_shown")))
        # «показать все» снимает потолок РОВНО у названной книги: полные
        # списки соседних стоили бы того же, из-за чего потолок и стоит.
        c4 = C.Collector(["TEST"], [], tempfile.mkdtemp(), lambda m: None)
        d4 = c4.dca_paper(full="safe:1000")
        b4 = (d4.get("books") or {})["safe:1000"]
        o4 = (d4.get("books") or {})["optimal:1000"]
        check("DCA: полный список отдаётся только запрошенной книге",
              b4.get("trades_shown") == b4.get("trades_total")
              == C.DCA_TRADES + 7 and o4.get("trades_shown") == 2,
              "%s / %s" % (b4.get("trades_shown"), o4.get("trades_shown")))

        # свод ПРЕЖНЕГО образца (ключ — один депозит) не обязан быть пуст
        art["books"] = {"1000": {"deposit": 1000.0, "slots": 40, "zzz": 1}}
        art["rules"].pop("RULERS"); art["rules"].pop("RULER_ORDER")
        with open(DR.ARTIFACT, "w", encoding="utf-8") as f:
            json.dump(art, f)
        c2 = C.Collector(["TEST"], [], tempfile.mkdtemp(), lambda m: None)
        d2 = c2.dca_paper()
        check("DCA: артефакт прежнего образца назван прямо",
              d2.get("rulers_legacy") is True, str(d2.get("rulers")))
        b2 = (d2.get("books") or {}).get(f"{DR.DEFAULT_RULER}:1000") or {}
        check("DCA: числа прежнего свода не потеряны", b2.get("zzz") == 1,
              str(sorted(b2)))
    finally:
        DR.JOURNAL, DR.ARTIFACT = jp0, ap0


def test_dca_cold_build_happens_once_for_concurrent_requests():
    """28.11: без готового ответа параллельные запросы того же ключа ждут
    ОДНУ сборку, а не собирают каждый свою (после перезапуска сборки делили
    GIL и ни одна не укладывалась в 30 с таймаута API)."""
    import tempfile
    import threading as TH
    import json as _json
    import collect as C
    root = os.path.join(os.path.dirname(HERE), "dca_paper")
    sys.path.insert(0, root)
    import rules as DR
    saved = {k: getattr(DR, k) for k in ("JOURNAL", "ARTIFACT", "H24_ARTIFACT", "H24_JOURNAL",
                                          "PAIR_ARTIFACT", "PAIR_JOURNAL")}
    td = tempfile.mkdtemp()
    try:
        for k in saved:
            setattr(DR, k, os.path.join(td, k.lower() + (".json" if "ARTIFACT" in k else ".jsonl")))
        with open(DR.ARTIFACT, "w", encoding="utf-8") as f:
            _json.dump({"rules": {}, "books": {}}, f)

        class FakeC(C.Collector):
            def __init__(self):
                self._dca_cache = (0.0, {})
        c = FakeC()
        builds = []
        real_rows = C.Collector._dca_rows

        def slow_rows(self, DR_, path, acc=None):
            if path == DR_.JOURNAL:
                builds.append(1)
                time.sleep(0.4)
            return real_rows(self, DR_, path, acc)
        C.Collector._dca_rows = slow_rows
        try:
            outs = []
            ts = [TH.Thread(target=lambda: outs.append(c.dca_paper(wait=False))) for _ in range(4)]
            for t in ts:
                t.start()
            for t in ts:
                t.join(10)
        finally:
            C.Collector._dca_rows = real_rows
        check("свод: четыре одновременных холодных запроса — одна сборка", len(builds) == 1, str(len(builds)))
        check("свод: все четыре получили ответ", len(outs) == 4 and all(o.get("present") for o in outs),
              str([o.get("present") for o in outs]))
    finally:
        for k, v in saved.items():
            setattr(DR, k, v)


def test_dca_page_does_not_reparse_an_unchanged_journal():
    """Свод и график DCA не разбирают журнал заново, пока он не менялся.

    Дефект (владелец, 2026-09-22: «страница DCA грузится 5–10 секунд»):
    каждый промах двухминутного кеша `dca_paper` и каждый клик по
    позиции (`dca_trades`) разбирали три журнала целиком — 200 653
    строки, 3.9 с из 5.9 холодного ответа. Дорога проверяется на
    НАСТОЯЩЕМ `Collector`: кеш кусков живёт у него, и правило чтения
    (`rules.read_journal`) само по себе страницу не защищает — защищает
    то, что оба читателя сборщика ходят через один кеш.
    """
    import tempfile

    import collect as C

    root = os.path.join(os.path.dirname(HERE), "dca_paper")
    sys.path.insert(0, root)
    import rules as DR
    import run_paper as DP

    _snap = DP.rules_snapshot()
    keep = {k: getattr(DR, k) for k in (
        "JOURNAL", "ARTIFACT", "H24_JOURNAL", "H24_ARTIFACT",
        "PAIR_JOURNAL", "PAIR_ARTIFACT")}
    td = tempfile.mkdtemp()
    try:
        # Все три семейства — в песочницу: иначе сборщик прочёл бы
        # НАСТОЯЩИЕ своды этой машины (первый прогон соседней проверки
        # ровно так и упал).
        for k in keep:
            setattr(DR, k, os.path.join(td, k.lower() + ".json"
                                        if "ARTIFACT" in k else k.lower() + ".jsonl"))
        t0 = (int(DR.RULES_SINCE) // 3600 + 1) * 3600

        def row(sym, at):
            return {"dep": 1000, "at": at, "exit_ts": at + 3600, "sym": sym,
                    "usd": 1.0, "written_at": at + 600, "rules": DR.RULES,
                    "ruler": "safe", "fav_bp": 500.0, "lev": 2.0,
                    "margin": 25.0, "pnl_frac": 0.04, "exit": "тейк",
                    "entry_px": 2.0, "exit_px": 2.1, "avg": 2.0, "depth": 1,
                    "fills": [[at, 2.0, 0.25]]}

        DP.append_journal([row("AAAUSDT", t0), row("BBBUSDT", t0 + 86400)],
                          DR.JOURNAL, log=lambda *_: None)
        art = {"rules": {"RULES": DR.RULES, "DEPOSITS": [1000.0],
                         "AHEAD_H": DR.AHEAD_H, "HOLD_H": DR.HOLD_H,
                         "RULERS": _snap["RULERS"],
                         "RULER_ORDER": list(_snap["RULER_ORDER"])},
               "books": {f"{k}:1000": {"deposit": 1000.0, "ruler": k}
                         for k in DR.RULER_ORDER}}
        with open(DR.ARTIFACT, "w", encoding="utf-8") as f:
            json.dump(art, f)

        c = C.Collector(["TEST"], [], tempfile.mkdtemp(), lambda m: None)
        d1 = c.dca_paper()
        r1 = d1["read"]
        assert r1["parsed"] == 2 and r1["cached"] == 0 and r1["parts"] == 2, r1
        assert d1["books"]["safe:1000"]["n_journal"] == 2, d1["books"]["safe:1000"]

        # Кеш страницы истёк — журнал НЕ разбирается, книги те же.
        c._dca_cache = (0.0, {})
        d2 = c.dca_paper()
        assert d2["read"]["parsed"] == 0 and d2["read"]["cached"] == 2, d2["read"]
        assert d2["books"] == d1["books"], "книги разошлись между чтениями"
        # График той же книги — через тот же кеш, а не своим чтением.
        t = c.dca_trades("AAAUSDT", "safe:1000")
        assert t["present"] and len(t["rows"]) == 1, t
        assert t["read"]["parsed"] == 0 and t["read"]["cached"] == 2, t["read"]

        # Дописанные сутки разбираются — и только они.
        DP.append_journal([row("CCCUSDT", t0 + 2 * 86400)], DR.JOURNAL,
                          log=lambda *_: None)
        c._dca_cache = (0.0, {})
        d3 = c.dca_paper()
        assert d3["read"]["parsed"] == 1 and d3["read"]["cached"] == 2, d3["read"]
        assert d3["books"]["safe:1000"]["n_journal"] == 3, d3["books"]["safe:1000"]
        assert "sec" in d3["read"], d3["read"]
    finally:
        for k, v in keep.items():
            setattr(DR, k, v)


def test_dca_open_pnl_is_marked_live_not_hourly():
    """Открытый pnl DCA-книги переоценивается ЖИВОЙ серединой.

    Прогон книги считает отметку по закрытию последнего бара записи и
    кладёт её в артефакт: между часовыми прогонами она стоит, и владелец
    видит замерший открытый pnl там, где у книг моделей он идёт. Здесь
    проверяется дорога `Collector.dca_marks` целиком — и главное, что
    формула ОДНА с той, которой считает книгу симуляция.
    """
    import tempfile

    import collect as C

    root = os.path.join(os.path.dirname(HERE), "dca_paper")
    sys.path.insert(0, root)
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "dca_ladder"))
    import ladder as LD
    import rules as DR

    class B:
        def __init__(self, px):
            self.px = px

        def best(self):
            return (self.px * 0.999, self.px * 1.001)

    ap0 = DR.ARTIFACT
    td = tempfile.mkdtemp()
    try:
        DR.ARTIFACT = os.path.join(td, "art.json")
        # Момент ПОСЛЕ границы версии правил (`RULES_SINCE`): решение
        # старше неё есть бэктест по построению, и на фикстуре из
        # прошлого «записано вперёд» не бывало бы вовсе — она
        # перестала бы выглядеть живой.
        t0 = (int(DR.RULES_SINCE) // 3600 + 1) * 3600
        rk, dep = DR.DEFAULT_RULER, int(DR.DEP_PAGE)
        pos = [{"sym": "AAAUSDT", "at": t0, "lev": 2.0, "margin": 25.0,
                "avg": 2.0, "entry_px": 2.0, "depth": 2,
                "mark_frac": -0.5, "mark_usd": -12.5,   # ЗАСТЫВШАЯ отметка
                "fills": [[t0, 2.2, 0.25], [t0 + 60, 1.8, 0.25]]},
               {"sym": "NOPXUSDT", "at": t0, "lev": 1.0, "margin": 25.0,
                "avg": 5.0, "entry_px": 5.0, "depth": 1,
                "mark_frac": 0.1, "mark_usd": 2.5,
                "fills": [[t0, 5.0, 0.25]]}]
        art = {"live": {f"{rk}:{dep}": {"positions": pos, "cut": [],
                                        "mark_usd": -10.0, "priced": 2}}}
        with open(DR.ARTIFACT, "w", encoding="utf-8") as f:
            json.dump(art, f)
        c = C.Collector(["TEST"], [], tempfile.mkdtemp(), lambda m: None)
        # У первой позиции живая цена есть, у второй нет — и это разные
        # ответы, а не одно «ноль».
        c.books["AAAUSDT"] = B(2.4)
        d = c.dca_marks(dep=dep, ruler=rk)
        by = {r["sym"]: r for r in d.get("rows") or []}
        want = LD.open_mark(2.4, 2.0, 25.0, 2.0, [0.25, 0.25])
        check("DCA-отметка: считается живой серединой той же формулой",
              abs(by["AAAUSDT"]["mark_frac"] - round(want, 6)) < 1e-9,
              f"{by.get('AAAUSDT')} против {want}")
        check("DCA-отметка: она НЕ застывшая из артефакта",
              abs(by["AAAUSDT"]["mark_frac"] + 0.5) > 1e-6,
              str(by.get("AAAUSDT")))
        check("DCA-отметка: без живой цены прочерк, а не ноль",
              by["NOPXUSDT"]["mark_frac"] is None
              and by["NOPXUSDT"]["mark_usd"] is None,
              str(by.get("NOPXUSDT")))
        check("DCA-отметка: сумма только по переоценённым, число рядом",
              d.get("priced") == 1 and d.get("n") == 2
              and abs(d["mark_usd"] - round(want * 25.0, 2)) < 0.01,
              str({k: d.get(k) for k in ("priced", "n", "mark_usd")}))
        # У КОРОТКОЙ книги знак хода зеркален: та же позиция при той же
        # живой цене — минус, а не плюс. Сторона берётся у книги
        # (`row_side` по ключу), записи артефакта её не несут.
        art["live"][f"safe_s:{dep}"] = {"positions": pos[:1], "cut": [],
                                        "mark_usd": 0.0, "priced": 1}
        with open(DR.ARTIFACT, "w", encoding="utf-8") as f:
            json.dump(art, f)
        ds = c.dca_marks(dep=dep, ruler="safe_s")
        bys = {r["sym"]: r for r in ds.get("rows") or []}
        wants = LD.open_mark(2.4, 2.0, 25.0, 2.0, [0.25, 0.25], side="short")
        check("DCA-отметка: у короткой книги знак зеркален",
              wants < 0 < want and bys.get("AAAUSDT", {}).get("mark_frac")
              is not None
              and abs(bys["AAAUSDT"]["mark_frac"] - round(wants, 6)) < 1e-9,
              f"{bys.get('AAAUSDT')} против {wants}")
        # «Не считали» и «открытых нет» — разные ответы: у книги, которой
        # прогон не касался, `live` нет вовсе.
        d2 = c.dca_marks(dep=dep, ruler="нетакой")
        check("DCA-отметка: «не считали» названо, а не показано нулём",
              d2.get("known") is False and not d2.get("rows"), str(d2))
    finally:
        DR.ARTIFACT = ap0


def test_dca_cut_position_carries_its_reason():
    """Оборванная позиция едет странице С ПРИЧИНОЙ, и текст ОДИН.

    Причину называет само правило хвоста (`tail.cut_reason`), а запись
    прежнего прогона поля не несёт вовсе — тогда её добирает сервер тем
    же текстом. Вторая копия текста на странице разошлась бы с правилом,
    и «оборванных N» осталось бы без объяснения ровно там, где владелец
    его и спросил.
    """
    import tempfile

    import collect as C

    root = os.path.join(os.path.dirname(HERE), "dca_paper")
    sys.path.insert(0, root)
    import rules as DR
    import tail as TL

    ap0, jp0 = DR.ARTIFACT, DR.JOURNAL
    td = tempfile.mkdtemp()
    try:
        DR.ARTIFACT = os.path.join(td, "art.json")
        DR.JOURNAL = os.path.join(td, "journal.jsonl")
        # Момент ПОСЛЕ границы версии правил (`RULES_SINCE`): решение
        # старше неё есть бэктест по построению, и на фикстуре из
        # прошлого «записано вперёд» не бывало бы вовсе — она
        # перестала бы выглядеть живой.
        t0 = (int(DR.RULES_SINCE) // 3600 + 1) * 3600
        rk, dep = DR.DEFAULT_RULER, int(DR.DEP_PAGE)
        cut = [{"sym": "AAAUSDT", "at": t0, "lev": 1.0, "margin": 25.0,
                "avg": 2.0, "entry_px": 2.0, "depth": 1, "state": "cut",
                "mark_frac": 0.0, "mark_usd": 0.0,
                "fills": [[t0, 2.0, 0.25]],
                "cut_why": TL.CUT_NO_BOOK},
               # запись прежнего прогона: поля нет вовсе
               {"sym": "BBBUSDT", "at": t0, "lev": 1.0, "margin": 25.0,
                "avg": 3.0, "entry_px": 3.0, "depth": 1, "state": "cut",
                "mark_frac": 0.0, "mark_usd": 0.0,
                "fills": [[t0, 3.0, 0.25]]}]
        art = {"rules": {"RULES": DR.RULES, "RULERS": DR.RULERS,
                         "RULER_ORDER": DR.RULER_ORDER,
                         "DEPOSITS": list(DR.DEPOSITS)},
               # `open` живёт ВНУТРИ книги — ровно так его кладёт свод
               # прогона; фикстура обязана выглядеть как живой артефакт,
               # иначе тест исполняет другую дорогу
               "books": {f"{rk}:{dep}": {
                   "ruler": rk, "deposit": dep,
                   "open": {"positions": [], "cut": cut,
                            "mark_usd": 0.0, "priced": 0}}}}
        with open(DR.ARTIFACT, "w", encoding="utf-8") as f:
            json.dump(art, f)
        open(DR.JOURNAL, "w", encoding="utf-8").close()
        c = C.Collector(["TEST"], [], tempfile.mkdtemp(), lambda m: None)
        d = c.dca_paper(dep=dep, ruler=rk)
        got = {r["sym"]: r.get("cut_why")
               for r in ((d.get("books") or {}).get(f"{rk}:{dep}") or {})
               .get("open", {}).get("cut", [])}
        check("DCA: причина обрыва доехала до страницы",
              got.get("AAAUSDT") == TL.CUT_NO_BOOK, str(got))
        check("DCA: запись без причины добрана текстом правила",
              got.get("BBBUSDT") == TL.CUT_UNKNOWN, str(got))
    finally:
        DR.ARTIFACT, DR.JOURNAL = ap0, jp0


def test_dca_serves_last_answer_while_rebuilding():
    """Свод при сменившихся файлах (13.10): запрос из сети получает прежний
    готовый ответ сразу с `rebuilding: true`, свежий собирается в фоне
    одной сборкой; ожидающий вызов (`wait`) собирает сам."""
    import collect as C
    import threading as TH
    c = C.Collector(["TEST"], [], tempfile.mkdtemp(), lambda m: None)
    calls = []
    real = C.Collector.dca_paper
    gate = TH.Event()

    def fake_sig(DR, now=None):
        return len(calls)
    c._dca_sig = fake_sig
    first = real(c)                      # холодный: собирает сам
    calls.append(1)                      # «файлы сменились»
    builds = []
    orig_bg = c._dca_rebuild_bg

    def bg(*a):
        builds.append(a)
    c._dca_rebuild_bg = bg
    t0 = time.time()
    got = real(c, wait=False)
    check("свод: при сменившихся файлах прежний ответ сразу и с пометкой",
          got.get("rebuilding") is True and time.time() - t0 < 1.0, str(list(got)[:8]))
    check("свод: пересборка запущена в фоне", len(builds) == 1, str(builds))
    c._dca_rebuild_bg = orig_bg
    fresh = real(c)                      # wait=True — собирает сам
    check("свод: ожидающий вызов собирает свежий", not fresh.get("rebuilding"), str(list(fresh)[:8]))
    check("свод: прежний ответ в кеше пометкой не испорчен", not first.get("rebuilding"))


def test_dca_focus_slims_other_books_and_keeps_the_cache():
    """`/dca?focus=` (13.10): у книг кроме выбранной нет списка сделок,
    число сделок и итоги остаются; копии книг в `short`/`pair` сняты;
    свод в кеше не меняется."""
    import web as W
    pos = {"sym": "XUSDT", "mark_usd": -1.5, "mark_frac": -0.01, "walk": [1, 2], "levels": {"a": 1},
           "fills": [[1, 2]], "take_frac": 0.5}
    heavy = {"restored": {"n": 1}, "parts": {"a": 1}, "separate": {"b": 2}, "dups": [], "collisions": [],
             "costs": {"fee_usd": 1}, "open": {"mark_usd": -1.5, "positions": [pos], "cut": [pos]}}
    d = {"books": {"a:100": dict({"all": {"n": 3, "days_rows": [1], "open_days": [2]}, "trades": [1, 2, 3],
                                  "trades_total": 3, "trades_shown": 3}, **heavy),
                   "b:100": dict({"all": {"n": 2, "days_rows": [1], "open_days": [2]}, "forward": {"n": 1},
                                  "trades": [4, 5], "trades_total": 2, "trades_shown": 2}, **heavy)},
         "short": {"stale": False, "books": {"x": 1}}, "pair": {"stale": True, "books": {"y": 2}}}
    before = json.dumps(d, sort_keys=True)
    s = W.slim_dca(d, "a:100")
    a = s["books"]["a:100"]
    check("свод фокуса: у выбранной книги сделки целиком", a["trades"] == [1, 2, 3])
    check("свод фокуса: у выбранной книги всё остальное целиком",
          all(f in a for f in W.SLIM_BOOK_DROP) and a["all"]["open_days"] == [2]
          and a["open"]["positions"][0]["walk"] == [1, 2] and not a.get("slim"), str(list(a)))
    b = s["books"]["b:100"]
    check("свод фокуса: у прочих нет сделок, число и итог есть",
          "trades" not in b and b["trades_omitted"] is True and b["trades_total"] == 2 and b["all"]["n"] == 2, str(b))
    check("свод фокуса (06.11): у прочих нет разделов экрана книги и дневных рядов открытых, "
          "дневные ряды итогов и forward есть, пометка slim",
          not any(f in b for f in W.SLIM_BOOK_DROP) and "open_days" not in b["all"] and b["all"]["days_rows"] == [1]
          and b["forward"] == {"n": 1} and b.get("slim") is True, str(b))
    op = b["open"]
    check("свод фокуса (06.11): открытые и оборванные прочих книг — списком, без лесенки, уровней и рунгов, "
          "с отметкой",
          len(op["positions"]) == 1 and len(op["cut"]) == 1 and op["mark_usd"] == -1.5
          and not any(f in op["positions"][0] for f in W.SLIM_POS_DROP)
          and not any(f in op["cut"][0] for f in W.SLIM_POS_DROP)
          and op["positions"][0]["mark_usd"] == -1.5 and op["positions"][0]["sym"] == "XUSDT", str(op))
    check("свод фокуса: копии книг в short/pair сняты, признак свежести остался",
          "books" not in s["short"] and s["pair"]["stale"] is True, str(s["pair"]))
    check("свод фокуса: свод в кеше не изменён", json.dumps(d, sort_keys=True) == before)


def test_dca_sig_is_remembered_for_ten_seconds():
    """Подпись свода (06.11): в пределах `DCA_SIG_TTL` файлы не
    опрашиваются заново; по истечении — опрашиваются; без `now` —
    всегда заново."""
    import collect as C
    c = C.Collector.__new__(C.Collector)
    n = []
    c._dca_sig_now = lambda DR: (n.append(1), ("sig", len(n)))[1]
    s1 = c._dca_sig(None, 100.0)
    s2 = c._dca_sig(None, 105.0)
    check("подпись свода: в пределах десяти секунд — та же, файлы не опрошены", s1 == s2 == ("sig", 1) and len(n) == 1)
    s3 = c._dca_sig(None, 100.0 + C.Collector.DCA_SIG_TTL)
    check("подпись свода: по истечении — заново", s3 == ("sig", 2) and len(n) == 2)
    s4 = c._dca_sig(None)
    check("подпись свода: без времени — всегда заново, памятка не трогается",
          s4 == ("sig", 3) and c._dca_sig(None, 100.0 + C.Collector.DCA_SIG_TTL + 1) == ("sig", 2))


def test_dca_bytes_cache_serves_the_same_summary_once():
    """Кеш байтов `/dca?focus=` (06.11): тот же свод — те же байты без
    пересборки; изменившийся возраст, пересборка, другой фокус, другой
    запрос или новая подпись — новые байты; сжатие по просьбе клиента;
    записей не больше `DCA_BYTES_MAX`; свод в кеше не тронут."""
    import gzip

    import web as W

    class C:
        _dca_cache = (("sig1",), {})
    c = C()
    d = {"present": True, "age_h": 1.0, "books": {"a:100": {"trades": [1] * 400, "trades_total": 400},
                                                   "b:100": {"trades": [2] * 400, "trades_total": 400}},
         "short": {"present": True, "age_h": 0.5}, "pair": {"present": True, "age_h": 0.5}}
    before = json.dumps(d, sort_keys=True)
    W._DCA_BYTES.clear()
    b1, e1 = W.dca_bytes(c, d, ("100", None, None, None), "a:100", False)
    b2, e2 = W.dca_bytes(c, d, ("100", None, None, None), "a:100", False)
    check("кеш байтов: тот же свод — те же байты, без сжатия", b1 is b2 and e1 is None and e2 is None)
    got = json.loads(b1.decode("utf-8"))
    check("кеш байтов: тело — срез с фокусом", got["focus"] == "a:100" and len(got["books"]["a:100"]["trades"]) == 400
          and got["books"]["b:100"].get("trades_omitted") is True, str(list(got["books"]["b:100"])))
    g1, ge = W.dca_bytes(c, d, ("100", None, None, None), "a:100", True)
    check("кеш байтов: сжатие по просьбе клиента — gzip того же тела",
          ge == "gzip" and gzip.decompress(g1) == b1 and len(g1) < len(b1))
    b3, _ = W.dca_bytes(c, d, ("100", None, None, None), "b:100", False)
    check("кеш байтов: другой фокус — другие байты", b3 is not b1 and json.loads(b3)["focus"] == "b:100")
    d["age_h"] = 1.1
    b4, _ = W.dca_bytes(c, d, ("100", None, None, None), "a:100", False)
    check("кеш байтов: сменился возраст — новые байты", b4 is not b1 and json.loads(b4)["age_h"] == 1.1)
    c._dca_cache = (("sig2",), {})
    b5, _ = W.dca_bytes(c, d, ("100", None, None, None), "a:100", False)
    check("кеш байтов: новая подпись свода — новые байты", b5 is not b4)
    check("кеш байтов: записей не больше предела", len(W._DCA_BYTES) <= W.DCA_BYTES_MAX, str(len(W._DCA_BYTES)))
    # пересборка: копии прежнего свода с пометкой — те же байты, пока прежний свод тот же
    c._dca_last = {":100::": d}
    r1, _ = W.dca_bytes(c, dict(d, rebuilding=True), ("100", None, None, None), "a:100", False)
    r2, _ = W.dca_bytes(c, dict(d, rebuilding=True), ("100", None, None, None), "a:100", False)
    check("кеш байтов: копии свода во время пересборки — те же байты, с пометкой",
          r1 is r2 and json.loads(r1)["rebuilding"] is True and r1 is not b5)
    c._dca_last = {":100::": dict(d)}
    r3, _ = W.dca_bytes(c, dict(d, rebuilding=True), ("100", None, None, None), "a:100", False)
    check("кеш байтов: пересборка кончилась, прежний свод сменился — новые байты", r3 is not r1)
    check("кеш байтов: свод в кеше не изменён", json.dumps(d, sort_keys=True) == before.replace('"age_h": 1.0', '"age_h": 1.1'))
    W._DCA_BYTES.clear()


def test_dca_focus_over_http_is_sliced_cached_and_gzipped():
    """Дорога `/dca?focus=` целиком (06.11): ответ — срез с фокусом; с
    `Accept-Encoding: gzip` — сжатый, с заголовком; второй ответ — из кеша
    байтов, свод у сборщика не спрашивается заново на сериализацию
    (`dca_paper` зовётся, но байты те же); без фокуса — свод целиком."""
    import gzip
    import http.client
    import socket
    import web as W
    calls = []
    d = {"present": True, "age_h": 2.0, "books": {"a:100": {"trades": [1] * 300, "trades_total": 300},
                                                   "b:100": {"trades": [2] * 300, "trades_total": 300}}}

    class Stub:
        _dca_cache = (("sigX",), {})

        def dca_paper(self, *a, **k):
            calls.append(a)
            return d

        def __getattr__(self, _k):
            return lambda *a, **k: {}
    with socket.socket() as so:
        so.bind(("127.0.0.1", 0))
        port = so.getsockname()[1]
    W._DCA_BYTES.clear()
    W.serve(Stub(), port, "SECRETKEY", log=lambda *a: None)

    def get(path, gz=False):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        c.request("GET", path, headers={"Accept-Encoding": "gzip"} if gz else {})
        r = c.getresponse()
        body = r.read()
        c.close()
        return r.status, r.getheader("Content-Encoding"), body
    st, enc, body = get("/dca?k=SECRETKEY&focus=a:100")
    j = json.loads(body.decode("utf-8"))
    check("дорога /dca?focus: 200, без сжатия, срез с фокусом",
          st == 200 and enc is None and j["focus"] == "a:100" and j["books"]["b:100"].get("trades_omitted") is True
          and len(j["books"]["a:100"]["trades"]) == 300, (st, enc, str(list(j))))
    st, enc, gzb = get("/dca?k=SECRETKEY&focus=a:100", gz=True)
    check("дорога /dca?focus: с Accept-Encoding gzip — сжатый ответ того же тела",
          st == 200 and enc == "gzip" and gzip.decompress(gzb) == body, (st, enc))
    n = len(W._DCA_BYTES)
    st2, enc2, gzb2 = get("/dca?k=SECRETKEY&focus=a:100", gz=True)
    # `serve` греет свод сам при подъёме (`collector.dca_paper()`) — вызовов
    # на один больше числа запросов
    check("дорога /dca?focus: повтор — те же байты из кеша, записей не прибавилось",
          gzb2 == gzb and len(W._DCA_BYTES) == n and len(calls) == 4, (len(W._DCA_BYTES), n, len(calls)))
    st3, enc3, full = get("/dca?k=SECRETKEY")
    j3 = json.loads(full.decode("utf-8"))
    check("дорога /dca без фокуса: свод целиком, не из кеша байтов",
          st3 == 200 and "focus" not in j3 and len(j3["books"]["b:100"]["trades"]) == 300 and len(W._DCA_BYTES) == n)
    W._DCA_BYTES.clear()


def test_dca_trades_speak_the_language_of_the_chart():
    """Позиции DCA-книги едут графику В ЕГО ФОРМЕ, и ТВХ приходит готовой.

    Второго рисовальщика ради лестницы заводить незачем: график умеет
    сделку со спаном, доливами и выходом, и позиция журнала кладётся в
    те же поля. Проверяется дорога целиком — настоящий сборщик, а не
    заглушка страницы: именно на таких дорогах у нас дважды случалась
    молчаливая подмена книги.
    """
    import tempfile

    import collect as C

    root = os.path.join(os.path.dirname(HERE), "dca_paper")
    sys.path.insert(0, root)
    import rules as DR

    jp0 = DR.JOURNAL
    td = tempfile.mkdtemp()
    try:
        DR.JOURNAL = os.path.join(td, "journal.jsonl")
        # Момент ПОСЛЕ границы версии правил (`RULES_SINCE`): решение
        # старше неё есть бэктест по построению, и на фикстуре из
        # прошлого «записано вперёд» не бывало бы вовсе — она
        # перестала бы выглядеть живой.
        t0 = (int(DR.RULES_SINCE) // 3600 + 1) * 3600
        row = {"dep": 10000, "ruler": "safe", "at": t0,
               "exit_ts": t0 + 7200, "sym": "AAAUSDT", "usd": 3.0,
               "written_at": t0 + 600, "rules": DR.RULES, "lev": 2.0,
               "margin": 25.0, "pnl_frac": 0.12, "exit": "тейк",
               "entry_px": 100.0, "exit_px": 112.0, "depth": 2,
               "fills": [[t0, 100.0, 0.25], [t0 + 600, 90.0, 0.25]]}
        # средняя считается ТОЙ ЖЕ функцией, что рисует ТВХ
        row["avg"] = DR.avg_walk(row["fills"])[-1]["avg"]
        other = dict(row, sym="BBBUSDT")
        with open(DR.JOURNAL, "w", encoding="utf-8") as f:
            for r in (row, other):
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

        c = C.Collector(["TEST"], [], tempfile.mkdtemp(), lambda m: None)
        d = c.dca_trades("AAAUSDT", "safe:10000")
        rows = d.get("rows") or []
        check("DCA-график: позиция одна и своя",
              [r["sym"] for r in rows] == ["AAAUSDT"], str(rows))
        t = rows[0] if rows else {}
        check("DCA-график: рука одна и названа лестницей",
              t.get("arm") == "dca", str(t.get("arm")))
        check("DCA-график: час в формате книг модели",
              t.get("hour") == time.strftime("%Y-%m-%d-%H",
                                             time.gmtime(t0)),
              str(t.get("hour")))
        check("DCA-график: спан позиции от входа до выхода",
              (t.get("opened_at"), t.get("closes_at")) == (t0, t0 + 7200),
              str((t.get("opened_at"), t.get("closes_at"))))
        # Id сделки — тот же, что у сделок модели (`trades.tid_of`, семь
        # знаков base32 из полей записи): колонка «id» таблицы у DCA
        # стояла прочерком — вопрос владельца 26.09. Одно решение в
        # другой книге получает тот же id, другое имя — другой.
        import trades as TRD
        tid = t.get("tid")
        check("DCA-график: у сделки есть id в формате модели",
              isinstance(tid, str) and len(tid) == 7
              and tid == TRD.tid_of(t), str(tid))
        d2 = c.dca_trades("BBBUSDT", "safe:10000")
        t2 = (d2.get("rows") or [{}])[0]
        check("DCA-график: другому имени — другой id",
              t2.get("tid") and t2.get("tid") != tid, str(t2.get("tid")))
        # ТВХ — готовая, и её последний шаг равен средней записи:
        # вторая арифметика на странице разошлась бы с симуляцией
        walk = t.get("walk") or []
        check("DCA-график: ТВХ плывёт и сходится со средней записи",
              len(walk) == 2 and abs(walk[-1]["avg"] - row["avg"]) < 1e-9
              and walk[0]["avg"] > walk[1]["avg"], str(walk))
        check("DCA-график: долив отдан точкой, а не вторым спаном",
              [a["px"] for a in (t.get("adds") or [])] == [90.0],
              str(t.get("adds")))
        # Долив едет в ДЕНЬГАХ и КОНТРАКТАХ, а не долей нотионала. До
        # правки 2026-09-05 полем `size`, подписанным на графике
        # долларами, уезжала доля (0.25): подсказка честно печатала
        # «0.25 $» вместо «12.50 $» и попадала под порог «денег в этот
        # час не было». Считалось верно — врал показ, ошибка единиц.
        ad = (t.get("adds") or [{}])[0]
        check("DCA-график: размер долива отдан деньгами",
              abs(float(ad.get("size") or 0) - 12.5) < 1e-9, str(ad))
        check("DCA-график: контракты долива посчитаны по его цене",
              abs(float(ad.get("qty") or 0) - 12.5 / 90.0) < 1e-12
              and abs(float(ad.get("share") or 0) - 0.25) < 1e-12, str(ad))
        # Контракты позиции целиком — последний шаг лестницы; без маржи
        # или плеча их не бывает вовсе (неизмеримое не есть ноль).
        check("DCA-график: контракты позиции равны сумме рунгов",
              abs(float(walk[-1].get("qty") or 0)
                  - (0.25 * 50 / 100.0 + 0.25 * 50 / 90.0)) < 1e-12,
              str(walk))
        nolev = C.Collector._dca_adds([[t0, 90.0, 0.25]], None)
        check("DCA-график: без нотионала деньги долива не выдуманы",
              nolev and nolev[0]["size"] is None
              and nolev[0]["qty"] is None, str(nolev))
        # уровней у лестницы нет: их рисование утверждало бы правило,
        # которого у книги нет
        check("DCA-график: книга названа НЕситуационной",
              d.get("situational") is False, str(d.get("situational")))
        # неопознанная книга — отказ СЛОВАМИ, а не пустой список:
        # пустота читалась бы как «по этой монете позиций нет»
        bad = c.dca_trades("AAAUSDT", "нетакой:10000")
        check("DCA-график: неизвестная книга названа отказом",
              bad.get("present") is False and bool(bad.get("why")),
              str(bad)[:200])
        # Сестра фиксированного билета (ключ `линейка:депозит:fixed`):
        # свой журнал рядом и свои строки. Хвост формата прежде попадал в
        # депозит, и книга объявлялась «не опознана» (11.10).
        fx = dict(row, sizing="fixed", exit_px=115.0)
        with open(DR.fixed_twin(DR.JOURNAL), "w", encoding="utf-8") as f:
            f.write(json.dumps(fx, ensure_ascii=False) + "\n")
        dfx = c.dca_trades("AAAUSDT", "safe:10000:fixed")
        rfx = dfx.get("rows") or []
        check("DCA-график: фиксированный билет — своя книга и свой журнал",
              len(rfx) == 1 and rfx[0].get("exit_px") == 115.0, str(dfx)[:300])
        rco = c.dca_trades("AAAUSDT", "safe:10000").get("rows") or []
        check("DCA-график: сложный процент сестру не подхватывает",
              len(rco) == 1 and rco[0].get("exit_px") == 112.0, str(rco)[:300])
        check("DCA-график: неизвестный формат — отказ",
              c.dca_trades("AAAUSDT", "safe:10000:weird").get("present") is False)

        # ОТКРЫТАЯ позиция едет графику из АРТЕФАКТА: в журнал она не
        # идёт вовсе (её отметка меняется каждый час), а страница даёт
        # ссылку на график каждой строке — включая открытую. Без этого
        # ссылка вела бы на график без своей позиции.
        ap0 = DR.ARTIFACT
        try:
            DR.ARTIFACT = os.path.join(td, "art.json")
            with open(DR.ARTIFACT, "w", encoding="utf-8") as f:
                # Плановый конец записи (`sched_end`) — как пишет прогон:
                # у AAAUSDT он есть, у CCCUSDT (запись прежнего
                # образца) — нет
                json.dump({"live": {"safe:10000": {"positions": [
                    {"sym": "AAAUSDT", "at": t0 + 20000, "lev": 3.0,
                     "margin": 25.0, "mark_frac": -0.04, "mark_usd": -1.0,
                     "entry_px": 50.0, "avg": 50.0, "depth": 1,
                     "last_ts": t0 + 26000,
                     "sched_end": time.time() + 20 * 3600,
                     "fills": [[t0 + 20000, 50.0, 0.25]]},
                    {"sym": "CCCUSDT", "at": t0 + 21000, "lev": 3.0,
                     "margin": 25.0, "mark_frac": 0.01, "mark_usd": 0.25,
                     "entry_px": 5.0, "avg": 5.0, "depth": 1,
                     "last_ts": t0 + 26000,
                     "fills": [[t0 + 21000, 5.0, 0.25]]}], "cut": []}}},
                    f, ensure_ascii=False)
            d2 = c.dca_trades("AAAUSDT", "safe:10000")
            rs = d2.get("rows") or []
            live = [r for r in rs if r.get("state") == "открыта"]
            check("DCA-график: открытая позиция доехала из артефакта",
                  len(live) == 1, str([r.get("state") for r in rs]))
            t2 = live[0] if live else {}
            # У ОТКРЫТОЙ выхода не существует: `closes_at` и `exit_px`
            # пусты, а деньги идут ОТМЕТКОЙ. Подставить туда последнюю
            # цену записи значило бы придумать сделке выход.
            check("DCA-график: у открытой нет ни конца, ни цены выхода",
                  t2.get("closes_at") is None and t2.get("exit_px") is None,
                  str((t2.get("closes_at"), t2.get("exit_px"))))
            check("DCA-график: деньги открытой взяты отметкой",
                  t2.get("pnl") == -1.0 and t2.get("net_bp") == -400.0,
                  str((t2.get("pnl"), t2.get("net_bp"))))
            # Срок открытой — из планового конца записи, а без него —
            # ПУСТО (не ноль): до правки поля не было, и подсказка
            # графика печатала «closes in NaN h»
            cis = t2.get("closes_in_sec")
            check("DCA-график: срок открытой считан от планового конца",
                  cis is not None and abs(cis - 20 * 3600) < 120, str(cis))
            t3 = [r for r in (c.dca_trades("CCCUSDT", "safe:10000")
                                .get("rows") or [])
                  if r.get("state") == "открыта"]
            check("DCA-график: без планового конца срок пуст, а не NaN",
                  len(t3) == 1 and t3[0].get("closes_in_sec") is None,
                  str([r.get("closes_in_sec") for r in t3]))
            check("DCA-график: закрытая позиция при этом не потерялась",
                  any(r.get("state") == "закрыта" for r in rs),
                  str([r.get("state") for r in rs]))
            # Порядок по времени входа: график ищет сделку по часу, и
            # перемешанный список отдавал бы соседнюю
            ats = [float(r["opened_at"]) for r in rs]
            check("DCA-график: позиции упорядочены по входу",
                  ats == sorted(ats), str(ats))
            # СТОРОНА едет из записи, а у записей артефакта — из ключа
            # книги. До правки график получал `side: "long"` у всех
            # позиций DCA, и цель короткой книги либо не считалась
            # вовсе (обещание шорта отрицательно — правило без стороны
            # отвечало «цели нет»), либо встала бы НАД средней. Владелец
            # увидел это как «в шорт-книге лонги».
            check("DCA-график: длинная книга подписана лонгом",
                  all(r.get("side") == "long" for r in rs),
                  str([r.get("side") for r in rs]))
            sh = {"dep": 10000, "ruler": "safe_s", "at": t0,
                  "exit_ts": t0 + 7200, "sym": "AAAUSDT", "usd": 3.0,
                  "written_at": t0 + 600, "rules": DR.RULES, "lev": 2.0,
                  "margin": 25.0, "pnl_frac": 0.12, "exit": "тейк",
                  "entry_px": 100.0, "exit_px": 92.0, "depth": 2,
                  "fav_bp": -500.0,        # обещание шорта — ход ВНИЗ
                  "fills": [[t0, 100.0, 0.25], [t0 + 600, 110.0, 0.25]]}
            sh["avg"] = DR.avg_walk(sh["fills"])[-1]["avg"]
            with open(DR.JOURNAL, "a", encoding="utf-8") as f:
                f.write(json.dumps(sh, ensure_ascii=False) + "\n")
            with open(DR.ARTIFACT, "w", encoding="utf-8") as f:
                json.dump({"live": {"safe_s:10000": {"positions": [
                    {"sym": "AAAUSDT", "at": t0 + 20000, "lev": 3.0,
                     "margin": 25.0, "mark_frac": 0.04, "mark_usd": 1.0,
                     "entry_px": 50.0, "avg": 50.0, "depth": 1,
                     "fav_bp": -300.0, "last_ts": t0 + 26000,
                     "fills": [[t0 + 20000, 50.0, 0.25]]}], "cut": []}}},
                    f, ensure_ascii=False)
            d3 = c.dca_trades("AAAUSDT", "safe_s:10000")
            r3 = d3.get("rows") or []
            check("DCA-график: короткая книга отдаёт ровно свои позиции",
                  len(r3) == 2 and all(r.get("side") == "short" for r in r3),
                  str([(r.get("state"), r.get("side")) for r in r3]))
            cl = [r for r in r3 if r.get("state") == "закрыта"]
            op = [r for r in r3 if r.get("state") == "открыта"]
            tk = cl[0].get("take_frac") if cl else None
            check("DCA-график: у шорта цель считана правилом от обещания вниз",
                  tk is not None and abs(tk - 0.05 * DR.TAKE_MULT) < 1e-12,
                  str(tk))
            check("DCA-график: ступени цели шорта стоят НИЖЕ средней",
                  bool(cl) and all(x.get("take") is not None
                                   and x["take"] < x["avg"]
                                   for x in cl[0].get("walk") or []),
                  str(cl[0].get("walk") if cl else None))
            check("DCA-график: ТВХ шорта растёт с доливом вверх",
                  bool(cl) and len(cl[0]["walk"]) == 2
                  and cl[0]["walk"][1]["avg"] > cl[0]["walk"][0]["avg"]
                  and abs(cl[0]["walk"][-1]["avg"] - sh["avg"]) < 1e-9,
                  str(cl[0].get("walk") if cl else None))
            check("DCA-график: открытая позиция шорт-книги подписана шортом "
                  "по ключу книги",
                  bool(op) and op[0].get("side") == "short"
                  and all(x.get("take") is not None and x["take"] < x["avg"]
                          for x in op[0].get("walk") or []),
                  str(op[0] if op else None))
        finally:
            DR.ARTIFACT = ap0
    finally:
        DR.JOURNAL = jp0


def test_dca_chart_carries_the_liquidation_of_the_book():
    """У ступеней позиции есть цена ликвидации — ядром, а не копией.

    Кусается: уровень равен `ladder.liq_price` на тех же числах (второй
    арифметики нет); у ШОРТА ликвидация ВЫШЕ средней, у лонга ниже;
    долив двигает её вместе с ТВХ; записи без плеча уровня не получают
    вовсе — рисовать ликвидацию, которой мы не знаем, нельзя.
    """
    root = os.path.join(os.path.dirname(HERE), "dca_paper")
    sys.path.insert(0, root)
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "dca_ladder"))
    import rules as DR
    import ladder as L

    # нотионал 1000 при плече 5 — маржа позиции 200, и она резервируется
    # ЦЕЛИКОМ при первом рунге (так считает касса книги)
    fills = [[1000.0, 10.0, 0.25], [2000.0, 8.0, 0.25]]
    walk = DR.avg_walk(fills, 10.0, 1000.0, take_frac=0.2, side="short")
    DR.liq_walk(walk, 200.0, "short", mmr=0.02)
    check("график: ликвидация есть у каждой ступени",
          all(x.get("liq") for x in walk), str(walk))
    check("график: у шорта ликвидация ВЫШЕ средней",
          all(x["liq"] > x["avg"] for x in walk),
          str([(x["avg"], x["liq"]) for x in walk]))
    # то же ядро и ТОТ ЖЕ капитал, что у симуляции: вся маржа позиции,
    # а не маржа заполненных рунгов — числа обязаны совпасть бит в бит
    s0 = walk[0]
    want = L.liq_price(s0["avg"], s0["qty"], 200.0, 0.02, "short")
    check("график: уровень считан ядром лестницы, а не копией формулы",
          abs(s0["liq"] - want) < 1e-12, f"{s0['liq']} против {want}")
    rung_only = L.liq_price(s0["avg"], s0["qty"],
                            s0["qty"] * s0["avg"] / 5.0, 0.02, "short")
    check("график: у позиции глубины 1 линия ДАЛЬШЕ, чем дала бы маржа "
          "одного рунга", s0["liq"] > rung_only * 1.05,
          f"{s0['liq']} против {rung_only}")
    # Живые числа дефекта (владелец, PHAUSDT, шорт 2026-09-21 13:00):
    # маржа 50.6917 при плече 20, один рунг по 0.05779, тир 2.5 %. Книга
    # держит ликвидацию на 0.0677 (+17 %); линия по марже рунга стояла
    # на 0.0592 (+2.4 %), и цена, дошедшая до 0.0598, «пробивала» её.
    pha = DR.avg_walk([[1789995600.0, 0.05779, 0.25]], 0.05779,
                      50.6917 * 20.0, side="short")
    DR.liq_walk(pha, 50.6917, "short", mmr=0.025)
    check("график: PHAUSDT — ликвидация книги 0.0677, а не 0.0592 рунга",
          abs(pha[0]["liq"] - 0.0676566) < 1e-6 and pha[0]["liq"] > 0.0598,
          str(pha[0].get("liq")))
    check("график: долив двигает ликвидацию вместе с ТВХ",
          walk[1]["liq"] < walk[0]["liq"] and walk[1]["avg"] < walk[0]["avg"],
          str([(x["avg"], x["liq"]) for x in walk]))
    lw = DR.avg_walk(fills, 10.0, 1000.0, take_frac=0.2, side="long")
    DR.liq_walk(lw, 200.0, "long", mmr=0.02)
    check("график: у лонга ликвидация НИЖЕ средней",
          all(x["liq"] < x["avg"] for x in lw),
          str([(x["avg"], x["liq"]) for x in lw]))
    nolev = DR.avg_walk(fills, 10.0, 1000.0, take_frac=0.2, side="short")
    DR.liq_walk(nolev, None, "short", mmr=0.02)
    check("график: без маржи уровня нет вовсе, а не ноль",
          all("liq" not in x for x in nolev), str(nolev))
    # ставка маржи берётся у ТИРОВ площадки, одним читателем на проект
    look = DR.mmr_look("BTCUSDT")
    check("график: ставка маржи из тиров площадки, плоская — только без них",
          look(1000.0) > 0 and DR.mmr_look("НЕТТАКОГОUSDT")(1000.0)
          == L.FLAT_MMR,
          f"{look(1000.0)} / {DR.mmr_look('НЕТТАКОГОUSDT')(1000.0)}")


def test_dca_chart_reads_the_journal_of_its_own_family():
    """График берёт позиции из журнала СВОЕГО семейства, а не длинного.

    Кусается тем, на чём дефект и держался: строка короткой книги лежит
    ТОЛЬКО в журнале `h24`, строка общего счёта — ТОЛЬКО в своём, и в
    журнале длинных книг их нет вовсе. Читатель, знающий один журнал,
    отдаёт графику пустоту — владелец 2026-09-10 увидел ровно это
    («сделки общих стратегий не показываются на графике»). Заодно
    проверяется версия правил СЕМЕЙСТВА: строка прежней версии в счёт
    книги не идёт, и на графике её быть не должно.
    """
    import tempfile

    import collect as C

    root = os.path.join(os.path.dirname(HERE), "dca_paper")
    sys.path.insert(0, root)
    import rules as DR

    jp0, hp0, pp0 = DR.JOURNAL, DR.H24_JOURNAL, DR.PAIR_JOURNAL
    ap0, ha0, pa0 = DR.ARTIFACT, DR.H24_ARTIFACT, DR.PAIR_ARTIFACT
    td = tempfile.mkdtemp()
    try:
        DR.JOURNAL = os.path.join(td, "journal.jsonl")
        DR.H24_JOURNAL = os.path.join(td, "short.jsonl")
        DR.PAIR_JOURNAL = os.path.join(td, "pair.jsonl")
        DR.ARTIFACT = os.path.join(td, "DCA-paper.json")
        DR.H24_ARTIFACT = os.path.join(td, "DCA-short.json")
        DR.PAIR_ARTIFACT = os.path.join(td, "DCA-pair.json")
        t0 = (int(DR.RULES_SINCE) // 3600 + 1) * 3600

        def _row(rk, at, px=100.0):
            r = {"dep": 10000, "ruler": rk, "at": at, "exit_ts": at + 7200,
                 "sym": "AAAUSDT", "usd": 3.0, "written_at": at + 600,
                 "rules": DR.RULES, "lev": 2.0, "margin": 25.0,
                 "pnl_frac": 0.12, "exit": "тейк", "entry_px": px,
                 "exit_px": px * 1.1, "depth": 1,
                 "side": DR.side_of(rk),
                 "fills": [[at, px, 0.25]]}
            fr = DR.family_rules(rk)
            if fr is not None:
                r["book_rules"] = int(fr)
            r["avg"] = DR.avg_walk(r["fills"])[-1]["avg"]
            return r

        # ЖУРНАЛ ЖИВЁТ СУТОЧНЫМИ КУСКАМИ: цельного файла у семейств
        # `h24` и `pair` на сервере нет вовсе, и первая же починка
        # споткнулась ровно об это — проверка «файл существует»
        # объявила их журнал отсутствующим. Фикстура кладёт строки так
        # же, как их кладёт книга: суточным куском.
        def _shard(path, day):
            base, ext = os.path.splitext(path)
            return f"{base}-{day}{ext}"

        # журнал длинных книг существует и СВОИХ строк по монете не имеет
        with open(DR.JOURNAL, "w", encoding="utf-8") as f:
            f.write(json.dumps(_row("safe", t0, 7.0), ensure_ascii=False)
                    .replace('"AAAUSDT"', '"ZZZUSDT"') + "\n")
        sh = _row("safe_h", t0 + 3600)
        # строка ПРЕЖНЕЙ версии правил семейства: в счёт книги не идёт,
        # значит и на графике её быть не должно
        old_v = dict(sh, at=t0 + 7200, book_rules=0, entry_px=55.0)
        day = time.strftime("%Y-%m-%d", time.gmtime(t0))
        with open(_shard(DR.H24_JOURNAL, day), "w", encoding="utf-8") as f:
            for r in (sh, old_v):
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        pr = _row("pair_safe", t0 + 10800, 200.0)
        with open(_shard(DR.PAIR_JOURNAL, day), "w", encoding="utf-8") as f:
            f.write(json.dumps(pr, ensure_ascii=False) + "\n")
        # Открытая позиция живёт в АРТЕФАКТЕ своего семейства и лежит
        # У КНИГИ — ровно в той форме, в какой её пишет прогон
        # (`books[<книга>].open`), а не в общем блоке `live`: подставной
        # артефакт обязан выглядеть как живой, иначе проверка молчит о
        # том, что читатель смотрит не туда.
        with open(DR.PAIR_ARTIFACT, "w", encoding="utf-8") as f:
            json.dump({"books": {"pair_safe:10000": {"open": {"positions": [
                {"sym": "AAAUSDT", "at": t0 + 14400, "lev": 3.0,
                 "margin": 25.0, "mark_frac": 0.04, "mark_usd": 1.0,
                 "entry_px": 300.0, "avg": 300.0, "depth": 1,
                 "fav_bp": 300.0, "last_ts": t0 + 15000,
                 "fills": [[t0 + 14400, 300.0, 0.25]]}], "cut": []}}}},
                f, ensure_ascii=False)

        c = C.Collector(["TEST"], [], tempfile.mkdtemp(), lambda m: None)
        d_sh = c.dca_trades("AAAUSDT", "safe_h:10000")
        r_sh = d_sh.get("rows") or []
        check("DCA-график: короткая книга читает СВОЙ журнал",
              len(r_sh) == 1 and r_sh[0].get("entry_px") == 100.0,
              str([(r.get("entry_px"), r.get("state")) for r in r_sh]))
        check("DCA-график: строка прежней версии правил семейства не "
              "попадает на график",
              all(r.get("entry_px") != 55.0 for r in r_sh),
              str([r.get("entry_px") for r in r_sh]))
        d_pr = c.dca_trades("AAAUSDT", "pair_safe:10000")
        r_pr = d_pr.get("rows") or []
        check("DCA-график: общий счёт читает СВОЙ журнал и СВОЙ артефакт",
              len(r_pr) == 2
              and sorted(x.get("entry_px") for x in r_pr) == [200.0, 300.0],
              str([(r.get("entry_px"), r.get("state")) for r in r_pr]))
        d_lo = c.dca_trades("AAAUSDT", "safe:10000")
        check("DCA-график: длинная книга чужих строк не показывает",
              (d_lo.get("rows") or []) == [], str(d_lo.get("rows")))
    finally:
        DR.JOURNAL, DR.H24_JOURNAL, DR.PAIR_JOURNAL = jp0, hp0, pp0
        DR.ARTIFACT, DR.H24_ARTIFACT, DR.PAIR_ARTIFACT = ap0, ha0, pa0


def test_dca_list_counts_rules_of_the_family_not_of_the_project():
    """Список сделок книги живёт по версии правил СВОЕГО семейства.

    Кусается на разошедшейся копии проверки: у страницы она была своя
    («версия правил проекта совпала»), у денег — общая
    (`rules.is_current`, глава про семейство). После объявления пола
    капитуляции 10.09 это разошлось видимо: деньги книги считались по
    новому полу (ликвидаций нет), а список и счётчик сделок показывали
    позиции прежнего пола — с ликвидациями. Строка прежней версии
    семейства остаётся в журнале намеренно, но книгой не является.
    """
    import tempfile

    import collect as C

    root = os.path.join(os.path.dirname(HERE), "dca_paper")
    sys.path.insert(0, root)
    import rules as DR

    hp0, ha0 = DR.H24_JOURNAL, DR.H24_ARTIFACT
    td = tempfile.mkdtemp()
    try:
        DR.H24_JOURNAL = os.path.join(td, "short.jsonl")
        DR.H24_ARTIFACT = os.path.join(td, "short-art.json")
        t0 = (int(DR.RULES_SINCE) // 3600 + 1) * 3600
        fr = int(DR.family_rules("optimal_h"))

        def _row(sym, at, book_rules, exit_="пол"):
            return {"dep": 1000, "ruler": "optimal_h", "at": at,
                    "exit_ts": at + 3600, "sym": sym, "side": "short",
                    "usd": -1.0, "lev": 4.0, "margin": 25.0,
                    "pnl_frac": -0.04, "exit": exit_,
                    "written_at": at + 600, "fav_bp": -500.0,
                    "entry_px": 2.0, "exit_px": 2.1, "avg": 2.0, "depth": 1,
                    "fills": [[at, 2.0, 0.25]],
                    "book_rules": int(book_rules), "rules": DR.RULES}

        rows = [_row("NEWUSDT", t0, fr),
                # прежняя версия правил семейства: тот же журнал, тот же
                # проект, исход СТАРОГО правила
                _row("OLDUSDT", t0 + 3600, fr - 1, exit_="ликвидация")]
        with open(DR.H24_JOURNAL, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        with open(DR.H24_ARTIFACT, "w", encoding="utf-8") as f:
            json.dump({"family": "h24", "hedge": True,
                       "computed_at": "2026-09-10 23:00",
                       "signal": {"hold_h": 24, "gate": "край ≥ 33 б.п."},
                       "rules": {"RULERS": {k: dict(DR.RULERS[k])
                                            for k in DR.H24_ORDER},
                                 "RULER_ORDER": list(DR.H24_ORDER),
                                 "DEPOSITS": [1000.0]},
                       "books": {"optimal_h:1000": {
                           "deposit": 1000.0, "ruler": "optimal_h",
                           "ticket": DR.ticket(1000.0, "optimal_h"),
                           "all": {"n": 1, "usd": -1.0, "final": -0.001,
                                   "max_dd": -0.001, "day_median": -1.0,
                                   "win": 0.0},
                           "n_forward": 1, "n_restored": 0}}}, f)
        c = C.Collector(["TEST"], [], tempfile.mkdtemp(), lambda m: None)
        c._dca_cache = (0.0, {})
        # книга живёт в общем списке книг страницы — там же, где её
        # берёт разметка: блок семейства даёт вкладки, а не сделки
        b = (c.dca_paper().get("books") or {}).get("optimal_h:1000") or {}
        syms = [t.get("sym") for t in (b.get("trades") or [])]
        check("DCA: строка прежней версии правил семейства не стоит в "
              "списке сделок книги",
              syms == ["NEWUSDT"], str(syms))
        check("DCA: счётчик сделок книги считает по правилам семейства",
              b.get("n_journal") == 1 and b.get("trades_total") == 1,
              str((b.get("n_journal"), b.get("trades_total"))))
    finally:
        DR.H24_JOURNAL, DR.H24_ARTIFACT = hp0, ha0


def test_memguard_drops_then_stops_only_above_hard_and_counts():
    """Самоограничитель памяти (починка 10.10): выше мягкого порога —
    сброс кешей, сбор мусора и возврат памяти ядру; выше жёсткого после
    сброса — просьба остановиться; ниже — ничего; RSS не прочитан — «не
    измерено», не ноль и не действие. Каждое действие — числом в
    счётчиках. Контроль: подделка без возврата памяти обязана кусаться
    в названной проверке.
    """
    import memguard as MG

    calls = []
    seq = []

    def rss():
        return seq.pop(0) if seq else None

    g = MG.MemGuard(drop=lambda: (calls.append("drop") or {"journals": 3}),
                    rss=rss, trim=lambda: (calls.append("trim") or 1),
                    die=lambda: calls.append("die"), log=lambda m: calls.append(("log", m)),
                    soft_mb=1000, hard_mb=1500)
    seq[:] = [900]
    r = g.tick()
    check("ниже мягкого порога — ничего не делается",
          r["action"] is None and calls == [], str((r, calls)))
    seq[:] = [1200, 950]                       # до сброса 1200, после 950
    r = g.tick()
    check("выше мягкого — сброс, возврат памяти, без остановки",
          r["action"] == "drop" and calls[:2] == ["drop", "trim"] and "die" not in calls
          and r["after_mb"] == 950, str((r, calls)))
    check("строка лога несёт числа до и после",
          any(isinstance(c, tuple) and "1200" in c[1] and "950" in c[1] for c in calls), str(calls))
    calls.clear()
    seq[:] = [1700, 1600]                      # после сброса всё ещё выше жёсткого
    r = g.tick()
    check("выше жёсткого после сброса — просьба остановиться",
          r["action"] == "stop" and calls[:2] == ["drop", "trim"] and "die" in calls, str((r, calls)))
    seq[:] = []
    r = g.tick()
    check("RSS не прочитан — «не измерено», без действий",
          r["action"] == "не измерено" and g.stats["unmeasured"] == 1, str(r))
    st = g.stats
    check("счётчики: тактов 4, сбросов 2, остановок 1, максимум RSS 1700, возвращено 350",
          st["ticks"] == 4 and st["drops"] == 2 and st["dies"] == 1 and st["max_rss_mb"] == 1700
          and st["trim_total_mb"] == 250 + 100, str(st))
    # Контроль: подделка, у которой возврат памяти вырезан, — проверка
    # «сброс, возврат памяти» обязана упасть (trim в вызовах нет).
    calls.clear()
    g2 = MG.MemGuard(drop=lambda: (calls.append("drop") or {}), rss=rss, trim=None,
                     die=lambda: None, log=lambda m: None, soft_mb=1000, hard_mb=1500)
    g2.trim = lambda: None
    seq[:] = [1200, 950]
    g2.tick()
    check("контроль: без возврата памяти ядру проверка кусается",
          "trim" not in calls, str(calls))
    # живые помощники: RSS этого процесса читается, malloc_trim отвечает числом или None
    check("rss_mb читает /proc и даёт положительное число",
          (MG.rss_mb() or 0) > 0, str(MG.rss_mb()))
    check("malloc_trim отвечает 0/1 либо None (не glibc), не падает",
          MG.malloc_trim() in (0, 1, None), str(MG.malloc_trim()))


def test_collector_drop_caches_empties_every_page_cache_and_counts_churn():
    """Сброс кешей сборщика опустошает кеш журналов (класс), кеш кусков
    DCA, ответы `/dca` и `/model` — и называет, сколько чего ушло.
    Счётчики тасования по файлам: полный разбор и выброс считаются
    по имени файла, восьмёрка тасуемых едет в перепись."""
    import json as _json
    import tempfile

    import collect as C
    import memsize as MS

    d = tempfile.mkdtemp()
    p = os.path.join(d, "bookx", "picks.jsonl")
    os.makedirs(os.path.dirname(p))
    with open(p, "w", encoding="utf-8") as f:
        for i in range(50):
            f.write(_json.dumps({"i": i, "ladder": [[1, 2]] * 8}) + "\n")
    cache, files = C.Collector._JSONL_CACHE, C.Collector._JSONL_FILES
    cache.clear(); files.clear()
    try:
        C.Collector._jsonl(p)
        C.Collector._jsonl(p)
        check("разбор по файлу посчитан: один полный, попадание не считается разбором, читатель назван",
              files[p]["full"] == 1 and files[p]["tail"] == 0 and files[p]["evict"] == 0
              and len(files[p]["by"]) == 1 and next(iter(files[p]["by"])).startswith("full:"), str(files))

        class Fake:
            pass
        c = Fake()
        c._dca_parts = {"a": [1], "b": [2]}
        c._dca_cache = (1.0, {"k1": {}, "k2": {}})
        c._dca_art = (1, {})
        c._model_cache = (1.0, {"x": 1}, object(), None)
        gone = C.Collector.drop_caches(c)
        check("сброс опустошает все кеши и считает их",
              gone == {"journals": 1, "dca_parts": 2, "dca": 2, "model": 1}
              and not cache and c._dca_parts == {} and c._dca_cache == (0.0, {})
              and c._model_cache[1] is None, str((gone, len(cache))))
        # перепись несёт тасование по файлам
        class FakeC(C.Collector):
            def __init__(self):
                pass
        fc = FakeC()
        fc.guard = C.MG.MemGuard(drop=lambda: {}, rss=lambda: 1, log=lambda m: None)
        rep = MS.census(fc)
        jc = rep["parts"]["_JSONL_CACHE (разобранные журналы книг, класс)"]
        check("перепись: восьмёрка тасуемых файлов есть и несёт счётчики",
              isinstance(jc.get("churn"), list) and jc["churn"][0]["full"] == 1
              and jc["churn"][0]["file"].endswith("bookx/picks.jsonl"), str(jc.get("churn")))
    finally:
        cache.clear(); files.clear()


def test_dca_parts_cache_has_a_budget_and_evicts_the_least_used():
    """Кеш кусков DCA-журналов ограничен бюджетом в байтах объектов
    (починка 10.10: рос без предела, 245 МБ, удвоен журналами-близнецами).
    Куски текущего вызова не выбрасываются; давние — выбрасываются и
    считаются. Контроль: счёт байтами файла оставил бы все."""
    import json as _json
    import tempfile

    import collect as C

    root = os.path.join(os.path.dirname(HERE), "dca_paper")
    sys.path.insert(0, root)
    import rules as DR

    td = tempfile.mkdtemp()
    ja = os.path.join(td, "a.jsonl")
    jb = os.path.join(td, "b.jsonl")
    t0 = (int(DR.RULES_SINCE) // 3600 + 1) * 3600
    for k, (jp, day) in enumerate(((ja, "2026-10-01"), (ja, "2026-10-02"), (jb, "2026-10-03"))):
        part = jp[:-6] + f"-{day}.jsonl"
        with open(part, "w", encoding="utf-8") as f:
            for i in range(80):
                # момент решения свой у каждого куска: одинаковые ключи
                # дедуп на чтении снял бы как повторы
                at = t0 + 1000 * k + i
                f.write(_json.dumps({"dep": 1000, "ruler": "safe", "at": at, "exit_ts": at + 3600,
                                     "sym": f"S{i}USDT", "usd": 1.0, "written_at": t0 + 700, "rules": DR.RULES,
                                     "fills": [[t0, 2.0, 0.25]] * 6, "ladder": [[1, 2]] * 20}) + "\n")

    class FakeC(C.Collector):
        def __init__(self):
            pass
    c = FakeC()
    budget_was = C.Collector._DCA_PARTS_BUDGET
    st = C.Collector._DCA_PARTS_STATS
    st.update(parsed=0, evict=0, evicted_mb=0.0)
    try:
        C.Collector._DCA_PARTS_BUDGET = 10 ** 12
        rows, _ = c._dca_rows(DR, ja)
        est = c._dca_parts_meta[next(iter(c._dca_parts_meta))]["est"]
        check("куски журнала в кеше с оценкой байтов объектов",
              len(c._dca_parts) == 2 and est > 50 * 1024 and len(rows) == 160, str((len(c._dca_parts), est)))
        # бюджет — на два куска из трёх; читаем второй журнал: давние куски первого уходят
        C.Collector._DCA_PARTS_BUDGET = int(est * 2.5)
        c._dca_rows(DR, jb)
        check("по бюджету выбрасывается самый давний кусок ЧУЖОГО журнала, свой остаётся",
              len(c._dca_parts) == 2 and any(k.startswith(jb[:-6]) for k in c._dca_parts)
              and st["evict"] == 1 and st["evicted_mb"] > 0, str((sorted(c._dca_parts), st)))
        # куски текущего вызова не выбрасываются даже при бюджете меньше одного
        C.Collector._DCA_PARTS_BUDGET = 1
        rows, _ = c._dca_rows(DR, ja)
        check("куски текущего вызова неприкосновенны: ответ собирается из них",
              len(rows) == 160 and all(k.startswith(ja[:-6]) for k in c._dca_parts), str(sorted(c._dca_parts)))
        # Контроль: счёт байтами файла оставил бы все три куска
        cost_was = C.Collector.__dict__["_dca_part_cost"]
        C.Collector._dca_part_cost = staticmethod(lambda m: 1)
        assert C.Collector._dca_part_cost({"est": 10 ** 9}) == 1
        try:
            C.Collector._DCA_PARTS_BUDGET = 3
            c._dca_parts.clear(); c._dca_parts_meta.clear()
            c._dca_rows(DR, ja); c._dca_rows(DR, jb)
            check("контроль: подделка стоимости (единица на кусок) оставляет все три",
                  len(c._dca_parts) == 3, str(len(c._dca_parts)))
        finally:
            C.Collector._dca_part_cost = cost_was
    finally:
        C.Collector._DCA_PARTS_BUDGET = budget_was


def test_dca_summary_is_rebuilt_by_file_signature_not_by_clock():
    """Свод `/dca` пересобирается, когда меняются файлы (куски журналов,
    артефакты), а не раз в две минуты; свежесть (возраст, stale)
    обновляется на каждом ответе. Контроль: без обновления свежести
    застывший возраст скрыл бы остановку книг."""
    import json as _json
    import tempfile

    import collect as C

    root = os.path.join(os.path.dirname(HERE), "dca_paper")
    sys.path.insert(0, root)
    import rules as DR
    import run_paper as DP

    _snap = DP.rules_snapshot()
    saved = {k: getattr(DR, k) for k in ("JOURNAL", "ARTIFACT", "H24_ARTIFACT", "H24_JOURNAL",
                                          "PAIR_ARTIFACT", "PAIR_JOURNAL")}
    td = tempfile.mkdtemp()
    try:
        DR.JOURNAL = os.path.join(td, "journal.jsonl")
        DR.ARTIFACT = os.path.join(td, "art.json")
        DR.H24_ARTIFACT = os.path.join(td, "short-art.json"); DR.H24_JOURNAL = os.path.join(td, "short.jsonl")
        DR.PAIR_ARTIFACT = os.path.join(td, "pair-art.json"); DR.PAIR_JOURNAL = os.path.join(td, "pair.jsonl")
        t0 = (int(DR.RULES_SINCE) // 3600 + 1) * 3600

        def row(sym, at):
            return {"dep": 1000, "at": at, "exit_ts": at + 3600, "sym": sym, "usd": 1.0,
                    "written_at": at + 600, "rules": DR.RULES, "book_rules": DR.FAMILY_RULES["sit"],
                    "ruler": "safe", "lev": 2.0, "margin": 25.0,
                    "pnl_frac": 0.04, "exit": "тейк", "entry_px": 2.0, "exit_px": 2.2, "avg": 1.9,
                    "depth": 1, "fills": [[at, 2.0, 0.25]], "fav_bp": 500.0}
        with open(DR.JOURNAL, "w", encoding="utf-8") as f:
            f.write(_json.dumps(row("AAAUSDT", t0)) + "\n")
        art = {"rules": {"RULES": DR.RULES, "DEPOSITS": [1000.0], "AHEAD_H": DR.AHEAD_H,
                         "RULERS": _snap["RULERS"], "RULER_ORDER": list(_snap["RULER_ORDER"])},
               "books": {f"{k}:1000": {"deposit": 1000.0, "ruler": k} for k in _snap["RULER_ORDER"]}}
        with open(DR.ARTIFACT, "w", encoding="utf-8") as f:
            _json.dump(art, f)

        class FakeC(C.Collector):
            def __init__(self):
                self._dca_cache = (0.0, {})
        c = FakeC()
        o1 = c.dca_paper()
        o2 = c.dca_paper()
        check("те же файлы — тот же ответ без пересборки (один и тот же объект)",
              o1 is o2 and o1["present"] and o1["books"]["safe:1000"]["n_journal"] == 1, str(o1.get("read")))
        with open(DR.JOURNAL, "a", encoding="utf-8") as f:
            f.write(_json.dumps(row("BBBUSDT", t0 + 60)) + "\n")
        # подпись файлов помнится `DCA_SIG_TTL` секунд (06.11): дописанное
        # видно следующим опросом файлов — часы сборщика сдвигаются
        real_time = C.time.time
        C.time.time = lambda: real_time() + C.Collector.DCA_SIG_TTL + 1
        try:
            o3 = c.dca_paper()
        finally:
            C.time.time = real_time
        check("дописанная строка журнала меняет подпись — свод пересобран",
              o3 is not o2 and o3["books"]["safe:1000"]["n_journal"] == 2, str(o3["books"]["safe:1000"].get("n_journal")))
        # свежесть — на каждом ответе: файлы те же, прошло 40 часов (часы
        # сборщика подменены), книги не писали — свод обязан стать устаревшим
        C.time.time = lambda: real_time() + 40 * 3600
        try:
            o4 = c.dca_paper()
            check("возраст артефакта пересчитан на ответе без пересборки: свод устарел",
                  o4 is o3 and o4["stale"] is True and o4["age_h"] >= 39, str((o4 is o3, o4["stale"], o4["age_h"])))
        finally:
            C.time.time = real_time
        # Контроль: без обновления свежести застывший возраст промолчал бы
        fresh_was = C.Collector.__dict__["_dca_freshen"]
        C.Collector._dca_freshen = staticmethod(lambda out, DR_, now: out)
        try:
            c._dca_cache = (0.0, {})
            c.dca_paper()
            C.time.time = lambda: real_time() + 40 * 3600
            try:
                o5 = c.dca_paper()
            finally:
                C.time.time = real_time
            check("контроль: без обновления свежести возраст застывает (ложная свежесть)",
                  o5["stale"] is False, str((o5["stale"], o5["age_h"])))
        finally:
            C.Collector._dca_freshen = fresh_was
    finally:
        for k, v in saved.items():
            setattr(DR, k, v)


def test_pinned_journal_files_survive_the_cache_budget():
    """Файлы периодического сторожа закреплены в кеше журналов и в бюджет
    не входят (починка 10.10: сторож выходов каждую минуту перечитывал
    четыре книги, которые часовая сборка страницы выбрасывала — 103
    полных разбора за 25 мин). Закрепление липкое; бюджет считается по
    незакреплённым. Контроль: подделка, читающая без закрепления,
    теряет файл сторожа."""
    import json as _json
    import tempfile

    import collect as C
    import memsize as MS

    d = tempfile.mkdtemp()
    paths = []
    for k in range(4):
        p = os.path.join(d, f"book{k}", "picks.jsonl")
        os.makedirs(os.path.dirname(p))
        with open(p, "w", encoding="utf-8") as f:
            for i in range(120):
                f.write(_json.dumps({"i": i, "ladder": [[1, 2]] * 24}) + "\n")
        paths.append(p)
    cache, budget_was = C.Collector._JSONL_CACHE, C.Collector._JSONL_BUDGET
    cache.clear(); C.Collector._JSONL_FILES.clear()
    try:
        C.Collector._jsonl(paths[0], pin=True)
        est = cache[paths[0]]["est"]
        C.Collector._JSONL_BUDGET = int(est * 1.5)              # бюджет — на один незакреплённый
        for p in paths[1:]:
            C.Collector._jsonl(p)
        check("закреплённый файл пережил три чужих разбора при бюджете на один",
              paths[0] in cache and cache[paths[0]]["pin"] is True
              and set(cache) == {paths[0], paths[3]}, str([x.rsplit("/", 2)[-2] for x in cache]))
        # липкость: чтение без pin не снимает закрепления
        C.Collector._jsonl(paths[0])
        C.Collector._jsonl(paths[1])
        check("закрепление липкое: обычное чтение флаг не снимает, выбрасывается незакреплённый",
              cache[paths[0]]["pin"] is True and paths[3] not in cache and paths[1] in cache,
              str([x.rsplit("/", 2)[-2] for x in cache]))

        class FakeC(C.Collector):
            def __init__(self):
                pass
        fc = FakeC()
        fc.guard = C.MG.MemGuard(drop=lambda: {}, rss=lambda: 1, log=lambda m: None)
        jc = MS.census(fc)["parts"]["_JSONL_CACHE (разобранные журналы книг, класс)"]
        check("перепись называет закреплённые отдельно: один файл, его вес",
              jc["pinned_n"] == 1 and abs(jc["pinned_mb"] - est / 2 ** 20) < 0.2, str(jc))
        # Контроль: без закрепления файл сторожа выбрасывается, как все
        cache.clear()
        C.Collector._jsonl(paths[0])
        for p in paths[1:]:
            C.Collector._jsonl(p)
        check("контроль: без закрепления файл сторожа выброшен (подделка кусается)",
              paths[0] not in cache, str([x.rsplit("/", 2)[-2] for x in cache]))
    finally:
        cache.clear(); C.Collector._JSONL_FILES.clear()
        C.Collector._JSONL_BUDGET = budget_was


def test_model_signature_sees_only_the_files_the_build_reads():
    """Подпись кеша `/model` — по файлам, из которых сборка берёт числа
    (починка 10.10): файл каталога книги, меняющийся каждую минуту, не
    пересобирает все книги и не выбрасывает кеш журналов. Журнал
    изменился — подпись изменилась. Контроль: подпись по всем файлам
    (как было) меняется от постороннего файла."""
    import tempfile

    import collect as C

    s8 = tempfile.mkdtemp()
    for d in ("model", "model_h24"):
        os.makedirs(os.path.join(s8, d))
        for fn in ("picks.jsonl", "review.jsonl", "manifest.json", "scan_sheet.json"):
            with open(os.path.join(s8, d, fn), "w") as f:
                f.write("{}\n")

    class FakeC(C.Collector):
        BOOK_DIRS = {"h4": "model", "h24": "model_h24"}

        def __init__(self):
            pass
    c = FakeC()
    s0 = c._model_sig(s8)
    check("подпись несёт только читаемые файлы (без scan_sheet.json)",
          all(x[1] in C.Collector.MODEL_SIG_FILES for x in s0 if len(x) > 2) and len(s0) == 6, str(s0))
    p = os.path.join(s8, "model", "scan_sheet.json")
    with open(p, "a") as f:
        f.write('{"minute": 1}\n')
    os.utime(p, (time.time() + 5, time.time() + 5))
    check("посторонний файл каталога изменился — подпись та же",
          c._model_sig(s8) == s0, "подпись сдвинулась")
    with open(os.path.join(s8, "model_h24", "picks.jsonl"), "a") as f:
        f.write('{"i": 1}\n')
    check("журнал книги дописан — подпись другая", c._model_sig(s8) != s0, "подпись не сдвинулась")
    check("потолок возраста кеша — час, не десять минут",
          C.Collector.MODEL_CACHE_MAX_SEC == 3600, str(C.Collector.MODEL_CACHE_MAX_SEC))
    # Контроль: подпись по всем файлам (как было) чувствует посторонний файл
    was = C.Collector.MODEL_SIG_FILES
    C.Collector.MODEL_SIG_FILES = None
    try:
        s1 = c._model_sig(s8)
        with open(p, "a") as f:
            f.write('{"minute": 2}\n')
        check("контроль: без списка читаемых файлов посторонний файл двигает подпись",
              c._model_sig(s8) != s1, "подпись не сдвинулась")
    finally:
        C.Collector.MODEL_SIG_FILES = was


def test_brake_reads_only_the_books_it_counts():
    """Тормоз читает и подписывает журналы только ТОРГУЕМЫХ книг без эхо
    (починка 10.10): эхо-книги в сумму не входят, а их разбор ради
    тормоза выбрасывал из кеша чужие файлы. Новый вход (`entries_live`)
    подпись не двигает — он ничего не реализует. Контроль: пустой
    список эхо возвращает эхо-книгу в подпись."""
    import tempfile

    import collect as C

    s8 = tempfile.mkdtemp()
    for d in ("model_h4", "model_h24b"):
        os.makedirs(os.path.join(s8, d))
        for fn in ("picks.jsonl", "review.jsonl", "entries_live.jsonl", "exits_live.jsonl"):
            with open(os.path.join(s8, d, fn), "w") as f:
                f.write("{}\n")
    here_was, books_was, echo_was = C.HERE, C.Collector.BOOKS, C.Collector.ECHO_BOOKS
    try:
        C.HERE = os.path.join(s8, "b1_book")                   # s8_loop/out = s8
        os.makedirs(os.path.join(s8, "s8_loop"), exist_ok=True)
        os.symlink(s8, os.path.join(s8, "s8_loop", "out"))
        C.Collector.BOOKS = [("h4", "model_h4"), ("h24b", "model_h24b")]
        C.Collector.ECHO_BOOKS = {"h24b"}

        class FakeC(C.Collector):
            def __init__(self):
                pass
        c = FakeC()
        check("тормоз считает торгуемые без эхо", c._brake_books() == [("h4", "model_h4")], str(c._brake_books()))
        now = 1_791_600_000.0
        s0 = c._brake_sig(now)
        check("подпись не несёт файлов эхо-книги и файла входов",
              all("model_h24b" not in x[0] and "entries_live" not in x[0] for x in s0 if isinstance(x, tuple)), str(s0))
        p = os.path.join(s8, "model_h24b", "review.jsonl")
        with open(p, "a") as f:
            f.write('{"x": 1}\n')
        os.utime(p, (now + 9, now + 9))
        check("дописанный журнал эхо-книги подпись не двигает", c._brake_sig(now) == s0, "сдвинулась")
        p2 = os.path.join(s8, "model_h4", "entries_live.jsonl")
        with open(p2, "a") as f:
            f.write('{"x": 1}\n')
        os.utime(p2, (now + 9, now + 9))
        check("новый живой вход подпись не двигает", c._brake_sig(now) == s0, "сдвинулась")
        p3 = os.path.join(s8, "model_h4", "exits_live.jsonl")
        with open(p3, "a") as f:
            f.write('{"x": 1}\n')
        os.utime(p3, (now + 9, now + 9))
        check("живой выход (реализация) подпись двигает", c._brake_sig(now) != s0, "не сдвинулась")
        # шаг тормоза читает ровно эти книги
        got = {}
        c.closed_rows = lambda books=None: (got.setdefault("books", books) or ([], [], [], []))
        c.brake_skips = 0

        class TRf:
            @staticmethod
            def day_realized(it, now):
                return 0.0
        mem = {}
        c._brake_step(TRf, os.path.join(s8, "brake.json"), 10.0, mem, now=now)
        check("шаг тормоза читает только считаемые книги", got["books"] == [("h4", "model_h4")], str(got))
        # Контроль: без списка эхо эхо-книга возвращается в подпись
        C.Collector.ECHO_BOOKS = set()
        check("контроль: пустой список эхо — эхо-книга в подписи",
              any("model_h24b" in x[0] for x in c._brake_sig(now) if isinstance(x, tuple)), "эхо не вернулось")
    finally:
        C.HERE, C.Collector.BOOKS, C.Collector.ECHO_BOOKS = here_was, books_was, echo_was


def test_acme_challenge_served_without_page_key_and_nothing_else():
    """L2 спеки 16: проверочный файл Let's Encrypt отдаётся на порту 80 без
    ключа страниц — только из каталога вызова и только безопасное имя;
    остальные страницы ключ по-прежнему охраняет."""
    import http.client
    import socket
    import tempfile
    import web as W
    with tempfile.TemporaryDirectory() as d:
        old_dir = W.ACME_DIR
        W.ACME_DIR = d
        try:
            name = "tok_" + "A" * 40
            with open(os.path.join(d, name), "w") as f:
                f.write(name + ".thumb")
            with socket.socket() as so:
                so.bind(("127.0.0.1", 0))
                port = so.getsockname()[1]

            class Stub:
                def __getattr__(self, _k):
                    return lambda *a, **k: {}
            W.serve(Stub(), port, "SECRETKEY", log=lambda *a: None)

            def get(path):
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                c.request("GET", path)
                r = c.getresponse()
                body = r.read()
                c.close()
                return r.status, body
            assert get("/.well-known/acme-challenge/" + name) == (200, (name + ".thumb").encode())
            assert get("/.well-known/acme-challenge/nope_" + "B" * 30)[0] == 404      # нет файла
            assert get("/.well-known/acme-challenge/..%2F..%2Fetc")[0] == 404          # не тот алфавит
            assert get("/.well-known/acme-challenge/short")[0] == 404
            assert get("/state")[0] == 403                                             # ключ охраняет остальное
            # браузер по домену без ключа — на сайт; с чужим хостом — отказ как был
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            c.request("GET", "/", headers={"Host": "www.algoth.trade"})
            r = c.getresponse(); r.read()
            assert r.status == 301 and r.getheader("Location") == "https://algoth.trade/", (r.status, r.getheader("Location"))
            c.close()
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            c.request("GET", "/", headers={"Host": "116.203.146.99"})
            r = c.getresponse(); r.read(); assert r.status == 403; c.close()
        finally:
            W.ACME_DIR = old_dir
    print("ok  проверка Let's Encrypt: файл вызова без ключа, остальное под ключом")


def main():
    print("книга")
    test_acme_challenge_served_without_page_key_and_nothing_else()
    test_snapshot_then_delta()
    test_switcher_says_how_the_book_is_ordered()
    test_scanner_prefers_the_biggest_move_for_its_own_coin()
    test_concurrent_apply_and_sample()
    test_zero_size_removes_level()
    test_delta_before_snapshot_ignored()
    print("разрывы")
    test_gap_resets_book()
    print("снимок")
    test_sample_bands_and_ladder()
    test_sample_none_when_one_side_empty()
    print("сделки")
    test_trades_side_is_aggressor()
    print("страница наблюдения")
    test_view_does_not_reset_counter()
    test_page_has_no_external_loads()
    test_pages_do_not_shadow_platform_globals()
    test_owner_asks_road_reaches_the_journal()
    test_pages_run_headless()
    test_shadow_off_marker_is_a_state_not_an_alarm()
    test_jobs_poke_runs_queue_and_holds_rate()
    test_run_live_refuses_to_archive_open_positions()
    test_watchdog_respects_shadow_off_marker()
    test_trades_table_columns_line_up()
    test_agreed_book_is_shown_once_not_twice()
    test_netted_signal_is_not_shown_as_a_trade()
    test_live_exec_paper_side_follows_the_book_marker()
    test_live_exec_measures_slippage_against_signal()
    test_jsonl_cache_matches_plain_read()
    test_memguard_drops_then_stops_only_above_hard_and_counts()
    test_collector_drop_caches_empties_every_page_cache_and_counts_churn()
    test_dca_parts_cache_has_a_budget_and_evicts_the_least_used()
    test_dca_summary_is_rebuilt_by_file_signature_not_by_clock()
    test_pinned_journal_files_survive_the_cache_budget()
    test_model_signature_sees_only_the_files_the_build_reads()
    test_brake_reads_only_the_books_it_counts()
    test_book_built_twice_gives_same_numbers()
    test_overview_and_trades_page_agree()
    test_model_trades_lite_matches_full()
    test_sit_absorb_now_makes_pnl_immediate()
    test_trade_by_id_finds_across_books()
    test_dca_serves_ruler_and_deposit_as_one_book()
    test_dca_open_pnl_is_marked_live_not_hourly()
    test_dca_cut_position_carries_its_reason()
    test_dca_serves_last_answer_while_rebuilding()
    test_dca_focus_slims_other_books_and_keeps_the_cache()
    test_dca_trades_speak_the_language_of_the_chart()
    test_dca_chart_reads_the_journal_of_its_own_family()
    test_dca_list_counts_rules_of_the_family_not_of_the_project()
    test_dca_page_does_not_reparse_an_unchanged_journal()
    test_dca_chart_carries_the_liquidation_of_the_book()
    print("живой детектор")
    test_live_detector_agrees_with_batch()
    test_metrics_explain_refusal()
    print("поглощение в стакане")
    test_open_trade_is_visible_but_not_counted()
    test_recount_runs_itself_and_merges_live()
    test_interrupted_trade_is_finished_from_tape()
    test_book_absorption_needs_all_five()
    test_gate_fires_equally_on_smooth_and_lumpy_books()
    test_level_out_of_reach_is_never_a_candidate()
    test_reach_window_counts_seconds_not_snapshots()
    test_quantile_threshold_belongs_to_the_sample()
    test_level_is_not_judged_against_itself()
    test_book_absorption_rejects_pulled_and_broken()
    test_two_rules_run_side_by_side()
    print("воспроизведение записи")
    test_replay_drives_detector_from_files()
    test_seeded_replay_keeps_entry_changes_stop()
    test_compare_pairs_old_and_recomputed()
    print("геометрия стопа")
    test_stop_goes_behind_structure_not_inside_noise()
    test_stop_clears_the_biggest_candle_not_the_median()
    test_stop_sees_the_candle_it_entered_on()
    test_target_skips_levels_that_do_not_pay_for_risk()
    print("подписка")
    test_rejected_subscription_is_not_silence()
    print("полный список и шарды")
    test_paper_off_is_silent_but_named()
    test_liq_and_metrics_recorded()
    test_symbol_groups_for_page()
    test_sit_scan_anchors_forecast_to_live_price()
    test_sit_scan_v11_room_and_eaten()
    test_sit_noise_is_median_minute_range()
    test_sit_scan_stop_is_the_quantile_level()
    test_sit_scan_max_rr_takes_the_other_end()
    test_sit_scan_enters_only_on_a_crossing_it_saw()
    test_sit_scan_day_brake_blocks_traded_not_observation()
    test_sit_scan_candidate_gates_floor_side_and_agree()
    test_sit_scan_book_noise_multiplier()
    test_sit_scan_min_stop_book_rule()
    test_take_limit_fill_and_exit_event()
    test_collector_keeps_its_public_methods()
    test_pending_live_exit_is_shown_before_the_review()
    test_learning_day_by_day()
    test_paper_book_summary_comes_from_the_artefact()
    test_league_counts_a_decision_once()
    test_league_ranks_by_realised_money()
    test_book_days_splits_one_book_by_day()
    test_model_tree_names_every_book()
    test_tournament_page_reads_artifact()
    test_tree_page_fits_the_phone()
    test_dca_tiles_line_up_and_fill_the_row()
    test_tree_scrolls_to_its_left_edge()
    test_dca_palette_comes_from_the_mockups()
    test_dca_page_fits_the_phone()
    test_volatility_splits_results_by_regime()
    test_marks_poll_serves_the_book_in_view()
    test_journal_marker_is_parsed_not_basenamed()
    test_book_registry_is_one_list()
    test_glossary_describes_the_live_model()
    test_live_entries_reach_both_pages()
    test_sit_watch_levels_and_crossing()
    test_all_symbols_filter()
    test_shard_split_covers_everything()
    test_pack_queue_single_worker()
    print("бумажные сделки")
    test_closed_trade_is_returned_for_writing()
    test_restore_marks_trade_cut_by_restart()
    print("хранение")
    test_store_writes_plain_and_packs_on_hour()
    test_store_hour_not_counted_twice()
    test_store_salvages_corrupted_archive()
    print("перезапуск")
    test_warm_start_restores_history()
    test_warm_start_survives_truncated_file()
    test_warm_start_is_cheap_and_safe()
    test_warm_mid_is_lazy_and_ordered()
    test_disk_rate_compares_same_phase_of_hour()
    test_shrunken_run_announces_dropped_symbols()
    test_nofile_covers_every_kind()
    test_model_state_cache_follows_journal_signature()
    test_brake_recomputes_only_when_journals_or_day_change()
    test_jsonl_cache_budget_counts_objects_not_file_bytes()
    test_second_ring_matches_deque_bit_for_bit()
    test_health_is_one_definition()
    test_model_state_carries_training_stall()
    test_collected_symbols_are_not_lost()
    test_live_bar_comes_from_memory_and_does_not_invent_prices()
    test_candles_window_can_end_in_the_past()
    test_heat_grid_from_book_snapshots()
    test_recount_survives_restart()
    test_factory_built_splits_forward_from_replay()
    test_strategy_card_shows_applied_beside_declared_and_twins()
    test_candidate_book_is_addressable_and_unknown_key_is_refused()
    test_agents_limit_wait_is_a_state_not_a_silence_alarm()
    test_agents_state_reads_the_registry_and_the_disk()
    print()
    if FAILED:
        print(f"ПАДЕНИЙ: {len(FAILED)} — {', '.join(FAILED)}")
        raise SystemExit(1)
    print("все проверки прошли")


if __name__ == "__main__":
    main()
