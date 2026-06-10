from aiogram.filters.callback_data import CallbackData

class StockTabCallback(CallbackData, prefix="stock"):
    ticker: str
    tab: str  # ค่าจะเป็น: 'overview', 'technical', 'news', 'analyst'