from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.callbacks.cb import *


def analysis_menu_kb(ticker: str) -> InlineKeyboardMarkup:
    t = ticker.upper()
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🧠 AI สรุป",          callback_data=f"{PREFIX_SUMMARY}{t}"),
            InlineKeyboardButton(text="📈 Technical",         callback_data=f"{PREFIX_TA}{t}"),
        ],
        [
            InlineKeyboardButton(text="📰 ข่าวล่าสุด",        callback_data=f"{PREFIX_NEWS}{t}"),
            InlineKeyboardButton(text="⚠️ ความเสี่ยง",        callback_data=f"{PREFIX_RISK}{t}"),
        ],
        [
            InlineKeyboardButton(text="🔔 ตั้ง Alert",        callback_data=f"alert_set_{t}"),
            InlineKeyboardButton(text="⭐ เพิ่ม Watchlist",   callback_data=f"{PREFIX_WL_ADD}{t}"),
        ],
        [
            InlineKeyboardButton(text="🔙 กลับหน้าหลัก",      callback_data=MENU_MAIN),
        ],
    ])


def technical_menu_kb(ticker: str) -> InlineKeyboardMarkup:
    t = ticker.upper()
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📊 RSI",               callback_data=f"{PREFIX_TA_RSI}{t}"),
            InlineKeyboardButton(text="⚡ MACD",              callback_data=f"{PREFIX_TA_MACD}{t}"),
        ],
        [
            InlineKeyboardButton(text="📏 EMA",               callback_data=f"{PREFIX_TA_EMA}{t}"),
            InlineKeyboardButton(text="📦 Volume",            callback_data=f"{PREFIX_TA_VOL}{t}"),
        ],
        [
            InlineKeyboardButton(text="🛡 แนวรับ/แนวต้าน",    callback_data=f"{PREFIX_TA_SR}{t}"),
            InlineKeyboardButton(text="📈 แนวโน้ม",           callback_data=f"{PREFIX_TA_TREND}{t}"),
        ],
        [
            InlineKeyboardButton(text="🔙 กลับ",              callback_data=f"{PREFIX_ANALYZE}{t}"),
        ],
    ])


def back_to_analysis_kb(ticker: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🔙 กลับ", callback_data=f"{PREFIX_ANALYZE}{ticker.upper()}")
    ]])


def back_to_technical_kb(ticker: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🔙 กลับ Technical", callback_data=f"{PREFIX_TA}{ticker.upper()}")
    ]])
