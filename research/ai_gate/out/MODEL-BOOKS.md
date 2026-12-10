# Книги, которые заводит модель (спека 19 §12)

Посчитано 2026-12-10T08:00:03Z; живых 5 из 10; порог рождения мягкий (≥ 10 случаев, случайные не хуже ≤ 20 %); новых ≤ 2 за 7 суток; отставка — 10 суток в минусе и ниже основной книги (с 10.11) или 30 суток простоя. Только бумага.

**Отставлены:** m10 — за 10 суток -158.89 $ — в минусе и ниже основной книги -117.57 $ (ячейка $10000)

| книга | вид | правило | с рождения, сут | позиций | итог $10k | основная на том же окне | нуль книги | статус |
|---|---|---|---|---|---|---|---|---|
| m01 | ТВХ | `crowd_bybit_shift <= -0.06 и px_1h >= 0.005, окно 4 ч` | 50.0 | 68 | -0.08 % | -1.82 % | -0.24 % | отставлена: за 10 суток +153.58 $ против основной книги +225.20 $ (ячейка $10000) |
| m02 | ТВХ | `oi_1h <= -0.02 и since_signal >= 0.01, окно 5 ч` | 50.0 | 78 | +0.04 % | -1.82 % | -3.32 % | отставлена: за 10 суток +181.59 $ против основной книги +225.20 $ (ячейка $10000) |
| m03 | ТВХ | `px_4h >= 0.06 и burst_ratio <= 0.8 и oi_1h <= -0.01, окно 6 ч` | 42.96 | 14 | -0.34 % | +2.70 % | -0.38 % | отставлена: за 10 суток -34.40 $ против основной книги +319.38 $ (ячейка $10000) |
| m04 | фильтр | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 15` | 42.96 | 218 | +2.80 % | +2.70 % | +3.09 % (не хуже 0.65) | отставлена: за 10 суток +271.57 $ против основной книги +319.38 $ (ячейка $10000) |
| m05 | ТВХ | `since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 34.96 | 86 | +1.04 % | -0.82 % | -5.15 % | отставлена: за 10 суток -4.06 $ — в минусе и ниже основной книги +532.36 $ (ячейка $10000) |
| m06 | ТВХ | `since_signal >= 0.01 и px_1h <= -0.01, окно 5 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 34.96 | 78 | -0.93 % | -0.82 % | -5.78 % | отставлена: за 10 суток -125.98 $ — в минусе и ниже основной книги +532.36 $ (ячейка $10000) |
| m07 | ТВХ | `since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч` | 26.96 | 113 | -0.82 % | -2.87 % | -6.84 % | отставлена: за 10 суток -37.89 $ — в минусе и ниже основной книги +157.48 $ (ячейка $10000) |
| m08 | фильтр | `price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 1` | 26.96 | 195 | -0.42 % | -2.87 % | +0.06 % (не хуже 0.75) | отставлена: за 10 суток -17.39 $ — в минусе и ниже основной книги +157.48 $ (ячейка $10000) |
| m09 | ТВХ | `px_1h >= 0.004 и crowd_bybit_shift <= -0.03 и buy_share <= 0.5, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` | 19.92 | 96 | -2.74 % | -2.83 % | -3.61 % | живая |
| m10 | ТВХ | `funding >= 5e-05 и px_1h >= 0.005 и oi_1h >= 0.01, окно 4 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 19.92 | 142 | -1.82 % | -2.83 % | -2.94 % | живая |
| m11 | ТВХ | `since_signal >= 0.015 и burst_ratio <= 0.8 и trades_ratio <= 1, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 11.96 | 75 | -0.84 % | -2.11 % | -3.04 % | живая |
| m12 | фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 3 и price_moves_to_decision.4h_pct >= 5` | 11.96 | 196 | +3.03 % | -2.11 % | +0.44 % (не хуже 0.0) | живая |
| m13 | фильтр | `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.1 и price_moves_to_decision.1h_pct >= 1` | 4.96 | 99 | -2.17 % | -2.25 % | -1.59 % (не хуже 0.65) | живая |
| m14 | фильтр | `book_rules.lev >= 10 и derived.name_floor_share >= 0.35` | 4.96 | 89 | -0.94 % | -2.25 % | -1.42 % (не хуже 0.0) | живая |

