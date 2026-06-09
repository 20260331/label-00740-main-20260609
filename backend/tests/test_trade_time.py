import unittest
import sys
import os
import importlib

_backend_dir = os.path.join(os.path.dirname(__file__), "..")
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

_analysis_mod_path = os.path.join(_backend_dir, "services", "analysis_service.py")
_spec = importlib.util.spec_from_file_location("analysis_service", _analysis_mod_path)
_analysis_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_analysis_mod)
get_trade_time_from_minute = _analysis_mod.get_trade_time_from_minute


class TestTradeTimeFromMinute(unittest.TestCase):

    def test_invalid_indices(self):
        self.assertEqual(get_trade_time_from_minute(0), "")
        self.assertEqual(get_trade_time_from_minute(-1), "")
        self.assertEqual(get_trade_time_from_minute(241), "")
        self.assertEqual(get_trade_time_from_minute(300), "")

    def test_morning_session_start(self):
        self.assertEqual(get_trade_time_from_minute(1), "09:31")

    def test_morning_hour_boundary_10_oclock(self):
        self.assertEqual(get_trade_time_from_minute(30), "10:00")

    def test_morning_10_01(self):
        self.assertEqual(get_trade_time_from_minute(31), "10:01")

    def test_morning_session_end(self):
        self.assertEqual(get_trade_time_from_minute(60), "10:30")

    def test_second_morning_start(self):
        self.assertEqual(get_trade_time_from_minute(61), "10:31")

    def test_11_oclock_boundary(self):
        self.assertEqual(get_trade_time_from_minute(90), "11:00")

    def test_second_morning_end(self):
        self.assertEqual(get_trade_time_from_minute(120), "11:30")

    def test_afternoon_session_start(self):
        self.assertEqual(get_trade_time_from_minute(121), "13:00")

    def test_afternoon_13_59(self):
        self.assertEqual(get_trade_time_from_minute(180), "13:59")

    def test_14_oclock_boundary(self):
        self.assertEqual(get_trade_time_from_minute(181), "14:00")

    def test_last_trading_minute(self):
        self.assertEqual(get_trade_time_from_minute(240), "14:59")

    def test_all_minutes_have_valid_time(self):
        for i in range(1, 241):
            result = get_trade_time_from_minute(i)
            self.assertNotEqual(result, "", f"minute_index={i} returned empty")
            parts = result.split(":")
            self.assertEqual(len(parts), 2, f"minute_index={i} invalid format: {result}")
            hour = int(parts[0])
            minute = int(parts[1])
            self.assertGreaterEqual(hour, 9, f"minute_index={i} hour too small: {result}")
            self.assertLessEqual(hour, 14, f"minute_index={i} hour too large: {result}")
            self.assertGreaterEqual(minute, 0, f"minute_index={i} minute negative: {result}")
            self.assertLessEqual(minute, 59, f"minute_index={i} minute >= 60: {result}")

    def test_no_lunch_break_minutes(self):
        for i in range(1, 241):
            result = get_trade_time_from_minute(i)
            hour = int(result.split(":")[0])
            minute = int(result.split(":")[1])
            if hour == 11:
                self.assertLessEqual(minute, 30, f"minute_index={i} maps to 11:{minute:02d}, after 11:30")
            if hour == 12:
                self.fail(f"minute_index={i} maps to 12:{minute:02d}, lunch break")


if __name__ == "__main__":
    unittest.main()
