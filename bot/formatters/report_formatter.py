from models.stock import StockPrice, TechnicalData, AnalysisResult
from services.stock_data import format_market_cap


def fmt_price_report(stock: StockPrice) -> str:
    """Format a quick price snapshot message."""
    arrow = "🟢" if stock.price_change >= 0 else "🔴"
    change_sign = "+" if stock.price_change >= 0 else ""

    vol_ratio = stock.volume_vs_avg
    vol_note = ""
    if vol_ratio >= 2.0:
        vol_note = " 🔥 HIGH"
    elif vol_ratio <= 0.5:
        vol_note = " 💤 LOW"

    lines = [
        f"━━━━━━━━━━━━━━━━━━━━━━━━━",
        f"{arrow} <b>{stock.ticker}</b> — {stock.company_name}",
        f"━━━━━━━━━━━━━━━━━━━━━━━━━",
        f"💵 <b>Price:</b> ${stock.current_price:.2f}  <b>{change_sign}{stock.price_change:.2f} ({change_sign}{stock.price_change_pct:.2f}%)</b>",
        f"📂 Open: ${stock.open_price:.2f}  |  Prev Close: ${stock.previous_close:.2f}",
        f"📊 High: ${stock.day_high:.2f}  |  Low: ${stock.day_low:.2f}",
        f"📦 Volume: {stock.volume:,}{vol_note}  (Avg: {stock.avg_volume:,})",
        f"🏦 Market Cap: {format_market_cap(stock.market_cap)}",
        f"📈 52W High: ${stock.week_52_high:.2f}  |  52W Low: ${stock.week_52_low:.2f}",
    ]

    if stock.pe_ratio:
        lines.append(f"📐 P/E Ratio: {stock.pe_ratio:.2f}")

    if stock.sector:
        lines.append(f"🏢 Sector: {stock.sector}")
    if stock.industry:
        lines.append(f"🔧 Industry: {stock.industry}")

    lines.append(f"🌐 Exchange: {stock.exchange}  |  Currency: {stock.currency}")
    lines.append(f"━━━━━━━━━━━━━━━━━━━━━━━━━")

    return "\n".join(lines)


def fmt_technical_block(t: TechnicalData, current_price: float) -> str:
    """Format the technical analysis block."""
    trend_emoji = {"Uptrend": "📈", "Downtrend": "📉", "Sideways": "➡️"}.get(t.trend, "❓")
    signal_emoji = {"Bullish": "🟢", "Bearish": "🔴", "Neutral": "🟡"}.get(t.signal, "⚪")

    lines = [
        f"\n📐 <b>TECHNICAL ANALYSIS</b>",
        f"{trend_emoji} Trend: <b>{t.trend}</b>  |  {signal_emoji} Signal: <b>{t.signal}</b>",
    ]

    if t.rsi is not None:
        rsi_note = ""
        if t.rsi > 70:
            rsi_note = " ⚠️ Overbought"
        elif t.rsi < 30:
            rsi_note = " ⚠️ Oversold"
        lines.append(f"📉 RSI(14): <b>{t.rsi:.1f}</b>{rsi_note}")

    if t.macd is not None and t.macd_signal is not None:
        macd_cross = "▲" if t.macd > t.macd_signal else "▼"
        lines.append(f"⚡ MACD: {t.macd:.3f}  {macd_cross}  Signal: {t.macd_signal:.3f}")

    ema_lines = []
    if t.ema_20:
        pos = "▲" if current_price > t.ema_20 else "▼"
        ema_lines.append(f"EMA20: ${t.ema_20:.2f}{pos}")
    if t.ema_50:
        pos = "▲" if current_price > t.ema_50 else "▼"
        ema_lines.append(f"EMA50: ${t.ema_50:.2f}{pos}")
    if t.ema_200:
        pos = "▲" if current_price > t.ema_200 else "▼"
        ema_lines.append(f"EMA200: ${t.ema_200:.2f}{pos}")
    if ema_lines:
        lines.append("📏 " + "  |  ".join(ema_lines))

    if t.support_levels:
        sup = "  |  ".join(f"${v:.2f}" for v in t.support_levels)
        lines.append(f"🛡️ Support: <b>{sup}</b>")

    if t.resistance_levels:
        res = "  |  ".join(f"${v:.2f}" for v in t.resistance_levels)
        lines.append(f"🔺 Resistance: <b>{res}</b>")

    return "\n".join(lines)


def fmt_full_analysis(result: AnalysisResult) -> str:
    """Build the complete /analyze report."""
    s = result.stock
    parts = [fmt_price_report(s)]

    if result.technical:
        parts.append(fmt_technical_block(result.technical, s.current_price))

    if result.news_summary or result.sentiment:
        parts.append("\n📰 <b>NEWS & SENTIMENT</b>")
        if result.sentiment:
            sent_emoji = {"Bullish": "😊", "Bearish": "😟", "Neutral": "😐"}.get(result.sentiment, "❓")
            score_str = f" ({result.sentiment_score:.0f}/100)" if result.sentiment_score else ""
            parts.append(f"{sent_emoji} Sentiment: <b>{result.sentiment}</b>{score_str}")
        if result.news_summary:
            parts.append(result.news_summary)

    if result.risk_level:
        risk_emoji = {"Low": "🟢", "Medium": "🟡", "High": "🟠", "Very High": "🔴"}.get(result.risk_level, "⚪")
        parts.append(f"\n⚠️ <b>RISK LEVEL:</b> {risk_emoji} <b>{result.risk_level}</b>")

    if result.ai_summary:
        parts.append(f"\n🤖 <b>AI SUMMARY</b>\n{result.ai_summary}")

    parts.append("\n━━━━━━━━━━━━━━━━━━━━━━━━━")
    parts.append("⚠️ <i>Not financial advice. For educational use only.</i>")

    return "\n".join(parts)


def fmt_news_report(ticker: str, summary: str, sentiment: str, score: float) -> str:
    sent_emoji = {"Bullish": "😊", "Bearish": "😟", "Neutral": "😐"}.get(sentiment, "❓")
    return (
        f"📰 <b>NEWS ANALYSIS — {ticker}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{sent_emoji} <b>Sentiment:</b> {sentiment} ({score:.0f}/100)\n\n"
        f"<b>Key Points:</b>\n{summary}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ <i>Not financial advice.</i>"
    )
