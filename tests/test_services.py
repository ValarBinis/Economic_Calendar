import unittest

from services import EconomicCalendarService


class FakeClient:
    """伪客户端：避免单元测试访问网络。"""

    def get_calendar(self, **kwargs):
        calendar_type = kwargs.get("calendar_type")
        if calendar_type == "DATA":
            return [
                {
                    "publishAt": 2000,
                    "route": "US-CPI",
                    "currency": "USD",
                    "title": "CPI",
                    "content": "mock",
                    "level": "HIGH",
                    "previous": "2.9",
                    "forecast": "3.0",
                    "actual": "3.1",
                    "potencySymbol": "%",
                }
            ]

        return [
            {
                "publishAt": 2100,
                "route": "US-Holiday",
                "currency": "USD",
                "title": "Holiday",
                "content": "market closed",
                "level": "LOW",
                "previous": "",
                "forecast": "",
                "actual": "",
                "potencySymbol": "",
            }
        ]

    def get_related_events(self, **kwargs):
        return [
            {
                "publishAt": 1000,
                "route": kwargs.get("route", "US-CPI"),
                "currency": "USD",
                "title": "CPI",
                "content": "mock",
                "level": "HIGH",
                "previous": "2.9",
                "forecast": "3.0",
                "actual": "3.2",
                "potencySymbol": "%",
            }
        ]

    def get_klines(self, **kwargs):
        # 返回覆盖事件时刻和目标时刻的简化K线。
        return [
            {"datetime": 940, "close": "100", "high": "101", "low": "99"},
            {"datetime": 1000, "close": "100", "high": "101", "low": "99"},
            {"datetime": 1300, "close": "101", "high": "102", "low": "99"},
            {"datetime": 1600, "close": "102", "high": "103", "low": "100"},
            {"datetime": 5000, "close": "105", "high": "106", "low": "103"},
            {"datetime": 100000, "close": "110", "high": "112", "low": "108"},
        ]


class TestEconomicCalendarService(unittest.TestCase):
    def setUp(self) -> None:
        self.service = EconomicCalendarService(client=FakeClient())

    def test_get_economic_calendar(self) -> None:
        result = self.service.get_economic_calendar(
            start_at=0,
            end_at=9999,
            timezone="UTC",
        )
        self.assertEqual(result["type"], "DATA")
        self.assertEqual(result["count"], 1)

    def test_get_holiday_calendar(self) -> None:
        result = self.service.get_holiday_calendar(
            start_at=0,
            end_at=9999,
            timezone="UTC",
        )
        self.assertEqual(result["type"], "HOLIDAY")
        self.assertIn("bank_pause_hint", result["items"][0])

    def test_get_related_event_history(self) -> None:
        result = self.service.get_related_event_history(
            route="US-CPI",
            end_at=99999,
            lookback_days=365,
            timezone="UTC",
        )
        self.assertEqual(result["surprise_summary"]["above"], 1)

    def test_get_event_price_impact(self) -> None:
        result = self.service.get_event_price_impact(
            route="US-CPI",
            end_at=99999,
            lookback_days=365,
            symbol="USDJPY",
            windows=["5m", "1h"],
            timezone="UTC",
        )
        self.assertEqual(result["symbol"], "USDJPY")
        self.assertIn("5m", result["summary"])


if __name__ == "__main__":
    unittest.main()
