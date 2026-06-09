"""分钟序号到交易时间映射的边界测试

可直接通过 ``python tests/test_trade_time_mapping.py`` 或
``python -m unittest tests.test_trade_time_mapping`` 运行，
无需手动设置 PYTHONPATH。
"""
import importlib.util
import os
import sys
import unittest

# 直接以文件路径加载 analysis_service 模块，避免触发 services 包的可选依赖
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
# 让 analysis_service 内部的 ``from models.stock import StockMinuteData`` 等可解析
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


def _load_module(name: str, relpath: str):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(BACKEND_DIR, relpath)
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_analysis = _load_module("analysis_service", os.path.join("services", "analysis_service.py"))
get_trade_time_from_minute = _analysis.get_trade_time_from_minute


def _expected_minute_index(hour: int, minute: int) -> int:
    """参考实现：与 ``services.akshare_service.get_minute_index`` 保持一致。

    在测试内部重新实现一份，避免触发 ``akshare_service`` 顶部的可选依赖
    （如 ``akshare``、``baostock``）。
    """
    if hour == 9 and 31 <= minute <= 59:
        return minute - 30
    if hour == 10:
        return 30 + minute
    if hour == 11 and minute <= 30:
        return 90 + minute
    if hour == 13:
        return 121 + minute
    if hour == 14:
        return 181 + minute
    return 0


class TradeTimeMappingTestCase(unittest.TestCase):
    """覆盖 A 股 240 分钟序号到交易时间字符串的边界映射"""

    def test_morning_session_boundaries(self):
        # 上午时段：09:31 → 1，10:00 → 30，11:30 → 120
        self.assertEqual(get_trade_time_from_minute(1), "09:31")
        # 关键 bug 修复点：第 30 分钟应为 10:00 而非 09:60
        self.assertEqual(get_trade_time_from_minute(30), "10:00")
        self.assertEqual(get_trade_time_from_minute(60), "10:30")
        # 第 90 分钟跨入 11 点
        self.assertEqual(get_trade_time_from_minute(90), "11:00")
        # 上午收盘 11:30
        self.assertEqual(get_trade_time_from_minute(120), "11:30")

    def test_afternoon_session_boundaries(self):
        # 下午时段：13:00 → 121，13:59 → 180，14:00 → 181，14:59 → 240
        self.assertEqual(get_trade_time_from_minute(121), "13:00")
        self.assertEqual(get_trade_time_from_minute(180), "13:59")
        self.assertEqual(get_trade_time_from_minute(181), "14:00")
        self.assertEqual(get_trade_time_from_minute(210), "14:29")
        # 下午收盘前最后一分钟 14:59
        self.assertEqual(get_trade_time_from_minute(240), "14:59")

    def test_invalid_minute_index_returns_empty(self):
        self.assertEqual(get_trade_time_from_minute(0), "")
        self.assertEqual(get_trade_time_from_minute(-1), "")
        self.assertEqual(get_trade_time_from_minute(241), "")

    def test_no_invalid_minute_strings_in_full_range(self):
        # 遍历 1..240 确保不会出现像 09:60 这样无效的分钟字符串
        for idx in range(1, 241):
            result = get_trade_time_from_minute(idx)
            self.assertRegex(result, r"^\d{2}:\d{2}$")
            minute = int(result.split(":")[1])
            self.assertLess(minute, 60, f"分钟序号 {idx} 映射出无效时间 {result}")

    def test_round_trip_with_get_minute_index(self):
        # 与仓库中的 get_minute_index 保持互为反函数，杜绝映射错位
        for idx in range(1, 241):
            text = get_trade_time_from_minute(idx)
            hour, minute = (int(p) for p in text.split(":"))
            self.assertEqual(
                _expected_minute_index(hour, minute),
                idx,
                f"分钟序号 {idx} -> {text} 往返映射不一致",
            )


if __name__ == "__main__":
    unittest.main()

