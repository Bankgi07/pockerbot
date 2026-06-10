from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.callbacks.cb import *


def portfolio_menu_kb(positions: list[dict]) -> InlineKeyboardMarkup:
    rows = []

    if positions:
        for pos in positions:
            ticker = pos["ticker"]
            pnl_pct = pos.get("pnl_pct", 0)
            icon = "📈" if pnl_pct >= 0 else "📉"
            sign = "+" if pnl_pct >= 0 else ""
            rows.append([
                InlineKeyboardButton(
                    text=f"{icon} {ticker}  {sign}{pnl_pct:.1f}%",
                    callback_data=f"{PREFIX_PORT_VIEW}{ticker}"
                ),
                InlineKeyboardButton(
                    text="🗑",
                    callback_data=f"{PREFIX_PORT_RM}{ticker}"
                ),
            ])

    rows.append([
        InlineKeyboardButton(text="➕ เพิ่มหุ้น", callback_data="port_add_prompt"),
        InlineKeyboardButton(text="🔄 รีเฟรช",    callback_data="menu_portfolio"),
    ])
    rows.append([InlineKeyboardButton(text="🔙 กลับหน้าหลัก", callback_data=MENU_MAIN)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def portfolio_detail_kb(ticker: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📊 วิเคราะห์", callback_data=f"{PREFIX_ANALYZE}{ticker}"),
            InlineKeyboardButton(text="🗑 ลบออก",     callback_data=f"{PREFIX_PORT_RM}{ticker}"),
        ],
        [InlineKeyboardButton(text="🔙 กลับ Portfolio", callback_data=MENU_PORTFOLIO)],
    ])


def back_to_portfolio_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🔙 กลับ Portfolio", callback_data=MENU_PORTFOLIO)
    ]])
