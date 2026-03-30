# Stock Data Intelligence Dashboard

A polished mini financial intelligence platform built for the Jarnox software internship assessment. The project demonstrates data preparation, backend API design, financial analytics, and a lightweight dashboard experience in one self-contained codebase.

## Highlights

- Clean FastAPI backend with interactive Swagger docs
- Reproducible stock data pipeline using Pandas and NumPy
- Required assignment metrics: daily return, 7-day moving average, and 52-week high/low
- Bonus analytics: volatility score, trend score, sentiment index, market movers, and a simple forecast
- Responsive dashboard with company explorer, performance filters, and stock comparison mode
- Docker-ready setup and automated API smoke tests

## Project Metadata

- Author GitHub profile: [Mahipal05](https://github.com/Mahipal05)
- Recommended MySQL database name for a production-style setup: `stock_intelligence_dashboard`
- Local MySQL development defaults in `.env.example`:
  `MYSQL_HOST=localhost`, `MYSQL_PORT=3306`, `MYSQL_USER=root`, `MYSQL_PASSWORD=root`

## Assignment Mapping

- Data collection and preparation:
  implemented with a deterministic stock dataset that intentionally includes missing values, mixed date formats, and inconsistent raw inputs before cleaning.
- Required backend APIs:
  `/companies`, `/data/{symbol}`, `/summary/{symbol}`, and `/compare` are implemented and documented.
- Visualization dashboard:
  includes company navigation, 30/90/180-day windows, market insights, and normalized comparison mode.
- Creativity and analytical depth:
  adds volatility score, trend score, sentiment index, top gainers and losers, and a forecast overlay.

## Tech Stack

- Python 3.11
- FastAPI
- Pandas
- NumPy
- Vanilla HTML, CSS, and JavaScript
- CSV-backed analytics with optional SQLite export
- Optional MySQL configuration via environment variables

## Architecture

1. `scripts/prepare_data.py` generates and cleans the dataset.
2. `app/data_pipeline.py` prepares derived metrics and processed artifacts.
3. `app/repository.py` serves cleaned data to the API layer.
4. `app/main.py` exposes REST endpoints and the dashboard.
5. `app/static/dashboard.js` powers the interactive frontend.

## Project Structure

```text
stock-data-intelligence-dashboard/
|-- app/
|   |-- config.py
|   |-- data_pipeline.py
|   |-- main.py
|   |-- repository.py
|   |-- schemas.py
|   |-- static/
|   |   |-- app.js
|   |   |-- dashboard.js
|   |   `-- styles.css
|   `-- templates/
|       `-- index.html
|-- data/
|   |-- processed/
|   `-- raw/
|-- scripts/
|   `-- prepare_data.py
|-- tests/
|   `-- test_api.py
|-- .dockerignore
|-- .env.example
|-- .gitignore
|-- Dockerfile
|-- main.py
|-- README.md
`-- requirements.txt
```

## Local Setup

1. Create and activate a virtual environment.

```bash
python -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies.

```bash
pip install -r requirements.txt
```

3. Generate the cleaned dataset.

```bash
python scripts/prepare_data.py
```

Optional SQLite export on a normal local filesystem:

```bash
python scripts/prepare_data.py --sqlite
```

4. Run the application.

```bash
python -m uvicorn app.main:app --reload
```

5. Open the app.

- Dashboard: `http://127.0.0.1:8000/`
- Swagger docs: `http://127.0.0.1:8000/docs`

## Environment Configuration

The project ships with `.env.example` for a cleaner production-style setup. The current implementation runs without a database connection by default, but the following values are prepared for a future MySQL-backed deployment:

```env
APP_NAME=Stock Data Intelligence Dashboard
APP_VERSION=1.1.0
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=root
MYSQL_DATABASE=stock_intelligence_dashboard
GITHUB_PROFILE_URL=https://github.com/Mahipal05
```

## API Reference

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | GET | Health check for local validation |
| `/companies` | GET | List available companies and latest metrics |
| `/data/{symbol}?days=30` | GET | Return recent stock history and derived metrics |
| `/summary/{symbol}` | GET | Return summary statistics and 52-week range |
| `/compare?symbol1=INFY&symbol2=TCS&days=30` | GET | Compare two stocks over the same time window |
| `/insights?days=30` | GET | Show top gainers and top losers |
| `/forecast/{symbol}?history_days=60&horizon=7` | GET | Return a simple trend-based future projection |

## Data and Analytics

The dataset contains 420 business days of reproducible synthetic stock history for multiple Indian equities. Raw data is intentionally degraded before cleaning to simulate realistic ingestion work.

Cleaning and transformation steps:

- normalize mixed date formats
- coerce numeric fields safely
- handle missing prices and volume
- remove duplicates
- repair high and low consistency
- compute daily return
- compute 7-day moving average
- compute rolling 52-week high and low
- compute volatility score
- compute trend score
- compute sentiment index

## Dashboard Behavior

- Standard mode:
  displays raw closing price and 7-day moving average.
- Comparison mode:
  rebases both selected stocks to a common 100-point baseline so the chart compares performance correctly.
- Forecast mode:
  overlays a simple linear trend projection when comparison mode is not active.

## Testing

Run the end-to-end API checks:

```bash
python -m unittest discover -s tests
```

Current verification covers:

- dashboard root rendering
- Swagger docs availability
- all required assignment endpoints
- market insights endpoint
- forecast endpoint
- 404 handling for invalid symbols

## Docker

Build and run the container with:

```bash
docker build -t stock-dashboard .
docker run -p 8000:8000 stock-dashboard
```

## Production Notes

- The current code path is optimized for a clean local demo and reproducible evaluation.
- The environment layer already includes a recommended MySQL database name: `stock_intelligence_dashboard`.
- SQLite export is optional because some sandboxed or synced filesystems can block SQLite file locking.
- The repository is structured so a MySQL repository implementation can be added cleanly without changing the API surface.
