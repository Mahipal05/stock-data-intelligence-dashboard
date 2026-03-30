from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

from app.config import COMPANIES_PATH, DATABASE_PATH, PROCESSED_DATA_PATH, PROCESSED_DIR, RAW_DATA_PATH, RAW_DIR


TRADING_DAYS_IN_YEAR = 252
MOCK_DATA_SEED = 42


@dataclass(frozen=True)
class CompanyProfile:
    symbol: str
    name: str
    sector: str
    base_price: float
    drift: float
    volatility: float
    avg_volume: int
    sentiment_bias: float


COMPANY_PROFILES = [
    CompanyProfile("INFY", "Infosys Ltd", "IT Services", 1480.0, 0.0008, 0.018, 6_500_000, 0.22),
    CompanyProfile("TCS", "Tata Consultancy Services", "IT Services", 3560.0, 0.0007, 0.014, 4_300_000, 0.18),
    CompanyProfile("RELIANCE", "Reliance Industries", "Energy & Retail", 2450.0, 0.0009, 0.020, 8_800_000, 0.20),
    CompanyProfile("HDFCBANK", "HDFC Bank", "Banking", 1580.0, 0.0006, 0.013, 7_100_000, 0.14),
    CompanyProfile("ICICIBANK", "ICICI Bank", "Banking", 1080.0, 0.0007, 0.017, 8_000_000, 0.16),
    CompanyProfile("SBIN", "State Bank of India", "Banking", 715.0, 0.0009, 0.021, 9_200_000, 0.12),
]


def _format_date(value: pd.Timestamp, index: int) -> str:
    formats = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y")
    return value.strftime(formats[index % len(formats)])


def _parse_mixed_dates(series: pd.Series) -> pd.Series:
    parsed = pd.to_datetime(series, format="%Y-%m-%d", errors="coerce")
    missing = parsed.isna()
    if missing.any():
        parsed.loc[missing] = pd.to_datetime(series[missing], format="%d-%m-%Y", errors="coerce")
    missing = parsed.isna()
    if missing.any():
        parsed.loc[missing] = pd.to_datetime(series[missing], format="%d/%m/%Y", errors="coerce")
    return parsed


def generate_mock_stock_data(end_date: datetime | None = None, periods: int = 420) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(MOCK_DATA_SEED)
    end = pd.Timestamp(end_date or datetime.utcnow()).normalize()
    dates = pd.bdate_range(end=end, periods=periods)
    records: list[dict[str, object]] = []

    for profile in COMPANY_PROFILES:
        prev_close = profile.base_price
        for position, current_date in enumerate(dates):
            overnight_gap = rng.normal(0.0, 0.006)
            open_price = max(prev_close * (1 + overnight_gap), profile.base_price * 0.35)

            daily_move = rng.normal(profile.drift + (profile.sentiment_bias * 0.0002), profile.volatility)
            close_price = max(open_price * (1 + daily_move), profile.base_price * 0.35)

            intraday_band = abs(rng.normal(0.012, 0.005))
            high_price = max(open_price, close_price) * (1 + intraday_band)
            low_price = min(open_price, close_price) * (1 - intraday_band * rng.uniform(0.55, 1.0))

            volume = int(max(profile.avg_volume * (1 + rng.normal(profile.sentiment_bias * 0.06, 0.18)), profile.avg_volume * 0.25))
            records.append(
                {
                    "symbol": profile.symbol,
                    "company_name": profile.name,
                    "sector": profile.sector,
                    "date": _format_date(current_date, position),
                    "open": round(open_price, 2),
                    "high": round(high_price, 2),
                    "low": round(low_price, 2),
                    "close": round(close_price, 2),
                    "volume": f"{volume:,}" if position % 17 == 0 else volume,
                }
            )
            prev_close = close_price

    raw_df = pd.DataFrame.from_records(records)

    # Introduce a few realistic data quality problems so the cleaning stage has work to do.
    raw_df.loc[raw_df.index % 89 == 0, "open"] = np.nan
    raw_df.loc[raw_df.index % 113 == 0, "close"] = None
    raw_df.loc[raw_df.index % 71 == 0, "high"] = raw_df.loc[raw_df.index % 71 == 0, "close"]
    raw_df.loc[raw_df.index % 67 == 0, "low"] = raw_df.loc[raw_df.index % 67 == 0, "open"]
    raw_df.loc[raw_df.index % 101 == 0, "symbol"] = raw_df.loc[raw_df.index % 101 == 0, "symbol"].astype(str) + " "
    raw_df.loc[raw_df.index % 149 == 0, "volume"] = None

    company_df = pd.DataFrame([profile.__dict__ for profile in COMPANY_PROFILES])
    return raw_df, company_df


