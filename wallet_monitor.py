"""
Se connecte au websocket public PumpPortal, s'abonne aux trades des wallets
ciblés (state.target_wallets) et déclenche une copie du trade dès qu'un
wallet suivi achète ou vend un token.
"""
import asyncio
import json
import logging

import websockets

import config
import trader
from state import store

logger = logging.getLogger("wallet_monitor")


def compute_copy_amount(original_sol_amount: float) -> float:
    """Calcule le montant en SOL à engager, selon le mode configuré."""
    s = store.state
    if s.position_mode == "fixed":
        return s.position_value
    elif s.position_mode == "percentage":
        return round(original_sol_amount * (s.position_value / 100), 6)
    raise ValueError(f"position_mode inconnu: {s.position_mode}")


async def handle_trade_event(data: dict, notify_queue: asyncio.Queue):
    s = store.state

    if s.paused:
        return
    if store.loss_limit_reached():
        await notify_queue.put(
            "⏸️ Limite de perte quotidienne atteinte — copie suspendue. "
            "Utilise /resume après vérification pour relancer."
        )
        store.set_pause(True)
        return

    trader_wallet = data.get("traderPublicKey")
    mint = data.get("mint")
    tx_type = data.get("txType")  # "buy" ou "sell"
    sol_amount = float(data.get("solAmount", 0))

    if not trader_wallet or not mint or tx_type not in ("buy", "sell"):
        return
    if trader_wallet not in s.target_wallets:
        return

    copy_sol_amount = compute_copy_amount(sol_amount)

    try:
        if tx_type == "buy":
            sig = await trader.copy_trade(
                action="buy", mint=mint, amount=copy_sol_amount,
                denominated_in_sol=True, dry_run=config.DRY_RUN,
            )
            store.record_spend(copy_sol_amount)
        else:
            # Pour une vente, on vend 100% de notre position sur ce token
            sig = await trader.copy_trade(
                action="sell", mint=mint, amount="100%",
                denominated_in_sol=False, dry_run=config.DRY_RUN,
            )

        mode_label = "[DRY RUN] " if config.DRY_RUN else ""
        await notify_queue.put(
            f"{mode_label}🔁 Copié: {tx_type.upper()} {mint[:6]}...{mint[-4:]} "
            f"(source: {trader_wallet[:6]}..., ~{sol_amount:.3f} SOL)\n"
            f"➡️ Notre trade: {copy_sol_amount if tx_type == 'buy' else 'vente totale'} — sig: {sig}"
        )
    except Exception as e:
        logger.exception("Erreur lors de la copie du trade")
        await notify_queue.put(f"⚠️ Échec de copie sur {mint}: {e}")


async def run_monitor(notify_queue: asyncio.Queue):
    """Boucle principale : maintient la connexion websocket et se resynchronise
    avec state.target_wallets à chaque itération."""
    while True:
        try:
            async with websockets.connect(config.PUMPPORTAL_WS_URL) as ws:
                subscribed = set()
                logger.info("Connecté à PumpPortal")

                async def resync_subscriptions():
                    nonlocal subscribed
                    current = set(store.state.target_wallets)
                    to_add = current - subscribed
                    to_remove = subscribed - current
                    if to_add:
                        await ws.send(json.dumps({
                            "method": "subscribeAccountTrade",
                            "keys": list(to_add),
                        }))
                    if to_remove:
                        await ws.send(json.dumps({
                            "method": "unsubscribeAccountTrade",
                            "keys": list(to_remove),
                        }))
                    subscribed = current

                await resync_subscriptions()

                while True:
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=5)
                        data = json.loads(raw)
                        await handle_trade_event(data, notify_queue)
                    except asyncio.TimeoutError:
                        # profite du timeout pour vérifier si la liste de wallets a changé
                        await resync_subscriptions()
        except Exception as e:
            logger.warning(f"Connexion websocket perdue ({e}), reconnexion dans 5s...")
            await asyncio.sleep(5)
