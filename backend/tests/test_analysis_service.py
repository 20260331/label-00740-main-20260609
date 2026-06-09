
import unittest
import sys
import os
import importlib.util
from unittest.mock import MagicMock

backend_path = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, backend_path)

sys.modules['sqlalchemy'] = MagicMock()
sys.modules['sqlalchemy.orm'] = MagicMock()
sys.modules['sqlalchemy.and_'] = MagicMock()

models_mock = MagicMock()
sys.modules['models'] = models_mock
sys.modules['models.stock'] = MagicMock()

module_path = os.path.join(backend_path, 'services', 'analysis_service.py')
spec = importlib.util.spec_from_file_location("analysis_service", module_path)
analysis_service = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis_service)
get_trade_time_from_minute = analysis_service.get_trade_time_from_minute


class TestGetTradeTimeFromMinute(unittest.TestCase):
    """测试分钟序号到交易时间的转换"""

    def test_invalid_minute_index(self):
        """测试无效的分钟序号"""
        self.assertEqual(get_trade_time_from_minute(0), "")
        self.assertEqual(get_trade_time_from_minute(-1), "")
        self.assertEqual(get_trade_time_from_minute(241), "")
        self.assertEqual(get_trade_time_from_minute(1000), "")

    def test_morning_session_boundaries(self):
        """测试上午时段的边界值"""
        self.assertEqual(get_trade_time_from_minute(1), "09:31")
        self.assertEqual(get_trade_time_from_minute(30), "10:00")
        self.assertEqual(get_trade_time_from_minute(31), "10:01")
        self.assertEqual(get_trade_time_from_minute(60), "10:30")
        self.assertEqual(get_trade_time_from_minute(61), "10:31")
        self.assertEqual(get_trade_time_from_minute(90), "11:00")
        self.assertEqual(get_trade_time_from_minute(120), "11:30")

    def test_afternoon_session_boundaries(self):
        """测试下午时段的边界值"""
        self.assertEqual(get_trade_time_from_minute(121), "13:00")
        self.assertEqual(get_trade_time_from_minute(150), "13:29")
        self.assertEqual(get_trade_time_from_minute(180), "13:59")
        self.assertEqual(get_trade_time_from_minute(181), "14:00")
        self.assertEqual(get_trade_time_from_minute(210), "14:29")
        self.assertEqual(get_trade_time_from_minute(240), "14:59")

    def test_no_invalid_times(self):
        """测试所有分钟序号都不会产生无效时间（如 09:60）"""
        for minute_idx in range(1, 241):
            time_str = get_trade_time_from_minute(minute_idx)
            self.assertRegex(time_str, r'^\d{2}:\d{2}$')
            hour, minute = map(int, time_str.split(':'))
            self.assertGreaterEqual(hour, 9)
            self.assertLessEqual(hour, 14)
            self.assertGreaterEqual(minute, 0)
            self.assertLess(minute, 60)

    def test_time_progression(self):
        """测试时间是连续递增的"""
        prev_time = None
        for minute_idx in range(1, 121):
            time_str = get_trade_time_from_minute(minute_idx)
            hour, minute = map(int, time_str.split(':'))
            total_minutes = hour * 60 + minute
            if prev_time is not None:
                self.assertEqual(total_minutes - prev_time, 1)
            prev_time = total_minutes

        prev_time = None
        for minute_idx in range(121, 241):
            time_str = get_trade_time_from_minute(minute_idx)
            hour, minute = map(int, time_str.split(':'))
            total_minutes = hour * 60 + minute
            if prev_time is not None:
                self.assertEqual(total_minutes - prev_time, 1)
            prev_time = total_minutes


if __name__ == '__main__':
    unittest.main()

