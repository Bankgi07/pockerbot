"""
Price Alert handler — lets users set/delete price notifications.
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.callbacks.cb import *
from bot.keyboards.alerts_kb import alerts_menu_kb, alert_direction_kb, back_to_alerts_kb, alert_from_analysis_kb
from services.database import db_add_alert, db_get_alerts, db_delete_alert
from services.stock_data import fetch_stock_price
from utils.validators import is_valid_ticker, normalize_ticker
from utils.logger import logger

router = Router()


class AlertState(StatesGroup):
    waiting_for_ticker = State()
    waiting_for_price = State()


# ── Alerts Menu ───────────────────────────────────────────────────────────────

@router.callback_query(F.data == MENU_ALERTS)
async def cb_alerts_menu(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    alerts = await db_get_alerts(callback.from_user.id, active_only=True)
    count = len(alerts)

    text = (
        f"🔔 <b>Price Alerts ของคุณ</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{'มี ' + str(count) + ' Alert ที่รอดำเนินการ' if alerts else 'ยังไม่มี Alert ที่ตั้งไว้'}\n\n"
        f"{'กด ❌ เพื่อลบ Alert | กด ➕ เพื่อเพิ่มใหม่ 👇' if alerts else 'กด ➕ เพื่อตั้ง Alert แรกของคุณ 👇'}"
    )
    await callback.message.edit_text(text, reply_markup=alerts_menu_kb(alerts), parse_mode="HTML")


# ── Set Alert: from main prompt ───────────────────────────────────────────────

@router.callback_query(F.data == "alert_add_prompt")
async def cb_alert_add_prompt(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(AlertState.waiting_for_ticker)
    await callback.message.edit_text(
        "🔔 <b>ตั้ง Price Alert</b>\n\n"
        "พิมพ์ชื่อย่อหุ้นที่ต้องการตั้ง Alert:\n"
        "<code>AAPL</code> · <code>NVDA</code> · <code>TSLA</code>",
        parse_mode="HTML",
    )


# ── Set Alert: from analysis menu (has ticker pre-filled) ────────────────────

@router.callback_query(F.data.startswith("alert_set_"))
async def cb_alert_set_from_analysis(callback: CallbackQuery, state: FSMContext):
    ticker = callback.data.replace("alert_set_", "").upper()
    await callback.answer()

    stock = await fetch_stock_price(ticker)
    current = stock.current_price if stock else None
    price_hint = f"\nราคาปัจจุบัน: <b>${current:.2f}</b>" if current else ""

    await state.update_data(ticker=ticker)
    await state.set_state(AlertState.waiting_for_price)
    await callback.message.edit_text(
        f"🔔 <b>ตั้ง Alert — {ticker}</b>{price_hint}\n\n"
        f"พิมพ์ราคาเป้าหมาย (USD) เช่น <code>200.00</code>:",
        parse_mode="HTML",
    )


@router.message(AlertState.waiting_for_ticker)
async def handle_alert_ticker(message: Message, state: FSMContext):
    ticker = normalize_ticker(message.text or "")
    if not is_valid_ticker(ticker):
        await message.answer(f"❌ '{ticker}' ไม่ถูกต้อง ลองใหม่")
        return

    stock = await fetch_stock_price(ticker)
    current = stock.current_price if stock else None
    price_hint = f"\nราคาปัจจุบัน: <b>${current:.2f}</b>" if current else ""

    await state.update_data(ticker=ticker)
    await state.set_state(AlertState.waiting_for_price)
    await message.answer(
        f"🔔 <b>ตั้ง Alert — {ticker}</b>{price_hint}\n\n"
        f"พิมพ์ราคาเป้าหมาย (USD) เช่น <code>200.00</code>:",
        parse_mode="HTML",
    )


@router.message(AlertState.waiting_for_price)
async def handle_alert_price(message: Message, state: FSMContext):
    try:
        target = float(message.text.replace(",", "").replace("$", "").strip())
        if target <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ กรุณาใส่ราคาเป็นตัวเลข เช่น 200.00")
        return

    data = await state.get_data()
    ticker = data["ticker"]
    await state.clear()

    # Show direction selector (above/below)
    stock = await fetch_stock_price(ticker)
    current_hint = f" (ราคาปัจจุบัน: ${stock.current_price:.2f})" if stock else ""
    await message.answer(
        f"🔔 <b>{ticker}</b>{current_hint}\n"
        f"เป้าหมาย: <b>${target:.2f}</b>\n\n"
        f"เลือกประเภท Alert:",
        reply_markup=alert_direction_kb(ticker, target),
        parse_mode="HTML",
    )


# ── Direction confirmed ───────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("alert_confirm_"))
async def cb_alert_confirm(callback: CallbackQuery):
    # Format: alert_confirm_{above|below}_{TICKER}_{price}
    parts = callback.data.replace("alert_confirm_", "").split("_", 2)
    if len(parts) != 3:
        await callback.answer("❌ ข้อมูลไม่ถูกต้อง")
        return

    direction, ticker, price_str = parts
    try:
        target_price = float(price_str)
    except ValueError:
        await callback.answer("❌ ราคาไม่ถูกต้อง")
        return

    await callback.answer()
    success, msg = await db_add_alert(callback.from_user.id, ticker, target_price, direction)
    dir_text = "ขึ้นถึง" if direction == "above" else "ลงถึง"

    if success:
        await callback.message.edit_text(
            f"✅ <b>Alert ตั้งสำเร็จ!</b>\n\n"
            f"🔔 {ticker} {dir_text} <b>${target_price:.2f}</b>\n"
            f"<i>ระบบจะแจ้งเตือนคุณทันทีเมื่อถึงราคาเป้าหมาย</i>",
            reply_markup=back_to_alerts_kb(),
            parse_mode="HTML",
        )
    else:
        await callback.message.edit_text(
            msg, reply_markup=back_to_alerts_kb(), parse_mode="HTML"
        )


# ── Delete Alert ──────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith(PREFIX_ALERT_RM))
async def cb_alert_delete(callback: CallbackQuery):
    try:
        alert_id = int(callback.data.replace(PREFIX_ALERT_RM, ""))
    except ValueError:
        await callback.answer("❌ ID ไม่ถูกต้อง")
        return

    await callback.answer()
    success, msg = await db_delete_alert(alert_id, callback.from_user.id)

    alerts = await db_get_alerts(callback.from_user.id, active_only=True)
    count = len(alerts)
    text = (
        f"{'✅ ' + msg}\n\n"
        f"🔔 <b>Price Alerts</b> — {'มี ' + str(count) + ' Alert' if alerts else 'ไม่มี Alert แล้ว'}"
    )
    await callback.message.edit_text(text, reply_markup=alerts_menu_kb(alerts), parse_mode="HTML")


# ── No-op for alert label buttons ────────────────────────────────────────────

@router.callback_query(F.data.startswith("alert_noop_"))
async def cb_alert_noop(callback: CallbackQuery):
    await callback.answer("กด ❌ เพื่อลบ Alert นี้")