**Группой:** лучше основной книги 6 из 6 живых с позициями; без эджа ожидается около половины — это не вердикт.

- m01: Shorts on Bybit have been covering (the crowd shifted long) while price rose. This marks a short squeeze that has already happened; the forced buying is done, leaving a better price to short with less squeeze fuel left.
  · выход: `name_floor_share >= 0.282 → стоп 3 %, тейк обещание ×3, равный риск`
  · выход: `depth_eat_bid <= 220 → стоп 3 %, тейк обещание ×2, равный риск`
  · выход: `spread_bp >= 9 → стоп 8 %, тейк обещание ×3, плечо книги`
- m02: Open interest is unwinding during a rise after the signal. The rally is driven by liquidations or covering rather than new longs, so it tends to exhaust; entering after the unwind avoids the straight_against paths.
  · выход: `name_floor_share >= 0.282 → стоп 3 %, тейк обещание ×3, равный риск`
  · выход: `depth_eat_bid <= 220 → стоп 3 %, тейк обещание ×2, равный риск`
  · выход: `spread_bp >= 9 → стоп 8 %, тейк обещание ×3, плечо книги`
- m03: Pump already happened (4h up >6%), buying burst has faded and OI is unwinding: late longs exiting, so shorting the exhausted top should lower adverse excursion versus entering at the signal hour.
  · выход: `name_floor_share >= 0.282 → стоп 3 %, тейк обещание ×3, равный риск`
  · выход: `depth_eat_bid <= 220 → стоп 3 %, тейк обещание ×2, равный риск`
  · выход: `spread_bp >= 9 → стоп 8 %, тейк обещание ×3, плечо книги`
- m04: Names after big 24h runs routinely swing 8-10% within hours. At 20x the floor sits inside that noise, so the floor tends to be hit before the fade arrives.
- m05: Price has already squeezed at least 2% against the short since the signal, and aggressive buying has dropped below half of trades. Entering here means the adverse leg is behind us, which should shrink the further adverse excursion so a 5% stop can survive.
  · выход: `name_floor_share >= 0.282 → стоп 3 %, тейк обещание ×3, равный риск`
  · выход: `depth_eat_bid <= 220 → стоп 3 %, тейк обещание ×2, равный риск`
  · выход: `spread_bp >= 9 → стоп 8 %, тейк обещание ×3, плечо книги`
- m06: Price rose after the signal and then printed the first down hour of at least 1%. Entering on that rollover sells near a local high, after the 'against then for' move has started, which should lower the adverse excursion.
  · выход: `name_floor_share >= 0.282 → стоп 3 %, тейк обещание ×3, равный риск`
  · выход: `depth_eat_bid <= 220 → стоп 3 %, тейк обещание ×2, равный риск`
  · выход: `spread_bp >= 9 → стоп 8 %, тейк обещание ×3, плечо книги`
- m07: Price has already squeezed up since the signal, but buying has faded (sellers dominate the tape). Shorting after the exhausted pop gives a better price and less room for a further run against us.
  · выход: `btc_24h <= -0.0038 → стоп 8 %, тейк обещание ×2, плечо книги`
  · выход: `crowd_bn_top >= 0.58 и funding >= 5e-05 → стоп 1 %, тейк обещание ×3, равный риск`
  · выход: `spread_bp >= 9 → стоп 8 %, тейк обещание ×3, плечо книги`
- m08: If momentum has not rolled over by the entry hour, continuation squeezes tend to come before any fade. Shorts here often went straight to the floor or deep under water (JCT, BIRB, CT, CTR, BMT, XNY, BR).
- m09: Short into a small up-hour where the crowd has shifted short-to-long already (shorts squeezed out) but aggressive buying is not dominant: the bounce is exhausting, entering higher improves the price.
  · выход: `name_floor_share >= 0.282 → стоп 3 %, тейк обещание ×3, равный риск`
  · выход: `name_floor_share >= 0.105 и name_floor_share <= 0.256 и crowd_bn_top <= 0.533 → без стопа, тейк обещание ×3, плечо книги`
  · выход: `funding >= 5e-05 → стоп 1 %, тейк обещание ×2, равный риск`
