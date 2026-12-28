"""
Тестам МЕХАНИКИ: состав книг без архива 2026-12-28.

Архив (`rules.ARCHIVE_1228_KEYS`, отставленные книги модели) убрал из
действующих списков почти все книги. Тесты прогонов, кассы, ветвей и
общего счёта судят механику на этих книгах — она осталась в коде и нужна
оставшимся, — поэтому идут на полном составе: импорт этого модуля
возвращает списки к виду до архива. Импортировать ПЕРВЫМ, до прогонов:
часть модулей снимает списки на импорте.

Сам архив судит `test_archive.py` — на боевом составе, без этого модуля.
"""

import rules as R

for _k in tuple(R.ARCHIVE_1228_KEYS) + tuple(R.MODEL_RETIRED):
    R.RETIRED_AT.pop(_k, None)
R.RULER_ORDER[:] = [k for k in R.RULER_ORDER_ALL if not R.retired(k)]
R.H24_ORDER[:] = [k for k in R.H24_ORDER_ALL if not R.retired(k)]
R.PAIR_ORDER[:] = [k for k in R.PAIR_ORDER_ALL if not R.retired(k)]
