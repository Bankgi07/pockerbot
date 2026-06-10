import asyncio
from typing import Optional
import yfinance as yf
from models.stock import StockPrice
from utils.logger import logger


async def fetch_stock_price(ticker: str) -> Optional[StockPrice]:
    """Fetch current stock price and company info from Yahoo Finance."""
    try:
        data = await asyncio.wait_for(asyncio.to_thread(_fetch_sync, ticker), timeout=10.0)
        return data
    except asyncio.TimeoutError:
        logger.error(f"Timeout fetching stock data for {ticker}")
        return None
    except Exception as e:
        logger.error(f"Error fetching stock data for {ticker}: {e}")
        return None


def _fetch_sync(ticker: str) -> Optional[StockPrice]:
    stock = yf.Ticker(ticker)
    info = stock.info

    # If Yahoo returns an empty or invalid info dict, bail out
    if not info or info.get("regularMarketPrice") is None and info.get("currentPrice") is None:
        logger.warning(f"No valid data for ticker: {ticker}")
        return None

    current_price = info.get("currentPrice") or info.get("regularMarketPrice") or 0.0
    previous_close = info.get("previousClose") or info.get("regularMarketPreviousClose") or current_price

    return StockPrice(
        ticker=ticker.upper(),
        company_name=info.get("longName") or info.get("shortName") or ticker.upper(),
        current_price=float(current_price),
        previous_close=float(previous_close),
        open_price=float(info.get("open") or info.get("regularMarketOpen") or current_price),
        day_high=float(info.get("dayHigh") or info.get("regularMarketDayHigh") or current_price),
        day_low=float(info.get("dayLow") or info.get("regularMarketDayLow") or current_price),
        volume=int(info.get("volume") or info.get("regularMarketVolume") or 0),
        avg_volume=int(info.get("averageVolume") or 0),
        market_cap=info.get("marketCap"),
        pe_ratio=info.get("trailingPE"),
        week_52_high=float(info.get("fiftyTwoWeekHigh") or 0),
        week_52_low=float(info.get("fiftyTwoWeekLow") or 0),
        currency=info.get("currency") or "USD",
        exchange=info.get("exchange") or "N/A",
        sector=info.get("sector"),
        industry=info.get("industry"),
    )


def format_market_cap(value: Optional[float]) -> str:
    if value is None:
        return "N/A"
    if value >= 1_000_000_000_000:
        return f"${value / 1_000_000_000_000:.2f}T"
    if value >= 1_000_000_000:
        return f"${value / 1_000_000_000:.2f}B"
    if value >= 1_000_000:
        return f"${value / 1_000_000:.2f}M"
    return f"${value:,.0f}"
