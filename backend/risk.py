import math
from . import config

def calculate_volume(signal, account, symbol_info):
    if signal["side"] not in ("BUY", "SELL") or not signal["stop_loss"]:
        return {"allowed": False, "reason": "No actionable signal."}

    equity = float(account["equity"])
    risk_cash = equity * config.RISK_PER_TRADE_PERCENT / 100.0
    distance = abs(float(signal["entry"]) - float(signal["stop_loss"]))
    tick_size = float(symbol_info.trade_tick_size or 0)
    tick_value = float(symbol_info.trade_tick_value or 0)
    if equity <= 0 or distance <= 0 or tick_size <= 0 or tick_value <= 0:
        return {"allowed": False, "reason": "Invalid equity or broker tick-value information."}

    loss_per_lot = (distance / tick_size) * tick_value
    if loss_per_lot <= 0:
        return {"allowed": False, "reason": "Could not calculate loss per lot."}

    raw_volume = risk_cash / loss_per_lot
    step = float(symbol_info.volume_step)
    minimum = float(symbol_info.volume_min)
    maximum = float(symbol_info.volume_max)
    # Round DOWN to broker volume step. Never round up to minimum if that exceeds risk.
    volume = math.floor(raw_volume / step) * step
    volume = round(volume, 8)
    if volume < minimum:
        min_loss = loss_per_lot * minimum
        return {
            "allowed": False,
            "reason": f"Broker minimum volume ({minimum}) risks about {min_loss:.2f} {account['currency']}, above your risk budget ({risk_cash:.2f}). No trade.",
            "risk_budget": round(risk_cash, 2),
            "minimum_volume_estimated_loss": round(min_loss, 2),
            "minimum_volume": minimum,
        }
    volume = min(volume, maximum)
    estimated_loss = loss_per_lot * volume
    if estimated_loss > risk_cash * 1.001:
        return {"allowed": False, "reason": "Calculated volume exceeds risk budget."}
    return {
        "allowed": True, "volume": volume,
        "risk_budget": round(risk_cash, 2),
        "estimated_stop_loss": round(estimated_loss, 2),
        "currency": account["currency"],
    }
