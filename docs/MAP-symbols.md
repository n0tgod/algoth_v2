# Символы кода

Генерируется `tools/project_map.py`; руками не править. Строка — `L<номер>`; ищите грепом: `grep -n 'account(' docs/MAP-symbols.md`. Методы стоят под своим классом (`Класс.метод`), у Rust — под `impl` (`Тип::метод`). Тесты — в `docs/MAP-tests.md`.


## research/common/fees.py · 64 строк

Тейкерская ставка по символу — одна на весь проект.

- L25 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L26 `RESEARCH = os.path.dirname(HERE)`
- L27 `FEES_PATH = os.path.join(RESEARCH, 'a1_universe', '…`
- L31 `DEFAULT_TAKER_BP = 5.5` — Модальный тариф A1: 396 символов универсума из 722. Это умолчание, а не оценка — оно применяется только там,…
- L34 `load(path=FEES_PATH)` — `{символ: тейкер в б.п.}` из выгрузки A1.
- L59 `taker_bp(sym, table)` — `(ставка, известна ли)`. Второе — не украшение, а мера покрытия.

## research/common/flat_filter.py · 146 строк

Плоский инструмент: цены нет, а издержки есть.

- L39 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L40 `SUMMARY = os.path.join(os.path.dirname(HERE), 's8…`
- L44 `FLAT_MAX_BP = 50.0` — Порог и окно объявлены до замера (см. шапку). Менять их после результата запрещено правилом проекта.
- L45 `WINDOW_D = 14`
- L46 `MIN_DAYS = 3`
- L49 `day_range_bp(path)` — Суточный размах середины по часам одного дня, б.п. Нет — None.
- L79 `scan(summary=None, days=WINDOW_D, now=None, log=None)` — Медианный суточный размах по каждому имени, б.п.
- L133 `flat_names(summary=None, days=WINDOW_D, now=None, ranges=None)` — Имена, которыми торговать нечем: ход мельче порога.
- L144 `is_flat(sym, flat)` — Плоское ли имя. Пустое множество — правило не связывает никого.

## research/common/funding.py · 156 строк

Измерение частоты начислений funding по самому ряду.

- L32 `MS_PER_DAY = 86400000`
- L33 `DEFAULT_PER_DAY = 3.0`
- L36 `accruals_per_day(first_ms, last_ms, records, intervals_hours=No…` — Начислений в сутки по факту: (записей − 1) / длина периода в сутках.
- L55 `annualized_mean_pct(mean_rate, per_day)` — Годовой ориентир порядка величины, а не оценка доходности.
- L60 `annualized_from_sum(sum_rates, span_days)` — Годовая издержка удержания по фактически начисленному за окно.
- L77 `step_hours(timestamps_ms)` — Промежутки между соседними начислениями, в часах.
- L85 `modal_step_hours(timestamps_ms)` — Самый частый промежуток — режим начисления ряда.
- L93 `gap_report(timestamps_ms, window=25, tolerance=1.5)` — Пропуски начислений, найденные без опоры на объявленный интервал.

## research/common/funding_series.py · 188 строк

Ряды funding площадки исполнения: загрузка, накопление, оценка.

- L44 `MIN_FUNDING_SYMBOLS = 50` — Ниже этого числа символов покрытие считается отсутствующим: частичное даёт заниженную издержку, выдавая её за…
- L47 `parse_time_ms(x)` — Метка времени в миллисекундах из того, что лежит в файле.
- L62 `column_indices(header, where='')` — Позиции колонок времени и ставки — **по имени, а не по номеру**.
- L86 `load_funding(directory, universe, symbols, symbol_field='bybit_…` — `{актив: (времена_мс, ставки)}` по каталогу рядов.
- L126 `ms(day)`
- L130 `accrued(funding, asset, t0_ms, t1_ms)` — Сумма ставок, начисленных в `[t0, t1)`; `None` — ряда нет.
- L148 `accrual_count(funding, asset, t0_ms, t1_ms)` — Число начислений в окне. Нужно ловушке §5.6: смена режима.
- L158 `funding_score(funding, names, at, form_days)` — Оценка отбора: минус средняя **суточная** ставка за окно.

## research/common/oi_metrics.py · 96 строк

Разбор набора `metrics` архива Binance — открытый интерес и потоки.

- L35 `S3 = 'https://s3-ap-northeast-1.amazonaws.co…`
- L37 `STEP_MIN = 5`
- L38 `PUBLISH_LAG_MIN = 5`
- L40 `TIME_COL = 'create_time'`
- L41 `OI_COL = 'sum_open_interest'`
- L42 `OI_USD_COL = 'sum_open_interest_value'`
- L43 `TAKER_RATIO_COL = 'sum_taker_long_short_vol_ratio'`
- L46 `metrics_url(symbol, day)` — `metrics` бывает только суточным — месячной выкладки не существует.
- L52 `days_between(start, end)`
- L61 `read_zip_csv(raw)`
- L67 `parse_metrics(raw, columns=(OI_COL,))` — Строки суточного файла: `[(время_сек, знач1, знач2, …), …]`.

## research/common/pyenv.py · 77 строк

Запуск не тем интерпретатором — отказ, который повторяется вечно.

- L27 `MARK = 'ALGOTH_REEXEC'`
- L30 `repo_root(start=None)` — Корень репозитория — по каталогу `research` рядом с `.venv`.
- L43 `venv_python(root=None)`
- L51 `need(*modules)` — Убедиться, что модули доступны; иначе перезапуститься из .venv.

## research/common/universe_filter.py · 119 строк

Не-крипто перпы: единое определение для сборщика и модели.

- L29 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L30 `UNIVERSE_JSON = os.path.join(os.path.dirname(HERE), 'a1…`
- L36 `NON_CRYPTO_NEW = {'AMCUSDT', 'AMGNUSDT', 'BACUSDT', 'BII…` — Листинги после снимка универсума: токенизированные акции, фонды и pre-IPO компании (волна TradFi-перпов лета…
- L62 `reference_non_crypto(universe_path=UNIVERSE_JSON)` — Не-крипто символы Bybit по справочнику универсума (снимок A1).
- L73 `INSTRUMENTS_JSON = os.path.join(os.path.dirname(HERE), 'a1…`
- L80 `EXCHANGE_NON_CRYPTO_TYPES = frozenset({'stock', 'ETF', 'commodity',…` — Разметка площадки (`symbolType` справочника Bybit), измерено 15.10: '' — 501, innovation — 128 (крипта), stoc…
- L83 `exchange_non_crypto(instruments_path=INSTRUMENTS_JSON)` — Не-крипто по разметке площадки (поле `symbol_type` справочника).
- L99 `non_crypto_set(universe_path=UNIVERSE_JSON, instruments_path=IN…` — Полный список известных не-крипто символов.
- L106 `is_non_crypto(sym, ref=None)` — Является ли символ перпом не на криптоактив.

## research/common/venue.py · 154 строк

Общие примитивы работы с площадками: HTTP с дисковым кэшем и нормализация тикеров.

- L22 `TIMEOUT = 45`
- L23 `RETRIES = 3`
- L38 `_MULT = '(10000000|1000000|100000|10000|1000)'` — Множители в тикерах: 1000PEPEUSDT, 10000LADYSUSDT, 1000000MOGUSDT. В логарифмическом спреде постоянный множит…
- L39 `MULTIPLIER_PREFIX_RE = re.compile('^' + _MULT + '(?=[A-Z])')`
- L40 `MULTIPLIER_SUFFIX_RE = re.compile('(?<=[A-Z])' + _MULT + '$')`
- L41 `QUOTE_SUFFIXES = ('USDT', 'USDC', 'PERP', 'USD')`
- L44 `_ctx()`
- L52 `SSL_CTX = _ctx()`
- L55 `fetch(url, cache_dir, method='GET', body=None, cache_key=None, …` — HTTP с дисковым кэшем и повторами. Возвращает текст ответа.
- L86 `fetch_binary(url, cache_dir, cache_key=None, user_agent='algoth…` — То же, что `fetch`, но возвращает байты и кэширует их как есть.
- L135 `normalize(symbol)` — Тикер площадки -> (базовый актив, котируемый актив, множитель).

## research/a0_venue_inventory/inventory.py · 336 строк

A0 — инвентаризация площадок.

- L21 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L22 `CACHE = os.path.join(HERE, 'out', 'cache')`
- L23 `OUT = os.path.join(HERE, 'out')`
- L28 `BYBIT_ARCHIVE = 'https://public.bybit.com/trading/'`
- L29 `BINANCE_S3 = 'https://s3-ap-northeast-1.amazonaws.co…`
- L30 `HYPERLIQUID_API = 'https://api.hyperliquid.xyz/info'`
- L32 `WORKERS = 8`
- L35 `fetch(url, method='GET', body=None, cache_key=None)` — HTTP с дисковым кэшем этапа A0. Реализация — `research/common/venue.py`.
- L49 `collect_hyperliquid()`
- L78 `_bybit_symbols()`
- L83 `_bybit_symbol_range(symbol)` — Первый и последний день, за который есть архив тиков.
- L96 `collect_bybit(symbols)`
- L126 `_s3_list(prefix, delimiter='/')` — Постраничный листинг S3-бакета архива Binance.
- L145 `collect_binance()`
- L182 `binance_datasets()` — Какие типы данных вообще лежат в архиве Binance USD-M.
- L194 `build_summary(hl, bybit, binance, bnc_datasets)`
- L249 `load_datasets_from_summary()` — Список наборов данных архива Binance из предыдущего прогона.
- L258 `renormalize_stored()` — Пересчитать производные поля из уже собранных JSON, без сети.
- L293 `write_all(hl, bybit, binance, summary)`
- L304 `main()`

## research/a0_venue_inventory/report.py · 161 строк

Формирует отчёт A0 в markdown из summary.json.

- L10 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L11 `OUT = os.path.join(HERE, 'out')`
- L14 `load(name)`
- L19 `main()`

## research/a1_universe/binance_funding.py · 256 строк

A1 — история ставок funding с Binance.

- L47 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L48 `OUT = os.path.join(HERE, 'out')`
- L49 `RAW = os.path.join(OUT, 'funding_binance')`
- L51 `BASE = 'https://data.binance.vision/data/futur…`
- L52 `WORKERS = 6`
- L53 `TIMEOUT = 120`
- L54 `RETRIES = 3`
- L62 `http_bytes(url)`
- L78 `read_month(blob, checksum)` — Проверить контрольную сумму и разобрать месячный файл.
- L95 `collect_symbol(symbol, months)`
- L112 `months_without_data(rows, months)` — Запрошенные месяцы, по которым в ряду нет ни одной записи.
- L130 `write_symbol(symbol, rows)`
- L144 `summarize(rows)`
- L169 `main()`

## research/a1_universe/binance_klines.py · 402 строк

A1 — загрузка свечей Binance по универсуму на момент времени.

- L51 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L52 `OUT = os.path.join(HERE, 'out')`
- L53 `RAW = os.path.join(OUT, 'klines')`
- L55 `BASE = 'https://data.binance.vision/data/futur…`
- L56 `DAILY = 'https://data.binance.vision/data/futur…`
- L57 `WORKERS = 6`
- L58 `TIMEOUT = 120`
- L59 `RETRIES = 3`
- L61 `INTERVAL_MINUTES = {'1m': 1, '3m': 3, '5m': 5, '15m': 15, …`
- L67 `http_bytes(url)`
- L83 `months_between(first_ym, last_ym)`
- L95 `verify_and_count(blob, checksum)` — Сверить контрольную сумму, посчитать бары и границы ряда.
- L125 `fetch_month(symbol, interval, ym, keep)` — Скачать, проверить, при необходимости сохранить один символо-месяц.
- L164 `read_symbol_timestamps(symbol, interval)` — Уникальные метки времени по символу и число дублей.
- L195 `missing_days(ts, step_ms)` — Даты UTC, внутри которых не хватает баров.
- L212 `daily_files_present(symbol, interval)` — Дни, закрытые суточными файлами, по состоянию каталога.
- L234 `fetch_day(symbol, interval, day, keep)` — Один суточный файл — им закрываются дыры месячного архива.
- L257 `fill_gaps(symbol, interval, keep, ts)` — Закрыть дыры месячного архива суточными файлами.
- L270 `plan(manifest, interval)` — Какие символо-месяцы нужны: от начала истории Binance до смерти на Bybit.
- L290 `main()`

## research/a1_universe/bybit_api.py · 411 строк

A1 — сбор того, что доступно только через API v5 Bybit.

- L56 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L57 `RESEARCH = os.path.dirname(HERE)`
- L58 `OUT = os.path.join(HERE, 'out')`
- L59 `CACHE = os.path.join(OUT, 'cache_api')`
- L60 `FUNDING_DIR = os.path.join(OUT, 'funding')`
- L68 `API = 'https://api.bybit.com'`
- L69 `CATEGORY = 'linear'`
- L70 `FUNDING_LIMIT = 200`
- L71 `WORKERS = 4`
- L72 `PAUSE_S = 0.05`
- L75 `api_get(path, params, cache_key)`
- L86 `collect_instruments(cache_tag='')` — Полный справочник линейных контрактов, включая неторгуемые сейчас.
- L107 `_collect_instruments_status(status, cache_tag='')`
- L151 `_ms(d)`
- L155 `collect_funding_symbol(symbol, start_day, end_day)` — Вся история funding по символу. Эндпоинт отдаёт назад во времени.
- L190 `write_funding(symbol, rows)`
- L200 `summarize(symbol, rows)`
- L241 `check_credentials()` — Ключ и секрет на месте и различны. Зовётся до сбора, а не после.
- L267 `collect_fees()` — Ставки комиссий по ключу API. Раздел 5.1: из живого API, не по памяти.
- L296 `preflight()` — Проверить доступ до начала сбора и объяснить отказ по-человечески.
- L316 `main()`

## research/a1_universe/bybit_options.py · 356 строк

Инвентарь опционов площадки исполнения — выпуклый инструмент, есть ли он.

- L61 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L62 `RESEARCH = os.path.dirname(HERE)`
- L63 `OUT = os.path.join(HERE, 'out')`
- L67 `CACHE = os.path.join(HERE, '.cache_opts')` — Кэш ответов — СИБЛИНГ out (публикация коммитит всё под `research/*/out`, и файлы кэша уехали бы в git). Ключ…
- L72 `API = 'https://api.bybit.com'`
- L73 `STORE = os.path.join(OUT, 'options_inventory.js…`
- L74 `UNIVERSE = os.path.join(OUT, 'universe.json')`
- L75 `INSTRUMENTS = os.path.join(OUT, 'instruments.json')`
- L76 `MAJORS = ['BTC', 'ETH', 'SOL', 'XRP', 'BNB', 'DO…`
- L77 `WORKERS = 3`
- L80 `api_get(path, params, day=None)` — Публичный GET к площадке. Отказ — ДАННЫЕ, а не исключение.
- L103 `list_options(base_coin=None, pages=20)` — Живые опционные контракты (по базовому активу либо все). Список строк.
- L126 `summarize(rows)` — Свод по базовым активам: контрактов и границы экспираций.
- L170 `universe_bases(inst)` — Базовые активы КРИПТО-части нашего универсума (символ → базовый).
- L196 `load_instruments()`
- L205 `alias_set(base)` — Базовый актив и его вариант без множителя лота (`1000PEPE` → `PEPE`).
- L215 `run(smoke=False, log=print)`
- L275 `report(s)`
- L333 `publish(name)`
- L338 `main()`

## research/a1_universe/bybit_risk_limit.py · 217 строк

D0 (спека 14) — таблица maintenance margin площадки исполнения.

- L49 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `RESEARCH = os.path.dirname(HERE)`
- L51 `OUT = os.path.join(HERE, 'out')`
- L55 `CACHE = os.path.join(HERE, '.cache_risk')` — Кэш ответов — СИБЛИНГ out, а не внутри: публикация коммитит всё под `research/*/out`, и полторы тысячи файлов…
- L60 `API = 'https://api.bybit.com'`
- L61 `CATEGORY = 'linear'`
- L62 `WORKERS = 4`
- L63 `PAUSE_S = 0.05`
- L64 `STORE = os.path.join(OUT, 'risk_limits.json')`
- L67 `api_get(path, params, cache_key)`
- L77 `parse_tiers(result)` — Лестница тиров из ответа эндпоинта, отсортированная по нотионалу.
- L100 `load_store()`
- L107 `universe_symbols()`
- L118 `collect(symbols, store)` — Собрать тиры по символам, которых ещё нет в хранилище.
- L161 `_save(store)`
- L168 `report(store, symbols)` — Покрытие и распределение MMR базового тира — числом, не словом.
- L197 `main()`

## research/a1_universe/data_report.py · 904 строк

A1 — отчёт о загруженных данных.

- L25 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L26 `OUT = os.path.join(HERE, 'out')`
- L29 `load(name)`
- L37 `pct(x, n)`
- L46 `_plural(n, one, few, many)` — «1 день», «44 дня», «580 дней» — отчёт читает человек, а не парсер.
- L55 `_days(n)`
- L59 `_windows(n)`
- L63 `_assets(n)`
- L67 `quantiles(vals, qs=(0.05, 0.25, 0.5, 0.75, 0.95))`
- L78 `_fee_stats(universe)` — Ставки комиссий по символам универсума, сгруппированные по тарифу.
- L118 `_fee_of_picked(add, universe, fs, best, bp)` — Комиссия не в среднем по универсуму, а у тех, кого отбирает признак.
- L153 `_fees_section(add, universe, fs)`
- L219 `_bybit_section(add, universe)` — Раздел 3: ставки funding и справочник инструментов Bybit.
- L356 `_venue_diff_section(add, fs)` — Раздел 4: расхождение площадок, выровненное по периодам.
- L471 `_persistence_section(add, universe, fs)` — Раздел 5: доживает ли дифференциал funding до сделки.
- L611 `main()`

## research/a1_universe/funding_persistence.py · 587 строк

A1 — персистентность funding во времени: признак отбора или только издержка.

- L69 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L70 `RESEARCH = os.path.dirname(HERE)`
- L71 `OUT = os.path.join(HERE, 'out')`
- L72 `BYBIT_DIR = os.path.join(OUT, 'funding')`
- L73 `BINANCE_DIR = os.path.join(OUT, 'funding_binance')`
- L78 `MS_DAY = 86400000`
- L83 `GRID = [(7, 5), (30, 5), (90, 5), (30, 30), (9…` — Пары «окно формирования — окно удержания», в сутках. Удержание 1–5 дней задано разделом 3.2 спеки 01; 30 и 90…
- L89 `DECAY_GAPS = [0, 5, 30, 90, 365]`
- L91 `MIN_CROSS_SECTION = 50`
- L92 `STEP_SAMPLE = 64`
- L93 `DECILE = 0.1`
- L94 `VENUE_WINDOW_DAYS = 90`
- L99 `read_series(path, rate_col)` — (отметки времени, ставки, префиксные суммы ставок) — три массива.
- L130 `window_rate(series, t0, t1)` — Годовая ставка по фактически начисленному в окне [t0, t1).
- L170 `_count_inversions(seq)` — Число инверсий сортировкой слиянием. Ties считаются согласованными.
- L198 `_tied_pairs(sorted_keys)` — Число пар с одинаковым ключом в отсортированной последовательности.
- L211 `pair_sign_agreement(f, g)` — Доля пар (i, j), у которых знак `f_i − f_j` совпал со знаком `g_i − g_j`.
- L248 `_ranks(vals)`
- L263 `spearman(f, g)`
- L275 `decile_spread(f, g)` — Спред «шорт верхний дециль / лонг нижний» — обещанный и полученный.
- L290 `quantiles(vals, qs=(0.05, 0.25, 0.5, 0.75, 0.95))`
- L297 `median(vals)`
- L304 `run_grid(series, t_start, t_end, form_days, hold_days, gap_days…` — Прогон одной конфигурации «формирование → удержание» по всей истории.
- L414 `venue_drift(by_series, bn_series, t_start, t_end, win_days)` — Держится ли знак расхождения Bybit − Binance от окна к окну.
- L468 `load_all(universe, key, directory, rate_col)`
- L483 `main()`

## research/a1_universe/funding_refresh.py · 222 строк

Догон рядов funding площадки исполнения до сегодняшнего дня.

- L39 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L40 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L44 `OUT = B.OUT`
- L45 `OVERLAP_D = 1`
- L48 `read_rows(path)`
- L58 `last_day(rows)`
- L64 `merge(old, new)` — Объединение по ВРЕМЕНИ: новая точка побеждает старую с той же меткой.
- L72 `refresh_symbol(sym, today, fetch=None, read=None)` — Хвост одного символа. Возвращает (было, добавлено, край, ошибка).
- L96 `write_tmp(rows, tmp)`
- L104 `traded_now(log=print)` — Символы, которые площадка торгует СЕЙЧАС.
- L131 `symbols(assets, extra=None)`
- L140 `run(syms, today, workers=B.WORKERS, log=print, fetch=None)`
- L164 `report(s)`
- L179 `publish(name)`
- L185 `main(argv=None)`

## research/a1_universe/instruments_refresh.py · 183 строк

Догон справочника инструментов площадки: моменты листинга.

- L28 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L29 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L33 `OUT = B.OUT`
- L34 `PATH = os.path.join(OUT, 'instruments.json')`
- L37 `read_old(path=None)`
- L48 `merge(old, fresh)` — Свежая запись побеждает, старая не исчезает.
- L64 `write(data, path=None)` — Класс B: сперва временный файл, потом атомарная замена.
- L73 `launches(path=None)` — Символ → момент листинга (секунды). Одно место на весь проект.
- L93 `age_days(launch, sym, at)` — Возраст имени на МОМЕНТ РЕШЕНИЯ, сутки. Нет даты — None, не ноль.
- L101 `launch_days(data, at=None)` — Символ → возраст в сутках на момент `at`. Нет даты — символа нет.
- L115 `run(log=print, collect=None, path=None)`
- L139 `report(s)`
- L154 `publish(name)`
- L159 `main(argv=None)`

## research/a1_universe/report.py · 295 строк

Формирует отчёт A1 по универсуму в markdown из universe.json.

- L10 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L11 `OUT = os.path.join(HERE, 'out')`
- L26 `PROBE_MONTHS = (1, 7)` — Точки, в которых показывается универсум. Полугодовой шаг выбран под протокол walk-forward раздела 6: окно отб…
- L27 `MIN_HISTORY = 365`
- L30 `_decile_share(assets)` — Доля попаданий в дециль признака funding, приходящаяся на эти активы.
- L51 `main()`

## research/a1_universe/universe.py · 392 строк

A1 — универсум площадки исполнения на момент времени.

- L32 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L33 `RESEARCH = os.path.dirname(HERE)`
- L34 `OUT = os.path.join(HERE, 'out')`
- L35 `CACHE = os.path.join(OUT, 'cache')`
- L36 `A0_OUT = os.path.join(RESEARCH, 'a0_venue_invent…`
- L41 `BYBIT_ARCHIVE = 'https://public.bybit.com/trading/'`
- L42 `WORKERS = 8`
- L47 `DELIST_GAP_DAYS = 7` — Инструмент считаем прекратившим торговаться, если последний день архива старше этого зазора от даты его среза…
- L59 `SETTLEMENT_MAX_LEN_DAYS = 1` — Расчётный день при делистинге. У девяти инструментов последний файл архива отстоит от конца реальной торговли…
- L60 `SETTLEMENT_MIN_GAP_DAYS = 7`
- L82 `NON_CRYPTO_TAKER_BP = 2.75` — Перпы не на криптоактивы. Bybit торгует акции (AAPL, NVDA, TSLA), биржевые фонды (SPY, QQQ, SOXX), фонды с пл…
- L83 `KEEP_AS_CRYPTO = {'PURR'}`
- L87 `DATE_RE = re.compile('(\\d{4}-\\d{2}-\\d{2})\\.cs…`
- L90 `fetch(url, cache_key=None)`
- L94 `trading_days(symbol)` — Множество дней, за которые в архиве Bybit есть сделки по символу.
- L103 `to_intervals(days)` — Отсортированные даты -> непрерывные интервалы [(начало, конец), ...].
- L119 `split_settlement(intervals)` — Отделить расчётные дни делистинга от интервалов реальной торговли.
- L139 `collect(symbols)` — Собрать интервалы торговли по каждому символу.
- L158 `build(days_by_symbol, a0_bybit, a0_binance)` — Свести интервалы и данные A0 в манифест универсума.
- L226 `_parse_intervals(rec)`
- L233 `tradable_on(rec, day)` — Торговался ли инструмент на площадке исполнения в этот день.
- L238 `history_days_by(rec, day)` — Сколько дней с фактическими сделками на площадке исполнения к этому дню.
- L249 `binance_history_days_by(rec, day)` — Длина ряда Binance к этому дню. Гранулярность архива — месяц.
- L257 `estimation_history_days_by(rec, day)` — История, доступная для оценки β, μ, σ и периода полураспада.
- L268 `classify_asset_class(manifest, fees)` — Проставить `asset_class` по ставке комиссии. Сеть не нужна.
- L292 `universe_at(manifest, day, min_history_days=0, require_binance=…` — Универсум на момент времени — реализация требования раздела 2.1.1.
- L314 `_load_fees()`
- L322 `reclassify_stored()` — Разметить классы активов в уже собранном манифесте, без сети.
- L354 `main()`

## research/a1_universe/venue_funding_diff.py · 182 строк

A1 — расхождение ставок funding между площадками, выровненное по периодам.

- L49 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `RESEARCH = os.path.dirname(HERE)`
- L51 `OUT = os.path.join(HERE, 'out')`
- L52 `BYBIT_DIR = os.path.join(OUT, 'funding')`
- L53 `BINANCE_DIR = os.path.join(OUT, 'funding_binance')`
- L58 `MIN_SPAN_DAYS = 90`
- L59 `MIN_ACCRUALS = 30`
- L62 `read_series(path, rate_col)` — (отметка времени UTC, ставка) из gzip-CSV с заголовком.
- L74 `window_stats(series, lo, hi)` — Сумма ставок и число начислений строго внутри окна [lo, hi].
- L80 `quantiles(vals, qs=(0.05, 0.25, 0.5, 0.75, 0.95))`
- L87 `main()`

## research/a2_storage/build.py · 327 строк

A2 — хранилище: месячные архивы Binance в колоночный формат.

- L51 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L52 `RESEARCH = os.path.dirname(HERE)`
- L53 `A1_OUT = os.path.join(RESEARCH, 'a1_universe', '…`
- L54 `OUT = os.path.join(HERE, 'out')`
- L55 `PARQUET = os.path.join(OUT, 'parquet')`
- L59 `COLUMNS = ['open_time', 'open', 'high', 'low', 'c…` — Колонки месячного файла Binance. Заголовка в файлах до 2025 года нет, в поздних есть — читается и то и другое.
- L69 `KEEP = ['open_time', 'open', 'high', 'low', 'c…` — Хранится не всё. `close_time` выводится из `open_time` и шага, `ignore` всегда ноль. `quote_volume` сверх схе…
- L72 `SCHEMA = pa.schema([('symbol', pa.string()), ('o…`
- L85 `READ_OPTS = pacsv.ReadOptions(column_names=COLUMNS)`
- L86 `CONVERT_OPTS = pacsv.ConvertOptions(column_types={c: p…`
- L90 `PARSE_OPTS = pacsv.ParseOptions(delimiter=',')`
- L92 `MONTH_RE = re.compile('-(\\d{4}-\\d{2})(?:-\\d{2})…`
- L95 `files_by_month(symbol_dir, symbol, interval)` — Файлы символа, сгруппированные по месяцу. Суточные идут туда же.
- L105 `read_zip(path)` — Одна таблица из zip-архива. Заголовок, если он есть, отбрасывается.
- L116 `symbol_month_table(symbol, paths)` — Все файлы символо-месяца в одну таблицу, без дублей, по времени.
- L142 `read_manifest(path)` — Манифест партиции: состав и её собственные числа.
- L160 `write_manifest(path, symbols, rows, dups, files=None)`
- L166 `scan_store(dest)` — Сводка по тому, что лежит на диске, а не по тому, что сделал прогон.
- L198 `main()`

## research/a2_storage/hygiene.py · 429 строк

A2 — отчёт о гигиене данных.

- L37 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L38 `RESEARCH = os.path.dirname(HERE)`
- L39 `OUT = os.path.join(HERE, 'out')`
- L40 `PARQUET = os.path.join(OUT, 'parquet')`
- L41 `A1_OUT = os.path.join(RESEARCH, 'a1_universe', '…`
- L43 `STEP_MINUTES = {'1m': 1, '5m': 5, '15m': 15, '1h': 60}`
- L49 `OUTLIER_MAD = 10.0` — Выброс — движение, во столько раз превышающее медианное абсолютное отклонение доходностей самого символа. Пор…
- L51 `QUARANTINE_DAYS = 30`
- L52 `ENDLIFE_DAYS = 30`
- L53 `PAIR_SYMBOLS = 45`
- L55 `PAIR_WINDOW_DAYS = 365` — (даёт ~990 пар)
- L60 `MEMORY_SHARE = 0.55` — Доля оперативной памяти, отдаваемая движку. Остаток нужен самому Python: замер согласованности ног держит мас…
- L61 `TMP = os.path.join(OUT, '.tmp')`
- L64 `memory_limit_mb()`
- L69 `connect(interval)`
- L92 `per_symbol(con, step_min)` — Покрытие, пропуски, мёртвые бары и выбросы по каждому символу.
- L148 `life_profile(con, side, days)` — Во сколько раз движение у края жизни отличается от обычного.
- L210 `frozen_tails(con, min_days=7)` — Хвост ряда, где бары публикуются, но сделок нет ни одной.
- L254 `pair_alignment(con, universe, n_symbols, window_days=PAIR_WINDO…` — Согласованность двух ног по времени на пересечении их сроков жизни.
- L343 `quantiles(vals, qs=(0.05, 0.25, 0.5, 0.75, 0.95))`
- L350 `main()`

## research/a2_storage/refresh.py · 336 строк

Ежедневная докачка хранилища A2 свежими барами Binance.

- L44 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L45 `RESEARCH = os.path.dirname(HERE)`
- L46 `OUT = os.path.join(HERE, 'out')`
- L47 `PARQUET = os.path.join(OUT, 'parquet')`
- L48 `A1 = os.path.join(RESEARCH, 'a1_universe')`
- L55 `WORKERS = 16`
- L57 `MAX_DAYS = 120` — здесь суточные по десяткам килобайт
- L60 `EDGE_MONTHS = 3`
- L63 `storage_edge(interval='1m', months=EDGE_MONTHS)` — Конец НЕПРЕРЫВНОГО покрытия хранилища. `None` — хранилища нет.
- L105 `limit_days(days, n)` — Пилот берёт дни ОТ КРАЯ, а не с конца.
- L115 `live_symbols(universe_path=None, on_day=None)` — Символы Binance, живые на площадке исполнения в этот день.
- L147 `days_to_fetch(edge, today=None, max_days=MAX_DAYS)` — Дни от края хранилища до вчера включительно.
- L165 `fetch_all(symbols, days, interval, workers=WORKERS, log=print)` — Скачать суточные файлы. Возвращает (скачано, отсутствует).
- L190 `rebuild(months, interval, log=print)` — Пересобрать партиции месяцев ТЕМ ЖЕ `build.py`.
- L211 `report(art, path)`
- L240 `refresh_liquidity(interval, run=None, log=print)` — Пересобрать подневную ликвидность после сдвига края.
- L269 `main()`

## research/a2_storage/report.py · 295 строк

Формирует отчёт A2 о гигиене данных в markdown из hygiene_*.json.

- L8 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L9 `OUT = os.path.join(HERE, 'out')`
- L12 `a1_duplicates(interval)` — Сколько дублей насчитала инвентаризация A1 по сырым архивам.
- L23 `q(vals, p)`
- L28 `main()`

## research/a4_cointegration/coint.py · 129 строк

A4 — тест на коинтеграцию и поправка на множественность.

- L38 `MIN_OBS = 200` — Направление регрессии фиксируется, иначе β и p-значение зависели бы от того, в каком порядке пара пришла из A…
- L46 `LAG_CAP = 24` — Потолок числа лагов ADF. Правило Шверта, которым statsmodels выбирает максимум по умолчанию, на 130 тысячах м…
- L49 `log_prices(a, b)`
- L53 `ols_beta(la, lb)` — β и свободный член регрессии ln P_A на ln P_B.
- L71 `half_life(spread)` — Полураспад по модели Орнштейна–Уленбека, спека 01 §2.4.
- L87 `test_pair(pa, pb)` — Энгл–Грейнджер по паре цен. Возвращает словарь или None.
- L109 `benjamini_hochberg(pvalues, alpha=0.1)` — Индексы отвергнутых гипотез при контроле FDR на уровне alpha.

## research/a4_cointegration/compare.py · 150 строк

A4 — сравнение настоящего прогона с нулевой моделью §7.

- L30 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L31 `OUT = os.path.join(HERE, 'out')`
- L37 `subset(rows, since=None, until=None)`
- L44 `rates(rows)` — Доли, не зависящие от того, сколько было тестов.
- L58 `block(rows, where=None)`
- L64 `show(name, real, null)`
- L92 `main()`

## research/a4_cointegration/report.py · 376 строк

A4 — отчёт по этапу.

- L18 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L19 `OUT = os.path.join(HERE, 'out')`
- L25 `read(name)`
- L33 `pct(x)`
- L37 `num(x, d=1)`
- L41 `main()`

## research/a4_cointegration/series.py · 169 строк

A4 — чтение рядов из хранилища A2 с приведением к нужному шагу.

- L31 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L32 `RESEARCH = os.path.dirname(HERE)`
- L33 `PARQUET = os.path.join(RESEARCH, 'a2_storage', 'o…`
- L34 `OUT = os.path.join(HERE, 'out')`
- L36 `MEMORY_SHARE = 0.55`
- L39 `STEPS = {'1m': None, '5m': "time_bucket(INTERVA…` — Шаг бара -> выражение усечения времени в DuckDB.
- L49 `memory_limit_mb()`
- L54 `connect()`
- L64 `partition_files(interval, t0, t1)` — Партиции, пересекающиеся с окном. Читать всё хранилище незачем.
- L77 `load(con, symbols, t0, t1, step='1h', interval='1m')` — Цены закрытия по шагу `step` за `[t0, t1)`.
- L134 `STEP_MS = {'1m': 60000, '5m': 300000, '15m': 9000…`
- L138 `resample(t, c, step)` — Приведение уже загруженного ряда 1m к более крупному шагу.
- L158 `align(a, b)` — Общие моменты времени двух рядов.

## research/a4_cointegration/sweep.py · 219 строк

A4 — выбор шага бара для теста на коинтеграцию, измерением.

- L35 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L36 `RESEARCH = os.path.dirname(HERE)`
- L37 `OUT = os.path.join(HERE, 'out')`
- L45 `STEPS = ('1d', '4h', '1h', '15m', '1m')`
- L46 `BARS_PER_DAY = {'1d': 1, '4h': 6, '1h': 24, '15m': 96,…`
- L47 `FORM_DAYS = 90`
- L48 `ALPHA = 0.1`
- L51 `window(at)`
- L58 `q(vals, p)`
- L63 `main()`

## research/a4_cointegration/walkforward.py · 469 строк

A4 — прогон теста на коинтеграцию по сетке окон walk-forward.

- L63 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L64 `RESEARCH = os.path.dirname(HERE)`
- L65 `OUT = os.path.join(HERE, 'out')`
- L66 `WINDOWS = os.path.join(OUT, 'windows')`
- L76 `STEP = '1h'`
- L77 `FORM_DAYS = 90`
- L78 `EMBARGO_DAYS = 7`
- L79 `TRADE_DAYS = 30`
- L80 `ALPHA = 0.1`
- L88 `MAX_HALF_LIFE_DAYS = 5.0` — §3.4 в части, не зависящей от издержек. Горизонт удержания 1–5 дней (спека 01 §11). Полураспад — время, за ко…
- L94 `BARS_PER_DAY = {'1m': 1440, '15m': 96, '1h': 24, '4h':…`
- L95 `GRID_START = '2022-07-01'`
- L96 `GRID_END = '2026-06-01'`
- L99 `window_dates(start, end, step_days)`
- L107 `form_window(at)`
- L112 `shuffle_labels(groups, of_group, meta, seed)` — Нулевая модель: метки групп перемешиваются между активами.
- L150 `run_window(con, at, groups, of_group, meta, liq, universe, inte…` — Один срез: кандидаты A3 → Энгл–Грейнджер → BH → полураспад.
- L223 `windows_dir(null_seed=None)` — Результаты нулевой модели живут отдельно от настоящих.
- L234 `load_windows(where=None)`
- L246 `overlap(a, b)` — Доля пар окна `a`, дошедших до окна `b`, от всего набора `a`.
- L260 `survival(sel_a, sel_b, tested_b)` — Выживание среди пар, которые во втором окне вообще проверялись.
- L285 `summarize(rows, where=None)`
- L372 `main()`

## research/ai_gate/close_search.py · 304 строк

Ранний выход по смене состояния (спека 19 §11.11; владелец 29.10: «модель должна сама анализировать, когда лу…

- L32 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L33 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L40 `OUT = os.path.join(HERE, 'out')`
- L41 `REPORT = os.path.join(OUT, 'CLOSE-SEARCH.md')`
- L42 `LATEST = os.path.join(OUT, 'close_search.json')`
- L43 `TABLE = os.path.join(OUT, 'record', 'close_tabl…`
- L44 `H = 3600.0`
- L45 `HMAX = 23`
- L46 `EDGE_S = 300`
- L47 `DAYS = 45`
- L48 `MIN_COVER = 0.9`
- L49 `MIN_N = 30`
- L50 `NULL_DRAWS = 400`
- L51 `RULER = 'optimal_s'`
- L54 `pct(v)`
- L58 `close_pnl(rec, h)` — Нетто позиции, закрытой по решению в час h (отметка часа после решения); None — уже вышла.
- L69 `make_table(log, now, cache=None)` — F[позиция, h, поле], M[позиция, h] (нетто при закрытии в час h; NaN — уже вышла), final, at.
- L107 `load_table(path=None)`
- L116 `first_hour(F, names, rule, hmax=HMAX)` — Первый час 1…H, где все условия выполнены; −1 — не наступил.
- L130 `result_under(M, final, hs)` — Результат на позицию при закрытии в час hs[i] (−1 или уже вышла — исход книги).
- L139 `score_rule(F, M, final, names, at, rule, rng)`
- L168 `close_by_state(F, M, final, names, at, min_n=MIN_N)` — Описание: закрытие в первый час, когда поле в терциле — прирост к исходу, половины.
- L208 `run(log=print, now=None, table=None, seed=0)`
- L239 `rule_words(rule)`
- L244 `report(r)`
- L274 `main(argv=None)`

## research/ai_gate/context.py · 155 строк

Контекст для досье судьи (спека 19): запись состояния рынка, новости, ход цены с площадки, история имени в кн…

- L17 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L18 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L19 `MS_RECORD = os.path.join(ROOT, 'research', 'market_…`
- L20 `NEWS_RECORD = os.path.join(ROOT, 'research', 'news', …`
- L24 `KLINE = 'https://api.bybit.com/v5/market/kline?…`
- L25 `H = 3600`
- L28 `klines(sym, at_s)` — {начало часа с: close} за 7 суток до решения; отказ — None.
- L38 `load_state(days, syms=None)` — Запись состояния рынка → {sym: {src: [(t, row)]}}, рынок и события. `syms` — только эти имена (поиск ТВХ, 21.…
- L63 `at_or_before(rows, t_ms)`
- L73 `crowd_of(state, sym, t_ms)`
- L85 `events_for(events, sym, t_ms, since_ms=None)` — События площадок и взломы с именем — в (since, t]; по умолчанию 72 ч до t.
- L98 `load_news()`
- L110 `history_of(recs, sym, at_s)`
- L120 `build(kind, r, book, side, now, recs, state, market_rows, event…` — Досье и счёт покрытия: вход — на момент решения `at`, держание — на `now`.

## research/ai_gate/crowd_gate.py · 162 строк

Толпа как гейт короткого входа (владелец 25.10, пункт 2) — замер с нулём.

- L31 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L32 `ROOT = os.path.abspath(os.path.join(HERE, '..'…`
- L36 `OUT = os.path.join(HERE, 'out')`
- L37 `REPORT = os.path.join(OUT, 'CROWD-gate.md')`
- L38 `LATEST = os.path.join(OUT, 'crowd_gate.json')`
- L39 `FIELD = 'crowd_bybit'`
- L40 `THRESH = 0.474`
- L41 `NEIGHBOURS = (0.45, 0.5)`
- L42 `DRAWS = 400`
- L43 `DEEP = -0.3`
- L44 `FORWARD = '2026-10-16'`
- L45 `PUMP_WEEK = '2026-10-20'`
- L48 `pct(v)`
- L52 `rule_scores(o, x, thresh, rng, draws=DRAWS)` — → гейт и половина билета на подмножестве: средний на сигнал, снято, нуль.
- L80 `run(log=print, now=None)`
- L113 `report(r)`
- L144 `main(argv=None)`

## research/ai_gate/dry_hour.py · 251 строк

Сухой час судьи (спека 19, этап N2): настоящие кандидаты, настоящая модель, цена числом.

- L32 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L33 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L41 `OUT = os.path.join(HERE, 'out')`
- L42 `RECORD = os.path.join(OUT, 'record')`
- L43 `OUT_MD = os.path.join(OUT, 'AI-dry-hour.md')`
- L44 `OUT_JSON = os.path.join(OUT, 'AI-dry-hour.json')`
- L45 `BOOKS = (('optimal', 'long'), ('optimal_h', 'sh…`
- L46 `H = 3600`
- L49 `entries_per_day(recs, now, days=7)` — Входов в сутки: уникальные (имя, час входа). Не по времени одному — в одном часе книга открывает десятки имён…
- L57 `estimate_only(log=print)` — Цена в сутки по ценам вызовов последнего сухого часа и счёту входов книг за 7 суток — без единого вызова моде…
- L83 `run(cap_entry, cap_open, log=print, client=None)`
- L149 `summarize(rows, cov, per_day, data, t0)`
- L191 `report(s)`
- L217 `main(argv=None)`

## research/ai_gate/entry_gap_check.py · 127 строк

Диагностика книг ТВХ модели (только чтение, 09.11): решения о часе входа, принятые на ПУСТЫХ полях правила, —…

- L14 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L15 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L20 `H = 3600.0`
- L21 `SUM = os.path.join(ROOT, 'research', 's8_loop…`
- L24 `ts(t)`
- L28 `file_info(p)`
- L36 `hours_in(sym, day)`
- L51 `main()`

## research/ai_gate/entry_search.py · 844 строк

Поиск новой ТВХ по состоянию рынка (спека 19 §11.8, U4c).

- L53 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L54 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L59 `OUT = os.path.join(HERE, 'out')`
- L60 `REPORT = os.path.join(OUT, 'ENTRY-SEARCH.md')`
- L61 `LATEST = os.path.join(OUT, 'entry_search.json')`
- L62 `TABLE = os.path.join(OUT, 'record', 'entry_tabl…`
- L63 `RULES_FILE = os.path.join(OUT, 'entry_rules.json')`
- L64 `LOCK = os.path.join(OUT, 'record', 'entry_sear…`
- L65 `H = 3600.0`
- L66 `KMAX = 6`
- L67 `WINDOWS = (3, 6)`
- L68 `QUANTS = (0.2, 0.4, 0.6, 0.8)`
- L69 `MIN_COVER = 0.9`
- L70 `MIN_DISTINCT = 10`
- L71 `MIN_TRIG = 30`
- L72 `TOP_PAIRS = 20`
- L73 `NULL_DRAWS = 400`
- L74 `P_MAX = 0.1`
- L79 `_f(x)`
- L87 `_move(a, b)`
- L91 `features(g, k, hours, mkt, state, market_rows, hist, crowd_of, …` — Параметры состояния на час k после сигнала `g` (закрытые часы ≤ t).
- L142 `build_table(legs, out_by_k, get_features)` — → (names, F[n, K+1, f], O[n, K+1(, ячейки)], ячейки выхода) — O NaN, где входа нет.
- L175 `STOPS = (None, 0.01, 0.02, 0.03, 0.05, 0.08)` — Сетка выхода, объявленная 21.10 ДО первого прогона: стоп в доле цены от средней (нет — только пол книги), тей…
- L176 `TAKES = ('t1', 't2', 't3')`
- L177 `BOOK_EXIT = 's0:t2:book'`
- L180 `_exits()`
- L192 `EXITS = _exits()`
- L193 `EXIT_BY = {e['name']: e for e in EXITS}`
- L197 `exit_cell(name)` — → (ячейка ядра D10, политика ячейки или None). Ячейка книги — та же, что у книги (`run_short.CELL`), без поли…
- L208 `exit_text(name)`
- L217 `ALWAYS = {'when': [], 'W': 0, 'by': 'grid'}`
- L220 `first_k(F, names, rule)` — Первый час k ≤ W, где выполнены ВСЕ условия; −1 — не наступил.
- L233 `as3(O)` — Таблица исходов O[сигнал, k, ячейка выхода]; прежняя двумерная — одна ячейка.
- L238 `score(O, ks, idx)` — Средний на сигнал (не вошедший — 0) и число вошедших на подмножестве idx. `O` — исходы одной ячейки выхода O[…
- L250 `null_p(O, ks, idx, W, mean_rule, rng)` — Доля случайных часов входа (k ~ U[0, W]) для тех же вошедших, не хуже правила.
- L266 `cells(F, names, idx_train)` — Одиночные ячейки: поле × квантиль (по обучающей половине) × знак × окно.
- L284 `_jb(exits)`
- L288 `select(F, O, names, idx_train, extra=(), exits=None, always=Tru…` — Лучшие пары «правило входа + ячейка выхода» обучающей половины по приросту к КНИГЕ (её вход, её выход) на сиг…
- L333 `judge(F, O, names, rule, test, exits, seed)` — Правило на проверочной половине: среднее на сигнал против книги и доля случайных часов того же окна С ТОЙ ЖЕ…
- L349 `fold(F, O, names, train, test, extra, seed, exits=None, always=…`
- L370 `search(F, O, names, at, extra=(), seed=0, exits=None, always=Tr…`
- L379 `shortest_stop(f1, f2)` — Самый короткий стоп, чьё лучшее правило держится в обоих направлениях.
- L386 `trig_stats(O, ks, W, rng, Ob=None)` — Порог рождения книги ТВХ (§12.2) на всём окне: сработавшие сигналы — средний в час правила (своя ячейка выход…
- L406 `model_scores(F, O, names, at, extra, seed=0, exits=None)` — Каждое правило модели на каждой половине: прирост к книге на сигнал и случайный час.
- L441 `book_exit_rows(O, at, exits)` — Вход книги (час сигнала) с каждой ячейкой выхода — описание, не отбор: средний нетто на сигнал на всём окне и…
- L460 `exit_by_state(F, O, names, at, exits, min_n=30)` — Выход по состоянию (§11.10): в час сигнала, по терцилям каждого поля — лучшая ячейка выхода по среднему на си…
- L507 `exit_rule_scores(F, O, names, at, rules, exits, seed=0)` — Правила выхода модели (§11.10): условия в час сигнала → ячейка выхода. На подходящих сигналах: средний в ячей…
- L558 `shuffled(F, seed)` — Отрицательный контроль: строки состояния (по сигналам) переставлены.
- L566 `rule_text(rule)`
- L575 `run(log=print, since=None, now=None, legs=None, table=None, see…`
- L620 `make_table(log, since, now, legs=None)` — Семь реплеев (вход через k = 0…6 ч) и параметры на каждом часе.
- L661 `load_table(path=None)` — Таблица исходов прошлого прогона (`make_table` её сохраняет).
- L672 `feature_env(legs, days=45)` — → feat(g, k): параметры состояния на час k после сигнала — одним окружением на поиск (§11.8) и книги ТВХ моде…
- L701 `landed(hours, sym, ts, fields=())` — Легла ли сводка часа `ts` у имени (и у BTC, если правило читает его ход): строка часа есть — или есть строка…
- L716 `report(r)`
- L803 `main(argv=None)`

## research/ai_gate/entry_shift.py · 337 строк

Новая точка входа из пути цены (спека 19 §11.7, U4): проверка сдвигом.

- L46 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L47 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L52 `OUT = os.path.join(HERE, 'out')`
- L53 `REPORT = os.path.join(OUT, 'ENTRY-SHIFT.md')`
- L54 `LATEST = os.path.join(OUT, 'entry_shift.json')`
- L55 `HYPS_FILE = os.path.join(OUT, 'entry_hyps.json')`
- L57 `H = 3600.0`
- L58 `MIN_HALF = 30`
- L59 `NULL_SEEDS = 3`
- L61 `GRID = [{'id': 'pullback_2pct_3h', 'kind': 'pu…` — Сетка объявлена ДО первого прогона (20.10) и по результатам не меняется.
- L65 `KINDS = ('pullback', 'confirm', 'delay')`
- L68 `valid(h)`
- L80 `trigger(h, bars, at, side='short')` — Момент нового входа или None. `bars` — минутные [t,o,h,l,c,v] от `at`.
- L109 `shifted(legs, h, bars_of, rng=None)` — → [(нога, новая нога | None)]. rng — случайный момент в окне (нуль).
- L123 `recs_of(replayed, legs)` — Записи линейки книги из ответа реплея по ногам (ключ — имя и момент).
- L133 `book_chain(recs, log, now)` — Те же правила после реплея, что у книги: возраст имени, охрана рынком.
- L143 `per_signal(pairs, recs_by_key, halves_at)` — Средний нетто на маржу на сигнал (не сработавший — 0) и на сработавший, по половинам.
- L164 `run(log=print, since=None, limit=None, now=None, src=None, repl…`
- L278 `report(r)`
- L310 `main(argv=None)`

## research/ai_gate/eq_cell_check.py · 57 строк

Сдвинутые входы книг ТВХ без записи реплея (10.11), только чтение: для каждого — реплей в ЕГО ячейке выхода и…

- L12 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L13 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L19 `ts(t)`
- L23 `main()`

## research/ai_gate/gate_books.py · 359 строк

Ветки судьи спеки 19 кассой (этап N3): из журнала решений и позиций книг.

- L40 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L41 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L46 `OUT_MD = os.path.join(HERE, 'out', 'AI-gate-book…`
- L47 `OUT_JSON = os.path.join(HERE, 'out', 'AI-gate-book…`
- L48 `SEEDS = 20`
- L49 `JUDGE_DAY = '2026-11-10'`
- L50 `H = 3600`
- L51 `PERP_RE = re.compile('\\b([0-9A-Z]{2,25}USDT)\\b')`
- L52 `MODEL_BRANCH = re.compile('^m\\d+$')`
- L57 `entry_index(rows)` — {ветка: {ключ: решение}} по строкам входа; повтор — не ветка.
- L68 `close_index(rows)` — {ключ: момент закрытия} — первое «close» сторожа с вердиктом.
- L77 `filt(recs, book, dec)` — → (оставленные, убрано, без решения).
- L92 `cut_by_hour(recs, book, dec)` — {час входа: сколько убрал судья} — для жребия той же формы.
- L102 `rand_cut(recs, n_by_hour, rng, pool=None)` — Жребий той же формы, что судья: столько же отказов в тот же час.
- L127 `k_of(rec, t)` — Отметка часа после момента t (≥ 1); None — позиция уже вышла раньше.
- L140 `close_at(rec, k, why)`
- L145 `apply_closes(recs, book, closes, why)` — Закрыть позиции по {ключ: момент}; → (записи, число закрытых, [(i, k)]).
- L158 `rand_closes(recs, ks, rng, why)` — Столько же закрытий тех же часов держания у случайных живых позиций.
- L174 `delist_closes(recs, book, events)` — {ключ: момент объявления} — позиции, открытые в момент объявления Bybit о делистинге имени.
- L191 `cash_net(book, recs, now, ctx)` — Касса книги НЕТТО: тот же путь, что у книг — строки, издержки, свод.
- L207 `run(log=print)`
- L289 `pp(x)`
- L293 `report(r)`
- L332 `main(argv=None)`

## research/ai_gate/gate_run.py · 532 строк

Запись вперёд судьи (спека 19, этап N3): решения в реальном времени.

- L39 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L40 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L45 `OUT = os.path.join(HERE, 'out')`
- L46 `DECISIONS = os.path.join(OUT, 'decisions')`
- L47 `RECORD = os.path.join(OUT, 'record')`
- L48 `WATCH = os.path.join(RECORD, 'watch.json')`
- L49 `LATEST = os.path.join(OUT, 'latest.json')`
- L50 `PUBLISHED = os.path.join(RECORD, 'published_hour.tx…`
- L51 `NEWS_LATEST = os.path.join(ROOT, 'research', 'news', …`
- L52 `MS_LATEST = os.path.join(ROOT, 'research', 'market_…`
- L53 `TRAIN_WAIT = os.path.join(ROOT, 'research', 's8_loop…`
- L55 `GATE_SINCE = 1792346400`
- L56 `LEARN_SINCE = 1792522800`
- L57 `BOOKS = (('optimal', 'long'), ('optimal_h', 'sh…`
- L58 `LATE_H = 6`
- L59 `REPEAT_MOD = 20`
- L60 `BUDGET_DAY_USD = 8.0`
- L61 `CROWD_SHIFT = 0.1`
- L62 `HEARTBEAT_S = 6 * 3600`
- L63 `TRAIN_WAIT_STALE_S = 3600`
- L64 `NEWS_STALE_S = 45 * 60`
- L65 `MS_STALE_S = 2 * 3600`
- L66 `H = 3600`
- L67 `MODEL_REGISTRY = None`
- L70 `_peak_mb()`
- L78 `key_of(book, r)`
- L82 `holder_of(recs, book, dec, closes, r)` — Ключ позиции ВЕТКИ, которая держит имя `r` в час его входа, или None.
- L120 `is_repeat(key)`
- L124 `day_of(t)`
- L128 `read_decisions(days=None)`
- L141 `spent_today(rows, now)`
- L146 `file_age(path, now)`
- L153 `pick_new(cands, judged, now)` — Кандидаты без решения, не раньше дня рождения и не старше LATE_H.
- L164 `watch_triggers(w, sym, now_ms, news, events, crowd_now)` — Событие для сторожа с прошлой проверки → список причин (пусто — нет события).
- L180 `write_rows(rows, full=None)`
- L192 `model_pass(recs, dec_by, dossier_of, now, out_rows, full, build…` — Решения книг-фильтров модели (спека 19 §12.1) по входам Depth Short.
- L245 `candidates(log)` — Позиции книг Depth так, как они живут (шорты — после возраста и охраны).
- L263 `run(log=print, client=None, dry=False, now=None)`
- L464 `summary(rows, now, stats, t0, fresh, news_age, ms_age)`
- L504 `main(argv=None)`

## research/ai_gate/judge.py · 314 строк

Ядро судьи спеки 19: досье решения, вызов модели, разбор ответа, цена.

- L33 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L34 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L35 `KEY_PATH = os.path.join(ROOT, 'tools', 'app_api', …`
- L37 `MODEL = 'claude-opus-5-5'`
- L38 `EFFORT = 'medium'`
- L39 `MAX_TOKENS = 16000`
- L40 `PROMPT_V = 'v1-2026-10-18'`
- L41 `FALLBACK_BETA = 'server-side-fallback-2026-07-01'`
- L43 `PRICES = {'claude-opus-5-5': {'in': 4.0, 'out': …` — $ за миллион токенов; источник — platform.claude.com/docs/en/about-claude/pricing (WebFetch 18.10.2026)
- L46 `PRICES_SRC = 'https://platform.claude.com/docs/en/ab…`
- L48 `SYSTEM_ENTRY = <текст, 8 строк>`
- L57 `SYSTEM_HOLD = <текст, 8 строк>`
- L67 `SYSTEM_REVIEW = <текст, 9 строк>`
- L78 `schema_review()`
- L93 `parse_review(stop_reason, text)` — → (разбор | None, why): ответ вне схемы — отказ, не мнение.
- L118 `review_dossier(entry_dossier, decision_row, outcome, path)` — Досье разбора (§11.3): досье на момент входа КАК БЫЛО, решение с причинами, исход и путь. Ничего из будущего…
- L128 `ask_review(client, d)` — Один вызов разбора → строка журнала (`kind: review`); та же дорога, что `ask`.
- L135 `SYSTEM_LEARN_ADD = <текст, 3 строк>`
- L138 `PROMPT_V_LEARN = 'learn-v2-2026-10-29'`
- L141 `ask_learn(client, dossier)` — Учащаяся ветка (§11.4): промпт входа + пояснение двух блоков досье.
- L150 `schema(words)`
- L160 `KINDS = {'entry': (SYSTEM_ENTRY, ('open', 'skip…`
- L164 `read_key(path=KEY_PATH)`
- L173 `cost_usd(usage, model)` — Цена вызова по прайсу модели, которая ОТВЕТИЛА; неизвестная модель — None.
- L183 `parse_verdict(stop_reason, text, words)` — → (verdict | None, why). Ответ вне схемы — не мнение, а отказ.
- L204 `make_client(key)`
- L209 `ask(client, kind, dossier)` — Один вызов → строка журнала: решение, причины, модель, токены, цена, задержка.
- L216 `_call(client, kind, system, out_schema, payload, parse, default)` — Общая дорога вызова: модель, усилие, схема, запасная модель; отказ и ответ вне схемы — умолчание с пометкой `…
- L263 `REC_KEYS = ('lev', 'fav_bp', 'arm', 'hand', 'rr', …`
- L266 `moves(closes_by_hour, at_s)` — Ход цены к часу решения: 1/4/24/168 ч, в %. closes_by_hour — {начало часа с: close}.
- L283 `news_for(items, sym, at_ms, hours=72, cap=10)` — Новости по имени до момента решения (за `hours`), свежие первыми.
- L293 `market_news(items, at_ms, hours=24, cap=10)`
- L300 `dossier(kind, rec, book, side, at_s, *, px=None, crowd=None, ma…` — Досье для судьи. news=None — ветка без новостей (`ai_plain`): блоков новостей нет вовсе.

## research/ai_gate/lab_check.py · 101 строк

Сквозная проверка книг ТВХ модели после починок 10.11 — только чтение.

- L18 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L19 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L24 `FIX_AT = 1794300600.0`
- L25 `H = 3600.0`
- L28 `ts(t)`
- L32 `main()`

## research/ai_gate/lessons.py · 585 строк

Уроки судьи: предложение моделью, приём ЧИСЛОМ (спека 19 §11.4, U2).

- L49 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L55 `LESSONS = os.path.join(HERE, 'out', 'lessons.json…`
- L56 `OUT = os.path.join(HERE, 'out')`
- L57 `LATEST = os.path.join(OUT, 'lessons_latest.json')`
- L58 `REPORT = os.path.join(OUT, 'LESSONS.md')`
- L59 `PATHS = os.path.join(OUT, 'reviews')`
- L61 `MIN_CASES = 20`
- L62 `MIN_HALF = 8`
- L63 `P_MAX = 0.1`
- L64 `DRAWS = 400`
- L65 `MAX_RULES = 20`
- L66 `REVIEW_DAYS = 7`
- L67 `DOS = ('skip', 'take')`
- L68 `MIN_TAKE_REJECTED = 5`
- L69 `MISTAKE_DAYS = 30`
- L70 `MISTAKE_K = 5`
- L71 `OPS = ('<', '<=', '>', '>=')`
- L72 `SKIP_KEYS = ('news_on_this_coin_72h', 'market_headl…`
- L77 `leaves(d, pre='')`
- L85 `fields_of(dossier)` — Числовые поля досье плоско + два производных (объявлены здесь).
- L98 `catalog(cases)`
- L109 `load_dossiers()`
- L128 `load_paths()`
- L140 `cases(decisions=None, dossiers=None, paths=None)` — Входы ai_news, решённые моделью, с досье и закрытым путём.
- L167 `rule_id(rule)`
- L174 `valid(rule, cat)` — → причина отказа или None. Поле — из каталога, знак — из словаря, число — число.
- L193 `matches(rule, f)`
- L204 `_half(xs, rule, rng)` — `p_random` — доля случайных выборок того же размера, НЕ ЛУЧШИХ правила: у skip — не хуже подходящих (средний…
- L223 `test_rule(rule, cs, seed=0)` — Обе половины по времени; всего; вердикт по объявленным порогам.
- L253 `SYSTEM_LESSONS = 'You are improving the entry judge of a…`
- L262 `schema_lessons()`
- L273 `parse_lessons(stop, text)`
- L287 `propose(client, cs, cat, state, now)`
- L311 `SIMILAR_K = 5`
- L312 `SIMILAR_SAME = 3`
- L315 `_utc(ts)`
- L319 `mistakes(cs, at_s, days=MISTAKE_DAYS, k=MISTAKE_K)` — Свои ошибки ДО момента решения (§11.4, 29.10): отклонённые входы последних `days` суток, вышедшие в плюс у ба…
- L342 `similar(cs, sym, side, crowd_now, at_s, k=SIMILAR_K)` — Похожие закрытые случаи ДО момента решения: то же имя (свежие, до `SIMILAR_SAME`), затем та же сторона с ближ…
- L364 `load_state(path=None)`
- L373 `lessons_text(state)` — Принятые уроки словами — для досье и промпта учащейся ветки.
- L386 `learn_still_rejects(state, cs, decisions)` — Мера обучения: сколько входов, подходящих под ПРИНЯТОЕ правило take, ветка `ai_learn` всё же отклонила после…
- L403 `run(log=print, now=None, client=None, dry=False, cs=None, path=…`
- L492 `report(state, out)`
- L538 `main(argv=None)`

## research/ai_gate/model_books.py · 1040 строк

Книги, которые заводит модель (спека 19 §12, решение владельца 2026-10-21).

- L43 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L44 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L48 `OUT = os.path.join(HERE, 'out')`
- L49 `REGISTRY = os.path.join(OUT, 'model_books.json')`
- L50 `ENTRY_STATE = os.path.join(OUT, 'model_entry.json')`
- L51 `REPORT = os.path.join(OUT, 'MODEL-BOOKS.md')`
- L52 `LATEST = os.path.join(OUT, 'model_books_latest.j…`
- L53 `TICK = os.path.join(OUT, 'record', 'model_tick…`
- L55 `BASE = 'optimal_h'`
- L56 `CAP_LIVE = 10`
- L57 `CAP_ENTRY = 3`
- L58 `MAX_EXIT_RULES = 3`
- L59 `MAX_CLOSE_RULES = 3`
- L60 `CLOSE_HMAX = 23`
- L61 `PER_WEEK = 2`
- L62 `SOFT_MIN = 10`
- L63 `SOFT_P = 0.2`
- L64 `RETIRE_MIN_D = 10`
- L65 `WINDOW_D = 10`
- L66 `IDLE_D = 30`
- L67 `DEP = 10000`
- L68 `SEEDS = 20`
- L69 `EDGE_S = 300`
- L75 `LATE_S = 24 * 3600` — Час судится, когда его сводка ЛЕГЛА (содержимое), а не по часам (09.11): сводки пишет цикл S8, и пока он учит…
- L76 `UNMEASURED = -2`
- L77 `H = 3600`
- L78 `DAY = 86400`
- L79 `WEEK_S = 7 * DAY`
- L84 `load(path=None)`
- L94 `save(reg, path=None)`
- L103 `BOOK_EXIT = 's0:t2:book'`
- L106 `sig(kind, rule)` — Подпись правила: вид, условия (поле, знак, порог), окно и выход (§11.9; выход книги поля не несёт — подписи к…
- L116 `live(reg)`
- L120 `key_of_book(bid)`
- L124 `next_id(reg)`
- L129 `matches(rule, f)` — Все условия выполнены; нет числа — не выполнено (как `first_k`).
- L141 `rule_text(kind, rule)`
- L155 `soft_skip(a)` — Порог рождения фильтра (§12.2) по итогу урока на ВСЕХ случаях.
- L168 `soft_entry(a)` — Порог рождения книги ТВХ (§12.2) по таблице поиска на всём окне.
- L181 `soft_exit(a)` — Порог рождения книги «свой выход» (§11.10): подходящих ≥ 10, в ячейке лучше, чем с выходом книги у тех же, сл…
- L195 `exit_candidates(search, rules_file)`
- L216 `skip_candidates(lstate)`
- L230 `entry_candidates(search, rules_file)`
- L253 `soft_close(a)` — Порог рождения правила закрытия (§11.11): подходящих ≥ 10, закрыть лучше, чем держать у тех же, случайный час…
- L267 `close_candidates(search_close, rules_file)`
- L289 `close_rules_for_birth(cands)` — Правила закрытия для новой книги ТВХ: прошедшие порог, по p, приросту и числу, ≤ MAX_CLOSE_RULES.
- L296 `close_rule_text(r)`
- L300 `exit_rules_for_birth(cands)` — Правила выхода для новой книги ТВХ (§11.10): прошедшие порог, по p и числу, не больше MAX_EXIT_RULES; первое…
- L313 `exit_for(b, f, at)` — Ячейка выхода книги ТВХ для входа в момент `at` по состоянию `f` часа входа: первое правило выхода, чьи услов…
- L331 `births(reg, cands, now)` — Рождение по порогу и пределам (§12.2–12.3) → (родились, ждут мест). Книга ТВХ рождается со своими правилами в…
- L382 `births_gated(reg, cands, now, log=print)` — Рождение под выключателем AI lab (`switches.LAB_OFF`, архив 28.12).
- L398 `day_str(t)`
- L402 `retire_why(b, days_book, days_base, now)` — Причина отставки (§12.5) или None. `days_*` — {день: (usd, позиций)}. Отставляется книга, чьё нетто за окно н…
- L428 `retire(reg, days_of, now)` — `days_of(key)` → {день: (usd, позиций)} или None (книга не посчитана).
- L443 `ARCHIVE_WHY = 'архив решением владельца'`
- L446 `archive_except(keep, reg=None, now=None, log=print, dry=False)` — Разовая отставка всех ЖИВЫХ книг, кроме названных (архив 28.12).
- L476 `entry_decide(b, legs, feat, state, now)` — Первый час k ≤ W по условию для сигналов после рождения → новые решения.
- L525 `close_decide(b, legs_shifted, feat, state, now)` — Ранний выход (§11.11): у живых входов книги (с `close_since`) каждый прожитый час судится правилами закрытия…
- L572 `close_index_of(b, state)` — {(имя, момент входа): момент решения «закрыть»} по состоянию книги.
- L586 `apply_closes(recs, b, state, why)` — Записи книги ТВХ с ранними выходами по решениям (`wave.guard_record`, как сторож).
- L605 `shifted_legs(b, legs, state)` — Сдвинутые входы книги: вход в час срабатывания; один на (имя, час).
- L622 `mark_no_cell(state, pairs, now, ex, book_lev=None)` — Вход без ячейки выхода (10.11): правило сработало, но ячейка «равный риск» у позиции не строится (`run_d10.eq…
- L641 `tick(log=print, now=None, dry=False)` — Часовой проход книг ТВХ: решения о часе входа и реплей сдвинутых входов.
- L725 `cash_days(recs, now, ctx)` — Нетто ячейки $10k тем же путём, что книги: итог и {день: (usd, позиций)}.
- L740 `run(log=print, now=None, dry=False, client_cands=None)`
- L865 `pct(x)`
- L869 `report(r)`
- L911 `attach_closes(log=print, now=None, dry=False, force=False)` — Живым книгам ТВХ — правила закрытия последнего разреза (§11.11) с ближайшего часа; прежние входы не пересматр…
- L943 `attach_exits(log=print, now=None, dry=False, force=False)` — Живые книги ТВХ без правил выхода получают прошедшие порог правила выхода последнего поиска с `exit_since` =…
- L977 `main(argv=None)`

## research/ai_gate/no_cell_count.py · 24 строк

Сколько решений книг ТВХ помечено «нет ячейки равного риска» (10.11), когда был последний тик и его хвост лог…

- L9 `HERE = os.path.dirname(os.path.abspath(__file_…`

## research/ai_gate/path_review.py · 252 строк

Разбор пути закрытых сделок судимых книг (спека 19 §11.2, этап U0).

- L36 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L37 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L43 `OUT = os.path.join(HERE, 'out')`
- L44 `REVIEWS = os.path.join(OUT, 'reviews')`
- L45 `LATEST = os.path.join(OUT, 'paths_latest.json')`
- L46 `NOMINAL_MARGIN = 25.0`
- L47 `REVIEW_CAP = 40`
- L50 `load_dossiers(keys)` — ключ → досье ветки ai_news на момент входа из записи (нет записи — нет ключа).
- L70 `reviews(paths, client, log, now, dry=False, cap=REVIEW_CAP)` — Разбор судьёй закрытых сделок с решением ai_news, ещё не разобранных.
- L116 `read_paths(days=None)`
- L131 `write_paths(rows)`
- L142 `review(rec, book, src, mkt, R)`
- L161 `run(log=print, now=None, src=None, mkt=None, books=None, client…`
- L230 `main(argv=None)`

## research/ai_gate/patterns.py · 369 строк

Поиск паттернов моделью → правила новой ТВХ по состоянию рынка (спека 19 §11.7–11.8, U4b).

- L27 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L31 `MAX_HYPS = 5`
- L32 `SAMPLE = 200`
- L34 `SYSTEM_PATTERNS = 'You are searching for a better entry m…`
- L47 `OPS = ('<=', '>=')`
- L50 `schema()`
- L73 `parse(stop, text)`
- L90 `valid(rule, catalog)`
- L115 `valid_exit(rule, catalog)` — Правило выхода (§11.10): 1–3 условия из каталога, ячейка из сетки и не выход книги.
- L137 `valid_close(rule, catalog)` — Правило закрытия (§11.11): 1–3 условия из каталога, последний час 1–23.
- L160 `sig_close(rule)`
- L164 `sig_exit(rule)`
- L168 `sig(rule)` — Подпись правила: условия, окно и выход (выход книги — без поля, как до §11.9).
- L175 `summary(paths)` — Сводка путей по выходам и формам — медианы, из чисел U0.
- L203 `catalog_from_table(path=None)` — Каталог полей с диапазонами — из таблицы поиска (`entry_search`).
- L220 `run(log=print, client=None, paths=None, rules_file=None, catalo…` — Предложить правила входа по состоянию и дописать их в файл правил поиска.
- L337 `main()` — Отдельный проход (по заданию): недельный идёт из `lessons.py`.

## research/ai_gate/peek.py · 47 строк

Заглянуть в судью на сервере (только чтение): хвост лога прохода, свежесть кандидатов книг Depth (последний ч…

- L13 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L14 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L19 `ts(t)`
- L23 `main()`

## research/ai_gate/peek_dossier.py · 50 строк

Одно досье ветки ai_news из записи (только чтение, 20.10): какие поля и в каком виде видит судья — для катало…

- L11 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L14 `leaves(d, pre='')`
- L22 `main()`

## research/ai_gate/redecide_empty.py · 124 строк

Дорешить решения книг ТВХ, принятые на пустых полях правила (решение владельца 10.11).

- L26 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L27 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L32 `WHY = 'решение 09.11 и раньше — на пустых пол…`
- L35 `suspicious(b, d)`
- L44 `ts(t)`
- L48 `main(argv=None)`

## research/ai_gate/redecide_trace.py · 75 строк

Где теряются дорешённые входы книг ТВХ (10.11), только чтение: каждый дорешённый вход проводится по шагам кни…

- L11 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L12 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L17 `H = 3600.0`
- L20 `ts(t)`
- L24 `main()`

## research/ai_gate/regime_split.py · 213 строк

Разрез исходов короткого входа по состоянию имени и рынка (вопрос владельца 25.10: как ловить трендовые паден…

- L26 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L27 `ROOT = os.path.abspath(os.path.join(HERE, '..'…`
- L31 `OUT = os.path.join(HERE, 'out')`
- L32 `REPORT = os.path.join(OUT, 'REGIME-split.md')`
- L33 `LATEST = os.path.join(OUT, 'regime_split.json')`
- L34 `FIELDS = ['px_4h', 'px_24h', 'px_168h', 'btc_24h…`
- L36 `CONFIRM = [('упало ≤ −2 %', -np.inf, -0.02), ('±2…`
- L37 `DEEP = -0.3`
- L38 `DRAWS = 200`
- L39 `FORWARD = '2026-10-16'`
- L42 `pct(v)`
- L46 `cell(o)`
- L53 `terciles(x)`
- L60 `bucket_ids(x, cuts)` — 0/1/2 — терцили, 3 — не измерено.
- L70 `spread(o, b, nb=3)`
- L76 `null_p(o, b, rng, nb=3)`
- L86 `by_field(F, names, Ob, at, scopes, rng)`
- L110 `confirmation(F, names, Ob, scopes, rng)`
- L133 `run(log=print, now=None)`
- L156 `report(r)`
- L195 `main(argv=None)`

## research/ai_gate/switches.py · 42 строк

Выключатели судьи и AI lab — файлами, как `factory/out/STOP`.

- L23 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L24 `JUDGE_OFF = os.path.join(HERE, 'JUDGE_OFF')`
- L25 `LAB_OFF = os.path.join(HERE, 'LAB_OFF')`
- L28 `_why(path)` — Первая строка выключателя — день и довод; файла нет — None.
- L37 `judge_off()`
- L41 `lab_off()`

## research/ai_gate/switches_on.py · 15 строк

Тестам МЕХАНИКИ судьи и AI lab: выключатели сняты.


## research/ai_gate/trade_path.py · 134 строк

Путь цены ВНУТРИ сделки числами (спека 19 §11.2, этап U0).

- L27 `HOUR = 3600.0`
- L30 `SHAPE_STRAIGHT = 1.0 / 3.0` — Форма пути. «Сразу за»: ход против не больше трети хода за; «сразу против» — зеркально; иначе порядок крайнос…
- L33 `SPIKE_MIN = 15` — Спайк: худший ход против достигнут не позже SPIKE_MIN минут от входа и он не меньше SPIKE_MULT × |итогового х…
- L34 `SPIKE_MULT = 2.0`
- L37 `_dir(side)`
- L41 `metrics(bars, side, entry_px, at, exit_ts, take_px=None, floor_…` — Меры пути по барам `[t, o, h, l, c, v]` в окне [at, exit_ts].
- L105 `SHAPE_RU = {'straight_for': 'сразу за', 'straight_…`
- L108 `SHAPE_EN = {'straight_for': 'straight in favour', …`
- L113 `words(m, lang='ru')` — Одной строкой для досье и приложения — из чисел, не рядом с ними.

## research/asset_groups/check_coverage.py · 180 строк

Проверка группировки активов: покрытие, дубликаты, опечатки, размер групп.

- L25 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L26 `GROUPS = os.path.join(HERE, 'groups.yaml')`
- L27 `UNIVERSE = os.path.join(HERE, '..', 'a1_universe',…`
- L29 `MIN_HISTORY = 365`
- L30 `BIG_GROUP_PAIRS = 200`
- L33 `parse_groups(path)` — Читает плоский YAML вида `ключ:` + список ` - ЗНАЧЕНИЕ`.
- L59 `eligible()` — Активы, способные попасть хотя бы в одно окно walk-forward.
- L72 `main()`

## research/asset_groups/liquidity.py · 130 строк

A3 — подневная ликвидность каждого актива по хранилищу A2.

- L43 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L44 `RESEARCH = os.path.dirname(HERE)`
- L45 `OUT = os.path.join(HERE, 'out')`
- L46 `PARQUET = os.path.join(RESEARCH, 'a2_storage', 'o…`
- L48 `MEMORY_SHARE = 0.55`
- L51 `memory_limit_mb()`
- L56 `connect()`
- L68 `partitions(interval)`
- L76 `scan(con, path)` — Подневный агрегат одной партиции.
- L97 `main()`

## research/asset_groups/pairs.py · 210 строк

A3 — кандидаты в пары на момент окна.

- L50 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L51 `OUT = os.path.join(HERE, 'out')`
- L52 `UNIVERSE = os.path.join(HERE, '..', 'a1_universe',…`
- L57 `FORM_DAYS = 90`
- L58 `MIN_DAYS_IN_WINDOW = 30`
- L59 `MIN_SHARE_TRADED = 0.9`
- L60 `MAX_TURNOVER_RATIO = 10.0`
- L62 `META_SECTIONS = ('duplicate_listings', 'mechanically_li…`
- L66 `load_groups()`
- L82 `load_liquidity(interval)` — Подневный ряд ликвидности, ключ — базовый актив, не символ.
- L102 `state_at(liq, universe, t)` — Ликвидность каждого актива на дату `t`, только по прошлому.
- L132 `candidates(groups, of_group, meta, st, max_ratio=MAX_TURNOVER_R…`
- L157 `grid(start, end, step_days)`
- L165 `main()`

## research/asset_groups/report.py · 180 строк

Формирует отчёт A3 в markdown из groups.yaml и candidates_*.json.

- L15 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L16 `OUT = os.path.join(HERE, 'out')`
- L22 `SHOW_WINDOWS = ('2022-12-28', '2023-06-26', '2024-06-2…`
- L26 `main()`

## research/b1_book/absorb.py · 365 строк

Поглощение в стакане: крупный стоит, его выедают, он подставляет снова.

- L113 `QBIG = 0.98`
- L114 `BIG = 2.0`
- L115 `HOLD = 10`
- L116 `EAT = 1.0`
- L117 `REFILL = 0.5`
- L118 `MIN_LEVELS = 5`
- L119 `CAL = 900`
- L123 `MIN_CAL = 300` — Квантиль требует больше выборки, чем медиана: при 120 наблюдениях 98-я процентиль есть третье по величине зна…
- L126 `quantile(vals, q)` — Значение, которого не превышает доля `q` выборки.
- L140 `class Side` — Отслеживание одного кандидата на одной стороне.
  - L143 `Side.__init__(self)`
  - L152 `Side.reset(self, price, size, now)`
  - L159 `Side.state(self)`
- L169 `biggest(levels, best, reach, long)` — Самый крупный по нотионалу уровень В ДОСЯГАЕМОСТИ цены.
- L212 `class Tracker` — Поглощение по обеим сторонам одного инструмента.
  - L215 `Tracker.__init__(self, symbol)`
  - L234 `Tracker.reach(self, long)` — Докуда цена доходила за окно удержания, или `None`.
  - L241 `Tracker.chain(self)` — Сводка «докуда дошли» для страницы наблюдения.
  - L249 `Tracker.step(self, bids, asks, sec, now)` — Шаг на новом снимке книги.
  - L311 `Tracker._verdict(self, long, price, notional, med, n, usual, gate, seen)`
  - L359 `Tracker.signal(self)` — Сторона, на которой поглощение подтверждено, или `None`.

## research/b1_book/book.py · 216 строк

Стакан: состояние, применение обновлений, снимок.

- L47 `BANDS = (0.0005, 0.001, 0.0025, 0.005)`
- L48 `LADDER = 10`
- L55 `STORE_LADDER = 0` — В ФАЙЛ пишется книга целиком, а не лесенка для глаз. Причина найдена вопросом владельца «можно ли прогнать пр…
- L58 `class Book` — Одна сторона рынка по одному инструменту.
  - L66 `Book.__init__(self, symbol)`
  - L78 `Book.clear(self)`
  - L84 `Book.ready(self)`
  - L88 `Book.apply(self, msg)` — Применить сообщение темы `orderbook`.
  - L98 `Book._apply(self, msg)`
  - L128 `Book._side(book, rows)`
  - L142 `Book.best(self)`
  - L148 `Book.sample_view(self, ladder=LADDER, bands=BANDS)` — То же, что `sample`, но БЕЗ обнуления счётчика обновлений.
  - L160 `Book.sample(self, ladder=LADDER, bands=BANDS)` — Снимок для записи: лучшие, лесенка и объём в полосах.
  - L169 `Book._sample(self, ladder=LADDER, bands=BANDS)`
- L202 `parse_trades(msg)` — Сделки темы `publicTrade` в компактный вид.

## research/b1_book/collect.py · 8775 строк

Сбор стакана и ленты площадки исполнения живьём.

- L69 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L74 `SHADOW_STATUS = os.path.join(os.path.dirname(os.path.di…` — Файлы тени ядра: статус пишет `bot run`, маркер выключения — `tools/run_bot.sh --off` (решение владельца 2026…
- L76 `SHADOW_OFF = os.path.join(os.path.dirname(os.path.di…`
- L78 `OUT = os.path.join(HERE, 'out')`
- L82 `DCA_TRADES = 200` — Сколько сделок DCA-книги уезжает на страницу. Не «сколько их есть»: счёт закрытых позиций считает свод, а уре…
- L102 `WS_URL = 'wss://stream.bybit.com/v5/public/linea…`
- L121 `DEPTH = 50` — Глубина темы orderbook. Пятьдесят уровней — это НЕ проценты, а полсотни цен подряд, и у плотных инструментов…
- L122 `DEEP_DEPTH = 200`
- L123 `DEEP = ('BTCUSDT', 'ETHUSDT')`
- L126 `DEPTH_LADDER = (500, 200, 50)` — Лестница отступления: площадка может не принять глубину, и тогда берём мельче, а не остаёмся без стакана вовс…
- L127 `PING_SEC = 20`
- L130 `MARK_STALE_S = 120.0` — Живая отметка открытых DCA берёт последнюю записанную середину, пока стакан пуст на переподключении, — не ста…
- L131 `SAMPLE_SEC = 1`
- L136 `SHARD_SYMBOLS = 40` — Символов на одно соединение. Полный список площадки — это больше тысячи тем, и одно соединение их не унесёт:…
- L137 `REST_HOST = 'https://api.bybit.com'`
- L138 `UNIVERSE_JSON = os.path.join(os.path.dirname(HERE), 'a1…`
- L142 `RECOUNT_HOURS = 24` — Глубина автоматического пересчёта. Живые сделки свежее него дописываются как есть — они уже под нынешними пра…
- L143 `STATUS_SEC = 5`
- L154 `SYMBOLS_DEFAULT = 'all'` — Состав сбора живёт ЗДЕСЬ, а не в строке запуска. Пока он был только в консоли, перезапуск командой из README…
- L155 `SYMBOLS = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPU…`
- L163 `RAW = ('ARBUSDT',)` — Сырой поток изменений книги тяжёл, поэтому пишется по одной монете: по нему меряется восполнение уровня внутр…
- L166 `_median(xs)` — Медиана списка. Пустой список сюда не приходит — вызывающий обязан проверить: медиана пустоты есть ноль ровно…
- L175 `HEAT_BIN_BP = 5.0`
- L176 `HEAT_LEVELS = 50`
- L179 `_nice(x)` — Округление до двух значащих цифр: корзина цены читается с оси.
- L187 `heat_minutes(rows, levels=HEAT_LEVELS)` — Снимки стакана часа → покоящийся нотионал по минутам и корзинам цены.
- L238 `minute_bars(rows)` — Сделки -> минутные свечи `[t, o, h, l, c, объём]`.
- L263 `signals_version()` — Текущая версия правил — одним местом, чтобы не разъехалась.
- L268 `METRICS_POLL_SEC = 300`
- L271 `metrics_rows(tickers, have)` — Разбор ответа tickers: funding, интерес, базис по каждому символу.
- L299 `WRITE_KINDS = ('book', 'trades', 'metrics', 'liq', 's…` — Виды рядов, у каждого свой файл на символ. Список — источник числа дескрипторов; при добавлении вида запрос о…
- L302 `nofile_want(n_syms)` — Сколько дескрипторов нужно писателю при n символах.
- L317 `raise_nofile(log, want)` — Поднять лимит открытых файлов под полный список символов.
- L339 `fetch_instruments(host=REST_HOST)` — Справочник линейных контрактов площадки, все страницы.
- L357 `usdt_perps(instruments)` — Из справочника — торгуемые линейные USDT-перпы.
- L365 `non_crypto_bybit(universe_path=UNIVERSE_JSON)` — Не-крипто символы Bybit: справочник плюс курируемый список.
- L379 `recent_pick_symbols(hours=6, s8_root=None)` — Символы из выборов модели за последние часы.
- L417 `HOUR = 3600.0`
- L418 `PHASE_TOL = 120.0`
- L421 `disk_rate(samples, now, total)` — Скорость роста занятого места — байт в час, или `None`.
- L454 `disk_symbols(root)` — Символы, по которым на диске уже лежат ряды книги.
- L464 `resolve_symbols(arg, log, root=OUT)` — `--symbols all` — всё, что торгуется, минус не-крипто.
- L496 `shard_split(symbols, size=SHARD_SYMBOLS)` — Разбивка списка на шарды соединений, устойчивая по порядку.
- L502 `GROUPS_YAML = os.path.join(os.path.dirname(HERE), 'as…`
- L506 `parse_groups_yaml(path=GROUPS_YAML)` — Разметка A3 `группа: [активы]` — крошечный разбор под наш формат.
- L532 `symbol_groups(symbols, groups_path=GROUPS_YAML, universe_path=U…` — Символы сбора по группам A3: [{id, symbols}, …] + «прочие».
- L563 `class LogBuf` — Журнал для страницы: кольцо строк плюс сквозной номер.
  - L571 `LogBuf.__init__(self, keep=60)`
  - L575 `LogBuf.add(self, line)`
  - L579 `LogBuf.since(self, k)` — Вернуть `(всего строк, новые для того, у кого есть k)`.
- L587 `class Shard` — Одно соединение с площадкой: свои темы и свой цикл переподключения.
  - L596 `Shard.__init__(self, idx, symbols, coll)`
  - L613 `Shard.topics(self)`
  - L624 `Shard.send_sub(self, ws, topics)` — Подписка по одной теме, с именем темы в `req_id`: одним запросом площадка отвергает ВСЁ из-за одной негодной…
  - L635 `Shard.on_open(self, ws)`
  - L642 `Shard.on_op(self, ws, msg)` — Служебный ответ. Отклонённая подписка неотличима от тишины рынка, молчать о ней нельзя.
  - L655 `Shard.downgrade(self, ws, topic)` — Стакан не принят на этой глубине — пробуем мельче: мельче хуже, но это данные, а отказ — их отсутствие.
  - L674 `Shard.on_message(self, ws, raw)`
  - L750 `Shard.run(self)`
- L790 `rss_mb()` — RSS этого процесса в МБ по `/proc/self/status`; None — не прочитан.
- L806 `class Collector`
  - L807 `Collector.__init__(self, symbols, raw_symbols, root, log, deep=DEEP, pape…`
  - L904 `Collector.n_msg(self)` — --- агрегаты по шардам -------------------------------------------- Сеть живёт в шардах; здесь только суммы д…
  - L908 `Collector.n_trades(self)`
  - L912 `Collector.n_resets(self)`
  - L916 `Collector.last_msg(self)`
  - L919 `Collector.topics_count(self)`
  - L922 `Collector.live_count(self)`
  - L925 `Collector.shard_state(self)`
  - L935 `Collector.sampler(self)` — Снимок стакана раз в секунду по всем символам.
  - L1007 `Collector.drop_caches(self)` — Сбросить всё, что пересчитывается с диска: кеши страниц и журналов. Возвращает, сколько чего ушло, — для стро…
  - L1030 `Collector.mem_report(self, deep=False, trace=None)` — Кто держит память процесса — по структурам (`memsize.census`).
  - L1043 `Collector.health(self)` — Здоровье сбора — ОДНО определение на страницу и на файл.
  - L1086 `Collector.warm_mid(self, sym)` — Дочитать середину с диска — по одному символу и по запросу.
  - L1137 `Collector.snapshot(self, sym=None, since=0.0, logn=None)` — Состояние для страницы наблюдения — прямо из памяти.
  - L1204 `Collector.candles_files(self, sym, hours=12, end=None)` — Минутные свечи из записей — история глубже памяти сборщика.
  - L1265 `Collector.live_bar(self, sym)` — Живая минута ОДНОГО имени — из памяти, без диска (владелец 17.10: «нужен живой график для открытых сделок»).
  - L1311 `Collector.heat_files(self, sym, hours=12, end=None)` — Тепловая карта лесенки стакана под свечи: записи, не память.
  - L1370 `Collector.rec_path(self)`
  - L1373 `Collector.load_recount(self)` — Поднять сохранённый пересчёт. Отказ не вправе ронять сбор.
  - L1383 `Collector.save_recount(self)` — Записать пересчёт целиком и атомарно.
  - L1399 `Collector.recount(self, hours=24, start=True, sym=None)` — Все сделки под ТЕКУЩИМИ правилами — единственный вид.
  - L1468 `Collector.merge_live(self, rows, at)` — Пересчитанные сделки плюс живые, сделанные ПОСЛЕ счёта.
  - L1491 `Collector._recount_watch(self)` — Сам пересчитывает, когда это нужно, и не чаще.
  - L1528 `Collector._recount_job(self, hours)`
  - L1583 `Collector.jobs_poke(self)` — Немедленно посмотреть очередь заданий (`jobs/`).
  - L1617 `Collector.bot_status(self)` — Статус исполнительного ядра (Rust-тень) — из его файла.
  - L1650 `Collector.journal_marker(text)` — Разобрать маркер журнала тени: (каталог книги, версия кассы).
  - L1668 `Collector.bot_full(self)` — Полные данные страницы ядра: статус, журнал, переоценка.
  - L1816 `Collector._median(a)` — Медиана с честной серединой на чётном числе: sorted[n//2] на двух заполнениях выдавал верхнее из двух за меди…
  - L1828 `Collector._model_round_bp()` — Модельный круг издержек — у самого ядра расчёта, не числом здесь: две записи одной константы однажды разошлис…
  - L1840 `Collector.live_exec(self)` — Живые сделки исполнителя ПРОТИВ бумажного сигнала книги.
  - L2120 `Collector.sit_source(rr_min, traded_gate)` — Ситуационная книга на странице ОДНА, а записей две: торгуемая (свой гейт по отношению, 6 мест, её ведёт тень…
  - L2139 `Collector._model_sig_book(self, key, d)` — Подпись ОДНОЙ книги: читаемые файлы её каталога (имя, mtime, размер). По ней книга пересобирается отдельно от…
  - L2158 `Collector._model_sig(self, s8)` — Подпись файлов всех книг — склейка подписей по книгам.
  - L2165 `Collector._model_book_state(self, key, mdir, now, rr_min=None)` — Состояние книги из кеша ПО КНИГЕ (починка 10.10): живые файлы ситуационных книг меняются каждые несколько мин…
  - L2184 `Collector._day_brake_view(self, now)` — Дневной тормоз для ответа страницы — живой, не из кеша.
  - L2195 `Collector.model_state(self, rr_min=None)` — Состояние модели S8 для страницы: манифест, мысли, живой IC.
  - L2290 `Collector.live_overlay(self, mdir, tr, reviews)` — Живые события сборщика поверх истории выборов и разбора.
  - L2374 `Collector._book_view(self, mdir, mman, rr_min=None, lite=False)` — Сделки, деньги и сводки книги — ОДНИМ кодом на обе дороги.
  - L2474 `Collector.slim_pick(pk)` — Строка выбора без лесенок стакана — то, что читает обзор.
  - L2490 `Collector.slim_review(rv)` — Строка разбора без лесенок — обзор берёт из неё «last: got».
  - L2499 `Collector._model_dir_state(self, mdir, rr_min=None)`
  - L2586 `Collector.model_trades(self, page=0, per=100, arm=None, state=None, sym=N…` — ВСЯ история сделок модели, страницами, со сводкой по всему.
  - L2787 `Collector.ic_summary(rows)` — Живой IC — МЕДИАНА по накопленным сечениям, а не последний час.
  - L2819 `Collector.hour_rows(self, pairs)` — Строки почасовых сводок с кэшом: цена, максимум и минимум часа.
  - L2854 `Collector.model_league(self)` — Лига: что ведёт себя лучше — руки, книги, ситуации, стороны.
  - L2906 `Collector.book_dir_of(self, hz)` — Ключ книги → (каталог, причина отказа).
  - L2931 `Collector.book_rec(self, hz)` — Запись книги по ключу — (запись или None, причина отказа).
  - L2959 `Collector.book_hold(mman, default_h)` — Срок сборки сделок книги; None — у книги нет таймера.
  - L2986 `Collector.arms_twins(trades)` — Тождественны ли руки книги — проверка ЧИСЛОМ, не словом.
  - L3615 `Collector.closed_rows(self, books=None)` — Закрытые сделки всех торгуемых книг — с деньгами.
  - L3736 `Collector._book_pairs(self, rows)` — Парное сравнение книг по ОБЩИМ часам, с интервалом.
  - L3789 `Collector._league_from(self, rows, errors, scanned, now)` — Агрегаты лиги из готовых строк — арифметика без чтения.
  - L3924 `Collector._spearman(xs, ys)` — Ранговая связь — одна реализация на весь сборщик.
  - L3947 `Collector._dca_take_frac(rules_mod, row, ruler=None)` — Доля цели у записи позиции. None — правило по ней неизвестно.
  - L3967 `Collector._dca_adds(fills, notional)` — Доливы позиции для графика: деньги и контракты, а не доля.
  - L4015 `Collector._dca_part_cost(m)`
  - L4018 `Collector._dca_parts_trim(self, exclude_prefix=())`
  - L4052 `Collector._dca_sig(self, DR, now=None)` — Подпись всего, из чего собирается свод DCA: куски шести журналов и три артефакта (путь, mtime, размер). Та же…
  - L4067 `Collector._dca_sig_now(self, DR)`
  - L4091 `Collector._dca_freshen(out, DR, now)` — Свежесть — на каждом ответе, не на пересборке: кешированный свод, у которого возраст застыл, скрыл бы останов…
  - L4116 `Collector._dca_archived(DR, family)` — День, которым семейство книг снято целиком, или None.
  - L4121 `Collector._dca_rows(self, DR, path, acc=None)` — Строки журнала DCA-книг — под замком кеша кусков.
  - L4137 `Collector._dca_rows_locked(self, DR, path, acc=None)` — Строки журнала DCA-книг ТЕКУЩИХ правил — через кеш кусков сборщика (только под `_dca_parts_lock`).
  - L4186 `Collector.dca_trades(self, sym, book)` — Позиции DCA-книги по одной монете — В ФОРМЕ, ЖДАННОЙ ГРАФИКОМ.
  - L4374 `Collector.dca_marks(self, dep=None, ruler=None, sizing=None)` — Живая переоценка открытых позиций DCA-книги — частый опрос.
  - L4488 `Collector.dca_paper(self, dep=None, ruler=None, full=None, sizing=None, w…` — Бумажные DCA-книги: свод из артефакта, сделки из журнала.
  - L4855 `Collector._dca_rebuild_bg(self, dep, ruler, full, sizing, key)` — Пересборка свода в фоне, одна на ключ.
  - L4874 `Collector._dca_family(self, DR, now, art_attr, journal_attr, family, what)` — Свод СЕМЕЙСТВА книг из его артефакта — одним кодом на все.
  - L4922 `Collector.paper_book(self, at=None)` — Бумажная месячная книга: свод из артефакта, транши из журнала.
  - L5009 `Collector.learning(self)` — Умнеет ли модель и переходит ли это в деньги — по дням.
  - L5107 `Collector.book_days(self, hz)` — Дневная статистика ОДНОЙ книги — по просьбе владельца.
  - L5224 `Collector._day_cell(rows)` — Числа одной клетки «день × рука». Одно определение на день, на итог и на обе руки: три реализации одного счёт…
  - L5281 `Collector._s8app_dir(self, key)`
  - L5288 `Collector._s8app_box(self)`
  - L5293 `Collector._s8app_build(self, key, mdir, sig)` — Сборка всех ячеек книги; итог — в кеш, отказ — словами туда же.
  - L5333 `Collector._s8app_state(self, key)` — Ячейки книги для приложения: (ячейки или None, причина, строится ли).
  - L5393 `Collector._s8app_remark(self, cells)` — Живая отметка открытых ног — той же `TR.mark`, что у страниц.
  - L5411 `Collector._s8app_age(self)` — Возраст записи цикла в часах: свежайший файл выборов или разборов книги `h24` — она берёт входы каждый час, и…
  - L5427 `Collector.s8_app(self, focus=None, full=None)` — Свод книг часового цикла для приложения — ответ `/s8`.
  - L5457 `Collector.s8_marks(self, ruler=None, dep=None, sizing=None)` — Отметка открытых одной ячейки — частый опрос, ответ `/s8_marks`.
  - L5480 `Collector.market_vol(self)` — Волатильность рынка по часам — из наших же почасовых сводок.
  - L5573 `Collector.vol_vs_models(self)` — Влияет ли волатильность рынка на результат книг.
  - L5728 `Collector.model_glossary(self)` — Справочник: какие ситуации модель вообще способна читать.
  - L5833 `Collector.model_tournament(self)` — Полный лист турнира политик: все 72 ветки и селектор.
  - L5907 `Collector._run_row(r, now)` — Строка прогона для показа: заметка урезается, не выбрасывается.
  - L5924 `Collector._produced(root, rel, now)` — Файл, который роль обязана была оставить.
  - L5946 `Collector.owner_asks(self)` — Чего система ждёт ОТ ВЛАДЕЛЬЦА, и чем это подтверждено.
  - L5989 `Collector._factory_stopped()` — Первая строка предохранителя круга или None, если его нет.
  - L5998 `Collector.agents_state(self)` — Автономная система: конвейер, границы и что уже построено.
  - L6191 `Collector._cand_live(self, cid)` — Живая книга кандидата: закрытые сделки и деньги по рукам.
  - L6232 `Collector.factory_built(self)` — Что автономная система объявила: механика в корне, книги ветками.
  - L6409 `Collector._cand_decisions(self, cid, rec)` — Множество РЕШЕНИЙ живой книги кандидата.
  - L6430 `Collector.factory_strategy(self, cid)` — Полная карточка ОДНОЙ стратегии автономной системы.
  - L6570 `Collector.model_tree(self)` — Дерево моделей: две руки и их книги, с логикой каждой ветки.
  - L6750 `Collector.entry_px(self, picks)` — Цены входа для выборов, которые их не несут.
  - L6767 `Collector.paths(self, trades, hold_h=None)` — Просадка по каждой сделке — из тех же почасовых сводок.
  - L6788 `Collector.dd_money(trades)` — Просадку в деньги и в доли депозита — ПОСЛЕ расчёта счёта.
  - L6799 `Collector.marks(self, trades)` — Текущая середина по символам открытых сделок.
  - L6817 `Collector.model_marks(self, hz=None)` — Только переоценка открытых сделок — для частого опроса.
  - L6874 `Collector.trade_by_id(self, tid)` — Сделка по короткому id — поиск по всем книгам разом.
  - L6975 `Collector._jsonl_file_stat(path, what, who=None)`
  - L6985 `Collector._jsonl_who(depth=2)` — Имена двух вызывающих выше `_jsonl`: читатель и его заказчик.
  - L6996 `Collector._jsonl_cost(entry)` — Сколько памяти держит запись кеша — байты объектов.
  - L7001 `Collector._jsonl(path, pin=False)` — Строки файла из кеша. `pin` — файл читается периодическим сторожем: закрепляется и из кеша не выбрасывается (…
  - L7071 `Collector._jsonl_trim()`
  - L7093 `Collector.trades(self, sym=None)` — История бумажных сделок и сводка — по требованию, не в опросе.
  - L7121 `Collector.disk_view(self)` — Диск в человеческих единицах, с запасом хода в сутках.
  - L7144 `Collector.diskstat(self)` — Сколько занято, с какой скоростью растёт и надолго ли хватит.
  - L7176 `Collector.statuser(self)`
  - L7196 `Collector.stall_meter(self)` — Замирание процесса (19.10): поток просыпается каждые 0.25 с и меряет, насколько позже обещанного. Опоздание —…
  - L7212 `Collector.reporter(self)` — Строка в журнал раз в минуту: прогон, который молчит, неотличим от повисшего.
  - L7255 `Collector.metrics_poll(self)` — Funding, открытый интерес и базис — раз в 5 минут, один запрос на все символы. Ставка и интерес доказали ценн…
  - L7279 `Collector.sit_load_positions(self, books)` — Открытые позиции КАЖДОЙ книги сканера, без исключений.
  - L7299 `Collector.sit_watch(self)` — Живой сторож выходов ситуационной книги.
  - L7467 `Collector.sit_noise(self, sym, now)` — Живой шум монеты: минутный размах середины, б.п. (v12).
  - L7534 `Collector.sit_absorb_now(self, mdir)` — Живое поглощение событий книги: pnl сразу после закрытия.
  - L7578 `Collector._sit_scan(self, root, sheet, want, books, now, armed)` — Один тик сканера входов: лист сечения против живых цен.
  - L7914 `Collector._brake_books(self)` — Книги, которые тормоз СЧИТАЕТ: торгуемые без эхо. Эхо-книги (`ECHO_BOOKS`) в сумму не входят — читать их журн…
  - L7923 `Collector._brake_sig_book(self, name)`
  - L7935 `Collector._brake_sig(self, now)` — Подпись входов тормоза: журналы торгуемых книг и день UTC.
  - L7951 `Collector._brake_rows(self, mem)` — Закрытые сделки считаемых книг — из кеша ПО КНИГЕ: перечитывается только книга, чьи файлы изменились (починка…
  - L7971 `Collector._brake_step(self, TR, path, limit, mem, now=None)` — Один шаг тормоза: счёт при изменившихся входах, иначе прежнее состояние со свежей меткой. Ошибка счёта не зап…
  - L8007 `Collector.brake_watch(self)` — Дневной тормоз: реализованный день торгуемых книг против порога −1 % суммарного капитала (`trades.DAY_BRAKE_S…
  - L8050 `Collector.run(self, hours)`
- L8088 `sit_scan_entry(row, mid, wave_bp, min_edge, min_rr, min_disc, n…` — Живой вход по ситуации: якорим прогноз листа к живой цене.
- L8233 `sit_cross(side, entry_px, adv, mid, fav=None, hi=None, lo=None)` — Дошёл ли живой ход цены до обещанного уровня.
- L8289 `take_limit_fill(side, entry_px, fav, hi, lo)` — Цена исполнения тейка-лимитки, если принты прошли уровень.
- L8325 `sit_exit_event(pos, mid, hi, lo, now)` — Событие живого выхода по уровню — или None.
- L8358 `sit_watched(want, root)` — Каталоги книг, у которых 5-секундный сторож ведёт УРОВНИ.
- L8376 `sit_open_levels(picks, reviews, entries=None)` — Открытые позиции ситуационной книги с уровнями против.
- L8426 `_unfinished(rows)` — Записи об открытии, у которых нет парного закрытия.
- L8438 `warm_start(root, symbols, collector, log, hours=4, trade_hours=…` — Поднять историю из собственных файлов сборщика.
- L8539 `stable_token(root)` — Ключ доступа, переживающий перезапуск.
- L8567 `selftest(root)` — Прогнать поддельный поток через путь записи и показать итог.
- L8607 `dropped_symbols(root, syms, days=3)` — Символы, по которым на диске есть свежие ряды, а в запуске их нет.
- L8650 `main()`

## research/b1_book/layout_check.py · 148 строк

Замер раскладки плиток страницы DCA настоящим браузером.

- L25 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L28 `CHROME = '/opt/pw-browsers/chromium-1194/chrome-…`
- L29 `WIDTHS = (1600, 1400, 1200, 1000, 900, 700, 500)`
- L34 `MAIN = [('стратегия заработала', "+95.56 $ <sp…` — Плитки — те же, что строит `statBlock`: длинные подписи («среднее время в сделке») и есть предмет замера, кор…
- L40 `CELLS = [('закрытых позиций', '388'), ('входов …`
- L48 `BOOK = [('режим', 'безопасная'), ('депозит', '…`
- L52 `_tiles(rows)`
- L57 `build(path)` — Страница замера: CSS и раскладка — вырезкой из `web.py`.
- L105 `measure(path, width)`
- L118 `main()`

## research/b1_book/measure_pack.py · 405 строк

Замер: сколько весит запись стакана в разных форматах — на ЖИВЫХ часах.

- L46 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L47 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L56 `ROOT_B1 = os.path.join(HERE, 'out')`
- L57 `OUT_JSON = os.path.join(HERE, 'out', 'measure-pack…`
- L58 `OUT_MD = os.path.join(HERE, 'out', 'measure-pack…`
- L59 `HOURS = (0, 4, 8, 12, 16, 20)`
- L60 `ZLEVEL = 19`
- L61 `TOP_LEVELS = 10`
- L62 `KEYFRAME = 60`
- L65 `log(msg)`
- L70 `day_files(root, sub, day)` — Файлы одних суток: (имя, час, путь, размер) — по всем именам.
- L89 `pick_names(files, n, hour=12)` — Треть тяжёлых, треть из середины, треть лёгких — по книге часа `hour`.
- L109 `lines_of(path)` — ------------------------------------------------------------------ форматы
- L113 `strip_ladder(r)`
- L117 `dumps(o)`
- L121 `encode_deltas(rows, keyframe=KEYFRAME)` — Ключевой кадр раз в `keyframe` строк, дальше — изменившиеся уровни.
- L145 `decode_deltas(items)`
- L170 `same_rows(a, b)` — Снимки равны: скаляры и лесенка (лесенка — как множество уровней).
- L183 `zc(level=ZLEVEL, dict_data=None)`
- L191 `zsize(comp, data)`
- L195 `measure_book_hour(lines, on_disk, dict_data=None, level=ZLEVEL,…` — Размеры одного часа книги по вариантам; None — не измерено.
- L228 `train_dict(samples, size=112 * 1024)`
- L238 `VARIANTS = (('disk_gz', 'gzip, как на диске'), ('g…`
- L246 `measure(root, day, names=30, hours=HOURS, level=ZLEVEL, with_xz…`
- L310 `_result(day, syms, hours, level, tot, miss, tr_tot, ladder, row…`
- L338 `_write_state(path, day, syms, tot, miss, tr_tot, ladder, rows_n…`
- L345 `_p(x, d=2)`
- L349 `report(res)`
- L381 `main(argv=None)`

## research/b1_book/memguard.py · 118 строк

Самоограничитель памяти сборщика (починка 10.10).

- L47 `SOFT_MB = 5600` — 17.10: пороги переложены на машину 15.6 ГБ (CCX23 с 15.10; прежние считались от 7.7). Своды DCA с ветвями спе…
- L48 `HARD_MB = 6400`
- L51 `rss_mb()` — RSS процесса по `/proc/self/status`; None — не прочитан.
- L63 `malloc_trim()` — Вернуть ядру свободные страницы арен glibc. 1 — что-то вернулось, 0 — нечего, None — не glibc (не измерено, н…
- L73 `ask_stop()` — Остановиться тем же путём, что при деплое: SIGTERM себе.
- L78 `class MemGuard`
  - L79 `MemGuard.__init__(self, drop, rss=rss_mb, trim=malloc_trim, die=ask_stop…`
  - L87 `MemGuard.tick(self)` — Один такт: вернуть, что сделано. Чистая логика вокруг вызовов.

## research/b1_book/memsize.py · 284 строк

Перепись памяти сборщика: кто сколько держит — числом, по структурам.

- L29 `SAMPLE = 256`
- L30 `MAX_DEPTH = 14`
- L31 `TRACE_RSS_MAX_MB = 2500`
- L32 `TRACE_AUTO_STOP_SEC = 20 * 60`
- L35 `rss_mb()`
- L46 `deep_size(obj, seen=None, sample=SAMPLE, depth=0)` — Байты объекта с содержимым — оценка с выборкой у длинных контейнеров.
- L92 `PARTS = (('signals.by (детектор: кольца секунд,…` — Что переписывается у сборщика: имя для отчёта → атрибут. Список держится здесь, а не в `collect.py`: перепись…
- L126 `_get(obj, dotted)`
- L135 `_count(v)`
- L142 `census(c, deep=False)` — Перепись структур сборщика `c`: части, сумма, RSS, неучтённое.
- L233 `_TRACE = {'since': None}`
- L236 `trace_state()`
- L245 `trace_control(cmd, top=25, now=None, rss=None)` — `start` / `top` / `stop` для tracemalloc — с отказом, когда тесно.

## research/b1_book/paper.py · 111 строк

Разбор бумажных сделок: история и сводка.

- L28 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L29 `RESEARCH = os.path.dirname(HERE)`
- L36 `FINISHED = ('цель', 'стоп', 'время')`
- L40 `RULES = ('лента', 'стакан')` — Правила идут параллельно: «лента» — то же, что мерили T3 и T4, «стакан» — новое. Первое здесь контрольная рук…
- L43 `current(trades, ver)` — Сделки текущей версии правил.
- L53 `finished(trades)` — Только сделки с наступившим выходом.
- L59 `as_bracket(t)` — Живая сделка в именах замера T3/T4.
- L66 `summary(trades)` — Сводка тем же ядром, что считало отчёты T3 и T4.
- L76 `by_version(trades)` — Сводка по каждой версии правил отдельно, от новой к старой.
- L89 `by_rule(trades)` — Сводка по каждому правилу отдельно.
- L95 `equity(trades)` — Кривая счёта по времени закрытия: `(момент, б.п., R)`.

## research/b1_book/peek_pings.py · 87 строк

Разрывы соединений сборщика по журналу `out/collect.log` (19.10).

- L18 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L19 `LOG = os.path.join(HERE, 'out', 'collect.log')`
- L20 `TS = re.compile('^\\[\\s*(\\d+) с\\]')`
- L21 `READY = re.compile('книг готово (\\d+)/(\\d+)')`
- L24 `main()`

## research/b1_book/peek_watchdog.py · 53 строк

Заглянуть в сторож и цикл S8 за окно часов (только чтение): почему книги не считались (строки «отложен», памя…

- L13 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L14 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L15 `WD = os.path.join(HERE, 'out', 'watchdog.log…`
- L16 `TRAIN = os.path.join(ROOT, 'research', 's8_loop…`
- L17 `FLAG = os.path.join(ROOT, 'research', 's8_loop…`
- L18 `WORDS = ('отложен', 'обучен', 'книги', 'память'…`
- L21 `window(path, lo, hi, words, limit=160)`
- L39 `main()`

## research/b1_book/remote.py · 359 строк

Чтение часа записи из объектного хранилища, когда на диске его нет.

- L49 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L53 `ROOT_B1 = os.path.join(HERE, 'out')`
- L54 `SUBS = ('book', 'trades', 'raw', 'liq', 'metri…`
- L55 `PREFIX = 'b1'`
- L56 `CACHE_GB = 2.0`
- L57 `ATTEMPTS = 4`
- L58 `BACKOFF_S = (2.0, 4.0, 8.0)`
- L59 `PREFETCH_WORKERS = 3`
- L60 `MISSING_CODES = ('NoSuchKey', '404', 'NotFound')`
- L63 `class RemoteFetchError` — Архив не скачан за все попытки: отказ ВСЛУХ, а не пустой час.
- L67 `class Remote`
  - L68 `Remote.__init__(self, s3, bucket, root=ROOT_B1, cache_gb=CACHE_GB, pre…`
  - L82 `Remote.key(self, dirpath, hour)` — Ключ АРХИВА дня в бакете по каталогу часа; None — не запись.
  - L92 `Remote.get(self, dirpath, hour)` — Местный путь часа из кэша или None (нет / не сошёлся / отказ).
  - L124 `Remote._members(dest, day)` — Состав скачанного архива дня — маркер в кэше; None — не тянули.
  - L133 `Remote._fetch_archive(self, key, dest)` — Скачать архив дня, сверить md5, распаковать в `dest`. True — есть.
  - L141 `Remote._code(e)`
  - L144 `Remote._download(self, key)` — Скачать архив во временный файл и сверить md5. Потокобезопасно: трогает только клиента, свой файл и счётчики…
  - L218 `Remote._rm(path)`
  - L224 `Remote._install(self, key, dest, tmp)` — Распаковать скачанный архив в кэш, записать маркер дня, учесть размер, вытеснить лишнее. Только в потоке вызы…
  - L260 `Remote.prefetch(self, dirpath, hours, workers=PREFETCH_WORKERS)` — Скачать архивы дней этих часов параллельно, установить в кэш последовательно. Возвращает число установленных…
  - L297 `Remote._walk(self)` — --- кэш ---------------------------------------------------------------
  - L309 `Remote._cache_size(self)`
  - L312 `Remote._evict(self)` — Снять самые старые по обращению до 90 % предела.
  - L343 `Remote.stats(self)`
- L349 `from_env(env_path=None, root=ROOT_B1, cache_gb=CACHE_GB, log=No…` — Хранилище по ключам сервера; None и одна строка — если ключей нет.

## research/b1_book/replay.py · 360 строк

Прогон записанного потока через тот же детектор.

- L47 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L48 `OUT = os.path.join(HERE, 'out')`
- L56 `MIN_LEVELS_FOR_BOOK = 20`
- L59 `hours_back(n)`
- L66 `load(root, kind, sym, hours)`
- L74 `book_at(rows)` — Снимки книги по секундам: `{секунда: (биды, аски, уровней)}`.
- L88 `replay_symbol(root, sym, hours, structural, use_book)` — Прогнать один символ. Возвращает `(сделки, сколько секунд)`.
- L120 `stub(rec, sec, why)` — Запись об отвергнутом входе — «сделки нет и вот почему».
- L139 `replay_seeded(root, sym, hours)` — Те же входы, что были, но геометрия новая.
- L217 `compare(seeded, was_close)` — Сопоставить пересчитанные сделки с их записанными исходами.
- L242 `main()`

## research/b1_book/s8_app.py · 687 строк

Книги часового цикла (`h24`, `h24r`, `h24rt`, `h48b`) в ФОРМЕ свода Ladder — для приложения.

- L31 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L41 `BOOKS = ('h24', 'h24r', 'h24rt', 'h48b')` — Книги, которые видит приложение (владелец 29.12). Новая — его решением.
- L42 `FAMILY = 's8'`
- L49 `DEPOSITS = tuple(R.DEPOSITS)` — Депозиты и форматы размера — те же, что у книг Ladder (владелец 29.12: «чтобы депозит подстраивался под перек…
- L50 `SIZINGS = tuple(R.SIZINGS)`
- L51 `SIZING = R.DEFAULT_SIZING`
- L58 `MIN_SIZE = float(R.MIN_NOTIONAL)` — Минимальный ордер площадки в кассе ЯЧЕЕК (владелец 29.12: «если сделка меньше $5, добавляем маржу, чтобы было…
- L64 `MIN_OVER_CAP = True` — Потолок имени не ниже ОДНОГО минимального ордера (решение владельца 29.12 после замера `s8_loop/min_order_tes…
- L65 `MIN_RULE_EN = f'Exchange minimum order ${MIN_SIZE:g}:…`
- L77 `BELOW_MIN_WARN = 0.1` — Доля ног, ПОДНЯТЫХ до пола площадки, с которой ячейка несёт оговорку словами. Порог 10 % объявлен до прогона;…
- L78 `TAIL = 200`
- L83 `FULL_MAX = 3000` — Предел списка «целиком». У `h24` 24.5 тыс. закрытых ног: все разом — это 11 МБ ответа раз в минуту на телефон…
- L88 `CUT_TAIL = 50` — Ноги «без исхода» (разбор не смог оценить выход) строками — только последние: у `h24` их 1874 с августа (свер…
- L89 `STALE_H = 3.0`
- L90 `ARMS = ('gbm', 'nn')`
- L94 `GUARD_NOTE = 'Hard level on shorts, since 30 Dec: a …` — Дальний жёсткий уровень шортов (владелец 29.12: «давай 285»). Числа — из правила `s8_loop/short_guard_rule.py…
- L99 `GUARD_NOTE_H24 = 'Hard level on shorts picked since 30 D…`
- L102 `GUARD_NOTE_BACK = 'The whole history is recomputed with t…`
- L105 `FUNDING_NOTE = 'Funding is NOT charged in this book’s …`
- L108 `META = {'h24': {'title': '24 ч · модель', 'tit…`
- L198 `CUT_WHY = 'the hourly review could not price the …`
- L200 `WAIT_WHY = 'term ended, waiting for the hourly rev…`
- L203 `_num(x)`
- L210 `_day(ts)`
- L214 `sized(t)` — Нога с деньгами: касса дала ей размер. Нулевой размер — отказ кассы.
- L219 `_entry_px(t)`
- L225 `_exit_px(t)`
- L233 `_frame(t, since)` — Общая часть строки ноги — поля, которые читает карточка позиции.
- L257 `money_of(t)` — Деньги закрытой ноги — ТЕМ ЖЕ выражением, что у кассы, до округления.
- L270 `closed_row(t, since=None)` — Закрытая нога с деньгами — строка списка и строка статистики разом.
- L288 `mark_of(t)` — (доля, доллары) отметки открытой ноги либо (None, None).
- L296 `open_row(t, since=None, now=None)`
- L308 `cut_row(t, since=None)`
- L318 `OPEN_KEYS = ('state', 'side', 'sym', 'arm', 'tid', …` — Поля открытой ноги, которые читают `open_row`, `mark_of` и переоценка кассы (`trades.mark`): в кеше сборщика…
- L323 `slim(t)`
- L327 `split(trades)` — Ноги книги по состояниям; без денег — счётом, а не строками.
- L347 `_sides(rows)` — Деньги и число ног по сторонам — сумма полей кассы, без новой меры.
- L359 `stats_of(rows, deposit)`
- L366 `recash(trades, man, deposit, sizing=SIZING, hold=None, **core)` — Прогон КАССЫ книги на другом депозите и формате размера.
- L395 `state_of(key, trades, man, now=None, deposit=None, sizing=SIZIN…` — Состояние ячейки для кеша сборщика: строки и статистика закрытых.
- L464 `hold_common(one, keys)` — Срок позиции, общий для всех книг ответа; сроки разные — None.
- L470 `canon_of(key, trades, man, cap=None)` — Записанная книга — на капитале манифеста, как её посчитал сборщик.
- L488 `build_cells(key, trades, man, hold=None, now=None)` — Все ячейки книги: депозит × формат, каждая — своим прогоном кассы.
- L499 `open_block(state, now=None, lite=False)` — Открытые ноги книги с отметкой — блок `open` ячейки.
- L520 `note_of(state)` — Оговорка ячейки словами: (длинная, короткая) либо (None, None).
- L547 `cell(state, now=None, focus=True, full=False)` — Ячейка свода: та же форма, что `books[...]` у Ladder.
- L597 `ruler(key)`
- L608 `BUILDING_EN = 'The model books are being rebuilt afte…`
- L610 `NOT_STARTED_EN = 'This book is registered, but the hourl…`
- L614 `summary(states, errors=None, age_h=None, now=None, focus=None, …` — Весь ответ `/s8`: линейки, депозиты, ячейки — как у `/dca`.
- L674 `marks(state, now=None)` — Ответ `/s8_marks`: отметка открытых одной ячейки — как `/dca_marks`.

## research/b1_book/signals.py · 808 строк

Живой детектор: уровни, события поглощения и бумажные сделки.

- L46 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L47 `RESEARCH = os.path.dirname(HERE)`
- L59 `WINDOW_SEC = 60`
- L60 `VOL_MULT = 5.0`
- L61 `MOVE_MULT = 0.5`
- L62 `IMB = 0.3`
- L63 `TOUCH_NOISE = 0.5`
- L64 `STOP_NOISE = 1.0`
- L65 `MIN_RR = 1.5`
- L66 `MAX_HOLD_SEC = 4 * 3600`
- L70 `GAP_SEC = 5.0` — Промежуток в ленте больше этого считается ДЫРОЙ, а не тишиной рынка: у наших символов сделки идут чаще. Через…
- L75 `TAPE_FRESH_SEC = 300.0` — Насколько лента вправе отставать от «сейчас», чтобы считать её доведённой до конца. Пять минут: перезапуск за…
- L76 `COST_BP = 11.0`
- L77 `KEEP_SEC = 4 * 3600`
- L78 `DEDUP_SEC = 60`
- L83 `DONE_KEEP = 400` — Сколько закрытых сделок держим в памяти для показа. История целиком живёт в файлах: первая версия хранила сор…
- L88 `STRUCTURAL_STOP = True` — Ставить ли стоп за структуру. Выключатель нужен не для настройки, а для честного сравнения: воспроизведение п…
- L101 `RULES_VERSION = 5` — Версия правил. Поднимается ВСЯКИЙ раз, когда меняется то, как принимается решение или строится сделка. Нужна…
- L104 `outcome_at(tr, p, now)` — Что стало со сделкой при цене `p` в момент `now`.
- L127 `finish_from_tape(tr, prints, gap_sec=GAP_SEC, now=None)` — Досчитать оборванную сделку по записанной ленте.
- L220 `absorb_metrics(buy, sell, close, w, vol_mult, move_mult, imb, s…` — Измеренные величины последнего окна и вердикт по ним.
- L279 `class SecRing` — Посекундная история одним массивом, а не кольцом кортежей.
  - L296 `SecRing.__init__(self, maxlen)`
  - L306 `SecRing.append(self, row)`
  - L313 `SecRing.__len__(self)`
  - L316 `SecRing.__bool__(self)`
  - L319 `SecRing.__getitem__(self, k)` — Только последняя секунда — больше детектор не спрашивает.
  - L331 `SecRing.array(self)` — Строки по порядку записи, копия — как `np.array(deque)`.
  - L340 `SecRing.nbytes(self)`
- L344 `class Live` — Кольцевая история одного символа и его бумажные сделки.
  - L347 `Live.__init__(self, symbol)`
  - L367 `Live.on_trade(self, t)` — --- поток --------------------------------------------------------
  - L382 `Live.close_second(self, sec)`
  - L388 `Live.arrays(self)`
  - L399 `Live.minute_frames(self, a)` — Секунды -> минуты, в том же виде, какой ждёт `levels.build`.
  - L415 `Live.stop_frames(self)` — Свечи ДО СЕКУНДЫ РЕШЕНИЯ, а не до последнего пересчёта уровней.
  - L436 `Live.refresh_levels(self, now)` — Уровни пересчитываются раз в минуту: структура медленная.
  - L468 `Live.candles(self, a, minutes=240)` — Минутные свечи из накопленных секунд — для графика страницы.
  - L484 `Live.check(self, now)`
  - L518 `Live.make_trade(self, now, long, lvl, kind, price, noise, px, rule)` — Собрать сделку. Одна реализация геометрии на оба правила.
  - L601 `Live.on_book(self, bids, asks, now)` — Шаг отслеживания поглощения по свежему снимку книги.
  - L613 `Live.check_book(self, now)` — Правило по стакану. Геометрия — общая с правилом по ленте.
  - L630 `Live.update_open(self, now)` — Провести открытые сделки; вернуть закрывшиеся на этом шаге.
  - L658 `Live.restore(self, rows, prints=None)` — Поднять историю сделок с диска.
  - L709 `Live.view(self, since=0.0, done_keep=20)` — Состояние для страницы.
- L755 `class Signals` — Живые детекторы по всем символам.
  - L758 `Signals.__init__(self, symbols)`
  - L761 `Signals.on_trade(self, t)`
  - L766 `Signals.tick(self, now=None, books=None)` — Шаг всех детекторов. Возвращает `(открытые, закрытые)`.
  - L785 `Signals.view(self, sym, since=0.0)`
  - L791 `Signals.history(self, sym)` — Сделки, что держим в памяти, — закрытые И ОТКРЫТЫЕ.

## research/b1_book/store.py · 358 строк

Хранение потока: запись без потерь и чтение через порчу.

- L42 `MAGIC = b'\x1f\x8b\x08'`
- L43 `STEP = 1 << 12`
- L46 `class Writer` — Почасовые файлы по видам данных и символам.
  - L54 `Writer.__init__(self, root, log=None)`
  - L82 `Writer.hour(ts)`
  - L86 `Writer.path(self, kind, symbol, hour, gz=False)`
  - L90 `Writer.write(self, kind, symbol, obj, ts=None)`
  - L109 `Writer._pack(self, path)` — Поставить закрытый час в очередь сжатия.
  - L115 `Writer._pack_worker(self)` — Единственный поток сжатия: файлы по одному, без штурма CPU.
  - L144 `Writer.flush(self)`
  - L149 `Writer.close(self)`
  - L155 `Writer.pack_stale(self, keep_hour=None, recent_s=None, now=None)` — Сжать простые файлы прошлых часов, оставшиеся от прошлых запусков: иначе они так и лежали бы несжатыми.
- L178 `read_jsonl(path, log=None, parse=json.loads)` — Прочитать файл записей: простой, сжатый или сжатый с порчей.
- L221 `REMOTE = None` — Хранилище часов, которых на диске уже нет (`remote.Remote`). Ставится ЯВНО тем, кто читает историю (реплей, з…
- L224 `use_remote(remote)` — Включить чтение из хранилища на промахе; None выключает.
- L231 `prefetch(dirpath, hours)` — Заранее стянуть из хранилища архивы дней для часов, которых нет на диске (читатели истории зовут это один раз…
- L243 `read_hour(dirpath, hour, log=None, parse=json.loads)` — Записи одного часа: простой файл, сжатый или оба сразу.
- L289 `_parse(f, parse=json.loads)` — Разобрать построчно. Возвращает `(записи, дочитано ли до конца)`.
- L308 `_salvage(path, log, parse=json.loads)` — Разобрать сжатый файл по членам, пропуская испорченные.

## research/b1_book/web.py · 12842 строк

Страница наблюдения: стакан, лента, глубина и журнал живьём.

- L52 `PCTJS = <текст, 7 строк>` — Меню страниц — просьба владельца: все страницы в одном месте, чтобы переключаться, не возвращаясь на обзор. С…
- L66 `LVLJS = <текст, 7 строк>` — Величина БЕЗЗНАКОВАЯ: порог, издержка, граница корзины — это настройка, а не движение цены, и «+0.22 %» у неё…
- L79 `QTYJS = <текст, 11 строк>` — Контракты позиции (монеты, а не деньги). Величины разнесены на порядки — 0.0003 BTC против двенадцати миллион…
- L98 `EXITJS = <текст, 10 строк>` — Причины выхода в ячейках таблиц — коротким словом. Длинная фраза («price broke the promised adverse path») пе…
- L118 `BOOKJS = '\nconst BOOK_LIST = ' + json.dumps([li…` — Книги: ключ и подпись, СОБРАНЫ ИЗ РЕЕСТРА (`s8_loop/books.py`), а не записаны здесь. Список жил восемью копия…
- L151 `NAVJS = <текст, 33 строк>` — Состав меню — решение владельца (2026-08-22): пункт playbook ВЕРНУЛСЯ на справочник (перепутал при прошлой пр…
- L187 `NAVCSS = <текст, 8 строк>` — Стили меню — тоже один раз: пять копий CSS разъехались бы так же незаметно, как разъехался бы список.
- L197 `PAGE = '<!doctype html><meta charset="utf-8">\…`
- L1830 `TRADES = '<!doctype html><meta charset="utf-8">\…` — Отдельная страница истории сделок модели. Заведена по просьбе владельца: на обзоре таблица режется до шестиде…
- L2696 `BOTPAGE = '<!doctype html><meta charset="utf-8">\…`
- L3064 `CHART = '<!doctype html><meta charset="utf-8">\…`
- L5479 `FEATJS = <текст, 98 строк>` — Перевод признаков на человеческий — ОДИН на все страницы, которые его показывают (разбор сделки и справочник)…
- L5585 `TRADEINFO = '<!doctype html><meta charset="utf-8">\…` — Страница разбора ОДНОЙ сделки — просьба владельца: у каждой сделки значок «i», по нему страница, где простыми…
- L5934 `LEARNPAGE = '<!doctype html><meta charset="utf-8">\…` — Справочник — просьба владельца: страница со всеми «стратегиями» модели и подробным объяснением каждой простым…
- L6106 `BOOKDAYS = '<!doctype html><meta charset="utf-8">\…` — Дневная статистика ОДНОЙ книги — просьба владельца: «кликаем на 4-hour book, и открывается страница, где стат…
- L6418 `DCAPAGE = '<!doctype html><meta charset="utf-8">\…` — Бумажная месячная книга (`research/paper_monthly`). Своего показа у неё не было вовсе: книга писала отчёт фай…
- L7992 `PAPERPAGE = '<!doctype html><meta charset="utf-8">\…`
- L8323 `LIVEPAGE = '<!doctype html><meta charset="utf-8">\…`
- L8762 `VOLPAGE = '<!doctype html><meta charset="utf-8">\…`
- L9007 `GLOSSARY_PAGE = '<!doctype html><meta charset="utf-8">\…`
- L9261 `TREEPAGE = '<!doctype html><meta charset="utf-8">\…` — Страница дерева моделей — просьба владельца: разветвление от основных ML и AI, и по каждой ветке простыми сло…
- L9758 `TOURPAGE = '<!doctype html><meta charset="utf-8">\…` — Страница турнира политик — просьба владельца: весь лист веток и подветок отдельной страницей. Данные — артефа…
- L10163 `LEAGUE = '<!doctype html><meta charset="utf-8">\…` — Страница лиги — просьба владельца: наблюдение за каждой стратегией и моделью отдельно (что ведёт себя лучше)…
- L10493 `BUILTPAGE = '<!doctype html><meta charset="utf-8">\…` — Страница автономной системы: конвейер ролей и механических шагов, границы и то, что уже построено. Тексты — и…
- L10849 `STRATPAGE = '<!doctype html><meta charset="utf-8">\…`
- L11276 `ASKSPAGE = '<!doctype html><meta charset="utf-8">\…`
- L11444 `AGENTSPAGE = '<!doctype html><meta charset="utf-8">\…`
- L11980 `MARKET_LATEST = os.path.join(os.path.dirname(os.path.di…`
- L11982 `MARKET_STALE_S = 2 * 3600`
- L11983 `NEWS_LATEST = os.path.join(os.path.dirname(os.path.di…`
- L11985 `NEWS_STALE_S = 45 * 60`
- L11988 `GATE_DIR = os.path.join(os.path.dirname(os.path.di…`
- L11989 `GATE_STALE_S = 45 * 60`
- L11992 `gate_state_json(gate_dir=GATE_DIR, now=None)` — Судья спеки 19: сводка записи (порог 45 мин) и ветки кассой.
- L12005 `news_state_json(path=NEWS_LATEST, now=None)` — Срез новостного фона (спека 19 §4): тот же читатель, порог 45 мин.
- L12010 `market_state_json(path=MARKET_LATEST, now=None, stale_s=None)` — Срез сборщика состояния рынка (спека 19 §3b) с возрастом и вердиктом.
- L12036 `MARKETPAGE = '<!doctype html><meta charset="utf-8">\…`
- L12250 `SLIM_BOOK_DROP = ('restored', 'separate', 'parts', 'dups…` — Что снимается у книг ВНЕ фокуса (06.11, «давай ускорим»): разделы, которые читает только экран выбранной книг…
- L12251 `SLIM_STAT_DROP = ('open_days',)`
- L12252 `SLIM_POS_DROP = ('walk', 'levels', 'fills', 'take_frac')`
- L12255 `slim_dca(d, focus)` — Свод `/dca` для экрана одной книги: у книг, кроме `focus`, нет списка сделок (`trades`; `trades_omitted: true…
- L12305 `DCA_BYTES_MAX = 4` — Байты ответа `/dca?focus=` — по подписи свода (06.11, «давай ускорим»): срез, сериализация и gzip 6.8 МБ стои…
- L12306 `_DCA_BYTES = {}`
- L12307 `_DCA_BYTES_LOCK = threading.Lock()`
- L12310 `_DCA_BYTES_STATS = {'hit': 0, 'miss': 0}` — попадания и промахи кеша байтов — в заголовок ответа `X-Took` (замер времени ответа без правки тела: тело в к…
- L12313 `dca_bytes(collector, d, key, focus, gz)` — (тело, Content-Encoding или None) ответа `/dca` с фокусом: из кеша байтов, если свод тот же; иначе собирается…
- L12349 `SITE_HOST = 'algoth.trade'`
- L12350 `ACME_PREFIX = '/.well-known/acme-challenge/'`
- L12351 `ACME_NAME = re.compile('^[A-Za-z0-9_-]{16,128}$')`
- L12352 `ACME_DIR = os.path.join(os.path.dirname(os.path.di…`
- L12356 `serve(collector, port, token, log)` — Поднять сервер наблюдения в отдельном потоке.

## research/d1_seconds/detect.py · 367 строк

D1 — общее ядро решения: событие, вход, форвард, одновременный фон.

- L55 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L56 `RESEARCH = os.path.dirname(HERE)`
- L62 `W_SEC = 15 * 60` — --- объявлено спекой 11 §4, после результата не меняется -------------
- L63 `DROPS = (0.03, 0.05)`
- L64 `DELAYS = (1, 5, 15, 30, 60)`
- L65 `HORIZONS_SEC = (5 * 60, 15 * 60, 30 * 60)`
- L66 `VERDICT_CELL = {'drop': 0.03, 'delay_sec': 5, 'horizon…`
- L67 `MIN_CROSS = 50`
- L68 `EPISODE_SEC = 5 * 60`
- L71 `REF_TOL_SEC = 5` — --- служебные допуски: свойства записи, а не гипотезы ----------------
- L72 `FILL_WAIT_SEC = 5`
- L73 `DEDUP_SEC = W_SEC`
- L74 `MIN_DELAY_SEC = 1`
- L77 `place(times, mids, t0, n)` — Сырой ряд `(время, середина)` на секундную сетку длиной `n`.
- L109 `fill_index(row)` — Индексы ближайшего наблюдения слева и справа от каждой секунды.
- L125 `nearest(prev, nxt, k, tol=REF_TOL_SEC)` — Ближайшее к секунде `k` наблюдение в пределах `±tol`, иначе −1.
- L146 `falls(row, prev=None, nxt=None, window_sec=W_SEC, tol=REF_TOL_S…` — Падение середины за `window_sec` к каждой секунде ряда.
- L166 `detect(row, drop, prev=None, nxt=None, window_sec=W_SEC, dedup_…` — Секунды, в которые условие §4 впервые выполнено.
- L190 `first_at_or_after(nxt, k, wait=FILL_WAIT_SEC)` — Первая доступная цена начиная с секунды `k`, иначе −1.
- L207 `trade(row, nxt, j, delay_sec, horizon_sec, wait=FILL_WAIT_SEC)` — Сделка от решения в секунду `j`: вход, выход, доходность.
- L235 `returns_matrix(P, NXT, j, delay_sec, horizon_sec, wait=FILL_WAI…` — Та же сделка от секунды `j`, но по ВСЕМ строкам матрицы разом.
- L267 `guard_sec(delay_sec, horizon_sec, window_sec=W_SEC)` — Ширина защитного окна фона: `max(окно обнаружения, δ + h)`.
- L278 `GUARD_CHUNK = 128`
- L281 `guard_matrix(shape, rows, j_list, guard, chunk=GUARD_CHUNK)` — Кто в какой момент не годится в фон. Обёртка над L3.
- L308 `excess(P, NXT, row, j, delay_sec, horizon_sec, banned, min_cros…` — Контроль 1: своя доходность против одновременной кросс-секции.
- L336 `episodes(times, gap_sec=EPISODE_SEC)` — Номер эпизода: события всех имён, слипшиеся окном `gap_sec`.
- L346 `by_episode(values, ep)` — Медиана внутри эпизода: одно рыночное окно — один голос.
- L356 `live_fall(times, mids, t_now, window_sec=W_SEC, tol=REF_TOL_SEC)` — Падение к моменту `t_now` по сырому ряду живого сборщика.

## research/d1_seconds/passive.py · 420 строк

D1 — исполнимость пассивного входа в первые секунды после падения.

- L59 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L60 `RESEARCH = os.path.dirname(HERE)`
- L61 `OUT = os.path.join(HERE, 'out')`
- L70 `SIZE_USD = 5000.0` — --- объявлено до прогона ---------------------------------------------
- L71 `WAIT_SEC = 60`
- L72 `MAKER_BP = 2.0`
- L73 `TAKER_BP = 5.5`
- L74 `ARMS = ('тейкер', 'мейкер на биде', 'мейкер на…`
- L77 `book_line(line)` — Время, бид, аск и размеры лучших уровней обеих сторон.
- L108 `trade_line(line)` — Время (с), цена, объём, сторона агрессора (+1 покупка, −1 продажа).
- L123 `book_grids(root, sym, hours, t0, n)` — Бид, аск и размеры лучших уровней на секундной сетке.
- L142 `trade_arrays(root, sym, hours, t0)` — Сделки отрезка: время, цена, объём, сторона. Отсортированы.
- L159 `fill_at(tt, tp, tv, tside, t_place, limit, queue, size, wait=WA…` — Когда исполнится пассивная заявка по цене `limit`.
- L195 `measure_day(root, syms, day, jobs, log=print)` — События суток с исходом по каждой руке.
- L256 `summarise(rows)` — По каждой руке: доля исполнения, превышение нетто, эпизоды.
- L292 `report(art, path)`
- L367 `main()`

## research/d1_seconds/run_d1.py · 752 строк

D1 — реплей записи B1 на секундной сетке. Диагностика, вердикта нет.

- L52 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L53 `RESEARCH = os.path.dirname(HERE)`
- L54 `OUT = os.path.join(HERE, 'out')`
- L61 `BOOK_ROOT = os.path.join(RESEARCH, 'b1_book', 'out'…`
- L62 `PAD_SEC = 3600`
- L63 `DAY_SEC = 86400`
- L72 `COMMISSION_BP = 11.0` — Круг издержек для чтения таблицы. Комиссия — тейкерский цикл по крипто-универсуму Bybit; спред берётся ИЗМЕРЕ…
- L73 `COST_ROUND_FALLBACK_BP = 11.7`
- L76 `unbuffer_output()` — Печатать построчно, даже когда вывод уходит в файл.
- L94 `mem_available_mb()` — Сколько памяти реально доступно. Linux; иначе `None`.
- L105 `rss_mb()`
- L114 `mem_need_mb(rows, n)` — Пик памяти на сутки, мегабайты.
- L126 `mid_line(line)` — Время и середина из строки снимка. Быстрый разбор трёх полей.
- L160 `hours_of(t0, n)` — Часы, накрывающие отрезок `[t0, t0 + n)`.
- L172 `symbol_row(root, sym, hours, t0, n)` — Секундная сетка одного символа за отрезок.
- L189 `_job(args)` — Один символ за отрезок. Отказ по одному имени не валит прогон: сутки читаются по пятистам именам, и падение н…
- L202 `available(root)` — Символы и часы, которые есть на диске.
- L217 `day_bounds(day)`
- L222 `load_day(root, syms, day, jobs=1, log=print)` — Матрица «символы × секунды» суток с запасом по краям.
- L254 `cadence(P, lo, hi)` — Как часто на деле стоят наблюдения: медиана промежутка, секунды.
- L273 `next_index(P)` — Матрица «первое наблюдение начиная с этой секунды», int32.
- L286 `events_of_day(P, t0, drop, last_seen, day_lo, day_hi)` — События суток: `(строка, секунда, метка времени)`.
- L310 `measure(P, NXT, rows, cols, t0, cells, log=print)` — Собственная доходность, фон и превышение по всем ячейкам сетки.
- L335 `summarise(rec)` — Сводка ячейки: по эпизодам, а не по событиям.
- L375 `cost_round(out_dir, tag)` — Круг издержек и откуда он взят.
- L401 `report(art, path, out_dir=None)`
- L497 `main()` — Точка входа. Падение здесь обязано САМО СЕБЯ доложить.
- L526 `_LAST = {}`
- L529 `_run()`
- L673 `write_status(out, tag, status)` — Состояние прогона отдельным файлом. Пишется атомарно.
- L688 `publish(msg)` — Опубликовать отчёт сразу же, а не отдельной командой.
- L715 `checks(art)` — Условия немедленной остановки §7, которые видны без издержек.

## research/d1_seconds/tape_check.py · 425 строк

D1 — проверка события по ленте: падала цена или только котировка.

- L46 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L47 `RESEARCH = os.path.dirname(HERE)`
- L48 `OUT = os.path.join(HERE, 'out')`
- L57 `TRADE_TOL_SEC = 60` — --- объявлено до прогона ---------------------------------------------
- L58 `MIN_TRADES = 10`
- L59 `CONFIRM_SHARE = 0.5`
- L60 `COMMISSION_BP = 11.0`
- L63 `book_line(line)` — Время, бид и аск из строки снимка.
- L96 `trade_line(line)` — Время и цена сделки. Метка в миллисекундах — как её пишет сборщик.
- L116 `book_grids(root, sym, hours, t0, n)` — Середина и спред (б.п.) на секундной сетке.
- L132 `trade_grids(root, sym, hours, t0, n)` — Цена последней сделки секунды и число сделок в секунде.
- L149 `at_time(prev, nxt, k, tol)` — Индекс ближайшего наблюдения к секунде `k`. Обёртка над ядром.
- L154 `check_day(root, syms, day, jobs, log=print)` — События суток с приписанной к ним проверкой по ленте.
- L214 `group_of(e)` — Три группы, и третья обязана быть отдельной.
- L228 `med(v)`
- L233 `summarise(rows)`
- L274 `report(art, path)`
- L331 `reading(g)` — Вывод пишется из чисел, а не из надежды.
- L375 `main()`

## research/dca_ladder/ladder.py · 786 строк

DCA-лестница с забором по §5 — ЯДРО (спека 14).

- L34 `FLAT_MMR = 0.02` — Ставка поддерживающей маржи, когда тиров у имени НЕТ (делистнутая нога, новый листинг без таблицы): §10, мода…
- L37 `liq_price(p_avg, qty, capital, mmr, side='long')` — Цена ликвидации позиции при кросс-марже; сторона параметром.
- L64 `liq_frac(p_ref, p_liq)` — Насколько ниже опорной цены стоит ликвидация, долей (0..1).
- L72 `mmr_for_notional(tiers, notional, flat=None)` — Ставка maintenance margin тира, чей верх нотионала ≥ позиции.
- L90 `lev_cap_for_notional(tiers, notional, flat=None)` — Предел плеча ТИРА площадки — потолок, который биржа не даст перейти.
- L114 `fully_loaded(rung_prices, weights, capital, leverage)` — Состояние ПОЛНОСТЬЮ набранной лестницы при данном плече.
- L138 `max_leverage(rung_prices, weights, capital, base_px, d_max, mmr…` — Максимальное плечо, при котором забор §5 выполняется.
- L205 `sigma_rungs(base_px, sigma_frac, n_rungs, spacing_sig, side='lo…` — Цены рунгов по σ-сетке: база плюс равные шаги в единицах σ.
- L229 `structural_rungs(entry, level_prices, min_gap, n_rungs, side='l…` — Цены рунгов DCA: вход плюс СТРУКТУРНЫЕ уровни против позиции.
- L264 `open_mark(px, avg, capital, leverage, weights_filled, side='lon…` — Отметка ОТКРЫТОЙ лестницы: доля капитала позиции при цене `px`.
- L292 `_fill_rungs(filled, cash, qty, lo, rung_prices, weights, notion…` — Заполнить рунги долива, до которых дошёл крайний ход бара `lo`.
- L325 `simulate_ladder(closes, lows, rung_prices, weights, capital, le…` — Пройти путь цены лестницей доливов вниз. Чистая функция.
- L367 `simulate_hold(closes, lows, base_px, capital, leverage, mmr)` — Контроль: весь нотионал куплен в базе разом, без лестницы.
- L391 `simulate_single(bars, capital, leverage, mmr, take_px=None, sto…` — Одиночный вход тем же капиталом и плечом, стоп/тейк; сторона параметром.
- L431 `simulate_dca(bars, rung_prices, weights, capital, leverage, mmr…` — DCA на РЕАЛЬНЫХ барах: доливы против хода, тейк по ходу, пол.
- L746 `same_coin_short(bars, trigger_px, exit_ts, exit_px, short_notio…` — Короткий на ТОЙ ЖЕ монете, включаемый в просадке (вариант а).

## research/dca_ladder/run_d10.py · 1053 строк

D10 — чем вывести КОРОТКИЕ DCA-книги в плюс: плечо, доливы, цель, гейт.

- L64 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L65 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L80 `OUT = os.path.join(HERE, 'out')`
- L81 `HOUR = 3600`
- L84 `LEVS = [('fence', 'как забор'), ('c3', 'потоло…` — --- сетка объявлена ДО прогона ----------------------------------------
- L86 `LEV_CAP = {'fence': None, 'c3': 3.0, 'c2': 2.0, '…`
- L87 `ADDS = [('struct', 'структурные уровни'), ('no…`
- L89 `TAKES = [('t2', 'обещание ×2', 2.0), ('t1', 'об…`
- L91 `TAKE_MULT = {k: m for k, _t, m in TAKES}`
- L92 `SPACING_SIG = 2.0`
- L94 `GATES = [('rr2', 'RR ≥ 2 (как сейчас)'), ('lo',…` — Гейты входа: подмножества одного прохода. `rr2` — то, чем книга торгует.
- L96 `REF = 'fence:struct:t2'`
- L97 `REF_GATE = 'rr2'`
- L99 `ROUND_COST_BP = float(TR.ROUND_COST_BP)` — Издержки: круг на заполненный нотионал — тейкер на рунге и на выходе.
- L102 `RULERS = {'safe_s': (R.RULERS['safe_s']['rule'],…` — Книги: линейки забора коротких книг. «Агрессивная» — «оптимальная» плюс гейт плеча режима, из тех же позиций…
- L105 `BOOK_RULER = {'optimal_s': 'optimal_s', 'safe_s': 's…`
- L109 `grid()` — Все объявленные ячейки: ключ → (плечо, доливы, цель).
- L119 `CELLS = grid()`
- L120 `KEYS = [c[0] for c in CELLS]`
- L124 `book_cell()` — Ключ ячейки, равной ДЕЙСТВУЮЩЕМУ правилу книги. None — её нет.
- L136 `gate_of(g)` — Какие гейты нога проходит. Край обязателен у всех (как в книге).
- L151 `LEG_KEEP = ('arm', 'sym', 'hour', 'at', 'side', 'f…` — Поля ноги, которые нужны прогону: остальное (px, beta, adv_m, hour…) у 63 тысяч ног — сотни мегабайт словарей…
- L154 `short_legs(limit=None, log=print, path=None)` — Короткие ноги журнала листов под ОБЪЕДИНЕНИЕМ гейтов (край ≥ 33).
- L205 `REC_F = ('at', 'exit_ts', 'end_ts', 'pnl', 'pnl…` — --- записи ячеек колонками ------------------------------------------------ 62 925 ног × 72 ячейки (2 правила…
- L207 `REC_I = ('depth', 'n_rungs')`
- L208 `GATE_BIT = {'any': 1, 'rr2': 2, 'lo': 4}`
- L211 `class Store`
  - L214 `Store.__init__(self)`
  - L219 `Store.__len__(self)`
  - L222 `Store.append(self, r)`
  - L234 `Store.from_rows(cls, rows)`
  - L240 `Store.key(self, j)`
  - L243 `Store.row(self, j)`
  - L253 `Store.rows(self)`
  - L256 `Store.subset(self, keep)` — Новое хранилище из записей, чей ключ (имя, момент) в `keep`.
  - L271 `Store.set_states(self, data_end)`
- L277 `leverage_for(lk, lev_fence)`
- L282 `take_for(g, tk)` — Цель ячейки — та же форма, что `rules.take_rule`, с множителем оси.
- L295 `EQ_LEV_CAP = 25.0`
- L296 `EQ_LIQ_MULT = 1.5`
- L299 `eq_leverage(entry, lev, floor, stop, look)` — Плечо равного риска шорта (§11.9): убыток на стопе = убытку книги на её полу при плече `lev` (доля маржи). No…
- L315 `one_position(g, bars, ts, look, rule, param, lev_look=None, cel…` — Исход одного КОРОТКОГО решения во всех ячейках. None — нечем мерить.
- L461 `collect(limit=None, src=None, log=print, legs=None, cells=None,…` — Дорогой проход: бары символа читаются ОДИН раз на все ячейки.
- L571 `common_sample(recs, log=print)` — Решения, ЗАКРЫТЫЕ при каждой ячейке (правило D8). Потери — числом.
- L596 `_exits(rows)`
- L603 `cell(recs, book, dep, gate=REF_GATE, net=False, share=None, row…` — Ячейка «правило × книга × депозит × гейт»: касса и форма книги.
- L667 `paired(rows_ref, rows_cell)` — Парная разность исходов к точке отсчёта на ОБЩИХ решениях (доли маржи).
- L680 `halves(rows_by_cell)`
- L692 `lev_split(rows)` — Диагностика D9 на этой выборке: без лестницы против лестницы.
- L706 `_rss_mb()`
- L715 `_rss_now_mb()` — Текущий RSS процесса в МБ (Linux); None — не прочитать.
- L733 `MEM_LIMIT_MB = 1200` — Предел памяти прогона. Машина 7.7 ГБ без свопа: сборщик держит 1.5 ГБ, часовой цикл на шаге матрицы 3.3 ГБ; п…
- L736 `mem_guard(where, log=print, limit=None)` — Печатает RSS в точке `where`; выше предела — останавливает прогон.
- L749 `GATE_KEYS = [REF, 'c1:struct:t2', 'c1:none:t2', 'c1…` — Ячейки, по которым читается ось гейта: правило книги и три ячейки 1×.
- L752 `run(limit=None, src=None, log=print, legs=None)`
- L811 `verdict(s)` — Вердикт из ЧИСЕЛ: положительные ячейки (брутто и нетто), устойчивые к половинам, и лучше ли они нынешнего пра…
- L844 `_p(x, d=2, sign=True)`
- L850 `_u(x)`
- L854 `title_of(key)`
- L860 `_row(key, c, cn, p, mark)`
- L876 `report(s)`
- L1018 `publish(name)`
- L1024 `main(argv=None)`

## research/dca_ladder/run_d11.py · 216 строк

D11 — DCA-лестница на сигнале книги `h24` (24 ч, рука по выбору), шорт.

- L35 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L36 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L37 `RESEARCH = os.path.dirname(HERE)`
- L44 `OUT = os.path.join(HERE, 'out')`
- L45 `PICKS = os.path.join(RESEARCH, 's8_loop', 'out'…`
- L46 `REF_GATE = 'any'`
- L49 `h24_leg(p, row, arm=None, at=None)` — Короткая нога из ОДНОЙ строки выбора книги h24. None — не нога.
- L87 `h24_legs(arm='nn', path=None, limit=None, log=print)` — Короткие ноги из выборов книги h24 (рука `arm`).
- L132 `configure(hold_h=None)` — Отсчёт по гейту «любой»; срок — по аргументу. Возвращает, что было.
- L147 `restore(was)`
- L153 `run(arm='nn', hold_h=None, limit=None, src=None, log=print, leg…`
- L166 `report(s)`
- L183 `publish(name)`
- L188 `main(argv=None)`

## research/dca_ladder/run_d12.py · 264 строк

D12 — билет от СОБСТВЕННОГО пика: сколько даёт сигнал h24 (шорт), когда депозит делится на места ЭТОЙ книги,…

- L42 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L43 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L50 `OUT = os.path.join(HERE, 'out')`
- L51 `KEYS = ['fence:struct:t2', 'fence:none:t2', 'c…`
- L56 `DEPS = (R.DEP_PAGE, R.DEP_MAIN, R.DEP_BIG)` — Ось депозитов замера объявлена и не плывёт вместе с конвейером: $100 добавлен туда 2026-10-04, отчёт D12 опуб…
- L57 `BOOKS = ('optimal_s', 'safe_s')`
- L58 `PEAK_MARGIN = float(R.PEAK_MARGIN)`
- L61 `peak_open(rows)` — Пик одновременно открытых позиций по (вход, выход) — заметающая прямая; None — записей нет.
- L78 `own_share(dep, peak, book)` — Доля счёта на позицию от собственного пика, не ниже пола режима.
- L86 `run(arm='nn', hold_h=None, limit=None, src=None, log=print, leg…`
- L147 `verdict(s)` — Из чисел: при своём билете нетто > 0 на $10k, медиана дня ≥ 0 и обе половины ≥ 0 — «держится»; печатается спи…
- L166 `_p(x, d=2)`
- L170 `_u(x)`
- L174 `report(s)`
- L231 `publish(name)`
- L236 `main(argv=None)`

## research/dca_ladder/run_d13.py · 376 строк

D13 — короткая книга РЯДОМ с длинной: что даёт пара, а не половина.

- L39 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L40 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L41 `RESEARCH = os.path.dirname(HERE)`
- L50 `OUT = os.path.join(HERE, 'out')`
- L51 `DEP = 10000`
- L52 `SHORT_BOOK = 'optimal_s'`
- L53 `LONG_BOOKS = ('optimal', 'safe')`
- L57 `SHORT_KEYS = ['fence:none:t2', 'fence:none:t1', 'c3:…` — Ячейки объявлены ДО прогона: три из D12 (лучшая по итогу, цель ×1 и потолок плеча 3×) плюс структурные доливы…
- L58 `DAY = 86400.0`
- L61 `_day(ts)`
- L65 `series(rows, key='exit_ts')` — Дневной ряд денег: сутки UTC по моменту ВЫХОДА.
- L81 `align(a, b)` — Два ряда на ОБЩЕЙ оси суток: пересечение окон, дырки — нули.
- L108 `curve_dd(vals, dep)` — Просадка по дневной кривой счёта, долей депозита.
- L123 `collisions(short_rows, long_rows)` — Шорт по имени, которое длинная книга держит В ТО ЖЕ ВРЕМЯ.
- L150 `long_rows(dep=DEP, books=LONG_BOOKS, path=None, log=print)` — Строки длинных книг ИЗ ЖУРНАЛА — той записи, что ведётся вперёд.
- L165 `short_cells(arm='nn', hold_h=24, limit=None, src=None, log=prin…` — Короткие книги-кандидаты: те же ноги и та же касса, что у D12.
- L203 `run(arm='nn', hold_h=24, limit=None, src=None, log=print, legs=…`
- L241 `verdict(s)` — Что стоит рядом с длинной книгой: пара обязана быть лучше длинной ОДНОЙ по деньгам и не хуже по просадке, а с…
- L258 `_p(x, d=2)`
- L262 `_u(x)`
- L266 `report(s)`
- L343 `publish(name)`
- L348 `main(argv=None)`

## research/dca_ladder/run_d2.py · 656 строк

D2 (спека 14) — DCA-стратегия НА ВЫБОРАХ МОДЕЛИ, а не «где попало».

- L62 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L63 `RESEARCH = os.path.dirname(HERE)`
- L64 `OUT = os.path.join(HERE, 'out')`
- L78 `SHEETS = os.path.join(RESEARCH, 's8_loop', 'out'…` — --- объявленная сетка (до прогона) ---------------------------------------
- L79 `ROOT = os.path.join(RESEARCH, 'b1_book', 'out')`
- L80 `MARKET = 'BTCUSDT'`
- L87 `MIN_EDGE_BP = 33.0` — Гейт книги: реплеим ТОЛЬКО выборы, которые ситуационная книга реально открывает (её вход = «сигнал модели», в…
- L88 `MIN_RR = 2.0`
- L89 `BACK_H = 24`
- L90 `HOLD_H = 72`
- L91 `N_RUNGS = 4`
- L92 `MIN_ADD_GAP = 0.015`
- L93 `WEIGHTS = [0.25, 0.25, 0.25, 0.25]`
- L94 `SURVIVE_MULT = 2.0`
- L95 `FLAT_MMR = L.FLAT_MMR`
- L96 `FLOOR_FRAC = 0.1`
- L97 `SS_SHORT_BETA = 1.0`
- L100 `instruments_tiers()`
- L113 `split_window(bars, ts, at, back_h, fwd_h)` — Окно [at−back_h, at+fwd_h] из УЖЕ прочитанного ряда символа.
- L139 `build_levels(bars, now_i)` — Структурные уровни на момент входа по 24-часовому окну до него.
- L154 `px_at(bars, ts, t)` — Цена закрытия рыночной ноги (BTC) на последнем баре с временем ≤ t.
- L169 `run(limit=None, src=None, log=print)`
- L239 `short_book(legs, get, log, long_day)` — Отдельный шорт-контур (§в): ШОРТ-выборы модели, 1× одиночный вход.
- L287 `_short_stats(pnl, day, liq, n, long_day)`
- L324 `_process_leg(g, bars, ts, look, arms, depth_hist, lev_hist, btc…` — Обработать один выбор на прочитанном ряде символа.
- L435 `measures(arms, n, skipped, no_add, depth_hist, lev_hist, secs)`
- L506 `report(s)`
- L630 `publish(name)`
- L635 `main()`

## research/dca_ladder/run_d3.py · 813 строк

D3 (спека 14) — три замера ОДНИМ проходом по тем же выборам, что D2.

- L58 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L59 `RESEARCH = os.path.dirname(HERE)`
- L60 `OUT = os.path.join(HERE, 'out')`
- L73 `GRID_SURVIVE = [2.0, 3.0, 4.0, 6.0, None]` — --- объявленная сетка (до прогона, не менять после чтения результата) ---- Ряды: множитель забора §5. None =…
- L77 `GRID_FLOOR = [None, 0.1, 0.25, 0.5]` — Колонки: пол капитуляции §6 долей расстояния «вход → ликвидация». None = пола нет вовсе (держим до ликвидации…
- L78 `BASE_CELL = (2.0, 0.1)`
- L80 `TAIL_Q = 0.01`
- L81 `NULL_PERM = 200`
- L82 `NULL_SEED = 20260904`
- L83 `AVOID_Q = 0.1`
- L85 `OPTIONS_INV = os.path.join(RESEARCH, 'a1_universe', '…`
- L87 `INSTRUMENTS = os.path.join(RESEARCH, 'a1_universe', '…`
- L88 `ROOT_B1 = os.path.join(RESEARCH, 'b1_book', 'out')`
- L92 `FEATURES = [('fwd_bp', 'обещание модели |fwd|', 'b…` — Человеческие имена признаков и их единица: «bp» — движение цены (в отчёте печатается процентами), «x» — отнош…
- L107 `instruments()` — Справочник площадки: символ → запись (`launch_time`, `base_coin`, …).
- L122 `listed_days(inst)` — Момент листинга на площадке (секунды эпохи) — известен ex ante.
- L139 `window_stats(win, now_i)` — Признаки окна ДО входа: σ, размах, оборот. Только прошлое.
- L167 `leg_cells(g, bars, ts, look, listed)` — Один выбор во ВСЕХ ячейках сетки плюс его ex-ante признаки.
- L254 `cell_stats(pnl, liq, exits, depth, lev, day)`
- L281 `_avg_ranks(x)` — Ранги со СРЕДНИМ на ничьих — иначе признак-константа даёт AUC ≠ 0.5.
- L297 `auc(vals, mask)` — P(значение в группе выше, чем вне) с ничьими по 0.5. NaN не считаются.
- L315 `family_bar(feats, mask, names, perms=NULL_PERM, seed=NULL_SEED)` — Семейственная планка: 95-й процентиль МАКСИМУМА |AUC−0.5| под нулём.
- L339 `avoid_check(pnl, feat, hi_side, q=AVOID_Q)` — Что даст правило «не открывать дециль признака» — польза И цена.
- L376 `d2_crosscheck(base)` — Сверка базовой ячейки с ОПУБЛИКОВАННЫМ D2 (рука S).
- L403 `base_aliases(sym, inst)` — Базовый актив символа и его алиасы без множителя лота.
- L426 `options_cover(tail_syms, inst)` — Доля хвоста в именах, у которых опционы вообще существуют.
- L455 `run(limit=None, src=None, log=print)`
- L542 `finish(out, cellacc, feats, syms, ruins, inst=None)` — Хвост, признаки, планка и покрытие опционами — по базовой ячейке.
- L609 `_pct(x, digits=2)`
- L613 `report(s)`
- L782 `publish(name)`
- L787 `main()`

## research/dca_ladder/run_d4.py · 479 строк

D4 (спека 14) — хедж на уровне КНИГИ, а не позиции.

- L65 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L66 `RESEARCH = os.path.dirname(HERE)`
- L67 `OUT = os.path.join(HERE, 'out')`
- L77 `HOUR = 3600`
- L78 `ROOT_B1 = os.path.join(RESEARCH, 'b1_book', 'out')`
- L83 `GRID_DD = [0.0, 0.03, 0.07, 0.15]` — --- объявленная сетка (до прогона) --------------------------------------- Порог просадки книги, при котором…
- L85 `GRID_MULT = [0.5, 1.0]` — Доля хеджируемой беты: 1.0 — полная нейтрализация рыночной ноги.
- L86 `NULL_SEEDS = 10`
- L87 `NULL_SEED0 = 20260904`
- L88 `MARKET = D2.MARKET`
- L89 `HALF_ROUND = TR.ROUND_COST_BP / 2.0 / 10000.0`
- L92 `book_hours(legs, get, log, limit=None)` — Почасовая книга: экспозиция, изменение денег, бета — из отметок позиций.
- L150 `_one(g, bars, ts, look)` — Базовая ячейка (забор 2.0, пол 0.10) одной позиции — с отметкой.
- L184 `market_returns(hrs, get, log)` — Часовые доходности рыночной ноги на сетке книги. Нет бара — NaN.
- L202 `simulate_hedge(hrs, dP, X, BW, BC, rmkt, dd_on, mult, on_hours=…` — Кривая книги с хеджем. Решение часа `h` — по состоянию конца `h−1`.
- L242 `curve_stats(res, base_day=None)`
- L269 `run(limit=None, src=None, log=print)`
- L342 `_pct(x, d=2)`
- L346 `report(s)`
- L453 `publish(name)`
- L458 `main()`

## research/dca_ladder/run_d5.py · 691 строк

D5 (спека 14) — ЛИНЕЙКА забора: глубины лестницы против движений монеты.

- L92 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L93 `OUT = os.path.join(HERE, 'out')`
- L103 `ROOT_B1 = D4.ROOT_B1`
- L104 `HOUR = 3600`
- L107 `GRID_RULE = [('depth', 2.0), ('depth', 3.0), ('sigm…` — --- объявленная сетка (до прогона) --------------------------------------
- L110 `ANCHOR = ('depth', 2.0)`
- L111 `MIN_PER_DAY = 1440`
- L112 `DECILE = 0.1`
- L122 `ANCHOR_ROBUST = {'median': 0.0191, 'liq_freq': 0.00058,…` — Опубликованные числа якоря (D3 `2.0|0.1`, D4 базовая книга) и длина журнала, при которой они посчитаны. ЖУРНА…
- L127 `ANCHOR_LEN = {'mean': 0.0288, 'final': 0.0732, 'max_…` — ОТ ДЛИНЫ ЗАВИСЯТ — среднее (одна хвостовая позиция его двигает) и всё, что накоплено книгой по часам. Сверяют…
- L128 `ANCHOR_N = {'D3_positions': 8670, 'D4_positions': …`
- L129 `TOL = {'median': 0.0005, 'mean': 0.0005, 'liq…`
- L133 `sigma_day(sigma_bp)` — Суточная σ долей цены из минутной σ в б.п. Нет меры — None.
- L144 `fence_leverage(rule, param, entry, rungs_full, look, sigma_bp, …` — Плечо по объявленной линейке. Возвращает (плечо, рунги, кто связал).
- L194 `leg_cells(g, bars, ts, look)` — Один выбор во всех ячейках сетки, с почасовой отметкой книги.
- L234 `_hold_stats(hold, by_exit)` — Время в позиции: среднее, медиана, край и разбивка по выходу.
- L258 `_exposure(hrs, X, N, sum_pnl, final)` — Чем книга занята: гросс-нотионал и сколько позиций открыто разом.
- L292 `_dec_stats(lev, liq, mask)` — Медианное плечо и доля ликвидаций внутри среза σ.
- L300 `run(limit=None, src=None, log=print)`
- L443 `_pct(x, d=2)`
- L447 `_lvl(x, d=2)`
- L451 `_mins(h)` — Мелкое время читается в минутах: «0.02 ч» ничего не говорит.
- L458 `report(s)`
- L663 `publish(name)`
- L670 `main()`

## research/dca_ladder/run_d6.py · 1485 строк

D6 (спека 14) — НОРМИРОВКА КАССЫ: мало крупных мест или много мелких.

- L78 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L79 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L80 `OUT = os.path.join(HERE, 'out')`
- L102 `ROOT_B1 = D4.ROOT_B1`
- L103 `HOUR = 3600`
- L106 `DEPOSIT = TR.START_BALANCE` — --- объявленная сетка и правила (до прогона) ----------------------------
- L107 `MIN_NOTIONAL = 5.0`
- L108 `RUNG_SHARE = min(D2.WEIGHTS)`
- L109 `GRID_SHARE = [1.0 / 6, 1.0 / 20, 1.0 / 60, 1.0 / 200…`
- L110 `GRID_RULER = [('depth', 2.0), ('sigma', 6.0)]`
- L118 `GRID_TICKET = [7.0, 5.0]` — Ось билета добавлена ПОСЛЕ первого прогона, под вопрос владельца о другом депозите, и потому диагностика, а н…
- L121 `shares_for(deposit)` — Доли сетки плюс доли, задающие объявленные билеты при этом депозите.
- L131 `plan_position(g, bars, ts, look, rule, param, hold_h=None, lev_…` — ГЕОМЕТРИЯ позиции на момент решения — без исхода. None — нечем.
- L207 `one_position(g, bars, ts, look, rule, param, hold_h=None, ckpt_…` — Исход одной позиции при заданной линейке забора. Гейты — D2.
- L315 `repeats_of(g, same_sym_legs, hold_h=None)` — Повторные выборы того же имени ПОСЛЕ входа в пределах срока — моменты долива по повтору. Берутся из ПОЛНОГО с…
- L326 `add_policy(side)` — Политика долива по повтору из правил книги: у длинных книг семейства `sit` (`rules.REPEAT_ADD_W`, `REPEAT_ADD…
- L340 `SCHED_TOL = 120.0` — Допуски классификации. `SCHED_TOL` — тот же, что у D7: бар не встаёт ровно на границу срока, и больше двух ми…
- L341 `FRESH_TOL = 2 * HOUR`
- L344 `record_end_of(src)` — Конец записи по источнику баров; 0.0, если источник его не знает.
- L356 `position_state(r, data_end)` — Закрыта / открыта / оборвана записью. Правило одно на всех.
- L376 `queue(recs)` — Очередь за деньгами: по секунде решения, внутри секунды — лучшие.
- L387 `SIZING_COMPOUND = 'compound'`
- L388 `SIZING_FIXED = 'fixed'`
- L391 `ration(recs, share, deposit=DEPOSIT, min_notional=MIN_NOTIONAL,…` — Хронологическая раздача кассы. Возвращает сводку и кривую счёта.
- L570 `window(longs)` — Окно замера ПО РЕШЕНИЯМ, а не по календарю запуска.
- L591 `peak_open(recs)` — Пик одновременности — В ЛОТАХ и В ИМЕНАХ, и это РАЗНЫЕ числа.
- L630 `one_per_name(recs)` — Строгое биржевое правило: второй выбор по открытому имени пропущен.
- L650 `full_cover(recs, min_notional=MIN_NOTIONAL, rung=RUNG_SHARE, lo…` — Депозит, при котором НИ ОДИН сигнал не отвергнут.
- L724 `coverage_curve(recs, peak, deps, ticket=None, min_notional=MIN_…` — Сколько сигналов берётся при депозите меньше полного охвата.
- L744 `LEGS_CACHE = os.path.join(OUT, 'legs_cache.pkl')`
- L745 `_LEGS_CODE = (os.path.abspath(TNT.__file__), os.path…`
- L749 `_legs_sig()` — Подпись ног: журнал листов (mtime, размер) и код, который их читает и считает геометрию. Любое изменение — пе…
- L765 `gated_legs(limit=None, log=print, side='long', cache=LEGS_CACHE)` — Гейтованные ноги журнала листов — БЕЗ реплея по барам.
- L821 `_NC_REF = None` — Не-крипто Ladder не торгует (решение владельца 2026-10-15): у книги срок 72 ч, а базовый актив акции стоит вн…
- L822 `_NC_AT = 0.0`
- L823 `_NC_TTL = 3600.0`
- L826 `tradable(sym)` — Имя, которым Ladder вправе торговать: не перп на не-криптоактив.
- L851 `INSTRUMENTS_JSON = os.path.join(ROOT, 'research', 'a1_univ…` — Шаг объёма площадки (решение владельца 2026-10-15, отказ AKEUSDT на живой подписке Both Depth $100). Проверка…
- L853 `_INSTR = None`
- L854 `_INSTR_AT = 0.0`
- L857 `_instruments()` — Символ → (шаг объёма, мин. лот, мин. нотионал); раз в час заново.
- L879 `floor_step(v, step)` — Округление объёма вниз до шага — та же формула, что у исполнителя.
- L886 `rung_refusal(sym, rung_usd, px, min_notional=MIN_NOTIONAL)` — Почему биржа не примет первую часть входа, или None — примет.
- L912 `_nc_sig()` — Подпись набора не-крипто — по СОДЕРЖИМОМУ, не по файлам.
- L931 `leg_gated(g, side='long')` — Проходит ли нога листа гейты книги: сторона, край, отношение, имя.
- L945 `collect_recs(limit=None, src=None, log=print, rulers=None, hold…` — Дорогой проход: исход КАЖДОГО гейтованного лонга при каждой линейке.
- L1060 `run(limit=None, src=None, log=print, deposit=DEPOSIT, anchor_de…`
- L1113 `anchor_deposit(s)` — Опора по депозиту — встроенная проверка меры, считается В ОДНОМ прогоне на ОДНИХ исходах.
- L1153 `_anchor_block(a)`
- L1192 `_full_block(s)` — Депозит, при котором берётся каждый сигнал, и что тогда выходит.
- L1287 `_shares_of(s)` — Доли берутся из АРТЕФАКТА, а не из констант: отчёт обязан описывать тот прогон, который породил файл (урок R1…
- L1294 `_pct(x, d=2)`
- L1298 `report(s)`
- L1398 `_restat_window(s, log=print)` — Окно дописывается в готовый артефакт, ЧИСЕЛ не трогая.
- L1418 `_window_line(w)`
- L1433 `publish(name)`
- L1440 `main()`

## research/dca_ladder/run_d7.py · 387 строк

D7 — замер СРОКА удержания DCA-книги (вопрос владельца 2026-09-04).

- L49 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L58 `OUT = os.path.join(HERE, 'out')`
- L59 `HOUR = 3600`
- L65 `HOLDS_H = [24, 48, 72, 120, 168]` — --- сетка объявлена ДО прогона ---------------------------------------- 72 ч — нынешнее правило книги, оно же…
- L66 `REF_H = D2.HOLD_H`
- L70 `TOL_S = 120` — Допуск на границе окна: бары минутные, и последний бар срока стоит не ровно на границе. Больше двух минут раз…
- L71 `RULER = ('depth', D2.SURVIVE_MULT if hasattr(D2…`
- L75 `RULER_KEY = 'optimal'` — Ключ режима бумажной книги, чью кассу мы занимаем: билет считается из пола и пика РЕЖИМА, поэтому имя обязано…
- L82 `truncate(r, hold_h, idx)` — Исход ТОЙ ЖЕ позиции при сроке `hold_h`; None — измерить нечем.
- L120 `common_sample(recs, holds, log=print)` — Решения, годные при КАЖДОМ сроке сетки. Остальные — числом.
- L133 `_exits(rows)` — Раскладка выходов по причинам — она и объясняет механизм срока.
- L141 `cell(recs, hold_h, idx, dep)` — Одна ячейка «срок × депозит»: касса та же, что у бумажной книги.
- L148 `cell_rows(tr, dep, ruler_key=None, hold_h=None)` — Ячейка по УЖЕ решённым исходам — касса и форма книги.
- L180 `halves(base)` — Разрез выборки НАДВОЕ по времени решения — проверка на шум окна.
- L198 `run(limit=None, src=None, log=print)`
- L233 `_pct(x, d=2)`
- L237 `report(s)`
- L359 `publish(name)`
- L365 `main()`

## research/dca_ladder/run_d8.py · 657 строк

D8 — замер ТЕЙКА DCA-книги (вопрос владельца 2026-09-05).

- L62 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L63 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L74 `OUT = os.path.join(HERE, 'out')`
- L75 `HOUR = 3600`
- L83 `TARGETS = [('fav', 'обещание mfe', lambda fav, si…` — --- сетка объявлена ДО прогона ---------------------------------------- Цель задаётся ДОЛЕЙ цены; откуда доля…
- L91 `ANCHORS = [('e', 'entry'), ('a', 'avg')]`
- L95 `TRAILS = [0.5, 1.0]` — Трейлинг: взвод на обещании, дальше шаг трейла долей ОБЕЩАНИЯ. Якорь только `avg` — у трейла цель не уровень…
- L99 `NORM_CELLS = [('e', 'fav'), ('a', 'fav'), ('a', 'fav…` — Диагностическая рука: нормированные веса. Ячейки объявлены, а не выбраны по результату; `fav2` взят затем, чт…
- L100 `REF = 'e:fav'`
- L103 `book_cell()` — Ключ ячейки, равной ДЕЙСТВУЮЩЕМУ правилу книги. None — её нет в сетке.
- L119 `grid()` — Все объявленные ячейки: ключ → (якорь, цель, трейл, нормировка).
- L133 `CELLS = grid()`
- L134 `TARGET_FN = {k: fn for k, _t, fn in TARGETS}`
- L135 `TARGET_TITLE = {k: t for k, t, _fn in TARGETS}`
- L140 `RULERS = {'safe': (R.RULERS['safe']['rule'], R.R…` — Линейки забора: считаются обе, что ведут книги. «Агрессивная» своей линейки не имеет — она есть «оптимальная»…
- L143 `BOOK_RULER = {'safe': 'safe', 'optimal': 'optimal', …`
- L146 `norm_weights(n)` — Веса лестницы, нормированные на единицу: вкладывается ВЕСЬ нотионал.
- L153 `one_position(g, bars, ts, look, rule, param, lev_look=None)` — Исход одного решения во ВСЕХ ячейках сетки. None — измерить нечем.
- L223 `collect(limit=None, src=None, log=print, legs=None)` — Дорогой проход: бары символа читаются ОДИН раз на все ячейки.
- L288 `common_sample(recs, log=print)` — Решения, ЗАКРЫТЫЕ при каждой ячейке. Остальные — числом.
- L314 `_exits(rows)`
- L321 `cell(recs, book, dep)` — Одна ячейка «правило тейка × книга × депозит»: касса книги.
- L369 `diagnosis(recs, book, dep)` — Разложение «двух копеек» у нынешнего правила — не ось, а объяснение.
- L402 `halves(rows_by_cell)` — Разрез выборки надвое по времени решения — проверка на шум окна.
- L415 `_rss_mb()`
- L424 `run(limit=None, src=None, log=print, legs=None)`
- L460 `_p(x, d=2, sign=True)`
- L466 `_u(x)`
- L470 `title_of(key)`
- L483 `report(s)`
- L629 `publish(name)`
- L635 `main()`

## research/dca_ladder/run_d9.py · 684 строк

D9 — варианты ВЫХОДА коротких DCA-книг (вопрос владельца 2026-09-05).

- L61 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L62 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L70 `OUT = os.path.join(HERE, 'out')`
- L71 `HOUR = 3600`
- L76 `HOLDS = list(D7.HOLDS_H)` — --- сетка объявлена ДО прогона ---------------------------------------- Сроки — ТЕ ЖЕ, что у D7: контрольные…
- L77 `REF_H = D2.HOLD_H`
- L78 `PAIRS = [(24, 72), (48, 72), (24, 168), (48, 16…`
- L79 `THETAS = [0.0, 0.02]`
- L80 `MODES = ('A', 'B', 'C')`
- L85 `BOOKS = {'optimal_s': ('depth', D2.SURVIVE_MULT…` — Книги замера: ключ режима бумажной книги → линейка прохода. Совпадение с реестром режимов ДОКАЗЫВАЕТСЯ ниже,…
- L93 `DERIVED = {'aggr_s': 'optimal_s'}` — Режим с гейтом плеча считается НЕ вторым проходом, а фильтром по плечу над проходом своей линейки — ровно так…
- L94 `SHORT_BOOKS = ['optimal_s', 'safe_s', 'aggr_s']`
- L95 `CONTROL_BOOK = 'optimal'`
- L108 `grid()` — Все 20 ячеек в объявленном порядке: (режим, T, H, θ).
- L119 `cell_key(c)`
- L126 `base_key(c)` — Таймерная ячейка, с которой условная ПАРНА: тот же срок H.
- L132 `decide(r, mode, t, h=None, theta=0.0)` — Исход ТОЙ ЖЕ позиции при варианте выхода; None — измерить нечем.
- L172 `book_recs(recs_by_book, key)` — Записи книги: свой проход либо гейт плеча над базовым (aggr_s).
- L181 `_d9_counts(dec)`
- L188 `cell(recs, c, dep, ruler_key)` — Одна ячейка «вариант × депозит»: касса и форма — как у книги.
- L200 `lev_split(recs, h=REF_H)` — Диагностика: исход текущего правила по плечу — 1× против лестницы.
- L231 `run(limit=None, src=None, log=print, with_control=True)`
- L301 `paired(cells_book, dep)` — Δ итога условной ячейки к своему таймеру A:H (те же позиции).
- L317 `vs_ref(cells_book, dep, ref_h)` — Δ итога КАЖДОЙ ячейки к нынешнему правилу книги — таймеру `ref_h`.
- L338 `summarize(s)` — Числа, из которых выводится вердикт; отчёт печатает их, не прозу.
- L390 `_pct(x, d=2)`
- L394 `_n(x, d=2)`
- L398 `_cell_row(ck, c, pd, ref, vr=None)`
- L417 `report(s)`
- L646 `publish(name)`
- L652 `main(argv=None)`

## research/dca_ladder/run_dca.py · 406 строк

D1 (спека 14) — дешёвый потолок DCA-лестницы: реплей по хранилищу A2.

- L50 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L51 `RESEARCH = os.path.dirname(HERE)`
- L52 `OUT = os.path.join(HERE, 'out')`
- L60 `START = '2022-07-01'` — --- объявленная сетка (до прогона) ---------------------------------------
- L61 `STEP = '1h'`
- L62 `EVAL_D = 30`
- L63 `HOLD_D = 20`
- L64 `STRIDE_D = 20`
- L65 `N_RUNGS = 4`
- L66 `SPACING_SIG = 2.0`
- L67 `SURVIVE_MULT = 2.0`
- L68 `WEIGHTS = [0.25, 0.25, 0.25, 0.25]`
- L69 `FLAT_MMR = 0.02`
- L70 `SIG_FLOOR_Q = 0.1`
- L71 `MIN_SECTION = 20`
- L72 `MEM_SHARE = 0.6`
- L75 `instruments_tiers()`
- L81 `universe(smoke)`
- L101 `read_name(con, sym, t0, t1, step, interval)` — Ряд имени: (времена мс, закрытия, низы) по шагу, СО СДЕЛКАМИ.
- L138 `daily_sigma(times_ms, closes)` — σ суточных лог-доходностей ряда (доля цены).
- L157 `mmr_lookup_for(tiers)` — Функция ставки по нотионалу для имени; нет тиров — плоский §10.
- L164 `entry_dates(start, end_hold)`
- L175 `mem_ok()`
- L188 `slice_window(t, c, lo, ts0, ts1)` — Кусок ряда в [ts0, ts1) миллисекунд.
- L195 `run(interval, smoke, days_limit=None)`
- L297 `measures(lad, hold, liq, ruin, depth_sum, n, skipped, per_day, …`
- L335 `report(s)`
- L378 `publish(name)`
- L383 `main()`

## research/dca_ladder/stress_crash.py · 398 строк

Стресс: что делает механика Ladder в затяжном падении — без сигнала.

- L45 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L46 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L56 `OUT_MD = os.path.join(HERE, 'out', 'STRESS-crash…`
- L57 `OUT_JSON = os.path.join(HERE, 'out', 'STRESS-crash…`
- L58 `HOUR = 3600.0`
- L59 `LEV_CAP = 25.0`
- L62 `WINDOWS = [('обвал 05.2021', '2021-05-01', '2021-…` — Окна (UTC): имя, начало, конец, что это. Объявлены до прогона.
- L71 `BOOKS = ('safe', 'optimal', 'aggr')`
- L72 `DEPS = (1000.0, 10000.0)`
- L73 `STABLE_PFX = ('USDC', 'BUSD', 'TUSD', 'USDP', 'DAI',…`
- L77 `ts_of(day)`
- L81 `is_stable(sym)`
- L88 `load_window(t0, t1, n_syms, log)` — Бары окна из A2: `{sym: (ts, o, h, l, c, qv)}` numpy; имена — самые оборотные в окне. Край окна расширен на B…
- L135 `bars_slice(series, t_a, t_b)` — Срез ряда символа в [t_a, t_b] списком баров ядра `[t,o,h,l,c,qv]`.
- L146 `move_of(series, t0, t1)` — Ход цены за окно долей: закрытие у конца к закрытию у начала.
- L157 `fav_pool(log)` — Эмпирические (fwd, fav) гейтованных ног настоящего листа.
- L176 `random_legs(syms, t0, t1, per_day, pool, rng)`
- L191 `positions(legs, data, book, log)`
- L216 `book_cells(recs, book)`
- L242 `real_sheet_cells(t0, t1, log)` — Настоящий лист на том же окне — калибровка (сколько даёт сигнал).
- L262 `run(a, log)`
- L309 `_p(v)`
- L313 `_rng(vals)`
- L322 `report(res)`
- L370 `main(argv=None)`

## research/dca_live/probe_levels.py · 138 строк

Замер перед постройкой живой DCA-книги: почём лестница и бывает ли она.

- L29 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L30 `RESEARCH = os.path.dirname(HERE)`
- L40 `ROOT = os.path.join(RESEARCH, 'b1_book', 'out')`
- L43 `SHEET = os.path.join(RESEARCH, 's8_loop', 'out'…` — Каталог книги берётся из РЕЕСТРА, а не собирается соглашением: «model_<ключ>» уже однажды увело сводку в чужу…
- L45 `BACK_H = 24`
- L46 `N_RUNGS = 4`
- L47 `MIN_ADD_GAP = 0.015`
- L50 `rungs(entry, level_prices, min_gap=MIN_ADD_GAP, n=N_RUNGS)` — Копия правила реплея (`run_d2.structural_rungs`) на время замера.
- L68 `build_levels(bars)` — Уровни по последнему бару окна; мало истории — уровней нет.
- L81 `main()`

## research/dca_paper/account_watch.py · 220 строк

Слежение за счётом книг между прогонами (владелец 19.10: «нужно поставить какое-то слежение за счётом, дабы н…

- L34 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L35 `WATCH_DIR = os.path.join(HERE, 'out', 'watch')`
- L36 `LOG = os.path.join(WATCH_DIR, 'log.jsonl')`
- L37 `LATEST = os.path.join(WATCH_DIR, 'latest.json')`
- L38 `LOG_KEEP = 2000`
- L39 `TOL_ABS = 0.05`
- L40 `TOL_REL = 0.002`
- L43 `pos_key(p)`
- L47 `CLOSED_KEEP_S = 14 * 86400`
- L50 `_recent(closed)` — Закрытые за окно `CLOSED_KEEP_S` от самого свежего входа ячейки.
- L64 `slim(s)` — Слим-состояние свода: по ячейке — итог, закрытые хвоста, открытые.
- L79 `compare(prev, cur, prev_at, now, family)` — Находки между двумя слим-состояниями; prev=None — первый срез, находок нет.
- L131 `_load(path, default)`
- L139 `check(s, family, now=None, watch_dir=WATCH_DIR, log=print)` — Сверить свод семейства с прошлым, записать состояние и находки. → блок для свода: {at, prev_at, cells, findin…
- L174 `safe_check(s, family, **kw)` — check(), который не вправе уронить прогон: отказ идёт в свод словами (`error`), а не в тишину — читатель види…
- L186 `merge(blocks)` — Свести блоки `watch` семейств в один для страницы и приложения: находки суток одним списком (по ячейке читате…
- L208 `_load_lines(path)`
- L216 `_count(xs, key)`

## research/dca_paper/agree_book.py · 486 строк

Книги DCA на СОГЛАСИИ рук: что было бы, если лист брать пересечением.

- L44 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L45 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L61 `ARMS = ('gbm', 'nn')`
- L62 `ART = 'DCA-agree-book'`
- L63 `SEEDS = 200`
- L64 `MAIN_DEP = 10000`
- L67 `agreed_of(legs)` — Согласные решения листа и состав рук на каждом.
- L85 `keys_of(cache)` — Решения кэша: (имя, час, сторона) — по одному на все линейки.
- L93 `keep(cache, want)` — Записи кэша, чьё решение попало в `want`. Кэш не меняется.
- L103 `packed_long(cache, keys=None)` — Записи длинных книг по книгам — тем же реестром, что у прогона.
- L112 `packed_short(cache)` — Записи коротких книг по книгам семейства `h24`.
- L120 `stats_of(packed, ctx, launch, keys, deps=None, now=None)` — Книги на этих записях — ТЕМ ЖЕ ядром, что считает прогон.
- L126 `control(cache, all_keys_, n_keep, packer, ctx, launch, keys, se…` — Случайные выборки ТОГО ЖЕ размера: фильтр против своей же доли.
- L155 `beat_share(draws, value, field)` — Доля зёрен, у которых случайная выборка не хуже названной величины.
- L164 `live_of(path, keys, dep=MAIN_DEP)` — Числа ЖИВОЙ книги из её свода — для сверки с веткой «обе руки».
- L187 `run_family(name, cache, legs_, packer, keys, ctx, launch, seeds…` — Одна семья книг: обе ветки листа, состав решений и контроль.
- L207 `run_pair_family(long_cache, short_cache, long_keep, short_keep,…` — Общий счёт: те же кэши, но урезанные согласием. Журнал — временный.
- L241 `run(limit=None, seeds=SEEDS, log=print, now=None, launch=None, …`
- L279 `_u(x)`
- L283 `_p(x, d=1)`
- L287 `_r(x)`
- L291 `_days_map(cell)` — Сутки одной книги: дата → (деньги, сделок).
- L308 `_day_table(s, dep, last=7)` — Последние сутки обеих веток по каждой книге, рядом.
- L341 `report(s)`
- L462 `publish(name)`
- L468 `main(argv=None)`

## research/dca_paper/ai_branch.py · 70 строк

Ветвь судьи спеки 19 над записями книги: одно место применения.

- L19 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L20 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L21 `GATE = os.path.join(ROOT, 'research', 'ai_gate…`
- L25 `_CACHE = {'sig': None, 'rows': None}`
- L28 `_decisions()`
- L37 `apply(recs, key, log=print)` — → (записи ветви, свод: убрано, без решения, закрыто сторожем, why).
- L45 `apply_base(recs, base, log=print, label=None)` — Решения судьи по книге `base` над записями этой книги. Общий счёт судьи зовёт её по стороне: длинная — `optim…

## research/dca_paper/arch_off.py · 20 строк

Тестам МЕХАНИКИ: состав книг без архива 2026-12-28.


## research/dca_paper/arm_book.py · 429 строк

Книга DCA на решениях ОДНОЙ руки: деревья против сети, честно.

- L41 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L42 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L51 `ARMS = ('gbm', 'nn')`
- L52 `ARM_TITLE = {'gbm': 'деревья', 'nn': 'сеть'}`
- L53 `MAIN_DEP = 10000`
- L54 `EPS = 1e-06`
- L58 `MEM_LIMIT_MB = 1200` — Тяжёлый прогон рядом с часовым циклом убивает не себя, а ЦИКЛ: ядро выбирает жертву по-своему, и D10 уже урон…
- L61 `_rss_mb()`
- L70 `guarded(log, limit=MEM_LIMIT_MB, rss=None)` — Лог реплея со сторожем памяти: превысили предел — останавливаемся сами, вслух и с числом, а не ждём, кого выб…
- L85 `arm_title(arm)`
- L89 `pairs_of()` — Пары (правило, параметр, сторона) без повторов — как у книги.
- L99 `key_of(sym, at)`
- L103 `legs_index(legs)` — (имя, момент) → список ног: рука, |прогноз|, обещание, сторона.
- L114 `match_arm(rec, cands)` — Чья это запись: сравнение с ногами по прогнозу и обещанию.
- L142 `split_cache(cache, idx, log=print)` — Записи кэша по рукам плюс счёт причин, по которым рука не вышла.
- L164 `missing_legs(legs, owned, pairs)` — Ноги, чьей записи у ИХ руки нет: их и надо досчитать.
- L181 `replay(need, pairs, src=None, log=print)` — Досчёт недостающих ног ТЕМ ЖЕ ядром и тем же хвостом ленты.
- L202 `_median(xs)`
- L210 `stats(rows, mid=None)`
- L238 `run(log=print, limit=None, src=None, legs=None, cache=None)`
- L295 `verdict(s)` — Кто лучше — по каждой книге отдельно, и только там, где обе руки дали не меньше 30 сделок; иначе вердикта нет.
- L320 `_p(x, d=2)`
- L324 `_u(x)`
- L328 `report(s)`
- L399 `publish(name)`
- L404 `main(argv=None)`

## research/dca_paper/arm_split.py · 429 строк

Разрез бумажных DCA-книг ПО РУКЕ МОДЕЛИ: деревья (`gbm`) и сеть (`nn`).

- L45 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L46 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L54 `ARMS = ('gbm', 'nn')`
- L55 `ARM_TITLE = {'gbm': 'деревья', 'nn': 'сеть'}`
- L56 `MAIN_DEP = 10000`
- L57 `N_MIN = 30`
- L60 `arm_title(arm)`
- L64 `key_of(sym, side, at)` — Ключ соединения: имя, сторона, момент решения с точностью записи.
- L74 `legs_index(legs)` — (имя, сторона, момент) → список (рука, модуль прогноза).
- L84 `cache_owners(legs, log=print)` — Кто владеет записью реплея — по ЧИСЛАМ самой записи.
- L111 `attribute(rows, idx, owners=None, log=print)` — Каждой строке журнала — рука; счётчики причин рядом, не молча.
- L146 `_median(xs)`
- L154 `stats(rows, mid=None)` — Деньги руки: сумма, медиана позиции в % маржи, доля плюсов, половины.
- L174 `window(rows)`
- L184 `by_day(legs, rows, ruler=None, dep=None)` — Активность по суткам: решения листа по руке и строки книги.
- L207 `run(rows=None, legs=None, owners=None, log=print)`
- L270 `verdict(s)` — По книге на главном депозите: у какой руки плюс и держится ли он на обеих половинах окна. Меньше `N_MIN` сдел…
- L293 `_u(x)`
- L297 `_p(x)`
- L301 `report(s)`
- L400 `publish(name)`
- L405 `main(argv=None)`

## research/dca_paper/backfill_exit_px.py · 132 строк

Добор верной цены выхода охраны рынком в уже записанные строки журналов.

- L27 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L32 `JOURNALS = (R.H24_JOURNAL, R.PAIR_JOURNAL)`
- L33 `FIELDS = {'exit_px', 'exit_px_was', 'exit_px_fro…`
- L34 `TOL = 1e-12`
- L37 `_sig(path)`
- L42 `_unchanged(path, sig)`
- L46 `fixed_px(row)` — Верная цена выхода для строки «рынок»; None — не пересчитать.
- L58 `patch_file(path, write=False)` — (строк, тронуто, без заполнений); кусок, изменившийся за время добора, не пишется.
- L112 `main(argv=None)`

## research/dca_paper/backfill_fav.py · 171 строк

Добор обещания модели (`fav_bp`) в уже записанные строки журнала.

- L40 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L41 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L48 `JOURNALS = (R.JOURNAL, R.H24_JOURNAL, R.PAIR_JOURN…`
- L51 `legs_index(log=print)` — Обещание модели по ключу решения (сторона, имя, момент) — из ТЕХ ЖЕ списков ног, что кормят реплей: длинные —…
- L71 `shards(journals=JOURNALS)` — Все куски каждого журнала — тем же читателем, что их читает книга.
- L79 `_sig(path)`
- L84 `_unchanged(path, sig)` — Кусок не менялся с момента чтения — иначе писать его нельзя.
- L89 `patch_file(path, idx, write=False)` — Дописать поле в один кусок. Возвращает (строк, тронуто, без ноги).
- L149 `main()`

## research/dca_paper/book_stats.py · 179 строк

Статистика книги по закрытым строкам — ОДНО место на все книги показа.

- L21 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L27 `_dd_usd(v, deposit)` — Та же просадка, что `_dd`, — в долларах: пик минус дно в точке, где ДОЛЯ от пика худшая (владелец 15.10: долл…
- L37 `_day_shares(v, deposit)` — Доля каждого дня от СЧЁТА НА НАЧАЛО ДНЯ (решение владельца 15.10: «справедливее считать от текущего депозита…
- L47 `_dd(v, deposit)` — Просадка по дневному ряду — ОДНОЙ формулой на ВСЕ разрезы.
- L58 `stats(rows, deposit, ahead_of=None)` — Итог, просадка и форма по дням — на ЭТОМ подмножестве строк.

## research/dca_paper/boost.py · 334 строк

Разгонный профиль на маленьком депозите: $100, крупный билет — кассой.

- L48 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L49 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L59 `ART = 'DCA-boost-100'`
- L60 `BOOKS = ('safe', 'optimal')`
- L61 `DEP = 100.0`
- L62 `SHARES = (0.25, 0.5, 1.0)`
- L63 `ANCHOR_DEP = 1000.0`
- L64 `SEEDS = 2000`
- L65 `SEED0 = 20261004`
- L66 `DD_LIM = 0.5`
- L67 `FLOOR_USD = R.TICKET_MIN`
- L70 `with_overrides(deposits, share, fn)` — Депозиты и доля билета на время счёта — и назад, что бы ни было.
- L87 `day_series(rows)` — Деньги по дням выхода: (день, брутто $, нетто $), дни по UTC.
- L98 `geo_days(gross_by_day, deposit)` — Дневные ДОЛИ текущего счёта и меры пути по дневной кривой.
- L117 `perm_probs(fracs, deposit, seeds=SEEDS, seed0=SEED0, dd_lim=DD_…` — Путь на перестановках ТЕХ ЖЕ дней: просадка и пол билета.
- L142 `cell(packed, rk, dep, share, ctx, since=None, log=print)` — Одна ячейка: состав и касса — build_rows, деньги — нетто.
- L183 `run(log=print, cache=None, ctx=None, mem_limit=None)`
- L233 `_pp(x, d=1)`
- L237 `_p0(x)`
- L241 `_usd(x)`
- L245 `_row(c)`
- L257 `HEAD = '| книга | билет | сделок | отказов кас…`
- L260 `SEP = '|---|--:|--:|--:|--:|--:|--:|--:|--:|-…`
- L263 `report(s)`
- L315 `publish(name)`
- L321 `main(argv=None)`

## research/dca_paper/cash_fix.py · 214 строк

Отчёт о правке кассы бумаги (2026-10-10): насколько меняются книги.

- L26 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L27 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L36 `OUT_MD = os.path.join(R.OUT, 'DCA-cash-fix.md')`
- L37 `OUT_JSON = os.path.join(R.OUT, 'DCA-cash-fix.json')`
- L38 `MEM_LIMIT_MB = 2200`
- L39 `REAL_RATION = D6.ration`
- L41 `T = lambda t: time.strftime('%Y-%m-%d', tim…`
- L44 `packed_long(log)`
- L55 `packed_short(log, now, launch)`
- L69 `packed_pair(log, now, launch, ctx)`
- L86 `both(packed, keys, now, ctx, log)` — Строки книг прежним и новым правилом кассы, с издержками.
- L102 `cell_stats(rows, rk, dep, sizing, since)`
- L109 `g(st, k)`
- L113 `pct(v)`
- L117 `num(v)`
- L121 `main(argv=None)`
- L187 `report(res, now)`

## research/dca_paper/cost_gap.py · 309 строк

Куда уходят 30 б.п.: разрыв между эджем решения в цене и кассой коротких книг.

- L38 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L39 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L55 `ART = 'DCA-cost-gap'`
- L56 `MAIN_DEP = 10000`
- L57 `BOOK_KEYS = list(S.BOOKS)`
- L59 `BANDS = ((0.0, 3.0, '≤3×'), (3.0, 6.0, '3–6×'),…` — Полосы плеча забора — объявлены до прогона; верхняя граница входит.
- L61 `STEPS = ('S0', 'S1', 'S2', 'S3')`
- L64 `band_of(lev)`
- L72 `rec_key(r)`
- L76 `closed_recs(recs, book)` — Закрытые записи книги с её гейтом плеча — как `short_levcap.record_pairs`.
- L90 `costed_rows(rows)` — Строки кассы с измеренными издержками (комиссия и проскальзывание есть).
- L97 `join(rows, recs)` — Строки кассы → записи реплея по (имя, момент решения). Возвращает (пары (строка, запись), число строк без зап…
- L111 `_mean(xs)`
- L115 `_bp(x)`
- L119 `chain(recs, rows, book)` — Цепочка S0 → S3 и дельты, в б.п. нотионала, плюс состав по полосам.
- L177 `verdict(c)` — Фраза из чисел: наибольшая по модулю ось разрыва.
- L190 `run(log=print, now=None, launch=None, ctx=None, mem_limit=None,…`
- L222 `_b(x, d=1)` — ---------------------------------------------------------------- отчёт
- L226 `_n(x)`
- L230 `_h(x)`
- L234 `_title(bk)`
- L238 `report(s)`
- L290 `publish(name)`
- L296 `main(argv=None)`

## research/dca_paper/costs.py · 883 строк

Издержки бумажных DCA-книг: комиссия площадки, funding, гейт по знаку ставки.

- L49 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L59 `OUT = os.path.join(HERE, 'out')`
- L60 `A1 = os.path.join(ROOT, 'research', 'a1_univ…`
- L61 `UNIVERSE = os.path.join(A1, 'universe.json')`
- L62 `FUNDING_DIR = os.path.join(A1, 'funding')`
- L63 `TAKER_FALLBACK_BP = float(TR.ROUND_COST_BP) / 2.0`
- L64 `MIN_FUNDING_COVER = 0.5`
- L70 `RATE_MAX_AGE_S = 24 * 3600` — «Последняя известная ставка» годится гейту, только если она свежая: интервал начисления на площадке не длинне…
- L73 `MIN_ARM_N = 30` — меньше стольких позиций в ЛЮБОЙ из рук гейта — рука не судится: медиана девяти отсечённых есть шум, а не мера
- L84 `SLIP_BP = 4.4` — Проскальзывание — по ЖИВОМУ замеру X3 (книга sit_lo, 300 $ cross 1×, 2026-08-22…25): медиана входа 4.4 б.п. п…
- L85 `SLIP_SOURCE = 'X3: медиана входа 22 заполнений, 2026-…`
- L91 `MARKET_EXITS = ('пол', 'срок', 'трейл', 'стоп', R.GUAR…` — Охрана рынком и обратная охрана закрывают позицию рыночной заявкой по закрытию часа (исполнитель — reduceOnly…
- L94 `universe()`
- L100 `symbol_maps(assets)` — Символ Bybit → актив; символ → тейкер б.п. (None — ставки нет).
- L112 `fills_of(row)` — Рунги записи: (момент, цена, доля нотионала). Пусто — записи нет.
- L125 `commission_usd(row, taker_bp)` — Комиссия позиции в долларах: каждый рунг и выход, тейкером.
- L149 `slippage_usd(row, slip_bp)` — Проскальзывание позиции в $: базовый вход (первый рунг, рыночный) и рыночный выход — по ставке `slip_bp`; лим…
- L171 `funding_usd(row, series, side, detail=False)` — Funding позиции как ВКЛАД в pnl (минус — платим). None — не измерено.
- L213 `rate_at_entry(series, at, max_age_s=RATE_MAX_AGE_S)` — Последняя ИЗВЕСТНАЯ на момент входа ставка; None — ряда нет, рано или последняя точка старше `max_age_s` (ряд…
- L226 `favourable(side, rate)` — Гейт входа по знаку ставки: лонгу ставка ≤ 0, шорту ≥ 0.
- L233 `_day(ts)`
- L237 `enrich(rows, funding, to_asset, taker, log=print, slip_bp=None)` — Строка журнала → строка с издержками. Пропуски считаются числом.
- L292 `_sum(rows, k)`
- L297 `_bp_median(rows, k)`
- L303 `_stats_net(rows, dep)` — Форма книги нетто: те же `_stats`, деньги = брутто − комиссия + funding.
- L317 `_stats_gross(rows, dep)`
- L324 `book_costs(rows, dep)` — Издержки книги: суммы, медианы на позицию (б.п. маржи), форма нетто.
- L362 `gate_arm(rows, dep)` — Рука «вход только при благоприятной ставке» против всех — парно.
- L387 `extra_assets(to_asset, funding_dir=None)` — Символы с рядом funding, которых НЕТ в универсуме.
- L411 `CONTEXT_CACHE = os.path.join(OUT, 'costs_context.pkl')` — Кэш контекста на диске (15.10): 1108 рядов funding читались 10.2 с в КАЖДОМ прогоне книг (длинном, коротком,…
- L414 `_context_sig(funding_dir=None)` — Подпись входов контекста; None, если каталога рядов нет.
- L439 `context(need=None, log=None, cache=CONTEXT_CACHE)` — Справочник комиссий и ряды funding — ОДИН раз на свод книг.
- L476 `_build_context(need=None, log=None)`
- L504 `apply_to_rows(rows, ctx, slip_bp=None)` — Издержки — В КАЖДУЮ СДЕЛКУ: деньги строки становятся нетто.
- L582 `net_view(rows, dep, ctx, stats_fn, slip_bp=None)` — Нетто-свод подмножества строк книги: форма по дням от денег за вычетом комиссии и проскальзывания и с funding…
- L629 `run(rows=None, funding=None, assets=None, log=print, slip_bp=No…`
- L691 `verdict(s)` — Из чисел: у каких книг знак держится после комиссии и funding, и помогает ли гейт по ставке (парно, по медиан…
- L715 `_u(x)`
- L719 `_p(x, d=2)`
- L723 `_b(x)`
- L727 `report(s)`
- L855 `publish(name)`
- L861 `main(argv=None)`

## research/dca_paper/crowd_branch.py · 139 строк

Ветвь с гейтом толпы (спека 18, ось `crowd`; владелец 25.10).

- L25 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L26 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L27 `MS_RECORD = os.path.join(ROOT, 'research', 'market_…`
- L28 `CACHE_DIR = os.path.join(HERE, 'cache', 'crowd')`
- L29 `SRC = 'bybit'`
- L30 `FIELD = 'long'`
- L31 `_MEM = {'key': None, 'idx': None}`
- L34 `_compact_path(day, cache_dir)`
- L38 `compact(record_dir=MS_RECORD, cache_dir=CACHE_DIR, log=None)` — Строки толпы Bybit по дням записи → компактные файлы; → список путей.
- L82 `index(record_dir=MS_RECORD, cache_dir=CACHE_DIR, log=None)` — {sym: ([t_ms по возрастанию], [доля длинных])} из компактных файлов; в памяти, пока файлы те же.
- L106 `long_share(idx, sym, at_s)` — Доля длинных в толпе последней строкой не позже момента (как `context.crowd_of`); нет — None.
- L116 `apply(recs, key, log=print, idx=None)` — → (записи ветви, свод: снято, не измерено, порог, why).

## research/dca_paper/cut_check.py · 402 строк

Позиции «оборвано записью» — досчитать по НАБЛЮДЁННЫМ ценам.

- L82 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L83 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L98 `ROOT_B1 = D6.ROOT_B1`
- L99 `HOUR = 3600.0`
- L100 `MINUTE = 60.0`
- L103 `cut_keys(cache)` — Решения, оборванные записью хотя бы у одной линейки.
- L117 `data_end_of(cache)` — Докуда дошла ЗАПИСЬ по всем решениям кэша.
- L131 `money(cache, keys, now)` — Деньги книг по этому кэшу: тем же кодом, что считает сама книга.
- L151 `gap_profile(recs)` — Профиль недостачи: на сколько окно не дошло до планового конца.
- L163 `run(limit=None, log=print)`
- L257 `_pct(v)`
- L261 `report(s)`
- L382 `main()`

## research/dca_paper/delist_cases.py · 285 строк

Бывает ли случай «держим имя, а площадка объявила делистинг» (спека 19 §5a, N2a).

- L41 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L42 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L45 `OUT_MD = os.path.join(HERE, 'out', 'DCA-delist-c…`
- L46 `OUT_JSON = os.path.join(HERE, 'out', 'DCA-delist-c…`
- L47 `INSTRUMENTS = os.path.join(ROOT, 'research', 'a1_univ…`
- L48 `API = 'https://api.bybit.com/v5/announcements…`
- L49 `SINCE_MS = int(datetime(2026, 8, 4, tzinfo=timezon…`
- L50 `HOUR = 3600.0`
- L51 `MEM_LIMIT_MB = 3000`
- L52 `PERP_RE = re.compile('\\b([0-9A-Z]{2,25}USDT)\\b')`
- L53 `SPOT_RE = re.compile('\\b([0-9A-Z]{2,25})/USDT\\b…`
- L56 `fmt(ms)`
- L62 `parse_ann(it)` — Объявление → {t, title, perps, spots}; t — момент публикации.
- L75 `closed_contracts(instruments, since_ms)` — Справочник → [(символ, момент снятия мс)] за окно.
- L88 `span_of(r)` — Позиция → (вход с, выход с) или None; выход — exit_ts, иначе по часам пути.
- L103 `after_announcement(cum, at, t_s)` — Сколько позиция сделала ПОСЛЕ часа публикации: итог − путь[k].
- L112 `match(anns, positions, closed_at)` — Объявления о перпах × позиции → случаи «держали» и «вошли после».
- L139 `fetch_anns(log, get=None, pages=20)`
- L162 `positions_of(log)`
- L185 `run(log=print)`
- L224 `pct(x)`
- L228 `report(r)`
- L263 `main(argv=None)`

## research/dca_paper/entry_filter.py · 312 строк

Фильтр входа на признаках, без модели (владелец 2026-10-18: «ИИ фильтрует сделки — решает, какие из потока от…

- L57 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L58 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L66 `OUT_MD = os.path.join(R.OUT, 'DCA-entry-filter.m…`
- L67 `OUT_JSON = os.path.join(R.OUT, 'DCA-entry-filter.j…`
- L68 `DEPS = LG.DEPS`
- L69 `HOUR = 3600.0`
- L70 `FEATS = ('lev', 'weak', 'against24', 'wave_agai…`
- L71 `FEAT_TITLE = {'lev': 'плечо выше', 'weak': 'обещание…`
- L75 `CUTS = (0.1, 0.2, 0.3)`
- L76 `MEM_LIMIT_MB = 3000`
- L79 `feats_of(r, side, mkt, cache)` — Признаки решения при входе (только прошлое). Нет данных — None.
- L100 `threshold(values, q)` — Порог «верхние q»: решения со значением > порога убираются.
- L108 `apply_filter(recs, fts, feat, thr)` — Убрать решения с признаком > порога. Признак не измерен — решение ОСТАЁТСЯ (неизмеренное не отсекается — инач…
- L125 `random_cut(recs, n, rng)`
- L132 `judge_side(books, side, keys, now, seeds, log, t0)` — Пороги — по первой половине; касса — в обеих половинах; нуль — случайное отсечение того же числа решений в ка…
- L182 `verdict(out)` — Критерий, объявленный до прогона.
- L206 `run(seeds, log)`
- L226 `_pp(x)`
- L230 `report(res)`
- L289 `main(argv=None)`

## research/dca_paper/entry_gate.py · 481 строк

Гейты ВХОДА книг DCA: запас до пола и теснота стакана.

- L54 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L55 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L72 `ART = 'DCA-entry-gate'`
- L73 `SEEDS = 200`
- L74 `MAIN_DEP = 10000`
- L76 `FLOOR_GAPS = (('g03', 0.03), ('g05', 0.05), ('g08', …` — Ось A: минимальный запас до пола, доля цены от входа.
- L78 `TIGHT_CAPS = (('t5', 5.0), ('t2', 2.0), ('t1', 1.0),…` — Ось B: потолок «наш нотионал к долларам у лучшей цены своей стороны».
- L79 `SUMMARY_DIR = os.path.join(ROOT, 'research', 's8_loop…`
- L82 `notional_at(rec, book, dep=MAIN_DEP)` — Нотионал позиции книги: билет книги × плечо записи.
- L99 `floor_gap(rec, book, look=None, dep=MAIN_DEP)` — Доля цены от входа до ПОЛА капитуляции. Нет данных — None.
- L134 `class Depth` — Доллары у лучшей цены на час решения — из часовых сводок стакана.
  - L142 `Depth.__init__(self, root=SUMMARY_DIR, log=print)`
  - L149 `Depth._load(self, sym, day)`
  - L171 `Depth.touch_usd(self, rec)` — Доллары у лучшей цены СВОЕЙ стороны входа. Нет записи — None.
  - L196 `Depth.tightness(self, rec, book, dep=MAIN_DEP)` — Наш нотионал к долларам у лучшей цены. Нет записи — None.
  - L209 `Depth.why(self)`
- L214 `gate_records(recs, book, keep_fn)` — Записи книги, прошедшие гейт. Величина неизвестна — ПРОПУСКАЕМ.
- L232 `branch(packed, book_gate, ctx, launch, keys, now=None)` — Одна ветка оси: гейт по каждой книге, затем правила книг и деньги.
- L242 `control_rows(packed, sizes, ctx, launch, keys, seeds=SEEDS, dep…` — Случайные выборки ТОГО ЖЕ размера — по каждой книге своя.
- L269 `run_axis(name, axis, packed, gate_of, ctx, launch, keys, seeds=…` — Ось целиком: ветка «как сейчас» плюс по ветке на порог.
- L292 `run(seeds=SEEDS, log=print, now=None, launch=None, ctx=None, me…`
- L333 `_u(x)`
- L337 `_p(x, d=1)`
- L341 `_r(x)`
- L345 `_n(x)` — Число сделок. Поле ЕСТЬ и равно None — порог не пропустил никого, и это прочерк, а не слово `None` в таблице.
- L351 `report(s)`
- L443 `publish(name)`
- L449 `main(argv=None)`

## research/dca_paper/exit_ceiling.py · 383 строк

Потолок выхода: сколько денег вообще лежит в ВЫБОРЕ МОМЕНТА ВЫХОДА.

- L43 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L44 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L54 `OUT_MD = os.path.join(R.OUT, 'DCA-exit-ceiling.m…`
- L55 `OUT_JSON = os.path.join(R.OUT, 'DCA-exit-ceiling.j…`
- L56 `DEPS = LG.DEPS`
- L57 `SINCE = LG.SINCE`
- L58 `WHY_CEIL = 'потолок'`
- L59 `WHY_RAND = 'случайный выход'`
- L60 `MEM_LIMIT_MB = 3000`
- L61 `EXIT_KINDS = ('тейк', 'пол', 'срок', 'рынок', 'рынок…`
- L64 `fence(rec, book)` — Часы, в которые позиция могла быть закрыта раньше правила: (путь, последний допустимый час). Открытая или без…
- L74 `ceiling_recs(recs, book)` — Записи с идеальным выходом внутри забора и пары (было, стало, k*, K).
- L94 `random_recs(recs, book, rng)` — Слепой выход: случайный час внутри того же забора (или свой выход). Возвращает записи и пары (было, стало, k,…
- L112 `pos_stats(hits)` — Что потолок делает с ПОЗИЦИЯМИ (в долях маржи, без кассы).
- L137 `load(log)` — Записи книг как они ЖИВУТ: длинные; короткие с возрастом и охраной; общий счёт — своей короткой стороной (воз…
- L170 `pack_pairs(pairs, longs_by, shorts_by)` — Общий счёт из уже обработанных сторон (метка `book` — у записи).
- L179 `run(seeds, log)`
- L261 `WIN_TITLE = {'all': 'Вся запись', 'half1': 'Первая …`
- L263 `SIDE_TITLE = {'long': 'ДЛИННЫЕ книги', 'short': 'КОР…`
- L267 `_pp(x)`
- L271 `_pts(x)`
- L275 `report(res)`
- L360 `main(argv=None)`

## research/dca_paper/exit_grid.py · 340 строк

Сетка детерминированных выходов для КОРОТКИХ книг (владелец 2026-10-18: «давай замерим сетку» — после потолка…

- L49 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L58 `OUT_MD = os.path.join(R.OUT, 'DCA-exit-grid.md')`
- L59 `OUT_JSON = os.path.join(R.OUT, 'DCA-exit-grid.json…`
- L60 `DEPS = LG.DEPS`
- L61 `SINCE = LG.SINCE`
- L62 `MEM_LIMIT_MB = 3000`
- L63 `WHY = 'выход сетки'`
- L66 `GRID = (('T6', 'срок 6 ч', ('term', 6)), ('T12…` — Сетка — объявлена до прогона; порядок — порядок отчёта.
- L80 `exit_hour(p, last, spec)` — Первый час k ≤ last, в который правило сетки закрывает позицию, — только по пути ДО k включительно. Нет таког…
- L99 `grid_recs(recs, book, spec)` — Записи под правилом сетки и пары (было, стало, k, K) по позициям с забором.
- L114 `run(seeds, log)`
- L190 `mean_final(cells, name, keys, dep=10000)`
- L196 `select(res)` — Правило отбора, объявленное до прогона: победитель по ПЕРВОЙ половине (средний итог $10k трёх коротких книг),…
- L224 `WIN_TITLE = {'all': 'Вся запись', 'half1': 'Первая …`
- L228 `_pp(x)`
- L232 `_pts(x)`
- L236 `report(res)`
- L311 `main(argv=None)`

## research/dca_paper/floor_predict.py · 309 строк

Предсказуем ли пол коротких позиций (владелец 2026-10-18: «давай замер»).

- L58 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L59 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L66 `OUT_MD = os.path.join(R.OUT, 'DCA-floor-predict.…`
- L67 `OUT_JSON = os.path.join(R.OUT, 'DCA-floor-predict.…`
- L68 `HOUR = 3600.0`
- L69 `BOOKS = ('safe_h', 'optimal_h')`
- L70 `HOURS = (1, 2, 4, 8)`
- L71 `BAD = ('пол', 'ликвидация')`
- L72 `CUT_SHARE = 0.1`
- L73 `MEM_LIMIT_MB = 3000`
- L74 `ENTRY_FEATS = ('lev', '-fav', 'beta', 'pre24', 'wave_…`
- L75 `PATH_FEATS = ('-cum', '-min', 'wave', 'excess')`
- L76 `FEAT_TITLE = {'lev': 'плечо', '-fav': 'обещание моде…`
- L83 `auc(scores, labels)` — P(score у пола > score у остальных), ничьи — пополам. Ранговая формула.
- L101 `null_band(scores, labels, perms, rng)`
- L115 `features(recs, mkt, log, book)` — Таблица позиций: метка, исход, путь и признаки. Без пути — мимо.
- L151 `judge(rows, perms, seeds, rng)` — AUC с полосой нуля и правило «закрыть 10 %» против случайных 10 %.
- L190 `run(perms, seeds, log)`
- L229 `_a(x)`
- L233 `_pts(x)`
- L237 `report(res)`
- L285 `main(argv=None)`

## research/dca_paper/fund_check.py · 281 строк

Проверка величины funding: сколько начислений, с каким шагом и почему.

- L37 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L38 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L44 `DEP = 10000.0`
- L45 `TOP = 6`
- L48 `series_health(funding, assets=None)` — Шаг ряда, повторы и разброс ставок — по каждому активу.
- L68 `steps_overview(health)` — Сводка по шагу: сколько активов с каким интервалом начислений.
- L78 `dedup(funding)` — Тот же ряд без повторов по времени (последнее значение).
- L98 `book_funding(rows, funding, to_asset)` — Сумма funding книги на ЭТОМ ряду — тем же ядром, что издержки.
- L113 `explain_top(rows, funding, to_asset, k=TOP)` — Самые дорогие по funding позиции — с каждым начислением отдельно.
- L145 `run(dep=DEP, log=print, short_path=None, ctx=None)`
- L185 `report(s)`
- L250 `publish(name)`
- L255 `main(argv=None)`

## research/dca_paper/fund_probe.py · 238 строк

Сверка нашего ряда funding с ПЛОЩАДКОЙ по тем же символам и окнам.

- L32 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L33 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L40 `CHECK_ART = os.path.join(HERE, 'out', 'DCA-fund-che…`
- L43 `_api()`
- L48 `declared_interval(symbol, api=None)` — Интервал начислений символа по справочнику площадки, минуты.
- L64 `venue_window(symbol, t0, t1, api=None)` — Начисления площадки в окне [t0, t1) — момент и ставка.
- L78 `ours_window(series, t0, t1)` — То же окно из НАШЕГО ряда.
- L89 `_stat(rows)`
- L100 `compare(cases, ctx, api=None, log=print)` — Сверка по каждому случаю: наш ряд против площадки.
- L131 `cases_from_check(path=None, k=3)` — Окна самых дорогих позиций — из отчёта проверки величины.
- L158 `run(log=print, ctx=None, api=None, cases=None)`
- L173 `report(s)`
- L208 `publish(name)`
- L213 `main(argv=None)`

## research/dca_paper/guard_fill.py · 206 строк

Замер: цена выхода охраны рынком — закрытие часа против первой цены после границы.

- L42 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L43 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L53 `ROOT_B1 = RM.ROOT_B1`
- L54 `OUT_JSON = os.path.join(HERE, 'out', 'DCA-guard-fi…`
- L55 `OUT_MD = os.path.join(HERE, 'out', 'DCA-guard-fi…`
- L56 `WINDOW_S = 15 * 60.0`
- L59 `log(msg)`
- L63 `candidates(bars, boundary, window=WINDOW_S)` — (закрытие до границы, открытие первого бара на/после границы).
- L71 `side_sign(side)`
- L75 `filled_share(row)` — Заполненная доля билета по `fills` строки; нет заполнений — 1.0.
- L85 `measure(rows, bars_of=None, log=log, root=ROOT_B1, remote=None)` — rows — строки журнала; bars_of(sym, t0, t1) — бары принтов.
- L149 `_p(x, d=1)`
- L153 `report(res)`
- L185 `main(argv=None)`

## research/dca_paper/guard_forward.py · 166 строк

Охрана рынком ВПЕРЁД: те же решения с охраной и без неё — с дня смены правил.

- L22 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L23 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L38 `ART = 'DCA-guard-forward'`
- L39 `MAIN_DEP = W.MAIN_DEP`
- L40 `BOOK_KEYS = W.BOOK_KEYS`
- L41 `SINCE = R.FAMILY_SINCE.get('h24') or '2026-09-1…`
- L44 `since_ts(day)`
- L48 `forward_cache(cache, since)` — Записи решений с дня `since` (00:00 UTC) — то, чего замер не видел.
- L54 `stats_both(cache, ctx, launch, now=None, dep=MAIN_DEP)` — Касса дважды на одних записях: без охраны (карта пуста) и с ней.
- L69 `run(since=SINCE, log=print, now=None, launch=None, ctx=None, me…`
- L91 `_pp(x, d=1)`
- L95 `_usd(x)`
- L99 `report(s)`
- L146 `publish(name)`
- L152 `main(argv=None)`

## research/dca_paper/guard_sweep.py · 220 строк

Насколько важна охрана рынком: без неё и с другими порогами.

- L29 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L30 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L47 `OUT_MD = os.path.join(R.OUT, 'DCA-guard-sweep.md…`
- L48 `OUT_JSON = os.path.join(R.OUT, 'DCA-guard-sweep.js…`
- L49 `AXIS = (1.0, 1.5, 2.0, 3.0, 4.0, 6.0)`
- L50 `SINCE = '2026-09-13'`
- L51 `DEPS = (1000, 10000)`
- L54 `short_sweep(cache, views, ctx, launch, seeds, log)` — Короткие книги: база без охраны и ось порогов с контролем.
- L67 `pair_sweep(lcache, scache, ctx, launch, since_ts, log)` — Общий счёт: касса по порогам (брутто), короткая сторона под охраной.
- L94 `run(seeds, log)`
- L127 `_pp(x, d=1)`
- L131 `_usd(x)`
- L135 `report(res)`
- L195 `main(argv=None)`

## research/dca_paper/inverse_guard.py · 222 строк

Замер: ОБРАТНАЯ охрана рынком — выход, когда рынок пошёл в сторону позиции (вопрос владельца 2026-10-16: «сде…

- L33 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L34 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L44 `OUT_MD = os.path.join(R.OUT, 'DCA-inverse-guard.…`
- L45 `OUT_JSON = os.path.join(R.OUT, 'DCA-inverse-guard.…`
- L46 `AXIS = LG.AXIS`
- L47 `NULL_AT = (2.0, 4.0)`
- L48 `DIRECT_SHORT = 4.0`
- L49 `SHORTS = ('safe_h', 'optimal_h', 'aggr_h')`
- L50 `WHY_INV = 'рынок за нас'`
- L53 `guard(recs, pct, mkt, book, down, why)` — Записи под охраной (направление `down`) и пары «было → стало».
- L61 `variants(side)` — Объявленные варианты: (имя, прямая, обратная).
- L74 `run(seeds, log)`
- L139 `_title(name)`
- L150 `report(res)`
- L199 `main(argv=None)`

## research/dca_paper/journal_check.py · 60 строк

Перепись журнала книг на сервере (только чтение): куски и их размер, строки по семействам и версиям правил, у…

- L16 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L20 `OUT = os.path.join(HERE, 'out')`
- L23 `main()`

## research/dca_paper/lev_cap_branch.py · 116 строк

Ветвь с потолком плеча (спека 18, ось `lev_cap`; владелец 25.10).

- L18 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L19 `CACHE_DIR = os.path.join(HERE, 'cache')`
- L20 `CHUNK = 12`
- L23 `cache_path(cap, base_path=None)` — Путь кэша потолка; рядом с кэшем коротких, если тот не на своём месте (тесты).
- L29 `cap_sig(cap)`
- L34 `caps_in_use()` — Потолки, у которых есть книги в реестре.
- L40 `read(cap, path=None, log=print)` — {(линейка, имя, момент): запись с потолком} — что уже пересчитано.
- L50 `write(cache, cap, path=None)`
- L57 `over(cache, cap)` — Записи основного кэша, которых потолок касается: плечо выше потолка.
- L62 `ensure(cache, legs, cap, log=print, path=None, replay=None, chu…` — → кэш потолка, досчитанный до основного: пересчитаны все записи с плечом выше потолка, которых нет или которы…
- L99 `apply(recs, capped, cap, rk, log=None)` — Записи сестры на линейке `rk`: запись основной книги с плечом выше потолка заменяется пересчитанной; нет пере…

## research/dca_paper/long_guard.py · 284 строк

Замер: охрана рынком на ДЛИННЫХ книгах (вопрос владельца 2026-10-16).

- L34 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L35 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L43 `OUT_MD = os.path.join(R.OUT, 'DCA-long-guard.md')`
- L44 `OUT_JSON = os.path.join(R.OUT, 'DCA-long-guard.jso…`
- L45 `AXIS = (1.0, 1.5, 2.0, 3.0, 4.0, 6.0)`
- L46 `NULL_AT = (2.0, 4.0)`
- L47 `DEPS = (1000.0, 10000.0)`
- L48 `SINCE = '2026-09-13'`
- L49 `HOUR = 3600.0`
- L50 `WHY = 'рынок'`
- L51 `MEM_LIMIT_MB = 3000`
- L54 `kmax_of(book)`
- L58 `guard_book(recs, pct, mkt, book)` — Записи книги под охраной порога pct (вниз) и сводка срабатываний.
- L70 `cash(by, keys, now)` — Касса длинных книг: {книга: {депозит: stats}} по строкам `build_rows`.
- L84 `open_index(recs, book)` — Часы, в которые позиция открыта и может быть закрыта: {час: [(i, k)]}.
- L99 `null_book(recs, hits, idx, rng)` — Те же часы закрытия, случайные позиции из открытых в этот час.
- L115 `pos_stats(hits)` — Что охрана сделала с ПОЗИЦИЯМИ (в долях маржи, без кассы).
- L127 `window(by, lo=None, hi=None)`
- L132 `run(seeds, log)`
- L192 `_pp(x)`
- L196 `_usd(x)`
- L200 `TITLE = {'off': 'без охраны'}`
- L201 `WIN_TITLE = {'all': 'Вся запись', 'half1': 'Первая …`
- L205 `report(res)`
- L261 `main(argv=None)`

## research/dca_paper/model_branch.py · 110 строк

Книги модели спеки 19 §12 над записями книги: одно место применения.

- L23 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L24 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L25 `GATE = os.path.join(ROOT, 'research', 'ai_gate…`
- L29 `CACHE = os.path.join(HERE, 'cache', 'recs-model…`
- L32 `window(recs, b)` — Записи книги в её окне жизни: с часа рождения, до отставки.
- L39 `apply_skip(recs, key, log=print, rows=None)` — → (записи книги-фильтра, свод: убрано, без решения, why).
- L63 `read_cache(path=None, log=print)` — {(книга, имя, момент): запись} кэша реплея книг ТВХ; подпись — книги.
- L77 `write_cache(cache, path=None)`
- L85 `entry_recs(key, cache=None, log=print)` — → (записи книги ТВХ до возраста и охраны, why).

## research/dca_paper/name_check.py · 242 строк

Соответствуют ли режимы DCA своим именам (вопрос владельца 2026-09-04).

- L35 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L36 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L41 `load_share(rows, deposit, window=None)` — Средняя занятая доля депозита: интеграл маржи по времени / окно.
- L73 `mode_stats(rows, deposit, window=None)` — Риск позиции и загрузка книги по строкам одного режима.
- L102 `collect(path=R.JOURNAL, art=R.ARTIFACT)`
- L133 `_pct(x, d=2)`
- L137 `_lvl(x, d=2)`
- L141 `report(s)`
- L217 `publish(name)`
- L223 `main()`

## research/dca_paper/noncrypto_cut.py · 150 строк

Замер: что станет с длинными книгами Ladder, если отсечь не-крипто (вопрос владельца 2026-10-15, перп на фонд…

- L30 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L31 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L39 `OUT_MD = os.path.join(R.OUT, 'NONCRYPTO-cut.md')`
- L40 `OUT_JSON = os.path.join(R.OUT, 'NONCRYPTO-cut.json…`
- L41 `METRICS = ('final', 'max_dd', 'open_dd_share', 't…`
- L44 `by_ruler_of(cache, keys, keep=None)`
- L54 `cash(cache, keys, keep=None)`
- L65 `pctl(x, xs)`
- L72 `fmt(v, pct=True)`
- L78 `main()`

## research/dca_paper/noncrypto_hold.py · 148 строк

Замер: не-крипто в Ladder со сроком ДОЛЬШЕ 72 ч (вопрос владельца 2026-10-15: «дать им отработать, а не среза…

- L28 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L29 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L41 `OUT_MD = os.path.join(R.OUT, 'NONCRYPTO-hold.md')`
- L42 `OUT_JSON = os.path.join(R.OUT, 'NONCRYPTO-hold.jso…`
- L43 `GRID = (72, 120, 168)`
- L46 `kd(sym, at)`
- L50 `replay(cache, legs, pairs, subset, hold, log)` — Перепроиграть решения `subset` со сроком `hold` и подставить в копию кэша.
- L66 `exits(recs)`
- L74 `main()`

## research/dca_paper/noncrypto_pair.py · 212 строк

Замер: что сделало отсечение не-крипто с ОБЩИМ счётом (Both) и с длинными книгами — по полному набору не-крип…

- L33 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L34 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L44 `OUT_MD = os.path.join(R.OUT, 'NONCRYPTO-pair.md')`
- L45 `OUT_JSON = os.path.join(R.OUT, 'NONCRYPTO-pair.jso…`
- L46 `METRICS = ('final', 'max_dd', 'taken')`
- L49 `key(r)`
- L53 `long_all(cache)` — Длинные решения по книгам — БЕЗ отсечения (`run_pair.long_recs` режет).
- L65 `shorts_ready(shorts, ctx, launch, keys, now)` — Короткая сторона под правилами входа — один раз на все варианты.
- L78 `pair_cash(longs, sready, keys, keep, now)`
- L90 `long_cash(longs, keep, now)`
- L100 `pctl(x, xs)`
- L107 `med(xs)`
- L112 `fmt(v)`
- L116 `main()`

## research/dca_paper/noncrypto_window.py · 154 строк

Замер: не-крипто в Ladder — входить только в торговое окно биржи (предложение владельца 2026-10-15: «если не…

- L31 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L32 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L41 `OUT_MD = os.path.join(R.OUT, 'NONCRYPTO-window.m…`
- L42 `OUT_JSON = os.path.join(R.OUT, 'NONCRYPTO-window.j…`
- L43 `HOLD_H = 72`
- L44 `HK = {'MEITUAN', 'XIAOMI', 'TENCENT', 'POPMA…`
- L46 `KR = {'SAMSUNG', 'SKHY', 'HYUNDAI'}`
- L47 `SESS = {'US': (13 * 60 + 30, 20 * 60), 'HK': (…`
- L50 `market(sym)`
- L61 `in_session(ts, mk)`
- L70 `fits_week(ts, mk)` — Срок кончается до закрытия пятничного окна той же недели.
- L79 `main()`

## research/dca_paper/pair_age.py · 363 строк

Возраст имени как фильтр входа короткой стороны общего счёта.

- L37 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L38 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L49 `DAYS = (0, 3, 7, 14, 30, 60)`
- L52 `BAND_EDGES = (0.0, 3.0, 7.0, 14.0, 30.0, 60.0, float…` — Полосы возраста для разреза «почему»: те же границы, что у порогов, чтобы таблица фильтра и таблица механизма…
- L53 `BAND_NAMES = ('<3 сут', '3–7 сут', '7–14 сут', '14–3…`
- L55 `UNKNOWN = 'возраст неизвестен'`
- L58 `TAIL_EXITS = ('пол', 'ликвидация')` — Исходы, которые и делают хвост короткой стороны (замер `short_why`): пол капитуляции и ликвидация. Тейк и сро…
- L59 `SEEDS = 200`
- L60 `SEED = 20260908`
- L61 `INSTR = IR.PATH`
- L64 `launches(path=None)` — Символ → момент листинга. Читает ЯДРО справочника, своей копии нет.
- L69 `age_days(launch, sym, at)` — Возраст имени на момент решения, сутки. Нет даты — None.
- L74 `band_of(age)` — Полоса возраста. Нет даты листинга — своя полоса, а не «старое».
- L84 `bands(rows, launch)` — Исполненные короткие сделки по возрасту имени — механизм фильтра.
- L130 `pick(shorts, launch, min_days, seed=SEED, n_random=None)` — Решения после фильтра возраста плюс счётчики отказов.
- L158 `run(dep=None, log=print, ctx=None, long_cache=None, short_cache…`
- L233 `_u(x)`
- L237 `_p(x, d=1)`
- L241 `report(s)`
- L326 `publish(name)`
- L331 `main(argv=None)`

## research/dca_paper/pair_gate.py · 407 строк

Два входных фильтра короткой стороны общего счёта — на одной сетке.

- L48 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L49 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L58 `NAMES = ('all', 'only_long', 'not_long', 'rando…`
- L63 `GATES = ('off', 'on', 'random')` — Третье состояние оси — КОНТРОЛЬ РАЗМЕРА гейта: случайное подмножество ровно того размера, что оставляет гейт,…
- L64 `SEED = 20260907`
- L69 `SEEDS = 20` — Контроль размера считается на МНОЖЕСТВЕ зёрен: одна случайная выборка сама по себе шум — на первом прогоне дв…
- L72 `held_intervals(rows, dep)` — Что длинная книга ДЕРЖАЛА: имя → список (вход, выход).
- L90 `in_long(held, sym, at)` — Держала ли длинная книга это имя В МОМЕНТ решения.
- L102 `gate_rate(rec, ctx)` — Ставка площадки на входе и годится ли она шорту.
- L120 `pick(shorts, held, ctx, names='all', gate='off', seed=SEED)` — Короткие решения после обоих фильтров плюс счётчики отказов.
- L161 `cell(longs, shorts, pk, dep, ctx, now=None, log=lambda *a: None…` — Общий счёт на этих решениях: деньги НЕТТО, просадка, состав.
- L191 `run(dep=None, log=print, ctx=None, long_cache=None, short_cache…`
- L281 `_u(x)`
- L285 `_p(x, d=1)`
- L289 `report(s)`
- L373 `publish(name)`
- L378 `main(argv=None)`

## research/dca_paper/path_screen.py · 619 строк

Дорога сделки коротких книг: что происходит ПОСЛЕ входа и можно ли выйти раньше.

- L42 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L43 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L59 `ART = 'DCA-path-screen'`
- L60 `SEEDS = 200`
- L61 `PERMS = 200`
- L62 `MAIN_DEP = 10000`
- L63 `HOUR = 3600.0`
- L64 `K_LIST = (1, 2, 3, 4, 6, 8, 12, 18)`
- L65 `PEAKS = (0.1, 0.25, 0.5)`
- L66 `DEEP = 0.25`
- L67 `BETA_H = 72`
- L68 `BETA_MIN = 48`
- L69 `PROXY = WV.PROXY`
- L70 `MIN_PROXY = WV.MIN_PROXY`
- L71 `BOOK_KEYS = list(S.BOOKS)`
- L73 `AXES = (('loss', 'стоп по убытку: выйти, когда…` — оси выхода: (ключ, название, значения) — объявлены до прогона
- L82 `MKT_FEATURES = (('beta', 'β к волне за 72 ч до входа',…` — признаки связи с рынком на входе — часть C
- L97 `view_of(rec, mkt)` — Одна сделка: путь по отметкам, рынок по часам, связь на входе.
- L128 `_share(flags)`
- L133 `_med(xs)`
- L138 `_q(xs, q)`
- L143 `anatomy(views, k_list=K_LIST, deep=DEEP)` — К часу k среди ещё открытых: где хвост, где остальные, что рынок.
- L176 `peaks(views, thresholds=PEAKS)` — Бывал ли хвост в плюсе: доля с пиком ≥ порога, медиана пика, час выхода.
- L190 `trigger(v, axis, val)` — Час срабатывания оси СТРОГО до фактического выхода, иначе None.
- L221 `exit_at(rec, k, why='правило выхода')` — Та же запись, закрытая на отметке часа k — библиотекой волны.
- L226 `apply_axis(cache, views, axis, val)` — Кэш с выходами по оси и {ключ: час} изменённых сделок.
- L239 `deltas(cache, views, changed)` — Сумма приращений pnl (долей маржи) и состав изменённых сделок.
- L253 `open_index(views)` — {линейка: {k: [ключи сделок, открытых после часа k]}} — для контроля.
- L264 `control_exits(cache, views, changed, ctx, launch, seeds=SEEDS, …` — Случайные выходы ТОГО ЖЕ числа сделок в ТЕ ЖЕ часы среди открытых.
- L313 `run_axes(cache, views, ctx, launch, seeds=SEEDS, dep=MAIN_DEP, …`
- L347 `market_screen(views, perms=PERMS, features=MKT_FEATURES)` — Часть C: признаки связи с рынком на входе тем же разрывом квинтилей.
- L376 `run(seeds=SEEDS, perms=PERMS, log=print, summary_dir=None, mem_…`
- L433 `_p(x, d=1)`
- L437 `_pp(x, d=1)`
- L441 `_f(x, d=2)`
- L445 `_anatomy_table(rows, deep)`
- L465 `_peaks_table(pk, thresholds)`
- L480 `_i(x)`
- L484 `_axes_tables(s)`
- L524 `report(s)`
- L598 `publish(name)`
- L604 `main(argv=None)`

## research/dca_paper/peek_cell.py · 138 строк

Заглянуть в одну ячейку книг на сервере (только чтение): хвосты логов прогонов, запись имени в кэше коротких,…

- L15 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L19 `ts(t)`
- L26 `tail(path, n, grep=None)`
- L37 `main()`

## research/dca_paper/peek_open_dd.py · 43 строк

Почасовой ряд открытых у ячейки (20.10): из чего сложена «просадка открытых». Владелец: у «AI judge · both» $…

- L13 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L18 `main(argv)`

## research/dca_paper/pick_rule.py · 340 строк

Правило выбора позиций при полной кассе: кто получает место, когда кандидатов больше, чем денег.

- L42 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L43 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L60 `ART = 'DCA-pick-rule'`
- L61 `MAIN_DEP = 10000`
- L62 `BOOK_KEYS = list(S.BOOKS)`
- L63 `SEEDS = 200`
- L64 `JUDGE_BOOKS = ('optimal_h', 'aggr_h')`
- L65 `BEAT_MAX = 0.05`
- L68 `fund_key(r, ctx)` — Ставка funding на входе: выгоднее шорту (больше) — первым; нет ряда — в конец очереди, а не в начало.
- L79 `RULES = {'fwd': lambda r, ctx: -float(r.get('fw…`
- L87 `TITLES = {'fwd': 'как сейчас: больший прогноз пе…`
- L95 `rec_key(r)`
- L100 `with_queue(key_fn)` — Подменить ключ очереди ядра на время счёта и вернуть обратно.
- L113 `random_key(packed, seed)` — Случайный, но воспроизводимый ключ на запись: одно зерно — один порядок.
- L121 `candidates_by_second(recs, book)` — Кандидаты книги по секундам решения — после гейта плеча.
- L134 `contested(recs, rows, book)` — Мера спора: секунды, где кандидатов больше взятых; доля взятых в них.
- L150 `taken_edge(rows)` — Эдж взятых в цене, равный вес: нетто $ на нотионал, б.п.
- L163 `cell_rows(packed, ctx, launch, now=None, dep=MAIN_DEP)` — Строки кассы по книгам (нетто) — тем же порядком, что `cell_stats`.
- L176 `run(log=print, now=None, launch=None, ctx=None, mem_limit=None,…`
- L233 `_median(xs)`
- L238 `verdict(beat_rule)` — Рычаг — случайный порядок не хуже правила ≤ 5 % зёрен по обеим величинам у ОБЕИХ судимых книг; иначе — словам…
- L258 `_p(x, d=1)` — ---------------------------------------------------------------- отчёт
- L262 `_f(x, d=2)`
- L266 `_b(x, d=1)`
- L270 `_n(x)`
- L274 `_share(x)`
- L278 `_title(bk)`
- L282 `report(s)`
- L320 `publish(name)`
- L326 `main(argv=None)`

## research/dca_paper/probe_exit.py · 168 строк

Разбор одного выхода: где стояла цена по записи и что видит график.

- L27 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L28 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L39 `MIN = 60.0`
- L42 `ts(t)`
- L46 `hour_ts(s)`
- L51 `rows_for(path, sym, at)`
- L57 `candidates(bars, boundary)` — Три цены на границе часа из списка баров [t, o, h, l, c, v].
- L67 `main(argv=None)`

## research/dca_paper/probe_live_hour.py · 51 строк

Зонд 10.10: что бумажная короткая книга сделала с решениями последних часов, которые живой исполнитель Ladder…

- L16 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L20 `T = lambda t: time.strftime('%m-%d %H:%M', …`
- L23 `main(argv=None)`

## research/dca_paper/probe_live_hour2.py · 66 строк

Зонд 10.10 (второй): почему общий счёт `pair_aggr` не взял короткие решения 20:00 UTC (STRK, RLC, APR), котор…

- L17 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L24 `T = lambda t: time.strftime('%m-%d %H:%M', …`
- L27 `main(argv=None)`

## research/dca_paper/probe_live_hour3.py · 105 строк

Зонд 10.10 (третий): касса общего счёта `pair_aggr` 100 $ в моменты решений, которые взял живой исполнитель и…

- L19 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L26 `T = lambda t: time.strftime('%m-%d %H:%M', …`
- L29 `main(argv=None)`

## research/dca_paper/pump_brake.py · 278 строк

Тормоз книги по рынку (владелец 25.10, пункт 3): доля отыгравшихся вчерашних пампов по ВСЕЙ кросс-секции как…

- L30 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L31 `ROOT = os.path.abspath(os.path.join(HERE, '..'…`
- L43 `OUT = os.path.join(HERE, 'out')`
- L44 `REPORT = os.path.join(OUT, 'PUMP-brake.md')`
- L45 `LATEST = os.path.join(OUT, 'pump_brake.json')`
- L46 `BOOKS = ['safe_h', 'optimal_h', 'aggr_h']`
- L47 `DEP = 10000.0`
- L48 `PUMP = 0.2`
- L49 `MIN_PUMPS = 5`
- L50 `THRESH = 0.5`
- L51 `PERM = 200`
- L52 `SEEDS = 20`
- L53 `DAY = 86400.0`
- L56 `universe(root)`
- L63 `reversal_share(mkt, syms, day_ts, pump=PUMP, min_pumps=MIN_PUMP…` — → (доля отыгравшихся, число пампов, медиана хода пампов за вчера).
- L79 `series(root, d_from, d_to, log=print)` — Доля по дням [d_from, d_to] (строки ГГГГ-ММ-ДД).
- L94 `bucket(v)`
- L100 `book_days(rows)`
- L111 `by_bucket(per_day, ser, scope_days)`
- L141 `whatif(recs, bk, ser, ctx, now, mid, fwd_ts)` — Касса без шортов, вошедших в дни тормоза; нуль — без шортов в случайных днях того же числа (из измеренных дне…
- L167 `run(books, root=None, log=print, now=None)`
- L210 `usd(x)`
- L214 `report(r)`
- L253 `main(argv=None)`

## research/dca_paper/regime_probe.py · 248 строк

Зонд режима у коротких книг (вопрос владельца 25.10): как ловить трендовые падения и мало терять на неделях п…

- L31 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L32 `ROOT = os.path.abspath(os.path.join(HERE, '..'…`
- L42 `OUT = os.path.join(HERE, 'out')`
- L43 `REPORT = os.path.join(OUT, 'REGIME-probe.md')`
- L44 `LATEST = os.path.join(OUT, 'regime_probe.json')`
- L45 `BOOKS = ['safe_h', 'optimal_h', 'aggr_h']`
- L46 `DEP = 10000.0`
- L47 `GAP_H = 48.0`
- L48 `LOOK_H = 48.0`
- L49 `MIN_EXITS = 5`
- L50 `BUCKETS = [('<10 %', 0.0, 0.1), ('10–25 %', 0.1, …`
- L51 `SEEDS = 20`
- L52 `TRIG = W.TRIGGER_EXITS`
- L55 `day_of(ts)`
- L59 `shorts_rows(bk, cache, launch, now, ctx)`
- L69 `agg(rows)`
- L78 `split_windows(rows, mid, fwd_ts)`
- L84 `reentries(rows, mid, fwd_ts)` — Повторные входы после СВОЕГО пола в имени, по месту входа относительно цены пола и цены входа прежней позиции.
- L101 `regime(rows, mid, fwd_ts)` — Дни по доле полов среди выходов за прошлые 48 ч → результат дня.
- L154 `run(books, log=print, now=None)`
- L180 `usd(x)`
- L184 `share(x)`
- L188 `report(r)`
- L222 `main(argv=None)`

## research/dca_paper/repeat_add.py · 486 строк

Долив по повторному выбору листа у длинных книг (владелец 03.11: «давай затестим, если усредняться не просто…

- L54 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L55 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L66 `OUT = os.path.join(HERE, 'out')`
- L67 `CACHE_DIR = os.path.join(HERE, 'cache', 'repeat')`
- L68 `REPORT = os.path.join(OUT, 'DCA-repeat-add.md')`
- L69 `LATEST = os.path.join(OUT, 'repeat_add.json')`
- L70 `BOOKS = ['safe', 'optimal', 'aggr']`
- L71 `CONDS = ('any', 'down', 'deep')`
- L72 `ADD_W = 0.25`
- L73 `CAPITAL = 1.0 + ADD_W`
- L74 `RND_K = 3`
- L75 `NULL_SEEDS = 20`
- L76 `CELLS = ['book', 'idle'] + [f'rep_{c}' for c in…`
- L77 `MAIN_CELLS = ['book', 'idle', 'rep_any', 'rep_down',…`
- L78 `CHUNK = 12`
- L79 `MEM_LIMIT_MB = 2400`
- L80 `HOUR = 3600`
- L81 `CELL_RU = {'book': 'книга', 'idle': 'резерв лежит…`
- L88 `idle_rec(base)` — Запись книги на маржe 1.25 T с лежащим резервом: деньги те же, доля меньше.
- L95 `bar_at(hold, t)` — Первый бар с меткой ≥ t (так исполняет долив ядро) → (индекс, бар) или None.
- L103 `avg_before(base, t_bar, entry_px)` — Средняя цена входа по заполнениям книги ДО бара долива: до долива путь позиции тот же, что у книги, и её запо…
- L114 `condition_ok(cond, base, pl, hold, t_add)` — Ценовое условие ячейки на баре долива. → (True/False, бар долива или None).
- L134 `simulate_add(g, pl, look, t_add)`
- L146 `repeats_of(g, same_sym_legs, exit_ts)` — Повторные выборы того же имени строго между входом и выходом книги, по времени.
- L152 `random_hours(g, exit_ts, k=RND_K)` — `k` случайных часов жизни позиции [вход + 1 ч, выход книги), зерно — от имени и входа.
- L161 `leg_cells(g, bars, ts, look, lev_look, rule, param, same_sym_le…` — Все ячейки одной ноги одной линейки → {ячейка: запись}; у `rnd_*` — только когда условие в случайный час выпо…
- L191 `cache_path(cell)`
- L195 `cell_sig(cell)`
- L199 `read_caches(log=print)`
- L209 `write_caches(caches)`
- L215 `book_base(log=print)` — Записи книги из кэша замера резервного рунга (то же ядро, закрытые — окончательны): ноги с готовой закрытой з…
- L224 `replay(legs, pairs, caches, src, log=print, chunk=CHUNK, limit=…`
- L284 `events(caches, pr, cell)`
- L305 `null_rows_stats(caches, pr, cond, bk, dep, ctx, now, n_adds, fw…` — Нуль: столько же доливов в случайные часы у случайных позиций того же условия; касса на каждом зерне → распре…
- L334 `null_summary(z, usd, fwd_usd)`
- L347 `measure(caches, books, deps, log=print, now=None)`
- L397 `pct(x)`
- L401 `report(r)`
- L439 `run(books, deps, log=print, limit=None, now=None, src=None, leg…`
- L457 `main(argv=None)`

## research/dca_paper/repeat_entry.py · 449 строк

Пропустить первый вход: насколько «ювелирны» второй, третий, четвёртый выбор имени моделью — и что это даёт к…

- L59 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L60 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L78 `ART = 'DCA-repeat-entry'`
- L79 `MAIN_DEP = 10000`
- L80 `SEEDS = 200`
- L81 `BEAT_MAX = 0.05`
- L82 `K_BANDS = ('1', '2', '3', '4', '5+')`
- L83 `CELLS = (('k1', 'как сейчас: первый выбор имени…`
- L88 `SIDES = {'short': {'title': 'короткие сделки — …` — Стороны — семейства книг. Ключи книг, судимые книги, кэш и упаковка — из реестров прогонов, не своей копией.
- L98 `SIDE_ORDER = ('short', 'long')`
- L100 `BOOK_KEYS = SIDES['short']['keys']` — Прежние имена — для совместимости с проверками первой версии.
- L101 `JUDGE_BOOKS = SIDES['short']['judge']`
- L104 `band_of(k)`
- L108 `filled_of(r)` — Заполненный нотионал долей маржи — из заполнений, как у ядра: `filled_notional` = Σ долей × плечо (капитал 1).
- L118 `net_of(r)` — Нетто записи долей маржи: записанное ядром `pnl_net`, а без него — та же формула ядра из заполнений (`run_d10…
- L131 `net_check(recs, tol=1e-06)` — Сверка формулы нетто с ядром: у записей с `filled` И `fills` заполненный нотионал из заполнений обязан совпас…
- L149 `label(recs)` — Записи книги с номером входа `k` по имени (см. модуль).
- L187 `by_k(labeled, book)` — Статистика записей по номеру входа — тем же `trade_stats`, что у потолка плеча.
- L198 `subset(packed, pred)` — Записи книг, чей номер входа проходит `pred` — состав для кассы.
- L206 `random_subsets(packed, sizes, ctx, launch, keys, seeds=SEEDS, d…` — Случайные подмножества записей ТОГО ЖЕ размера на книгу — нуль фильтра.
- L228 `cash_cell(sub, ctx, launch, keys, dep=MAIN_DEP, now=None)`
- L233 `ratio_of(c)`
- L238 `verdict(cells, beat, judge=JUDGE_BOOKS)` — Из чисел: «пропустить первый» против книги как сейчас и против случайных.
- L259 `run_side(side, log=print, now=None, launch=None, ctx=None, dep=…` — Одна сторона: записи по k, касса по ячейкам, случайные того же размера, вердикт.
- L306 `run(log=print, now=None, launch=None, ctx=None, mem_limit=None,…`
- L327 `_median(xs)`
- L333 `_p(x, d=1)` — ---------------------------------------------------------------- отчёт
- L337 `_pp(x)`
- L341 `_f(x, d=2)`
- L345 `_bp(x)`
- L349 `_n(x)`
- L353 `_title(bk)`
- L358 `_side_name(side)`
- L362 `report_side(side, sd, s)`
- L407 `report(s)`
- L427 `publish(name)`
- L433 `main(argv=None)`

## research/dca_paper/reserve_rung.py · 514 строк

Резервный рунг ниже плановой лестницы у длинных книг (спека 14 §Р1).

- L68 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L69 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L80 `OUT = os.path.join(HERE, 'out')`
- L81 `CACHE_DIR = os.path.join(HERE, 'cache', 'reserve')`
- L82 `REPORT = os.path.join(OUT, 'DCA-reserve-rung.md')`
- L83 `LATEST = os.path.join(OUT, 'reserve_rung.json')`
- L84 `BOOKS = ['safe', 'optimal', 'aggr']`
- L85 `DEPTHS = {'s1': ('sigma', 1.0), 's2': ('sigma', …`
- L86 `RESERVE_W = 0.25`
- L87 `CAPITAL_RES = 1.0 + RESERVE_W`
- L88 `CELLS = ['book'] + [f'{v}:{d}' for d in DEPTHS …`
- L89 `CHUNK = 12`
- L90 `MEM_LIMIT_MB = 2400`
- L91 `HOUR = 3600`
- L92 `CELL_RU = {'book': 'книга', 'ticket': 'билет ×1.2…`
- L101 `reserve_px(pl, depth)` — Цена резервного рунга; None — меры нет (σ) или рунг ушёл в ноль.
- L117 `cell_geometry(pl, depth, rule, param, look, lev_look)` — Лестница с резервом и забор на ней. None — ячейка не применима (нет σ, рунг в нуле, забор отказал пятирунгово…
- L132 `record(g, pl, r, lev, capital)` — Запись позиции в формате `run_d6.one_position` (та же раздача кассы читает её), плюс маржа в билетах и цена р…
- L150 `leg_cells(g, bars, ts, look, lev_look, rule, param, cells=CELLS)` — Все ячейки одной ноги одной линейки → {ячейка: запись} или None. `why` в записи `book` — почему резерв не при…
- L195 `cache_path(cell)`
- L199 `cell_sig(cell)`
- L203 `read_caches(log=print)`
- L213 `write_caches(caches)`
- L219 `pairs_of(books)`
- L228 `replay(legs, pairs, caches, src, log=print, chunk=CHUNK, limit=…` — Досчёт всех ячеек по именам, кэш на диск после каждого куска. Пересчитываются решения, которых нет или которы…
- L305 `_finish_states(caches, src, data_end=None)`
- L318 `stats(rows, bk, dep, ctx, since=None, until=None)`
- L332 `events(caches, pr, cell)` — Позиции, где резерв заполнился: результат на T против книги (те же позиции), добитые резервом раньше своего в…
- L362 `measure(caches, books, deps, log=print, now=None)`
- L399 `rows_for(recs, bk, now)` — Раздача кассы книги, где маржа записи = билет × `capital_t` (1 T у книги и усечённых лестниц, 1.25 T у позици…
- L422 `pct(x)`
- L426 `report(r)`
- L467 `run(books, deps, log=print, limit=None, now=None, src=None, leg…`
- L485 `main(argv=None)`

## research/dca_paper/rules.py · 2356 строк

Правила бумажных DCA-книг: три депозита, одни правила.

- L26 `RULES = 7`
- L44 `RULES_SINCE = 1791668928.8` — Момент (UTC), с которого действует ЭТА версия правил. Нужен потому, что смена правила гонит полный пересчёт и…
- L47 `is_current(row)` — Строка журнала ТЕКУЩЕЙ версии правил — книга есть она; прежние версии писаны другим правилом и в счёт не вход…
- L81 `current_sig()` — Подпись отбора `is_current` для кеша разобранных кусков на диске: версия правил, версии семейств и сам файл п…
- L105 `DEP_PAGE = 1000.0` — --- депозиты (решение владельца) --------------------------------------- $100 добавлен 2026-10-04 (вопрос вла…
- L106 `DEP_MAIN = 10000.0`
- L107 `DEP_BIG = 100000.0`
- L108 `DEPOSITS = [100.0, DEP_PAGE, DEP_MAIN, DEP_BIG]`
- L122 `MIN_NOTIONAL = 5.0` — --- размер билета ВЫВЕДЕН из пола биржи, а не назначен ------------------ Минимальный ордер площадки ровно $5…
- L123 `RUNG_SHARE = 0.25`
- L124 `HEADROOM = 1.25`
- L125 `TICKET_MIN = MIN_NOTIONAL / RUNG_SHARE * HEADROOM`
- L153 `PEAK_SEEN = 457` — --- потолок билета: столько, чтобы хватило на ВСЕ места ---------------- Пол задаёт биржа, потолок — сама кни…
- L154 `PEAK_MARGIN = 1.5`
- L155 `PEAKS = {'safe': 457, 'optimal': 457, 'aggr': 2…`
- L156 `TICKET = TICKET_MIN`
- L159 `MIN_EDGE_BP = 33.0` — --- гейты входа: те же, которыми входит живая ситуационная книга -------
- L160 `MIN_RR = 2.0`
- L165 `SIDE = 'long'` — Сторона книги стала осью реестра (`RULERS[...]["side"]`, решение владельца 2026-09-05: зеркальные короткие кн…
- L168 `SURVIVE_MULT = 2.0` — --- ограда и выход: база D3/D4 (забор 2.0, пол капитуляции 0.10) -------
- L169 `FLOOR_FRAC = 0.1`
- L170 `N_RUNGS = 4`
- L171 `HOLD_H = 72`
- L199 `TAKE_ANCHOR = 'avg'` — --- тейк позиции (решение владельца 2026-09-05, замер D8) -------------- Было: `вход · (1 + mfe)` — НЕПОДВИЖН…
- L200 `TAKE_MULT = 2.0`
- L203 `take_rule(fav_bp, side='long')` — Правило тейка позиции: якорь и доля цены. None — цели нет.
- L246 `SIGMA_MULT = 6.0` — --- две линейки плеча (решение владельца 2026-09-04) -------------------- Плечо не настройка агрессивности: о…
- L261 `AGGR_MIN_LEV = MIN_NOTIONAL / RUNG_SHARE / 5.0` — --- порог третьего режима (решение владельца 2026-09-04) -------------- «Агрессивный» режим есть та же линейк…
- L268 `MODE_EN = {'safe': 'Sigma', 'optimal': 'Depth', '…` — Имена режимов для людей (решение владельца 2026-10-14): «безопасная / оптимальная / агрессивная» обещают резу…
- L269 `MODE_EN_PLAIN = {'safe': 'leverage from the name’s vola…`
- L274 `mode_of(key)` — Режим по ключу книги: без приставки общего счёта, хвоста короткой и суффикса ветви правил (`_g<порог>` или `_…
- L288 `title_en(key)` — Английское имя режима книги; неизвестный ключ — как есть. У ветви судьи спеки 19 — имя её корня в дереве («AI…
- L298 `RULERS = {'safe': {'rule': 'sigma', 'param': SIG…`
- L378 `_SHORT_NOTE = 'Зеркало длинной книги той же линейки: …` — --- зеркальные КОРОТКИЕ книги (решение владельца 2026-09-05) ----------- «Такая же логика, только шорт»: те ж…
- L426 `_H24_NOTE = 'Короткая книга на сигнале `h24` (24 ч,…` — --- короткие книги на сигнале `h24` (решение владельца 2026-09-07) ----- «Давай делать рядом три варианта шор…
- L455 `RULER_ORDER_ALL = ['safe', 'optimal', 'aggr', 'safe_s', '…` — Полный исторический порядок книг ситуационного листа. Он НЕ сокращается никогда: журнал и отчёты обязаны чита…
- L460 `H24_ORDER = ['safe_h', 'optimal_h', 'aggr_h']` — Семейство `h24` идёт СВОИМ порядком и своим прогоном: его книги считает `run_short.py` по другому листу, и по…
- L464 `H24_HOLD_H = 24`
- L479 `PAIR_PARTS = {'pair_safe': ('safe', 'safe_h'), 'pair…` — --- общий счёт: длинная книга и короткая на ОДНОМ депозите ------------- Требование владельца 2026-09-07: «дл…
- L482 `PAIR_ORDER = list(PAIR_PARTS)`
- L511 `PAIR_SHORT_GATE = {'pair_safe': False, 'pair_optimal': Fa…` — Гейт по ставке funding на входе КОРОТКОЙ стороны общего счёта — решение владельца 2026-09-08, объявлено ДО пр…
- L515 `short_gate_on(pair_key)` — Стоит ли гейт по ставке на короткой стороне этого общего счёта.
- L518 `_PAIR_NOTE = 'Общий счёт: длинная книга режима и кор…`
- L564 `SHORT_SHARE = {'pair_safe': 0.5, 'pair_optimal': 0.25…` — Доля билета СТОРОНЫ в общем счёте — решение владельца 2026-09-07, объявленное ДО прогона по этому правилу. Ос…
- L574 `SHARE_SINCE = {'pair_safe': '2026-10-03', 'safe_h': '…` — День, с которого доля билета у книги такая: печатается на вкладке рядом с долей, чтобы читатель знал, какое п…
- L575 `SHARE_SINCE_DEFAULT = '2026-09-07'`
- L598 `MIN_AGE_DAYS = {'pair_safe': 7.0, 'pair_optimal': 7.0,…` — ВОЗРАСТ ИМЕНИ на входе короткой стороны — решение владельца 2026-09-08 («объявляй»), объявленное ДО следующег…
- L606 `min_age_days(pair_key)` — Порог возраста имени для короткой стороны. Ноль — фильтра нет.
- L632 `FLOOR_FRAC_BY_BOOK = {'safe_h': 0.1, 'optimal_h': 0.5, 'aggr…` — Правила СТОРОНЫ говорятся на самой странице книги: объяснение, живущее в отчёте, соседнюю страницу не защищае…
- L635 `floor_frac_of(key, default=None)` — Доля пола капитуляции у книги. Нет своей — умолчание ядра.
- L665 `WAVE_GUARD_PCT = {'safe_h': 4.0, 'optimal_h': 4.0, 'aggr…` — ОХРАНА РЫНКОМ — правило выхода коротких книг h24 и короткой стороны общего счёта (решение владельца 2026-09-1…
- L666 `GUARD_EXIT = 'рынок'`
- L669 `wave_guard_of(key)` — Порог охраны рынком у книги (у общего счёта — у её короткой стороны), в процентах волны. Нет порога — охраны…
- L688 `WAVE_INV_GUARD_PCT = {}` — ОБРАТНАЯ охрана рынком (решение владельца 2026-10-16, ветвь «4+2»): короткая позиция закрывается по закрытию…
- L689 `INV_GUARD_EXIT = 'рынок за нас'`
- L693 `JUDGE_EXIT = 'судья'` — Выходы веток судьи спеки 19 (§5a): закрытие по слову сторожа позиции и по объявлению площадки о делистинге. О…
- L694 `RULE_EXIT = 'смена'`
- L695 `DELIST_EXIT = 'делистинг'`
- L698 `inv_guard_of(key)` — Порог обратной охраны у книги (у общего счёта — у короткой стороны), в процентах падения волны. Нет порога —…
- L717 `BRANCH_AXES = {'guard': {'values': (0.0, 2.0, 4.0, 6.…` — --- ВЕТВИ ПРАВИЛ (спека 18, решение владельца 2026-10-16) --------------- Дерево книг: режим → сторона → ветв…
- L724 `BRANCH_SINCE = {0.0: '2026-10-16', 2.0: '2026-10-15', …` — День рождения ветви: до него пересчёт, с него запись вперёд. Ветвь 2 % НАСЛЕДУЕТ запись основной книги под пр…
- L725 `BRANCHES = {}`
- L726 `RULER_SINCE = {}`
- L731 `BRANCH_INHERIT = {'h24': {'from_version': 5, 'to': 2.0},…` — Наследование записи: строки версии `from_version` основных книг семейства переносятся в ветвь `to` (`run_pape…
- L735 `branch_key(base, value, inv=None)` — Ключ ветви: `safe_h` + 2 % → `safe_h_g2`; 0 — `_g0`; с обратной охраной 2 % — `safe_h_g4i2`.
- L742 `branch_title(value, en=False, inv=None)`
- L752 `_branch_meta(base, value, default, inv=None)`
- L762 `_AX = BRANCH_AXES['guard']`
- L810 `INV_BRANCHES = {'h24': ((4.0, 2.0, '2026-10-17'),)}` — Ветви с обратной охраной (владелец 16.10: «давай сделаем новую ветку 4+2»): только отдельные короткие книги —…
- L839 `LEV_CAP_BRANCHES = {'aggr_h_c10': {'base': 'aggr_h', 'lev_…` — Ветвь с потолком плеча (владелец 25.10, «давай все 4 пункта» по итогам what-if: у Gated потолок 10× выиграл н…
- L842 `lev_cap_key(base, cap)` — Ключ ветви потолка: `aggr_h` + 10× → `aggr_h_c10`.
- L847 `lev_cap_of(key)` — Потолок плеча книги; у книги без потолка — None.
- L885 `CROWD_BRANCHES = {k + '_cr47': {'base': k, 'max_long': 0…` — Ветвь с гейтом толпы (владелец 25.10, «толпа как гейт уже заведены книги?» после замера `research/ai_gate/cro…
- L889 `crowd_key(base, max_long)` — Ключ ветви толпы: `optimal_h` + 0.474 → `optimal_h_cr47` (порог в сотых).
- L894 `crowd_cap_of(key)` — Порог гейта толпы книги (доля длинных, не выше которой вход не берётся); нет — None.
- L934 `AI_BRANCHES = {'optimal_ai': 'optimal', 'optimal_h_ai…` — Ветвь судьи спеки 19 (владелец 18.10: «можно завести новую ветку под это»): записи основной книги Depth, к ко…
- L938 `AI_ROOT = 'ai'` — В дереве судья — ОТДЕЛЬНЫЙ корень (владелец 18.10: «эту ветку нужно завести в корне отдельно, а также сделать…
- L939 `AI_ROOT_EN = 'AI judge'`
- L940 `AI_SINCE = '2026-10-19'`
- L948 `AI_START_TS = 1792368000.0` — Старт С НУЛЯ (владелец 18.10: «бэктест по этим стратегиям не нужно выводить, он не правильный по сути»): судь…
- L949 `AI_TITLE = {'ru': 'вход и сторож', 'en': 'entry + …`
- L985 `is_ai(key)` — Ветвь ли судьи спеки 19.
- L997 `MODEL_REGISTRY = os.path.join(os.path.dirname(os.path.di…` — Книги, которые заводит модель (спека 19 §12, решение владельца 21.10): основная книга Depth Short + правило м…
- L999 `MODEL_BASE = 'optimal_h'`
- L1000 `MODEL_ROOT = 'lab'`
- L1001 `MODEL_ROOT_EN = 'AI lab'`
- L1002 `MODEL_KEY_RE = re.compile('_m\\d+$')`
- L1003 `MODEL_BOOKS = {}`
- L1004 `START_TS = {k: AI_START_TS for k in AI_BRANCHES}`
- L1007 `model_rule_text(b)` — Правило модельной книги словами кода: условия и окно.
- L1034 `_register_model_books(path=None)`
- L1095 `MODEL_RETIRED = {}`
- L1099 `is_model(key)` — Книга ли это, заведённая моделью (§12).
- L1104 `base_of(key)` — Основная книга ветви; у книги без ветви — она сама.
- L1109 `is_branch(key)` — Сестра ли это (ветвь не по умолчанию).
- L1214 `FAMILY_RULES = {'pair': 15, 'h24': 7, 'sit': 5}` — Версия правил СЕМЕЙСТВА. Общая версия `RULES` тут не годится: её смена обнулила бы запись длинных и коротких…
- L1216 `REPEAT_ADD_W = 0.25` — --- долив по повтору (длинные книги семейства sit, спека 14 §18) ------
- L1217 `REPEAT_ADD_COND = 'down'`
- L1220 `capital_t_of(row)` — Маржа записи в билетах: 1.25 у позиций с резервом на долив, 1 у прежних записей и коротких книг. Одно место д…
- L1232 `FAMILY_SINCE = {'pair': '2026-11-04', 'h24': '2026-10-…` — ДЕНЬ смены правил семейства. Смена версии обнуляет «записанное вперёд»: решения, писанные другими правилами,…
- L1235 `family_since(key)` — С какого дня у книги идёт запись вперёд: свой день у ветви (`RULER_SINCE`), иначе день семейства. Нет — None.
- L1241 `root_of(key)` — Корень книги в дереве: режим плеча, у ветви судьи — свой корень `ai`.
- L1248 `address_of(key)` — Адрес книги в дереве (спека 18 §2): корень, режим, сторона, ветвь, ключ.
- L1260 `tree(only=None)` — Дерево книг для каталога: режим → сторона → ветви с ключами книг. Готовое на сервере, чтобы читатель не собир…
- L1286 `family_rules(key)` — Версия правил семейства книги. Нет версии — нет и поля в строке.
- L1291 `pair_share_mult(pair_key, book_key)` — Во сколько раз билет СТОРОНЫ меньше её собственного в общем счёте.
- L1302 `ticket_in(pair_key, book_key, deposit)` — Билет стороны в общем счёте: свой билет × доля, но НЕ НИЖЕ пола.
- L1315 `share_in(pair_key, book_key, deposit)` — Доля счёта на позицию стороны в общем счёте.
- L1320 `parts_of(key)` — Из каких книг собран общий счёт. Обычная книга — источник один.
- L1333 `RETIRED_AT = {'safe_s': '2026-09-07', 'optimal_s': '…` — --- снятые книги (решение владельца 2026-09-07) ------------------------ Зеркала `*_s` на ситуационном листе…
- L1350 `ARCHIVED_1228 = '2026-12-28'` — --- архив 2026-12-28 (решение владельца) -------------------------------- «Всё, что без потенциала, остановим…
- L1351 `ARCHIVE_1228_KEYS = ('safe', 'optimal', 'aggr', 'optimal_ai…`
- L1368 `retired(key)` — Снята ли книга. Дата снятия — в `RETIRED_AT`, одним местом.
- L1377 `RULER_ORDER = [k for k in RULER_ORDER_ALL if not reti…` — Действующий порядок: снятая книга выпадает отсюда, и ВСЕ читатели — прогон, свод, отчёт, страница — перестают…
- L1383 `H24_ORDER_ALL = list(H24_ORDER)` — То же у семейств `h24` и общего счёта: полный исторический порядок остаётся в `*_ALL` (им читают журнал и отч…
- L1384 `PAIR_ORDER_ALL = list(PAIR_ORDER)`
- L1389 `family_of(key)` — Семейство книги: `sit` — по листу ситуационной, `h24` — по `h24`.
- L1394 `order_of(family='sit', with_retired=False)` — Порядок книг семейства — один список на всех читателей.
- L1406 `family_archived(family)` — День, которым семейство снято ЦЕЛИКОМ (живых книг нет), или None.
- L1420 `hold_of(key)` — Срок удержания книги, ч. Не объявлен — общий срок книг.
- L1425 `DEFAULT_RULER = 'optimal'` — Запись БЕЗ поля `ruler` писана этой линейкой: до 2026-09-04 книга была одна и считалась глубиной. Умолчание д…
- L1428 `ruler_of(row)` — Линейка строки журнала; у строк прежнего образца поля нет.
- L1434 `notional_of(row)` — Нотионал позиции = маржа × плечо; None, если чего-то из двух нет.
- L1450 `avg_walk(fills, entry=None, notional=None, take_frac=None, side…` — Плавающая ТВХ: средняя цена входа ПОСЛЕ каждого рунга.
- L1545 `open_stats(positions)` — ХУДШАЯ из открытых позиций — та, что просела глубже всех СЕЙЧАС.
- L1572 `ruler_title(key)`
- L1576 `side_of(key)` — Сторона книги. Ключ без поля — длинная: до 2026-09-05 других нет.
- L1587 `row_side(row, ruler=None)` — Сторона ЗАПИСИ позиции — одно правило на всех читателей.
- L1607 `min_lev_of(key)` — Порог входа по плечу у режима; НЕТ поля — гейта нет вовсе.
- L1625 `ONE_PER_NAME = True` — --- биржевое правило, которое реплей D-серии НЕ соблюдал --------------- На одном счёте в одностороннем режим…
- L1634 `AHEAD_H = HOLD_H + 48` — --- «записано вперёд» --------------------------------------------------- Решение считается записанным ВПЕРЁД…
- L1636 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L1637 `OUT = os.path.join(HERE, 'out')`
- L1638 `JOURNAL = os.path.join(OUT, 'journal.jsonl')`
- L1643 `JOURNAL_CACHE = os.path.join(OUT, 'journal_cache')` — Разобранные куски журналов на диске (`read_journal(disk=…)`, 15.10): pickle на кусок с подписью (mtime, разме…
- L1644 `ARTIFACT = os.path.join(OUT, 'DCA-paper.json')`
- L1648 `H24_JOURNAL = os.path.join(OUT, 'short.jsonl')` — Журнал и артефакт семейства `h24` — СВОИ. Имя не «journal-…»: ротация длинной книги глобит `journal-*.jsonl`,…
- L1649 `H24_ARTIFACT = os.path.join(OUT, 'DCA-short.json')`
- L1654 `PAIR_JOURNAL = os.path.join(OUT, 'pair.jsonl')` — Общий счёт — тоже своё семейство со своим журналом: строки его книг ДРУГИЕ (та же сделка получает другую марж…
- L1655 `PAIR_ARTIFACT = os.path.join(OUT, 'DCA-pair.json')`
- L1672 `SIZING_COMPOUND = 'compound'` — --- размер позиции: два формата у КАЖДОЙ книги (решение владельца 2026-10-09) -------------------------------…
- L1673 `SIZING_FIXED = 'fixed'`
- L1674 `SIZINGS = (SIZING_COMPOUND, SIZING_FIXED)`
- L1675 `DEFAULT_SIZING = SIZING_COMPOUND`
- L1676 `SIZING_TITLE = {SIZING_COMPOUND: 'сложный процент', SI…`
- L1678 `SIZING_PLAIN = {SIZING_COMPOUND: 'маржа позиции — доля…`
- L1687 `sizing_of(row)` — Формат размера строки журнала; у строк без поля — сложный процент.
- L1693 `fixed_twin(path)` — Журнал фиксированного билета рядом с журналом сложного процента.
- L1704 `cell_key(ruler, dep, sizing=DEFAULT_SIZING)` — Ключ книги: линейка, депозит и — у фиксированного билета — формат.
- L1720 `RISK_LIMITS = os.path.join(os.path.dirname(HERE), 'a1…` — Таблица риск-лимитов площадки (тиры maintenance margin) — данные ПЛОЩАДКИ, не правило книги, но читаются они…
- L1722 `_TIERS = {'at': None, 'data': {}}`
- L1725 `risk_tiers(path=None)` — Тиры площадки: символ → ступени. Перечитывается по времени файла.
- L1742 `_ladder()` — Ядро лестницы. Импорт ленивый: страница не тянет его без нужды.
- L1752 `levels_of(row, key=None, look=None)` — Уровни позиции для исполнителя (спека 15 §9, Y1): цель, ликвидация, пол капитуляции, средняя — ТЕМИ ЖЕ функци…
- L1789 `mmr_look(sym, path=None)` — Функция «нотионал → ставка поддерживающей маржи» для имени.
- L1803 `liq_walk(steps, margin, side='long', look=None, mmr=None)` — Цена ликвидации ПОСЛЕ каждого рунга — ядром лестницы, не копией.
- L1844 `journal_of(key, sizing=DEFAULT_SIZING)` — Журнал СЕМЕЙСТВА книги. Одно место на всех читателей.
- L1864 `artifact_of(key)` — Артефакт СЕМЕЙСТВА книги: открытые позиции живут в нём, не в журнале.
- L1874 `floor_of(ruler)` — Пол билета РЕЖИМА: биржевой минимум, переведённый в маржу.
- L1886 `peak_of(ruler)` — Пик РЕЖИМА, измеренный по журналу. Неизвестный режим — пик пула.
- L1896 `ticket(deposit, ruler)` — Билет книги: не меньше пола режима и не больше доли на все места.
- L1909 `slots(deposit, ruler)` — Сколько мест помещается в депозит при билете этой книги.
- L1914 `share(deposit, ruler)` — Доля счёта на позицию — ровно билет, выраженный долей.
- L1919 `ahead(decided_at, written_at, hours=AHEAD_H, since=None)` — Записано ли решение вперёд, а не восстановлено пересчётом.
- L1937 `shard_of(path, at=None)` — Файл журнала, в который идёт решение: СУТКИ по метке решения.
- L1955 `shard_day(at=None)` — Дата суток решения строкой — ключ ротации, один на всех.
- L1970 `SHARD_CAP = 4 * 1024 * 1024` — Порог ЧАСТИ суточного файла. Сутки оказались единицей недостаточной: одно решение живёт во всех книгах разом…
- L1973 `shard_parts(path, at=None, day=None)` — Части суток по порядку: `journal-<дата>.jsonl`, затем `.01`, `.02`…
- L1987 `shard_place(path, day, lines, cap=SHARD_CAP)` — Разложить строки суток по частям, не переступая порог.
- L2012 `journal_parts(path=JOURNAL)` — Все куски журнала: старый цельный файл и суточные, по порядку.
- L2024 `journal_key(r)` — Ключ решения: тем же составом, каким дедуплицирует запись.
- L2036 `_INTERN = sys.intern`
- L2037 `_INTERN_LEN = 32`
- L2040 `compact_row(d)` — Строка журнала с ОБЩИМИ именами полей и короткими строками (03.12).
- L2060 `_parse_part(part, keep=None)` — Один кусок журнала: строки, их ключи дедупа, число битых и разобранных.
- L2097 `read_journal(path=JOURNAL, stats=None, keep=None, cache=None, d…` — Строки журнала как есть — из ВСЕХ его кусков, БЕЗ повторов.
- L2195 `_disk_path(disk, part, keep_sig)`
- L2199 `_disk_get(cpath, sig)` — Разобранный кусок с диска, если подпись та же; иначе None. Любой отказ чтения есть промах: кеш пересоздаётся,…
- L2214 `_disk_put(cpath, sig, rows, keys, bad)`
- L2226 `_disk_sweep(disk, path, parts, keep_sig)` — Pickle кусков ЭТОГО журнала, которых больше нет (переразрезка), или чужой подписи отбора — удаляются: иначе к…
- L2247 `_SINCE_TS = {}`
- L2250 `ruler_since_ts(key)` — Начало суток СВОЕГО дня книги (`RULER_SINCE`, есть у ветвей) в секундах UTC; у книги без своего дня — None.
- L2261 `row_ahead(r, hours=AHEAD_H)` — `ahead` строки журнала с границей её книги. Новая ветвь пишет в первом прогоне ВСЮ историю, и окно `AHEAD_H`…
- L2281 `BEST_N = 100` — Лучшие сделки для главной сайта (владелец 16.10: «блок с топ-100 лучшими сделками»). Отбор — в прогоне книги,…
- L2282 `BEST_KEEP = 200`
- L2285 `_best_key(r)`
- L2289 `best_trades(rows, keys=None, keep=BEST_KEEP)` — Лучшие закрытые сделки семейства по депозитам: {депозит: {n, n_loss, top}}. `rows` — строки журнала с деньгам…
- L2331 `merge_best(parts, n=BEST_N)` — Свести лучшие сделки семейств: объём и убыточные — суммой, позиция — один раз (лучшая копия), первые `n`.
- L2350 `split_rows(rows, hours=AHEAD_H)` — Наблюдение и пересчёт — ДВА списка, и складывать их нельзя.

## research/dca_paper/run_pair.py · 607 строк

Общий счёт: длинная книга и короткая на ОДНОМ депозите.

- L47 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L48 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L78 `MEM_LIMIT_MB = 3200` — Предел памяти прогона. На VPS 7.7 ГБ без свопа, и тяжёлый прогон рядом с часовым циклом убивает НЕ СЕБЯ (OOM…
- L81 `long_recs(cache=None, log=print)` — Позиции длинных книг из кэша реплея `run_paper`, по книгам.
- L114 `short_recs(cache=None, log=print)` — Позиции коротких книг `h24` из их кэша, по книгам семейства.
- L143 `pack(longs, shorts, keys=None)` — Решения общей книги: обе стороны в одном списке, с меткой источника.
- L159 `gate_shorts(shorts, pk, ctx, log=print)` — Короткие решения под гейтом по ставке funding — правило книги.
- L207 `collisions(rows, ruler)` — Имена, которые общий счёт держит РАЗОМ длинной и короткой.
- L224 `_side_series(rows, ruler, side)`
- L228 `link(rows, ruler)` — Связь дневных денег сторон ВНУТРИ общего счёта.
- L244 `separate(rows_by_book, dep)` — Те же книги на РАЗДЕЛЬНЫХ счетах — для сравнения с общим.
- L259 `one_sided(book, lk, sk)` — Какой стороны в общем счёте НЕТ. Пусто — обе на месте.
- L273 `run(log=print, now=None, journal=None, long_cache=None, short_c…`
- L389 `_p(x, d=2)`
- L393 `_u(x)`
- L397 `report(s)`
- L571 `publish(name)`
- L576 `main(argv=None)`

## research/dca_paper/run_paper.py · 1867 строк

Бумажные DCA-книги: одни правила, три депозита ($1k / $10k / $100k).

- L42 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L43 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L62 `RULERS = {k: (v['rule'], v['param'], R.side_of(k…` — Линейки плеча объявлены В ПРАВИЛАХ, а не здесь: их читает и страница наблюдения, и вторая запись однажды разо…
- L65 `cache_path()` — Путь кэша разрешается В МОМЕНТ ВЫЗОВА, а не на импорте.
- L74 `cache_sig()` — Подпись настроек, ОТ КОТОРЫХ ЗАВИСИТ РЕПЛЕЙ.
- L117 `read_cache(path=None, sig=None)` — Кэш реплея: (пара, символ, момент) → запись позиции.
- L153 `write_cache(cache, path=None, sig=None)` — Кэш пишется ЦЕЛИКОМ и атомарно: дозапись оставила бы в файле записи двух подписей разом, а различить их потом…
- L167 `needs_replay(cache, legs, pairs)` — Какие решения обязан пересчитать этот прогон.
- L197 `_key(r)` — Ключ решения: имя плюс секунда входа. Ими и дедуплицируется.
- L202 `_cell(ruler, dep, sizing=R.DEFAULT_SIZING)` — Ключ книги: линейка, депозит и формат размера (`rules.cell_key`). Одно решение живёт во всех книгах, и склеив…
- L209 `age_shorts(shorts, pk, launch=None, log=print, now=None)` — Короткие решения под фильтром возраста имени — правило СЧЁТА.
- L265 `_MARKET = None`
- L268 `market(root=None)` — Цены и волна рынка из часовых сводок — один разбор на прогон.
- L280 `reset_market()`
- L285 `guard_shorts(shorts, pk, log=print, now=None, mkt=None)` — Охрана рынком — правило ВЫХОДА короткой стороны (спека 14 §13).
- L326 `attach_fav(recs, legs, log=print)` — Обещание модели (`fav_bp`) — в записи, у которых его нет.
- L367 `_levels(rec, rk, looks)` — Уровни позиции по записи реплея — `rules.levels_of`; ставка поддержки читается раз на имя за прогон (`looks`).
- L383 `build_rows(by_ruler, now=None, log=print, keys=None)` — Решения, взятые каждой книгой, с деньгами в долларах.
- L585 `inherit_branch(path, family, old_ver, value, log=print, dry=Fal…` — Перенести строки версии `old_ver` основных книг семейства в их ветви `_g<value>` (спека 18 §3). Копия под клю…
- L641 `inherit_marker(path, value)` — Файл-отметка «перенос в ветвь сделан» рядом с журналом; имя не попадает под глоб кусков журнала (`<имя>-*.jso…
- L647 `inherit_branches(path, family, log=print)` — Перенос записи в ветви семейства по карте `rules.BRANCH_INHERIT` — один раз, ДО первой записи сестры (отметка…
- L668 `append_journal(rows, path=None, log=print)` — Дописывает только НОВЫЕ решения. Запись write-ahead: строка, однажды попавшая в журнал, не переписывается — и…
- L702 `_append_one(rows, path, log=print, what=None)` — Дописать строки ОДНОГО формата размера в ОДИН журнал.
- L754 `dups(rows)` — Правило владельца числом: одно имя — одна позиция ОДНОВРЕМЕННО.
- L807 `CONC_HEAD = '$ без лучшего имени | $ без 3 лучших д…` — Колонки концентрации — ОДНИМ местом на все три семейства. У длинных книг они стоят с 04.09, а у коротких и об…
- L811 `conc_cells(st)` — Три клетки концентрации по статистике книги — в языке таблиц.
- L830 `_book_costs(rows)` — Что вычтено у книги: суммы издержек и число неизмеренных сделок.
- L875 `attach_open_dd(s)` — Просадка ОДНОВРЕМЕННО ОТКРЫТЫХ — в группы «всего» и «вперёд».
- L937 `summarize(path=None, live=None, keys=None, ctx=None)` — Свод по книгам: ОДНА кривая, и в ней помечено, что бэктест.
- L1079 `_pct(x, d=2)`
- L1083 `_tail_words(s)` — Числа хвоста словами. Нет чисел — так и сказано, а не ноль.
- L1118 `costs_block(s)` — Раздел «издержки» — ОДИН на весь отчёт: деньги ниже уже нетто.
- L1204 `sizing_block(s)` — Два формата размера рядом, ячейка к ячейке (решение владельца 2026-10-09). Книги фиксированного билета нет —…
- L1250 `report(s)`
- L1609 `rules_snapshot(keys=None)` — Правила прогона в свод: страница описывает ИМИ то, что видит.
- L1647 `publish(name)`
- L1657 `RUN_MEM_LIMIT_MB = 2400` — Предел памяти длинного прогона, МБ. Короткий прогон держит 1200 (`arm_book.MEM_LIMIT_MB`), общий счёт 1800; д…
- L1660 `class Phases` — Секунды по фазам прогона — печатаются строкой и кладутся в артефакт (`timing`): куда уходят 47–100 с тёплого…
  - L1665 `Phases.__init__(self)`
  - L1669 `Phases.mark(self, name)`
  - L1674 `Phases.line(self)`
  - L1679 `Phases.peak_rss_mb()` — Пик памяти прогона (ru_maxrss), МБ: ядро 06:36 15.10 убило прогон книг с 2.86 ГБ, а сколько прогон занимает о…
- L1689 `main()`

## research/dca_paper/run_short.py · 539 строк

Короткие книги на сигнале `h24`: три режима рядом с длинными, хедж.

- L40 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L41 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L62 `CELL = ('fence:none:t2', 'fence', 'none', 't2')` — Ячейка сетки D10, которой торгует семейство: плечо забора, без доливов, цель ×2. Объявлена здесь одним местом…
- L66 `BOOKS = {'safe_h': 'safe_s', 'optimal_h': 'opti…` — Книга → линейка забора, на которой считается её позиция. «Агрессивная» считается на той же линейке, что «опти…
- L70 `live_books()` — Книги, идущие в кассу и журнал: `BOOKS` без снятых (`rules.retired`).
- L82 `BASE_BOOKS = {k: v for k, v in BOOKS.items() if not …` — Подпись кэша — по ОСНОВНЫМ книгам: сестра ничего не считает и подпись менять не вправе (урок: иначе один новы…
- L83 `ARMS = ('gbm', 'nn')`
- L90 `CACHE_DIR = os.path.join(HERE, 'cache')` — Кэш реплея лежит ВНЕ публикуемого каталога. `publish.sh` кладёт в историю весь `research/*/out`, и семимегаба…
- L91 `CACHE = os.path.join(CACHE_DIR, 'recs-short.jso…`
- L94 `cache_sig()` — Подпись настроек, от которых зависит исход позиции.
- L119 `legs(arms=ARMS, limit=None, log=print, path=None)` — Короткие выборы `h24` ОБЕИХ рук: решение владельца «оставить обе».
- L134 `needs_replay(cache, legs_)` — Какие решения считать заново: новых нет в кэше, открытые стареют.
- L147 `read_cache(path=None, log=print)` — Кэш реплея семейства. Непригодный не чинится молча.
- L161 `write_cache(cache, path=None)`
- L168 `floor_groups()` — Линейки D10 по ПОЛУ капитуляции: {доля: [линейки]}.
- L191 `replay_cells(need, cells, src=None, log=print, ckpt_hours=None,…` — Досчёт решений на НЕСКОЛЬКО ячеек одной геометрии: отметки и заполнения, пол — по группам книг.
- L270 `replay(need, src=None, log=print, ckpt_hours=None)` — Досчёт недостающих решений книги: одна ячейка (`CELL`), отметки и заполнения — через `replay_cells`, одной до…
- L278 `run(limit=None, src=None, log=print, legs_=None, journal=None, …`
- L399 `_p(x, d=2)`
- L403 `_u(x)`
- L407 `report(s)`
- L502 `publish(name)`
- L507 `main(argv=None)`

## research/dca_paper/short_adds.py · 560 строк

Доливы в прибыльный шорт: заполнить зарезервированные ступени по триггеру.

- L47 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L48 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L68 `ART = 'DCA-short-adds'`
- L69 `SEEDS = 200`
- L70 `MAIN_DEP = 10000`
- L71 `HOUR = 3600.0`
- L72 `BOOK_KEYS = list(S.BOOKS)`
- L73 `TAIL_EXITS = T.TAIL_EXITS`
- L74 `PROFIT = (0.1, 0.25, 0.5)`
- L75 `WEAK = (0.01, 0.02)`
- L76 `BASE_SHARE = 0.25`
- L77 `CELLS = [('P', f'прибыль ≥ +{int(100 * x)} %', …`
- L82 `share_of(rec)` — Доля нотионала базовой ступени — из заполнений записи.
- L92 `view_lite(rec, mkt)` — Путь по отметкам и ход имени против волны рынка по часам — без β.
- L107 `repeats_of(cache, legs_)` — {ключ родителя: [часы повторных выборов]} — лист выбрал то же имя при открытой позиции.
- L128 `trigger(v, kind, val, reps=None)` — Первый час долива СТРОГО до выхода родителя, иначе None.
- L154 `floor_of_ruler(rk)` — Пол капитуляции линейки долями маржи: −(1 − доля пола), как у ядра в терминах съеденной маржи.
- L162 `add_outcome(v, k, floor_pnl)` — Позиция с доливом второй ступени на часе k против позиции без него.
- L194 `record_with_add(rec, k, floor_pnl)` — Запись кэша, как если бы на часе k заполнилась вторая ступень.
- L237 `cache_with_adds(cache, views, changed)` — Кэш, где у изменённых записей заполнена вторая ступень.
- L245 `outcome(views, key, k)`
- L249 `stats(adds)` — Сводка доливов: среднее и медиана приращения, доля плюсовых, худшие 5 %, добитые, в цене.
- L265 `control(views, changed, idx, seeds=SEEDS, log=print, in_profit=…` — Случайные позиции, открытые в те же часы (при `in_profit` — и в плюсе на этом часе), с тем же доливом — средн…
- L297 `beat(ctl_means, value)`
- L304 `by_book(views, changed)` — Доливы по книгам (линейка → книги семейства).
- L315 `with_repeats(fn)` — Правило «одна на имя» снято на время счёта — и возвращено, что бы ни случилось.
- L325 `run(seeds=SEEDS, log=print, now=None, launch=None, ctx=None, me…`
- L414 `_pp(x, d=1)`
- L418 `_pu(x, d=0)`
- L422 `_bp(x)`
- L426 `_usd(x)`
- L430 `_sd(x)`
- L434 `_i(x)`
- L438 `_f(x, d=2)`
- L442 `verdict(cell)` — Фраза из чисел: среднее нетто и доля зёрен, где случайный открытый В ПЛЮСЕ не хуже.
- L457 `report(s)`
- L540 `publish(name)`
- L546 `main(argv=None)`

## research/dca_paper/short_age.py · 411 строк

Правила общего счёта на ОТДЕЛЬНЫХ коротких книгах: возраст и билет.

- L39 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L40 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L54 `DAYS = (0, 7)` — Оси объявлены ДО прогона. Порог возраста — уже объявленный (7 суток) и ноль как «как сейчас»; доли билета — т…
- L55 `SHARES = (1.0, 0.5, 0.25)`
- L56 `SEEDS = 200`
- L57 `SEED = 20260908`
- L61 `CTRL_DEP = 10000.0` — Депозит, на котором считается контроль: 200 зёрен × три книги — это 600 пересборок книги, и делать их на всех…
- L64 `cell(recs, bk, dep, ctx, share=1.0, now=None)` — Книга на этих решениях при этой доле билета. Деньги НЕТТО.
- L108 `supply(recs, bk, ctx, launch, days=14, dep=None, now=None)` — Подача листа по суткам: что предложено, что срезал возраст, что взято.
- L147 `run(log=print, ctx=None, cache=None, keys=None, now=None, seeds…`
- L224 `run_supply(log=print, ctx=None, cache=None, keys=None, now=None…` — Подача по суткам у всех книг семейства.
- L245 `supply_report(s)`
- L285 `_u(x)`
- L289 `_p(x, d=1)`
- L293 `report(s)`
- L363 `publish(name)`
- L368 `main(argv=None)`

## research/dca_paper/short_floor.py · 371 строк

Пол капитуляции коротких книг как ОСЬ — ядро лестницы, один проход на группу пола, записи на диск.

- L46 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L47 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L65 `ART = 'DCA-short-floor'`
- L66 `FLOORS = (0.1, 0.15, 0.25, 0.35, 0.5, 0.65, 0.75)`
- L67 `MAIN_FLOOR = 0.25`
- L68 `DEPS = (1000.0, 10000.0, 100000.0)`
- L69 `MAIN_DEP = 10000.0`
- L70 `JUDGE = ('optimal_h', 'aggr_h')`
- L71 `BASE = S.CELL`
- L72 `BOOK_KEYS = list(S.BOOKS)`
- L75 `cell_name(f)`
- L79 `cells_for()`
- L83 `floor_of_name(name)`
- L87 `policy(name)` — Пол ячейки — явно у каждой, включая пол книги: окно и ядро глобал не трогают.
- L92 `adds_of(_g, key)`
- L96 `book_floor(bk)`
- L100 `halves(days, dep)` — Две половины окна по ДАТЕ (первая и вторая половина дней кассы): итог, просадка, доход/просадка — формулой ка…
- L118 `cash_of(cell_recs, ctx, launch, books, now=None)` — Касса ячейки на трёх депозитах по книгам группы + половины окна на $10k.
- L143 `judge(cash, books)` — Главная ячейка 0.25 против пола книги: $10k, обе половины, все депозиты, обе книги.
- L166 `verdict(jd)`
- L182 `part_path(frac, out_dir=None)` — ---------------------------------------------------------------- части и сборка
- L186 `write_part(part, out_dir=None)`
- L195 `read_parts(out_dir=None)`
- L208 `run(limit=None, src=None, log=print, legs_=None, ctx=None, laun…`
- L258 `assemble(out_dir=None)`
- L291 `report(s)`
- L341 `publish(name)`
- L347 `main(argv=None)`

## research/dca_paper/short_grid.py · 198 строк

Общая машинерия замеров ОСИ на коротком листе `h24`.

- L20 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L21 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L35 `MEM_LIMIT_MB = 1200`
- L38 `replay(legs_, cells, src=None, log=print)` — Проход по барам на эти ячейки: бары символа читаются один раз.
- L54 `pack(recs, key)` — Записи ячейки по книгам семейства — той же картой, что у прогона.
- L60 `cell_stats(packed, ctx, launch, now=None, log=lambda *a: None, …` — Книги семейства на этих записях: деньги НЕТТО, состав исходов.
- L116 `merge_artifact(s, path, axis)` — Слить ячейки этого прогона с уже посчитанными.
- L148 `_lock(path)` — Замок на артефакт оси: ячейки считаются РАЗНЫМИ прогонами.
- L169 `merge_and_write(s, name, axis, report_fn, log=print)` — Слить ось с уже посчитанным и записать — ПОД ЗАМКОМ, одним шагом.
- L183 `write(s, name, report_fn, log=print)` — Артефакт и отчёт замера — одним местом, с публикацией прогоном.
- L197 `stamp()`

## research/dca_paper/short_levcap.py · 460 строк

Потолок плеча у коротких книг: держится ли эдж НА СДЕЛКУ без мотора.

- L43 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L44 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L64 `ART = 'DCA-short-levcap'`
- L65 `CAPS = (2.0, 6.0)`
- L66 `VERIFY_N = 120`
- L67 `VERIFY_SEED = 7`
- L68 `TOL = 1e-09`
- L69 `MAIN_DEP = 10000`
- L70 `BOOK_KEYS = list(S.BOOKS)`
- L71 `TAIL_EXITS = T.TAIL_EXITS`
- L72 `CELL_KEYS = ('base',) + tuple((f'{c:g}' for c in CA…`
- L75 `scale_record(r, cap)` — Запись при плече `cap`, когда исход от плеча не зависел: pnl линеен.
- L91 `plan(cache, cap)` — Разметка записей под потолок: без изменений / масштаб / реплей ядром.
- L106 `verify_keys(keys, n=VERIFY_N, seed=VERIFY_SEED)` — Воспроизводимая выборка записей цели/срока на сверку с ядром.
- L113 `legs_for(keys, legs_)` — Ноги листа для (имя, момент) — одна на решение; без ноги — посчитано.
- L133 `with_cap(cap, fn)` — Потолок плеча забора на время счёта — и назад, что бы ни случилось.
- L143 `compare(scaled, replayed, tol=TOL)` — Масштаб против ядра на тех же записях: число расхождений и худшее.
- L162 `build_cap(cache, cap, legs_, log=print, src=None, verify_n=VERI…` — Кэш при потолке плеча: масштаб + реплей хвоста + сверка на выборке.
- L195 `trade_stats(pairs)` — Доля плюсовых, средний выигрыш/проигрыш, RR, ожидание — долями маржи и нотионала.
- L216 `record_pairs(recs, book)` — Пары (pnl_net маржи, pnl_net нотионала) по закрытым записям книги с её гейтом плеча.
- L231 `cash_rows(packed, ctx, launch, now=None, dep=MAIN_DEP)` — Строки кассы на $dep по книгам, нетто — тем же порядком, что `cell_stats`.
- L244 `row_pairs(rows)`
- L256 `tails_share(recs_or_rows)`
- L262 `cell_of(cache, ctx, launch, now=None, dep=MAIN_DEP)` — Сводка ячейки: по записям и по кассе, на книгу.
- L283 `run(caps=CAPS, log=print, now=None, launch=None, ctx=None, mem_…`
- L312 `_pp(x, d=1)`
- L316 `_pu(x, d=0)`
- L320 `_bp(x)`
- L324 `_f(x, d=2)`
- L328 `_usd(x)`
- L332 `_sd(x)`
- L336 `_i(x)`
- L340 `_title(key)`
- L344 `_trade_row(label, ts, tail_share, tails)`
- L352 `TRADE_HEAD = '| ячейка | сделок | плюсовых | ср. выи…`
- L354 `TRADE_SEP = '|---|--:|--:|--:|--:|--:|--:|--:|--:|'`
- L357 `verdict(base, cell)` — Фраза из числа: ожидание на сделку В ЦЕНЕ при потолке против опоры.
- L373 `report(s)`
- L437 `publish(name)`
- L443 `main(argv=None)`

## research/dca_paper/short_levers.py · 699 строк

Рычаги коротких книг, которых стенд ещё не мерил: один скрин, оси до прогона.

- L44 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L45 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L66 `ART = 'DCA-short-levers'`
- L67 `SEEDS = 200`
- L68 `MAIN_DEP = 10000`
- L69 `HOUR = 3600.0`
- L70 `BOOK_KEYS = list(S.BOOKS)`
- L71 `TAIL_EXITS = T.TAIL_EXITS`
- L73 `HOLD_H = (12, 18)` — Оси — объявлены здесь, до прогона (ошибка R5 — выбрать ячейку после).
- L74 `TRAILS = ((0.25, 0.15), (0.5, 0.25))`
- L75 `COOL_H = (6, 12, 24)`
- L76 `COOL_KINDS = (('tail', 'после пола/ликвидации'), ('a…`
- L77 `ARMS = ('nn', 'gbm')`
- L78 `VOL_REF_DAYS = 20`
- L79 `VOL_CLIP = (0.5, 1.5)`
- L80 `TRAIL_EXIT = 'трейл (отметка)'`
- L83 `closed_views(cache)` — Закрытые записи линеек коротких книг с путём по отметкам — без рынка.
- L94 `hold_trigger(v, hours)` — Безусловный срок: выход на отметке часа `hours`, если позиция ещё жива.
- L102 `trail_trigger(v, arm, give)` — Трейлинг по отметкам: взвод при cum ≥ arm, выход при cum ≤ пик − give.
- L125 `apply_rule(cache, views, fn, why)` — Кэш с выходами по правилу `fn(view) → час | None` и {ключ: час}.
- L138 `ruled(packed, launch, now=None)` — Записи под правилами книги — тем же порядком, что касса (`cell_stats`).
- L149 `taken_rows(ruled_packed, now=None, dep=MAIN_DEP)` — Позиции, которые книги на $dep ВЗЯЛИ, по книгам — окна паузы берутся из них.
- L163 `cooldown(recs, taken, hours, kind)` — Записи вне окна паузы: имя закрыто `hours` часов после своего выхода.
- L185 `arm_map(legs_)` — {(имя, момент): {руки}} из ног листа — у записи кэша руки нет.
- L193 `arm_select(recs, amap, arm)` — Записи, которые выбрала рука `arm` (обе руки — тоже); без ноги — не измерено.
- L206 `vol_target(days, ref_days=VOL_REF_DAYS, clip=VOL_CLIP)` — Дни книги под вол-таргетом: множитель дня из σ ПРОШЛЫХ дней, без заглядывания.
- L229 `summ(c)` — Сводка ячейки кассы: деньги, форма дня, хвост.
- L238 `summ_days(days, dep, n=None)` — Та же сводка из ряда дней (вол-таргет): просадка — формулой кассы.
- L251 `verdict_sel(beat)` — Фраза из числа: доля зёрен, где случайная выборка не хуже правила.
- L263 `_beat(ctl_books, st, bk, dep)`
- L268 `run(seeds=SEEDS, log=print, now=None, launch=None, ctx=None, me…`
- L398 `halves(base_days, rule_days)` — Разница «правило − опора» по половинам календаря дней.
- L420 `hold_robust(cache, views, ctx, launch, deps, now=None, log=prin…` — Срок 12 / 18 ч на всех депозитах и по половинам окна — та же ячейка, не новая ось.
- L443 `run_hold(log=print, now=None, launch=None, ctx=None, mem_limit=…` — Только ось срока — устойчивость единственной положительной ячейки скрина.
- L469 `_pp(x, d=1)`
- L473 `_usd(x)`
- L477 `_f(x, d=2)`
- L481 `_sd(x)`
- L485 `_i(x)`
- L489 `_dsig(c, b)` — σ дня против опоры, в процентах — число, из которого читается стабильность.
- L496 `CELL_HEAD = 'сделок | итог | просадка | $ без 3 луч…`
- L497 `CELL_SEP = '--:|--:|--:|--:|--:|--:|--:|--:'`
- L500 `_cells(c, b)`
- L506 `_ctl(c)`
- L511 `report(s)`
- L625 `report_hold(s)`
- L669 `publish(name)`
- L675 `main(argv=None)`

## research/dca_paper/short_rung.py · 563 строк

Вторая ступень по повторному выбору модели — в ЯДРЕ лестницы, реплей по барам.

- L69 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L70 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L85 `ART = 'DCA-short-rung'`
- L86 `MAIN_DEP = 10000`
- L87 `NULL_SEEDS = 10`
- L88 `JUDGE = ('optimal_h', 'aggr_h')`
- L89 `BOOK_KEYS = list(S.BOOKS)`
- L90 `BASE = S.CELL`
- L91 `ADD_W = float(D2.WEIGHTS[1])`
- L92 `MAX_ADDS = int(D2.N_RUNGS) - 1`
- L93 `HOUR = 3600.0`
- L94 `KILL_EXITS = ('пол', 'ликвидация')`
- L95 `CELLS = (('ref', 'как книга: без доливов'), ('r…`
- L99 `MAIN_CELL = 'r2'`
- L102 `null_name(i)`
- L106 `cell_key(name)`
- L110 `name_of(key)`
- L114 `cells_for(seeds=NULL_SEEDS)` — Ячейки прохода ядра: одна геометрия, разные политики долива.
- L120 `pkey(sym, at)`
- L124 `repeats_of(legs, hold_h=None)` — {(имя, момент): [моменты повторов]} — выборы того же имени в срок позиции.
- L141 `null_offsets(reps, seed)` — Нуль: смещение первого повтора каждой позиции отдаётся ЧУЖОЙ позиции (перестановка среди позиций с повтором)…
- L151 `policy(name, key, reps, nulls)` — Политика долива ячейки для позиции `key` — словарь для ядра или None.
- L168 `make_adds_of(reps, nulls)`
- L174 `slip_adds_usd(row, slip_bp=None)` — Проскальзывание доливов: рыночный ордер по ставке входа на долю нотионала каждого долива (последние `adds` за…
- L188 `packed_of(cell_recs)` — {(линейка, имя, момент): запись} → {книга: [записи]} картой прогона.
- L196 `ref_check(ref_recs, cache, tol=1e-09)` — Сверка ячейки `ref` с кэшем книги по закрытым записям обоих.
- L215 `_p5(xs)`
- L220 `position_stats(cell_recs, ref_recs, book)` — Приращение денег позиции от долива (нетто круга) — у позиций книги, где долив исполнился; гейт плеча книги —…
- L249 `cash_of(cell_recs, ctx, launch, dep=MAIN_DEP, now=None)`
- L265 `ratio_of(c)`
- L270 `null_summary(cash, seeds, bk, main)` — Нуль по кассе книги: медиана/мин/макс итога и отношения по зёрнам, доля зёрен не хуже главной ячейки.
- L286 `verdict(cash, nulls_summ, judge=JUDGE)`
- L305 `part_path(frac, out_dir=None)`
- L309 `write_part(part, out_dir=None)` — Частичный артефакт группы пола — сразу по счёту, атомарно.
- L319 `read_parts(out_dir=None)`
- L333 `run(limit=None, src=None, log=print, legs_=None, ctx=None, laun…` — Посчитать группы пола `groups` (умолчание — все), записать части, собрать итог из ВСЕХ частей на диске.
- L395 `assemble(out_dir=None, seeds=NULL_SEEDS, dep=MAIN_DEP)` — Итог из частей на диске: книги берутся у своей группы; чего нет — названо, а не подменено нулём.
- L453 `_p(x, d=1)` — ---------------------------------------------------------------- отчёт
- L457 `_pp(x)`
- L461 `_f(x, d=2)`
- L465 `_n(x)`
- L469 `_title(bk)`
- L473 `report(s)`
- L529 `publish(name)`
- L535 `main(argv=None)`

## research/dca_paper/short_rung_axes.py · 371 строк

Три оси долива по повторному выбору — в ядре, одним проходом чтения.

- L51 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L52 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L67 `ART = 'DCA-short-rung-axes'`
- L68 `MAIN_DEP = SR.MAIN_DEP`
- L69 `GROUP = 0.5`
- L70 `BOOKS = [bk for bk in SR.BOOK_KEYS if R.floor_f…`
- L71 `NULL_SEEDS = 3`
- L72 `BASE = S.CELL`
- L73 `W = SR.ADD_W`
- L75 `VARIANTS = (('r2', '0.25 на первом повторе, пол кн…` — (имя, заголовок, доля, порог прибыли, пол ячейки|None, долив есть)
- L85 `REFS = (('ref', 'как книга: без доливов, пол 0…`
- L88 `AXES = (('A — доля долива', ('r2', 'w10', 'w05…`
- L91 `FLOOR_REF = {'f25': 'f25_ref', 'f10': 'f10_ref'}`
- L92 `KILL_EXITS = SR.KILL_EXITS`
- L95 `null_name(v, i)`
- L99 `all_names(seeds=NULL_SEEDS)`
- L106 `cells_for(seeds=NULL_SEEDS)`
- L110 `null_offsets_all(reps, seed)` — Нуль: ВСЕ задержки повторов чужой позиции (перестановка доноров).
- L121 `policy(name, key, reps, nulls)` — Политика ячейки для позиции `key` — словарь ядра или None.
- L143 `make_adds_of(reps, nulls)`
- L150 `safe_name(cell_key)` — ---------------------------------------------------------------- диск
- L154 `class Sink` — Записи по ячейкам — на диск по мере счёта, по файлу на (линейка, ячейка).
  - L157 `Sink.__init__(self, root)`
  - L161 `Sink.path(self, rk, key)`
  - L164 `Sink.__call__(self, rk, key, rec)`
  - L172 `Sink.close(self)`
  - L177 `Sink.read(self, rk, key, data_end)`
- L193 `ratio_of(c)`
- L197 `judge(cash, pos, seeds=NULL_SEEDS)` — По каждому варианту: лучше книги? выше всех нулевых зёрен? лучше своего пола?
- L224 `verdict(jd)`
- L233 `run(limit=None, src=None, log=print, legs_=None, ctx=None, laun…`
- L290 `_cell_title(name, s)`
- L297 `report(s)`
- L347 `publish(name)`
- L353 `main(argv=None)`

## research/dca_paper/short_rung_time.py · 371 строк

Повтор как ВРЕМЯ, а не размер: продление срока и перенос цели по повторному выбору модели — в ядре, одним про…

- L50 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L51 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L66 `ART = 'DCA-short-rung-time'`
- L67 `MAIN_DEP = SR.MAIN_DEP`
- L68 `GROUP = AX.GROUP`
- L69 `BOOKS = AX.BOOKS`
- L70 `NULL_SEEDS = 3`
- L71 `BASE = S.CELL`
- L72 `BOOK_HOLD = float(R.H24_HOLD_H)`
- L73 `PASS_HOLD = 48.0`
- L74 `HOUR = SR.HOUR`
- L75 `KILL_EXITS = SR.KILL_EXITS`
- L77 `VARIANTS = (('t36', 'срок 36 ч при повторе в первы…` — (имя, заголовок, срок при повторе, перенос цели, всем ли)
- L83 `CONTROLS = (('ref', 'как книга: срок 24 ч', BOOK_H…`
- L85 `EXT_NAMES = ('t36', 't48', 'tgt48')`
- L88 `null_name(v, i)`
- L92 `all_names(seeds=NULL_SEEDS)`
- L99 `cells_for(seeds=NULL_SEEDS)`
- L103 `repeat_favs(legs)` — {(имя, момент): обещание выбора} — при двух руках в секунду берётся выбор с большим |прогнозом|, как в кассе…
- L114 `first_repeat(reps, key, until_h=BOOK_HOLD)` — Момент первого повтора в первые `until_h` часов позиции или None.
- L122 `null_donors(reps, seed, until_h=BOOK_HOLD)` — Нуль: каждой позиции с повтором — ЧУЖАЯ позиция с повтором (перестановка).
- L130 `policy(name, key, reps, favs, nulls)` — Политика ячейки для позиции `key`.
- L163 `make_adds_of(reps, favs, nulls)`
- L169 `changed(rec)` — Позиция, у которой правило ячейки сработало: срок длиннее книги или цель перенесена.
- L174 `position_stats(cell_recs, ref_recs, book)` — Приращение денег позиции от правила (нетто круга) — где оно сработало.
- L203 `judge(cash, seeds=NULL_SEEDS)`
- L225 `verdict(jd)`
- L234 `run(limit=None, src=None, log=print, legs_=None, ctx=None, laun…`
- L290 `_cell_title(name, s)`
- L297 `report(s)`
- L347 `publish(name)`
- L353 `main(argv=None)`

## research/dca_paper/short_select.py · 366 строк

Отбор кассы коротких книг: какие выборы листа касса НЕ берёт и что они стоят.

- L53 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L54 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L72 `ART = 'DCA-short-select'`
- L73 `H = SW.H`
- L74 `HOLD_H = SW.HOLD_H`
- L75 `SEEDS = 200`
- L76 `P_LIMIT = 0.05`
- L77 `MAIN_DEP = SW.MAIN_DEP`
- L78 `BOOKS = tuple(R.H24_ORDER)`
- L79 `JUDGE = ('optimal_h', 'aggr_h')`
- L80 `REASONS = ('возраст', 'нет записи', 'плечо', 'имя…`
- L81 `TAKEN = 'взято'`
- L86 `taken_index(rows_by_book)` — Книга → {(имя, час): (at, exit_ts)} взятых позиций.
- L102 `held_at(taken, sym, at)` — Держит ли книга имя в момент `at` другой позицией (вход раньше, выход позже).
- L110 `reason_of(dec, bk, taken, cache, launch, min_age, min_lev)` — Взято или первая причина отказа в порядке кассы.
- L131 `label(rows, cache, rows_by_book, launch, books=BOOKS)` — Каждому измеренному решению листа — полоса возраста и исход по книге.
- L146 `_agg(xs)`
- L155 `by_reason(labeled, bk)`
- L162 `by_band(labeled)`
- L169 `null_within_hour(labeled, flag_fn, seeds=SEEDS, worse=True)` — Перестановка метки внутри часа. `flag_fn(d)` → True у помеченных. worse=True: p — доля перестановок, где сред…
- L201 `half_summary(labeled, seeds=SEEDS, books=BOOKS, judge_books=JUD…`
- L215 `judge(halves, judge_books=JUDGE, p_limit=P_LIMIT)`
- L237 `verdict(j)`
- L254 `run(log=print, legs_=None, names=None, mkt=None, cache=None, ct…`
- L290 `_b(x)`
- L294 `_pc(x)`
- L298 `_p2(x)`
- L302 `_title(bk)`
- L306 `report(s)`
- L347 `publish(name)`
- L353 `main(argv=None)`

## research/dca_paper/short_size.py · 218 строк

Стабильность безопасной короткой книги: размер билета и плечо забора — кассой.

- L31 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L32 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L48 `ART = 'DCA-short-size'`
- L49 `BOOK = 'safe_h'`
- L50 `SEEDS = 200`
- L51 `MAIN_DEP = 10000`
- L52 `SHARE = 0.5`
- L53 `MIN_LEV = 5.0`
- L54 `CELLS = (('as_is', 'как сейчас'), ('ticket', f'…`
- L58 `lev_gate(recs, min_lev=MIN_LEV)` — Записи с плечом забора ≥ порога; плечо неизвестно — остаётся и считается.
- L72 `with_share(book, share, fn)` — Доля билета книги на время счёта — и назад, что бы ни случилось.
- L85 `day_sigma(days)` — σ дня и отношение средний день / σ — по дням кассы.
- L94 `run(seeds=SEEDS, log=print, now=None, launch=None, ctx=None, me…`
- L137 `_pp(x, d=1)`
- L141 `_usd(x)`
- L145 `_f(x, d=2)`
- L149 `_sd(x)`
- L153 `report(s)`
- L198 `publish(name)`
- L204 `main(argv=None)`

## research/dca_paper/short_stop.py · 225 строк

Пол капитуляции как СТОП: где резать позицию против хода.

- L50 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L51 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L68 `FLOORS = (('f10', 0.1), ('f25', 0.25), ('f50', 0…` — Ось объявлена до прогона. Ключ — для очереди (латиница), значение — доля расстояния «вход → ликвидация».
- L71 `CELL = ('fence:none:t2', 'fence', 'none', 't2')` — Ячейка книги: плечо забора, доливов нет, цель ×2 — то, чем книги торгуют. Ключ в языке D10, чтобы реплей счит…
- L72 `ART = 'DCA-short-stop'`
- L75 `eaten(frac)` — Сколько маржи съедено к моменту пола, долей. Обратная сторона оси.
- L80 `run(floor_key, limit=None, src=None, log=print, legs_=None, ctx…`
- L121 `_u(x)`
- L125 `_p(x, d=1)`
- L129 `report(s)`
- L199 `publish(name)`
- L205 `main(argv=None)`

## research/dca_paper/short_supply.py · 123 строк

Сколько ШОРТОВ вообще есть в журнале листов под теми же гейтами.

- L28 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L29 `ROOT = os.path.dirname(HERE)`
- L38 `OUT = os.path.join(HERE, 'out')`
- L41 `day(ts)`
- L45 `collect(log=print)`
- L59 `stats(by, gated)`
- L76 `report(s)`
- L102 `main()`

## research/dca_paper/short_take.py · 247 строк

Множитель тейка на коротком листе `h24`: ось объявлена до прогона.

- L52 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L53 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L73 `TAKES = (('t05', 0.5), ('t1', 1.0), ('t15', 1.5…` — Ось. Ключ ячейки — тот же язык, что у D10 (`плечо:доливы:цель`), и множители кладутся в ЕГО карту: цель счита…
- L75 `MEM_LIMIT_MB = G.MEM_LIMIT_MB`
- L78 `cells(takes=TAKES)` — Ячейки оси в форме D10 и регистрация множителей в его карте.
- L84 `run(limit=None, src=None, log=print, legs_=None, ctx=None, now=…`
- L119 `_u(x)`
- L123 `_p(x, d=1)`
- L127 `report(s)`
- L210 `publish(name)`
- L216 `main(argv=None)`

## research/dca_paper/short_weeks.py · 547 строк

Эдж коротких выборов h24 по неделям: сигнал ослаб, рынок режет или касса?

- L58 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L59 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L75 `ART = 'DCA-short-weeks'`
- L76 `H = 3600.0`
- L77 `HOLD_H = int(R.H24_HOLD_H)`
- L78 `SEEDS = 200`
- L79 `P_LIMIT = 0.05`
- L80 `CASH_GAP_BP = 5.0`
- L81 `MIN_XS = 50`
- L82 `MAIN_DEP = 10000.0`
- L83 `BOOKS = tuple(R.H24_ORDER)`
- L84 `JUDGE = ('optimal_h', 'aggr_h')`
- L89 `week_of(ts)`
- L94 `date_of(ts)`
- L98 `decisions(legs_)` — Одно решение на (имя, час): обе руки в одну секунду — одна запись, остаётся больший |прогноз| (та же склейка,…
- L114 `universe(root=W.SUMMARY_DIR)`
- L121 `measure(decs, mkt, names, hold_h=HOLD_H, seeds=SEEDS, min_xs=MI…` — Цена каждого выбора и контроли того же часа.
- L184 `_mean(xs)`
- L189 `_median(xs)`
- L194 `summarize(rows, hours, ats=None)` — Сводка подмножества выборов (и их часов): эдж, попадания, над кросс-секцией, волна, случайные того же размера.
- L222 `weekly(rows, hours)`
- L229 `cut_date(rows)`
- L234 `halves(rows, hours, cut=None)`
- L243 `null_halves(rows, cut, seeds=SEEDS, fields=('edge', 'edge_xs'))` — Нуль: метка половины переставляется по ЧАСОВЫМ блокам, число часов в половинах то же. Возвращает на поле: наб…
- L277 `cash_agg(items)` — Сводка взятых позиций: число, $ нетто, нотионал, цена позиции в б.п. нотионала (средняя по позициям и взвешен…
- L292 `cash_summary(rows_by_book, cut=None, mkt=None, hold_h=HOLD_H)` — Взятые позиции по книгам: неделя входа → сводка; то же по половинам.
- L318 `cash_weeks(cache, ctx, launch, now=None, dep=MAIN_DEP, cut=None…` — Касса $dep нетто тем же ядром, что прогон книг, разложенная по неделям.
- L327 `judge(hv, null, cash, judge_books=JUDGE, p_limit=P_LIMIT, gap_b…` — Вердикт из чисел по объявленному порядку.
- L366 `verdict(j)`
- L393 `run(log=print, legs_=None, names=None, mkt=None, cache=None, ct…`
- L435 `_b(x)`
- L439 `_pc(x)`
- L443 `_p2(x)`
- L447 `_usd(x)`
- L451 `_title(bk)`
- L455 `_cash_week(s, bk, wk)`
- L460 `_cash_total(s, bk)`
- L467 `report(s)`
- L527 `publish(name)`
- L533 `main(argv=None)`

## research/dca_paper/short_why.py · 358 строк

Почему у короткой книги такая просадка и откуда минус у агрессивной.

- L38 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L39 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L46 `DEP = 10000.0`
- L49 `LEV_EDGES = (0.0, 3.0, 5.0, 10.0, 20.0, 1000000000.…` — Полосы плеча объявлены до прогона и одни на все книги: сравнивать книги можно только на общей сетке.
- L50 `LEV_NAMES = ('<3×', '3–5×', '5–10×', '10–20×', '≥20…`
- L53 `SHARES = (1.0, 0.75, 0.5, 0.25, 0.1)` — Доли билета короткой стороны для сетки «выровнять кривую». Единица — нынешняя книга; ниже — та же книга меньш…
- L56 `load(path, ruler, dep=DEP, ctx=None)` — Строки книги ТЕКУЩИХ правил, деньги — НЕТТО (издержки в сделке).
- L68 `by_exit(rows)` — Деньги по исходу. Ликвидация — своя строка, а не «прочее».
- L90 `by_lev(rows)` — Деньги по полосе плеча — на объявленной сетке.
- L116 `concentration(rows, dep=DEP)` — Сколько дают худшие позиции и худший день. Хвост трёх сделок и хвост всей книги лечатся разным, и различает и…
- L146 `funding_top(rows, k=5)` — Позиции, которые заплатили funding больше всех: чем они особенны.
- L165 `pair_grid(long_rows, short_rows, shares=SHARES, dep=DEP)` — «Выровнять кривую»: пара при УМЕНЬШЕННОМ билете короткой стороны.
- L188 `run(dep=DEP, log=print, short_path=None, long_path=None, ctx=No…`
- L230 `_u(x)`
- L234 `_p(x, d=1)`
- L238 `report(s)`
- L327 `publish(name)`
- L332 `main(argv=None)`

## research/dca_paper/slip_x3.py · 170 строк

Распределение проскальзывания живого исполнителя X3 — по его журналу.

- L28 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L29 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L33 `OUT = os.path.join(HERE, 'out')`
- L34 `LIVE = os.path.join(ROOT, 'bot', 'out', 'live')`
- L35 `CAP_BP = 30.0`
- L38 `pair(recs)` — (нога, проскальзывание б.п.) по журналу: решение ↔ открытие.
- L72 `_q(v, q)`
- L76 `stats(rows)`
- L88 `run(jdir=LIVE, log=print)`
- L107 `_f(x)`
- L111 `report(s)`
- L145 `publish(name)`
- L150 `main(argv=None)`

## research/dca_paper/smoothing.py · 227 строк

Сглаживают ли короткие DCA-книги длинные — замер, а не имя.

- L46 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L53 `OUT = os.path.join(HERE, 'out')`
- L56 `series(rows)` — Дневной ряд денег: сутки UTC → доллары.
- L65 `corr(a, b)` — Связь дневных денег по ОБЩИМ суткам. Меньше трёх — меры нет.
- L81 `pair_rows(rows, mode, dep)` — Строки длинной и короткой книг одного режима и депозита.
- L90 `cell(rows, mode, dep)` — Три книги рядом: длинная, короткая и обе вместе.
- L120 `collect()`
- L133 `_p(x, d=2)`
- L137 `report(cells)`
- L201 `main()`

## research/dca_paper/split_journal.py · 198 строк

Разрезать цельный журнал книги на суточные куски.

- L37 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L43 `read_one(path)` — Строки ОДНОГО файла: разрезка не должна читать свои же куски.
- L60 `split(path=None, log=print, apply=True)`
- L115 `repack(path=None, cap=None, log=print, apply=True)` — Переложить строки суток по частям, не переступая порог размера.
- L184 `main()`

## research/dca_paper/tail.py · 308 строк

Хвост ленты, продолженный серединой стакана: ПРАВИЛО книги.

- L58 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L59 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L72 `ROOT_B1 = D6.ROOT_B1`
- L74 `BARS_CACHE = os.path.join(os.path.dirname(os.path.ab…` — Каталог кэша минутных баров для прогонов книг (в git не идёт)
- L75 `HOUR = 3600.0`
- L76 `MINUTE = 60.0`
- L79 `book_minute_bars(root, sym, t0, t1, log=None)` — Минутные бары по СЕРЕДИНЕ стакана в окне `[t0, t1]`.
- L110 `class TailBars` — Бары ленты, продолженные серединой стакана ПОСЛЕ последнего принта.
  - L125 `TailBars.__init__(self, root=ROOT_B1, log=None, remote=None, cache=None)`
  - L145 `TailBars.hours_of(t0, t1)`
  - L152 `TailBars.bars(self, sym, t0, t1)`
  - L189 `TailBars.record_end(self)` — Докуда доходит ЗАПИСЬ: момент последнего такта сборщика.
  - L209 `TailBars.stats(self)` — Числа правила: их печатает отчёт, а не пересказ прогона.
- L222 `apply(recs, last_tape, last_book=None)` — Разметить исходы хвостом и не пустить ВХОД из котировки.
- L280 `CUT_NO_BOOK = 'книги в хвосте нет вовсе'` — Причины, по которым позиция остаётся оборванной ПОСЛЕ правила хвоста. Объявлены строками один раз: два дослов…
- L281 `CUT_BOOK_SHORT = 'книга кончилась раньше планового конца'`
- L282 `CUT_BOOK_HOLE = 'книга есть, но не в окне этой позиции'`
- L283 `CUT_UNKNOWN = 'причина не измерена'`
- L286 `cut_reason(r, last_tape, last_book)` — Почему эта позиция осталась оборванной, когда хвост уже применён.

## research/dca_paper/tail_screen.py · 495 строк

Портрет хвоста коротких книг: что общего у минусовых сделок.

- L52 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L53 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L65 `ART = 'DCA-tail-screen'`
- L66 `PERMS = 200`
- L67 `HIGH_LEV = 15.0`
- L68 `QUANT = 5`
- L69 `TAIL_EXITS = ('пол', 'ликвидация')`
- L70 `SUMMARY_DIR = WV.SUMMARY_DIR`
- L71 `HOUR = 3600.0`
- L73 `RULERS = tuple(dict.fromkeys(S.BOOKS.values()))` — Линейки коротких книг: безопасная (пол 0.10) и оптимальная (пол 0.50).
- L76 `FEATURES = (('spread_bp', 'спред, б.п.', 'стакан')…` — Признаки объявлены ДО просмотра — (ключ, подпись, откуда).
- L115 `_f(x)`
- L127 `_med(xs)`
- L132 `features_of(rec, leg, hours)` — Портрет ОДНОГО решения — признаки момента входа и суток до него.
- L197 `is_tail(rec)`
- L201 `quintile_spread(x, y, q=QUANT, seed=11)` — Доля хвоста в верхнем квинтиле признака минус в нижнем.
- L222 `perm_share(x, y, spread, perms=PERMS, seed=7)` — Доля перестановок меток, давших разрыв не меньше наблюдаемого.
- L236 `screen(rows, perms=PERMS)` — Таблица скрина по признакам: разрыв квинтилей и его нуль.
- L272 `portrait(rows, k=20)` — Худшие сделки окна и ранг каждого их признака среди всех сделок.
- L310 `run(perms=PERMS, log=print, summary_dir=None, mem_limit=None)`
- L349 `_p(x, d=1)`
- L353 `_v(x)`
- L364 `_table(rows, perms)`
- L396 `report(s)`
- L472 `publish(name)`
- L478 `main(argv=None)`

## research/dca_paper/wave.py · 309 строк

Волна рынка и охрана рынком — ОДНА библиотека для книг и замеров.

- L28 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L29 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L33 `SUMMARY_DIR = os.path.join(ROOT, 'research', 's8_loop…`
- L34 `HOUR = 3600.0`
- L35 `PROXY = SWV.PROXY`
- L36 `MIN_PROXY = SWV.MIN_PROXY`
- L37 `GUARD_EXIT = 'рынок'`
- L40 `class Hours` — Часовые сводки по имени с оглядкой назад — файл дня читается раз.
  - L43 `Hours.__init__(self, root=SUMMARY_DIR)`
  - L49 `Hours._load(self, sym, day)`
  - L71 `Hours.row(self, sym, ts)` — Сводка часа, в который попадает момент `ts`.
  - L81 `Hours.back(self, sym, ts, n)` — Сводки n предыдущих часов, старые сначала; пропуски — None.
- L86 `class Market` — Цены из часовых сводок: ход имени, волна прокси-имён, β до входа, час срабатывания охраны.
  - L90 `Market.__init__(self, hours=None, proxies=PROXY, min_proxy=MIN_PROXY, …`
  - L110 `Market.px(self, sym, ts)`
  - L118 `Market.move(self, sym, t0, t1)`
  - L122 `Market.wave(self, t0, t1)` — Средний ход прокси-имён за [t0, t1]; меньше MIN_PROXY цен — нет.
  - L145 `Market.beta_pre(self, sym, at, n=72, min_n=48)` — β и ρ имени к волне по часовым доходностям ДО входа.
  - L166 `Market.k_star(self, at, pct, kmax, down=False)` — Первый час k ≤ kmax, к концу которого волна с входа ≥ pct % (`down` — зеркало для длинной стороны: волна ≤ −p…
- L193 `path_of(rec)` — Путь позиции по часам из отметок ядра: {k: pnl долей маржи}.
- L222 `exit_px_of(rec, pnl, end_ts)` — Цена, при которой позиция стоит `pnl` долей маржи, — из ЗАПОЛНЕНИЙ.
- L255 `guard_record(rec, k, why=GUARD_EXIT)` — Та же запись, закрытая на отметке часа k: pnl ядра, срез отметок.
- L277 `apply_guard(recs, pct, mkt, kmax, why=GUARD_EXIT, down=False)` — Охрана рынком над записями ОДНОЙ книги.

## research/dca_paper/wave_guard.py · 488 строк

Охрана рынком для коротких книг h24: концентрация, состав выходов, депозиты, равенство ядру.

- L34 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L35 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L51 `ART = 'DCA-wave-guard'`
- L52 `SEEDS = P.SEEDS`
- L53 `MAIN_DEP = P.MAIN_DEP`
- L54 `SAMPLE = 150`
- L55 `HOUR = 3600.0`
- L56 `EPS = 1.0 / HOUR`
- L61 `KS = tuple(range(1, R.H24_HOLD_H))` — Контрольные точки — ДВЕ на каждый час: за секунду до границы (последний бар часа — тот же, что у почасовой от…
- L62 `CKPT_OFFS = tuple((x for k in KS for x in (k - EPS,…`
- L63 `EXIT_LABEL = 'рынок'`
- L64 `DAY_MIN_USD = 50.0`
- L65 `TAIL_EXITS = T.TAIL_EXITS`
- L66 `BOOK_KEYS = P.BOOK_KEYS`
- L69 `wave_axis()` — Значения оси волны — ТЕ ЖЕ, что объявлены в `path_screen.AXES`.
- L77 `middle(vals)` — Середина объявленной оси — порог книги-сестры, не лучшая ячейка.
- L83 `wo3(days)` — Сумма дней и сумма без трёх лучших: (всего $, без 3 $, [лучшие дни]).
- L93 `day_diff(base_days, rule_days, min_usd=DAY_MIN_USD)` — Разница по дням: где правило добавило и где отняло.
- L109 `tails_of(stats_cell)`
- L114 `evaluate(cache, views, ctx, launch, seeds=SEEDS, now=None, log=…`
- L154 `sample_keys(cache, n)` — Ровно n решений, равномерно по времени, из закрытых с отметками.
- L167 `compare_ckpt(fresh, cache, ks=KS, tol=1e-09)` — Сверка реплея с контрольными точками против записей кэша.
- L227 `lag_stats(lag)` — Цена задержки на один бар: медиана, среднее, края, доля ненулевых.
- L239 `faithfulness(cache, legs_, sample=SAMPLE, log=print)` — Реплей выборки решений с контрольными точками и сверка с кэшем.
- L254 `run(seeds=SEEDS, sample=SAMPLE, log=print, summary_dir=None, me…`
- L290 `_pp(x, d=1)`
- L294 `_p(x, d=0)`
- L298 `_usd(x)`
- L302 `_cell_table(s, y, cell)`
- L331 `_deposits_table(s, cell)`
- L346 `_days_table(cell, books)`
- L364 `_faith_text(f)`
- L389 `_diffs_text(f)`
- L410 `_lag_text(lg)`
- L422 `report(s)`
- L465 `publish(name)`
- L471 `main(argv=None)`

## research/dca_paper/what_if_short.py · 313 строк

Что было бы с короткими и общими книгами при двух правилах (владелец 25.10: «если поменять эти правила, как п…

- L34 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L35 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L47 `OUT = os.path.join(HERE, 'out')`
- L48 `REPORT = os.path.join(OUT, 'WHATIF-short.md')`
- L49 `LATEST = os.path.join(OUT, 'whatif_short.json')`
- L50 `PAUSE_H = 24.0`
- L51 `LEV_CAP = 10.0`
- L52 `TRIGGER_EXITS = NP.TRIGGER_EXITS`
- L53 `MEM_LIMIT_MB = 3000`
- L54 `H24_BOOKS = ['safe_h', 'optimal_h', 'aggr_h']`
- L55 `PAIR_BOOKS = ['pair_safe', 'pair_optimal', 'pair_agg…`
- L56 `VARIANTS = ('book', 'pause', 'cap', 'both')`
- L57 `VARIANTS_NOCAP = ('book', 'pause')`
- L58 `NULL_SEEDS = 20`
- L59 `VARIANT_RU = {'book': 'как есть', 'pause': f'пауза {…`
- L63 `capped_cache(cache, log)` — Кэш коротких, где позиции с плечом > LEV_CAP пересчитаны ядром с потолком (`lev_cap_branch.ensure` — тот же к…
- L77 `cache_rulers(cache)`
- L81 `h24_packed(cache, books, launch, now, log)` — Записи коротких книг после возраста и охраны — как в прогоне.
- L91 `pair_packed(short_cache, books, launch, now, ctx, log)` — Записи общих счетов после гейта, возраста и охраны — как в `run_pair.run`.
- L110 `pause_rows(recs, bk, dep, now, log)` — Касса книги с паузой: записи снимаются по одной (как `name_pause.sister`), триггер и запрет — только у КОРОТК…
- L132 `null_rows(recs, bk, dep, now, ctx, k, fwd_ts, seeds=NULL_SEEDS)` — Нуль паузы: снять k СЛУЧАЙНЫХ коротких записей (столько же, сколько сняла пауза) на `seeds` зёрнах → список (…
- L149 `null_summary(nulls, pause_usd, pause_fwd)`
- L160 `plain_rows(recs, bk, dep, now)`
- L166 `stats(rows, bk, dep, ctx, since=None, until=None)`
- L179 `run(books_h24, books_pair, deps, log=print, now=None, do_pair=T…`
- L237 `pct(x)`
- L241 `usd(x)`
- L245 `null_text(z)`
- L253 `report(r)`
- L279 `main(argv=None)`

## research/f1_carry/carry.py · 169 строк

F1 — carry на funding. Ядро расчёта.

- L42 `weights(score, width)` — Веса книги: верхняя доля `width` в лонг, нижняя в шорт.
- L69 `position_return(w, log_ret)` — Доходность позиции из накопленного логарифмического приращения.
- L93 `decompose(w, price_fwd, funding_fwd)` — PnL книги слагаемыми и по ногам.
- L134 `robust(v, how='median')`
- L145 `share_positive(v)`
- L150 `tail_ratio(v)` — Отношение худшего периода к медианному по модулю. Критерий §8.3 п. 8.

## research/f1_carry/report.py · 157 строк

F1 — отчёт по артефакту прогона.

- L16 `OUT = os.path.join(os.path.dirname(os.path.ab…`
- L19 `bp(x, d=1)`
- L23 `f(x, d=2)`
- L27 `main()`

## research/f1_carry/run.py · 405 строк

F1 — книга carry и разложение её PnL. Прогон.

- L53 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L54 `RESEARCH = os.path.dirname(HERE)`
- L55 `OUT = os.path.join(HERE, 'out')`
- L56 `A1 = os.path.join(RESEARCH, 'a1_universe', '…`
- L70 `STEP = '1h'`
- L71 `BARS_PER_DAY = 24`
- L74 `KS = (7, 14)` — Сетка §4 спеки 04. Объявлена до прогона и НЕ РАСШИРЯЕТСЯ.
- L75 `HS = (5, 10)`
- L76 `WIDTHS = {'decile': 0.1, 'quintile': 0.2}`
- L78 `GRID_START = '2022-07-01'`
- L79 `GRID_END = '2026-06-01'`
- L80 `REBALANCE_STEP_DAYS = 1`
- L81 `CHUNK_DAYS = 90`
- L83 `MIN_ASSETS = 30`
- L84 `MIN_FORWARD_BARS = 1`
- L85 `MAX_DROPPED_WEIGHT = 0.05`
- L88 `rebalance_dates(start, end, step_days)`
- L95 `forward_price(R, i_t, i_end)` — Сумма побарных доходностей за `[i_t, i_end)` по каждому активу.
- L112 `run_date(at, grid, PX, cols, live, funding)` — Одно сечение: оценки по всем k, форварды по всем h, книга по сетке.
- L174 `process_chunk(con, dates, liq, universe, funding, interval)`
- L206 `summarize(rows, hs)` — Сводка по сетке: медианы слагаемых, доли, посылки §8.1.
- L261 `main()`

## research/f2_traps/concentration.py · 249 строк

Замер к вопросу владельца: спасает ли стоп книгу carry?

- L52 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L53 `RESEARCH = os.path.dirname(HERE)`
- L54 `OUT = os.path.join(HERE, 'out')`
- L55 `F1 = os.path.join(RESEARCH, 'f1_carry', 'out…`
- L63 `KS = (7, 14)`
- L64 `HS = (5, 10)`
- L65 `WIDTHS = {'decile': 0.1, 'quintile': 0.2}`
- L67 `WORST_N = 10`
- L68 `STOPS = (0.5, 0.3, 0.2, 0.1)`
- L69 `DD_LIMIT = 0.2`
- L72 `load_vectors(tag)`
- L86 `arr(d, key)`
- L91 `leg_pnl(w, price, fund, stop=None)` — Вклад каждой ноги в результат книги, с обрезанием или без.
- L113 `main()`

## research/f2_traps/extremes.py · 140 строк

Проверка крайних ног: настоящее движение рынка или дефект архива?

- L32 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L33 `RESEARCH = os.path.dirname(HERE)`
- L34 `OUT = os.path.join(HERE, 'out')`
- L35 `F1 = os.path.join(RESEARCH, 'f1_carry', 'out…`
- L40 `KS = (7, 14)`
- L41 `HS = (5, 10)`
- L42 `WIDTHS = {'decile': 0.1, 'quintile': 0.2}`
- L43 `TOP = 25`
- L46 `load_vectors(tag)`
- L60 `arr(d, key)`
- L65 `main()`

## research/f2_traps/report.py · 166 строк

F2 — отчёт по артефакту прогона. Зависимостей не имеет намеренно.

- L12 `OUT = os.path.join(os.path.dirname(os.path.ab…`
- L15 `bp(x, d=1)`
- L19 `f(x, d=3)`
- L23 `money(x)`
- L27 `main()`

## research/f2_traps/run.py · 291 строк

F2 — ловушки раздела 5 спеки 04. Прогон.

- L40 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L41 `RESEARCH = os.path.dirname(HERE)`
- L42 `OUT = os.path.join(HERE, 'out')`
- L43 `A1 = os.path.join(RESEARCH, 'a1_universe', '…`
- L44 `F1 = os.path.join(RESEARCH, 'f1_carry', 'out…`
- L56 `KS = (7, 14)`
- L57 `HS = (5, 10)`
- L58 `WIDTHS = {'decile': 0.1, 'quintile': 0.2}`
- L60 `BETA_WINDOW = 26`
- L61 `DELIST_HORIZON = 30`
- L62 `CAPITAL = 20000`
- L63 `MAX_TURNOVER_SHARE = 0.05`
- L64 `TOLERANCE = 1e-09`
- L67 `load_vectors(tag)`
- L83 `bybit_delist_days(universe)` — Дата снятия с торгов **на площадке исполнения**, по активу.
- L119 `as_array(d, key)`
- L124 `main()`

## research/f2_traps/traps.py · 180 строк

F2 — ловушки раздела 5 спеки 04. Ядро расчёта.

- L29 `market_return(price_fwd)` — Доходность равновзвешенной волны за период: среднее по сечению.
- L43 `beta(book, market)` — МНК-наклон доходности книги на доходность волны.
- L66 `rolling_beta(book, market, window)` — β на скользящих окнах: одно число скрывает смену режима.
- L81 `near_delisting(names, weights, last_day, at, days=30)` — Доля гросса книги в активах, снимаемых с торгов в ближайшие `days`.
- L108 `regime_change(counts_form, counts_hold, days_form, days_hold, t…` — Доля веса, у которой частота начислений сменилась между окнами.
- L134 `weighted_share(weights, flags)` — Доля гросса книги, приходящаяся на помеченные активы.
- L143 `leg_stat(names, weights, values, side)` — Медиана величины по одной ноге книги. `side`: +1 лонг, −1 шорт.
- L152 `capacity(weights, turnover, names, capital, max_share=0.05)` — Капитал, при котором нога упирается в оборот актива.

## research/f3_nulls/carry_nulls.py · 115 строк

F3 — нулевые модели раздела 7 спеки 04. Ядро расчёта.

- L48 `permuted(score, rng)` — Нуль 1: оценки перемешаны между активами внутри сечения.
- L58 `random_scores(score, rng)` — Нуль 3: случайная книга той же ширины.
- L70 `align_by_name(names_to, names_from, values)` — Значения `values`, разложенные по именам `names_to`.
- L87 `percentile(values, q)`
- L99 `sigmas_from(value, samples)` — Расстояние от среднего распределения зёрен, в его сигмах.

## research/f3_nulls/report.py · 135 строк

F3 — отчёт по артефакту прогона. Зависимостей не имеет намеренно.

- L12 `OUT = os.path.join(os.path.dirname(os.path.ab…`
- L15 `bp(x, d=1)`
- L19 `pct(x, d=1)`
- L23 `f(x, d=1)`
- L27 `main()`

## research/f3_nulls/run.py · 227 строк

F3 — нулевые модели раздела 7 спеки 04. Прогон.

- L28 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L29 `RESEARCH = os.path.dirname(HERE)`
- L30 `OUT = os.path.join(HERE, 'out')`
- L31 `F1 = os.path.join(RESEARCH, 'f1_carry', 'out…`
- L43 `KS = (7, 14)`
- L44 `HS = (5, 10)`
- L45 `WIDTHS = {'decile': 0.1, 'quintile': 0.2}`
- L47 `SEEDS = 10`
- L48 `SHIFTS = (180, 270, 365, 450, 545, 640, 730, 200…`
- L49 `TOLERANCE = 1e-09`
- L52 `load_vectors(tag)`
- L66 `arr(d, key)`
- L71 `book_series(vec, days, k, h, width, mode=None, seed=None, shift…` — Ряд брутто книги по непересекающимся датам.
- L107 `main()`

## research/factory/agents.py · 776 строк

Реестр автономной системы: конвейер из шагов, часть которых ведёт модель, а часть — код.

- L34 `BILINGUAL = ('title', 'plain', 'reads', 'writes', '…` — Поля, обязательные на обоих языках. Приписать шаг и забыть перевод — молчаливый отказ: страница показала бы а…
- L44 `PIPELINE = [{'key': 'runner', 'kind': 'mech', 'mod…` — Конвейер в ПОРЯДКЕ исполнения. `kind`: "role" — шаг ведёт модель, "mech" — шаг механический, кода достаточно.…
- L576 `BOUNDARIES = [{'what': 'exchange keys and the live e…` — Чего не касается НИ ОДИН агент. Это не удобство, а граница взрыва: автономную сессию нельзя остановить посред…
- L624 `RISKS = [{'title': 'agents write plausible text…` — Отказы, которые такая схема создаёт САМА. Названы до постройки: то, что названо заранее, ловится дешевле.
- L688 `pipeline()` — Конвейер в порядке исполнения.
- L693 `roles()` — Шаги, которые ведёт модель.
- L698 `mech()` — Шаги механические — кода достаточно.
- L703 `by_key(key)`
- L710 `missing_translations()` — Записи без русской половины — для теста полноты.
- L736 `tools(key)` — Разрешённые роли инструменты. Пусто — значит не объявлены.
- L754 `DEFAULT_MODEL = 'opus'` — Модель и усилие роли — НАСТРОЙКА, а не умолчание среды. До этого запускалка не передавала ни того, ни другого…
- L755 `DEFAULT_EFFORT = 'high'`
- L758 `model_of(key)`
- L763 `effort_of(key)`
- L768 `fallback_of(key)` — Запасная модель роли. Пусто — отката нет.

## research/factory/asks.py · 169 строк

Чего система ждёт ОТ ВЛАДЕЛЬЦА — журнал и его состояние.

- L25 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L26 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L27 `ASKS = 'asks.jsonl'`
- L28 `MIN_WHAT = 20`
- L29 `MIN_WHY = 40`
- L32 `key_of(what)` — Ключ просьбы: одна и та же просьба не задаётся дважды.
- L38 `read(out)` — Строки журнала. Битая строка считается, а не глотается.
- L56 `append(out, rec)`
- L62 `record(out, items, src)` — Записать просьбы роли. Возвращает число НОВЫХ.
- L93 `done(out, ask_id, note='')` — Закрыть просьбу словом владельца. Отдельная запись, не правка.
- L104 `checked(path, root=ROOT)` — Проверка просьбы: (есть ли ответ, чем проверено).
- L117 `state(out, root=ROOT, now=None)` — Просьбы с состоянием, свежие первыми.
- L147 `main(argv=None)`

## research/factory/candidate.py · 248 строк

Реплей одного кандидата: строка параметров → сделки книги.

- L33 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L34 `RESEARCH = os.path.dirname(HERE)`
- L45 `DAY = 86400.0`
- L50 `RR_LO_MAX = 1.5` — Полоса отношения: «низкое» и «высокое» — те же края, которыми живут книги sit_lo и sit (потолок 1.5 против по…
- L51 `RR_HI_MIN = 2.0`
- L54 `passes(lg, rule)` — Проходит ли нога гейты правила (без учёта мест и согласия).
- L80 `agreed_keys(legs)` — Ключи (цель, час, имя, сторона), которые выбрали ОБЕ руки.
- L101 `order_value(lg, rule)` — Чем меряется место в очереди за слотом.
- L115 `weight(lg, rule)` — Вес ноги в дневном итоге по правилу размера.
- L147 `simulate(legs, outs, rule)` — Сделки книги кандидата.
- L206 `geometry(rule)` — Ось геометрии → тройка (стоп, тейк, предел возраста) турнира.
- L218 `with_geometry(rule)` — Правило плюс поля геометрии, которых ждёт `simulate`.
- L226 `daily_net(trades)` — День выхода → взвешенный нетто книги в б.п. гросса.
- L243 `trade_counts(trades)`

## research/factory/ceiling.py · 735 строк

Потолок заявки: стоит ли её вообще объявлять.

- L128 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L129 `RESEARCH = os.path.dirname(HERE)`
- L130 `ROOT = os.path.dirname(RESEARCH)`
- L139 `OUT = os.path.join(HERE, 'out')`
- L140 `JOURNAL = 'ceilings.jsonl'`
- L142 `PASS = 'pass'`
- L143 `CLOSED = 'closed'`
- L144 `UNDET = 'undetermined'`
- L155 `MIN_TRADES_IN_WINDOW = 10` — --- пороги. Объявлены ДО расчёта и после него не смягчаются ---------- Минимум сделок задан СКОРОСТЬЮ, а не а…
- L156 `MIN_TRADES_PER_DAY = MIN_TRADES_IN_WINDOW / float(PL.WINDOW_…`
- L163 `MAX_CORR = 0.95` — Предел связи. При связи 0.95 пара книг несёт эффективное `N = 2 / (1 + 0.95) = 1.03`: второй кандидат добавля…
- L167 `MIN_PAIR_DAYS = 3` — Столько же общих суток, сколько требует `ledger.effective_n`: пара, которую пул не берёт в свой знаменатель,…
- L190 `MIN_ACTIVE_SHARE = SB.MIN_DAYS / float(PL.IDLE_D)` — --- измеримость ФОРМЫ (решение владельца 2026-09-02) ----------------- Главный критерий владельца — устойчиво…
- L195 `read_run(path)` — Артефакт суточного прогона или причина, по которой его нет.
- L214 `_days(obj)` — Дневной ряд из артефакта: ключ дня — ЧИСЛО, а не строка.
- L241 `record_days(run)` — Длина ЗАПИСИ в сутках из артефакта — знаменатель измеримости.
- L263 `pair_corr(a, b, min_days=MIN_PAIR_DAYS)` — Связь дневных денег двух книг по ОБЩИМ суткам.
- L282 `pair_eff_n(a, b)` — Эффективное `N` пары книг — тем же `effective_n`, что у отчёта.
- L288 `counted_by_pool(daily)` — Считает ли пул этот дневной ряд вовсе.
- L300 `pool_eff_n(live, pending=None, key='pending')` — Эффективное `N` ПУЛА — с заявкой или без неё.
- L317 `_res(verdict, why, **kw)`
- L323 `judge(run, min_tpd=MIN_TRADES_PER_DAY, max_corr=MAX_CORR, min_p…` — Вердикт потолка по артефакту суточного прогона.
- L514 `journal_path(base=None)`
- L518 `read_journal(base=None)` — События потолка и число НЕразобранных строк — как у реестра.
- L541 `record(res, at=None, base=None)` — Дописать вердикт в журнал потолка. Причина отказа или None.
- L576 `_num(x, fmt='{:+.3f}')` — Величина, которой НЕТ, — прочерк, а не ноль: ноль означает «измерено и равно нулю».
- L582 `write_report(path, res, log=print)`
- L693 `publish(log=print)` — Публикация — часть прогона, а не отдельный шаг: шаг, который можно забыть, рано или поздно забывают (урок D1).
- L704 `main(argv=None)`

## research/factory/cycle.py · 309 строк

Суточный круг фабрики: один шаг за вызов.

- L36 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L37 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L38 `OUT = os.path.join(HERE, 'out')`
- L42 `STOP = os.path.join(OUT, 'STOP')`
- L46 `MAX_ROLE_RUNS_PER_DAY = 12` — Предел прогонов РОЛЕЙ за сутки. Ролей в круге стало четыре (разведчик, брифер, предлагающий, строитель); запа…
- L52 `MAX_MECH_RUNS_PER_DAY = 3` — Предел попыток МЕХАНИЧЕСКОГО шага за сутки. Модель он не зовёт, но судья читает бары часами: падающий шаг без…
- L59 `MAX_TRIES_PER_STEP = 3` — Предел попыток ОДНОГО шага за сутки — общий для ролей и механики. Исчерпав его, шаг ПРОПУСКАЕТСЯ, а не остана…
- L61 `START_HOUR = 2` — Час UTC, раньше которого круг не начинается.
- L82 `CIRCLE = [('scout', 'role', None, None), ('brief…` — Круг в порядке исполнения: ключ, вид, чем запускается, чем доказано. ПОРЯДОК ВЫВЕДЕН ИЗ ДАННЫХ, а не из красо…
- L108 `GATES = {'build': lambda out: _build_ready(out)}` — Шаг, у которого есть условие: без него шаг пропускается молча, но строкой в выводе, а не тишиной.
- L111 `_build_ready(out)`
- L122 `AFTER = {'ceiling': 'factory-day-1m.json', 'dec…` — Шаг → артефакт, который он читает. Пусто — входа нет (шаг читает журналы и хранилище, а не продукт соседа).
- L134 `day_of(ts)`
- L138 `done_today(key, kind, proof, rows, now)` — Шаг сделан сегодня? Роль судится журналом, механика — артефактом.
- L167 `launch(key, kind, argv, log=print)` — Запустить шаг ОТЦЕПЛЕННО и вернуть номер процесса.
- L202 `main(argv=None)`

## research/factory/declare.py · 166 строк

Шаг объявления: заявка, прошедшая потолок, попадает в реестр.

- L32 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L39 `OUT = os.path.join(HERE, 'out')`
- L40 `DAY = 86400.0`
- L43 `_day(ts)`
- L47 `read_json(path)`
- L57 `gate(ceil, prop, run_at, now, state, ceil_at=None)` — Можно ли объявлять. Возвращает (правило, причина отказа).
- L107 `main(argv=None)`

## research/factory/horizon.py · 424 строк

Горизонт цели в листе сечения: что лист НЕСЁТ и как из этого ноги.

- L50 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L51 `RESEARCH = os.path.dirname(HERE)`
- L59 `SHEETS = os.path.join(RESEARCH, 's8_loop', 'out'…` — Журнал листов сечения. Путь живёт ЗДЕСЬ и один: суточный прогон, объявление и приёмка обязаны смотреть в один…
- L66 `BASE_TARGET = 'fwd_4h'` — Базовая цель — та, которую читает `tournament.legs_from_sheets` без всякого перевода полей. Ноги старого обра…
- L72 `CANON = ('fwd', 'fwd_z', 'mae', 'mfe', 'mae_q',…` — Канонические имена, которых ждёт `tournament._leg`. Перечислены здесь затем, чтобы вид строки под другой гори…
- L78 `FIELDS = {'fwd_4h': {'fwd': 'fwd', 'fwd_z': 'fwd…` — Поля горизонта в строке листа. Имена 24 ч — дословно те, которые задание велит роли `fix` дописать в `scan_sh…
- L87 `REQUIRED = ('fwd', 'mae', 'mfe')` — Без этих трёх цели в строке нет вовсе: `_leg` вернул бы None, а подставить их неоткуда — соседний горизонт ес…
- L93 `TAIL_RECORDS = 24` — Сколько последних листов читается, чтобы ответить, что лист несёт СЕЙЧАС. Число диагностическое: решение прин…
- L94 `TAIL_STEP = 1 << 20`
- L95 `TAIL_MAX = 64 << 20`
- L98 `_tn()` — Турнир политик — ленивым импортом (см. шапку модуля).
- L109 `leg_target(lg)` — Горизонт ноги. Нога без поля — базовая: она читала его поля.
- L116 `row_caps(row)` — Что несёт ОДНА строка листа: цель → (порядок в σ, квантили).
- L135 `record_caps(rec)` — Что несёт один ЛИСТ: цель → {строк, порядок в σ, квантили}.
- L156 `_tail_lines(path, n)` — Последние `n` полных строк файла. (строки, причина пустоты).
- L188 `sheet_caps(path, tail=TAIL_RECORDS)` — Что лист сечения несёт СЕЙЧАС — по содержимому, а не по константе.
- L236 `targets_of(caps)` — Цели, которые лист несёт. Нет разбора — объявленный образец.
- L252 `phrase(caps)` — Фраза о листе, ВЫВЕДЕННАЯ из чисел, а не стоящая рядом с ними.
- L273 `report_lines(caps)` — Таблица «что несёт лист» для отчёта суточного прогона.
- L302 `_view(row, target)` — Строка листа глазами ОДНОЙ цели, или None.
- L322 `_records(paths, log=print)` — Листы журнала по порядку. Битая строка пропускается молча — так же, как её пропускает существующий загрузчик.
- L341 `_legs_for(paths, target, TN, log=print)` — Ноги ОДНОЙ небазовой цели тем же `_leg`, что у базовой.
- L363 `_order(g)` — Очередь ног — та же, что у существующего загрузчика, плюс горизонт последним ключом: при одном горизонте поря…
- L372 `legs_from_sheets(paths, caps=None, log=print, stats=None)` — Ноги ВСЕХ целей, которые несёт лист.
- L408 `supply_gap(caps, stats)` — Цель есть в листе, а ног из неё ноль — причина отказа или None.

## research/factory/ledger.py · 204 строк

Реестр испытаний фабрики — журнал событий, а не таблица состояний.

- L30 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L31 `LEDGER = 'ledger.jsonl'`
- L33 `DECLARE = 'declare'`
- L34 `RETIRE = 'retire'`
- L35 `LANES = ('selected', 'control')`
- L38 `path(base=None)`
- L42 `read(base=None)` — События реестра и число НЕразобранных строк.
- L71 `state(rows)` — Состояние кандидатов по журналу: id → запись.
- L97 `active(st)`
- L101 `retired(st)`
- L105 `_append(row, base=None)`
- L112 `declare(cid, rule, lane, seed=None, at=None, base=None, source=…` — Объявить кандидата. Возвращает причину отказа или None.
- L134 `retire(cid, why, at=None, base=None)`
- L144 `_now()`
- L148 `spent(st)` — Сколько испытаний потрачено — по полосам и всего.
- L163 `effective_n(series)` — Эффективное число испытаний по попарной связи дневных денег.
- L196 `_corr(xs, ys)`

## research/factory/live_books.py · 259 строк

Правило кандидата → ЖИВАЯ бумажная книга.

- L54 `DIR_MARK = '_c_'` — Каталог книги кандидата: `model_c_<ключ>`. Префикс `model_` обязателен (правило `books.MAIN_DIR`) — в демо-пр…
- L55 `DIR_PREFIX = 'model' + DIR_MARK`
- L59 `SLOTS_PER_WIDTH = 2` — Ситуационная книга держит места ПО СТОРОНАМ (реплей `simulate` считает `width` на сторону), поэтому мест у кн…
- L62 `SIZING = {'equal': None, 'risk': 'fixed_risk', '…` — Ось «размер» реестра → имя правила кассы (`trades.account`).
- L65 `RR_BAND = {'none': (0.0, None), 'lo': (0.0, 1.5),…` — Ось «полоса отношения» → пара (пол, потолок) для гейта сканера.
- L82 `LIVE_LANES = ('selected',)` — Кому заводится ЖИВАЯ книга (решение владельца 2026-09-02): «не для всех кандидатов, а только для тех, кто про…
- L85 `rule_gap(rule)` — Чем живая машинерия сегодня не умеет это правило, или None.
- L107 `gap(rec)` — Почему кандидату НЕ заводится живая книга, или None.
- L124 `book_of(cid, rec, describe=None)` — Запись книги для `books_extra.json` или (None, причина).
- L187 `build(state, describe=None)` — Реестр испытаний → (книги, пропущенные с причинами).
- L204 `write(path, books, log=None)` — Атомарно записать `books_extra.json`.
- L223 `KEY_CHARS = set('abcdefghijklmnopqrstuvwxyz01234567…` — Ключ кандидата: только эти знаки (см. `book_of`). Набор служит и отличителем архива от живого каталога в `dro…
- L226 `dropped_dirs(root, main, keys)` — Каталоги книг кандидатов на диске, которых НЕТ в составе.

## research/factory/mech_queue.py · 341 строк

Очередь МЕХАНИК: заявки, которых движок ещё не умеет.

- L25 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L26 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L27 `QUEUE = 'mechanisms.jsonl'`
- L28 `TASK = 'build_task.md'`
- L29 `TASK_PREV = 'build_task-prev.md'`
- L30 `MARK = '<!-- механика: %s -->'`
- L33 `key_of(title)`
- L38 `DIR_PREFIX = 'research/mech_'`
- L41 `dir_of(mid)` — Каталог механики. Выводится МАШИНОЙ из ключа, и это не вкус.
- L59 `read(out)`
- L76 `append(out, rec)`
- L82 `queue(out, prop, src='propose')` — Поставить механику из заявки. Возвращает ключ либо None.
- L110 `mark(out, ev, mid, note='')` — Отметить механику: `given` (отдана), `built`, `blocked`.
- L116 `state(out)` — Механики со состоянием, старые первыми (очередь, а не стопка).
- L145 `pending(out)` — Механики, которых строитель ещё не брал и которые не закрыты.
- L151 `task_id(path)` — Чья механика лежит в задании. Нет метки — задание рукописное.
- L164 `task_text(rec)` — Задание строителю из заявки. Слова заявки, а не мой пересказ.
- L210 `write_task(out, rec)` — Положить задание строителю. Прежнее не теряется, а отходит.
- L221 `STATE = 'mech_task.json'`
- L224 `write_state(out, decided, mid=None, note='')` — След шага круга: что решено СЕГОДНЯ.
- L242 `build_ready(out)` — Есть ли ЧТО строить: задание машины, ещё не закрытое.
- L255 `main(argv=None)`

## research/factory/mech_run.py · 76 строк

Обёртка механического шага круга: прогон и ТЕРМИНАЛЬНАЯ строка журнала.

- L26 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L31 `out_dir()` — Каталог журнала. Подменяется переменной среды — как у роли.
- L36 `main(argv=None)`

## research/factory/pool.py · 254 строк

Пул кандидатов: сколько объявлять и кого отставлять.

- L46 `CAP = 100`
- L47 `CONTROL_SHARE = 0.25`
- L48 `PER_DAY = 5`
- L49 `WINDOW_D = 10`
- L50 `IDLE_D = 30`
- L51 `DAY = 86400.0`
- L60 `MIN_MED_DAY = 0.0` — --- пороги формы ----------------------------------------------------- Обычный день не вправе быть отрицатель…
- L68 `MAX_BITE = 10.0` — Худший день не глубже десяти обычных прибыльных. Число не выдумано и не подобрано: критерий 8 спеки 04 объяви…
- L72 `MAX_DAY_NO = 100000` — Ключ дневного ряда — номер суток от эпохи. Больше этого — секунды, а не сутки (сто тысяч суток от эпохи это 2…
- L75 `plan_batch(n_active, n_control_active, want, cap=CAP, share=CON…` — Сколько отобранных и сколько случайных объявить сейчас.
- L96 `day_no(t, day=DAY)` — Момент в СЕКУНДАХ → номер суток, то есть ключ дневного ряда.
- L101 `days_of(daily)` — Ключи дневного ряда — и громкий отказ, если это не сутки.
- L125 `window_net(daily, now, window_d=WINDOW_D, day=DAY)` — Сумма нетто за последние `window_d` СУТОК и число дней с записью.
- L141 `split_forward(daily, declared_at, day=DAY)` — Дневной ряд книги → (форвард, реплей по прошлому).
- L164 `shape_why(daily, declared_at, min_med=MIN_MED_DAY, max_bite=MAX…` — Причина вылета ПО ФОРМЕ или None.
- L203 `should_retire(daily, now, null_median, declared_at, window_d=WI…` — Причина вылета кандидата или None.
- L237 `sweep(state, daily_by_id, now, null_median, **kw)` — Кого отставить сейчас — по всем живым кандидатам разом.

## research/factory/probe_env.py · 105 строк

Что нужно запускалке ролей, и чего на этой машине нет.

- L23 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L24 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L27 `line(name, ok, note='')`
- L32 `main()`

## research/factory/publish_build.py · 156 строк

Опубликовать то, что построила роль строителя.

- L27 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L28 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L29 `REPORT = os.path.join(HERE, 'out', 'build.json')`
- L40 `ALLOWED_PREFIX = 'research/factory/'` — Публиковать можно только СВОЙ каталог: путь наружу означает не опечатку, а попытку, и белый список публикации…
- L43 `roots(out=None)` — Свои каталоги: фабрика плюс каталог механики из задания.
- L57 `paths_of(report, log=print, allowed=None)` — Пути, объявленные отчётом постройки. Чужое отсеивается.
- L106 `main(argv=None)`

## research/factory/pycguard.py · 264 строк

Байткод, заслоняющий исходник: как он появляется и как его найти.

- L53 `HEADER = 16`
- L54 `FLAG_HASH = 1`
- L55 `FLAG_CHECKED = 2`
- L57 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L60 `cache_file(src)` — Путь к кешу, который питон СЧЁЛ БЫ кешем этого исходника.
- L78 `header(pyc)` — (магия, флаги, поле1, поле2) заголовка кеша либо None.
- L90 `looks_fresh(src, pyc)` — Счёл бы питон этот кеш свежим — его же правилом, не нашим.
- L117 `_defs(code)` — Код каждого объявления верхнего уровня: {имя: код}.
- L128 `source_code(src)` — Код, скомпилированный из ИСХОДНИКА на диске.
- L135 `cached_code(pyc)` — Код, лежащий в кеше, либо None, если кеш не разбирается.
- L145 `shadow(src)` — Заслоняет ли кеш исходник. Находка С ЧИСЛАМИ либо None.
- L177 `find_shadows(sources)` — Находки по списку исходников, в порядке имён.
- L187 `loaded_here(base=HERE, mods=None)` — Исходники модулей этого каталога, УЖЕ загруженных в процесс.
- L203 `clear(finds)` — Убрать заслоняющие кеши. Возвращает список убранных путей.
- L226 `describe(f)` — Находка словами и числами.
- L235 `main(argv=None)`

## research/factory/run_day.py · 799 строк

Суточный прогон фабрики: объявить, прогнать, отсеять, доложить.

- L34 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L35 `RESEARCH = os.path.dirname(HERE)`
- L36 `ROOT = os.path.dirname(RESEARCH)`
- L50 `OUT = os.path.join(HERE, 'out')`
- L51 `PROPOSALS = os.path.join(HERE, 'proposals.jsonl')`
- L58 `PROPOSAL_NAME = 'proposal.json'` — Заявка предлагающего — та самая, которую судит ПОТОЛОК, и она ещё не объявлена: между ней и реестром стоит ша…
- L59 `NULL_SEEDS = 10`
- L60 `DAY = 86400.0`
- L65 `read_proposals(path=None)` — Предложения ассистента: правило и, необязательно, довод.
- L99 `pending_rule(state, path, caps=None)` — Заявка, которую судит потолок: (правило, причина отсутствия).
- L136 `run_pending(rule, legs, outs)` — Числа заявки тем же реплеем, что у живых кандидатов.
- L149 `declare_today(base, now, seed, log=print, per_day=None, caps=No…` — Объявить предложенных и добрать контрольную руку жребием.
- L182 `declare_rules(base, now, seed, fresh, log=print, per_day=None, …` — Объявить названные правила и добрать контрольную руку жребием.
- L225 `needed_legs(legs, rules, log=print)` — Ноги, которые возьмёт ХОТЯ БЫ ОДИН живой кандидат.
- L241 `record_days(legs)` — Длина ЗАПИСИ в сутках — сколько календарных суток вообще есть в журнале листов сечения.
- L271 `load_legs(sheets, log=print, caps=None, stats=None)` — Ноги журнала листов — по каждой цели, которую лист несёт.
- L287 `outcomes_for(legs, root, geoms, log=print)` — Исходы всех ног при всех нужных геометриях.
- L319 `_adv(lg, stop)`
- L325 `_fav(lg, take)`
- L329 `geometries()` — Все тройки геометрии, какие может попросить пространство.
- L343 `LAST_TRADES = 40` — Сколько последних сделок кандидата кладётся в артефакт. Полный список — десятки тысяч строк на кандидата: арт…
- L346 `run_candidates(state, legs, outs, log=print, caps=None)` — Сделки и дневной нетто по каждому живому кандидату.
- L391 `null_daily(legs, outs, rule, seeds=NULL_SEEDS)` — Дневной нетто книги на ПЕРЕМЕШАННЫХ внутри часа исходах.
- L434 `null_median(nulls, now, window_d=PL.WINDOW_D)` — Медиана нуля за окно вылета — то число, с которым сравнивается кандидат. Одно на группу, а не на книгу.
- L451 `_med(xs)`
- L459 `verdict(sel, ctl, n_days)` — Фраза вердикта ВЫВОДИТСЯ из чисел, а не стоит рядом с ними.
- L485 `write_report(path, meta, cands, st, nulls_med, log=print, pendi…`
- L637 `publish(path, log=print, msg='фабрика: суточный прогон')` — Публикация — часть прогона, а не отдельный шаг: шаг, который можно забыть, рано или поздно забывают (урок D1).
- L653 `main(argv=None)`

## research/factory/runlog.py · 1169 строк

Журнал прогонов ролей и механическая проверка того, что роль произвела.

- L31 `RUNS = 'agents-runs.jsonl'`
- L38 `BRIEF_BUDGET_CHARS = 33000` — Потолок брифа. Роль предлагающего читает ТОЛЬКО бриф, и весь смысл сторожа — не платить 216 тысячами токенов…
- L43 `BRIEF_MIN_CITES = 3` — Бриф без указателей брифом не является: утверждение без ссылки на файл и число нечем оспорить. Три — не «дост…
- L58 `CITE_RE = re.compile('[A-Za-z0-9_][A-Za-z0-9_./-]…` — Что считается указателем. Расширения — те, в которых у нас живут данные и код; голое слово путём не является.…
- L69 `LIMIT = 'limit'` — Отказ по лимиту аккаунта — ОЖИДАНИЕ, а не поломка, и статус у него свой. Разница не косметическая: попытка, у…
- L74 `LIMIT_BACKOFF_SEC = 1800` — Запас, когда ответ не назвал момента снятия. Не угадываем время по тексту: лучше подождать объявленное и сказ…
- L77 `limit_retry_at(text, now=None)` — Когда пробовать снова после отказа по лимиту: (момент, откуда).
- L132 `limit_wait(rows, role, now=None)` — Сколько секунд роли ещё ждать снятия лимита (0 — не ждёт).
- L160 `append(path, role, status, started, ended=None, note=None, dry=…` — Дозаписать строку прогона. Возвращает записанную строку.
- L194 `read(path)` — Прочитать журнал. Возвращает (строки, число битых).
- L217 `last_by_role(rows)` — Последний прогон каждой роли — по времени, а не по порядку строк.
- L239 `ok_runs(rows)` — Роли, у которых был хотя бы один НЕсухой успешный прогон.
- L250 `fails_since_ok(rows, role)` — Сколько попыток роли ПОДРЯД кончились отказом и чем — с последнего успеха.
- L289 `cites(text)` — Пути, названные в тексте.
- L316 `BRIEF_OPEN_MARK = 'Что открыто'` — Заголовок раздела, который бриф обязан нести. Строкой, а не структурой: бриф пишет модель человеческим тексто…
- L319 `check_brief(text, root, budget=BRIEF_BUDGET_CHARS, min_cites=BR…` — Механическая проверка брифа. Возвращает (годен, список бед, пути).
- L357 `alive(pid)` — Жив ли процесс. Мёртвый номер значит «прогон оборван».
- L366 `state_of(rows)` — По каждой роли: идёт ли прогон сейчас и чем кончился прошлый.
- L406 `history(rows, role, limit=20)` — Последние строки роли, новые сверху.
- L430 `PROPOSAL_MIN = {'hypothesis': 80, 'kills_it': 60, 'cei…` — Поле `shape` заведено решением владельца (2026-09-02): главный критерий — устойчивость, «приносит немного, но…
- L438 `PROPOSAL_ORIGIN = ('own', 'scout', 'space')` — Откуда заявка взялась. Поле обязательное и с закрытым набором значений: «придумал сам» и «пересказал чужое ме…
- L439 `PROPOSAL_MIN_SEED = 120`
- L440 `FACTORY_PREFIX = 'research/factory/'`
- L441 `PROPOSAL_MIN_CITES = 3`
- L442 `BRIEF_PATH = 'research/factory/out/brief.md'`
- L446 `PROPOSAL_MIN_WHY = 120` — Пустой день — законный ответ, но он обязан быть ОБОСНОВАН: иначе «сегодня нечего предложить» станет способом…
- L449 `check_proposal(text, root, ledger_ids=(), space=None, closed_id…` — Предложение проверяемо? Возвращает (годно, список бед).
- L575 `SCOUT_MIN = {'title': 8, 'claim': 40, 'mechanism': …`
- L577 `SCOUT_MAX_IDEAS = 5`
- L578 `SCOUT_MIN_WHY = 120`
- L579 `SCOUT_SEEN = 'scout.jsonl'`
- L582 `scout_seen(base, before=None)` — Заголовки уже принесённых идей. Журнал ведёт машина.
- L621 `scout_record(text, base)` — Дописать принесённое в журнал. Возвращает число записанных.
- L666 `check_scout(text, seen=())` — Меню разведчика проверяемо? Возвращает (годно, список бед).
- L725 `check_needs_owner(d)` — Форма просьб к владельцу в отчёте роли. Возвращает список бед.
- L756 `_owner_asks(out, d, src)` — Записать просьбы к владельцу. Молча не теряем ни одной.
- L765 `_close_mechanism(out, d)` — Отметить механику построенной либо упершейся в владельца.
- L785 `OUT_REL = 'research/factory/out'`
- L788 `check_role(role, root, since=None, out=None, record=False)` — Контракт роли: выполнен ли. Возвращает (годно, список бед).
- L930 `BUILD_MIN_WHY = 120`
- L940 `BUILD_MAX_CONTROLS = 24` — Предел числа подделок и общий бюджет времени на их проверку. Первая версия ставила предел 8 и ОТВЕРГЛА починк…
- L941 `BUILD_CONTROLS_BUDGET = 1800`
- L943 `BUILD_TEST_TIMEOUT = 900` — Сколько ждать прогон тестов кандидата.
- L946 `_run_tests(root, tests)` — Прогнать тесты кандидата. Возвращает (прошли, вывод).
- L979 `_own_path(rel, roots)` — Путь принадлежит одному из своих каталогов и не вылезает наружу.
- L986 `mech_dir(out)` — Каталог механики, лежащей СЕЙЧАС в задании строителя.
- L1001 `check_build(text, root, out_dir=None)` — Постройка годна? Возвращает (годно, список бед).
- L1115 `ADV_MIN_TRIES = 3`
- L1116 `ADV_MIN_HOW = 40`
- L1117 `ADV_MIN_WHY = 100`
- L1118 `ADV_VERDICTS = ('veto', 'pass', 'undetermined')`
- L1121 `check_adversary(text, root)` — Разбор адверсария годен? Возвращает (годно, список бед).

## research/factory/scout_backfill.py · 197 строк

Дописать журналу разведчика текст идей, записанных заголовком.

- L29 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L30 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L35 `MENU = 'research/factory/out/scout.json'`
- L36 `FIELDS = ('claim', 'mechanism', 'kills_it', 'nov…`
- L39 `read_journal(path)` — Строки журнала как есть. Битая строка считается, а не глотается.
- L56 `incomplete(rows)` — Заголовки, у которых НИ ОДНА запись не несёт текста идеи.
- L75 `first_at(rows, title)` — Момент ПЕРВОЙ записи заголовка: восстановление не сдвигает порядок.
- L83 `restore(rows, menus)` — Записи-поправки для заголовков без текста.
- L116 `git_menus(root, limit=40)` — Версии меню из истории git, свежие первыми.
- L141 `main(argv=None)`

## research/factory/space.py · 307 строк

Пространство кандидатов фабрики — объявлено ДО первого прогона.

- L23 `AXES = (('target', ('fwd_4h', 'fwd_24h')), ('r…` — Порядок осей = порядок полей в ключе кандидата. Менять порядок значит менять ключи всех уже объявленных канди…
- L63 `GEOMETRY = {'timer': ('no', False, 24), 'stop_take…` — Геометрия сделки одной таблицей: (стоп, тейк, предел возраста). Живёт ЗДЕСЬ, в модуле пространства, а не рядо…
- L70 `AXIS_NAMES = tuple((a for a, _ in AXES))`
- L71 `VALUES = dict(AXES)`
- L76 `TOTAL = 1` — Полный перебор. Число закреплено ЛИТЕРАЛОМ в проверке: оно и есть знаменатель испытаний фабрики, и молчаливое…
- L82 `_SHORT = {'target': {'fwd_4h': 'h4', 'fwd_24h': …` — Короткие ярлыки для ключа кандидата: ключ уезжает в имя каталога и в адрес страницы, поэтому только латиница,…
- L94 `validate(rule)` — Строка параметров годна? Возвращает причину отказа или None.
- L115 `key(rule)` — Ключ кандидата — из САМОГО правила, а не из счётчика.
- L137 `describe(rule, lang='ru')` — Объяснение книги ИЗ ПАРАМЕТРОВ — страница обязана его печатать.
- L173 `_rand(seed, i)` — Зерно выводится ЧИСЛОМ, а не `hash()`: хеш строки в Python солится на каждый процесс, и нуль, который нельзя…
- L182 `index_to_rule(idx)` — Номер сочетания → правило. Порядок осей объявлен, значит номер и правило переводятся друг в друга однозначно.
- L192 `draw(seed, n, exclude=(), available_only=True, caps=None)` — `n` РАЗЛИЧНЫХ правил равномерно случайно из пространства.
- L238 `DECLARED_SHEET = {'targets': {'fwd_4h': {'z': True, 'q':…` — --- что из пространства сегодня исполнимо --------------------------- Пространство объявлено целиком и не сжи…
- L239 `SHEET_TARGETS = tuple(DECLARED_SHEET['targets'])`
- L242 `unavailable(rule, caps=None)` — Причина, по которой правило сегодня не исполнимо, или None.
- L295 `available_total(caps=None)` — Сколько сочетаний исполнимо сегодня — знаменатель, который печатается рядом с числом потраченных испытаний.

## research/factory/stability.py · 325 строк

Устойчивость книги: не «сколько принесла», а КАК приносила.

- L48 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L49 `RESEARCH = os.path.dirname(HERE)`
- L68 `MIN_DAYS = PL.WINDOW_D` — Граница тонких данных — та же, что окно правила вылета, и берётся она У ПРАВИЛА, а не повторяется числом: пре…
- L71 `stats(daily)` — Устойчивость по ряду «сутки → нетто за эти сутки».
- L127 `OUT = os.path.join(HERE, 'out')`
- L128 `TOKEN = os.path.join(RESEARCH, 'b1_book', 'out'…`
- L131 `_get(base, path, key, timeout=120)`
- L137 `live_rows(base, key, keys)` — Устойчивость ЖИВЫХ книг: сутки в долларах, как их считает касса.
- L159 `cand_rows(base, key)` — Устойчивость РЕПЛЕЯ кандидатов: доли гросса, до и после объявления.
- L177 `_cell(s, field)`
- L184 `_money(v, cap)` — Деньги и доля к депозиту рядом — единица показа всего проекта.
- L197 `_pct(v)` — Доля гросса реплея: базисные пункты хранения — проценты показа.
- L202 `_table(rows, get, title, unit)`
- L249 `report(live, cands, base, at)`
- L292 `main()`

## research/l0_liquidation_inventory/inventory.py · 265 строк

L0 — инвентаризация данных о ликвидациях.

- L57 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L58 `OUT = os.path.join(HERE, 'out')`
- L59 `CACHE = os.path.join(OUT, 'cache')`
- L64 `BINANCE_S3 = 'https://s3-ap-northeast-1.amazonaws.co…`
- L65 `BYBIT_ARCHIVE = 'https://public.bybit.com/trading/'`
- L69 `SAMPLE = ('BTCUSDT', 'SOLUSDT', 'ARBUSDT')` — Представители: крупный, средний и мелкий по обороту — объём ленты зависит от активности, и средним по одному…
- L70 `SAMPLE_MONTH = '2025-03'`
- L73 `UA = 'l0-liquidation-inventory/1.0'`
- L76 `fetch(url, cache_key=None, binary=False)`
- L82 `s3_list(prefix, delimiter='/')`
- L101 `s3_sizes(prefix)` — Ключи с размерами — нужно для оценки объёма.
- L121 `binance_datasets()` — Какие типы данных лежат в архиве USD-M, помесячно и посуточно.
- L131 `binance_tape_volume()` — Вес ленты сделок против свечей — на представителях.
- L161 `bybit_tick_format()` — Есть ли в тиковом архиве Bybit признак ликвидации.
- L181 `binance_agg_format()` — Колонки ленты Binance: есть ли признак принудительного закрытия.
- L201 `main()`

## research/l1_cascades/execution.py · 281 строк

L1 — сколько стоит войти в момент каскада.

- L60 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L61 `RESEARCH = os.path.dirname(HERE)`
- L62 `OUT = os.path.join(HERE, 'out')`
- L63 `CACHE = os.path.join(OUT, 'cache')`
- L70 `S3 = PR.S3`
- L71 `UA = 'l1-execution/1.0'`
- L72 `WORKERS = 8`
- L76 `CELLS = {'1x3': (0.01, 0.03), '2x3': (0.02, 0.0…` — Ячейки, между которыми идёт выбор: мягкая мертва по величине, строгая бедна наблюдениями, середина — единстве…
- L77 `SIZES = (10000, 50000, 200000)`
- L78 `EXIT_MIN = 15`
- L79 `TOL_SEC = 60`
- L80 `BAND = 0.01`
- L83 `day_of(ts)`
- L87 `load_depth(sym, day)` — Снимки глубины за сутки: `(время, нотионал спроса, предложения)`.
- L130 `at_moment(depth, when)` — Последний снимок, сделанный не позже момента. Иначе — пусто.
- L139 `slip_bp(size, notional)` — Проскальзывание в б.п. при равномерном стакане внутри полосы.
- L153 `collect_events(cells, start, end, symbols)` — События по правилам `probe.py`, без второй копии обнаружения.
- L170 `measure(events, sizes)` — Глубина в момент входа и выхода против обычной для того же дня.
- L225 `main()`

## research/l1_cascades/lag.py · 323 строк

L1 — известно ли в момент `t` то, что мы взяли на метке `t`.

- L51 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L52 `RESEARCH = os.path.dirname(HERE)`
- L53 `OUT = os.path.join(HERE, 'out')`
- L54 `CACHE = os.path.join(OUT, 'cache')`
- L62 `S3 = 'https://s3-ap-northeast-1.amazonaws.co…`
- L63 `UA = 'l1-cascade-probe/1.0'`
- L64 `WORKERS = 8`
- L65 `STEP = 300.0`
- L69 `SAMPLE = ('BTCUSDT', 'SOLUSDT', 'ARBUSDT')` — Символы разного размера: соглашение о метке от инструмента зависеть не должно, и если зависит — это само по с…
- L70 `MONTHS = ('2024-07', '2025-03')`
- L76 `days_of(mon)`
- L85 `load_metrics(sym, mon)` — `(время, интерес, отношение объёмов)` по суточным файлам месяца.
- L103 `load_klines(sym, mon)` — `(время открытия, объём, объём агрессивных покупок)`, минутные.
- L122 `ratio_over(kt, vol, buy, t0, t1)` — Отношение агрессивных покупок к продажам за `[t0, t1)`.
- L134 `compare(sym, mon)`
- L163 `spearman(a, b)` — Ранговая корреляция без scipy — связь заведомо не линейна.
- L178 `oi_snapshot_side(sym, mon)` — Снимок интереса — на начале интервала строки или на конце.
- L212 `price_shift(sym, mon)` — Насколько цена «последнего открытого бара» отличается от закрытого.
- L246 `main()`

## research/l1_cascades/probe.py · 463 строк

L1 — как каскад ликвидаций выглядит в данных, и есть ли после него отскок.

- L72 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L73 `RESEARCH = os.path.dirname(HERE)`
- L74 `OUT = os.path.join(HERE, 'out')`
- L75 `CACHE = os.path.join(OUT, 'cache')`
- L83 `S3 = 'https://s3-ap-northeast-1.amazonaws.co…`
- L84 `UA = 'l1-cascade-probe/1.0'`
- L85 `WORKERS = 8`
- L89 `SAMPLE = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPU…` — Выборка: мажоры, средние и мелкие. Каскады у них разной силы, и средним по BTC судить обо всех нельзя.
- L92 `START = '2024-01-01'`
- L93 `END = '2026-06-30'`
- L95 `STEP_MIN = 5`
- L96 `LAG_MIN = 5`
- L97 `WINDOW_MIN = 15`
- L98 `TOL_SEC = 60`
- L99 `OI_DROPS = (0.01, 0.02, 0.03)`
- L100 `MOVES = (0.01, 0.02, 0.03)`
- L101 `FORWARD_MIN = (5, 15, 60, 240, 1440)`
- L104 `months(start, end)`
- L114 `days(start, end)`
- L123 `load_metrics(sym, start, end)` — Открытый интерес по 5-минутной сетке. `metrics` бывает только суточным.
- L147 `load_price(sym, start, end)` — Минутные открытия и закрытия из месячных архивов.
- L186 `align(mt, pt, close, open_, lag_min=LAG_MIN, rule='closed')` — Цена в момент решения. Момент = метка строки + `lag_min`.
- L215 `at_time(t, want, tol=TOL_SEC)` — Индекс точки сетки, стоящей в нужный момент. Иначе −1.
- L235 `scan(sym, oi_t, oi_v, price, oi_drop, move)` — События: интерес упал И цена сдвинулась за одно окно.
- L270 `episodes(events, gap_sec=4 * 3600)` — События, слипшиеся в эпизоды по всем символам сразу.
- L293 `by_episode(events, f)` — Медиана внутри эпизода, потом по эпизодам. Одно окно — один голос.
- L303 `baseline(series, rng_seed=7)` — Безусловная доходность на тех же активах и том же периоде.
- L335 `main()`

## research/l2_data/oi_binance.py · 352 строк

L2 — открытый интерес по всему крипто-универсуму, архив Binance.

- L69 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L70 `RESEARCH = os.path.dirname(HERE)`
- L71 `A1_OUT = os.path.join(RESEARCH, 'a1_universe', '…`
- L72 `OUT = os.path.join(HERE, 'out')`
- L73 `SERIES = os.path.join(OUT, 'oi_binance')`
- L81 `UA = 'l2-oi-binance/1.0'`
- L82 `START = '2024-01-01'`
- L83 `END = '2026-06-30'`
- L84 `WORKERS = 16`
- L87 `universe_symbols()` — Крипто-активы с историей Binance и их интервалы жизни.
- L104 `days_of(intervals, start, end)` — Дни жизни инструмента внутри окна, без дублей и по порядку.
- L116 `collect_symbol(symbol, days, workers)` — Ряд интереса по символу. Возвращает `(массивы, сводка)`.
- L163 `write_json(path, doc)` — Атомарная запись: обрыв не оставляет обрезанного файла.
- L171 `scan_series()` — Состояние — с диска, а не из манифеста.
- L200 `is_done(info, sym, days, start, end)` — Собран ли символ **за нужное окно**, а не просто «файл есть».
- L239 `load_manifest(path)` — Манифест плюс то, что найдено на диске. Диск главнее.
- L256 `main()`

## research/l2_data/oi_bybit.py · 503 строк

L2 — открытый интерес площадки исполнения и проверка её соглашения о метке.

- L49 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `RESEARCH = os.path.dirname(HERE)`
- L51 `A1 = os.path.join(RESEARCH, 'a1_universe')`
- L52 `OUT = os.path.join(HERE, 'out')`
- L53 `SERIES = os.path.join(OUT, 'oi_bybit')`
- L59 `INTERVAL = '5min'`
- L60 `LIMIT = 200`
- L61 `PAUSE_S = 0.05`
- L62 `PROBE_SYMBOLS = ('BTCUSDT', 'SOLUSDT', 'ARBUSDT')`
- L63 `PROBE_DAYS = 20`
- L66 `WINDOW_DAYS = 940` — Окно сбора L2 по Binance: сравнивать площадки можно только на общем периоде, и глубже собирать незачем.
- L67 `STEP_SEC = 300`
- L70 `oi_page(symbol, end_ms, interval=INTERVAL, start_ms=None)` — Страница интереса, назад во времени от `end_ms`.
- L89 `has_data_at(symbol, days_ago, interval=INTERVAL, now_ms=None)` — Есть ли данные примерно `days_ago` суток назад. Один запрос.
- L96 `retention_days(symbol, interval=INTERVAL, now_ms=None)` — Глубина истории — лестницей и уточнением, а не обходом назад.
- L127 `oi_history(symbol, pages_max, interval=INTERVAL, since_days=Non…` — История назад во времени. `since_days` ограничивает глубину.
- L153 `klines(symbol, start_ms, end_ms)` — Пятиминутные бары Bybit: `(время_начала_мс, объём)`.
- L178 `spearman(a, b)`
- L192 `label_profile(symbol, oi_rows)` — Профиль связи изменения интереса с объёмом по сдвигам −2…+2.
- L220 `probe(args)` — Обе проверки площадки. Пишет отчёт в `out/`, а не только в консоль.
- L304 `venue_map()` — Тикер Binance -> тикер Bybit и статус контракта.
- L327 `sample_symbols(n)` — Выборка по размеру инструмента, а не первые по алфавиту.
- L355 `collect(args)` — Ряды интереса по выборке символов.
- L480 `main()`

## research/l2_data/report.py · 192 строк

L2 — отчёт о сборе: что собралось и годится ли это для L3.

- L36 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L37 `RESEARCH = os.path.dirname(HERE)`
- L38 `OUT = os.path.join(HERE, 'out')`
- L39 `SERIES = os.path.join(OUT, 'oi_binance')`
- L44 `EXPLORATORY = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPU…` — Разведочная часть §4 спеки 06. Вердикт по ней не выносится никогда.
- L47 `MIN_OI_USD = 5000000`
- L48 `STEP_MIN = 5`
- L51 `stamp(sec)`
- L55 `load()`
- L64 `pct(v, q)`
- L68 `main()`

## research/l3_events/data.py · 279 строк

L3 — слой данных: цены, открытый интерес и фильтры на общей сетке.

- L53 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L54 `RESEARCH = os.path.dirname(HERE)`
- L55 `A1_OUT = os.path.join(RESEARCH, 'a1_universe', '…`
- L56 `A3_OUT = os.path.join(RESEARCH, 'asset_groups', …`
- L57 `L2_OUT = os.path.join(RESEARCH, 'l2_data', 'out')`
- L58 `OI_SERIES = os.path.join(L2_OUT, 'oi_binance')`
- L59 `OUT = os.path.join(HERE, 'out')`
- L63 `START = '2024-01-01'`
- L64 `END = '2026-06-30'`
- L65 `STEP_SEC = 300`
- L66 `STEP_MIN = 5`
- L67 `LAG_STEPS = 1`
- L70 `EXPLORATORY = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPU…` — Разведочная часть §4 спеки: вердикт по ней не выносится никогда.
- L75 `grid(start=START, end=END)` — Сетка моментов времени в секундах эпохи UTC.
- L84 `months(start=START, end=END)`
- L93 `universe()` — Крипто-активы с историей Binance: тикер -> сведения.
- L109 `price_matrix(symbols, times, interval='1m', log=None, columns=(…` — Первая доступная цена в каждый момент сетки: `(символы × моменты)`.
- L180 `oi_series(symbol, times)` — Открытый интерес символа на сетке: контракты и доллары.
- L208 `liquid_days(interval='1m', min_share=0.9)` — Дни, в которые актив достаточно ликвиден по мере A3.
- L228 `liquidity_mask(symbol, times, share, min_share, window_days=90)` — Маска моментов, где актив прошёл фильтр ликвидности §7.3.
- L266 `delist_mask(symbol, times, uni, guard_days=30)` — Маска моментов вне окна делистинга §7.1.

## research/l3_events/events.py · 231 строк

L3 — отбор событий, эпизоды, нули и контроли. Чистые функции.

- L29 `STEP_MIN = 5`
- L30 `WINDOW_MIN = 15`
- L31 `DEDUP_MIN = 60`
- L32 `EPISODE_SEC = 4 * 3600`
- L33 `CROSS_GUARD_MIN = 60`
- L34 `SHIFT_DAYS = 365`
- L37 `steps(minutes, step_min=STEP_MIN)` — Число шагов сетки в `minutes`. Шаг — параметр, а не константа.
- L48 `detect(oi_c, price, ok, oi_drop, move, require_oi=True, step_mi…` — Индексы моментов, где сработало условие §5.1.
- L91 `forward(price, j, horizon_min, step_min=STEP_MIN)` — Доходность от входа в `j` до выхода через `horizon_min` минут.
- L104 `episodes(times, gap_sec=EPISODE_SEC)` — Номер эпизода для каждого события. События идут по времени.
- L125 `by_episode(values, ep)` — Медиана внутри эпизода, потом по эпизодам: одно окно — один голос.
- L135 `ban_matrix(shape, rows, j_list, guard_min=CROSS_GUARD_MIN, step…` — Кто в какой момент считается «каскадящим» и не входит в фон.
- L178 `cross_section(P, j_list, rows, horizon_min, guard_min=CROSS_GUA…` — Контроль 1: медианный форвард тех, кто в этот момент не каскадил.
- L203 `null_matched_times(valid, j_list, hours, seed, guard_steps)` — Нуль 1: случайные моменты того же актива и того же часа суток.
- L222 `null_shift(j_list, n, shift_days=SHIFT_DAYS)` — Нуль 2: тот же актив, момент сдвинут на год.

## research/l3_events/run.py · 362 строк

L3 — события, эпизоды, нули и контроли. Единственный дорогой проход.

- L32 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L33 `RESEARCH = os.path.dirname(HERE)`
- L34 `OUT = os.path.join(HERE, 'out')`
- L41 `OI_DROP = 0.01` — Объявлено спекой §5.1 и §6, перебору не подлежит.
- L42 `MOVE = 0.03`
- L43 `HORIZONS = (15, 60, 240)`
- L44 `DIAGNOSTIC = (5, 1440)`
- L45 `MIN_OI_USD = 5000000`
- L46 `NULL_SEEDS = 10`
- L49 `stamp(sec)`
- L53 `scan_symbols(symbols, times, P, uni, share, min_share, log, dir…` — Отбор событий по всем символам. Возвращает векторы.
- L96 `measure(rec, arm, times, P, valid_by_row, hours, log)` — Форварды, эпизоды, контроль 1 и оба нуля для одной руки.
- L160 `block(name, res)` — Строки отчёта по одной руке.
- L186 `ratio_cell(a, b)` — Отношение «событие / контроль 2» с честным разбором знаков.
- L201 `verdict(ev, c2)` — Критерий немедленной остановки §9.1 — числом, а не на глаз.
- L256 `main()`

## research/m1_features/build.py · 395 строк

M1: сборка матрицы признаков — этап 1 гипотезы 6 (спека 07).

- L47 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L48 `RESEARCH = os.path.dirname(HERE)`
- L49 `OUT = os.path.join(HERE, 'out')`
- L57 `PARQUET = os.path.join(RESEARCH, 'a2_storage', 'o…`
- L58 `UNIVERSE = os.path.join(RESEARCH, 'a1_universe', '…`
- L59 `FUNDING_DIR = os.path.join(RESEARCH, 'a1_universe', '…`
- L60 `OI_DIR = os.path.join(RESEARCH, 'l2_data', 'out'…`
- L62 `START_DEFAULT = '2022-07-01'`
- L64 `MIN_HISTORY_DAYS = 365` — на площадке исполнения не из чего
- L65 `BARS_PER_DAY = {'1m': 1440, '15m': 96}`
- L68 `connect()` — duckdb с теми же прагмами, что у liquidity.py, — и по той же причине: без явной зоны граница суток зависела б…
- L82 `aggregate_partition(con, path)` — Дневная сводка одной месячной партиции, arrow-таблицей.
- L102 `stage1(interval, log)` — Дневная сводка по всем партициям, с возобновлением по месяцам.
- L157 `load_daily(dst, day0, n_days, symbols)` — Дневная сводка -> матрицы (символ × день).
- L188 `eligibility(universe, assets, day0, n_days)` — Маска «актив в универсуме в этот день»: класс, возраст, интервал.
- L205 `main()`

## research/m1_features/features.py · 287 строк

M1: математика признаков — чистые функции над дневными рядами.

- L33 `DAY_MS = 86400000`
- L34 `DAY_SEC = 86400`
- L37 `RET_WINDOWS = (1, 3, 7, 14, 30)` — Окна, объявленные спекой §4. Менять после просмотра результатов нельзя.
- L38 `PATH_WINDOWS = (7, 14)`
- L41 `TURN_MED_WIN = 30`
- L44 `MIN_SECTION = 10`
- L45 `HORIZONS = (1, 5)`
- L48 `daily_returns(close)` — Дневные доходности; NaN, если нет любого из двух закрытий.
- L55 `_trailing(x, win, min_n, fn)` — Скользящее окно, кончающееся текущим днём. Только назад.
- L74 `trailing_std(x, win, min_n)`
- L78 `trailing_mean(x, win, min_n)`
- L82 `trailing_median(x, win, min_n)`
- L86 `trailing_sum_abs(x, win, min_n)`
- L91 `ret_k(close, k)` — Доходность за k дней; NaN без любого из закрытий-концов.
- L98 `ret_norm(close, k, sigma_long)` — Доходность за k дней в единицах собственной σ, растянутой на k.
- L109 `net_over_path(close, r, k, min_frac=0.8)` — «Чистое/путь» за k дней — та же величина, что в `path_norm`.
- L124 `wave_excl_self(r, elig)` — Рыночная волна для каждого актива — среднее ПО ОСТАЛЬНЫМ.
- L143 `rolling_beta(r, w, win=BETA_WIN, min_n=BETA_MIN)` — β актива к волне по скользящему окну, только назад.
- L171 `funding_daily(t_ms, rates, day0_ms, n_days)` — Начисления funding по календарным дням: (сумма б.п., число).
- L190 `sign_stability(x, win, min_n)` — Доля положительных среди последних `win` наблюдений.
- L196 `oi_daily(t_sec, oi_usd, day0_sec, n_days, lag_sec=300)` — Открытый интерес на конец дня — по моменту, когда он ИЗВЕСТЕН.
- L216 `rel_change(x, k)` — Относительное изменение за k дней; NaN без любого из концов.
- L225 `forward_residual(close, r, elig, beta, h)` — Цель обучения: форвард за h дней СВЕРХ рыночной волны, в б.п.
- L241 `feature_pack(close, turnover, traded_share, elig, fund_bp=None,…` — Все признаки спеки §4 разом: `{имя: матрица (символы, дни)}`.

## research/m1_features/report.py · 78 строк

Отчёт M1 из готовой сводки. Стандартная библиотека намеренно: отчёт обязан собираться на любой машине из само…

- L15 `render(s)`
- L72 `main()`

## research/m2_walkforward/gbm.py · 285 строк

M2: градиентный бустинг деревьев на numpy — модель спеки 07 §3.

- L37 `DEPTH = 3`
- L38 `N_TREES = 200`
- L39 `LEARNING_RATE = 0.05`
- L40 `SUBSAMPLE = 0.8`
- L42 `N_BINS = 31`
- L43 `MIN_LEAF = 20`
- L46 `bin_edges(x_train, n_bins=N_BINS)` — Границы корзин по квантилям обучающей выборки, на каждый признак.
- L58 `bin_apply(x, edges)` — Коды корзин: 0 — пропуск, 1..B — интервалы между границами.
- L70 `_histograms(codes_sub, g_sub, n_cats)` — Суммы градиента и счётчики по корзинам всех признаков разом.
- L87 `_best_split(hg, hn)` — Лучший разрез по гистограммам: (признак, порог, NaN-влево, gain).
- L118 `_go_left(col, thr, nan_left)`
- L122 `_grow(codes, g, idx, depth, importance, leaf=None)` — Дерево по псевдоостаткам `g`.
- L153 `_tree_predict(node, codes, idx, out)`
- L170 `class GBM` — Обученная модель: границы корзин, деревья, базовый уровень.
  - L173 `GBM.__init__(self, edges, trees, base, importance)`
  - L179 `GBM.predict(self, x)`
  - L182 `GBM.predict_codes(self, codes)`
  - L191 `GBM.contrib(self, x)` — Вклад каждого признака в предсказание КАЖДОЙ строки.
- L237 `fit(x, y, seed, n_trees=N_TREES, tau=None)` — Обучение. `seed` обязателен и выводится вызывающим из номеров — урок R3: зерно, которое нельзя воспроизвести,…

## research/m2_walkforward/report.py · 123 строк

Отчёт M2 из готовой сводки. Стандартная библиотека намеренно (урок R1): отчёт собирается на любой машине из с…

- L13 `_f(v, d=4)`
- L17 `render(s)`
- L117 `main()`

## research/m2_walkforward/run.py · 331 строк

M2 — пилот-гейт гипотезы 6 (спека 07 §10): walk-forward по сетке из 8 ячеек, модель против одиночного признак…

- L36 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L42 `RESEARCH = os.path.dirname(HERE)`
- L43 `MATRIX = os.path.join(RESEARCH, 'm1_features', '…`
- L44 `OUT = os.path.join(HERE, 'out')`
- L46 `META = ('day', 'asset')`
- L47 `NOT_FEATURES = ('target_1', 'target_5', 'fwd_1', 'fwd_…`
- L48 `NULL3_STOP = 0.01`
- L49 `FIXED_BASELINE = 'ret_7'`
- L52 `log(m)`
- L56 `load_matrix(path)`
- L73 `main()`
- L277 `est_total_fits(n_eval, null_seeds)`
- L283 `verdict(s)`
- L309 `finish(summary, tag, t_all, fit_times)`

## research/m2_walkforward/wf.py · 230 строк

M2: каркас walk-forward — чистая математика без чтения с диска.

- L36 `EVAL_START = '2024-07-01'`
- L37 `MIN_IC_PAIRS = 10`
- L38 `SEED0 = 20260731`
- L40 `FREQ_DAYS = {'day': 1, 'week': 7, 'month': 30, 'sta…`
- L41 `CELLS = [(h, f) for h in (1, 5) for f in ('stat…`
- L44 `cell_name(h, freq)`
- L48 `fit_seed(cell_idx, fit_idx)` — Зерно обучения из номеров — урок R3: зерно, которое нельзя воспроизвести, делает нулевую модель непроверяемой.
- L54 `null3_seed(h, seed_idx)`
- L58 `rankdata(v)` — Ранги 1..n со средними на ничьих. Ничьи здесь не экзотика: funding-признаки совпадают побитово у многих актив…
- L76 `spearman(a, b)`
- L89 `day_slices(day_idx)` — Границы сечений в отсортированной по дню таблице: (день, lo, hi).
- L97 `ic_by_day(x, y, slices)` — IC каждого признака в каждом сечении: (дни, признаки).
- L107 `shuffle_within_sections(y, slices, seed)` — Нуль 3: цели перемешиваются ВНУТРИ сечения. Мультимножество дня сохраняется — рвётся только связь «какой акти…
- L118 `shuffle_global(y, seed)` — Различитель для нуля 3: перестановка целей по ВСЕЙ истории.
- L134 `train_rows(day_ord, fit_ord, h)` — Строки, чей форвард целиком известен до дня обучения.
- L139 `fit_schedule(eval_ords, freq_days)` — Номера оценочных дней, перед которыми модель переобучается. Статическая рука обучается один раз, перед первым…
- L152 `run_cell(x, y, day_ord, slices, eval_idx, h, freq_days, fit_fn,…` — Walk-forward одной ячейки.
- L178 `single_feature_arm(ic_mat, day_ords, eval_idx, h, freq_days)` — Рука одиночного признака тем же walk-forward.
- L207 `stats(ic_list)` — Сводка по ряду IC непересекающихся сечений.
- L223 `nonoverlap(eval_idx, h)` — Каждое h-е оценочное сечение — статистика без перекрытия форвардов (урок R2).
- L229 `parse_day(s)`

## research/market_state/collect.py · 576 строк

Сборщик состояния рынка (спека 19 §3b): кто в лонге, кто в шорте — по именам.

- L52 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L53 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L55 `OUT = os.path.join(HERE, 'out')`
- L56 `RECORD = os.path.join(OUT, 'record')`
- L57 `HIST = os.path.join(RECORD, 'hist.json')`
- L58 `SEEN = os.path.join(RECORD, 'seen_events.json')`
- L59 `LATEST = os.path.join(OUT, 'latest.json')`
- L60 `REPORT = os.path.join(OUT, 'MARKET-state.md')`
- L62 `BYBIT = 'https://api.bybit.com'`
- L63 `BINANCE = 'https://fapi.binance.com'`
- L64 `BINANCE_CMS = 'https://www.binance.com/bapi/composite…`
- L66 `OKX = 'https://www.okx.com'`
- L67 `BYBIT_BACKFILL = 500`
- L68 `BINANCE_BACKFILL = 500`
- L69 `PACE = {'bybit': (2, 0.2), 'binance': (1, 0.4)…`
- L70 `TIMEOUT = 15`
- L71 `STALE_S = 2 * 3600`
- L72 `BINANCE_CATALOGS = ('48', '161')`
- L73 `BYBIT_ANN_TYPES = ('', 'new_crypto', 'delistings', 'maint…`
- L76 `utc_now()`
- L80 `http_json(url, timeout=TIMEOUT, tries=2)` — GET → JSON. Повтор один, отказ — исключением с кодом и адресом.
- L101 `parse_bybit_names(doc)` — instruments-info → {symbol: baseCoin} по торгуемым перпам USDT.
- L111 `parse_bybit_ratio(doc)` — account-ratio → [{t, long, short}] по возрастанию времени.
- L124 `parse_binance_names(doc)` — exchangeInfo → множество бессрочных USDT-контрактов в торговле.
- L134 `parse_binance_ratio(lst)` — global/top long-short → [{t, long}] (доля лонгов).
- L146 `parse_okx_ccys(doc)` — public/instruments SWAP → множество базовых монет USDT-свопов.
- L158 `parse_okx_ratio(doc)` — long-short-account-ratio → [{t, ls}] (лонгов на одного шортиста).
- L170 `parse_market(fng=None, cg=None, ins=None, stables=None)` — Четыре ответа уровня рынка → плоский словарь; чего нет — нет.
- L207 `parse_bybit_events(doc)` — announcements → [{id, src, t, title, kind}]; id — ссылка.
- L226 `parse_binance_events(doc)` — CMS article list → события с именем каталога ИЗ ответа.
- L243 `parse_hacks(lst, since_s)`
- L259 `new_rows(rows, last_t)` — Оставить точки новее последней записанной: ряд продлевается по часам.
- L264 `day_of(t_ms)`
- L268 `coverage(got, of)`
- L273 `skew(long_share)` — Перекос толпы в п.п. от 50: +13 — толпа в лонге на 63 %.
- L278 `summarize(names, latest, cov, market, events, errors, t0, n_row…` — Сводка часа для страницы и приложения; имена — только с данными.
- L299 `report_md(s)`
- L323 `class Writer` — Строки записи — по суткам ИХ времени, чтобы сетка читала по дням.
  - L326 `Writer.__init__(self, root=RECORD, dry=False)`
  - L330 `Writer.write(self, row)`
  - L342 `Writer.close(self)`
- L347 `_load(path, default)`
- L355 `_save(path, obj)`
- L363 `_pool(src, items, fn, log)` — Вежливый обход: потоки и пауза по площадке; отказ имени — счётчик, не падение.
- L383 `run(get=http_json, limit=0, dry=False, log=print, hist_path=HIS…`
- L562 `main(argv=None)`

## research/market_state/peek.py · 82 строк

Заглянуть в запись состояния рынка на сервере (только чтение).

- L18 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L23 `when(ms)`
- L30 `main()`

## research/mech_12cc2578/_ask.py · 61 строк

Дописать в отчёт постройки просьбу к владельцу — ДОСЛОВНЫМ повтором уже открытой просьбы `4c923cf1`.

- L17 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L18 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L23 `ASKS = os.path.join(ROOT, 'research', 'factory…`
- L24 `BUILD = os.path.join(ROOT, 'research', 'factory…`
- L26 `WHY = 'Шаг (2) задания построен и проверен (r…`
- L38 `main()`

## research/mech_12cc2578/controls_check.py · 97 строк

Своя машинка проверки негативных контролей — до сдачи отчёта.

- L30 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L31 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L32 `REPORT = os.path.join(ROOT, 'research', 'factory…`
- L35 `run_tests(tests)`
- L49 `main()`

## research/mech_13a67a67/age_mode.py · 611 строк

Механика 13a67a67 — возраст имени как РЕЖИМ ПРОГНОЗА.

- L64 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L65 `RESEARCH = os.path.dirname(HERE)`
- L77 `BAND_NAMES = PA.BAND_NAMES` — --- чужие величины: берутся У ХОЗЯЕВ, здесь не назначаются -------------
- L78 `BAND_EDGES = PA.BAND_EDGES`
- L79 `UNKNOWN = PA.UNKNOWN`
- L84 `YOUNG_MAX_D = BAND_EDGES[2]` — Объявленные полосы вердикта. Оба числа — ГРАНИЦЫ `pair_age`, а не новые пороги: заявка сравнивает «моложе 7»…
- L85 `OLD_MIN_D = BAND_EDGES[5]`
- L86 `YOUNG = f'моложе {YOUNG_MAX_D:g} сут'`
- L87 `OLD = f'старше {OLD_MIN_D:g} сут'`
- L88 `SEED_PICK = PA.SEED`
- L89 `SEEDS = PA.SEEDS`
- L93 `MIN_CHOICES = 100` — --- своё, объявлено ДО прогона ---------------------------------------- Убийца (0): полоса тоньше этого — «не…
- L95 `MIN_DIFF_PP = 5.0` — Убийца (1): разность долей попаданий (старые − молодые), п.п.
- L98 `MAX_BEAT = 0.1` — Убийца (3): доля зёрен, где случайная выборка того же размера бьёт фильтр возраста. Порог не новый — им приня…
- L99 `BOOT = 2000`
- L100 `CI = 0.95`
- L101 `SEED = 20260910`
- L104 `SPIKE_BP = 200.0` — Калибровка: подсаженный сдвиг к `got` молодой полосы обязан перевернуть разность в пользу молодых.
- L116 `BOOT_MIN_USED = 0.9` — Бутстрап, у которого годных повторов меньше этой доли, интервала НЕ даёт: он печатается прочерком с числом, а…
- L118 `SHEETS = (('h4', 'model'), ('h24', 'model_h24'),…`
- L119 `SIDES = ('long', 'short')`
- L120 `UNION = 'объединение'`
- L125 `decision_ts(line)` — Момент РЕШЕНИЯ строки журнала разбора, секунды. None — метки нет.
- L140 `favour(got, side)` — Ход В СТОРОНУ СДЕЛКИ, б.п. Лонгу `+got`, шорту `−got`.
- L152 `choices(lines, sheet, log=None)` — Выборы листа из строк журнала разбора.
- L210 `with_age(chs, launch)` — Дописать выборам возраст на момент решения и полосу.
- L224 `band_key(age)` — Полоса вердикта: молодая, старая или ни та ни другая.
- L241 `hit_share(fav)` — Доля выборов с ходом В СТОРОНУ сделки, P(fav > 0).
- L251 `cell_stats(chs)` — Ячейка: число выборов, доля попаданий, медиана и среднее.
- L285 `cells(chs, sheets=None)` — Все ячейки: лист × сторона × полоса, плюс объединение листов.
- L306 `split_bands(chs, side)` — Молодые и старые выборы одной стороны — только объявленные полосы.
- L317 `_diff_pp(old_fav, young_fav)` — Разность долей попаданий (старые − молодые), процентные пункты.
- L323 `boot_diff(old, young, unit='выборы', reps=BOOT, seed=SEED)` — Интервал разности долей попаданий одним из двух пересчётов.
- L390 `verdict(old_cell, young_cell, boots)` — Вердикт по одной стороне. Ни одна фраза не стоит рядом с числом.
- L462 `spike(chs, bp=SPIKE_BP)` — Подсадить сдвиг `bp` к ходу молодых выборов В ИХ ПОЛЬЗУ.
- L488 `shuffle_ages(chs, seed=SEED)` — Перемешать ВОЗРАСТА выборов ВНУТРИ ЧАСА, ход оставить на месте.
- L521 `pick_side(recs, launch, min_days, side=None, seed=SEED_PICK, n_…` — `pair_age.pick` со СТОРОНОЙ: фильтр видит только свою сторону.
- L551 `ratio_of(st)` — Доход на просадку книги. Просадки нет — отношения НЕ существует.
- L561 `beat_share(base, vals)` — Доля значений контроля, которые ДОСТАЮТ до фильтра или бьют его.
- L574 `transfer_verdict(rows, max_beat=MAX_BEAT, seeds=SEEDS)` — Вердикт переноса из чисел: убийца (3) заявки.

## research/mech_193cbb87/controls_check.py · 36 строк

Проверить СВОИ негативные контроли той же машиной, что приёмка.

- L15 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L16 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L20 `OUT = os.path.join(ROOT, 'research', 'factory…`
- L23 `main()`

## research/mech_193cbb87/name_pause.py · 1460 строк

Механика 193cbb87 — ПАУЗА ПО ИМЕНИ после хвостового выхода.

- L80 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L81 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L82 `OUT = os.path.join(HERE, 'out')`
- L100 `MECH = '193cbb87'`
- L101 `ART = 'PAUSE-name'`
- L102 `HOUR = 3600.0`
- L105 `BOOK = 'safe_h'` — --- объявлено ЗАДАНИЕМ, а не этим файлом --------------------------------
- L106 `DEP = 10000.0`
- L107 `BOOKS = tuple(R.H24_ORDER)`
- L108 `DEPS = tuple((float(d) for d in R.DEPOSITS))`
- L109 `PAUSE_GRID_H = (6.0, 12.0, 24.0)`
- L112 `VERDICT_P_H = PAUSE_GRID_H[len(PAUSE_GRID_H) // 2]` — Ячейка вердикта — СЕРЕДИНА оси, как у охраны рынком (1/2/3 % → 2 %). Выводится из оси, а не стоит числом: лит…
- L114 `TRIGGER_EXITS = tuple(TS.TAIL_EXITS)` — Исходы-триггеры берутся у скрина хвоста, где объявлены ДО просмотра.
- L119 `TAKE_EXIT = 'тейк'` — Плацебо: та же пауза после ПРИБЫЛЬНОГО выхода. Метка исхода — та, которой её пишет ядро лестницы (`dca_ladder…
- L120 `PLACEBO_EXITS = (TAKE_EXIT,)`
- L122 `MARKET_EXIT = R.GUARD_EXIT` — Вариант триггера с добавленным исходом охраны — диагностика.
- L123 `SEEDS = AG.SEEDS`
- L124 `PERMS = TS.PERMS`
- L125 `HIGH_LEV = TS.HIGH_LEV`
- L131 `MIN_REPEATS = 20` — Убийца шага 0: правило инертно — судить нечего. Задание объявило его на САМОЙ ШИРОКОЙ ячейке оси («вход не по…
- L132 `MIN_SHARE = 0.03`
- L133 `KILL_P_H = max(PAUSE_GRID_H)`
- L134 `KILL_MODE = 'tail'`
- L136 `BEAT_MAX = 0.05` — Убийца шагов 1а–1в: случайное урезание не хуже правила в ≥ 5 % зёрен.
- L138 `PERM_MAX = 0.05` — Убийца шага 1г: перестановки дают такой же разрыв в ≥ 5 % случаев.
- L140 `NAMED_DAY = '2026-09-12'` — Худший день базы — назван заданием, деньги за него идут отдельной строкой.
- L142 `PLANT_PNL = -0.9` — Калибровка: подсаженным повторам переписывается исход.
- L144 `MAX_STEPS = 2000` — Предел шагов состава: больше — это не пауза, а другая книга.
- L147 `CTL_FIELDS = ('usd_wo_top3d', 'ratio', 'day_worst')` — Величины спора — порядок показа; первая и есть та, по которой судят.
- L148 `MAIN_FIELD = 'usd_wo_top3d'`
- L149 `FIELD_TITLE = {'usd_wo_top3d': '$ без 3 лучших дней',…`
- L154 `_quiet(*_a)`
- L160 `closed_of(recs)` — Закрытые записи: у открытой позиции исхода нет вовсе.
- L170 `taken_of(rows, book, dep)` — Позиции, которые книга ВЗЯЛА на этом депозите — строками кассы.
- L184 `blocked_of(recs, taken, pause_h, exits=TRIGGER_EXITS, mode='pre…` — Записи, которых книга НЕ берёт: пауза после своего хвостового выхода.
- L238 `prepare(packed, launch, books=BOOKS, now=None, mkt=None, log=_q…` — Правила счёта ДО кассы: возраст имени, затем охрана рынком.
- L262 `only(dep)` — Касса считается на ОДНОМ депозите — ради скорости, не ради чисел.
- L280 `sister(packed, dep, pause_h, books=BOOKS, exits=TRIGGER_EXITS, …` — Состав книги с паузой: записи снимаются ПО ОДНОЙ, в порядке времени.
- L335 `form_of(rows, dep, ctx, book, cells=None)` — Форма книги на строках кассы: деньги НЕТТО, концентрация, дни.
- L394 `agrees_with_cell(packed, ctx, launch, dep=DEP, book=BOOK, now=N…` — Сверка с ячейкой семейства: те же деньги теми же правилами.
- L422 `cut_draws(packed, pool, sizes, dep, ctx, books=BOOKS, seeds=SEE…` — Случайные урезания ТОГО ЖЕ размера — по каждой книге своё.
- L453 `_median_of(draws, field)`
- L459 `beats(draws, form, fields=CTL_FIELDS)` — Доля зёрен, где СЛУЧАЙНОЕ урезание не хуже правила — по каждой величине спора. Считается общей мерой (`agree_…
- L470 `verdict_of(share, beat_max=BEAT_MAX)` — Фраза вердикта ВЫВОДИТСЯ из доли зёрен, а не стоит рядом с ней.
- L485 `repeats_of(taken, grid=PAUSE_GRID_H, exits=TRIGGER_EXITS)` — Шаг 0: сколько повторов у книги, чего они стоят и где лежат.
- L533 `step0_killer(rep, p=KILL_P_H, mode=KILL_MODE, min_n=MIN_REPEATS…` — Убийца шага 0: правило инертно — судить нечего, заявка закрыта.
- L558 `lev_perm(taken, rep_keys, perms=PERMS, high=HIGH_LEV, exits=TRI…` — Доля хвостовых исходов у повторов против остальных В ПОЛОСЕ ПЛЕЧА.
- L593 `shuffled(packed, books=BOOKS, seed=101, exits=TRIGGER_EXITS)` — Копия записей с ПЕРЕМЕШАННЫМИ метками исходов.
- L617 `planted(packed, keys, pnl=PLANT_PNL, books=BOOKS)` — Копия записей, где ПОВТОРАМ переписан исход на `pnl` долей маржи.
- L646 `cache_locked()` — Кэш реплея только ЧИТАЕТСЯ: писатель подменяется отказом.
- L669 `base_of(packed, dep, ctx, books=BOOKS, now=None, log=_quiet)` — База: касса на подготовленных записях и форма каждой книги.
- L679 `branch(packed, base, dep, ctx, pause_h, books=BOOKS, exits=TRIG…` — Одна ветка: состав с паузой, его форма и контроль того же размера.
- L714 `run(seeds=SEEDS, perms=PERMS, dep=DEP, deps=DEPS, books=BOOKS, …` — Механика целиком, в объявленном заданием порядке.
- L868 `killer_of(control, book, title, beat_max=BEAT_MAX, field=MAIN_F…` — Убийца шагов 1а–1б: случайное урезание не хуже правила.
- L890 `placebo_killer(s, book, beat_max=BEAT_MAX, field=MAIN_FIELD)` — Убийца 1в: плацебо (пауза после ТЕЙКА) даёт то же или лучше.
- L927 `lev_killer(lev, perm_max=PERM_MAX)` — Убийца 1г: разрыв принадлежит оси плеча.
- L944 `ceiling(packed, base, dep, ctx, books=BOOKS, seeds=SEEDS, p=VER…` — Шаг 1а: потолок с ИДЕАЛЬНЫМ ЗНАНИЕМ БУДУЩЕГО.
- L982 `calibrate(packed, base, dep, ctx, books=BOOKS, seeds=SEEDS, now…` — Калибровочная пара: найти подсаженное и промолчать на шуме.
- L1055 `forward_of(s, now=None)` — Шаг 3: правило вылета пула и то, чего пока не измерить.
- L1088 `overall(s)` — Итог механики — из того, какой убийца сработал ПЕРВЫМ.
- L1106 `_u(x, d=2)`
- L1110 `_p(x, d=1)`
- L1114 `_s(x, d=1)` — Доля без знака: доли, где знак бессмыслен (зелёные, доля зёрен).
- L1119 `_r(x)`
- L1123 `_n(x)`
- L1127 `_share_cell(c)`
- L1133 `FORM_HEAD = '| ветка | сделок | взято кассой | Σ $ …`
- L1137 `FORM_SEP = '|---|--:|--:|--:|--:|--:|--:|--:|--:|-…`
- L1141 `form_row(title, f)` — Строка формы — обязательные колонки заявки, все в одном месте.
- L1160 `report(s)`
- L1421 `main(argv=None)`

## research/mech_1d5e7287/controls_check.py · 36 строк

Проверить СВОИ негативные контроли той же машиной, что приёмка.

- L15 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L16 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L20 `OUT = os.path.join(ROOT, 'research', 'factory…`
- L23 `main()`

## research/mech_1d5e7287/rr_supply.py · 1505 строк

Механика 1d5e7287 — гейт RR ≥ 2 у длинной лестницы: заслонка ПОДАЧИ или фильтр КАЧЕСТВА.

- L104 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L105 `RESEARCH = os.path.dirname(HERE)`
- L106 `ROOT = os.path.dirname(RESEARCH)`
- L107 `OUT = os.path.join(HERE, 'out')`
- L134 `BAND = 'lo'` — --- объявлено ДО прогона ------------------------------------------------ Ни одно число здесь не назначено эт…
- L135 `GATE = 'hi'`
- L136 `RULER = 'safe'`
- L137 `DEPOSIT = 10000.0`
- L138 `SEED = 20260916`
- L139 `SEEDS = 200`
- L140 `SAMPLE_MULT = 3`
- L141 `WIN_SHARE = 0.95`
- L142 `DAY_SHARE = 1.0 / 3.0`
- L143 `HOLD_H = R.HOLD_H`
- L144 `MEM_LIMIT_MB = D10.MEM_LIMIT_MB`
- L147 `TAIL_EXITS = ('пол', 'ликвидация')` — Хвостовой исход позиции: пол капитуляции и ликвидация. Тейк и срок хвостом не являются — это выход по правилу.
- L149 `SUB_BANDS = (('RR < 1', None, 1.0), ('RR 1…1.5', 1.…` — Подполосы RR — ДИАГНОСТИКА, ячейки вердикта в них нет.
- L156 `LEV_BANDS = (('ровно 1×', 1.0, 1.0, False), ('выше …` — Полосы плеча — приём портрета хвоста (`DCA-tail-screen.md`): различие, исчезающее внутри полос плеча, есть пе…
- L160 `LOAD_CAPS = (0.25, 0.5)` — Загрузка, ограниченная долей депозита, — ДИАГНОСТИКА без выбора ячейки.
- L163 `BASE_WORST_DAY = '2026-08-12'` — Сутки базы, названные заявкой отдельной строкой: худший день базы (−25.11 $ при 28 позициях, `research/dca_pa…
- L166 `CAL_SHIFT = -0.05`
- L167 `CAL_SHIFT_MIN = 0.95`
- L172 `CHECK_N = 200` — Сколько гейтованных решений реплеить СВОИМ проходом, чтобы сверить его с живым кэшем бит в бит. Число объявле…
- L177 `MEM_RATIO = 10.0` — Во сколько раз разобранная в память запись дороже своей строки в кэше. Измерено на живом кэше книг (24.9 МБ н…
- L180 `estimate(n_recs, path=None)` — Чего будет стоить реплей: память и время, названные ДО счёта.
- L212 `pair_of(ruler)` — Пара реплея линейки: (правило, параметр, сторона) — ключ кэша.
- L219 `band_bounds(band)` — Границы полосы RR. Читаются у оси `rr_band` пространства фабрики.
- L233 `in_band(rr, band)` — Отношение попадает в полосу? `None` — НЕ попадает ни в какую.
- L252 `leg_keep(band, side='long', edge_bp=None)` — Предикат отбора ног: край книги плюс полоса. Одна формула на все полосы — гейт книг есть частный случай `band…
- L266 `pick_legs(legs, band, side='long', edge_bp=None)` — Ноги полосы из уже прочитанного списка.
- L274 `stream_legs(paths, keep=None, log=print, limit_hours=None)` — Ноги журнала листов ПОТОКОМ, геометрией `tournament._leg`.
- L327 `_median(xs)`
- L335 `day_of(ts)`
- L339 `supply_table(legs, edge_bp=None)` — Подполосы RR по суткам и рукам — шаг 0, печатается ПЕРВЫМ.
- L386 `measurable(table, days_total)` — Измеримость шага 0: решений полосы меньше чем в трети суток — судить нечего, и вердикт этот выводится из ЧИСЛ…
- L408 `declared_sample(legs, n_gate, mult=SAMPLE_MULT, seed=SEED)` — Объявленная выборка полосы: `mult × n_gate` ног, равномерно, зерно номером. Полоса меньше выборки — берётся ц…
- L428 `cache_path(band=BAND)` — Кэш СЕСТРЫ — свой файл. Живой кэш книг не трогается ни при каком исходе: он описывает другой состав, и подпис…
- L434 `cache_sig(band=BAND)` — Подпись кэша сестры: подпись живого реплея плюс ПОЛОСА.
- L445 `replay(legs, ruler=RULER, src=None, log=print, path=None, band=…` — Исходы решений — ТЕМ ЖЕ проходом, что у живых длинных книг.
- L490 `live_recs(ruler=RULER, log=print)` — Исходы ГЕЙТОВАННЫХ решений — из живого кэша книг, только чтение.
- L500 `cache_check(mine, live)` — Реплей гейтованных ног обязан воспроизводить живой кэш БИТ В БИТ.
- L559 `rows_from(taken, deposit, ruler, now=None)` — Записи реплея с выданной маржой → строки журнальной формы.
- L590 `net(rows, ctx, log=print)` — Издержки — в КАЖДУЮ сделку, тем же ядром, что у живых книг.
- L598 `net_frac(rows)` — Нетто-исход решения в долях маржи — только у ПОЛНОСТЬЮ измеренных.
- L617 `decision_rows(recs, ctx, ruler=RULER, deposit=DEPOSIT, log=prin…` — Псевдо-строки «одно решение — один билет»: кассы здесь нет вовсе.
- L633 `outcome_stats(rows, name='')` — Мера исходов набора решений: медиана и среднее нетто в долях маржи, доля хвостовых исходов, глубина лестницы.
- L664 `_med_tail(rows)` — Пара «медиана нетто, доля хвоста» для одного набора строк.
- L673 `seed_test(gate_rows, band_rows, seeds=SEEDS, seed0=SEED)` — Гейт против СЛУЧАЙНОЙ выборки того же размера из «полоса ∪ гейт».
- L719 `gate_verdict(st, win=WIN_SHARE)` — Вердикт шага 1б — ВЫВЕДЕН из чисел, а не поставлен рядом с ними.
- L737 `lev_split(gate_rows, band_rows, seeds=SEEDS, seed0=SEED)` — То же сравнение ВНУТРИ полос плеча: различие, исчезающее внутри полос, есть переодетое плечо.
- L763 `mech_check(gate_st, band_st)` — Проверка НАЗВАННОГО механизма: у полосы доливов обязано быть больше.
- L789 `calibration(gate_rows, seeds=SEEDS, seed0=SEED, mult=SAMPLE_MUL…` — Найти подсаженное и промолчать на копии. Литералы объявлены выше.
- L836 `book_rows(recs, ruler=RULER, deposit=DEPOSIT, ctx=None, log=pri…` — Книга на записи: касса и колонки — кодом ЖИВЫХ длинных книг.
- L852 `book_stats(rows, deposit=DEPOSIT)` — Форма книги — `run_paper._stats`, та же, которой судят живые.
- L857 `daily_usd(rows)` — День ВЫХОДА → нетто в долларах. День — когда деньги стали известны.
- L866 `daily_no(rows)` — Тот же ряд, но ключом НОМЕР суток: правило вылета пула и связь книг считаются по номерам, а не по датам строк…
- L876 `ratio(st)` — Доход на просадку книги. Просадки нет — величина НЕ СУЩЕСТВУЕТ, и прочерк здесь честнее бесконечности.
- L887 `book_seed_test(sister_rows, base_rows, deposit=DEPOSIT, seeds=S…` — База против СЛУЧАЙНЫХ подмножеств решений сестры того же числа.
- L928 `cap_rows(recs, ruler=RULER, deposit=DEPOSIT, pot=None)` — Книга ТОЙ ЖЕ кассой (`run_d6.ration`) при заданном размере кассы.
- L951 `load_caps(recs, ruler=RULER, deposit=DEPOSIT, caps=LOAD_CAPS, c…` — Форма при загрузке, ограниченной долей депозита — ДИАГНОСТИКА.
- L978 `shape(rows, deposit=DEPOSIT, declared_at=None)` — Правило вылета пула по форме — `pool.shape_why`, оно же у кандидатов.
- L1008 `run(limit=None, seeds=SEEDS, steps=(0, 1, 2, 3), src=None, log=…`
- L1235 `_p(x, d=2)`
- L1239 `_u(x)`
- L1243 `_n(x)`
- L1247 `_st_row(name, st)`
- L1258 `report(s)`
- L1462 `publish(name)`
- L1467 `main(argv=None)`

## research/mech_258a860c/budget_book.py · 1516 строк

Механика 258a860c — БЮДЖЕТ МАРЖИ короткой книги h24.

- L72 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L73 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L74 `OUT = os.path.join(HERE, 'out')`
- L93 `MECH = '258a860c'`
- L94 `ART = 'BUDGET-book'`
- L97 `BOOK = 'safe_h'` — --- объявлено ЗАДАНИЕМ, а не этим файлом --------------------------------
- L98 `RULER = S.BOOKS[BOOK]`
- L99 `DEP = 10000.0`
- L100 `GRID = (0.1, 0.2, 0.3)`
- L101 `VERDICT_B = 0.2`
- L106 `DEPS = (10000.0, 100000.0)` — Депозиты замера. $1k исключён заданием: там билет стоит на биржевом полу ($25 = `rules.floor_of`), и уменьшит…
- L107 `DEP_SKIP = 1000.0`
- L108 `DEP_SKIP_WHY = 'билет стоит на биржевом полу — бюджет …`
- L111 `HALF = 2.0` — Делитель остатка из формулы заявки: «не больше ПОЛОВИНЫ остатка».
- L112 `SEEDS = AG.SEEDS`
- L114 `BEAT_MAX = 0.1` — Убийца 2: перемешанные множители не хуже бюджета в ≥ 10 % зёрен.
- L116 `LOAD_MAX = 0.2` — Убийца 3: средняя загрузка базы ≥ 0.20 — ячейка режет каждый день.
- L119 `FLOOR_SHARE_MAX = 0.05` — Доля «ниже пола билета» от взятых, выше которой правило читается как отбор по времени и требует другого контр…
- L121 `NAMED_DAYS = ('2026-09-12', '2026-09-13')` — Худшие дни базы — названы заданием, деньги за них идут отдельной строкой.
- L123 `CALIB_MULT = 0.5` — Множитель равномерной калибровки: любой, лишь бы не единица.
- L125 `PLANT_N = 25` — Подсаженный тесный час: сколько позиций и с каким исходом (задание).
- L126 `PLANT_PNL = -0.9`
- L127 `HOUR = 3600.0`
- L130 `COLS = (('usd', '$ всего', False), ('ratio', '…` — Колонки спора. Порядок — порядок показа; `low` значит «меньше лучше».
- L142 `_quiet(*_a)`
- L146 `log_line(msg)`
- L152 `class Sizer` — Читатель решений кассы: сколько книга держит открытыми СЕЙЧАС.
  - L167 `Sizer.__init__(self, deposit, rows, base_share, floor)`
  - L188 `Sizer.sync(self, now)` — Вобрать новые взятые записи и вернуть деньги вышедших.
  - L213 `Sizer.desk_margin(self, r)` — Маржа, которую касса назначила бы БЕЗ правила.
  - L217 `Sizer.record(self, r, mult)` — Множитель этого решения — и списком (порядок очереди), и картой.
  - L231 `Sizer.share(self, r)`
  - L244 `Sizer.decide(self, r, _held)`
  - L248 `Sizer.emit(self, r, want)` — Перевести желаемую маржу в долю счёта, соблюдая пол билета.
  - L272 `Sizer.finish(self, c)` — Свой счёт эквити против итога кассы. Расхождение — отказ.
- L292 `class Budget` — Правило заявки: маржа = min(билет, остаток / 2).
  - L295 `Budget.__init__(self, b, deposit, rows, base_share, floor, half=HALF)`
  - L301 `Budget.decide(self, r, held)`
- L306 `class Uniform` — Калибровка: ТЕ ЖЕ позиции с маржой, умноженной на один множитель.
  - L321 `Uniform.__init__(self, mult, base_margin, deposit, rows, base_share, fl…`
  - L326 `Uniform.decide(self, r, _held)`
- L336 `class Shuffle` — Контроль: те же множители, розданные позициям случайно.
  - L346 `Shuffle.__init__(self, mults, deposit, rows, base_share, floor)`
  - L350 `Shuffle.decide(self, r, _held)`
- L359 `key_of(r)` — Ключ решения: имя и секунда. Тот же, что у кэша реплея.
- L364 `class sized` — Касса с размером от правила — на время одного вызова, и обратно.
  - L374 `sized.__init__(self, make)`
  - L379 `sized.__enter__(self)`
  - L403 `sized.__exit__(self, *_a)`
- L408 `budget_maker(b, book=BOOK, half=HALF)` — Бюджет как свойство СТОРОНЫ: пол билета берётся у книги.
- L415 `plain_maker(book=BOOK)` — Обёртка без правила: та же книга, только с измерением загрузки.
- L424 `book_form(cache, ctx, launch, dep=DEP, book=BOOK, maker=None, n…` — Форма книги на этих записях — ТЕМИ ЖЕ функциями, что касса.
- L454 `agrees_with_cell(cache, ctx, launch, dep=DEP, book=BOOK, now=No…` — Сверка с ячейкой семейства: те же деньги теми же правилами.
- L479 `load_of(sizer, deposit, hour=HOUR)` — Загрузка книги: доля депозита в марже открытых позиций по ЧАСАМ.
- L513 `columns(st, cell=None, sizer=None, named=NAMED_DAYS)` — Колонки спора. Чего нет — прочерк, а не ноль.
- L563 `_ts_of(day)`
- L570 `base_margins(sizer)` — Маржа базы по решениям: {(имя, момент): маржа}.
- L577 `calib_uniform(cache, ctx, launch, base_cols, base_sizer, mult=C…` — Нога «молчать на шуме»: равномерное уменьшение не меняет формы.
- L641 `class NoMarket` — Рынок, которого в калибровке нет: охрана не срабатывает ни разу.
  - L649 `NoMarket.__init__(self)`
  - L652 `NoMarket.k_star(self, _at, _pct, _last, down=False)`
- L657 `planted(cache, b=VERDICT_B, dep=DEP, n=PLANT_N, pnl=PLANT_PNL, …` — Копия данных с подсаженным ТЕСНЫМ ЧАСОМ: n позиций разом.
- L709 `calib_planted(cache, dep=DEP, b=VERDICT_B, book=BOOK, now=None,…` — Нога «найти подсаженное»: тесный час обязан быть срезан бюджетом.
- L774 `shuffle_cell(cache, ctx, launch, mults, seed, dep=DEP, book=BOO…` — Одно зерно контроля: те же множители, розданные случайно.
- L789 `sample_cell(cache, ctx, launch, pool, n_keep, seed, dep=DEP, bo…` — Одно зерно контроля выборкой: `n_keep` решений базы наугад.
- L809 `control_kind(floor_share, limit=FLOOR_SHARE_MAX)` — Какой контроль обязан считаться — решает ЧИСЛО, а не автор.
- L831 `control(cache, ctx, launch, mults, seeds=SEEDS, dep=DEP, book=B…` — Контроль на `seeds` зёрнах — тем розыгрышем, который выбрало число.
- L862 `taken_keys(sizer)` — Решения, которые касса ВЗЯЛА: (имя, момент, сторона).
- L874 `beat(draws, value, field)` — Доля зёрен, где случайная раскладка НЕ ХУЖЕ — мерой проекта.
- L879 `_med(xs)`
- L886 `killer_one(base, cell)` — Потолок на записи: ячейка вердикта против базы на тех же сутках.
- L921 `killer_two(cell, ctl, beat_max=BEAT_MAX)` — Контроль: выигрыш от ЗАНЯТОСТИ книги или от случайности.
- L954 `killer_three(load, cell, load_max=LOAD_MAX, b=VERDICT_B)` — Загрузка: режет ли ячейка каждый день.
- L981 `killer_four(cell, declared_at=None)` — Форвард: правило вылета пула по ряду суток — с пометкой, чем судится.
- L1012 `bite_table(packed, ctx, launch, dep=DEP, now=None, log=_quiet)` — Укус коротких книг — число, которого нет нигде, и печатается оно ПЕРВЫМ.
- L1040 `run(seeds=SEEDS, limit=None, grid=GRID, b_verdict=VERDICT_B, de…`
- L1176 `_verd(x)`
- L1182 `_u(x)`
- L1186 `_pp(x, d=1)`
- L1190 `_p(x, d=1)`
- L1194 `_n(x)`
- L1198 `_r(x)`
- L1202 `_col(f, v)`
- L1214 `_cols_table(rows)`
- L1226 `_taken_line(base, cell, limit)` — Число взятых обязано СОЙТИСЬ или разница названа — числом, не прозой.
- L1265 `_named_table(rows)`
- L1279 `_load_table(rows)`
- L1293 `report(s)`
- L1483 `_verdict_cell(s)`
- L1490 `main(argv=None)`

## research/mech_258a860c/controls_check.py · 37 строк

Проверить СВОИ негативные контроли той же машиной, что приёмка.

- L16 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L17 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L21 `OUT = os.path.join(ROOT, 'research', 'factory…`
- L24 `main()`

## research/mech_2859b3d4/controls_check.py · 103 строк

Машина негативных контролей этой механики: подделка → сюита падает.

- L35 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L37 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L38 `SUITE = 'research/mech_2859b3d4/test_drift.py'`
- L39 `REPORT = 'research/factory/out/build.json'`
- L42 `sha(p)`
- L47 `run()` — Код возврата и ИМЕНА провалившихся проверок, а не только код.
- L58 `main(report=None)`

## research/mech_2859b3d4/drift.py · 1033 строк

Дрейф после экстремального начисления funding: ядро механики.

- L74 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L75 `RESEARCH = os.path.dirname(HERE)`
- L76 `ROOT = os.path.dirname(RESEARCH)`
- L89 `MS_S = 1000`
- L90 `MS_H = 3600000`
- L91 `MS_D = 86400000`
- L95 `ENTRY_LAG_S = 3`
- L96 `ENTRY_MAX_LAG_S = 10`
- L97 `EXIT_S = 1800`
- L106 `EXIT_MAX_LAG_S = ENTRY_MAX_LAG_S` — Допуск выхода. Заявка говорит «первый снимок ≥ T+1800 с» и верхней границы не называет. Без границы дыра в за…
- L107 `TICKET_USD = 1000.0`
- L108 `LEVERAGE = 1.0`
- L111 `VERDICT_BAND = 'lt1'` — Полосы ставки. Судит первая, остальные печатаются рядом и не судят.
- L112 `BANDS = (('lt1', None, -0.01, -1), ('m1_m05', -…`
- L119 `BAND_TITLE = {'lt1': '< −1 %', 'm1_m05': '−1…−0.5 %'…`
- L125 `COMMISSION_BP = float(TR.ROUND_COST_BP)` — Издержки. Оба числа ВВЕЗЕНЫ, а не повторены: круг тейкера живёт в `trades.ROUND_COST_BP`, живое проскальзыван…
- L126 `SLIP_BP = float(CO.SLIP_BP)`
- L127 `FLAT_COST_BP = COMMISSION_BP + 2 * SLIP_BP`
- L130 `WALK_COST_BP = COMMISSION_BP` — Проход по лесенке САМ несёт проскальзывание — константу к нему не добавляют, иначе одно и то же заплачено два…
- L133 `SEEDS = 200` — Контроли и нули
- L134 `RNG_SEED = 0`
- L135 `MIN_COVER = 0.7`
- L136 `K1_MAX_SHARE = 0.05`
- L137 `CONTROL_GAP_H = 2`
- L138 `CONTROL_MAX_RATE = 0.002`
- L139 `TOP_DAYS = 3`
- L140 `K4_MIN_EVENTS = 30`
- L141 `FORWARD_FROM = '2026-09-24'`
- L144 `PROFILE_POINTS = (-60, -2, 0, 1, 3, 60, 300, 900, 1800)` — Профиль середины. Диагностика, не вердикт.
- L145 `PROFILE_BASE_S = -60`
- L146 `PROFILE_TOL_S = 60`
- L150 `NEXT_FRACTIONS = (0.25, 0.5, 0.75, 1.0)` — Профиль ДО СЛЕДУЮЩЕГО начисления: долями интервала, потому что шаг у площадки разный (1, 2, 4 и 8 ч), и «чере…
- L151 `FLOW_WINDOW_S = 60`
- L155 `DIAG_CAP_S = 180` — Сплошное диагностическое окно после расчёта: в нём меряется дыра записи. Прогон обязан прочитать ровно его; д…
- L156 `DEPTH_FIELD = '0025'`
- L159 `class Empty` — Ноль наблюдений при непустом входе.
- L170 `band_of(rate)` — Полоса ставки или None — «вне объявленных полос».
- L198 `side_of_band(band)` — Сторона позиции полосы. −1 шорт, +1 лонг, None — полосы нет.
- L215 `legs_of(side)` — Какие стороны стакана ест сделка: (вход, выход).
- L225 `snapshot_index(ts_list, lo_ms, hi_ms)` — Индекс ПЕРВОГО снимка в окне [lo, hi] либо None.
- L240 `first_after_s(ts_list, t_ms, lag_s=ENTRY_LAG_S, cap_s=DIAG_CAP_…` — Задержка ПЕРВОГО снимка не раньше T+`lag_s`, секундами.
- L263 `entry_exit(ts_list, t_ms, entry_lag_s=ENTRY_LAG_S, entry_max_s=…` — (индекс входа, индекс выхода, причина непокрытия).
- L290 `ladder(snap, kind)` — Уровни стороны стакана, от ЛУЧШЕЙ цены. `kind` — 'b' либо 'a'.
- L309 `walk_open(levels, usd)` — Открыть на `usd` долларов нотионала проходом по лесенке.
- L329 `walk_close(levels, coins)` — Закрыть ровно `coins` монет проходом по лесенке.
- L346 `depth_usd(snap, kind, field=DEPTH_FIELD)` — Глубина в 25 б.п. от лучшей цены, долларами. None — поля нет.
- L365 `take_bp(p_in, p_out, side, cost_bp)` — Взятие позиции нетто, в базисных пунктах.
- L378 `mid(snap)` — Середина стакана. None — цены нет.
- L386 `spread_bp(snap)` — Спред снимка в базисных пунктах середины. None — цены нет.
- L394 `best_prices(s_in, s_out, side)` — Цены тейкера по лучшим ценам: (вход, выход). Спред внутри.
- L401 `flow_usd(prints, t0_ms, t1_ms)` — Лента за окно: продано минус куплено, долларами.
- L429 `measure_event(snaps, t_ms, side, ticket_usd=TICKET_USD, prints=…` — Одна сделка ячейки. Возвращает строку замера (словарь).
- L534 `usd_of(row, field='flat_bp')` — Деньги строки: базисные пункты × билет. None — прочерк.
- L542 `profile_bp(snaps, t_ms, points=PROFILE_POINTS, base_s=PROFILE_B…` — Ход середины от T+`base_s`, в базисных пунктах, по точкам.
- L566 `profile_to_next(snaps, t_ms, next_ms, fracs=NEXT_FRACTIONS, bas…` — Ход середины от T+`base_s` ДО следующего начисления, долями пути.
- L598 `lag_stats(rows)` — Дыра записи у границы часа: задержка входа и выхода, секундами.
- L622 `_finite(xs)`
- L626 `stat_block(vals)` — Медиана, среднее, перцентили, доля выше круга. Пусто — отказ.
- L647 `day_no(ts_ms)`
- L651 `daily_usd(rows, field='flat_bp')` — {номер суток: деньги за эти сутки}. Непокрытые строки не считаются.
- L667 `without_top_days(daily, k=TOP_DAYS)` — Сумма без `k` лучших суток. Колонка обязательная: концентрация переворачивает знак, и без неё эпизод читается…
- L674 `by_name(rows, field='flat_bp')` — {имя: деньги}. Имя берётся из строки замера.
- L686 `halves(rows, field='flat_bp')` — Деньги первой и второй половин окна по КАЛЕНДАРЮ, не по числу сделок: половина, в которой сделок вдвое больше…
- L701 `form(rows, field='flat_bp', top=TOP_DAYS)` — Форма по суткам — ТОЙ ЖЕ мерой, которой судят живые книги.
- L729 `k0(rows, min_share=MIN_COVER)` — Доля событий со снимком входа и выхода. Печатается ПЕРВОЙ.
- L799 `control_times(hours, accruals, events, gap_h=CONTROL_GAP_H, max…` — Границы часа, годные в контроль.
- L823 `seed_shares(ev_vals, pools, seeds=SEEDS, rng_seed=RNG_SEED)` — Доля зёрен, где случайная выборка ТОГО ЖЕ размера не хуже события.
- L859 `k1(sh, max_share=K1_MAX_SHARE)` — Вердикт контроля. Мертва, если случайная не хуже в ≥ 5 % зёрен хотя бы по ОДНОЙ из двух величин.
- L875 `percentile_among(x, xs)` — Перцентиль значения среди контролей. None — сравнивать не с чем.
- L887 `calib_percentile(ev_rows, ctl_rows_by_key, key_of, field='flat_…` — Средний и медианный перцентиль события среди СВОИХ контролей.
- L910 `placebo_shares(ev_med, pool_vals, n, seeds=SEEDS, rng_seed=RNG_…` — Метка события, поставленная случайным начислениям тех же имён.
- L928 `k3(sh)` — Мертва, если медиана события НЕ ВЫШЕ p95 плацебо-медиан.
- L942 `k2(rows, field='walk_bp')` — Реплей проходом по лесенке. Мертва, если медиана взятия нетто ≤ 0 либо медиана дня < 0.
- L972 `forward_day(day=FORWARD_FROM)` — Номер суток, с которых начинается форвард.
- L977 `k4(rows, field='flat_bp', from_day=None, min_events=K4_MIN_EVEN…` — Суд вперёд правилом пула. До календаря вердикта НЕТ ВОВСЕ.
- L1010 `KILLERS = ('K0', 'K1', 'K2', 'K3', 'K4')`
- L1013 `verdict(res)` — Порядок обязателен, сработавший убийца закрывает.

## research/mech_2859b3d4/run_drift.py · 894 строк

Прогон механики «дрейф после экстремального начисления funding».

- L55 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L56 `RESEARCH = os.path.dirname(HERE)`
- L57 `ROOT = os.path.dirname(RESEARCH)`
- L71 `OUT = os.path.join(HERE, 'out')`
- L72 `BOOK = os.path.join(RESEARCH, 'b1_book', 'out'…`
- L73 `TRADES = os.path.join(RESEARCH, 'b1_book', 'out'…`
- L74 `FUNDING = os.path.join(RESEARCH, 'a1_universe', '…`
- L75 `REPORT = os.path.join(OUT, 'MECH-drift-1m.md')`
- L76 `DATA = os.path.join(OUT, 'drift.json')`
- L77 `STATE = os.path.join(OUT, 'state.json')`
- L78 `LOG = os.path.join(OUT, 'run.log')`
- L79 `PUBLISH = os.path.join(ROOT, 'tools', 'publish.sh…`
- L83 `EXIT_HORIZONS = (60, 300, 900, 1800)` — Горизонты выхода. Судит 1800 с (ячейка вердикта), остальные — чувствительность и только.
- L86 `ENTRY_LAGS = (3, 10, 30)` — Задержки входа, которые печатаются рядом: заявка объявила 3 с и спрашивает, насколько число держится, если оп…
- L89 `QUIET_SAMPLE = 900` — Тихих начислений в окне сотни тысяч; контролю нужна выборка, и её размер объявлен здесь, а не подобран: столь…
- L93 `PLACEBO_MULT = 20` — Пул плацебо: во сколько раз больше числа событий. Каждое зерно тянет из него выборку размером с событие, поэт…
- L98 `CLOCK_SKEW_MS = 120000` — Запас на расхождение часов: файл назван по часам сборщика, метка снимка — биржевая. Две минуты — заведомо бол…
- L101 `_hour(ms)` — Имя часового файла записи. Раскладку задаёт сам сборщик.
- L106 `ts_of_line(line)` — Метка снимка без разбора всей строки.
- L128 `_keeper(windows)` — Разбор, оставляющий только строки нужных окон.
- L145 `read_snaps(sym, windows)` — Снимки имени в окнах, по возрастанию метки.
- L176 `read_prints(sym, t0, t1)` — Лента имени в окне, кортежами `(метка, сторона, цена, объём)`.
- L193 `load_rates(sym)` — Ряд начислений имени: (метки мс, ставки). Пусто — ряда нет.
- L226 `collect_events(symbols, lo_ms, hi_ms, log=print)` — Начисления всех имён записи в окне: список строк-событий.
- L254 `event_windows(t_ms, horizons=EXIT_HORIZONS, lags=ENTRY_LAGS, pr…` — Окна записи, нужные одному событию.
- L286 `measure_one(ev, ticket, horizons=EXIT_HORIZONS, lags=ENTRY_LAGS…` — Событие целиком: сделка ячейки, соседние горизонты, профиль, лента.
- L322 `measure_plain(sym, t_ms, side, ticket, next_ms=None)` — Сделка ячейки без диагностики — контроль и плацебо.
- L339 `control_plan(events, accrual_by_sym, gap_h=DR.CONTROL_GAP_H)` — {(имя, сутки): [границы часа]} — что мерить контролем.
- L361 `_fmt(v, d=2, dash='—', suffix='')`
- L367 `_plain(v, d=1, dash='—')`
- L375 `band_table(rows_by_band, ticket)` — Взятие по горизонтам и полосам, нетто, в базисных пунктах.
- L397 `profile_table(rows_by_band)` — Ход середины от T−60 с, б.п., медиана / среднее.
- L419 `report(res, at)` — Отчёт. Каждая вердиктовая фраза ВЫВЕДЕНА из своего числа.
- L622 `state(step, **kw)`
- L629 `main(argv=None)`

## research/mech_357a7c60/controls_check.py · 47 строк

Негативные контроли механики 357a7c60 — СУДИТ САМА ПРИЁМКА.

- L22 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L27 `DEFAULT = os.path.join('research', 'factory', 'ou…`
- L30 `main(report=None)`

## research/mech_357a7c60/controls_run.py · 80 строк

Кусаются ли подделки правил ПРОГОНА (`run_squeeze.py`).

- L23 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L24 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L28 `TESTS = 'research/mech_357a7c60/test_squeeze_fu…`
- L29 `FILE = 'research/mech_357a7c60/run_squeeze.py'`
- L31 `CONTROLS = [{'old': ' if not side.get("ok"):', 'ne…`
- L41 `main()`

## research/mech_357a7c60/run_squeeze.py · 346 строк

Прогон механики 357a7c60 — топливо сквиза по ходу позиции.

- L34 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L35 `RESEARCH = os.path.dirname(HERE)`
- L36 `ROOT = os.path.dirname(RESEARCH)`
- L57 `OUT = os.path.join(HERE, 'out')`
- L58 `ART = 'MECH-squeeze'`
- L59 `BOOK_KEYS = P.BOOK_KEYS`
- L60 `MAIN_DEP = P.MAIN_DEP`
- L61 `_LAST = {}`
- L68 `summary_names(root)`
- L76 `read_name(root, sym)` — Все часовые строки одного имени. Битая строка пропускается.
- L94 `name_rows(root, names, log=print, every=100)` — Генератор (имя, строки) — по одному имени в памяти за раз.
- L108 `write_status(out, tag, status)` — Состояние файлом: прогон, убитый ядром, не пишет ничего, и снаружи это неотличимо от «не запускали».
- L119 `publish(name)`
- L129 `money_cell(cache, views, changed, ctx, launch, base, seeds, idx…` — Деньги одной ячейки оси: правило, контроль, концентрация, дни.
- L167 `run(seeds=P.SEEDS, perm_seeds=SQ.PERM_SEEDS, axis=SQ.AXIS_S, su…`
- L287 `main(argv=None)`

## research/mech_357a7c60/squeeze_fuel.py · 1138 строк

Механика 357a7c60 — топливо сквиза по ходу позиции.

- L81 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L82 `RESEARCH = os.path.dirname(HERE)`
- L83 `ROOT = os.path.dirname(RESEARCH)`
- L107 `HOUR = WV.HOUR`
- L109 `AXIS_S = (0.005, 0.01, 0.02)` — --- объявлено заданием ДО прогона, после результата не меняется -------
- L110 `MIN_USD = 1000.0`
- L111 `MIN_MARKED = 30`
- L112 `SIDE_BAND = 0.1`
- L113 `COVER_BLOCK = 0.5`
- L114 `COVER_WARN = 0.9`
- L115 `DIAG_MIN = 0.5`
- L116 `BEAT_MAX = 0.1`
- L117 `CTL_SEEDS = P.SEEDS`
- L118 `BOOKS_NEED = 2`
- L119 `TAIL_CUT = 0.25`
- L120 `PERM_SEEDS = 200`
- L121 `LOSS_STOP = 0.25`
- L128 `MIN_CALIB_USD = 1000000.0` — --- служебные допуски: свойства записи, а не гипотезы ------------------ Пол калибровки отделяет «НЕ ИЗМЕРЕНО…
- L129 `MARK_COLUMN = {'Buy': 'liq_short', 'Sell': 'liq_long'}`
- L130 `LIQ_FIELDS = ('liq_short', 'liq_long')`
- L131 `EXIT_LABEL = 'поток'`
- L132 `PERM_SEED0 = 3570000`
- L135 `middle(axis=AXIS_S)` — Судимая ячейка — СЕРЕДИНА объявленной оси, а не лучшая.
- L144 `hour_measured(row)` — Час измерим? Сводка есть, поля ликвидаций и оборота заполнены.
- L161 `flow_of(row, field)` — (доллары потока, оборот часа) либо (None, None) — НЕ ИЗМЕРЕНО.
- L168 `fold_calib(rows, acc=None)` — Доллары каждой метки в часах роста и падения — по ОДНОМУ имени.
- L203 `hour_no(hour)` — Номер календарного часа из метки сводки «ГГГГ-ММ-ДД-ЧЧ».
- L214 `_zero_marks()`
- L218 `new_calib()`
- L224 `decide_side(usd, band=SIDE_BAND, min_usd=MIN_CALIB_USD)` — Какая метка означает «выбит ШОРТ». Решают ДАННЫЕ.
- L303 `calib_halves(acc, band=SIDE_BAND, min_usd=MIN_CALIB_USD)` — Та же сторона на половинах записи: кодировка обязана НЕ МЕНЯТЬСЯ.
- L335 `calibrate(name_rows, band=SIDE_BAND, min_usd=MIN_CALIB_USD)` — Сторона по всей записи сводок. `name_rows` — пары (имя, строки).
- L359 `views_of(cache, rulers=None)` — Лёгкий взгляд на записи: путь ядра, хвост, сама запись.
- L377 `live_hours(view)` — Часы, в которые правило вправе смотреть: СТРОГО до выхода.
- L391 `hour_key(at, k)` — Календарный час k-го часа жизни позиции.
- L401 `flow_cells(views, hours, field)` — {(имя, номер часа): (доллары потока, оборот)} по часам жизни.
- L424 `is_marked(val, turn, s, min_usd=MIN_USD)` — Час помечен? Доля выкупа шортов в обороте часа ≥ `s` ПРИ потоке не меньше `min_usd`.
- L442 `marked_hour(view, cells, s, min_usd=MIN_USD)` — Первый помеченный час позиции либо None; рядом — что измерено.
- L458 `mark_all(views, cells, s, min_usd=MIN_USD)` — {ключ сделки: час выхода} по всем записям — и счёт измеримости.
- L471 `apply_flow(cache, changed, why=EXIT_LABEL)` — Кэш с выходами по потоку: та же запись, закрытая отметкой часа k.
- L486 `refuse_if_empty(n_names, side, root='')` — Ноль строк при непустом каталоге сводок — ОТКАЗ, а не вердикт.
- L500 `coverage(views, cells)` — Покрытие журнала сводками: у скольких позиций измерим КАЖДЫЙ час.
- L544 `marked_share(views, cells, s, min_usd=MIN_USD)` — Доля часов жизни, помеченных правилом, — среди ИЗМЕРИМЫХ часов.
- L566 `by_book(views, changed, books)` — Помеченные позиции по КНИГАМ: линейка кормит книгу, не наоборот.
- L584 `worst_hour(path)` — Час худшей отметки пути; при повторе минимума — ПЕРВЫЙ из них.
- L598 `before_worst(views, changed, tail_only=True)` — Всплеск РАНЬШЕ худшей отметки хотя бы на час — доля от хвоста.
- L626 `shuffle_cells(cells, rnd)` — Тот же поток, розданный ДРУГИМ именам ТОГО ЖЕ часа.
- L647 `permuted_marks(views, cells, s, seeds=PERM_SEEDS, min_usd=MIN_U…` — Поток, ПЕРЕМЕШАННЫЙ между именами тех же часов — диагностика.
- L670 `perm_stats(real, draws)` — Настоящий поток против перемешанного: доля зёрен не хуже.
- L685 `guard_cross(views, changed, mkt, pct, kmax)` — Пересечение с охраной рынком: кого закрывают ОБА правила.
- L718 `shape_of(stats_cell)` — Форма по дням — мерой проекта (`stability.stats`), не своей.
- L730 `_cell_of(art, s)`
- L737 `verdict(art)` — Убийцы по порядку; сработавший закрывает заявку.
- L886 `reading(art)` — Одна фраза итога — ВЫВЕДЕННАЯ из строк вердикта, а не дописанная.
- L903 `_pct(x, d=1)`
- L907 `_pp(x, d=1)`
- L911 `_usd(x)`
- L915 `_i(x)`
- L919 `_f(x, d=2)`
- L923 `_side_table(side)`
- L935 `_e(x)`
- L939 `_cells_table(art)`
- L966 `_money_table(art, cell)`
- L995 `report(art)` — Отчёт. Каждое число, которого нет, — прочерк с причиной.

## research/mech_374e2591/controls_check.py · 95 строк

Машина негативных контролей механики 374e2591: подделка — сюита падает.

- L26 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L27 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L28 `SUITE = 'research/mech_374e2591/test_floor_sist…`
- L34 `sha(p)`
- L39 `run_suite()` — (прошло, вывод) — ровно так, как это делает приёмка.
- L44 `main()`

## research/mech_374e2591/floor_sister.py · 1222 строк

Механика 374e2591 — пол капитуляции 0.75 у безопасной короткой книги h24.

- L77 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L78 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L79 `OUT = os.path.join(HERE, 'out')`
- L80 `CACHE_DIR = os.path.join(HERE, 'cache')`
- L103 `ART = 'FLOOR-sister'`
- L104 `MECH = '374e2591'`
- L106 `BOOK = 'safe_h'` — --- назначено ЗАДАНИЕМ, а не этим файлом --------------------------------
- L107 `RULER = S.BOOKS[BOOK]`
- L108 `DEP = 10000.0`
- L109 `FLOOR_KEY = 'f75'`
- L111 `FLOOR = dict(SS.FLOORS)[FLOOR_KEY]` — --- взято у объявленных источников, а не назначено здесь ----------------
- L112 `BASE_FLOOR = R.floor_frac_of(BOOK, D2.FLOOR_FRAC)`
- L113 `GUARD = R.wave_guard_of(BOOK)`
- L114 `AGE_D = R.min_age_days(BOOK)`
- L115 `SEEDS = P.SEEDS`
- L116 `EXIT = 'пол'`
- L117 `TAIL_EXITS = T.TAIL_EXITS`
- L122 `WORST_SHARE = 2.0 / 3.0` — --- пороги убийц, объявленные ЗАДАНИЕМ до прогона ----------------------- (А) худший день сестры не глубже эт…
- L124 `BEAT_MAX = 0.05` — (Б) доля зёрен, при которой случайные выходы убивают правило.
- L126 `MIN_FWD_DAYS = 10` — (Г) суток со сделками, начиная с которых судит правило формы пула.
- L128 `LIQ_TOL_BP = 1.0` — Сколько долей маржи считать расхождением при сверке цены ликвидации.
- L129 `HOUR = 3600.0`
- L130 `EPS = 1e-09`
- L133 `_quiet(*_a)`
- L137 `log_line(msg)`
- L143 `floor_level(rec, frac=None)` — Цена пола и pnl на ней для ОДНОЙ записи. Не посчитать — причина.
- L188 `levels_of(views, frac=None)` — Уровни пола по записям: {ключ: pnl пола} и диагностика.
- L212 `liq_check(views, p_liq, tol_bp=LIQ_TOL_BP)` — Сверка выведенной ликвидации с записью — калибровка вывода.
- L242 `views_of(cache, ruler=RULER, limit=None)` — Лёгкие виды закрытых записей линейки: путь ядра и хвостовой исход.
- L265 `hits(views, levels)` — Час пореза каждой позиции: {ключ: час} — осью `path_screen`.
- L285 `cut_record(rec, k, pnl=None, why=EXIT)` — Запись, срезанная полом на часе k. Цена выхода — двумя способами.
- L311 `apply_floor(cache, changed, levels=None)` — Кэш, в котором сработавшие позиции срезаны полом.
- L331 `in_window(rows, since)` — Строки, вышедшие не раньше `since`. Окно — ПОКАЗ, а не счёт.
- L338 `book_form(cache, ctx, launch, dep=DEP, book=BOOK, now=None, log…` — Форма книги на этих записях — ТЕМИ ЖЕ функциями, что касса.
- L392 `columns(st, dep=DEP)` — Колонки спора из формы книги. Чего нет — ПРОЧЕРК, а не ноль.
- L419 `verdict_worst(base, sis, share=WORST_SHARE)` — Убийца (А): худший день сестры против доли худшего дня базовой.
- L437 `verdict_control(beat, seeds, n_changed, max_beat=BEAT_MAX)` — Убийца (Б): Σ приращения pnl против случайных выходов.
- L452 `verdict_shape(sis)` — Убийца (В): обычный день и «без 3 лучших дней» у сестры.
- L474 `verdict_forward(fwd_days, min_days=MIN_FWD_DAYS)` — Убийца (Г): форвард. У необъявленной сестры его НЕТ.
- L493 `verdicts(base, sis, beat, seeds, n_changed, fwd_days=0)` — Все объявленные убийцы — по порядку, фразами из чисел.
- L499 `summary_of(vs, step)` — Одна строка итога: мертва — по каким убийцам, иначе по каким жива.
- L518 `run_marks(seeds=SEEDS, limit=None, log=log_line, now=None, ctx=…` — Потолок: пол по отметкам ядра, два варианта цены, контроль.
- L600 `_quant(xs)` — Квантили ряда — прочерк, а не ноль, когда ряда нет.
- L610 `_ctl_stats(ctl)`
- L618 `_window_of(cache, ctx, launch, changed, levels, now, mkt)` — Окно с даты правил семейства: ПЕРЕСЧЁТ, а не наблюдение.
- L641 `sister_sig(frac=None)` — Подпись кэша СЕСТРЫ: подпись семейства плюс её собственный пол.
- L656 `cache_path(frac=None)`
- L661 `read_sister_cache(frac=None, log=_quiet)`
- L673 `write_sister_cache(cache, frac=None)`
- L681 `need_legs(cache, legs_)` — Решения, которых в кэше сестры нет либо они ещё не закрыты.
- L691 `replay_floor(legs_, frac=None, src=None, log=log_line)` — Реплей ядром с ЧУЖИМ полом — тем же способом, что у `short_stop`.
- L714 `gap_of(views, levels)` — Насколько исход хвоста ПРОШЁЛ пол разрывом внутри бара.
- L741 `replay_changed(base_cache, sister, base_views)` — Позиции, чей исход изменил ПОЛ, и час их выхода — для контроля.
- L771 `replay_delta(base_cache, sister, changed)` — Σ приращения pnl (долей маржи) по изменённым позициям — по ИСХОДУ.
- L793 `run_replay(limit=None, seeds=SEEDS, log=log_line, now=None, ctx…` — Реплей ядром: сестра на своих исходах рядом с базовой книгой.
- L875 `_u(x, d=0)`
- L879 `_p(x, d=1)`
- L883 `_sh(x, d=1)` — Доля — БЕЗ знака: у доли знака не бывает, а «+66 %» читается как прирост. Движение со знаком и доля без знака…
- L890 `_n(x)`
- L894 `COLS = (('usd', '$ всего', _u), ('final', 'ито…`
- L907 `_cols_table(pairs)` — Таблица «величина | книга | книга …» — колонки спора построчно.
- L920 `_exits_table(pairs)`
- L937 `_verdict_lines(vs)`
- L946 `report(s)`
- L1013 `_step1(m)`
- L1096 `_step2(r)`
- L1149 `merge(new, path)` — Слить шаги: посчитанный шаг перекрывает прежний, другой остаётся.
- L1171 `write(s, name=ART, log=print)`
- L1185 `publish(name)`
- L1191 `main(argv=None)`

## research/mech_49b535f8/controls_check.py · 97 строк

Своя машинка проверки негативных контролей — до сдачи отчёта.

- L30 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L31 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L32 `REPORT = os.path.join(ROOT, 'research', 'factory…`
- L35 `run_tests(tests)`
- L49 `main()`

## research/mech_49b535f8/place.py · 740 строк

Механика 49b535f8 — ГДЕ усреднять: места доливов DCA-лестницы.

- L69 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L70 `RESEARCH = os.path.dirname(HERE)`
- L91 `N_RUNGS = D2.N_RUNGS` — --- объявленная сетка: чужие величины берутся У ХОЗЯЕВ ------------------- Ни одно из этих чисел не назначено…
- L92 `WEIGHTS = D2.WEIGHTS`
- L93 `MIN_GAP = D2.MIN_ADD_GAP`
- L94 `SURVIVE_MULT = D2.SURVIVE_MULT`
- L95 `FLOOR_FRAC = D2.FLOOR_FRAC`
- L96 `FLAT_MMR = D2.FLAT_MMR`
- L97 `SPACING_SIG = D1.SPACING_SIG`
- L98 `SIG_FLOOR_Q = D1.SIG_FLOOR_Q`
- L103 `ABS_SIG_FLOOR = 0.005` — Абсолютный пол σ. В `run_dca.py` он стоит литералом внутри `run` (`floor = max(floor, 0.005)`) и импортируемо…
- L109 `NULL_Q = 95.0` — --- пороги вердикта: чужие, объявлены до прогона ------------------------- Убийца (1) — правило §9 спеки 14 д…
- L117 `GRID_BAND = 0.001` — Укус — величина ПЛОХОГО: |худшая| / медиана прибыльной. «Выше по укусу» у меры плохого означает МЕНЬШЕ, поэто…
- L118 `GRID_FRAC_LO = 0.45`
- L119 `GRID_FRAC_HI = 0.55`
- L121 `DRAWS = 100`
- L122 `SEED = 20260907`
- L123 `BOOT = 2000`
- L128 `log_gap(min_gap)` — Минимальный зазор в логарифме цены: p ≤ p_prev·(1 − зазор).
- L133 `gap_ok(rungs, min_gap=MIN_GAP, tol=1e-09)` — Лестница соблюдает зазор §R1 — тем же неравенством, что ядро.
- L149 `depth_of(entry, rungs)` — Глубина лестницы долей цены входа. Один рунг — глубины нет (0).
- L156 `draw_rungs(entry, k, d_max, rng, min_gap=MIN_GAP)` — Случайная лестница ТОЙ ЖЕ глубины и формы (нуль §8.6).
- L187 `draws_for(entry, k, d_max, n_draws, leg_id, seed=SEED, min_gap=…` — Розыгрыши позиции, назначенные ЗАРАНЕЕ парой (зерно, номер ноги).
- L202 `even_rungs(entry, k, d_max)` — σ-каркас, приведённый к чужой глубине: равный шаг по цене (G′).
- L215 `sigma_grid(entry, sig_day, n_rungs=N_RUNGS, spacing=SPACING_SIG)` — σ-сетка своей глубины (рука G). Нет σ — НЕТ РУКИ, а не ноль.
- L234 `sigma_day_of(sigma_bp)` — Суточная σ долей цены из минутной σ в б.п. — линейкой D5.
- L239 `sigma_floor(sigmas, q=SIG_FLOOR_Q, abs_floor=ABS_SIG_FLOOR)` — Пол σ ИЗ САМОГО СЕЧЕНИЯ (урок S1), не из головы.
- L254 `fence_lev(rungs, entry, d_max, look, mult=SURVIVE_MULT, weights…` — Плечо забора §5 и лестница, которую оно допускает.
- L273 `sim(hold, rungs, lev, look, take_px)` — Реплей одной руки ЯДРОМ. Единственная дорога до `simulate_dca`.
- L280 `over_tier(tiers, lev)` — Плечо выше предела тира площадки? Нет справочника — не знаем (None).
- L296 `position_arms(hold, entry, rungs_s, take_px, look, sig_day, n_d…` — Все руки одной позиции. Возвращает словарь величин, а не отчёт.
- L372 `cell_stats(pnl, liq=None, lev=None, over=None, exits=None)` — Сводка руки. Медиана И среднее рядом — одной из них мало.
- L410 `null_place(real, draws, lower_is_better=False, q=NULL_Q)` — Где стоит рука S среди розыгрышей: процентиль И расстояние в σ.
- L445 `draw_pool(s_pnl, r_pnl)` — Сводка S и РАСПРЕДЕЛЕНИЕ розыгрышей по трём величинам вердикта.
- L483 `paired_day_boot(days_a, days_b, n_boot=BOOT, seed=SEED)` — Парный бутстрап по СУТКАМ: интервал разности итогов дня.
- L509 `verdict_null(nulls)` — Убийца (1) — правило §9 дословно, собранное ИЗ ЧИСЕЛ.
- L545 `verdict_grid(med_diff, frac_better, n)` — Убийца (2) — каркасы неразличимы: полоса задана заданием.
- L574 `FORM_BETTER_HIGH = {'med': True, 'green': True, 'bite': Fa…` — Что у меры считается «лучше»: у медианы дня, доли зелёных и просадки — больше, у укуса — меньше. Таблица объя…
- L577 `verdict_form(st_s, others)` — Убийца (3) — дневная форма: S не лучше ни по одной из четырёх мер.
- L620 `_bars(prices, t0=1770000000, vol=1000.0, wick=0.0005)` — Минутные бары из ряда цен: (t, open, high, low, close, объём).
- L630 `_path_bounce(entry, bounce_px, take, hold_n=600)` — Путь, отскакивающий РОВНО от подсаженного уровня и уходящий в тейк.
- L644 `_walk(rng, n, sigma=0.0015, start=100.0)`
- L648 `calibrate(n_draws=DRAWS, seed=SEED, planted_n=20, noise_n=60, h…` — Калибровочная пара: найти подсаженное и промолчать на шуме.
- L736 `_net_beats(nulls)` — S бьёт розыгрыши по НЕТТО — и по медиане, и по среднему.

## research/mech_49b535f8/run_place.py · 1019 строк

Механика 49b535f8 — ГДЕ усреднять: структурные уровни T4 против случайных уровней той же глубины (нуль §8.6 с…

- L97 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L98 `RESEARCH = os.path.dirname(HERE)`
- L99 `ROOT = os.path.dirname(RESEARCH)`
- L100 `OUT = os.path.join(HERE, 'out')`
- L101 `CACHE = os.path.join(HERE, '.cache_sigma')`
- L124 `BOOK_CAP = RB.DEP_MAIN` — --- касса дневной формы: ЧУЖИЕ величины у своих хозяев -------------------
- L125 `BOOK_RULER = 'optimal'`
- L126 `ARMS = ('S', 'G', 'GP', 'R')`
- L127 `ARM_NAMES = {'S': 'S структурные уровни', 'G': 'G σ…`
- L130 `CLUSTER_H = 24`
- L131 `SIG_CACHE_V = 1`
- L132 `MEM_NEED_MB = 1300`
- L133 `MEM_SHARE = 0.85`
- L134 `PROGRESS_S = 30`
- L137 `log_(m)`
- L141 `peak_rss_mb()`
- L145 `mem_available_mb()` — Свободная память машины, МБ. Не прочитали — None, а не ноль.
- L157 `mem_guard(need_mb=MEM_NEED_MB, share=MEM_SHARE, log=log_)` — Отказаться ГРОМКО, если прогон не влезает рядом со сбором.
- L179 `state(tag, **kw)` — Состояние прогона файлом: молчащий прогон неотличим от повисшего.
- L193 `load_legs(limit=None, log=log_, stride=1)` — Гейтованные ЛОНГИ журнала листов — тем же гейтом, что D2/D3.
- L221 `by_symbol(longs)`
- L230 `_cache_path(sym)`
- L234 `cache_read(sym)`
- L245 `cache_write(sym, sig)`
- L255 `clusters(ats, span_h=CLUSTER_H)` — Разбить моменты решений на группы под ОДНО чтение окна назад.
- L273 `sigma_pass(longs, src=None, log=log_, tag='1m')` — σ каждой позиции ДО входа. Нужна одному — полу сечения.
- L333 `day_of(at)`
- L337 `floors_by_day(longs, sig_bp)` — Пол σ на каждые сутки — из сечения ЭТИХ суток (урок S1).
- L353 `setup(g, bars, ts)` — Разбор ноги до забора: окно, вход, тейк, уровни, структурные рунги.
- L379 `run(limit=None, draws=P.DRAWS, seed=P.SEED, src=None, log=log_,…` — Полный проход. `legs`/`src` подставляются ТОЛЬКО проверками.
- L508 `concentration(recs, ticket)` — Колонки концентрации: без трёх лучших суток и без лучшего имени.
- L532 `day_form(recs, cap=BOOK_CAP, ruler=BOOK_RULER)` — Дневная форма руки: касса бумажных книг, форма — `stability.stats`.
- L567 `measures(longs, keep, acc, r_pnl, r_exit, r_liq, k_hist, no_lad…`
- L716 `_pct(v, nd=2)`
- L720 `_num(v, nd=1)`
- L724 `_money(v)`
- L728 `_freq(v, nd=2)` — Частота — доля без знака: «+0.00 %» у частоты читается неверно.
- L733 `report(s, tag='1m')`
- L981 `publish(name)`
- L986 `main(argv=None)`

## research/mech_59653014/bars.py · 247 строк

Минутные бары из архива A1 — чтение, дедупликация, доступ по метке.

- L44 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L45 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L46 `ARCHIVE = os.path.join(ROOT, 'research', 'a1_univ…`
- L47 `CACHE = os.path.join(HERE, 'cache')`
- L49 `MIN_MS = 60000`
- L57 `class Bars` — Минутный ряд одного символа: метки и поля в numpy, доступ по метке.
  - L64 `Bars.__init__(self, symbol, ts, op, cl, vol, tbv)`
  - L74 `Bars.__len__(self)`
  - L77 `Bars.index(self, ts_ms)` — Номер бара с ТОЧНО этой меткой; такого бара нет — None.
  - L84 `Bars.at_open(self, ts_ms)` — Цена открытия минуты `ts_ms` — цена в момент `ts_ms`.
  - L92 `Bars.at_close(self, ts_ms)` — Цена закрытия минуты, ЗАКОНЧИВШЕЙСЯ в `ts_ms`.
  - L102 `Bars.window(self, lo_ms, hi_ms)` — Номера баров в полуинтервале [lo, hi) — как срез (a, b).
  - L108 `Bars.bytes(self)`
- L113 `_zips(symbol, interval)`
- L122 `_stamp(paths, symbol, interval, lo_ms, hi_ms)` — Состав кеша: чем он отличается от кеша другого окна или прогона.
- L130 `_read_zips(paths, lo_ms, hi_ms, log)` — Разбор архива в `array`, а не в списки, и это про ПАМЯТЬ.
- L163 `load(symbol, lo_ms, hi_ms, interval='1m', use_cache=True, log=p…` — Ряд символа в полуинтервале [lo_ms, hi_ms). Пусто — ОТКАЗ.
- L213 `from_rows(symbol, rows)` — Ряд из списка `(ts_ms, open, close, volume, taker_buy)` — для тестов.
- L224 `coverage(b, lo_ms, hi_ms)` — Доля минут окна, покрытых барами. Покрытие — число ДО вердикта.
- L233 `main()`

## research/mech_59653014/etf_rebal.py · 677 строк

Ребаланс плечевых крипто-ETF в последний час Нью-Йорка: ядро механики.

- L69 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L70 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L79 `ET = ZoneInfo('America/New_York')`
- L80 `MIN_MS = BR.MIN_MS`
- L81 `HOUR_MS = 3600000`
- L86 `QUAL_ABS_R = 0.02` — Квалификация суток: |ход дня| не меньше двух процентов.
- L88 `MIN_QUAL_DAYS = 200` — Меньше этого числа квалифицированных дней — «не измерено», не вердикт.
- L91 `K1_FLOOR_BP = ROUND_COST_BP` — K1: круг ОДНОЙ ноги. Число живёт в расчётном ядре проекта, и второй копии у него быть не должно.
- L93 `K2_MIN_T = 2.0` — K2 и K4: разность окон и разность календарей значима при t ≥ 2.
- L94 `K4_MIN_T = 2.0`
- L96 `K3_PCT = 95.0` — K3: час-вердикт обязан быть выше p95 распределения по остальным часам.
- L97 `VERDICT_HOUR = 15`
- L99 `K5_MIN_SLOPE = 0.0` — K5: наклон хода со знаком на |ход дня| обязан быть положительным.
- L102 `BOOTSTRAP = 2000` — Бутстрап по дням: дни независимы, перекрытия здесь нет.
- L103 `BOOTSTRAP_SEED = 20260928`
- L106 `RISK_PER_HOUR = 0.005` — Размер позиции: доля депозита = min(1, целевой риск / σ̂ часа).
- L107 `SIGMA_LOOKBACK_MIN = 1440`
- L110 `SIGMA_MIN_MINUTES = 1200` — Ниже этого покрытия окна σ̂ — ПРОЧЕРК, а не «σ маленькая». Обратная волатильность без пола есть замороженный…
- L115 `FUND_START_DECLARED = {'BTCUSDT': dt.date(2023, 6, 27), 'ETHU…` — Окна. Даты запуска фондов объявлены заявкой и сверяются `fund_dates.py` по страницам фондов; сверенная дата п…
- L119 `FUND_END = dt.date(2026, 9, 25)`
- L120 `PLACEBO_LO = dt.date(2021, 1, 1)`
- L121 `PLACEBO_HI = dt.date(2023, 6, 26)`
- L123 `REF_PREV_SESSION = 'prev_session'`
- L124 `REF_PREV_CALENDAR = 'prev_calendar'`
- L126 `UNMEASURED = 'не измерено'`
- L127 `DEAD = 'мертво'`
- L128 `ALIVE = 'жив'`
- L133 `et_instant(day, hour)` — Момент (мс UTC) стенных часов Нью-Йорка `hour:00` на `day`.
- L157 `sig_price(b, ms)` — Цена сигнала: последняя цена, известная строго ДО момента `ms`.
- L162 `fill_price(b, ms)` — Цена исполнения: первая цена ПОСЛЕ момента `ms`.
- L169 `sigma_hour(b, ms)` — Реализованная σ минутных ходов за сутки до `ms`, приведённая к часу.
- L191 `size_frac(sig_h)` — Доля депозита в нотионале: min(1, риск на час / σ̂ часа).
- L205 `hour_row(b, cal, day, hour=VERDICT_HOUR, ref_mode=REF_PREV_SESS…` — Один день при сдвиге часов `hour`. Возвращает (строка, причина).
- L259 `_extras(b, day, hour, sign, t_sig, t_out)` — Столбцы, которые вердикта не выносят: полчаса, откат, размер, лента.
- L279 `aggressor_signed_pp(b, t0, t1, sign)` — Перевес агрессора-покупателя в окне, со знаком хода дня, в п.п.
- L299 `usd_volume(b, t0, t1)` — Оборот окна в долларах: объём минуты на её цену. Пусто — прочерк.
- L314 `day_table(b, cal, days, hour=VERDICT_HOUR, ref_mode=REF_PREV_SE…` — Строки по списку дней. Ноль строк при непустом входе — ОТКАЗ.
- L337 `qualified(rows)` — Квалифицированные строки: |ход дня| ≥ порога и знак не ноль.
- L344 `stat(values)` — Среднее, t по наблюдениям, бутстрап-интервал. Пусто — прочерк.
- L368 `welch_t(a, b)` — t разности средних двух независимых выборок. Мало данных — прочерк.
- L379 `slope_on_abs_r(rows)` — Наклон хода со знаком (б.п.) на |ход дня| (%) и его t.
- L403 `plant_bars(b, cal, days, bp=30.0, frac=0.5, seed=7, shape='flat…` — Подсадить ход `bp` б.п. в час h → h+1 на доле `frac` квалифицированных дней, ПРЯМО В ЦЕНЫ. Возвращает (новый…
- L440 `shuffle_signs(rows, seed=11)` — Перемешать знаки хода дня по дням, оставив ходы на местах.
- L464 `_cmp_phrase(value, thr, dead, unit, what)` — Фраза убийцы, выведенная ИЗ ЧИСЛА.
- L478 `killers(rows_fund, rows_placebo, rows_nontrade, by_hour)` — K1–K5 числами и фразами. Каждая фраза выведена из своего числа.
- L536 `verdict(ks, n_qual)` — Вердикт заявке: живо, мертво или не измерено. Выводится из чисел.
- L559 `money(rows, cost_bp=ROUND_COST_BP)` — Счёт сделки на квалифицированных днях, в процентах депозита.
- L593 `windows(symbol, fund_start=None, fund_end=None)` — Окна имени: фонд, плацебо. Дата запуска — сверенная либо объявленная.
- L604 `by_hour_means(b, cal, lo, hi, log=None)` — Среднее м по квалифицированным дням для каждого из 24 часов.
- L623 `measure_symbol(b, cal, fund_start=None, fund_end=None, log=None)` — Полный замер имени: строки окон, K1–K5, вердикт, деньги, покрытие.
- L665 `BUCKETS = ((0.01, 0.02), (0.02, 0.03), (0.03, 0.0…`
- L668 `buckets(rows)` — Ход со знаком по корзинам |ход дня|. Пустая корзина — прочерк.

## research/mech_59653014/fund_dates.py · 215 строк

Сверка дат запуска плечевых фондов по их собственным страницам.

- L35 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L36 `OUT = os.path.join(HERE, 'out')`
- L37 `PATH = os.path.join(OUT, 'fund_dates.json')`
- L39 `TIMEOUT = 25`
- L40 `UA = 'algoth-mech-59653014/1.0 (fund incepti…`
- L45 `FUNDS = [{'ticker': 'BITX', 'symbol': 'BTCUSDT'…` — Фонды и их страницы. Источники — записи разведчика (`research/factory/out/scout.jsonl`, at 1790475243.616). С…
- L57 `MONTHS = {m: i for i, m in enumerate(['january',…`
- L63 `DATE_LABELS = ('inception date', 'fund inception', 'i…` — Ярлыки, рядом с которыми на странице фонда стоит дата запуска. Список закрытый: «любое число рядом со словом…
- L65 `AUM_LABELS = ('total net assets', 'net assets', 'fun…`
- L69 `text_of(body)`
- L75 `parse_date(s)` — Дата из строки в виде ISO. Не разобралась — None, не «сегодня».
- L98 `find_value(t, labels, parser, take=120)` — Ярлык, хвост за ним и разобранное значение. Ничего — (None, None, None).
- L122 `AUM_MIN_USD = 1000000.0` — Активы фонда ниже этого — не активы фонда, а число, схваченное мимо ярлыка. Разобранное неправдоподобное знач…
- L125 `parse_money(s)` — Сумма в долларах: `$1,320,640,709.94`, `$1.32 billion`. Нет — None.
- L146 `check(fund, log=print)`
- L178 `read(path=PATH)` — Сверенные даты: {символ: (ISO-дата, тикер, откуда)}. Нет файла — пусто.
- L199 `main()`

## research/mech_59653014/nyse_cal.py · 252 строк

Календарь торговых дней NYSE 2021–2026 — кодом, а не списком.

- L59 `TRADE = 'trade'`
- L60 `EARLY = 'early'`
- L61 `HOLIDAY = 'holiday'`
- L62 `WEEKEND = 'weekend'`
- L65 `CLOSE_H = 16` — Закрытие полной сессии и ранней, часы Нью-Йорка.
- L66 `EARLY_CLOSE_H = 13`
- L71 `FIRST_YEAR = 2020` — Годы, на которые календарь объявлен. Дата вне этого диапазона — ОТКАЗ, а не «наверное, торговый день»: молчал…
- L72 `LAST_YEAR = 2026`
- L77 `SPECIAL_CLOSED = {dt.date(2025, 1, 9): 'национальный тра…` — Внеплановые закрытия: объявляются биржей, правилом не выводятся. Каждая строка — дата и причина; причина нужн…
- L82 `easter(year)` — Католическая Пасха (анонимный григорианский алгоритм).
- L97 `nth_weekday(year, month, weekday, n)` — n-й `weekday` (0 = понедельник) месяца; n < 0 — считая с конца.
- L111 `_observed(d)` — Перенос праздника с выходного: суббота → пятница, воскресенье → понедельник. Новый год пользуется своим прави…
- L121 `holidays(year)` — Полные закрытия NYSE в году: {дата: имя}.
- L146 `early_closes(year)` — Дни ранней сессии (13:00 ET) в году: {дата: имя}.
- L164 `class Calendar` — Категория каждого дня в объявленном диапазоне лет.
  - L172 `Calendar.__init__(self, first_year=FIRST_YEAR, last_year=LAST_YEAR)`
  - L180 `Calendar.kind(self, d)`
  - L193 `Calendar.close_hour(self, d)` — Час закрытия сессии по Нью-Йорку; у неторгового дня — прочерк.
  - L202 `Calendar.why(self, d)` — Почему день неторговый: имя праздника или имя ранней сессии.
  - L206 `Calendar.sessions(self)` — Все дни с сессией (TRADE и EARLY) по порядку.
  - L218 `Calendar.prev_session(self, d)` — Предыдущий день с сессией; до начала диапазона — прочерк.
  - L225 `Calendar.days(self, lo, hi, kinds)` — Дни диапазона [lo, hi] названных категорий, по порядку.
- L235 `main()` — Печать календаря — чтобы правило можно было прочитать глазами.

## research/mech_59653014/run_ceiling.py · 486 строк

Потолок механики «ребаланс плечевых крипто-ETF в последний час Нью-Йорка».

- L34 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L35 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L36 `OUT = os.path.join(HERE, 'out')`
- L46 `SYMBOLS = ('BTCUSDT', 'ETHUSDT')`
- L47 `TITLE = {'BTCUSDT': 'BTC', 'ETHUSDT': 'ETH'}`
- L48 `ARCHIVE_LO = dt.date(2021, 1, 1)`
- L49 `ARCHIVE_HI = dt.date(2026, 9, 25)`
- L50 `SHUFFLE_SEEDS = 8`
- L51 `PLANT_BP = 30.0`
- L52 `PLANT_FRAC = 0.5`
- L56 `PLANT_SCAN_BP = (30.0, 60.0, 120.0, 240.0)` — Развёртка силы замера: величина подсадки, не порог. Нужна, чтобы отрицательный результат читался — стенд, не…
- L57 `REPORT = os.path.join(OUT, 'MECH-etf-rebal.md')`
- L58 `DATA = os.path.join(OUT, 'etf_rebal.json')`
- L59 `STATE = os.path.join(OUT, 'state.json')`
- L62 `num(v, fmt='{:.2f}', dash='—')` — Число или ПРОЧЕРК. Ноль тут не появляется никогда: он значит «измерено и равно нулю», а не «нечем измерить».
- L68 `state(step, **kw)`
- L75 `plant_killers(b, cal, days, fund_start, fund_end, bp, shape)` — K1–K5 на ряду с подсадкой. Возвращает (сводка, число дней).
- L97 `calibrate(b, cal, fund_start, fund_end, log)` — Калибровочная пара на НАСТОЯЩЕМ ряду: подсадка, развёртка силы, нуль.
- L155 `run_symbol(sym, cal, checked, log, use_cache=True)`
- L187 `killers_table(res)`
- L207 `hours_table(res)`
- L216 `report(results, checked, started)` — Отчёт. Первая строка после заголовка — покрытие числом.
- L423 `BOOT_N = ER.BOOTSTRAP`
- L426 `res_m(r)` — Измеренное м имени — чтобы фраза о силе замера стояла на ЧИСЛЕ.
- L431 `main()`

## research/mech_994fc54f/bid_survives.py · 929 строк

Механика 994fc54f — поглощение после падения со ЗНАМЕНАТЕЛЕМ.

- L69 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L70 `RESEARCH = os.path.dirname(HERE)`
- L71 `OUT = os.path.join(HERE, 'out')`
- L85 `DROP = 0.03` — --- объявлено ДО прогона, после результата не меняется ----------------
- L86 `HORIZON_SEC = 30 * 60`
- L87 `MARK_DELAY_SEC = 5`
- L88 `T_SEC = 60`
- L89 `DECLARED_ENTRY_SEC = 60`
- L90 `NEED_BP = 52.2`
- L91 `SHARE_POS_MIN = 0.6`
- L92 `MIN_EPISODES = 300`
- L93 `NULL_PERMS = 200`
- L94 `NULL_SEED = 20260905`
- L95 `MAX_BITE = SB.PL.MAX_BITE`
- L96 `MIN_TRADE_DAY_SHARE = 0.33`
- L97 `MAX_LIVE_CORR = CE.MAX_CORR`
- L98 `EXPECTED_LIVE_CORR = 0.3`
- L99 `SLOTS = 6`
- L100 `NAME_CAP = 0.1`
- L101 `DIAG_T_SEC = (15, 30)`
- L102 `DIAG_HORIZONS = (5 * 60, 15 * 60)`
- L103 `DIAG_DROP = 0.05`
- L104 `BTC = 'BTCUSDT'`
- L106 `LABELS = ('пережил', 'выеден')`
- L107 `DAY_SEC = 86400`
- L110 `entry_wait(mark_delay=MARK_DELAY_SEC, t_sec=T_SEC, declared=DEC…` — Через сколько секунд после решения возможен вход.
- L123 `ENTRY_SEC = entry_wait()`
- L126 `flow_through(tt, tp, tv, tside, t_place, limit, t_sec=T_SEC)` — Продающая агрессия сквозь уровень `limit` за `t_sec` секунд.
- L146 `mark_event(tt, tp, tv, tside, j, limit, queue, size, t_sec=T_SE…` — Метка события: `пережил` либо `выеден`, и когда именно выеден.
- L160 `level_pulled(flow, limit, bid_after)` — Уровень ушёл, не приняв ни одного принта.
- L177 `bg_mean(P, NXT, row, j, delay, hor, banned, min_cross=D.MIN_CRO…` — Фон РАВНОВЗВЕШЕННЫМ средним, рядом с медианой D1.
- L200 `_episode_values(rows, key)` — Значения ключа по эпизодам: одно рыночное окно — один голос.
- L211 `group_stats(rows, key='exc_med')` — Сводка подмножества: медиана и среднее ПО ЭПИЗОДАМ.
- L236 `by_label(rows, field='label', key='exc_med')` — Сводка по обеим меткам разом.
- L242 `ceiling_bp(split)` — Верхняя граница: лучшее подмножество ПРИ ИДЕАЛЬНОМ ЗНАНИИ.
- L257 `null_permutation(rows, key='exc_med', perms=NULL_PERMS, seed=NU…` — Нуль: метка переставляется между событиями ТЕХ ЖЕ суток.
- L294 `_by_day(rows)`
- L301 `replay_days(rows, key='own', cost_bp=None, slots=SLOTS, name_ca…` — Книга по дням: `{номер суток: нетто в % капитала}`.
- L331 `form_stats(daily)` — Форма книги по суткам — ОБЩЕЙ мерой проекта.
- L345 `trade_day_share(daily, days_total)` — Доля суток записи, в которые книга хоть раз закрывала сделку.
- L357 `live_corr(daily, path)` — Связь дневных денег реплея с живыми книгами пула.
- L392 `measure_day(root, syms, day, jobs, last_seen, log=print)` — События суток с меткой поглощения и превышением по ячейкам.
- L497 `summarise(rows, days_total, live_path)` — Все числа отчёта. Порядок — от самого дешёвого убийцы к прочим.
- L550 `diagnostics(rows)` — Ячейки, которые считаются рядом и предъявлять которые запрещено.
- L572 `killers(art)` — Пять убийц заявки. Каждый выводится из числа, а не из надежды.
- L632 `reading(art)` — Вывод одной фразой. Выводится из числа, а не стоит рядом с ним.
- L669 `_num(v, fmt='+.1f')` — Величины, которой нет, — прочерк. Ноль означает «измерено».
- L674 `_split_table(L, split, title)`
- L689 `report(art, path)`
- L789 `write_status(out, tag, status)` — Состояние прогона отдельным файлом, атомарно, после каждых суток.
- L798 `_LAST = {}`
- L801 `main()` — Точка входа. Падение обязано САМО СЕБЯ доложить.
- L822 `_run()`

## research/mech_994fc54f/controls_check.py · 93 строк

Машина негативных контролей механики 994fc54f.

- L28 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L30 `SUITE = 'research/mech_994fc54f/test_bid_surviv…`
- L33 `sha(p)`
- L37 `run()` — Код возврата и ИМЕНА упавших проверок, а не только код.
- L52 `main(report)`

## research/mech_9dd65163/_probe.py · 34 строк

Черновик постройки: есть ли на машине то, без чего потолок не считается.

- L16 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L21 `main()`

## research/mech_9dd65163/controls_check.py · 95 строк

Машина негативных контролей механики 9dd65163: подделка — сюита падает.

- L27 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L28 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L29 `SUITE = 'research/mech_9dd65163/test_funding_ma…`
- L35 `sha(p)`
- L40 `run_suite()` — (прошло, вывод) — ровно так, как это делает приёмка.
- L45 `main()`

## research/mech_9dd65163/funding_margin.py · 1050 строк

Механика 9dd65163, шаг 1: funding ВНУТРИ пути позиции — потолок на кэше.

- L77 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L78 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L93 `OUT = os.path.join(HERE, 'out')`
- L94 `ART = 'FUND-margin'`
- L95 `HOUR = WV.HOUR`
- L96 `MAIN_DEP = 10000`
- L97 `BOOK_KEYS = list(S.BOOKS)`
- L106 `SCALE = 1000000.0` — Маржа подставной строки, на которой считаются начисления. Единица не годится: `costs.funding_usd(detail=True)…
- L113 `MIN_COVER = CO.MIN_FUNDING_COVER` — Порог, ниже которого вердикт НЕ выносится: ряд, не покрывающий журнал, даёт заниженный funding и выдаёт его з…
- L116 `FULL_COVER = 0.9` — Между этим покрытием и полным вердикт выносится С ОГОВОРКОЙ, и непокрытые позиции печатаются отдельной строко…
- L120 `DEAD_SHIFT_SHARE = 0.01` — Пороги «мертво» объявлены ЗАЯВКОЙ до прогона (`kills_it`, шаг 1) и здесь только прочитаны. Назначать их тому,…
- L121 `DEAD_BITE = 0.5`
- L122 `DEAD_POSTPONED_SHARE = 0.01`
- L126 `ALIVE_SHIFT_SHARE = 0.01` — Пороги «живо» шага 2 (реплей по барам). Здесь они НЕ выносят вердикт — потолок недооценивает, — но печатаются…
- L127 `ALIVE_WORST_FRAC = 0.1`
- L128 `ALIVE_BITE = 0.5`
- L129 `ALIVE_LIQ = 3`
- L132 `floor_by_ruler()` — Линейка кэша → пол капитуляции её книг, из реестра правил.
- L147 `books_of(ruler)` — Книги семейства, которые кормит эта линейка.
- L152 `accruals(rec, series)` — Начисления позиции: `(F, [(момент, dF)])` долей МАРЖИ; None — нет меры.
- L174 `accrued_to(events, t)` — Накопленный funding к моменту `t`, долей маржи — СТРОГО до него.
- L189 `shift_of(rec, events, floor, path=None)` — Первый час, на котором пол или ликвидация СРАБОТАЛИ БЫ раньше записи.
- L217 `capped_liq_pnl(rec, total)` — Ценовой pnl ликвидированной позиции с крышкой −100 % маржи.
- L233 `close_at(rec, k, why, pnl=None)` — Запись, закрытая на часе k, — библиотекой волны; `pnl` заменяет исход.
- L257 `repnl(rec, pnl)` — Та же запись с другим ЦЕНОВЫМ pnl (крышка −100 %), тот же выход.
- L270 `_postponed(rec, total, floor)` — Следствие «б»: отодвинул ли ПОЛУЧЕННЫЙ funding пол этой записи.
- L295 `screen(cache, ctx, floors=None, log=print)` — Потолок по всему кэшу: покрытие, сдвиги, крышка, следствие «б».
- L427 `_wo3d(days)` — Деньги книги без ТРЁХ лучших суток; меньше четырёх суток — прочерк.
- L441 `form_of(cell)` — Форма книги: устойчивость по суткам + деньги без трёх лучших дней.
- L459 `_d(a, b)`
- L463 `compare(base, corr, dep=MAIN_DEP, keys=None)` — Книга до и после поправки: деньги, форма, число ликвидаций.
- L490 `checks(s, postponed='upper')` — Четыре порога «мертво» по каждой книге — числом и со своим итогом.
- L530 `_state(chk)`
- L535 `verdict(s)` — Вердикт ИЗ ЧИСЕЛ: блок по покрытию, «мертво», «есть что править».
- L588 `run(log=print, cache_path=None, ctx=None, launch=None, now=None…` — Шаг 1 целиком: покрытие → потолок → деньги двух счётов → вердикт.
- L631 `_flip_series(ctx)` — Те же ряды с ЗНАКОМ НАОБОРОТ: расход становится доходом.
- L636 `_shuffle_series(ctx, seed)` — Ряды, ПЕРЕМЕШАННЫЕ между именами: у имени чужая история ставок.
- L645 `sense_controls(cache, ctx, floors=None, seeds=200, log=print)` — Два контроля смысла, объявленные заявкой, — числами.
- L700 `_flat_series(ctx, rate)` — Ряды тех же имён и тех же МОМЕНТОВ с подставленной ставкой.
- L713 `calibrate(log=print, cache_path=None, ctx=None, limit=None, cac…` — Найти подсаженное и промолчать на нуле — обе ноги числами.
- L796 `_u(x, d=2)`
- L800 `_p(x, d=2)`
- L804 `_s(x, d=2)`
- L808 `_n(x)`
- L812 `report(s)`
- L996 `write(s, name=ART, report_fn=report, log=print)` — Артефакт и отчёт — в СВОЙ каталог out/, который публикуется.
- L1015 `publish(name)`
- L1021 `main(argv=None)`

## research/mech_a47008e1/.smoke.py · 37 строк

ЧЕРНОВИК: проверка машины реплея на живых данных, НЕ результат.


## research/mech_a47008e1/controls_check.py · 93 строк

Машина негативных контролей механики a47008e1: подделка — сюита падает.

- L26 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L27 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L28 `SUITE = 'research/mech_a47008e1/test_guard_sist…`
- L34 `sha(p)`
- L39 `run_suite()` — (прошло, вывод) — ровно так, как это делает приёмка.
- L44 `main()`

## research/mech_a47008e1/guard_sister.py · 1293 строк

Механика a47008e1 — охрана рынком как правило ВЫХОДА короткой книги h24.

- L72 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L73 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L74 `OUT = os.path.join(HERE, 'out')`
- L99 `load_from(rel, name)` — Модуль ИМЕННО из этого файла, а не первый одноимённый на пути.
- L118 `CE = load_from('research/factory/ceiling.py'…`
- L120 `ART = 'GUARD-sister'`
- L121 `MECH = 'a47008e1'`
- L123 `BOOK = 'safe_h'` — --- объявлено ЗАДАНИЕМ, а не этим файлом ---------------------------------
- L124 `RULER = S.BOOKS[BOOK]`
- L125 `DEP = 10000.0`
- L126 `GRID = WG.wave_axis()`
- L127 `THRESH = WG.middle(GRID)`
- L128 `WORST_DAY = '2026-09-12'`
- L129 `SEEDS = P.SEEDS`
- L130 `HOUR = 3600.0`
- L131 `MINUTE = 60.0`
- L132 `HOLD_MIN = int(R.H24_HOLD_H * 60)`
- L133 `LAG_MIN = 1`
- L134 `EXIT_LABEL = WG.EXIT_LABEL`
- L135 `PROXY = SWV.PROXY`
- L136 `MIN_PROXY = SWV.MIN_PROXY`
- L142 `BATCH = 100` — Ног в пачке реплея. Число ИЗМЕРЕНО, а не назначено: при 300 выборка в 400 позиций дошла до 1.19 ГБ против пре…
- L143 `CTL_TRIES = 20`
- L144 `SEED_BASE = 1000`
- L146 `COLS = (('usd', '$ всего'), ('usd_wo_top3d', '…` — Колонки, о которых спорит заявка. Порядок — порядок показа.
- L153 `VERDICT_COL = 'usd_wo_top3d'` — Колонка, по которой судится убийца 1. Одна, названа здесь.
- L155 `NULL_SHIFT_D = 7` — Сдвиг волны для НУЛЯ, суток. Объявлен до прогона и не подбирается.
- L157 `BEAT_MAX = 0.05` — Доля зёрен, при которой контроль убивает ячейку (объявлено заданием).
- L160 `_quiet(*_a)`
- L164 `log_line(msg)`
- L170 `book_form(cache, ctx, launch, dep=DEP, book=BOOK, now=None, log…` — Форма книги на этих записях — ТЕМИ ЖЕ функциями, что касса.
- L210 `columns(st, named_day=WORST_DAY)` — Колонки спора из формы книги. Чего нет — прочерк, а не ноль.
- L245 `hours_of(changed)` — {линейка: [часы]} правила — в том же порядке, что у path_screen.
- L253 `draw(cache, cand, changed, seed, cut, tries=CTL_TRIES)` — Случайные выходы ТОГО ЖЕ числа в ТЕ ЖЕ моменты среди открытых.
- L286 `control(cache, cand, changed, cut, ctx, launch, seeds=SEEDS, de…` — Колонки книги на случайных выходах: по зерну — своя строка.
- L302 `beat(draws, value, field)` — Доля зёрен, где случайные выходы НЕ ХУЖЕ величины — одной мерой.
- L312 `_med(xs)`
- L317 `cells_axis(cache, views, ctx, launch, base, grid=GRID, seeds=SE…` — Ячейки оси волны по часам: колонки правила и контроль по ним.
- L361 `shifted_views(views, mkt, days=NULL_SHIFT_D)` — Те же позиции, но волна взята на `days` суток в сторону — НУЛЬ.
- L388 `class MinuteWave` — Волна рынка на минутной сетке: средний ход прокси-имён записи.
  - L402 `MinuteWave.__init__(self, t0, t1, read=None, proxies=PROXY, min_proxy=MIN_…`
  - L419 `MinuteWave.j(self, ts)` — Номер минуты в сетке; вне сетки — None, а не край.
  - L424 `MinuteWave.build(self)`
  - L454 `MinuteWave.path(self, at, n)` — Ход волны с входа по минутам 1…n. Минута без волны — NaN.
  - L483 `MinuteWave.cross(self, at, n, thresh)` — Первая минута (1…n), где волна ≥ порога, иначе None.
- L501 `cut_at(rec, ts, pnl, why=EXIT_LABEL)` — Запись, закрытая в момент `ts` с исходом `pnl` (доля маржи).
- L532 `ckpt_offsets(n=HOLD_MIN)` — Метки ядра: середина каждой минуты удержания, в часах от входа.
- L543 `minute_path(rec, n=HOLD_MIN)` — Исходы ядра по минутам из `ckpt`: (pnl, время бара) или NaN.
- L566 `by_symbol(legs, size=BATCH)` — Пачки ног, не рвущие символ: бары имени читаются один раз на пачку.
- L586 `replay_paths(legs, keys=None, size=BATCH, n=HOLD_MIN, log=_quie…` — Минутные пути позиций: ядро с метками на каждой минуте удержания.
- L623 `guard_minutes(cache, wave, paths, thresh=THRESH, lag=LAG_MIN, n…` — Минута выхода по охране у каждой позиции и почему её нет.
- L666 `open_minutes(cache, paths, n=HOLD_MIN)` — (линейка, минута) → ключи позиций, ОТКРЫТЫХ в эту минуту.
- L685 `sister_cache(cache, got)` — Кэш сестры: те же записи, у изменённых — выход по охране.
- L693 `replay_cell(cache, wave, paths, ctx, launch, thresh=THRESH, lag…` — Сестра на минутных выходах и её контроль — те же колонки.
- L733 `killer_one(base, cell, col=VERDICT_COL, beat_max=BEAT_MAX)` — Убийца 1: потолок на записи по объявленной колонке.
- L770 `killer_two(base, cell, beat_max=BEAT_MAX)` — Убийца 2: реплей внутри часа против базы на тех же сутках.
- L800 `forward_why(st, declared_at=None)` — Правило вылета пула на ряду книги — с пометкой, чем судится.
- L828 `live_link(st, book=BOOK, dep=DEP)` — Связь дневных денег сестры с живой книгой того же семейства.
- L864 `window_of(ats)` — Окно записи, нужное волне: час до первого входа и срок после последнего.
- L877 `run(seeds=SEEDS, limit=None, do_replay=False, sample=None, forc…`
- L1008 `_u(x)`
- L1012 `_pp(x, d=1)`
- L1016 `_p(x, d=0)`
- L1020 `_n(x)`
- L1024 `_col(f, v)`
- L1034 `_cols_table(rows)` — Колонки спора: строка на книгу. Прочерк значит «не измерено».
- L1047 `_control_table(cell)`
- L1065 `report(s)`
- L1238 `write(s, name=ART, out=None)`
- L1251 `publish(name)`
- L1257 `main(argv=None)`

## research/mech_a82dcf58/controls_check.py · 105 строк

Машина негативных контролей механики a82dcf58: подделка — сюита падает.

- L36 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L37 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L38 `SUITE = 'research/mech_a82dcf58/test_twin.py'`
- L44 `sha(p)`
- L49 `run_suite()` — (прошло, вывод) — ровно так, как это делает приёмка.
- L58 `main()`

## research/mech_a82dcf58/run_twin.py · 1188 строк

Механика a82dcf58 — прогон: DCA-лестница на СЛУЧАЙНОМ ИМЕНИ того же часа как одновременная кросс-секция.

- L63 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L64 `RESEARCH = os.path.dirname(HERE)`
- L65 `ROOT = os.path.dirname(RESEARCH)`
- L66 `OUT = os.path.join(HERE, 'out')`
- L67 `CACHE = os.path.join(HERE, '.cache_sigma')`
- L80 `SIG_CACHE_V = 1`
- L81 `MEM_NEED_MB = 1300`
- L82 `MEM_SHARE = 0.6`
- L83 `PROGRESS_S = 30`
- L86 `log_(m)`
- L90 `peak_rss_mb()`
- L94 `mem_available_mb()` — Свободная память машины, МБ. Не прочитали — None, а не ноль.
- L106 `mem_guard(need_mb=MEM_NEED_MB, share=MEM_SHARE, log=log_)` — Отказаться ГРОМКО, если прогон не влезает рядом со сборщиком.
- L127 `mem_limit_mb(share=MEM_SHARE, log=log_)` — Предел РАБОЧЕЙ памяти прогона: доля доступной, взятая на старте.
- L142 `mem_stop(limit, where, log=log_)` — Выше предела — прогон снимает СЕБЯ, с числом и словами.
- L160 `state(tag, **kw)` — Состояние файлом: молчащий прогон неотличим от повисшего.
- L174 `load(limit=None, stride=1, log=log_, legs=None)` — Выборы книги и СЕЧЕНИЯ их часов из журнала листов.
- L238 `_cache_path(sym)`
- L242 `cache_read(sym)`
- L253 `cache_write(sym, sig)`
- L264 `needs(picks, pools)` — Что у кого нужно: символ → моменты решений (σ) и его выборы.
- L276 `pass_one(picks, sig_need, pick_by, get, tiers_all, log=log_, ta…` — σ каждого кандидата каждого часа и рука S каждого выбора.
- L367 `assign(picks, pools, sig, setups, draws=T.DRAWS, seed=T.SEED, l…` — Двойники всех розыгрышей, назначенные ЗАРАНЕЕ. Чистый шаг.
- L423 `_one_twin(k, lo, hi, rows, cols, kind, names, setups, bars, ts,…` — Все задания ОДНОГО двойника (имя × час): окно нарезается один раз.
- L485 `pass_two(setups, MT, PT, names, get, tiers_all, log=log_, tag='…` — Двойники: бары каждого имени читаются ОДИН раз на все розыгрыши.
- L569 `CONC_KEYS = ('tot', 'no_top3_days', 'no_best_name')`
- L572 `book_pick(picks, setups, ok)` — Дневная форма руки S при ОДНОЙ кассе.
- L590 `book_draws(picks, names, IDX, R, X, ok)` — Дневная форма КАЖДОГО розыгрыша — той же кассой, что рука S.
- L615 `conc_of(st)` — Колонки концентрации книги: итог, без 3 лучших суток, без лучшего имени. Нет книги — прочерки, а не нули.
- L621 `paired_days(day_a, day_b)` — Парная разность по СУТКАМ: медиана и среднее рядом.
- L633 `median_draw(R)` — Номер МЕДИАННОГО розыгрыша по медиане исхода позиции.
- L653 `measures(picks, setups, MT, PT, names, res, draws, seed, secs, …`
- L771 `core(picks, pools, get, tiers_all, draws=T.DRAWS, seed=T.SEED, …` — Вся дорога от населения до вердикта. Калибровка идёт ЕЮ ЖЕ.
- L796 `run(limit=None, stride=1, draws=T.DRAWS, seed=T.SEED, src=None,…`
- L813 `class FakeSource` — Синтетический источник баров и тиров для калибровки и проверок.
  - L816 `FakeSource.__init__(self, series, tiers=None)`
  - L820 `FakeSource.bars(self, sym, t0, t1)`
- L825 `synth(n_pool=28, n_hours=8, hold_n=6000, step_h=6, seed=T.SEED,…` — Синтетический час: сечение имён, выборы книги и их бары.
- L887 `calibrate(draws=30, seed=T.SEED, log=log_, up=0.2)` — Калибровочная пара: найти подсаженное и промолчать на шуме.
- L925 `_pct(v, nd=2)`
- L929 `_num(v, nd=2)`
- L933 `_money(v)`
- L937 `_null_row(name, nl)`
- L945 `report(s, tag='1m')`
- L1109 `cal_report(c)`
- L1137 `publish(name)`
- L1142 `main(argv=None)`

## research/mech_a82dcf58/twin.py · 568 строк

Механика a82dcf58 — двойник по ИМЕНИ: чьи это деньги, выбор модели или час рынка.

- L48 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L49 `RESEARCH = os.path.dirname(HERE)`
- L66 `MIN_EDGE_BP = D2.MIN_EDGE_BP` — --- объявленная сетка: чужие величины берутся У ХОЗЯЕВ -------------------- Ячейка вердикта — базовая ячейка…
- L67 `MIN_RR = D2.MIN_RR`
- L68 `BACK_H = D2.BACK_H`
- L69 `HOLD_H = D2.HOLD_H`
- L70 `N_RUNGS = D2.N_RUNGS`
- L71 `MIN_ADD_GAP = D2.MIN_ADD_GAP`
- L72 `WEIGHTS = D2.WEIGHTS`
- L73 `SURVIVE_MULT = D2.SURVIVE_MULT`
- L74 `FLOOR_FRAC = D2.FLOOR_FRAC`
- L75 `FLAT_MMR = D2.FLAT_MMR`
- L78 `DRAWS = 100` — --- своё, объявлено ДО прогона -------------------------------------------
- L79 `MIN_DRAWS = 20`
- L80 `SEED = 20260909`
- L81 `BOOT = P.BOOT`
- L82 `NULL_Q = P.NULL_Q`
- L83 `N_DEC = 10`
- L84 `COVER_MIN = 0.8`
- L93 `MMR_FROM = 'pick'` — Тир двойника. Пересаживается ВСЯ конструкция позиции, включая ставку поддерживающей маржи выбора: заявка гово…
- L96 `day_of(at)`
- L102 `geometry(entry, rungs, take_px, lev)` — Геометрия позиции В ДОЛЯХ цены входа: смещения рунгов, тейк, плечо.
- L121 `transplant(geo, entry)` — Та же геометрия на ДРУГОЙ цене входа: цены рунгов и цена тейка.
- L136 `sim(hold, rungs, lev, mmr, take_px)` — Единственная дорога до ядра лестницы. Второй копии нет.
- L143 `sigma_at(bars, ts, at, back_h=BACK_H)` — σ окна ДО решения — та же линейка, что у D3/D5.
- L162 `twin_window(bars, ts, at, back_h=BACK_H, hold_h=HOLD_H)` — Окно двойника на тот же момент решения. None — баров нет.
- L172 `own_geometry(win, now_i, fav, look)` — Своя геометрия двойника (диагностическая рука T2).
- L202 `pool_mask(syms, gated, non_crypto)` — Кого час допускает в двойники: булева маска по именам сечения.
- L221 `decile_edges(vals, n=N_DEC)` — Границы децилей σ внутри часа. Меньше `n` измеренных — децилей нет.
- L234 `decile_of(x, edges)` — Номер дециля значения. NaN или нет границ — None, а не ноль.
- L242 `draw_rng(seed, draw, leg_id)` — Генератор РОЗЫГРЫША, а не прогона: имя двойника назначено заранее.
- L253 `assign_twins(pool_idx, pool_dec, pick_dec, n_draws, leg_id, see…` — Имена двойников на каждый розыгрыш: подобранный по σ и без подбора.
- L275 `beats_both(nulls)` — Рука выше 95-го процентиля розыгрышей И по медиане, И по среднему.
- L287 `paired(s_pnl, t_pnl)` — Парная разность S − T по ПОЗИЦИЯМ: медиана и среднее рядом.
- L307 `form_nulls(st_s, st_draws)` — Где стоит дневная форма S среди форм книг-двойников.
- L323 `conc_nulls(c_s, c_draws)` — Колонки концентрации против розыгрышей: без 3 лучших суток и без лучшего имени.
- L347 `verdict_choice(nulls)` — Убийца (1): имя выбора против имён того же часа.
- L381 `verdict_pair(pos, days, boot)` — Убийца (2): парная разность S − T.
- L425 `verdict_form(nulls)` — Убийца (3): дневная форма при ОДНОЙ кассе.
- L455 `verdict_conc(nulls)` — Убийца (4): колонка «без 3 лучших суток».
- L481 `verdict_cover(cover, n_pairs)` — Измеримость — РАНЬШЕ четырёх убийц.
- L501 `verdict(cover, killers)` — Общий ответ механики, собранный из четырёх убийц и измеримости.
- L536 `bars_of(prices, t0, vol=1000.0, wick=0.0005, step=60)` — Минутные бары из ряда цен: (t, open, high, low, close, объём).
- L546 `walk(rng, n, sigma=0.0015, start=100.0)` — Случайное блуждание — нуль честной формы.
- L551 `lift_to_take(prices, at_i, up=0.12, span=60)` — Подсаженный ход: с бара `at_i` цена идёт ВВЕРХ до тейка за час.

## research/mech_bb7c3581/controls_check.py · 47 строк

Негативные контроли механики bb7c3581 — СУДИТ САМА ПРИЁМКА.

- L22 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L27 `DEFAULT = os.path.join('research', 'factory', 'ou…`
- L30 `main(report=None)`

## research/mech_bb7c3581/run_storm.py · 363 строк

Прогон механики bb7c3581 — буря выкупа шортов по рынку.

- L33 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L34 `RESEARCH = os.path.dirname(HERE)`
- L35 `ROOT = os.path.dirname(RESEARCH)`
- L59 `OUT = os.path.join(HERE, 'out')`
- L60 `ART = 'MECH-storm'`
- L61 `BOOK_KEYS = STM.BOOK_KEYS`
- L62 `MAIN_DEP = STM.MAIN_DEP`
- L69 `scan(root, names, width, log=print, every=100)` — Генератор (имя, строки) для калибровки, попутно считающий ширину.
- L88 `write_status(out, tag, status)` — Состояние файлом: прогон, убитый ядром, не пишет ничего, и снаружи это неотличимо от «не запускали».
- L98 `publish(name)`
- L108 `money_cell(gcache, views, changed, base, pool, real, ctx, launc…` — Деньги одной ячейки: правило, контроль случайными часами, дни.
- L149 `run(seeds=STM.CTL_SEEDS, axis=STM.AXIS_Q, summary_dir=None, nam…`
- L303 `main(argv=None)`

## research/mech_bb7c3581/storm.py · 953 строк

Механика bb7c3581 — буря выкупа шортов ПО РЫНКУ.

- L73 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L74 `RESEARCH = os.path.dirname(HERE)`
- L75 `ROOT = os.path.dirname(RESEARCH)`
- L104 `HOUR = WV.HOUR`
- L105 `BOOK_KEYS = list(P.BOOK_KEYS)`
- L106 `MAIN_DEP = P.MAIN_DEP`
- L109 `AXIS_Q = (0.01, 0.02, 0.03)` — --- объявлено заданием ДО прогона, после результата не меняется -------
- L110 `MIN_NAMES = 100`
- L111 `MIN_CHANGED = 30`
- L112 `COVER_BLOCK = SQ.COVER_BLOCK`
- L113 `COVER_WARN = SQ.COVER_WARN`
- L114 `DIAG_MIN = SQ.DIAG_MIN`
- L115 `BEAT_MAX = SQ.BEAT_MAX`
- L116 `BOOKS_NEED = SQ.BOOKS_NEED`
- L117 `CTL_SEEDS = P.SEEDS`
- L118 `SHIFT_H = 24`
- L119 `QUIET_WAVE = 0.01`
- L126 `MARK_S = SQ.middle(SQ.AXIS_S)` — --- константы РОДИТЕЛЯ: метка имени, а не ось этой механики ----------- Ось родителя объявлена до его прогона…
- L127 `MIN_USD = SQ.MIN_USD`
- L128 `LIQ_FIELDS = SQ.LIQ_FIELDS`
- L130 `EXIT_LABEL = 'буря'`
- L131 `CTL_SEED0 = 8830000`
- L134 `middle(axis=AXIS_Q)` — Судимая ячейка — СЕРЕДИНА объявленной оси, а не лучшая.
- L143 `new_width()`
- L148 `fold_width(rows, acc=None, s=MARK_S, min_usd=MIN_USD)` — Счётчики ширины по календарному часу — по ОДНОМУ имени за проход.
- L191 `width_series(acc, field, min_names=MIN_NAMES)` — {номер часа: ширина} — ПРОЧЕРК у часа с малым числом имён.
- L205 `width_stats(series)` — Распределение ширины: медиана, p90, p95, p99, максимум.
- L225 `storm_hours(series, q)` — Календарные часы, в которых ширина ≥ q. Прочерк бурей НЕ БЫВАЕТ.
- L236 `days_of(hours)` — Суток, в которых стоит хотя бы один такой час.
- L241 `hod_hist(hours)` — Гистограмма часа суток (UTC): номер часа записи и есть его час.
- L246 `shifted(series, hours=SHIFT_H)` — Тот же ряд ширины, сдвинутый во ВРЕМЕНИ на `hours` часов.
- L256 `hour_wave(mkt, hk)` — Волна двадцати прокси-имён ЗА час `hk` (ход от конца прошлого).
- L269 `guarded_books(cache, launch, now=None, log=lambda *a: None)` — Записи каждой книги так, как они приходят в кассу.
- L291 `keyed(packed)` — {(книга, имя, момент): запись} — ключ несёт КНИГУ, а не линейку.
- L306 `repack(gcache)` — Обратно в {книга: [записи]} — то, что ест касса семейства.
- L318 `hours_of(view)` — {календарный час: час жизни k} — часы, в которые правило вправе закрыть позицию.
- L331 `storm_exit(view, storms)` — Первый бурный час жизни позиции либо None.
- L341 `apply_storm(views, storms)` — {ключ сделки: час выхода} — ВСЕ открытые шорты, застигнутые бурей.
- L358 `close_storm(gcache, changed, why=EXIT_LABEL)` — Кэш книг с выходами по буре: та же запись, отметка ядра часа k.
- L372 `by_book(views, changed)` — Изменённых позиций по книгам — самый дешёвый убийца заявки.
- L383 `cover_of(views, series)` — Покрытие журнала РЯДОМ ШИРИНЫ: у скольких позиций измерим каждый час жизни.
- L417 `guard_cross(views, changed, storms, guard_exit=None)` — Пересечение с охраной рынком — числом, а не «по построению».
- L442 `quiet_share(waves, lim=QUIET_WAVE)` — Доля бурных часов, в которые волна мажоров стояла на месте.
- L462 `hour_pool(series, lo=None, hi=None)` — Измеримые часы записи, разложенные по часу суток.
- L481 `control_hours(real, pool, rnd)` — Столько же закрытий книги в СЛУЧАЙНЫХ часах с тем же часом суток.
- L501 `control_storm(gcache, views, real, pool, ctx, launch, seeds=CTL…` — Контроль правила ВСЕЙ книги: те же закрытия в случайных часах.
- L539 `shape_of(stats_cell)` — Форма по дням — мерой проекта (`stability.stats`), не своей.
- L548 `_cell_of(art, q)`
- L555 `verdict(art)` — Убийцы по порядку; сработавший закрывает заявку.
- L702 `reading(art)` — Одна фраза итога — ВЫВЕДЕННАЯ из строк вердикта, а не дописанная.
- L719 `_pct(x, d=1)`
- L723 `_pp(x, d=1)`
- L727 `_usd(x)`
- L731 `_i(x)`
- L735 `_f(x, d=2)`
- L739 `_e(x)`
- L743 `_side_table(side)`
- L755 `_axis_table(art)`
- L772 `_money_table(art, cell)`
- L803 `report(art)` — Отчёт. Каждое число, которого нет, — прочерк с причиной.

## research/mech_d71203f0/controls_check.py · 111 строк

Машина негативных контролей механики d71203f0.

- L34 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L36 `SUITE = 'research/mech_d71203f0/test_unprovoked…`
- L42 `sha(p)`
- L47 `run()` — (прошла, хвост вывода) — ровно так, как это делает приёмка.
- L52 `main(report)`

## research/mech_d71203f0/run_unprovoked.py · 583 строк

Механика d71203f0 — прогон по записи B1. Потолок заявки, не вердикт.

- L48 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L49 `RESEARCH = os.path.dirname(HERE)`
- L50 `OUT = os.path.join(HERE, 'out')`
- L76 `MEM_SLACK = 1.3` — Запас к объявленной потребности: сторож ловит РОСТ сверх состава, а не сам состав. Ниже потребности предел оз…
- L86 `log_(m)`
- L94 `prints_of_day(root, syms, hours, t0, lo, hi)` — Принты всех имён за сутки и события после склейки 60 с.
- L123 `calibrate_day(P, t0, raw, drop_seen, lo, hi, log=print)` — Стороны принтов в окнах падений на 3 %: `(Sell, Buy)` числом.
- L152 `null_second(seed, row, j, t0, lo, hi)` — Случайная секунда ТОГО ЖЕ имени и ТОГО ЖЕ часа. `-1` — нет такой.
- L173 `measure_day(root, syms, day, jobs, state, log=print, mem_limit=…` — Сутки: события, тишина, превышение, нуль.
- L288 `live_daily(path)` — Дневные деньги живых кандидатов пула. Нет файла — пустой словарь.
- L304 `summarise(rows, live_days, dead_days, state, live_path, sigma_o…` — Все числа отчёта. Порядок — от самого дешёвого убийцы к прочим.
- L367 `diagnostics(rows, main, mark, other, state)` — Ячейки, которые считаются рядом и предъявлять которые запрещено.
- L410 `write_status(out, tag, status)` — Состояние прогона отдельным файлом, атомарно, после КАЖДЫХ суток.
- L424 `_LAST = {}`
- L427 `main()` — Точка входа. Падение обязано САМО СЕБЯ доложить.
- L448 `_run()`

## research/mech_d71203f0/unprovoked.py · 882 строк

Механика d71203f0 — неспровоцированный принт ликвидации.

- L77 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L78 `RESEARCH = os.path.dirname(HERE)`
- L90 `module_origin(mod)` — Каталог, из которого модуль пришёл НА САМОМ ДЕЛЕ.
- L95 `check_origin(mod, want)` — Модуль из нужного каталога? Чужой тёзка — отказ, а не работа.
- L111 `_from_file(name, *parts)` — Модуль по ТОЧНОМУ пути, а не по имени из `sys.path`.
- L128 `CE = _from_file('factory_ceiling', 'factory'…`
- L135 `WINDOWS_SEC = (60, 300, 3600)` — --- объявлено заданием ДО прогона, после результата не меняется -------
- L136 `K_SIGMA = 1.0`
- L137 `K_SIGMA_DIAG = 2.0`
- L138 `GLUE_SEC = 60`
- L139 `ENTRY_SEC = 5`
- L140 `HORIZON_SEC = 15 * 60`
- L141 `DIAG_HORIZONS = (5 * 60, 30 * 60)`
- L142 `NEED_MEAN_BP = 17.4`
- L143 `NEED_GROSS_BP = 34.8`
- L144 `MIN_EVENTS_PER_DAY = 10`
- L145 `NULL_SEEDS = 10`
- L146 `NULL_SEED0 = 20260912`
- L147 `BEST_DAYS = 3`
- L148 `DROP = D.VERDICT_CELL['drop']`
- L151 `CROSS_STEP_SEC = 10` — --- служебные допуски: свойства записи, а не гипотезы ------------------
- L152 `CROSS_CHUNK = 1024`
- L153 `MIN_SIGMA_PTS = 500`
- L154 `SIDE_MARGIN = 0.05`
- L155 `MIN_CALIB_PRINTS = 30`
- L156 `DAY_SEC = 86400`
- L158 `GROUPS = ('неспровоцированные', 'спровоцированны…`
- L159 `SIDE_TITLE = {'long': 'ликвидация лонга', 'short': '…`
- L166 `glue_prints(ts, usd, gap=GLUE_SEC)` — Принты одного имени в пределах `gap` — ОДНО событие.
- L191 `long_mark(n_sell, n_buy, margin=SIDE_MARGIN, min_prints=MIN_CAL…` — Какая метка `side` означает «ликвидация лонга». Решают ДАННЫЕ.
- L223 `other_side(mark)` — Метка второй стороны. Диагностика «ликвидации шортов».
- L236 `sigma_of(x, min_pts=MIN_SIGMA_PTS)` — σ ряда ходов за сутки. `None` — НЕ ИЗМЕРЕНА, а не ноль.
- L256 `quiet_of(own, cross, sig_own, sig_cross, k=K_SIGMA, windows=WIN…` — Спокойны ли ШЕСТЬ окон. `True` / `False` / `None` — не измерено.
- L287 `scan_day(P, lo, hi, ev_by_row, windows=WINDOWS_SEC, step=CROSS_…` — Один проход по строкам суток: σ, кросс-сечение и ходы в событиях.
- L349 `cross_at(cross_med, j, step=CROSS_STEP_SEC, windows=WINDOWS_SEC)` — Медианный ход сечения на сетке НЕ ПОЗЖЕ секунды `j`.
- L373 `_empty(names=0, events=0)`
- L378 `group_stats(rows, key='exc')` — Сводка подмножества: среднее и медиана ПО ЭПИЗОДАМ.
- L404 `split_by_quiet(rows, key='exc', flag='quiet')` — Две группы заявки: неспровоцированные и спровоцированные.
- L412 `_by(rows, field)`
- L419 `drop_best_name(rows, key='exc')` — То же число без ОДНОГО имени, давшего больше всех.
- L441 `drop_best_days(rows, key='exc', k=BEST_DAYS)` — То же число без `k` лучших СУТОК записи.
- L463 `terciles(rows, key='exc', size='usd')` — Трети по нотионалу принта. Довода за концентрацию в крупных нет.
- L485 `ceiling_bp(rows, keys)` — Потолок: лучший горизонт ПРИ ИДЕАЛЬНОМ ЗНАНИИ будущего.
- L500 `null_stats(rows, seeds=NULL_SEEDS, key='null')` — Нуль: та же мера в СЛУЧАЙНУЮ секунду того же имени и того же часа.
- L530 `daily_series(rows, cost_bp, key='own', hold=HORIZON_SEC, entry=…` — Сутки реплея: `{номер суток от эпохи: средняя нетто-позиция, %}`.
- L561 `form_stats(daily)` — Форма книги по суткам — ОБЩЕЙ мерой проекта, а не своей.
- L575 `live_corr(daily, live)` — Связь дневных денег реплея с живыми книгами пула.
- L601 `_num(v, fmt='+.1f')` — Величины, которой нет, — прочерк. Ноль означает «измерено».
- L606 `killers(art)` — Четыре убийцы заявки и планка D1. Каждый выводится ИЗ ЧИСЛА.
- L668 `reading(art)` — Вывод одной фразой. Выводится ИЗ ЧИСЛА, а не стоит рядом с ним.
- L735 `_grp_table(L, split, title)`
- L749 `report(art, path)`

## research/mech_dc3b6317/controls_check.py · 36 строк

Проверить СВОИ негативные контроли той же машиной, что приёмка.

- L15 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L16 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L20 `OUT = os.path.join(ROOT, 'research', 'factory…`
- L23 `main()`

## research/mech_dc3b6317/fence_floor.py · 1842 строк

Забор не ближе вчерашнего размаха: пол запаса коротких книг `h24`.

- L86 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L87 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L113 `_by_path(name, rel, need)` — Модуль по ПУТИ, а не по имени: одноимённые файлы в проекте есть.
- L133 `CE = _by_path('factory_ceiling', 'research/f…`
- L135 `OUT = os.path.join(HERE, 'out')`
- L136 `ART = 'FLOOR-range'`
- L137 `HOUR = 3600.0`
- L145 `RANGE_MULT = 1.0`
- L146 `DIAG_MULTS = (0.5, 2.0)`
- L147 `HONEST_RATIO = 3.0`
- L148 `DEFECT_RATIO = 10.0`
- L149 `BROWN_RATIO = 1.6`
- L150 `INERT_SHARE = 0.05`
- L151 `INERT_LEV = 15.0`
- L152 `CLAIM_SHARE = 0.15`
- L153 `CLAIM_TAIL = 0.04`
- L154 `SEED_KILL = 0.1`
- L155 `SEEDS = 200`
- L156 `BASE_WO3D_SHARE = 0.52`
- L157 `ORACLE_EPS_BP = 1.0`
- L160 `VERDICT_BOOK = 'safe_h'` — Ячейка вердикта одна и названа заданием.
- L161 `VERDICT_DEP = 10000.0`
- L169 `FLOOR_VARIANTS = {'fence': ('floor', 'пол на лестнице за…` — ДВЕ ТРАКТОВКИ заявки, и выбор между ними — не за строителем. `fence` — буквально по заданию: пол как параметр…
- L172 `VERDICT_VARIANT = 'fence'`
- L175 `after_of(row, variant=VERDICT_VARIANT)` — Плечо после пола в объявленной трактовке.
- L180 `moved_of(row, variant=VERDICT_VARIANT)` — Связал ли пол эту позицию в объявленной трактовке.
- L184 `DAYS_NAMED = ('2026-08-13', '2026-09-12', '2026-09-1…` — Дни, которые задание требует отдельными строками.
- L187 `CELL = S.CELL` — Ячейка D10, которой торгует семейство: плечо забора, без доливов, цель ×2. Берётся у самого прогона книг, а н…
- L188 `CELL_KEY = CELL[0]`
- L189 `SIDE = 'short'`
- L191 `BANDS = (('1x', 'ровно 1×'), ('1-5', '1–5×'), (…`
- L193 `BAND_TITLE = dict(BANDS)`
- L197 `LEV_CAP = float(inspect.signature(L.max_leverage)…` — Потолок плеча берётся У САМОГО ЯДРА (умолчание `ladder.max_leverage`), а не повторяется числом: полоса «ровно…
- L201 `band_of(lev)` — Полоса плеча — те же пять, которыми заявка читает книгу.
- L215 `ruler_of(rule, param)` — Линейка книги по паре (правило, параметр) — картой САМОГО замера D10, а не своим списком: разойдись они, диаг…
- L227 `range_frac(rng_bp, mult=RANGE_MULT)` — Пол запаса ДОЛЕЙ ЦЕНЫ из размаха в б.п. Нет меры — None.
- L247 `depth_frac(entry, rungs_full)` — Глубина лестницы долей цены — ТЕМ ЖЕ выражением, что у забора.
- L262 `floor_leverage(entry, rungs_full, look, rng_bp, mult=RANGE_MULT…` — Плечо, при котором запас равен ровно размаху. (плечо, почему).
- L288 `under_floor(lev_ruler, lev_floor)` — Плечо под полом и кто его связал.
- L304 `flat_floor_leverage(entry, look, rng_bp, mult=RANGE_MULT, side=…` — Пол на ТОЙ позиции, которой книга торгует: один вход, без доливов.
- L347 `liq_gap(entry, rungs_full, lev, look, side=SIDE, weights=None)` — Расстояние «вход → ликвидация» долей цены, ядром лестницы.
- L362 `oracle_frac(adv_frac, floor_frac, eps_bp=ORACLE_EPS_BP)` — Запас потолка с идеальным знанием будущего, долей цены.
- L384 `seg_closes(win, now_i)` — Закрытия окна ДО входа — ТЕМ ЖЕ отрезком, что `window_stats`.
- L400 `flat_share(win, now_i)` — Доля минут БЕЗ движения цены в окне до входа. Нет окна — None.
- L415 `adverse_frac(win, now_i, side=SIDE)` — Реализованный ход ПРОТИВ позиции за удержание, долей цены.
- L437 `class Stale` — Забор спросили о ЧУЖОМ окне: пол считать не из чего.
- L448 `_same(a, b)` — Равенство чисел, где NaN равен NaN: σ бывает не измерена.
- L458 `class Bench` — Перехват дороги реплея: то же ядро, другое ПЛЕЧО.
  - L473 `Bench.__init__(self, plan=None, oracle=False, mults=(RANGE_MULT,), ru…`
  - L493 `Bench._window_stats(self, orig)`
  - L508 `Bench._fence(self, orig)`
  - L572 `Bench._resolve(self, spec, b, entry, rungs_full, look, side, lev_look)` — Плечо варианта. Умолчание — плечо самого забора.
  - L609 `Bench._one_position(self, orig)`
  - L647 `Bench._note(self, key, b)` — Строка диагностики позиции. Забора не было — считать нечем.
- L685 `_num(x)` — Число или прочерк: NaN — это «не измерено», а не значение.
- L694 `bound(bench)` — Перехват на время прохода. Возврат — в любом исходе.
- L713 `scan(legs_, src=None, log=print, oracle=True, mults=None, ruler…` — Проход A: окно, σ, размах и плечо КАЖДОЙ позиции. Без симуляции.
- L735 `sim(legs_, plan, src=None, log=print, oracle=True, books=None)` — Проход B: исход позиции на плече КАЖДОГО варианта.
- L795 `mean_lev(rows, field='lev')`
- L800 `solve_scale(rows, want)` — Множитель `k`, при котором среднее плечо равно `want`.
- L825 `solve_cap(rows, want)` — Плоский потолок `c`, при котором среднее плечо равно `want`.
- L845 `seed_picks(rows, n_seeds=SEEDS, variant=VERDICT_VARIANT)` — Случайные подмножества ТОГО ЖЕ размера с тем же мультимножеством.
- L879 `build_plan(rows, scale=None, cap=None, picks=None, oracle=True)` — План прохода B: что считать на каждой позиции.
- L914 `book_stats(by_ruler, ctx, launch, now=None, keys=None, deps=Non…` — Книги семейства на этих записях: правила книги, деньги НЕТТО.
- L965 `_exits(rows)`
- L977 `TAIL_EXITS = ('пол', 'ликвидация')`
- L980 `_by_band(rows)` — Сделки книги по полосам плеча: доля хвостовых исходов и деньги.
- L995 `daily_of(st)` — Ряд «сутки → нетто» из разбивки книги. Нет разбивки — нет ряда.
- L1000 `daily_by_no(st)` — Тот же ряд НОМЕРАМИ суток: правило вылета пула считает по ним.
- L1015 `shape_of(st)` — Форма книги — мерой проекта (`factory/stability.stats`).
- L1020 `wo_top3d_share(st)` — Доля итога, остающаяся без трёх лучших суток. Нечего вычитать — None.
- L1030 `_med_mean(v)`
- L1038 `bands_table(rows, variant=VERDICT_VARIANT)` — Шаг 0: σ забора против размаха, по полосам плеча.
- L1079 `partial_note(rows, band='25x')` — Чем забор СЧИТАЕТ позицию полосы — и чем её торгуют. Из чисел.
- L1118 `sigma_verdict(table)` — Вердикт шага 0 — ИЗ ЧИСЛА, а не рядом с ним.
- L1149 `inert_verdict(rows, table, variant=VERDICT_VARIANT)` — Шаг 1: связывает ли пол хоть что-нибудь.
- L1178 `claims_check(rows, cells, variant=VERDICT_VARIANT)` — Следствия, объявленные ДО счёта: сбылись или нет — числом.
- L1201 `better(a, b)` — Лучше ли книга `a`, чем `b`, по укусу И по доходу на просадку.
- L1214 `pack_cell(st)` — Клетка сравнения: укус, доход на просадку, форма и концентрация.
- L1241 `uniform_verdict(cells, vkey='floor')` — Шаг 3: не «меньше плеча в новом костюме» ли это.
- L1271 `oracle_verdict(cells, vkey='floor')` — Шаг 2: верхняя граница любой переменной забора.
- L1301 `seed_verdict(floor_cell, seed_cells)` — Шаг 4: случайная выборка того же размера.
- L1341 `shape_verdict(cell)` — Шаг 5: форма на записи.
- L1369 `forward_note(st_floor, st_base)` — Шаг 6: правило вылета пула — и честная оговорка о том, что это.
- L1387 `_f(x, d=2)`
- L1391 `_u(x)`
- L1395 `_p(x, d=1)`
- L1399 `_s(x, d=0)`
- L1405 `run(limit=None, src=None, log=print, legs_=None, ctx=None, laun…`
- L1549 `_thin(st)` — Книга в артефакт БЕЗ построчной разбивки: суточный ряд остаётся.
- L1559 `report(s)`
- L1789 `publish(name)`
- L1795 `write(s, name=ART, log=print)`
- L1808 `main(argv=None)`

## research/mech_fcbd3542/run_halves.py · 1311 строк

Механика `fcbd3542` — отскок первых секунд по половинам универсума.

- L92 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L93 `RESEARCH = os.path.dirname(HERE)`
- L94 `OUT = os.path.join(HERE, 'out')`
- L113 `NULL_PERMS = 200` — --- объявлено ДО прогона --------------------------------------------
- L114 `NULL_SEED = 20260904`
- L116 `SLOTS = 6` — проверяемым не является (урок R3)
- L117 `HEDGE_SYMBOL = 'BTCUSDT'`
- L118 `CACHE = os.path.join(HERE, '.cache_ann')`
- L127 `excess_both(P, NXT, row, j, delay_sec, horizon_sec, banned, hed…` — Превышение над сечением ОБЕИМИ статистиками фона.
- L162 `measure_halves(P, NXT, rows, cols, t0, cells, hedge_row=None, l…` — Замер всех ячеек. Порядок ячеек — по ширине защитного окна.
- L190 `_MONTH_CACHE = {}`
- L193 `month_of(ts)` — Месяц события в UTC — то, чем метка привязана к имени.
- L211 `episode_stats(rec, col)` — Статистика столбца по ЭПИЗОДАМ, а не по событиям.
- L236 `half_of(labels, month, sym)` — Половина имени НА МЕСЯЦ события.
- L247 `split_records(rec, syms, labels)` — Разложить записи по половинам месяца события.
- L262 `half_stats(rec, syms, labels)` — Полная сводка по половинам для одной ячейки сетки.
- L282 `index_records(rec, syms, col=I_EXCM)` — Разложить записи один раз, чтобы нуль не делал это двести.
- L307 `_median_of(idx, want)` — Медиана по эпизодам среди записей, чей ключ в `want`.
- L320 `_half_median(rec, syms, want, col=I_EXCM)` — То же одним вызовом — для мест, где перестановок нет.
- L325 `permutation_null(rec, syms, labels, perms=NULL_PERMS, seed=NULL…` — Нуль: метка `ticksig` переставлена МЕЖДУ ИМЕНАМИ внутри месяца.
- L382 `turnover_control(rec, syms, labels)` — Разрез по `ticksig` ВНУТРИ половин по обороту.
- L421 `book_trades(rec, syms, want, delay_sec, horizon_sec, ring_bp, s…` — Сделки книги: шесть мест, одна позиция на имя, вход по времени.
- L458 `book_days(trades, cap_share=None)` — Дневной ряд книги в ПРОЦЕНТАХ капитала и его устойчивость.
- L476 `require_events(rec, days, symbols)` — Ноль наблюдений при непустом входе — ОТКАЗ, а не отчёт.
- L493 `active_share(pct, record_days)` — Доля суток записи хотя бы с одной закрытой сделкой.
- L507 `synthetic(n_event=40, n_quiet=90, n_sec=20000, rebound=0.02, pl…` — Подставной день: половина имён отскакивает, половина нет.
- L554 `calibrate(planted=True, seed=7, **kw)` — Прогнать пару на подставном дне. Возвращает разность половин.
- L587 `TICK_CHANGE_HINT = 'tick size'`
- L590 `announcements(cache=CACHE)` — Объявления площадки. Отдельной функцией, чтобы её подменяли.
- L608 `tick_change_symbols(known, path=None, cache=CACHE, fetch=None)` — Имена, у которых площадка меняла шаг цены 11.08.2026.
- L638 `tick_change_at()` — Момент смены шага цены, объявленный заявкой: 11.08.2026 08:30 UTC.
- L643 `_median_mask(t, v, mask)` — Медиана по эпизодам под маской. Пусто — «не измерено».
- L653 `tick_change_experiment(rec, syms, changed, at_ts=None, col=I_EX…` — Естественный эксперимент: имена со сменой шага против соседей.
- L682 `killers(art)` — Условия, каждое из которых закрывает заявку. Фразы ИЗ ЧИСЕЛ.
- L764 `FACTORY_DAY = os.path.join(RESEARCH, 'factory', 'out'…`
- L767 `link_to_pool(pct, path=FACTORY_DAY)` — Связь дневных денег реплея с кандидатами пула.
- L808 `fmt(x, plus=True)`
- L814 `report(art, path)`
- L1051 `_LAST = {}`
- L1054 `write_status(out, tag, status)` — Состояние прогона отдельным файлом, атомарно и ПОСЛЕ КАЖДЫХ суток.
- L1067 `build_labels(months, syms, con=None, min_obs=TS.MIN_OBS)` — Метки по месяцам записи. Возвращает `{месяц: {...}}`.
- L1100 `main()`
- L1120 `_run()`

## research/mech_fcbd3542/ticksig.py · 346 строк

tick/σ — шаг цены в единицах волатильности, метка на имя-месяц.

- L65 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L66 `RESEARCH = os.path.dirname(HERE)`
- L72 `UNIVERSE = os.path.join(RESEARCH, 'a1_universe', '…`
- L73 `INSTRUMENTS = os.path.join(RESEARCH, 'a1_universe', '…`
- L74 `PARQUET = os.path.join(RESEARCH, 'a2_storage', 'o…`
- L77 `LOOKBACK_D = 30` — --- объявлено ДО прогона --------------------------------------------
- L78 `MIN_OBS = 20`
- L82 `DDOF = 1` — Две трети окна. Ниже этого σ по горсти дней описывает не имя, а несколько его дней; выше — окно теряло бы све…
- L90 `MEMORY_SHARE = 0.15` — Доля физической памяти под DuckDB. У соседей 0.55; здесь меньше намеренно и заметно: рядом идёт запись стакан…
- L92 `_LEAD = re.compile('^(\\d+)')`
- L93 `_TRAIL = re.compile('(\\d+)(?:USDT|USD|USDC|PERP…`
- L96 `name_multiplier(symbol)` — Множитель контракта, вытащенный из ИМЕНИ.
- L114 `price_scale(bybit_symbol, binance_symbol)` — Во сколько раз цена на Bybit больше цены на Binance.
- L128 `load_universe(path=UNIVERSE)` — Отображение символов Bybit в символы Binance.
- L140 `load_ticks(path=INSTRUMENTS)` — Шаг цены по справочнику площадки исполнения.
- L155 `window(month, days=LOOKBACK_D)` — Окно метки для месяца `YYYY-MM`: `[начало − days, начало)`.
- L167 `connect(share=MEMORY_SHARE, tmp=None)` — Своё подключение к DuckDB со своим временным каталогом.
- L189 `closes_loader(con, interval='1m')` — Загрузчик суточных закрытий из хранилища A2.
- L209 `turnover_loader(con, interval='1m')` — Загрузчик подневного оборота из хранилища A2.
- L241 `sigma_of(closes, ddof=DDOF)` — σ суточных доходностей ряда закрытий. `None` — меры нет.
- L257 `label_one(tick, closes, scale, turnover=None, min_obs=MIN_OBS)` — Метка одного имени. Всегда возвращает словарь с полем `why`.
- L302 `build(month, symbols, load_closes, load_turnover=None, ticks=No…` — Метки всех имён на месяц. Возвращает `(метки, окно)`.
- L331 `halves(labels, key='ticksig')` — Деление имён пополам по медиане `key`. Только размеченные.

## research/news/collect.py · 313 строк

Сборщик новостей (спека 19 §4, этап N1): RSS с привязкой к монетам.

- L43 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L44 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L48 `OUT = os.path.join(HERE, 'out')`
- L49 `RECORD = os.path.join(OUT, 'record')`
- L50 `SEEN = os.path.join(RECORD, 'seen.json')`
- L51 `NAMES = os.path.join(RECORD, 'names.json')`
- L52 `LATEST = os.path.join(OUT, 'latest.json')`
- L53 `REPORT = os.path.join(OUT, 'NEWS-state.md')`
- L54 `INSTRUMENTS = os.path.join(ROOT, 'research', 'a1_univ…`
- L56 `FEEDS = [('coindesk', 'https://www.coindesk.com…`
- L59 `CG_MARKETS = 'https://api.coingecko.com/api/v3/coins…`
- L61 `TEXT_MAX = 2000`
- L62 `NAMES_TTL_S = 86400`
- L63 `STALE_S = 45 * 60`
- L64 `NS = {'content': 'http://purl.org/rss/1.0/mo…`
- L65 `WORD_STOP = {'THE', 'AND', 'FOR', 'ONE', 'NEW', 'CE…`
- L76 `NAME_STOP = {'story', 'movement', 'official', 'sign…`
- L78 `MULT_RE = re.compile('^(?:1000000|100000|10000|10…`
- L79 `TAG_RE = re.compile('<[^>]+>')`
- L80 `WS_RE = re.compile('\\s+')`
- L83 `utc_now()`
- L87 `http_text(url, timeout=20)`
- L100 `clean(s)`
- L104 `parse_rss(text, src)` — RSS 2.0 → [{id, src, t (мс UTC), title, text, link, cats}]; битая запись пропускается.
- L125 `ticker_of(base)` — База Bybit → тикер в тексте: 1000PEPE → PEPE.
- L130 `bybit_tickers(instruments)` — {тикер: [символы Bybit]} по торгуемым перпам USDT справочника.
- L142 `names_map(cg_rows, tickers)` — CoinGecko markets → {имя в нижнем регистре: тикер}, только тикеры с Bybit.
- L153 `tag(item, tickers, names)` — → {символ Bybit: способ} — cash сильнее word сильнее name.
- L176 `summarize(items_day, per_feed, errors, upcoming, t0, n_new, now…`
- L189 `report_md(s)`
- L204 `_load(path, default)`
- L212 `_save(path, obj)`
- L220 `load_names(get, tickers, path=NAMES, log=print)`
- L238 `run(get=http_text, dry=False, log=print, record=RECORD, instrum…`
- L300 `main(argv=None)`

## research/news/macro_cal.py · 74 строк

Календарь событий для судьи (спека 19 §4, E5); имя не calendar.py — перекрыло бы модуль Python: даты, которые…

- L17 `FOMC_SRC = 'https://www.federalreserve.gov/monetar…`
- L18 `CPI_SRC = 'https://www.bls.gov/schedule/news_rele…`
- L21 `FOMC = [('2026-10-28', False), ('2026-12-09', …` — день решения (второй день заседания); «*» на странице ФРС — с прогнозами (SEP)
- L26 `CPI = [('2026-11-10', '2026-10'), ('2026-12-1…` — день выхода CPI и месяц, за который
- L30 `_nth_sunday(y, m, n)`
- L36 `ny_offset_h(d)` — Смещение Нью-Йорка от UTC в часах на дату d: −4 летом, −5 зимой.
- L41 `ny_to_utc(day, hh, mm)`
- L46 `last_friday(y, m)`
- L52 `events(start, end)` — События в [start, end) — список словарей по возрастанию времени.
- L72 `upcoming(now, hours=48)`

## research/news/peek_log.py · 24 строк

Хвост лога сборщика новостей и строки сторожа о нём (только чтение).

- L12 `ROOT = os.path.dirname(os.path.dirname(os.path…`

## research/ops/book_days_probe.py · 62 строк

Дневная разбивка книг — числами, прямо с диска сервера.

- L18 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L19 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L23 `main()`

## research/ops/diag.py · 117 строк

Снимок состояния сервера: почему что-то не работает.

- L20 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L21 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L25 `LOGS = (('цикл обучения', 'research/s8_loop/ou…` — Что смотреть. Список объявлен, а не собирается по маске: иначе однажды сюда попадёт файл с ключами.
- L32 `PROCS = ('b1_book/collect.py', 's8_loop/train.p…`
- L34 `STAMPS = (('манифест модели', 'research/s8_loop/…`
- L42 `tail(path, n)`
- L53 `age(path)`
- L61 `run(cmd)`
- L70 `main()`

## research/ops/live_report.py · 103 строк

Что происходило у живого исполнителя: журнал сделок с временем.

- L18 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L19 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L20 `JOURNAL = os.path.join(ROOT, 'bot', 'out', 'live')`
- L23 `rows()` — Записи журнала по всем суточным файлам, по возрастанию времени.
- L42 `when(ms)`
- L48 `main()`

## research/paper_monthly/book.py · 658 строк

Бумажная месячная книга: запись решений вперёд, разбор через 30 дней.

- L63 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L64 `RESEARCH = os.path.dirname(HERE)`
- L65 `OUT = os.path.join(HERE, 'out')`
- L66 `A1 = os.path.join(RESEARCH, 'a1_universe', '…`
- L98 `RULES = PJ.RULES` — --- конструкция, объявлена до первого прогона ------------------------ Живёт в `paper_journal.py` — стандартн…
- L99 `K_DAYS = PJ.K_DAYS`
- L100 `H_DAYS = PJ.H_DAYS`
- L101 `FORM_DAYS = PJ.FORM_DAYS`
- L102 `WIDTH = PJ.WIDTH`
- L103 `STEP = '1h'`
- L104 `BARS_PER_DAY = 24`
- L105 `TAKER_BP = PJ.TAKER_BP`
- L106 `TURNOVER = PJ.TURNOVER`
- L107 `COST_BP = PJ.COST_BP`
- L108 `MIN_ASSETS = 30`
- L109 `MODEL = 'market'`
- L110 `START = '2026-08-01'`
- L111 `AHEAD_TOL_SEC = PJ.AHEAD_TOL_SEC`
- L113 `DEC = os.path.join(OUT, 'decisions.jsonl')`
- L114 `RES = os.path.join(OUT, 'resolutions.jsonl')`
- L126 `append_jsonl(path, rec)`
- L134 `archive_journal(reason, out=None)` — Отставить журнал целиком, назвав причину.
- L159 `note(why, reason)` — Счётчик причины отказа. Пустой прогон обязан объяснять себя.
- L170 `storage_span(interval='1m')` — Первая и последняя партиция хранилища A2 — как есть на диске.
- L188 `build(con, at, liq, universe, of_group, forward, why=None)` — Сечение даты `at`: β, сигнал и — при `forward` — исход.
- L284 `pick(names, beta, sig, width=WIDTH)` — Дециль по сигналу: веса, Σ|w| = 1, ноги равновзвешены внутри.
- L306 `decide(con, at, liq, universe, of_group, why=None)` — Решение даты `at`. Данных после `at` не касается вовсе.
- L324 `resolve(con, rec, liq, universe, of_group, funding=None)` — Разбор транша `rec`: исход по ногам, издержки, funding, нетто.
- L388 `catchup(con, liq, universe, of_group, funding, start=START, end…` — Досчитать всё, чего нет в журнале: решения и созревшие разборы.
- L440 `newey_west_t(vals, lag)` — t с поправкой Ньюи–Уэста. Общая с `probe_monthly/robust.py`.
- L447 `summarise(decisions, resolutions)` — Свод: честное и восстановленное — ОТДЕЛЬНО, всегда.
- L503 `verdict_phrase(sm)` — Фраза выводится ИЗ чисел, и честная группа названа первой.
- L523 `report(art, path)`
- L605 `main()`

## research/paper_monthly/paper_journal.py · 161 строк

Журнал бумажной месячной книги: чтение и правила — на стандартной библиотеке, без numpy и duckdb.

- L25 `RULES = 1` — --- конструкция (объявлена до первого прогона книги) ------------------
- L26 `K_DAYS = 14`
- L27 `H_DAYS = 30`
- L28 `FORM_DAYS = 90`
- L29 `WIDTH = 0.1`
- L30 `TAKER_BP = 5.5`
- L31 `TURNOVER = 2.0`
- L32 `COST_BP = TURNOVER * TAKER_BP`
- L41 `AHEAD_TOL_SEC = 2 * 86400` — Решение считается записанным ВПЕРЁД, если попало в журнал не позже чем через двое суток после даты сечения. Д…
- L44 `ms(day)` — Полночь UTC даты в миллисекундах.
- L55 `shift(day, n)`
- L59 `today()`
- L63 `read_jsonl(path)`
- L75 `ahead(rec)` — Записано ли решение ВПЕРЁД, до начала форвардного окна.
- L87 `tranches(decisions, resolutions, now=None, h_days=H_DAYS)` — Сопоставить решения с разборами — по одной строке на транш.
- L132 `leg_rows(dec, res=None)` — Ноги транша: состав решения плюс исход, когда он есть.

## research/probe_agree/agree.py · 284 строк

Зонд согласия рук: решение, взятое ОБЕИМИ руками, против взятого одной.

- L43 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L44 `RESEARCH = os.path.dirname(HERE)`
- L45 `OUT = os.path.join(HERE, 'out')`
- L54 `MIN_CELL = 30`
- L55 `PERMS = 1000`
- L56 `SEED = 20260831`
- L59 `log_(m)`
- L63 `pick_keys(mdir)` — Множество (час, имя, сторона) по КАЖДОЙ руке — из выборов.
- L81 `flag_rows(rows, keys)` — Флаг согласия на закрытой строке: ДРУГАЯ рука тоже выбирала.
- L90 `day_of(ts)`
- L94 `_delta(nets_a, nets_s)`
- L100 `perm_p(trades, delta_obs, perms=PERMS, seed=SEED)` — Односторонний перестановочный p: согласие лучше случайного разбиения тех же дней. Флаги тасуются ВНУТРИ дня,…
- L123 `cell_stats(trades)` — Числа одной ячейки (книга × рука). Меньше MIN_CELL в любой группе — ячейка не измерена, а не нулевая.
- L170 `reading(cells_out)`
- L190 `write_report(path, cells_out, obs_out, meta)`
- L239 `main(argv=None)`

## research/probe_agree/basket_agree.py · 422 строк

Вопрос владельца (2026-08-31): как повели бы себя КОРЗИННЫЕ книги 24 ч на согласных ногах?

- L63 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L64 `RESEARCH = os.path.dirname(HERE)`
- L65 `OUT = os.path.join(HERE, 'out')`
- L78 `CELL = {'take': 0.05, 'floor': 0.05, 'age_h': …` — Правило живой книги h24c: цель, предел (доли капитала), возраст.
- L79 `SEEDS = tuple(range(1, 11))`
- L80 `OTHER = {'gbm': 'nn', 'nn': 'gbm'}`
- L83 `log_(m)`
- L87 `hour_str(ts)`
- L92 `agreed_picks(picks, keys)` — Пересечение голов: нога остаётся, если ту же (имя, сторону) в тот же час выбрала и другая голова. Ключи — `ag…
- L108 `null_picks(picks, agreed, seed)` — Случайное подмножество ТОЙ ЖЕ ширины по каждому часу.
- L133 `leg_rule(invest)` — Размер ноги: живой `LEG_USD` либо полный капитал по часам.
- L150 `name_stats(by)` — Сколько РАЗНЫХ имён в ногах и как они сгущены.
- L171 `run_arm(by, mids, leg_usd=BB.LEG_USD)`
- L176 `verdict(agr, nulls)` — Вердиктовая фраза выводится из числа, а не стоит рядом.
- L195 `fmt(v, spec='+.2f', dash='—')`
- L199 `null_summary(nulls)`
- L213 `write_report(path, res, meta)`
- L324 `main(argv=None)`

## research/probe_agree/basket_width.py · 452 строк

Вопрос владельца (2026-08-31): «а если корзину только из согласных, но шире — по 12 ног?»

- L72 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L73 `RESEARCH = os.path.dirname(HERE)`
- L74 `OUT = os.path.join(HERE, 'out')`
- L85 `WIDTHS = (6, 12, 20, 30)`
- L86 `CELL = BA.CELL`
- L87 `SEEDS = BA.SEEDS`
- L88 `HOLD_H = 24`
- L89 `BRIDGE_MIN = 0.9`
- L96 `MIN_HOURS = 3 * HOLD_H` — Часов сечения на руку, ниже которых мерить нечего: корзина живёт до 24 ч, и на истории короче трёх её жизней…
- L99 `log_(m)`
- L103 `load_sections(mdir_model, target)` — Полное сечение часа из `preds.jsonl`: {рука: {ts: [(имя, прогноз)]}}.
- L123 `pick_n(row, n, floor_bp)` — Топ-n/2 с каждого конца сечения — правило книги дословно.
- L148 `priced(legs, mids, ts, last)` — Цена входа — середина часа решения (конвенция книг со сроком).
- L163 `build(sections, n, floor_bp, mids)` — Состав всех часов заданной ширины, по рукам.
- L174 `bridge(built6, recorded)` — Доля часов, где состав из сечения совпал с записанным выбором.
- L193 `leg_usd(n, capital=BB.CAPITAL)` — Нога ширины: капитал делится на объявленные слоты N × 24.
- L198 `run_arm(by, mids, n)`
- L203 `legs_per_hour(by)`
- L209 `fmt(v, spec='+.2f', dash='—')`
- L213 `cell_row(name, c, extra='')` — Строка ячейки.
- L232 `write_report(path, res, meta)`
- L308 `write_short(path, per_arm, hours, target)` — Отчёт-диагноз: почему замер не состоялся.
- L342 `main(argv=None)`

## research/probe_agree/drain.py · 212 строк

Вопрос владельца (2026-08-31): пережили ли СОГЛАСНЫЕ сделки слив 08-24…27 так же, как книги целиком?

- L31 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L32 `RESEARCH = os.path.dirname(HERE)`
- L33 `OUT = os.path.join(HERE, 'out')`
- L43 `DRAIN = ('2026-08-24', '2026-08-27')`
- L44 `MIN_GRP = 10`
- L47 `log_(m)`
- L51 `date_of(ts)`
- L56 `in_drain(ts)`
- L61 `grp_stats(rows)` — Числа одной группы: сделок, средний б.п., сумма $, худшее имя.
- L76 `split_cell(rows)` — Ячейка → окно слива и остальное, каждая часть по группам.
- L101 `by_day_table(rows, days)`
- L111 `fmt_bp(v)`
- L115 `fmt_p(v)`
- L119 `write_report(path, cells, day_rows, meta)`
- L162 `main(argv=None)`

## research/probe_basket/basket.py · 542 строк

Реплей корзины БЕЗ отдельных выходов: одна цель, один предел, всё закрывается только разом.

- L63 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L64 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L75 `CAPITAL = 3000.0`
- L76 `LEG_USD = CAPITAL / 144.0`
- L77 `TAKES = (0.025, 0.05, 0.1, 0.2)`
- L78 `FLOORS = (0.025, 0.05, 0.1, 0.2, None)`
- L79 `NAME_CAP = TR.NAME_CAP_SHARE * CAPITAL`
- L80 `COST = TR.ROUND_COST_BP / 10000.0`
- L81 `HOUR = 3600`
- L91 `AGES = (None, 24, 48)` — Вторая серия (вопрос владельца): лимит ВОЗРАСТА корзины и правило «один минус в день». Оси объявлены до прого…
- L92 `ONE_LOSS = (False, True)`
- L95 `log_(m)`
- L99 `hour_ts(hour)`
- L104 `load_picks(mdir)` — Ноги выборов по (руке, часу): sym, side, px.
- L122 `mid_at(mids, sym, ts, last)` — Середина часа с переносом последней известной.
- L139 `replay(picks, mids, take, floor, capital=CAPITAL, leg_usd=LEG_U…` — Одна ячейка: корзина закрывается ТОЛЬКО целиком.
- L280 `baseline(s8, t0, t1)` — Факт живой h24 (свои выходы по сроку) за то же окно.
- L292 `fmt(v, spec='+.2f', dash='—')`
- L298 `write_report(path, cells, base, meta)`
- L357 `VARIANTS = [(a, o) for o in ONE_LOSS for a in AGES]`
- L360 `vlabel(age, ol)`
- L365 `total_of(c)`
- L369 `med(vals)`
- L377 `write_rules_report(path, arms, base_fact, meta)` — arms: {arm: {(age, ol): {(take, floor): cell}}}.
- L455 `main(argv=None)`

## research/probe_calm_exec/probe.py · 489 строк

Зонд пассивного входа в СПОКОЙНОМ рынке.

- L54 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L55 `RESEARCH = os.path.dirname(HERE)`
- L56 `OUT = os.path.join(HERE, 'out')`
- L67 `SIZE_USD = 300.0` — --- объявлено до прогона ---------------------------------------------
- L69 `WAITS = (60, 300, 900)` — живых книг, а не про спеку 11 (там было $5000)
- L70 `HORIZON_SEC = 3600`
- L71 `STATE_SEC = 3600`
- L72 `Z_EDGES = (-1.0, -0.25, 0.25, 1.0)`
- L73 `BAND_NAMES = ('падал ≥1σ', 'падал', 'спокойно', 'рос…`
- L74 `CALM_BAND = 2`
- L75 `MIN_SIGMA_OBS = 48`
- L76 `SNAP_TOL = 5`
- L77 `REF_TOL = 60`
- L78 `ARMS = ('на лучшей', 'на середине')`
- L79 `SIDES = (1, -1)`
- L80 `DEFAULT_START = '2026-08-04'`
- L81 `DEFAULT_TAKE = 38`
- L83 `MAKER_BP = PV.MAKER_BP`
- L84 `TAKER_BP = PV.TAKER_BP`
- L87 `day_hours(day)` — 27 ключей часов: последний час прошлых суток + 24 + 2 следующих.
- L100 `band_of(z)` — Полоса состояния по z; границы — Z_EDGES.
- L109 `pick_symbols(root, take)` — Срез имён: пересечение книги и ленты, минус не-крипто.
- L135 `eval_moment(mid, bid, ask, bsz, asz, nxt, tt, tp, tv, tside, i0…` — Выгода пассивной руки против тейкера в одном моменте.
- L172 `measure_symbol(root, sym, days, counters, min_obs=None, size_us…` — События одного имени за все сутки. σ копится причинно.
- L248 `_ep_median(vals, hours)` — Медиана И среднее почасовых медиан: час — один голос.
- L263 `summarise(events)` — Свод по ячейкам (сторона, полоса, T, рука).
- L295 `headline(events)` — Главная ячейка сводки, объявлена до прогона: полоса «спокойно», T = 60 с, рука «на лучшей», обе стороны вмест…
- L319 `verdict_phrase(h)` — Фраза выводится ИЗ числа, а не стоит рядом с ним (урок Z2).
- L338 `report(art, path)`
- L415 `main()`

## research/probe_corr/corr_probe.py · 320 строк

Зонд корреляции: навык модели у «скоррелированных» и «своей жизнью».

- L56 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L57 `RESEARCH = os.path.dirname(HERE)`
- L58 `OUT = os.path.join(HERE, 'out')`
- L67 `R = importlib.util.module_from_spec(_spec)`
- L73 `CORR_W = 90`
- L74 `CORR_MIN = 60`
- L75 `MIN_WAVE = 30`
- L76 `CORR_REGIMES = [('mkt_corr', 'корреляция с волной рынк…`
- L79 `VECTORS = ('vectors_h5_day.npz', 'vectors_h1_day.…`
- L82 `log_(m)`
- L86 `load_daily(dir_)` — Дневные закрытия из сводки M1: (дни, символы, матрица закрытий).
- L114 `log_returns(close)` — Дневные лог-доходности: только между соседними днями сетки.
- L123 `corr_series(r_i, wave_sum, wave_cnt, q_ix)` — Корреляция актива с волной БЕЗ СЕБЯ в заданные дни.
- L153 `build_corr_column(cols, daily_dir, log=log_, uni=None)` — Колонка `mkt_corr`, выровненная со строками матрицы M1.
- L197 `judge(cols, pred, key, log=log_)` — Суд машиной зонда режимов. Признак непрерывный — нуль прежний (равные случайные трети; matched нужен только д…
- L210 `reading(rows)` — Фраза вывода — из чисел (правило: вердикт выводится, а не стоит рядом).
- L231 `write_report(path, blocks, meta)`
- L272 `main(argv=None)`

## research/probe_dow/dow.py · 309 строк

Зонд дней недели: есть ли смысл торговать только в определённые дни.

- L50 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L51 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L62 `SEED = 20260829`
- L63 `PERMS = 2000`
- L64 `CELLS = ((7, 1), (14, 1))`
- L65 `WIDTH = 0.1`
- L66 `DAYS_RU = ('пн', 'вт', 'ср', 'чт', 'пт', 'сб', 'в…`
- L67 `WEEKEND = (5, 6)`
- L70 `log_(m)`
- L74 `dow_of(date_str)` — День недели UTC-даты ребаланса, 0=понедельник … 6=воскресенье.
- L80 `per_date(vec, k, h)` — IC и спред дециля по каждой дате ребаланса — ядром R2.
- L102 `by_dow(rows, field)`
- L109 `family_null(rows, field, perms=PERMS, seed=SEED)` — Планка семейственная: максимум отклонения дня под нулём.
- L146 `live_books(s8)` — Живой разрез по дням недели — анекдот, и это сказано числом дат.
- L169 `write_report(path, cells, live, meta)`
- L233 `main(argv=None)`

## research/probe_drain/brake.py · 305 строк

Реплей двух правил против слива 08-24…27: тормоз дня и потолок шорта.

- L48 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L49 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L58 `DAY = 86400`
- L59 `BRAKE_X = (30.0, 60.0, 90.0, 150.0)`
- L60 `BRAKE_X_GLOBAL = (300.0, 600.0, 900.0, 1500.0)`
- L61 `RUNUP_R = (2, 3, 5)`
- L62 `RUNUP_T = (0.2, 0.5, 1.0)`
- L63 `SUMMARY = os.path.join(ROOT, 'research', 's8_loop…`
- L66 `log_(m)`
- L70 `load_trades(s8)` — Закрытые сделки не-эхо книг с моментами входа и денег.
- L91 `replay_brake(trades, x, group_of)` — Тормоз дня: вход при реализованном дне группы ≤ −X не берётся.
- L121 `brake_table(trades, xs, group_of, label)`
- L137 `load_mids(symbols, log=log_)` — Почасовые середины по сводкам B1: {sym: {hour_ts: mid}}.
- L167 `runup(mids, sym, t_in, r_days)` — Ход за R суток к последнему ЗАКРЫТОМУ часу перед входом.
- L185 `runup_table(trades, mids)`
- L209 `write_report(path, brk, brk_g, ru, meta)`
- L264 `main(argv=None)`

## research/probe_drain/drain.py · 443 строк

Разбор слива 2026-08-24…27: что случилось со сделками всех книг.

- L53 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L54 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L63 `DAY = 86400`
- L66 `DRAIN = ('2026-08-24', '2026-08-27')` — Окно слива названо владельцем; база — дни ТОЙ ЖЕ кассы (капитал 3000 с 2026-08-13). Сравнивать доллары через…
- L67 `BASE = ('2026-08-13', '2026-08-23')`
- L68 `TOP_TRADES = 15`
- L71 `log_(m)`
- L75 `day_int(iso)`
- L80 `dstr(d)`
- L84 `in_win(day, win)`
- L88 `slice_stats(trades)` — Состав среза сделок: победы, причины, стороны, концентрация.
- L122 `crypto_symbols()` — Крипто-универсум по справочнику: не-крипто в контекст не идёт — его календарная компонента (биржа закрыта ноч…
- L135 `market_ctx(d0, d1, log=log_)` — Дневная доходность сечения по A2: медиана, BTC/ETH, доля вниз.
- L191 `ic_by_day(model_dir)` — Медианный живой IC (fwd_4h, обе руки) по дням.
- L208 `cycle_by_day(model_dir)` — Длительность цикла по дням: не влезающий в час цикл старит лист сканера и задерживает выходы — внутренний под…
- L225 `rule_archives(s8, d0, d1)` — Архивы книг, датированные окном: смена правил — событие разбора.
- L247 `collect(s8, log=log_)`
- L262 `top_losers(books, k=TOP_TRADES)`
- L274 `fmt(v, spec='+.2f', dash='—')`
- L285 `write_report(path, books, ctx, ic, cyc, arch, meta)`
- L395 `main(argv=None)`

## research/probe_extreme/probe.py · 378 строк

Зонд: платит ли ЗАШКАЛ прогноза — профиль исхода по крайности.

- L41 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L42 `RESEARCH = os.path.dirname(HERE)`
- L46 `HORIZONS_H = (1, 4)`
- L47 `N_BUCKETS = 5`
- L48 `MIN_SYM_LEGS = 20`
- L49 `ENTRY_TOL_SEC = 600`
- L50 `EXIT_TOL = 0.2`
- L51 `ROUND_COST_BP = 11.0`
- L54 `unbuffer_output()` — Печатать построчно, даже когда вывод уходит в файл.
- L69 `load_legs(paths, log=print)` — Ноги из журнала листов: (время, час, рука, монета, прогноз, цена).
- L104 `moves_for_symbol(bars, legs)` — Ход цены по горизонтам для ног ОДНОЙ монеты.
- L130 `excess_by_section(legs)` — Превышение над медианой СВОЕГО сечения, со знаком стороны.
- L152 `extremeness(legs, log=print)` — Оси крайности: rel — в разах от обычного прогноза монеты, raw — б.п.
- L172 `bucket_edges(vals, n=N_BUCKETS)` — Границы корзин — квантили распределения самой величины.
- L180 `profile(legs, axis, h)` — Профиль исхода по корзинам крайности, с «без лучшего имени».
- L226 `reading(art)` — Чтение профиля — по объявленным исходам, а не по лучшей клетке.
- L255 `report(art, path)`
- L299 `run(sheets, root, src=None, log=print)`
- L341 `main()`

## research/probe_fshift/controls_check.py · 98 строк

Машина негативных контролей этой механики: подделка → сюита падает.

- L32 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L34 `SUITE = 'research/probe_fshift/test_fshift.py'`
- L35 `REPORT = 'research/factory/out/build.json'`
- L38 `sha(p)`
- L43 `run()` — Код возврата и ИМЕНА провалившихся проверок, а не только код.
- L55 `main(report=None)`

## research/probe_fshift/run_ceiling.py · 1099 строк

Потолок механики «смена интервала начисления funding».

- L56 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L57 `RESEARCH = os.path.dirname(HERE)`
- L74 `OUT = os.path.join(HERE, 'out')`
- L75 `A1_OUT = os.path.join(RESEARCH, 'a1_universe', '…`
- L76 `FUND_DIR = os.path.join(A1_OUT, 'funding')`
- L80 `AUTO_FROM = '2025-11-03'` — Границы применимости — из объявления площадки, чужое утверждение, а не наш замер. Обе обязаны стоять в отчёте…
- L81 `NOT_COVERED = ('BTCUSDT', 'ETHUSDT')`
- L83 `TOL_MIN = 5`
- L84 `MIN_CROSS = Z.MIN_CROSS`
- L85 `NEUTRAL_COST_BP = Z.NEUTRAL_COST_BP`
- L86 `SOLO_COST_BP = Z.ROUND_COST_BP`
- L91 `SOLO_COST_SPREAD_BP = 17.4` — Круг голой ноги СО СПРЕДОМ в стрессе — перенесённое число собственной записи стакана (`research/d1_seconds/ou…
- L92 `SEED = 20260903`
- L93 `NULL_DRAWS = 20`
- L94 `MIN_MEASURED = 30`
- L95 `DECILES = 10`
- L98 `log_(m)`
- L102 `mem_available_mb()`
- L115 `universe_assets()` — Крипто-активы с обоими символами: площадка исполнения и архив.
- L129 `collect_events(fund, sym_of, uni, share, min_share, start_ms, e…` — События смены интервала по всему универсуму, с охранами.
- L182 `minute(ts_ms)`
- L186 `anchors_of(e)` — Четыре момента цены на событие. Одно место на весь замер.
- L200 `class PriceBook` — Сечение цен на каждом якоре. Якорь — момент, цена — первая доступная в `[якорь, якорь + допуск)`.
  - L209 `PriceBook.__init__(self, symbols, anchors)`
  - L218 `PriceBook.nbytes(self)`
  - L221 `PriceBook.vec(self, anchor)`
  - L225 `PriceBook.price(self, anchor, symbol)`
- L233 `needed_minutes(anchors, tol_min=TOL_MIN)` — Минуты, которые надо прочитать: якорь плюс окно допуска.
- L240 `fill_book(book, by_minute, tol_min=TOL_MIN)` — Раскладывает прочитанные минуты по якорям.
- L269 `load_prices(book, tol_min=TOL_MIN, log=log_, con_factory=None)` — Заполняет `book` из хранилища A2, месяц за месяцем.
- L338 `cross_mean(book, a_in, a_out, banned_rows)` — Равновзвешенная корзина сечения за окно `(a_in, a_out)`.
- L361 `banned(all_ts, book, t0_ms, t1_ms)` — Строки, у которых в окне своё событие смены интервала.
- L382 `own_ret(book, a_in, a_out, symbol)`
- L390 `current_rates(fund, sym_of, at_ms, max_age_ms=24 * SH.MS_H)` — Действующая ставка каждого имени в момент `at_ms`.
- L411 `decile_peers(rates, symbol, same_sign=True, deciles=DECILES)` — Имена того же дециля |ставки|, что и `symbol`.
- L439 `measure(events, book, all_ts, fund, sym_of, rng, log=log_, asse…` — Числа (б) и (в) по каждому событию. Чистая функция от цен.
- L536 `null_excess(book, a_in, a_out, ban, side, rng, draws=NULL_DRAWS)` — Нуль: та же минута, ДРУГОЕ имя.
- L565 `agg(vals)`
- L573 `daily_net(rows, key='ideal_exc_bp')` — Ряд «сутки → сумма нетто за эти сутки», в б.п. гросса.
- L592 `verdict(dens, ex, c2, rank_share, null, pre=None, measured=None)` — Вердикт ЧИСЛОМ, а не литералом рядом с числом.
- L691 `write_report(path, meta, dens, ex_i, ex_r, own_i, fund_a, c2, c…`
- L947 `main(argv=None)`

## research/probe_fshift/shift.py · 303 строк

Смена интервала начисления funding как датированное событие.

- L65 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L66 `RESEARCH = os.path.dirname(HERE)`
- L73 `MS_H = 3600000`
- L74 `MS_D = 86400000`
- L76 `WINDOW = 25`
- L77 `RATIO = 2.0`
- L78 `MIN_BEFORE_STEPS = 5`
- L79 `MAX_HOLD_MS = 24 * MS_H`
- L85 `VERDICT_SIGN = -1` — Ячейка вердикта: ставка < 0 (платят шорты) — позиция ЛОНГ. Сторона выбрана до всякого счёта по критерию владе…
- L88 `side_of_rate(rate)` — Сторона позиции по знаку ставки. Плюс — лонг, минус — шорт.
- L101 `regime_before(t_ms, i, window=WINDOW, min_steps=MIN_BEFORE_STEP…` — Режим ряда по шагам, кончающимся на `t[i-1]`. Строго прошлое.
- L120 `shift_events(t_ms, rates, window=WINDOW, ratio=RATIO, min_steps…` — Первые начисления по УКОРОЧЕННОМУ интервалу.
- L165 `reverse_ts(t_ms, i, short_h, ratio=RATIO)` — Метка первого начисления по ВОЗВРАЩЁННОМУ длинному интервалу.
- L184 `holding(t_ms, ev, max_hold_ms=MAX_HOLD_MS)` — Окно удержания `(вход_мс, выход_мс, причина)`.
- L198 `dedup_by_name(events, min_gap_ms=MAX_HOLD_MS)` — Одна позиция на имя: событие внутри чужого удержания пропускается.
- L215 `rate_extremity(t_ms, rates, i, min_hist=20)` — Насколько ставка события крайняя в СОБСТВЕННОМ прошлом ряда.
- L239 `day_of(ts_ms)`
- L243 `active_share(event_ts, first_day=None, last_day=None, window_d=…` — Доля суток хотя бы с одним событием, по скользящим окнам.
- L282 `excess_bp(own_ret, cross_ret, side)` — Превышение над одновременной кросс-секцией, в базисных пунктах.
- L294 `funding_bp(sum_rates, side)` — Начисления, ПОЛУЧЕННЫЕ позицией за удержание, в базисных пунктах.

## research/probe_intraday/probe.py · 208 строк

Зонд: какой знак у связи «прошлое отклонение → будущее» внутри дня?

- L42 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L43 `RESEARCH = os.path.dirname(HERE)`
- L44 `OUT = os.path.join(HERE, 'out')`
- L56 `STEPS = ('1m', '5m', '15m')`
- L57 `STEP_MIN = {'1m': 1, '5m': 5, '15m': 15}`
- L61 `KS_MIN = (60, 240)` — Горизонты в МИНУТАХ: величина должна быть свойством времени, а не числа баров, иначе сравнение шагов бессмысл…
- L62 `HS_MIN = (60, 240, 1440)`
- L63 `MIN_BARS = 4`
- L65 `FORM_DAYS = 20`
- L66 `TEST_DAYS = 10`
- L67 `WINDOWS = ('2022-09-01', '2023-03-01', '2023-09-0…`
- L70 `MIN_ASSETS = 30`
- L71 `WIDTH = 0.1`
- L72 `ROUND_TRIP_BP = 11.0`
- L75 `ms(day)`
- L79 `one_window(con, start, step, liq, universe, interval)` — Один срез: β на окне формирования, IC на окне замера.
- L145 `main()`

## research/probe_liqsplit/liqsplit.py · 347 строк

Живые принты ликвидаций как условие отскока: падения D1 С принудительными закрытиями против падений БЕЗ них.

- L50 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L51 `RESEARCH = os.path.dirname(HERE)`
- L52 `OUT = os.path.join(HERE, 'out')`
- L65 `GROUPS = ('с ликвидациями', 'без ликвидаций')` — --- объявлено до прогона ---------------------------------------------
- L66 `COST_ROUND_BP = 17.4`
- L67 `NEED_GROSS_BP = 2 * COST_ROUND_BP`
- L70 `log_(m)`
- L74 `liq_line(line)` — Принт ликвидации: (секунда, нотионал $, сторона Buy=1).
- L88 `liq_of_day(root, sym, hours)` — Все принты `liq` имени за сутки, отсортированные по времени.
- L103 `liq_day_alive(root, day)` — Есть ли за сутки хоть один liq-файл хоть у одного имени.
- L120 `check_day(root, syms, day, jobs, log=print)` — События суток ячейки вердикта с принтами ликвидаций окна.
- L161 `group_of(e)`
- L165 `_med(v)`
- L170 `_agg(sub)`
- L193 `summarise(rows)`
- L217 `reading(g)`
- L239 `_row(name, r)`
- L255 `report(art, path)`
- L293 `main()`

## research/probe_listings/probe.py · 564 строк

Зонд первых дней жизни инструмента (листинги).

- L63 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L64 `RESEARCH = os.path.dirname(HERE)`
- L65 `OUT = os.path.join(HERE, 'out')`
- L66 `A1 = os.path.join(RESEARCH, 'a1_universe', '…`
- L76 `DELAYS = (1, 3, 7)` — --- объявлено до прогона ---------------------------------------------
- L77 `HORIZONS = (7, 30, 90)`
- L78 `MAIN_CELL = 'd1_h30'`
- L80 `MATURE_AGE = 365` — горизонт — объявлено до прогона
- L81 `MIN_MATURE = 30`
- L82 `MAIN_FROM = '2022-01-01'`
- L84 `SEEDS = (1, 2, 3, 4, 5)` — раньше пуста; ранние годы — диагностика
- L85 `FUND_WINS = ((0, 7), (7, 30))`
- L89 `load_universe(path=None)`
- L95 `crypto_assets(universe)` — Активы-крипто с символом Binance и датой листинга.
- L108 `day_index(d0, day)`
- L112 `build_matrix(con, symbols, t0=T_START, t1=T_END)` — Матрица дневных закрытий `[день × символ]` из хранилища A2.
- L132 `measure_events(M, col_of, ages, events, d, h, counters, end_idx)` — Записи ячейки (d, h): превышение новичка над зрелой кросс-секцией.
- L180 `events_entry_index(M, j, listed, d)` — Индекс дня входа: закрытие дня `listed + d`, без подглядывания.
- L191 `summarise(records)` — Свод по событиям и по когортам (месяц листинга — один голос).
- L214 `by_year(records)`
- L224 `null_events(M, col_of, ages, syms, n_events, seed, end_idx, d, …` — Псевдо-события: случайные (зрелое имя, дата), той же численности.
- L249 `funding_newborns(funding, events)` — Средняя суточная ставка новичка в окнах от ПЕРВОГО начисления.
- L282 `verdict_phrase(cell)` — Фраза выводится ИЗ чисел главной ячейки (урок Z2).
- L297 `report(art, path)`
- L395 `born_index(M)` — День рождения каждого ряда — ПО ДАННЫМ: первый конечный день.
- L412 `run(M, syms, universe, events_all, counters)` — Вся сетка + нуль + по-годам. Вынесено ради тестов на синтетике.
- L499 `main()`

## research/probe_monthly/funding_cost.py · 317 строк

Funding месячной книги — вторая половина зонда месячного горизонта.

- L45 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L46 `RESEARCH = os.path.dirname(HERE)`
- L47 `OUT = os.path.join(HERE, 'out')`
- L48 `A1 = os.path.join(RESEARCH, 'a1_universe', '…`
- L60 `UNCOVERED_MAX = 0.1`
- L61 `NET_TOL = 0.06`
- L64 `load_universe(path=None)`
- L70 `book_of(vec, t, sig, fwd)` — Книга сечения: {актив: вес}, Σ|w| = 1 — тот же дециль, что зонд.
- L84 `funding_of_book(funding, w, t, h)` — Издержка funding книги за `[t, t+h)`, б.п. гросса, по ногам.
- L107 `measure_cell_funding(vec, pairs, funding, h, counters)` — Funding и нетто-с-funding по сечениям ячейки; рядом пересчёт нетто БЕЗ funding — для сверки с артефактом зонд…
- L150 `crosscheck(cells_f, probe_art)` — Нетто без funding обязано совпасть с артефактом зонда.
- L169 `verdict_phrase(cell)` — Фраза выводится ИЗ чисел главной ячейки (урок Z2).
- L189 `report(art, path)`
- L242 `main()`

## research/probe_monthly/probe.py · 411 строк

Зонд месячного горизонта кросс-секции.

- L63 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L64 `RESEARCH = os.path.dirname(HERE)`
- L65 `OUT = os.path.join(HERE, 'out')`
- L74 `BRICK = 10` — --- объявлено до прогона ---------------------------------------------
- L75 `KS = (14, 30, 60, 90)`
- L76 `HS = (10, 30)`
- L77 `WIDTH = 0.1`
- L78 `TAKER_BP = 5.5`
- L79 `SEEDS = (1, 2, 3, 4, 5)`
- L80 `MAIN_CELL = 'k14_h30'`
- L86 `shift(day, days)`
- L90 `name_index(vec, day, cache)`
- L96 `aligned(vec, cache, base_names, day, kind, key)` — Вектор `kind[key]` даты `day`, выровненный по `base_names`.
- L113 `chain(vec, cache, base_names, days)` — Сумма fwd10 по датам `days`, выровненная по `base_names`.
- L127 `build_signal(vec, cache, t, k)` — Сигнал формации k на дату t, в нумерации names(t).
- L141 `build_forward(vec, cache, t, h)` — Форвард h дней на дату t, в нумерации names(t).
- L149 `book_weights(sig, fwd, width=WIDTH)` — Веса книги даты: Σ|w| = 1, дециль равновзвешенный внутри ноги.
- L157 `turnover(prev_w, cur_w)` — Σ|Δw| двух книг (имя → вес); полная замена = 2.
- L164 `build_pairs(vec, cache, dates, k, h, counters)` — Пары (дата, сигнал, форвард) ячейки. Строятся ОДИН раз: нуль отличается от прогона ровно тем, как сопоставлен…
- L183 `measure_pairs(vec, pairs, counters, seed=None)` — Мера ячейки по готовым парам. `seed` — нуль 1: перестановка сигнала внутри сечения, зерно на ДАТУ (`RS.seed_f…
- L236 `run_grid(vec, dates_all, counters)` — Все ячейки k×h по непересекающимся сечениям (шаг h по списку дат — конвенция R3: перекрытие окон обесценило A…
- L253 `run_nulls(vec, all_pairs, counters)` — Нуль 1 для каждой ячейки по ТЕМ ЖЕ парам, что прогон.
- L270 `verdict_phrase(cell)` — Фраза выводится ИЗ чисел главной ячейки (урок Z2).
- L291 `report(art, path)`
- L361 `main()`

## research/probe_monthly/robust.py · 512 строк

Три оговорки месячного зонда, закрытые замерами.

- L63 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L64 `RESEARCH = os.path.dirname(HERE)`
- L65 `OUT = os.path.join(HERE, 'out')`
- L76 `NW_MIN_T = 2.5` — --- объявлено до прогона ---------------------------------------------
- L77 `NW_DEAD_T = 2.0`
- L78 `NULL_T_MAX = 1.5`
- L79 `SEEDS = (1, 2, 3, 4, 5)`
- L82 `chain_alive(vec, cache, base_names, days)` — Сумма кирпичей ПРЕФИКСОМ до первого разрыва.
- L117 `build_forward_alive(vec, cache, t, h)` — Месячный форвард руки `alive`: частичный при делистинге.
- L127 `book_stats(vec, t, sig, fwd, prev_w, status=None)` — Одно сечение: нетто книги и состав ног. `None` — дециль вырожден.
- L151 `survivorship(vec, cache, dates, k, h, counters)` — Замер 1: базовая рука против руки `alive` на ОДНИХ датах.
- L204 `newey_west_t(vals, lag)` — t-статистика среднего с поправкой Ньюи–Уэста на автокорреляцию.
- L231 `overlapping(vec, cache, dates, k, h, counters, seed=None)` — Нетто по ВСЕМ датам (перекрывающиеся окна) + t наивный и NW.
- L279 `halves(vec, cache, dates, k, h, counters)` — Замер 3: те же ячейки на первой и второй половине дат.
- L307 `verdict_phrase(art)` — Фраза выводится ИЗ чисел трёх замеров (урок Z2).
- L347 `report(art, path)`
- L432 `main()`

## research/probe_regimes/probe.py · 348 строк

Зонд неоднородности навыка модели по режимам рынка.

- L46 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L51 `REGIMES = [('vol_ratio', 'волатильность против св…` — Режимы ОБЪЯВЛЕНЫ здесь и до прогона. Каждый — признак, известный в момент решения, и каждый отвечает на «в ка…
- L59 `BINS = 3`
- L60 `MIN_NAMES = 30`
- L61 `RANDOM_DRAWS = 5`
- L62 `SEED = 20260812`
- L65 `spearman(a, b)` — Ранговая корреляция. NaN-пары выброшены вызывающим.
- L84 `_rng(day)` — Зерно ЧИСЛОМ из номера дня: нуль обязан быть воспроизводим.
- L89 `load(matrix, vectors, log=print)`
- L110 `_day_index(col)` — Дни числом. В матрице M1 они лежат СТРОКАМИ («2022-12-06»), и приводить их к числу напрямую нельзя. Порядок д…
- L121 `run(cols, pred, key, log=print, matched=False)` — `matched=False` — прежний нуль: случайные РАВНЫЕ трети, один набор на день. Для непрерывных признаков это чес…
- L220 `summarise(out)`
- L255 `report(rows, n_days, vectors, path)`
- L318 `main()`

## research/probe_reversal/probe.py · 356 строк

Зонд: работает ли краткосрочный возврат на минутных горизонтах.

- L55 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L56 `RESEARCH = os.path.dirname(HERE)`
- L57 `OUT = os.path.join(HERE, 'out')`
- L64 `STEP_MIN = 1`
- L65 `STEP_SEC = 60`
- L66 `WINDOW_MIN = 15`
- L67 `MOVES = (0.02, 0.03, 0.05)`
- L68 `DELAYS = (0, 1, 2, 5)`
- L69 `HORIZONS = (1, 2, 3, 5, 10, 15, 30, 60)`
- L70 `MIN_CROSS = 20`
- L73 `grid(start, end)`
- L81 `month_bounds(mon)`
- L88 `taker_bp(symbols)` — Посимвольная тейкерская ставка из A1. Ставка не одно число.
- L117 `run_month(mon, nxt, symbols, uni, share, min_share, interval, l…` — События месяца и всё, что по ним меряется. Возвращает записи.
- L152 `excursions(M, er, ec, horizons)` — Насколько далеко цена ушла ПРОТИВ позиции и в её пользу.
- L181 `measure(rec, M, times, log)` — Превышение над одновременной кросс-секцией по эпизодам.
- L223 `merge(dst, src)`
- L232 `main()`

## research/probe_setups/setups.py · 887 строк

Зонд сетапов: есть ли ярлык ситуации, устойчивый по ВСЕМ книгам и рукам.

- L96 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L101 `BOOKS = (('h4', 'model'), ('h24', 'model_h24'),…` — Торгуемые книги, входящие в меру. Карта та же, что у сервера; эхо-книги исключены намеренно (см. шапку).
- L103 `ECHO = (('sit_r', 'model_sit_r'), ('h24b', 'mo…`
- L105 `OBS = ('sit_obs', 'model_sit_obs')`
- L106 `ARMS = ('gbm', 'nn')`
- L108 `MIN_CELL = 30`
- L109 `MIN_SIDE = 10`
- L110 `MIN_DEC = 100`
- L111 `MIN_CELLS = 4`
- L112 `STABLE_SHARE = 2.0 / 3`
- L113 `PERMS = 1000`
- L114 `SEED = 20260824`
- L117 `read_jsonl(path)`
- L131 `median(xs)` — Медиана с усреднением двух середин.
- L145 `book_rows(mdir, hz)` — Закрытые сделки книги — ядром `trades.py`, второй копии нет.
- L204 `account_check(mdir, real, closed_after=None)` — Встроенная сверка: мои деньги против счёта, писанного циклом.
- L248 `decision_labels(rows)` — Ярлык НА РЕШЕНИЕ: большинство копий, ничья — по имени семейства.
- L271 `apply_labels(rows, lab)`
- L278 `decisions(rows)` — Решения: нетто — СРЕДНЕЕ по копиям, не сумма.
- L304 `cells(rows)` — Ячейки (книга × рука) с базой: медиана и среднее ВСЕХ сделок.
- L314 `family_cells(cs, labels)` — Превышение семейства над своей ячейкой, по каждой ячейке.
- L369 `stability(fc, key='exc_med')` — S1 — доля ячеек с положительным превышением; S2 — его величина.
- L389 `qualified(fc, decs)` — Семейства, для которых мера вообще построена.
- L399 `null_decisions(rows, decs, qual, perms=PERMS, seed=SEED)` — НУЛЬ 2: перемешать ярлыки между решениями, сохранив повторы.
- L443 `null_incell(rows, qual, perms=200, seed=SEED + 1)` — НУЛЬ 1 (диагностика): перемешивание внутри ячейки.
- L472 `without_top(decs, fam)` — Среднее нетто семейства без ЛУЧШЕГО имени.
- L488 `halves(rows, qual)` — Знак взвешенного превышения в обеих половинах истории.
- L508 `fam_title(f)`
- L517 `analyse(rows)` — Весь замер над уже загруженными строками — чистая функция.
- L560 `verdict(res, n2, hv, key='')` — Шесть объявленных условий, каждое — отдельным флагом.
- L595 `load(root, books)`
- L609 `fmt(x, nd=1)`
- L613 `write_report(path, data, meta)`
- L795 `obs_block(root)` — Наблюдательная запись отдельным блоком — по копиям, без ячеек.
- L808 `publish(msg)`
- L817 `main(argv=None)`

## research/probe_spike/long_history.py · 320 строк

То же условие всплеска — на годах истории, а не на трёх неделях.

- L46 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L47 `ROOT = os.path.dirname(HERE)`
- L57 `OUT = os.path.join(HERE, 'out')`
- L58 `HORIZONS = S.HORIZONS`
- L59 `JUMP = S.JUMP`
- L60 `DEDUP_MIN = 5`
- L66 `SPREAD_OWN = (8.5, 6.5)` — Спред взят из СОБСТВЕННОЙ записи стакана (21 сутки, 725 имён, зонд `spike.py`): в архиве Binance спреда нет в…
- L67 `SPREAD_HEDGE = (5.7, 5.7)`
- L70 `log_(m)`
- L74 `primitives(P)` — Единственный примитив: ход за минуту по открытиям соседних баров.
- L88 `build_conditions()`
- L99 `CONDITIONS = build_conditions()`
- L100 `CONDS_BY_NAME = {}`
- L105 `collect_events(P, prim, own, log=log_)` — События месяца. `own` отсекает хвост следующего месяца.
- L125 `trips()` — Оба круга ОДНОЙ формулой зонда — второй копии издержек нет.
- L138 `run(start, end, symbols=None, log=log_)`
- L178 `KEY = ('всплеск вверх 2 % за минуту', -1, 60)`
- L181 `write_report(path, cells, null, years, meta)`
- L268 `main(argv=None)`

## research/probe_spike/spike.py · 401 строк

Зонд минутного всплеска: цена это была или котировка, и что после круга.

- L55 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L56 `ROOT = os.path.dirname(HERE)`
- L65 `OUT = os.path.join(HERE, 'out')`
- L66 `HORIZONS = (15, 60, 240)`
- L67 `JUMP = 0.02`
- L68 `MIN_TRADES = 10`
- L69 `QUIET_OK = 0.5`
- L70 `QUIET_BAD = 0.8`
- L71 `FEE_BP = 11.0`
- L72 `LEGS = 2`
- L75 `log_(m)`
- L79 `moves(mid)`
- L86 `primitives(M)`
- L98 `build_conditions()`
- L119 `CONDITIONS = build_conditions()`
- L120 `CONDS_BY_NAME = {}`
- L125 `collect_events(P, prim, log=log_)`
- L143 `diag(ev, M, syms, acc, h=60)` — Спред, концентрация по именам и сырой ход — по каждому условию.
- L202 `_q(v, q=50)`
- L206 `round_trip(a)` — Круг книги из двух ног: комиссия обеих плюс по половине спреда.
- L219 `solo_trip(a)` — Круг ОДНОЙ ноги: голая направленная сделка без хеджа.
- L233 `write_report(path, cells, null, dg, meta)`
- L329 `main(argv=None)`

## research/probe_stables/probe.py · 142 строк

Стейбл-против-стейбла: у инструмента цены нет, а издержки есть.

- L40 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L44 `SUMMARY = FF.SUMMARY`
- L45 `OUT = os.path.join(HERE, 'out')`
- L51 `ROUND_COST_BP = 11.0` — Правило живёт ОДНИМ модулем (`common/flat_filter`): его читают и этот замер, и цикл, решающий, чем торговать.…
- L52 `STABLE_MAX_BP = FF.FLAT_MAX_BP`
- L55 `scan(days, log=print)` — Медианный суточный размах по каждому имени, б.п. — общей мерой.
- L63 `report(res, days, path)`
- L122 `main()`

## research/probe_tailveto/tailveto.py · 335 строк

Судья хвостов: концентрируется ли ЛЕВЫЙ ХВОСТ книги в шортах против состояния толпы — и общий судья хвоста ря…

- L58 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L59 `RESEARCH = os.path.dirname(HERE)`
- L60 `OUT = os.path.join(HERE, 'out')`
- L66 `_load(name, path)`
- L73 `SP = _load('setups_probe', os.path.join(RESE…`
- L77 `TAIL_Q = 0.05`
- L78 `MIN_SECTION = 30`
- L79 `MIN_FLAG = 30`
- L80 `MIN_TAIL = 10`
- L81 `PERMS = 1000`
- L82 `SEED = 20260831`
- L85 `log_(m)`
- L89 `col_terciles(M, min_n=MIN_SECTION)` — Пороги верхней и нижней трети по каждому часу-колонке.
- L102 `entry_state(M, hi, lo, sym_ix, grid_ix, sym, opened_at)` — Флаг состояния на последний ЗАКРЫТЫЙ час перед входом.
- L123 `tail_judge(entries, perms=PERMS, seed=SEED)` — Судья хвостов: концентрация худших 5 % в помеченной группе.
- L183 `fmt(v, spec='+.2f')`
- L188 `cell_line(name, c)`
- L199 `reading(cells)`
- L214 `write_report(path, blocks, diag, meta)`
- L250 `main(argv=None)`

## research/probe_turn/turn.py · 461 строк

Зонд перелома: почему книги сначала зарабатывают, а потом сливают.

- L49 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L52 `DAY = 86400`
- L53 `PERMS = 2000`
- L57 `MIN_DAYS = 10` — Сколько дней истории нужно книге, чтобы участвовать в мере синхронности: у книги, заведённой вчера, общих дне…
- L58 `SEED = 20260824`
- L64 `BOOKS = (('h4', 'model', False), ('h24', 'model…` — Торгуемые книги: та же карта, что у сервера. Эхо-книги (тот же набор решений под другим правилом) помечаются,…
- L70 `read_jsonl(path)`
- L84 `book_trades(mdir)` — Закрытые сделки книги с деньгами — ядром `trades.py`.
- L144 `daily(trades)`
- L151 `curve(days)` — Кумулятивная кривая по календарю, без пропусков дней.
- L164 `peak_stats(days)` — Пик кривой и что было по обе стороны от него.
- L184 `perm_test(days, perms=PERMS, seed=SEED)` — Те же дни в случайном порядке: как выглядит «перелом» у шума.
- L219 `sync_stats(books, seed=SEED)` — Синхронны ли просадки книг — против того же на перемешанных днях.
- L277 `split_by_peak(trades, days)` — Что изменилось в сделках до и после пика кривой.
- L321 `main()`
- L369 `day_str(d)`
- L373 `write_report(art, path)`
- L451 `publish()`

## research/probe_upcascade/up.py · 250 строк

Зонд продолжения сквиза: ЛОНГ после каскада ликвидаций ВВЕРХ.

- L46 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L47 `RESEARCH = os.path.dirname(HERE)`
- L48 `OUT = os.path.join(HERE, 'out')`
- L68 `L3 = importlib.util.module_from_spec(_spec)`
- L73 `DIRECTION = +1`
- L76 `log_(m)`
- L80 `mem_avail_mb()` — Свободная память машины: реплей живёт рядом со сборщиком, чья запись невосполнима, и первый прогон зонда убил…
- L93 `fmt_bp(v)`
- L97 `med(a)`
- L103 `rows_for(res)` — Строки таблицы одной руки: по горизонтам — сырой ход, сверх кросс-секции (по событиям и по эпизодам), доля по…
- L135 `write_report(path, blocks, meta)`
- L180 `main(argv=None)`

## research/r1_factor/compare.py · 124 строк

R1 — сверка двух прогонов, посчитанных на разном разрешении хранилища.

- L34 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L35 `OUT = os.path.join(HERE, 'out')`
- L38 `load(interval)`
- L46 `median(v)`
- L53 `main()`

## research/r1_factor/factor.py · 298 строк

R1 — рыночная волна и остаток. Ядро расчёта.

- L39 `STEP_MS = {'1m': 60000, '5m': 300000, '15m': 9000…`
- L42 `MIN_ASSETS_IN_BAR = 5`
- L43 `MIN_COVERAGE = 0.5`
- L46 `price_grid(series, step, t0_ms, t1_ms)` — Цены на регулярной сетке шага `step`; пропуск — NaN.
- L71 `log_returns(P)` — Логарифмические доходности по сетке.
- L82 `market_factor(R, min_assets=MIN_ASSETS_IN_BAR)` — Равновзвешенная волна и версия «все, кроме меня».
- L107 `regress(y, x)` — МНК `y = a + b·x` по общим наблюдениям. Возвращает b, R², n.
- L131 `betas(R, F_loo, min_coverage=MIN_COVERAGE)` — β и R² каждого актива против собственной волны «все, кроме меня».
- L148 `residuals(R, F_loo, fitted)` — Остатки `r − a − β·F` по оценкам окна формирования.
- L165 `quantiles(vals, ps=(0.05, 0.25, 0.5, 0.75, 0.95))`
- L183 `sector_factor(R, members, min_members=5)` — Секторный фактор группы и его версия «все, кроме меня».
- L209 `pairwise_cov(R, min_overlap=100)` — Ковариация по попарно доступным наблюдениям.
- L236 `top_components(C, m)` — Веса первых `m` главных компонент, столбцами.
- L258 `weighted_factor(R, W)` — Факторы `R·W` и их версии «все, кроме меня».
- L276 `regress_multi(y, X)` — МНК `y = a + Σ b_j x_j` по общим наблюдениям.

## research/r1_factor/premise.py · 357 строк

R1 — прогон: рыночная волна по сетке окон и проверка посылки §8.1.

- L53 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L54 `RESEARCH = os.path.dirname(HERE)`
- L55 `OUT = os.path.join(HERE, 'out')`
- L56 `WINDOWS = os.path.join(OUT, 'windows')`
- L66 `STEP = '1h'`
- L67 `COARSER = ('4h', '1d')`
- L68 `FORM_DAYS = 90`
- L69 `TRADE_DAYS = 30`
- L70 `GRID_START = '2022-07-01'`
- L71 `GRID_END = '2026-06-01'`
- L73 `MIN_ASSETS = 10`
- L77 `P1_MIN_EXPLAINED = 0.4` — Пороги §8.1. Здесь они только докладываются: решение принимает сводка, а не отдельное окно.
- L78 `P2_MAX_SPREAD = 0.15`
- L81 `windows_dir(interval)` — Окна тоже раскладываются по разрешению.
- L91 `window_dates(start, end, step_days)`
- L98 `form_window(at)`
- L103 `fit_at_step(series, step, t0_ms, t1_ms)` — β, R² и доля объяснённой дисперсии на одном шаге бара.
- L151 `run_window(con, at, liq, universe, of_group, interval)`
- L238 `load_windows(interval)` — Состояние с диска, а не из дельты прогона (урок A2, правка a51c133).
- L251 `summarize(rows)`
- L303 `main()`

## research/r1_factor/report.py · 182 строк

R1 — отчёт по проверке посылки §8.1 спеки 03.

- L22 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L23 `OUT = os.path.join(HERE, 'out')`
- L26 `pct(x, d=1)`
- L30 `median(v)`
- L38 `main()`

## research/r2_residual/compare.py · 106 строк

R2 — сверка прогонов: между разрешениями хранилища или с нулевой моделью.

- L25 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L26 `OUT = os.path.join(HERE, 'out')`
- L29 `load(name)`
- L37 `median(v)`
- L44 `main()`

## research/r2_residual/crosssection.py · 582 строк

R2 — возврат остатка вне выборки, кросс-секционный прогон.

- L66 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L67 `RESEARCH = os.path.dirname(HERE)`
- L68 `OUT = os.path.join(HERE, 'out')`
- L69 `CHUNKS = os.path.join(OUT, 'chunks')`
- L70 `VECTORS = os.path.join(OUT, 'vectors')`
- L82 `STEP = '1h'`
- L83 `BARS_PER_DAY = 24`
- L84 `FORM_DAYS = 90`
- L85 `MODELS = ('market', 'market_sector', 'pca3')`
- L86 `MIN_GROUP = 5`
- L87 `PCA_COMPONENTS = 3`
- L90 `KS = (1, 3, 7, 14)` — Сетка §2 спеки 03. Объявлена до прогона и не меняется.
- L91 `HS = (1, 3, 5, 10)`
- L92 `WIDTHS = {'decile': 0.1, 'quintile': 0.2}`
- L94 `GRID_START = '2022-07-01'`
- L95 `GRID_END = '2026-06-01'`
- L96 `REBALANCE_STEP_DAYS = 1`
- L97 `CHUNK_DAYS = 90`
- L99 `MIN_ASSETS = 30`
- L100 `MIN_FORWARD_BARS = 1`
- L103 `rebalance_dates(start, end, step_days)`
- L110 `ms(day)`
- L114 `build_factors(R, names, of_group, model)` — Матрица факторов на каждый актив: (T, N, m), уже «все, кроме меня».
- L159 `fit_window(R, FACT, need)` — β каждого актива на окне формирования. NaN там, где не оценивается.
- L170 `run_date(at, grid, PX, cols, live, state, universe, of_group, m…` — Одно сечение: сигналы по всем k, форварды по всем h, IC и корзины.
- L289 `composition(b, names, state, universe, at)` — Чем дециль отличается от универсума. §5.2 и §5.3 спеки 03.
- L312 `process_chunk(con, dates, liq, universe, of_group, model, inter…` — Одна загрузка данных на группу дат: память под контролем.
- L357 `tag(interval, null_seed, model='market')` — Имя артефакта несёт и разрешение, и ступень лестницы.
- L369 `chunk_path(interval, first_date, null_seed=None, model='market')` — Имя чанка несёт ПЕРВУЮ ДАТУ, а не порядковый номер.
- L381 `load_chunks(interval, null_seed=None, model='market')` — Состояние с диска, а не из дельты прогона (урок A2).
- L398 `summarize(rows)`
- L497 `robust(v, how)` — Медиана и усечённое на 5 % с каждого хвоста среднее.
- L509 `share_positive(v)`
- L514 `main()`

## research/r2_residual/nulls.py · 315 строк

R3 — две нулевые модели по десять зёрен. Спека 03, раздел 7.

- L66 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L67 `OUT = os.path.join(HERE, 'out')`
- L68 `VECTORS = os.path.join(OUT, 'vectors')`
- L73 `SEEDS = tuple(range(1, 11))`
- L76 `SHIFTS = (180, 240, 300, 365, 430, 490, 550, 610…` — Сдвиги нуля 2, дни. 365 — величина из спеки; остальные дают распределение, без которого «превышает 95-й проце…
- L77 `WIDTHS = {'decile': 0.1, 'quintile': 0.2}`
- L80 `NULL_PERCENTILE = 95` — Порог §8.2: реальный IC обязан превышать 95-й процентиль зёрен нуля.
- L83 `load_vectors(interval)`
- L105 `measure(pairs, k, h)` — IC и спред корзины по списку пар (сигнал, форвард).
- L127 `share_pos(v)`
- L132 `grid_of(dates, vec, build)` — Мера по всей сетке k×h. `build` даёт пары (сигнал, форвард).
- L152 `real_builder(vec)`
- L158 `null1_builder(vec, seed)`
- L171 `null2_builder(vec, dates_all, shift)` — Сигнал даты t против форварда даты t+shift, сопоставление по активу.
- L202 `verify_against_run(real, interval)` — Пересчёт из векторов обязан воспроизвести прогон R2 в точности.
- L227 `verdict(real, nulls, key='ic_median')` — Сравнение прогона с распределением зёрен нуля.
- L259 `main()`

## research/r2_residual/nulls_report.py · 185 строк

R3 — отчёт по нулевым моделям.

- L14 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L15 `OUT = os.path.join(HERE, 'out')`
- L18 `STOP_IC = 0.005` — §8.2: критерий немедленной остановки.
- L19 `STOP_COST_RATIO = 2.0`
- L20 `COST_CYCLE_BP = 26.0`
- L23 `med(v)`
- L30 `p95(v)`
- L35 `f(x, d=4)`
- L39 `main()`

## research/r2_residual/path_norm.py · 260 строк

Замер к идее владельца: нормировать сигнал длиной пути (эквивалент RSI).

- L56 `OUT = os.path.join(os.path.dirname(os.path.ab…`
- L57 `VECTORS = os.path.join(OUT, 'vectors')`
- L59 `DAY = '1'`
- L60 `MIN_AGREE = 0.98`
- L63 `window_files(interval, model)`
- L73 `daily_pieces(win, dates, i, k, names)` — Подённые сигналы за k дней, выровненные по именам текущей даты.
- L98 `gross_sharpe(spreads, h)` — Годовой Sharpe по непересекающимся периодам, брутто.
- L127 `collect(interval, model, ks, hs, width=0.1)`
- L190 `median(v)`
- L194 `main()`

## research/r2_residual/report.py · 238 строк

R2 — отчёт: возврат остатка вне выборки.

- L15 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L16 `OUT = os.path.join(HERE, 'out')`
- L19 `IC_MIN = 0.02` — Пороги §8.3 спеки 03. Утверждены до прогона, здесь только сверка.
- L20 `T_MIN = 3.0`
- L21 `POSITIVE_SHARE_MIN = 0.6`
- L22 `SECTIONS_MIN = 100`
- L24 `STOP_IC = 0.005` — Критерий немедленной остановки §8.2.
- L25 `STOP_COST_RATIO = 2.0`
- L28 `COST_CYCLE_BP = 26.0` — Цикл издержек по отобранным именам, замер A1. Здесь используется только для сверки с §8.2 — сам расчёт издерж…
- L31 `fmt(x, d=4)`
- L35 `bp(x)`
- L39 `main()`

## research/r2_residual/residual.py · 245 строк

R2 — возврат остатка. Ядро расчёта.

- L45 `accumulate(R, F, beta, i0, i1)` — Сумма остатков по барам `[i0, i1)` для каждого актива.
- L63 `ranks(x)` — Средние ранги с корректной обработкой связок.
- L88 `spearman(a, b)` — Ранговая корреляция сечения по общим наблюдениям.
- L103 `basket_spread(score, fwd, width)` — Спред длинно-короткой корзины: верхняя доля минус нижняя.
- L131 `tstat(vals)` — t-статистика среднего. Возвращает (среднее, t, n).
- L145 `quantiles(vals, ps=(0.05, 0.25, 0.5, 0.75, 0.95))`
- L152 `window_bounds(i_form, i_t, n_returns, k, h, bars_per_day)` — Границы трёх окон в индексах ряда доходностей.
- L172 `seed_for(seed, day)` — Детерминированное зерно из номера зерна и даты.
- L190 `residual_matrix(R, FACT, B)` — Остатки `r − Σ β_j · F_j` для всех активов и баров сразу.
- L211 `accumulate_resid(E, i0, i1)` — Сумма готовых остатков по барам `[i0, i1)`.
- L225 `blend_ranks(a, b, weight=0.5)` — Комбинация двух сигналов средним нормированных рангов, §12.3.

## research/r4_costs/costs.py · 180 строк

R4 — издержки на фактическом обороте книги. Ядро расчёта.

- L60 `weights(score, fwd, width)` — Веса книги на одну дату. Сумма модулей равна единице.
- L82 `align(names_a, w_a, names_b, w_b)` — Два вектора весов на общем множестве имён, в одном порядке.
- L95 `turnover(names_prev, w_prev, names_now, w_now)` — Оборот ребаланса: `(имена, |Δw| по именам, сумма)`.
- L109 `commission(names, delta, rate_of)` — Комиссия за ребаланс, доля гросс-нотионала.
- L123 `funding_cost(names, w, accrued_of)` — Funding за период удержания, доля гросс-нотионала.
- L147 `quintile_expected_rate(turnovers, table, cheap, expensive, fall…` — Ожидаемая ставка по квинтилю оборота — правило раздела 6.
- L174 `net_spread(gross_spread, cost)` — Прибыль за период нетто, доля гросс-нотионала.

## research/r4_costs/report.py · 323 строк

R4 — отчёт: издержки на фактическом обороте книги.

- L15 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L16 `OUT = os.path.join(HERE, 'out')`
- L19 `MEDIAN_CELL_POSITIVE = True` — Пороги §8.3 спеки 03, утверждены до прогона.
- L20 `POSITIVE_CELLS_MIN = 0.6`
- L21 `SHARPE_MIN = 0.8`
- L22 `STRESSED_MIN_SHARE = 0.4`
- L25 `bp(x, d=1)`
- L29 `f(x, d=2)`
- L33 `median(v)`
- L40 `sharpe(cell, h)`
- L47 `split_arms(cells)` — Ячейки по рукам прогона: чистый остаток, он же на суженном универсуме, комбинация с funding.
- L67 `main()`

## research/r4_costs/run.py · 383 строк

R4 — издержки на фактическом обороте книги.

- L68 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L69 `RESEARCH = os.path.dirname(HERE)`
- L70 `OUT = os.path.join(HERE, 'out')`
- L71 `A1 = os.path.join(RESEARCH, 'a1_universe', '…`
- L72 `VECTORS = os.path.join(RESEARCH, 'r2_residual', '…`
- L88 `BP = 0.0001`
- L91 `EXPENSIVE_SHARE = [0.432, 0.326, 0.137, 0.147, 0.052]` — Доля дорогого тарифа по квинтилям оборота, замер A1 (раздел 6 спеки).
- L93 `WIDTHS = {'decile': 0.1, 'quintile': 0.2}`
- L94 `COST_MULTIPLIER = 1.5`
- L95 `FORM_DAYS = 90`
- L96 `BLEND_WEIGHT = 0.5`
- L99 `load_vectors(interval)`
- L118 `load_fees(universe)` — Ставка тейкера по базовому активу. None там, где её нет.
- L129 `load_funding(universe, symbols)` — Ряды площадки исполнения из каталога A1. Обёртка над общим модулем.
- L134 `funding_score(funding, names, at, form_days=FORM_DAYS)`
- L138 `blended(sig, fs, arm)` — Сигнал руки прогона. §12.3, вес 0.5, комбинация рангов.
- L155 `rate_table(names, fees, state, rule)` — Ставка каждого имени по выбранному правилу назначения.
- L171 `run_cell(dates, vec, k, h, width, fees, states, funding, rule, …` — Проход по непересекающимся датам с переносом книги между ними.
- L237 `main()`

## research/r5_backtest/compare_arms.py · 135 строк

Сравнение рук прогона: чистый остаток против комбинации с funding.

- L39 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L40 `R4 = os.path.join(os.path.dirname(HERE), 'r4…`
- L41 `BOOTSTRAP = 4000`
- L42 `SEED = 20260728`
- L46 `sharpe(v, ppy)`
- L52 `paired_bootstrap(a, b, ppy, rng, n_boot=BOOTSTRAP)` — Распределение разности Sharpe при пересэмплировании ПАР периодов.
- L66 `main()`

## research/r5_backtest/report.py · 151 строк

R5 — отчёт: статистическая валидация и сверка со всеми критериями §8.3.

- L12 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L13 `OUT = os.path.join(HERE, 'out')`
- L16 `f(x, d=2)`
- L20 `pct(x, d=1)`
- L24 `main()`

## research/r5_backtest/run.py · 166 строк

R5 — статистическая валидация по рядам доходностей из R4.

- L32 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L33 `RESEARCH = os.path.dirname(HERE)`
- L34 `OUT = os.path.join(HERE, 'out')`
- L35 `R4 = os.path.join(RESEARCH, 'r4_costs', 'out…`
- L40 `DECLARED_TRIALS = 96`
- L45 `BLEND_TRIALS = 192` — §12.4: комбинация с funding есть новое СЕМЕЙСТВО испытаний, а не новая ячейка внутри старого. Число удваивает…
- L46 `SHARPE_MIN = 0.8`
- L47 `WORST_SUBPERIOD_MIN = 0.3`
- L48 `MAX_DRAWDOWN = 0.2`
- L51 `main()`

## research/r5_backtest/stats.py · 182 строк

R5 — статистическая валидация. Ядро расчёта.

- L40 `EULER = 0.5772156649015329`
- L43 `norm_cdf(x)`
- L47 `norm_ppf(p)` — Обратная функция нормального распределения, метод Акклама.
- L84 `moments(v)`
- L102 `sharpe(v, periods_per_year)` — Годовой Sharpe по ряду доходностей за период.
- L110 `expected_max_sharpe(n_trials, sr_std)` — Sharpe, который лучшая из `n_trials` пустышек даст случайностью.
- L119 `deflated_sharpe(v, periods_per_year, n_trials, sr_std)` — Обе версии поправки. Возвращает словарь, ничего не выбирая.
- L147 `max_drawdown(v)` — Максимальная просадка кривой эквити, построенной сложением.
- L166 `split_by_year(dates, v)` — Ряд, разложенный по календарным годам.
- L174 `split_equal(v, parts)` — Ряд, разрезанный на равные куски — подпериоды без привязки к дате.

## research/s10_policy/tournament.py · 680 строк

Турнир политик исполнения ситуационной книги (спека 10, этапы V1–V2).

- L40 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `EDGES = [22.0, 33.0]` — --------------------------------------------------------------------- Пространство политик. ОБЪЯВЛЕНО спекой…
- L51 `RRS = [1.5, 2.0, 3.0]`
- L52 `STOPS = ['q', 'm', 'none']`
- L53 `TAKES = [True, False]`
- L54 `AGES = [24, 72]`
- L59 `CURRENT = 'e33_rr2.0_sq_t1_a24'` — Вариант текущих правил живой книги — референс селектора. Правила книги сменились (гейт 22 → 33, зонд крайност…
- L61 `SLOTS = 6`
- L62 `SEL_STEP_D = 7`
- L63 `SEL_WIN_D = 28`
- L64 `MIN_WIN_TRADES = 30`
- L65 `N_SEEDS = 10`
- L66 `MIN_POINTS = 8`
- L67 `MIN_WF_TRADES = 300`
- L73 `KILL_D = 10` — Рука kill-10 (§7.1, правка владельца 2026-08-10 до первого прогона): вариант с отрицательной суммой за послед…
- L74 `KILL_MIN_TRADES = 10`
- L75 `DAY = 86400`
- L78 `variants()` — Все 72 объявленных варианта; ключ — имя ячейки в артефактах.
- L97 `legs_from_sheets(paths, log=print)` — Каждая строка каждого листа — кандидат в сделку.
- L147 `_leg(row, arm, hour, at)`
- L179 `outcome(bars, t0, side, adv, fav, age_h)` — Чем кончилась сделка: стоп, цель или срок.
- L214 `leg_outcomes(lg, bars)` — Исходы ноги по всем сочетаниям осей выхода — один раз на ногу.
- L238 `simulate(legs, outs, var)`
- L266 `daily(trades)` — День ВЫХОДА -> (сумма нетто б.п., число сделок).
- L285 `_win(series, d0, d1)` — Сумма и число сделок по дням `[d0, d1)`.
- L295 `_elig(series_by_key, keys, D)` — Годные варианты на день `D`: окно 28 суток, не тоньше 30 сделок.
- L305 `_bleeding(series, D)` — Сливает ли вариант по правилу kill-10 на день `D`.
- L315 `_rnd_pick(seed, point_idx, n)` — Зерно выводится ЧИСЛОМ из номера зерна и номера точки.
- L324 `walk_forward(series_by_key, keys, log=print)` — Кривые селектора, оракула, случайных и референса.
- L386 `_kill_arm(series_by_key, keys, points, last)` — Рука kill-10: базовый селектор плюс правило свежести (§7.1).
- L431 `_add(acc, series, d0, d1)`
- L439 `curve_dd(day_sums)` — Глубочайший провал накопленной кривой и её итог.
- L461 `_tot(acc)`
- L468 `verdict(wf)` — Вердикт по §8 спеки 10 — либо честное «диагностика, не вердикт».
- L513 `run(sheets, root, src=None, log=print)`
- L556 `report(legs, cells, wf, path)`
- L636 `main()`

## research/s10_policy/width.py · 368 строк

Профиль ожидания по МЕСТУ в сечении: сколько ног стоит открывать.

- L53 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L54 `RESEARCH = os.path.dirname(HERE)`
- L66 `AGE_H = 4` — Объявлено здесь: голое удержание на горизонте книги, места и ширины, по которым печатается профиль. Это не се…
- L67 `RANKS = (1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 4…`
- L68 `WIDTHS = (1, 2, 3, 5, 10, 20, 30, 50)`
- L71 `rank_legs(legs)` — Место ноги в своём сечении: 1 — самый крайний прогноз стороны.
- L89 `measure(sheets, root, src=None, log=print)`
- L122 `by_rank(rows)` — Ожидание по каждому месту отдельно.
- L137 `by_width(rows)` — Ожидание книги, берущей места 1..N, и её концентрация.
- L170 `step(ranks, edge=5)` — Средние по верхним местам и по хвосту — ДОБАВЛЕНО после прогона.
- L192 `bands(widths)` — Вклад полосы мест: сколько приносят места от прошлой ширины до этой. Из накопительных итогов это не читается,…
- L216 `reading(ranks, widths)` — Вывод пишется из чисел: убывает ли ожидание с местом.
- L243 `report(art, path)`
- L316 `main()`

## research/s11_horizon/horizon_probe.py · 348 строк

Зонд горизонта сигнала ситуационных книг: 4 ч против 5/6/8/12/24.

- L46 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L54 `PROBE_HORIZONS = (4, 5, 6, 8, 12, 24)` — Сетка объявлена до прогона. 4 — контроль (живой сигнал книги), 24 — прямой вопрос владельца, остальные — «и т…
- L55 `SPLIT_FRAC = 0.6`
- L56 `EDGE_BP = 33.0`
- L57 `GATES = (('sit', 2.0, None), ('lo', 0.0, 1.5))`
- L59 `AGE_H = 24`
- L60 `SLOTS_NOTE = 'слоты и одна позиция на имя — моделью …`
- L63 `edge_pass(fwd)` — Нога слабее гейта входа не торгуется НИ в одной ячейке (край один на всю сетку), поэтому и не хранится. Первы…
- L73 `train_cols(n_hours, split_j, h)` — Колонки обучения горизонта `h` при разрезе `split_j`.
- L83 `gate_pool(legs, rr_max)` — Кандидаты книги: потолок отношения — правило книги lo.
- L96 `hour_epoch(hour_key)`
- L101 `cell_stats(trades)`
- L124 `fit_predict(h, arm, fit_fn, x, targets, elig, el_tr)` — Обучение трёх целей горизонта и предсказание на всей сетке.
- L152 `main()`
- L297 `write_report(art, path)`
- L336 `publish()` — Отчёт публикует сам прогон: шаг, который можно забыть, забывают (уроки D1 и width).

## research/s1_managed/ceilings.py · 257 строк

Потолок трёх рычагов против сквиза — до того, как строить хоть один.

- L45 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L46 `RESEARCH = os.path.dirname(HERE)`
- L47 `OUT = os.path.join(HERE, 'out')`
- L48 `A1 = os.path.join(RESEARCH, 'a1_universe', '…`
- L60 `KS = (7, 14)`
- L61 `HS = (5, 10)`
- L62 `WIDTHS = {'decile': 0.1, 'quintile': 0.2}`
- L63 `DECLARED_STOP = {5: 0.35, 10: 0.45}`
- L65 `SHORT_SHARE = 0.35`
- L66 `DELIST_HORIZON = 30`
- L67 `REQUIRED_SHARPE = 1.53`
- L68 `DD_LIMIT = 0.2`
- L71 `load_vectors(tag)`
- L84 `delist_days(universe)`
- L99 `beta(book, mkt)` — Наклон доходности книги на доходность равновзвешенной волны.
- L117 `arr(v, key, sub)`
- L121 `main()`

## research/s1_managed/managed.py · 163 строк

S1 — книга carry с управлением риском. Ядро расчёта.

- L24 `VOL_FLOOR_PCT = 10`
- L27 `floored_vol(vol, ok, pct=VOL_FLOOR_PCT)` — Волатильность с полом по процентилю сечения.
- L49 `inverse_vol_weights(score, vol, width, min_vol=1e-06)` — Веса книги: ноги по рангу оценки, доли внутри ноги ∝ 1/σ.
- L80 `equal_weights(score, vol, width, min_vol=1e-06)` — Равные веса на том же универсуме — контрольная рука.
- L102 `apply_exits(w, pos_ret, exit_ret, exit_frac, fund)` — Доходность каждой ноги с учётом выхода по уровню.
- L126 `book_pnl(w, leg_ret)` — PnL книги и по ногам из доходностей позиций.
- L140 `unpaired_share(w, hit)` — Доля гросса, оставшаяся без пары после выходов. §5.3 спеки.
- L155 `turnover_from_exits(w, hit)` — Дополнительный оборот от сработавших выходов, в долях гросса.

## research/s1_managed/report.py · 149 строк

S1 — отчёт по артефакту прогона. Зависимостей не имеет намеренно.

- L12 `OUT = os.path.join(os.path.dirname(os.path.ab…`
- L13 `ARMS = (('base', 'равные веса, без выходов'), …`
- L18 `bp(x, d=1)`
- L22 `pct(x, d=1)`
- L26 `f(x, d=2)`
- L30 `main()`

## research/s1_managed/run.py · 417 строк

S1 — книга carry с управлением риском. Прогон.

- L46 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L47 `RESEARCH = os.path.dirname(HERE)`
- L48 `OUT = os.path.join(HERE, 'out')`
- L49 `A1 = os.path.join(RESEARCH, 'a1_universe', '…`
- L65 `STEP = '1h'`
- L66 `BARS_PER_DAY = 24`
- L69 `KS = (7, 14)` — Сетка §4 спеки 05 — та же, что в 04, и НЕ расширяется.
- L70 `HS = (5, 10)`
- L71 `WIDTHS = {'decile': 0.1, 'quintile': 0.2}`
- L77 `DECLARED_STOP = {5: 0.35, 10: 0.45}` — §3.3: уровень выхода объявлен ДО прогона и выведен из распределения доходности ноги (1-й процентиль, округлён…
- L78 `ROBUSTNESS_STOP = 0.25`
- L79 `LEVELS = sorted({*DECLARED_STOP.values(), ROBUST…`
- L81 `GRID_START = '2022-07-01'`
- L82 `GRID_END = '2026-06-01'`
- L83 `CHUNK_DAYS = 90`
- L84 `MIN_ASSETS = 30`
- L85 `MIN_FORWARD_BARS = 1`
- L86 `MIN_VOL = 1e-06`
- L89 `rebalance_dates(start, end)`
- L96 `volatility(R, i0, i1)` — Разброс часовых доходностей на окне оценки. NaN, если баров мало.
- L105 `exits(R, i_t, i_end, levels)` — Точки выхода по каждому уровню и каждой стороне.
- L139 `run_date(at, grid, PX, cols, live, funding)`
- L183 `process_chunk(con, dates, liq, universe, funding, interval)`
- L212 `arr(d, key)`
- L217 `build(vec, dates)` — Три руки на каждую ячейку, §3.3 и контроль.
- L301 `summarize(cells)`
- L329 `main()`

## research/s8_loop/adopt_book.py · 208 строк

Перенести историю одной книги в другую — когда это ТА ЖЕ книга.

- L50 `read_jsonl(path)` — Строки jsonl; битая строка пропускается, нет файла — пусто.
- L68 `key_of(rec)` — Ключ записи книги — (рука, час), как у `write_pick`.
- L73 `stamp(rec, rank)` — Проставить порядок сечения записи, сделанной до появления поля.
- L87 `conflicting(recs, rank)` — Записи, ЯВНО упорядоченные иначе, — перенос на них останавливается.
- L93 `merge(src, dst, rank)` — Слить записи источника в цель: дубли цели побеждают, порядок — по часу.
- L109 `write_rows(path, rows)` — Записать книгу целиком, оставив прежнюю версию рядом.
- L122 `carry_seq(seq_from, into, log=print)` — Продолжить нумерацию обучений, а не начать её заново.
- L156 `main(argv=None)`

## research/s8_loop/asset_types.py · 553 строк

На каких типах активов работают книги `h24` и `h24r` (владелец 29.12).

- L52 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L53 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L62 `OUT = os.path.join(HERE, 'out')`
- L63 `INSTRUMENTS = os.path.join(os.path.dirname(HERE), 'a1…`
- L64 `NON_CRYPTO = ('stock', 'ETF', 'commodity', 'forex')`
- L65 `TICKET = HR.TICKET`
- L66 `SPLIT = LAB.SPLIT`
- L67 `HOUR = 3600.0`
- L68 `REPEAT_MIN = 12`
- L69 `MIN_N = 200`
- L70 `MIN_N_R = 100`
- L71 `SEEDS = 200`
- L72 `NAME_SEEDS = 300`
- L74 `T_MIN = 2.0`
- L75 `MONO_MIN = 0.8`
- L76 `MONO_BUCKET_N = 50`
- L77 `PERSIST_MIN_N = 20`
- L78 `MEM_LIMIT_MB = 2500`
- L79 `INF = float('inf')`
- L80 `M1 = 1000000.0`
- L82 `DIMS = [('turn_24', 'оборот за 24 ч', True, [(…`
- L121 `NAME_DIMS = ('sector', 'innov', 'kpref')`
- L124 `log(msg)`
- L128 `mem_mb()`
- L133 `instruments()`
- L142 `class Cross` — Сечения по всем монетам: оборот за 24 ч, его ранг, ход рынка.
  - L145 `Cross.__init__(self, M, inst)`
  - L164 `Cross.rank(self, i, k)`
- L169 `features(trades, M, X, inst, series_of)`
- L222 `class Book` — Набор сделок: деньги на сделку (б.п. с funding), моменты, имена, кластеры.
  - L225 `Book.__init__(self, key, label, trades, feats, fund_of, long_side=Fa…`
  - L254 `Book.vals(self, key)`
  - L257 `Book.null(self, h, n, obs, rng)` — Доля случайных наборов «имя × сутки» того же размера с доходом на сделку не хуже.
- L271 `tstat_days(exit_ts, usd)`
- L281 `bucket_stats(B, m, rng, base)`
- L311 `verdict(r, base, min_n)`
- L325 `name_null(B, vals, lo, hi, rng)` — Перестановка меток между именами: доля перестановок с доходом на сделку не хуже.
- L344 `base_of(B)`
- L356 `analyse(B)`
- L408 `_p(x, nd=2)`
- L412 `_z(x)`
- L416 `table(d, name_dim=False)`
- L433 `report(res, meta)`
- L473 `main()`

## research/s8_loop/backfill.py · 380 строк

Дописать старым сделкам книгу входа и выхода из записи стакана.

- L55 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L56 `RESEARCH = os.path.dirname(HERE)`
- L71 `OUT = os.path.join(HERE, 'out')` — Каталоги те же, что у цикла, но `train` не импортируется: он тянет numpy, а пересчёту нужны только стандартна…
- L72 `MODEL_DIRS = {False: os.path.join(OUT, 'model'), Tru…`
- L76 `BOOKS = 'books.jsonl'`
- L79 `read_rows(path)`
- L95 `class Books` — Книга на заданные моменты — потоком, без подъёма часа в память.
  - L112 `Books.__init__(self, root, log=None)`
  - L117 `Books._stream(self, path)`
  - L135 `Books._hour(ts)`
  - L139 `Books.collect(self, want, tol=120.0)` — `{(символ, час): [моменты]}` → `{(символ, момент): книга}`.
- L190 `plan(picks, reviews, have, log, hold_h=TR.HOLD_H)` — Что именно надо прочитать: `{(символ, час): {моменты}}` и заявки.
- L233 `stamp(jobs, got, log)` — Заявки + прочитанные книги → записи приписного файла.
- L247 `compare(picks, reviews, log, books=None)` — Счёт до и после — по каждой руке, деньгами.
- L271 `report(before, after, n1, n2, reads, mdir)` — Отчёт о пересчёте: что было, что стало, чего не хватило.
- L300 `main()`

## research/s8_loop/bookfeat.py · 440 строк

S8.1, этап 2: признаки и цели из почасовых сводок — чистая математика.

- L28 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L29 `RESEARCH = os.path.dirname(HERE)`
- L41 `F = _ilu.module_from_spec(_spec)`
- L47 `HORIZONS = (1, 4, 24)`
- L50 `SIGNAL_H = 4` — Горизонт сигнала: на нём книга торгует, и только на нём заведены производные цели (квантильный стоп, единицы…
- L68 `MIN_SNAPS = 1800`
- L69 `MIN_SPAN_SEC = 1800`
- L70 `MAX_GAP_SEC = 300`
- L71 `MIN_SECTION = 30`
- L74 `rel_to_past(x, win=NORM_WIN, min_n=NORM_MIN)` — x к своей скользящей медиане. Текущий час входит в окно — он известен в момент расчёта; будущее не входит (за…
- L84 `imbalance(b, a)`
- L91 `eligibility(close, n_snap, span=None, gap=None)` — Час участвует в сечении, если книга писалась почти весь час.
- L118 `forward_path(close, high, low, h)` — Максимальный ход в пользу/против за следующие h часов, в б.п.
- L153 `rolling_extreme(x, win, fn)` — Скользящий максимум/минимум за последние win часов, только назад.
- L167 `formations(s)` — Формации владельца (зажимка, наклонка, проторговка) — числами.
- L214 `_opt(s, key, like)` — Матрица сводки, которой может не быть (поле добавлено позже начала записи): нет — весь ряд NaN, признак честн…
- L221 `lagged_change(x, k)` — x[t]/x[t−k] − 1; дыра в любом конце — NaN, а не склейка.
- L230 `clock_features(s, like)` — Час суток и день недели из начала часа — сезонность.
- L249 `leader_features(s, close)` — Ход BTC и своего сектора за 4 часа — запаздывание за лидером.
- L288 `dist_round(close)` — Близость к круглому числу в долях шага круглой сетки, 0…0.5.
- L303 `feature_pack(s)` — Все признаки спеки 08 §3 разом из словаря матриц сводки.
- L389 `target_pack(s, r, elig, beta, horizons=None)` — Цели: остаток к волне + путь, по каждому горизонту.

## research/s8_loop/books.py · 391 строк

Реестр книг: ОДНО место, где записано, какие книги существуют.

- L55 `ARCHIVED_1228 = '2026-12-28'` — Архив 2026-12-28 (решение владельца: «всё, что без потенциала, остановим и перенесём в архив»). Разбор всех с…
- L58 `CANDIDATES_REMOVED = ARCHIVED_1228` — Книги кандидатов фабрики сняты тем же решением: фабрика остановлена (`research/factory/out/STOP`), её живые к…
- L62 `REGISTRY = ({'key': 'h4', 'dir': 'model', 'label':…` — Порядок записей = порядок кнопок на странице. Менять его — менять показ, поэтому он объявлен здесь, а не соби…
- L155 `REMOVED_HORIZONS = (1,)` — Горизонты турнира темпов, снятые решением владельца. Держим ЧИСЛАМИ, а не ключами: цикл заводит книги обходом…
- L160 `CANON_ARM = 'gbm'` — Каноническая рука согласной книги. Её руки тождественны по построению, и показ сводится к одной; та же рука к…
- L163 `all_keys(books=None)`
- L167 `by_key(key, books=None)`
- L174 `dirs(books=None)` — Ключ → каталог. Карта существует затем, чтобы каталог НЕ выводился соглашением `model_<ключ>`: у четырёх книг…
- L181 `removed(key, books=None)` — День снятия книги ядра или None. Неизвестный ключ — ошибка, а не «снята»: опечатка в ключе молча закрыла бы в…
- L190 `traded(books=None, with_removed=False)` — Книги, держащие деньги, в порядке реестра. Снятые не входят: лига, суммы корня и дневной тормоз считают тольк…
- L198 `echo_keys(books=None)`
- L202 `agree_keys(books=None)`
- L216 `menu(books=None)` — Кнопки страницы: ключ и подпись, в объявленном порядке.
- L222 `labels(books=None)` — Подписи ВСЕХ книг с кнопкой, снятые включая: ключ и подпись.
- L233 `archived(books=None)` — Снятые книги с кнопкой: ключ → день снятия.
- L246 `MAIN_DIR = 'model'` — Каталог книги строится циклом как `MODEL_DIR + суффикс`, а не как «out/<каталог>»: в демо- и песочном прогоне…
- L249 `suffix(key, books=None)`
- L259 `family(name, books=None)`
- L280 `EXTRAS_FILE = 'books_extra.json'` — --- Книги фабрики --------------------------------------------------- Реестр выше — ЯДРО: книги, заведённые р…
- L282 `FAMILIES = ('timer', 'sigma', 'basket', 'agree', '…`
- L287 `_SAFE = set('abcdefghijklmnopqrstuvwxyz01234567…` — Ключ уезжает в адрес страницы, каталог — в путь на диске. Файл пишет автомат, поэтому оба проверяются набором…
- L290 `_safe_name(s)`
- L294 `_extras_path(path=None)`
- L302 `extras(path=None)` — Книги фабрики с диска: (список, причина отказа или None).
- L383 `load(path=None)` — Все книги: ядро плюс кандидаты фабрики, и причина отказа.

## research/s8_loop/buy_repeat_cap.py · 354 строк

Предел убытка у шорта по повтору покупки: ликвидация изолированной маржи 1× (владелец 29.12).

- L40 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L41 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L51 `OUT = os.path.join(HERE, 'out')`
- L52 `TICKET = HR.TICKET`
- L56 `LIQ_UP = 0.95`
- L57 `STOPS = (0.3, 0.5)`
- L58 `COST_SHARE = 0.95`
- L59 `BLOCK_DAYS = 2`
- L60 `MEM_LIMIT_MB = 2500`
- L64 `log(msg)`
- L68 `walk(t, M, horizon=MAIN_H, liq=None, stop_close=None, open_ok=F…` — → (нетто б.п. без funding, момент выхода, причина) по часовому пути шорта; None — не измерено.
- L116 `table(trades, M, fund_of, now=None, **kw)` — → (таблица варианта, причины выхода). У сработавшего предела funding внутри −100 %.
- L136 `blocks(exit_ts, usd, block_days=BLOCK_DAYS)`
- L144 `cell(tab, sel, block_days=BLOCK_DAYS)` — Деньги выборки на равном билете: Σ, на сделку, блоки, худшее.
- L163 `effect(base, var, whys, sel)` — Что предел сделал со сработавшими сделками: по именам, в пользу и во вред.
- L181 `verdict(k1_rows, base_open, liq_open)` — К1 по половинам вне события, К2 на всём окне с открытыми — из чисел.
- L196 `run(closed, side_all, M, X, fund_of, series_of, say=log, now=No…`
- L237 `_p(x, nd=2)`
- L241 `_u(x)`
- L245 `_z(x)`
- L249 `SAID = {'K1_cost': f'К1 вне события предел ост…`
- L251 `HEAD = ['| вариант | сделок | на сделку | Σ | …`
- L255 `_row(lab, c)`
- L262 `report(res, meta)`
- L303 `main()`

## research/s8_loop/buy_repeat_rule.py · 75 строк

Правило книги `h48b`: шорт монеты, которую модель слишком долго зовёт покупать.

- L23 `MIN = 12`
- L24 `WINDOW_H = 24`
- L25 `SOURCE_SIDE = 'long'`
- L26 `SIDE = 'short'`
- L27 `HOLD_H = 48`
- L28 `SOURCE_KEY = 'h24'`
- L35 `LOSS_CAP_UP = 0.95` — Предел убытка ноги (решение владельца 29.12, после MAGMA: восемь шортов по монете, выросшей в 7.5 раза за дво…
- L40 `index(picks)` — {имя: [начала часов по возрастанию]} — сигналы источника на ПОКУПКУ.
- L45 `count_at(idx, sym, hour)` — Сколько раз имя стояло в лонгах листа за окно СТРОГО до часа.
- L50 `passes(n)`
- L54 `flip_leg(leg)` — Нога источника на покупку — как нога ШОРТА этой книги.

## research/s8_loop/cap_wick_check.py · 299 строк

Сработавший предел убытка против цены маркировки биржи: фитиль ряда или ликвидация (29.12).

- L30 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L31 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L42 `OUT = os.path.join(HERE, 'out')`
- L44 `TICKET = HR.TICKET`
- L45 `LIQ_UP = CAP.LIQ_UP`
- L46 `REP_MIN = 12`
- L47 `ALIGN_MAX = 0.01`
- L48 `PAUSE_S = 0.12`
- L49 `MEM_LIMIT_MB = 2500`
- L50 `URLS = {'mark': 'https://api.bybit.com/v5/mark…`
- L52 `SAMPLES = (('h24r', 'repeat: шорт, повтор ≥ 12, 2…`
- L55 `log(msg)`
- L59 `fetch(kind, sym, k0, k1)` — {номер часа: (максимум, закрытие)} свечей Bybit за часы k0…k1; отказ или пусто — {}.
- L76 `hit_hour(bars, p0, h0, last, liq=LIQ_UP)` — Первый час срока, где ряд дошёл до предела: в час входа судится закрытие. → час | None; нет свечей — "нет".
- L91 `judge(trig, M, get=fetch, pause=PAUSE_S)` — trig: [(сделка, срок ч, база $, час срабатывания по сводке)] → строки и расхождения закрытий.
- L131 `tally(rows, base_all_usd)` — Счёт выборки: подтверждено маркировкой, не подтверждено, не измерено; деньги трёх прочтений.
- L149 `sample(trades, feats, M, fund_of, horizon, now)` — → (сработавшие [(сделка, срок, база $, час)], Σ базы выборки $, сделок выборки).
- L162 `_u(x)`
- L166 `_pc(x)`
- L170 `words(t, align_ok)` — Вывод словами — из чисел.
- L186 `report(res, meta)`
- L230 `main()`

## research/s8_loop/cycle_health.py · 324 строк

Бюджет часового цикла: укладывается ли он в час и куда уходит время.

- L41 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L42 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L43 `OUT = os.path.join(HERE, 'out')`
- L44 `HOUR = 3600.0`
- L47 `DAYS_SHOWN = 14` — В таблицу идут последние сутки: вся история — это сотни строк, и отчёт, который не читается, ничем не лучше о…
- L50 `log_(m)`
- L54 `median(vals)` — Медиана, а не «средний по счёту элемент».
- L68 `pct(vals, q)`
- L76 `spearman(xs, ys)` — Ранговая связь — своя, потому что модуль обязан быть stdlib.
- L114 `read_log(path)`
- L131 `day_of(row)` — Сутки строки — по ЧАСУ СЕЧЕНИЯ (`hour`, вида ГГГГ-ММ-ДД-ЧЧ).
- L154 `by_day(rows)`
- L163 `summarize(rows, man)`
- L203 `verdict(s)` — Вердиктовая фраза выводится ИЗ ЧИСЕЛ, а не стоит рядом с ними.
- L228 `fmt(v, spec='.1f', dash='—')`
- L232 `write_report(path, s, meta)`
- L277 `publish(msg)`
- L282 `main(argv=None)`

## research/s8_loop/diag_books.py · 68 строк

Диагностика шага книг: каталоги model_h24*, хвост журнала цикла.

- L12 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L13 `OUT = os.path.join(HERE, 'out')`
- L16 `main()`

## research/s8_loop/edge_review.py · 416 строк

Разбор «есть ли эдж» по книгам S8 (28.12, владелец) — только чтение.

- L27 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L28 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L35 `OUT = os.path.join(HERE, 'out')`
- L36 `DAY = 86400.0`
- L37 `SEL_BOOKS = ('h24', 'z', 'h4', 'sit', 'sit_lo', 'h2…`
- L40 `day_of(ts)`
- L44 `exit_ts(t)`
- L48 `stats(tr, wave_of=None)`
- L121 `class Universe` — Закрытия часа по ВСЕМ именам со сводками — контроль отбора (28.12).
  - L130 `Universe.__init__(self, root, log=print)`
  - L171 `Universe.hour(self, ts)`
  - L174 `Universe.move(self, sym, h0, h1)`
  - L181 `Universe.all_moves(self, h0, h1)`
- L195 `selection(tr, uni, seeds=200)` — Отбор стороны: Σ (свой ход − средний ход всех имён) со знаком стороны, б.п. на сделку, t по дням; жребий — сл…
- L249 `no_outcome(tr, uni)` — «Без исхода» по стороне: сколько, у скольких ход виден по часовым закрытиям, и какой он — пропуск обязан быть…
- L275 `capacity(tr, sizes=(25.0, 250.0, 1000.0, 3000.0, 10000.0))` — Нетто той же сделки при другом размере — по ЗАПИСАННЫМ лесенкам входа и выхода (`trades.exec_cost`); «не влез…
- L297 `tails(tr)`
- L308 `side_of(tr)`
- L313 `main()`

## research/s8_loop/families.py · 525 строк

Семейства признаков — вид СИТУАЦИИ словами трейдера, и объяснение каждого простыми словами на двух языках.

- L26 `FAMILY_EXACT = {'imb_best': 'book', 'spread_rel': 'boo…`
- L44 `FAMILY_PREFIX = (('imb_', 'book'), ('depth_b', 'book'),…`
- L51 `family(name)` — Семейство признака; незнакомое имя — «other», и тест на живом списке признаков обязан держать «other» пустым.
- L70 `GLOSSARY = (('absorption', {'title': 'Absorption —…` — Порядок — как читает трейдер: сперва то, что видно в стакане и ленте, потом производные рынка, потом контекст…
- L519 `GLOSSARY_BY_KEY = dict(GLOSSARY)`
- L525 `BILINGUAL = ('title', 'plain', 'reads')` — Поля, которые обязаны быть на обоих языках. Список объявлен здесь и проверяется тестом: приписать семейство и…

## research/s8_loop/h24_long_lab.py · 701 строк

Лонги книг моделей: перебор вариантов (владелец 29.12) — только чтение.

- L45 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L46 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L53 `OUT = os.path.join(HERE, 'out')`
- L57 `SPLIT = LAB.SPLIT` — --- объявлено до прогона ---------------------------------------------------
- L58 `SEEDS = 1000`
- L59 `MIN_N_SEARCH = 300`
- L60 `CHECK_MIN_N = 150`
- L61 `T_MIN = 2.0`
- L62 `NULL_MAX = 0.05`
- L63 `RANK_CORR_MIN = 0.3`
- L64 `BOTH_MIN_N = 150`
- L65 `HORIZONS = (4, 8, 12, 24, 48)`
- L66 `TAKES = (0.05, 0.1, 0.2)`
- L67 `STOPS_CLOSE = (0.1, 0.2, 0.3)`
- L68 `CAPS = (1, 2, 3, 6, 12)`
- L69 `HEDGE_BETAS = (0.4, 1.0)`
- L70 `COMBO_REPEATS = (3, 6, 12)`
- L71 `CROSS_MIN_NAMES = 50`
- L72 `MEM_LIMIT_MB = 2500`
- L73 `FIELDS = LAB.FIELDS + ('liq_long',)`
- L77 `SOURCES = [('L24', 'model_h24', 'long', False, 'л…` — (ключ, каталог книги, сторона записи, обратная?, подпись)
- L89 `LEVEL_BOOKS = ('LSIT', 'LSLO')` — Ситуационные книги входят и выходят по уровням ВНУТРИ часа: ход имени между закрытиями часов сделку не описыв…
- L90 `NOT_COMPARABLE = 'не сопоставимо'`
- L93 `FILTERS = [('fr_le0', 'funding', 'funding за час …` — фильтры: (ключ, группа, подпись, признак, условие) — зеркало сетки шортов
- L146 `COMBO_PLACES = [('top20', 'топ-20', lambda v: v <= 20)…`
- L150 `KEEP = ('sym', 'side', 'arm', 'state', 'opened…`
- L154 `log(msg)`
- L161 `features(trades, side_all, M, X, series_of, crowd_of=None)` — Признаки входа, известные в час сигнала. Общая часть — та же функция, что у сетки шортов; сверху повтор по ВС…
- L188 `long_exit(t, M, horizon=24, take=None, stop_close=None)` — → (нетто б.п. лонга без funding, момент выхода) по часовому пути; None — не измерено.
- L227 `as_long(t)` — Шорт книги как лонг: вход по живой цене решения плюс проскальзывание против.
- L236 `long_fund(fund_of, t, e)` — Funding лонга, б.п.: знак обратен шорту; None — ряд не покрывает.
- L244 `table_recorded(trades, fund_of)`
- L250 `table_path(trades, M, fund_of, **kw)`
- L259 `per_mask(tab, period)`
- L267 `stats(tab, period)` — Статистика сетки шортов плюс имена и Σ без трёх лучших имён.
- L282 `class Pool` — Наборы «имя × сутки входа» источника в периоде — нуль отбора сделок.
  - L288 `Pool.__init__(self, tab, period)`
  - L301 `Pool.share(self, n, obs, rng)` — Доля случайных наборов того же размера с доходом на сделку не хуже; None — не судится.
- L314 `cross_excess(tab, M, X)` — Ход имени за срок сделки против всех крипто-монет записи за те же часы.
- L342 `excess_stats(tab, own, mean, med, period)`
- L362 `variant(src, kind, key, label, group, tab, pools=None, rng=None…`
- L374 `is_selected(v)`
- L383 `check_of(v, k)`
- L394 `load_side(book_dir, side)` — → (закрытые сделки стороны, все ноги стороны) либо (None, причина).
- L409 `run(sources, M, X, fund_of, series_of, crowd_of=None, say=log)` — sources: {ключ: (закрытые, все ноги стороны, обратная?, подпись)}.
- L511 `_p(x, nd=2)`
- L515 `_u(x)`
- L519 `_z(x)`
- L523 `HEAD = ['| вариант | поиск: сделок | на сделку…`
- L527 `_row(v, with_src=False)`
- L535 `SAID = {'n': f'сделок ≥ {CHECK_MIN_N}', 'sum_p…`
- L539 `report(res, meta)`
- L626 `main()`

## research/s8_loop/h24_short_lab.py · 712 строк

Перебор вариантов использования шортов `h24` (владелец 28.12) — только чтение.

- L26 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L27 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L32 `OUT = os.path.join(HERE, 'out')`
- L34 `TICKET = HR.TICKET`
- L37 `SPLIT = calendar.timegm((2026, 11, 1, 0, 0, 0))` — --- объявлено до прогона ---------------------------------------------------
- L38 `SEEDS = 200`
- L39 `MIN_N_SEARCH = 500`
- L40 `NULL_MAX = 0.05`
- L41 `MAX_GROUPS = 3`
- L42 `CHECK_MIN_N = 200`
- L43 `T_MIN = 2.0`
- L44 `RANK_CORR_MIN = 0.3`
- L45 `THRU = 0.002`
- L46 `STRESS_BP = HR.STRESS_EXIT_BP`
- L47 `SLIP_OUT_DEFAULT = 7.0`
- L48 `HEDGE_COST_BP = 11.0`
- L49 `HORIZONS = (4, 8, 12, 24, 48)`
- L50 `TAKES = (0.05, 0.1, 0.2)`
- L51 `STOPS_CLOSE = (0.3, 0.5)`
- L52 `CAPS = (1, 2, 3, 6, 12)`
- L53 `PROXY = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPU…`
- L57 `FIELDS = ('mid_close', 'mid_high', 'mid_low', 'f…`
- L60 `FILTERS = [('fr_ge0', 'funding', 'funding за час …` — фильтры: (ключ, группа, подпись, признак, условие)
- L103 `PORTRAIT = [('fr_h', 'funding за час', [(-9, -0.00…`
- L116 `log(msg)`
- L123 `class Mats` — Часовые сводки по именам: матрица имён × часов на каждое поле.
  - L126 `Mats.__init__(self, root, names, now=None, say=log, fields=None)`
  - L170 `Mats.v(self, fld, sym, k)`
  - L177 `Mats.window(self, fld, sym, k0, k1)` — Значения поля за часы [k0, k1]; пустой массив — имени нет.
  - L184 `Mats.market(self, k0, k1)` — Средний ход прокси-имён от закрытия часа k0 к закрытию k1; < 5 имён — None.
- L194 `fund_interval_h(series, a)` — Шаг начислений на момент входа, ч; None — ряда нет или шаг странный.
- L206 `features(trades, M, series_of, crowd_of=None)` — Признаки, известные в момент решения: час сигнала s — последний закрытый.
- L259 `path_exit(t, M, horizon=24, take=None, stop_close=None, short=T…` — → (нетто б.п. без funding, момент выхода) по часовому пути; None — не измерено.
- L295 `class Table` — Строки варианта: сделка j → (нетто б.п., funding б.п., вход, выход); mask — кто в варианте.
  - L298 `Table.__init__(self, trades, net, fund, t_exit, mask=None)`
  - L309 `Table.with_mask(self, mask)`
- L316 `cap_mask(tab, k)` — Не больше k открытых позиций на имя: решение знает только уже открытое.
- L331 `period_of(T)`
- L335 `stats(tab, period)`
- L363 `null_share(base, mask, period, rng)` — Доля случайных выборок того же размера из того же периода с доходом на сделку не хуже.
- L377 `spearman(x, y)`
- L387 `filter_mask(feats, name, cond)`
- L399 `run(shorts, longs, M, fund_of, feats, say=log)`
- L570 `_p(x, nd=2)`
- L574 `_u(x)`
- L578 `_row(label, s)`
- L585 `HEAD = ['| вариант | сделок | на сделку | Σ $ …`
- L589 `report(res, meta)`
- L648 `main()`

## research/s8_loop/h24_short_real.py · 482 строк

Шорты `h24` с funding и защитой от сквиза (решение владельца 28.12).

- L29 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L30 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L34 `OUT = os.path.join(HERE, 'out')`
- L35 `SUMMARY_DIR = os.path.join(OUT, 'summary')`
- L36 `BOOK_DIR = 'model_h24'`
- L37 `BASE = 1785542400`
- L38 `HOUR = 3600.0`
- L41 `STOPS = (0.15, 0.3, 0.5)` — --- объявлено до прогона ---------------------------------------------------
- L42 `MAIN_STOP = 0.3`
- L43 `SOFT_ADD = 0.01`
- L44 `STRESS_EXIT_BP = 30.0`
- L45 `TICKET = 100.0`
- L46 `PAUSE_H = 24`
- L47 `MIN_FUND_COVER = 0.8`
- L48 `T_MIN = 2.0`
- L49 `MONTHS_POS_MIN = 4`
- L50 `FLAT_ROUND_BP = 11.0`
- L51 `IDENTITY_STOP = 100.0`
- L54 `log(msg)`
- L58 `day_of(ts)`
- L62 `hour_ix(ts)`
- L66 `class Paths` — Закрытие и максимум часа по именам: матрицы имён × часов (float32).
  - L69 `Paths.__init__(self, root=SUMMARY_DIR, names=None, now=None, say=log)`
- L110 `entry_px(t)`
- L118 `t_in_of(t)`
- L122 `t_out_of(t)`
- L126 `stop_walk(paths, t, stop)` — → (час срабатывания | None, худшая цена, мягкая цена, дыр в пути).
- L152 `stopped_net_bp(t, stop_px)`
- L159 `funding_bp(series, a, b)` — Вклад funding в шорт за [a, b), б.п. размера; None — ряд не покрывает.
- L171 `variant(trades, paths, fund_of, stop=None, bound='worst', pause…` — Строки варианта: (день выхода, нетто б.п. без funding, funding б.п. | None, вход, выход, сработал ли стоп, им…
- L209 `tstat(v)`
- L215 `summarize(v, with_funding=True)`
- L282 `judge(main, base)` — Вердикт из чисел по объявленным критериям.
- L299 `run(trades, paths, funding, to_asset, say=log)`
- L332 `_u(x)`
- L336 `report(res, meta)`
- L407 `load_trades()`
- L414 `main()`

## research/s8_loop/h24_short_repeat.py · 247 строк

Убивающая проверка признака «повтор входа ≥ 12 за 24 ч» у шортов `h24` — только чтение.

- L19 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L20 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L26 `OUT = os.path.join(HERE, 'out')`
- L30 `REP_MIN = 12` — --- объявлено до прогона ---------------------------------------------------
- L31 `OWN_MIN = 6`
- L32 `WINDOW_H = 24`
- L33 `EPISODE_GAP_H = 24`
- L34 `MIN_NAMES = 20`
- L35 `T_EPISODE_MIN = 2.0`
- L36 `THRESHOLDS = (6, 12, 18, 24, 36)`
- L39 `log(msg)`
- L43 `count_before(times, T)` — Сколько входов в [T − 24 ч, T): строго РАНЬШЕ момента.
- L48 `enrich(closed, all_shorts)` — Каждой закрытой сделке: rep (по закрытым), rep_all (по всем шортам листа), rep_own (своя рука), эпизод.
- L76 `tstat(v)`
- L83 `stats(rows)` — rows: [(sym, episode, T, a, exit, tot_bp)] → сводка в долларах на билет.
- L120 `split(rows, period)`
- L128 `run(closed, all_shorts, fund_of)`
- L166 `_u(x)`
- L170 `_line(label, s)`
- L178 `HEAD = ['| выборка | сделок | на сделку | Σ $ …`
- L180 `KILL_SAID = {'K1_names': f'К1: имён в половине < {M…`
- L185 `report(res, meta)`
- L209 `main()`

## research/s8_loop/h24r_judge.py · 296 строк

Суд книги по повтору `h24r` и сверка её правила числом — только чтение.

- L17 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L18 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L28 `OUT = os.path.join(HERE, 'out')`
- L31 `COURT_DAYS = 30` — --- объявлено до заведения книги -------------------------------------------
- L32 `EXTEND_DAYS = 30`
- L33 `MIN_TRADES = 300`
- L34 `T_MIN = 2.0`
- L37 `log(msg)`
- L41 `read_jsonl(path)`
- L55 `rule_check(src_picks, own_picks, since_ts)` — Правило числом: взятые ноги проходят порог; прошедшие ноги источника не потеряны.
- L86 `guard_check(own_picks, own_trades)` — Дальний жёсткий уровень числом: каждая нога его несёт, ни одна сделка не хуже −300 %.
- L97 `guard_bad(g)`
- L101 `guard_line(g)`
- L106 `history_agreement(src_picks, src_trades)` — Совпадает ли правило по выборам с признаком замера (счёт по сделкам листа) на истории источника.
- L124 `BACKFILL_MARK = 'backfill.json'`
- L127 `backfill_words(own_dir, man, n_back)` — Строка отчёта о переносе истории — по отметке переноса, а не по манифесту.
- L149 `rows_of(trades, fund_of, since_ts, before_ts=None)` — Закрытые шорты со входом в [since_ts, before_ts): запись вперёд либо пересчёт до заведения.
- L166 `judge(own, base, days, min_trades=MIN_TRADES, base_name='шортов…` — → (вердикт словами, критерии). Вердикт выводится из чисел.
- L194 `_u(x)`
- L198 `_line(label, s)`
- L205 `report(res)`
- L230 `main()`

## research/s8_loop/h24rt_judge.py · 195 строк

Суд книги по обороту `h24rt` и сверка её правила числом — только чтение.

- L22 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L23 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L31 `OUT = os.path.join(HERE, 'out')`
- L32 `BOOK = 'h24rt'`
- L35 `MIN_TRADES = 150` — --- объявлено до заведения книги (журнал 29.12) ----------------------------
- L36 `BASE_NAME = 'книги по повтору'`
- L41 `rule_check(src_picks, own_picks, since_ts, rank_of)` — Правило числом: взятые ноги стоят в топе и есть в источнике; прошедшие ноги источника не потеряны.
- L88 `report(res)`
- L115 `money_of(mdir)`
- L127 `main()`

## research/s8_loop/h48b_cap_legs.py · 257 строк

Сверка книги `h48b` с пределом убытка против её же записи БЕЗ предела.

- L26 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L27 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L35 `OUT = os.path.join(HERE, 'out')`
- L36 `BOOK = 'h48b'`
- L37 `OLD_SUFFIX = '.rules-v1'`
- L38 `EXPECT_COST = 440.0`
- L39 `TOP = 12`
- L42 `key_of(t)`
- L46 `usd_of(t, fund_of)` — Деньги закрытой ноги мерой суда; None — нога не закрыта.
- L55 `split(new, old, fund_of)` — → разбор разницы по ногам; чистая функция, проверяется тестом.
- L87 `in_measure(new, src)` — Ноги, закрытые пределом: была ли та же нога в выборке замера `buy_repeat_cap.py`.
- L122 `top_rise(close, high, h1, hold, px)` — Наибольший рост от входа за срок: в часе входа `h1` — закрытие, дальше максимум часа. None — пути нет.
- L137 `by_sym(rows)`
- L147 `main()`

## research/s8_loop/h48b_judge.py · 273 строк

Суд книги по повтору покупки `h48b` и сверка её правила числом — только чтение.

- L27 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L28 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L38 `OUT = os.path.join(HERE, 'out')`
- L39 `BOOK = 'h48b'`
- L42 `COURT_DAYS = J.COURT_DAYS` — --- объявлено до заведения книги (журнал 29.12) ----------------------------
- L43 `EXTEND_DAYS = J.EXTEND_DAYS`
- L44 `MIN_TRADES = 300`
- L45 `T_MIN = J.T_MIN`
- L46 `BLOCK_DAYS = BRR.HOLD_H // 24`
- L47 `BASE_NAME = 'шорта средней монеты'`
- L48 `MEM_LIMIT_MB = 2500`
- L49 `BACKFILL_MARK = J.BACKFILL_MARK`
- L54 `block_t(exit_ts, usd, days=BLOCK_DAYS)` — t по суммам блоков длиной в срок сделки → (t | None, число блоков).
- L64 `stats(rows)` — Сводка суда: `h24_short_repeat.stats` плюс t по блокам срока.
- L72 `verdict(own, base, days)` — → (вердикт словами, критерии): общая функция судов со своей мерой значимости и базой.
- L78 `rule_check(src_picks, own_picks, since_ts, trades)` — Правило числом: ноги — шорты имён с повтором покупки ≥ порога, срок 48 ч, прошедшие ноги не потеряны.
- L130 `market_base(trades, since_ts, fund_of, say=log)` — Шорт средней крипто-монеты записи за часы жизни сделок записи вперёд → {n, per_trade_pct}.
- L161 `_u(x)`
- L165 `_line(label, s)`
- L175 `report(res)`
- L205 `main()`

## research/s8_loop/long_repeat_h48.py · 250 строк

Шорт по повторяющимся сигналам на покупку: срок 48 ч против 24 ч (владелец 29.12).

- L36 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L37 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L46 `OUT = os.path.join(HERE, 'out')`
- L47 `TICKET = HR.TICKET`
- L50 `HORIZONS = (24, 36, 48, 72, 96)`
- L51 `NULL_MAX = 0.05`
- L52 `T_MIN = 2.0`
- L53 `MEM_LIMIT_MB = 2500`
- L56 `log(msg)`
- L60 `block_t(exit_ts, usd, days)` — t по блокам длиной в срок сделки: суммы блоков, а не перекрывающихся дней.
- L70 `cell(tab, mask, period, pool, rng, horizon, sx, mk)` — Статистика выборки на сроке: деньги, сверх рынка, нуль, блоки.
- L90 `run(closed, side_all, M, X, fund_of, series_of, say=log)`
- L144 `_p(x, nd=2)`
- L148 `_u(x)`
- L152 `_z(x)`
- L156 `SAID = {'K1_excess': 'К1 сверх рынка > 0 в обе…`
- L159 `HEAD = ['| срок | сделок | на сделку | на сутк…`
- L163 `_row(h, r)`
- L173 `report(res, meta)`
- L199 `main()`

## research/s8_loop/long_repeat_short.py · 243 строк

Шорт по повторяющимся сигналам `h24` на ПОКУПКУ: статистика наблюдения (владелец 29.12).

- L30 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L31 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L39 `OUT = os.path.join(HERE, 'out')`
- L40 `TICKET = HR.TICKET`
- L41 `MAIN = 12`
- L42 `THRESHOLDS = (0, 1, 3, 6, 12, 18, 24)`
- L43 `BUCKETS = [(0, 1, 'первый сигнал'), (1, 3, 'повто…`
- L45 `PLACES = [('топ-20', lambda v: v <= 20), ('21–50…`
- L47 `HORIZONS = (4, 8, 12, 24, 48)`
- L48 `MEM_LIMIT_MB = 2500`
- L51 `log(msg)`
- L55 `as_short(t)` — Лонг книги как шорт: вход по живой цене решения минус проскальзывание против.
- L63 `table(trades, M, fund_of, horizon=24)`
- L76 `months(tab, mask)`
- L86 `top_names(tab, mask, k=8)`
- L96 `run(closed, side_all, M, X, fund_of, series_of, say=log)`
- L137 `_p(x, nd=2)`
- L141 `_u(x)`
- L145 `_z(x)`
- L149 `HEAD = ['| выборка | сделок | имён | на сделку…`
- L153 `_row(v)`
- L163 `report(res, meta)`
- L191 `main()`

## research/s8_loop/long_shot_lab.py · 790 строк

Лонги по всему рынку: связки «корзина × триггер × выход» (владелец 30.12) — только чтение.

- L36 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L37 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L45 `OUT = os.path.join(HERE, 'out')`
- L49 `SPLIT = LAB.SPLIT` — --- объявлено до прогона (журнал 30.12) -------------------------------------
- L50 `LISTED_H = 168`
- L51 `MIN_TURN = 250000.0`
- L52 `FRESH_H = 24`
- L53 `FEE_BP = HR.FLAT_ROUND_BP`
- L54 `SLIP_BP = LAB.SLIP_OUT_DEFAULT`
- L55 `STRESS_BP = LAB.STRESS_BP`
- L56 `THRU = LAB.THRU`
- L58 `T_MIN = 2.0`
- L59 `NULL_MAX = 0.05`
- L61 `CROSS_MIN = 20`
- L63 `SHOT_H = 72`
- L64 `SHOTS = (0.3, 0.5, 1.0)`
- L65 `SHOT_RATIO = 1.5`
- L66 `WORDS_TOP = 6`
- L67 `MEM_LIMIT_MB = 2500`
- L68 `FIELDS = ('mid_close', 'mid_high', 'mid_low', 'b…`
- L70 `BIG = 10 ** 9`
- L71 `BUCKETS = [('ALL', 'все допущенные', 1, BIG), ('B…`
- L76 `SIZE_MIN_TURN = 25000.0`
- L77 `SIZE_BUCKETS = [('ALL', 'все допущенные', 1, BIG), ('S…`
- L80 `SCHEMES = {'turn': {'buckets': BUCKETS, 'low': LO…`
- L87 `EXITS = [{'key': 'X24', 'label': 'срок 24 ч', '…`
- L92 `PREMISE_EXIT = 'X72'`
- L93 `TRIGGERS = [('ANY', 'любой допущенный час'), ('BRK…`
- L101 `BASELINE = 'ANY'`
- L105 `log(msg)`
- L111 `walk(close, high, term, stop=None, trail=None, take=None)` — Исход лонга для КАЖДОЙ клетки (имя, час сигнала) → (ход долей, часов до выхода, чем кончилось).
- L177 `take_at(mat, off)` — Значение матрицы в час выхода клетки: `mat[i, k + off[i, k]]`.
- L184 `fund_mats(M, series_of)` — Начисления funding по часам → (накопленная сумма ставок, первый и последний час ряда по имени).
- L207 `long_funding_bp(C, lo, hi, off)` — Funding лонга за срок клетки, б.п.: начисления часов k+1…k+off; NaN — ряд не покрывает.
- L221 `net_bp(gross, off, kind, slip, fund)` — Нетто лонга, б.п.: ход − комиссия − проскальзывание входа и выхода − стресс стопа + funding.
- L233 `lag(a, n)` — Матрица, сдвинутая на `n` часов назад: `out[:, k] = a[:, k − n]`.
- L243 `roll_prev(a, spans, fn)` — Экстремум за прошлые `N` часов (k−N…k−1) для каждого N из `spans`; меньше N/2 значений — NaN.
- L257 `roll_next_max(a, n)` — Наибольшее значение за следующие `n` часов (k+1…k+n); меньше n/2 значений — NaN.
- L269 `rank_of(val, crypto)` — Место имени в часе по величине `val[:, k]` среди крипто: 1 + число крипто-имён со значением больше; NaN — не…
- L283 `rank_matrix(t24, crypto)` — Место по обороту за окно СТРОГО до часа сигнала (`TRN.rank_before`) — матрицей; NaN — не измерено.
- L288 `size_of(t24, days=SIZE_DAYS, min_days=SIZE_MIN_DAYS, chunk=64)` — Привычный размер монеты: медиана оборота 24 ч по `days` суточным отсчётам строго до часа (k−1, k−25, …).
- L306 `fresh(raw, span=FRESH_H)` — Свежий триггер: по имени его не было `span` часов до этого часа.
- L314 `class Feat` — Всё, что известно по закрытию часа сигнала, и кто допущен.
  - L317 `Feat.__init__(self, M, crypto, C, scheme='turn')`
- L358 `triggers(F)` — Сырые триггеры (до свежести и допуска): имя → булева матрица. NaN в признаке — триггера нет.
- L381 `t_days(day, usd)` — t среднего дневной суммы по дням с выходами; меньше 5 дней — None.
- L392 `cell_stats(I, K, net, off, mu, n_h)` — Числа связки на наборе клеток: по периодам `search`, `check`, `all`.
- L431 `cross_mean(net, bm)` — Среднее нетто корзины по часу сигнала; меньше `CROSS_MIN` имён — NaN.
- L440 `is_selected(c)`
- L446 `null_share(I, K, net, bm, seeds, rng)` — Доля случайных наборов не хуже: те же корзина, дни входа и число входов в день; период — проверка.
- L471 `check_of(c, k_sel)`
- L481 `spearman(a, b)`
- L490 `noise_of(cells)` — Отличим ли перебор от шума: связь поиска с проверкой по ячейкам (ANY не в счёт).
- L509 `shoots_more(lo, hi)` — П1: доля часов перед выстрелом у нижней корзины больше, чем у верхней, не меньше чем в `SHOT_RATIO` раз — в О…
- L515 `premise(F, masks, cells, scheme='turn')` — Посылка владельца: стреляют ли низколиквидные чаще и зарабатывает ли на них лонг сам по себе.
- L547 `run(M, crypto, series_of, say=log, seed=20261230, scheme='turn')`
- L600 `_p(x, nd=2)`
- L604 `_u(x)`
- L608 `_t(x)`
- L612 `_s(x)`
- L616 `SAID = {'n': f'сделок ≥ {CHECK_MIN_N}', 'sum_p…`
- L619 `TNAME = dict(TRIGGERS)`
- L620 `BNAME = {k: lab for sch in SCHEMES.values() for…`
- L621 `XNAME = {e['key']: e['label'] for e in EXITS}`
- L624 `words(res)` — Вывод словами — только из чисел результата.
- L663 `report(res, meta)`
- L728 `main()`

## research/s8_loop/min_order_test.py · 335 строк

Замер правила минимального ордера 5 $ на малом депозите (владелец 29.12).

- L49 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L51 `OUT = os.path.join(HERE, 'out')`
- L61 `BOOKS = ('h24', 'h24r')`
- L62 `DEPOSIT = 100.0`
- L63 `REFERENCE = 1000.0`
- L64 `SIZINGS = ('compound', 'fixed')`
- L65 `SEEDS = 30`
- L66 `VARIANTS = (('skip', 'мельче 5 $ не открывается', …`
- L73 `ALIVE_LAST_DAYS = 3.0`
- L74 `ALIVE_MIN_OPEN = 5.0`
- L75 `DD_SLACK = 0.05`
- L76 `MEM_LIMIT_MB = 1500`
- L79 `log(msg)`
- L83 `mem_mb()`
- L87 `pct(xs, q)`
- L97 `light(trades, balances, deposit, t0, t1)` — Итог одного прогона кассы: деньги, половины окна, жизнь ячейки.
- L135 `run_cell(key, trades, man, hold, deposit, sizing, core, t0, t1,…`
- L149 `alive(r)`
- L154 `band(runs, field='final')`
- L159 `verdict(nat, seeds)` — Вердикт ячейки из П1–П3: (слова, критерии).
- L186 `_p(x, nd=1)`
- L190 `_s(x, nd=0)` — Доля без знака (порог, а не движение).
- L195 `_f(x, nd=1)`
- L199 `report(res)`
- L256 `main()`

## research/s8_loop/negdur_restat.py · 200 строк

Переоценка сделок с отрицательной длительностью — седьмой дефект кассы.

- L32 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L39 `TOL_SEC = 600` — Допуск поиска цены: свеча решения может отсутствовать (дыра записи), берём последнюю не старше десяти минут д…
- L42 `_get(url)`
- L47 `affected(rows)` — Закрытые сделки, чей выход датирован РАНЬШЕ входа.
- L62 `reprice(t, base, key)` — Цена середины на момент решения (review_at) из записи сборщика.
- L90 `main()`

## research/s8_loop/nn.py · 163 строк

Нейросеть на numpy — «AI-рука» турнира моделей (спека 08, объявлена до окна вердикта; испытаний в вердикте ст…

- L22 `LAYERS = (64, 32)`
- L23 `LR = 0.001`
- L24 `EPOCHS = 30`
- L25 `BATCH = 4096`
- L26 `L2 = 1e-05`
- L29 `zpack(xi, miss, mu, sd)` — Вход сети: [(xi − mu) / sd | флаги пропуска] — без лишних копий.
- L51 `class NN`
  - L52 `NN.__init__(self, ws, bs, mu, sd, med, base)`
  - L60 `NN._prep(self, x)`
  - L65 `NN.predict(self, x)`
  - L71 `NN.contrib(self, x)` — Вклад признака: прогноз минус прогноз «будь признак обычным».
- L92 `fit(x, y, seed, epochs=EPOCHS, tau=None)` — `tau` — уровень квантиля; `None` оставляет прежнюю квадратичную потерю бит в бит. Смысл тот же, что у бустинг…

## research/s8_loop/one_name.py · 199 строк

Цена правила «одно имя — одна позиция»: пересчёт по записанным сделкам.

- L43 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L47 `RULES = ('hedge', 'netting', 'one', 'netting_pl…`
- L50 `_end(t)`
- L54 `apply_rule(rows, rule)` — Список сделок под выбранным правилом; исходный не трогается.
- L120 `stats(rows, arm, slots=None, hold_h=TR.HOLD_H)`
- L150 `main()`

## research/s8_loop/probe_report.py · 316 строк

Отчёт о пробном прогоне конвейера — файлом, а не пересказом консоли.

- L39 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L40 `OUT = os.path.join(HERE, 'out')`
- L41 `ARMS = ('gbm', 'nn')`
- L42 `RU_ARM = {'gbm': 'деревья (ML)', 'nn': 'сеть (AI…`
- L52 `jload(path)`
- L60 `jlines(path)`
- L74 `step(ok, name, detail='')` — Строка таблицы шагов. Состояний ТРИ, а не два.
- L88 `write(d, out_path)` — Собрать отчёт по каталогу артефактов. Возвращает путь.
- L299 `main()`

## research/s8_loop/repeat_rule.py · 72 строк

Правило книги `h24r`: шорт берётся, только когда имя уже давно в листе.

- L21 `MIN = 12`
- L22 `WINDOW_H = 24`
- L23 `SIDE = 'short'`
- L24 `SOURCE_KEY = 'h24'`
- L27 `hour_ts(hour)` — Начало часа по ярлыку `ГГГГ-ММ-ДД-ЧЧ`; негодный ярлык — None.
- L35 `index(picks, side=SIDE)` — {имя: [начала часов по возрастанию]} — по одному на (руку, час, имя).
- L55 `count_at(idx, sym, hour, window_h=WINDOW_H)` — Сколько раз имя стояло в листе за `window_h` часов СТРОГО до часа.
- L64 `keep(picks, hour, idx=None)` — {имя: счёт} для имён, проходящих правило в этот час.

## research/s8_loop/sectors.py · 83 строк

Сектора монет для разбора по типам активов (`asset_types.py`).

- L17 `SECTORS = {'major': ('крупные', 'BTC ETH SOL BNB …`
- L64 `LABEL = {k: v[0] for k, v in SECTORS.items()}`
- L65 `ORDER = list(SECTORS)`
- L68 `_index()`
- L78 `BY_COIN = _index()`
- L81 `of(base_coin)` — Сектор монеты либо None — «не размечено».

## research/s8_loop/sheet_supply.py · 256 строк

Подача листа сечения по суткам и по руке: сколько решений вообще есть.

- L38 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L39 `RESEARCH = os.path.dirname(HERE)`
- L40 `ROOT = os.path.dirname(RESEARCH)`
- L46 `OUT = os.path.join(HERE, 'out')`
- L47 `SHEETS = os.path.join(HERE, 'out', 'model_sit', …`
- L48 `EDGE_BP = 33.0`
- L49 `MIN_RR = 2.0`
- L50 `LO_RR = 1.5`
- L51 `ARMS = ('gbm', 'nn')`
- L52 `ARM_TITLE = {'gbm': 'деревья', 'nn': 'сеть'}`
- L55 `_median(xs)`
- L63 `blank()`
- L68 `scan(path=None, log=print, limit=None)` — Журнал листов → сутки × рука × числа подачи.
- L116 `summarize(days)`
- L132 `diagnose(s, tail_days=7, head_days=7)` — Три причины провала подачи, разделённые числом.
- L158 `run(path=None, log=print, limit=None)`
- L168 `_n(x)`
- L172 `report(s)`
- L226 `publish(name)`
- L231 `main(argv=None)`

## research/s8_loop/short_cap_books.py · 288 строк

Цена предела убытка у шортов книг модели `h24`, `h24r`, `h24rt` (владелец 29.12).

- L41 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L42 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L51 `OUT = os.path.join(HERE, 'out')`
- L52 `TICKET = HR.TICKET`
- L55 `HOLD_H = 24` — --- объявлено до прогона ---
- L56 `REP_MIN = 12`
- L57 `TOP_PLACE = 20`
- L58 `LIQ_UP = CAP.LIQ_UP`
- L59 `COST_SHARE = 0.95`
- L60 `BLOCK_DAYS = 1`
- L61 `PEAKS = (0.3, 0.5, 0.95, 2.0)`
- L62 `MEM_LIMIT_MB = 2500`
- L63 `BOOKS = (('h24', '24h model, шорты'), ('h24r', …`
- L66 `log(msg)`
- L70 `as_entry(t)` — Шорт книги с ценой входа: записанное исполнение, иначе живая цена минус проскальзывание против.
- L79 `peak_up(t, M, horizon=HOLD_H)` — Наибольший рост цены против шорта за срок, доля от входа; None — пути нет.
- L103 `verdict(k1_rows, base_open, liq_open, hits)` — К1 по половинам вне монеты события, К2 на всём окне с открытыми — из чисел.
- L119 `one_book(sel, base, bw, liq, lw, opened)` — Таблицы одной выборки: закрытые по половинам, с открытыми, срабатывания, цена страховки.
- L140 `run(side_all, M, X, fund_of, series_of, say=log, now=None)`
- L166 `SAID = {'K1_cost': f'К1 вне монеты события пре…`
- L168 `HEAD = ['| вариант | сделок | на сделку | Σ | …`
- L172 `_row(lab, c)`
- L179 `words(v)` — Вердикт книги словами — из чисел.
- L188 `report(res, meta)`
- L236 `main()`

## research/s8_loop/short_guard_lab.py · 522 строк

Форматы ограничения убытка у шортов книг модели: сетка связок, касса, вердикт (29.12).

- L25 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L26 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L38 `OUT = os.path.join(HERE, 'out')`
- L40 `DEPOSIT = 1000.0`
- L41 `BOOK_CAP = TR.NAME_CAP_SHARE`
- L42 `LVL = CAP.LIQ_UP`
- L43 `REP_MIN = 12`
- L44 `TOP_PLACE = 20`
- L45 `KEEP_SHARE = 0.95`
- L46 `SEEDS = 200`
- L47 `NULL_Q = 0.95`
- L48 `MEM_LIMIT_MB = 2500`
- L49 `HITS = (CAP.WHY_LIQ, CAP.WHY_STOP)`
- L50 `SAMPLES = (('h24r', 'repeat: шорт, повтор ≥ 12, 2…`
- L54 `CAT = 'h48b'`
- L57 `log(msg)`
- L61 `X(m=None, s=None)`
- L65 `P(key, group, label, exits, cap=BOOK_CAP, ban_h=None, skip_up=N…`
- L69 `_m(m)`
- L73 `policies()` — Сетка, объявленная до прогона: книга как есть и 27 связок.
- L98 `bound_pct(p)` — Предел убытка на монету, % счёта: потолок × средний m; нет уровня хоть у одной части — None.
- L106 `companion(p)` — Та же связка без прореживания входов: с ней сравнивается К4.
- L113 `walk_kw(e)`
- L122 `path_ups(t, M, horizon)` — → (первый час, рост цены против шорта по часам срока, доли входа); час входа — закрытие, дальше максимум.
- L141 `prior_up(t, M)` — Рост монеты за 24 ч до часа сигнала; None — не измерено.
- L150 `ban_keep(idx, tab, whys, ban_h)` — Пауза монеты: нога не берётся, если вход попал в ban_h часов ПОСЛЕ события уже взятой ноги.
- L167 `class Sample` — Ноги выборки с путями и таблицами выходов; таблица (m, стоп) считается один раз.
  - L170 `Sample.__init__(self, key, trades, sel, horizon, M, fund_of, now)`
  - L180 `Sample.tab(self, e)`
  - L187 `Sample.prior(self)`
  - L192 `Sample.legs(self, p)` — Ноги связки для кассы: [(j, часть, m, вход, выход, итог б.п., причина)].
- L211 `cash(sample, legs, cap, deposit=DEPOSIT)` — Касса ядра на ногах связки: фиксированный билет, депозит поровну на руки. → сделки с размером и pnl.
- L225 `measure(sample, tr, deposit=DEPOSIT, split=None)` — Числа связки из сделок кассы: доход, половины, худший день, худший момент по открытым, просадка.
- L263 `run_policy(sample, p)`
- L267 `income_pct(sample, legs, cap, deposit=DEPOSIT)` — Только доход кассы, % депозита: для нулей, где прочие числа не нужны.
- L272 `null_cut(sample, p, rng, seeds=SEEDS)` — К4: доход связки с прореживанием против случайного снятия того же числа ног у связки-спутника.
- L291 `verdict(p, row, base, cat_row=None, cat_base=None, null=None)` — К0–К4 из чисел; «не измерено» — критерий не выполнен.
- L313 `monotone(rows)` — Группа A: доля дохода не убывает с ростом m.
- L319 `pick(pols, verds, rows)` — Первая среди прошедших: наименьший предел на монету, затем больший доход первой половины.
- L326 `run(sets, M, fund_of, say=log, now=None, seeds=SEEDS)` — sets: {ключ: (ноги, маска выборки, срок)} → числа всех связок по выборкам и вердикты главных.
- L363 `_f(x, nd=1, unit=' %')`
- L367 `_share(v, b)`
- L371 `_yn(v)`
- L375 `words(v)` — Вывод словами — из критериев.
- L386 `table_main(res, key)`
- L404 `table_side(res, key)`
- L419 `report(res, meta)`
- L462 `main()`

## research/s8_loop/short_guard_rule.py · 35 строк

Дальний жёсткий уровень шортов книг модели (решение владельца 2026-12-29: «давай 285»).

- L14 `M = 3.0`
- L15 `BUFFER = 0.95`
- L16 `CAP_UP = round(BUFFER * M, 4)`
- L17 `LOSS_BP = M * 10000.0`
- L18 `SIDE = 'short'`
- L19 `RULES = {'short_cap_up': CAP_UP, 'short_cap_los…`
- L22 `guard_leg(g)` — Нога шорта с уровнем: копия записи, исходная не трогается.
- L30 `guard_pick(pk)` — Выбор с уровнем у каждого шорта; лонги не трогаются. Пустой выбор — как есть.

## research/s8_loop/side_split.py · 324 строк

Разрез ВСЕХ книг моделей по стороне: где шорты в плюсе и есть ли сигнал, который в плюсе только по шортам.

- L44 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L45 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L50 `OUT = os.path.join(HERE, 'out')`
- L51 `ARMS = ('gbm', 'nn')`
- L52 `N_MIN = 30`
- L55 `jlines(path)`
- L72 `book_hold(mman, default_h=TR.HOLD_H)` — То же правило, что у сборщика (`collect.book_hold`).
- L79 `load_trades(mdir, log=print)` — Сделки книги тем же ядром, что страница; None — книги нет.
- L107 `_day(t)`
- L112 `side_stats(closed, side)` — Статистика одной стороны по закрытым сделкам.
- L152 `judge(short, long_)` — Вердикт стороны из чисел; None — не судится (мало сделок).
- L168 `run(books=None, root=None, log=print)`
- L232 `_u(x)`
- L236 `_b(x)`
- L240 `_pc(x)`
- L244 `report(s)`
- L299 `publish(name)`
- L304 `main(argv=None)`

## research/s8_loop/side_wave.py · 317 строк

Волна окна и сырой исход стороны: что шорты книг сделали бы САМИ ПО СЕБЕ.

- L38 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L39 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L47 `OUT = os.path.join(HERE, 'out')`
- L48 `ROOT_B1 = os.path.join(ROOT, 'research', 'b1_book…`
- L49 `BOOKS = ('h24', 'z', 'h4')`
- L50 `PROXY = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPU…`
- L54 `MIN_PROXY = 5`
- L55 `CLOSE_TOL = 1800`
- L58 `log(msg)`
- L62 `closes_at(bars, bounds)` — Закрытие последнего бара не старше `CLOSE_TOL` до каждой границы.
- L76 `wave_table(bounds, horizons, read=None, proxies=PROXY, log=log)` — {H: волна б.п. по границам} — средний ход прокси-имён за H часов.
- L112 `betas_of(mdir)` — β на час решения из выборов книги: (рука, час, имя, сторона) → β.
- L124 `side_rows(trades, betas, wave, H, arm, side)` — Сырой исход по сделкам стороны; сделка без волны — пропуск со счётом.
- L152 `_stat(rows)`
- L171 `run(root=None, read=None, log=log, books=BOOKS, trades_of=None)`
- L225 `_u(x)`
- L229 `_b(x)`
- L233 `_pc(x)`
- L237 `report(s)`
- L287 `publish(name)`
- L292 `main(argv=None)`

## research/s8_loop/sit_absorb.py · 245 строк

Живые события ситуационной книги → строки выбора и разбора.

- L34 `read_jsonl(path)` — Строки jsonl; битая строка пропускается, нет файла — пусто.
- L50 `book_lock(mdir)` — Замок книги: выборы и разбор пишут два процесса по очереди.
- L68 `sit_open_positions(picks, reviews, arm)` — Открытые позиции ситуационной книги — перечитыванием файлов.
- L99 `fresh_picks(mdir, arm, picks_all=None)` — Живые входы сканера, ещё не ставшие строками выбора.
- L141 `write_picks(mdir, recs, log_=None)`
- L152 `live_exit_rows(mdir, arm, picks_all=None, reviews_all=None)` — Строки разбора для позиций, закрытых ЖИВЫМ сторожем.
- L203 `write_reviews(mdir, arm, by_hour, ladders, log_=None)` — Дозапись строк разбора; лесенка выхода — из переданной книги.
- L221 `absorb(mdir, ladder_of, log_=None, arms=('gbm', 'nn'))` — Полное поглощение живых событий книги, под замком.

## research/s8_loop/stall.py · 89 строк

Стоит ли обучение S8 — одно правило для сторожа, `status` и страницы.

- L24 `CADENCE_H = 24` — Каденция обучения — та же, что `train.TRAIN_EVERY_H`; дублируется числом, потому что импорт `train` стоит сек…
- L25 `STALL_H = 36`
- L28 `read_state(mdir)` — (манифест, исход последнего цикла) с диска; нет файла — None.
- L40 `stall_of(manifest, last_run, now, threshold_h=None)` — Состояние обучения словами и числами.
- L77 `line(st)` — Строка для `status` и сторожа — вердикт выводится из числа.

## research/s8_loop/summary.py · 341 строк

S8.1, этап 1: запись стакана → почасовая сводка (спека 08 §3, §9).

- L34 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L35 `RESEARCH = os.path.dirname(HERE)`
- L40 `BOOK_ROOT = os.path.join(RESEARCH, 'b1_book', 'out')`
- L41 `OUT = os.path.join(HERE, 'out', 'summary')`
- L45 `EAT_BAND = 0.001` — Самая узкая полоса, в которой меряется «выедено против показанного»: знаменатель — показанная глубина у цены,…
- L48 `_med(v)`
- L57 `summarize_hour(book_rows, trade_rows, metrics_rows=None, liq_ro…` — Один (символ, час) → одна строка сводки.
- L234 `hours_closed(now=None, back=None)` — Часы, уже закрытые записью (текущий не берётся — он пишется).
- L244 `done_hours(day_path)`
- L258 `run(root, out_dir, hours_back, log, redo=0)` — redo — пересвести последние N часов, даже если они уже готовы.
- L322 `main()`

## research/s8_loop/synth.py · 83 строк

Синтетические сводки часов: заложенный сигнал, который цикл обязан найти.

- L34 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L40 `write_summaries(d, S=36, D=260, seed=5, start='2026-08-01-00')` — Разложить синтетические сводки по каталогу `d`.

## research/s8_loop/trades.py · 1936 строк

Сделки модели: выбор + разбор фактом = одна сущность с состоянием.

- L42 `HOLD_H = 4`
- L48 `LADDER_CAP_USD = 5000.0` — Максимальный нотионал, до которого лесенка стамповывается в запись. Фазы C–D — капитал $1–20 тыс., то есть по…
- L54 `ROUND_COST_BP = 11.0` — Круг издержек живёт ЗДЕСЬ, а не в цикле обучения: его читают и цикл (при разборе), и сборщик (при переоценке…
- L73 `LIQ_LOSS_BP = 10000.0` — Выходы, которые ставили МЫ САМИ: стоп и цель. Причины выхода живут строками в разборе, и список обязан быть о…
- L74 `LIQ_REASON = 'ликвидация'`
- L77 `liq_loss_bp(leg)` — Потеря ноги на её жёстком уровне, б.п. размера.
- L89 `LEVEL_EXITS = ('цена прошла обещанный ход против', 'ц…`
- L93 `by_level(t)` — Сделка закрыта нашим же уровнем (стоп или цель).
- L98 `_ts(hour)` — `2026-08-03-17` → epoch-секунды начала часа.
- L107 `_hour_of(ts)`
- L112 `hour_end(hour)` — Когда час кончился. Нужно тем, кто решает, ждать ли сводку.
- L118 `position_path(side, mae_v, mfe_v, h=4)` — Ход ПРОТИВ и В ПОЛЬЗУ позиции из целей, считанных по цене.
- L136 `rr_of(t)` — Отношение обещанной прибыли к обещанному риску у ЭТОЙ сделки.
- L160 `by_rr(trades, rr_min)` — Сделки, чьё обещанное отношение не ниже порога.
- L185 `wider_stop(mean_adv, q_adv)` — Дальний из двух уровней стопа — квантильный либо средний.
- L206 `path_fields(side, mae_v, mfe_v, h=4, mae_q=None, mfe_q=None)` — Оба конца пути готовыми полями записи выбора.
- L242 `_FEES = None`
- L245 `fee_table()` — Таблица ставок, читаемая один раз на процесс.
- L259 `cum_ladder(levels, cap_usd=LADDER_CAP_USD)` — Лесенка → `[[цена, накопленный нотионал], …]` до потолка.
- L283 `walk(cum, notional)` — Средняя цена рыночной заявки на `notional` долларов.
- L309 `exec_cost(t, size, table=None)` — Полный круг издержек ЭТОЙ сделки: комиссия + проскальзывание.
- L355 `_gift(px, px_live, side)` — Насколько вход по цене сигнала выгоднее доступного в решении.
- L368 `load_books(path)` — Дописанные задним числом книги: `{(рука, час, символ): {in, out}}`.
- L393 `pct(bp)` — Базисные пункты → процент движения цены, строкой.
- L415 `lvl(bp)` — Базисные пункты → процент БЕЗЗНАКОВОЙ величиной.
- L429 `tid_of(t)` — Короткий постоянный идентификатор сделки (просьба владельца).
- L449 `build(picks, reviews, now=None, hold_h=HOLD_H, px_at=None, book…` — Сделки из выборов и разборов, свежие сверху.
- L714 `net_positions(trades)` — Одно имя — одна позиция: долив своей стороны, схлопывание чужой.
- L801 `START_BALANCE = 3000.0` — Решение владельца 2026-08-13: капитал каждой руки каждой книги — 3000 $. Счёт — чистая функция от файлов, поэ…
- L807 `CAND_START_BALANCE = 1000.0` — Депозит СТРАТЕГИИ автономной системы (решение владельца 2026-09-02): каждой книге-кандидату по умолчанию 1000…
- L810 `start_of(man)` — Депозит книги: из её МАНИФЕСТА, а не из константы читателя.
- L831 `FIXED_RISK_SHARE = 0.001` — Риск на сделку книги равного риска (доля капитала): стоп всегда стоит −R, тейк при RR r — +r·R, и математика…
- L855 `CASH_RULES_VERSION = 5` — Версия ПРАВИЛА КАССЫ. Счёт Python — чистая функция от файлов и лечится пересчётом сам; журнал тени на Rust до…
- L864 `NAME_CAP_SHARE = 0.1` — Потолок суммарной экспозиции на ОДНО имя, в долях текущего капитала книги (cash + busy — тот же знаменатель,…
- L881 `DAY_BRAKE_SHARE = 0.01` — Дневной тормоз — второй ЗАБОР (решение владельца 2026-08-29 по реплею `probe_drain/DRAIN-brake-0824.md`): ког…
- L882 `DAY_BRAKE_STALE_SEC = 900`
- L883 `DAY_BRAKE_FILE = 'day_brake.json'`
- L886 `money_ts(t)` — Момент, когда деньги сделки стали известны.
- L896 `day_realized(pairs, now_ts)` — Реализованный результат текущих суток UTC: Σ pnl по моментам денег. Пара без момента не входит — неизвестное…
- L910 `day_brake_limit(n_books, arms=2)` — Порог тормоза в долларах: доля от суммарного капитала торгуемых не-эхо книг. Выводится, а не повторяется числ…
- L918 `read_day_brake(path, now_ts, stale_sec=DAY_BRAKE_STALE_SEC)` — Состояние тормоза из файла единственного писателя (сборщик).
- L936 `day_brake_active(st, now_ts, stale_sec=DAY_BRAKE_STALE_SEC)` — Действует ли тормоз СЕЙЧАС. Одно правило на файл и на память сборщика — две реализации однажды разошлись бы.…
- L950 `account(trades, arm, start=START_BALANCE, hold_h=HOLD_H, table=…` — Счёт ОДНОГО капитала: экспозиция не превышает его.
- L1226 `dd_money(trades, deposit=START_BALANCE)` — Просадку — в деньгах и в долях ДЕПОЗИТА, а не позиции.
- L1256 `merge_adds(trades)` — Слитая позиция для ПОКАЗА: долив — не отдельная сделка.
- L1382 `summary(trades, arm=None, capital=None, start=None)` — Сводка: закрытые — фактом, открытые — переоценкой.
- L1510 `_dd(rows, out)` — Просадка по сделкам: худшая, медианная и сколько их измерено.
- L1551 `_unreal(rows, out, capital)` — Переоценка открытых — отдельными полями, не смешивая с фактом.
- L1592 `hour_rows(sum_dir, pairs)` — Цена часа из почасовых сводок: `{(символ, час): {c, hi, lo}}`.
- L1635 `entry_prices(sum_dir, pairs)` — Цены входа: `{(символ, час): цена}` — закрытие часа сигнала.
- L1645 `live_hours(t, hold_h=HOLD_H, now=None)` — Часы, которые позиция прожила: от `час+1` до часа закрытия.
- L1673 `excursion(trades, rows, hold_h=HOLD_H, now=None)` — Худший ход ПРОТИВ позиции за время удержания, в б.п.
- L1719 `equity(trades, arm, rows, start=START_BALANCE, hold_h=HOLD_H, c…` — Почасовая кривая счёта С УЧЁТОМ открытых позиций.
- L1778 `worst_open(curve, deposit=START_BALANCE)` — Худший момент по КНИГЕ: все открытые позиции разом.
- L1804 `thin(curve, cap=600)` — Кривая для показа: не длиннее `cap` точек, без потери провалов.
- L1830 `merge(curves)` — Общая кривая нескольких счетов: сумма по часам.
- L1869 `max_dd(curve)` — Максимальная просадка кривой: доля от достигнутого максимума.
- L1901 `mark(trades, prices, cost_bp=ROUND_COST_BP)` — Проставить открытым сделкам нереализованный результат.
- L1934 `by_symbol(trades, sym)` — Сделки одной монеты — для меток на её графике.

## research/s8_loop/train.py · 5122 строк

S8.2: цикл переобучения модели на стакане (спека 08 §5).

- L38 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L39 `RESEARCH = os.path.dirname(HERE)`
- L68 `OUT = os.path.join(HERE, 'out')`
- L69 `MODEL_DIR = os.path.join(OUT, 'model')`
- L76 `LIVE_MODEL_DIR = MODEL_DIR` — Боевой каталог, запомненный НА ИМПОРТЕ. Демо-прогон, песочный контур и тесты подменяют `MODEL_DIR`, а состав…
- L80 `FACTORY_OUT = os.path.join(RESEARCH, 'factory', 'out')` — Откуда берутся кандидаты и куда пишется состав их книг. Константами, а не выражением на месте: тест обязан по…
- L81 `EXTRAS_PATH = os.path.join(HERE, BK.EXTRAS_FILE)`
- L83 `MODEL_VERSION = 2`
- L91 `STOP_H = 4` — Горизонт, на котором ставятся заявки (он же `SIT_SIGNAL_H` ниже: сигнал ситуационной книги). Квантильные цели…
- L102 `STOP_TAU = 0.2` — Доля случаев, в которых цена ВПРАВЕ зайти за стоп. Число объявлено до прогона и выведено из замера `s9_sweep/…
- L108 `QUANT_TARGETS = {f'maeq_{STOP_H}h': (f'mae_{STOP_H}h', …` — Цель квантильной модели — та же КОЛОНКА, что у средней; отличается только потеря обучения. Отдельная колонка…
- L116 `RANK_Z = f'fwd_{FB.SIGNAL_H}h_z'` — Ранжирующая цель книги в единицах собственной σ монеты. Заведена по замеру отбора: размах выбранной моделью м…
- L119 `rank_z(h)` — Ключ порядка сечения в единицах σ для своего горизонта.
- L129 `TARGETS = [f'{k}_{h}h' for k in ('fwd', 'mfe', 'm…`
- L134 `target_col(tgt)` — Колонка целей, по которой обучается и оценивается цель `tgt`.
- L148 `ARMS = (('gbm', gbm.fit), ('nn', nn.fit))` — Турнир: две руки на одних данных, объявлены до окна вердикта. gbm — деревья (ML), nn — сеть (AI-рука). Прогно…
- L156 `RETRY_SEC = 3600` — Цикл ЕЖЕЧАСНЫЙ, а не суточный (спека §5 писала «раз в сутки» про переобучение). Причина не в качестве весов —…
- L170 `TRAIN_EVERY_H = 24` — Каденция переобучения. Час — темп КНИГ, а не весов: замер `cycle_health` 2026-08-31 показал, что цикл перевал…
- L173 `MARGIN_SEC = 120` — Запас после закрытия часа: сначала его надо свести по всем монетам, и только потом обучаться. Он же есть нижн…
- L180 `PRETEST_MARGIN_SEC = 360` — Предпросмотр сводку не пишет — он читает готовую, а пишет её боевой цикл. Значит приходить он обязан ПОСЛЕ не…
- L182 `STALE_RETRY_SEC = 300` — Пришёл, а сводка ещё не дописана — ждать час незачем: пробуем скоро.
- L183 `MIN_TRAIN_SECTIONS = 48`
- L186 `PROBE_MIN_SECTIONS = 4` — Пробный прогон: тот же конвейер на том, что уже накоплено, но в свой каталог и со своей пометкой. Порог 48 не…
- L187 `PROBE = False`
- L191 `PRETEST = False` — Предпросмотр: та же модель на том, что уже накоплено, своим циклом и в свой каталог. Задача — показать владел…
- L192 `PRETEST_MIN_SECTIONS = 4`
- L196 `HEDGE_PRETEST = 'грубый: бета = 1 (посимвольная не оцен…` — Режим хеджа — строкой, а не флагом: она едет в манифест, на страницу и в проверку смены режима. Смена этой ст…
- L197 `HEDGE_LIVE = 'включён'`
- L198 `CANARY_STOP = 0.05`
- L202 `MIN_TARGET_ROWS = 1000` — Меньше тысячи строк цель не обучается: гейт главной цели, пропуск цели в обучении и объяснение «книга ждёт» н…
- L206 `START_BALANCE = 1000.0` — Бумажный счёт руки: старт $1000, 6 позиций равными долями, тейкерский круг 11 б.п. с позиции, без проскальзыв…
- L209 `ROUND_COST_BP = TR_COST` — Круг издержек — из `trades`: его читает и сборщик, переоценивая открытые сделки. Одно определение на двоих.
- L210 `SEED0 = 20260801`
- L213 `log(m)`
- L218 `mem_mb()` — (RSS сейчас, пик) в МБ — память шага, а не процесса вообще.
- L239 `mem_line(where)`
- L250 `FEATURE_RU = (('imb_best', 'перекос у лучших цен'), …` — --- мысли модели: перевод её состояния в трейдерские слова ------------ Это НЕ речь модели (бустинг не говори…
- L295 `feat_ru(name)`
- L302 `_ic_words(v)`
- L312 `think(prev_man, man, ic_rows, picks)` — Мысли одного цикла. Чистая функция — закреплена тестами.
- L387 `summary_files(sum_dir)` — Файлы сводок в порядке чтения: символы по имени, внутри — дни.
- L406 `_summary_rows(path)` — Строки одного файла сводок по одной; битая строка пропускается.
- L416 `load_matrices(sum_dir)` — Сводки всех символов → словарь матриц (символы, часы).
- L479 `context_mats(syms, grid)` — Контекст, который несут не сводки, а сами оси: время и сектор.
- L509 `assemble(mats, horizons=None)` — Матрицы сводки → (X, имена признаков, цели, elig, r).
- L560 `TRAIN_WINDOW_D = 60` — Окно истории обучения (решение владельца 03.12, вариант «2»): модели учатся на последних TRAIN_WINDOW_D сутка…
- L563 `train_window(x, targets, elig, grid, days=None)` — Срез сетки часов до последних `days` суток (по часам сетки, а не по номерам: сетка непрерывна, дыра — NaN). →…
- L579 `flatten(x, y, elig)` — (S, H) → строки обучения: только сечения, только закрытые цели.
- L585 `novelty_bounds(x, elig)` — Диапазон обучения по каждому признаку: 0.5–99.5 процентили по строкам сечений. Это ЗАМЕР, а не правило (идея…
- L603 `novelty(xrow, lo, hi)` — Доля признаков монеты вне диапазона обучения, 0…1.
- L618 `section_ic(pred_mat, y_mat, elig, cols)`
- L629 `predict_matrix(model, x, elig)`
- L638 `PREDS_KEEP_H = 48`
- L639 `WHY_TOP = 3`
- L640 `WHY_FLOOR_BP = 1.0`
- L643 `explain_rows(model, xj, names)` — «Почему прогноз такой»: главные признаки КАЖДОЙ строки, в б.п.
- L692 `save_preds(arm, hour, syms, rows_m, pred, target='fwd_4h')` — Сохранить ВЕСЬ вектор предсказаний сечения, а не только выбор.
- L720 `score_preds(targets, elig, grid, syms, log_)` — Оценить сохранённые векторы, у которых форвард уже закрылся.
- L807 `_hours_apart(a, b)` — Сколько часов между двумя ключами часа. Не смогли — считаем много.
- L817 `eval_previous(x, targets, elig, grid, log_)` — Живой вневыборочный IC: прежние веса на часах после их обучения.
- L864 `CANARY_SEEDS = 5`
- L867 `canary_many(x, targets, elig, grid, seed, log_, name, seeds)` — Канарейка несколькими зёрнами: среднее — оценка, разброс — шум.
- L903 `canary_verdict(med)` — Три состояния канарейки, а не два.
- L923 `canary_target(targets, elig, want='fwd_4h', need=MIN_TARGET_ROW…` — На какой цели считать канарейку.
- L949 `canary(x, y, elig, grid, seed, log_, name='fwd_4h')` — Обучение на перемешанных целях: кричит только на грубую течь.
- L969 `write_readiness(syms, grid, per_hour, n_sections, n_feat, hist_…` — Готовность к обучению — файлом, а не строкой в журнале.
- L1010 `fresh_on_mode_change(mode, log_=None)` — Сменился режим хеджа — прежние выборы и счёт отставляются в архив.
- L1055 `tradable_rows(rows_m, syms, ref=None, flat=None)` — Строки сечения, которыми МОЖНО торговать: не-крипто и плоское прочь.
- L1079 `write_outcome(reason, **nums)` — Чем кончился ЭТОТ цикл — отдельным файлом, всегда.
- L1107 `_read_jsonl(path)` — Строки jsonl; битая строка пропускается, нет файла — пусто.
- L1145 `RANK_BY_HORIZON = {1: True, 4: True, 24: False}` — Решение владельца (2026-08-11): книги 4 ч, 1 ч и ситуационная упорядочиваются в единицах СОБСТВЕННОЙ волатиль…
- L1148 `rank_key_for(h, sigma=None)` — Ключ порядка сечения книги горизонта `h`.
- L1158 `book_key(h, sigma=False)` — Ключ книги по горизонту и порядку сечения.
- L1171 `book_dir(h, sigma=False)` — Каталог книги горизонта `h` часов рядом с главным каталогом.
- L1180 `review_arm(mdir, arm, hold_h, targets, si, grid, book_root, log…` — Разобрать все неразобранные выборы одной руки одной книги.
- L1285 `SIT_SLOTS = 6` — --- ситуационная книга ----------------------------------------------- Решение владельца (2026-08-07): книга,…
- L1286 `SIT_MIN_EDGE_BP = 3 * ROUND_COST_BP`
- L1287 `SIT_MIN_RR = 2.0`
- L1299 `SIT_LO_MAX_RR = 1.5` — Книга НИЗКОГО RR (решение владельца 2026-08-22). Замер по наблюдательной записи (2321 закрытая сделка, неделя…
- L1300 `SIT_LO_SLOTS = 6`
- L1311 `SIT_MIN_DISC_BP = ROUND_COST_BP` — Цена обязана ПРИЙТИ К НАМ, а не лист — объявить. Остаток хода обязан превышать то, что обещал сам лист, на кр…
- L1329 `SIT_ARM_BAND_BP = ROUND_COST_BP` — Полоса нечувствительности взведения. Требование «имя было замечено НЕ проходящим гейт» отличает пересечение п…
- L1341 `SIT_MAX_EATEN = 0.5` — Потолок на съеденную долю обещания против (правило v11, часть 2). Ход цены против прогноза до входа считался…
- L1342 `SIT_MAX_AGE_H = 24`
- L1349 `SIT_R_EXIT_POLICY = 'levels_only'` — Книга равного риска (решение владельца 2026-08-13): сделка закрывается ТОЛЬКО уровнем — стопом или тейком. Ра…
- L1354 `SIT_LEVELS_AGE = 'levels_age'` — Политика кандидата фабрики: уровни и предел возраста, без разворота прогноза. Ровно то, чем закрывает сделку…
- L1360 `SIT_AGE_ONLY = 'age_only'` — Только предел возраста: ни стопа, ни цели, ни разворота прогноза. Так устроена ось `geom: timer` фабрики — «в…
- L1368 `SIT_R_NOISE_MULT = 1.5` — Второе правило той же книги (решение владельца после #ptadyrc): запас до стопа обязан быть не тоньше ПОЛУТОРА…
- L1378 `SIT_R_MIN_STOP_BP = TR.FIXED_RISK_SHARE / TR.NAME_CAP_SHARE…` — Третье правило той же книги (решение владельца: «размер тейков и стопов должен быть одинаковый»): вход только…
- L1390 `SIT_OBS_SLOTS = 24` — Наблюдательная книга: те же гейты, КРОМЕ отношения. Нужна затем, чтобы фильтру владельца было что показывать…
- L1391 `SIT_OBS_MIN_RR = 0.0`
- L1392 `SIT_SIGNAL_H = 4`
- L1453 `SIT_RULES_VERSION = 13` — Версия ПРАВИЛ книги — часть её определения (урок RULES_VERSION). v1 — часовые входы, и в выходах жил дефект п…
- L1471 `BOOK_FILES = ('picks.jsonl', 'review.jsonl', 'entrie…` — Файлы, которые принадлежат КНИГЕ, а не модели. Всё остальное в каталоге — веса, манифест модели, сохранённые…
- L1475 `archive_book(mdir, dst, log_=None)` — Перенести КНИГУ каталога `mdir` в каталог `dst`.
- L1512 `fresh_book_on_rank_change(mdir, want, log_=None, floor=None)` — Сменился ПОРЯДОК сечения — старая книга уходит в архив.
- L1583 `fresh_sit_on_rules_change(mdir, log_=None, rules=None, version=…` — Сменились правила ситуационной книги — старая уходит в архив.
- L1635 `sheet_rows(models, arm, x, mats, syms, rows_m, j_last, nov_lo, …` — Лист сечения одной руки по данным весам — без книги и без входов.
- L1721 `FROZEN_DIR_NAME = 'frozen'` — Замороженная модель (решение владельца 2026-10-15): веса одного обучения лежат в `MODEL_DIR/frozen/` (кладёт…
- L1722 `ARCHIVE_DIR_NAME = 'archive'`
- L1723 `_FROZEN_CACHE = {'sig': None, 'models': None, 'seq': No…`
- L1726 `frozen_dir()`
- L1730 `load_frozen_models(names)` — Полная сетка весов из `frozen/` — либо (None, причина).
- L1759 `frozen_sheets(mdir, x, mats, syms, rows_m, j_last, grid, nov_lo…` — Лист часа замороженными весами — в `sheets_frozen.jsonl`.
- L1797 `archive_weights(train_seq, log_)` — Копия весов этого обучения — `archive/seq<N>/`; отказ — строкой.
- L1821 `situational_arm(mdir, arm, models, x, mats, syms, rows_m, j_las…` — Один проход ситуационной книги: сначала выходы, потом входы.
- L2001 `H4_FLOOR_BP = 30.0` — Пол на вход книги 4 ч — из зонда крайности (probe_extreme, 2026-08-12): исход растёт монотонно с величиной пр…
- L2004 `REMOVED_BOOKS = set(BK.REMOVED_HORIZONS)` — Снятые горизонты турнира темпов — из реестра книг, а не числом здесь: почему часовая удалена, записано там же…
- L2024 `BASKET_H = 24` — Корзинные книги-эхо 24 ч (решение владельца 2026-08-14): под-модель, которая смотрит не на сделку, а на ОБЩИЙ…
- L2025 `BASKET_TAKE_SHARE = 0.05`
- L2026 `BASKET_FLOOR_SHARE = 0.05`
- L2027 `BASKET_TAKE_REASON = 'корзина дошла до цели'`
- L2028 `BASKET_FLOOR_REASON = 'корзина дошла до предела убытка'`
- L2039 `BASKET_AGE_H = 24` — Третья корзинная книга `model_h24c` (решение владельца 2026-08-30, по реплею probe_basket серии 1–2): у ног Н…
- L2040 `BASKET_AGE_REASON = 'корзина дошла до предела возраста'`
- L2041 `BASKET_SLOTS = 6 * BASKET_H`
- L2044 `make_pick(arm, hold_h, models, x, mats, syms, rows_m, j_last, g…` — Выбор монет одной книги: цели fwd/mae/mfe СВОЕГО горизонта.
- L2161 `write_pick(mdir, picks)` — Один выбор на (руку, час) — и не больше.
- L2178 `rebuild_accounts(mdir, hold_h, slots=None)` — Счета книги — пересборкой ЦЕЛИКОМ из выборов и разборов.
- L2217 `echo_picks(mdir, src_dir, cur_hour)` — Скопировать в книгу-эхо выборы источника за текущий час.
- L2236 `echo_reviews(mdir, src_dir)` — Скопировать разборы источника для выборов, живущих в эхе.
- L2266 `agree_keys(src_dir, hour)` — Что выбрала КАЖДАЯ рука источника за час: {(имя, сторона)}.
- L2288 `agree_echo_cycle(mdir, src_dir, cur_hour, hold_h, log_)` — Один проход согласной книги-эха: пересечение рук источника.
- L2339 `echo_own_reviews(mdir, src_dir)` — Разборы источника — для своих часов и ТОЛЬКО своих ног.
- L2384 `REPEAT_BACKFILL = 'backfill.json'`
- L2387 `_repeat_pick(pk, idx)` — Выбор источника под фильтром повтора; ни одна нога не прошла — None.
- L2417 `repeat_backfill(mdir, src_picks, cur_hour, log_)` — Разовый перенос истории в книгу по повтору (владелец 2026-12-28).
- L2439 `echo_backfill(mdir, src_picks, cur_hour, log_, pick_of, name)` — Перенос истории книги-эхо с фильтром входа — общий ход.
- L2491 `entry_hour(mdir, grid, j_last)` — Час, за который книга-эхо берёт новые входы; None — входов нет.
- L2509 `repeat_echo_cycle(mdir, src_dir, cur_hour, hold_h, log_, guard=…` — Один проход книги по повтору: шорты источника, давно стоящие в листе.
- L2549 `_buy_repeat_pick(pk, idx)` — Выбор источника как выбор книги по повтору покупки; ни одна нога не прошла — None.
- L2582 `cap_hit_at(close, high, i, j, px, cap, j_to)` — Первый час, где цена дошла до жёсткого уровня ноги; иначе None.
- L2601 `cap_row(g, side, cap, px_in, hour)` — Строка разбора ноги, закрытой жёстким уровнем: потеря — число правила.
- L2616 `guard_early(mdir, hold_h, close, si, grid, j_last, log_, now=No…` — Досрочные разборы ног с жёстким уровнем у книги с ЧУЖИМ таймерным разбором.
- L2708 `restart_marks(mdir, gone)` — Книга-эхо отставлена правилом — отметка переноса истории уезжает за ней.
- L2732 `raw_review(mdir, hold_h, close, si, grid, j_last, book_root, lo…` — Разбор книги со СВОИМ сроком: исход — сырой ход цены за `hold_h`.
- L2875 `buy_repeat_cycle(mdir, src_dir, cur_hour, log_, *, close, si, g…` — Один проход книги по повтору покупки: шорт против затянувшегося сигнала.
- L2913 `_turn_pick(pk, rank_of)` — Выбор книги по повтору под фильтром оборота; ни одна нога не прошла — None.
- L2942 `turn_rank_of(mats, syms, grid, non_crypto=None)` — `rank_of(имя, час)` по матрицам цикла — правило `turn_rule.py`.
- L2964 `turn_echo_cycle(mdir, src_dir, cur_hour, hold_h, log_, rank_of,…` — Один проход книги по обороту: шорты книги по повтору на самых оборотных.
- L3002 `basket_state(trades, arm)` — Деньги корзины руки: сумма нереализованного нетто открытых.
- L3025 `basket_close_records(op, arm, reason, now, books=None)` — Записи разбора закрытия корзины — по одной на час выбора.
- L3063 `basket_echo_cycle(mdir, src_dir, cur_hour, take_share, floor_sh…` — Один проход корзинной книги-эха: копия, переоценка, решение.
- L3139 `live_px(syms, book_root, now=None, log_=None)` — Цена, доступная В МОМЕНТ РЕШЕНИЯ, а не в момент сигнала.
- L3173 `book_at(sym, ts, book_root, tol=120.0)` — Снимок книги, ближайший к моменту `ts` и не позже него.
- L3207 `stamp_book(syms, ts, book_root, log_=None, what='')` — `{символ: {mid, b, a, t}}` — книга для расчёта исполнения.
- L3233 `log_cycle(row, log_)` — Строка журнала циклов. Один писатель на оба пути.
- L3260 `TRAIN_MEM_MIN_MB = 3072` — Обучение начинается, только когда в машине есть под него место. Замер 02.10 (строки «память» в train.log): ба…
- L3269 `TRAIN_MEM_WAIT_S = 600` — Ожидание памяти (15.10). Книги считаются каждые 5 минут (прогон ≤ 2.5 мин), и разовая проверка в :09 попадала…
- L3270 `TRAIN_MEM_STEP_S = 15`
- L3271 `TRAIN_WAIT_FLAG = os.path.join(OUT, 'train_wait.flag')`
- L3274 `raise_train_flag(path=TRAIN_WAIT_FLAG)` — Флаг «обучение ждёт памяти или идёт»: pid цикла и момент.
- L3285 `clear_train_flag(path=TRAIN_WAIT_FLAG)`
- L3292 `wait_train_mem(min_mb=None, max_wait_s=None, step_s=None, log_=…` — Хватает ли памяти на обучение — с ожиданием до `max_wait_s`.
- L3323 `mem_available_mb()` — MemAvailable ядра в МБ; None — если /proc не читается.
- L3335 `train_mem_ok(avail_mb, min_mb=None)` — Хватает ли памяти на обучение: (да/нет, причина словами).
- L3351 `mem_holders_line(lines=None, n=3, width=60)` — Кто держит память — строкой в лог при откладывании обучения.
- L3382 `train_due(prev_man, now_ts, every_h=None)` — Пора ли переобучать: (да/нет, причина словами).
- L3419 `load_prev_models(names)` — Веса ПРОШЛОГО цикла с диска — для шага книг до обучения.
- L3456 `cand_sheet_entry(b)` — Запись кандидата в списке книг листа сечения.
- L3491 `cand_book(b, sm, models_b, x, mats, syms, rows_sit, j_last, gri…` — Свести одну книгу кандидата: манифест, выборы, счёт.
- L3548 `retire_dropped_books(books, log_)` — Каталог книги кандидата вне состава — в архив.
- L3606 `candidate_books(log_)` — Кандидаты фабрики → живые книги. Возвращает список записей.
- L3665 `run_books(models_b, seq_b, man_b, *, x, mats, syms, targets, el…` — Шаг книг: разбор, выборы, лист сканера и счета всех книг.
- L4444 `cycle(sum_dir, log_, book_root=SM.BOOK_ROOT)`
- L4931 `stale_summary()` — Отстал ли последний прогон от закрывшегося часа.
- L4951 `demo()` — Полный вывод цикла на синтетике — ответ на «что я буду видеть».
- L4997 `main()`

## research/s8_loop/train_effect.py · 321 строк

Что даёт обучение: качество сигнала по НОМЕРУ обучения.

- L36 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L37 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L43 `OUT_MD = os.path.join(HERE, 'out', 'TRAIN-effect…`
- L44 `OUT_JSON = os.path.join(HERE, 'out', 'TRAIN-effect…`
- L45 `SHEETS = os.path.join(T.MODEL_DIR + '_sit', 'she…`
- L46 `IC_HISTORY = os.path.join(T.MODEL_DIR, 'ic_history.j…`
- L47 `N_PERM = 500`
- L50 `hour_to_seq(path, log)` — Час листа → номер обучения; плюс первый час каждого обучения.
- L82 `spearman(a, b)`
- L93 `trend(seqs, vals, groups_by_hour, rng)` — ρ номера обучения с показателем и нуль перестановкой номеров по часам.
- L122 `positions_by_seq(h2s, log)`
- L147 `ic_by_seq(log)`
- L164 `_p(v, d=2)`
- L168 `main(argv=None)`

## research/s8_loop/turn_rank_test.py · 289 строк

Книга `h24r` только на самых оборотных монетах: замер кассой (владелец 29.12).

- L46 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L47 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L62 `OUT = os.path.join(HERE, 'out')`
- L63 `BOOK = 'h24r'`
- L64 `TOPS = (TRN.TOP, 50)`
- L65 `DEPOSIT = 6000.0`
- L66 `SEEDS = 100`
- L67 `SPLIT = LAB.SPLIT`
- L68 `DD_SLACK = 0.05`
- L69 `MEM_LIMIT_MB = 2500`
- L72 `log(msg)`
- L76 `rank_before(X, M, sym, hour_label)` — Место имени по обороту за 24 ч СТРОГО до часа сигнала; None — не измерено.
- L87 `measure(trades, man, hold, fund_of)` — Прогон кассы на наборе ног и его итоги; сделки правятся на месте.
- L135 `pct(xs, q)`
- L143 `_p(x, nd=1)`
- L147 `report(res)`
- L182 `verdict(own, z, book)`
- L200 `main()`

## research/s8_loop/turn_rule.py · 71 строк

Правило книги `h24rt`: шорт книги по повтору берётся только на самых оборотных монетах.

- L24 `TOP = 20`
- L25 `WINDOW_H = 24`
- L26 `MIN_HOURS = 12`
- L27 `SOURCE_KEY = 'h24r'`
- L30 `turn24(buy, sell)` — Оборот за `WINDOW_H` часов, кончая колонкой ВКЛЮЧИТЕЛЬНО: матрица имён × часов.
- L48 `crypto_mask(syms, non_crypto)` — Какие строки матрицы — крипто-контракты; `non_crypto` — множество имён вне счёта.
- L53 `rank_col(t24, crypto, i, k)` — Место имени `i` по обороту в колонке `k` среди крипто; None — не измерено.
- L64 `rank_before(t24, crypto, i, k_signal)` — Место по обороту за окно СТРОГО до часа сигнала `k_signal`; None — не измерено.
- L69 `passes(rank)` — Проходит ли нога правило; неизмеренное место не проходит.

## research/s8_loop/why.py · 141 строк

Почему час не становится сечением — по числам, а не по догадке.

- L23 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L24 `SUM = os.path.join(HERE, 'out', 'summary')`
- L39 `med(v)`
- L47 `main()`

## research/s9_sweep/stops.py · 235 строк

Где ставить стоп: замер пробоя обещанной линии и возврата за ней.

- L48 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L54 `BUFFERS = [0.0, 0.1, 0.25, 0.5, 1.0]` — Буферы, по которым считается цена решения. Объявлены здесь и до прогона: доли от |mae|, потому что сама линия…
- L57 `walk(bars, entry_ts, entry_px, side, adv, fav, max_h=S.MAX_AGE_…` — Путь ноги относительно обещанных линий.
- L97 `measure_buffer(legs, buf)` — Что даёт буфер `buf` (в долях `|mae|`) на этой выборке.
- L125 `run(legs)`
- L135 `report(rows, legs, path)`
- L204 `main()`

## research/s9_sweep/sweep.py · 678 строк

Перебор правил ситуационной книги по УЖЕ ЗАПИСАННЫМ решениям модели.

- L61 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L67 `EDGES = [22.0, 33.0, 44.0, 66.0]` — Объявленная сетка. Меняется только правкой этого файла ДО прогона.
- L68 `RRS = [1.5, 2.0, 3.0, 4.0]`
- L69 `TAKE = [True, False]`
- L70 `MAX_AGE_H = 24`
- L71 `NULL_SHIFT_H = 6`
- L72 `MIN_CELL = 30`
- L75 `hour_ts(hour)`
- L79 `class HttpBars` — Бары через страницу наблюдения, когда записи нет под рукой.
  - L94 `HttpBars.__init__(self, base, key, log=print, disk=None)`
  - L105 `HttpBars.bars(self, sym, t0, t1)`
- L170 `BARS_CACHE_TTL_S = 7 * 86400` — Кэш минутных баров на диске (15.10): pickle на имя, {час: (подпись, бары, момент последнего обращения)}. Подп…
- L171 `BARS_CACHE_KEEP_H = 5000`
- L174 `_hour_sig(dirpath, hh)` — Подпись часа: файлы часа на диске записи, а если их нет — тот же час в местном кэше хранилища (`remote.Remote…
- L205 `_bars_cache_path(cache, sym)`
- L209 `_bars_cache_load(cache, sym)`
- L220 `_bars_cache_save(cache, sym, d, keep=BARS_CACHE_KEEP_H, ttl=BAR…`
- L237 `_b1(name)` — Модуль записи B1 (`b1_book/<name>.py`) — по пути, если под тем же именем уже загружен чужой: у сборщика новос…
- L261 `read_bars(root, sym, t0, t1, cache=None)` — Минутные бары собственной записи сборщика в окне `[t0, t1]`.
- L305 `bracket(bars, entry_ts, entry_px, side, adv, fav, max_h=MAX_AGE…` — Чем кончилась сделка: стоп, цель или срок.
- L343 `net_bp(side, move, adv)` — Нетто ноги и её риск в тех же единицах.
- L354 `legs_of(book_dir)` — Ноги всех выборов книги: цена входа, прогноз, обещания пути.
- L370 `legs_of_records(recs, book)` — Разбор записей выбора — ОДИН на оба источника (файл и HTTP).
- L404 `rr_of(leg)`
- L408 `run(root, books, log=print, src=None, legs=None)` — `src` — источник баров (`None` — записи на диске).
- L450 `measure(sel, take, null=False, mirror=False)` — `null` — сдвиг момента, `mirror` — та же сделка в другую сторону.
- L506 `drift(legs)` — Куда ехал рынок в окне и как перекошены стороны.
- L534 `report(legs, cells, path, root, books)`
- L612 `legs_from_http(base, key, books, log=print)` — Выборы через страницу наблюдения: те же записи, другой путь.
- L636 `main()`

## research/t0_orderflow_inventory/inventory.py · 313 строк

T0 — инвентаризация данных потока заявок: лента, кластеры, стакан.

- L57 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L58 `OUT = os.path.join(HERE, 'out')`
- L59 `CACHE = os.path.join(OUT, 'cache')`
- L64 `BYBIT = 'https://public.bybit.com/'`
- L65 `BINANCE_S3 = 'https://s3-ap-northeast-1.amazonaws.co…`
- L66 `UA = 't0-orderflow-inventory/1.0'`
- L70 `SAMPLE = ('BTCUSDT', 'SOLUSDT', 'ARBUSDT')` — Крупный, средний и мелкий: вес ленты зависит от активности, и средним по одному символу судить обо всех нельз…
- L71 `SAMPLE_DAY = '2025-03-10'`
- L74 `fetch(url, cache_key=None, binary=False)`
- L80 `listing(url, key)`
- L87 `bybit_sections()` — Какие разделы вообще есть в публичном архиве Bybit.
- L96 `bybit_trade_format()` — Состав ленты Bybit: колонки, агрессор, разрешение метки.
- L138 `bybit_symbol_days(symbol)` — Сколько суточных файлов и какого веса у символа.
- L149 `bybit_day_weight(symbol, day)` — Вес одного дня ленты и число принтов в нём.
- L165 `binance_book_sets()` — Есть ли у Binance наборы про стакан и какого разрешения.
- L180 `binance_agg_day(symbol, day)` — Вес суточной ленты Binance и состав колонок.
- L204 `main()`

## research/t1_tape/probe.py · 470 строк

Зонд: зарабатывает ли поглощение в ленте.

- L55 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L56 `RESEARCH = os.path.dirname(HERE)`
- L57 `OUT = os.path.join(HERE, 'out')`
- L66 `SYMBOLS = ('BTCUSDT', 'SOLUSDT', 'XRPUSDT', 'DOGE…` — Ликвидные перпы Bybit разного размера. Кросс-секция должна быть шире одного имени, иначе контроля 1 не сущест…
- L68 `START = '2025-03-06'`
- L69 `END = '2025-03-10'`
- L71 `STEP_SEC = 1`
- L72 `WINDOWS = (10, 30)`
- L73 `VOL_MULTS = (5.0, 10.0)`
- L74 `MOVE_MULT = 0.5`
- L78 `IMBALANCES = (0.0, 0.3)` — Требуемый перевес давящей стороны. Ноль — как считал первый прогон: объём большой, а односторонний он или нет…
- L84 `HORIZONS = (30, 60, 300, 900, 1800)` — Горизонты удержания, секунды. Пять и десять убраны по потолку из первого прогона: лучший возможный выход внут…
- L89 `EPISODE_SEC = 300` — Слипание событий разных символов. На непрерывном сигнале длинное окно вырождается: события суток схлопываются…
- L97 `MIN_CROSS = 3` — Защитное окно кросс-секции: сосед, у которого событие рядом по времени, в фон не входит. Величина НЕ констант…
- L104 `MIN_CROSS_SHARE = 0.2` — Доля символов, требуемая в фоне. Держится НИЗКОЙ намеренно. Строгое требование (половина) выбрасывает ровно т…
- L106 `TAKER_ROUND_BP = 11.0`
- L107 `MAKER_ROUND_BP = 4.0`
- L110 `cross(P, cols, rows, horizon_sec, banned, guard_sec, min_cross,…` — Контроль 1 через общую функцию L3.
- L124 `day_matrix(symbols, day, step_sec, log)` — Ленты всех символов за сутки на общей сетке.
- L167 `forward_fill(M)` — Перенос последней известной цены вперёд по каждой строке.
- L182 `episodes_of(times, cols)`
- L186 `main()`
- L427 `cross_width(C, banned, cols, steps_h)` — Сколько символов оказалось в фоне на каждом событии.
- L441 `excursions(C, H, L, rows, cols, steps_list, side)` — Ход против и в пользу для НЕСКОЛЬКИХ горизонтов одним проходом.

## research/t1_tape/tape.py · 388 строк

T1 — лента принтов площадки исполнения: загрузка, кластеры, поглощение.

- L49 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `RESEARCH = os.path.dirname(HERE)`
- L51 `OUT = os.path.join(HERE, 'out')`
- L52 `CACHE = os.path.join(OUT, 'cache')`
- L57 `ARCHIVE = 'https://public.bybit.com/trading/'`
- L58 `UA = 't1-tape/1.0'`
- L62 `COL_TIME = 'timestamp'` — Колонки ленты Bybit. Ищутся по имени: разбор по номеру уже однажды стоил проекту тихого нуля в загрузчике fun…
- L63 `COL_SIDE = 'side'`
- L64 `COL_SIZE = 'size'`
- L65 `COL_PRICE = 'price'`
- L66 `COL_TICK = 'tickDirection'`
- L69 `day_url(symbol, day)`
- L73 `days_between(start, end)`
- L82 `load_day(symbol, day, cache=True)` — Лента за сутки: `(время, знак, размер, цена)`.
- L129 `to_grid(tape, step_sec, t0=None, t1=None)` — Лента на регулярную сетку шагом `step_sec`.
- L195 `footprint(tape, t_from, t_to, tick)` — Кластер: объём по ценовым уровням и сторонам за окно.
- L217 `rolling_sum(v, w)` — Сумма по `w` ячейкам, выровненная по правому краю окна.
- L227 `absorption(grid, window_sec, vol_mult, move_mult, side, imb=0.0)` — Моменты поглощения: много агрессии в одну сторону, цена не идёт.
- L313 `level_filter(tape, grid, idx, window_sec, side, bands=10)` — Из моментов поглощения оставить те, где набирали НА ЦЕНЕ.
- L387 `stamp(sec)`

## research/t2_levels/probe.py · 430 строк

Зонд: зарабатывает ли набор НА ЦЕНЕ — уровневое поглощение.

- L69 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L70 `RESEARCH = os.path.dirname(HERE)`
- L71 `OUT = os.path.join(HERE, 'out')`
- L81 `A1_OUT = os.path.join(RESEARCH, 'a1_universe', '…`
- L83 `SYMBOLS = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPU…`
- L87 `START = '2025-03-03'`
- L88 `END = '2025-03-09'`
- L90 `STEP_SEC = 1`
- L91 `WINDOWS = (60, 300)`
- L92 `VOL_MULTS = (5.0, 10.0)`
- L93 `MOVE_MULT = 0.5`
- L94 `IMB = 0.3`
- L95 `CONCS = (0.4, 0.6)`
- L96 `BANDS = 10`
- L99 `HORIZONS_MIN = (5, 15, 30)` — Горизонты в минутах: короче пяти нет смысла — потолок T1 показал, что лучший возможный выход внутри минуты ме…
- L100 `EPISODE_SEC = 900`
- L101 `MIN_CROSS = 20`
- L102 `MIN_CROSS_SHARE = 0.1`
- L104 `TAKER_ROUND_BP = 11.0`
- L105 `MAKER_ROUND_BP = 4.0`
- L108 `tape_to_store()` — Карта: символ ленты Bybit -> символ хранилища Binance.
- L126 `bg_grid(start, end, step_sec)` — Сетка фона: от начала первых суток до конца последних.
- L135 `detect_day(sym, day, win, mult, conc_min, side, log)` — События уровневого набора у одного символа за сутки.
- L156 `main()`
- L318 `cross_width(P, banned, cols, steps_h)`
- L326 `excursion(P, HI, LO, rows, cols, steps_h, side)` — Ход против позиции и в её пользу за горизонт, по краям баров.
- L342 `report(cfg, rows_out, thin)`

## research/t3_brackets/brackets.py · 644 строк

Замер сделки: стоп по уровню, цель по структуре, ожидание как критерий.

- L78 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L79 `RESEARCH = os.path.dirname(HERE)`
- L80 `OUT = os.path.join(HERE, 'out')`
- L85 `SYMBOLS = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPU…`
- L89 `START = '2025-03-03'`
- L90 `END = '2025-03-09'`
- L92 `STEP_SEC = 1`
- L93 `WINDOWS = (60, 300)`
- L94 `VOL_MULTS = (5.0, 10.0)`
- L95 `MOVE_MULT = 0.5`
- L96 `IMB = 0.3`
- L97 `CONCS = (0.4, 0.6)`
- L98 `BANDS = 10`
- L99 `MIN_RRS = (1.5, 2.0, 3.0)`
- L100 `LOOKBACK_SEC = 3600`
- L101 `MAX_HOLD_SEC = 3600`
- L102 `SHELF_Q = 0.8`
- L103 `STOP_MIN_BP = 3.0`
- L104 `NULLS_PER_EVENT = 1`
- L106 `TAKER_BP = 5.5`
- L107 `MAKER_BP = 2.0`
- L110 `bracket(g, i0, side, stop_px, target_px, max_hold_sec)` — Пройти по секундам вперёд: что задето первым, стоп или цель.
- L152 `profile(tape, t_from, t_to, width)` — Профиль объёма за окно: полосы шириной `width` и их объём.
- L171 `shelf_ahead(centers, vol, entry, long, q=SHELF_Q)` — Ближайшая полка объёма впереди — цель.
- L191 `evaluate(g, tape, i, side, level, width, min_rr, cost_bp, lookb…` — Собрать сделку по событию: стоп, цель, отношение, исход.
- L232 `rng_for(day_idx, cell_idx, seed)` — Зерно из чисел, а не из хеша строки.
- L243 `stats(trades, cost_bp)` — Сводка по сделкам: ожидание, безубыточная доля побед и R.
- L279 `main()`
- L426 `minute_bars(g, t_day)` — Секундную сетку суток — в минутные свечи для графика.
- L452 `write_bundle(out_dir, tag, want, acc, candles, cost, a, log)` — Бэктест одной ячейки для графика: свечи, сделки, кривая счёта.
- L514 `tick_of(vals)` — Шаг цены — наименьшее ненулевое различие цен, а не догадка.
- L522 `pack(g, tape, r, key, sym, day)` — Событие с картинкой: кластер, дельта, путь цены, уровни сделки.
- L565 `report(cfg, rows)`

## research/t3_brackets/chart.py · 644 строк

График бэктеста: свечи, сделки на них, кривая счёта снизу.

- L37 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L38 `OUT = os.path.join(HERE, 'out')`
- L40 `HTML = <текст, 568 строк>`
- L610 `main()`

## research/t3_brackets/render.py · 315 строк

Страница просмотра событий: кластер, уровень, сделка, путь цены.

- L34 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L35 `OUT = os.path.join(HERE, 'out')`
- L38 `sparse(rows)` — Плотную матрицу в разреженную: нулей в кластере большинство.
- L48 `prepare(ev)` — Событие в вид, удобный для отрисовки, без лишних чисел.
- L69 `HTML = <текст, 220 строк>`
- L291 `main()`

## research/t4_structure/ceiling.py · 224 строк

Потолок отсева: чего добьётся фильтр с идеальным знанием будущего.

- L52 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L53 `OUT = os.path.join(HERE, 'out')`
- L54 `MIN_KEEP = 0.3`
- L55 `SEED = 20260731`
- L58 `load(path)`
- L94 `exp_se(rows, key='net')`
- L104 `best_cut(rows, feat, key='net')` — Лучший порог по признаку — выбранный ПО ИСХОДАМ, то есть нечестно.
- L146 `random_null(rows, share, tries=2000, key='net')` — Распределение ожидания при СЛУЧАЙНОМ отсеве той же доли.
- L171 `main()`

## research/t4_structure/exits.py · 330 строк

Потолок геометрии: сколько вообще способны дать стоп и цель.

- L59 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L60 `OUT = os.path.join(HERE, 'out')`
- L61 `CACHE = os.path.join(OUT, 'bars')`
- L62 `MAX_HOLD_SEC = 4 * 3600`
- L63 `COST_BP = 11.0`
- L66 `day_ohlc(symbol, day)` — Минутные бары суток: `{метка: (open, high, low, close)}`.
- L91 `load_bars(syms, days)`
- L101 `load(path)`
- L120 `walk(bars, r)` — Пройти окно удержания и снять всё, что нужно всем потолкам.
- L172 `bracket(path, dn, up, last)` — Что задето первым при данной геометрии: стоп, цель или время.
- L186 `stat(vals)`
- L195 `grid_cell(walks, s_mult, t_mult)` — Исход при стопе и цели, умноженных на заданные множители.
- L205 `main()`

## research/t4_structure/levels.py · 307 строк

Уровни из структуры: полки объёма, экстремумы суток, круглые числа.

- L46 `LOOKBACK_MIN = 24 * 60`
- L47 `MIN_HISTORY_MIN = 6 * 60`
- L55 `RECENT_MIN = 30` — Шум меряется по НЕДАВНЕМУ окну, а не по суткам. Волатильность внутри суток не постоянна: у ARBUSDT 4 марта ме…
- L56 `MIN_RECENT_MIN = 10`
- L57 `SHELF_Q = 0.85`
- L58 `ROUND_SPAN = 3.0`
- L61 `minute_series(g)` — Секундная сетка суток -> минутные `(t, high, low, vwap, объём)`.
- L85 `noise_px(H, L, P)` — Обычный ход минутной свечи в ценах — мера шума.
- L99 `burst_px(H, L, lookback=RECENT_MIN)` — Крупнейшая минутная свеча окна — в ценах.
- L126 `shelves(P, V, noise, q=SHELF_Q)` — Полки объёма: цены, где оборот заметно выше окрестного.
- L150 `round_levels(price, noise, span=ROUND_SPAN)` — Круглые числа вокруг цены; шаг — от масштаба самой цены.
- L165 `build(t, H, L, P, V, now_i, prev_day_hl=None, recent_min=RECENT…` — Уровни на момент `now_i`: полки, экстремумы суток, круглые числа.
- L216 `structural_stop(H, L, levels, entry, long, noise, lookback=RECE…` — Стоп за ближайшим экстремумом и за накоплением, а не в долях шума.
- L262 `nearest(levels, kinds, price, tol)` — Ближайший уровень к цене, если он в пределах `tol`.
- L272 `ahead(levels, price, long, min_gap)` — Ближайший уровень впереди — цель. Слишком близкие пропускаются.
- L283 `ahead_worth(levels, price, long, min_gap, ok)` — Ближайший уровень впереди, который **оправдывает риск**.

## research/t4_structure/reentry.py · 239 строк

Замер: отличается ли исход входа, случившегося сразу после стопа?

- L56 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L57 `OUT = os.path.join(HERE, 'out')`
- L60 `load(path)`
- L85 `label(rows, within_min, quiet_min=60)` — Пометить каждую сделку обстоятельствами ЕЁ ВХОДА.
- L112 `wilson(k, n, z=1.96)` — Интервал доли: на малых корзинах обычная ошибка врёт.
- L123 `summarize(rows, name)`
- L143 `main()`

## research/t4_structure/run.py · 474 строк

Замер сделки на структурных уровнях: лента даёт момент, структура — цену.

- L44 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L45 `RESEARCH = os.path.dirname(HERE)`
- L46 `OUT = os.path.join(HERE, 'out')`
- L55 `SYMBOLS = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPU…`
- L59 `START = '2025-03-03'`
- L60 `END = '2025-03-09'`
- L62 `STEP_SEC = 1`
- L63 `WINDOW = 60`
- L64 `VOL_MULTS = (5.0, 10.0)`
- L65 `MOVE_MULT = 0.5`
- L66 `IMB = 0.3`
- L67 `MIN_RRS = (1.5, 2.0, 3.0)`
- L68 `TOUCH_NOISE = 0.5`
- L74 `STOP_NOISES = (1.0, 2.0, 4.0)` — Ширина стопа в долях шума — ось сетки, а не константа. Смоук показал, почему: обычный ход минутной свечи ликв…
- L75 `MAX_HOLD_SEC = 4 * 3600`
- L76 `NULLS_PER_EVENT = 1`
- L77 `TAKER_BP = 5.5`
- L78 `MAKER_BP = 2.0`
- L81 `evaluate(g, i, side, level, stop_px, target_px, min_rr, cost_bp…` — Собрать сделку у структурного уровня.
- L119 `main()`
- L330 `bundle(out_dir, tag, want, trades, candles, cost, a, log)` — Выгрузка для графика — тем же форматом, что читает `chart.py`.
- L376 `report(cfg, rows)`

## research/t4_structure/trend.py · 277 строк

Замер: зависит ли исход сделки от локального тренда в момент входа.

- L55 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L56 `OUT = os.path.join(HERE, 'out')`
- L57 `CACHE = os.path.join(HERE, 'out', 'bars')`
- L58 `DAILY = 'https://data.binance.vision/data/futur…`
- L59 `WINDOWS = (15, 60, 240)`
- L60 `SEED = 20260731`
- L63 `day_bars(symbol, day)` — Минутные бары символа за сутки: `{метка: (открытие, закрытие)}`.
- L95 `load_bars(syms, days)`
- L106 `load_trades(path)`
- L122 `typical_move(bars, win)` — Обычное |изменение| за окно у этого символа — медиана по неделе.
- L141 `trend_at(bars, t, win, typ)` — Знак и величина тренда ДО момента `t`. Только назад.
- L156 `exp_se(rows, key)`
- L166 `median(rows, key)`
- L171 `bucket_of(bars, r, win, typ)` — Корзина сделки: по тренду, против, либо тренда нет.
- L186 `main()`

## research/w1_waves/filter_probe.py · 332 строк

W3 — волновое состояние как фильтр сделок наших моделей.

- L59 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L60 `RESEARCH = os.path.dirname(HERE)`
- L61 `OUT = os.path.join(HERE, 'out')`
- L83 `R = importlib.util.module_from_spec(_spec)`
- L89 `THETA_MULT = 2.0`
- L91 `VECTORS = ('vectors_h5_day.npz', 'vectors_h1_day.…`
- L92 `WAVE_REGIMES = [('wv_leg_age', 'зрелость текущей ноги …`
- L99 `SEED = 20260827`
- L102 `log_(m)`
- L106 `day_hour(day, grid0_ts)` — Час решения дня: ОТКРЫТИЕ его последнего часа, индексом сетки.
- L118 `wave_states(x, theta, queries)` — Пять волновых состояний в заданные часы. Пропуск — NaN.
- L165 `build_wave_columns(cols, log=log_, uni=None)` — Волновые колонки, выровненные со строками матрицы M1.
- L214 `judge(cols, pred, key, log=log_)` — Суд машиной зонда режимов над волновыми состояниями.
- L236 `reading(rows)` — Фраза вывода — из чисел, а не рядом с ними.
- L255 `write_report(path, blocks, meta)`
- L289 `main(argv=None)`

## research/w1_waves/grammar.py · 248 строк

W2 — грамматика волн: ядро мер. Ни загрузки, ни отчёта — их держит `grammar_probe.py`.

- L45 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `GOLDEN = 1.618`
- L51 `IMPULSE_K = 5`
- L52 `CONTRACT_K = 4`
- L55 `contiguous(w)` — Ноги идут встык: конец каждой — начало следующей.
- L66 `windows(lg, k=IMPULSE_K)` — Скользящие окна из k подряд идущих ног: (индекс первой, окно).
- L76 `impulse_stats(w)` — Правила импульса и родственные величины окна из пяти ног.
- L111 `valid_impulse(st)`
- L115 `near_share(vals, target, half=0.05)` — Доля значений в ОТНОСИТЕЛЬНОЙ полосе ±half вокруг цели.
- L128 `contractions(lg, k=CONTRACT_K)` — Сжатия: k подряд строго убывающих ног, с окружением для исхода.
- L155 `subdivision(coarse_lg, fine_piv)` — Дробление: сколько мелких ног внутри каждой крупной.
- L171 `leg_queries(lg, need=IMPULSE_K)` — Сырьё для поиска по структуре: признаки, цель, момент.
- L194 `knn_ic(F, Y, C, S, k=50, guard=720, rng=None, block=128, max_q=…` — Предсказывает ли структура последних ног следующую ногу.

## research/w1_waves/grammar_probe.py · 532 строк

W2 — зонд грамматики волн: прогон, суррогаты, свод, отчёт.

- L39 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L40 `RESEARCH = os.path.dirname(HERE)`
- L41 `OUT = os.path.join(HERE, 'out')`
- L56 `THETAS = (1.0, 2.0, 3.0)`
- L57 `WARM_DIFFS = 1440`
- L58 `MIN_MEAS_H = 24 * 90`
- L59 `BOOT = 5`
- L61 `KNN_THETAS = (1.0, 2.0)`
- L62 `KNN_MAX_Q = 30000`
- L63 `FIB31 = (1.0, G.GOLDEN, 2.618)`
- L64 `FIB51 = (0.618, 1.0, G.GOLDEN)`
- L68 `M_SHARE = 0.02` — Запасы сравнения с суррогатом. Объявлены до прогона: разница мельче запаса не читается ни в чью пользу.
- L69 `M_RHO = 0.02`
- L70 `M_FIB = 0.005`
- L71 `M_SUB = 0.2`
- L72 `M_CONT = 0.02`
- L73 `M_KNN = 0.01`
- L75 `SEED = 20260826`
- L78 `log_(m)`
- L82 `own_theta(x, warm=WARM_DIFFS)` — σ символа по его первым 60 суткам и индекс начала замера.
- L100 `make_surr(x, rng)` — Суррогатный ряд: те же приращения, порядок разбит сутками.
- L112 `new_acc()`
- L119 `collect(d, lg)` — Все оконные меры одного ряда ног — в накопитель.
- L143 `share(v)`
- L147 `rho_pairs(pairs)`
- L156 `summarize(d)` — Свод накопителя одной (θ, сторона)-ячейки в числа отчёта.
- L187 `CLAIMS = (('импульсных окон больше', lambda r, s…`
- L213 `fmt(v, digits=3)`
- L218 `sh(v)`
- L222 `write_report(path, res, sub, knn, meta)`
- L405 `main(argv=None)`

## research/w1_waves/probe.py · 816 строк

W1 — зонд волнового анализа: повторяются ли волны и платит ли это.

- L82 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L83 `RESEARCH = os.path.dirname(HERE)`
- L84 `OUT = os.path.join(HERE, 'out')`
- L97 `STEP_SEC = 3600`
- L98 `STEP_H = 1`
- L99 `WINDOWS = (12, 24, 48, 168)`
- L100 `HORIZONS = (1, 4, 12, 24)`
- L101 `K = 50`
- L102 `MIN_NB_SHARE = 0.2`
- L104 `POOL = 20000` — иначе предсказания нет вовсе
- L105 `POOL_DAYS = 365`
- L106 `QUERY_EVERY_H = 12`
- L107 `MIN_CROSS = 50`
- L108 `SIM_BANDS = ((0.5, 0.7), (0.7, 0.8), (0.8, 0.9), (0…`
- L111 `THETAS = (1.0, 2.0, 3.0)` — Зигзаг: порог разворота в суточных сигмах САМОГО символа.
- L112 `BOOT = 20`
- L113 `BLOCK_H = 24`
- L114 `MIN_HOURS_ZZ = 24 * 90`
- L116 `ROUND_COST_BP = 11.0`
- L118 `START = '2023-01-01'`
- L119 `END = '2026-06-01'`
- L120 `MIN_SHARE = 0.9`
- L121 `SEED = 20260825`
- L122 `BLOCK_Q = 1024`
- L123 `MEM_SHARE = 0.5`
- L126 `log_(m)`
- L130 `free_mb()` — Доступная память машины. Ноль — значит не спросили, а не «нет».
- L142 `memory_plan(n_sym, n_h, log=log_)` — Сколько нужно и сколько есть — ДО счёта, а не после падения.
- L165 `grid(start, end)`
- L173 `quarters(start, end)` — Границы кварталов тестовой эры: пул строится заново на каждый.
- L187 `load_prices(symbols, times, interval, log=log_)` — Логарифмические цены и маски годности. Пустая матрица — отказ.
- L215 `excess_forward(L, h, min_cross=MIN_CROSS)` — Избыточная доходность вперёд: сверх РАВНОВЗВЕШЕННОЙ кросс-секции.
- L237 `paths(L, rows, cols, W)` — Сырые пути `W+1` баров, кончающиеся в своей колонке.
- L255 `sample_pool(L, ok_cols, t_lo, t_hi, W, rng, want=POOL)` — Пул форм из ПРОШЛОГО: строки-символы, колонки-времена.
- L279 `_median_of(nb, n, g)` — Медиана будущего соседей — только там, где соседей достаточно.
- L297 `cell_key(w, h)`
- L301 `section_stats(pred, actual, rev, sim, acc, w, h)` — Одно сечение: IC, спред дециля, нуль и контроль возврата.
- L351 `run_knn(L, times, symbols, rng, log=log_)` — Прочитка 1: повторяется ли форма со смыслом.
- L416 `sigma_hour(L, lo, hi)` — Часовая σ приращений по окну ПЕРЕД замером — по символу.
- L427 `run_zigzag(L, times, symbols, rng, log=log_)` — Прочитка 2: похожа ли структура ног на случайное блуждание.
- L504 `med(v)`
- L513 `DECILE_K = 3.51` — Удвоенное среднее нормальной величины в хвосте 10 % — множитель, по которому спред длинно-короткого дециля вы…
- L516 `ic_break_even(sigma, cost_bp=None)` — Какой IC вообще способен окупить круг издержек в этой ячейке.
- L535 `cells_table(acc, acc0)`
- L561 `write_report(path, rows, zz, meta)`
- L749 `main(argv=None)`

## research/w1_waves/waves.py · 328 строк

W1 — ядро волнового зонда: форма и зигзаг.

- L52 `MAX_GAP = 6` — Пропусков подряд больше — зигзаг начинается заново. Число объявлено до прогона: на часовой сетке шесть часов…
- L56 `MIN_PATH_SD_BP = 5.0` — Путь, весь размах которого меньше этого, формой не считается. Пять базисных пунктов на сутки часовых баров —…
- L61 `FIB_LEVELS = (0.382, 0.5, 0.618, 0.786, 1.0, 1.618)` — Уровни Фибоначчи и полуширина полосы, в которой считается попадание. Объявлены ДО прогона: подобрать ширину п…
- L62 `FIB_BAND = 0.02`
- L65 `zigzag(x, theta, max_gap=MAX_GAP)` — Причинный зигзаг: подтверждённые развороты по порогу `theta`.
- L127 `_gap_inside(x, i0, i1, max_gap)` — Есть ли внутри отрезка разрыв записи длиннее `max_gap` баров.
- L140 `legs(x, piv, max_gap=None)` — Ноги и коэффициенты отката по подтверждённым разворотам.
- L182 `fib_shares(ratios, levels=FIB_LEVELS, band=FIB_BAND)` — Доля откатов, попавших в полосу вокруг каждого уровня.
- L198 `block_bootstrap(d, block, rng)` — Суррогат приращений: те же значения, порядок разбит блоками.
- L227 `znorm(X, min_sd_bp=MIN_PATH_SD_BP)` — Формы: уровень снят, масштаб снят, строки единичной длины.
- L256 `top_neighbours(Q, POOL, k, block=2048, forbid=None)` — `k` ближайших по форме из прошлого: индексы и сходство.
- L298 `spearman(a, b)` — Ранговая корреляция по конечным парам. NaN, если пар меньше трёх.
- L314 `_rank(v)` — Ранги со средним для совпадений: ничья не вправе давать порядок.

## research/z1_screen/screen.py · 1241 строк

Z1 — скрин закономерностей: машина, которая сама перебирает УСЛОВИЯ по записанным данным и меряет, предсказыв…

- L79 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L80 `RESEARCH = os.path.dirname(HERE)`
- L81 `OUT = os.path.join(HERE, 'out')`
- L88 `STEP_MIN = 1`
- L89 `STEP_SEC = 60`
- L90 `HORIZONS = (5, 15, 60, 240)`
- L91 `GUARD_MIN = 60`
- L92 `MIN_CROSS = 50`
- L93 `DEDUP_MIN = 60`
- L102 `PERMS = 100` — Единица наблюдения — временнáя КОРЗИНА длиной в горизонт, а не событие и не «эпизод по разрыву». Причина ариф…
- L103 `SEED = 20260824`
- L104 `ROUND_COST_BP = 11.0`
- L111 `NEUTRAL_COST_BP = 2 * ROUND_COST_BP` — Превышение над кросс-секцией есть PnL рыночно-нейтральной книги: наша нога плюс хедж об остальное сечение. Зн…
- L112 `WARM_DAYS = 2`
- L113 `MIN_EVENTS = 30`
- L114 `MIN_BUCKETS = 50`
- L121 `CHUNK = 200` — Планка считается по Z, а не по базисным пунктам. Пилот показал, почему: ячейка на 34 событиях и 16 корзинах д…
- L124 `log_(msg)`
- L128 `month_span(mon)`
- L135 `grid(a, b)`
- L140 `daily_units(symbols, mon, log=log_)` — Собственные единицы символа по КАЖДЫМ суткам: шум и медианы.
- L184 `unit_rows(symbols, times, units)` — Единицы ПРОШЛЫХ суток, разложенные по минутам сетки.
- L212 `back_ret(P, w)` — Доходность за `w` минут НАЗАД: известна в момент `t`.
- L221 `fwd_ret(P, h)` — Ход ВПЕРЁД от входа: вход по открытию следующего бара.
- L237 `cross_stat(F, cols, rows, how='median')` — Одновременная кросс-секция с исключением своих событий.
- L281 `roll_sum(X, w)` — Сумма за `w` минут, кончающаяся на ПРОШЛОМ баре.
- L298 `since_shock(z, thr=2.0, cap=1440)` — Минут с последнего собственного шока |z_15| >= thr, с потолком.
- L309 `primitives(P, QV, TR, TB, U, hi_prev, lo_prev, btc_row)` — Все примитивы разом. Возвращает словарь матриц символ × минута.
- L347 `build_conditions()`
- L443 `CONDITIONS = build_conditions()`
- L446 `dedup_rows(hit, dedup_min=DEDUP_MIN)` — Одно срабатывание на серию: обвал длится десятки минут.
- L467 `NULL_CAP = 3000`
- L468 `BUCKET_QUOTA = 100`
- L477 `month_units(symbols, mon, times, log=log_)` — Матрицы собственных единиц символа плюс вчерашний диапазон.
- L558 `age_matrix(symbols, times, uni)` — Возраст листинга в сутках — из справочника универсума.
- L572 `OI_PUBLISH_SEC = 300`
- L575 `oi_matrices(symbols, times)` — Изменение открытого интереса за 15 и 60 минут (ряд с 2024).
- L607 `run_length_gap(fin)` — Сколько минут подряд не было сделок ПЕРЕД текущей минутой.
- L623 `since_resume(fin)` — Минут с возобновления торгов после перерыва (потолок — сутки).
- L637 `base_prims(P, U, uni, symbols, times)` — Примитивы, нужные почти всем группам, — держатся в памяти.
- L675 `group_prims(group, P, U, prim, symbols, times, uni, log=log_)` — Примитивы конкретной группы: материализуются и освобождаются.
- L699 `volume_prims(P, U, prim, rows_slice, symbols, times, log=log_)` — Объём, размер сделки и доля агрессивных покупок — по куску имён.
- L725 `collect_events(P, U, prim, symbols, times, uni, own, log=log_)` — События по всем условиям: словарь имя-условия → (строки, колонки).
- L772 `CONDS_BY_NAME = {}`
- L777 `measure(events, P, times, acc, rng, log=log_, conds_by_name=Non…` — Превышение по ячейкам, свёрнутое ДО корзин прямо в месяце.
- L894 `bucket_groups(ep)` — Порядок и границы корзин — считаются ОДИН раз на ячейку.
- L908 `med_by_groups(V, order, edges)` — Медиана по корзинам, затем медиана по корзинам-медианам.
- L927 `class warnings_ignored` — Пустая медиана по корзине даёт предупреждение, а не ошибку.
  - L930 `warnings_ignored.__enter__(self)`
  - L938 `warnings_ignored.__exit__(self, *a)`
- L943 `med_by_groups_all(V, order, edges)` — Медианы по КАЖДОЙ корзине, без свёртки в одно число.
- L954 `med_by_episode(v, ep)`
- L962 `summarize(acc)` — Сводка по ячейкам и семейственная планка нуля.
- L1034 `verdict_of(c, null)` — Вердикт ячейки. Четыре условия, и все объявлены до прогона.
- L1056 `write_report(path, cells, null, meta)`
- L1142 `publish(msg)`
- L1150 `months_between(start, end)`
- L1160 `run(start, end, symbols=None, log=log_)`
- L1194 `main(argv=None)`

## research/z2_book/bench_ladder.py · 283 строк

Z2: цена разбора ЛЕСЕНКИ — замер на живых строках записи.

- L40 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L41 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L50 `N_SYM = 12`
- L51 `N_LINES = 4000`
- L52 `WINDOW_S = 60`
- L58 `OVERHEAD = 2.5` — Наблюдённое отставание живого прохода от чистой арифметики разбора. Взято не с потолка: D1 прочитал 12 суток…
- L60 `_LAD = re.compile('"b":\\[(.*?)\\],"a":\\[(.*?…`
- L63 `log_(m)`
- L67 `ladder(line)` — Разбор ЛЕСЕНКИ: обе стороны как массивы «цена, размер».
- L87 `sample_lines(day, book=None, n_sym=N_SYM, n_lines=N_LINES, log=…` — Сырые строки живой записи: по одному часу у нескольких символов.
- L118 `bench(fn, lines, cap=2000)` — Микросекунды на строку. Возвращает None, если разбор не прошёл.
- L134 `snaps_of_day(day, store=None)` — Снимки за сутки: сколько всего и сколько в минуте НА ИМЯ.
- L153 `measure(day, book=None, store=None, n_sym=N_SYM, n_lines=N_LINE…`
- L175 `_med(v)`
- L179 `write_report(res, path=None, log=log_)`
- L252 `publish(msg)`
- L257 `main(argv=None)`

## research/z2_book/bookfeat2.py · 271 строк

Z2 — признаки СОБСТВЕННОЙ записи стакана, сведённые по минутам.

- L57 `BAND = '0.0025'` — Полоса глубины, по которой считается выедание. Узкая (±0.05 %) у плотных имён вырождается — у BTCUSDT все пол…
- L63 `FOLD_FIELDS = ('mid_open', 'mid_close', 'mid_hi', 'mi…` — Состав свёртки и его ПОРЯДОК. Одно определение на всех: минутный склад хранит поля этим порядком, скрин берёт…
- L69 `_num(line, key, start=0)` — Число по ключу в кавычках. Быстрее json.loads в разы.
- L94 `_NUM = '(-?[\\d.eE+-]+)'` — Скаляры снимка лежат по КРАЯМ строки: `bid/ask/upd` в первой сотне байт, `reach/bq/aq/t` — в последних двухст…
- L95 `_HEAD = re.compile('"ts":' + _NUM + '.*?"bid":'…`
- L98 `_TAIL = re.compile('"reach_b":' + _NUM + ',"rea…`
- L102 `HEAD_SPAN = 300`
- L103 `TAIL_SPAN = 400`
- L106 `snap_line(line)` — Снимок: момент наблюдения и скаляры книги, разбор по краям.
- L123 `snap_line_slow(line)` — Снимок: момент наблюдения и скаляры книги.
- L151 `trade_line_px(line)` — Принт: момент, сторона агрессора, ЦЕНА, размер.
- L166 `trade_line(line)` — Принт: момент, сторона агрессора, нотионал.
- L172 `minute_of(t, t0)`
- L176 `fold(snaps, trades, t0, n_min)` — Свести символо-час к минутам. Обе последовательности — по времени.
- L265 `_med(v)`

## research/z2_book/fold.py · 912 строк

Z2 — минутный склад записи стакана.

- L66 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L67 `RESEARCH = os.path.dirname(HERE)`
- L74 `BOOK = os.path.join(RESEARCH, 'b1_book', 'out'…`
- L75 `TRADES = os.path.join(RESEARCH, 'b1_book', 'out'…`
- L76 `STORE = os.path.join(HERE, 'out', 'store')`
- L77 `MIN_PER_DAY = 1440`
- L83 `FOLD_VERSION = 1` — Версия арифметики свёртки. Меняется вместе с `bookfeat2.fold`, с полосой глубины или с составом полей. Склад…
- L90 `FOLDERS = {}` — Реестр сворачивателей. Машинерия склада — обход суток, состояние с диска, параллельность, отчёт, публикация —…
- L93 `register_folder(name, module, day_fn, fields, store, version=1,…` — Объявить сворачиватель. `mins_field` — поле, по которому считаются годные символо-минуты: у книги это `mid_op…
- L105 `folder(kind=None)` — Сворачиватель по имени; без имени — книжный, как было.
- L110 `folder_store(spec)` — Каталог склада разрешается В МОМЕНТ ВЫЗОВА, а не на импорте.
- L129 `log_(m)`
- L133 `symbols(root=None)`
- L141 `day_bounds(day)`
- L146 `hours_of_day(day)`
- L152 `day_is_closed(day, now=None)` — Сутки годны к свёртке, только когда их конец уже в прошлом.
- L158 `symbol_day(sym, day, book=None, trades=None)` — Минутные признаки одного символа за сутки. Пропуск — это None.
- L180 `_row(got, fields=None)` — Словарь списков -> матрица (поле × минута) float32.
- L192 `_JOB = {}`
- L195 `_init(book, trades, kind=None)`
- L199 `_one(arg)`
- L213 `fold_day(day, syms=None, jobs=1, book=None, trades=None, store=…` — Свернуть сутки на склад. Возвращает 'ok' / 'есть' / причину отказа.
- L289 `_progress(day, done, n, have, t_start, log, every=50)`
- L297 `_head(path, names=False)` — Заголовок суток со СКЛАДА: версия, имена, объём — с диска.
- L317 `has_record(sym, day, book=None)` — Есть ли у имени сырьё за эти сутки — хоть один часовой файл.
- L333 `day_gap(day, store_names, syms=None, book=None)` — Имена, у которых за эти сутки ЕСТЬ сырьё и НЕТ свёртки.
- L346 `partial_days(st, syms=None, book=None, store=None)` — Сутки на складе, свёрнутые УЖЕ запрошенного: день -> сколько имён.
- L366 `scan(store=None)` — Состояние склада, прочитанное С ДИСКА, а не из дельты прогона.
- L384 `read_day(day, syms, fields=None, store=None, log=log_, version=…` — Матрицы «символ × минута» со склада, или None — читайте сырьё.
- L429 `days_with_records(book=None, syms=None)` — Какие сутки вообще есть в СЫРЬЕ — по именам часовых файлов.
- L445 `write_manifest(store=None, log=log_)` — Сводка склада ВЫВОДИТСЯ из обхода файлов, а не из прогона.
- L472 `FULL_DAY = 0.95` — Полные сутки и годный состав. Числа объявлены здесь, а не в тексте отчёта: порог, живущий словом в прозе, одн…
- L473 `THIN_ROWS = 100`
- L476 `coverage(head)` — Доля заполненных символо-минут: полные ли это сутки.
- L487 `calendar_gaps(days)` — Календарные сутки внутри окна записи, которых в СЫРЬЕ нет вовсе.
- L503 `density(path, log=log_)` — Медиана снимков в минуте за сутки — ПРЯМАЯ мера прорежения записи.
- L526 `HOURS_BACK = 7`
- L527 `HOUR_DEV = 0.2`
- L530 `_med(v)` — Медиана без дефекта `sorted(x)[n // 2]`.
- L547 `hour_series(path, field='snaps', agg='med_sym', log=log_)` — Медиана поля ПО ЧАСАМ суток.
- L588 `hour_density(path, log=log_)` — Снимков в минуте по часам — частный случай `hour_series`.
- L593 `hour_spread(rows)` — Размах ОДНОГО И ТОГО ЖЕ часа по суткам, в долях его медианы.
- L611 `hour_table(store, days, back=HOURS_BACK, log=log_)` — Сетка «сутки × час» за последние `back` суток плюс отклонения.
- L651 `full_days(st)` — Сутки, годные к замеру: полные по времени И широкие по составу.
- L664 `write_report(path=None, store=None, book=None, syms=None, log=l…` — Отчёт о состоянии склада — ФАЙЛОМ, который уезжает в git.
- L847 `publish(msg)` — Публикация — ЧАСТЬ прогона, а не отдельный шаг (урок `width.py`).
- L867 `main(argv=None)`

## research/z2_book/probe.py · 546 строк

Z2 — скрин закономерностей по СОБСТВЕННОЙ записи стакана.

- L52 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L53 `RESEARCH = os.path.dirname(HERE)`
- L54 `OUT = os.path.join(HERE, 'out')`
- L66 `BOOK = F.BOOK` — Пути, склад и свёртка живут в `fold`, здесь только имена для вызова: тесты подменяют их, поэтому они передают…
- L67 `TRADES = F.TRADES`
- L68 `STORE = F.STORE`
- L69 `MIN_PER_DAY = F.MIN_PER_DAY`
- L70 `HORIZONS = (1, 5, 15, 60)`
- L71 `MIN_SNAPS = 30`
- L72 `NORM_MIN_MIN = 600`
- L75 `log_(m)`
- L79 `symbols(root=BOOK)`
- L87 `symbol_day(sym, day, log=log_)` — Минутные признаки одного символа за сутки. Пропуск — это None.
- L95 `FIELDS = ('mid_open', 'spread', 'depth_b', 'dept…` — Из восемнадцати полей свёртки скрину нужны пятнадцать. Список — подмножество `B.FOLD_FIELDS` и проверяется те…
- L100 `PROGRESS_EVERY = 50`
- L103 `day_matrices(syms, day, log=log_, use_store=True)` — Матрицы «символ × минута» за сутки плюс ширина записи числом.
- L132 `_raw_matrices(syms, day, log=log_)` — Тот же день, собранный чтением СЫРЬЯ. Запасной путь склада.
- L154 `norms(prev)` — Собственные нормы символа по ВЧЕРАШНИМ суткам.
- L176 `primitives(M, N)` — Признаки в собственных единицах символа. Нормы — вчерашние.
- L206 `build_conditions()` — Пространство объявляется ЦЕЛИКОМ здесь и после прогона не растёт.
- L260 `CONDITIONS = build_conditions()`
- L261 `CONDS_BY_NAME = {}`
- L266 `collect_events(P, prim, times, log=log_)` — События по всем условиям: имя триггера → (строки, колонки).
- L285 `side_drift(cells)` — Снос по стороне: при контроле СРЕДНИМ он обязан быть около нуля.
- L305 `write_report(path, cells, null, drift, meta)`
- L410 `days_between(start, end)`
- L420 `store_note(days, args)` — Откуда читались сутки — со склада или из сырья.
- L434 `start_day(asked, have_days, use_store=True, log=log_)` — С каких суток начинать замер.
- L465 `main(argv=None)`

## research/z3_ladder/fold_ladder.py · 359 строк

Z3: катящийся склад лесенки — проход по сырью, свёртка к минуте.

- L35 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L36 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L47 `STORE = os.path.join(HERE, 'out', 'store')`
- L48 `VERSION = 1`
- L51 `log_(m)`
- L55 `peak_rss_mb()` — Пик собственной памяти, МБ — по факту, а не по оценке.
- L61 `mem_line()` — Сколько памяти доступно машине прямо сейчас, словами.
- L78 `snap_full(line)` — Снимок целиком, вместе с лесенкой.
- L94 `_read(dirpath, hour, parse)`
- L101 `symbol_day(sym, day, book=None, trades=None)` — Минутные потоки по уровням одного символа за сутки.
- L150 `trades_between(trs, j, lo, hi)` — Принты интервала `(lo, hi]` и новое положение указателя.
- L168 `fold_chunk(acc, snaps, trs, t0, prev=None, n_min=None)` — Досчитать пары снимков в накопители минут; вернуть хвост.
- L193 `close_day(acc, n_min=None)` — Накопители минут -> словарь списков по полям.
- L206 `fold_symbol(snaps, trs, t0, n_min=None)` — Свернуть снимки и ленту одного символа к минутам — сутки целиком.
- L225 `write_report(path=None, store=None, log=log_)` — Состояние ладдерного склада — файлом, который уезжает в git.
- L296 `publish(msg)`
- L301 `main(argv=None)`

## research/z3_ladder/ladder.py · 236 строк

Z3: потоки по ЦЕНОВЫМ УРОВНЯМ — ядро меры.

- L58 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L59 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L65 `MAX_DT = 3.0`
- L66 `MIN_PAIRS = 20`
- L68 `FIELDS = ('vis_b', 'vis_a', 'eat_b', 'eat_a', 'c…`
- L73 `side_flows_slow(prev, cur, traded)` — Потоки одной стороны через словари — образцовая реализация.
- L110 `_monotone(levels)` — Направление лесенки: 1 — по возрастанию, −1 — по убыванию, 0 — не монотонна.
- L125 `side_flows(prev, cur, traded)` — Потоки одной стороны между двумя снимками.
- L178 `pair_flows(prev, cur, trades)` — Потоки обеих сторон плюс ход середины между двумя снимками.
- L201 `minute_accum()` — Пустой накопитель минуты. Ноль пар означает ПРОПУСК.
- L206 `add_pair(acc, fl)` — Добавить пару снимков в накопитель минуты.
- L224 `close_minute(acc)` — Итог минуты: пропуск, если пар меньше `MIN_PAIRS`.

## research/z3_ladder/screen3.py · 653 строк

Z3 — скрин по лесенке: снятие, смерть и восполнение КОНКРЕТНЫХ цен.

- L54 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L55 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L68 `OUT = os.path.join(HERE, 'out')`
- L69 `STORE = os.path.join(HERE, 'out', 'store')`
- L73 `HORIZONS = P2.HORIZONS` — Горизонты те же, что у Z2: лесенка обязана быть ЧИСТОЙ версией той же меры, и сравнивать их можно только на о…
- L78 `MIN_PAIRS = 30` — Порог ЗАМЕРА, а не склада: минута с малым числом пар снимков — пропуск, а не наблюдение. Склад хранит `pairs`…
- L83 `NORM_MIN_MIN = 120` — Норма символа считается по ВЧЕРАШНИМ суткам и только там, где вчера было хотя бы столько минут: норма по тем…
- L86 `log_(m)`
- L90 `day_ladder(syms, day, log=log_)` — Матрицы лесенки за сутки со своего склада. Нет склада — None.
- L104 `norms(prev)` — Собственные нормы символа по вчерашней лесенке.
- L124 `price_moves(mid)` — Ход самой цены за минуту — БЕЗ единого взгляда в лесенку.
- L139 `primitives(L, N, mid=None)` — Признаки лесенки в долях показанного — и в разах от своей нормы.
- L181 `build_conditions()` — Пространство объявляется ЦЕЛИКОМ здесь и после прогона не растёт.
- L290 `twin_of(name)` — Имя условия для ДРУГОЙ стороны книги, или None.
- L308 `CONDITIONS = build_conditions()`
- L309 `CONDS_BY_NAME = {}`
- L314 `collect_events(P, prim, log=log_)` — События по всем условиям: имя триггера → (условие, строки, колонки).
- L333 `store_days(store=None)` — Сутки, которые ЕСТЬ на складе лесенки, по диску.
- L338 `stats(syms, days, log=log_)` — Распределение самих величин — БЕЗ единого взгляда на исходы.
- L393 `write_report(path, cells, null, drift, meta)`
- L508 `main(argv=None)`

## bot/sverka.py · 272 строк

Сверка: каждая сделка бота против Python-счёта, до цента.

- L30 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L31 `REPO = os.path.dirname(HERE)`
- L36 `CENT = 0.005`
- L37 `EXACT = 1e-09`
- L40 `read_jsonl(path)` — Строки файла; оборванный хвост пропускается — его допишут.
- L62 `read_journal(jdir)` — Журнал бота: сутки по возрастанию, дубли по номеру сняты.
- L86 `bot_trades(recs)` — Сделки и отказы из журнала.
- L116 `book_mode(s8)` — Режим книги — из её манифеста, как у Rust-ядра.
- L135 `py_trades(s8, arm, capital, table, now)` — Правда Python-стороны — тем же конвейером, что страница.
- L155 `main()`

## bot/src/check.rs · 200 строк

Сторож исполнения: инварианты, которые обязаны держаться всегда.

- L31 `verify_journal` — Сколько часов позиция живёт ЗАКОННО — по книге, которую ведёт этот журнал. Путь к книге лежит в маркере источ…
- L50 `hold_from_journal`
- L62 `struct CheckOpts`
- L71 `impl Default for CheckOpts`
  - L72 `CheckOpts::default`
- L78 `struct CheckReport`
- L89 `verify` — Проверить состояние против журнала. `st` обязан быть выведен из этих же `records` — сторож пересчитывает касс…

## bot/src/daemon.rs · 316 строк

Демон: проход тени по кругу, сторож после каждого прохода, статус

- L26 `struct SverkaCfg`
- L33 `struct DaemonCfg`
- L47 `struct SverkaStatus`
- L55 `struct PassSummary`
- L63 `impl From`
  - L64 `From::from`
- L76 `struct Status`
- L97 `struct TickMemory`
- L104 `tick` — Один такт: тень → сторож → сверка (по расписанию) → статус на диск.
- L217 `run_sverka`
- L272 `write_status` — Статус — атомарно: обрыв записи не оставляет странице огрызка, который разобрался бы как «бот молчит» при жив…
- L285 `run` — Вечный цикл: такт, лог-строка, сон. Убивается сигналом; журнал write-ahead, поэтому обрыв в любом месте стоит…

## bot/src/engine.rs · 640 строк

Движок тени: те же сделки, что у Python-счёта, своим счётом.

- L28 `struct BookMode`
- L43 `book_rules_version` — Версия правил книги из её манифеста; `None`, если книга правил не объявляет (книги горизонтов) или манифеста…
- L63 `fresh_journal_on_rules_change` — Журнал — запись ОДНОЙ книги. Сменились правила книги (цикл отставил её в архив и начал заново) — журнал обяза…
- L113 `book_mode`
- L143 `struct Cfg`
- L156 `struct PassReport`
- L166 `enum EngineError`
- L171 `impl From`
  - L172 `From::from`
- L176 `impl From`
  - L177 `From::from`
- L181 `impl Display for EngineError`
  - L182 `EngineError::fmt`
- L190 `side_str`
- L198 `shadow` — Один проход тени. Возвращает отчёт и состояние ПОСЛЕ прохода.
- L638 `default_fees_path` — Умолчание для пути к таблице ставок — та же выгрузка A1, что читает Python-счёт. Не копия таблицы, а тот же ф…

## bot/src/events.rs · 140 строк

События журнала — единственное, что ядро запоминает.

- L19 `enum Side`
- L31 `enum Event`
- L115 `impl Event`
  - L117 `Event::at_ms` — Момент события — по нему журнал режется на сутки.
- L136 `struct Record`

## bot/src/journal.rs · 310 строк

Журнал: append-only файл событий, суточная ротация, честное чтение.

- L27 `struct ReadReport`
- L38 `enum JournalError`
- L54 `impl From`
  - L55 `From::from`
- L60 `impl Display for JournalError`
  - L61 `JournalError::fmt`
- L87 `struct Journal` — Пишущая сторона. Читателей может быть сколько угодно, писатель один.
- L97 `impl Journal`
  - L100 `Journal::open` — Открыть журнал в каталоге; номер продолжается с найденного, а не с нуля — иначе рестарт раздвоил бы нумерацию.
  - L113 `Journal::append` — Записать событие: сначала строка с fsync, потом действие у вызывающего (write-ahead). Возвращает присвоенный…
- L147 `read_all` — Прочитать весь журнал каталога: сутки по возрастанию, внутри — по номеру; дубли сняты, противоречия и порча н…
- L242 `plain_days` — Простые (несжатые) сутки каталога.
- L259 `compress_day` — Сжать сутки целиком и атомарно: tmp → fsync → rename → удалить исходник. Обрыв на любом шаге не теряет данных…
- L274 `read_gz`
- L283 `utc_day` — Сутки UTC по метке в миллисекундах: `YYYY-MM-DD`. Календарь — алгоритм civil_from_days, чтобы не тянуть chron…
- L298 `mod tests`
  - L302 `calendar_matches_known_dates`

## bot/src/ladder.rs · 1599 строк

Исполнитель книг Ladder (спека 15 §10a, этапы L2–L3).

- L49 `struct Rung`
- L63 `struct Intent`
- L100 `struct Rest`
- L113 `struct LPos`
- L167 `impl LPos`
  - L168 `LPos::long`
  - L171 `LPos::avg`
  - L178 `LPos::n`
  - L190 `LPos::floor_px` — Пол на текущей глубине — на той же ДОЛЕ от средней, что у бумаги. Намерение несёт пол абсолютной ценой от цен…
  - L195 `LPos::liq_px`
  - L200 `LPos::rebase`
  - L207 `LPos::take_px` — Цель от ТЕКУЩЕЙ средней: `avg × (1 ± доля)`, округление внутрь.
- L227 `struct LState`
- L245 `struct LadderCfg`
- L250 `impl LadderCfg`
  - L251 `LadderCfg::intents`
  - L254 `LadderCfg::events`
  - L257 `LadderCfg::state`
  - L260 `LadderCfg::status`
  - L263 `LadderCfg::kill`
  - L266 `LadderCfg::no_entries`
  - L269 `LadderCfg::resume`
  - L275 `LadderCfg::stop` — Мягкая остановка: процесс выходит МЕЖДУ тактами, состояние сохранено (деплой и перевод подписки в сухой режим…
  - L278 `LadderCfg::pid`
- L285 `claim_pid` — Второй исполнитель на ту же подписку делил бы одни позиции и удваивал заявки: живой pid в файле с процессом `…
- L302 `struct LTick`
- L310 `struct Ladder`
- L327 `mode`
- L335 `read_jsonl`
- L344 `impl Ladder`
  - L345 `Ladder::open`
  - L374 `Ladder::event`
  - L395 `Ladder::pos_fields`
  - L407 `Ladder::save`
  - L416 `Ladder::status_json`
  - L468 `Ladder::write_status`
  - L481 `Ladder::terminal` — Окончательный ли статус заявки площадки.
  - L488 `Ladder::settled` — Статус заявки — до окончательного, не дольше `SETTLE_READS` чтений через `SETTLE_SLEEP_MS`. Последнее прочита…
  - L500 `Ladder::instrument`
  - L512 `Ladder::place`
  - L552 `Ladder::tick`
  - L602 `Ladder::pos_idx` — Индекс позиции для запросов позиции: хедж — 1/2 по стороне.
  - L611 `Ladder::stop_target` — Уровень стопа: пол, округлённый наружу (не раньше правила).
  - L619 `Ladder::ensure_stops`
  - L693 `Ladder::new_intents`
  - L705 `Ladder::reject`
  - L716 `Ladder::enter`
  - L965 `Ladder::place_rungs`
  - L1012 `Ladder::place_take` — Цель reduceOnly на всё открытое количество от текущей средней.
  - L1050 `Ladder::ensure_takes`
  - L1067 `Ladder::delta` — Учитывает приращение исполнения лежащей заявки по её статусу. Возвращает (приращение кол-ва, цена приращения,…
  - L1082 `Ladder::apply_rung_fill`
  - L1107 `Ladder::apply_exit_fill` — Частичный или полный выход: деньги и количество.
  - L1123 `Ladder::finish` — Позиция закрыта: событие исхода, реализованное, снятие рунгов.
  - L1170 `Ladder::discover_fills` — Исполнения лежащих заявок, ушедших из списка открытых.
  - L1190 `Ladder::poll_sym` — Опрос заявок одного имени: `open` — список открытых (опрашиваются только ушедшие из него); None — опрашиваютс…
  - L1251 `Ladder::replace_take` — После рунга цель переезжает: старая снимается (с учётом того, что успела исполниться), новая ставится от ново…
  - L1270 `Ladder::reconcile`
  - L1385 `Ladder::check_exits`
  - L1437 `Ladder::exit_intent`
  - L1459 `Ladder::close` — Закрытие: снять рунги и цель (учтя успевшее исполниться), затем reduceOnly-IOC с потолком 100 б.п. Недоисполн…
- L1541 `wall_ms`
- L1563 `venue_max_lev` — Предел плеча площадки из отказа 110013 («... gt maxLeverage [2000] by risk limit» — сотые доли): `None`, если…
- L1573 `run_loop` — Цикл демона: такт раз в `interval_sec`.

## bot/src/lib.rs · 12 строк

Исполнительное ядро (спека 09). Этап E1: журнал и состояние.


## bot/src/live.rs · 1921 строк

Живой исполнитель — этапы X1–X3 спеки 12.

- L63 `struct Instrument`
- L72 `struct OrderStatus`
- L85 `struct ExchPos`
- L98 `struct Resting`
- L106 `trait Exchange`
  - L107 `best_prices`
  - L108 `open_orders`
  - L110 `set_leverage` — Плечо 1× — спека 12 §2; отказ не блокирует вход, но пишется.
  - L111 `instrument`
  - L113 `place_limit`
  - L123 `cancel`
  - L124 `order_status`
  - L125 `positions`
  - L126 `wallet_usdt`
  - L130 `closed_pnl` — Реализованный результат закрытых позиций имени за окно: (момент мс, деньги $). Деньги сделки, закрытой мимо и…
  - L140 `place_limit_idx`
  - L158 `tickers` — Котировки всех имён одним запросом; умолчание — по одному.
  - L167 `set_stop` — Стоп на всю позицию на бирже (Ladder, пол). Умолчание — не умеет: исполнитель сам закрывает по полу, как преж…
  - L171 `stops` — Стопы открытых позиций: (имя, сторона, стоп; 0 — нет).
  - L176 `closed_exits` — Закрытые позиции: (мс, деньги, средняя цена выхода); умолчание — из `closed_pnl` без цены.
- L181 `impl Exchange for Venue`
  - L182 `Venue::best_prices`
  - L185 `Venue::open_orders`
  - L193 `Venue::set_leverage`
  - L196 `Venue::instrument`
  - L201 `Venue::place_limit`
  - L215 `Venue::cancel`
  - L218 `Venue::order_status`
  - L223 `Venue::positions`
  - L238 `Venue::wallet_usdt`
  - L241 `Venue::closed_pnl`
  - L249 `Venue::place_limit_idx`
  - L264 `Venue::tickers`
  - L271 `Venue::set_stop`
  - L274 `Venue::stops`
  - L277 `Venue::closed_exits`
- L287 `floor_step` — Вниз к кратному шага. Вверх округлять размер нельзя: нога 30 $ — это потолок забора (10 % капитала), и переша…
- L294 `ceil_step`
- L304 `step_decimals` — Число знаков после запятой у шага: печать заявки обязана нести ровно ту точность, которой шаг требует, — площ…
- L314 `fmt_step`
- L329 `lvl_bp` — Потолок цены входа/выхода: покупка — не дороже середины плюс `cap_bp`, продажа — не дешевле середины минус `c…
- L334 `cap_price`
- L347 `struct EntryEv`
- L362 `struct ExitEv`
- L371 `side_of`
- L379 `side_str`
- L387 `pos_key` — Ключ позиции — тот же, что у Python-счёта и тени: рука:час:имя:сторона.
- L393 `struct LiveCfg`
- L432 `impl LiveCfg`
  - L433 `LiveCfg::leg_usd`
  - L436 `LiveCfg::kill_file`
  - L445 `LiveCfg::limits_off_file` — Файл LIMITS_OFF в каталоге журнала — снятые ДЕНЕЖНЫЕ пределы §5 (день и итог), решение владельца о риске. Мар…
- L454 `struct LivePos`
- L476 `struct TickReport`
- L483 `struct Executor`
- L542 `journal_rules_guard` — Версия правил книги и журнал ЖИВЫХ денег: никакого само-архива. Инцидент 2026-08-23: при переводе на новую кн…
- L585 `impl Executor`
  - L590 `Executor::open` — Поднять исполнителя: журнал перечитывается, позиции сверяются с биржей (точное количество знает она), решения…
  - L865 `Executor::is_halted`
  - L869 `Executor::append`
  - L877 `Executor::halt`
  - L909 `Executor::tick` — Один такт. Порядок существенен: KILL раньше всего (после него не совершается ничего); ОБНАРУЖЕНИЕ исполнивших…
  - L981 `Executor::reconcile`
  - L1017 `Executor::limits_breached`
  - L1059 `Executor::flatten`
  - L1077 `Executor::ensure_targets` — Цель ставится с входа и переставляется, пока не встанет: позиция без лежащей цели проверяет не то правило, ко…
  - L1146 `Executor::discover_target_fills` — Лимитка цели могла исполниться раньше, чем сторож записал событие, — биржа узнаёт первой. Обнаруженное исполн…
  - L1207 `Executor::process_exits`
  - L1287 `Executor::close_via_target` — Книга записала «дошла до цели». Если наша лимитка исполнилась — закрытие уже по её цене; если НЕТ — правило v…
  - L1339 `Executor::close_pos` — Принудительное закрытие reduceOnly-IOC с потолком цены. Не исполнилось — записанный отказ и повтор следующим…
  - L1432 `Executor::reject_exit`
  - L1452 `Executor::record_close`
  - L1491 `Executor::process_entries`
  - L1547 `Executor::reject_entry`
  - L1560 `Executor::try_enter`
  - L1794 `Executor::status_json` — Статус — атомарным файлом: полусписанный JSON у читателя был бы отказом, неотличимым от «исполнитель не работ…
  - L1836 `Executor::write_status`
- L1849 `now_ms_wall`
- L1858 `run_loop` — Цикл демона: такт раз в `interval_sec`, часы пересинхронизируются снаружи (в `main`) — здесь только логика.
- L1875 `mod tests`
  - L1879 `округления_вниз_и_вверх_по_шагу`
  - L1892 `печать_несёт_точность_шага`
  - L1900 `потолок_цены_округляется_внутрь`
  - L1915 `ключ_позиции_как_у_питона`

## bot/src/main.rs · 554 строк

`bot state <каталог> [капитал]` — вывести состояние из журнала.

- L10 `main`

## bot/src/paper.rs · 192 строк

Бумажное исполнение: лесенка, комиссия, деньги сделки.

- L23 `py_round` — Округление как в Python: `round(x, n)` округляет ДЕСЯТИЧНУЮ запись double к ближайшей, при равенстве — к чётн…
- L28 `struct FeeTable` — Таблица тейкерских ставок из выгрузки A1 (`fees.json`).
- L30 `impl FeeTable`
  - L33 `FeeTable::load` — Формат выгрузки — список записей площадки, ставка долями единицы в строке. Ключи ищутся по имени поля (урок з…
  - L55 `FeeTable::empty`
  - L61 `FeeTable::taker_bp` — `(ставка б.п., известна ли)`. Второе — мера покрытия, не украшение: молчаливое умолчание неотличимо от измере…
  - L68 `FeeTable::len`
  - L71 `FeeTable::is_empty`
- L80 `struct Book`
- L92 `walk` — Средняя цена рыночной заявки на `notional` долларов по лесенке. Возвращает `(цена, влезло ли целиком)` — част…
- L119 `struct Exec`
- L135 `exec_cost` — Исполнение по записанным книгам входа и выхода. Зеркало `trades.exec_cost` в части, которая делает деньги: дв…
- L164 `mod tests`
  - L168 `округление_как_у_питона`
  - L179 `лесенка_частичное_исполнение_честное`

## bot/src/picks.rs · 208 строк

Чтение решений модели и разборов — входных документов ядра.

- L23 `struct Leg`
- L35 `struct Pick`
- L53 `struct ReviewRow`
- L78 `struct Review`
- L87 `read_lines`
- L123 `load_picks` — Выборы руки. Дубли снимаются НА СТРОКЕ, как у Python-сборки: перезапуск пишет тот же час целиком — его строки…
- L147 `load_reviews` — Разборы руки: `(час, имя, сторона) → строка`.
- L173 `hour_ms` — `2026-08-05-11` → миллисекунды НАЧАЛА часа UTC. Обратная пара к `journal::utc_day`; проверена теми же закрепл…
- L196 `mod tests`
  - L201 `час_и_календарь_обратны_друг_другу`

## bot/src/state.rs · 150 строк

Состояние счёта — чистая функция от журнала.

- L16 `struct Position`
- L34 `struct State`
- L49 `enum StateError`
- L58 `impl Display for StateError`
  - L59 `StateError::fmt`
- L73 `derive` — Вывести состояние из записей. Записи обязаны идти в порядке журнала (это гарантирует читатель `journal::read_…

## bot/src/venue.rs · 783 строк

Площадка: подпись и запросы Bybit V5 (спека 12, этап X1).

- L22 `struct Keys` — Ключ и секрет. Debug и Display нарочно не выводят содержимое.
- L27 `impl Debug for Keys`
  - L28 `Keys::fmt`
- L41 `impl Keys`
  - L48 `Keys::load` — Читает env-файл вида `BYBIT_KEY=…` / `BYBIT_SECRET=…`. Файл кладёт владелец руками, поэтому разбор терпим к т…
  - L57 `Keys::from_stdin` — Ключ из стандартного ввода (исполнитель Ladder, спека 15 §8): запечатанный ключ подписки открывает запускающи…
  - L67 `Keys::parse` — Разбор текста вида `BYBIT_KEY=…` / `BYBIT_SECRET=…`.
  - L94 `Keys::sign` — Подпись V5: hex(HMAC-SHA256(secret, ts + key + recv + payload)).
- L108 `unwrap_ret` — Ответ площадки: `retCode == 0` — успех, иначе отказ с текстом. Разность имён (`retCode`/`ret_code`) площадка…
- L118 `struct Venue`
- L130 `impl Venue`
  - L131 `Venue::new`
  - L143 `Venue::now_ms`
  - L152 `Venue::server_time_ms` — Время площадки — публичный вызов без подписи.
  - L170 `Venue::sync_clock` — Меряет сдвиг часов и запоминает его для подписи.
  - L187 `Venue::get` — Подписанный GET: query уже собран строкой `k=v&k2=v2`.
  - L212 `Venue::post` — Подписанный POST: тело подписывается ДОСЛОВНО той же строкой, которая уходит на провод, — сериализуем один ра…
  - L235 `Venue::wallet_usdt` — Баланс единого счёта в USDT: (equity, доступно).
  - L271 `Venue::positions` — Открытые позиции по всем линейным USDT-перпам: (symbol, side, size, avgPrice, unrealisedPnl).
  - L305 `Venue::open_orders` — Открытые заявки: (symbol, orderId, side, qty, price).
  - L331 `Venue::push_orders`
  - L364 `Venue::closed_pnl` — Реализованный результат ЗАКРЫТЫХ позиций по имени за окно: (createdTime мс, closedPnl $). Единственный источн…
  - L404 `Venue::best_prices` — Лучшие цены: (bid, ask).
  - L431 `Venue::place_limit` — Лимитная заявка. `tif` — "IOC" или "PostOnly"; количество и цена приходят СТРОКАМИ: шаг цены и объёма у каждо…
  - L463 `Venue::place_limit_idx`
  - L494 `Venue::tickers_all` — Лучшие цены всех линейных перпов одним запросом: имя → (bid, ask).
  - L517 `Venue::set_leverage` — Плечо 1× — спека 12 §2. «Не изменилось» (110043) — не отказ.
  - L535 `Venue::set_stop` — Стоп позиции на бирже (исполнитель Ladder, пол, 11.10): режим Full — на ВСЮ позицию, рыночная заявка по сраба…
  - L552 `Venue::stops` — Стопы открытых позиций: (symbol, side, stopLoss); нет стопа — 0.
  - L572 `Venue::closed_exits` — Закрытые позиции имени за окно: (момент мс, деньги $, средняя цена выхода). Цена выхода — с биржи: позиция, з…
  - L588 `Venue::cancel`
  - L603 `Venue::order_status` — Статус заявки: (status, cumExecQty, avgPrice, cumExecFee). Сначала `realtime` (открытые и свежезакрытые), зат…
  - L641 `Venue::instrument` — Живой справочник инструмента: (tick_size, qty_step, min_order_qty, min_notional_value). Снимок A1 на диске го…
  - L675 `Venue::executions` — Исполнения по символу за последние `hours` часов: (orderLinkId, side, qty, price, fee).
- L711 `mod tests`
  - L714 `tmp`
  - L724 `подпись_совпадает_с_независимой_реализацией`
  - L737 `ключ_читается_как_вставил_владелец`
  - L749 `ключ_без_секрета_это_отказ_словами`
  - L760 `секрет_не_печатается`
  - L771 `отказ_площадки_несёт_код_и_текст`

## tools/after_deploy_check.py · 37 строк

После деплоя 03.12 (только чтение): память процессов, окно обучения и пик цикла по журналу, прогоны книг стор…

- L9 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L12 `tail(p, n)`

## tools/agents_run.sh · 383 строк

Запускалка ролей автономной системы.

- L79 `log_run()` — Строка прогона пишется ЯДРОМ журнала, а не echo в файл: формат один на запускалку, страницу и проверки, и вто…
- L91 `die()`
- L212 `call_model()`
- L247 `limit_hit()` — Откат на запасную модель — на ДВЕ причины и ровно один раз. Молчаливый перебор моделей превратил бы «роль отр…
- L260 `model_unsupported()` — Отказ ИМЕННО модели, а не задания: CLI её не знает или не берёт. Условие узкое намеренно — «unsupported» вооб…

## tools/anthropic_key_check.py · 107 строк

Лёг ли ключ Anthropic и жив ли он (спека 19, этап N0). Ключ НЕ печатается.

- L26 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L27 `PATH = os.path.join(ROOT, 'tools', 'app_api', …`
- L28 `API = 'https://api.anthropic.com'`
- L29 `VERSION = '2023-06-01'`
- L32 `read_key(path=PATH)` — → (ключ или None, список вердиктов). Ключ наружу не выходит.
- L51 `scrub(text, key)`
- L55 `call(key, method, path, body=None)`
- L71 `err_of(doc)`
- L76 `main()`

## tools/app_api/__init__.py · 5 строк

API приложения Algoth (спека 15 §7, §7a): аккаунты, ключи биржи, подписки на ячейки стратегий, состояние и со…


## tools/app_api/acme_cert.py · 262 строк

Сертификат Let's Encrypt для API на 443 (спека 16 L2).

- L39 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L40 `OUT = os.path.join(HERE, 'out')`
- L41 `TLS = os.path.join(OUT, 'tls')`
- L42 `ACME = os.path.join(OUT, 'acme')`
- L43 `HTTP_DIR = os.path.join(ACME, 'http')`
- L44 `DOMAINS = ['algoth.trade', 'www.algoth.trade']`
- L45 `DIRECTORY = {'prod': 'https://acme-v02.api.letsencr…`
- L49 `b64(b)`
- L53 `log(*a)`
- L57 `load_or_make_account_key(path)`
- L70 `jwk(key)`
- L75 `thumbprint(key)`
- L80 `spki_pin(pub)`
- L85 `class Acme`
  - L86 `Acme.__init__(self, directory, key)`
  - L93 `Acme._get(url)`
  - L97 `Acme._nonce(self)`
  - L105 `Acme.post(self, url, payload, tries=3)` — POST JWS; payload None — POST-as-GET. Возвращает (код, заголовки, тело).
  - L136 `Acme.account(self)`
  - L141 `Acme.poll(self, url, done=('valid',), bad=('invalid',), what='', wai…`
- L154 `COLLECTOR = 'http://127.0.0.1:8765'`
- L157 `self_check(token, body)` — Свой файл вызова отдаёт сборщик — до того, как звать центр.
- L175 `days_left(path)`
- L185 `main(argv=None)`

## tools/app_api/add_audience.py · 39 строк

Добавить допустимую аудиторию токена Apple (Bundle ID приложения) в `out/apple_audiences.txt` на сервере. Сер…

- L13 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L14 `PATH = os.path.join(HERE, 'out', 'apple_audien…`
- L15 `OK = re.compile('^[A-Za-z0-9._-]{1,120}$')`
- L18 `main(argv)`

## tools/app_api/apple.py · 77 строк

Sign in with Apple: проверка identity token (JWT RS256) ключами Apple.

- L15 `KEYS_URL = 'https://appleid.apple.com/auth/keys'`
- L16 `ISSUER = 'https://appleid.apple.com'`
- L17 `BUNDLE_ID = 'pl.mdsauto.algoth'`
- L21 `_keys()`
- L29 `AUDIENCES_FILE = os.path.join(os.path.dirname(os.path.ab…`
- L32 `audiences(path=AUDIENCES_FILE)` — Допустимые аудитории токена (Bundle ID приложения): умолчание плюс строки файла на сервере — у сборки TestFli…
- L54 `verify(identity_token, audience=None, keys=None)` — → {'sub', 'email'} или ValueError словами (с аудиторией токена при несовпадении: она не секрет, а ключ к почи…

## tools/app_api/bybit.py · 106 строк

Запросы к Bybit V5 от имени ключа аккаунта — только то, что нужно проверкам спеки 15 §7a: права ключа, эквити…

- L15 `BASE = 'https://api.bybit.com'`
- L16 `RECV = '5000'`
- L17 `TIMEOUT = 15`
- L18 `MONEY_MOVING = ('Withdraw', 'AccountTransfer', 'SubMem…`
- L21 `class VenueError`
- L25 `_get(path, key, secret, params=None, base=BASE)`
- L44 `query_api(key, secret, base=BASE)` — Права ключа как их видит биржа: словарь прав, IP-список, только-чтение.
- L49 `judge_permissions(info, server_ip)` — Из ответа `query-api` — вердикт по правилам §7a.2.
- L72 `wallet_equity(key, secret, base=BASE)` — Эквити единого счёта в долларах. Нет поля — None, не ноль.
- L83 `position_mode(key, secret, symbols=None, base=BASE)` — Режим позиций по именам: positionIdx 0 — односторонний, 1/2 — хедж. Возвращает {имя: 'hedge' | 'oneway'} по п…

## tools/app_api/db.py · 269 строк

Хранилище API приложения: SQLite с WAL (спека 15 §7a.1).

- L14 `SCHEMA = <текст, 37 строк>`
- L51 `SESSION_DAYS = 30`
- L54 `_f(v)`
- L61 `new_id(prefix)`
- L65 `token_hash(tok)`
- L69 `class DB`
  - L70 `DB.__init__(self, path)`
  - L86 `DB.accounts_count(self)` — ------------------------------------------------------------ аккаунты
  - L89 `DB.account(self, acc_id)`
  - L92 `DB.account_by_apple(self, sub)`
  - L95 `DB.operator(self)`
  - L98 `DB.create_account(self, role, apple_sub=None, email=None)`
  - L104 `DB.link_apple(self, acc_id, sub, email=None)`
  - L109 `DB.add_consent(self, acc_id, version, ip=None, device=None)` — Согласие с документами версии `version`; повтор — без изменений (первая запись — доказательство, когда соглас…
  - L115 `DB.consent(self, acc_id, version)`
  - L119 `DB.last_consent(self, acc_id)`
  - L124 `DB.new_session(self, acc_id, device=None)` — ------------------------------------------------------------ сессии
  - L131 `DB.session(self, tok)`
  - L140 `DB.drop_session(self, tok)`
  - L144 `DB.add_key(self, acc_id, venue, prefix, cipher, perms, ip_ok, equi…` — ------------------------------------------------------------ ключи
  - L153 `DB.keys_of(self, acc_id)`
  - L157 `DB.key(self, kid, acc_id=None)`
  - L162 `DB.set_equity(self, kid, equity)`
  - L165 `DB.revoke_key(self, kid)`
  - L169 `DB.add_subscription(self, acc_id, key_id, book, deposit, state=Non…` — ------------------------------------------------------------ подписки
  - L177 `DB.subscriptions_of(self, acc_id)`
  - L181 `DB.subscription(self, sid, acc_id)`
  - L185 `DB.subs_on_key(self, key_id, live_only=False)`
  - L189 `DB.set_sub_state(self, sid, state)`
  - L192 `DB.close_subscription(self, sid)`
  - L196 `DB.event(self, acc_id, kind, text, data=None)` — ------------------------------------------------------------ события
  - L200 `DB.events_of(self, acc_id, since=0, limit=200)`
  - L205 `DB.upsert_device(self, token, acc_id, env, build=None)` — ------------------------------------------------------------ устройства (пуши)
  - L213 `DB.devices_of(self, acc_id, live_only=True)`
  - L217 `DB.device_failed(self, token, why, dead=False)`
  - L221 `DB.drop_device(self, token, acc_id)`
  - L225 `DB.add_trade(self, acc_id, sub_id, ev)` — Строка журнала исполнителя → запись; повтор (та же подписка и `seq`) молча не дублируется — журнал write-ahea…
  - L242 `DB.trade(self, tid)`
  - L245 `DB.trades_of(self, acc_id, since=0, limit=200, modes=None)`
  - L254 `DB.trade_pushed(self, tid, result)`
  - L257 `DB.last_seq(self, sub_id)`
  - L262 `DB.nonce_once(self, nonce, window=120)` — ------------------------------------------------------------ nonce

## tools/app_api/diag.py · 58 строк

Диагностика API приложения на сервере, только чтение: слушает ли порт, хвост журнала запросов (адрес, метод,…

- L16 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L17 `OUT = os.path.join(HERE, 'out')`
- L20 `main()`

## tools/app_api/events_of.py · 52 строк

События исполнителя Ladder по одному имени — разбор сделки (11.10).

- L15 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L16 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L17 `EXEC = os.path.join(ROOT, 'bot', 'out', 'dca')`
- L20 `main(argv=None)`

## tools/app_api/follow.py · 171 строк

Сухой исполнитель-следователь (спека 15, Y2 в сухом режиме).

- L30 `EXIT_KINDS = {'тейк': 'take', 'пол': 'floor', 'срок'…`
- L35 `cell_key(book, deposit, sizing)`
- L40 `pos_key(p)`
- L44 `_f(v)`
- L51 `events_for(p, seen, since, closed)` — События одной позиции сверх уже отданных. `seen` — {"fills": n, "closed": bool}; возвращает (события, новое s…
- L100 `plan(book, state, since)` — Все новые события ячейки по своду книги. Возвращает (события по времени, новое состояние слежения).
- L127 `append_events(root, sub_id, events)` — Дописать события с растущим seq; вернуть сколько записано.
- L151 `tick(db, dca, root, log=print)` — Один такт по всем активным подпискам. Возвращает число событий.

## tools/app_api/init.py · 88 строк

Разовая подготовка API на сервере: пара конвертов, токен оператора, самоподписанный сертификат. Существующее…

- L19 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L23 `OUT = os.path.join(HERE, 'out')`
- L24 `SERVER_IP = '116.203.146.99'`
- L27 `certgen(tls_dir, ip=SERVER_IP, days=825)`
- L57 `spki_pin(cert)`
- L64 `operator_token(out)`
- L76 `main(out=OUT, ip=SERVER_IP)`

## tools/app_api/intents.py · 934 строк

Намерения живого исполнителя Ladder (спека 15 §10a, этап L1).

- L49 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L50 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L51 `RESEARCH = os.path.join(ROOT, 'research')`
- L53 `HOUR = 3600.0`
- L54 `MINUTE = 60.0`
- L55 `FIRST_TAIL = 8 * 1024 * 1024`
- L56 `SEEN_KEEP_S = 7 * 86400`
- L57 `PENDING_MAX_S = 20 * MINUTE`
- L58 `PARITY_TAIL = 300`
- L60 `_CORE = None`
- L61 `_TIERS = {'mtime': None, 'data': {}}`
- L64 `core()` — Модули правил и ядра — лениво: API без подписок их не грузит.
- L91 `bars_source(log=None)` — Бары записи сборщика с хвостом книги (`tail.TailBars`) — только диск: окно намерения не старше суток, хранили…
- L103 `tiers()` — Тиры площадки — один разбор на изменение файла.
- L122 `source_files(files=None)` — Файл источника по семейству книги: `sit` — листы ситуационной, `h24` — выборы книги со сроком. Подмена — для…
- L131 `read_tail(path, st, first_tail=FIRST_TAIL)` — Новые ПОЛНЫЕ строки файла от сохранённого смещения.
- L176 `legs_from_lines(family, lines, log=print)` — Строки источника → ноги ТЕМ ЖЕ правилом, что реплей: лист — через `tournament._leg`, выборы h24 — через `run_…
- L215 `sources_state_path(root)`
- L219 `load_sources_state(root)`
- L227 `save_sources_state(root, st)`
- L237 `leg_key(book, g)`
- L241 `cell_sources(rk)` — Книги-источники ячейки: у общего счёта две, у обычной — она сама.
- L247 `sub_cash(sub, st)` — Касса подписки — депозит плюс своё реализованное (§2). Одно правило с `server.App.sub_cash`; здесь — чтобы мо…
- L253 `size_for(rk, sk, deposit, sizing, cash)` — Маржа позиции источника `sk` в ячейке `rk`: доля счёта по правилу книги (`rules.share_in`) от кассы подписки…
- L263 `plan_entry(g, sk, bars, src_tiers, now, why)` — Геометрия входа ТЕМИ ЖЕ функциями, что бумага. None — причина в `why`.
- L289 `intent_row(sub, st, rk, sk, g, pl, margin, share, base, now)` — Строка намерения входа — числа ядра, не копия.
- L335 `skip_row(sub, rk, sk, g, why, now)`
- L341 `_append(path, rows, seqs=False)` — Дозапись с растущим `seq`; возвращает число строк (или список seq).
- L365 `intents_path(root, sub_id)`
- L369 `skips_path(root, sub_id)`
- L373 `read_rows(path, limit=None)`
- L387 `exec_status(root, sub_id)` — Состояние живого исполнителя подписки (`ladder_status.json`); нет — None.
- L396 `busy_names(st, book_cell, rk, sk, now, ex=None)` — Имена, занятые у источника: живые намерения подписки по той же книге-источнику и открытые позиции той же книг…
- L418 `decide(sub, st, legs_by_family, book_cell, env, log=print)` — Решения одной подписки по новым ногам. Возвращает (намерения, отказы, новое состояние `intents`).
- L586 `guard_exits(sub, ex, it, env, log=print)` — Выходы книги по охране рынком (спека 14 §13) для позиций живого исполнителя — ТОЙ ЖЕ функцией, что бумага (`w…
- L642 `_bp(a, b)`
- L650 `paper_rows(book_cell, rk)` — Позиции бумажной ячейки — открытые и хвост закрытых — с книгой-источником.
- L660 `match_paper(intent, rows)` — Строка бумаги того же решения: имя, источник, секунда решения.
- L673 `parity_one(intent, q)` — Расхождение намерения с бумажной строкой — числом по полю.
- L690 `parity(root, sub, st, book_cell, since=None, tail=PARITY_TAIL)` — Сверка намерений подписки с бумажной ячейкой: совпавшие — с расхождениями по полю (медиана и максимум |Δ|), н…
- L735 `summary(st)` — Что отдаёт состояние подписки приложению (§10a L1: «намерения за час»).
- L747 `cell_key(book, deposit, sizing)`
- L752 `tick(db, dca, root, log=print, env=None)` — Один такт по всем активным подпискам. Возвращает число намерений.
- L851 `reset_sub(db, root, sub_id, now=None)` — Сброс намерений подписки: файлы НЕ удаляются — переименовываются в `*-stale-<момент>.jsonl` (запись остаётся)…
- L875 `main(argv=None)`

## tools/app_api/keys_local.py · 68 строк

Открытие запечатанного ключа подписки — ТОЛЬКО на сервере, только процессами исполнителя и предполётной прове…

- L13 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L14 `OUT = os.path.join(HERE, 'out')`
- L15 `LIVE_ENV = os.path.expanduser('~/.bybit/live.env')`
- L18 `class KeyError_`
- L22 `master_pem(out=OUT)`
- L31 `open_sub_key(db, sub_id, out=OUT)` — (key, secret) ключа подписки. Отказ — словами, без содержимого.
- L53 `live_env_key(path=LIVE_ENV)` — API-ключ X3 из `~/.bybit/live.env` (только ключ, не секрет) — для сравнения отпечатков. Нет файла — None.
- L67 `fingerprint(key)`

## tools/app_api/ladder_run.py · 223 строк

Супервизор живых исполнителей Ladder (спека 15 §7a.3, §10a).

- L29 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L30 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L34 `OUT = os.path.join(HERE, 'out')`
- L35 `BIN = os.path.join(ROOT, 'bot', 'target', 're…`
- L36 `BASE = 'https://api.bybit.com'`
- L37 `EXEC_ROOT = os.environ.get('ALGOTH_EXEC_ROOT') or o…`
- L38 `STOP_WAIT_S = 30`
- L42 `INTERVAL_S = 2` — Такт исполнителя: отметка позиции в статусе обновляется каждым тактом (владелец 10.10: «пнл как можно чаще, к…
- L45 `log(*a)`
- L49 `live_subs(db)`
- L53 `running(pgrep=None)` — {подписка: [pid]} по процессам `bot ladder --dir <корень>/<подписка>`.
- L73 `sources_newer(bin_path=BIN)` — Исходники бота новее бинарника — нужна сборка.
- L83 `build()`
- L95 `stale_exe(pids)` — Процесс работает на старом бинарнике: файл заменён сборкой, у процесса ссылка на удалённый.
- L107 `stop(sub_id, pids, root=EXEC_ROOT, wait_s=STOP_WAIT_S)` — Мягкая остановка: файл STOP, ждать выхода между тактами.
- L121 `start(db, sub_id, root=EXEC_ROOT, bin_path=BIN, opener=None, po…` — Запуск исполнителя подписки с ключом трубой.
- L148 `first_seq(root, sub_id)` — Исполнитель, впервые поднятый у подписки, не читает намерения, записанные ДО перевода в live: они сухие и ста…
- L172 `ensure(db, root=EXEC_ROOT, bin_path=BIN, run=None, builder=buil…`
- L207 `main(argv=None)`

## tools/app_api/legal.py · 53 строк

Документы для пользователей и их версия (спека 16 §8b, L3/L6).

- L13 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L14 `DIR = os.path.join(ROOT, 'docs', 'legal')`
- L15 `DOCS = (('terms', 'Terms of Use'), ('risk', 'R…`
- L18 `digest(d=DIR)`
- L27 `version(d=DIR)` — (дата версии, отпечаток из файла VERSION).
- L34 `check(d=DIR)` — None — тексты и VERSION сходятся; иначе слова расхождения.
- L42 `current(d=DIR)` — Версия, на которую берётся согласие: «дата:отпечаток».
- L48 `bundle(d=DIR)`

## tools/app_api/preflight.py · 141 строк

Предполётная проверка счёта подписки перед живыми сделками (спека 15 §7a.4, §10a). Печатает ЧИСЛА и ДА/НЕТ, н…

- L20 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L26 `OUT = os.path.join(HERE, 'out')`
- L29 `account_info(key, secret)`
- L33 `wallet(key, secret)`
- L45 `positions(key, secret)`
- L56 `orders(key, secret)`
- L62 `check(db, s, log=print, update_equity=False)`
- L118 `main(argv=None)`

## tools/app_api/pub_probe.py · 66 строк

Проверка публичного свода API с самого сервера (спека 16 L1).

- L19 `BASE = 'https://127.0.0.1:443/api/v1/pub/'`
- L20 `CTX = ssl.create_default_context()`
- L25 `get(path, gz=True)`
- L38 `main()`

## tools/app_api/push.py · 219 строк

Пуши APNs для событий живого исполнителя (спека 15 §7.5).

- L27 `HOSTS = {'prod': 'https://api.push.apple.com', …`
- L29 `TOPIC_DEFAULT = 'pl.mdsauto.algoth'`
- L30 `JWT_TTL = 50 * 60`
- L31 `CURL_TIMEOUT = 15`
- L35 `KIND_WORDS = {'entry': 'Entry', 'rung': 'Averaging',…` — Слова событий — английские: язык экрана приложения английский (решение владельца 2026-10-09), и пуш читается…
- L49 `PUSHED_KINDS = set(KIND_WORDS) - {'stop_set', 'stop_re…` — Что пушится: всё, что записал исполнитель (решение владельца), кроме служебной постановки стопа — она идёт с…
- L52 `config_path(out)`
- L56 `load_config(out)`
- L68 `save_config(out, team_id, key_id, p8, topic=None)` — Проверяет ключ подписью (битый `.p8` отвергается словами), пишет 600.
- L89 `public_config(out)`
- L97 `jwt_for(team_id, key_id, p8, now=None)`
- L107 `_words(t)` — Слова пуша из записи сделки (словарь строки `trades`).
- L139 `payload_for(trade, book=None)` — APNs-полезная нагрузка по записи сделки; `book` — подпись книги.
- L152 `class Sender` — Отправка с кешем JWT; `runner` подменяется в проверках.
  - L155 `Sender.__init__(self, out, runner=None)`
  - L160 `Sender.token(self, cfg)`
  - L169 `Sender._curl(url, headers, body)`
  - L188 `Sender.send(self, device_token, env, payload, cfg=None)` — → {"status": код APNs, "reason": причина Apple или слова, "dead": токен мёртв}.
- L216 `_strip(o)`

## tools/app_api/restart.py · 32 строк

Перезапуск процесса API приложения со свежим кодом (через очередь). Останавливает процесс и сразу поднимает н…

- L13 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L14 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L15 `OUT = os.path.join(HERE, 'out')`
- L18 `main()`

## tools/app_api/sealed.py · 87 строк

Запечатанный конверт для секретов ключей биржи (спека 15 §7a.2).

- L20 `MAGIC = b'ASB1'`
- L21 `INFO = b'algoth-app-api sealed v1'`
- L24 `keygen()` — (приватный PEM, публичный raw 32 байта).
- L35 `_kdf(shared, eph_pub, pub)`
- L40 `seal(pub, plaintext)`
- L51 `open_box(priv_pem, blob)`
- L65 `write_keypair(dirpath)` — Пара на диск: приватная — 600, публичная — рядом. Существующую не трогает: перезапись приватного ключа сделал…
- L82 `read_pub(dirpath)`

## tools/app_api/selftest.py · 98 строк

Самопроверка API на сервере: процесс жив, TLS отвечает, вход оператора работает, книги читаются. Печатает сло…

- L13 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L14 `OUT = os.path.join(HERE, 'out')`
- L17 `call(base, path, body=None, token=None, ctx=None)`
- L26 `main()`

## tools/app_api/server.py · 2140 строк

HTTPS-API приложения Algoth (спека 15 §7, §7a, этап Y0).

- L33 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L34 `ROOT = os.path.dirname(os.path.dirname(HERE))`
- L37 `BRANCH_SUFFIX = re.compile('(?:_g\\d+(?:i\\d+)?|_c\\d+|…` — суффикс ветви правил в ключе книги: охрана `_g<порог>[i<обратный>]` (спека 18), судья `_ai` (спека 19)
- L47 `DEFAULT_SIZING = 'compound'`
- L48 `SCHEMA = 1`
- L49 `OUT = os.path.join(HERE, 'out')`
- L52 `EXEC_ROOT = os.environ.get('ALGOTH_EXEC_ROOT') or o…` — Журналы живого исполнителя по подпискам (спека 15 §7.6, §9): пишет `bot dca` (Y2), читает приём `trades.inges…
- L54 `PUSH_TICK_S = 5`
- L57 `INTENTS_TICK_S = 60` — намерения исполнителя (спека 15 §10a, L1): источники читаются раз в минуту — выборы приходят часовым циклом,…
- L58 `SERVER_IP = '116.203.146.99'`
- L59 `COLLECTOR = 'http://127.0.0.1:8765'`
- L60 `PAGE_TOKEN = os.path.join(ROOT, 'research', 'b1_book…`
- L61 `MAX_ACCOUNTS = 1`
- L65 `EQUITY_TTL = 60.0` — Предел аккаунтов меняет оператор без перезапуска (спека 16 L3, 14.10): `out/limits.json` {"max_accounts": N}.…
- L68 `RATE = {'read': (600, 60.0), 'write': (10, 60.…` — Чтение — 600 в минуту: вкладка Trades спрашивает позиции раз в 2 с (владелец 10.10: «пнл как можно чаще»), пл…
- L69 `STAGE_NOT_BUILT = 'not built yet'`
- L70 `PAIR_PREFIX = 'pair_'`
- L73 `log(*a)`
- L77 `class RateLimiter`
  - L78 `RateLimiter.__init__(self)`
  - L82 `RateLimiter.allow(self, who, kind)`
- L95 `best_of(d, dep)` — Лучшие сделки на депозите для главной сайта (владелец 16.10): список отобран прогонами книг по деньгам НЕТТО…
- L117 `class App` — Логика API без HTTP: её гоняют проверки напрямую.
  - L120 `App.__init__(self, dbpath, pub, operator_token=None, venue=bybit, d…`
  - L145 `App.auth_operator(self, token, device=None)` — ------------------------------------------------------------ вход
  - L158 `App.auth_apple(self, identity_token, device=None, current=None)`
  - L191 `App.logout(self, token)`
  - L195 `App.me(self, acc)`
  - L202 `App.max_accounts(self)` — Предел аккаунтов: файл оператора, иначе число из конструктора.
  - L210 `App.set_limits(self, acc, max_accounts)`
  - L226 `App.limits(self, acc)`
  - L236 `App.ai_log(self, acc, day=None, limit=400)` — Оператору: журнал решений судьи за сутки UTC — входы (с новостями, без новостей, повтор) одной строкой на вхо…
  - L292 `App._ai_group(self, rows, titles)` — Строки журнала → по ключу входа: решение судьи, без новостей, учащаяся ветка, повтор. → (входы, повторы по де…
  - L326 `App._ai_attach(self, by, names)` — Путь цены внутри сделки (U0) и разбор судьёй (U1) — по ключу решения.
  - L348 `App.book_ai_log(self, book, days='14', limit=500)` — Публично, на странице стратегии (владелец 21.10: «какие сделки были приняты ai, какие нет и почему, весь лог;…
  - L376 `App._book_ai_log(self, book, nd, limit)`
  - L428 `App._model_book_log(self, book, bid, bare, nd, limit)` — Журнал книги модели (§12): фильтр — решения правила из журнала судьи, своя ТВХ — решения о часе входа из сост…
  - L561 `App._ai_lessons(self)` — Уроки судьи (§11.4): действующие и ждущие, с числами проверки. Файла нет — None («сводка ещё не делалась»), н…
  - L582 `App._ai_reviews(self, names)` — ключ решения → строка разбора судьёй (последние 21 день журнала).
  - L601 `App._ai_paths(self)` — ключ решения → строка разбора пути (все файлы: позиция закрывается позже дня решения, и файл дня выхода — не…
  - L623 `App._news_titles(self, day)` — id новости → заголовок по записи сборщика за сутки решения и двое до них.
  - L648 `App.top(self, deposit=None)` — Главная сайта: лучшая стратегия и рейтинг на одном депозите.
  - L710 `App.site(self)`
  - L716 `App.set_site(self, acc, body)`
  - L736 `App.overview(self, acc)` — Оператору: аккаунты с числом ключей и подписок, согласие; ёмкость по ячейкам (спека 15 §7a.5 — измеритель ёмк…
  - L756 `App.consent_state(self, acc)`
  - L764 `App.accept(self, acc, version, ip=None, device=None)`
  - L776 `App.need_consent(self, acc)` — Отказ словами, если клиент не принял ТЕКУЩИЕ документы. Оператор — владелец сервиса, а не клиент: гейт к нему…
  - L787 `App.add_key(self, acc, venue, key, secret)` — ------------------------------------------------------------ ключи
  - L833 `App._key_view(self, r)`
  - L840 `App.list_keys(self, acc)`
  - L843 `App.delete_key(self, acc, kid)`
  - L856 `App.dca(self)` — ------------------------------------------------------------ книги и ячейки
  - L862 `App.strategies(self)`
  - L910 `App.cell_key(book, deposit, sizing=None)` — Ключ книги в своде `/dca`: та же схема, что у `rules.cell_key` — `книга:депозит`, у фиксированного билета с х…
  - L917 `App.paper_cash(book, deposit)` — Касса БУМАЖНОЙ книги сейчас: депозит плюс её накопленный нетто.
  - L927 `App.ticket_of(book, deposit)` — Билет ячейки (маржа одной позиции на стартовом депозите), $.
  - L938 `App.sub_cash(s, st)` — Касса ПОДПИСКИ: стартовый депозит плюс реализованный нетто её собственных живых позиций (`realized_usd` в сос…
  - L946 `App.add_subscription(self, acc, key_id, book, deposit, sizing=None)` — ------------------------------------------------------------ подписки
  - L992 `App.venue_modes(self, k)` — Режим позиций по ключу. Секрет открыть этот процесс НЕ может: режим читается ключом только при добавлении (см…
  - L999 `App._sub_view(self, s)`
  - L1007 `App.list_subscriptions(self, acc)`
  - L1010 `App.delete_subscription(self, acc, sid)`
  - L1037 `App.live_enabled(self)` — ------------------------------------------------------------ живой режим
  - L1040 `App.set_live_enabled(self, acc, on)` — Рубильник оператора (§7a.5): без него ни одна подписка в live не переводится. Выключение НЕ останавливает раб…
  - L1055 `App.sub_dir(self, sid)`
  - L1058 `App.exec_status(self, sid)`
  - L1065 `App.arm(self, acc, sid, confirm)`
  - L1114 `App.disarm(self, acc, sid)` — Входы выключены, открытые позиции исполнитель ведёт дальше (цель, пол, срок, охрана рынком). Режим остаётся l…
  - L1129 `App.to_dry(self, acc, sid)` — Обратно в сухой режим — только без открытых позиций.
  - L1141 `App.close_position(self, acc, sid, sym, pos_at)` — Ручное закрытие ОДНОЙ позиции кнопкой владельца (11.10).
  - L1179 `App.kill(self, acc, sid, on)` — KILL подписки: исполнитель не делает НИЧЕГО (ни заявок, ни отмен).
  - L1197 `App.check_account(self, acc, sid, runner=None)` — Предполётная проверка счёта по кнопке владельца: ключ открывает отдельный процесс (`preflight.py`), сюда прих…
  - L1215 `App.state(self, acc)` — ------------------------------------------------------------ состояние
  - L1299 `App.events(self, acc, since)`
  - L1302 `App.books(self, full=None)`
  - L1310 `App.add_device(self, acc, token, env='prod', build=None)` — ------------------------------------------------------------ устройства и пуши (§7.5)
  - L1318 `App.list_devices(self, acc)`
  - L1324 `App.delete_device(self, acc, token)`
  - L1328 `App.push_config(self, acc, team_id, key_id, p8, topic=None)`
  - L1339 `App.push_test(self, acc)` — Пробный пуш на устройства аккаунта — без записи сделки.
  - L1357 `App.list_trades(self, acc, since=0, limit=200, mode='live')` — Записи журнала исполнителя. По умолчанию — только ЖИВЫЕ (решение владельца 10.10: «на вкладке Trades — реальн…
  - L1387 `App.live_positions(self, acc)` — Живые позиции — в ФОРМЕ строки бумажной книги (`sym, side, at, lev, margin, entry_px, avg, fills, walk, exit,…
  - L1485 `App.attach_paper(self, rows, subs)` — Та же сделка в бумажной книге — СЫРОЙ сигнал (журнал книги без издержек): строка ячейки подписки с тем же име…
  - L1562 `App.live_pnl(rows, subs)` — Общий результат живых сделок (владелец 10.10: «на странице trades общий пнл по всем сделкам»): реализованное…
  - L1615 `App.trade_test(self, acc, text=None)` — Пробная строка журнала → приём → запись → пуш: весь канал одной кнопкой.
  - L1625 `App.intents_tick(self, force=False)` — Намерения исполнителя по новым выборам источников (L1) — раз в `INTENTS_TICK_S`; падение пишется в состояние…
  - L1640 `App.list_intents(self, acc, sub_id=None, limit=50)` — Намерения и отказы по подпискам аккаунта — хвост файлов.
  - L1657 `App.push_tick(self)` — Такт фонового потока: намерения по новым выборам (раз в минуту), следователь пишет события ячеек подписок (су…
- L1682 `top_series(days_rows, open_days, dep)` — Кривая витрины и просадка открытых на ОДНОЙ оси дней.
- L1711 `fresh_of(d)` — (возраст в часах, устарел ли) того семейства, чьи книги ЖИВЫ.
- L1727 `computed_at_of(d)` — Момент последнего пересчёта живых книг для витрины: свод сборщика несёт возраст артефакта в часах (`age_h`),…
- L1738 `PUB_ROUTES = {'dca': ('full', 'focus', 'dep', 'ruler…`
- L1748 `PUB_VALUE = re.compile('^[A-Za-z0-9._:\\-]{1,64}$')`
- L1754 `SITE_DIR = os.path.join(HERE, 'site')` — Сайт (спека 16 L4): главная, документы, кабинет — файлы `site/`, те же ответы API, что у приложения. Настройк…
- L1755 `SITE_HOST = 'algoth.trade'`
- L1756 `SITE_PAGES = {'/': ('index.html', 'text/html; charse…`
- L1769 `SITE_KEYS = ('apple_client_id', 'company', 'ios_url…`
- L1770 `SITE_ID = re.compile('^[A-Za-z0-9._-]{0,120}$')`
- L1773 `site_settings(out)`
- L1782 `site_page(path)` — (тело, тип) страницы сайта или None; файлы читаются с диска каждый раз — их пять, они маленькие, а правка вид…
- L1795 `pub_query(name, q)` — Параметры публичного запроса: (dict, None) или (None, слова отказа).
- L1811 `fetch_pub(name, params, gzip_ok=False)` — Ответ сборщика байтами: (код, тело, Content-Encoding или None).
- L1828 `fetch_dca(full=None)`
- L1841 `class Handler`
  - L1848 `Handler.log_message(self, fmt, *a)`
  - L1852 `Handler._send(self, code, obj)`
  - L1861 `Handler._send_raw(self, body, encoding=None)`
  - L1871 `Handler._pub(self, name, q)`
  - L1886 `Handler._body(self)`
  - L1896 `Handler._acc(self)`
  - L1904 `Handler._site(self, u, method)` — Страницы сайта: www → без www, пять файлов, остальное 404.
  - L1926 `Handler._route(self, method)`
  - L2044 `Handler.do_GET(self)`
  - L2047 `Handler.do_POST(self)`
  - L2050 `Handler.do_DELETE(self)`
- L2054 `class Server` — TLS-рукопожатие — в ПОТОКЕ соединения и с пределом времени.
  - L2071 `Server.finish_request(self, request, client_address)`
- L2085 `make_server(app, host='0.0.0.0', port=443, tls_dir=None)`
- L2096 `read_operator_token(path)`
- L2104 `main(argv=None)`

## tools/app_api/set_site.py · 45 строк

Задать настройки сайта (`out/site.json`) с сервера через очередь — то же, что панель оператора на /account, к…

- L14 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L19 `main()`

## tools/app_api/set_topic.py · 44 строк

Сменить тему пушей APNs (Bundle ID приложения) в `out/apns.json`.

- L17 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L18 `PATH = os.path.join(HERE, 'out', 'apns.json')`
- L19 `OK = re.compile('^[A-Za-z0-9._-]{1,120}$')`
- L22 `main(argv)`

## tools/app_api/site/site.js · 456 строк

Кабинет Algoth (спека 16 L4). Все числа и слова — ответы API; страница

- L4 `Site()` — Кабинет Algoth (спека 16 L4). Все числа и слова — ответы API; страница ничего не считает, только печатает и ш…

## tools/app_api/tls_probe.py · 52 строк

Разведка перед настоящим сертификатом (спека 16 L2): кто слушает 80 и 443, есть ли на машине certbot/acme.sh/…

- L15 `sh(cmd)`
- L23 `main()`

## tools/app_api/tradelog.py · 277 строк

Журнал событий живого исполнителя → записи `trades` → пуши (спека 15 §7.6).

- L28 `TEST_PREFIX = '_test_'`
- L29 `RESEARCH = os.path.join(os.path.dirname(os.path.di…`
- L32 `rules()` — Правила книг — лениво, одним ядром с бумагой (`rules.title_en`).
- L46 `REASON_EN = [(re.compile(a), b) for a, b in (('^сто…` — Слова исполнителя — по-английски на ПОКАЗЕ (спека 16 L5): журнал не переписывается (правило проекта), исполни…
- L105 `reason_en(text)` — Слова исполнителя по-английски для показа; незнакомое — как есть.
- L116 `journal_dir(root, sub_id)`
- L120 `journal_files(root, sub_id)`
- L129 `read_new(root, sub_id, after_seq)` — Строки журнала подписки с `seq` больше данного, по порядку; битые — счётом, не молча.
- L155 `ingest(db, root, log=print)` — Все активные подписки плюс пробные каталоги → новые записи `trades`. Возвращает список id новых записей (их и…
- L176 `book_label(db, sub_id)`
- L184 `book_words(key)` — «Sigma · long» из ключа книги — та же карта, что у правил (`rules.title_en`).
- L191 `push_trade(db, sender, tid, log=print)` — Пуш одной записи на все живые устройства аккаунта; итог — в запись (`pushed_json`): по каждому устройству ста…
- L217 `tick(db, root, sender, log=print)` — Один такт: приём новых строк и пуш каждой. Возвращает число новых.
- L229 `test_event(root, acc_id, text=None)` — Пробная строка в пробный журнал аккаунта: вид `test`, `mode: test`.
- L252 `view(row)` — Запись `trades` для приложения.

## tools/archive_check.py · 156 строк

Сверка архива 28.12 на сервере, только чтение.

- L19 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L20 `S8 = os.path.join(ROOT, 'research', 's8_loop…`
- L24 `OUT = os.path.join(S8, 'out')`
- L28 `ts(t)`
- L32 `tail_lines(p, n=4000)`
- L94 `AG = os.path.join(ROOT, 'research', 'ai_gate…`

## tools/bars_cache_probe.py · 79 строк

Почему кэш баров не попадает в коротком реплее (15.10, профиль: 3964 read_hour на 68 чтений). Берёт первые ре…

- L15 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L24 `HOUR = 3600.0`
- L27 `main()`

## tools/book_timing.py · 33 строк

Сколько длится прогон книг на тёплом кэше — из логов прогонов (спека 17, путь 1: каденция 5 минут возможна, т…

- L13 `LOGS = ('research/dca_paper/out/daily.log', 'r…`
- L14 `RX = re.compile('(готово|за \\d+(\\.\\d+)? с…`
- L17 `main()`

## tools/books_stall.py · 42 строк

Почему не считаются бумажные книги (03.12), только чтение: строки сторожа о книгах за 6 часов, свободная памя…

- L9 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L12 `tail(p, n)`

## tools/branch_inherit.py · 41 строк

Перенос записи ветви 2 % (спека 18 §3, решение владельца 2026-10-16).

- L19 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L24 `inherit(path, family, old_ver, log=print, dry=False, value=2.0)` — Обёртка над ядром `run_paper.inherit_branch` — одно место переноса.
- L29 `main(argv=None)`

## tools/cache_sizes.py · 44 строк

Размеры кэшей прогонов книг на диске (15.10): ноги листа, куски журнала, бары, контекст издержек, кэши реплея…

- L10 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L11 `ROOT = os.path.join(HERE, '..')`
- L12 `PATHS = ['research/dca_ladder/out/legs_cache.pk…`
- L18 `du(p)`
- L32 `main()`

## tools/collector_restarts.py · 44 строк

Почему сборщик перезапускается (28.11), только чтение: строки сторожа о сборщике за 3 часа, убийства ядра по…

- L10 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L13 `tail(path, n)`

## tools/costs_timing.py · 43 строк

Сколько стоит контекст издержек и их наложение на строки книги — по частям (спека 17 §0: «свод» 11.7 с на сер…

- L12 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L18 `main()`

## tools/dca_journal_size.py · 45 строк

Сколько весят журналы бумажных DCA-книг (28.11), только чтение: куски каждого журнала, МБ на диске, прирост п…

- L11 `ROOT = os.path.dirname(os.path.dirname(os.path…`

## tools/deploy_force_cycle.py · 28 строк

Деплой с перезапуском цикла обучения S8 даже во время обучения (03.12).

- L21 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L22 `ENV = {k: v for k, v in os.environ.items() if…`

## tools/diag_cycle.py · 302 строк

Почему молчит цикл обучения: хвост журнала и состояние манифеста.

- L22 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L30 `OUT = os.path.join(ROOT, 'research', 's8_loop…`
- L33 `_rows(p)` — Строки журнала книги. Файла нет — пусто, но это НЕ ошибка: книга, заведённая в этот час, разбора ещё не имеет.
- L52 `age(p)`
- L59 `main(argv=None)`

## tools/diag_dca.py · 49 строк

Идёт ли прогон бумажных DCA-книг и докуда дошёл.

- L15 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L16 `LOG = os.path.join(ROOT, 'research/dca_paper/…`
- L17 `ART = os.path.join(ROOT, 'research/dca_paper/…`
- L20 `main()`

## tools/diag_disk.py · 66 строк

Диски и куда на самом деле пишется запись стакана — одним заданием.

- L20 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L21 `PATHS = ['research/b1_book/out', 'out', 'resear…`
- L25 `sh(cmd)`
- L34 `main()`

## tools/diag_queue.py · 78 строк

Состояние канала заданий и идущих прогонов — одним заданием.

- L18 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L21 `run(*cmd)`
- L30 `tail(path, n=12)`
- L42 `main()`

## tools/diag_spill.py · 67 строк

Проверка перелива записи: читаются ли перелитые часы ПО ПРЕЖНЕМУ пути.

- L17 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L21 `OUT = os.path.join(ROOT, 'research', 'b1_book…`
- L22 `SPILL = os.path.join(os.path.dirname(ROOT), 'b1…`
- L25 `sh(cmd)`
- L34 `main()`

## tools/disk_alarm.py · 88 строк

Тревога по заполнению дисков — ДО того, как умрёт сборщик.

- L26 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L27 `ROOT = os.path.dirname(HERE)`
- L30 `RECORD = os.path.join(ROOT, 'research', 'b1_book…`
- L31 `ASKS_OUT = os.path.join(ROOT, 'research', 'factory…`
- L32 `PCT = 90`
- L35 `usage(path, statvfs=os.statvfs)` — Заполнение диска под путём в процентах и свободные ГБ.
- L45 `check(paths, pct=PCT, asks_out=ASKS_OUT, statvfs=os.statvfs, no…` — Возвращает список путей над порогом; просьба пишется один раз.
- L78 `main(argv=None, asks_out=ASKS_OUT, paths=None)`

## tools/env_flags.py · 93 строк

Рычаги деплоя в ОКРУЖЕНИИ живых процессов — только чтение (30.12).

- L21 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L22 `NAMES = ('FORCE_CYCLE', 'TRAIN_BUSY_MB')`
- L23 `PROCS = (('сборщик', 'b1_book/collect.py'), ('ц…`
- L25 `FLAG = os.path.join(ROOT, 'research', 's8_loop…`
- L28 `pick(environ_bytes, names=NAMES)` — {имя: значение} названных переменных из сырого `/proc/<pid>/environ`.
- L39 `words(found, names=NAMES)`
- L43 `pids_of(pattern)`
- L48 `proc_line(pid)`
- L64 `flag_line(path=FLAG, alive=None)` — Флаг обучения: «нет», «pid N жив — идёт или ждёт» или «pid N мёртв — мусор».
- L79 `main()`

## tools/exit_probe.py · 81 строк

Зонд: почему исполнитель Ladder закрыл позиции — записи намерений `exit` и событий исполнителя по именам за п…

- L14 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L15 `ROOT = os.path.dirname(HERE)`
- L16 `KEEP = ('kind', 'sym', 'book', 'side', 'reason…`
- L21 `fmt_ts(v)`
- L31 `main()`

## tools/freeze_weights.py · 77 строк

Заморозить текущие веса S8: копия в `out/model/frozen/`.

- L22 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L23 `ROOT = os.path.dirname(HERE)`
- L28 `main(argv=None)`

## tools/frozen_probe.py · 53 строк

Зонд: пишет ли цикл лист замороженной модели и ложится ли архив весов.

- L11 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L16 `main()`

## tools/git_guard.sh · 79 строк

Охрана git на сервере (20.10): подключается `publish.sh` и `jobs.sh`.

- L20 `stale_lock_clear()`
- L32 `broken_rebase_clear()`
- L49 `big_save()`
- L65 `big_restore()`

## tools/graphify_guard.sh · 9 строк

Хук PreToolUse Claude Code (graphify, 21.10): перед Bash/Grep/Read/Glob


## tools/graphify_setup.sh · 27 строк

Хук SessionStart Claude Code (graphify, 21.10; правила — .claude/CLAUDE.md).


## tools/guard_probe.py · 50 строк

Зонд: что видела охрана рынком — волна прокси-имён с момента входа коротких позиций по часам. Печатает порог,…

- L14 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L20 `ts(h)`
- L24 `main()`

## tools/instr_fields.py · 47 строк

Зонд: какие поля справочника Bybit отличают перпы на акции от крипты.

- L13 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L17 `REF = ('BTCUSDT', 'DOGEUSDT', 'AMZUUSDT', 'ME…`
- L21 `main()`

## tools/jobs.sh · 341 строк

Очередь заданий: сессия кладёт задание в git, сервер его выполняет.

- L42 `now()`
- L71 `role_busy()` — --- подтянуть задания ------------------------------------------------ Только перемотка вперёд: расхождение о…
- L87 `note()`

## tools/ladder_check.py · 40 строк

Исполнители Ladder — только чтение (11.11): режим и статус подписок (без ключей и аккаунтов), процессы `bot l…

- L11 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L12 `OUT = os.path.join(ROOT, 'tools', 'app_api', …`
- L15 `ts(t)`

## tools/loggrep.py · 100 строк

Строки лога по образцу, счётом по дням — через очередь заданий.

- L20 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L21 `FILES = {'train': 'research/s8_loop/out/train.l…`
- L31 `PRESETS = {'cycle': 'матрица:|обучение пропущено …` — Именованные образцы: аргументы задания — только латиница, а слова в логах русские. `cycle` — вехи часового ци…
- L43 `STAMP = re.compile('\\[(\\d{2})-(\\d{2}) \\d{2}…` — Метка дня в строке: «[09-28 17:20:28]» у прогонов, «2026-09-28T…» у сторожа.
- L46 `day_of(line, year)`
- L55 `scan(lines, pattern, days, today=None)` — (счёт по дням за `days` суток до `today` включительно, совпадения).
- L72 `main(argv=None)`

## tools/logtail.py · 88 строк

Выдержка логов сервера за окно времени — через очередь заданий.

- L20 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L21 `LOGS = ('research/b1_book/out/watchdog.log', '…`
- L23 `STAMP = re.compile('(\\d{4}-\\d{2}-\\d{2})[T ](…`
- L26 `hour(s)`
- L30 `in_window(line, a, b)`
- L42 `main(argv=None)`

## tools/memtop.py · 155 строк

Кто держит память на сервере — через очередь заданий.

- L21 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L22 `LOGS = ('research/s8_loop/out/train.log', 'res…`
- L32 `PS_TOP = 18`
- L35 `JOB_TAIL_LINES = 400` — Очередь заданий публикует ПОСЛЕДНИЕ 400 строк лога (`tools/jobs.sh`): всё, что обязано дойти до читателя, печ…
- L39 `DU_DIRS = ('research/b1_book/out/cache', 'researc…` — Каталоги, чей размер спрашивается по `--du`: кэш чтения из бакета (предел `remote.cache_gb`), сводки цикла, с…
- L43 `ARGS_W = 150`
- L46 `sh(cmd, timeout=60)` — stdout команды строками; ошибка — одной строкой с причиной.
- L58 `ps_rows(lines, top=PS_TOP, width=ARGS_W)` — Строки `ps -eo pid,ppid,rss,etimes,args` → (pid, ppid, МБ, возраст, args).
- L81 `tail_lines(path, n)` — Последние `n` строк файла и заметка о его длине.
- L97 `main(argv=None)`

## tools/pair_mem.py · 13 строк

Где растёт память общего счёта (03.12), только чтение: строки «память» и шаги последнего прогона `run_pair.py…

- L7 `ROOT = os.path.dirname(os.path.dirname(os.path…`

## tools/probe_cli_models.py · 56 строк

Какие модели принимает CLI НА ЭТОЙ машине.

- L26 `IDS = ['claude-fable-5-1', 'claude-opus-5', '…`
- L27 `ASK = 'Ответь ровно одним словом: ок'`
- L30 `run(argv, stdin=None, timeout=180)`
- L41 `main()`

## tools/project_map.py · 546 строк

Карта кода проекта — из самих файлов, не руками.

- L47 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L48 `DOCS = os.path.join(ROOT, 'docs')`
- L49 `OUT_MAP = os.path.join(DOCS, 'MAP.md')`
- L50 `OUT_SYM = os.path.join(DOCS, 'MAP-symbols.md')`
- L51 `OUT_TST = os.path.join(DOCS, 'MAP-tests.md')`
- L53 `CODE_EXT = ('.py', '.rs', '.sh', '.js')`
- L54 `DOC_LINE = 110`
- L55 `SIG_LEN = 64`
- L56 `VAL_LEN = 40`
- L60 `STAGES = {'common': 'общие модули (площадка, fun…` — Заголовки этапов — единственное рукописное знание в генераторе. Этап без строки печатается без названия, и эт…
- L125 `git_files()`
- L131 `read(path)`
- L136 `one_line(text, limit=DOC_LINE)`
- L141 `first_doc_line(doc)` — Первый абзац докстринга одной строкой (обрезанной до DOC_LINE).
- L160 `comment_block_above(lines, idx, marks=('#',))` — Блок комментариев, стоящий прямо над строкой idx (0-based), одной строкой. Шебанг и пустой блок не считаются.
- L184 `py_sig(node)` — ---------------------------------------------------------------- Python
- L193 `py_module(path)`
- L243 `RS_FN = re.compile('^(\\s*)(?:pub(?:\\([^)]*\\)…` — ------------------------------------------------------------------ Rust
- L244 `RS_TYPE = re.compile('^(?:pub(?:\\([^)]*\\))?\\s+…`
- L247 `RS_IMPL = re.compile('^impl(?:<[^>]*>)?\\s+(?:([\…` — Пути вида `crate::venue::Venue` допустимы: в карте остаётся последний сегмент — `impl Exchange for Venue`, ме…
- L248 `RS_MOD = re.compile('^(?:pub\\s+)?mod\\s+(\\w+)\…`
- L251 `rs_module(path)`
- L297 `SH_FN = re.compile('^(\\w+)\\s*\\(\\)\\s*\\{')` — ------------------------------------------------------------------ shell
- L300 `sh_module(path)`
- L320 `JS_FN = re.compile('^(?:async\\s+)?function\\s+…` — --------------------------------------------------------------------- JS
- L321 `JS_CONST = re.compile('^const\\s+(\\w+)\\s*=\\s*(?…`
- L324 `js_module(path)`
- L343 `md_title(path)`
- L350 `PARSERS = {'.py': py_module, '.rs': rs_module, '.…`
- L354 `is_test(path)`
- L361 `ROOT_GROUP = 'корень'` — ------------------------------------------------------------- сборка
- L364 `SELF = ('docs/MAP.md', 'docs/MAP-symbols.md', …` — Сами файлы карты в карту не входят: иначе первый коммит с ними менял бы карту на втором, и она никогда не был…
- L367 `group_of(path)`
- L378 `shown_name(group, path)` — Имя файла в карте: относительно каталога группы, чтобы `docs/journal/2026-08.md` не выглядел как файл в корне…
- L387 `build()`
- L511 `main(argv)`

## tools/publish.sh · 214 строк

Опубликовать артефакты прогона: отчёты и сводки — в git.

- L87 `finish_rebase()` — Конфликт на артефакте разрешается в пользу того, что лежит на диске ЗДЕСЬ, то есть в пользу прогона. Так уже…

## tools/publish_doctor.py · 225 строк

Доктор публикации: почему сервер молчит в git — и отчёт В ОБХОД канала.

- L40 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L41 `BRANCH = 'server-doctor'`
- L42 `MAPS = ('docs/MAP.md', 'docs/MAP-symbols.md', …`
- L43 `MARK = re.compile('^\\+(<<<<<<<|=======$|>>>>>…`
- L46 `sh(cmd, timeout=120, check=False)` — (код, вывод) команды в корне репозитория; таймаут — тоже ответ.
- L56 `tail(path, n)`
- L65 `age_s(path)`
- L72 `report(title)`
- L128 `push_report(text, branch=BRANCH, log=print)` — Отчёт — коммитом в служебную ветку плумбингом: без хуков, без индекса.
- L160 `repair(log=print)` — Консервативная починка — только состояния, уже ломавшие публикацию.
- L200 `main()`

## tools/publish_mech_code.py · 88 строк

Опубликовать КОД механики, отчёт которой уже уехал в git.

- L23 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L24 `FACTORY = os.path.join(ROOT, 'research', 'factory…`
- L25 `KEEP = ('.py', '.md', '.json', '.txt')`
- L28 `code_files(rel_dir)` — Код каталога: без `out/` (его публикует общая публикация).
- L43 `main(argv=None)`

## tools/record_ship.py · 437 строк

Выгрузка закрытых суток записи стакана в объектное хранилище (S3).

- L58 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L59 `SRC = os.path.join(ROOT, 'research', 'b1_book…`
- L60 `SUBS = ('book', 'trades', 'raw', 'liq', 'metri…`
- L61 `ENV = os.path.expanduser('~/.hetzner/s3.env')`
- L62 `PREFIX = 'b1'`
- L63 `NAME = re.compile('^(\\d{4}-\\d{2}-\\d{2})-(\\…`
- L66 `log(msg)`
- L71 `load_env(path=ENV)` — Ключи хранилища; отсутствие — отказ словами, с путём.
- L92 `client(env)` — Клиент S3 под Hetzner: virtual-hosted, подпись v4, без новых контрольных сумм boto3 (хранилище их не принимае…
- L109 `free_bytes(path)` — ------------------------------------------------------------------ файлы
- L114 `df_line(path)`
- L121 `day_files(root, day, subs=SUBS)` — Файлы одних суток: (ключ, путь, размер) по всем подкаталогам.
- L145 `closed_days(root, upto, subs=SUBS)` — Дни записи не позже `upto` (ГГГГ-ММ-ДД), у которых есть сжатые часы.
- L163 `md5_of(path)`
- L171 `day_archives(root, day, subs=SUBS)` — Архивы одних суток: (ключ, [(имя члена, путь, размер), …]) по именам.
- L180 `build_tar(members, dst)` — tar без сжатия из часовых файлов; в манифест — md5 каждого члена.
- L200 `ship_dir(root)`
- L207 `put_verified(s3, bucket, key, path)` — Положить файл и сверить: md5 заголовком, HEAD по размеру и ETag.
- L226 `_ship_one(s3, bucket, key, members, tmp_dir)` — Один архив: собрать, положить, сверить. Возвращает запись манифеста.
- L241 `ship_day(s3, bucket, root, day, dry_run=False, budget=None, log…` — Выгрузить один день архивами; `budget` — остаток байт за прогон.
- L329 `_save_part(path, day, done)`
- L336 `shipped_days(root)`
- L342 `prune(root, keep_days, today=None, dry_run=False, log=log)` — Снять местные копии дней старше `keep_days` — только выгруженных.
- L383 `run(root=SRC, upto=None, max_gb=20.0, dry_run=False, prune_days…` — --------------------------------------------------------------------- main
- L422 `main(argv=None)`

## tools/repair_model_dir.sh · 78 строк

Вернуть МОДЕЛЬ из архива книги — разовая починка после дефекта,


## tools/resolve_maps.sh · 38 строк

Свести конфликт на ГЕНЕРИРУЕМОЙ карте кода — и только на ней.


## tools/restart_book.sh · 209 строк

Перезапуск сборщика стакана — одной командой и без тихих отказов.


## tools/retire_overfilled_book.py · 86 строк

Отставить запись книги, набранной СВЕРХ объявленной ширины.

- L29 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L35 `held_by_arm(mdir)` — Занятые ИМЕНА по рукам — счётом сканера, а не своим.
- L48 `main(argv)`

## tools/run.sh · 75 строк

Прогнать этап и опубликовать результат одной командой.


## tools/run_bot.sh · 151 строк

Запуск/перезапуск исполнительного ядра (Rust-тень, спека 09).


## tools/run_live.sh · 247 строк

Запуск/перезапуск ЖИВОГО исполнителя (спека 12, этапы X2–X3).


## tools/rung_probe.py · 53 строк

Зонд: какие решения касса отказывает по шагу объёма и почему.

- L13 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L14 `ROOT = os.path.dirname(HERE)`
- L22 `main()`

## tools/safety_check.sh · 107 строк

Проверка перед коммитом: то, что нельзя записать в историю случайно.

- L22 `say()`
- L24 `staged()`

## tools/short_profile.py · 57 строк

Профиль реплея коротких книг (спека 17 §0): где 123 с — чтение баров или сам счёт позиций. Берёт первые N реш…

- L17 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L23 `main()`

## tools/source_probe.py · 82 строк

Зонд внешних источников для спеки 19 — доступны ли они С СЕРВЕРА.

- L19 `SOURCES = [('bybit account-ratio (лонг/шорт по ак…`
- L55 `probe(url)`
- L68 `main()`

## tools/spill_book.py · 214 строк

Перелив старых часов записи стакана с полного тома на корень — с символьной ссылкой на месте каждого файла.

- L48 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L49 `SRC = os.path.join(ROOT, 'research', 'b1_book…`
- L50 `DEST = os.path.join(os.path.dirname(ROOT), 'b1…`
- L51 `SUBS = ('book', 'trades')`
- L52 `NAME = re.compile('^(\\d{4}-\\d{2}-\\d{2})-\\d…`
- L53 `REQUIRE_OTHER_DEV = True`
- L54 `TAIL_CHECK = 65536`
- L57 `log(msg)`
- L61 `free_bytes(path)`
- L66 `df_line(path)`
- L74 `candidates(src, upto, subs=SUBS)` — (путь, размер, день) сжатых часов не позже `upto`, старые первыми.
- L97 `_same_bytes_at_ends(a, b, size)`
- L110 `copy_verified(src_path, dest_path)` — Копия под временным именем, проверенная размером и концами файла; неполная или отличная копия — исключение, о…
- L131 `spill_one(src_path, dest_path)` — Перенести один файл; вернуть размер. Оригинал уступает место ссылке только после проверенной копии.
- L143 `run(src=SRC, dest=DEST, upto=None, max_gb=50.0, min_root_free_g…`
- L194 `main(argv=None)`

## tools/stop_run.py · 125 строк

Остановить ИДУЩИЙ прогон очереди по пути скрипта — и ничего кроме него.

- L26 `PROTECTED = ('b1_book/collect.py', 's8_loop/train.p…`
- L29 `WAIT_S = 30`
- L32 `allowed(script)` — Путь, который вообще можно останавливать: research/… или tools/…, оканчивается на .py, без «..», не из защищё…
- L44 `match(ps_lines, script)` — Строки `ps -eo pid,args` → pid процессов `python <script> …`.
- L59 `ps_lines()`
- L65 `alive(pid)`
- L75 `stop(pids, log=print)`
- L96 `main(argv=None)`

## tools/svod_probe.py · 25 строк

Зонд: свод книг НА ДИСКЕ сервера (не в git) — версии, охрана, время.

- L6 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L7 `OUT = os.path.join(os.path.dirname(HERE), 're…`

## tools/swap_on.py · 104 строк

Файл подкачки на корневом диске — одной строкой очереди, по решению владельца.

- L25 `SWAPFILE = '/swapfile'`
- L26 `FSTAB = '/etc/fstab'`
- L27 `FSTAB_LINE = f'{SWAPFILE} none swap sw 0 0'`
- L28 `MIN_FREE_GB_AFTER = 20`
- L31 `sh(cmd)`
- L36 `state()` — Что есть сейчас: активные свопы, файл, строка fstab, место на корне.
- L52 `plan(st, size_gb, persist)` — Шаги, которые нужны; пустой список — делать нечего.
- L72 `main(argv=None)`

## tools/tail_probe.py · 33 строк

Зонд: хвосты логов прогонов книг на сервере (ничего не меняет).

- L8 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L9 `ROOT = os.path.dirname(HERE)`
- L10 `LOGS = ['research/dca_paper/out/daily.log', 'r…`
- L14 `main()`

## tools/train_alarm.py · 73 строк

Тревога «обучение S8 стоит» — сторожу, `status` и журналу «нужно от вас».

- L24 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L25 `ROOT = os.path.dirname(HERE)`
- L30 `MODEL_DIR = os.path.join(ROOT, 'research', 's8_loop…`
- L31 `ASKS_OUT = os.path.join(ROOT, 'research', 'factory…`
- L34 `check(mdir=MODEL_DIR, asks_out=ASKS_OUT, now=None, log=print, a…` — Состояние обучения; при тревоге — строка и просьба (один раз).
- L63 `main(argv=None, mdir=MODEL_DIR, asks_out=ASKS_OUT)`

## tools/train_tail.py · 25 строк

Хвост журнала цикла S8 и последний итог обучения (03.12), только чтение.

- L8 `ROOT = os.path.dirname(os.path.dirname(os.path…`

## tools/unstick_publish.py · 77 строк

Разморозить публикацию: вернуть разрезанный журнал к версии git.

- L25 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L31 `REL = 'research/dca_paper/out/journal.jsonl'`
- L34 `main()`

## tools/venv_add.py · 75 строк

Установка пакетов в окружение сервера через очередь заданий.

- L25 `ROOT = os.path.dirname(os.path.dirname(os.path…`
- L26 `PIP = os.path.join(ROOT, '.venv', 'bin', 'pip…`
- L27 `PY = os.path.join(ROOT, '.venv', 'bin', 'pyt…`
- L28 `NAME = re.compile('^[A-Za-z0-9][A-Za-z0-9._-]*…`
- L31 `bad_names(names)`
- L35 `version_of(py, name)` — Версия установленного дистрибутива; None — не установлен.
- L45 `main(argv=None, pip=PIP, py=PY, log=print)`

## tools/watchdog_book.sh · 948 строк

Сторож сбора: поднимает умершее и перезапускает зависшее.

- L34 `now()`
- L38 `computed_ts()` — Момент счёта артефакта книги (`computed_at`), секундами; 0 — файла нет или метка не читается. Триггер книг —…
- L51 `pair_due()` — Общий счёт считается ПОСЛЕ книг, из которых он читает: его кэши пишут прогоны коротких и длинных книг, и свой…
- L60 `stopped_recently()` — Самоостанов прогона по памяти — не повод перезапускать его следующим тактом (13.10: «СТОП: память» каждые 5 м…
- L76 `mem_avail_mb()`
- L100 `train_waiting()`
- L110 `train_rss_mb()`
- L136 `publish_flag()`
- L139 `books_running()`
- L142 `books_mem_ok()`
- L192 `dca_family_live()` — Семейство книг в архиве (`rules.family_archived`, решение владельца 28.12): живых книг в нём нет, прогон не н…

## tools/wave_episodes.py · 108 строк

Зонд: как часто рынок даёт волну, на которую смотрит охрана.

- L18 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L19 `ROOT = os.path.dirname(HERE)`
- L23 `HOUR = 3600`
- L24 `START = '2026-08-04-00'`
- L25 `FWD = '2026-09-13-00'`
- L26 `THR = [1.0, 1.5, 2.0, 3.0, 4.0, 6.0]`
- L27 `OUT = os.path.join(ROOT, 'research', 'dca_pap…`
- L30 `ts(h)`
- L34 `hh(t)`
- L38 `episodes(hours, gap=24 * HOUR)` — Часы → эпизоды (начало, конец, пик, час пика).
- L50 `main()`

## tools/wave_rows_probe.py · 59 строк

Зонд: строки часовых сводок прокси-имён за данный час — какие поля, когда записаны, и какая волна выходит по…

- L15 `HERE = os.path.dirname(os.path.abspath(__file_…`
- L20 `ts(h)`
- L24 `main()`
