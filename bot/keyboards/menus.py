from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from bot.callbacks.factories import StockTabCallback

def get_stock_tabs_keyboard(ticker: str, current_tab: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    tabs = [
        ("📊 Overview", "overview"),
        ("📈 Technical", "technical"),
        ("📰 News & AI", "news"),
        ("🎯 Analyst", "analyst")
    ]
    
    for text, tab_id in tabs:
        # ถ้าเป็นหน้าปัจจุบันที่เปิดอยู่ ให้ใส่ 📍 นำหน้าชื่อปุ่มให้รู้ว่ากดอยู่
        display_text = f"📍 {text}" if tab_id == current_tab else text
        builder.button(
            text=display_text, 
            callback_data=StockTabCallback(ticker=ticker, tab=tab_id)
        )
    
    builder.adjust(2, 2) # จัดให้ปุ่มอยู่บรรทัดละ 2 ปุ่ม
    return builder.as_markup()