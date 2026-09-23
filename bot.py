"""
Interface Telegram : ajoute/retire des wallets, pause/reprend le bot,
règle la taille de position et la limite de perte, affiche le statut.
Seul le chat_id défini dans TELEGRAM_ALLOWED_CHAT_ID peut utiliser le bot.
"""
import asyncio
import logging

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

import config
import trader
from state import store

logger = logging.getLogger("bot")


def _authorized(update: Update) -> bool:
    if not config.TELEGRAM_ALLOWED_CHAT_ID:
        return True  # aucune restriction configurée
    return str(update.effective_chat.id) == str(config.TELEGRAM_ALLOWED_CHAT_ID)


async def _guard(update: Update) -> bool:
    if not _authorized(update):
        await update.message.reply_text("⛔ Non autorisé.")
        return False
    return True


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _guard(update):
        return
    mode = "🧪 DRY RUN (simulation)" if config.DRY_RUN else "🔴 RÉEL (argent réel)"
    await update.message.reply_text(
        "Bot de copy trading Pump.fun prêt.\n"
        f"Mode actuel: {mode}\n\n"
        "Commandes:\n"
        "/addwallet <adresse>\n"
        "/removewallet <adresse>\n"
        "/wallets\n"
        "/pause  /resume\n"
        "/setsize fixed <SOL>  ou  /setsize percentage <valeur>\n"
        "/setlosslimit <SOL|off>\n"
        "/status\n"
        "/balance"
    )


async def cmd_addwallet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _guard(update):
        return
    if not context.args:
        await update.message.reply_text("Usage: /addwallet <adresse_solana>")
        return
    address = context.args[0]
    added = store.add_wallet(address)
    await update.message.reply_text(
        f"✅ Wallet ajouté: {address}" if added else "Ce wallet est déjà suivi."
    )


async def cmd_removewallet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _guard(update):
        return
    if not context.args:
        await update.message.reply_text("Usage: /removewallet <adresse_solana>")
        return
    address = context.args[0]
    removed = store.remove_wallet(address)
    await update.message.reply_text(
        f"🗑️ Wallet retiré: {address}" if removed else "Ce wallet n'était pas suivi."
    )


async def cmd_wallets(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _guard(update):
        return
    wallets = store.state.target_wallets
    if not wallets:
        await update.message.reply_text("Aucun wallet suivi pour l'instant.")
        return
    await update.message.reply_text("Wallets suivis:\n" + "\n".join(wallets))


async def cmd_pause(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _guard(update):
        return
    store.set_pause(True)
    await update.message.reply_text("⏸️ Copy trading en pause.")


async def cmd_resume(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _guard(update):
        return
    store.set_pause(False)
    await update.message.reply_text("▶️ Copy trading actif.")


async def cmd_setsize(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _guard(update):
        return
    if len(context.args) != 2 or context.args[0] not in ("fixed", "percentage"):
        await update.message.reply_text(
            "Usage: /setsize fixed <SOL>  (ex: /setsize fixed 0.05)\n"
            "   ou  /setsize percentage <valeur>  (ex: /setsize percentage 10)"
        )
        return
    mode, raw_value = context.args
    try:
        value = float(raw_value)
    except ValueError:
        await update.message.reply_text("Valeur invalide.")
        return
    store.set_position(mode, value)
    unit = "SOL par trade" if mode == "fixed" else "% du trade original"
    await update.message.reply_text(f"✅ Taille de position: {value} {unit}")


async def cmd_setlosslimit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _guard(update):
        return
    if not context.args:
        await update.message.reply_text("Usage: /setlosslimit <SOL>  ou  /setlosslimit off")
        return
    if context.args[0].lower() == "off":
        store.set_daily_loss_limit(None)
        await update.message.reply_text("Limite quotidienne désactivée.")
        return
    try:
        limit = float(context.args[0])
    except ValueError:
        await update.message.reply_text("Valeur invalide.")
        return
    store.set_daily_loss_limit(limit)
    await update.message.reply_text(f"✅ Limite quotidienne: {limit} SOL")


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _guard(update):
        return
    s = store.state
    mode = "🧪 DRY RUN" if config.DRY_RUN else "🔴 RÉEL"
    await update.message.reply_text(
        f"Mode: {mode}\n"
        f"État: {'⏸️ en pause' if s.paused else '▶️ actif'}\n"
        f"Wallets suivis: {len(s.target_wallets)}\n"
        f"Taille de position: {s.position_value} "
        f"({'SOL fixe' if s.position_mode == 'fixed' else '% du trade original'})\n"
        f"Limite de perte/jour: {s.daily_loss_limit_sol if s.daily_loss_limit_sol else 'aucune'}\n"
        f"Dépensé aujourd'hui: {s.sol_spent_today:.4f} SOL\n"
        f"Trades copiés (total): {s.trades_copied_total}"
    )


async def cmd_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _guard(update):
        return
    try:
        bal = await trader.get_sol_balance()
        await update.message.reply_text(f"💰 Solde du wallet bot: {bal:.4f} SOL")
    except Exception as e:
        await update.message.reply_text(f"Erreur: {e}")


async def notify_dispatcher(app: Application, notify_queue: asyncio.Queue):
    """Relaie les messages produits par wallet_monitor vers Telegram."""
    while True:
        message = await notify_queue.get()
        if config.TELEGRAM_ALLOWED_CHAT_ID:
            try:
                await app.bot.send_message(chat_id=config.TELEGRAM_ALLOWED_CHAT_ID, text=message)
            except Exception:
                logger.exception("Échec d'envoi de la notification Telegram")


def build_app() -> Application:
    if not config.TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN manquant dans .env")
    app = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("addwallet", cmd_addwallet))
    app.add_handler(CommandHandler("removewallet", cmd_removewallet))
    app.add_handler(CommandHandler("wallets", cmd_wallets))
    app.add_handler(CommandHandler("pause", cmd_pause))
    app.add_handler(CommandHandler("resume", cmd_resume))
    app.add_handler(CommandHandler("setsize", cmd_setsize))
    app.add_handler(CommandHandler("setlosslimit", cmd_setlosslimit))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("balance", cmd_balance))
    return app
