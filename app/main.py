from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import PROJECT_DESCRIPTION, PROJECT_NAME, PROJECT_VERSION, STATIC_DIR, TEMPLATES_DIR
from app.data_pipeline import prepare_dataset
from app.repository import StockNotFoundError, get_repository
from app.schemas import CompareResponse, CompaniesResponse, ForecastResponse, InsightsResponse, StockDataResponse, SummaryResponse


@asynccontextmanager
async def lifespan(_: FastAPI):
    prepare_dataset()
    yield


app = FastAPI(
    title=PROJECT_NAME,
    description=PROJECT_DESCRIPTION,
    version=PROJECT_VERSION,
    lifespan=lifespan,
)

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _handle_repository_error(error: StockNotFoundError) -> HTTPException:
    return HTTPException(status_code=404, detail=str(error))


@app.get("/", response_class=HTMLResponse, tags=["Dashboard"])
async def dashboard(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="index.html", context={})


@app.get("/health", tags=["System"])
async def healthcheck() -> dict[str, str]:
    return {"status": "ok", "project": PROJECT_NAME}


@app.get("/companies", response_model=CompaniesResponse, tags=["Stocks"])
async def list_companies() -> CompaniesResponse:
    repository = get_repository()
    return CompaniesResponse(companies=repository.list_companies())


@app.get("/data/{symbol}", response_model=StockDataResponse, tags=["Stocks"])
async def stock_data(
    symbol: str,
    days: int = Query(default=30, ge=7, le=365, description="Number of latest trading days to return."),
) -> StockDataResponse:
    repository = get_repository()
    try:
        return StockDataResponse(**repository.get_stock_data(symbol, days))
    except StockNotFoundError as error:
        raise _handle_repository_error(error) from error


@app.get("/summary/{symbol}", response_model=SummaryResponse, tags=["Stocks"])
async def stock_summary(symbol: str) -> SummaryResponse:
    repository = get_repository()
    try:
        return SummaryResponse(**repository.get_summary(symbol))
    except StockNotFoundError as error:
        raise _handle_repository_error(error) from error


@app.get("/compare", response_model=CompareResponse, tags=["Stocks"])
async def compare_stocks(
    symbol1: str = Query(..., min_length=1, description="First stock symbol."),
    symbol2: str = Query(..., min_length=1, description="Second stock symbol."),
    days: int = Query(default=30, ge=7, le=365, description="Shared comparison window in trading days."),
) -> CompareResponse:
    repository = get_repository()
    try:
        return CompareResponse(**repository.compare_symbols(symbol1, symbol2, days))
    except StockNotFoundError as error:
        raise _handle_repository_error(error) from error


@app.get("/insights", response_model=InsightsResponse, tags=["Insights"])
async def market_insights(
    days: int = Query(default=30, ge=7, le=365, description="Lookback window for top gainers and losers."),
) -> InsightsResponse:
    repository = get_repository()
    return InsightsResponse(**repository.get_market_insights(days))


@app.get("/forecast/{symbol}", response_model=ForecastResponse, tags=["Insights"])
async def forecast_stock(
    symbol: str,
    history_days: int = Query(default=60, ge=20, le=365, description="Historical window used for the regression line."),
    horizon: int = Query(default=7, ge=3, le=30, description="How many future trading days to project."),
) -> ForecastResponse:
    repository = get_repository()
    try:
        return ForecastResponse(**repository.forecast(symbol, history_days, horizon))
    except StockNotFoundError as error:
        raise _handle_repository_error(error) from error
