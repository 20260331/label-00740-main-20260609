import unittest
import os
import re


def _load_get_trade_time_function():
    """Load get_trade_time_from_minute without importing package dependencies."""
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    module_path = os.path.join(backend_dir, "services", "analysis_service.py")
    with open(module_path, "r", encoding="utf-8") as f:
        source = f.read()
    match = re.search(
        r"(def get_trade_time_from_minute\(.*?\n(?:    .*\n)+)",
        source,
        re.MULTILINE
    )
    assert match, "Could not find get_trade_time_from_minute function"
    func_code = match.group(1)
    namespace = {}
    exec(func_code, namespace)
    return namespace["get_trade_time_from_minute"]


get_trade_time_from_minute = _load_get_trade_time_function()


class TestTradeTimeMapping(unittest.TestCase):
    """分钟序号到交易时间映射的边界测试"""

    def test_invalid_index(self):
        self.assertEqual(get_trade_time_from_minute(0), "")
        self.assertEqual(get_trade_time_from_minute(-1), "")
        self.assertEqual(get_trade_time_from_minute(241), "")

    def test_morning_session_boundaries(self):
        self.assertEqual(get_trade_time_from_minute(1), "09:31")
        self.assertEqual(get_trade_time_from_minute(29), "09:59")
        self.assertEqual(get_trade_time_from_minute(30), "10:00")
        self.assertEqual(get_trade_time_from_minute(31), "10:01")
        self.assertEqual(get_trade_time_from_minute(60), "10:30")
        self.assertEqual(get_trade_time_from_minute(61), "10:31")
        self.assertEqual(get_trade_time_from_minute(90), "11:00")
        self.assertEqual(get_trade_time_from_minute(91), "11:01")
        self.assertEqual(get_trade_time_from_minute(120), "11:30")

    def test_afternoon_session_boundaries(self):
        self.assertEqual(get_trade_time_from_minute(121), "13:00")
        self.assertEqual(get_trade_time_from_minute(180), "13:59")
        self.assertEqual(get_trade_time_from_minute(181), "14:00")
        self.assertEqual(get_trade_time_from_minute(240), "14:59")

    def test_no_invalid_minute_60(self):
        """Ensure minute=60 never appears (the original bug for index 30)"""
        for i in range(1, 241):
            time_str = get_trade_time_from_minute(i)
            if time_str:
                parts = time_str.split(":")
                h, m = int(parts[0]), int(parts[1])
                self.assertLess(m, 60, f"Minute {i} produced invalid minute value: {m}")
                self.assertGreaterEqual(h, 0)
                self.assertLess(h, 24)


if __name__ == "__main__":
    unittest.main()
