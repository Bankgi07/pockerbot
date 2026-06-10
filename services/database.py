"""
SQLite database layer — replaces all in-memory storage.
Uses aiosqlite for async I/O.
"""
import aiosqlite
import os
from utils.logger import logger

DB_PATH = "stock_bot.db"


async def init_db():
    """Create all tables if they don't exist. Called once at startup."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS watchlist (
                user_id     INTEGER NOT NULL,
                ticker      TEXT    NOT NULL,
                added_at    TEXT    DEFAULT (datetime('now')),
                PRIMARY KEY (user_id, ticker)
            );

            CREATE TABLE IF NOT EXISTS user_settings (
                user_id         INTEGER PRIMARY KEY,
                language        TEXT    DEFAULT 'th',
                risk_profile    TEXT    DEFAULT 'moderate',
                timeframe       TEXT    DEFAULT '1d',
                digest_enabled  INTEGER DEFAULT 0,
                digest_hour     INTEGER DEFAULT 9,
                updated_at      TEXT    DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS portfolio (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                ticker      TEXT    NOT NULL,
                shares      REAL    NOT NULL,
                buy_price   REAL    NOT NULL,
                added_at    TEXT    DEFAULT (datetime('now')),
                UNIQUE(user_id, ticker)
            );

            CREATE TABLE IF NOT EXISTS price_alerts (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id       INTEGER NOT NULL,
                ticker        TEXT    NOT NULL,
                target_price  REAL    NOT NULL,
                direction     TEXT    NOT NULL,
                triggered     INTEGER DEFAULT 0,
                created_at    TEXT    DEFAULT (datetime('now'))
            );
        """)
        await db.commit()
    logger.info(f"Database initialised at {os.path.abspath(DB_PATH)}")


# ── Watchlist ─────────────────────────────────────────────────────────────────

async def db_get_watchlist(user_id: int) -> list[str]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT ticker FROM watchlist WHERE user_id=? ORDER BY added_at",
            (user_id,)
        ) as cursor:
            rows = await cursor.fetchall()
    return [r[0] for r in rows]


async def db_add_watchlist(user_id: int, ticker: str) -> tuple[bool, str]:
    ticker = ticker.upper()
    existing = await db_get_watchlist(user_id)
    if ticker in existing:
        return False, f"⚠️ {ticker} อยู่ใน Watchlist แล้ว"
    if len(existing) >= 15:
        return False, "⚠️ Watchlist เต็มแล้ว (สูงสุด 15 ตัว)"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO watchlist (user_id, ticker) VALUES (?, ?)",
            (user_id, ticker)
        )
        await db.commit()
    return True, f"✅ เพิ่ม {ticker} เข้า Watchlist แล้ว"


async def db_remove_watchlist(user_id: int, ticker: str) -> tuple[bool, str]:
    ticker = ticker.upper()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM watchlist WHERE user_id=? AND ticker=?",
            (user_id, ticker)
        )
        await db.commit()
        if cursor.rowcount == 0:
            return False, f"❌ ไม่พบ {ticker} ใน Watchlist"
    return True, f"🗑 ลบ {ticker} ออกจาก Watchlist แล้ว"


async def db_clear_watchlist(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM watchlist WHERE user_id=?", (user_id,))
        await db.commit()


async def db_is_in_watchlist(user_id: int, ticker: str) -> bool:
    wl = await db_get_watchlist(user_id)
    return ticker.upper() in wl


# ── User Settings ─────────────────────────────────────────────────────────────

async def db_get_settings(user_id: int) -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM user_settings WHERE user_id=?", (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
    if row:
        return dict(row)
    return {
        "user_id": user_id,
        "language": "th",
        "risk_profile": "moderate",
        "timeframe": "1d",
        "digest_enabled": 0,
        "digest_hour": 9,
    }


async def db_update_setting(user_id: int, **kwargs):
    """Update one or more settings fields for a user."""
    fields = ", ".join(f"{k}=?" for k in kwargs)
    values = list(kwargs.values()) + [user_id]
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO user_settings (user_id) VALUES (?)", (user_id,)
        )
        await db.execute(
            f"UPDATE user_settings SET {fields}, updated_at=datetime('now') WHERE user_id=?",
            values
        )
        await db.commit()


