from typing import Optional
import httpx
from config.settings import settings
from models.stock import StockPrice, TechnicalData
from utils.logger import logger

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.1-8b-instant"


async def _groq(prompt: str, max_tokens: int = 400) -> str:
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {settings.groq_api_key}",
    }
    body = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "temperature": 0.4,
        "messages": [{"role": "user", "content": prompt}],
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(GROQ_URL, headers=headers, json=body)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()


async def generate_quick_summary(
    stock: StockPrice,
    technical: Optional[TechnicalData],
    news_headlines: list[str],
) -> str:
    tech_block = _format_technical_for_prompt(technical) if technical else "ไม่มีข้อมูล Technical"
    news_block = "\n".join(f"- {h}" for h in news_headlines[:8]) if news_headlines else "ไม่มีข่าวล่าสุด"
    pe_str = f"{stock.pe_ratio:.1f}" if stock.pe_ratio is not None else "N/A"

    prompt = f"""คุณเป็นผู้ช่วยวิเคราะห์การลงทุนหุ้น กรุณาวิเคราะห์หุ้น {stock.ticker} ({stock.company_name}) โดยใช้ข้อมูลต่อไปนี้

ข้อมูลปัจจุบัน:
- ราคา: ${stock.current_price:.2f} ({stock.price_change_pct:+.2f}%)
- กลุ่มธุรกิจ: {stock.sector or 'N/A'} | อุตสาหกรรม: {stock.industry or 'N/A'}
- มูลค่าตลาด: {_fmt_mcap(stock.market_cap)}
- P/E Ratio: {pe_str}
- ราคาสูงสุด 52 สัปดาห์: ${stock.week_52_high:.2f} | ต่ำสุด: ${stock.week_52_low:.2f}

การวิเคราะห์ทางเทคนิค:
{tech_block}

ข่าวล่าสุด:
{news_block}

กรุณาเขียนสรุปเป็นภาษาไทย 5-7 ประโยค ครอบคลุม:
1. บริษัทนี้ทำธุรกิจอะไร (1 ประโยค)
2. แนวโน้มราคาและโมเมนตัมปัจจุบัน
3. แนวรับและแนวต้านที่สำคัญ
4. ภาพรวมความรู้สึกของตลาดจากข่าว
5. แนวโน้มระยะสั้น (Bullish/Bearish/Neutral) พร้อมเหตุผล

ตอบเป็นภาษาไทยเท่านั้น ห้ามแนะนำให้ซื้อหรือขายโดยตรง ใช้ภาษาที่เข้าใจง่ายสำหรับนักลงทุนมือใหม่"""

    try:
        return await _groq(prompt, max_tokens=600)
    except Exception as e:
        logger.error(f"Groq error (quick_summary): {e}")
        return "⚠️ ไม่สามารถสร้างสรุป AI ได้ในขณะนี้"


async def summarize_news(ticker: str, headlines: list[str]) -> tuple[str, str, float]:
    if not headlines:
        return "ไม่พบข่าวล่าสุด", "Neutral", 50.0

    news_block = "\n".join(f"- {h}" for h in headlines[:10])

    prompt = f"""วิเคราะห์ข่าวล่าสุดของหุ้น {ticker} จากหัวข้อข่าวต่อไปนี้

ข่าว:
{news_block}

ตอบในรูปแบบนี้เท่านั้น ห้ามเพิ่มข้อความอื่น:
SENTIMENT: [Bullish/Bearish/Neutral]
SCORE: [0-100 โดย 100=Bullish มาก, 50=กลางๆ, 0=Bearish มาก]
SUMMARY:
- [ประเด็นสำคัญที่ 1 เป็นภาษาไทย]
- [ประเด็นสำคัญที่ 2 เป็นภาษาไทย]
- [ประเด็นสำคัญที่ 3 เป็นภาษาไทย]
- [ประเด็นสำคัญที่ 4 ถ้ามี]
- [ประเด็นสำคัญที่ 5 ถ้ามี]"""

    try:
        content = await _groq(prompt, max_tokens=400)
        return _parse_news_response(content)
    except Exception as e:
        logger.error(f"Groq error (summarize_news): {e}")
        return "ไม่สามารถสรุปข่าวได้", "Neutral", 50.0


