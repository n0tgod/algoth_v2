# Уроки судьи (спека 19 §11.4)

Посчитано 2026-12-11T07:00:02Z; случаев 1634 (с разбором 1634); пороги: всего ≥ 20, в половине ≥ 8, случайные того же размера не хуже в ≤ 10% из 400.

## Действующие (читает ветка ai_learn)

| что | правило | условие | подходит (1-я / 2-я) | результат: подходящие vs остальные (всего) | случайные не лучше правила (1-я / 2-я) | почему не принято |
|---|---|---|---|---|---|---|
| не брать | Skip shorts into a pump that is still accelerating: 4h move at least +10% and the last hour still up at least 1%. | `price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 1` | 85 / 71 | -16.7 % vs +3.6 % | 0.0 / 0.0 | — |
| не брать | Skip high-leverage shorts on names where the book already hit the floor in a large share of past positions. | `book_rules.lev >= 10 и derived.name_floor_share >= 0.35` | 61 / 36 | -9.8 % vs +2.4 % | 0.003 / 0.005 | — |
| не брать | Skip 20x+ shorts on names already up 15% or more in 24h. | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 15` | 80 / 85 | -6.7 % vs +2.6 % | 0.022 / 0.005 | — |
| не брать | Skip shorts when the 1h bounce is strong (3% or more) and Bybit longs are below 0.45. | `price_moves_to_decision.1h_pct >= 3 и crowd_positioning.bybit.now < 0.45` | 36 / 42 | -23.5 % vs +2.9 % | 0.0 / 0.0 | — |
| не брать | Skip shorts into a pump that is still running hard: last hour up 3% or more and 4h up 5% or more, at any leverage. | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 3 и price_moves_to_decision.4h_pct >= 5` | 65 / 63 | -17.9 % vs +3.3 % | 0.0 / 0.0 | — |
| не брать | Skip 10x+ shorts on names up 20% or more in 24h when the book has already floored on a large share of past entries in that name. | `book_rules.lev >= 10 и price_moves_to_decision.24h_pct >= 20 и derived.name_floor_share >= 0.3` | 40 / 33 | -16.4 % vs +2.5 % | 0.0 / 0.0 | — |
| не брать | Skip 20x+ shorts on names up 20% or more in 24h unless the last hour is already down at least 2%. | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.1h_pct >= -2` | 47 / 52 | -18.6 % vs +3.0 % | 0.06 / 0.0 | — |
| не брать | Skip 20x+ shorts on names whose last 4h is up 5% or more. | `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 5` | 69 / 71 | -10.0 % vs +2.8 % | 0.215 / 0.0 | первая половина не держит |
| не брать | Skip shorts at 10x or more while the 4h move is at least +10% and the last hour is still not falling. | `book_rules.lev >= 10 и price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 0` | 37 / 33 | -32.7 % vs +3.2 % | 0.0 / 0.0 | — |
| не брать | Skip 20x+ shorts while the last hour is still up 2.5% or more, whatever the 4h move. | `book_rules.lev >= 20 и book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 2.5` | 30 / 40 | -40.9 % vs +3.6 % | 0.0 / 0.0 | — |
| брать | Take shorts on names up 20% or more in 24h when Binance global retail is heavily short (0.40 or below) but Binance top traders still lean long (0.55 or above). | `price_moves_to_decision.24h_pct >= 20 и crowd_positioning.bn_global.now <= 0.4 и crowd_positioning.bn_top.now >= 0.55` | 29 / 35 | +13.4 % vs +1.2 % | 0.005 / 0.438 | вторая половина не держит |
| не брать | Skip 20x+ shorts while both the last hour (+1% or more) and the last 4h (+1.5% or more) are still rising. | `book_rules.lev >= 20 и price_moves_to_decision.1h_pct >= 1 и price_moves_to_decision.4h_pct >= 1.5` | 39 / 44 | -33.1 % vs +3.5 % | 0.0 / 0.0 | — |
| не брать | Skip 10x+ shorts when the Bybit crowd is already heavily short (long share 0.36 or below) and the last hour is not falling. | `book_rules.lev >= 10 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` | 17 / 20 | -33.0 % vs +2.5 % | 0.083 / 0.0 | — |
| не брать | Skip shorts while the last hour is still up 10% or more. | `price_moves_to_decision.1h_pct >= 10` | 16 / 20 | -29.6 % vs +2.4 % | 0.003 / 0.0 | — |
| не брать | Skip shorts on names up 200% or more in 24h; parabolic runners keep squeezing past the floor. | `book_rules.fav_bp <= 0 и price_moves_to_decision.24h_pct >= 200` | 8 / 25 | -37.4 % vs +2.5 % | 0.005 / 0.0 | — |
| не брать | Skip shorts when the last hour is still up 5% or more on a name already up 50% or more in 24h, whatever the 4h move. | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 5 и price_moves_to_decision.24h_pct >= 50` | 12 / 25 | -36.8 % vs +2.6 % | 0.0 / 0.0 | — |
| брать | Take shorts on names up 20% or more in 24h when Binance global retail has already swung heavily short (long share 0.40 or below) and the last 4h is no longer racing (4h move at most +8%). | `crowd_positioning.bn_global.now <= 0.4 и price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.4h_pct <= 8` | 38 / 25 | +13.1 % vs +1.2 % | 0.095 / 0.013 | — |
| не брать | Skip longs on names already up 5% or more in 24h; the book's long side works as a dip-buy, not as a chase. | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5` | 25 / 9 | -13.0 % vs +2.0 % | 0.013 / 0.022 | — |
| не брать | Skip shorts at any leverage on names up 50% or more in 24h when the Bybit crowd is already heavily short (0.36 or below) and the last hour is not falling. | `price_moves_to_decision.24h_pct >= 50 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` | 26 / 34 | -26.4 % vs +2.7 % | 0.033 / 0.0 | — |
| не брать | Skip shorts at any leverage while the 4h move is +25% or more and the last hour is still not falling. | `book_rules.fav_bp <= 0 и price_moves_to_decision.4h_pct >= 25 и price_moves_to_decision.1h_pct >= 0` | 31 / 43 | -25.4 % vs +3.0 % | 0.0 / 0.0 | — |

