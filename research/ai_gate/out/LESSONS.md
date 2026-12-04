# Уроки судьи (спека 19 §11.4)

Посчитано 2026-12-04T07:00:02Z; случаев 1278 (с разбором 1278); пороги: всего ≥ 20, в половине ≥ 8, случайные того же размера не хуже в ≤ 10% из 400.

## Действующие (читает ветка ai_learn)

| что | правило | условие | подходит (1-я / 2-я) | результат: подходящие vs остальные (всего) | случайные не лучше правила (1-я / 2-я) | почему не принято |
|---|---|---|---|---|---|---|
| не брать | Skip shorts into a pump that is still accelerating: 4h move at least +10% and the last hour still up at least 1%. | `price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 1` | 72 / 62 | -16.6 % vs +4.5 % | 0.0 / 0.0 | — |
| не брать | Skip high-leverage shorts on names where the book already hit the floor in a large share of past positions. | `book_rules.lev >= 10 и derived.name_floor_share >= 0.35` | 57 / 26 | -11.1 % vs +3.2 % | 0.0 / 0.603 | вторая половина не держит |
| не брать | Skip 20x+ shorts on names already up 15% or more in 24h. | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 15` | 70 / 59 | -6.8 % vs +3.3 % | 0.0 / 0.287 | вторая половина не держит |
| не брать | Skip shorts when the 1h bounce is strong (3% or more) and Bybit longs are below 0.45. | `price_moves_to_decision.1h_pct >= 3 и crowd_positioning.bybit.now < 0.45` | 31 / 33 | -21.4 % vs +3.5 % | 0.0 / 0.0 | — |
| не брать | Skip shorts into a pump that is still running hard: last hour up 3% or more and 4h up 5% or more, at any leverage. | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 3 и price_moves_to_decision.4h_pct >= 5` | 56 / 50 | -16.4 % vs +4.0 % | 0.0 / 0.0 | — |
| не брать | Skip 10x+ shorts on names up 20% or more in 24h when the book has already floored on a large share of past entries in that name. | `book_rules.lev >= 10 и price_moves_to_decision.24h_pct >= 20 и derived.name_floor_share >= 0.3` | 37 / 26 | -19.7 % vs +3.4 % | 0.0 / 0.0 | — |
| не брать | Skip 20x+ shorts on names up 20% or more in 24h unless the last hour is already down at least 2%. | `book_rules.lev >= 20 и price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.1h_pct >= -2` | 38 / 41 | -15.6 % vs +3.4 % | 0.0 / 0.0 | — |
| не брать | Skip 20x+ shorts on names whose last 4h is up 5% or more. | `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 5` | 59 / 54 | -6.4 % vs +3.1 % | 0.0 / 0.062 | — |
| не брать | Skip shorts at 10x or more while the 4h move is at least +10% and the last hour is still not falling. | `book_rules.lev >= 10 и price_moves_to_decision.4h_pct >= 10 и price_moves_to_decision.1h_pct >= 0` | 34 / 24 | -31.8 % vs +3.9 % | 0.0 / 0.0 | — |
| не брать | Skip 20x+ shorts while the last hour is still up 2.5% or more, whatever the 4h move. | `book_rules.lev >= 20 и book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 2.5` | 27 / 28 | -40.2 % vs +4.2 % | 0.0 / 0.0 | — |
| брать | Take shorts on names up 20% or more in 24h when Binance global retail is heavily short (0.40 or below) but Binance top traders still lean long (0.55 or above). | `price_moves_to_decision.24h_pct >= 20 и crowd_positioning.bn_global.now <= 0.4 и crowd_positioning.bn_top.now >= 0.55` | 14 / 49 | +10.5 % vs +1.8 % | 0.05 / 0.155 | вторая половина не держит |
| не брать | Skip 20x+ shorts while both the last hour (+1% or more) and the last 4h (+1.5% or more) are still rising. | `book_rules.lev >= 20 и price_moves_to_decision.1h_pct >= 1 и price_moves_to_decision.4h_pct >= 1.5` | 31 / 35 | -32.0 % vs +4.1 % | 0.0 / 0.0 | — |
| не брать | Skip 10x+ shorts when the Bybit crowd is already heavily short (long share 0.36 or below) and the last hour is not falling. | `book_rules.lev >= 10 и crowd_positioning.bybit.now <= 0.36 и price_moves_to_decision.1h_pct >= 0` | 13 / 16 | -30.3 % vs +3.0 % | 0.0 / 0.0 | — |
| не брать | Skip shorts while the last hour is still up 10% or more. | `price_moves_to_decision.1h_pct >= 10` | 11 / 23 | -28.8 % vs +3.1 % | 0.0 / 0.0 | — |
| не брать | Skip shorts on names up 200% or more in 24h; parabolic runners keep squeezing past the floor. | `book_rules.fav_bp <= 0 и price_moves_to_decision.24h_pct >= 200` | 8 / 25 | -37.4 % vs +3.3 % | 0.015 / 0.0 | — |
| не брать | Skip shorts when the last hour is still up 5% or more on a name already up 50% or more in 24h, whatever the 4h move. | `book_rules.fav_bp <= 0 и price_moves_to_decision.1h_pct >= 5 и price_moves_to_decision.24h_pct >= 50` | 11 / 18 | -40.1 % vs +3.2 % | 0.0 / 0.0 | — |

