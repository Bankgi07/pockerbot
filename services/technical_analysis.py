import asyncio
from typing import Optional
import pandas as pd
import pandas_ta_classic as ta
import yfinance as yf
from models.stock import TechnicalData
from utils.logger import logger


async def fetch_technical_data(ticker: str) -> Optional[TechnicalData]:
    try:
        return await asyncio.wait_for(asyncio.to_thread(_analyze_sync, ticker), timeout=15.0)
    except asyncio.TimeoutError:
        logger.error(f"Timeout analyzing technical data for {ticker}")
        return None
    except Exception as e:
        logger.error(f"Technical analysis error for {ticker}: {e}")
        return None


def _analyze_sync(ticker: str) -> Optional[TechnicalData]:
    stock = yf.Ticker(ticker)
    df = stock.history(period="1y", interval="1d")
    df = df.dropna(subset=["Close"])

    if df.empty or len(df) < 30:
        logger.warning(f"Not enough historical data for {ticker}")
        return None

    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    volume = df["Volume"]

    # RSI
    rsi_series = ta.rsi(close, length=14)
    rsi = float(rsi_series.iloc[-1]) if rsi_series is not None and not rsi_series.empty else None

    # MACD
    macd_df = ta.macd(close, fast=12, slow=26, signal=9)
    if macd_df is not None and not macd_df.empty:
        macd_val = float(macd_df["MACD_12_26_9"].iloc[-1])
        macd_sig = float(macd_df["MACDs_12_26_9"].iloc[-1])
        macd_hist = float(macd_df["MACDh_12_26_9"].iloc[-1])
    else:
        macd_val = macd_sig = macd_hist = None

    # EMAs
    ema20 = _last(ta.ema(close, length=20))
    ema50 = _last(ta.ema(close, length=50))
    ema200 = _last(ta.ema(close, length=200))

    current_price = float(close.iloc[-1])

    # Trend detection
    trend = _detect_trend(current_price, ema50, ema200)

    # Support & Resistance (rolling pivots over last 90 days)
    support_levels, resistance_levels = _find_sr_levels(high, low, close, current_price)

    # Signal
    signal = _generate_signal(rsi, macd_val, macd_sig, trend)

    return TechnicalData(
        ticker=ticker.upper(),
        rsi=rsi,
        macd=macd_val,
        macd_signal=macd_sig,
        macd_histogram=macd_hist,
        ema_20=ema20,
        ema_50=ema50,
        ema_200=ema200,
        trend=trend,
        support_levels=support_levels,
        resistance_levels=resistance_levels,
        signal=signal,
    )


def _last(series) -> Optional[float]:
    if series is None or series.empty:
        return None
    val = series.iloc[-1]
    return float(val) if pd.notna(val) else None


def _detect_trend(price: float, ema50: Optional[float], ema200: Optional[float]) -> str:
    if ema50 is None or ema200 is None:
        return "Unknown"
    if price > ema50 and ema50 > ema200:
        return "Uptrend"
    if price < ema50 and ema50 < ema200:
        return "Downtrend"
    return "Sideways"


def _find_sr_levels(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    current_price: float,
    window: int = 10,
    n_levels: int = 3,
) -> tuple[list[float], list[float]]:
    """Identify support/resistance via local highs and lows."""
    highs = []
    lows = []

    for i in range(window, len(close) - window):
        local_high = high.iloc[i - window : i + window + 1].max()
        local_low = low.iloc[i - window : i + window + 1].min()

        if high.iloc[i] == local_high:
            highs.append(float(high.iloc[i]))
        if low.iloc[i] == local_low:
            lows.append(float(low.iloc[i]))

    # Cluster nearby levels (within 1%)
    support = _cluster_levels([l for l in lows if l < current_price])
    resistance = _cluster_levels([h for h in highs if h > current_price])

    return (
        sorted(support, reverse=True)[:n_levels],
        sorted(resistance)[:n_levels],
    )


def _cluster_levels(levels: list[float], threshold: float = 0.01) -> list[float]:
    if not levels:
        return []
    levels = sorted(levels)
    clusters = []
    current_cluster = [levels[0]]

    for level in levels[1:]:
        if abs(level - current_cluster[-1]) / current_cluster[-1] <= threshold:
            current_cluster.append(level)
        else:
            clusters.append(sum(current_cluster) / len(current_cluster))
            current_cluster = [level]

    clusters.append(sum(current_cluster) / len(current_cluster))
    return clusters


def _generate_signal(
    rsi: Optional[float],
    macd: Optional[float],
    macd_signal: Optional[float],
    trend: str,
) -> str:
    score = 0

    if trend == "Uptrend":
        score += 1
    elif trend == "Downtrend":
        score -= 1

    if rsi is not None:
        if rsi < 35:
            score += 1  # Oversold → potential buy
        elif rsi > 65:
            score -= 1  # Overbought → potential sell

    if macd is not None and macd_signal is not None:
        if macd > macd_signal:
            score += 1
        else:
            score -= 1

    if score >= 2:
        return "Bullish"
    if score <= -2:
        return "Bearish"
    return "Neutral"