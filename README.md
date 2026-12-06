Pumpy

Pumpy is a self-hosted, Telegram-controlled copy-trading bot for Pump.fun memecoins on Solana. It watches the wallets you choose and mirrors their buys and sells automatically.

⚠️ Memecoin copy trading is highly risky. Pumpy offers no guarantee of profit. Use it at your own risk.

How it works
PumpPortal (free) provides a real-time websocket that detects trades made by the wallets you follow.
PumpPortal's API builds an unsigned swap transaction.
The bot signs the transaction locally with your private key (trader.py). Your key never leaves your machine.
Helius RPC (free tier) broadcasts the signed transaction to the Solana network.
python-telegram-bot lets you control everything remotely from Telegram.
Features
Add, remove and list followed wallets
Pause and resume copying (the bot starts paused by default)
Trade size as a fixed SOL amount or as a percentage of the original trade
Optional daily loss limit (in SOL)
Status and bot wallet balance
Dry-run mode enabled by default (DRY_RUN=true): trades are detected and notified, but never sent
Installation
bash
git clone https://github.com/pooya75nd/Pumpy.git
cd Pumpy
pip install -r requirements.txt
cp .env.example .env

Then edit .env and fill in:

your trader wallet private key
your RPC URL (Helius)
your Telegram bot token
your allowed Telegram chat ID

Keep DRY_RUN=true until you have checked that the bot behaves as expected.

Usage
bash
python3 main.py

Then send /start to your bot on Telegram.

Telegram commands
Command	Description
/start	Start the bot and show the menu
(fill in)	Add a wallet to follow
(fill in)	Remove a followed wallet
(fill in)	List followed wallets
(fill in)	Pause / resume copying
(fill in)	Set trade size (fixed SOL or %)
(fill in)	Set the daily loss limit
(fill in)	Show status and wallet balance
Known limitations
The daily limit counts SOL spent on buys, not actual profit and loss.
Slippage is a single global value in config.py.
The free public Helius RPC may rate-limit under heavy activity.
Open positions are not persisted between restarts.
Security
Use a dedicated wallet holding only funds you can afford to lose.
Never commit your .env file to a public repository (it is already in .gitignore).
Copy trading memecoins involves real slippage and latency risk: you will always buy after the wallet you copy.
License

This project is licensed under the MIT License. See the LICENSE file for details.