- m10: Funding turned positive with fresh longs piling in on an up-hour: longs are crowded and paying. This is the late-long state that tends to unwind, so the short entered here should see small adverse excursion and allow a 3% stop.
  · выход: `name_floor_share >= 0.282 → стоп 3 %, тейк обещание ×3, равный риск`
  · выход: `name_floor_share >= 0.105 и name_floor_share <= 0.256 и crowd_bn_top <= 0.533 → без стопа, тейк обещание ×3, плечо книги`
  · выход: `funding >= 5e-05 → стоп 1 %, тейк обещание ×2, равный риск`
- m11: The coin has already moved against the signal but activity and bursts are fading: buying exhaustion after the run-up. Entering after it means part of the adverse excursion is already behind, so a 5% stop survives more often.
  · выход: `name_floor_share >= 0.125 и name_floor_share <= 0.28 и depth_eat_ask >= 230 → без стопа, тейк обещание ×3, плечо книги`
  · выход: `name_floor_share >= 0.282 и spread_bp >= 7 → стоп 3 %, тейк обещание ×3, равный риск`
  · выход: `fng <= 28 и funding >= 0 → стоп 2 %, тейк обещание ×2, равный риск`
- m12: A strong positive last hour on top of a 4h pump means buyers are still in control. Even at 1x, these shorts (DOOD, IRYS) ran straight to the floor, and at higher leverage the floor came within minutes. This replaces the weaker crowd-filtered 1h rule.
- m13: Fresh shorts piling in while price keeps rising is squeeze fuel. The squeeze shows up as an early adverse leg that floors leveraged shorts or forces deep drawdowns.
- m14: A high floor share marks names whose intraday swings routinely exceed the floor distance. At 10x or more the floor is close, so the same volatility turns into repeated floor exits (APR, JCT).

## Наблюдения недели и порог

| вид | правило | случаев | случайные не хуже | вердикт |
|---|---|---|---|---|
| фильтр | `price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 1` | 134 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 10 и derived.name_floor_share >= 0.35` | 83 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 15` | 129 | 0.0 | проходит |
| фильтр | `price_moves_to_decision.1h_pct >= 3 и crowd_positioning.bybit.now < 0.45` | 64 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 3 и price_moves_to_decision.4h_pct >= 5` | 106 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 10 и price_moves_to_decision.24h_pct >= 20 и derived.name_floor_share >= 0.3` | 63 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.1h_pct >= -2` | 79 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 5` | 113 | 0.005 | проходит |
| фильтр | `book_rules.lev >= 10 и price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 0` | 58 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 2.5` | 55 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.1h_pct >= 1 и price_moves_to_decision.4h_pct >= 1.5` | 66 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 10 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` | 29 | 0.0 | проходит |
| фильтр | `price_moves_to_decision.1h_pct >= 10` | 34 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.24h_pct >= 200` | 33 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 5 и price_moves_to_decision.24h_pct >= 50` | 29 | 0.0 | проходит |
| фильтр | `derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.4h_pct >= 3` | 74 | 0.072 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.1 и price_moves_to_decision.1h_pct >= 1` | 87 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 8` | 28 | 0.003 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и book_rules.lev >= 5 и price_moves_to_decision.24h_pct >= 3` | 9 | 0.0 | подходящих 9 < 10 |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.168h_pct <= -30 и price_moves_to_decision.4h_pct >= 0` | 51 | 0.547 | подходящие не хуже остальных |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5` | 31 | 0.003 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 25` | 41 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.4h_pct >= 10` | 18 | 0.29 | случайные не хуже в 0.29 > 0.2 |
| ТВХ | `since_signal >= 0.03 и buy_share <= 0.47, окно 4 ч` | 280 | 0.0 | проходит |
| ТВХ | `crowd_bybit_shift <= -0.06 и px_1h >= 0.005, окно 4 ч` | 695 | 0.0025 | проходит |
| ТВХ | `oi_1h <= -0.02 и since_signal >= 0.01, окно 5 ч` | 486 | 0.02 | проходит |
| ТВХ | `burst_ratio >= 2 и depth_eat_ask >= 1000 и px_1h >= 0.01, окно 3 ч` | 118 | 0.0475 | проходит |
| ТВХ | `funding >= 0.0001 и since_signal >= 0, окно 6 ч` | 377 | 0.04 | проходит |
| ТВХ | `px_4h >= 0.06 и burst_ratio <= 0.8 и oi_1h <= -0.01, окно 6 ч` | 147 | 0.5425 | случайный час не хуже в 0.5425 > 0.2 |
| ТВХ | `since_signal >= 0.03 и buy_share <= 0.47 и crowd_bybit_shift >= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 183 | 0.0475 | проходит |
| ТВХ | `funding >= 0.0001 и px_1h >= 0.01 и trades_ratio <= 1, окно 4 ч` | 110 | 0.6925 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit >= 0.6 и oi_1h <= -0.02 и px_1h <= 0, окно 6 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 603 | 0.7925 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 687 | 0.0 | проходит |
| ТВХ | `since_signal >= 0.03 и oi_1h <= -0.02, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 230 | 0.0 | проходит |
| ТВХ | `since_signal >= 0.01 и px_1h <= -0.01, окно 5 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 509 | 0.0 | проходит |
| ТВХ | `burst_ratio <= 0.5 и since_signal >= 0.015, окно 6 ч; стоп 8 %, тейк обещание ×2, плечо книги` | 577 | 0.0 | проходит |
| ТВХ | `funding >= 0.0001 и px_1h <= 0 и crowd_bybit >= 0.55, окно 4 ч` | 148 | 0.07 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч` | 687 | 0.0 | проходит |
| ТВХ | `oi_1h <= -0.01 и px_1h >= 0, окно 4 ч; стоп 3 %, тейк обещание ×2, равный риск` | 421 | 0.0375 | в час правила не лучше, чем в час сигнала |
| ТВХ | `burst_ratio <= 0.5 и px_4h >= 0.03, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 339 | 0.0 | проходит |
| ТВХ | `crowd_bybit_shift >= 0.03 и btc_1h <= 0, окно 5 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 691 | 0.145 | в час правила не лучше, чем в час сигнала |
| ТВХ | `funding >= 0.0001 и crowd_bybit >= 0.55, окно 6 ч; стоп 5 %, тейк обещание ×2, равный риск` | 235 | 0.0025 | проходит |
| ТВХ | `since_signal >= 0.025 и buy_share <= 0.48, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 354 | 0.0 | проходит |
| ТВХ | `px_1h >= 0.01 и oi_1h <= -0.015, окно 6 ч; стоп 3 %, тейк обещание ×3, равный риск` | 235 | 0.015 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit >= 0.6 и burst_ratio <= 0.6 и since_signal >= 0, окно 5 ч; стоп 2 %, тейк обещание ×2, равный риск` | 172 | 1.0 | в час правила не лучше, чем в час сигнала |
| ТВХ | `funding >= 0.0001 и px_4h >= 0.03 и btc_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 198 | 0.3425 | случайный час не хуже в 0.3425 > 0.2 |
| ТВХ | `since_signal >= 0.03 и oi_1h <= -0.02 и buy_share <= 0.5, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 152 | 0.0 | проходит |
| ТВХ | `px_1h >= 0.015 и burst_ratio <= 0.6 и btc_1h <= 0, окно 6 ч` | 509 | 0.9925 | случайный час не хуже в 0.9925 > 0.2 |
| ТВХ | `crowd_bybit_shift >= 0.03 и px_1h <= 0, окно 4 ч; стоп 3 %, тейк обещание ×3, равный риск` | 482 | 0.5575 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.02 и funding >= 0.0001 и oi_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 90 | 0.1175 | проходит |
| ТВХ | `px_4h >= 0.04 и trades_ratio <= 0.8 и btc_4h <= 0.002, окно 6 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 419 | 0.0 | проходит |
| ТВХ | `burst_ratio >= 2 и px_1h >= 0.01 и oi_1h <= -0.005, окно 4 ч` | 93 | 0.625 | случайный час не хуже в 0.625 > 0.2 |
| ТВХ | `since_signal >= 0.02 и oi_1h <= -0.01 и btc_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 395 | 0.0 | проходит |
| ТВХ | `funding >= 0.0001 и buy_share >= 0.55 и btc_1h <= 0, окно 5 ч; стоп 3 %, тейк обещание ×3, равный риск` | 70 | 1.0 | в час правила не лучше, чем в час сигнала |
| ТВХ | `px_1h >= 0.02 и trades_ratio <= 0.9 и crowd_bybit >= 0.55, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` | 475 | 0.0025 | проходит |
| ТВХ | `crowd_bybit >= 0.55 и btc_4h <= -0.002 и buy_share >= 0.52, окно 6 ч; стоп 2 %, тейк обещание ×3, равный риск` | 293 | 0.0 | проходит |
| ТВХ | `px_1h >= 0.004 и crowd_bybit_shift <= -0.03 и buy_share <= 0.5, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` | 667 | 0.0 | проходит |
| ТВХ | `px_1h >= 0.004 и oi_1h <= -0.005 и btc_24h >= -0.0196, окно 6 ч` | 537 | 0.5875 | случайный час не хуже в 0.5875 > 0.2 |
| ТВХ | `since_signal >= 0.015 и burst_ratio <= 0.8 и trades_ratio <= 1, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 701 | 0.0 | проходит |
| ТВХ | `funding >= 5e-05 и px_1h >= 0.005 и oi_1h >= 0.01, окно 4 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 743 | 0.0225 | проходит |
| ТВХ | `oi_1h <= -0.02 и px_1h <= 0 и btc_4h >= -0.003, окно 6 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 1603 | 0.7875 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit_shift <= -0.05 и since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 152 | 0.145 | проходит |
| ТВХ | `burst_ratio >= 2 и px_1h >= 0.015 и buy_share <= 0.5, окно 4 ч; стоп 3 %, тейк обещание ×3, плечо книги` | 263 | 0.825 | случайный час не хуже в 0.825 > 0.2 |
| ТВХ | `funding >= 5e-05 и oi_1h >= 0.02 и btc_1h <= 0, окно 6 ч; стоп 2 %, тейк обещание ×3, равный риск` | 174 | 0.9875 | случайный час не хуже в 0.9875 > 0.2 |
| ТВХ | `px_1h <= -0.01 и buy_share <= 0.48 и oi_24h <= 1.4, окно 4 ч; без стопа, тейк обещание ×3, плечо книги` | 1260 | 0.4875 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit_shift >= 0.01 и btc_4h >= -0.01 и trades_ratio <= 1.5, окно 5 ч; без стопа, тейк обещание ×3, плечо книги` | 988 | 0.955 | в час правила не лучше, чем в час сигнала |
| ТВХ | `oi_1h <= -0.02 и px_1h >= 0.005 и funding <= 5e-05, окно 6 ч; стоп 3 %, тейк обещание ×3, равный риск` | 215 | 0.01 | в час правила не лучше, чем в час сигнала |
| ТВХ | `burst_ratio >= 2 и buy_share <= 0.5 и oi_24h <= 1.5, окно 4 ч; без стопа, тейк обещание ×3, плечо книги` | 602 | 0.2125 | в час правила не лучше, чем в час сигнала |
| выход | `name_floor_share >= 0.282 → стоп 3 %, тейк обещание ×3, равный риск` | 627 | 0.0 | проходит |
| выход | `depth_eat_bid <= 220 → стоп 3 %, тейк обещание ×2, равный риск` | 385 | 0.0325 | проходит |
| выход | `spread_bp >= 9 → стоп 8 %, тейк обещание ×3, плечо книги` | 889 | 0.6425 | в ячейке не лучше, чем с выходом книги |
| выход | `btc_24h <= -0.0038 → стоп 8 %, тейк обещание ×2, плечо книги` | 1364 | 0.5775 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.282 и spread_bp >= 7 → стоп 3 %, тейк обещание ×3, равный риск` | 209 | 0.0 | проходит |
| выход | `depth_eat_bid <= 220 и depth_eat_ask <= 221 → стоп 3 %, тейк обещание ×2, равный риск` | 353 | 0.0375 | проходит |
| выход | `name_floor_share >= 0.35 → стоп 2 %, тейк обещание ×3, равный риск` | 230 | 0.0 | проходит |
| выход | `spread_bp >= 9 и btc_24h <= -0.0038 → стоп 8 %, тейк обещание ×3, плечо книги` | 488 | 0.5575 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.282 и depth_eat_bid <= 220 → стоп 3 %, тейк обещание ×2, равный риск` | 80 | 0.0 | проходит |
| выход | `depth_eat_bid <= 220 и crowd_bybit_shift >= -0.009 → стоп 3 %, тейк обещание ×2, равный риск` | 177 | 0.175 | проходит |
| выход | `name_floor_share >= 0.4 → стоп 2 %, тейк обещание ×3, равный риск` | 188 | 0.0 | проходит |
| выход | `name_floor_share >= 0.282 и crowd_bybit >= 0.55 → стоп 3 %, тейк обещание ×3, равный риск` | 306 | 0.2075 | в ячейке не лучше, чем с выходом книги |
| выход | `crowd_bn_top >= 0.58 → стоп 2 %, тейк обещание ×3, равный риск` | 231 | 0.275 | в ячейке не лучше, чем с выходом книги |
| выход | `funding >= 5e-05 → стоп 1 %, тейк обещание ×2, равный риск` | 522 | 0.13 | в ячейке не лучше, чем с выходом книги |
| выход | `px_168h >= 0.38 → стоп 3 %, тейк обещание ×3, равный риск` | 337 | 0.92 | в ячейке не лучше, чем с выходом книги |
| выход | `oi_24h >= 0.25 и oi_24h <= 1 → стоп 5 %, тейк обещание ×1, равный риск` | 639 | 0.97 | в ячейке не лучше, чем с выходом книги |
| выход | `crowd_bn_top >= 0.58 и funding >= 5e-05 → стоп 1 %, тейк обещание ×3, равный риск` | 194 | 0.7275 | в ячейке не лучше, чем с выходом книги |
| выход | `btc_24h <= -0.0059 и spread_bp >= 8.7 → стоп 8 %, тейк обещание ×3, плечо книги` | 500 | 0.2225 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.105 и name_floor_share <= 0.256 и crowd_bn_top <= 0.533 → без стопа, тейк обещание ×3, плечо книги` | 245 | 0.065 | проходит |
| выход | `btc_dom <= 59.42 и signal_rr >= 1.05 → без стопа, тейк обещание ×3, плечо книги` | 754 | 0.7975 | случайные не хуже в 0.7975 > 0.2 |
| выход | `mcap_24h <= -3.2 и btc_24h <= -0.0059 → стоп 8 %, тейк обещание ×3, плечо книги` | 1194 | 0.9675 | в ячейке не лучше, чем с выходом книги |
| выход | `fng <= 28 → стоп 2 %, тейк обещание ×1, равный риск` | 750 | 0.0 | в ячейке не лучше, чем с выходом книги |
| выход | `funding >= 8e-06 → стоп 2 %, тейк обещание ×3, равный риск` | 298 | 0.0025 | проходит |
| выход | `fng <= 28 и funding >= 0 → стоп 2 %, тейк обещание ×2, равный риск` | 240 | 0.0 | проходит |
| выход | `name_floor_share >= 0.125 и name_floor_share <= 0.28 и depth_eat_ask >= 230 → без стопа, тейк обещание ×3, плечо книги` | 616 | 0.0275 | проходит |
| выход | `crowd_bn_top <= 0.5285 и fng >= 28 → без стопа, тейк обещание ×3, плечо книги` | 208 | 0.7425 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.13 и name_floor_share <= 0.26 и oi_24h <= 0.12 → без стопа, тейк обещание ×3, плечо книги` | 267 | 0.0325 | проходит |
| выход | `name_floor_share >= 0.28 и crowd_bybit >= 0.55 и spread_bp >= 6 → стоп 3 %, тейк обещание ×3, равный риск` | 138 | 0.06 | проходит |
| выход | `fng <= 28 и funding >= 0 и btc_24h <= -0.005 → стоп 2 %, тейк обещание ×2, равный риск` | 121 | 0.005 | проходит |
| выход | `btc_24h <= -0.0196 и name_floor_share >= 0.2 → стоп 3 %, тейк обещание ×2, равный риск` | 304 | 0.025 | проходит |
| закрытие | `oi_1h >= 0.03 и px_1h >= 0.02 и crowd_bybit_shift <= -0.05` | 560 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `btc_1h >= 0.004 и buy_share >= 0.6` | 312 | 0.995 | закрыть не лучше, чем держать |
| закрытие | `oi_1h >= 0.04 и btc_1h >= 0.004 и crowd_bybit_shift <= -0.08` | 47 | 0.2375 | случайный час не хуже в 0.2375 > 0.2 |
| закрытие | `since_signal >= 0.06 и oi_1h >= 0.02 и buy_share >= 0.55` | 139 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `crowd_bybit_shift <= -0.08 и btc_4h >= 0.006 и px_1h >= 0.01` | 130 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `name_floor_share >= 0.25 и px_1h >= 0.02` | 787 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `oi_1h >= 0.04 и buy_share >= 0.6 и name_floor_share >= 0.25` | 33 | 0.8775 | случайный час не хуже в 0.8775 > 0.2 |
| закрытие | `oi_1h >= 0.04 и buy_share >= 0.6 и px_1h >= 0.02` | 77 | 0.9975 | закрыть не лучше, чем держать |
| закрытие | `btc_1h >= 0.006 и px_1h >= 0.02 и oi_1h >= 0.03` | 107 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `name_floor_share >= 0.27 и oi_1h >= 0.02` | 614 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `name_floor_share >= 0.27 и btc_1h >= 0.004 и buy_share >= 0.55` | 106 | 0.9825 | случайный час не хуже в 0.9825 > 0.2 |
| закрытие | `oi_1h >= 0.04 и crowd_bybit_shift <= -0.1 и px_4h >= 0.04` | 189 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `btc_4h >= 0.012 и buy_share >= 0.62 и since_signal >= 0.04` | 14 | 0.9875 | закрыть не лучше, чем держать |

