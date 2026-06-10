from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from services.stock_data import fetch_stock_price
from bot.formatters.report_formatter import fmt_price_report
from utils.validators import is_valid_ticker, normalize_ticker
from utils.rate_limiter import is_rate_limited, get_remaining_requests
from utils.logger import logger

router = Router()


@router.message(Command("price"))
async def cmd_price(message: Message):
    args = _parse_ticker(message.text, "/price")
    if not args:
        await message.answer(
            "❌ Please provide a ticker symbol.\n<b>Example:</b> /price AAPL",
            parse_mode="HTML",
        )
        return

    ticker = normalize_ticker(args)
    user_id = message.from_user.id

    if not is_valid_ticker(ticker):
        await message.answer(
            f"❌ <b>'{ticker}'</b> doesn't look like a valid ticker symbol.\n"
            "Use 1-5 letters, e.g. AAPL, TSLA, BRK.B",
            parse_mode="HTML",
        )
        return

    if is_rate_limited(user_id):
        remaining = get_remaining_requests(user_id)
        await message.answer(
            "⏳ You've hit the rate limit. Please wait a few minutes.\n"
            f"Remaining requests this hour: {remaining}",
        )
        return

    status_msg = await message.answer(f"🔍 Fetching price for <b>{ticker}</b>...", parse_mode="HTML")

    stock = await fetch_stock_price(ticker)
    await status_msg.delete()

    if stock is None:
        await message.answer(
            f"❌ Could not find data for <b>{ticker}</b>.\n"
            "Please check the ticker symbol and try again.",
            parse_mode="HTML",
        )
        return

    logger.info(f"User {user_id} fetched price for {ticker}")
    await message.answer(fmt_price_report(stock), parse_mode="HTML")


def _parse_ticker(text: str, command: str) -> str:
    parts = text.strip().split()
    if len(parts) < 2:
        return ""
    return parts[1]
