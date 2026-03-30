from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from app.config import COMPANIES_PATH, PROCESSED_DATA_PATH
from app.data_pipeline import prepare_dataset


class StockNotFoundError(Exception):
    """Raised when a symbol does not exist in the dataset."""


def _normalize_lookup_value(value: str) -> str:
    return "".join(character for character in str(value).upper() if character.isalnum())


class StockRepository:
    @staticmethod
    @lru_cache(maxsize=1)
    def _company_lookup() -> pd.DataFrame:
        return pd.read_csv(COMPANIES_PATH).sort_values("symbol").reset_index(drop=True)

    @staticmethod
    @lru_cache(maxsize=1)
    def _stock_lookup() -> pd.DataFrame:
        frame = pd.read_csv(PROCESSED_DATA_PATH, parse_dates=["date"])
        return frame.sort_values(["symbol", "date"]).reset_index(drop=True)

    def list_companies(self) -> list[dict]:
        companies = self._company_lookup().copy()
        return companies.to_dict(orient="records")

    def _resolve_symbol(self, symbol_or_name: str) -> str:
        lookup_key = _normalize_lookup_value(symbol_or_name)
        companies = self._company_lookup().copy()
        companies["symbol_key"] = companies["symbol"].map(_normalize_lookup_value)
        companies["name_key"] = companies["name"].map(_normalize_lookup_value)

        matches = companies.loc[
            companies["symbol_key"].eq(lookup_key) | companies["name_key"].eq(lookup_key),
            "symbol",
        ]
        if matches.empty:
            raise StockNotFoundError(f"Unknown stock identifier: {symbol_or_name}")

        return str(matches.iloc[0])

    def _load_symbol_history(self, symbol: str) -> pd.DataFrame:
        normalized = self._resolve_symbol(symbol)
        frame = self._stock_lookup()
        frame = frame.loc[frame["symbol"].eq(normalized)].copy()

        if frame.empty:
            raise StockNotFoundError(f"Unknown symbol: {symbol}")

        return frame

    def get_stock_data(self, symbol: str, days: int = 30) -> dict:
        history = self._load_symbol_history(symbol)
        company = history.iloc[-1]
        recent = history.tail(days).copy()
        recent["daily_return"] = (recent["daily_return"] * 100).round(2)

        return {
            "symbol": company["symbol"],
            "company_name": company["company_name"],
            "sector": company["sector"],
            "days": min(days, len(history)),
            "data": [
                {
                    "date": row["date"].strftime("%Y-%m-%d"),
                    "open": round(float(row["open"]), 2),
                    "high": round(float(row["high"]), 2),
                    "low": round(float(row["low"]), 2),
                    "close": round(float(row["close"]), 2),
                    "volume": int(row["volume"]),
                    "daily_return": round(float(row["daily_return"]), 2),
                    "moving_average_7d": round(float(row["moving_average_7d"]), 2),
                    "high_52_week": round(float(row["high_52_week"]), 2),
                    "low_52_week": round(float(row["low_52_week"]), 2),
                    "volatility_score": round(float(row["volatility_score"]), 2),
                    "trend_score": round(float(row["trend_score"]), 2),
                    "sentiment_index": round(float(row["sentiment_index"]), 2),
                }
                for _, row in recent.iterrows()
            ],
        }

    def get_summary(self, symbol: str) -> dict:
        history = self._load_symbol_history(symbol)
        latest = history.iloc[-1]
        trailing_year = history.tail(252)
        trailing_month = history.tail(30)

        total_return_30d = ((trailing_month["close"].iloc[-1] / trailing_month["close"].iloc[0]) - 1) * 100 if len(trailing_month) > 1 else 0.0
        average_volume_30d = trailing_month["volume"].mean()

        return {
            "symbol": latest["symbol"],
            "company_name": latest["company_name"],
            "sector": latest["sector"],
            "latest_close": round(float(latest["close"]), 2),
            "latest_open": round(float(latest["open"]), 2),
            "latest_daily_return": round(float(latest["daily_return"]) * 100, 2),
            "moving_average_7d": round(float(latest["moving_average_7d"]), 2),
            "high_52_week": round(float(trailing_year["high"].max()), 2),
            "low_52_week": round(float(trailing_year["low"].min()), 2),
            "average_close": round(float(trailing_year["close"].mean()), 2),
            "average_volume_30d": round(float(average_volume_30d), 0),
            "volatility_score": round(float(latest["volatility_score"]), 2),
            "trend_score": round(float(latest["trend_score"]), 2),
            "sentiment_index": round(float(latest["sentiment_index"]), 2),
            "total_return_30d": round(float(total_return_30d), 2),
            "last_updated": latest["date"].strftime("%Y-%m-%d"),
        }

    def compare_symbols(self, symbol1: str, symbol2: str, days: int = 30) -> dict:
        resolved_symbol1 = self._resolve_symbol(symbol1)
        resolved_symbol2 = self._resolve_symbol(symbol2)
        first = self._load_symbol_history(resolved_symbol1).tail(days).copy()
        second = self._load_symbol_history(resolved_symbol2).tail(days).copy()

        merged = first.merge(
            second,
            on="date",
            suffixes=("_first", "_second"),
            how="inner",
        )
        if merged.empty:
            raise StockNotFoundError("Unable to compare the selected symbols because no overlapping dates were found.")

        merged["index_first"] = (merged["close_first"] / merged["close_first"].iloc[0]) * 100
        merged["index_second"] = (merged["close_second"] / merged["close_second"].iloc[0]) * 100

        performance_first = ((merged["close_first"].iloc[-1] / merged["close_first"].iloc[0]) - 1) * 100
        performance_second = ((merged["close_second"].iloc[-1] / merged["close_second"].iloc[0]) - 1) * 100
        correlation = merged["daily_return_first"].corr(merged["daily_return_second"])

        if performance_first > performance_second:
            outperformer = resolved_symbol1
        elif performance_second > performance_first:
            outperformer = resolved_symbol2
        else:
            outperformer = "TIE"

        return {
            "symbol1": resolved_symbol1,
            "symbol2": resolved_symbol2,
            "days": len(merged),
            "correlation": round(float(correlation if pd.notna(correlation) else 0.0), 4),
            "outperformer": outperformer,
            "performance": {
                resolved_symbol1: round(float(performance_first), 2),
                resolved_symbol2: round(float(performance_second), 2),
            },
            "series": [
                {
                    "date": row["date"].strftime("%Y-%m-%d"),
                    resolved_symbol1: round(float(row["close_first"]), 2),
                    resolved_symbol2: round(float(row["close_second"]), 2),
                    f"{resolved_symbol1}_indexed": round(float(row["index_first"]), 2),
                    f"{resolved_symbol2}_indexed": round(float(row["index_second"]), 2),
                }
                for _, row in merged.iterrows()
            ],
        }

    def get_market_insights(self, days: int = 30) -> dict:
        prices = self._stock_lookup().copy()
        rows: list[dict] = []
        for symbol, frame in prices.groupby("symbol"):
            recent = frame.tail(days)
            start_close = recent["close"].iloc[0]
            end_close = recent["close"].iloc[-1]
            total_return = ((end_close / start_close) - 1) * 100 if len(recent) > 1 else 0.0
            latest = recent.iloc[-1]
            rows.append(
                {
                    "symbol": symbol,
                    "company_name": latest["company_name"],
                    "sector": latest["sector"],
                    "total_return": round(float(total_return), 2),
                    "average_volume": int(round(float(recent["volume"].mean()), 0)),
                    "volatility_score": round(float(latest["volatility_score"]), 2),
                    "sentiment_index": round(float(latest["sentiment_index"]), 2),
                }
            )

        insight_frame = pd.DataFrame(rows)
        gainers = insight_frame.sort_values("total_return", ascending=False).head(3).to_dict(orient="records")
        losers = insight_frame.sort_values("total_return", ascending=True).head(3).to_dict(orient="records")

        return {
            "days": days,
            "top_gainers": gainers,
            "top_losers": losers,
        }

    def forecast(self, symbol: str, history_days: int = 60, horizon: int = 7) -> dict:
        history = self._load_symbol_history(symbol).tail(history_days).copy()
        resolved_symbol = str(history.iloc[-1]["symbol"])
        x_axis = np.arange(len(history))
        slope, intercept = np.polyfit(x_axis, history["close"].to_numpy(), deg=1)

        future_index = np.arange(len(history), len(history) + horizon)
        forecast_values = np.maximum((slope * future_index) + intercept, 1.0)
        start_date = history["date"].iloc[-1] + pd.offsets.BDay(1)
        future_dates = pd.bdate_range(start=start_date, periods=horizon)

        return {
            "symbol": resolved_symbol,
            "history_days": len(history),
            "horizon": horizon,
            "series": [
                {
                    "date": current_date.strftime("%Y-%m-%d"),
                    "predicted_close": round(float(price), 2),
                }
                for current_date, price in zip(future_dates, forecast_values, strict=True)
            ],
        }

    @classmethod
    def clear_cache(cls) -> None:
        cls._company_lookup.cache_clear()
        cls._stock_lookup.cache_clear()


@lru_cache(maxsize=1)
def get_repository() -> StockRepository:
    prepare_dataset()
    return StockRepository()
