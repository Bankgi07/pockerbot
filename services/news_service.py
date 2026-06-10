import asyncio
from typing import Optional
import httpx
from config.settings import settings
from utils.logger import logger


async def fetch_news_headlines(ticker: str, company_name: str, limit: int = 10) -> list[str]:
    """Fetch news headlines from Finnhub (primary) with NewsAPI fallback."""
    headlines = []

    if settings.finnhub_api_key:
        headlines = await _fetch_finnhub_news(ticker, limit)

    if not headlines and settings.newsapi_key:
        headlines = await _fetch_newsapi(company_name, limit)

    return headlines[:limit]


async def _fetch_finnhub_news(ticker: str, limit: int) -> list[str]:
    from datetime import datetime, timedelta

    date_to = datetime.utcnow().strftime("%Y-%m-%d")
    date_from = (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")
    url = "https://finnhub.io/api/v1/company-news"
    params = {
        "symbol": ticker,
        "from": date_from,
        "to": date_to,
        "token": settings.finnhub_api_key,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            articles = resp.json()
            return [a["headline"] for a in articles[:limit] if a.get("headline")]
    except Exception as e:
        logger.warning(f"Finnhub news fetch failed for {ticker}: {e}")
        return []


async def _fetch_newsapi(query: str, limit: int) -> list[str]:
    url = "https://newsapi.org/v2/everything"
    params = {
        "q": query,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": limit,
        "apiKey": settings.newsapi_key,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            return [a["title"] for a in data.get("articles", []) if a.get("title")]
    except Exception as e:
        logger.warning(f"NewsAPI fetch failed for '{query}': {e}")
        return []