## Предложенные, ждут данных

| что | правило | условие | подходит (1-я / 2-я) | результат: подходящие vs остальные (всего) | случайные не лучше правила (1-я / 2-я) | почему не принято |
|---|---|---|---|---|---|---|
| не брать | Skip shorts where the Bybit crowd swung sharply short in 24h while price is still rising over 4h. | `derived.crowd_bybit_shift_24h <= -0.15 и price_moves_to_decision.4h_pct >= 3` | 38 / 36 | -2.9 % vs +2.6 % | 0.36 / 0.04 | первая половина не держит |
| не брать | Skip shorts where the Bybit crowd swung short by at least 10 points in 24h while the last hour is still up at least 1%. | `book_rules.fav_bp <= 0 и derived.crowd_bybit_shift_24h <= -0.1 и price_moves_to_decision.1h_pct >= 1` | 45 / 42 | -12.2 % vs +3.3 % | 0.26 / 0.0 | первая половина не держит |
| брать | Take shorts on names up 30% or more in 24h when the 4h move is already flat or negative, so the pump is rolling over. | `book_rules.fav_bp <= 0 и price_moves_to_decision.24h_pct >= 30 и price_moves_to_decision.4h_pct <= 0` | 22 / 25 | +14.0 % vs +1.8 % | 0.412 / 0.003 | первая половина не держит |
| брать | Take shorts at 10x or less when the Bybit crowd swung short by 18 points or more in 24h but the 4h move is below +5%. | `derived.crowd_bybit_shift_24h <= -0.18 и price_moves_to_decision.4h_pct <= 5 и book_rules.lev <= 10` | 26 / 22 | +10.0 % vs +2.0 % | 0.068 / 0.17 | вторая половина не держит |
| не брать | Skip longs on names already up 8% or more in 24h; the book should not chase a pump from the long side. | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 8` | 22 / 6 | -13.1 % vs +2.6 % | 0.005 / 0.247 | вторая половина не держит |
| не брать | Skip longs at 5x or more when the name is up in the last 24h. | `book_rules.fav_bp >= 0 и book_rules.lev >= 5 и price_moves_to_decision.24h_pct >= 3` | 5 / 4 | -45.6 % vs +2.6 % | 0.0 / 0.182 | подходящих 9 < 20 |
| брать | Take shorts at 10x or less when the Bybit crowd has collapsed to heavily short (long share 0.32 or below) after swinging short by 12 points or more in 24h. | `crowd_positioning.bybit.now <= 0.32 и derived.crowd_bybit_shift_24h <= -0.12 и book_rules.lev <= 10` | 21 / 11 | +7.8 % vs +2.1 % | 0.07 / 0.6 | вторая половина не держит |
| брать | Take shorts at 10x or less when both Bybit and Binance global crowds swung sharply short (Bybit shift of 18 points or more, Binance global long share 0.42 or below). | `derived.crowd_bybit_shift_24h <= -0.18 и crowd_positioning.bn_global.now <= 0.42 и book_rules.lev <= 10` | 19 / 18 | +11.8 % vs +2.0 % | 0.05 / 0.22 | вторая половина не держит |
| брать | Take shorts on names up 20% or more in 24h when Binance global retail has already swung heavily short (long share 0.40 or below) and the last 4h is no longer racing (4h move at most +8%). | `crowd_positioning.bn_global.now <= 0.4 и price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.4h_pct <= 8` | 24 / 33 | +13.2 % vs +1.8 % | 0.902 / 0.0 | первая половина не держит |
| брать | Take shorts when both Bybit and Binance global retail are heavily short (Bybit long share 0.34 or below, Binance global 0.40 or below) and the last hour is not spiking (1h move at most +3%). | `crowd_positioning.bybit.now <= 0.34 и crowd_positioning.bn_global.now <= 0.4 и price_moves_to_decision.1h_pct <= 3` | 42 / 34 | +7.2 % vs +2.0 % | 0.463 / 0.04 | первая половина не держит |
| брать | Take shorts when the Bybit crowd swung short by 7 points or more in 24h to a long share of 0.34 or below, while the 4h move is at most +8%. | `crowd_positioning.bybit.now <= 0.34 и derived.crowd_bybit_shift_24h <= -0.07 и price_moves_to_decision.4h_pct <= 8` | 32 / 29 | +1.6 % vs +2.3 % | 0.955 / 0.092 | первая половина не держит |
| брать | Take shorts when both Bybit and Binance global retail are heavily short (Bybit long share 0.34 or below, Binance global 0.40 or below) and the 4h move is at most +8%, so the pump is not still running. | `crowd_positioning.bybit.now <= 0.34 и crowd_positioning.bn_global.now <= 0.4 и price_moves_to_decision.4h_pct <= 8` | 35 / 29 | +3.6 % vs +2.2 % | 0.782 / 0.13 | первая половина не держит |
| не брать | Skip shorts on names already down 30% or more over 7 days when the last 4h is bouncing (flat or up). | `book_rules.fav_bp <= 0 и price_moves_to_decision.168h_pct <= -30 и price_moves_to_decision.4h_pct >= 0` | 36 / 15 | +2.5 % vs +2.3 % | 0.652 / 0.37 | первая половина не держит |
| брать | Take shorts when retail on both Bybit and Binance global is heavily short (Bybit long share 0.34 or below, Binance global 0.40 or below) on a name already up 15% or more in 24h. | `crowd_positioning.bybit.now <= 0.34 и crowd_positioning.bn_global.now <= 0.4 и price_moves_to_decision.24h_pct >= 15` | 41 / 44 | -3.1 % vs +2.6 % | 0.795 / 0.938 | первая половина не держит |
| брать | Take shorts at 20x or less when Binance global retail is heavily short (0.40 or below) while Binance top traders still lean long (0.55 or above), whatever the 24h move. | `crowd_positioning.bn_global.now <= 0.4 и crowd_positioning.bn_top.now >= 0.55 и book_rules.lev <= 20` | 38 / 45 | +8.8 % vs +1.8 % | 0.007 / 0.507 | вторая половина не держит |
| не брать | Skip longs on names already up 5% or more in 24h; the book's long side works as a dip-buy, not as a chase. | `book_rules.fav_bp >= 0 и price_moves_to_decision.24h_pct >= 5` | 23 / 8 | -12.0 % vs +2.6 % | 0.0 / 0.217 | вторая половина не держит |
| брать | Take shorts on names up 20% or more in 24h once the pump is rolling over: 4h move at -4% or lower and the last hour not rising. | `price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.4h_pct <= -4 и price_moves_to_decision.1h_pct <= 0` | 16 / 18 | +11.3 % vs +2.0 % | 0.59 / 0.035 | первая половина не держит |
| брать | Take shorts on names up 20% or more in 24h when the last hour is already falling and Binance top traders still lean long (0.50 or above). | `price_moves_to_decision.24h_pct >= 20 и price_moves_to_decision.1h_pct <= -0.5 и crowd_positioning.bn_top.now >= 0.5` | 54 / 51 | +16.8 % vs +1.0 % | 0.302 / 0.0 | первая половина не держит |
| не брать | Skip 20x+ shorts on names up 25% or more in the last 4h. | `book_rules.lev >= 20 и price_moves_to_decision.4h_pct >= 25` | 18 / 23 | -12.0 % vs +2.7 % | 0.0 / 0.287 | вторая половина не держит |
| не брать | Skip longs when the name is up 10% or more over the last 4h; the long side should buy dips, not chase spikes. | `book_rules.fav_bp >= 0 и price_moves_to_decision.4h_pct >= 10` | 13 / 5 | -2.3 % vs +2.3 % | 0.453 / 0.138 | подходящих 18 < 20 |

## Отозванные

нет

## Отклонено зря (исход базовой книги у входов, которые судья не взял)

Отклонено 147, из них вышли бы в плюс 82 (56 %); сумма на маржу всех +431.8 %, только плюсовых +2743.9 %. Правило take принимается числом (см. выше), не этой таблицей.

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

- «Take shorts on names up 20% or more in 24h when Binance global retail is heavily short (0.40 or below) but Binance top traders still lean long (0.55 or above).» (с 2026-11-20): подходящих входов судила 6, отклонила всё же 2

