"""Run the three Telegram bot applications in one managed asyncio process."""

import asyncio
import logging

from bots.analyzer_bot import build_application as build_analyzer
from bots.controller_bot import build_application as build_controller
from bots.observer_bot import build_application as build_observer
from core.config import Settings
from core.storage import initialize, purge_expired

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("telegram_monitor")


async def run_application(app, stop_event: asyncio.Event) -> None:
    await app.initialize()
    try:
        await app.start()
        if app.updater is None:
            raise RuntimeError("Telegram application has no polling updater")
        await app.updater.start_polling(drop_pending_updates=True)
        logger.info("Bot polling started")
        await stop_event.wait()
    finally:
        if app.updater is not None and app.updater.running:
            await app.updater.stop()
        if app.running:
            await app.stop()
        await app.shutdown()


async def retention_worker(settings: Settings, stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        purge_expired(settings.database_path, settings.retention_days)
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=3600)
        except asyncio.TimeoutError:
            continue


async def main() -> None:
    settings = Settings.from_env()
    initialize(settings.database_path)
    purge_expired(settings.database_path, settings.retention_days)
    stop_event = asyncio.Event()
    applications = [
        build_controller(settings),
        build_observer(settings),
        build_analyzer(settings),
    ]
    tasks = [asyncio.create_task(run_application(app, stop_event)) for app in applications]
    tasks.append(asyncio.create_task(retention_worker(settings, stop_event)))
    try:
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_EXCEPTION)
        for task in done:
            exception = task.exception()
            if exception is not None:
                raise exception
        if pending:
            raise RuntimeError("A bot stopped unexpectedly")
    finally:
        stop_event.set()
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Shutdown requested")
    except (ValueError, RuntimeError) as exc:
        logger.error("Startup or runtime failure: %s", exc)
        raise SystemExit(1) from exc
