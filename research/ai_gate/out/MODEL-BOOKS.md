# Книги, которые заводит модель (спека 19 §12)

Посчитано 2026-12-24T08:00:05Z; живых 6 из 10; порог рождения мягкий (≥ 10 случаев, случайные не хуже ≤ 20 %); новых ≤ 2 за 7 суток; отставка — 10 суток в минусе и ниже основной книги (с 10.11) или 30 суток простоя. Только бумага.

**Отставлены:** m16 — за 10 суток -70.49 $ — в минусе и ниже основной книги +1352.48 $ (ячейка $10000)

| книга | вид | правило | с рождения, сут | позиций | итог $10k | основная на том же окне | нуль книги | статус |
|---|---|---|---|---|---|---|---|---|
| m01 | ТВХ | `crowd_bybit_shift <= -0.06 и px_1h >= 0.005, окно 4 ч` | 64.0 | 68 | -0.08 % | +10.88 % | -0.24 % | отставлена: за 10 суток +153.58 $ против основной книги +225.20 $ (ячейка $10000) |
| m02 | ТВХ | `oi_1h <= -0.02 и since_signal >= 0.01, окно 5 ч` | 64.0 | 78 | +0.04 % | +10.88 % | -3.32 % | отставлена: за 10 суток +181.59 $ против основной книги +225.20 $ (ячейка $10000) |
| m03 | ТВХ | `px_4h >= 0.06 и burst_ratio <= 0.8 и oi_1h <= -0.01, окно 6 ч` | 56.96 | 14 | -0.34 % | +15.71 % | -0.38 % | отставлена: за 10 суток -34.40 $ против основной книги +319.38 $ (ячейка $10000) |
| m04 | фильтр | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 15` | 56.96 | 218 | +2.80 % | +15.71 % | +3.09 % (не хуже 0.65) | отставлена: за 10 суток +271.57 $ против основной книги +319.38 $ (ячейка $10000) |
| m05 | ТВХ | `since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 48.96 | 86 | +1.04 % | +11.59 % | -5.15 % | отставлена: за 10 суток -4.06 $ — в минусе и ниже основной книги +532.36 $ (ячейка $10000) |
| m06 | ТВХ | `since_signal >= 0.01 и px_1h <= -0.01, окно 5 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 48.96 | 78 | -0.93 % | +11.59 % | -5.78 % | отставлена: за 10 суток -125.98 $ — в минусе и ниже основной книги +532.36 $ (ячейка $10000) |
| m07 | ТВХ | `since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч` | 40.96 | 113 | -0.82 % | +9.12 % | -6.84 % | отставлена: за 10 суток -37.89 $ — в минусе и ниже основной книги +157.48 $ (ячейка $10000) |
| m08 | фильтр | `price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 1` | 40.96 | 195 | -0.42 % | +9.12 % | +0.06 % (не хуже 0.75) | отставлена: за 10 суток -17.39 $ — в минусе и ниже основной книги +157.48 $ (ячейка $10000) |
| m09 | ТВХ | `px_1h >= 0.004 и crowd_bybit_shift <= -0.03 и buy_share <= 0.5, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` | 33.92 | 107 | -2.47 % | +8.96 % | -3.19 % | отставлена: за 10 суток -46.47 $ — в минусе и ниже основной книги -36.30 $ (ячейка $10000) |
| m10 | ТВХ | `funding >= 5e-05 и px_1h >= 0.005 и oi_1h >= 0.01, окно 4 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 33.92 | 143 | -0.97 % | +8.96 % | -2.70 % | отставлена: за 10 суток -158.89 $ — в минусе и ниже основной книги -117.57 $ (ячейка $10000) |
| m11 | ТВХ | `since_signal >= 0.015 и burst_ratio <= 0.8 и trades_ratio <= 1, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 25.96 | 82 | -0.93 % | +9.41 % | -3.52 % | отставлена: за 10 суток -121.16 $ — в минусе и ниже основной книги -36.30 $ (ячейка $10000) |
| m12 | фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 3 и price_moves_to_decision.4h_pct >= 5` | 25.96 | 433 | +17.54 % | +9.41 % | +13.49 % (не хуже 0.0) | живая |
| m13 | фильтр | `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.1 и price_moves_to_decision.1h_pct >= 1` | 18.96 | 342 | +8.89 % | +9.00 % | +9.05 % (не хуже 0.6) | живая |
| m14 | фильтр | `book_rules.lev >= 10 и derived.name_floor_share >= 0.35` | 18.96 | 327 | +10.10 % | +9.00 % | +9.89 % (не хуже 0.15) | живая |
| m15 | ТВХ | `burst_ratio <= 0.5 и since_signal >= 0.015, окно 6 ч; стоп 8 %, тейк обещание ×2, плечо книги` | 10.96 | 80 | +1.24 % | +8.50 % | -0.70 % | живая |
| m16 | ТВХ | `px_4h >= 0.04 и trades_ratio <= 0.8 и btc_4h <= 0.002, окно 6 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 10.96 | 41 | -0.82 % | +8.50 % | -1.45 % | живая |
| m17 | ТВХ | `burst_ratio <= 0.5 и px_4h >= 0.03, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 2.96 | 6 | -0.36 % | +1.13 % | -0.72 % | живая |
| m18 | фильтр | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.1h_pct >= -2` | 2.96 | 47 | +1.27 % | +1.13 % | +0.88 % (не хуже 0.35) | живая |

**Группой:** лучше основной книги 3 из 7 живых с позициями; без эджа ожидается около половины — это не вердикт.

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
- m15: Price is above the signal level, but trade-burst intensity has collapsed. The buying burst that lifted the price is exhausting, so the short is entered at a better price with momentum fading.
  · выход: `name_floor_share >= 0.282 → стоп 3 %, тейк обещание ×3, равный риск`
  · выход: `name_floor_share >= 0.4 → стоп 2 %, тейк обещание ×3, равный риск`
  · выход: `btc_dom >= 58.05 и btc_dom <= 59.23 → стоп 2 %, тейк обещание ×3, равный риск`
- m16: A 4-hour run-up on falling trade activity and no BTC tailwind: the rally has lost participation. Shorting into the stale high should give a straight_for path with small MAE.
  · выход: `name_floor_share >= 0.282 → стоп 3 %, тейк обещание ×3, равный риск`
  · выход: `name_floor_share >= 0.4 → стоп 2 %, тейк обещание ×3, равный риск`
  · выход: `btc_dom >= 58.05 и btc_dom <= 59.23 → стоп 2 %, тейк обещание ×3, равный риск`
- m17: After a 4h run-up, trade bursts have died out: buying exhaustion. Entering into a quiet top limits the move against us, so a short stop can survive.
  · выход: `name_floor_share >= 0.4 → стоп 2 %, тейк обещание ×3, равный риск`
  · выход: `signal_rr <= 0.79 и name_floor_share >= 0.2 → стоп 3 %, тейк обещание ×3, равный риск`
  · выход: `btc_dom >= 58.05 и btc_dom <= 59.23 → стоп 2 %, тейк обещание ×3, равный риск`
- m18: This refines the 20x/24h rule by sparing shorts where a real 1h rollover had started (those were the winners). Without a rollover, the floor about 4% away is inside normal hourly noise of a parabolic name.

## Наблюдения недели и порог

| вид | правило | случаев | случайные не хуже | вердикт |
|---|---|---|---|---|
| фильтр | `price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 1` | 172 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 10 и derived.name_floor_share >= 0.35` | 105 | 0.003 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 15` | 181 | 0.04 | проходит |
| фильтр | `price_moves_to_decision.1h_pct >= 3 и crowd_positioning.bybit.now < 0.45` | 81 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 3 и price_moves_to_decision.4h_pct >= 5` | 137 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 10 и price_moves_to_decision.24h_pct >= 20 и derived.name_floor_share >= 0.3` | 77 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.1h_pct >= -2` | 107 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 5` | 161 | 0.003 | проходит |
| фильтр | `book_rules.lev >= 10 и price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 0` | 80 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 2.5` | 78 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.1h_pct >= 1 и price_moves_to_decision.4h_pct >= 1.5` | 90 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 10 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` | 40 | 0.0 | проходит |
| фильтр | `price_moves_to_decision.1h_pct >= 10` | 38 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.24h_pct >= 200` | 33 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 5 и price_moves_to_decision.24h_pct >= 50` | 39 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5` | 38 | 0.0 | проходит |
| фильтр | `price_moves_to_decision.24h_pct >= 50 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` | 60 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.4h_pct >= 25 и price_moves_to_decision.1h_pct >= 0` | 80 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 3 и price_moves_to_decision.1h_pct >= 0` | 106 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 5 и price_moves_to_decision.1h_pct >= 4 и price_moves_to_decision.4h_pct >= 3` | 70 | 0.0 | проходит |
| фильтр | `derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.4h_pct >= 3` | 95 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.1 и price_moves_to_decision.1h_pct >= 1` | 104 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 8` | 33 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и book_rules.lev >= 5 и price_moves_to_decision.24h_pct >= 3` | 11 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.168h_pct <= -30 и price_moves_to_decision.4h_pct >= 0` | 65 | 0.453 | случайные не хуже в 0.453 > 0.2 |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 25` | 54 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.4h_pct >= 10` | 21 | 0.04 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.1h_pct >= 1` | 79 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5 и price_moves_to_decision.4h_pct >= 0` | 31 | 0.018 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct <= -50` | 3 | 0.0 | подходящих 3 < 10 |
| ТВХ | `since_signal >= 0.03 и buy_share <= 0.47, окно 4 ч` | 258 | 0.0 | проходит |
| ТВХ | `crowd_bybit_shift <= -0.06 и px_1h >= 0.005, окно 4 ч` | 578 | 0.405 | случайный час не хуже в 0.405 > 0.2 |
| ТВХ | `oi_1h <= -0.02 и since_signal >= 0.01, окно 5 ч` | 450 | 0.0 | проходит |
| ТВХ | `burst_ratio >= 2 и depth_eat_ask >= 1000 и px_1h >= 0.01, окно 3 ч` | 139 | 0.6375 | случайный час не хуже в 0.6375 > 0.2 |
| ТВХ | `funding >= 0.0001 и since_signal >= 0, окно 6 ч` | 265 | 0.0075 | проходит |
| ТВХ | `px_4h >= 0.06 и burst_ratio <= 0.8 и oi_1h <= -0.01, окно 6 ч` | 180 | 0.4575 | случайный час не хуже в 0.4575 > 0.2 |
| ТВХ | `since_signal >= 0.03 и buy_share <= 0.47 и crowd_bybit_shift >= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 171 | 0.005 | проходит |
| ТВХ | `funding >= 0.0001 и px_1h >= 0.01 и trades_ratio <= 1, окно 4 ч` | 101 | 0.5525 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit >= 0.6 и oi_1h <= -0.02 и px_1h <= 0, окно 6 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 599 | 0.7525 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 576 | 0.015 | проходит |
| ТВХ | `since_signal >= 0.03 и oi_1h <= -0.02, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 215 | 0.0 | проходит |
| ТВХ | `since_signal >= 0.01 и px_1h <= -0.01, окно 5 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 459 | 0.0 | проходит |
| ТВХ | `burst_ratio <= 0.5 и since_signal >= 0.015, окно 6 ч; стоп 8 %, тейк обещание ×2, плечо книги` | 517 | 0.0 | проходит |
| ТВХ | `funding >= 0.0001 и px_1h <= 0 и crowd_bybit >= 0.55, окно 4 ч` | 74 | 0.995 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч` | 576 | 0.0 | проходит |
| ТВХ | `oi_1h <= -0.01 и px_1h >= 0, окно 4 ч; стоп 3 %, тейк обещание ×2, равный риск` | 486 | 0.0 | в час правила не лучше, чем в час сигнала |
| ТВХ | `burst_ratio <= 0.5 и px_4h >= 0.03, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 358 | 0.0 | проходит |
| ТВХ | `crowd_bybit_shift >= 0.03 и btc_1h <= 0, окно 5 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 801 | 0.1375 | в час правила не лучше, чем в час сигнала |
| ТВХ | `funding >= 0.0001 и crowd_bybit >= 0.55, окно 6 ч; стоп 5 %, тейк обещание ×2, равный риск` | 117 | 0.215 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.025 и buy_share <= 0.48, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 335 | 0.0 | проходит |
| ТВХ | `px_1h >= 0.01 и oi_1h <= -0.015, окно 6 ч; стоп 3 %, тейк обещание ×3, равный риск` | 215 | 0.0 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit >= 0.6 и burst_ratio <= 0.6 и since_signal >= 0, окно 5 ч; стоп 2 %, тейк обещание ×2, равный риск` | 171 | 0.715 | в час правила не лучше, чем в час сигнала |
| ТВХ | `funding >= 0.0001 и px_4h >= 0.03 и btc_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 109 | 0.1 | проходит |
| ТВХ | `since_signal >= 0.03 и oi_1h <= -0.02 и buy_share <= 0.5, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 172 | 0.0 | проходит |
| ТВХ | `px_1h >= 0.015 и burst_ratio <= 0.6 и btc_1h <= 0, окно 6 ч` | 539 | 0.5525 | случайный час не хуже в 0.5525 > 0.2 |
| ТВХ | `crowd_bybit_shift >= 0.03 и px_1h <= 0, окно 4 ч; стоп 3 %, тейк обещание ×3, равный риск` | 544 | 0.03 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.02 и funding >= 0.0001 и oi_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 60 | 0.3075 | случайный час не хуже в 0.3075 > 0.2 |
| ТВХ | `px_4h >= 0.04 и trades_ratio <= 0.8 и btc_4h <= 0.002, окно 6 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 313 | 0.0 | проходит |
| ТВХ | `burst_ratio >= 2 и px_1h >= 0.01 и oi_1h <= -0.005, окно 4 ч` | 103 | 0.645 | случайный час не хуже в 0.645 > 0.2 |
| ТВХ | `since_signal >= 0.02 и oi_1h <= -0.01 и btc_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 325 | 0.0 | проходит |
| ТВХ | `funding >= 0.0001 и buy_share >= 0.55 и btc_1h <= 0, окно 5 ч; стоп 3 %, тейк обещание ×3, равный риск` | 57 | 0.8625 | случайный час не хуже в 0.8625 > 0.2 |
| ТВХ | `px_1h >= 0.02 и trades_ratio <= 0.9 и crowd_bybit >= 0.55, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` | 415 | 0.1275 | проходит |
| ТВХ | `crowd_bybit >= 0.55 и btc_4h <= -0.002 и buy_share >= 0.52, окно 6 ч; стоп 2 %, тейк обещание ×3, равный риск` | 371 | 0.005 | проходит |
| ТВХ | `px_1h >= 0.004 и crowd_bybit_shift <= -0.03 и buy_share <= 0.5, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` | 567 | 0.0 | проходит |
| ТВХ | `px_1h >= 0.004 и oi_1h <= -0.005 и btc_24h >= -0.0196, окно 6 ч` | 556 | 0.7775 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.015 и burst_ratio <= 0.8 и trades_ratio <= 1, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 611 | 0.0 | проходит |
| ТВХ | `funding >= 5e-05 и px_1h >= 0.005 и oi_1h >= 0.01, окно 4 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 500 | 0.2 | проходит |
| ТВХ | `oi_1h <= -0.02 и px_1h <= 0 и btc_4h >= -0.003, окно 6 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 1611 | 1.0 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit_shift <= -0.05 и since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 129 | 0.035 | проходит |
| ТВХ | `burst_ratio >= 2 и px_1h >= 0.015 и buy_share <= 0.5, окно 4 ч; стоп 3 %, тейк обещание ×3, плечо книги` | 216 | 0.72 | случайный час не хуже в 0.72 > 0.2 |
| ТВХ | `funding >= 5e-05 и oi_1h >= 0.02 и btc_1h <= 0, окно 6 ч; стоп 2 %, тейк обещание ×3, равный риск` | 145 | 0.9875 | случайный час не хуже в 0.9875 > 0.2 |
| ТВХ | `px_1h <= -0.01 и buy_share <= 0.48 и oi_24h <= 1.4, окно 4 ч; без стопа, тейк обещание ×3, плечо книги` | 1207 | 0.9825 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit_shift >= 0.01 и btc_4h >= -0.01 и trades_ratio <= 1.5, окно 5 ч; без стопа, тейк обещание ×3, плечо книги` | 1135 | 0.52 | случайный час не хуже в 0.52 > 0.2 |
| ТВХ | `oi_1h <= -0.02 и px_1h >= 0.005 и funding <= 5e-05, окно 6 ч; стоп 3 %, тейк обещание ×3, равный риск` | 239 | 0.0025 | в час правила не лучше, чем в час сигнала |
| ТВХ | `burst_ratio >= 2 и buy_share <= 0.5 и oi_24h <= 1.5, окно 4 ч; без стопа, тейк обещание ×3, плечо книги` | 545 | 0.7725 | в час правила не лучше, чем в час сигнала |
| ТВХ | `px_1h <= -0.01 и buy_share <= 0.48 и btc_1h <= 0.001, окно 4 ч; стоп 3 %, тейк обещание ×3, равный риск` | 1020 | 0.18 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.02 и oi_1h <= -0.01 и buy_share <= 0.5, окно 6 ч; стоп 3 %, тейк обещание ×3, равный риск` | 253 | 0.0 | проходит |
| ТВХ | `crowd_bybit_shift >= 0.02 и px_1h <= 0 и spread_bp <= 8, окно 5 ч; стоп 5 %, тейк обещание ×3, плечо книги` | 817 | 0.6975 | в час правила не лучше, чем в час сигнала |
| ТВХ | `burst_ratio >= 2 и px_1h >= 0.015 и oi_1h <= 0, окно 4 ч; стоп 3 %, тейк обещание ×3, равный риск` | 24 | 0.1725 | проходит |
| ТВХ | `oi_1h <= -0.02 и px_1h <= -0.005 и crowd_bybit_shift >= 0, окно 4 ч` | 997 | 0.9975 | в час правила не лучше, чем в час сигнала |
| ТВХ | `burst_ratio >= 2 и buy_share <= 0.45 и since_signal >= 0.01, окно 5 ч; стоп 3 %, тейк обещание ×3, равный риск` | 79 | 0.005 | проходит |
| ТВХ | `funding <= -0.001 и oi_1h <= -0.01 и btc_1h <= 0, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` | 1117 | 0.0875 | проходит |
| ТВХ | `px_4h >= 0.03 и oi_1h <= -0.01 и buy_share <= 0.5, окно 6 ч; стоп 5 %, тейк обещание ×3, плечо книги` | 607 | 0.09 | проходит |
| выход | `name_floor_share >= 0.282 → стоп 3 %, тейк обещание ×3, равный риск` | 661 | 0.0 | проходит |
| выход | `depth_eat_bid <= 220 → стоп 3 %, тейк обещание ×2, равный риск` | 361 | 0.1175 | в ячейке не лучше, чем с выходом книги |
| выход | `spread_bp >= 9 → стоп 8 %, тейк обещание ×3, плечо книги` | 647 | 0.825 | в ячейке не лучше, чем с выходом книги |
| выход | `btc_24h <= -0.0038 → стоп 8 %, тейк обещание ×2, плечо книги` | 1377 | 0.9825 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.282 и spread_bp >= 7 → стоп 3 %, тейк обещание ×3, равный риск` | 217 | 0.005 | проходит |
| выход | `depth_eat_bid <= 220 и depth_eat_ask <= 221 → стоп 3 %, тейк обещание ×2, равный риск` | 330 | 0.2075 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.35 → стоп 2 %, тейк обещание ×3, равный риск` | 241 | 0.0025 | проходит |
| выход | `spread_bp >= 9 и btc_24h <= -0.0038 → стоп 8 %, тейк обещание ×3, плечо книги` | 330 | 0.3075 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.282 и depth_eat_bid <= 220 → стоп 3 %, тейк обещание ×2, равный риск` | 126 | 0.01 | проходит |
| выход | `depth_eat_bid <= 220 и crowd_bybit_shift >= -0.009 → стоп 3 %, тейк обещание ×2, равный риск` | 193 | 0.135 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.4 → стоп 2 %, тейк обещание ×3, равный риск` | 180 | 0.0 | проходит |
| выход | `name_floor_share >= 0.282 и crowd_bybit >= 0.55 → стоп 3 %, тейк обещание ×3, равный риск` | 321 | 0.105 | в ячейке не лучше, чем с выходом книги |
| выход | `crowd_bn_top >= 0.58 → стоп 2 %, тейк обещание ×3, равный риск` | 211 | 0.865 | в ячейке не лучше, чем с выходом книги |
| выход | `funding >= 5e-05 → стоп 1 %, тейк обещание ×2, равный риск` | 416 | 0.0275 | в ячейке не лучше, чем с выходом книги |
| выход | `px_168h >= 0.38 → стоп 3 %, тейк обещание ×3, равный риск` | 500 | 1.0 | в ячейке не лучше, чем с выходом книги |
| выход | `oi_24h >= 0.25 и oi_24h <= 1 → стоп 5 %, тейк обещание ×1, равный риск` | 504 | 0.9125 | в ячейке не лучше, чем с выходом книги |
| выход | `crowd_bn_top >= 0.58 и funding >= 5e-05 → стоп 1 %, тейк обещание ×3, равный риск` | 170 | 0.9975 | в ячейке не лучше, чем с выходом книги |
| выход | `btc_24h <= -0.0059 и spread_bp >= 8.7 → стоп 8 %, тейк обещание ×3, плечо книги` | 340 | 0.2825 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.105 и name_floor_share <= 0.256 и crowd_bn_top <= 0.533 → без стопа, тейк обещание ×3, плечо книги` | 171 | 0.0175 | проходит |
| выход | `btc_dom <= 59.42 и signal_rr >= 1.05 → без стопа, тейк обещание ×3, плечо книги` | 1107 | 0.4825 | случайные не хуже в 0.4825 > 0.2 |
| выход | `mcap_24h <= -3.2 и btc_24h <= -0.0059 → стоп 8 %, тейк обещание ×3, плечо книги` | 1180 | 0.9975 | в ячейке не лучше, чем с выходом книги |
| выход | `fng <= 28 → стоп 2 %, тейк обещание ×1, равный риск` | 963 | 0.1075 | в ячейке не лучше, чем с выходом книги |
| выход | `funding >= 8e-06 → стоп 2 %, тейк обещание ×3, равный риск` | 220 | 0.035 | в ячейке не лучше, чем с выходом книги |
| выход | `fng <= 28 и funding >= 0 → стоп 2 %, тейк обещание ×2, равный риск` | 227 | 0.015 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.125 и name_floor_share <= 0.28 и depth_eat_ask >= 230 → без стопа, тейк обещание ×3, плечо книги` | 595 | 0.9375 | в ячейке не лучше, чем с выходом книги |
| выход | `crowd_bn_top <= 0.5285 и fng >= 28 → без стопа, тейк обещание ×3, плечо книги` | 0 | None | подходящих 0 < 10 |
| выход | `name_floor_share >= 0.13 и name_floor_share <= 0.26 и oi_24h <= 0.12 → без стопа, тейк обещание ×3, плечо книги` | 252 | 0.245 | случайные не хуже в 0.245 > 0.2 |
| выход | `name_floor_share >= 0.28 и crowd_bybit >= 0.55 и spread_bp >= 6 → стоп 3 %, тейк обещание ×3, равный риск` | 142 | 0.0 | проходит |
| выход | `fng <= 28 и funding >= 0 и btc_24h <= -0.005 → стоп 2 %, тейк обещание ×2, равный риск` | 89 | 0.5275 | в ячейке не лучше, чем с выходом книги |
| выход | `btc_24h <= -0.0196 и name_floor_share >= 0.2 → стоп 3 %, тейк обещание ×2, равный риск` | 335 | 0.145 | в ячейке не лучше, чем с выходом книги |
| выход | `trades_ratio >= 1.73 → стоп 1 %, тейк обещание ×3, равный риск` | 609 | 0.6975 | в ячейке не лучше, чем с выходом книги |
| выход | `btc_dom >= 58.05 и btc_dom <= 59.23 → стоп 2 %, тейк обещание ×3, равный риск` | 168 | 0.0 | проходит |
| выход | `oi_24h >= 0.77 → стоп 2 %, тейк обещание ×2, равный риск` | 382 | 0.1 | в ячейке не лучше, чем с выходом книги |
| выход | `funding >= 5e-05 → стоп 2 %, тейк обещание ×3, равный риск` | 194 | 0.0475 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.282 и spread_bp >= 7 и trades_ratio >= 1 → стоп 3 %, тейк обещание ×3, равный риск` | 134 | 0.165 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.3 и btc_4h <= -0.003 → стоп 2 %, тейк обещание ×3, равный риск` | 167 | 0.0075 | проходит |
| выход | `funding >= 0 и crowd_bybit_shift <= -0.03 → стоп 2 %, тейк обещание ×3, равный риск` | 96 | 0.0 | проходит |
| выход | `oi_24h >= 0.8 и btc_1h <= -0.001 → стоп 2 %, тейк обещание ×3, равный риск` | 167 | 0.1025 | в ячейке не лучше, чем с выходом книги |
| выход | `signal_rr <= 0.79 и name_floor_share >= 0.2 → стоп 3 %, тейк обещание ×3, равный риск` | 360 | 0.0 | проходит |
| закрытие | `oi_1h >= 0.03 и px_1h >= 0.02 и crowd_bybit_shift <= -0.05` | 485 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `btc_1h >= 0.004 и buy_share >= 0.6` | 385 | 0.985 | закрыть не лучше, чем держать |
| закрытие | `oi_1h >= 0.04 и btc_1h >= 0.004 и crowd_bybit_shift <= -0.08` | 56 | 0.68 | случайный час не хуже в 0.68 > 0.2 |
| закрытие | `since_signal >= 0.06 и oi_1h >= 0.02 и buy_share >= 0.55` | 123 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `crowd_bybit_shift <= -0.08 и btc_4h >= 0.006 и px_1h >= 0.01` | 127 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `name_floor_share >= 0.25 и px_1h >= 0.02` | 766 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `oi_1h >= 0.04 и buy_share >= 0.6 и name_floor_share >= 0.25` | 34 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `oi_1h >= 0.04 и buy_share >= 0.6 и px_1h >= 0.02` | 78 | 1.0 | случайный час не хуже в 1.0 > 0.2 |
| закрытие | `btc_1h >= 0.006 и px_1h >= 0.02 и oi_1h >= 0.03` | 126 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `name_floor_share >= 0.27 и oi_1h >= 0.02` | 615 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `name_floor_share >= 0.27 и btc_1h >= 0.004 и buy_share >= 0.55` | 133 | 0.9925 | случайный час не хуже в 0.9925 > 0.2 |
| закрытие | `oi_1h >= 0.04 и crowd_bybit_shift <= -0.1 и px_4h >= 0.04` | 130 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `btc_4h >= 0.012 и buy_share >= 0.62 и since_signal >= 0.04` | 23 | 0.995 | закрыть не лучше, чем держать |
| закрытие | `oi_1h >= 0.04 и btc_1h >= 0.004 и crowd_bybit_shift <= -0.08` | 47 | 0.73 | случайный час не хуже в 0.73 > 0.2 |
| закрытие | `name_floor_share >= 0.3 и btc_1h >= 0.005 и buy_share >= 0.58` | 48 | 0.965 | случайный час не хуже в 0.965 > 0.2 |
| закрытие | `name_floor_share >= 0.3 и btc_1h >= 0.005 и oi_1h >= 0.02` | 130 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `name_floor_share >= 0.28 и px_1h >= 0.015 и buy_share >= 0.57` | 100 | 1.0 | случайный час не хуже в 1.0 > 0.2 |
| закрытие | `name_floor_share >= 0.3 и crowd_bybit_shift <= -0.08 и btc_4h >= 0.006` | 64 | 1.0 | закрыть не лучше, чем держать |

