import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from . import config

def analyse(mt5_service):
    rates = mt5_service.rates(config.MT5_SYMBOL, mt5.TIMEFRAME_M1, 220)
    df = pd.DataFrame(rates)
    close = df["close"].astype(float)
    high = df["high"].astype(float)
    low = df["low"].astype(float)

    ema9 = close.ewm(span=9, adjust=False).mean()
    ema21 = close.ewm(span=21, adjust=False).mean()
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    tr = pd.concat([(high-low), (high-close.shift()).abs(), (low-close.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean()

    score_buy = 0
    score_sell = 0
    if ema9.iloc[-1] > ema21.iloc[-1]: score_buy += 1
    if ema9.iloc[-1] < ema21.iloc[-1]: score_sell += 1
    if close.iloc[-1] > ema9.iloc[-1]: score_buy += 1
    if close.iloc[-1] < ema9.iloc[-1]: score_sell += 1
    r = float(rsi.iloc[-1]) if pd.notna(rsi.iloc[-1]) else 50.0
    if 50 < r < 70: score_buy += 1
    if 30 < r < 50: score_sell += 1

    market = mt5_service.market(config.MT5_SYMBOL)
    side = "WAIT"
    score = max(score_buy, score_sell)
    if score >= config.MIN_SIGNAL_SCORE and score_buy > score_sell:
        side = "BUY"
    elif score >= config.MIN_SIGNAL_SCORE and score_sell > score_buy:
        side = "SELL"

    a = float(atr.iloc[-1]) if pd.notna(atr.iloc[-1]) else 0
    entry = market["ask"] if side == "BUY" else market["bid"]
    # 1.5 ATR stop and 1.2R target. This is a basic, transparent rule set,
    # not a validated profitable strategy.
    distance = max(a * 1.5, market["point"] * 10)
    if side == "BUY":
        sl, tp = entry - distance, entry + distance * 1.2
    elif side == "SELL":
        sl, tp = entry + distance, entry - distance * 1.2
    else:
        sl = tp = None

    return {
        "symbol": market["symbol"], "side": side, "score": score,
        "buy_score": score_buy, "sell_score": score_sell,
        "rsi": round(r, 2), "ema9": float(ema9.iloc[-1]),
        "ema21": float(ema21.iloc[-1]), "atr": a,
        "entry": entry, "stop_loss": sl, "take_profit": tp,
        "spread_points": market["spread_points"], "market": market,
        "reason": "M1 EMA 9/21 trend, price location and RSI filter. WAIT if conditions do not align.",
    }
