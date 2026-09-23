import asyncio
import logging

import config
from bot import build_app, notify_dispatcher
from wallet_monitor import run_monitor

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s: %(message)s")
logger = logging.getLogger("main")


async def main():
    if config.DRY_RUN:
        logger.info("=== MODE DRY RUN : aucune transaction réelle ne sera envoyée ===")
    else:
        logger.warning("=== MODE RÉEL : des transactions avec de l'argent réel seront envoyées ===")

    notify_queue: asyncio.Queue = asyncio.Queue()
    app = build_app()

    async with app:
        await app.start()
        await app.updater.start_polling()

        await asyncio.gather(
            run_monitor(notify_queue),
            notify_dispatcher(app, notify_queue),
        )


if __name__ == "__main__":
    asyncio.run(main())