async def db_get_digest_subscribers() -> list[dict]:
    """Return all users with digest_enabled=1."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT user_id, digest_hour FROM user_settings WHERE digest_enabled=1"
        ) as cursor:
            rows = await cursor.fetchall()
    return [dict(r) for r in rows]


# ── Portfolio ─────────────────────────────────────────────────────────────────

async def db_get_portfolio(user_id: int) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM portfolio WHERE user_id=? ORDER BY ticker",
            (user_id,)
        ) as cursor:
            rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def db_add_portfolio(user_id: int, ticker: str, shares: float, buy_price: float) -> tuple[bool, str]:
    ticker = ticker.upper()
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                """INSERT INTO portfolio (user_id, ticker, shares, buy_price)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(user_id, ticker) DO UPDATE SET
                       shares=excluded.shares, buy_price=excluded.buy_price,
                       added_at=datetime('now')""",
                (user_id, ticker, shares, buy_price)
            )
            await db.commit()
        return True, f"✅ บันทึก {ticker} {shares} หุ้น ที่ราคา ${buy_price:.2f}"
    except Exception as e:
        return False, f"❌ เกิดข้อผิดพลาด: {e}"


async def db_remove_portfolio(user_id: int, ticker: str) -> tuple[bool, str]:
    ticker = ticker.upper()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM portfolio WHERE user_id=? AND ticker=?",
            (user_id, ticker)
        )
        await db.commit()
        if cursor.rowcount == 0:
            return False, f"❌ ไม่พบ {ticker} ใน Portfolio"
    return True, f"🗑 ลบ {ticker} ออกจาก Portfolio แล้ว"


# ── Price Alerts ──────────────────────────────────────────────────────────────

async def db_add_alert(user_id: int, ticker: str, target_price: float, direction: str) -> tuple[bool, str]:
    ticker = ticker.upper()
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT COUNT(*) FROM price_alerts WHERE user_id=? AND triggered=0",
            (user_id,)
        ) as cursor:
            count = (await cursor.fetchone())[0]
        if count >= 10:
            return False, "⚠️ คุณมี Alert ที่รอดำเนินการ 10 รายการแล้ว (สูงสุด)"
        await db.execute(
            "INSERT INTO price_alerts (user_id, ticker, target_price, direction) VALUES (?, ?, ?, ?)",
            (user_id, ticker, target_price, direction)
        )
        await db.commit()
    dir_text = "ขึ้นถึง" if direction == "above" else "ลงถึง"
    return True, f"🔔 ตั้ง Alert {ticker} {dir_text} ${target_price:.2f} สำเร็จ"


async def db_get_alerts(user_id: int, active_only: bool = True) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        where = "WHERE user_id=? AND triggered=0" if active_only else "WHERE user_id=?"
        async with db.execute(
            f"SELECT * FROM price_alerts {where} ORDER BY created_at DESC",
            (user_id,)
        ) as cursor:
            rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def db_get_all_active_alerts() -> list[dict]:
    """Used by the scheduler to check all pending alerts."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM price_alerts WHERE triggered=0"
        ) as cursor:
            rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def db_trigger_alert(alert_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE price_alerts SET triggered=1 WHERE id=?", (alert_id,)
        )
        await db.commit()


async def db_delete_alert(alert_id: int, user_id: int) -> tuple[bool, str]:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM price_alerts WHERE id=? AND user_id=?",
            (alert_id, user_id)
        )
        await db.commit()
        if cursor.rowcount == 0:
            return False, "❌ ไม่พบ Alert นี้"
    return True, "✅ ลบ Alert สำเร็จ"
