#!/usr/bin/env python3
"""
Сканер и снятая книга (архив 2026-12-28): пометка листа `archived`
закрывает книге ВХОДЫ и ничего больше.

Отрицательный контроль: убрать пометку из гейта мест (`free`) — тест
«снятая книга не входит» обязан упасть.

    .venv/bin/python research/b1_book/test_scan_archive.py
"""

import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

FAILS = []


def check(name, ok, detail=""):
    print(("ok  " if ok else "FAIL") + " " + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


class B:
    def __init__(self, px):
        self.px = px

    def best(self):
        return self.px * 0.9999, self.px * 1.0001


def test_archived_book_takes_no_entries_and_stays_watched():
    import collect as C
    col = C.Collector.__new__(C.Collector)
    col.books = {}
    col.log = lambda m: None
    col.sit_noise = lambda sym, now: 0.0
    col.brake_skips = 0
    d = tempfile.mkdtemp()
    try:
        rows = [{"sym": f"S{i}USDT", "fwd": 40.0, "mae": -40.0, "mfe": 90.0, "beta": 1.0, "px": 100.0}
                for i in range(30)]
        sheet = {"hour": "2026-12-28-10", "min_edge_bp": 22.0, "min_rr": 2.0, "min_disc_bp": 11.0,
                 "slots": 6, "written_at": 1000.0, "arms": {"gbm": rows}}
        for r in rows:
            col.books[r["sym"]] = B(100.0)
        want = [{"dir": "arc", "min_rr": 0.0, "slots": 6, "archived": True},
                {"dir": "liv", "min_rr": 0.0, "slots": 6}]
        books = {}
        for b in want:
            bd = os.path.join(d, b["dir"])
            os.makedirs(bd, exist_ok=True)
            books[bd] = {"dir": bd, "signalled": set(), "entered": set(), "pos": []}
        armed = set()
        # двигается только кандидат: общий ход всех имён есть волна, остаток вышел бы нулевым
        col.books[rows[0]["sym"]] = B(100.10)
        col._sit_scan(d, sheet, want, books, 1000.0, armed)
        col.books[rows[0]["sym"]] = B(99.80)
        col._sit_scan(d, sheet, want, books, 1005.0, armed)
        rd = lambda b: C.Collector._jsonl(os.path.join(d, b, "entries_live.jsonl"))   # noqa: E731
        check("живая книга вошла — фикстура действительно даёт вход", len(rd("liv")) > 0, "входа нет вовсе")
        check("снятая книга не входит", not rd("arc"), str([e.get("sym") for e in rd("arc")]))
        check("снятую книгу сторож ведёт по уровням, как прежде",
              C.sit_watched(want, d) == {os.path.join(d, "arc"), os.path.join(d, "liv")},
              str(C.sit_watched(want, d)))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_pages_name_archived_books_and_offer_only_live_ones():
    """Показ книг цикла после архива: кнопки — у живых, имена — у всех.

    Снятая книга читается по адресу: её заголовок обязан называть её
    прежним именем, а открытая по адресу — получить вкладку с пометкой
    архива. Контроль — пара: живая книга есть и в кнопках, и в именах.
    """
    import json
    import re
    import books as BK
    import collect as C
    import web
    js = web.BOOKJS

    def const(name):
        m = re.search(r"const %s = (.*?);\n" % name, js)
        return json.loads(m.group(1)) if m else None
    live, names, arch = const("BOOK_LIST"), const("BOOK_NAMES"), const("BOOK_ARCHIVED")
    check("кнопки — только у живых книг", [x[0] for x in live] == ["h24", "h24r", "h24rt", "h48b"], str(live))
    check("имена — у всех книг с кнопкой, снятые включая",
          {x[0] for x in names} >= {"h4", "sit", "sit_lo", "h24", "h24r", "h24rt", "h48b"} and len(names) == len(live) + len(arch),
          f"{len(names)} {len(live)} {len(arch)}")
    check("имя снятой книги — прежнее, из реестра",
          dict(map(tuple, names))["h4"] == BK.by_key("h4")["label"], str(dict(map(tuple, names)).get("h4")))
    check("снятые названы днём архива, живых среди них нет",
          arch.get("h4") == "2026-12-28" and arch.get("sit_lo") == "2026-12-28"
          and "h24" not in arch and "h24r" not in arch and "h24rt" not in arch and "h48b" not in arch, str(arch))
    check("вкладка снятой книги, открытой по адресу, собирается из имён",
          "function bookTabs(cur)" in js and "archived" in js, "")
    src = open(os.path.join(HERE, "web.py"), encoding="utf-8").read()
    check("заголовки берут имя из полного списка, не из кнопок",
          src.count("BOOK_NAMES.find(") >= 3 and "BOOK_LIST.find(" not in src,
          f"{src.count('BOOK_NAMES.find(')} {src.count('BOOK_LIST.find(')}")
    check("в счёте по книгам у сборщика — только живые торгуемые",
          tuple(k for k, _d in C.Collector.BOOKS) == ("h24", "h24r", "h24rt", "h48b"), str(C.Collector.BOOKS))
    check("снятая книга читается по адресу: каталог на месте",
          C.Collector.BOOK_DIRS.get("h4") == BK.by_key("h4")["dir"] and "sit_lo" in C.Collector.BOOK_DIRS, "")


def main():
    for fn in (test_archived_book_takes_no_entries_and_stays_watched,
               test_pages_name_archived_books_and_offer_only_live_ones):
        print(fn.__name__)
        try:
            fn()
        except Exception as e:                                # noqa: BLE001
            FAILS.append(f"{fn.__name__}: {type(e).__name__}")
            print(f"FAIL {fn.__name__} — исключение {type(e).__name__}: {e}")
    print(f"провалов: {len(FAILS)} {FAILS}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
