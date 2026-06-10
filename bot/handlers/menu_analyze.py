import asyncio
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.callbacks.cb import *
from bot.keyboards.analysis_kb import analysis_menu_kb, technical_menu_kb, back_to_analysis_kb, back_to_technical_kb
from bot.keyboards.main_kb import main_menu_kb, MAIN_MENU_TEXT
from bot.keyboards.watchlist_kb import wl_remove_kb
from services.stock_data import fetch_stock_price
from services.technical_analysis import fetch_technical_data
from services.news_service import fetch_news_headlines
from services.ai_service import generate_quick_summary, summarize_news, detect_risk_level
from services.watchlist_service import add_to_watchlist, is_in_watchlist, get_watchlist
from bot.formatters.report_formatter import fmt_price_report, fmt_technical_block
from utils.validators import is_valid_ticker, normalize_ticker
from utils.rate_limiter import is_rate_limited
from utils.logger import logger

router = Router()


class AnalyzeState(StatesGroup):
    waiting_for_ticker = State()


# ── Menu: Analyze Prompt ─────────────────────────────────────────────────────

@router.callback_query(F.data == MENU_ANALYZE)
async def cb_menu_analyze(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(AnalyzeState.waiting_for_ticker)
    await callback.message.edit_text(
        "📊 <b>วิเคราะห์หุ้น</b>\n\n"
        "พิมพ์ชื่อย่อหุ้น (Ticker) ที่ต้องการ:\n"
        "<code>AAPL</code> · <code>NVDA</code> · <code>TSLA</code> · <code>META</code>",
        parse_mode="HTML",
    )


@router.message(AnalyzeState.waiting_for_ticker)
async def handle_ticker_input(message: Message, state: FSMContext):
    ticker = normalize_ticker(message.text or "")
    await state.clear()

    if not is_valid_ticker(ticker):
        await message.answer(
            f"❌ <b>'{ticker}'</b> ไม่ใช่ชื่อหุ้นที่ถูกต้อง\n"
            "ลองใหม่อีกครั้ง หรือพิมพ์ /menu เพื่อกลับเมนูหลัก",
            parse_mode="HTML",
        )
        return

    if is_rate_limited(message.from_user.id):
        await message.answer("⏳ คุณส่งคำขอเยอะเกินไป กรุณารอสักครู่")
        return

    status = await message.answer(f"🔍 กำลังดึงข้อมูล <b>{ticker}</b>...", parse_mode="HTML")
    stock = await fetch_stock_price(ticker)
    await status.delete()

    if not stock:
        await message.answer(
            f"❌ ไม่พบข้อมูลหุ้น <b>{ticker}</b>\n"
            "กรุณาตรวจสอบชื่อย่อหุ้นแล้วลองใหม่",
            parse_mode="HTML",
        )
        return

    arrow = "▲" if stock.price_change >= 0 else "▼"
    sign = "+" if stock.price_change >= 0 else ""
    text = (
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 <b>{stock.ticker}</b> — {stock.company_name}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💵 <b>${stock.current_price:.2f}</b>  {arrow} {sign}{stock.price_change_pct:.2f}%\n"
        f"🏢 {stock.sector or 'N/A'} | {stock.exchange}\n\n"
        f"เลือกการวิเคราะห์ที่ต้องการ 👇"
    )
    await message.answer(text, reply_markup=analysis_menu_kb(ticker), parse_mode="HTML")
    logger.info(f"User {message.from_user.id} opened analysis menu for {ticker}")


# ── Analysis Menu (from callback) ─────────────────────────────────────────────

@router.callback_query(F.data.startswith(PREFIX_ANALYZE))
async def cb_analysis_menu(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_ANALYZE, "").upper()
    await callback.answer()

    status_msg = await callback.message.edit_text(
        f"🔍 กำลังดึงข้อมูล <b>{ticker}</b>...", parse_mode="HTML"
    )
    stock = await fetch_stock_price(ticker)

    if not stock:
        await callback.message.edit_text(
            f"❌ ไม่พบข้อมูลหุ้น <b>{ticker}</b>",
            reply_markup=main_menu_kb(), parse_mode="HTML"
        )
        return

    arrow = "▲" if stock.price_change >= 0 else "▼"
    sign = "+" if stock.price_change >= 0 else ""
    text = (
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 <b>{stock.ticker}</b> — {stock.company_name}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💵 <b>${stock.current_price:.2f}</b>  {arrow} {sign}{stock.price_change_pct:.2f}%\n"
        f"🏢 {stock.sector or 'N/A'} | {stock.exchange}\n\n"
        f"เลือกการวิเคราะห์ที่ต้องการ 👇"
    )
    await callback.message.edit_text(text, reply_markup=analysis_menu_kb(ticker), parse_mode="HTML")


# ── AI Summary ────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith(PREFIX_SUMMARY))
async def cb_summary(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_SUMMARY, "").upper()
    await callback.answer("🧠 กำลังสร้าง AI สรุป...")

    await callback.message.edit_text(
        f"🧠 <b>AI สรุป — {ticker}</b>\n\n⏳ กำลังวิเคราะห์ กรุณารอสักครู่...",
        parse_mode="HTML",
    )

    stock, technical, headlines = await asyncio.gather(
        fetch_stock_price(ticker),
        fetch_technical_data(ticker),
        fetch_news_headlines(ticker, ticker),
    )

    if not stock:
        await callback.message.edit_text(
            f"❌ ไม่พบข้อมูล {ticker}", reply_markup=back_to_analysis_kb(ticker), parse_mode="HTML"
        )
        return

    summary = await generate_quick_summary(stock, technical, headlines or [])

    await callback.message.edit_text(
        f"🧠 <b>AI สรุป — {ticker}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{summary}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ <i>ไม่ใช่คำแนะนำการลงทุน</i>",
        reply_markup=back_to_analysis_kb(ticker),
        parse_mode="HTML",
    )


# ── Technical Menu ────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith(PREFIX_TA) & 
                       ~F.data.startswith(PREFIX_TA_RSI) &
                       ~F.data.startswith(PREFIX_TA_MACD) &
                       ~F.data.startswith(PREFIX_TA_EMA) &
                       ~F.data.startswith(PREFIX_TA_VOL) &
                       ~F.data.startswith(PREFIX_TA_SR) &
                       ~F.data.startswith(PREFIX_TA_TREND))