def clean_stock_data(raw_df: pd.DataFrame) -> pd.DataFrame:
    df = raw_df.copy()
    df["symbol"] = df["symbol"].astype(str).str.strip().str.upper()
    df["company_name"] = df["company_name"].astype(str).str.strip()
    df["sector"] = df["sector"].astype(str).str.strip()
    df["date"] = _parse_mixed_dates(df["date"])

    numeric_columns = ["open", "high", "low", "close", "volume"]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column].astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")

    df = df.dropna(subset=["date", "symbol"]).drop_duplicates(subset=["symbol", "date"], keep="last")
    df = df.sort_values(["symbol", "date"]).reset_index(drop=True)

    grouped = df.groupby("symbol", group_keys=False)
    for column in ["open", "high", "low", "close"]:
        df[column] = grouped[column].transform(lambda series: series.ffill().bfill())

    df["volume"] = grouped["volume"].transform(lambda series: series.fillna(series.median()))
    df["volume"] = df["volume"].fillna(df["volume"].median()).round().astype(int)

    df["high"] = df[["open", "close", "high"]].max(axis=1)
    df["low"] = df[["open", "close", "low"]].min(axis=1)

    df["daily_return"] = ((df["close"] - df["open"]) / df["open"]).replace([np.inf, -np.inf], 0.0).fillna(0.0)
    df["moving_average_7d"] = grouped["close"].transform(lambda series: series.rolling(window=7, min_periods=1).mean())
    rolling_average_30d = grouped["close"].transform(lambda series: series.rolling(window=30, min_periods=1).mean())
    df["high_52_week"] = grouped["high"].transform(lambda series: series.rolling(window=TRADING_DAYS_IN_YEAR, min_periods=1).max())
    df["low_52_week"] = grouped["low"].transform(lambda series: series.rolling(window=TRADING_DAYS_IN_YEAR, min_periods=1).min())

    daily_volatility = grouped["daily_return"].transform(lambda series: series.rolling(window=20, min_periods=5).std(ddof=0))
    df["volatility_score"] = (daily_volatility.fillna(0.0) * np.sqrt(TRADING_DAYS_IN_YEAR) * 100).round(2)

    df["trend_score"] = (((df["moving_average_7d"] / rolling_average_30d) - 1) * 100).replace([np.inf, -np.inf], 0.0).fillna(0.0)

    price_momentum = grouped["close"].transform(lambda series: series.pct_change(periods=10))
    average_volume_20d = grouped["volume"].transform(lambda series: series.rolling(window=20, min_periods=1).mean())
    volume_ratio = (df["volume"] / average_volume_20d).replace([np.inf, -np.inf], 1.0).fillna(1.0)
    df["sentiment_index"] = (50 + price_momentum.fillna(0.0) * 180 + (volume_ratio - 1) * 25).clip(0, 100)

    rounded_columns = [
        "open",
        "high",
        "low",
        "close",
        "daily_return",
        "moving_average_7d",
        "high_52_week",
        "low_52_week",
        "volatility_score",
        "trend_score",
        "sentiment_index",
    ]
    df[rounded_columns] = df[rounded_columns].round(4)

    return df


def build_company_snapshot(clean_df: pd.DataFrame, company_df: pd.DataFrame) -> pd.DataFrame:
    latest = clean_df.sort_values("date").groupby("symbol", as_index=False).tail(1)
    snapshot = latest[
        [
            "symbol",
            "company_name",
            "sector",
            "close",
            "daily_return",
            "volatility_score",
            "sentiment_index",
            "trend_score",
        ]
    ].rename(
        columns={
            "company_name": "name",
            "close": "latest_close",
            "daily_return": "latest_daily_return",
            "trend_score": "latest_trend_score",
        }
    )

    base = company_df[["symbol", "name", "sector"]].copy()
    merged = base.merge(snapshot, on=["symbol", "name", "sector"], how="left")
    merged["latest_close"] = merged["latest_close"].round(2)
    merged["latest_daily_return"] = (merged["latest_daily_return"] * 100).round(2)
    merged["volatility_score"] = merged["volatility_score"].round(2)
    merged["sentiment_index"] = merged["sentiment_index"].round(2)
    merged["latest_trend_score"] = merged["latest_trend_score"].round(2)
    return merged.sort_values("symbol").reset_index(drop=True)


def export_to_sqlite(clean_df: pd.DataFrame, companies_df: pd.DataFrame) -> None:
    sqlite_ready = clean_df.copy()
    sqlite_ready["date"] = sqlite_ready["date"].dt.strftime("%Y-%m-%d")

    with sqlite3.connect(DATABASE_PATH) as connection:
        sqlite_ready.to_sql("stock_prices", connection, if_exists="replace", index=False)
        companies_df.to_sql("companies", connection, if_exists="replace", index=False)
        connection.execute("CREATE INDEX IF NOT EXISTS idx_stock_prices_symbol_date ON stock_prices(symbol, date)")
        connection.commit()


def _cleanup_sqlite_artifacts() -> None:
    for path in [DATABASE_PATH, Path(f"{DATABASE_PATH}-journal")]:
        if path.exists():
            try:
                path.unlink()
            except PermissionError:
                pass


def prepare_dataset(force: bool = False, export_sqlite: bool = False) -> dict[str, Path]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    required_paths = [RAW_DATA_PATH, PROCESSED_DATA_PATH, COMPANIES_PATH]
    if export_sqlite:
        required_paths.append(DATABASE_PATH)

    if not force and all(path.exists() for path in required_paths):
        return {
            "raw_data": RAW_DATA_PATH,
            "processed_data": PROCESSED_DATA_PATH,
            "companies": COMPANIES_PATH,
            "database": DATABASE_PATH,
        }

    raw_df, company_df = generate_mock_stock_data()
    clean_df = clean_stock_data(raw_df)
    companies_snapshot = build_company_snapshot(clean_df, company_df)

    raw_df.to_csv(RAW_DATA_PATH, index=False)
    clean_df.to_csv(PROCESSED_DATA_PATH, index=False)
    companies_snapshot.to_csv(COMPANIES_PATH, index=False)
    if export_sqlite:
        try:
            export_to_sqlite(clean_df, companies_snapshot)
        except sqlite3.Error:
            _cleanup_sqlite_artifacts()

    return {
        "raw_data": RAW_DATA_PATH,
        "processed_data": PROCESSED_DATA_PATH,
        "companies": COMPANIES_PATH,
        "database": DATABASE_PATH,
    }
