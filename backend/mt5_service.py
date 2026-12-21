from datetime import datetime, timezone
import MetaTrader5 as mt5
from . import config

class MT5Service:
    def __init__(self):
        self.initialized = False

    def connect(self):
        if self.initialized and mt5.terminal_info() is not None:
            return True
        kwargs = {}
        if config.MT5_PATH:
            kwargs["path"] = config.MT5_PATH
        if config.MT5_LOGIN and config.MT5_PASSWORD and config.MT5_SERVER:
            kwargs.update(
                login=int(config.MT5_LOGIN),
                password=config.MT5_PASSWORD,
                server=config.MT5_SERVER,
            )
        self.initialized = bool(mt5.initialize(**kwargs))
        return self.initialized

    def shutdown(self):
        if self.initialized:
            mt5.shutdown()
        self.initialized = False

    def ensure_symbol(self, symbol=None):
        symbol = symbol or config.MT5_SYMBOL
        if not self.connect():
            raise RuntimeError(f"MT5 connection failed: {mt5.last_error()}")
        info = mt5.symbol_info(symbol)
        if info is None:
            raise RuntimeError(
                f"Symbol '{symbol}' not found. Check the exact XM symbol name in Market Watch."
            )
        if not info.visible and not mt5.symbol_select(symbol, True):
            raise RuntimeError(f"Could not enable symbol {symbol}: {mt5.last_error()}")
        return info

    def account(self):
        if not self.connect():
            raise RuntimeError(f"MT5 connection failed: {mt5.last_error()}")
        a = mt5.account_info()
        if a is None:
            raise RuntimeError(f"Account info unavailable: {mt5.last_error()}")
        return {
            "login": a.login, "server": a.server, "currency": a.currency,
            "balance": a.balance, "equity": a.equity,
            "profit": a.profit, "margin": a.margin,
            "margin_free": a.margin_free, "leverage": a.leverage,
        }

    def market(self, symbol=None):
        info = self.ensure_symbol(symbol)
        tick = mt5.symbol_info_tick(info.name)
        if tick is None:
            raise RuntimeError(f"No tick available: {mt5.last_error()}")
        return {
            "symbol": info.name, "bid": tick.bid, "ask": tick.ask,
            "spread_points": round((tick.ask - tick.bid) / info.point, 2),
            "digits": info.digits, "point": info.point,
            "trade_tick_size": info.trade_tick_size,
            "trade_tick_value": info.trade_tick_value,
            "volume_min": info.volume_min, "volume_max": info.volume_max,
            "volume_step": info.volume_step, "trade_contract_size": info.trade_contract_size,
            "time": datetime.fromtimestamp(tick.time, tz=timezone.utc).isoformat(),
        }

    def rates(self, symbol=None, timeframe=mt5.TIMEFRAME_M1, count=200):
        info = self.ensure_symbol(symbol)
        rates = mt5.copy_rates_from_pos(info.name, timeframe, 0, count)
        if rates is None or len(rates) < 60:
            raise RuntimeError(f"Insufficient rates: {mt5.last_error()}")
        return rates

    def positions(self, symbol=None):
        if not self.connect():
            raise RuntimeError(f"MT5 connection failed: {mt5.last_error()}")
        positions = mt5.positions_get(symbol=symbol) if symbol else mt5.positions_get()
       if positions is None:
            raise RuntimeError(
                f"Could not retrieve positions: {mt5.last_error()}"
            )
        return [{
            "ticket": p.ticket, "symbol": p.symbol,
            "type": "BUY" if p.type == mt5.POSITION_TYPE_BUY else "SELL",
            "volume": p.volume, "price_open": p.price_open,
            "price_current": p.price_current, "sl": p.sl, "tp": p.tp,
            "profit": p.profit, "time": p.time,
        } for p in positions]

    def close_position(self, ticket: int):
        if not self.connect():
            raise RuntimeError(f"MT5 connection failed: {mt5.last_error()}")
        found = mt5.positions_get(ticket=int(ticket))
        if not found:
            raise RuntimeError("Position not found.")
        p = found[0]
        tick = mt5.symbol_info_tick(p.symbol)
        if tick is None:
            raise RuntimeError("No current quote.")
        is_buy = p.type == mt5.POSITION_TYPE_BUY
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": p.symbol,
            "volume": p.volume,
            "type": mt5.ORDER_TYPE_SELL if is_buy else mt5.ORDER_TYPE_BUY,
            "position": p.ticket,
            "price": tick.bid if is_buy else tick.ask,
            "deviation": config.MAX_DEVIATION_POINTS,
            "magic": 261218,
            "comment": "Desire AI manual close",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(request)
        if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
            raise RuntimeError(f"Close failed: {getattr(result, 'comment', mt5.last_error())}")
        return {"ticket": p.ticket, "retcode": result.retcode, "comment": result.comment}
def send_market_order(self, signal):
        if not config.AUTO_TRADING_ENABLED:
            raise RuntimeError("Automatic trading is disabled.")

        if not self.connect():
            raise RuntimeError("MT5 connection failed.")

        account = mt5.account_info()
        if account is None:
            raise RuntimeError("Cannot verify MT5 account.")

        if account.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO:
            raise RuntimeError("Demo account required.")
  
        info = self.ensure_symbol(signal["symbol"])
        tick = mt5.symbol_info_tick(info.name)
        if tick is None:
            raise RuntimeError("No current quote.")
        is_buy = signal["side"] == "BUY"
        price = tick.ask if is_buy else tick.bid
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": info.name,
            "volume": float(signal["volume"]),
            "type": mt5.ORDER_TYPE_BUY if is_buy else mt5.ORDER_TYPE_SELL,
            "price": price,
            "sl": float(signal["stop_loss"]),
            "tp": float(signal["take_profit"]),
            "deviation": config.MAX_DEVIATION_POINTS,
            "magic": 261218,
            "comment": "Desire AI confirmed scalp",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        check = mt5.order_check(request)
        if check is None or check.retcode not in (0, mt5.TRADE_RETCODE_DONE):
            raise RuntimeError(f"Order check rejected: {getattr(check, 'comment', mt5.last_error())}")
        result = mt5.order_send(request)
        if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
            raise RuntimeError(f"Order rejected: {getattr(result, 'comment', mt5.last_error())}")
        return {"order": result.order, "deal": result.deal, "price": result.price,
                "volume": result.volume, "comment": result.comment}
