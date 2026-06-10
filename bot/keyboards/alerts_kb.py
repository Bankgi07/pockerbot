from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.callbacks.cb import *


def alerts_menu_kb(alerts: list[dict]) -> InlineKeyboardMarkup:
    rows = []

    for alert in alerts:
        ticker = alert["ticker"]
        target = alert["target_price"]
        direction = alert["direction"]
        alert_id = alert["id"]
        dir_icon = "📈" if direction == "above" else "📉"
        dir_text = "≥" if direction == "above" else "≤"
        rows.append([
            InlineKeyboardButton(
                text=f"{dir_icon} {ticker}  {dir_text}${target:.2f}",
                callback_data=f"alert_noop_{alert_id}"  # no-op, just label
            ),
            InlineKeyboardButton(
                text="❌",
                callback_data=f"{PREFIX_ALERT_RM}{alert_id}"
            ),
        ])

    rows.append([
        InlineKeyboardButton(text="➕ ตั้ง Alert ใหม่", callback_data="alert_add_prompt"),
    ])
    rows.append([InlineKeyboardButton(text="🔙 กลับหน้าหลัก", callback_data=MENU_MAIN)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def alert_direction_kb(ticker: str, target_price: float) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="📈 แจ้งเมื่อขึ้นถึง (Above)",
                callback_data=f"alert_confirm_above_{ticker}_{target_price}"
            ),
        ],
        [
            InlineKeyboardButton(
                text="📉 แจ้งเมื่อลงถึง (Below)",
                callback_data=f"alert_confirm_below_{ticker}_{target_price}"
            ),
        ],
        [InlineKeyboardButton(text="❌ ยกเลิก", callback_data=MENU_ALERTS)],
    ])


def back_to_alerts_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🔙 กลับ Alerts", callback_data=MENU_ALERTS)
    ]])


def alert_from_analysis_kb(ticker: str) -> InlineKeyboardMarkup:
    """Quick 'Set Alert' button shown in the analysis menu."""
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🔔 ตั้ง Alert", callback_data=f"alert_set_{ticker}"),
        InlineKeyboardButton(text="🔙 กลับ", callback_data=f"{PREFIX_ANALYZE}{ticker}"),
    ]])