async def detect_risk_level(stock: StockPrice, technical: Optional[TechnicalData]) -> tuple[str, str]:
    tech_block = _format_technical_for_prompt(technical) if technical else "N/A"
    pe_str = f"{stock.pe_ratio:.1f}" if stock.pe_ratio is not None else "N/A"

    prompt = f"""ประเมินระดับความเสี่ยงของหุ้น {stock.ticker} ({stock.company_name})

ข้อมูล:
- ราคาเทียบกับราคาสูงสุด 52 สัปดาห์: {((stock.current_price - stock.week_52_high) / stock.week_52_high * 100):.1f}%
- ราคาเทียบกับราคาต่ำสุด 52 สัปดาห์: {((stock.current_price - stock.week_52_low) / stock.week_52_low * 100):.1f}%
- P/E Ratio: {pe_str}
- ปริมาณซื้อขายเทียบค่าเฉลี่ย: {stock.volume_vs_avg:.1f}x
- กลุ่มธุรกิจ: {stock.sector or 'N/A'}
{tech_block}

ตอบในรูปแบบนี้เท่านั้น:
RISK: [Low/Medium/High/Very High]
REASON: [อธิบายปัจจัยเสี่ยงหลักเป็นภาษาไทย 2 ประโยค]"""

    try:
        content = await _groq(prompt, max_tokens=200)
        return _parse_risk_response(content)
    except Exception as e:
        logger.error(f"Groq error (detect_risk): {e}")
        return "Unknown", "ไม่สามารถประเมินความเสี่ยงได้"


# ── Helpers ──────────────────────────────────────────────────────────────────

def _fmt_float(value, decimals: int = 2) -> str:
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}"


def _format_technical_for_prompt(t: TechnicalData) -> str:
    lines = [
        f"- แนวโน้ม: {t.trend}",
        f"- สัญญาณ: {t.signal}",
        f"- RSI(14): {_fmt_float(t.rsi, 1)}",
        f"- MACD: {_fmt_float(t.macd, 3)} | Signal: {_fmt_float(t.macd_signal, 3)}",
        f"- EMA20: {_fmt_float(t.ema_20, 2)}",
        f"- EMA50: {_fmt_float(t.ema_50, 2)}",
        f"- EMA200: {_fmt_float(t.ema_200, 2)}",
    ]
    if t.support_levels:
        lines.append(f"- แนวรับ: {', '.join(f'${v:.2f}' for v in t.support_levels)}")
    if t.resistance_levels:
        lines.append(f"- แนวต้าน: {', '.join(f'${v:.2f}' for v in t.resistance_levels)}")
    return "\n".join(lines)


def _fmt_mcap(value) -> str:
    if value is None:
        return "N/A"
    if value >= 1e12:
        return f"${value/1e12:.2f}T"
    if value >= 1e9:
        return f"${value/1e9:.2f}B"
    if value >= 1e6:
        return f"${value/1e6:.2f}M"
    return f"${value:,.0f}"


def _parse_news_response(content: str) -> tuple[str, str, float]:
    lines = content.split("\n")
    sentiment = "Neutral"
    score = 50.0
    summary_lines = []
    in_summary = False

    for line in lines:
        line = line.strip()
        if line.startswith("SENTIMENT:"):
            val = line.replace("SENTIMENT:", "").strip()
            if val in ("Bullish", "Bearish", "Neutral"):
                sentiment = val
        elif line.startswith("SCORE:"):
            try:
                score = float(line.replace("SCORE:", "").strip())
            except ValueError:
                pass
        elif line.startswith("SUMMARY:"):
            in_summary = True
        elif in_summary and line.startswith("-"):
            summary_lines.append(line)

    summary = "\n".join(summary_lines) if summary_lines else content
    return summary, sentiment, score


def _parse_risk_response(content: str) -> tuple[str, str]:
    lines = content.split("\n")
    risk = "Medium"
    reason = "ไม่สามารถประเมินความเสี่ยงได้"

    for line in lines:
        line = line.strip()
        if line.startswith("RISK:"):
            risk = line.replace("RISK:", "").strip()
        elif line.startswith("REASON:"):
            reason = line.replace("REASON:", "").strip()

    return risk, reason