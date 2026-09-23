"""
Construit une transaction via l'API "Local Trading" de PumpPortal (gratuite),
la signe localement avec la clé privée du bot, puis l'envoie via le RPC Solana.
Rien ne quitte jamais ta clé privée : PumpPortal ne voit que la transaction
NON signée, tu la signes toi-même en local.
"""
import base58
import httpx
from solders.keypair import Keypair
from solders.transaction import VersionedTransaction
from solana.rpc.async_api import AsyncClient
from solana.rpc.types import TxOpts

import config

_keypair: Keypair | None = None


def get_keypair() -> Keypair:
    global _keypair
    if _keypair is None:
        if not config.TRADER_PRIVATE_KEY:
            raise RuntimeError("TRADER_PRIVATE_KEY manquant dans .env")
        _keypair = Keypair.from_bytes(base58.b58decode(config.TRADER_PRIVATE_KEY))
    return _keypair


async def build_trade_tx(action: str, mint: str, amount: float, denominated_in_sol: bool) -> bytes:
    """Demande à PumpPortal une transaction non signée pour buy/sell un token."""
    payload = {
        "publicKey": str(get_keypair().pubkey()),
        "action": action,  # "buy" ou "sell"
        "mint": mint,
        "amount": amount,
        "denominatedInSol": "true" if denominated_in_sol else "false",
        "slippage": config.DEFAULT_SLIPPAGE_PERCENT,
        "priorityFee": config.DEFAULT_PRIORITY_FEE_SOL,
        "pool": "auto",
    }
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(config.PUMPPORTAL_TRADE_LOCAL_URL, json=payload)
        resp.raise_for_status()
        return resp.content  # bytes de la transaction sérialisée


async def sign_and_send(tx_bytes: bytes) -> str:
    """Signe la transaction localement et l'envoie via le RPC Solana configuré."""
    kp = get_keypair()
    tx = VersionedTransaction.from_bytes(tx_bytes)
    tx = VersionedTransaction(tx.message, [kp])
    async with AsyncClient(config.SOLANA_RPC_URL) as client:
        result = await client.send_raw_transaction(
            bytes(tx), opts=TxOpts(skip_preflight=True, max_retries=3)
        )
        return str(result.value)


async def copy_trade(action: str, mint: str, amount: float, denominated_in_sol: bool, dry_run: bool) -> str:
    """
    Point d'entrée principal : construit, signe et envoie le trade copié.
    Retourne une signature de transaction, ou "DRY_RUN" si en mode simulation.
    """
    if dry_run:
        return "DRY_RUN"
    tx_bytes = await build_trade_tx(action, mint, amount, denominated_in_sol)
    signature = await sign_and_send(tx_bytes)
    return signature


async def get_sol_balance() -> float:
    async with AsyncClient(config.SOLANA_RPC_URL) as client:
        resp = await client.get_balance(get_keypair().pubkey())
        return resp.value / 1_000_000_000
