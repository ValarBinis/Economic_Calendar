import unittest

import Economic_Calendar as ec


class StubService:
    """用于验证入口函数包装与返回格式。"""

    def get_economic_calendar(self, **kwargs):
        return {"type": "DATA", "count": 0, "items": []}

    def get_holiday_calendar(self, **kwargs):
        return {"type": "HOLIDAY", "count": 0, "items": []}

    def get_related_event_history(self, **kwargs):
        return {"count": 0, "items": [], "surprise_summary": {"above": 0, "inline": 0, "below": 0, "unknown": 0}}

    def get_event_price_impact(self, **kwargs):
        return {"count": 0, "items": [], "summary": {}}


class TestEntryWrappers(unittest.TestCase):
    def setUp(self) -> None:
        self.original_service = ec.SERVICE
        ec.SERVICE = StubService()

    def tearDown(self) -> None:
        ec.SERVICE = self.original_service

    def test_get_economic_calendar_wrapper(self) -> None:
        result = ec.get_economic_calendar("2026-01-01 00:00:00", "2026-01-02 00:00:00")
        self.assertTrue(result["ok"])

    def test_get_holiday_calendar_wrapper(self) -> None:
        result = ec.get_holiday_calendar("2026-01-01 00:00:00", "2026-01-02 00:00:00")
        self.assertTrue(result["ok"])

    def test_get_related_event_history_wrapper(self) -> None:
        result = ec.get_related_event_history(route="US-CPI", end_at="2026-01-02 00:00:00")
        self.assertTrue(result["ok"])

    def test_get_event_price_impact_wrapper(self) -> None:
        result = ec.get_event_price_impact(route="US-CPI", end_at="2026-01-02 00:00:00")
        self.assertTrue(result["ok"])


if __name__ == "__main__":
    unittest.main()
