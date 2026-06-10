from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from bot.keyboards.main_kb import main_menu_kb, MAIN_MENU_TEXT

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(MAIN_MENU_TEXT, reply_markup=main_menu_kb(), parse_mode="HTML")


@router.message(Command("menu"))
async def cmd_menu(message: Message):
    await message.answer(MAIN_MENU_TEXT, reply_markup=main_menu_kb(), parse_mode="HTML")


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "❓ <b>วิธีใช้งาน MarketAI Bot</b>\n\n"
        "📊 /menu — เปิดเมนูหลัก\n"
        "💵 /price AAPL — ราคาหุ้นด่วน\n"
        "📈 /analyze AAPL — วิเคราะห์แบบเต็ม\n"
        "📰 /news TSLA — ข่าวล่าสุด\n"
        "🤖 /summary META — AI สรุป\n\n"
        "⚠️ <i>ข้อมูลเพื่อการศึกษาเท่านั้น ไม่ใช่คำแนะนำการลงทุน</i>",
        parse_mode="HTML",
    )


@router.callback_query(F.data == "menu_main")
async def cb_main_menu(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        MAIN_MENU_TEXT,
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )