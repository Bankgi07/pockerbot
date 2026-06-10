from models.stock import AnalysisResult

def get_stock_card(ticker: str, tab: str, result: AnalysisResult) -> str:
    # 1. ดึงข้อมูลจาก API จริง
    stock = result.stock
    tech = result.technical
    
    price = getattr(stock, 'current_price', 0.0) if stock else 0.0
    
    # 🌟 สำคัญ: เช็คดูว่าคุณใช้ตัวแปรอะไรบอกราคาเปลี่ยนแปลง ถ้าใช้ price_change ให้เปลี่ยนคำว่า change เป็น price_change
    change = getattr(stock, 'change', getattr(stock, 'price_change', 0.0)) if stock else 0.0
    change_pct = getattr(stock, 'change_percent', getattr(stock, 'percent_change', 0.0)) if stock else 0.0
    
    name = getattr(stock, 'company_name', ticker) if stock else ticker
    
    price_emoji = "🟢" if change >= 0 else "🔴"
    price_sign = "+" if change > 0 else ""
    
    header = (
        f"📱 <b>MarketAI Analysis</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🏢 <b>{ticker} ({name})</b>\n"
        f"💲 <b>${price:.2f}</b> | {price_emoji} {price_sign}${change:.2f} ({price_sign}{change_pct:.2f}%)\n"
    )

    if tech and hasattr(tech, 'macd') and hasattr(tech, 'macd_signal'):
        trend_emoji = "🟢 Bullish" if tech.macd > tech.macd_signal else "🔴 Bearish"
        header += f"📊 <b>Trend:</b> {trend_emoji}\n\n"
    else:
        header += "\n"

    content = ""
    
    if tab == 'overview':
        mkt_cap = getattr(stock, 'market_cap', 'N/A')
        pe = getattr(stock, 'pe_ratio', 'N/A')
        risk = result.risk_level if result.risk_level else "Unknown"
        
        content = (
            f"📑 <b>[ OVERVIEW ]</b>\n"
            f"<blockquote>"
            f"📈 <b>Market Cap:</b> {mkt_cap}\n"
            f"⚖️ <b>P/E Ratio:</b> {pe}\n"
            f"🎯 <b>Risk Level:</b> {risk}\n"
            f"</blockquote>"
        )

    elif tab == 'technical':
        if not tech:
            content = "⚠️ <i>Technical data unavailable.</i>"
        else:
            rsi = getattr(tech, 'rsi', 50.0)
            rsi_status = "🔴 Overbought" if rsi > 70 else ("🟢 Oversold" if rsi < 30 else "⚡ Neutral")
            
            ema_20 = getattr(tech, 'ema_20', 0.0)
            ema_50 = getattr(tech, 'ema_50', 0.0)
            ema_200 = getattr(tech, 'ema_200', 0.0)
            
            above20 = "▲" if price > ema_20 else "▼"
            above50 = "▲" if price > ema_50 else "▼"
            above200 = "▲" if price > ema_200 else "▼"

            content = (
                f"📈 <b>[ TECHNICAL INDICATORS ]</b>\n"
                f"<blockquote>"
                f"<b>RSI (14):</b> {rsi:.1f} ({rsi_status})\n\n"
                f"<b>Moving Averages:</b>\n"
                f"• EMA 20: ${ema_20:.2f} ({above20})\n"
                f"• EMA 50: ${ema_50:.2f} ({above50})\n"
                f"• EMA 200: ${ema_200:.2f} ({above200})\n"
                f"</blockquote>"
            )

    elif tab == 'news':
        summary_text = result.ai_summary if result.ai_summary else "AI summary unavailable."
        sentiment = result.sentiment if result.sentiment else "Neutral"
        
        content = (
            f"🤖 <b>[ AI SUMMARY ]</b>\n"
            f"<blockquote>{summary_text}</blockquote>\n\n"
            f"🌡 <b>Sentiment:</b> {sentiment}\n"
        )
            
    elif tab == 'analyst':
        content = (
            f"🎯 <b>[ WALL STREET CONSENSUS ]</b>\n"
            f"<blockquote>⚠️ <i>Feature in development...</i></blockquote>"
        )
    else:
        content = "⚠️ <i>Unknown tab selected.</i>"

    return header + content