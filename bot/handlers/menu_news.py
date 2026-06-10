from aiogram import Router, F
from aiogram.types import CallbackQuery

from bot.callbacks.cb import *
from bot.keyboards.news_kb import news_menu_kb, back_to_news_kb

router = Router()

TRENDING_TICKERS = ["NVDA", "AAPL", "TSLA", "META", "MSFT", "AMZN"]


@router.callback_query(F.data == MENU_NEWS)
async def cb_news_menu(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "📰 <b>ข่าวตลาดหุ้น</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "เลือกประเภทข่าวที่ต้องการ 👇",
        reply_markup=news_menu_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == MENU_TRENDING)
async def cb_trending(callback: CallbackQuery):
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    await callback.answer()

    rows = []
    for i in range(0, len(TRENDING_TICKERS), 2):
        row = [InlineKeyboardButton(text=f"🔥 {TRENDING_TICKERS[i]}", callback_data=f"{PREFIX_ANALYZE}{TRENDING_TICKERS[i]}")]
        if i + 1 < len(TRENDING_TICKERS):
            row.append(InlineKeyboardButton(text=f"🔥 {TRENDING_TICKERS[i+1]}", callback_data=f"{PREFIX_ANALYZE}{TRENDING_TICKERS[i+1]}"))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="🔙 กลับหน้าหลัก", callback_data=MENU_MAIN)])

    await callback.message.edit_text(
        "🔥 <b>หุ้น Trending</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "หุ้นที่ได้รับความสนใจสูงสุด 👇",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML",
    )


@router.callback_query(F.data == NEWS_TOP)
async def cb_news_top(callback: CallbackQuery):
    await callback.answer("📰 กำลังโหลดข่าว...")
    await callback.message.edit_text(
        "🌍 <b>ข่าวสำคัญวันนี้</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "⚠️ ฟีเจอร์นี้ต้องใช้ NewsAPI Key\n"
        "กรุณาเพิ่ม NEWSAPI_KEY ใน .env\n\n"
        "<i>จะแสดง: AI สรุปข่าวตลาดสำคัญ 5 อันดับของวัน</i>",
        reply_markup=back_to_news_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == NEWS_TRENDING)
async def cb_news_trending(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "🔥 <b>Trending Tickers</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "แตะที่หุ้นเพื่อวิเคราะห์ทันที 👇",
        reply_markup=back_to_news_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == MENU_SIGNALS)
async def cb_signals(callback: CallbackQuery):
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    await callback.answer()

    rows = []
    for i in range(0, len(TRENDING_TICKERS), 2):
        row = [InlineKeyboardButton(text=f"📈 {TRENDING_TICKERS[i]}", callback_data=f"{PREFIX_TA}{TRENDING_TICKERS[i]}")]
        if i + 1 < len(TRENDING_TICKERS):
            row.append(InlineKeyboardButton(text=f"📈 {TRENDING_TICKERS[i+1]}", callback_data=f"{PREFIX_TA}{TRENDING_TICKERS[i+1]}"))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="🔙 กลับหน้าหลัก", callback_data=MENU_MAIN)])

    await callback.message.edit_text(
        "📈 <b>Technical Signals</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "เลือกหุ้นที่ต้องการดู Indicator 👇",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML",
    )