async def cb_technical_menu(callback: CallbackQuery):
    raw = callback.data.replace(PREFIX_TA, "")

    ticker = raw.upper()
    await callback.answer()

    try:
        await callback.message.edit_text(
            f"📈 <b>Technical Analysis — {ticker}</b>\n\n"
            f"เลือก Indicator ที่ต้องการดู 👇",
            reply_markup=technical_menu_kb(ticker),
            parse_mode="HTML",
        )
    except Exception as e:
        logger.error(f"Error in cb_technical_menu for {ticker}: {e}")
        await callback.message.edit_text(
            f"❌ เกิดข้อผิดพลาด: {str(e)}\n\nกลับไปลองใหม่",
            reply_markup=back_to_analysis_kb(ticker),
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith(PREFIX_TA_RSI))
async def cb_ta_rsi(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_TA_RSI, "").upper()
    await callback.answer()
    
    try:
        await callback.message.edit_text(f"📊 <b>RSI — {ticker}</b>\n\n⏳ กำลังคำนวณ...", parse_mode="HTML")

        technical = await fetch_technical_data(ticker)
        if not technical or technical.rsi is None:
            await callback.message.edit_text("❌ ไม่สามารถคำนวณ RSI ได้", reply_markup=back_to_technical_kb(ticker), parse_mode="HTML")
            return

        rsi = technical.rsi
        if rsi > 70:
            status = "🔴 Overbought — อาจมีแรงขายกดดัน"
        elif rsi < 30:
            status = "🟢 Oversold — อาจมีโอกาสเด้งกลับ"
        else:
            status = "🟡 Neutral — โมเมนตัมปกติ"

        bar_filled = int(rsi / 10)
        bar = "█" * bar_filled + "░" * (10 - bar_filled)

        await callback.message.edit_text(
            f"📊 <b>RSI(14) — {ticker}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"ค่า RSI: <b>{rsi:.1f}</b>\n"
            f"[{bar}]\n"
            f"สถานะ: {status}\n\n"
            f"<i>RSI &gt; 70 = Overbought | RSI &lt; 30 = Oversold</i>",
            reply_markup=back_to_technical_kb(ticker),
            parse_mode="HTML",
        )
    except Exception as e:
        logger.error(f"Error in cb_ta_rsi for {ticker}: {e}")
        await callback.message.edit_text(
            f"❌ เกิดข้อผิดพลาด: {str(e)}",
            reply_markup=back_to_technical_kb(ticker),
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith(PREFIX_TA_MACD))
async def cb_ta_macd(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_TA_MACD, "").upper()
    await callback.answer()
    
    try:
        await callback.message.edit_text(f"⚡ <b>MACD — {ticker}</b>\n\n⏳ กำลังคำนวณ...", parse_mode="HTML")

        technical = await fetch_technical_data(ticker)
        if not technical or technical.macd is None:
            await callback.message.edit_text("❌ ไม่สามารถคำนวณ MACD ได้", reply_markup=back_to_technical_kb(ticker), parse_mode="HTML")
            return

        cross = "▲ Bullish Cross" if technical.macd > technical.macd_signal else "▼ Bearish Cross"
        hist_icon = "🟢" if technical.macd_histogram > 0 else "🔴"

        await callback.message.edit_text(
            f"⚡ <b>MACD — {ticker}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"MACD Line: <b>{technical.macd:.3f}</b>\n"
            f"Signal Line: <b>{technical.macd_signal:.3f}</b>\n"
            f"Histogram: {hist_icon} <b>{technical.macd_histogram:.3f}</b>\n\n"
            f"สัญญาณ: <b>{cross}</b>",
            reply_markup=back_to_technical_kb(ticker),
            parse_mode="HTML",
        )
    except Exception as e:
        logger.error(f"Error in cb_ta_macd for {ticker}: {e}")
        await callback.message.edit_text(
            f"❌ เกิดข้อผิดพลาด: {str(e)}",
            reply_markup=back_to_technical_kb(ticker),
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith(PREFIX_TA_EMA))
async def cb_ta_ema(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_TA_EMA, "").upper()
    await callback.answer()
    
    try:
        await callback.message.edit_text(f"📏 <b>EMA — {ticker}</b>\n\n⏳ กำลังคำนวณ...", parse_mode="HTML")

        stock, technical = await asyncio.gather(fetch_stock_price(ticker), fetch_technical_data(ticker))
        if not technical or not stock:
            await callback.message.edit_text("❌ ไม่มีข้อมูล EMA", reply_markup=back_to_technical_kb(ticker), parse_mode="HTML")
            return

        price = stock.current_price

        def ema_line(label, val):
            if val is None:
                return f"{label}: N/A"
            icon = "▲" if price > val else "▼"
            return f"{label}: <b>${val:.2f}</b> {icon}"

        await callback.message.edit_text(
            f"📏 <b>EMA — {ticker}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"ราคาปัจจุบัน: <b>${price:.2f}</b>\n\n"
            f"{ema_line('EMA 20 (สั้น)', technical.ema_20)}\n"
            f"{ema_line('EMA 50 (กลาง)', technical.ema_50)}\n"
            f"{ema_line('EMA 200 (ยาว)', technical.ema_200)}\n\n"
            f"<i>▲ ราคาอยู่เหนือ EMA | ▼ ราคาอยู่ใต้ EMA</i>",
            reply_markup=back_to_technical_kb(ticker),
            parse_mode="HTML",
        )
    except Exception as e:
        logger.error(f"Error in cb_ta_ema for {ticker}: {e}")
        await callback.message.edit_text(
            f"❌ เกิดข้อผิดพลาด: {str(e)}",
            reply_markup=back_to_technical_kb(ticker),
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith(PREFIX_TA_VOL))
async def cb_ta_volume(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_TA_VOL, "").upper()
    await callback.answer()
    
    try:
        await callback.message.edit_text(f"📦 <b>Volume — {ticker}</b>\n\n⏳ กำลังคำนวณ...", parse_mode="HTML")

        stock, technical = await asyncio.gather(fetch_stock_price(ticker), fetch_technical_data(ticker))
        if not stock:
            await callback.message.edit_text("❌ ไม่มีข้อมูล", reply_markup=back_to_technical_kb(ticker), parse_mode="HTML")
            return

        current_vol = stock.volume
        avg_vol = stock.avg_volume
        vol_ratio = current_vol / avg_vol if avg_vol > 0 else 1.0

        if vol_ratio >= 1.5:
            vol_status = "🔥 High — ปริมาณซื้อขายสูงกว่าปกติ อาจมีโอกาสการเคลื่อนไหวราคา"
        elif vol_ratio >= 1.0:
            vol_status = "🟡 Normal — ปริมาณปกติ"
        else:
            vol_status = "💤 Low — ปริมาณต่ำกว่าปกติ"

        bar_filled = min(int((vol_ratio / 3) * 10), 10)
        bar = "█" * bar_filled + "░" * (10 - bar_filled)

        await callback.message.edit_text(
            f"📦 <b>Volume — {ticker}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"ปริมาณปัจจุบัน: <b>{current_vol:,}</b>\n"
            f"ปริมาณเฉลี่ย: <b>{avg_vol:,}</b>\n"
            f"อัตราส่วน: <b>{vol_ratio:.2f}x</b>\n"
            f"[{bar}]\n\n"
            f"สถานะ: {vol_status}",
            reply_markup=back_to_technical_kb(ticker),
            parse_mode="HTML",
        )
    except Exception as e:
        logger.error(f"Error in cb_ta_volume for {ticker}: {e}")
        await callback.message.edit_text(
            f"❌ เกิดข้อผิดพลาด: {str(e)}",
            reply_markup=back_to_technical_kb(ticker),
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith(PREFIX_TA_SR))
async def cb_ta_sr(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_TA_SR, "").upper()
    await callback.answer()
    
    try:
        await callback.message.edit_text(f"🛡 <b>แนวรับ/แนวต้าน — {ticker}</b>\n\n⏳ กำลังคำนวณ...", parse_mode="HTML")

        technical = await fetch_technical_data(ticker)
        if not technical:
            await callback.message.edit_text("❌ ไม่มีข้อมูล", reply_markup=back_to_technical_kb(ticker), parse_mode="HTML")
            return

        sup = "\n".join(f"  🛡 ${v:.2f}" for v in technical.support_levels) or "  ไม่พบ"
        res = "\n".join(f"  🔺 ${v:.2f}" for v in technical.resistance_levels) or "  ไม่พบ"

        await callback.message.edit_text(
            f"🛡 <b>แนวรับ/แนวต้าน — {ticker}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"<b>แนวต้าน (Resistance):</b>\n{res}\n\n"
            f"<b>แนวรับ (Support):</b>\n{sup}",
            reply_markup=back_to_technical_kb(ticker),
            parse_mode="HTML",
        )
    except Exception as e:
        logger.error(f"Error in cb_ta_sr for {ticker}: {e}")
        await callback.message.edit_text(
            f"❌ เกิดข้อผิดพลาด: {str(e)}",
            reply_markup=back_to_technical_kb(ticker),
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith(PREFIX_TA_TREND))
async def cb_ta_trend(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_TA_TREND, "").upper()
    await callback.answer()
    
    try:
        await callback.message.edit_text(f"📈 <b>แนวโน้ม — {ticker}</b>\n\n⏳ กำลังคำนวณ...", parse_mode="HTML")

        technical = await fetch_technical_data(ticker)
        if not technical:
            await callback.message.edit_text("❌ ไม่มีข้อมูล", reply_markup=back_to_technical_kb(ticker), parse_mode="HTML")
            return

        trend_icon = {"Uptrend": "📈", "Downtrend": "📉", "Sideways": "➡️"}.get(technical.trend, "❓")
        signal_icon = {"Bullish": "🟢", "Bearish": "🔴", "Neutral": "🟡"}.get(technical.signal, "⚪")

        await callback.message.edit_text(
            f"📈 <b>แนวโน้ม — {ticker}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"แนวโน้ม: {trend_icon} <b>{technical.trend}</b>\n"
            f"สัญญาณ: {signal_icon} <b>{technical.signal}</b>\n\n"
            f"<i>อิงจาก EMA20, EMA50, EMA200, RSI และ MACD</i>",
            reply_markup=back_to_technical_kb(ticker),
            parse_mode="HTML",
        )
    except Exception as e:
        logger.error(f"Error in cb_ta_trend for {ticker}: {e}")
        await callback.message.edit_text(
            f"❌ เกิดข้อผิดพลาด: {str(e)}",
            reply_markup=back_to_technical_kb(ticker),
            parse_mode="HTML",
        )


# ── News for specific ticker ──────────────────────────────────────────────────

@router.callback_query(F.data.startswith(PREFIX_NEWS) & ~F.data.in_({"news_top", "news_sectors", "news_trending"}))
async def cb_news_ticker(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_NEWS, "").upper()
    await callback.answer("📰 กำลังดึงข่าว...")
    await callback.message.edit_text(f"📰 <b>ข่าว — {ticker}</b>\n\n⏳ กำลังโหลด...", parse_mode="HTML")

    headlines = await fetch_news_headlines(ticker, ticker, limit=10)
    if not headlines:
        await callback.message.edit_text(
            f"📰 ไม่พบข่าวล่าสุดของ <b>{ticker}</b>",
            reply_markup=back_to_analysis_kb(ticker), parse_mode="HTML"
        )
        return

    summary, sentiment, score = await summarize_news(ticker, headlines)
    sent_icon = {"Bullish": "😊", "Bearish": "😟", "Neutral": "😐"}.get(sentiment, "❓")

    await callback.message.edit_text(
        f"📰 <b>ข่าว — {ticker}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{sent_icon} Sentiment: <b>{sentiment}</b> ({score:.0f}/100)\n\n"
        f"{summary}",
        reply_markup=back_to_analysis_kb(ticker),
        parse_mode="HTML",
    )


# ── Risk Analysis ─────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith(PREFIX_RISK))
async def cb_risk(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_RISK, "").upper()
    await callback.answer("⚠️ กำลังประเมินความเสี่ยง...")
    await callback.message.edit_text(f"⚠️ <b>ความเสี่ยง — {ticker}</b>\n\n⏳ กำลังวิเคราะห์...", parse_mode="HTML")

    stock, technical = await asyncio.gather(fetch_stock_price(ticker), fetch_technical_data(ticker))
    if not stock:
        await callback.message.edit_text("❌ ไม่พบข้อมูล", reply_markup=back_to_analysis_kb(ticker), parse_mode="HTML")
        return

    risk_level, reason = await detect_risk_level(stock, technical)
    risk_icon = {"Low": "🟢", "Medium": "🟡", "High": "🟠", "Very High": "🔴"}.get(risk_level, "⚪")

    await callback.message.edit_text(
        f"⚠️ <b>ความเสี่ยง — {ticker}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"ระดับความเสี่ยง: {risk_icon} <b>{risk_level}</b>\n\n"
        f"{reason}",
        reply_markup=back_to_analysis_kb(ticker),
        parse_mode="HTML",
    )


# ── Watchlist Add ─────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith(PREFIX_WL_ADD))
async def cb_wl_add(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_WL_ADD, "").upper()
    if ticker == "PROMPT":
        return  # handled by watchlist handler
    await callback.answer()
    success, msg = await add_to_watchlist(callback.from_user.id, ticker)

    kb = wl_remove_kb(ticker) if success else back_to_analysis_kb(ticker)
    await callback.message.edit_text(
        f"{msg}\n\n<b>{ticker}</b>",
        reply_markup=kb,
        parse_mode="HTML",
    )


# ── Analyst Targets (placeholder) ─────────────────────────────────────────────

@router.callback_query(F.data.startswith(PREFIX_TARGETS))
async def cb_targets(callback: CallbackQuery):
    ticker = callback.data.replace(PREFIX_TARGETS, "").upper()
    await callback.answer()
    await callback.message.edit_text(
        f"🎯 <b>เป้าหมายนักวิเคราะห์ — {ticker}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ ฟีเจอร์นี้ต้องใช้ Finnhub API Key\n"
        f"กรุณาเพิ่ม FINNHUB_API_KEY ใน .env\n\n"
        f"<i>จะแสดง: ราคาเป้าหมายต่ำ / กลาง / สูง และ Rating จากนักวิเคราะห์ Wall Street</i>",
        reply_markup=back_to_analysis_kb(ticker),
        parse_mode="HTML",
    )
