from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.callbacks.cb import *


def news_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🌍 ข่าวสำคัญวันนี้",  callback_data=NEWS_TOP)],
        [InlineKeyboardButton(text="📉 Sector Movers",    callback_data=NEWS_SECTORS)],
        [InlineKeyboardButton(text="🔥 หุ้น Trending",    callback_data=NEWS_TRENDING)],
        [InlineKeyboardButton(text="🔙 กลับหน้าหลัก",     callback_data=MENU_MAIN)],
    ])


def back_to_news_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🔙 กลับเมนูข่าว", callback_data=MENU_NEWS)
    ]])
