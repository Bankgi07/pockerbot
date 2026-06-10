"""
Portfolio service — manages user stock holdings and P&L calculation.
"""
from services.database import db_get_portfolio, db_add_portfolio, db_remove_portfolio
from services.stock_data import fetch_stock_price
from utils.logger import logger


async def get_portfolio(user_id: int) -> list[dict]:
    return await db_get_portfolio(user_id)


async def add_position(user_id: int, ticker: str, shares: float, buy_price: float) -> tuple[bool, str]:
    return await db_add_portfolio(user_id, ticker, shares, buy_price)


async def remove_position(user_id: int, ticker: str) -> tuple[bool, str]:
    return await db_remove_portfolio(user_id, ticker)


async def calculate_portfolio_pnl(user_id: int) -> dict:
    """
    Returns full portfolio with P&L for each position.
    Result dict: {
        positions: [{ ticker, shares, buy_price, current_price, pnl, pnl_pct, value }],
        total_cost: float,
        total_value: float,
        total_pnl: float,
        total_pnl_pct: float,
    }
    """
    positions = await db_get_portfolio(user_id)
    result = []
    total_cost = 0.0
    total_value = 0.0

    for pos in positions:
        ticker = pos["ticker"]
        shares = pos["shares"]
        buy_price = pos["buy_price"]

        try:
            stock = await fetch_stock_price(ticker)
            current_price = stock.current_price if stock else buy_price
        except Exception as e:
            logger.warning(f"Could not fetch price for {ticker}: {e}")
            current_price = buy_price

        cost = shares * buy_price
        value = shares * current_price
        pnl = value - cost
        pnl_pct = (pnl / cost * 100) if cost > 0 else 0.0

        total_cost += cost
        total_value += value

        result.append({
            "ticker": ticker,
            "shares": shares,
            "buy_price": buy_price,
            "current_price": current_price,
            "cost": cost,
            "value": value,
            "pnl": pnl,
            "pnl_pct": pnl_pct,
        })

    total_pnl = total_value - total_cost
    total_pnl_pct = (total_pnl / total_cost * 100) if total_cost > 0 else 0.0

    return {
        "positions": result,
        "total_cost": total_cost,
        "total_value": total_value,
        "total_pnl": total_pnl,
        "total_pnl_pct": total_pnl_pct,
    }