## Предложенные, ждут данных

| что | правило | условие | подходит (1-я / 2-я) | результат: подходящие vs остальные (всего) | случайные не лучше правила (1-я / 2-я) | почему не принято |
|---|---|---|---|---|---|---|
| не брать | Skip shorts where the Bybit crowd swung sharply short in 24h while price is still rising over 4h. | `derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.4h_pct >= 3` | 45 / 49 | -9.1 % vs +2.3 % | 0.37 / 0.0 | первая половина не держит |
| не брать | Skip shorts where the Bybit crowd swung short by at least 10 points in 24h while the last hour is still up at least 1%. | `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.1 и price_moves_to_decision.1h_pct >= 1` | 51 / 51 | -14.9 % vs +2.8 % | 0.318 / 0.0 | первая половина не держит |
| брать | Take shorts on names up 30% or more in 24h when the 4h move is already flat or negative, so the pump is rolling over. | `book_rules.fav_bp <= 0 и price_moves_to_decision.24h_pct >= 30 и price_moves_to_decision.4h_pct <= 0` | 30 / 24 | +15.2 % vs +1.2 % | 0.4 / 0.0 | первая половина не держит |
| брать | Take shorts at 10x or less when the Bybit crowd swung short by 18 points or more in 24h but the 4h move is below +5%. | `derived.crowd_bybit_shift_24h <= -0.18 и price_moves_to_decision.4h_pct <= 5 и book_rules.lev <= 10` | 32 / 17 | +8.9 % vs +1.5 % | 0.145 / 0.182 | первая половина не держит |
| не брать | Skip longs on names already up 8% or more in 24h; the book should not chase a pump from the long side. | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 8` | 24 / 7 | -14.1 % vs +2.0 % | 0.015 / 0.01 | вторая половина не держит |
| не брать | Skip longs at 5x or more when the name is up in the last 24h. | `book_rules.fav_bp >= 0 и book_rules.lev >= 5 и price_moves_to_decision.24h_pct >= 3` | 5 / 6 | -44.1 % vs +2.0 % | 0.0 / 0.035 | подходящих 11 < 20 |
| брать | Take shorts at 10x or less when the Bybit crowd has collapsed to heavily short (long share 0.32 or below) after swinging short by 12 points or more in 24h. | `crowd_positioning.bybit.now <= 0.32 и derived.crowd_bybit_shift_24h <= -0.12 и book_rules.lev <= 10` | 22 / 12 | +6.9 % vs +1.6 % | 0.105 / 0.625 | первая половина не держит |
| брать | Take shorts at 10x or less when both Bybit and Binance global crowds swung sharply short (Bybit shift of 18 points or more, Binance global long share 0.42 or below). | `derived.crowd_bybit_shift_24h <= -0.18 и crowd_positioning.bn_global.now <= 0.42 и book_rules.lev <= 10` | 19 / 24 | +7.4 % vs +1.5 % | 0.085 / 0.405 | вторая половина не держит |
| брать | Take shorts when both Bybit and Binance global retail are heavily short (Bybit long share 0.34 or below, Binance global 0.40 or below) and the last hour is not spiking (1h move at most +3%). | `crowd_positioning.bybit.now <= 0.34 и crowd_positioning.bn_global.now <= 0.4 и price_moves_to_decision.1h_pct <= 3` | 56 / 28 | +4.1 % vs +1.5 % | 0.035 / 0.97 | вторая половина не держит |
| брать | Take shorts when the Bybit crowd swung short by 7 points or more in 24h to a long share of 0.34 or below, while the 4h move is at most +8%. | `crowd_positioning.bybit.now <= 0.34 и derived.crowd_bybit_shift_24h <= -0.07 и price_moves_to_decision.4h_pct <= 8` | 46 / 21 | -1.7 % vs +1.8 % | 0.25 / 1.0 | первая половина не держит |
| брать | Take shorts when both Bybit and Binance global retail are heavily short (Bybit long share 0.34 or below, Binance global 0.40 or below) and the 4h move is at most +8%, so the pump is not still running. | `crowd_positioning.bybit.now <= 0.34 и crowd_positioning.bn_global.now <= 0.4 и price_moves_to_decision.4h_pct <= 8` | 49 / 23 | +1.5 % vs +1.7 % | 0.087 / 0.998 | вторая половина не держит |
| не брать | Skip shorts on names already down 30% or more over 7 days when the last 4h is bouncing (flat or up). | `book_rules.fav_bp <= 0 и price_moves_to_decision.168h_pct <= -30 и price_moves_to_decision.4h_pct >= 0` | 39 / 19 | +1.8 % vs +1.7 % | 0.422 / 0.562 | первая половина не держит |
| брать | Take shorts when retail on both Bybit and Binance global is heavily short (Bybit long share 0.34 or below, Binance global 0.40 or below) on a name already up 15% or more in 24h. | `crowd_positioning.bybit.now <= 0.34 и crowd_positioning.bn_global.now <= 0.4 и price_moves_to_decision.24h_pct >= 15` | 56 / 43 | -7.6 % vs +2.3 % | 0.133 / 1.0 | первая половина не держит |
| брать | Take shorts at 20x or less when Binance global retail is heavily short (0.40 or below) while Binance top traders still lean long (0.55 or above), whatever the 24h move. | `crowd_positioning.bn_global.now <= 0.4 и crowd_positioning.bn_top.now >= 0.55 и book_rules.lev <= 20` | 46 / 51 | +6.4 % vs +1.4 % | 0.028 / 0.52 | вторая половина не держит |
| брать | Take shorts on names up 20% or more in 24h once the pump is rolling over: 4h move at -4% or lower and the last hour not rising. | `price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.4h_pct <= -4 и price_moves_to_decision.1h_pct <= 0` | 21 / 19 | +17.2 % vs +1.3 % | 0.472 / 0.0 | первая половина не держит |
| брать | Take shorts on names up 20% or more in 24h when the last hour is already falling and Binance top traders still lean long (0.50 or above). | `price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.1h_pct <= -0.5 и crowd_positioning.bn_top.now >= 0.5` | 65 / 62 | +16.0 % vs +0.5 % | 0.435 / 0.0 | первая половина не держит |
| не брать | Skip 20x+ shorts on names up 25% or more in the last 4h. | `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 25` | 20 / 29 | -17.6 % vs +2.3 % | 0.578 / 0.0 | первая половина не держит |
| не брать | Skip longs when the name is up 10% or more over the last 4h; the long side should buy dips, not chase spikes. | `book_rules.fav_bp >= 0 и price_moves_to_decision.4h_pct >= 10` | 15 / 4 | -6.7 % vs +1.8 % | 0.637 / 0.003 | подходящих 19 < 20 |
| брать | Take shorts on names up 20% or more in 24h once the last hour is already down at least 1% and Binance top traders still lean long (0.50 or above), even if retail is crowded short. | `price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.1h_pct <= -1 и crowd_positioning.bn_top.now >= 0.5` | 49 / 51 | +17.5 % vs +0.6 % | 0.64 / 0.0 | первая половина не держит |
| брать | Take shorts on names up 20% or more in 24h when the 4h move has already turned down by 3% or more and Binance global retail is crowded short (0.45 or below). | `price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.4h_pct <= -3 и crowd_positioning.bn_global.now <= 0.45` | 13 / 17 | +23.6 % vs +1.3 % | 0.217 / 0.0 | первая половина не держит |
| не брать | Skip shorts where the Bybit crowd swung short by 15 points or more in 24h while the last hour is still up 1% or more. | `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.1h_pct >= 1` | 37 / 40 | -17.3 % vs +2.6 % | 0.275 / 0.0 | первая половина не держит |
| не брать | Skip longs on names up 5% or more in 24h that are still not falling over the last 4h; the long side should buy dips, not chase. | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5 и price_moves_to_decision.4h_pct >= 0` | 20 / 8 | -7.6 % vs +1.8 % | 0.255 / 0.015 | первая половина не держит |

