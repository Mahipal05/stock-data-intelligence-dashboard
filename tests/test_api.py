from pathlib import Path
import json
import socket
import sys
import threading
import time
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import uvicorn

from app.data_pipeline import prepare_dataset
from app.main import app
from app.repository import StockRepository


class StockApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        prepare_dataset(force=True)
        StockRepository.clear_cache()
        cls.port = cls._find_open_port()
        config = uvicorn.Config(app, host="127.0.0.1", port=cls.port, log_level="error")
        cls.server = uvicorn.Server(config)
        cls.thread = threading.Thread(target=cls.server.run, daemon=True)
        cls.thread.start()

        timeout = time.time() + 15
        while time.time() < timeout:
            try:
                cls.request_json("/health")
                break
            except Exception:
                time.sleep(0.2)
        else:
            raise RuntimeError("FastAPI server did not start within 15 seconds.")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.should_exit = True
        cls.thread.join(timeout=10)

    @classmethod
    def _find_open_port(cls) -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            return int(sock.getsockname()[1])

    @classmethod
    def request_json(cls, path: str) -> tuple[int, dict]:
        with urlopen(f"http://127.0.0.1:{cls.port}{path}") as response:
            return response.status, json.loads(response.read().decode("utf-8"))

    def test_companies_endpoint_returns_seeded_companies(self) -> None:
        status, payload = self.request_json("/companies")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(payload["companies"]), 6)
        self.assertIn("INFY", {item["symbol"] for item in payload["companies"]})

    def test_dashboard_root_renders_html(self) -> None:
        with urlopen(f"http://127.0.0.1:{self.port}/") as response:
            html = response.read().decode("utf-8")
            self.assertEqual(response.status, 200)
            self.assertIn("Stock Data Intelligence Dashboard", html)

    def test_swagger_docs_are_available(self) -> None:
        with urlopen(f"http://127.0.0.1:{self.port}/docs") as response:
            html = response.read().decode("utf-8")
            self.assertEqual(response.status, 200)
            self.assertIn("Swagger UI", html)

    def test_data_endpoint_returns_recent_timeseries_and_metrics(self) -> None:
        status, payload = self.request_json("/data/INFY?days=30")
        self.assertEqual(status, 200)
        self.assertEqual(payload["symbol"], "INFY")
        self.assertEqual(len(payload["data"]), 30)
        self.assertIn("moving_average_7d", payload["data"][0])
        self.assertIn("high_52_week", payload["data"][0])

    def test_company_name_alias_is_accepted(self) -> None:
        status, payload = self.request_json("/summary/HDFC%20Bank")
        self.assertEqual(status, 200)
        self.assertEqual(payload["symbol"], "HDFCBANK")

    def test_insights_endpoint_returns_gainers_and_losers(self) -> None:
        status, payload = self.request_json("/insights?days=30")
        self.assertEqual(status, 200)
        self.assertEqual(payload["days"], 30)
        self.assertEqual(len(payload["top_gainers"]), 3)
        self.assertEqual(len(payload["top_losers"]), 3)

    def test_summary_endpoint_returns_assignment_metrics(self) -> None:
        status, payload = self.request_json("/summary/TCS")
        self.assertEqual(status, 200)
        self.assertIn("high_52_week", payload)
        self.assertIn("average_close", payload)
        self.assertIn("volatility_score", payload)

    def test_compare_endpoint_returns_relative_performance(self) -> None:
        status, payload = self.request_json("/compare?symbol1=INFY&symbol2=TCS&days=90")
        self.assertEqual(status, 200)
        self.assertEqual(payload["symbol1"], "INFY")
        self.assertEqual(payload["symbol2"], "TCS")
        self.assertGreaterEqual(payload["days"], 80)
        self.assertTrue(payload["series"])

    def test_forecast_endpoint_projects_future_points(self) -> None:
        status, payload = self.request_json("/forecast/RELIANCE?history_days=60&horizon=7")
        self.assertEqual(status, 200)
        self.assertEqual(payload["symbol"], "RELIANCE")
        self.assertEqual(len(payload["series"]), 7)

    def test_unknown_symbol_returns_404(self) -> None:
        with self.assertRaises(HTTPError) as error:
            urlopen(f"http://127.0.0.1:{self.port}/summary/UNKNOWN")

        self.assertEqual(error.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
