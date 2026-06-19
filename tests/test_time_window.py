from datetime import datetime
import unittest

from opendoor_service.time_window import is_in_time_window, parse_hhmm


class TimeWindowTest(unittest.TestCase):
    def test_overnight_window_accepts_evening(self) -> None:
        now = datetime(2026, 6, 19, 18, 0)
        self.assertTrue(is_in_time_window(now, "17:30", "07:00"))

    def test_overnight_window_accepts_early_morning(self) -> None:
        now = datetime(2026, 6, 19, 6, 30)
        self.assertTrue(is_in_time_window(now, "17:30", "07:00"))

    def test_overnight_window_rejects_midday(self) -> None:
        now = datetime(2026, 6, 19, 12, 0)
        self.assertFalse(is_in_time_window(now, "17:30", "07:00"))

    def test_normal_window(self) -> None:
        now = datetime(2026, 6, 19, 10, 0)
        self.assertTrue(is_in_time_window(now, "09:00", "18:00"))

    def test_parse_rejects_invalid_hour(self) -> None:
        with self.assertRaises(ValueError):
            parse_hhmm("24:00")


if __name__ == "__main__":
    unittest.main()