Прошли порог, ждут места: `since_signal >= 0.025 и buy_share <= 0.48, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `since_signal >= 0.02 и oi_1h <= -0.01 и btc_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` — предел 2 новых за 7 суток; `since_signal >= 0.03 и buy_share <= 0.47, окно 4 ч` — предел 2 новых за 7 суток; `since_signal >= 0.02 и oi_1h <= -0.01 и buy_share <= 0.5, окно 6 ч; стоп 3 %, тейк обещание ×3, равный риск` — предел 2 новых за 7 суток; `since_signal >= 0.03 и oi_1h <= -0.02, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `since_signal >= 0.03 и oi_1h <= -0.02 и buy_share <= 0.5, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 3 и price_moves_to_decision.1h_pct >= 0` — предел 2 новых за 7 суток; `derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.4h_pct >= 3` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и price_moves_to_decision.1h_pct >= 1 и price_moves_to_decision.4h_pct >= 1.5` — предел 2 новых за 7 суток; `price_moves_to_decision.1h_pct >= 3 и crowd_positioning.bybit.now < 0.45` — предел 2 новых за 7 суток; `book_rules.lev >= 10 и price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 0` — предел 2 новых за 7 суток; `book_rules.fav_bp <= 0 и price_moves_to_decision.4h_pct >= 25 и price_moves_to_decision.1h_pct >= 0` — предел 2 новых за 7 суток; `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.1h_pct >= 1` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 2.5` — предел 2 новых за 7 суток; `book_rules.lev >= 10 и price_moves_to_decision.24h_pct >= 20 и derived.name_floor_share >= 0.3` — предел 2 новых за 7 суток; `book_rules.lev >= 5 и price_moves_to_decision.1h_pct >= 4 и price_moves_to_decision.4h_pct >= 3` — предел 2 новых за 7 суток; `price_moves_to_decision.24h_pct >= 50 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 25` — предел 2 новых за 7 суток; `book_rules.lev >= 10 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` — предел 2 новых за 7 суток; `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 5 и price_moves_to_decision.24h_pct >= 50` — предел 2 новых за 7 суток; `price_moves_to_decision.1h_pct >= 10` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5` — предел 2 новых за 7 суток; `book_rules.fav_bp <= 0 и price_moves_to_decision.24h_pct >= 200` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 8` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и book_rules.lev >= 5 и price_moves_to_decision.24h_pct >= 3` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 5` — предел 2 новых за 7 суток; `crowd_bybit >= 0.55 и btc_4h <= -0.002 и buy_share >= 0.52, окно 6 ч; стоп 2 %, тейк обещание ×3, равный риск` — предел 2 новых за 7 суток; `since_signal >= 0.03 и buy_share <= 0.47 и crowd_bybit_shift >= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` — предел 2 новых за 7 суток; `burst_ratio >= 2 и buy_share <= 0.45 и since_signal >= 0.01, окно 5 ч; стоп 3 %, тейк обещание ×3, равный риск` — предел 2 новых за 7 суток; `funding >= 0.0001 и since_signal >= 0, окно 6 ч` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5 и price_moves_to_decision.4h_pct >= 0` — предел 2 новых за 7 суток; `crowd_bybit_shift <= -0.05 и since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и price_moves_to_decision.4h_pct >= 10` — предел 2 новых за 7 суток; `funding <= -0.001 и oi_1h <= -0.01 и btc_1h <= 0, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` — предел 2 новых за 7 суток; `px_4h >= 0.03 и oi_1h <= -0.01 и buy_share <= 0.5, окно 6 ч; стоп 5 %, тейк обещание ×3, плечо книги` — предел 2 новых за 7 суток; `funding >= 0.0001 и px_4h >= 0.03 и btc_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` — предел 2 новых за 7 суток; `px_1h >= 0.02 и trades_ratio <= 0.9 и crowd_bybit >= 0.55, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` — предел 2 новых за 7 суток; `burst_ratio >= 2 и px_1h >= 0.015 и oi_1h <= 0, окно 4 ч; стоп 3 %, тейк обещание ×3, равный риск` — предел 2 новых за 7 суток
