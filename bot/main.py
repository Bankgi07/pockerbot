import asyncio
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from config.settings import settings
from utils.logger import logger

from bot.handlers import general, price, news
from bot.handlers import menu_analyze, menu_watchlist, menu_news, menu_settings
from bot.handlers import menu_portfolio, menu_alerts

from services.database import init_db
from services.scheduler import setup_scheduler, stop_scheduler


async def main():
    logger.info("Starting AI Stock Analysis Bot...")

    # Initialise SQLite database (creates tables if needed)
    await init_db()

    bot = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    dp = Dispatcher()

    # Register routers — order matters
    dp.include_router(general.router)          # /start, /menu, /help + menu_main callback
    dp.include_router(menu_analyze.router)     # inline menu: analyze, summary, ta, risk, watchlist add
    dp.include_router(menu_watchlist.router)   # inline menu: watchlist CRUD
    dp.include_router(menu_news.router)        # inline menu: news, trending, signals
    dp.include_router(menu_settings.router)    # inline menu: settings (persisted)
    dp.include_router(menu_portfolio.router)   # inline menu: portfolio tracker
    dp.include_router(menu_alerts.router)      # inline menu: price alerts
    dp.include_router(price.router)            # /price command
    dp.include_router(news.router)             # /news command (text-based)

    # Start background scheduler (price alerts + daily digest)
    setup_scheduler(bot)

    logger.info("Bot is running. Press Ctrl+C to stop.")

    try:
        await dp.start_polling(bot, allowed_updates=["message", "callback_query"])
    finally:
        stop_scheduler()
        await bot.session.close()
        logger.info("Bot stopped.")


if __name__ == "__main__":
    asyncio.run(main())
