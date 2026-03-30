import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
APP_DIR = BASE_DIR / "app"
STATIC_DIR = APP_DIR / "static"
TEMPLATES_DIR = APP_DIR / "templates"
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
RAW_DATA_PATH = RAW_DIR / "stock_prices_raw.csv"
PROCESSED_DATA_PATH = PROCESSED_DIR / "stock_prices_clean.csv"
COMPANIES_PATH = PROCESSED_DIR / "companies.csv"
DATABASE_PATH = PROCESSED_DIR / "stock_dashboard.db"

PROJECT_NAME = os.getenv("APP_NAME", "Stock Data Intelligence Dashboard")
PROJECT_VERSION = os.getenv("APP_VERSION", "1.1.0")
PROJECT_DESCRIPTION = (
    "A production-style stock analytics platform built for the Jarnox software internship assessment."
)

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "root")
MYSQL_DATABASE_NAME = os.getenv("MYSQL_DATABASE", "stock_intelligence_dashboard")
GITHUB_PROFILE_URL = os.getenv("GITHUB_PROFILE_URL", "https://github.com/Mahipal05")
