from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from services.stock_data import fetch_stock_price
from services.news_service import fetch_news_headlines
from services.ai_service import summarize_news
from bot.formatters.report_formatter import fmt_news_report
from utils.validators import is_valid_ticker, normalize_ticker
from utils.rate_limiter import is_rate_limited
from utils.logger import logger

router = Router()


@router.message(Command("news"))
async def cmd_news(message: Message):
    parts = message.text.strip().split()
    if len(parts) < 2:
        await message.answer("❌ Example: /news TSLA", parse_mode="HTML")
        return

    ticker = normalize_ticker(parts[1])

    if not is_valid_ticker(ticker):
        await message.answer(f"❌ Invalid ticker: <b>{ticker}</b>", parse_mode="HTML")
        return

    if is_rate_limited(message.from_user.id):
        await message.answer("⏳ Rate limit reached. Please wait.")
        return

    status = await message.answer(
        f"📰 Fetching news for <b>{ticker}</b>...", parse_mode="HTML"
    )

    stock = await fetch_stock_price(ticker)
    company_name = stock.company_name if stock else ticker
    headlines = await fetch_news_headlines(ticker, company_name, limit=10)

    if not headlines:
        await status.delete()
        await message.answer(
            f"📰 No recent news found for <b>{ticker}</b>.\n"
            "Try again later or check a different ticker.",
            parse_mode="HTML",
        )
        return

    summary, sentiment, score = await summarize_news(ticker, headlines)
    await status.delete()

    logger.info(f"User {message.from_user.id} fetched news for {ticker}")
    await message.answer(
        fmt_news_report(ticker, summary, sentiment, score),
        parse_mode="HTML",
    )
