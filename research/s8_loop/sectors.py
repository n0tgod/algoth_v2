"""Сектора монет для разбора по типам активов (`asset_types.py`).

Разметка ручная и грубая: одна монета — один сектор, по основному
назначению проекта. Составлена 2026-12-29 ВСЛЕПУЮ — по списку контрактов
справочника площадки, до первого прогона с результатами сделок, и после
прогона не правится (иначе сектор подгоняется под ответ).

Чего разметка НЕ умеет, и это печатается в отчёте числом:
- монеты, которых составитель не знает (в основном листинги 2025–26),
  остаются без сектора — «не размечено», а не «прочее»;
- список отстаёт от каждой волны листингов (урок про списки не-крипто);
- границы секторов условны: ИИ-мем отнесён к ИИ, игровая сеть — к играм.

Ключ — `base_coin` справочника площадки (как есть, с префиксом 1000).
"""

SECTORS = {
    "major": (
        "крупные",
        "BTC ETH SOL BNB XRP DOGE ADA TRX LTC BCH LINK AVAX DOT XLM HBAR SUI HYPE XMR ETC"),
    "l1": (
        "сети L1/L2",
        "APT NEAR ATOM ALGO EGLD ICP KAS SEI INJ TIA OP ARB STRK ZK POL MNT METIS MANTA TAIKO "
        "LINEA BERA MON S SONIC KAIA CELO FLOW FLR XTZ NEO GAS QTUM ONT ONG ZIL IOTA VET THETA "
        "ROSE MINA CFX CKB STX CORE KAVA A WAVES LSK XDC IOST ZETA DYM SAGA INIT MOVE LUNA2 HEMI "
        "MERL B2 XPL SOMI FOGO MEGA ASTR SKL CHR HIVE STEEM AZTEC TAC SOON BB CYS PHAROS GRAM "
        "KSM STABLE ZEN"),
    "defi": (
        "DeFi",
        "AAVE UNI CRV COMP SNX SUSHI 1INCH YFI LDO RPL PENDLE GMX DYDX JUP RAYDIUM ORCA CAKE CVX "
        "LQTY KNC BNT MORPHO ENA ETHFI EIGEN JTO AERO AEVO DRV EUL FLUID COW KMNO CETUS DEEP "
        "HAEDAL SPK SKY SYRUP USUAL ONDO RSR XVS MAV BANANA DEXE RUNE THE LIT ASTER APEX AVNT MYX "
        "ORDER WOO KERNEL REZ SOLAYER BABY DOLO FF TURTLE YB MET PUMPFUN ZRX LRC OGN AUCTION C98 "
        "BEL HUMA PLUME CFG POLYX JST SUN GRVT WLFI VELO BANK LISTA RESOLV ZEST FOLKS BLEND"),
    "meme": (
        "мемы",
        "1000PEPE 1000BONK 1000FLOKI SHIB1000 WIF POPCAT BOME BRETT MEW MOODENG GOAT FARTCOIN "
        "PENGU TRUMP MELANIA PIPPIN CHILLGUY SPX 1000000MOG 1000000BABYDOGE 1000CAT 1000NEIROCTO "
        "1000TURBO 1000TOSHI 1000RATS 10000SATS ORDI PEOPLE MEME MUBARAK BROCCOLI BAN BANANAS31 "
        "TUT USELESS GIGGLE JELLYJELLY 4 PNUT NEIROETH DOGS MYRO 1000X TST SIREN"),
    "ai": (
        "ИИ",
        "FET TAO RENDER WLD AKT VIRTUAL AIXBT ARKM CGPT IO GRASS ATH VANA SAHARA KAITO COOKIE "
        "ZEREBRO GRIFFAIN ACT AVAAI ARC FLOCK SKYAI1 COAI BLUAI AIGENSYN 0G ALCH VVV KITE SENT "
        "RECALL ALLO OPEN SAPIEN MIRA NEWT HOLO PHA NMR GLM LPT SWARMS AI16Z PROMPT UAI"),
    "gaming": (
        "игры, NFT, фан-токены",
        "AXS SAND MANA GALA ENJ ILV IMX RONIN BEAM XAI YGG PIXEL PORTAL BIGTIME MAGIC ALICE APE "
        "GMT SLP CATI HMSTR NOT NXPC MOCA ANIME DOOD ME BLUR TNSR RARE SUPER ACE AGLD B3 CARV CHZ "
        "ASR ALPINE OG WAXP TLM ESPORTS PLAYSOUT FIGHT MAVIA PRIME"),
    "infra": (
        "инфраструктура: оракулы, хранение, мосты, DePIN, приватность",
        "PYTH API3 BAND TRB DIA UMA FIL AR HNT IOTX JASMY ANKR GRT AXL ZRO W SSV ENS ID SAFE ARPA "
        "RLC POWR PEAQ ICNT WAL IRYS NIL SXT PROVE ZKC BREV ZAMA FHE NIGHT DUSK MASK CYBER LA ERA "
        "ALT SIGN WCT TWT T QNT CVC DATA FLUX NAORIS SQD GPS HYPER ENSO BICO STORJ CELR LAYER"),
    "legacy": (
        "старые монеты: PoW, платёжные, наследие",
        "BSV DASH ZEC RVN XVG 1000XEC 1000LUNC USTC 1000BTT XCN ACH PUNDIX COTI MTL OKB CRO"),
    "stable": (
        "стейблкоины, золото, отношения",
        "USDC USDE USD1 PAXG XAUT ETHBTC"),
}

LABEL = {k: v[0] for k, v in SECTORS.items()}
ORDER = list(SECTORS)


def _index():
    out = {}
    for key, (_label, names) in SECTORS.items():
        for coin in names.split():
            if coin in out:
                raise ValueError(f"монета {coin} в двух секторах: {out[coin]} и {key}")
            out[coin] = key
    return out


BY_COIN = _index()


def of(base_coin):
    """Сектор монеты либо None — «не размечено»."""
    return BY_COIN.get(str(base_coin or "").upper())
