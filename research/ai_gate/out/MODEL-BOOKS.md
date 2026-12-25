# Книги, которые заводит модель (спека 19 §12)

Посчитано 2026-12-25T07:35:32Z; живых 6 из 10; порог рождения мягкий (≥ 10 случаев, случайные не хуже ≤ 20 %); новых ≤ 2 за 7 суток; отставка — 10 суток в минусе и ниже основной книги (с 10.11) или 30 суток простоя. Только бумага.

| книга | вид | правило | с рождения, сут | позиций | итог $10k | основная на том же окне | нуль книги | статус |
|---|---|---|---|---|---|---|---|---|
| m01 | ТВХ | `crowd_bybit_shift <= -0.06 и px_1h >= 0.005, окно 4 ч` | 64.98 | 68 | -0.08 % | +11.14 % | -0.24 % | отставлена: за 10 суток +153.58 $ против основной книги +225.20 $ (ячейка $10000) |
| m02 | ТВХ | `oi_1h <= -0.02 и since_signal >= 0.01, окно 5 ч` | 64.98 | 78 | +0.04 % | +11.14 % | -3.32 % | отставлена: за 10 суток +181.59 $ против основной книги +225.20 $ (ячейка $10000) |
| m03 | ТВХ | `px_4h >= 0.06 и burst_ratio <= 0.8 и oi_1h <= -0.01, окно 6 ч` | 57.94 | 14 | -0.34 % | +15.98 % | -0.38 % | отставлена: за 10 суток -34.40 $ против основной книги +319.38 $ (ячейка $10000) |
| m04 | фильтр | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 15` | 57.94 | 218 | +2.80 % | +15.98 % | +3.09 % (не хуже 0.65) | отставлена: за 10 суток +271.57 $ против основной книги +319.38 $ (ячейка $10000) |
| m05 | ТВХ | `since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 49.94 | 86 | +1.04 % | +11.85 % | -5.15 % | отставлена: за 10 суток -4.06 $ — в минусе и ниже основной книги +532.36 $ (ячейка $10000) |
| m06 | ТВХ | `since_signal >= 0.01 и px_1h <= -0.01, окно 5 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 49.94 | 78 | -0.93 % | +11.85 % | -5.78 % | отставлена: за 10 суток -125.98 $ — в минусе и ниже основной книги +532.36 $ (ячейка $10000) |
| m07 | ТВХ | `since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч` | 41.94 | 113 | -0.82 % | +9.36 % | -6.84 % | отставлена: за 10 суток -37.89 $ — в минусе и ниже основной книги +157.48 $ (ячейка $10000) |
| m08 | фильтр | `price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 1` | 41.94 | 195 | -0.42 % | +9.36 % | +0.06 % (не хуже 0.75) | отставлена: за 10 суток -17.39 $ — в минусе и ниже основной книги +157.48 $ (ячейка $10000) |
| m09 | ТВХ | `px_1h >= 0.004 и crowd_bybit_shift <= -0.03 и buy_share <= 0.5, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` | 34.9 | 107 | -2.47 % | +9.21 % | -3.19 % | отставлена: за 10 суток -46.47 $ — в минусе и ниже основной книги -36.30 $ (ячейка $10000) |
| m10 | ТВХ | `funding >= 5e-05 и px_1h >= 0.005 и oi_1h >= 0.01, окно 4 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 34.9 | 143 | -0.97 % | +9.21 % | -2.70 % | отставлена: за 10 суток -158.89 $ — в минусе и ниже основной книги -117.57 $ (ячейка $10000) |
| m11 | ТВХ | `since_signal >= 0.015 и burst_ratio <= 0.8 и trades_ratio <= 1, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 26.94 | 82 | -0.93 % | +9.64 % | -3.52 % | отставлена: за 10 суток -121.16 $ — в минусе и ниже основной книги -36.30 $ (ячейка $10000) |
| m12 | фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 3 и price_moves_to_decision.4h_pct >= 5` | 26.94 | 444 | +18.35 % | +9.64 % | +14.31 % (не хуже 0.0) | живая |
| m13 | фильтр | `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.1 и price_moves_to_decision.1h_pct >= 1` | 19.94 | 354 | +9.12 % | +9.23 % | +9.22 % (не хуже 0.6) | живая |
| m14 | фильтр | `book_rules.lev >= 10 и derived.name_floor_share >= 0.35` | 19.94 | 339 | +10.33 % | +9.23 % | +10.12 % (не хуже 0.15) | живая |
| m15 | ТВХ | `burst_ratio <= 0.5 и since_signal >= 0.015, окно 6 ч; стоп 8 %, тейк обещание ×2, плечо книги` | 11.94 | 85 | +0.88 % | +8.73 % | -1.38 % | живая |
| m16 | ТВХ | `px_4h >= 0.04 и trades_ratio <= 0.8 и btc_4h <= 0.002, окно 6 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 11.94 | 42 | -0.82 % | +8.73 % | -1.61 % | отставлена: за 10 суток -70.49 $ — в минусе и ниже основной книги +1352.48 $ (ячейка $10000) |
| m17 | ТВХ | `burst_ratio <= 0.5 и px_4h >= 0.03, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 3.94 | 6 | -0.36 % | +1.33 % | -0.73 % | живая |
| m18 | фильтр | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.1h_pct >= -2` | 3.94 | 58 | +1.70 % | +1.33 % | +1.30 % (не хуже 0.35) | живая |

**Группой:** лучше основной книги 3 из 6 живых с позициями; без эджа ожидается около половины — это не вердикт.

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
| фильтр | `price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 1` | 180 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 10 и derived.name_floor_share >= 0.35` | 106 | 0.003 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 15` | 189 | 0.075 | проходит |
| фильтр | `price_moves_to_decision.1h_pct >= 3 и crowd_positioning.bybit.now < 0.45` | 91 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 3 и price_moves_to_decision.4h_pct >= 5` | 146 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 10 и price_moves_to_decision.24h_pct >= 20 и derived.name_floor_share >= 0.3` | 77 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.1h_pct >= -2` | 109 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 5` | 168 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 10 и price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 0` | 82 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 2.5` | 83 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.1h_pct >= 1 и price_moves_to_decision.4h_pct >= 1.5` | 96 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 10 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` | 42 | 0.0 | проходит |
| фильтр | `price_moves_to_decision.1h_pct >= 10` | 40 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.24h_pct >= 200` | 33 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 5 и price_moves_to_decision.24h_pct >= 50` | 41 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5` | 41 | 0.003 | проходит |
| фильтр | `price_moves_to_decision.24h_pct >= 50 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` | 67 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.4h_pct >= 25 и price_moves_to_decision.1h_pct >= 0` | 83 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 3 и price_moves_to_decision.1h_pct >= 0` | 110 | 0.0 | проходит |
| фильтр | `book_rules.lev >= 5 и price_moves_to_decision.1h_pct >= 4 и price_moves_to_decision.4h_pct >= 3` | 74 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 8` | 34 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 5` | 100 | 0.0 | проходит |
| фильтр | `derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.4h_pct >= 3` | 100 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.1 и price_moves_to_decision.1h_pct >= 1` | 111 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и book_rules.lev >= 5 и price_moves_to_decision.24h_pct >= 3` | 13 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и price_moves_to_decision.168h_pct <= -30 и price_moves_to_decision.4h_pct >= 0` | 73 | 0.583 | подходящие не хуже остальных |
| фильтр | `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 25` | 56 | 0.003 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.4h_pct >= 10` | 22 | 0.08 | проходит |
| фильтр | `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.1h_pct >= 1` | 85 | 0.0 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5 и price_moves_to_decision.4h_pct >= 0` | 34 | 0.04 | проходит |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct <= -50` | 3 | 0.0 | подходящих 3 < 10 |
| фильтр | `book_rules.lev >= 10 и price_moves_to_decision.4h_pct <= -10 и price_moves_to_decision.1h_pct >= 2` | 2 | 0.01 | подходящих 2 < 10 |
| фильтр | `book_rules.fav_bp >= 0 и price_moves_to_decision.168h_pct <= -45` | 15 | 0.003 | проходит |
| ТВХ | `since_signal >= 0.03 и buy_share <= 0.47, окно 4 ч` | 238 | 0.0 | проходит |
| ТВХ | `crowd_bybit_shift <= -0.06 и px_1h >= 0.005, окно 4 ч` | 579 | 0.6125 | случайный час не хуже в 0.6125 > 0.2 |
| ТВХ | `oi_1h <= -0.02 и since_signal >= 0.01, окно 5 ч` | 485 | 0.0 | проходит |
| ТВХ | `burst_ratio >= 2 и depth_eat_ask >= 1000 и px_1h >= 0.01, окно 3 ч` | 175 | 0.6825 | случайный час не хуже в 0.6825 > 0.2 |
| ТВХ | `funding >= 0.0001 и since_signal >= 0, окно 6 ч` | 288 | 0.005 | проходит |
| ТВХ | `px_4h >= 0.06 и burst_ratio <= 0.8 и oi_1h <= -0.01, окно 6 ч` | 199 | 0.4225 | случайный час не хуже в 0.4225 > 0.2 |
| ТВХ | `since_signal >= 0.03 и buy_share <= 0.47 и crowd_bybit_shift >= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 179 | 0.0 | проходит |
| ТВХ | `funding >= 0.0001 и px_1h >= 0.01 и trades_ratio <= 1, окно 4 ч` | 110 | 0.635 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit >= 0.6 и oi_1h <= -0.02 и px_1h <= 0, окно 6 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 650 | 0.82 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 594 | 0.0 | проходит |
| ТВХ | `since_signal >= 0.03 и oi_1h <= -0.02, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 218 | 0.0 | проходит |
| ТВХ | `since_signal >= 0.01 и px_1h <= -0.01, окно 5 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 469 | 0.0 | проходит |
| ТВХ | `burst_ratio <= 0.5 и since_signal >= 0.015, окно 6 ч; стоп 8 %, тейк обещание ×2, плечо книги` | 546 | 0.0025 | проходит |
| ТВХ | `funding >= 0.0001 и px_1h <= 0 и crowd_bybit >= 0.55, окно 4 ч` | 85 | 0.8875 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч` | 594 | 0.0 | проходит |
| ТВХ | `oi_1h <= -0.01 и px_1h >= 0, окно 4 ч; стоп 3 %, тейк обещание ×2, равный риск` | 466 | 0.02 | в час правила не лучше, чем в час сигнала |
| ТВХ | `burst_ratio <= 0.5 и px_4h >= 0.03, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 350 | 0.0025 | проходит |
| ТВХ | `crowd_bybit_shift >= 0.03 и btc_1h <= 0, окно 5 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 935 | 0.13 | в час правила не лучше, чем в час сигнала |
| ТВХ | `funding >= 0.0001 и crowd_bybit >= 0.55, окно 6 ч; стоп 5 %, тейк обещание ×2, равный риск` | 103 | 0.1125 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.025 и buy_share <= 0.48, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 322 | 0.0025 | проходит |
| ТВХ | `px_1h >= 0.01 и oi_1h <= -0.015, окно 6 ч; стоп 3 %, тейк обещание ×3, равный риск` | 190 | 0.0725 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit >= 0.6 и burst_ratio <= 0.6 и since_signal >= 0, окно 5 ч; стоп 2 %, тейк обещание ×2, равный риск` | 140 | 0.7775 | в час правила не лучше, чем в час сигнала |
| ТВХ | `funding >= 0.0001 и px_4h >= 0.03 и btc_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 142 | 0.0025 | проходит |
| ТВХ | `since_signal >= 0.03 и oi_1h <= -0.02 и buy_share <= 0.5, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 173 | 0.0 | проходит |
| ТВХ | `px_1h >= 0.015 и burst_ratio <= 0.6 и btc_1h <= 0, окно 6 ч` | 535 | 0.5975 | случайный час не хуже в 0.5975 > 0.2 |
| ТВХ | `crowd_bybit_shift >= 0.03 и px_1h <= 0, окно 4 ч; стоп 3 %, тейк обещание ×3, равный риск` | 538 | 0.2625 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.02 и funding >= 0.0001 и oi_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 78 | 0.225 | случайный час не хуже в 0.225 > 0.2 |
| ТВХ | `px_4h >= 0.04 и trades_ratio <= 0.8 и btc_4h <= 0.002, окно 6 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 327 | 0.0 | проходит |
| ТВХ | `burst_ratio >= 2 и px_1h >= 0.01 и oi_1h <= -0.005, окно 4 ч` | 94 | 0.85 | случайный час не хуже в 0.85 > 0.2 |
| ТВХ | `since_signal >= 0.02 и oi_1h <= -0.01 и btc_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 335 | 0.0 | проходит |
| ТВХ | `funding >= 0.0001 и buy_share >= 0.55 и btc_1h <= 0, окно 5 ч; стоп 3 %, тейк обещание ×3, равный риск` | 50 | 0.005 | проходит |
| ТВХ | `px_1h >= 0.02 и trades_ratio <= 0.9 и crowd_bybit >= 0.55, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` | 360 | 0.3625 | случайный час не хуже в 0.3625 > 0.2 |
| ТВХ | `crowd_bybit >= 0.55 и btc_4h <= -0.002 и buy_share >= 0.52, окно 6 ч; стоп 2 %, тейк обещание ×3, равный риск` | 338 | 0.0 | проходит |
| ТВХ | `px_1h >= 0.004 и crowd_bybit_shift <= -0.03 и buy_share <= 0.5, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` | 531 | 0.0 | проходит |
| ТВХ | `px_1h >= 0.004 и oi_1h <= -0.005 и btc_24h >= -0.0196, окно 6 ч` | 571 | 0.8625 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.015 и burst_ratio <= 0.8 и trades_ratio <= 1, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` | 637 | 0.015 | проходит |
| ТВХ | `funding >= 5e-05 и px_1h >= 0.005 и oi_1h >= 0.01, окно 4 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 443 | 0.1475 | проходит |
| ТВХ | `oi_1h <= -0.02 и px_1h <= 0 и btc_4h >= -0.003, окно 6 ч; стоп 3 %, тейк обещание ×2, плечо книги` | 1739 | 1.0 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit_shift <= -0.05 и since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` | 124 | 0.095 | проходит |
| ТВХ | `burst_ratio >= 2 и px_1h >= 0.015 и buy_share <= 0.5, окно 4 ч; стоп 3 %, тейк обещание ×3, плечо книги` | 213 | 0.8925 | в час правила не лучше, чем в час сигнала |
| ТВХ | `funding >= 5e-05 и oi_1h >= 0.02 и btc_1h <= 0, окно 6 ч; стоп 2 %, тейк обещание ×3, равный риск` | 132 | 1.0 | случайный час не хуже в 1.0 > 0.2 |
| ТВХ | `px_1h <= -0.01 и buy_share <= 0.48 и oi_24h <= 1.4, окно 4 ч; без стопа, тейк обещание ×3, плечо книги` | 1305 | 0.8575 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit_shift >= 0.01 и btc_4h >= -0.01 и trades_ratio <= 1.5, окно 5 ч; без стопа, тейк обещание ×3, плечо книги` | 1302 | 0.9425 | в час правила не лучше, чем в час сигнала |
| ТВХ | `oi_1h <= -0.02 и px_1h >= 0.005 и funding <= 5e-05, окно 6 ч; стоп 3 %, тейк обещание ×3, равный риск` | 198 | 0.26 | в час правила не лучше, чем в час сигнала |
| ТВХ | `burst_ratio >= 2 и buy_share <= 0.5 и oi_24h <= 1.5, окно 4 ч; без стопа, тейк обещание ×3, плечо книги` | 596 | 0.89 | в час правила не лучше, чем в час сигнала |
| ТВХ | `px_1h <= -0.01 и buy_share <= 0.48 и btc_1h <= 0.001, окно 4 ч; стоп 3 %, тейк обещание ×3, равный риск` | 926 | 0.22 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.02 и oi_1h <= -0.01 и buy_share <= 0.5, окно 6 ч; стоп 3 %, тейк обещание ×3, равный риск` | 253 | 0.0 | проходит |
| ТВХ | `crowd_bybit_shift >= 0.02 и px_1h <= 0 и spread_bp <= 8, окно 5 ч; стоп 5 %, тейк обещание ×3, плечо книги` | 968 | 0.8825 | в час правила не лучше, чем в час сигнала |
| ТВХ | `burst_ratio >= 2 и px_1h >= 0.015 и oi_1h <= 0, окно 4 ч; стоп 3 %, тейк обещание ×3, равный риск` | 31 | 0.3425 | в час правила не лучше, чем в час сигнала |
| ТВХ | `oi_1h <= -0.02 и px_1h <= -0.005 и crowd_bybit_shift >= 0, окно 4 ч` | 1091 | 1.0 | в час правила не лучше, чем в час сигнала |
| ТВХ | `burst_ratio >= 2 и buy_share <= 0.45 и since_signal >= 0.01, окно 5 ч; стоп 3 %, тейк обещание ×3, равный риск` | 58 | 0.04 | проходит |
| ТВХ | `funding <= -0.001 и oi_1h <= -0.01 и btc_1h <= 0, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` | 1214 | 0.2425 | случайный час не хуже в 0.2425 > 0.2 |
| ТВХ | `px_4h >= 0.03 и oi_1h <= -0.01 и buy_share <= 0.5, окно 6 ч; стоп 5 %, тейк обещание ×3, плечо книги` | 653 | 0.075 | проходит |
| ТВХ | `px_1h <= -0.01 и buy_share <= 0.45 и btc_1h <= 0.002, окно 6 ч; стоп 5 %, тейк обещание ×3, плечо книги` | 963 | 1.0 | в час правила не лучше, чем в час сигнала |
| ТВХ | `crowd_bybit_shift >= 0.02 и oi_1h <= -0.01, окно 6 ч; стоп 3 %, тейк обещание ×3, равный риск` | 742 | 0.96 | в час правила не лучше, чем в час сигнала |
| ТВХ | `since_signal >= 0.03 и burst_ratio <= 0.6 и oi_1h <= 0, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` | 178 | 0.1725 | проходит |
| ТВХ | `funding >= 0 и px_1h <= -0.005, окно 5 ч; стоп 3 %, тейк обещание ×3, плечо книги` | 659 | 0.35 | в час правила не лучше, чем в час сигнала |
| выход | `name_floor_share >= 0.282 → стоп 3 %, тейк обещание ×3, равный риск` | 577 | 0.0 | в ячейке не лучше, чем с выходом книги |
| выход | `depth_eat_bid <= 220 → стоп 3 %, тейк обещание ×2, равный риск` | 312 | 0.3875 | в ячейке не лучше, чем с выходом книги |
| выход | `spread_bp >= 9 → стоп 8 %, тейк обещание ×3, плечо книги` | 594 | 0.9175 | в ячейке не лучше, чем с выходом книги |
| выход | `btc_24h <= -0.0038 → стоп 8 %, тейк обещание ×2, плечо книги` | 1344 | 0.9725 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.282 и spread_bp >= 7 → стоп 3 %, тейк обещание ×3, равный риск` | 200 | 0.015 | проходит |
| выход | `depth_eat_bid <= 220 и depth_eat_ask <= 221 → стоп 3 %, тейк обещание ×2, равный риск` | 283 | 0.495 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.35 → стоп 2 %, тейк обещание ×3, равный риск` | 221 | 0.0025 | проходит |
| выход | `spread_bp >= 9 и btc_24h <= -0.0038 → стоп 8 %, тейк обещание ×3, плечо книги` | 277 | 0.4725 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.282 и depth_eat_bid <= 220 → стоп 3 %, тейк обещание ×2, равный риск` | 126 | 0.0625 | проходит |
| выход | `depth_eat_bid <= 220 и crowd_bybit_shift >= -0.009 → стоп 3 %, тейк обещание ×2, равный риск` | 182 | 0.4225 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.4 → стоп 2 %, тейк обещание ×3, равный риск` | 166 | 0.0 | проходит |
| выход | `name_floor_share >= 0.282 и crowd_bybit >= 0.55 → стоп 3 %, тейк обещание ×3, равный риск` | 278 | 0.475 | в ячейке не лучше, чем с выходом книги |
| выход | `crowd_bn_top >= 0.58 → стоп 2 %, тейк обещание ×3, равный риск` | 180 | 0.8775 | в ячейке не лучше, чем с выходом книги |
| выход | `funding >= 5e-05 → стоп 1 %, тейк обещание ×2, равный риск` | 279 | 0.055 | в ячейке не лучше, чем с выходом книги |
| выход | `px_168h >= 0.38 → стоп 3 %, тейк обещание ×3, равный риск` | 500 | 0.98 | в ячейке не лучше, чем с выходом книги |
| выход | `oi_24h >= 0.25 и oi_24h <= 1 → стоп 5 %, тейк обещание ×1, равный риск` | 499 | 0.96 | в ячейке не лучше, чем с выходом книги |
| выход | `crowd_bn_top >= 0.58 и funding >= 5e-05 → стоп 1 %, тейк обещание ×3, равный риск` | 101 | 1.0 | в ячейке не лучше, чем с выходом книги |
| выход | `btc_24h <= -0.0059 и spread_bp >= 8.7 → стоп 8 %, тейк обещание ×3, плечо книги` | 282 | 0.32 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.105 и name_floor_share <= 0.256 и crowd_bn_top <= 0.533 → без стопа, тейк обещание ×3, плечо книги` | 233 | 0.7775 | в ячейке не лучше, чем с выходом книги |
| выход | `btc_dom <= 59.42 и signal_rr >= 1.05 → без стопа, тейк обещание ×3, плечо книги` | 1153 | 0.67 | случайные не хуже в 0.67 > 0.2 |
| выход | `mcap_24h <= -3.2 и btc_24h <= -0.0059 → стоп 8 %, тейк обещание ×3, плечо книги` | 1094 | 0.9725 | в ячейке не лучше, чем с выходом книги |
| выход | `fng <= 28 → стоп 2 %, тейк обещание ×1, равный риск` | 960 | 0.1 | в ячейке не лучше, чем с выходом книги |
| выход | `funding >= 8e-06 → стоп 2 %, тейк обещание ×3, равный риск` | 181 | 0.02 | в ячейке не лучше, чем с выходом книги |
| выход | `fng <= 28 и funding >= 0 → стоп 2 %, тейк обещание ×2, равный риск` | 186 | 0.015 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.125 и name_floor_share <= 0.28 и depth_eat_ask >= 230 → без стопа, тейк обещание ×3, плечо книги` | 587 | 1.0 | в ячейке не лучше, чем с выходом книги |
| выход | `crowd_bn_top <= 0.5285 и fng >= 28 → без стопа, тейк обещание ×3, плечо книги` | 0 | None | подходящих 0 < 10 |
| выход | `name_floor_share >= 0.13 и name_floor_share <= 0.26 и oi_24h <= 0.12 → без стопа, тейк обещание ×3, плечо книги` | 227 | 0.9875 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.28 и crowd_bybit >= 0.55 и spread_bp >= 6 → стоп 3 %, тейк обещание ×3, равный риск` | 124 | 0.1525 | в ячейке не лучше, чем с выходом книги |
| выход | `fng <= 28 и funding >= 0 и btc_24h <= -0.005 → стоп 2 %, тейк обещание ×2, равный риск` | 68 | 0.52 | в ячейке не лучше, чем с выходом книги |
| выход | `btc_24h <= -0.0196 и name_floor_share >= 0.2 → стоп 3 %, тейк обещание ×2, равный риск` | 271 | 0.7825 | в ячейке не лучше, чем с выходом книги |
| выход | `trades_ratio >= 1.73 → стоп 1 %, тейк обещание ×3, равный риск` | 626 | 0.975 | в ячейке не лучше, чем с выходом книги |
| выход | `btc_dom >= 58.05 и btc_dom <= 59.23 → стоп 2 %, тейк обещание ×3, равный риск` | 84 | 0.0 | проходит |
| выход | `oi_24h >= 0.77 → стоп 2 %, тейк обещание ×2, равный риск` | 374 | 0.72 | в ячейке не лучше, чем с выходом книги |
| выход | `funding >= 5e-05 → стоп 2 %, тейк обещание ×3, равный риск` | 167 | 0.0675 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.282 и spread_bp >= 7 и trades_ratio >= 1 → стоп 3 %, тейк обещание ×3, равный риск` | 134 | 0.2475 | в ячейке не лучше, чем с выходом книги |
| выход | `name_floor_share >= 0.3 и btc_4h <= -0.003 → стоп 2 %, тейк обещание ×3, равный риск` | 145 | 0.0675 | в ячейке не лучше, чем с выходом книги |
| выход | `funding >= 0 и crowd_bybit_shift <= -0.03 → стоп 2 %, тейк обещание ×3, равный риск` | 100 | 0.0 | проходит |
| выход | `oi_24h >= 0.8 и btc_1h <= -0.001 → стоп 2 %, тейк обещание ×3, равный риск` | 158 | 0.2625 | в ячейке не лучше, чем с выходом книги |
| выход | `signal_rr <= 0.79 и name_floor_share >= 0.2 → стоп 3 %, тейк обещание ×3, равный риск` | 326 | 0.0 | проходит |
| выход | `signal_rr <= 0.79 и name_floor_share >= 0.25 и spread_bp >= 5 → стоп 3 %, тейк обещание ×3, равный риск` | 134 | 0.0 | проходит |
| выход | `funding >= 0 и crowd_bybit_shift <= -0.03 и name_floor_share >= 0.2 → стоп 2 %, тейк обещание ×3, равный риск` | 58 | 0.0 | проходит |
| выход | `px_168h >= 0.345 и spread_bp <= 4.5 → без стопа, тейк обещание ×3, плечо книги` | 324 | 0.0 | проходит |
| закрытие | `oi_1h >= 0.03 и px_1h >= 0.02 и crowd_bybit_shift <= -0.05` | 463 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `btc_1h >= 0.004 и buy_share >= 0.6` | 389 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `oi_1h >= 0.04 и btc_1h >= 0.004 и crowd_bybit_shift <= -0.08` | 75 | 0.94 | случайный час не хуже в 0.94 > 0.2 |
| закрытие | `since_signal >= 0.06 и oi_1h >= 0.02 и buy_share >= 0.55` | 126 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `crowd_bybit_shift <= -0.08 и btc_4h >= 0.006 и px_1h >= 0.01` | 155 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `name_floor_share >= 0.25 и px_1h >= 0.02` | 727 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `oi_1h >= 0.04 и buy_share >= 0.6 и name_floor_share >= 0.25` | 32 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `oi_1h >= 0.04 и buy_share >= 0.6 и px_1h >= 0.02` | 71 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `btc_1h >= 0.006 и px_1h >= 0.02 и oi_1h >= 0.03` | 147 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `name_floor_share >= 0.27 и oi_1h >= 0.02` | 582 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `name_floor_share >= 0.27 и btc_1h >= 0.004 и buy_share >= 0.55` | 132 | 0.995 | случайный час не хуже в 0.995 > 0.2 |
| закрытие | `oi_1h >= 0.04 и crowd_bybit_shift <= -0.1 и px_4h >= 0.04` | 121 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `btc_4h >= 0.012 и buy_share >= 0.62 и since_signal >= 0.04` | 24 | 0.9975 | закрыть не лучше, чем держать |
| закрытие | `oi_1h >= 0.04 и btc_1h >= 0.004 и crowd_bybit_shift <= -0.08` | 62 | 0.97 | случайный час не хуже в 0.97 > 0.2 |
| закрытие | `name_floor_share >= 0.3 и btc_1h >= 0.005 и buy_share >= 0.58` | 46 | 0.9825 | случайный час не хуже в 0.9825 > 0.2 |
| закрытие | `name_floor_share >= 0.3 и btc_1h >= 0.005 и oi_1h >= 0.02` | 131 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `name_floor_share >= 0.28 и px_1h >= 0.015 и buy_share >= 0.57` | 102 | 1.0 | случайный час не хуже в 1.0 > 0.2 |
| закрытие | `name_floor_share >= 0.3 и crowd_bybit_shift <= -0.08 и btc_4h >= 0.006` | 70 | 1.0 | закрыть не лучше, чем держать |
| закрытие | `name_floor_share >= 0.3 и btc_1h >= 0.004 и buy_share >= 0.57` | 74 | 1.0 | случайный час не хуже в 1.0 > 0.2 |
| закрытие | `oi_1h >= 0.04 и buy_share >= 0.6 и btc_4h >= 0.008` | 29 | 0.9925 | закрыть не лучше, чем держать |

