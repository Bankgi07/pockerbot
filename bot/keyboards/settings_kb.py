from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.callbacks.cb import *


def settings_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🌐 ภาษา",           callback_data=SETTINGS_LANG)],
        [InlineKeyboardButton(text="⚠️ ระดับความเสี่ยง", callback_data=SETTINGS_RISK)],
        [InlineKeyboardButton(text="🕒 ช่วงเวลา",        callback_data=SETTINGS_TIME)],
        [InlineKeyboardButton(text="📅 Daily Digest",    callback_data=SETTINGS_DIGEST)],
        [InlineKeyboardButton(text="🔙 กลับหน้าหลัก",    callback_data=MENU_MAIN)],
    ])


def language_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🇹🇭 ภาษาไทย",   callback_data="set_lang_th"),
            InlineKeyboardButton(text="🇺🇸 English",    callback_data="set_lang_en"),
        ],
        [InlineKeyboardButton(text="🔙 กลับ", callback_data=MENU_SETTINGS)],
    ])


def risk_profile_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🟢 Conservative",  callback_data="set_risk_low")],
        [InlineKeyboardButton(text="🟡 Moderate",      callback_data="set_risk_mid")],
        [InlineKeyboardButton(text="🔴 Aggressive",    callback_data="set_risk_high")],
        [InlineKeyboardButton(text="🔙 กลับ",           callback_data=MENU_SETTINGS)],
    ])


def digest_toggle_kb(currently_enabled: bool) -> InlineKeyboardMarkup:
    if currently_enabled:
        toggle_btn = InlineKeyboardButton(text="🔕 ปิด Daily Digest", callback_data="digest_off")
    else:
        toggle_btn = InlineKeyboardButton(text="🔔 เปิด Daily Digest (09:00 น.)", callback_data="digest_on")
    return InlineKeyboardMarkup(inline_keyboard=[
        [toggle_btn],
        [InlineKeyboardButton(text="🔙 กลับ", callback_data=MENU_SETTINGS)],
    ])