## Отозванные

нет

## Отклонено зря (исход базовой книги у входов, которые судья не взял)

Отклонено 175, из них вышли бы в плюс 89 (51 %); сумма на маржу всех -171.9 %, только плюсовых +2782.2 %. Правило take принимается числом (см. выше), не этой таблицей.

| имя | вход UTC | было бы | выход | доводы тогда | разбор |
|---|---|--:|---|---|---|
| INITUSDT | 2026-11-27 00:00 | +235.0 % | срок | crowd_positioning: long/short ratios deeply below 1 (bn_global 0.33, bybit 0.39); crowd_positioning: bybit and okx swung sharply toward shorts in 24h; price_mov | wrong |
| INITUSDT | 2026-11-26 23:00 | +234.0 % | срок | crowd_positioning: long/short ratios ~0.35-0.57 on all venues, heavily short-skewed; crowd_positioning: bybit 0.65->0.40 and okx 1.61->0.57 show shorts piling i | wrong |
| JCTUSDT | 2026-10-25 10:00 | +220.9 % | тейк | crowd_positioning: Bybit long ratio fell from 0.52 to 0.30 and Binance global from 0.64 to 0.39, so retail is crowded short; crowd_positioning.bn_top: top trade | wrong |
| MEMEUSDT | 2026-12-02 14:00 | +201.6 % | срок | crowd_positioning: all venues flipped heavily short (bybit 0.46, okx 0.44), so a squeeze is likely on a coin up 124% in 24h; exchange_events: Bybit changed MEME | wrong |
| OUSDT | 2026-11-28 17:00 | +190.4 % | срок | crowd_positioning: account long ratios collapsed to 0.32-0.39 across Bybit, Binance and OKX, so the crowd is crowded short; crowd_positioning.bn_top is still 0. | wrong |
| MEMEUSDT | 2026-12-02 15:00 | +184.6 % | срок | crowd_positioning: long/short ratios fell to ~0.45-0.55 on all venues, OKX 1.63→0.48, a crowded short after a +100% pump; exchange_events: Bybit changed MEMEUSD | unclear |
| PIEVERSEUSDT | 2026-11-10 08:00 | +89.7 % | срок | crowd_positioning: long/short ratios 0.33-0.35 on Bybit/Binance, shorts heavily crowded and growing; price_moves_to_decision: +28% 24h, +81% 7d, still rising (1 | wrong |
| PIEVERSEUSDT | 2026-11-10 07:00 | +80.2 % | срок | crowd_positioning: Bybit L/S 0.32 and Binance global 0.36, so accounts are heavily short; crowd_positioning: ratios fell sharply in 24h while price rose 28.7%,  | unclear |
| PIEVERSEUSDT | 2026-11-10 06:00 | +72.8 % | срок | crowd_positioning: long/short ratios very short-heavy (bybit 0.32, bn_global 0.35) and falling; price_moves_to_decision: +28.8% 24h, +72% 7d while shorts pile i | wrong |
| PIEVERSEUSDT | 2026-11-09 20:00 | +72.6 % | срок | crowd_positioning: Bybit L/S 0.32 and Binance global 0.36, falling fast, so shorts are crowded; price_moves_to_decision: +32% in 24h and +86% in 7d; crowded sho | wrong |

## Учится ли ветка ai_learn у правил take

- «Take shorts on names up 20% or more in 24h when Binance global retail is heavily short (0.40 or below) but Binance top traders still lean long (0.55 or above).» (с 2026-11-20): подходящих входов судила 7, отклонила всё же 2
- «Take shorts on names up 20% or more in 24h when Binance global retail has already swung heavily short (long share 0.40 or below) and the last 4h is no longer racing (4h move at most +8%).» (с 2026-12-11): подходящих входов судила 0, отклонила всё же 0

