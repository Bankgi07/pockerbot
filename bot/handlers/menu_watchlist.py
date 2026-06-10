from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.callbacks.cb import *
from bot.keyboards.watchlist_kb import watchlist_menu_kb, wl_confirm_clear_kb
from services.watchlist_service import (
    get_watchlist, add_to_watchlist, remove_from_watchlist,
    clear_watchlist, is_in_watchlist
)
from utils.validators import is_valid_ticker, normalize_ticker

router = Router()


class WatchlistState(StatesGroup):
    waiting_for_ticker = State()


@router.callback_query(F.data == MENU_WATCHLIST)
async def cb_watchlist_menu(callback: CallbackQuery):
    await callback.answer()
    tickers = await get_watchlist(callback.from_user.id)
    count = len(tickers)
    text = (
        f"⭐ <b>Watchlist ของคุณ</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{'มี ' + str(count) + ' หุ้นในรายการ' if tickers else 'ยังไม่มีหุ้นในรายการ'}\n\n"
        f"{'แตะที่หุ้นเพื่อวิเคราะห์ได้เลย 👇' if tickers else 'เพิ่มหุ้นแรกของคุณได้เลย 👇'}"
    )
    await callback.message.edit_text(text, reply_markup=watchlist_menu_kb(tickers), parse_mode="HTML")


@router.callback_query(F.data == WL_ADD_PROMPT)
async def cb_wl_add_prompt(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(WatchlistState.waiting_for_ticker)
    await callback.message.edit_text(
        "⭐ <b>เพิ่มหุ้นใน Watchlist</b>\n\n"
        "พิมพ์ชื่อย่อหุ้นที่ต้องการเพิ่ม:\n"
        "<code>AAPL</code> · <code>NVDA</code> · <code>MSFT</code>",
        parse_mode="HTML",
    )


@router.message(WatchlistState.waiting_for_ticker)
async def handle_wl_ticker(message: Message, state: FSMContext):
    ticker = normalize_ticker(message.text or "")
    await state.clear()

    if not is_valid_ticker(ticker):
        await message.answer(f"❌ '{ticker}' ไม่ถูกต้อง ลองใหม่อีกครั้ง")
        return

    success, msg = await add_to_watchlist(message.from_user.id, ticker)
    tickers = await get_watchlist(message.from_user.id)
    await message.answer(
        f"{msg}\n\n⭐ <b>Watchlist ของคุณ ({len(tickers)} หุ้น)</b>",
        reply_markup=watchlist_menu_kb(tickers),
        parse_mode="HTML",
    )


@router.callback_query(F.data == WL_CLEAR)
async def cb_wl_clear_confirm(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "🗑 <b>ล้าง Watchlist ทั้งหมด?</b>\n\nคุณแน่ใจหรือไม่?",
        reply_markup=wl_confirm_clear_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "wl_clear_yes")
async def cb_wl_clear_yes(callback: CallbackQuery):
    await callback.answer()
    await clear_watchlist(callback.from_user.id)
    await callback.message.edit_text(
        "✅ ล้าง Watchlist เรียบร้อยแล้ว",
        reply_markup=watchlist_menu_kb([]),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith(PREFIX_WL_RM))
async def cb_wl_remove(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_WL_RM, "").upper()
    await callback.answer()
    success, msg = await remove_from_watchlist(callback.from_user.id, ticker)
    tickers = await get_watchlist(callback.from_user.id)
    await callback.message.edit_text(
        f"{msg}\n\n⭐ <b>Watchlist ({len(tickers)} หุ้น)</b>",
        reply_markup=watchlist_menu_kb(tickers),
        parse_mode="HTML",
    )
