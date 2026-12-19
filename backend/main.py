import asyncio
import secrets
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from . import config
from .mt5_service import MT5Service
from .strategy import analyse
from .risk import calculate_volume

mt = MT5Service()
state = {"scanning": False, "latest_signal": None, "latest_risk": None, "last_error": None}
scan_task = None

def auth(x_api_key):
    if not config.APP_API_KEY:
        raise HTTPException(503, "Server API key is not configured.")
    if not x_api_key or not secrets.compare_digest(x_api_key, config.APP_API_KEY):
        raise HTTPException(401, "Invalid API key.")

async def scan_loop():
    while state["scanning"]:
        try:
            signal = analyse(mt)
            account = mt.account()
            info = mt.ensure_symbol(config.MT5_SYMBOL)
            risk = calculate_volume(signal, account, info) if signal["side"] != "WAIT" else {"allowed": False, "reason": "AI decision is WAIT."}
            if signal["spread_points"] > config.MAX_SPREAD_POINTS:
                risk = {"allowed": False, "reason": f"Spread too high: {signal['spread_points']} points."}
            signal["entry"] = round(signal["entry"], signal["market"]["digits"])
            if signal["stop_loss"] is not None:
                signal["stop_loss"] = round(signal["stop_loss"], signal["market"]["digits"])
                signal["take_profit"] = round(signal["take_profit"], signal["market"]["digits"])
            state["latest_signal"] = signal
            state["latest_risk"] = risk
            state["last_error"] = None
        except Exception as e:
            state["last_error"] = str(e)
        await asyncio.sleep(max(1, config.SCAN_INTERVAL_SECONDS))

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    state["scanning"] = False
    mt.shutdown()

app = FastAPI(title="DESIRE AI SCALPER", version="0.1.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/", response_class=HTMLResponse)
def home():
    with open("frontend/index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/status")
def status(x_api_key: str = Header(default="")):
    auth(x_api_key)
    connected = mt.connect()
    return {"connected": connected, "scanning": state["scanning"],
            "live_trading_enabled": config.LIVE_TRADING_ENABLED,
            "symbol": config.MT5_SYMBOL, "last_error": state["last_error"]}

@app.get("/api/account")
def account(x_api_key: str = Header(default="")):
    auth(x_api_key)
    try: return mt.account()
    except Exception as e: raise HTTPException(503, str(e))

@app.get("/api/market")
def market(x_api_key: str = Header(default="")):
    auth(x_api_key)
    try: return mt.market(config.MT5_SYMBOL)
    except Exception as e: raise HTTPException(503, str(e))

@app.get("/api/signal")
def signal(x_api_key: str = Header(default="")):
    auth(x_api_key)
    return {"signal": state["latest_signal"], "risk": state["latest_risk"], "error": state["last_error"]}

@app.post("/api/engine/start")
async def start(x_api_key: str = Header(default="")):
    auth(x_api_key)
    if not mt.connect():
        raise HTTPException(503, "MT5 is not connected on the Windows host.")
    state["scanning"] = True
    global scan_task
    if scan_task is None or scan_task.done():
        scan_task = asyncio.create_task(scan_loop())
    return {"ok": True, "message": "Analysis started. No trade is placed automatically."}

@app.post("/api/engine/stop")
def stop(x_api_key: str = Header(default="")):
    auth(x_api_key)
    state["scanning"] = False
    return {"ok": True, "message": "Analysis stopped. Existing positions are unchanged."}

class ConfirmRequest(BaseModel):
    confirm: bool
    expected_side: str
    expected_symbol: str

@app.post("/api/trade/confirm")
def confirm_trade(body: ConfirmRequest, x_api_key: str = Header(default="")):
    auth(x_api_key)
    if body.confirm is not True:
        raise HTTPException(400, "Explicit confirmation required.")
    if not config.LIVE_TRADING_ENABLED:
        raise HTTPException(403, "Live trading disabled on server. Set LIVE_TRADING_ENABLED=true only after demo testing.")
    sig, risk = state["latest_signal"], state["latest_risk"]
    if not sig or not risk or not risk.get("allowed"):
        raise HTTPException(400, "No eligible signal or risk check failed.")
    if sig["side"] != body.expected_side or sig["symbol"] != body.expected_symbol:
        raise HTTPException(409, "Signal changed. Refresh and review the latest signal.")
    # Recalculate quote, signal and risk immediately before order submission.
    fresh = analyse(mt)
    account_now = mt.account()
    info = mt.ensure_symbol(config.MT5_SYMBOL)
    fresh_risk = calculate_volume(fresh, account_now, info) if fresh["side"] != "WAIT" else {"allowed": False}
    if fresh["side"] != body.expected_side or not fresh_risk.get("allowed"):
        raise HTTPException(409, "Signal or risk conditions changed. No order sent.")
    fresh["volume"] = fresh_risk["volume"]
    fresh["entry"] = round(fresh["entry"], fresh["market"]["digits"])
    fresh["stop_loss"] = round(fresh["stop_loss"], fresh["market"]["digits"])
    fresh["take_profit"] = round(fresh["take_profit"], fresh["market"]["digits"])
    try: return {"ok": True, "execution": mt.send_market_order(fresh)}
    except Exception as e: raise HTTPException(400, str(e))

@app.get("/api/positions")
def positions(x_api_key: str = Header(default="")):
    auth(x_api_key)
    try: return {"positions": mt.positions(config.MT5_SYMBOL)}
    except Exception as e: raise HTTPException(503, str(e))

@app.post("/api/trade/close/{ticket}")
def close_trade(ticket: int, x_api_key: str = Header(default="")):
    auth(x_api_key)
    try: return {"ok": True, "result": mt.close_position(ticket)}
    except Exception as e: raise HTTPException(400, str(e))
