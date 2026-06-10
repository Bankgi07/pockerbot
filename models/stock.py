from dataclasses import dataclass, field
from typing import Optional


@dataclass
class StockPrice:
    ticker: str
    company_name: str
    current_price: float
    previous_close: float
    open_price: float
    day_high: float
    day_low: float
    volume: int
    avg_volume: int
    market_cap: Optional[float]
    pe_ratio: Optional[float]
    week_52_high: float
    week_52_low: float
    currency: str
    exchange: str
    sector: Optional[str]
    industry: Optional[str]

    @property
    def price_change(self) -> float:
        return self.current_price - self.previous_close

    @property
    def price_change_pct(self) -> float:
        if self.previous_close == 0:
            return 0.0
        return (self.price_change / self.previous_close) * 100

    @property
    def volume_vs_avg(self) -> float:
        if self.avg_volume == 0:
            return 0.0
        return self.volume / self.avg_volume


@dataclass
class TechnicalData:
    ticker: str
    rsi: Optional[float] = None
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    ema_20: Optional[float] = None
    ema_50: Optional[float] = None
    ema_200: Optional[float] = None
    trend: str = "Unknown"           # Uptrend / Downtrend / Sideways
    support_levels: list[float] = field(default_factory=list)
    resistance_levels: list[float] = field(default_factory=list)
    signal: str = "Neutral"          # Bullish / Bearish / Neutral


@dataclass
class AnalysisResult:
    stock: StockPrice
    technical: Optional[TechnicalData] = None
    news_summary: Optional[str] = None
    sentiment: Optional[str] = None
    sentiment_score: Optional[float] = None
    ai_summary: Optional[str] = None
    risk_level: Optional[str] = None
    analyst_target_low: Optional[float] = None
    analyst_target_avg: Optional[float] = None
    analyst_target_high: Optional[float] = None
    analyst_recommendation: Optional[str] = None
