# Windows launch
1. Install XM MT5 desktop terminal and log in.
2. Install Python 3.11 64-bit.
3. Open PowerShell in the project folder.
4. Run `Set-ExecutionPolicy -Scope Process Bypass` if script execution is blocked.
5. Run `..\windows\start.ps1` from the project root as appropriate, or follow the root README commands.
6. Ensure `.env` has credentials and a private random API key.
7. Leave `LIVE_TRADING_ENABLED=false` until tested on demo.
