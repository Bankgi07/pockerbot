"""
Portfolio handler — manages user stock holdings with real-time P&L.
"""
import asyncio
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.callbacks.cb import *
from bot.keyboards.portfolio_kb import portfolio_menu_kb, portfolio_detail_kb, back_to_portfolio_kb
from bot.keyboards.main_kb import main_menu_kb
from services.portfolio_service import get_portfolio, add_position, remove_position, calculate_portfolio_pnl
from services.stock_data import fetch_stock_price
from utils.validators import is_valid_ticker, normalize_ticker
from utils.logger import logger

router = Router()


class PortfolioState(StatesGroup):
    waiting_for_ticker = State()
    waiting_for_shares = State()
    waiting_for_price = State()


# ── Portfolio Menu ────────────────────────────────────────────────────────────

@router.callback_query(F.data == MENU_PORTFOLIO)
async def cb_portfolio_menu(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    await callback.message.edit_text(
        "⏳ <b>Portfolio</b>\n\nกำลังคำนวณ P&amp;L...",
        parse_mode="HTML",
    )
    await _show_portfolio(callback.message, callback.from_user.id, edit=True)


async def _show_portfolio(message, user_id: int, edit: bool = False):
    try:
        data = await calculate_portfolio_pnl(user_id)
        positions = data["positions"]

        if not positions:
            text = (
                "💼 <b>Portfolio ของคุณ</b>\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "ยังไม่มีหุ้นในพอร์ต\n\n"
                "กด <b>➕ เพิ่มหุ้น</b> เพื่อบันทึกพอร์ตของคุณ"
            )
        else:
            total_pnl = data["total_pnl"]
            total_pnl_pct = data["total_pnl_pct"]
            total_value = data["total_value"]
            pnl_icon = "📈" if total_pnl >= 0 else "📉"
            pnl_sign = "+" if total_pnl >= 0 else ""

            text = (
                f"💼 <b>Portfolio ของคุณ</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"มูลค่ารวม: <b>${total_value:,.2f}</b>\n"
                f"P&amp;L รวม: {pnl_icon} <b>{pnl_sign}${total_pnl:,.2f} ({pnl_sign}{total_pnl_pct:.2f}%)</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"แตะหุ้นเพื่อดูรายละเอียด 👇"
            )

        kb = portfolio_menu_kb(positions)
        if edit:
            await message.edit_text(text, reply_markup=kb, parse_mode="HTML")
        else:
            await message.answer(text, reply_markup=kb, parse_mode="HTML")
    except Exception as e:
        logger.error(f"Portfolio display error: {e}")
        err_text = f"❌ เกิดข้อผิดพลาด: {e}"
        if edit:
            await message.edit_text(err_text, reply_markup=back_to_portfolio_kb(), parse_mode="HTML")
        else:
            await message.answer(err_text)


# ── View Single Position ──────────────────────────────────────────────────────

@router.callback_query(F.data.startswith(PREFIX_PORT_VIEW))
async def cb_port_view(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_PORT_VIEW, "").upper()
    await callback.answer()

    await callback.message.edit_text(
        f"📊 <b>{ticker}</b> — กำลังโหลด...", parse_mode="HTML"
    )

    try:
        data = await calculate_portfolio_pnl(callback.from_user.id)
        pos = next((p for p in data["positions"] if p["ticker"] == ticker), None)

        if not pos:
            await callback.message.edit_text(
                f"❌ ไม่พบ {ticker} ใน Portfolio",
                reply_markup=back_to_portfolio_kb(), parse_mode="HTML"
            )
            return

        pnl_icon = "📈" if pos["pnl"] >= 0 else "📉"
        pnl_sign = "+" if pos["pnl"] >= 0 else ""

        text = (
            f"💼 <b>{ticker}</b> — รายละเอียดพอร์ต\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"จำนวนหุ้น:    <b>{pos['shares']:,.4f}</b> หุ้น\n"
            f"ราคาทุน:      <b>${pos['buy_price']:.2f}</b>\n"
            f"ราคาปัจจุบัน: <b>${pos['current_price']:.2f}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"ต้นทุนรวม: <b>${pos['cost']:,.2f}</b>\n"
            f"มูลค่าปัจจุบัน: <b>${pos['value']:,.2f}</b>\n"
            f"P&amp;L: {pnl_icon} <b>{pnl_sign}${pos['pnl']:,.2f} ({pnl_sign}{pos['pnl_pct']:.2f}%)</b>"
        )
        await callback.message.edit_text(text, reply_markup=portfolio_detail_kb(ticker), parse_mode="HTML")
    except Exception as e:
        logger.error(f"Port view error {ticker}: {e}")
        await callback.message.edit_text(f"❌ {e}", reply_markup=back_to_portfolio_kb(), parse_mode="HTML")


# ── Add Position: FSM ─────────────────────────────────────────────────────────

@router.callback_query(F.data == "port_add_prompt")
async def cb_port_add_prompt(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(PortfolioState.waiting_for_ticker)
    await callback.message.edit_text(
        "💼 <b>เพิ่มหุ้นใน Portfolio</b>\n\n"
        "พิมพ์ชื่อย่อหุ้นที่ต้องการ:\n"
        "<code>AAPL</code> · <code>NVDA</code> · <code>TSLA</code>",
        parse_mode="HTML",
    )


@router.message(PortfolioState.waiting_for_ticker)
async def handle_port_ticker(message: Message, state: FSMContext):
    ticker = normalize_ticker(message.text or "")
    if not is_valid_ticker(ticker):
        await message.answer(f"❌ '{ticker}' ไม่ถูกต้อง ลองใหม่")
        return

    stock = await fetch_stock_price(ticker)
    if not stock:
        await message.answer(f"❌ ไม่พบหุ้น {ticker} ลองใหม่")
        return

    await state.update_data(ticker=ticker, current_price=stock.current_price)
    await state.set_state(PortfolioState.waiting_for_shares)
    await message.answer(
        f"📊 <b>{ticker}</b> — ${stock.current_price:.2f}\n\n"
        f"พิมพ์จำนวนหุ้นที่ถืออยู่ (เช่น <code>10</code> หรือ <code>0.5</code>):",
        parse_mode="HTML",
    )


@router.message(PortfolioState.waiting_for_shares)
async def handle_port_shares(message: Message, state: FSMContext):
    try:
        shares = float(message.text.replace(",", "").strip())
        if shares <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ กรุณาใส่จำนวนหุ้นที่ถูกต้อง เช่น 10 หรือ 0.5")
        return

    data = await state.get_data()
    await state.update_data(shares=shares)
    await state.set_state(PortfolioState.waiting_for_price)
    await message.answer(
        f"พิมพ์ <b>ราคาทุน (USD)</b> ที่คุณซื้อ {data['ticker']} มา:\n"
        f"(เช่น <code>{data['current_price']:.2f}</code>)",
        parse_mode="HTML",
    )


@router.message(PortfolioState.waiting_for_price)
async def handle_port_price(message: Message, state: FSMContext):
    try:
        buy_price = float(message.text.replace(",", "").replace("$", "").strip())
        if buy_price <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ กรุณาใส่ราคาเป็นตัวเลข เช่น 150.00")
        return

    data = await state.get_data()
    await state.clear()

    success, msg = await add_position(message.from_user.id, data["ticker"], data["shares"], buy_price)
    if success:
        await message.answer(
            f"{msg}\n\n"
            f"💼 <b>{data['ticker']}</b>: {data['shares']} หุ้น @ ${buy_price:.2f}",
            parse_mode="HTML",
        )
        # Show updated portfolio
        await _show_portfolio(message, message.from_user.id, edit=False)
    else:
        await message.answer(msg)


# ── Remove Position ───────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith(PREFIX_PORT_RM))
async def cb_port_remove(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_PORT_RM, "").upper()
    await callback.answer()

    success, msg = await remove_position(callback.from_user.id, ticker)
    if success:
        await callback.message.edit_text(
            f"{msg}\n\n<i>กำลังโหลด Portfolio ...</i>",
            parse_mode="HTML",
        )
        await _show_portfolio(callback.message, callback.from_user.id, edit=True)
    else:
        await callback.message.edit_text(msg, reply_markup=back_to_portfolio_kb(), parse_mode="HTML")
