import unittest

from calendar_utils import (
    classify_surprise,
    compute_window_impact,
    summarize_window_impacts,
    to_unix_timestamp,
)


class TestCalendarUtils(unittest.TestCase):
    """验证时间转换、表现分类和窗口影响计算。"""

    def test_to_unix_timestamp_from_str(self) -> None:
        value = to_unix_timestamp("2026-01-01 00:00:00")
        self.assertIsInstance(value, int)
        self.assertGreater(value, 0)

    def test_classify_surprise(self) -> None:
        self.assertEqual(classify_surprise("3.2", "3.0"), "above")
        self.assertEqual(classify_surprise("2.8", "3.0"), "below")
        self.assertEqual(classify_surprise("3.0", "3.0"), "inline")
        self.assertEqual(classify_surprise("", "3.0"), "unknown")

    def test_compute_window_impact(self) -> None:
        klines = [
            {"datetime": 1000, "close": "100", "high": "101", "low": "99"},
            {"datetime": 1060, "close": "102", "high": "103", "low": "100"},
            {"datetime": 1120, "close": "101", "high": "104", "low": "100"},
        ]
        impact = compute_window_impact(klines, event_ts=1000, target_ts=1120)
        self.assertIsNotNone(impact)
        self.assertEqual(impact["direction"], "up")
        self.assertAlmostEqual(impact["return_pct"], 0.01, places=6)

    def test_summarize_window_impacts(self) -> None:
        stats = summarize_window_impacts([0.1, 0.2, 0.3, 0.4])
        self.assertEqual(stats["count"], 4)
        self.assertAlmostEqual(stats["mean"], 0.25, places=6)


if __name__ == "__main__":
    unittest.main()
