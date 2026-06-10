from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.callbacks.cb import *


def watchlist_menu_kb(tickers: list[str]) -> InlineKeyboardMarkup:
    rows = []

    if not tickers:
        rows.append([InlineKeyboardButton(
            text="➕ เพิ่มหุ้นแรกของคุณ",
            callback_data=WL_ADD_PROMPT
        )])
    else:
        for i in range(0, len(tickers), 2):
            row = [InlineKeyboardButton(
                text=f"📊 {tickers[i]}",
                callback_data=f"{PREFIX_ANALYZE}{tickers[i]}"
            )]
            if i + 1 < len(tickers):
                row.append(InlineKeyboardButton(
                    text=f"📊 {tickers[i+1]}",
                    callback_data=f"{PREFIX_ANALYZE}{tickers[i+1]}"
                ))
            rows.append(row)

        rows.append([
            InlineKeyboardButton(text="➕ เพิ่มหุ้น",   callback_data=WL_ADD_PROMPT),
            InlineKeyboardButton(text="🗑 ล้างทั้งหมด", callback_data=WL_CLEAR),
        ])

    rows.append([InlineKeyboardButton(text="🔙 กลับหน้าหลัก", callback_data=MENU_MAIN)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def wl_confirm_clear_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ ยืนยัน ลบทั้งหมด", callback_data="wl_clear_yes"),
            InlineKeyboardButton(text="❌ ยกเลิก",            callback_data=MENU_WATCHLIST),
        ]
    ])


def wl_remove_kb(ticker: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=f"🗑 ลบ {ticker} ออก Watchlist",
            callback_data=f"{PREFIX_WL_RM}{ticker}"
        )],
        [InlineKeyboardButton(text="🔙 กลับ", callback_data=f"{PREFIX_ANALYZE}{ticker}")],
    ])