Прошли порог, ждут места: `crowd_bybit >= 0.55 и btc_4h <= -0.002 и buy_share >= 0.52, окно 6 ч; стоп 2 %, тейк обещание ×3, равный риск` — предел 2 новых за 7 суток; `since_signal >= 0.02 и oi_1h <= -0.01 и btc_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` — предел 2 новых за 7 суток; `since_signal >= 0.02 и oi_1h <= -0.01 и buy_share <= 0.5, окно 6 ч; стоп 3 %, тейк обещание ×3, равный риск` — предел 2 новых за 7 суток; `since_signal >= 0.03 и buy_share <= 0.47, окно 4 ч` — предел 2 новых за 7 суток; `since_signal >= 0.03 и oi_1h <= -0.02, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `since_signal >= 0.03 и buy_share <= 0.47 и crowd_bybit_shift >= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` — предел 2 новых за 7 суток; `since_signal >= 0.03 и oi_1h <= -0.02 и buy_share <= 0.5, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 5` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 3 и price_moves_to_decision.1h_pct >= 0` — предел 2 новых за 7 суток; `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 5` — предел 2 новых за 7 суток; `derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.4h_pct >= 3` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и price_moves_to_decision.1h_pct >= 1 и price_moves_to_decision.4h_pct >= 1.5` — предел 2 новых за 7 суток; `price_moves_to_decision.1h_pct >= 3 и crowd_positioning.bybit.now < 0.45` — предел 2 новых за 7 суток; `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.1h_pct >= 1` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 2.5` — предел 2 новых за 7 суток; `book_rules.fav_bp <= 0 и price_moves_to_decision.4h_pct >= 25 и price_moves_to_decision.1h_pct >= 0` — предел 2 новых за 7 суток; `book_rules.lev >= 10 и price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 0` — предел 2 новых за 7 суток; `book_rules.lev >= 10 и price_moves_to_decision.24h_pct >= 20 и derived.name_floor_share >= 0.3` — предел 2 новых за 7 суток; `book_rules.lev >= 5 и price_moves_to_decision.1h_pct >= 4 и price_moves_to_decision.4h_pct >= 3` — предел 2 новых за 7 суток; `price_moves_to_decision.24h_pct >= 50 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` — предел 2 новых за 7 суток; `book_rules.lev >= 10 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` — предел 2 новых за 7 суток; `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 5 и price_moves_to_decision.24h_pct >= 50` — предел 2 новых за 7 суток; `price_moves_to_decision.1h_pct >= 10` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 8` — предел 2 новых за 7 суток; `book_rules.fav_bp <= 0 и price_moves_to_decision.24h_pct >= 200` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и book_rules.lev >= 5 и price_moves_to_decision.24h_pct >= 3` — предел 2 новых за 7 суток; `since_signal >= 0.025 и buy_share <= 0.48, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `funding >= 0.0001 и px_4h >= 0.03 и btc_1h <= 0, окно 6 ч; стоп 5 %, тейк обещание ×2, плечо книги` — предел 2 новых за 7 суток; `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 25` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и price_moves_to_decision.168h_pct <= -45` — предел 2 новых за 7 суток; `funding >= 0.0001 и since_signal >= 0, окно 6 ч` — предел 2 новых за 7 суток; `funding >= 0.0001 и buy_share >= 0.55 и btc_1h <= 0, окно 5 ч; стоп 3 %, тейк обещание ×3, равный риск` — предел 2 новых за 7 суток; `burst_ratio >= 2 и buy_share <= 0.45 и since_signal >= 0.01, окно 5 ч; стоп 3 %, тейк обещание ×3, равный риск` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5 и price_moves_to_decision.4h_pct >= 0` — предел 2 новых за 7 суток; `px_4h >= 0.03 и oi_1h <= -0.01 и buy_share <= 0.5, окно 6 ч; стоп 5 %, тейк обещание ×3, плечо книги` — предел 2 новых за 7 суток; `book_rules.fav_bp >= 0 и price_moves_to_decision.4h_pct >= 10` — предел 2 новых за 7 суток; `crowd_bybit_shift <= -0.05 и since_signal >= 0.02 и buy_share <= 0.48, окно 6 ч; стоп 3 %, тейк обещание ×2, равный риск` — предел 2 новых за 7 суток; `since_signal >= 0.03 и burst_ratio <= 0.6 и oi_1h <= 0, окно 6 ч; без стопа, тейк обещание ×3, плечо книги` — предел 2 новых за 7 суток
