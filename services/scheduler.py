"""
Background scheduler — handles:
  1. Price Alert checker (every 5 minutes)
  2. Daily Digest sender (daily at user's chosen hour)
"""
import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from aiogram import Bot

from services.database import db_get_all_active_alerts, db_trigger_alert, db_get_digest_subscribers
from services.stock_data import fetch_stock_price
from services.watchlist_service import get_watchlist
from services.ai_service import generate_quick_summary
from services.technical_analysis import fetch_technical_data
from services.news_service import fetch_news_headlines
from utils.logger import logger

_scheduler: AsyncIOScheduler | None = None
_bot: Bot | None = None


def setup_scheduler(bot: Bot):
    global _scheduler, _bot
    _bot = bot
    _scheduler = AsyncIOScheduler(timezone="Asia/Bangkok")

    # Check price alerts every 5 minutes
    _scheduler.add_job(
        _check_price_alerts,
        "interval",
        minutes=5,
        id="price_alert_checker",
        misfire_grace_time=60,
    )

    # Daily digest — run every hour, filter by user's chosen hour
    _scheduler.add_job(
        _send_daily_digests,
        CronTrigger(minute=0),          # fires at the top of every hour
        id="daily_digest_sender",
        misfire_grace_time=300,
    )

    _scheduler.start()
    logger.info("Scheduler started: price alert checker (5 min) + daily digest (hourly check)")


def stop_scheduler():
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped.")


# ── Price Alert Checker ───────────────────────────────────────────────────────

async def _check_price_alerts():
    if not _bot:
        return
    try:
        alerts = await db_get_all_active_alerts()
        if not alerts:
            return

        # Group alerts by ticker to minimise API calls
        ticker_map: dict[str, list[dict]] = {}
        for alert in alerts:
            ticker_map.setdefault(alert["ticker"], []).append(alert)

        for ticker, ticker_alerts in ticker_map.items():
            try:
                stock = await fetch_stock_price(ticker)
                if not stock:
                    continue
                current = stock.current_price

                for alert in ticker_alerts:
                    triggered = False
                    if alert["direction"] == "above" and current >= alert["target_price"]:
                        triggered = True
                    elif alert["direction"] == "below" and current <= alert["target_price"]:
                        triggered = True

                    if triggered:
                        await db_trigger_alert(alert["id"])
                        dir_text = "ขึ้นถึง" if alert["direction"] == "above" else "ลงถึง"
                        icon = "📈" if alert["direction"] == "above" else "📉"
                        try:
                            await _bot.send_message(
                                chat_id=alert["user_id"],
                                text=(
                                    f"{icon} <b>Price Alert — {ticker}</b>\n"
                                    f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                                    f"ราคา <b>{ticker}</b> {dir_text} <b>${alert['target_price']:.2f}</b> แล้ว!\n"
                                    f"ราคาปัจจุบัน: <b>${current:.2f}</b>\n\n"
                                    f"<i>⚠️ ไม่ใช่คำแนะนำการลงทุน</i>"
                                ),
                                parse_mode="HTML",
                            )
                            logger.info(
                                f"Alert triggered: user={alert['user_id']} {ticker} {dir_text} {alert['target_price']}"
                            )
                        except Exception as send_err:
                            logger.error(f"Failed to send alert message: {send_err}")
            except Exception as ticker_err:
                logger.error(f"Error checking alerts for {ticker}: {ticker_err}")

    except Exception as e:
        logger.error(f"Price alert checker error: {e}")


# ── Daily Digest ──────────────────────────────────────────────────────────────

async def _send_daily_digests():
    """Called every hour. Checks which users have digest_hour == current hour."""
    import datetime
    current_hour = datetime.datetime.now(tz=__import__('pytz').timezone('Asia/Bangkok')).hour

    if not _bot:
        return
    try:
        subscribers = await db_get_digest_subscribers()
        for sub in subscribers:
            if sub.get("digest_hour", 9) != current_hour:
                continue
            asyncio.create_task(_send_digest_to_user(sub["user_id"]))
    except Exception as e:
        logger.error(f"Daily digest scheduler error: {e}")


async def _send_digest_to_user(user_id: int):
    try:
        tickers = await get_watchlist(user_id)
        if not tickers:
            return

        lines = ["📅 <b>Daily Digest — สรุปตลาดเช้านี้</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━"]

        for ticker in tickers[:5]:  # max 5 tickers per digest
            try:
                stock = await fetch_stock_price(ticker)
                if not stock:
                    continue
                arrow = "▲" if stock.price_change >= 0 else "▼"
                sign = "+" if stock.price_change >= 0 else ""
                lines.append(
                    f"\n📊 <b>{ticker}</b> — ${stock.current_price:.2f} "
                    f"{arrow} {sign}{stock.price_change_pct:.2f}%"
                )
            except Exception:
                continue

        lines.append("\n━━━━━━━━━━━━━━━━━━━━━━━━━")
        lines.append("<i>⚠️ ข้อมูลเพื่อการศึกษาเท่านั้น ไม่ใช่คำแนะนำการลงทุน</i>")

        await _bot.send_message(
            chat_id=user_id,
            text="\n".join(lines),
            parse_mode="HTML",
        )
        logger.info(f"Daily digest sent to user {user_id} ({len(tickers)} tickers)")
    except Exception as e:
        logger.error(f"Failed to send digest to user {user_id}: {e}")
