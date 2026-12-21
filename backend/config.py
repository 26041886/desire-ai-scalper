import os
from dotenv import load_dotenv

load_dotenv()

def env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}

APP_API_KEY = os.getenv("APP_API_KEY", "")
MT5_LOGIN = os.getenv("MT5_LOGIN", "")
MT5_PASSWORD = os.getenv("MT5_PASSWORD", "")
MT5_SERVER = os.getenv("MT5_SERVER", "")
MT5_PATH = os.getenv("MT5_PATH", "") or None
MT5_SYMBOL = os.getenv("MT5_SYMBOL", "XAUUSD")
LIVE_TRADING_ENABLED = env_bool("LIVE_TRADING_ENABLED", False)
RISK_PER_TRADE_PERCENT = float(os.getenv("RISK_PER_TRADE_PERCENT", "0.25"))
MAX_DAILY_LOSS_PERCENT = float(os.getenv("MAX_DAILY_LOSS_PERCENT", "1.0"))
MAX_SPREAD_POINTS = int(os.getenv("MAX_SPREAD_POINTS", "80"))
MAX_DEVIATION_POINTS = int(os.getenv("MAX_DEVIATION_POINTS", "20"))
MIN_SIGNAL_SCORE = int(os.getenv("MIN_SIGNAL_SCORE", "3"))
SCAN_INTERVAL_SECONDS = int(os.getenv("SCAN_INTERVAL_SECONDS", "3"))
# Automatic trading settings
AUTO_TRADING_ENABLED = env_bool("AUTO_TRADING_ENABLED", False)
DEMO_ONLY = True
MAX_OPEN_POSITIONS = 1

