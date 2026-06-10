import asyncio
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from services.stock_data import fetch_stock_price
from services.technical_analysis import fetch_technical_data
from services.news_service import fetch_news_headlines
from services.ai_service import generate_quick_summary, summarize_news, detect_risk_level
from bot.formatters.report_formatter import fmt_full_analysis
from models.stock import AnalysisResult
from utils.validators import is_valid_ticker, normalize_ticker
from utils.rate_limiter import is_rate_limited, get_remaining_requests
from utils.logger import logger

router = Router()


@router.message(Command("analyze"))
async def cmd_analyze(message: Message):
    ticker = _parse_ticker(message.text)
    if not ticker:
        await message.answer(
            "❌ Please provide a ticker symbol.\n<b>Example:</b> /analyze AAPL",
            parse_mode="HTML",
        )
        return

    ticker = normalize_ticker(ticker)
    user_id = message.from_user.id

    if not is_valid_ticker(ticker):
        await message.answer(
            f"❌ <b>'{ticker}'</b> doesn't look like a valid ticker symbol.\n"
            "Use 1-5 letters, e.g. AAPL, TSLA, BRK.B",
            parse_mode="HTML",
        )
        return

    if is_rate_limited(user_id):
        await message.answer(
            f"⏳ Rate limit reached. Remaining: {get_remaining_requests(user_id)} requests this hour."
        )
        return

    status = await message.answer(
        f"🔍 Analyzing <b>{ticker}</b>...\nThis may take 10–20 seconds.",
        parse_mode="HTML",
    )

    # Fetch stock data first (required)
    stock = await fetch_stock_price(ticker)
    if stock is None:
        await status.delete()
        await message.answer(
            f"❌ Could not find data for <b>{ticker}</b>.\n"
            "Please check the ticker symbol and try again.",
            parse_mode="HTML",
        )
        return

    # Fetch everything else in parallel
    technical, headlines = await asyncio.gather(
        fetch_technical_data(ticker),
        fetch_news_headlines(ticker, stock.company_name),
    )

    # AI calls (can run in parallel too)
    ai_tasks = await asyncio.gather(
        generate_quick_summary(stock, technical, headlines),
        summarize_news(ticker, headlines),
        detect_risk_level(stock, technical),
        return_exceptions=True,
    )

    ai_summary = ai_tasks[0] if not isinstance(ai_tasks[0], Exception) else None
    news_result = ai_tasks[1] if not isinstance(ai_tasks[1], Exception) else ("No summary available", "Neutral", 50.0)
    risk_result = ai_tasks[2] if not isinstance(ai_tasks[2], Exception) else ("Unknown", "")

    # Safely unpack news result
    if isinstance(news_result, tuple) and len(news_result) == 3:
        news_summary, sentiment, sentiment_score = news_result
    else:
        news_summary, sentiment, sentiment_score = "No summary available", "Neutral", 50.0
    risk_level = risk_result[0] if isinstance(risk_result, tuple) else "Unknown"

    result = AnalysisResult(
        stock=stock,
        technical=technical,
        news_summary=news_summary if headlines else None,
        sentiment=sentiment if headlines else None,
        sentiment_score=sentiment_score if headlines else None,
        ai_summary=ai_summary,
        risk_level=risk_level,
    )

    await status.delete()
    logger.info(f"User {user_id} analyzed {ticker}")

    report = fmt_full_analysis(result)

    # Telegram message limit is 4096 chars — split if needed
    if len(report) > 4000:
        parts = _split_message(report, 4000)
        for part in parts:
            await message.answer(part, parse_mode="HTML")
    else:
        await message.answer(report, parse_mode="HTML")


@router.message(Command("market"))
async def cmd_market(message: Message):
    """Technical analysis only."""
    ticker = _parse_ticker(message.text)
    if not ticker:
        await message.answer("❌ Example: /market NVDA", parse_mode="HTML")
        return

    ticker = normalize_ticker(ticker)
    if not is_valid_ticker(ticker):
        await message.answer(f"❌ Invalid ticker: <b>{ticker}</b>", parse_mode="HTML")
        return

    if is_rate_limited(message.from_user.id):
        await message.answer("⏳ Rate limit reached. Please wait.")
        return

    status = await message.answer(f"📈 Fetching technical data for <b>{ticker}</b>...", parse_mode="HTML")

    stock, technical = await asyncio.gather(
        fetch_stock_price(ticker),
        fetch_technical_data(ticker),
    )

    await status.delete()

    if stock is None:
        await message.answer(f"❌ No data found for <b>{ticker}</b>.", parse_mode="HTML")
        return

    from bot.formatters.report_formatter import fmt_price_report, fmt_technical_block

    parts = [fmt_price_report(stock)]
    if technical:
        parts.append(fmt_technical_block(technical, stock.current_price))
    else:
        parts.append("\n⚠️ Technical data unavailable for this ticker.")

    await message.answer("\n".join(parts), parse_mode="HTML")


@router.message(Command("summary"))
async def cmd_summary(message: Message):
    """Quick AI summary only."""
    ticker = _parse_ticker(message.text)
    if not ticker:
        await message.answer("❌ Example: /summary META", parse_mode="HTML")
        return

    ticker = normalize_ticker(ticker)
    if not is_valid_ticker(ticker):
        await message.answer(f"❌ Invalid ticker: <b>{ticker}</b>", parse_mode="HTML")
        return

    if is_rate_limited(message.from_user.id):
        await message.answer("⏳ Rate limit reached. Please wait.")
        return

    status = await message.answer(f"🤖 Generating AI summary for <b>{ticker}</b>...", parse_mode="HTML")

    stock, technical, headlines = await asyncio.gather(
        fetch_stock_price(ticker),
        fetch_technical_data(ticker),
        fetch_news_headlines(ticker, stock.company_name, limit=5),
    )

    if stock is None:
        await status.delete()
        await message.answer(f"❌ No data found for <b>{ticker}</b>.", parse_mode="HTML")
        return

    summary = await generate_quick_summary(stock, technical, headlines)
    await status.delete()

    await message.answer(
        f"🤖 <b>AI SUMMARY — {ticker}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{summary}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ <i>Not financial advice.</i>",
        parse_mode="HTML",
    )


def _parse_ticker(text: str) -> str:
    parts = text.strip().split()
    return parts[1] if len(parts) >= 2 else ""


def _split_message(text: str, limit: int) -> list[str]:
    lines = text.split("\n")
    parts = []
    current = []
    current_len = 0

    for line in lines:
        if current_len + len(line) + 1 > limit:
            parts.append("\n".join(current))
            current = [line]
            current_len = len(line)
        else:
            current.append(line)
            current_len += len(line) + 1

    if current:
        parts.append("\n".join(current))

    return parts