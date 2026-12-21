import numpy as np
import pandas as pd
import MetaTrader5 as mt5

from . import config


def momentum_strategy(df):
    """Independent EMA, RSI and ATR strategy."""

    close = df["close"].astype(float)
    high = df["high"].astype(float)
    low = df["low"].astype(float)

    ema9 = close.ewm(span=9, adjust=False).mean()
    ema21 = close.ewm(span=21, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()

    g = float(gain.iloc[-1])
    l = float(loss.iloc[-1])

    if l == 0:
        rsi = 100.0 if g > 0 else 50.0
    else:
        rsi = 100 - 100 / (1 + g / l)

    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs()
    ], axis=1).max(axis=1)

    atr = float(tr.rolling(14).mean().iloc[-1])

    e9 = float(ema9.iloc[-1])
    e21 = float(ema21.iloc[-1])
    price = float(close.iloc[-1])

    buy = 0
    sell = 0

    if e9 > e21:
        buy += 1
    elif e9 < e21:
        sell += 1

    if price > e9:
        buy += 1
    elif price < e9:
        sell += 1

    if 50 < rsi < 70:
        buy += 1
    elif 30 < rsi < 50:
        sell += 1

    side = "WAIT"

    if buy >= config.MIN_SIGNAL_SCORE and buy > sell:
        side = "BUY"
    elif sell >= config.MIN_SIGNAL_SCORE and sell > buy:
        side = "SELL"

    return {
        "side": side,
        "buy": buy,
        "sell": sell,
        "ema9": e9,
        "ema21": e21,
        "rsi": rsi,
        "atr": atr
    }


def smc_strategy(df):
    """Independent, simplified SMC strategy."""

    result = {
        "side": "WAIT",
        "reason": "No confirmed SMC setup."
    }

    if len(df) < 40:
        return result

    # Look for a sweep within the last three
    # completed candles before confirmation.
    confirm = df.iloc[-1]
    confirm_close = float(confirm["close"])

    for offset in (2, 3, 4):

        sweep_index = len(df) - offset

        # Historical structure before the sweep.
        reference = df.iloc[
            sweep_index - 20:sweep_index
        ]

        if len(reference) < 20:
            continue

        sweep = df.iloc[sweep_index]

        range_high = float(reference["high"].max())
        range_low = float(reference["low"].min())

        sweep_high = float(sweep["high"])
        sweep_low = float(sweep["low"])
        sweep_close = float(sweep["close"])

        bullish_sweep = (
            sweep_low < range_low
            and sweep_close > range_low
        )

        bearish_sweep = (
            sweep_high > range_high
            and sweep_close < range_high
        )

        bullish_break = confirm_close > range_high
        bearish_break = confirm_close < range_low

        if bullish_sweep and bullish_break:
            return {
                "side": "BUY",
                "reason": "Sell-side sweep and bullish break.",
                "range_high": range_high,
                "range_low": range_low
            }

        if bearish_sweep and bearish_break:
            return {
                "side": "SELL",
                "reason": "Buy-side sweep and bearish break.",
                "range_high": range_high,
                "range_low": range_low
            }

    return result


def combine_signals(momentum_side, smc_side):
    """Either strategy can independently trigger."""

    if momentum_side == smc_side:
        return momentum_side

    if momentum_side == "WAIT":
        return smc_side

    if smc_side == "WAIT":
        return momentum_side

    # Conflicting BUY and SELL signals.
    return "WAIT"


def analyse(mt5_service):
    rates = mt5_service.rates(
        config.MT5_SYMBOL,
        mt5.TIMEFRAME_M1,
        220
    )

    df = pd.DataFrame(rates)

    # Exclude the currently forming candle.
    df = df.iloc[:-1].copy()

    if len(df) < 60:
        raise RuntimeError("Insufficient completed candles.")

    momentum = momentum_strategy(df)
    smc = smc_strategy(df)

    side = combine_signals(
        momentum["side"],
        smc["side"]
    )

    market = mt5_service.market(config.MT5_SYMBOL)

    atr = momentum["atr"]

    if not np.isfinite(atr) or atr <= 0:
        side = "WAIT"

    entry = (
        market["ask"]
        if side == "BUY"
        else market["bid"]
    )

    sl = None
    tp = None

    if side != "WAIT":
        distance = max(
            atr * 1.5,
            market["point"] * 10
        )

        if side == "BUY":
            sl = entry - distance
            tp = entry + distance * 1.2

        elif side == "SELL":
            sl = entry + distance
            tp = entry - distance * 1.2

    return {
        "symbol": market["symbol"],
        "side": side,
        "score": max(
            momentum["buy"],
            momentum["sell"]
        ),
        "buy_score": momentum["buy"],
        "sell_score": momentum["sell"],
        "rsi": round(momentum["rsi"], 2),
        "ema9": momentum["ema9"],
        "ema21": momentum["ema21"],
        "atr": atr,
        "entry": entry,
        "stop_loss": sl,
        "take_profit": tp,
        "spread_points": market["spread_points"],
        "market": market,
        "candle_time": int(df["time"].iloc[-1]),
        "momentum": momentum,
        "smc": smc,
        "strategy": "SMC OR EMA/RSI/ATR",
        "reason": (
            f"Momentum: {momentum['side']} | "
            f"SMC: {smc['side']} | "
            f"Decision: {side}"
        )
    }
