from pydantic import BaseModel


class Company(BaseModel):
    symbol: str
    name: str
    sector: str
    latest_close: float
    latest_daily_return: float
    volatility_score: float
    sentiment_index: float
    latest_trend_score: float


class CompaniesResponse(BaseModel):
    companies: list[Company]


class StockPoint(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    daily_return: float
    moving_average_7d: float
    high_52_week: float
    low_52_week: float
    volatility_score: float
    trend_score: float
    sentiment_index: float


class StockDataResponse(BaseModel):
    symbol: str
    company_name: str
    sector: str
    days: int
    data: list[StockPoint]


class SummaryResponse(BaseModel):
    symbol: str
    company_name: str
    sector: str
    latest_close: float
    latest_open: float
    latest_daily_return: float
    moving_average_7d: float
    high_52_week: float
    low_52_week: float
    average_close: float
    average_volume_30d: float
    volatility_score: float
    trend_score: float
    sentiment_index: float
    total_return_30d: float
    last_updated: str


class CompareResponse(BaseModel):
    symbol1: str
    symbol2: str
    days: int
    correlation: float
    outperformer: str
    performance: dict[str, float]
    series: list[dict[str, float | str]]


class InsightItem(BaseModel):
    symbol: str
    company_name: str
    sector: str
    total_return: float
    average_volume: int
    volatility_score: float
    sentiment_index: float


class InsightsResponse(BaseModel):
    days: int
    top_gainers: list[InsightItem]
    top_losers: list[InsightItem]


class ForecastPoint(BaseModel):
    date: str
    predicted_close: float


class ForecastResponse(BaseModel):
    symbol: str
    history_days: int
    horizon: int
    series: list[ForecastPoint]