Прошли порог, ждут места: `burst_ratio <= 0.5 и since_signal >= 0.015, окно 6 ч; стоп 8 %, тейк обещание ×2, плечо книги` — предел 2 новых за 7 суток; `px_4h >= 0.04 и trades_ratio <= 0.8 и btc_4h <= 0.002, окно 6 ч; стоп 3 %, тейк обещание ×2, плечо книги` — предел 2 новых за 7 суток; `since_signal >= 0.02 и oi_1h <= -0.01 и btc_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` — предел 2 новых за 7 суток; `since_signal >= 0.025 и buy_share <= 0.48, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `burst_ratio <= 0.5 и px_4h >= 0.03, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `crowd_bybit >= 0.55 и btc_4h <= -0.002 и buy_share >= 0.52, окно 6 ч; стоп 2 %, тейк обещание ×3, равный риск` — предел 2 новых за 7 суток; `since_signal >= 0.03 и buy_share <= 0.47, окно 4 ч` — предел 2 новых за 7 суток; `since_signal >= 0.03 и oi_1h <= -0.02, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `since_signal >= 0.03 и oi_1h <= -0.02 и buy_share <= 0.5, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.1h_pct >= -2` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и price_moves_to_decision.1h_pct >= 1 и price_moves_to_decision.4h_pct >= 1.5` — предел 2 новых за 7 суток; `price_moves_to_decision.1h_pct >= 3 и crowd_positioning.bybit.now < 0.45` — предел 2 новых за 7 суток; `book_rules.lev >= 10 и price_moves_to_decision.24h_pct >= 20 и derived.name_floor_share >= 0.3` — предел 2 новых за 7 суток; `book_rules.lev >= 10 и price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 0` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 2.5` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 25` — предел 2 новых за 7 суток; `price_moves_to_decision.1h_pct >= 10` — предел 2 новых за 7 суток; `book_rules.fav_bp <= 0 и price_moves_to_decision.24h_pct >= 200` — предел 2 новых за 7 суток; `book_rules.lev >= 10 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` — предел 2 новых за 7 суток; `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 5 и price_moves_to_decision.24h_pct >= 50` — предел 2 новых за 7 суток; `px_1h >= 0.02 и trades_ratio <= 0.9 и crowd_bybit >= 0.55, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` — предел 2 новых за 7 суток; `funding >= 0.0001 и crowd_bybit >= 0.55, окно 6 ч; стоп 5 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 8` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 5` — предел 2 новых за 7 суток; `funding >= 0.0001 и since_signal >= 0, окно 6 ч` — предел 2 новых за 7 суток; `since_signal >= 0.03 и buy_share <= 0.47 и crowd_bybit_shift >= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` — предел 2 новых за 7 суток; `burst_ratio >= 2 и depth_eat_ask >= 1000 и px_1h >= 0.01, окно 3 ч` — предел 2 новых за 7 суток; `derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.4h_pct >= 3` — предел 2 новых за 7 суток; `since_signal >= 0.02 и funding >= 0.0001 и oi_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` — предел 2 новых за 7 суток; `crowd_bybit_shift <= -0.05 и since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток
