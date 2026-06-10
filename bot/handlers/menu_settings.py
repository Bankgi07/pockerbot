"""
Settings handler — all changes now persist to SQLite.
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery

from bot.callbacks.cb import *
from bot.keyboards.settings_kb import settings_menu_kb, language_kb, risk_profile_kb, digest_toggle_kb
from services.database import db_get_settings, db_update_setting

router = Router()


# ── Settings Menu ─────────────────────────────────────────────────────────────

@router.callback_query(F.data == MENU_SETTINGS)
async def cb_settings_menu(callback: CallbackQuery):
    await callback.answer()
    s = await db_get_settings(callback.from_user.id)

    lang_label = "🇹🇭 ไทย" if s["language"] == "th" else "🇺🇸 English"
    risk_labels = {"conservative": "🟢 Conservative", "moderate": "🟡 Moderate", "aggressive": "🔴 Aggressive"}
    risk_label = risk_labels.get(s["risk_profile"], "🟡 Moderate")
    tf_label = {"1d": "1 วัน", "1w": "1 สัปดาห์", "1m": "1 เดือน"}.get(s["timeframe"], "1 วัน")
    digest_label = "🔔 เปิดอยู่" if s["digest_enabled"] else "🔕 ปิดอยู่"

    await callback.message.edit_text(
        f"⚙️ <b>ตั้งค่า</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🌐 ภาษา: <b>{lang_label}</b>\n"
        f"⚠️ ความเสี่ยง: <b>{risk_label}</b>\n"
        f"🕒 Timeframe: <b>{tf_label}</b>\n"
        f"📅 Daily Digest: <b>{digest_label}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"เลือกการตั้งค่าที่ต้องการ 👇",
        reply_markup=settings_menu_kb(),
        parse_mode="HTML",
    )


# ── Language ──────────────────────────────────────────────────────────────────

@router.callback_query(F.data == SETTINGS_LANG)
async def cb_settings_lang(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "🌐 <b>เลือกภาษา</b>",
        reply_markup=language_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data.in_({"set_lang_th", "set_lang_en"}))
async def cb_set_lang(callback: CallbackQuery):
    lang = "th" if callback.data == "set_lang_th" else "en"
    await db_update_setting(callback.from_user.id, language=lang)
    label = "ไทย 🇹🇭" if lang == "th" else "English 🇺🇸"
    await callback.answer(f"✅ เปลี่ยนภาษาเป็น {label}")
    await callback.message.edit_text(
        f"✅ เปลี่ยนภาษาเป็น <b>{label}</b> แล้ว",
        reply_markup=settings_menu_kb(),
        parse_mode="HTML",
    )


# ── Risk Profile ──────────────────────────────────────────────────────────────

@router.callback_query(F.data == SETTINGS_RISK)
async def cb_settings_risk(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "⚠️ <b>เลือกระดับความเสี่ยง</b>\n\n"
        "🟢 Conservative — เน้นความปลอดภัย ชอบหุ้น Blue-chip\n"
        "🟡 Moderate — สมดุลระหว่างความเสี่ยงและผลตอบแทน\n"
        "🔴 Aggressive — ยอมรับความเสี่ยงสูง เพื่อผลตอบแทนมาก",
        reply_markup=risk_profile_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data.in_({"set_risk_low", "set_risk_mid", "set_risk_high"}))
async def cb_set_risk(callback: CallbackQuery):
    mapping = {"set_risk_low": "conservative", "set_risk_mid": "moderate", "set_risk_high": "aggressive"}
    labels = {"set_risk_low": "🟢 Conservative", "set_risk_mid": "🟡 Moderate", "set_risk_high": "🔴 Aggressive"}
    profile = mapping[callback.data]
    label = labels[callback.data]
    await db_update_setting(callback.from_user.id, risk_profile=profile)
    await callback.answer(f"✅ ตั้งค่าเป็น {label}")
    await callback.message.edit_text(
        f"✅ ตั้งค่าระดับความเสี่ยงเป็น <b>{label}</b> แล้ว",
        reply_markup=settings_menu_kb(),
        parse_mode="HTML",
    )


# ── Timeframe ─────────────────────────────────────────────────────────────────

@router.callback_query(F.data == SETTINGS_TIME)
async def cb_settings_timeframe(callback: CallbackQuery):
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    await callback.answer()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="1D", callback_data="set_tf_1d"),
            InlineKeyboardButton(text="1W", callback_data="set_tf_1w"),
            InlineKeyboardButton(text="1M", callback_data="set_tf_1m"),
        ],
        [InlineKeyboardButton(text="🔙 กลับ", callback_data=MENU_SETTINGS)],
    ])
    await callback.message.edit_text(
        "🕒 <b>เลือก Timeframe</b>\n\nช่วงเวลาที่ใช้วิเคราะห์ Technical:",
        reply_markup=kb,
        parse_mode="HTML",
    )


@router.callback_query(F.data.in_({"set_tf_1d", "set_tf_1w", "set_tf_1m"}))
async def cb_set_timeframe(callback: CallbackQuery):
    tf_map = {"set_tf_1d": "1d", "set_tf_1w": "1w", "set_tf_1m": "1m"}
    label_map = {"set_tf_1d": "1 วัน", "set_tf_1w": "1 สัปดาห์", "set_tf_1m": "1 เดือน"}
    tf = tf_map[callback.data]
    label = label_map[callback.data]
    await db_update_setting(callback.from_user.id, timeframe=tf)
    await callback.answer(f"✅ ตั้ง Timeframe เป็น {label}")
    await callback.message.edit_text(
        f"✅ ตั้ง Timeframe เป็น <b>{label}</b> แล้ว",
        reply_markup=settings_menu_kb(),
        parse_mode="HTML",
    )


# ── Daily Digest ──────────────────────────────────────────────────────────────

@router.callback_query(F.data == SETTINGS_DIGEST)
async def cb_settings_digest(callback: CallbackQuery):
    await callback.answer()
    s = await db_get_settings(callback.from_user.id)
    await callback.message.edit_text(
        f"📅 <b>Daily Digest</b>\n\n"
        f"รับสรุปตลาดอัตโนมัติทุกเช้า ครอบคลุมหุ้นใน Watchlist ของคุณ\n\n"
        f"สถานะปัจจุบัน: <b>{'🔔 เปิดอยู่' if s['digest_enabled'] else '🔕 ปิดอยู่'}</b>",
        reply_markup=digest_toggle_kb(bool(s["digest_enabled"])),
        parse_mode="HTML",
    )


@router.callback_query(F.data.in_({"digest_on", "digest_off"}))
async def cb_toggle_digest(callback: CallbackQuery):
    enabled = 1 if callback.data == "digest_on" else 0
    await db_update_setting(callback.from_user.id, digest_enabled=enabled, digest_hour=9)
    label = "🔔 เปิดแล้ว — คุณจะรับสรุปตลาดทุกเช้า 09:00 น." if enabled else "🔕 ปิดแล้ว — จะไม่ส่งสรุปอัตโนมัติ"
    await callback.answer("✅ บันทึกแล้ว")
    await callback.message.edit_text(
        f"✅ Daily Digest: <b>{label}</b>",
        reply_markup=settings_menu_kb(),
        parse_mode="HTML",
    )


# ── Notifications (legacy handler) ───────────────────────────────────────────

@router.callback_query(F.data == SETTINGS_NOTIF)
async def cb_settings_notif(callback: CallbackQuery):
    await callback.answer()
    # Redirect to digest setting
    s = await db_get_settings(callback.from_user.id)
    await callback.message.edit_text(
        f"📅 <b>Daily Digest</b>\n\n"
        f"รับสรุปตลาดอัตโนมัติทุกเช้า ครอบคลุมหุ้นใน Watchlist ของคุณ\n\n"
        f"สถานะปัจจุบัน: <b>{'🔔 เปิดอยู่' if s['digest_enabled'] else '🔕 ปิดอยู่'}</b>",
        reply_markup=digest_toggle_kb(bool(s["digest_enabled"])),
        parse_mode="HTML",
    )
