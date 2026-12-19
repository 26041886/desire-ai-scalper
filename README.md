# DESIRE AI SCALPER — DESIRE TECH

A mobile-friendly MT5 scalping dashboard with a Python MT5 bridge.

## Important platform limitation
The official MetaTrader 5 Python package runs on Windows with the desktop MT5 terminal. It does not run directly on Android. This project has:
- a mobile-friendly web dashboard,
- a FastAPI backend,
- a Windows MT5 bridge,
- live market analysis and risk checks,
- manual confirmation before every live order.

You can open the dashboard from Android after the backend is hosted somewhere reachable. Actual MT5 execution still requires the Windows bridge to run on a Windows PC or Windows VPS. Do not enter your MT5 password into the dashboard hosted on an untrusted public server.

## Safety defaults
- Trading is OFF on startup.
- Live orders require an explicit confirmation action.
- The engine refuses trades if stop-loss sizing exceeds the configured risk budget.
- No martingale, averaging down, or automatic lot doubling.
- Broker minimum lot, tick size, tick value, margin and symbol settings are read from MT5.
- The app does not promise profits. Scalping can lose money rapidly.

A $20 balance may be too small to trade XAUUSD safely at XM's minimum volume. The risk calculator will reject an order if the minimum tradable volume exceeds the risk cap. Do not bypass that check.

## Project structure
- `backend/` FastAPI service, analysis, sizing and MT5 execution
- `frontend/` responsive mobile dashboard
- `windows/` Windows setup scripts
- `.env.example` configuration template

## 1. Windows MT5 bridge setup
Use a Windows PC or Windows VPS:
1. Install MetaTrader 5 from XM and log into your XM account.
2. Use an XM demo account first. Keep the terminal open.
3. Install Python 3.11 (64-bit).
4. Copy this project to Windows.
5. In PowerShell, enter the project folder and run:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
Copy-Item .env.example .env
```

6. Edit `.env`. Set a long random `APP_API_KEY`. Leave `LIVE_TRADING_ENABLED=false` initially.
7. Start the backend:

```powershell
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

8. Open `http://127.0.0.1:8000` on the Windows machine to test.
9. For Android access, use a secure HTTPS reverse proxy/VPN such as Tailscale Serve or a properly configured tunnel. Do not expose port 8000 directly to the public internet.

## 2. Android access
Once the backend is securely reachable:
- Open its HTTPS address in Chrome on Android.
- Add the page to your home screen if desired.
- Connect to MT5 using the backend environment variables and the running Windows terminal.

## 3. Connect the MT5 terminal
Set these environment variables in `.env`:
- `MT5_LOGIN`: XM account number
- `MT5_PASSWORD`: XM trading password
- `MT5_SERVER`: exact server name shown by XM/MT5
- `MT5_PATH`: optional path to terminal64.exe

Credentials stay on the Windows host, not in browser local storage. Never paste credentials into chat or commit `.env` to GitHub.

## 4. Demo first, then live
1. Keep `LIVE_TRADING_ENABLED=false`.
2. Connect an XM demo account.
3. Check account info, quotes, spread, symbol properties and signals.
4. Test that the risk calculator refuses unaffordable minimum lot sizes.
5. Only after independent testing, change `LIVE_TRADING_ENABLED=true` on the private Windows host.
6. Every order still requires a fresh confirmation in the dashboard.

The backend requires the `X-API-Key` header for protected endpoints. The included frontend reads the API key from a password field in memory only; for production, replace this with proper user authentication and HTTPS.

## 5. XAUUSD notes
XM symbol names can vary (for example, `GOLD` or a suffix may be used). This app checks the configured symbol name. If `XAUUSD` is not found, inspect Market Watch in MT5 and change `MT5_SYMBOL` in `.env` to the exact broker symbol.

A $20 USD account can be unable to meet minimum XAUUSD volume and stop-loss risk constraints. This is a legitimate no-trade outcome, not a software error.

## 6. API overview
- `GET /api/status` — connection and trading status
- `GET /api/account` — account summary
- `GET /api/market` — quote and indicators
- `POST /api/engine/start` — start signal scanning (no order is placed)
- `POST /api/engine/stop` — stop scanning
- `GET /api/signal` — latest proposed signal and risk calculation
- `POST /api/trade/confirm` — submit the latest eligible signal after explicit user confirmation
- `POST /api/trade/close/{ticket}` — close a position explicitly

## 7. Production hardening required
Before any live use:
- Put the backend behind HTTPS and a VPN or access gateway.
- Use a unique API key and rotate it if exposed.
- Restrict firewall access to trusted devices.
- Add proper user authentication, audit logging and backups.
- Test on XM demo for an extended period and verify fills, commissions, swaps, slippage and stop execution.
- Never rely on AI confidence as a probability of profit.
