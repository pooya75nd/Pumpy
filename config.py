"""
Configuration centrale du bot.
Les secrets viennent du fichier .env (copie .env.example vers .env et remplis-le).
Les réglages "modifiables à chaud" (wallets suivis, taille de position...) sont
dans state.py / state.json, pilotables depuis Telegram.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# --- Secrets / connexion ---
TRADER_PRIVATE_KEY = os.getenv("TRADER_PRIVATE_KEY", "")
SOLANA_RPC_URL = os.getenv("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_ALLOWED_CHAT_ID = os.getenv("TELEGRAM_ALLOWED_CHAT_ID", "")

# --- Sécurité ---
# En DRY_RUN, le bot détecte les trades et affiche ce qu'il AURAIT fait, sans
# jamais signer ni envoyer de transaction. À désactiver seulement quand tu es sûr de toi.
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

# --- PumpPortal (API gratuite utilisée pour suivre les wallets et construire les trades) ---
PUMPPORTAL_WS_URL = "wss://pumpportal.fun/api/data"
PUMPPORTAL_TRADE_LOCAL_URL = "https://pumpportal.fun/api/trade-local"

# --- Réglages de trading par défaut (modifiables via Telegram, voir state.py) ---
DEFAULT_POSITION_MODE = "fixed"        # "fixed" (montant en SOL) ou "percentage" (% du trade copié)
DEFAULT_POSITION_VALUE = 0.05          # 0.05 SOL par trade en mode "fixed", ou 10 (%) en mode "percentage"
DEFAULT_SLIPPAGE_PERCENT = 15          # tolérance de slippage, les memecoins bougent vite
DEFAULT_PRIORITY_FEE_SOL = 0.0005      # priority fee pour passer devant la file d'attente

STATE_FILE = "state.json"
