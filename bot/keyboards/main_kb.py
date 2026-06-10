from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.callbacks.cb import *


def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📊 วิเคราะห์หุ้น",    callback_data=MENU_ANALYZE),
            InlineKeyboardButton(text="🔥 หุ้น Trending",     callback_data=MENU_TRENDING),
        ],
        [
            InlineKeyboardButton(text="📰 ข่าวตลาด",          callback_data=MENU_NEWS),
            InlineKeyboardButton(text="📈 Technical Signals",  callback_data=MENU_SIGNALS),
        ],
        [
            InlineKeyboardButton(text="⭐ Watchlist",          callback_data=MENU_WATCHLIST),
            InlineKeyboardButton(text="💼 Portfolio",          callback_data=MENU_PORTFOLIO),
        ],
        [
            InlineKeyboardButton(text="🔔 Price Alerts",       callback_data=MENU_ALERTS),
            InlineKeyboardButton(text="⚙️ ตั้งค่า",            callback_data=MENU_SETTINGS),
        ],
    ])


def back_to_main_btn() -> InlineKeyboardButton:
    return InlineKeyboardButton(text="🔙 กลับหน้าหลัก", callback_data=MENU_MAIN)


MAIN_MENU_TEXT = (
    "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "📈 <b>MarketAI</b> — ระบบวิเคราะห์หุ้น\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "เลือกเมนูที่ต้องการได้เลย 👇"
)
