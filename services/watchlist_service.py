"""
Watchlist service — backed by SQLite (replaces in-memory dict from Phase 1).
All functions are now async.
"""
from services.database import (
    db_get_watchlist,
    db_add_watchlist,
    db_remove_watchlist,
    db_clear_watchlist,
    db_is_in_watchlist,
)

MAX_PER_USER = 15  # raised from 10 now that we have persistent storage


async def get_watchlist(user_id: int) -> list[str]:
    return await db_get_watchlist(user_id)


async def add_to_watchlist(user_id: int, ticker: str) -> tuple[bool, str]:
    return await db_add_watchlist(user_id, ticker)


async def remove_from_watchlist(user_id: int, ticker: str) -> tuple[bool, str]:
    return await db_remove_watchlist(user_id, ticker)


async def clear_watchlist(user_id: int):
    await db_clear_watchlist(user_id)


async def is_in_watchlist(user_id: int, ticker: str) -> bool:
    return await db_is_in_watchlist(user_id, ticker)
